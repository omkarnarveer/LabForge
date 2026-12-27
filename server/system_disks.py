"""Cross-platform Master PC physical disk & FULL partition inspector (EFI/MSR/Recovery/sectors/GUIDs)."""
import json
import os
import subprocess
from pathlib import Path
from typing import List, Optional

from .config import IMAGES_DIR
from .os_catalog import detect_os_from_filename

IMAGE_EXTS = {".iso", ".zst", ".img", ".wim", ".esd", ".vhdx", ".vhd", ".dmg", ".ipsw", ".raw"}
SECTOR_SIZE = 512

# Well-known GPT Partition Type GUIDs for accurate labels
GPT_ROLES = {
    "{c12a7328-f81f-11d2-ba4b-00a0c93ec93b}": ("EFI System", "FAT32 (EFI)"),
    "{e3c9e316-0b5c-4db8-817d-f92df00215ae}": ("MSR (Reserved)", "Unformatted"),
    "{ebd0a0a2-b9e5-4433-87c0-68b6b72699c7}": ("Basic Data", "NTFS"),
    "{de94bba4-06d1-4d40-a16a-bfd50179d6ac}": ("Recovery", "NTFS (WinRE)"),
    "{0fc63daf-8483-4772-8e79-3d69d8477de4}": ("Linux Filesystem", "ext4"),
    "{0657fd6d-a4ab-43c4-84e5-0933c84b4f4f}": ("Linux Swap", "swap"),
    "{48465300-0000-11aa-aa11-00306543ecac}": ("Apple HFS+", "HFS+"),
    "{7c3457ef-0000-11aa-aa11-00306543ecac}": ("Apple APFS", "APFS"),
}


def _no_win():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def list_master_disks() -> List[dict]:
    """Enumerate ALL real physical disks & ALL partitions (incl. hidden EFI, MSR, Recovery) with start/end sectors."""
    disks: List[dict] = []
    if os.name == "nt":
        ps_cmd = (
            "$sysDrive = ($env:SystemDrive).TrimEnd(':');"
            "$out = @();"
            "foreach ($d in Get-Disk | Sort-Object Number) {"
            "  $parts = @();"
            "  $usedTotal = 0L;"
            "  $isOs = $false;"
            "  $vols = @();"
            "  try {"
            "    foreach ($p in (Get-Partition -DiskNumber $d.Number -ErrorAction SilentlyContinue | Sort-Object PartitionNumber)) {"
            "      $v = $null;"
            "      try { $v = Get-Volume -Partition $p -ErrorAction SilentlyContinue } catch {};"
            "      if (-not $v -and $p.DriveLetter) { try { $v = Get-Volume -DriveLetter $p.DriveLetter -ErrorAction SilentlyContinue } catch {} };"
            "      $sz = [int64]$p.Size;"
            "      $fs = if ($v -and $v.FileSystem) { [string]$v.FileSystem } else { '' };"
            "      $lbl = if ($v -and $v.FileSystemLabel) { [string]$v.FileSystemLabel } else { '' };"
            "      $free = if ($v -and $v.Size -gt 0) { [int64]$v.SizeRemaining } else { $null };"
            "      $used = if ($v -and $v.Size -gt 0) { [int64]($v.Size - $v.SizeRemaining) } else { $null };"
            "      if ($used -ne $null) { $usedTotal += $used };"
            "      $dl = if ($p.DriveLetter) { ($p.DriveLetter + ':') } else { '' };"
            "      if ($p.DriveLetter -and $p.DriveLetter -eq $sysDrive) { $isOs = $true };"
            "      $startSec = [int64]([math]::Floor([double]$p.Offset / 512.0));"
            "      $endSec = if ($sz -gt 0) { $startSec + [int64]([math]::Floor([double]$sz / 512.0)) - 1 } else { $startSec };"
            "      $gptType = if ($p.GptType) { [string]$p.GptType } else { '' };"
            "      $parts += [PSCustomObject]@{"
            "        number = [int]$p.PartitionNumber;"
            "        driveLetter = $dl;"
            "        label = $lbl;"
            "        type = [string]$p.Type;"
            "        gptType = $gptType;"
            "        guid = [string]$p.Guid;"
            "        fs = $fs;"
            "        offsetBytes = [int64]$p.Offset;"
            "        startSector = $startSec;"
            "        endSector = $endSec;"
            "        sizeBytes = $sz;"
            "        usedBytes = $used;"
            "        freeBytes = $free;"
            "        isActive = [bool]$p.IsActive;"
            "        isBoot = [bool]$p.IsBoot;"
            "        isSystem = [bool]$p.IsSystem;"
            "        isHidden = [bool]$p.IsHidden"
            "      };"
            "      if ($dl) { $vols += [PSCustomObject]@{ letter = $dl; label = $lbl; fs = $fs; sizeBytes = $sz; usedBytes = $used } };"
            "    }"
            "  } catch {};"
            "  $devId = '\\\\.\\PhysicalDrive' + $d.Number;"
            "  $out += [PSCustomObject]@{"
            "    index = [int]$d.Number;"
            "    deviceId = $devId;"
            "    guid = [string]$d.Guid;"
            "    model = [string]$d.FriendlyName;"
            "    busType = [string]$d.BusType;"
            "    partitionStyle = [string]$d.PartitionStyle;"
            "    sectorSize = [int]$(if ($d.LogicalSectorSize) { $d.LogicalSectorSize } else { 512 });"
            "    sizeBytes = [int64]$d.Size;"
            "    usedBytes = $usedTotal;"
            "    isOsDisk = $isOs;"
            "    isBoot = [bool]$d.IsBoot;"
            "    health = [string]$d.HealthStatus;"
            "    partitions = $parts;"
            "    volumes = $vols"
            "  };"
            "};"
            "$out | ConvertTo-Json -Depth 5 -Compress"
        )
        try:
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
                capture_output=True, text=True, timeout=15, creationflags=_no_win(),
            )
            txt = (res.stdout or "").strip()
            if txt:
                parsed = json.loads(txt)
                disks = parsed if isinstance(parsed, list) else [parsed]
                for d in disks:
                    for p in (d.get("partitions") or []):
                        gt = (p.get("gptType") or "").lower()
                        role, fallback_fs = GPT_ROLES.get(gt, (p.get("type") or "Primary", p.get("fs") or "Unformatted"))
                        if p.get("isSystem") or gt == "{c12a7328-f81f-11d2-ba4b-00a0c93ec93b}":
                            role = "EFI System"
                        elif p.get("driveLetter") and p["driveLetter"].upper().startswith("C"):
                            role = "OS (Windows)"
                        p["role"] = role
                        if not p.get("fs"):
                            p["fs"] = fallback_fs
                        # Estimate display label cleanly
                        p["displayLabel"] = f"{p['number']} - {p['driveLetter'] or p['label'] or ('None' if role == 'Basic Data' else role)}"
                        p["isWindowsRequired"] = bool(
                            p.get("isSystem")
                            or role in ("EFI System", "MSR (Reserved)", "OS (Windows)", "Recovery")
                            or (p.get("driveLetter") or "").upper().startswith("C")
                        )
        except Exception:
            disks = []

        if not disks:
            try:
                res2 = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-Command", "Get-CimInstance Win32_DiskDrive | Sort-Object Index | ForEach-Object { [PSCustomObject]@{ index=[int]$_.Index; deviceId=[string]$_.DeviceID; guid=''; model=[string]$_.Model; busType=[string]$_.InterfaceType; partitionStyle='GPT/MBR'; sectorSize=512; sizeBytes=[int64]$_.Size; usedBytes=0; isOsDisk=($_.Index -eq 0); isBoot=($_.Index -eq 0); health='Healthy'; partitions=@(); volumes=@() } } | ConvertTo-Json -Compress"],
                    capture_output=True, text=True, timeout=8, creationflags=_no_win(),
                )
                txt2 = (res2.stdout or "").strip()
                if txt2:
                    p2 = json.loads(txt2)
                    disks = p2 if isinstance(p2, list) else [p2]
            except Exception:
                pass
    elif os.path.exists("/bin/lsblk") or os.path.exists("/usr/bin/lsblk"):
        try:
            out = subprocess.check_output(
                ["lsblk", "-J", "-b", "-o", "NAME,MODEL,SIZE,TYPE,TRAN,PTTYPE,FSTYPE,LABEL,PARTTYPE,PARTUUID,MOUNTPOINT"],
                text=True, stderr=subprocess.DEVNULL, timeout=6,
            )
            for idx, d in enumerate(json.loads(out).get("blockdevices", [])):
                if d.get("type") != "disk":
                    continue
                children = d.get("children") or []
                is_os = any(c.get("mountpoint") in ("/", "/boot/efi") for c in children)
                parts = []
                offset = 2048 * 512
                for pnum, c in enumerate(children, 1):
                    sz = int(c.get("size") or 0)
                    start_s = offset // 512
                    end_s = start_s + (sz // 512) - 1 if sz else start_s
                    offset += sz
                    mp = c.get("mountpoint") or ""
                    parts.append({
                        "number": pnum, "driveLetter": mp, "label": c.get("label") or c["name"],
                        "type": "Primary", "gptType": c.get("parttype") or "", "guid": c.get("partuuid") or "",
                        "fs": c.get("fstype") or "Unformatted", "startSector": start_s, "endSector": end_s,
                        "sizeBytes": sz, "usedBytes": None, "freeBytes": None,
                        "role": "EFI System" if mp == "/boot/efi" else ("OS Root" if mp == "/" else "Linux Partition"),
                        "displayLabel": f"{pnum} - {mp or c.get('label') or c['name']}",
                        "isWindowsRequired": mp in ("/", "/boot/efi"),
                    })
                disks.append({
                    "index": idx, "deviceId": f"/dev/{d['name']}", "guid": "",
                    "model": d.get("model") or d["name"], "busType": (d.get("tran") or "Unknown").upper(),
                    "partitionStyle": (d.get("pttype") or "Unknown").upper(), "sectorSize": 512,
                    "sizeBytes": int(d.get("size") or 0), "usedBytes": None,
                    "isOsDisk": is_os, "isBoot": is_os, "health": "Healthy",
                    "partitions": parts, "volumes": [],
                })
        except Exception:
            pass
    return disks


def pick_local_file_dialog(title: str = "Select OS ISO or Clone Backup", kind: str = "image") -> Optional[str]:
    if os.name == "nt":
        if kind == "software":
            flt = "Installers (*.exe;*.msi;*.msix;*.deb;*.rpm;*.pkg;*.dmg;*.ps1;*.sh)|*.exe;*.msi;*.msix;*.deb;*.rpm;*.pkg;*.dmg;*.ps1;*.sh|All Files (*.*)|*.*"
        elif kind == "driver":
            flt = "Driver Archives (*.zip;*.inf)|*.zip;*.inf|All Files (*.*)|*.*"
        else:
            flt = "OS Images & ISOs (*.iso;*.zst;*.img;*.wim;*.esd;*.vhdx;*.dmg;*.ipsw)|*.iso;*.zst;*.img;*.wim;*.esd;*.vhdx;*.dmg;*.ipsw|All Files (*.*)|*.*"
        safe_title = title.replace("'", "''")
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms;"
            "$f = New-Object System.Windows.Forms.OpenFileDialog;"
            f"$f.Title = '{safe_title}'; $f.Filter = '{flt}'; $f.Multiselect = $false;"
            "$top = New-Object System.Windows.Forms.Form; $top.TopMost = $true; $top.StartPosition = 'Manual'; $top.Location = New-Object System.Drawing.Point(-2000,-2000); $top.Show();"
            "try { if ($f.ShowDialog($top) -eq 'OK') { Write-Output $f.FileName } } finally { $top.Dispose() }"
        )
        try:
            res = subprocess.run(["powershell.exe", "-NoProfile", "-STA", "-Command", ps], capture_output=True, text=True, timeout=180, creationflags=_no_win())
            out = (res.stdout or "").strip()
            return out if out and Path(out).is_file() else None
        except Exception:
            return None
    return None


def scan_local_images(extra_dirs: Optional[List[str]] = None) -> List[dict]:
    home = Path.home()
    roots = [IMAGES_DIR, home / "Downloads", home / "Desktop", home / "Documents"]
    if extra_dirs:
        roots.extend(Path(p) for p in extra_dirs if p)
    found, seen = [], set()
    for root in roots:
        if not root.exists() or not root.is_dir():
            continue
        try:
            candidates = list(root.iterdir())
            for item in list(candidates):
                if item.is_dir() and not item.name.startswith("."):
                    try:
                        candidates.extend(list(item.iterdir())[:40])
                    except PermissionError:
                        pass
            for f in candidates:
                if not f.is_file() or f.suffix.lower() not in IMAGE_EXTS:
                    continue
                rp = str(f.resolve())
                if rp in seen:
                    continue
                seen.add(rp)
                os_family, distro, mode = detect_os_from_filename(f.name)
                found.append({"path": rp, "name": f.stem, "filename": f.name, "ext": f.suffix.lower(), "sizeBytes": f.stat().st_size, "osFamily": os_family, "distroProfile": distro, "suggestedMode": mode})
        except PermissionError:
            continue
    found.sort(key=lambda x: x["sizeBytes"], reverse=True)
    return found[:60]
