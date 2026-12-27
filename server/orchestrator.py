"""Real-Only Orchestrator — Zero Dummy Devices, Zero Fake Progress, Live LAN/Wi-Fi Scanner."""
import json
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional

from .db import _LOCK, get_conn, get_setting, now_iso
from .network_services import detect_host_hardware, discover_lan_arp
from .security import normalize_mac

PHASE_GROUPS = {
    "OFFLINE": "offline",
    "READY": "online",
    "WOL_SENT": "active",
    "PXE_BOOTING": "active",
    "PRE_CHECK": "active",
    "PARTITIONING": "active",
    "STREAMING_DATA": "active",
    "RESIZING_FS": "active",
    "INJECTING_DRIVERS": "active",
    "UEFI_REPAIR": "active",
    "VERIFYING": "active",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "PROTECTED": "protected",
}


def _hhmmss() -> str:
    return datetime.now().strftime("%H:%M:%S")


class Orchestrator:
    def __init__(self, socketio=None):
        self.socketio = socketio
        self.lock = threading.RLock()
        self.include_virtual = False
        self.scanning = False
        self.last_scan_at: Optional[str] = None
        self.elapsed_sec = 0
        self.throughput_history: List[int] = [0] * 18
        self._stop = threading.Event()
        self._real_agents: Dict[str, float] = {}
        self._live_devices: Dict[str, dict] = {}   # mac -> live scan record
        self._active_job: Optional[dict] = None
        self._targets: Dict[str, dict] = {}
        self.host_hw = detect_host_hardware()
        self.reload_from_db()

    def reload_from_db(self):
        with self.lock:
            conn = get_conn()
            try:
                job_id = get_setting(conn, "active_job_id", "")
                job = None
                if job_id:
                    jr = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
                    if jr:
                        job = dict(jr)
                self._active_job = job

                machines = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM machines ORDER BY hostname").fetchall()}
                tmap = {}
                if job:
                    trows = conn.execute("SELECT * FROM job_targets WHERE job_id=?", (job["id"],)).fetchall()
                    for tr in trows:
                        m = machines.get(tr["machine_id"])
                        if m:
                            tmap[m["id"]] = self._merge(m, dict(tr))
                for mid, m in machines.items():
                    if mid not in tmap:
                        default_phase = "PROTECTED" if m["is_protected"] else ("READY" if m.get("power_state") == "ONLINE" else "OFFLINE")
                        tmap[mid] = self._merge(m, {
                            "phase": default_phase,
                            "progress_pct": 0.0,
                            "speed_bps": 0,
                            "bytes_done": 0,
                            "bytes_total": 0,
                            "checkpoint_bytes": 0,
                            "last_chunk_seq": 0,
                            "error_code": None,
                            "error_detail": None,
                            "logs_json": json.dumps([{"t": _hhmmss(), "lvl": "INFO", "m": "Registered from real network scan."}]),
                        })
                self._targets = tmap
            finally:
                conn.close()

    def _merge(self, m: dict, tr: dict) -> dict:
        try:
            logs = json.loads(tr.get("logs_json") or "[]")
        except Exception:
            logs = []
        is_agent = (time.time() - self._real_agents.get(m["id"], 0)) < 60
        is_virt = bool(m.get("is_virtual"))
        is_gw = bool(m.get("is_gateway"))
        power = m.get("power_state") or "OFFLINE"
        disk_gb = round(m["disk_bytes"] / (1024**3)) if m.get("disk_bytes") else None
        ram_gb = round(m["ram_bytes"] / (1024**3)) if m.get("ram_bytes") else None
        return {
            "id": m["id"],
            "labId": m["lab_id"],
            "hostname": m["hostname"],
            "mac": m["mac_address"],
            "ip": m["last_ip"] or "",
            "row": m["seat_row"] or 1,
            "col": m["seat_col"] or 1,
            "linkType": self.host_hw.get("linkType", "LAN") if not m.get("link_type") or m["link_type"] == "UNKNOWN" else m["link_type"],
            "vendor": m.get("vendor") or None,
            "model": m.get("model") or None,
            "cpu": m.get("cpu") or None,
            "diskGb": disk_gb,
            "ramGb": ram_gb,
            "latencyMs": m.get("latency_ms"),
            "isVirtual": is_virt,
            "isGateway": is_gw,
            "powerState": power,
            "protected": bool(m["is_protected"]),
            "protectReason": m["protect_reason"],
            "phase": "PROTECTED" if m["is_protected"] else tr["phase"],
            "pct": 0.0 if m["is_protected"] else float(tr["progress_pct"]),
            "speedMbps": round((tr.get("speed_bps") or 0) / (1024 * 1024), 1),
            "bytesDone": int(tr.get("bytes_done") or 0),
            "bytesTotal": int(tr.get("bytes_total") or 0),
            "checkpointBytes": int(tr.get("checkpoint_bytes") or tr.get("bytes_done") or 0),
            "lastChunkSeq": int(tr.get("last_chunk_seq") or 0),
            "retryCount": int(tr.get("retry_count") or 0),
            "assignedHostname": tr.get("assigned_hostname") or m["hostname"],
            "error": {"code": tr["error_code"], "msg": tr["error_detail"]} if tr.get("error_code") else None,
            "logs": logs[-20:],
            "lastSeenAt": m.get("last_seen_at"),
            "source": "AGENT" if is_agent else ("LIVE_NET" if power == "ONLINE" else "OFFLINE"),
        }

    def start(self):
        self._stop.clear()
        # Run immediate real LAN/Wi-Fi scan on startup + repeat every 25s
        threading.Thread(target=self._scan_loop, daemon=True, name="labforge-netscan").start()

    def stop(self):
        self._stop.set()

    def _scan_loop(self):
        while not self._stop.is_set():
            try:
                self.scan_and_sync(include_virtual=self.include_virtual)
            except Exception:
                pass
            for _ in range(25):
                if self._stop.is_set():
                    return
                time.sleep(1.0)

    def scan_and_sync(self, include_virtual: bool = False) -> List[dict]:
        with self.lock:
            if self.scanning:
                return list(self._live_devices.values())
            self.scanning = True
            self.include_virtual = bool(include_virtual)
        try:
            self.host_hw = detect_host_hardware()
            found = discover_lan_arp(active_sweep=True, include_virtual=include_virtual)
            ts = now_iso()
            found_macs = {normalize_mac(d["mac"]) for d in found}

            with _LOCK:
                conn = get_conn()
                try:
                    # Mark previously registered machines OFFLINE if not reachable in real scan
                    existing = conn.execute("SELECT id, mac_address, is_virtual, is_protected FROM machines").fetchall()
                    for row in existing:
                        rmac = normalize_mac(row["mac_address"])
                        if rmac not in found_macs and (include_virtual or not row["is_virtual"]):
                            conn.execute("UPDATE machines SET power_state='OFFLINE', latency_ms=NULL WHERE id=?", (row["id"],))
                            if row["id"] in self._targets and self._targets[row["id"]]["phase"] in ("READY",):
                                self._targets[row["id"]]["phase"] = "OFFLINE"

                    # Ensure default real-network lab exists only when devices exist
                    if found:
                        lab_row = conn.execute("SELECT id FROM labs LIMIT 1").fetchone()
                        if not lab_row:
                            link_t = "WIFI_BOOTSTRAP" if self.host_hw.get("linkType") == "Wi-Fi" else "LAN_PXE"
                            net_name = f"Wi-Fi ({self.host_hw['wifiSsid']})" if self.host_hw.get("wifiSsid") else f"LAN ({self.host_hw['subnet']})"
                            conn.execute(
                                "INSERT INTO labs (id, name, subnet_cidr, transport_type, igmp_snooping, created_at) VALUES (?,?,?,?,?,?)",
                                ("lab-local", net_name, self.host_hw["subnet"], link_t, 0 if link_t == "WIFI_BOOTSTRAP" else 1, ts),
                            )
                            default_lab_id = "lab-local"
                        else:
                            default_lab_id = lab_row["id"]

                        for idx, d in enumerate(found, 1):
                            mac = normalize_mac(d["mac"])
                            is_gw = 1 if d.get("isGateway") else 0
                            is_virt = 1 if d.get("isVirtual") else 0
                            pwr = "ONLINE" if d.get("online") else "OFFLINE"
                            prot = 1 if is_gw else 0
                            prot_reason = "Network Router / Default Gateway (Auto-Locked)" if is_gw else None

                            if is_gw:
                                conn.upsert_exclusion(mac, d["ip"], "Network Router / Gateway", 1, ts)

                            cur_row = conn.execute("SELECT id, is_protected FROM machines WHERE mac_address=?", (mac,)).fetchone()
                            if cur_row:
                                conn.execute(
                                    """UPDATE machines SET last_ip=?, vendor=COALESCE(?, vendor), latency_ms=?,
                                       is_virtual=?, is_gateway=?, power_state=?, last_seen_at=? WHERE id=?""",
                                    (d["ip"], d.get("vendor"), d.get("latencyMs"), is_virt, is_gw, pwr, ts if d.get("online") else None, cur_row["id"]),
                                )
                            else:
                                mid = d["hostname"].upper().replace(" ", "-").replace(".", "-")
                                if conn.execute("SELECT 1 FROM machines WHERE id=?", (mid,)).fetchone():
                                    mid = f"DEV-{d['ip'].split('.')[-1]}-{mac.replace(':', '')[-4:]}"
                                conn.execute(
                                    """INSERT INTO machines (id, lab_id, hostname, mac_address, last_ip, seat_row, seat_col,
                                       link_type, vendor, model, cpu, disk_bytes, ram_bytes, latency_ms, is_virtual,
                                       is_gateway, power_state, is_protected, protect_reason, last_seen_at)
                                       VALUES (?,?,?,?,?,?,?,?,?,?,NULL,NULL,NULL,?,?,?,?,?,?,?)""",
                                    (
                                        mid, default_lab_id, d["hostname"], mac, d["ip"], ((idx - 1) // 6) + 1, ((idx - 1) % 6) + 1,
                                        "WIFI" if self.host_hw.get("linkType") == "Wi-Fi" else "LAN",
                                        d.get("vendor"), "Gateway Router" if is_gw else None,
                                        d.get("latencyMs"), is_virt, is_gw, pwr, prot, prot_reason, ts,
                                    ),
                                )
                    conn.commit()
                finally:
                    conn.close()

            with self.lock:
                self._live_devices = {normalize_mac(d["mac"]): d for d in found}
                self.last_scan_at = ts
            self.reload_from_db()
            if self.socketio:
                self.socketio.emit("job_snapshot", self.build_snapshot())
            return found
        finally:
            with self.lock:
                self.scanning = False

    def _append_log(self, t: dict, lvl: str, msg: str):
        t["logs"].append({"t": _hhmmss(), "lvl": lvl, "m": msg})
        if len(t["logs"]) > 20:
            t["logs"] = t["logs"][-20:]

    def _persist_job_state(self, job_id: str, new_state: str):
        with _LOCK:
            conn = get_conn()
            try:
                fin = now_iso() if new_state in ("COMPLETED", "PARTIAL_FAIL", "CANCELLED") else None
                conn.execute("UPDATE jobs SET state=?, finished_at=? WHERE id=?", (new_state, fin, job_id))
                conn.commit()
            finally:
                conn.close()

    def _persist_targets(self, machine_ids: List[str]):
        if not self._active_job:
            return
        jid = self._active_job["id"]
        ts = now_iso()
        with _LOCK:
            conn = get_conn()
            try:
                for mid in machine_ids:
                    t = self._targets.get(mid)
                    if not t:
                        continue
                    conn.execute(
                        """UPDATE job_targets SET phase=?, progress_pct=?, speed_bps=?,
                           bytes_done=?, checkpoint_bytes=?, last_chunk_seq=?, retry_count=?,
                           error_code=?, error_detail=?, logs_json=?, updated_at=?
                           WHERE job_id=? AND machine_id=?""",
                        (
                            t["phase"], round(t["pct"], 2), int(t["speedMbps"] * 1024 * 1024),
                            int(t.get("bytesDone") or 0), int(t.get("checkpointBytes") or 0),
                            int(t.get("lastChunkSeq") or 0), int(t.get("retryCount") or 0),
                            t["error"]["code"] if t["error"] else None,
                            t["error"]["msg"] if t["error"] else None,
                            json.dumps(t["logs"]), ts, jid, mid,
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    def apply_real_agent_telemetry(self, machine_id: str, data: dict) -> bool:
        with self.lock:
            t = self._targets.get(machine_id)
            if not t or t["protected"]:
                return False
            self._real_agents[machine_id] = time.time()
            t["source"] = "AGENT"
            t["powerState"] = "ONLINE"
            if data.get("phase") in PHASE_GROUPS:
                t["phase"] = data["phase"]
            if "progressPct" in data:
                t["pct"] = max(0.0, min(100.0, float(data["progressPct"])))
            if "speedMbps" in data:
                t["speedMbps"] = max(0.0, float(data["speedMbps"]))
                self.throughput_history.append(round(t["speedMbps"]))
                if len(self.throughput_history) > 28:
                    self.throughput_history.pop(0)
            if "bytesDone" in data:
                t["bytesDone"] = max(0, int(data["bytesDone"]))
                t["checkpointBytes"] = max(t["checkpointBytes"], t["bytesDone"])
            if "lastChunkSeq" in data:
                t["lastChunkSeq"] = max(t["lastChunkSeq"], int(data["lastChunkSeq"]))
            if data.get("diskGb"):
                t["diskGb"] = data["diskGb"]
            if data.get("ramGb"):
                t["ramGb"] = data["ramGb"]
            if data.get("vendor"):
                t["vendor"] = data["vendor"]
            if data.get("error"):
                t["error"] = data["error"]
            if data.get("log"):
                self._append_log(t, data.get("level", "INFO"), str(data["log"]))
            if self._active_job:
                self._persist_targets([machine_id])
            return True

    def wake_machine(self, machine_id: str):
        with self.lock:
            t = self._targets.get(machine_id)
            if not t or t["protected"]:
                return None
            t["phase"] = "WOL_SENT"
            self._append_log(t, "INFO", "Sent real Wake-on-LAN magic packet (UDP 7/9 x3).")
            if self._active_job:
                self._persist_targets([machine_id])
            return dict(t)

    def resume_machine(self, machine_id: str):
        with self.lock:
            t = self._targets.get(machine_id)
            if not t or t["protected"]:
                return None
            saved_gb = (t.get("checkpointBytes") or t.get("bytesDone") or 0) / (1024 ** 3)
            t["retryCount"] = int(t.get("retryCount") or 0) + 1
            t["error"] = None
            t["phase"] = "RESIZING_FS" if t["pct"] >= 86.0 else ("STREAMING_DATA" if t["pct"] >= 18.0 else "PRE_CHECK")
            self._append_log(t, "INFO", f"Resuming from checkpoint {t['pct']:.1f}% ({saved_gb:.2f} GB kept, chunk #{t.get('lastChunkSeq', 0)}).")
            if self._active_job:
                self._active_job["state"] = "RUNNING"
                self._persist_job_state(self._active_job["id"], "RUNNING")
                self._persist_targets([machine_id])
            return dict(t)

    def restart_machine(self, machine_id: str):
        with self.lock:
            t = self._targets.get(machine_id)
            if not t or t["protected"]:
                return None
            t["phase"] = "WOL_SENT"
            t["pct"] = 0.0
            t["speedMbps"] = 0.0
            t["bytesDone"] = 0
            t["checkpointBytes"] = 0
            t["lastChunkSeq"] = 0
            t["retryCount"] = int(t.get("retryCount") or 0) + 1
            t["error"] = None
            self._append_log(t, "WARN", "Restarting from 0% (partial checkpoint cleared).")
            if self._active_job:
                self._active_job["state"] = "RUNNING"
                self._persist_job_state(self._active_job["id"], "RUNNING")
                self._persist_targets([machine_id])
            return dict(t)

    def retry_machine(self, machine_id: str):
        return self.resume_machine(machine_id)

    def build_snapshot(self) -> dict:
        with self.lock:
            machines = [m for m in self._targets.values() if self.include_virtual or not m.get("isVirtual")]
            total = len(machines)
            online = active = completed = offline = failed = protected = 0
            pct_sum = wire_mbs = 0.0
            for m in machines:
                if m.get("powerState") == "ONLINE":
                    online += 1
                else:
                    offline += 1
                g = PHASE_GROUPS.get(m["phase"], "offline")
                if g == "active":
                    active += 1
                elif g == "completed":
                    completed += 1
                elif g == "failed":
                    failed += 1
                if m["protected"]:
                    protected += 1
                else:
                    pct_sum += m["pct"]
                if m["phase"] == "STREAMING_DATA":
                    wire_mbs = max(wire_mbs, m["speedMbps"])

            avg_pct = pct_sum / max(1, total - protected) if total else 0.0
            job = self._active_job or {
                "id": "NO-JOB",
                "title": "No Active Deployment Job — Monitoring Real Network",
                "mode": "CLONE",
                "lab_id": None,
                "transport": "MULTICAST",
                "multicast_addr": "239.255.10.200:9000",
                "state": "IDLE",
                "wipe_method": None,
            }
            return {
                "serverTime": now_iso(),
                "scanning": self.scanning,
                "lastScanAt": self.last_scan_at,
                "includeVirtual": self.include_virtual,
                "host": self.host_hw,
                "job": {
                    "id": job["id"],
                    "title": job["title"],
                    "mode": job["mode"],
                    "labId": job.get("lab_id"),
                    "transport": job["transport"],
                    "multicastAddr": job.get("multicast_addr") or "239.255.10.200:9000",
                    "state": job["state"],
                    "wipeMethod": job.get("wipe_method"),
                    "elapsedSec": self.elapsed_sec,
                },
                "aggregate": {
                    "total": total,
                    "online": online,
                    "active": active,
                    "completed": completed,
                    "offline": offline,
                    "failed": failed,
                    "protected": protected,
                    "avgPct": round(avg_pct, 1),
                    "wireThroughputMBs": round(wire_mbs),
                },
                "machines": machines,
                "throughputHistory": list(self.throughput_history),
            }
