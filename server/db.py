"""Dual-dialect Database Layer (SQLite WAL / PostgreSQL 16) — 100% Real Data, Zero Dummy Seeds."""
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any, List, Optional, Tuple

from .config import ANSWERS_DIR, BOOT_DIR, DATABASE_URL, DB_ENGINE, DB_PATH, HOST_IP, HOST_MAC, HOST_NAME
from .security import normalize_mac

_LOCK = threading.RLock()
SCHEMA_VERSION = 3

# Legacy prototype IDs automatically purged on upgrade so no dummy rows ever linger
_LEGACY_LAB_IDS = ("lab-a", "lab-b", "lab-c")
_LEGACY_IMG_IDS = ("img-cs-win", "img-dual", "img-linux", "img-fresh")
_LEGACY_DRV_IDS = ("drv-dell-vmd", "drv-dell-nic", "drv-hp-nic", "drv-len-rst", "drv-wifi-ax")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _try_import_pg():
    try:
        import psycopg
        from psycopg.rows import dict_row
        return ("psycopg3", psycopg, dict_row)
    except ImportError:
        pass
    try:
        import psycopg2
        import psycopg2.extras
        return ("psycopg2", psycopg2, psycopg2.extras.RealDictCursor)
    except ImportError:
        return None


class DBConn:
    def __init__(self, engine: str = DB_ENGINE, dsn: str = DATABASE_URL):
        self.engine = engine
        self._pg_kind = None
        if engine == "postgres":
            pg = _try_import_pg()
            if not pg:
                raise RuntimeError("PostgreSQL URL configured but psycopg/psycopg2 is not installed.")
            self._pg_kind, mod, cursor_factory = pg
            self._raw = mod.connect(dsn)
            self._cursor_factory = cursor_factory
        else:
            self._raw = sqlite3.connect(str(DB_PATH), timeout=20, check_same_thread=False)
            self._raw.row_factory = sqlite3.Row
            self._raw.execute("PRAGMA journal_mode=WAL;")
            self._raw.execute("PRAGMA busy_timeout=15000;")
            self._raw.execute("PRAGMA foreign_keys=ON;")

    def _sql(self, query: str) -> str:
        if self.engine == "postgres":
            q = query.replace("?", "%s")
            q = q.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
            return q
        return query

    def execute(self, query: str, params: Tuple[Any, ...] = ()):
        q = self._sql(query)
        if self.engine == "postgres":
            cur = self._raw.cursor(cursor_factory=self._cursor_factory) if self._pg_kind == "psycopg2" else self._raw.cursor(row_factory=self._cursor_factory)
            cur.execute(q, params)
            return cur
        return self._raw.execute(q, params)

    def executemany(self, query: str, seq):
        q = self._sql(query)
        if self.engine == "postgres":
            cur = self._raw.cursor()
            cur.executemany(q, seq)
            return cur
        return self._raw.executemany(q, seq)

    def executescript(self, script: str):
        if self.engine == "postgres":
            cur = self._raw.cursor()
            cur.execute(script.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY"))
            return cur
        return self._raw.executescript(script)

    def upsert_setting(self, key: str, value: str):
        if self.engine == "postgres":
            self.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                (key, value),
            )
        else:
            self.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))

    def upsert_exclusion(self, mac: str, ip: Optional[str], label: str, locked_by_sys: int, ts: str):
        nm = normalize_mac(mac)
        if self.engine == "postgres":
            self.execute(
                """INSERT INTO exclusion_list (mac_address, cidr_or_ip, label, locked_by_sys, added_at)
                   VALUES (?,?,?,?,?) ON CONFLICT (mac_address) DO UPDATE
                   SET cidr_or_ip=EXCLUDED.cidr_or_ip, label=EXCLUDED.label, locked_by_sys=EXCLUDED.locked_by_sys""",
                (nm, ip, label, locked_by_sys, ts),
            )
        else:
            self.execute(
                """INSERT OR REPLACE INTO exclusion_list (mac_address, cidr_or_ip, label, locked_by_sys, added_at)
                   VALUES (?,?,?,?,?)""",
                (nm, ip, label, locked_by_sys, ts),
            )

    def commit(self):
        self._raw.commit()

    def close(self):
        self._raw.close()


def get_conn() -> DBConn:
    return DBConn()


def test_postgres_dsn(dsn: str) -> Tuple[bool, str]:
    pg = _try_import_pg()
    if not pg:
        return False, "Install psycopg[binary] (or psycopg2-binary) to connect directly to PostgreSQL 16."
    try:
        conn = DBConn(engine="postgres", dsn=dsn)
        row = conn.execute("SELECT version() AS ver").fetchone()
        conn.close()
        return True, str(row["ver"] if isinstance(row, dict) else row[0])
    except Exception as exc:
        return False, str(exc)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
  version         INTEGER PRIMARY KEY,
  applied_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  username        TEXT PRIMARY KEY,
  password_hash   TEXT NOT NULL,
  role            TEXT NOT NULL DEFAULT 'admin' CHECK (role IN ('admin', 'operator', 'viewer')),
  created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS labs (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL UNIQUE,
  subnet_cidr     TEXT NOT NULL,
  transport_type  TEXT NOT NULL CHECK (transport_type IN ('LAN_PXE', 'WIFI_BOOTSTRAP', 'MIXED')),
  grid_rows       INTEGER NOT NULL DEFAULT 5,
  grid_cols       INTEGER NOT NULL DEFAULT 8,
  igmp_snooping   INTEGER NOT NULL DEFAULT 1,
  created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS machines (
  id              TEXT PRIMARY KEY,
  lab_id          TEXT REFERENCES labs(id) ON DELETE SET NULL,
  hostname        TEXT NOT NULL,
  mac_address     TEXT NOT NULL UNIQUE,
  last_ip         TEXT,
  seat_row        INTEGER,
  seat_col        INTEGER,
  link_type       TEXT NOT NULL DEFAULT 'LAN' CHECK (link_type IN ('LAN', 'WIFI', 'UNKNOWN')),
  vendor          TEXT,
  model           TEXT,
  cpu             TEXT,
  disk_bytes      BIGINT,
  ram_bytes       BIGINT,
  latency_ms      INTEGER,
  is_virtual      INTEGER NOT NULL DEFAULT 0,
  is_gateway      INTEGER NOT NULL DEFAULT 0,
  power_state     TEXT NOT NULL DEFAULT 'OFFLINE' CHECK (power_state IN ('OFFLINE', 'ONLINE', 'BOOTING', 'SLEEPING')),
  is_protected    INTEGER NOT NULL DEFAULT 0,
  protect_reason  TEXT,
  last_seen_at    TEXT
);

CREATE TABLE IF NOT EXISTS exclusion_list (
  mac_address     TEXT PRIMARY KEY,
  cidr_or_ip      TEXT,
  label           TEXT NOT NULL,
  locked_by_sys   INTEGER NOT NULL DEFAULT 1,
  added_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS images (
  id               TEXT PRIMARY KEY,
  name             TEXT NOT NULL,
  mode             TEXT NOT NULL CHECK (mode IN ('CLONE', 'DUAL_BOOT', 'FRESH_INSTALL')),
  os_family        TEXT NOT NULL CHECK (os_family IN ('WINDOWS', 'LINUX', 'MACOS', 'DUAL_WIN_LINUX')),
  storage_path     TEXT NOT NULL,
  file_exists      INTEGER NOT NULL DEFAULT 0,
  raw_disk_bytes   BIGINT NOT NULL,
  min_disk_bytes   BIGINT NOT NULL,
  compressed_bytes BIGINT NOT NULL,
  compression      TEXT NOT NULL DEFAULT 'zstd-3',
  part_table_json  TEXT NOT NULL,
  sha256           TEXT NOT NULL,
  sysprep_done     INTEGER NOT NULL DEFAULT 0,
  created_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS driver_packs (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL DEFAULT '',
  vendor          TEXT NOT NULL,
  model_pattern   TEXT NOT NULL,
  pci_id_glob     TEXT NOT NULL,
  category        TEXT NOT NULL CHECK (category IN ('STORAGE', 'NETWORK', 'WIFI', 'CHIPSET', 'GPU')),
  os_target       TEXT NOT NULL,
  archive_path    TEXT NOT NULL,
  version         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS software_packages (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL,
  filename        TEXT NOT NULL,
  silent_args     TEXT NOT NULL DEFAULT '/S',
  size_bytes      BIGINT NOT NULL DEFAULT 0,
  sha256          TEXT NOT NULL,
  uploaded_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
  id              TEXT PRIMARY KEY,
  lab_id          TEXT REFERENCES labs(id),
  title           TEXT NOT NULL,
  mode            TEXT NOT NULL CHECK (mode IN ('CLONE', 'DUAL_BOOT', 'FRESH_INSTALL', 'WIPE')),
  image_id        TEXT REFERENCES images(id),
  transport       TEXT NOT NULL CHECK (transport IN ('MULTICAST', 'P2P', 'HTTP_UNICAST')),
  multicast_addr  TEXT,
  bandwidth_mbps  INTEGER DEFAULT 950,
  wipe_method     TEXT CHECK (wipe_method IN ('FAST_WIPEFS', 'SECURE_SSD_NVME', 'SECURE_HDD_SHRED')),
  options_json    TEXT NOT NULL,
  state           TEXT NOT NULL CHECK (state IN ('QUEUED', 'RUNNING', 'PAUSED', 'COMPLETED', 'PARTIAL_FAIL', 'CANCELLED')),
  confirm_token   TEXT,
  created_by      TEXT NOT NULL,
  started_at      TEXT,
  finished_at     TEXT
);

CREATE TABLE IF NOT EXISTS job_targets (
  job_id            TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  machine_id        TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
  assigned_hostname TEXT,
  phase             TEXT NOT NULL,
  progress_pct      REAL NOT NULL DEFAULT 0,
  speed_bps         BIGINT NOT NULL DEFAULT 0,
  eta_seconds       INTEGER,
  bytes_done        BIGINT NOT NULL DEFAULT 0,
  bytes_total       BIGINT NOT NULL DEFAULT 0,
  checkpoint_bytes  BIGINT NOT NULL DEFAULT 0,
  last_chunk_seq    INTEGER NOT NULL DEFAULT 0,
  error_code        TEXT,
  error_detail      TEXT,
  logs_json         TEXT NOT NULL DEFAULT '[]',
  retry_count       INTEGER NOT NULL DEFAULT 0,
  updated_at        TEXT NOT NULL,
  PRIMARY KEY (job_id, machine_id)
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  event_type      TEXT NOT NULL,
  actor           TEXT NOT NULL,
  job_id          TEXT,
  mac_address     TEXT,
  detail_json     TEXT NOT NULL,
  created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
  key             TEXT PRIMARY KEY,
  value           TEXT NOT NULL
);
"""


def _write_starter_boot_files():
    ipxe_file = BOOT_DIR / "boot.ipxe"
    if not ipxe_file.exists():
        ipxe_file.write_text(
            f"#!ipxe\ndhcp\nchain http://{HOST_IP}:8080/api/boot?mac=${{net0/mac}}&arch=${{buildarch}} || shell\n",
            encoding="utf-8",
        )


def _migrate_sqlite(conn: DBConn):
    if conn.engine != "sqlite":
        return
    m_cols = {r["name"] for r in conn.execute("PRAGMA table_info(machines)").fetchall()}
    for col, ddl in (
        ("latency_ms", "INTEGER"),
        ("is_virtual", "INTEGER NOT NULL DEFAULT 0"),
        ("is_gateway", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if m_cols and col not in m_cols:
            conn.execute(f"ALTER TABLE machines ADD COLUMN {col} {ddl}")
    cols_img = {r["name"] for r in conn.execute("PRAGMA table_info(images)").fetchall()}
    if cols_img and "file_exists" not in cols_img:
        conn.execute("ALTER TABLE images ADD COLUMN file_exists INTEGER NOT NULL DEFAULT 0")
    # Ensure legacy images table CHECK constraint accepts MACOS
    img_ddl = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='images'").fetchone()
    if img_ddl and img_ddl["sql"] and "MACOS" not in img_ddl["sql"]:
        conn.execute("PRAGMA foreign_keys=OFF;")
        conn.execute("PRAGMA legacy_alter_table=ON;")
        conn.execute("""CREATE TABLE IF NOT EXISTS images_new (
          id TEXT PRIMARY KEY, name TEXT NOT NULL,
          mode TEXT NOT NULL CHECK (mode IN ('CLONE', 'DUAL_BOOT', 'FRESH_INSTALL')),
          os_family TEXT NOT NULL CHECK (os_family IN ('WINDOWS', 'LINUX', 'MACOS', 'DUAL_WIN_LINUX')),
          storage_path TEXT NOT NULL, file_exists INTEGER NOT NULL DEFAULT 0,
          raw_disk_bytes BIGINT NOT NULL, min_disk_bytes BIGINT NOT NULL, compressed_bytes BIGINT NOT NULL,
          compression TEXT NOT NULL DEFAULT 'zstd-3', part_table_json TEXT NOT NULL, sha256 TEXT NOT NULL,
          sysprep_done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
        )""")
        conn.execute("INSERT INTO images_new SELECT id,name,mode,os_family,storage_path,file_exists,raw_disk_bytes,min_disk_bytes,compressed_bytes,compression,part_table_json,sha256,sysprep_done,created_at FROM images")
        conn.execute("DROP TABLE images")
        conn.execute("ALTER TABLE images_new RENAME TO images")
        conn.execute("PRAGMA legacy_alter_table=OFF;")
        conn.execute("PRAGMA foreign_keys=ON;")
    cols_drv = {r["name"] for r in conn.execute("PRAGMA table_info(driver_packs)").fetchall()}
    if cols_drv and "name" not in cols_drv:
        conn.execute("ALTER TABLE driver_packs ADD COLUMN name TEXT NOT NULL DEFAULT ''")
    cols_jt = {r["name"] for r in conn.execute("PRAGMA table_info(job_targets)").fetchall()}
    for col, ddl in (
        ("assigned_hostname", "TEXT"),
        ("checkpoint_bytes", "BIGINT NOT NULL DEFAULT 0"),
        ("last_chunk_seq", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if cols_jt and col not in cols_jt:
            conn.execute(f"ALTER TABLE job_targets ADD COLUMN {col} {ddl}")


def _purge_legacy_dummy_rows(conn: DBConn):
    """Permanently remove any old prototype/demo rows (LAB-A/B/C, fake images, JOB-204, etc.)."""
    # Remove targets for legacy LAB-A/B/C machines and dummy jobs
    conn.execute("DELETE FROM job_targets WHERE job_id IN ('JOB-204','JOB-203','JOB-202','JOB-201')")
    conn.execute("DELETE FROM jobs WHERE id IN ('JOB-204','JOB-203','JOB-202','JOB-201') OR created_by='Lab Simulation'")
    conn.execute("DELETE FROM machines WHERE id LIKE 'LAB-A-%' OR id LIKE 'LAB-B-%' OR id LIKE 'LAB-C-%'")
    conn.execute("DELETE FROM exclusion_list WHERE label LIKE 'Faculty PC (LAB-%'")
    conn.execute(
        f"DELETE FROM labs WHERE id IN ({','.join('?' * len(_LEGACY_LAB_IDS))})",
        _LEGACY_LAB_IDS,
    )
    conn.execute(
        f"DELETE FROM images WHERE id IN ({','.join('?' * len(_LEGACY_IMG_IDS))})",
        _LEGACY_IMG_IDS,
    )
    conn.execute(
        f"DELETE FROM driver_packs WHERE id IN ({','.join('?' * len(_LEGACY_DRV_IDS))})",
        _LEGACY_DRV_IDS,
    )
    conn.execute("DELETE FROM audit_logs WHERE job_id IN ('JOB-204','JOB-203','JOB-202','JOB-201') OR event_type='DEMO_LOADED'")
    # Clear stale active_job_id pointing at purged dummy job
    row = conn.execute("SELECT value FROM settings WHERE key='active_job_id'").fetchone()
    if row and row["value"] in ("JOB-204", "JOB-203", "JOB-202", "JOB-201"):
        conn.upsert_setting("active_job_id", "")


def init_db():
    _write_starter_boot_files()
    with _LOCK:
        conn = get_conn()
        try:
            conn.executescript(SCHEMA_SQL)
            _migrate_sqlite(conn)
            _purge_legacy_dummy_rows(conn)
            ts = now_iso()

            conn.upsert_exclusion(
                normalize_mac(HOST_MAC),
                HOST_IP,
                f"Master Control PC ({HOST_NAME})",
                1,
                ts,
            )
            if conn.engine == "sqlite":
                conn.execute("INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)", (SCHEMA_VERSION, ts))
            else:
                conn.execute("INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?) ON CONFLICT (version) DO NOTHING", (SCHEMA_VERSION, ts))

            defaults = {
                "multicast_addr": "239.255.10.200",
                "multicast_port_base": "9000",
                "default_bandwidth_mbps": "950",
                "auth_enabled": "0",
                "require_sysprep_win": "1",
                "audit_retention_days": "365",
            }
            for k, v in defaults.items():
                if not conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone():
                    conn.upsert_setting(k, v)
            conn.commit()
        finally:
            conn.close()


def clear_all_data():
    """Reset inventory/jobs/images cleanly (keeps Master PC lock & users)."""
    with _LOCK:
        conn = get_conn()
        try:
            for tbl in ("job_targets", "jobs", "audit_logs", "machines", "driver_packs", "images", "labs", "software_packages"):
                conn.execute(f"DELETE FROM {tbl}")
            conn.execute("DELETE FROM exclusion_list WHERE locked_by_sys=0")
            conn.upsert_setting("active_job_id", "")
            conn.upsert_exclusion(normalize_mac(HOST_MAC), HOST_IP, f"Master Control PC ({HOST_NAME})", 1, now_iso())
            conn.commit()
        finally:
            conn.close()


def get_setting(conn: DBConn, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    if not row:
        return default
    return row["value"] if isinstance(row, (dict, sqlite3.Row)) else row[0]


def scan_driver_inf_ids(zip_path) -> List[str]:
    import re
    import zipfile
    found = set()
    pat = re.compile(r"(VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4})", re.IGNORECASE)
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for name in zf.namelist():
                if name.lower().endswith(".inf"):
                    raw = zf.read(name)[:256 * 1024]
                    txt = raw.decode("utf-16-le", errors="ignore")
                    if "VEN_" not in txt.upper():
                        txt = raw.decode("utf-8", errors="ignore")
                    for m in pat.findall(txt):
                        found.add(m.upper())
    except Exception:
        pass
    return sorted(found)[:16]
