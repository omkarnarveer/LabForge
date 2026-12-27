"""Real-only v1.1 integration test suite (zero dummy data, OUI lookup, auto-purge migration, provisioning, resume/restart)."""
import io
import sqlite3
import zipfile
from server.app import create_app
from server.config import HOST_MAC
from server.db import clear_all_data, init_db
from server.network_services import build_proxydhcp_reply, detect_host_hardware, parse_dhcp_options
from server.oui import lookup_mac_info


def run_tests():
    # 1. Verify IEEE OUI lookup (never fabricates unknown vendors)
    v_virt, is_v = lookup_mac_info("00:15:5D:41:36:57")
    assert is_v and "Hyper-V" in v_virt
    v_gw, is_v2 = lookup_mac_info("14:55:B9:38:4A:80")
    assert not is_v2 and v_gw
    v_unk, is_v3 = lookup_mac_info("01:23:45:67:89:AB")  # non-local, unknown OUI
    assert not is_v3 and v_unk is None or v_unk == "Randomized Wi-Fi MAC"

    # 2. Verify real host hardware probe
    hw = detect_host_hardware()
    assert hw["ip"] and hw["mac"] and hw["ramTotalGb"] and hw["diskTotalGb"], f"Missing real host hw: {hw}"

    app, _ = create_app(http_port=18083)
    client = app.test_client()
    net_mgr = app.extensions["net_mgr"]
    orch = app.extensions["orch"]

    try:
        # 3. Verify clean zero-dummy startup & legacy purge
        clear_all_data()
        orch.reload_from_db()
        snap = client.get("/api/snapshot").get_json()
        assert snap["aggregate"]["total"] == 0 and snap["job"]["id"] == "NO-JOB"
        assert all(m["id"].startswith("LAB-") is False for m in snap["machines"])
        assert all(v == 0 for v in snap["throughputHistory"]), "Throughput must start at 0 MB/s (no fake spikes)"
        assert client.get("/api/demo/load").status_code == 404, "Demo endpoints must be completely removed"

        # 4. Verify scrypt auth gate
        assert client.post("/api/auth/setup", json={"username": "admin", "password": "LabPassword1!"}).status_code == 200
        assert client.post("/api/auth/logout").status_code == 200
        assert client.post("/api/labs", json={"name": "Blocked"}).status_code == 401
        assert client.post("/api/auth/login", json={"username": "admin", "password": "LabPassword1!"}).status_code == 200

        # 5. Lab/PC creation + honest NULL disk/RAM before agent check-in
        lr = client.post("/api/labs", json={"name": "Real Home Lab", "subnet_cidr": "192.168.1.0/24"})
        lab_id = lr.get_json()["id"]
        assert client.post("/api/machines", json={"hostname": "PC-01", "mac": "D4:5D:64:AA:BB:01", "labId": lab_id}).status_code == 201
        assert client.post("/api/machines", json={"hostname": "PC-02", "mac": "D4:5D:64:AA:BB:02", "labId": lab_id}).status_code == 201
        pcs = client.get("/api/machines").get_json()
        pc1 = next(m for m in pcs if m["id"] == "PC-01")
        assert pc1["diskGb"] is None and pc1["ramGb"] is None, "Must NOT invent fake disk/RAM before agent reports"

        # 6. Upload real image, driver ZIP (.INF PCI IDs) & silent software installer
        img_up = client.post("/api/images/upload", data={
            "name": "Test ISO", "mode": "FRESH_INSTALL", "osFamily": "WINDOWS", "minDiskGb": "40",
            "file": (io.BytesIO(b"TEST_PAYLOAD" * 32), "win11-test.iso"),
        }, content_type="multipart/form-data")
        assert img_up.status_code == 201
        img_id = img_up.get_json()["id"]

        dbuf = io.BytesIO()
        with zipfile.ZipFile(dbuf, "w") as zf:
            zf.writestr("net.inf", "PCI\\VEN_8086&DEV_1A1C\n")
        dbuf.seek(0)
        assert "VEN_8086&DEV_1A1C" in client.post("/api/drivers/upload", data={"vendor": "Intel", "category": "NETWORK", "file": (dbuf, "nic.zip")}, content_type="multipart/form-data").get_json()["pciIdsDetected"]

        sw_id = client.post("/api/software/upload", data={"name": "VS Code", "silentArgs": "/VERYSILENT", "file": (io.BytesIO(b"EXE"), "code.exe")}, content_type="multipart/form-data").get_json()["id"]

        # 7. Per-PC Autounattend / postinstall.ps1 / resume vs restart checkpoints
        jr = client.post("/api/jobs", json={
            "mode": "FRESH_INSTALL", "labId": lab_id, "imageId": img_id, "targetIds": ["PC-01", "PC-02"],
            "transport": "HTTP_UNICAST", "wolAuto": False, "hostnamePattern": "CS-{01}",
            "username": "Admin", "password": "Password1!", "partitionLayout": "os_plus_data", "dataPartGb": 100,
            "kmsServer": "kms.org.edu:1688", "activateOffice": True, "softwareIds": [sw_id],
        })
        jid = jr.get_json()["jobId"]
        assert "<ComputerName>CS-01</ComputerName>" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/Autounattend.xml").get_data(as_text=True)
        assert "<ComputerName>CS-02</ComputerName>" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:02/Autounattend.xml").get_data(as_text=True)
        assert "kms.org.edu:1688" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/postinstall.ps1").get_data(as_text=True)

        client.post("/api/agent/telemetry", json={"mac": "D4:5D:64:AA:BB:01", "phase": "FAILED", "progressPct": 58.2, "bytesDone": 5000000000, "lastChunkSeq": 3676470})
        res = client.post("/api/machines/PC-01/resume").get_json()
        assert res["resumedFromPct"] == 58.2 and res["savedBytes"] == 5000000000
        rst = client.post("/api/machines/PC-01/restart").get_json()
        assert rst["machine"]["pct"] == 0.0 and rst["machine"]["checkpointBytes"] == 0

        # 8. Test in-place local ISO selection (zero copy + original file NEVER deleted on remove),
        #    Master PC physical disks enumeration, OS auto-detection, and all-OS answer generators!
        import tempfile
        from pathlib import Path
        from server.os_catalog import detect_os_from_filename

        assert detect_os_from_filename("Win11_24H2_English_x64.iso")[0] == "WINDOWS"
        assert detect_os_from_filename("ubuntu-24.04-desktop-amd64.iso")[1] == "ubuntu-autoinstall"
        assert detect_os_from_filename("debian-12-amd64.iso")[1] == "debian-preseed"
        assert detect_os_from_filename("Fedora-Workstation-40.iso")[1] == "rhel-kickstart"
        assert detect_os_from_filename("macOS_Sonoma.ipsw")[0] == "MACOS"

        disks_res = client.get("/api/system/disks").get_json()
        assert len(disks_res["disks"]) >= 1, "Must detect real physical disks on Master PC"
        os_disk = next((d for d in disks_res["disks"] if d.get("isOsDisk")), disks_res["disks"][0])
        win_req_parts = [p["number"] for p in (os_disk.get("partitions") or []) if p.get("isWindowsRequired")]
        assert len(win_req_parts) >= 2, f"Expected real hidden EFI/MSR/C: partitions, got: {os_disk.get('partitions')}"

        # Test partition-level Clone Plan save + OS disk overwrite safety block
        assert client.post("/api/images/save-clone-plan", json={"sourceDiskIndex": os_disk["index"], "partitionNumbers": []}).status_code == 400
        assert client.post("/api/images/save-clone-plan", json={"sourceDiskIndex": os_disk["index"], "partitionNumbers": win_req_parts, "destinationType": "local_disk", "destinationDiskIndex": os_disk["index"]}).status_code == 400
        plan_res = client.post("/api/images/save-clone-plan", json={"sourceDiskIndex": os_disk["index"], "partitionNumbers": win_req_parts, "destinationType": "lab_slaves", "shrinkToFit": True})
        assert plan_res.status_code == 201 and plan_res.get_json()["selectedCount"] == len(win_req_parts)
        assert client.delete(f"/api/images/{plan_res.get_json()['id']}").status_code == 200

        with tempfile.NamedTemporaryFile(suffix="_Win11.iso", delete=False) as tf:
            tf.write(b"ISO_PLACEHOLDER_BYTES" * 100)
            iso_path = Path(tf.name)
        try:
            sel_res = client.post("/api/images/select-local", json={"path": str(iso_path)})
            assert sel_res.status_code == 201 and sel_res.get_json()["osFamily"] == "WINDOWS"
            sel_id = sel_res.get_json()["id"]
            # Stream in-place with HTTP Range 206
            rng = client.get(f"/api/images/{sel_id}/stream", headers={"Range": "bytes=0-15"})
            assert rng.status_code == 206 and len(rng.data) == 16
            rng.close()
            # Removing from LabForge MUST preserve user's original ISO on disk!
            assert client.delete(f"/api/images/{sel_id}").status_code == 200
            assert iso_path.exists(), "CRITICAL: Removing in-place ISO must NEVER delete original file!"
        finally:
            iso_path.unlink(missing_ok=True)

        # Register macOS image row & verify all-OS provisioning endpoints
        with tempfile.NamedTemporaryFile(suffix="_macOS.dmg", delete=False) as tfm:
            tfm.write(b"DMG_TEST")
            dmg_path = Path(tfm.name)
        try:
            mac_sel = client.post("/api/images/select-local", json={"path": str(dmg_path)})
            assert mac_sel.status_code == 201 and mac_sel.get_json()["osFamily"] == "MACOS"
            assert client.delete(f"/api/images/{mac_sel.get_json()['id']}").status_code == 200
        finally:
            dmg_path.unlink(missing_ok=True)

        assert "d-i netcfg/get_hostname string CS-01" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/preseed.cfg").get_data(as_text=True)
        assert "zerombr" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/ks.cfg").get_data(as_text=True)
        assert "scutil --set ComputerName" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/macos-setup.sh").get_data(as_text=True)
        assert "PayloadDisplayName" in client.get(f"/api/answers/{jid}/D4:5D:64:AA:BB:01/enroll.mobileconfig").get_data(as_text=True)

        # 9. RFC 2131 ProxyDHCP & 3-layer HMAC Wipe Guardrails
        pkt = bytearray(240)
        pkt[0], pkt[4:8], pkt[28:34], pkt[236:240] = 1, b"\x11\x22\x33\x44", bytes.fromhex("D45D64AABB01"), b"\x63\x82\x53\x63"
        pkt += bytes([53, 1, 1, 60, 9]) + b"PXEClient" + bytes([93, 2, 0, 7, 255])
        assert parse_dhcp_options(bytes(pkt)) == (1, "PXEClient", 7)
        assert b"ipxe.efi" in build_proxydhcp_reply(bytes(pkt), "192.168.1.6", "ipxe.efi")
        assert "PROTECTED" in client.get(f"/api/boot?mac={HOST_MAC}").get_data(as_text=True)
        assert client.post("/api/jobs/wipe/challenge", json={"labId": lab_id, "typedLabName": "wrong", "targetIds": ["PC-01"]}).status_code == 400
        tok = client.post("/api/jobs/wipe/challenge", json={"labId": lab_id, "typedLabName": "Real Home Lab", "targetIds": ["PC-01"]}).get_json()["challengeToken"]
        assert client.post("/api/jobs/wipe/execute", json={"labId": lab_id, "challengeToken": tok, "acknowledged": False, "targetIds": ["PC-01"]}).status_code == 403
        assert client.post("/api/jobs/wipe/execute", json={"labId": lab_id, "challengeToken": tok, "acknowledged": True, "wipeMethod": "FAST_WIPEFS", "targetIds": ["PC-01"], "wolAuto": False}).status_code == 201

        # 10. Check for Updates API contract (works cleanly online or offline)
        upd = client.get("/api/system/check-updates")
        assert upd.status_code == 200 and upd.get_json()["currentVersion"] == "1.0.0"

        assert client.delete(f"/api/software/{sw_id}").status_code == 200
        assert client.delete(f"/api/images/{img_id}").status_code == 200
        assert client.post("/api/auth/disable").status_code == 200
        clear_all_data()
        print("ALL 8 REAL-ONLY PRODUCTION TEST SUITES PASSED!")
    finally:
        net_mgr.stop_all()
        orch.stop()


if __name__ == "__main__":
    run_tests()
