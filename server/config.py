"""Production runtime configuration for LabForge (Portable / Installed / Server / Linux)."""
import ipaddress
import os
import secrets
import socket
import sys
import uuid
from pathlib import Path

APP_NAME = "LabForge"
APP_VERSION = "1.0.0"
GITHUB_REPO = "omkarnarveer/LabForge"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


APP_DIR = get_app_dir()
BUNDLE_DIR = get_bundle_dir()
WEB_DIR = BUNDLE_DIR / "web"
ASSETS_DIR = BUNDLE_DIR / "assets"

PORTABLE_FLAG = APP_DIR / "portable.flag"
IS_SERVICE = "--service" in sys.argv
IS_HEADLESS = "--headless" in sys.argv or IS_SERVICE
IS_PER_MACHINE = ("--system" in sys.argv) or (APP_DIR / "system.flag").exists()
IS_INSTALLED = ("--installed" in sys.argv) or IS_PER_MACHINE or (
    (APP_DIR / "installed.flag").exists() and not PORTABLE_FLAG.exists()
)

EDITION = "server" if IS_SERVICE else ("installed" if IS_INSTALLED else "portable")

# Storage path policy matching the Edition matrix:
# - Portable: ./data relative to executable
# - Installed Windows (System / Service): %ProgramData%\LabForge
# - Installed Windows (Per-user): %LOCALAPPDATA%\LabForge\data
# - Linux Server / Installed: /var/lib/labforge
# - Explicit override: LABFORGE_DATA_DIR
_env_data = os.environ.get("LABFORGE_DATA_DIR")
if _env_data:
    DATA_DIR = Path(_env_data)
elif IS_INSTALLED:
    if os.name == "nt":
        if IS_PER_MACHINE or IS_SERVICE:
            base = os.environ.get("PROGRAMDATA") or r"C:\ProgramData"
            DATA_DIR = Path(base) / "LabForge" / "data"
        else:
            base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
            DATA_DIR = Path(base) / "LabForge" / "data"
    else:
        DATA_DIR = Path("/var/lib/labforge")
else:
    DATA_DIR = APP_DIR / "data"

# PostgreSQL 16 DSN for Enterprise/Installed Server mode (optional; SQLite WAL default)
DATABASE_URL = os.environ.get("LABFORGE_DB_URL", "").strip()
DB_ENGINE = "postgres" if DATABASE_URL.lower().startswith(("postgres://", "postgresql://")) else "sqlite"

IMAGES_DIR = DATA_DIR / "images"
DRIVERS_DIR = DATA_DIR / "drivers"
LOGS_DIR = DATA_DIR / "logs"
BOOT_DIR = DATA_DIR / "boot"
ANSWERS_DIR = DATA_DIR / "answers"
EXPORTS_DIR = DATA_DIR / "exports"
BACKUPS_DIR = DATA_DIR / "backups"
SOFTWARE_DIR = DATA_DIR / "software"
DB_PATH = DATA_DIR / "labforge.db"

for _d in (DATA_DIR, IMAGES_DIR, DRIVERS_DIR, LOGS_DIR, BOOT_DIR, ANSWERS_DIR, EXPORTS_DIR, BACKUPS_DIR, SOFTWARE_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _load_or_create_secret() -> str:
    sf = DATA_DIR / ".secret_key"
    if sf.exists():
        val = sf.read_text(encoding="utf-8").strip()
        if len(val) >= 32:
            return val
    val = secrets.token_hex(32)
    try:
        sf.write_text(val, encoding="utf-8")
        if os.name != "nt":
            os.chmod(sf, 0o600)
    except OSError:
        pass
    return val


SECRET_KEY = os.environ.get("LABFORGE_SECRET") or _load_or_create_secret()
DEFAULT_HTTP_PORT = int(os.environ.get("LABFORGE_PORT", "8080"))
BIND_HOST = os.environ.get("LABFORGE_BIND", "0.0.0.0")
# Upload limit: 80 GB max streamed OS image
MAX_UPLOAD_BYTES = int(os.environ.get("LABFORGE_MAX_UPLOAD_GB", "80")) * (1024 ** 3)


def detect_host_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        sock.close()


def detect_host_mac() -> str:
    node = uuid.getnode()
    return ":".join(f"{(node >> shift) & 0xFF:02X}" for shift in range(40, -1, -8))


def detect_subnet_broadcast(ip: str, prefix: int = 24) -> str:
    try:
        net = ipaddress.IPv4Network(f"{ip}/{prefix}", strict=False)
        return str(net.broadcast_address)
    except ValueError:
        return "255.255.255.255"


HOST_IP = detect_host_ip()
HOST_MAC = detect_host_mac()
HOST_NAME = socket.gethostname()
SUBNET_BROADCAST = detect_subnet_broadcast(HOST_IP, 24)
