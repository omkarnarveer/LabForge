# LabForge v1.0

**Centralized computer lab OS deployment, visual disk & partition cloning, dual-boot orchestration, and guarded remote wiping — with real LAN/Wi-Fi discovery and zero dummy data.**

LabForge ships as a classic, high-legibility Windows desktop utility (offline Edge WebView2 UI) plus headless server / Linux / Docker packaging blueprints. It manages parallel deployments across **Windows**, **Linux**, and **macOS** labs using **PXE/iPXE**, **Wake-on-LAN**, **LFMC UDP Multicast** (with NAK repair), **resumable HTTP `206` Range streaming**, and a **RAM-resident Linux provisioning agent**.

---

## Key Features

- **Classic Desktop Utility UI**
  - Clean light Windows-style **Menu Bar** (`File`, `View`, `Deploy`, `Network`, `Tools`, `Help`), **Icon Toolbar Ribbon**, collapsible **Left Task Pane** (`Tasks` / `Saved Plans` / `Logs`), live bottom **Details Inspector**, attached **Folder Tabs**, and **Status Bar**.
  - Built-in **6-step First-Time Beginner Tour Guide** (auto-opens on first launch, replayable from **Help → Beginner Tour Guide**).
  - **Check for Updates & About Dialog** (**Updates** ribbon button or **Help → Check for Updates… / About LabForge…**) checks GitHub Releases (`omkarnarveer/LabForge`) cleanly online and degrades gracefully offline.
  - 100% self-contained & offline — zero external CDNs required.

- **Visual Disk & Partition Clone Selector**
  - Reads **all** real physical drives and hidden partitions (including **EFI System**, **MSR**, **OS `C:`**, **Recovery**, and **Data `D:`**) with real **GPT Disk GUID**, **Partition GUID**, **File System**, **Used / Free / Total**, **Start Sector**, and **End Sector**.
  - Proportional horizontal partition blocks with used-space bars (red when ≥ 85% full) and individual checkboxes.
  - 1-click **Select Windows OS partitions only** (`EFI + MSR + C: + Recovery`).
  - Interactive **Source → Destination Clone Dialog** with drag-and-drop partition copying, **Shrink & Fit smaller SSD**, **4K SSD Align**, **Verify SHA-256**, and active OS disk overwrite protection.

- **Select Local ISO / Clone In Place (Zero Upload, Zero Copy)**
  - Native Windows file picker + **Scan Downloads & Desktop** + path registration for **8.6 GB Windows ISOs**, **30–50 GB golden clone backups** (`.zst`, `.img`, `.wim`, `.esd`, `.vhdx`), Linux ISOs, and macOS `.dmg` / `.ipsw`.
  - Streams directly from the original Master PC path over HTTP `206` Range or LFMC Multicast.
  - Removing an entry from LabForge **never deletes** the original file on disk.

- **Real LAN / Wi-Fi Discovery Only (Zero Dummy Data)**
  - Detects real Master PC specs (hostname, IP, MAC, RAM, free/total disk, Ethernet vs. Wi-Fi SSID, active subnet).
  - Parallel ICMP ping sweep + ARP cache + DNS lookup + IEEE OUI manufacturer identification + live ping latency (`ms`).
  - Virtual adapters (Hyper-V / VirtualBox) are hidden by default (toggleable).
  - Master PC MAC is hard-locked in the immutable exclusion list.

- **All-OS Provisioning & Licensed Activation**
  - **Windows 10/11/Server:** per-PC dynamic `Autounattend.xml` (hostname pattern e.g. `LAB-A-{01}` → `LAB-A-01`, `LAB-A-02`, …, username/password, GPT `C:` or `C:+D:` layout) + `postinstall.ps1` (legitimate OEM BIOS, MAK key, or org KMS activation, Office `ospp.vbs /act`, silent `.msi`/`.exe` installers). Includes `scripts/prepare_win_iso.ps1` and `scripts/capture_master_win.ps1`.
  - **Linux:** Ubuntu `user-data` (Autoinstall), Debian/Kali/Mint `preseed.cfg`, Fedora/RHEL/Rocky `ks.cfg`, and UUID-safe cloning.
  - **macOS (Intel & Apple Silicon):** `.dmg`/`.ipsw` selection + generated `enroll.mobileconfig` and `macos-setup.sh` *(Apple Silicon Macs use Apple Configurator 2 DFU restore or Apple School/Business Manager + MDM).*

- **Checkpoint Resume vs. Restart & 3-Layer Wipe Safety**
  - Per-PC `bytes_done`, `checkpoint_bytes`, and `last_chunk_seq` persisted in SQLite/PostgreSQL.
  - Failed transfers support **Continue / Resume from X%** (keeps received bytes) or **Restart 0%** (clears checkpoint + sends WoL).
  - Bulk wiping enforces: **(1)** immutable server/admin exclusion list, **(2)** explicit MAC allowlist, and **(3)** 2-step acknowledgement + exact lab-name confirmation producing a 120s HMAC token.

- **Security, Database & Network Services**
  - Dual database layer: **SQLite WAL** (Portable & Desktop) or **PostgreSQL 16** (`LABFORGE_DB_URL`), plus live SQLite `.backup()` download.
  - Optional salted `scrypt` admin authentication with HMAC-signed `HttpOnly` session cookies.
  - Real RFC 2131/Intel PXE **ProxyDHCP** (`UDP 4011`), RFC 2347 **TFTP** (`UDP 69`, `blksize`/`tsize`), rate-limited framed **LFMC UDP Multicast** sender with NAK repair listener (`port + 1`), directed-broadcast **Wake-on-LAN** (`UDP 7/9 ×3`), and downloadable **Wi-Fi Bootstrapper `.zip` bundle**.

---

## Editions & Packaging

| Target | Artifact / Definition | Storage |
| :--- | :--- | :--- |
| Windows Portable | `dist/LabForge-Portable-v1.0-win-x64.exe` & `.zip` | `./data/` (relative, zero registry writes) |
| Windows Setup | `dist/LabForge-Setup-v1.0-win-x64.exe` (GUI + silent `/S /D=<path>` + `/SYSTEM`) | `%LOCALAPPDATA%\LabForge\data` or `%ProgramData%\LabForge\data` |
| Windows Tray | `dist/LabForge-Tray.exe` (native system tray + UAC relaunch) | Uses active edition data dir |
| Windows Inno / NSIS / MSI | `packaging/inno/LabForge.iss`, `packaging/nsis/LabForge.nsi`, `packaging/wix/LabForge.wxs` | `%ProgramData%\LabForge\data` |
| Linux `.deb` / `.rpm` / AppImage | `packaging/linux/nfpm.yaml`, `AppImageBuilder.yml`, `labforge.service` | `/var/lib/labforge` |
| Enterprise Docker + PostgreSQL 16 | `docker/docker-compose.yml`, `docker/Dockerfile.server` | Named volume `/var/lib/labforge` |
| RAM-Resident Linux Agent | `agent/labforge_agent.py`, `docker/Dockerfile.agent-builder` | Runs in RAM (`toram=1`) |

---

## Quick Start (Source & Build)

### Requirements (Windows Build)
- Python 3.10+ (`pip install -r requirements.txt`)
- Windows .NET Framework 4.x `csc.exe` (pre-installed on Windows 10/11)

### Run from Source

```powershell
python main.py             # Native Edge WebView2 desktop window
python main.py --browser   # Open in default browser
python main.py --headless  # Server-only mode on :8080
```

### Run Integration Tests

```powershell
python -m scripts.test_api
```

### Build Portable, Tray, Uninstaller & Setup EXEs

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
```

Outputs are generated in `dist/` alongside `SHA256SUMS.txt` (user data in `dist\data\` is preserved across rebuilds).

### Prepare an 8.6 GB Windows ISO for PXE / WinPE

```powershell
powershell -ExecutionPolicy Bypass -File scripts\prepare_win_iso.ps1 -IsoPath C:\ISO\Win11.iso
```

### Capture Master Windows OS Partition (`C:`)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\capture_master_win.ps1 -OutFile dist\data\images\master-os.wim
```

### Firewall Ports

| Service | Protocol / Port |
| :--- | :--- |
| ProxyDHCP / PXE | `UDP 67`, `UDP 4011` |
| TFTP Bootloader | `UDP 69` |
| HTTP Range / API / WebSocket | `TCP 8080`, `TCP 8443` |
| Multicast Stream & NAK Repair | `UDP 9000–9050` |
| Wake-on-LAN | `UDP 7`, `UDP 9` |

---

## Live PXE Boot Artifacts

To boot blank physical lab PCs over wired LAN:
1. Run LabForge as Administrator (or click **Restart as Administrator** under **PXE Services**) to bind `UDP 69` and `UDP 4011`.
2. Build or place `ipxe.efi`, `undionly.kpxe`, `vmlinuz`, and `initramfs-labforge.img` into `data/boot/` (see `docker/Dockerfile.agent-builder`).
3. For Wi-Fi-only PCs, open **Tools → Wi-Fi Bootable USB Builder** to generate the bootstrapper `.zip` bundle using HTTP Range / P2P instead of multicast.

---

## License

Released under the [MIT License](LICENSE). © 2026 Omkar Narveer.
