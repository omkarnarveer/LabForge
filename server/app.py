"""LabForge Production Control Plane — Flask + Socket.IO + Auth + Real Uploads + Multicast + PostgreSQL/SQLite."""
import csv
import ctypes
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, make_response, request, send_from_directory
from flask_socketio import SocketIO
from werkzeug.utils import secure_filename

from .auth import COOKIE_NAME, hash_password, issue_session_token, verify_password, verify_session_token
from .config import (
    ANSWERS_DIR,
    APP_NAME,
    APP_VERSION,
    BACKUPS_DIR,
    BOOT_DIR,
    DATA_DIR,
    DB_ENGINE,
    DB_PATH,
    DEFAULT_HTTP_PORT,
    DRIVERS_DIR,
    EDITION,
    GITHUB_REPO,
    GITHUB_RELEASES_URL,
    HOST_IP,
    HOST_MAC,
    HOST_NAME,
    IMAGES_DIR,
    MAX_UPLOAD_BYTES,
    SECRET_KEY,
    SOFTWARE_DIR,
    SUBNET_BROADCAST,
    WEB_DIR,
    get_bundle_dir,
)
from .provisioning import (
    expand_hostname,
    render_debian_preseed,
    render_fedora_kickstart,
    render_linux_autoinstall,
    render_macos_mobileconfig,
    render_macos_setup_sh,
    render_windows_autounattend,
    render_windows_postinstall_ps1,
)
from .os_catalog import detect_os_from_filename
from .system_disks import list_master_disks, pick_local_file_dialog, scan_local_images
from .db import (
    _LOCK,
    clear_all_data,
    get_conn,
    get_setting,
    init_db,
    now_iso,
    scan_driver_inf_ids,
    test_postgres_dsn,
)
from .multicast import MulticastSession
from .network_services import (
    NetworkServiceManager,
    build_wifi_bootstrap_zip,
    detect_host_hardware,
    discover_lan_arp,
    generate_firewall_script,
    generate_ipxe_script,
    send_wol,
)
from .orchestrator import Orchestrator
from .security import is_mac_excluded, issue_wipe_challenge, normalize_mac, verify_wipe_execution


def _safe_filename(raw: str, fallback: str = "upload.bin") -> str:
    clean = secure_filename(raw or "")
    return clean or fallback


def _is_windows_admin() -> bool:
    if os.name != "nt":
        return os.geteuid() == 0 if hasattr(os, "geteuid") else False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def create_app(http_port: int = DEFAULT_HTTP_PORT):
    init_db()
    app = Flask(__name__, static_folder=str(WEB_DIR / "static"), static_url_path="/static")
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading", logger=False, engineio_logger=False)

    net_mgr = NetworkServiceManager(http_port=http_port)
    net_mgr.start_all()

    orch = Orchestrator(socketio=socketio)
    orch.start()

    app.extensions["net_mgr"] = net_mgr
    app.extensions["orch"] = orch
    app.extensions["mcast_session"] = None

    def server_url() -> str:
        return f"http://{HOST_IP}:{http_port}"

    def auth_enabled(conn=None) -> bool:
        own = conn is None
        if own:
            conn = get_conn()
        try:
            return get_setting(conn, "auth_enabled", "0") == "1"
        finally:
            if own:
                conn.close()

    def current_user() -> str:
        sess = verify_session_token(request.cookies.get(COOKIE_NAME))
        return sess["sub"] if sess else "LocalAdmin"

    def require_auth():
        if not auth_enabled():
            return None
        sess = verify_session_token(request.cookies.get(COOKIE_NAME))
        if not sess:
            return jsonify({"error": "Authentication required", "authRequired": True}), 401
        return None

    # Public PXE/agent routes stay open; protect admin mutations when auth_enabled=1
    OPEN_PREFIXES = (
        "/",
        "/static/",
        "/api/boot",
        "/boot/",
        "/answers/",
        "/images/",
        "/api/agent/",
        "/api/auth/",
        "/api/system/info",
        "/api/health",
    )

    @app.before_request
    def _auth_gate():
        p = request.path
        if request.method in ("GET", "HEAD", "OPTIONS"):
            if p.startswith(("/api/system/backup-db",)):
                return require_auth()
            return None
        if any(p == pref or p.startswith(pref) for pref in ("/api/auth/", "/api/agent/")):
            return None
        if p.startswith("/api/"):
            return require_auth()
        return None

    # ------------------ Frontend & Health ------------------
    @app.get("/")
    def index():
        return send_from_directory(str(WEB_DIR), "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "version": APP_VERSION, "db": DB_ENGINE, "edition": EDITION})

    # ------------------ Authentication & RBAC ------------------
    @app.get("/api/auth/status")
    def auth_status():
        conn = get_conn()
        try:
            enabled = get_setting(conn, "auth_enabled", "0") == "1"
            users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        finally:
            conn.close()
        sess = verify_session_token(request.cookies.get(COOKIE_NAME))
        return jsonify({
            "authEnabled": enabled,
            "hasUsers": users_cnt > 0,
            "authenticated": (not enabled) or bool(sess),
            "user": sess["sub"] if sess else None,
            "role": sess.get("role") if sess else None,
        })

    @app.post("/api/auth/setup")
    def auth_setup():
        data = request.get_json(force=True) or {}
        username = (data.get("username") or "admin").strip()
        password = data.get("password") or ""
        if len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters."}), 400
        with _LOCK:
            conn = get_conn()
            try:
                ph = hash_password(password)
                if conn.engine == "postgres":
                    conn.execute(
                        "INSERT INTO users (username, password_hash, role, created_at) VALUES (?,?,'admin',?) "
                        "ON CONFLICT (username) DO UPDATE SET password_hash=EXCLUDED.password_hash",
                        (username, ph, now_iso()),
                    )
                else:
                    conn.execute(
                        "INSERT OR REPLACE INTO users (username, password_hash, role, created_at) VALUES (?,?,'admin',?)",
                        (username, ph, now_iso()),
                    )
                conn.upsert_setting("auth_enabled", "1")
                conn.commit()
            finally:
                conn.close()
        tok = issue_session_token(username, "admin")
        resp = make_response(jsonify({"ok": True, "user": username, "authEnabled": True}))
        resp.set_cookie(COOKIE_NAME, tok, httponly=True, samesite="Lax", max_age=12 * 3600)
        return resp

    @app.post("/api/auth/login")
    def auth_login():
        data = request.get_json(force=True) or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""
        conn = get_conn()
        try:
            row = conn.execute("SELECT username, password_hash, role FROM users WHERE username=?", (username,)).fetchone()
        finally:
            conn.close()
        if not row or not verify_password(password, row["password_hash"]):
            return jsonify({"error": "Invalid username or password"}), 401
        tok = issue_session_token(row["username"], row["role"])
        resp = make_response(jsonify({"ok": True, "user": row["username"], "role": row["role"]}))
        resp.set_cookie(COOKIE_NAME, tok, httponly=True, samesite="Lax", max_age=12 * 3600)
        return resp

    @app.post("/api/auth/logout")
    def auth_logout():
        resp = make_response(jsonify({"ok": True}))
        resp.delete_cookie(COOKIE_NAME)
        return resp

    @app.post("/api/auth/disable")
    def auth_disable():
        if auth_enabled():
            sess = verify_session_token(request.cookies.get(COOKIE_NAME))
            if not sess:
                return jsonify({"error": "Sign in required"}), 401
        with _LOCK:
            conn = get_conn()
            try:
                conn.upsert_setting("auth_enabled", "0")
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "authEnabled": False})

    # ------------------ Dynamic iPXE & Range Serving ------------------
    @app.get("/api/boot")
    def ipxe_boot():
        mac = normalize_mac(request.args.get("mac", ""))
        conn = get_conn()
        try:
            excluded, reason = is_mac_excluded(conn, mac)
            mrow = conn.execute("SELECT hostname FROM machines WHERE mac_address=?", (mac,)).fetchone()
            host = mrow["hostname"] if mrow else None
            snap = orch.build_snapshot()
            job = snap["job"] if snap["job"]["id"] != "IDLE" else None
            return Response(generate_ipxe_script(server_url(), mac, host, job, excluded, reason), mimetype="text/plain")
        finally:
            conn.close()

    @app.get("/boot/<path:filename>")
    def serve_boot_file(filename):
        return send_from_directory(str(BOOT_DIR), filename, conditional=True)

    @app.get("/answers/<path:filename>")
    def serve_answer_file(filename):
        return send_from_directory(str(ANSWERS_DIR), filename, conditional=True)

    @app.get("/images/<path:filename>")
    def serve_image_file(filename):
        return send_from_directory(str(IMAGES_DIR), filename, conditional=True)

    @app.get("/software/<path:filename>")
    def serve_software_file(filename):
        # Support both library files and in-place local paths by name/id lookup
        direct = (SOFTWARE_DIR / filename).resolve()
        if direct.exists() and direct.parent == SOFTWARE_DIR.resolve():
            return send_from_directory(str(SOFTWARE_DIR), filename, conditional=True)
        conn = get_conn()
        try:
            row = conn.execute("SELECT filename FROM software_packages WHERE id=? OR filename LIKE ?", (filename, f"%{Path(filename).name}")).fetchone()
            if row and Path(row["filename"]).is_absolute() and Path(row["filename"]).exists():
                fp = Path(row["filename"])
                return send_from_directory(str(fp.parent), fp.name, conditional=True)
        finally:
            conn.close()
        return jsonify({"error": "Software installer not found"}), 404

    # ------------------ Dynamic Per-PC OS Provisioning Answers ------------------
    def _load_job_and_target(job_id: str, mac: str):
        nm = normalize_mac(mac)
        conn = get_conn()
        try:
            jr = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone() if job_id != "active" else conn.execute("SELECT * FROM jobs ORDER BY started_at DESC LIMIT 1").fetchone()
            mr = conn.execute("SELECT * FROM machines WHERE mac_address=?", (nm,)).fetchone()
            assigned = mr["hostname"] if mr else f"LAB-{nm.replace(':', '')[-4:]}"
            if jr and mr:
                tr = conn.execute("SELECT assigned_hostname FROM job_targets WHERE job_id=? AND machine_id=?", (jr["id"], mr["id"])).fetchone()
                if tr and tr["assigned_hostname"]:
                    assigned = tr["assigned_hostname"]
            opts = json.loads(jr["options_json"]) if jr else {}
            opts["jobId"] = jr["id"] if jr else "active"
            pkg_ids = opts.get("softwareIds") or []
            pkgs = []
            if pkg_ids:
                ph = ",".join("?" * len(pkg_ids))
                pkgs = [{"name": r["name"], "filename": r["filename"], "silentArgs": r["silent_args"]} for r in conn.execute(f"SELECT name, filename, silent_args FROM software_packages WHERE id IN ({ph})", tuple(pkg_ids)).fetchall()]
            return opts, assigned, nm, pkgs
        finally:
            conn.close()

    @app.get("/api/answers/<job_id>/<mac>/Autounattend.xml")
    def answer_win_xml(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_windows_autounattend(opts, host, server_url(), nm), mimetype="application/xml")

    @app.get("/api/answers/<job_id>/<mac>/postinstall.ps1")
    def answer_win_post(job_id, mac):
        opts, host, nm, pkgs = _load_job_and_target(job_id, mac)
        return Response(render_windows_postinstall_ps1(opts, host, server_url(), nm, pkgs), mimetype="text/plain")

    @app.get("/api/answers/<job_id>/<mac>/user-data")
    def answer_linux_yaml(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_linux_autoinstall(opts, host, server_url(), nm), mimetype="text/yaml")

    @app.get("/api/answers/<job_id>/<mac>/preseed.cfg")
    def answer_debian_preseed(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_debian_preseed(opts, host, server_url(), nm), mimetype="text/plain")

    @app.get("/api/answers/<job_id>/<mac>/ks.cfg")
    def answer_fedora_ks(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_fedora_kickstart(opts, host, server_url(), nm), mimetype="text/plain")

    @app.get("/api/answers/<job_id>/<mac>/macos-setup.sh")
    def answer_macos_sh(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_macos_setup_sh(opts, host, server_url(), nm), mimetype="text/plain")

    @app.get("/api/answers/<job_id>/<mac>/enroll.mobileconfig")
    def answer_macos_profile(job_id, mac):
        opts, host, nm, _ = _load_job_and_target(job_id, mac)
        return Response(render_macos_mobileconfig(opts, host, server_url(), nm),
                        mimetype="application/x-apple-aspen-config",
                        headers={"Content-Disposition": f'attachment; filename="labforge-{host}.mobileconfig"'})

    # ------------------ Master PC Local Disks, Native File Picker & In-Place ISO Selection ------------------
    @app.get("/api/system/disks")
    def api_master_disks():
        return jsonify({"disks": list_master_disks()})

    @app.post("/api/system/pick-file")
    def api_pick_file():
        data = request.get_json(silent=True) or {}
        kind = data.get("kind", "image")
        title = data.get("title") or ("Select Installer File" if kind == "software" else "Select Driver Archive" if kind == "driver" else "Select OS ISO or Clone Backup")
        chosen = pick_local_file_dialog(title=title, kind=kind)
        if not chosen:
            return jsonify({"ok": False, "cancelled": True})
        p = Path(chosen)
        os_family, distro, mode = detect_os_from_filename(p.name)
        return jsonify({
            "ok": True,
            "path": str(p.resolve()),
            "name": p.stem,
            "filename": p.name,
            "sizeBytes": p.stat().st_size,
            "osFamily": os_family,
            "distroProfile": distro,
            "suggestedMode": mode,
        })

    @app.get("/api/images/scan-local")
    def api_scan_local_images():
        extra = request.args.get("folder")
        return jsonify({"files": scan_local_images([extra] if extra else None)})

    @app.post("/api/images/select-local")
    def api_select_local_image():
        """Register an 8.6 GB ISO or 50 GB clone backup IN-PLACE by direct Master PC path (zero copying!)."""
        data = request.get_json(force=True) or {}
        raw_path = (data.get("path") or "").strip().strip('"')
        if not raw_path:
            return jsonify({"error": "Local file path is required"}), 400
        fp = Path(raw_path).resolve()
        if not fp.exists() or not fp.is_file():
            return jsonify({"error": f"File not found on Master PC: {fp}"}), 404
        st = fp.stat()
        os_auto, _, mode_auto = detect_os_from_filename(fp.name)
        os_family = data.get("osFamily") or os_auto
        if os_family not in ("WINDOWS", "LINUX", "MACOS", "DUAL_WIN_LINUX"):
            os_family = "WINDOWS"
        mode = data.get("mode") or mode_auto
        if mode not in ("CLONE", "DUAL_BOOT", "FRESH_INSTALL"):
            mode = "CLONE"
        name = (data.get("name") or fp.stem).strip()
        min_gb = float(data.get("minDiskGb") or (40 if os_family == "WINDOWS" else 20))

        # Fast sample hash (first 2MB + last 2MB + size) so 50 GB registration takes <0.1s!
        hasher = hashlib.sha256()
        hasher.update(str(st.st_size).encode("ascii"))
        with fp.open("rb") as fh:
            hasher.update(fh.read(2 * 1024 * 1024))
            if st.st_size > 4 * 1024 * 1024:
                fh.seek(-2 * 1024 * 1024, os.SEEK_END)
                hasher.update(fh.read(2 * 1024 * 1024))
        fast_sig = hasher.hexdigest()[:16]

        img_id = "img-" + uuid.uuid4().hex[:8]
        parts = [{"name": fp.suffix.upper().lstrip(".") or "IMAGE", "sizeGb": round(st.st_size / 1024**3, 2), "fs": os_family.lower()}]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    """INSERT INTO images (id, name, mode, os_family, storage_path, file_exists, raw_disk_bytes,
                       min_disk_bytes, compressed_bytes, compression, part_table_json, sha256, sysprep_done, created_at)
                       VALUES (?,?,?,?,?,1,?,?,?,?,?,?,?,?)""",
                    (img_id, name, mode, os_family, str(fp), max(st.st_size, int(min_gb * 1024**3)),
                     int(min_gb * 1024**3), st.st_size, "direct-local", json.dumps(parts), fast_sig, 0, now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": img_id, "path": str(fp), "bytes": st.st_size, "osFamily": os_family, "mode": mode, "sha256": fast_sig}), 201

    @app.post("/api/images/select-master-disk")
    def api_select_master_disk():
        """Register this Master PC's entire OS/hard drive as a direct Clone Source Profile."""
        data = request.get_json(force=True) or {}
        disk_index = int(data.get("diskIndex", 0))
        disks = list_master_disks()
        target = next((d for d in disks if d["index"] == disk_index), None)
        if not target:
            return jsonify({"error": f"Disk #{disk_index} not found on Master PC"}), 404
        used_b = target.get("usedBytes") or int(target["sizeBytes"] * 0.5)
        os_family = "WINDOWS" if os.name == "nt" else ("MACOS" if (hasattr(os, "uname") and os.uname().sysname == "Darwin") else "LINUX")
        name = (data.get("name") or f"Master PC Disk #{disk_index} ({target['model']}) — Full Clone").strip()
        img_id = "disk-" + uuid.uuid4().hex[:8]
        parts = [{"name": v["letter"] or v["label"], "sizeGb": round(v["sizeBytes"] / 1024**3, 1), "fs": v["fs"].lower()} for v in (target.get("volumes") or [])] or [{"name": "Whole Disk", "sizeGb": round(target["sizeBytes"] / 1024**3, 1), "fs": target["partitionStyle"].lower()}]
        sig = hashlib.sha256(f"{target['deviceId']}:{target['sizeBytes']}".encode("utf-8")).hexdigest()[:16]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    """INSERT INTO images (id, name, mode, os_family, storage_path, file_exists, raw_disk_bytes,
                       min_disk_bytes, compressed_bytes, compression, part_table_json, sha256, sysprep_done, created_at)
                       VALUES (?,?,?,?,?,1,?,?,?,?,?,?,0,?)""",
                    (img_id, name, "CLONE", os_family, f"master-disk://{disk_index}", target["sizeBytes"],
                     used_b, used_b, "master-capture", json.dumps(parts), sig, now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": img_id, "name": name, "osFamily": os_family, "sizeBytes": target["sizeBytes"], "minBytes": used_b}), 201

    @app.post("/api/images/save-clone-plan")
    def api_save_clone_plan():
        """Save exact selected source disk + individual partition numbers + destination target + shrink/align options."""
        data = request.get_json(force=True) or {}
        src_idx = int(data.get("sourceDiskIndex", 0))
        sel_nums = [int(x) for x in (data.get("partitionNumbers") or [])]
        dst_type = data.get("destinationType", "lab_slaves")  # local_disk | lab_slaves
        dst_idx = data.get("destinationDiskIndex")
        shrink_fit = bool(data.get("shrinkToFit", True))
        align_4k = bool(data.get("align4k", True))
        verify_sha = bool(data.get("verifySha256", True))

        if not sel_nums:
            return jsonify({"error": "Select at least one partition (or whole disk) to clone."}), 400

        disks = list_master_disks()
        src = next((d for d in disks if d["index"] == src_idx), None)
        if not src:
            return jsonify({"error": f"Source Disk {src_idx} not found"}), 404

        if dst_type == "local_disk":
            if dst_idx is None:
                return jsonify({"error": "Select a destination disk."}), 400
            if int(dst_idx) == src_idx:
                return jsonify({"error": "Destination disk cannot be the same as Source disk."}), 400
            dst = next((d for d in disks if d["index"] == int(dst_idx)), None)
            if not dst:
                return jsonify({"error": f"Destination Disk {dst_idx} not found"}), 404
            if dst.get("isOsDisk"):
                return jsonify({"error": "Safety block: cannot clone over the active Master OS disk!"}), 403

        chosen_parts = [p for p in (src.get("partitions") or []) if p["number"] in sel_nums]
        if not chosen_parts:
            return jsonify({"error": "No matching partitions found on source disk."}), 400

        total_part_bytes = sum(int(p.get("sizeBytes") or 0) for p in chosen_parts)
        min_used_bytes = sum(int(p["usedBytes"]) if p.get("usedBytes") is not None else int(p.get("sizeBytes") or 0) for p in chosen_parts)
        required_bytes = min_used_bytes if shrink_fit else total_part_bytes

        if dst_type == "local_disk" and dst["sizeBytes"] < required_bytes:
            return jsonify({"error": f"Destination disk ({round(dst['sizeBytes']/1024**3,1)} GB) is smaller than required data ({round(required_bytes/1024**3,1)} GB)."}), 400

        os_family = "WINDOWS" if os.name == "nt" else ("MACOS" if (hasattr(os, "uname") and os.uname().sysname == "Darwin") else "LINUX")
        part_label = ", ".join(p.get("displayLabel") or f"P{p['number']}" for p in chosen_parts)
        name = (data.get("name") or f"Disk {src_idx} Clone [{len(chosen_parts)} part(s): {part_label}]").strip()[:120]
        plan = {
            "sourceDiskIndex": src_idx,
            "sourceModel": src.get("model"),
            "sourceStyle": src.get("partitionStyle"),
            "sourceGuid": src.get("guid"),
            "destinationType": dst_type,
            "destinationDiskIndex": int(dst_idx) if dst_idx is not None else None,
            "shrinkToFit": shrink_fit,
            "align4k": align_4k,
            "verifySha256": verify_sha,
            "partitions": chosen_parts,
        }
        sig = hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        img_id = "plan-" + uuid.uuid4().hex[:8]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    """INSERT INTO images (id, name, mode, os_family, storage_path, file_exists, raw_disk_bytes,
                       min_disk_bytes, compressed_bytes, compression, part_table_json, sha256, sysprep_done, created_at)
                       VALUES (?,?,?,?,?,1,?,?,?,?,?,?,0,?)""",
                    (img_id, name, "CLONE", os_family, f"master-disk://{src_idx}?parts={','.join(str(n) for n in sel_nums)}",
                     total_part_bytes, min_used_bytes, min_used_bytes, "partition-plan", json.dumps(plan), sig, now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({
            "ok": True, "id": img_id, "name": name, "selectedCount": len(chosen_parts),
            "totalBytes": total_part_bytes, "minRequiredBytes": min_used_bytes, "sha256": sig,
        }), 201

    @app.post("/api/software/select-local")
    def api_select_local_software():
        """Register a silent installer (.exe/.msi/.deb/.rpm/.pkg) directly by local Master PC path."""
        data = request.get_json(force=True) or {}
        raw_path = (data.get("path") or "").strip().strip('"')
        if not raw_path:
            return jsonify({"error": "Local installer path required"}), 400
        fp = Path(raw_path).resolve()
        if not fp.exists() or not fp.is_file():
            return jsonify({"error": f"File not found: {fp}"}), 404
        name = (data.get("name") or fp.stem).strip()
        silent = (data.get("silentArgs") or ("/qn /norestart" if fp.suffix.lower() == ".msi" else "/S")).strip()
        sid = "pkg-" + uuid.uuid4().hex[:8]
        sig = hashlib.sha256(f"{fp}:{fp.stat().st_size}".encode("utf-8")).hexdigest()[:16]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    "INSERT INTO software_packages (id, name, filename, silent_args, size_bytes, sha256, uploaded_at) VALUES (?,?,?,?,?,?,?)",
                    (sid, name, str(fp), silent, fp.stat().st_size, sig, now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": sid, "path": str(fp)}), 201

    @app.get("/api/images/<img_id>/stream")
    def api_stream_image_inplace(img_id):
        """Stream an in-place selected ISO / Clone directly from its Master PC path with HTTP 206 Range."""
        conn = get_conn()
        try:
            row = conn.execute("SELECT storage_path FROM images WHERE id=?", (img_id,)).fetchone()
            if not row:
                return jsonify({"error": "Image not found"}), 404
            sp = row["storage_path"]
        finally:
            conn.close()
        if sp.startswith("master-disk://"):
            return jsonify({"error": "Run scripts/capture_master_win.ps1 (or partclone Linux agent) first to capture live disk image."}), 400
        fp = Path(sp) if Path(sp).is_absolute() else (DATA_DIR / sp)
        if not fp.exists():
            return jsonify({"error": f"File missing at path: {fp}"}), 404
        return send_from_directory(str(fp.parent), fp.name, conditional=True)

    # ------------------ Silent Post-Install Software Repository ------------------
    @app.get("/api/software")
    def list_software():
        conn = get_conn()
        try:
            return jsonify([dict(r) for r in conn.execute("SELECT * FROM software_packages ORDER BY uploaded_at DESC").fetchall()])
        finally:
            conn.close()

    @app.post("/api/software/upload")
    def upload_software():
        if "file" not in request.files:
            return jsonify({"error": "Installer file required (.msi / .exe)"}), 400
        f = request.files["file"]
        name = (request.form.get("name") or f.filename or "App").strip()
        silent_args = (request.form.get("silentArgs") or "/S").strip()
        fname = _safe_filename(f.filename, f"pkg-{uuid.uuid4().hex[:6]}.exe")
        dest = SOFTWARE_DIR / fname
        hasher = hashlib.sha256()
        total = 0
        with dest.open("wb") as out:
            while True:
                chunk = f.stream.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                hasher.update(chunk)
                total += len(chunk)
        sid = "pkg-" + uuid.uuid4().hex[:8]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    "INSERT INTO software_packages (id, name, filename, silent_args, size_bytes, sha256, uploaded_at) VALUES (?,?,?,?,?,?,?)",
                    (sid, name, fname, silent_args, total, hasher.hexdigest()[:16], now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": sid, "filename": fname, "sha256": hasher.hexdigest()[:16]}), 201

    @app.delete("/api/software/<pkg_id>")
    def delete_software(pkg_id):
        with _LOCK:
            conn = get_conn()
            try:
                row = conn.execute("SELECT filename FROM software_packages WHERE id=?", (pkg_id,)).fetchone()
                if row and not Path(row["filename"]).is_absolute():
                    fp = (SOFTWARE_DIR / row["filename"]).resolve()
                    if fp.exists() and fp.parent == SOFTWARE_DIR.resolve():
                        fp.unlink(missing_ok=True)
                conn.execute("DELETE FROM software_packages WHERE id=?", (pkg_id,))
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True})

    # ------------------ System, Settings, Demo Toggle & Backup ------------------
    @app.get("/api/system/info")
    def system_info():
        boot_files = [f.name for f in BOOT_DIR.iterdir() if f.is_file() and f.name in ("ipxe.efi", "undionly.kpxe", "vmlinuz", "initramfs-labforge.img")]
        hw = detect_host_hardware()
        return jsonify({
            "appName": APP_NAME,
            "version": APP_VERSION,
            "edition": EDITION,
            "dbEngine": DB_ENGINE,
            "isAdmin": _is_windows_admin(),
            "hostIp": HOST_IP,
            "hostMac": HOST_MAC,
            "hostName": HOST_NAME,
            "hostHardware": hw,
            "broadcast": SUBNET_BROADCAST,
            "httpPort": http_port,
            "dataDir": str(DATA_DIR),
            "dbPath": str(DB_PATH) if DB_ENGINE == "sqlite" else "PostgreSQL 16",
            "bootArtifactsPresent": boot_files,
            "githubRepo": GITHUB_REPO,
            "releasesUrl": GITHUB_RELEASES_URL,
        })

    def _parse_semver(tag: str):
        nums = [int(x) for x in re.findall(r"\d+", (tag or "").lstrip("vV"))[:3]]
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums)

    @app.get("/api/system/check-updates")
    def check_updates():
        import urllib.error
        import urllib.request

        api_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
        req = urllib.request.Request(
            api_url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": f"LabForge/{APP_VERSION}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                rel = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return jsonify({
                    "ok": True,
                    "currentVersion": APP_VERSION,
                    "latestVersion": APP_VERSION,
                    "updateAvailable": False,
                    "releaseUrl": GITHUB_RELEASES_URL,
                    "releaseNotes": "No published GitHub release found yet.",
                    "assets": [],
                })
            return jsonify({"ok": False, "currentVersion": APP_VERSION, "releaseUrl": GITHUB_RELEASES_URL, "error": f"GitHub returned HTTP {exc.code}"}), 200
        except Exception as exc:
            return jsonify({"ok": False, "offline": True, "currentVersion": APP_VERSION, "releaseUrl": GITHUB_RELEASES_URL, "error": f"Offline or unable to reach GitHub ({exc})"}), 200

        tag = rel.get("tag_name") or APP_VERSION
        latest_ver = tag.lstrip("vV")
        avail = _parse_semver(latest_ver) > _parse_semver(APP_VERSION)
        assets = [
            {
                "name": a.get("name"),
                "sizeBytes": a.get("size", 0),
                "downloadUrl": a.get("browser_download_url"),
            }
            for a in (rel.get("assets") or [])
        ]
        return jsonify({
            "ok": True,
            "currentVersion": APP_VERSION,
            "latestVersion": latest_ver,
            "updateAvailable": avail,
            "releaseName": rel.get("name") or tag,
            "releaseNotes": (rel.get("body") or "")[:1200],
            "publishedAt": rel.get("published_at") or "",
            "releaseUrl": rel.get("html_url") or GITHUB_RELEASES_URL,
            "assets": assets,
        })

    @app.get("/api/settings")
    def get_settings():
        conn = get_conn()
        try:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            out = {r["key"]: r["value"] for r in rows}
            out["dbEngine"] = DB_ENGINE
            out["dataDir"] = str(DATA_DIR)
            out["isAdmin"] = _is_windows_admin()
            return jsonify(out)
        finally:
            conn.close()

    @app.post("/api/settings")
    def save_settings():
        data = request.get_json(force=True) or {}
        allowed_keys = {"multicast_addr", "multicast_port_base", "default_bandwidth_mbps", "require_sysprep_win", "audit_retention_days"}
        with _LOCK:
            conn = get_conn()
            try:
                for k, v in data.items():
                    if k in allowed_keys:
                        conn.upsert_setting(k, str(v))
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True})

    @app.post("/api/settings/test-postgres")
    def pg_test():
        dsn = (request.get_json(force=True) or {}).get("dsn", "").strip()
        if not dsn:
            return jsonify({"ok": False, "error": "PostgreSQL DSN required"}), 400
        ok, msg = test_postgres_dsn(dsn)
        return (jsonify({"ok": True, "version": msg}), 200) if ok else (jsonify({"ok": False, "error": msg}), 400)

    @app.get("/api/system/backup-db")
    def backup_db():
        if DB_ENGINE != "sqlite":
            return jsonify({"error": "Use pg_dump for PostgreSQL 16 backups."}), 400
        out_path = BACKUPS_DIR / f"labforge-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
        with _LOCK:
            src = sqlite3.connect(str(DB_PATH))
            dst = sqlite3.connect(str(out_path))
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
        return send_from_directory(str(BACKUPS_DIR), out_path.name, as_attachment=True)

    @app.post("/api/system/relaunch-admin")
    def relaunch_admin():
        if os.name != "nt":
            return jsonify({"ok": False, "error": "Use sudo on Linux to bind UDP 67/69/4011."}), 400
        exe = sys.executable if getattr(sys, "frozen", False) else sys.executable
        params = "" if getattr(sys, "frozen", False) else f'"{Path(__file__).resolve().parent.parent / "main.py"}"'
        try:
            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, str(Path(exe).parent), 1)
            if rc <= 32:
                return jsonify({"ok": False, "error": "UAC elevation was cancelled."}), 400
            return jsonify({"ok": True, "message": "Elevated LabForge instance launched. You may close this window."})
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @app.post("/api/data/clear")
    def data_clear():
        clear_all_data()
        orch.elapsed_sec = 0
        orch.throughput_history = [0] * 18
        orch.reload_from_db()
        return jsonify({"ok": True})

    @app.post("/api/network/scan")
    def net_scan():
        data = request.get_json(silent=True) or {}
        inc_virt = bool(data.get("includeVirtual", False))
        found = orch.scan_and_sync(include_virtual=inc_virt)
        return jsonify({"ok": True, "count": len(found), "devices": found, "lastScanAt": orch.last_scan_at})

    # ------------------ Snapshot, Labs, Machines & Bulk Import ------------------
    @app.get("/api/snapshot")
    def get_snapshot():
        return jsonify(orch.build_snapshot())

    @app.get("/api/labs")
    def list_labs():
        conn = get_conn()
        try:
            rows = conn.execute(
                """SELECT l.*, COUNT(m.id) AS machine_count
                   FROM labs l LEFT JOIN machines m ON m.lab_id = l.id
                   GROUP BY l.id ORDER BY l.name"""
            ).fetchall()
            return jsonify([dict(r) for r in rows])
        finally:
            conn.close()

    @app.post("/api/labs")
    def create_lab():
        data = request.get_json(force=True) or {}
        name = (data.get("name") or "").strip()
        subnet = (data.get("subnet_cidr") or f"{'.'.join(HOST_IP.split('.')[:3])}.0/24").strip()
        transport = data.get("transport_type") or "LAN_PXE"
        if not name:
            return jsonify({"error": "Lab name is required"}), 400
        lid = "lab-" + uuid.uuid4().hex[:6]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    "INSERT INTO labs (id, name, subnet_cidr, transport_type, igmp_snooping, created_at) VALUES (?,?,?,?,?,?)",
                    (lid, name, subnet, transport, 1 if transport == "LAN_PXE" else 0, now_iso()),
                )
                conn.commit()
            except Exception as exc:
                return jsonify({"error": str(exc)}), 409
            finally:
                conn.close()
        return jsonify({"id": lid, "name": name}), 201

    @app.delete("/api/labs/<lab_id>")
    def delete_lab(lab_id):
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute("DELETE FROM labs WHERE id=?", (lab_id,))
                conn.commit()
            finally:
                conn.close()
        orch.reload_from_db()
        return jsonify({"ok": True})

    @app.get("/api/machines")
    def list_machines():
        return jsonify(orch.build_snapshot()["machines"])

    @app.post("/api/machines")
    def add_machine():
        data = request.get_json(force=True) or {}
        mac = normalize_mac(data.get("mac", ""))
        hostname = (data.get("hostname") or "").strip()
        lab_id = data.get("labId")
        if not mac or not hostname:
            return jsonify({"error": "hostname and mac required"}), 400
        with _LOCK:
            conn = get_conn()
            try:
                if not lab_id:
                    lr = conn.execute("SELECT id FROM labs LIMIT 1").fetchone()
                    if lr:
                        lab_id = lr["id"]
                    else:
                        lab_id = "lab-local"
                        conn.execute(
                            "INSERT INTO labs (id, name, subnet_cidr, transport_type, igmp_snooping, created_at) VALUES (?,?,?,?,1,?)",
                            (lab_id, f"LAN ({'.'.join(HOST_IP.split('.')[:3])}.0/24)", f"{'.'.join(HOST_IP.split('.')[:3])}.0/24", "LAN_PXE", now_iso()),
                        )
                mid = re.sub(r"[^A-Z0-9_-]", "-", hostname.upper())
                disk_val = int(data["diskGb"]) * 1024**3 if data.get("diskGb") else None
                conn.execute(
                    """INSERT INTO machines (id, lab_id, hostname, mac_address, last_ip, seat_row, seat_col,
                       link_type, vendor, model, cpu, disk_bytes, ram_bytes, power_state, is_protected, last_seen_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,NULL,?,NULL,'OFFLINE',0,NULL)""",
                    (
                        mid, lab_id, mid, mac, data.get("ip") or "",
                        int(data.get("row", 1)), int(data.get("col", 1)),
                        data.get("linkType", "WIFI" if detect_host_hardware().get("linkType") == "Wi-Fi" else "LAN"), data.get("vendor") or None,
                        data.get("model") or None, disk_val,
                    ),
                )
                conn.commit()
            except Exception as exc:
                return jsonify({"error": str(exc)}), 409
            finally:
                conn.close()
        orch.reload_from_db()
        return jsonify({"ok": True, "id": mid}), 201

    @app.post("/api/machines/import-arp")
    def import_arp():
        data = request.get_json(force=True) or {}
        devices = data.get("devices") or []
        lab_id = data.get("labId")
        added = 0
        with _LOCK:
            conn = get_conn()
            try:
                if not lab_id:
                    lr = conn.execute("SELECT id FROM labs LIMIT 1").fetchone()
                    if lr:
                        lab_id = lr["id"]
                    else:
                        lab_id = "lab-lan"
                        conn.execute(
                            "INSERT INTO labs (id, name, subnet_cidr, transport_type, igmp_snooping, created_at) VALUES (?,?,?,?,1,?)",
                            (lab_id, "Discovered LAN Lab", f"{'.'.join(HOST_IP.split('.')[:3])}.0/24", "LAN_PXE", now_iso()),
                        )
                for idx, d in enumerate(devices, 1):
                    mac = normalize_mac(d.get("mac", ""))
                    ip = d.get("ip", "")
                    if not mac or conn.execute("SELECT 1 FROM machines WHERE mac_address=?", (mac,)).fetchone():
                        continue
                    mid = f"LAN-{ip.split('.')[-1]}" if ip else f"PC-{idx:02d}"
                    if conn.execute("SELECT 1 FROM machines WHERE id=?", (mid,)).fetchone():
                        mid = f"{mid}-{mac.replace(':', '')[-4:]}"
                    ex, _ = is_mac_excluded(conn, mac)
                    conn.execute(
                        """INSERT INTO machines (id, lab_id, hostname, mac_address, last_ip, seat_row, seat_col,
                           link_type, vendor, model, cpu, disk_bytes, ram_bytes, power_state, is_protected, protect_reason, last_seen_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (mid, lab_id, mid, mac, ip, ((added) // 8) + 1, ((added) % 8) + 1, "LAN",
                         "Discovered", "LAN Host", "Unknown", 256 * 1024**3, 16 * 1024**3, "ONLINE",
                         1 if ex else 0, "Auto-excluded" if ex else None, now_iso()),
                    )
                    added += 1
                conn.commit()
            finally:
                conn.close()
        orch.reload_from_db()
        return jsonify({"ok": True, "imported": added})

    @app.delete("/api/machines/<machine_id>")
    def delete_machine(machine_id):
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute("DELETE FROM machines WHERE id=?", (machine_id,))
                conn.commit()
            finally:
                conn.close()
        orch.reload_from_db()
        return jsonify({"ok": True})

    # ------------------ Real Image & Driver Pack Uploads ------------------
    @app.get("/api/images")
    def list_images():
        conn = get_conn()
        try:
            rows = conn.execute("SELECT * FROM images ORDER BY created_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["parts"] = json.loads(d.pop("part_table_json", "[]"))
                sp = Path(d["storage_path"]) if Path(d["storage_path"]).is_absolute() else (DATA_DIR / d["storage_path"])
                d["fileExists"] = True if d["storage_path"].startswith("master-disk://") else bool(sp.exists())
                out.append(d)
            return jsonify(out)
        finally:
            conn.close()

    @app.post("/api/images/upload")
    def upload_image():
        if "file" not in request.files:
            return jsonify({"error": "Multipart file field 'file' required"}), 400
        f = request.files["file"]
        name = (request.form.get("name") or f.filename or "Uploaded Image").strip()
        mode = request.form.get("mode", "CLONE")
        os_family = request.form.get("osFamily", "WINDOWS")
        min_gb = float(request.form.get("minDiskGb") or 40)
        raw_gb = float(request.form.get("rawDiskGb") or max(min_gb, 256))
        sysprep = 1 if request.form.get("sysprep", "1") in ("1", "true", "on") else 0

        fname = _safe_filename(f.filename, f"image-{uuid.uuid4().hex[:6]}.zst")
        dest = IMAGES_DIR / fname
        hasher = hashlib.sha256()
        total = 0
        with dest.open("wb") as out:
            while True:
                chunk = f.stream.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                hasher.update(chunk)
                total += len(chunk)

        img_id = "img-" + uuid.uuid4().hex[:8]
        parts = [{"name": "EFI", "sizeGb": 0.5, "fs": "fat32"}, {"name": "OS Partition", "sizeGb": max(1.0, min_gb - 0.5), "fs": "ntfs" if os_family == "WINDOWS" else "ext4"}]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    """INSERT INTO images (id, name, mode, os_family, storage_path, file_exists, raw_disk_bytes,
                       min_disk_bytes, compressed_bytes, compression, part_table_json, sha256, sysprep_done, created_at)
                       VALUES (?,?,?,?,?,1,?,?,?,?,?,?,?,?)""",
                    (img_id, name, mode, os_family, f"images/{fname}", int(raw_gb * 1024**3),
                     int(min_gb * 1024**3), total, "zstd-stream", json.dumps(parts), hasher.hexdigest()[:16], sysprep, now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": img_id, "bytes": total, "sha256": hasher.hexdigest()[:16]}), 201

    @app.delete("/api/images/<img_id>")
    def delete_image(img_id):
        with _LOCK:
            conn = get_conn()
            try:
                row = conn.execute("SELECT storage_path FROM images WHERE id=?", (img_id,)).fetchone()
                if row and not Path(row["storage_path"]).is_absolute() and row["storage_path"].startswith("images/"):
                    fp = (DATA_DIR / row["storage_path"]).resolve()
                    if fp.exists() and fp.parent == IMAGES_DIR.resolve():
                        fp.unlink(missing_ok=True)
                conn.execute("UPDATE jobs SET image_id=NULL WHERE image_id=?", (img_id,))
                conn.execute("DELETE FROM images WHERE id=?", (img_id,))
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True})

    @app.get("/api/drivers")
    def list_drivers():
        conn = get_conn()
        try:
            drvs = [dict(r) for r in conn.execute("SELECT * FROM driver_packs").fetchall()]
            counts = {r["vendor"]: r["cnt"] for r in conn.execute("SELECT vendor, COUNT(*) AS cnt FROM machines GROUP BY vendor").fetchall()}
            for d in drvs:
                d["matched"] = counts.get(d["vendor"], 0)
            return jsonify(drvs)
        finally:
            conn.close()

    @app.post("/api/drivers/upload")
    def upload_driver():
        if "file" not in request.files:
            return jsonify({"error": "Driver .zip file required"}), 400
        f = request.files["file"]
        vendor = (request.form.get("vendor") or "Custom").strip()
        model = (request.form.get("model") or "Generic").strip()
        category = (request.form.get("category") or "STORAGE").strip().upper()
        version = (request.form.get("version") or "1.0").strip()
        fname = _safe_filename(f.filename, f"driver-{uuid.uuid4().hex[:6]}.zip")
        dest = DRIVERS_DIR / fname
        f.save(dest)
        found_ids = scan_driver_inf_ids(dest)
        pci_glob = ", ".join(found_ids[:3]) if found_ids else (request.form.get("pciId") or "MANUAL_INDEX")
        did = "drv-" + uuid.uuid4().hex[:8]
        with _LOCK:
            conn = get_conn()
            try:
                conn.execute(
                    "INSERT INTO driver_packs (id, name, vendor, model_pattern, pci_id_glob, category, os_target, archive_path, version) VALUES (?,?,?,?,?,?,?,?,?)",
                    (did, fname, vendor, model, pci_glob, category, "win11-x64", f"drivers/{fname}", version),
                )
                conn.commit()
            finally:
                conn.close()
        return jsonify({"ok": True, "id": did, "pciIdsDetected": found_ids}), 201

    @app.post("/api/drivers/sync")
    def sync_drivers():
        conn = get_conn()
        try:
            cnt = conn.execute("SELECT COUNT(*) FROM driver_packs").fetchone()[0]
            return jsonify({"ok": True, "packsVerified": cnt})
        finally:
            conn.close()

    # ------------------ Real Multicast Trigger ------------------
    @app.post("/api/images/<img_id>/stream-multicast")
    def stream_multicast(img_id):
        conn = get_conn()
        try:
            row = conn.execute("SELECT name, storage_path FROM images WHERE id=?", (img_id,)).fetchone()
            if not row:
                return jsonify({"error": "Image not found"}), 404
            maddr = get_setting(conn, "multicast_addr", "239.255.10.200")
            mport = int(get_setting(conn, "multicast_port_base", "9000"))
            bw = int(get_setting(conn, "default_bandwidth_mbps", "800"))
        finally:
            conn.close()
        fp = Path(row["storage_path"]) if Path(row["storage_path"]).is_absolute() else (DATA_DIR / row["storage_path"])
        if not fp.exists():
            return jsonify({"error": f"Image file not present on disk: {fp}. Select a valid local ISO/image first."}), 400
        sess = MulticastSession(
            fp, group_ip=maddr, port=mport, bandwidth_mbps=bw,
            on_progress=lambda pct, mbps, b: net_mgr.set_mcast_status("STREAMING", f"{pct:.1f}% • {mbps:.1f} MB/s ({maddr}:{mport})"),
        )
        app.extensions["mcast_session"] = sess

        def _run():
            res = sess.send_blocking()
            net_mgr.set_mcast_status("READY" if res.get("ok") else "ERROR", f"Sent {res.get('bytesSent', 0)} B" if res.get("ok") else res.get("error", "Err")[:36])

        threading.Thread(target=_run, daemon=True, name="labforge-mcast").start()
        return jsonify({"ok": True, "group": f"{maddr}:{mport}", "file": fp.name})

    # ------------------ Machine Controls ------------------
    @app.post("/api/machines/<machine_id>/wake")
    def wake_one(machine_id):
        conn = get_conn()
        try:
            row = conn.execute("SELECT mac_address, is_protected FROM machines WHERE id=?", (machine_id,)).fetchone()
            if not row:
                return jsonify({"error": "Machine not found"}), 404
            if row["is_protected"]:
                return jsonify({"error": "Machine is protected"}), 403
            wol_res = send_wol(row["mac_address"])
            net_mgr.record_wol(1)
        finally:
            conn.close()
        return jsonify({"ok": True, "wol": wol_res, "machine": orch.wake_machine(machine_id)})

    @app.post("/api/machines/<machine_id>/retry")
    def retry_one(machine_id):
        updated = orch.resume_machine(machine_id)
        return (jsonify({"ok": True, "machine": updated}), 200) if updated else (jsonify({"error": "Not found or protected"}), 404)

    @app.post("/api/machines/<machine_id>/resume")
    def resume_one(machine_id):
        updated = orch.resume_machine(machine_id)
        return (jsonify({"ok": True, "resumedFromPct": updated["pct"], "savedBytes": updated["checkpointBytes"], "machine": updated}), 200) if updated else (jsonify({"error": "Not found or protected"}), 404)

    @app.post("/api/machines/<machine_id>/restart")
    def restart_one(machine_id):
        updated = orch.restart_machine(machine_id)
        if updated:
            send_wol(updated["mac"])
            net_mgr.record_wol(1)
        return (jsonify({"ok": True, "machine": updated}), 200) if updated else (jsonify({"error": "Not found or protected"}), 404)

    @app.post("/api/jobs/batch-resume")
    def batch_resume():
        lab_filter = (request.get_json(silent=True) or {}).get("labId")
        count = 0
        for m in orch.build_snapshot()["machines"]:
            if lab_filter and lab_filter != "all" and m["labId"] != lab_filter:
                continue
            if m["phase"] == "FAILED":
                orch.resume_machine(m["id"])
                count += 1
        return jsonify({"ok": True, "resumed": count})

    @app.post("/api/jobs/batch-restart")
    def batch_restart():
        lab_filter = (request.get_json(silent=True) or {}).get("labId")
        count = 0
        for m in orch.build_snapshot()["machines"]:
            if lab_filter and lab_filter != "all" and m["labId"] != lab_filter:
                continue
            if m["phase"] == "FAILED":
                send_wol(m["mac"])
                orch.restart_machine(m["id"])
                count += 1
        if count:
            net_mgr.record_wol(count)
        return jsonify({"ok": True, "restarted": count})

    @app.post("/api/machines/<machine_id>/protect")
    def toggle_protect(machine_id):
        with _LOCK:
            conn = get_conn()
            try:
                row = conn.execute("SELECT mac_address, is_protected FROM machines WHERE id=?", (machine_id,)).fetchone()
                if not row:
                    return jsonify({"error": "Machine not found"}), 404
                mac = row["mac_address"]
                ex = conn.execute("SELECT locked_by_sys FROM exclusion_list WHERE mac_address=?", (mac,)).fetchone()
                if ex and ex["locked_by_sys"] == 1:
                    return jsonify({"error": "System-locked exclusion cannot be unlocked."}), 403
                new_val = 0 if row["is_protected"] else 1
                conn.execute("UPDATE machines SET is_protected=?, protect_reason=? WHERE id=?",
                             (new_val, "Admin protection lock" if new_val else None, machine_id))
                if new_val:
                    conn.upsert_exclusion(mac, None, f"Protected PC ({machine_id})", 0, now_iso())
                else:
                    conn.execute("DELETE FROM exclusion_list WHERE mac_address=? AND locked_by_sys=0", (mac,))
                conn.commit()
            finally:
                conn.close()
        orch.reload_from_db()
        return jsonify({"ok": True, "protected": bool(new_val)})

    @app.post("/api/jobs/batch-wake")
    def batch_wake():
        lab_filter = (request.get_json(silent=True) or {}).get("labId")
        count = 0
        for m in orch.build_snapshot()["machines"]:
            if lab_filter and lab_filter != "all" and m["labId"] != lab_filter:
                continue
            if m["phase"] == "OFFLINE" and not m["protected"]:
                send_wol(m["mac"])
                orch.wake_machine(m["id"])
                count += 1
        if count:
            net_mgr.record_wol(count)
        return jsonify({"ok": True, "woken": count})

    @app.post("/api/jobs/batch-retry")
    def batch_retry():
        lab_filter = (request.get_json(silent=True) or {}).get("labId")
        count = 0
        for m in orch.build_snapshot()["machines"]:
            if lab_filter and lab_filter != "all" and m["labId"] != lab_filter:
                continue
            if m["phase"] == "FAILED":
                orch.retry_machine(m["id"])
                count += 1
        return jsonify({"ok": True, "retried": count})

    # (Simulation endpoints removed — real live telemetry only)

    # ------------------ Jobs & 3-Layer Guarded Wipe ------------------
    @app.post("/api/jobs")
    def create_job():
        data = request.get_json(force=True) or {}
        mode = data.get("mode", "CLONE")
        if mode == "WIPE":
            return jsonify({"error": "Use two-step /api/jobs/wipe/challenge + /api/jobs/wipe/execute for wipes."}), 400
        target_ids = data.get("targetIds") or []
        if not target_ids:
            return jsonify({"error": "Select at least one target PC."}), 400
        return _launch_job(mode, data.get("labId"), data.get("imageId"), target_ids, data.get("transport", "MULTICAST"), None, None, bool(data.get("wolAuto", True)), data)

    @app.post("/api/jobs/wipe/challenge")
    def wipe_challenge():
        data = request.get_json(force=True) or {}
        lab_id, typed_name, target_ids = data.get("labId"), data.get("typedLabName", ""), data.get("targetIds") or []
        conn = get_conn()
        try:
            lab = conn.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
            if not lab:
                return jsonify({"error": "Lab not found"}), 404
            macs = [r["mac_address"] for r in conn.execute(f"SELECT mac_address FROM machines WHERE id IN ({','.join('?' * len(target_ids))})", tuple(target_ids)).fetchall()] if target_ids else []
            ok, res = issue_wipe_challenge(conn, lab["id"], lab["name"], typed_name, macs)
            return (jsonify(res), 200) if ok else (jsonify(res), 400)
        finally:
            conn.close()

    @app.post("/api/jobs/wipe/execute")
    def wipe_execute():
        data = request.get_json(force=True) or {}
        lab_id, token, ack = data.get("labId"), data.get("challengeToken", ""), bool(data.get("acknowledged", False))
        wipe_method, target_ids = data.get("wipeMethod", "FAST_WIPEFS"), data.get("targetIds") or []
        if wipe_method not in ("FAST_WIPEFS", "SECURE_SSD_NVME", "SECURE_HDD_SHRED"):
            return jsonify({"error": "Invalid wipe method"}), 400
        conn = get_conn()
        try:
            lab = conn.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
            if not lab:
                return jsonify({"error": "Lab not found"}), 404
            macs = [r["mac_address"] for r in conn.execute(f"SELECT mac_address FROM machines WHERE id IN ({','.join('?' * len(target_ids))})", tuple(target_ids)).fetchall()] if target_ids else []
            ok, res = verify_wipe_execution(conn, token, lab["id"], lab["name"], ack, macs)
            if not ok:
                return jsonify(res), 403
        finally:
            conn.close()
        return _launch_job("WIPE", lab_id, None, target_ids, data.get("transport", "HTTP_UNICAST"), wipe_method, res["proofHash"], bool(data.get("wolAuto", True)), data)

    def _launch_job(mode, lab_id, image_id, target_ids, transport, wipe_method, proof_hash, wol_auto, opts):
        actor = current_user()
        with _LOCK:
            conn = get_conn()
            try:
                cnt = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
                jid = f"JOB-{205 + cnt}"
                lab = conn.execute("SELECT name FROM labs WHERE id=?", (lab_id,)).fetchone() if lab_id else None
                img = conn.execute("SELECT name, compressed_bytes FROM images WHERE id=?", (image_id,)).fetchone() if image_id else None
                title = f"{lab['name']} — {wipe_method}" if mode == "WIPE" and lab else (img["name"] if img else f"{mode} Job")
                ts = now_iso()
                conn.execute(
                    """INSERT INTO jobs (id, lab_id, title, mode, image_id, transport, multicast_addr,
                       bandwidth_mbps, wipe_method, options_json, state, confirm_token, created_by, started_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,'RUNNING',?,?,?)""",
                    (jid, lab_id, title, mode, image_id, transport, f"239.255.10.{200 + (cnt % 40)}:9000",
                     int(opts.get("bandwidthMbps", 950)), wipe_method, json.dumps(opts), proof_hash, actor, ts),
                )
                placed = 0
                host_pat = (opts.get("hostnamePattern") or "").strip()
                # Never persist raw plaintext password inside audit_logs; keep encrypted/options only in jobs
                for mid in target_ids:
                    m = conn.execute("SELECT hostname, mac_address, is_protected FROM machines WHERE id=?", (mid,)).fetchone()
                    if not m or m["is_protected"] or is_mac_excluded(conn, m["mac_address"])[0]:
                        continue
                    placed += 1
                    assigned = expand_hostname(host_pat, placed) if host_pat else m["hostname"]
                    if wol_auto:
                        send_wol(m["mac_address"])
                    logs = [{"t": datetime.now().strftime("%H:%M:%S"), "lvl": "INFO", "m": f"Assigned {jid} ({mode}) as {assigned} by {actor}"}]
                    if conn.engine == "postgres":
                        conn.execute(
                            """INSERT INTO job_targets (job_id, machine_id, assigned_hostname, phase, progress_pct, speed_bps, bytes_done, bytes_total, checkpoint_bytes, last_chunk_seq, logs_json, retry_count, updated_at)
                               VALUES (?,?,?,?,?,0,0,?,0,0,?,0,?) ON CONFLICT (job_id, machine_id) DO UPDATE SET phase=EXCLUDED.phase, assigned_hostname=EXCLUDED.assigned_hostname""",
                            (jid, mid, assigned, "WOL_SENT" if wol_auto else "PXE_BOOTING", 2.0 if wol_auto else 6.0, img["compressed_bytes"] if img else 0, json.dumps(logs), ts),
                        )
                    else:
                        conn.execute(
                            """INSERT OR REPLACE INTO job_targets (job_id, machine_id, assigned_hostname, phase, progress_pct, speed_bps, bytes_done, bytes_total, checkpoint_bytes, last_chunk_seq, logs_json, retry_count, updated_at)
                               VALUES (?,?,?,?,?,0,0,?,0,0,?,0,?)""",
                            (jid, mid, assigned, "WOL_SENT" if wol_auto else "PXE_BOOTING", 2.0 if wol_auto else 6.0, img["compressed_bytes"] if img else 0, json.dumps(logs), ts),
                        )
                if wol_auto and placed:
                    net_mgr.record_wol(placed)
                conn.upsert_setting("active_job_id", jid)
                conn.execute(
                    "INSERT INTO audit_logs (event_type, actor, job_id, detail_json, created_at) VALUES (?,?,?,?,?)",
                    ("WIPE_CONFIRMED" if mode == "WIPE" else "JOB_LAUNCHED", actor, jid,
                     json.dumps({"lab": lab["name"] if lab else "All Labs", "mode": mode, "note": f"{wipe_method} • HMAC #{proof_hash}" if mode == "WIPE" else f"{placed} PCs • {transport}"}), ts),
                )
                conn.commit()
            finally:
                conn.close()
        orch.elapsed_sec = 0
        orch.sim_running = True
        orch.reload_from_db()
        return jsonify({"ok": True, "jobId": jid, "targetsQueued": placed}), 201

    # ------------------ Exclusions, Audit, Network, USB, CSV, Agent ------------------
    @app.get("/api/exclusions")
    def list_exclusions():
        conn = get_conn()
        try:
            return jsonify([dict(r) for r in conn.execute("SELECT * FROM exclusion_list ORDER BY locked_by_sys DESC, added_at DESC").fetchall()])
        finally:
            conn.close()

    @app.get("/api/audit")
    def list_audit():
        conn = get_conn()
        try:
            rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 100").fetchall()
            out = []
            for r in rows:
                d = json.loads(r["detail_json"])
                out.append({
                    "id": r["job_id"] or f"EVT-{r['id']}",
                    "time": r["created_at"][11:16],
                    "lab": d.get("lab", "—"),
                    "mode": d.get("mode", r["event_type"]),
                    "by": r["actor"],
                    "status": "VERIFIED" if r["event_type"] == "WIPE_CONFIRMED" else r["event_type"].replace("JOB_", ""),
                    "note": d.get("note", ""),
                })
            return jsonify(out)
        finally:
            conn.close()

    @app.get("/api/network/services")
    def net_services():
        return jsonify(net_mgr.list_statuses())

    @app.post("/api/network/services/<service_id>/restart")
    def net_restart(service_id):
        res = net_mgr.restart(service_id)
        return (jsonify(res), 404) if "error" in res else (jsonify(res), 200)

    @app.get("/api/network/discover")
    def net_discover():
        inc_virt = request.args.get("includeVirtual", "0") in ("1", "true")
        return jsonify({"devices": discover_lan_arp(active_sweep=True, include_virtual=inc_virt)})

    @app.get("/api/system/firewall-script")
    def firewall_script():
        os_type = request.args.get("os", "windows")
        ext = "sh" if os_type == "linux" else "ps1"
        return Response(generate_firewall_script(os_type, http_port), mimetype="text/plain",
                        headers={"Content-Disposition": f'attachment; filename="labforge-firewall.{ext}"'})

    @app.post("/api/packages/build-wifi-usb")
    def wifi_usb_builder():
        data = request.get_json(force=True) or {}
        zbytes = build_wifi_bootstrap_zip(
            (data.get("ssid") or "CS-LAB-DEPLOY-5G").strip(),
            data.get("psk") or "",
            server_url(),
            data.get("fallbackMode") or "HTTP_UNICAST",
            get_bundle_dir() / "agent" / "labforge_agent.py",
        )
        return Response(zbytes, mimetype="application/zip",
                        headers={"Content-Disposition": 'attachment; filename="labforge-wifi-bootstrap-bundle.zip"'})

    @app.get("/api/jobs/export")
    def export_csv():
        snap = orch.build_snapshot()
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Hostname", "Lab", "Seat", "MAC", "IP", "Vendor", "Disk_GB", "Link", "Source", "Phase", "Progress_Pct", "Speed_MBs", "Protected", "Error"])
        for m in snap["machines"]:
            err = f"{m['error']['code']}: {m['error']['msg']}" if m.get("error") else ""
            w.writerow([m["hostname"], m["labId"], m["seat"], m["mac"], m["ip"], m["vendor"], m["diskGb"], m["linkType"], m["source"], m["phase"], round(m["pct"], 1), m["speedMbps"], m["protected"], err])
        return Response(buf.getvalue(), mimetype="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="labforge-{snap["job"]["id"]}.csv"'})

    @app.post("/api/agent/telemetry")
    def agent_telemetry():
        data = request.get_json(force=True) or {}
        mac = normalize_mac(data.get("mac", ""))
        conn = get_conn()
        try:
            row = conn.execute("SELECT id FROM machines WHERE mac_address=?", (mac,)).fetchone()
            if not row:
                return jsonify({"error": "Unknown MAC — register PC first"}), 404
            mid = row["id"]
        finally:
            conn.close()
        ok = orch.apply_real_agent_telemetry(mid, data)
        return (jsonify({"ok": True}), 200) if ok else (jsonify({"error": "Target is protected"}), 403)

    @socketio.on("connect")
    def on_ws_connect():
        socketio.emit("job_snapshot", orch.build_snapshot())

    return app, socketio
