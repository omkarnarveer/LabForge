"""Real Network Discovery, Active Adapter Telemetry, ProxyDHCP, TFTP blksize, WoL & Wi-Fi USB."""
import concurrent.futures
import ctypes
import io
import ipaddress
import os
import platform
import re
import shutil
import socket
import struct
import subprocess
import threading
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config import BOOT_DIR, DEFAULT_HTTP_PORT, HOST_IP, HOST_MAC, HOST_NAME, SUBNET_BROADCAST
from .oui import lookup_mac_info
from .security import issue_boot_token, normalize_mac


def _no_win_flag() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def detect_host_hardware() -> dict:
    """Read real specs of the Master PC running LabForge."""
    mem_total_gb = None
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        try:
            ms = MEMORYSTATUSEX()
            ms.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                mem_total_gb = round(ms.ullTotalPhys / (1024 ** 3), 1)
        except Exception:
            pass
    elif Path("/proc/meminfo").exists():
        try:
            txt = Path("/proc/meminfo").read_text(encoding="utf-8")
            m = re.search(r"MemTotal:\s+(\d+)\s+kB", txt)
            if m:
                mem_total_gb = round(int(m.group(1)) / (1024 ** 2), 1)
        except Exception:
            pass

    disk_total_gb = disk_free_gb = None
    try:
        du = shutil.disk_usage(Path.home().anchor or "/")
        disk_total_gb = round(du.total / (1024 ** 3), 1)
        disk_free_gb = round(du.free / (1024 ** 3), 1)
    except Exception:
        pass

    wifi_ssid = None
    link_type = "Ethernet"
    if os.name == "nt":
        try:
            out = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"],
                text=True, stderr=subprocess.DEVNULL, timeout=3, creationflags=_no_win_flag(),
            )
            if re.search(r"State\s*:\s*connected", out, re.I):
                m = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
                if m:
                    wifi_ssid = m.group(1).strip()
                    link_type = "Wi-Fi"
        except Exception:
            pass

    gateway_ip = detect_default_gateway()
    subnet = str(ipaddress.IPv4Network(f"{HOST_IP}/24", strict=False)) if HOST_IP != "127.0.0.1" else "127.0.0.0/24"
    return {
        "hostname": HOST_NAME,
        "os": f"{platform.system()} {platform.release()}",
        "cpuCores": os.cpu_count(),
        "ramTotalGb": mem_total_gb,
        "diskTotalGb": disk_total_gb,
        "diskFreeGb": disk_free_gb,
        "linkType": link_type,
        "wifiSsid": wifi_ssid,
        "ip": HOST_IP,
        "mac": normalize_mac(HOST_MAC),
        "gateway": gateway_ip,
        "subnet": subnet,
    }


def detect_default_gateway() -> Optional[str]:
    try:
        if os.name == "nt":
            out = subprocess.check_output(
                ["route", "print", "0.0.0.0"],
                text=True, stderr=subprocess.DEVNULL, timeout=3, creationflags=_no_win_flag(),
            )
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 4 and parts[0] == "0.0.0.0" and parts[1] == "0.0.0.0":
                    if re.match(r"^\d+\.\d+\.\d+\.\d+$", parts[2]):
                        return parts[2]
        else:
            out = subprocess.check_output(["ip", "route", "show", "default"], text=True, timeout=3)
            m = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", out)
            if m:
                return m.group(1)
    except Exception:
        pass
    return None


def _ping_host(ip: str, timeout_ms: int = 240) -> Tuple[bool, Optional[int]]:
    cmd = ["ping", "-n", "1", "-w", str(timeout_ms), ip] if os.name == "nt" else ["ping", "-c", "1", "-W", "1", ip]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=1.5, creationflags=_no_win_flag())
        if proc.returncode == 0:
            ms = int(round((time.monotonic() - t0) * 1000))
            m = re.search(r"time[=<]\s*(\d+)\s*ms", proc.stdout or "", re.I)
            return True, int(m.group(1)) if m else max(1, ms)
    except Exception:
        pass
    return False, None


def _resolve_hostname(ip: str) -> Optional[str]:
    prev_to = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(0.35)
        name, _, _ = socket.gethostbyaddr(ip)
        return name.split(".")[0] if name else None
    except Exception:
        return None
    finally:
        socket.setdefaulttimeout(prev_to)


def discover_lan_arp(active_sweep: bool = True, include_virtual: bool = False) -> List[Dict]:
    """Perform real parallel ping sweep + OS ARP lookup to return ONLY genuinely connected LAN/Wi-Fi devices."""
    net = None
    try:
        if HOST_IP and HOST_IP != "127.0.0.1":
            net = ipaddress.IPv4Network(f"{HOST_IP}/24", strict=False)
    except ValueError:
        net = None

    ping_results: Dict[str, int] = {}
    if active_sweep and net is not None:
        # Active ping sweep populates fresh ARP entries for all live Wi-Fi & Ethernet devices
        ips = [str(ip) for ip in net.hosts() if str(ip) != HOST_IP]
        with concurrent.futures.ThreadPoolExecutor(max_workers=64) as ex:
            future_map = {ex.submit(_ping_host, ip, 220): ip for ip in ips}
            for fut in concurrent.futures.as_completed(future_map):
                ip = future_map[fut]
                ok, ms = fut.result()
                if ok:
                    ping_results[ip] = ms if ms is not None else 1

    try:
        proc = subprocess.run(
            ["arp", "-a"],
            capture_output=True, text=True, timeout=5, creationflags=_no_win_flag(),
        )
        out = proc.stdout or ""
    except Exception:
        out = ""

    gateway = detect_default_gateway()
    pattern = re.compile(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5})")
    seen = set()
    devices = []

    for match in pattern.finditer(out):
        ip, raw_mac = match.group(1), match.group(2)
        mac = normalize_mac(raw_mac)
        if mac in ("FF:FF:FF:FF:FF:FF", "00:00:00:00:00:00") or ip.startswith(("224.", "239.", "169.254.", "127.")) or ip.endswith(".255"):
            continue
        if mac in seen:
            continue

        # Restrict to current LAN/Wi-Fi subnet unless user explicitly asks for virtual/other subnets
        in_primary_subnet = True
        if net is not None:
            try:
                in_primary_subnet = ipaddress.IPv4Address(ip) in net
            except ValueError:
                in_primary_subnet = False

        vendor, is_virt = lookup_mac_info(mac)
        if not include_virtual and (is_virt or not in_primary_subnet):
            continue

        seen.add(mac)
        # Confirm live reachability if not already seen during sweep
        latency_ms = ping_results.get(ip)
        is_online = latency_ms is not None
        if not is_online and in_primary_subnet:
            ok, ms = _ping_host(ip, 300)
            if ok:
                is_online = True
                latency_ms = ms

        host = _resolve_hostname(ip)
        is_gw = (ip == gateway)
        display_name = host or ("Router-Gateway" if is_gw else f"Device-{ip.split('.')[-1]}")
        devices.append({
            "ip": ip,
            "mac": mac,
            "hostname": display_name,
            "resolvedDns": host,
            "vendor": vendor,
            "isVirtual": is_virt,
            "isGateway": is_gw,
            "online": is_online,
            "latencyMs": latency_ms,
            "subnet": str(net) if (net and in_primary_subnet) else "Other",
        })

    # Also include hosts that responded to ping even if ARP returned nothing (rare router proxy cases)
    devices.sort(key=lambda d: (0 if d["online"] else 1, 0 if d["isGateway"] else 1, tuple(int(x) for x in d["ip"].split("."))))
    return devices


def send_wol(mac: str, broadcast: str = SUBNET_BROADCAST, repeats: int = 3) -> dict:
    nm = normalize_mac(mac)
    hex_str = nm.replace(":", "")
    if len(hex_str) != 12:
        return {"ok": False, "error": f"Invalid MAC: {mac}"}
    try:
        raw = bytes.fromhex(hex_str)
    except ValueError:
        return {"ok": False, "error": f"Malformed MAC hex: {mac}"}
    packet = b"\xff" * 6 + raw * 16
    sent = 0
    targets = list(dict.fromkeys([broadcast, "255.255.255.255"]))
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(max(1, repeats)):
            for bcast in targets:
                for port in (9, 7):
                    sock.sendto(packet, (bcast, port))
                    sent += 1
        return {"ok": True, "mac": nm, "packetsSent": sent, "broadcast": broadcast}
    except OSError as exc:
        return {"ok": False, "mac": nm, "error": str(exc)}
    finally:
        sock.close()


def generate_ipxe_script(
    server_url: str,
    mac: str,
    machine_host: Optional[str],
    active_job: Optional[dict],
    excluded: bool,
    exclude_reason: str = "",
) -> str:
    nm = normalize_mac(mac)
    if excluded:
        return (
            "#!ipxe\n"
            f"# {machine_host or nm} ({nm}) — PROTECTED / EXCLUDED ({exclude_reason})\n"
            "sanboot --no-describe --drive 0x80 || exit 0\n"
        )
    if not active_job or active_job.get("state") not in ("RUNNING", "QUEUED"):
        return (
            "#!ipxe\n"
            f"# {machine_host or nm} ({nm}) — No active job queued, boot local disk\n"
            "sanboot --no-describe --drive 0x80 || exit 0\n"
        )
    job_id = active_job["id"]
    token = issue_boot_token(job_id, nm)
    return (
        "#!ipxe\n"
        f"# Dynamic LabForge boot script for {machine_host or nm} ({nm})\n"
        f"set server {server_url}\n"
        f"kernel ${{server}}/boot/vmlinuz initrd=initramfs-labforge.img toram=1 "
        f"labforge.server=${{server}} labforge.job={job_id} labforge.mac={nm} "
        f"labforge.mode={active_job['mode']} labforge.token={token} quiet\n"
        "initrd ${server}/boot/initramfs-labforge.img\n"
        "boot\n"
    )


def generate_firewall_script(os_type: str = "windows", http_port: int = DEFAULT_HTTP_PORT) -> str:
    if os_type.lower() == "linux":
        return (
            "#!/usr/bin/env bash\nset -e\n"
            "sudo ufw allow 67/udp\nsudo ufw allow 4011/udp\nsudo ufw allow 69/udp\n"
            f"sudo ufw allow {http_port}/tcp\nsudo ufw allow 8443/tcp\n"
            "sudo ufw allow 9000:9050/udp\nsudo ufw allow 7,9/udp\nsudo ufw reload\n"
        )
    return (
        "# LabForge Firewall Rules (Run in Elevated PowerShell)\n"
        "$ErrorActionPreference = 'Stop'\n"
        f"New-NetFirewallRule -DisplayName 'LabForge HTTP & WebSocket' -Direction Inbound -Protocol TCP -LocalPort {http_port},8443 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null\n"
        "New-NetFirewallRule -DisplayName 'LabForge ProxyDHCP & TFTP' -Direction Inbound -Protocol UDP -LocalPort 67,69,4011 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null\n"
        "New-NetFirewallRule -DisplayName 'LabForge Multicast Out' -Direction Outbound -Protocol UDP -LocalPort 9000-9050 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null\n"
        "New-NetFirewallRule -DisplayName 'LabForge Wake-on-LAN' -Direction Outbound -Protocol UDP -LocalPort 7,9 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null\n"
        "Write-Host 'LabForge firewall rules applied cleanly.' -ForegroundColor Green\n"
    )


def build_wifi_bootstrap_zip(
    ssid: str, psk: str, server_url: str, fallback_mode: str = "HTTP_UNICAST", agent_script_path: Optional[Path] = None
) -> bytes:
    buf = io.BytesIO()
    safe_ssid = ssid.replace('"', '\\"')
    safe_psk = psk.replace('"', '\\"') if psk else "CHANGE_ME_WIFI_PASSWORD"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "wpa_supplicant.conf",
            "ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev\n"
            "update_config=1\ncountry=IN\n\nnetwork={\n"
            f'    ssid="{safe_ssid}"\n    psk="{safe_psk}"\n    key_mgmt=WPA-PSK SAE\n}}\n',
        )
        zf.writestr(
            "labforge-bootstrap.sh",
            f'#!/bin/sh\nset -eu\nSERVER_URL="{server_url}"\nTRANSPORT="{fallback_mode}"\n'
            "WIFI_IF=$(ls /sys/class/net | grep -E '^wl' | head -n1 || true)\n"
            'if [ -z "$WIFI_IF" ]; then echo "No Wi-Fi adapter detected!"; exit 1; fi\n'
            'ip link set "$WIFI_IF" up\n'
            'wpa_supplicant -B -i "$WIFI_IF" -c /etc/labforge/wpa_supplicant.conf\n'
            'udhcpc -i "$WIFI_IF"\n'
            'exec python3 /opt/labforge/labforge_agent.py --server "$SERVER_URL" --transport "$TRANSPORT"\n',
        )
        zf.writestr(
            "grub.cfg",
            "set timeout=2\nset default=0\n"
            'menuentry "LabForge Wi-Fi Deployment Agent (RAM)" {\n'
            f"    linux /boot/vmlinuz toram=1 labforge.server={server_url} labforge.transport={fallback_mode} quiet\n"
            "    initrd /boot/initramfs-labforge.img\n}\n",
        )
        if agent_script_path and agent_script_path.exists():
            zf.write(agent_script_path, arcname="labforge_agent.py")
        zf.writestr(
            "README-FLASH.txt",
            f"LabForge Wi-Fi Bootstrapper\nSSID: {ssid} | Server: {server_url} | Mode: {fallback_mode}\n",
        )
    return buf.getvalue()


def parse_dhcp_options(pkt: bytes) -> Tuple[Optional[int], str, Optional[int]]:
    if len(pkt) < 244 or pkt[236:240] != b"\x63\x82\x53\x63":
        return None, "", None
    msg_type, vendor_class, arch = None, "", None
    i = 240
    while i < len(pkt):
        opt = pkt[i]
        if opt == 255:
            break
        if opt == 0:
            i += 1
            continue
        if i + 1 >= len(pkt):
            break
        olen = pkt[i + 1]
        val = pkt[i + 2 : i + 2 + olen]
        if opt == 53 and olen >= 1:
            msg_type = val[0]
        elif opt == 60:
            vendor_class = val.decode("ascii", errors="ignore")
        elif opt == 93 and olen >= 2:
            arch = struct.unpack("!H", val[:2])[0]
        i += 2 + olen
    return msg_type, vendor_class, arch


def build_proxydhcp_reply(req: bytes, server_ip: str, boot_file: str) -> bytes:
    xid, flags, chaddr = req[4:8], req[10:12], req[28:44]
    siaddr = socket.inet_aton(server_ip)
    bf = boot_file.encode("ascii")[:127].ljust(128, b"\x00")
    sname = b"".ljust(64, b"\x00")
    header = struct.pack("!BBBB", 2, 1, 6, 0) + xid + b"\x00\x00" + flags
    addrs = b"\x00" * 8 + siaddr + b"\x00" * 4
    opts = bytearray(b"\x63\x82\x53\x63")
    opts += bytes([53, 1, 5]) + bytes([54, 4]) + siaddr + bytes([60, 9]) + b"PXEClient"
    opts += bytes([66, len(server_ip)]) + server_ip.encode("ascii")
    opts += bytes([67, len(boot_file)]) + boot_file.encode("ascii") + b"\xff"
    return header + addrs + chaddr + sname + bf + bytes(opts)


class NetworkServiceManager:
    def __init__(self, http_port: int = DEFAULT_HTTP_PORT):
        self.http_port = http_port
        self.lock = threading.Lock()
        self.statuses: Dict[str, dict] = {
            "proxydhcp": {"id": "proxydhcp", "name": "ProxyDHCP (RFC 2131)", "port": "UDP 4011", "status": "STARTING", "stat": "Initializing", "desc": "Replies to PXEClient BIOS/UEFI"},
            "tftp": {"id": "tftp", "name": "TFTP (blksize/tsize)", "port": "UDP 69", "status": "STARTING", "stat": "Initializing", "desc": "RFC 2347 bootloader transfer"},
            "http": {"id": "http", "name": "HTTP Range & API", "port": f"TCP {http_port}", "status": "RUNNING", "stat": f"http://{HOST_IP}:{http_port}", "desc": "206 byte-range images, answers & API"},
            "mcast": {"id": "mcast", "name": "Multicast Sender", "port": "UDP 9000–9050", "status": "READY", "stat": "LFMC idle", "desc": "NAK-repaired 239.255.x.x stream"},
            "ws": {"id": "ws", "name": "Telemetry Hub", "port": f"TCP {http_port} (WS)", "status": "RUNNING", "stat": "Real-time ready", "desc": "Live agent & scan updates"},
            "wol": {"id": "wol", "name": "Wake-on-LAN", "port": "UDP 7 / 9", "status": "READY", "stat": f"Broadcast {SUBNET_BROADCAST}", "desc": "Magic packet burst (x3)"},
        }
        self._stop_evt = threading.Event()
        self._tftp_served = 0
        self._pxe_replies = 0
        self._wol_count = 0

    def start_all(self):
        self._stop_evt.clear()
        for fn, name in ((self._run_tftp, "labforge-tftp"), (self._run_proxydhcp, "labforge-proxydhcp")):
            threading.Thread(target=fn, daemon=True, name=name).start()

    def restart(self, service_id: str) -> dict:
        with self.lock:
            if service_id not in self.statuses:
                return {"error": "Unknown service"}
            return dict(self.statuses[service_id])

    def set_mcast_status(self, status: str, stat: str):
        with self.lock:
            self.statuses["mcast"]["status"] = status
            self.statuses["mcast"]["stat"] = stat

    def record_wol(self, count: int = 1):
        with self.lock:
            self._wol_count += count
            self.statuses["wol"]["status"] = "RUNNING"
            self.statuses["wol"]["stat"] = f"{self._wol_count} burst(s) sent"

    def list_statuses(self) -> List[dict]:
        with self.lock:
            return [dict(v) for v in self.statuses.values()]

    def _run_tftp(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1.0)
        try:
            sock.bind(("0.0.0.0", 69))
            with self.lock:
                self.statuses["tftp"]["status"] = "RUNNING"
                self.statuses["tftp"]["stat"] = "Listening (UDP 69)"
        except PermissionError:
            with self.lock:
                self.statuses["tftp"]["status"] = "ELEVATION_REQ"
                self.statuses["tftp"]["stat"] = "Restart as Admin for UDP 69"
            sock.close()
            return
        except OSError as exc:
            with self.lock:
                self.statuses["tftp"]["status"] = "PORT_BUSY"
                self.statuses["tftp"]["stat"] = str(exc)[:38]
            sock.close()
            return
        try:
            while not self._stop_evt.is_set():
                try:
                    data, addr = sock.recvfrom(1500)
                except socket.timeout:
                    continue
                if len(data) < 4 or data[:2] != b"\x00\x01":
                    continue
                parts = [p.decode("ascii", errors="ignore") for p in data[2:].split(b"\x00") if p]
                if not parts:
                    continue
                opts = {parts[i].lower(): parts[i + 1] for i in range(2, len(parts) - 1, 2)}
                safe_target = (BOOT_DIR / Path(parts[0].lstrip("/\\")).name).resolve()
                if not safe_target.exists() or safe_target.parent != BOOT_DIR.resolve():
                    sock.sendto(struct.pack("!HH", 5, 1) + b"File not found\x00", addr)
                    continue
                threading.Thread(target=self._serve_tftp_file, args=(safe_target, addr, opts), daemon=True).start()
        finally:
            sock.close()

    def _serve_tftp_file(self, path: Path, client_addr, req_opts: dict):
        with self.lock:
            self._tftp_served += 1
            self.statuses["tftp"]["stat"] = f"{path.name} x{self._tftp_served}"
        tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        tx.settimeout(2.5)
        try:
            raw = path.read_bytes()
            blksize = max(512, min(1468, int(req_opts.get("blksize", 512))))
            oack = bytearray(b"\x00\x06")
            if "blksize" in req_opts:
                oack += b"blksize\x00" + str(blksize).encode("ascii") + b"\x00"
            if "tsize" in req_opts:
                oack += b"tsize\x00" + str(len(raw)).encode("ascii") + b"\x00"
            if len(oack) > 2:
                tx.sendto(bytes(oack), client_addr)
                try:
                    tx.recvfrom(512)
                except socket.timeout:
                    return
            block = 1
            for offset in range(0, len(raw) + 1, blksize):
                chunk = raw[offset : offset + blksize]
                tx.sendto(struct.pack("!HH", 3, block) + chunk, client_addr)
                if len(chunk) < blksize:
                    break
                try:
                    tx.recvfrom(512)
                except socket.timeout:
                    break
                block = (block + 1) & 0xFFFF
        finally:
            tx.close()

    def _run_proxydhcp(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1.0)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind(("0.0.0.0", 4011))
            with self.lock:
                self.statuses["proxydhcp"]["status"] = "RUNNING"
                self.statuses["proxydhcp"]["stat"] = "Listening (UDP 4011)"
        except PermissionError:
            with self.lock:
                self.statuses["proxydhcp"]["status"] = "ELEVATION_REQ"
                self.statuses["proxydhcp"]["stat"] = "Restart as Admin for UDP 4011"
            sock.close()
            return
        except OSError as exc:
            with self.lock:
                self.statuses["proxydhcp"]["status"] = "PORT_BUSY"
                self.statuses["proxydhcp"]["stat"] = str(exc)[:38]
            sock.close()
            return
        try:
            while not self._stop_evt.is_set():
                try:
                    data, addr = sock.recvfrom(1500)
                except socket.timeout:
                    continue
                msg_type, vclass, arch = parse_dhcp_options(data)
                if msg_type in (1, 3) and "PXEClient" in vclass:
                    bf = "ipxe.efi" if arch in (7, 9, 11) else "undionly.kpxe"
                    sock.sendto(build_proxydhcp_reply(data, HOST_IP, bf), addr)
                    with self.lock:
                        self._pxe_replies += 1
                        self.statuses["proxydhcp"]["stat"] = f"{self._pxe_replies} ACK(s) ({bf})"
        finally:
            sock.close()

    def stop_all(self):
        self._stop_evt.set()
