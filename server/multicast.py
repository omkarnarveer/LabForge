"""Production LFMC UDP Multicast sender with NAK repair channel & resume-from-chunk support."""
import hashlib
import math
import socket
import struct
import threading
import time
from pathlib import Path
from typing import Callable, Optional

# Frame: magic(4s 'LFMC'), type(B: 1=DATA, 2=EOF, 3=REPAIR), reserved(B), seq(I), total(I), payload_len(H)
HEADER_FMT = "!4sBBIIH"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
MAGIC = b"LFMC"
PKT_DATA = 1
PKT_EOF = 2
PKT_REPAIR = 3
CHUNK_SIZE = 1360


class MulticastSession:
    """Streams multi-GB (8.6 GB ISO / 30-50 GB clone) files over UDP multicast with live NAK repair."""

    def __init__(
        self,
        file_path: Path,
        group_ip: str = "239.255.10.200",
        port: int = 9000,
        bandwidth_mbps: int = 850,
        ttl: int = 2,
        start_chunk: int = 0,
        on_progress: Optional[Callable[[float, float, int, int], None]] = None,
    ):
        self.file_path = Path(file_path)
        self.group_ip = group_ip
        self.port = port
        self.repair_port = port + 1
        self.bandwidth_mbps = max(10, int(bandwidth_mbps))
        self.ttl = ttl
        self.start_chunk = max(0, int(start_chunk))
        self.on_progress = on_progress
        self._cancel = threading.Event()
        self.running = False
        self.bytes_sent = 0
        self.last_chunk = self.start_chunk
        self.repaired_chunks = 0
        self.sha256_hex = ""

    def cancel(self):
        self._cancel.set()

    def _run_nak_repair_listener(self, tx_sock: socket.socket, total_chunks: int):
        """Listens on repair_port for slave NAK requests ('NAK:12,13,44') and retransmits missing chunks."""
        rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        rx.settimeout(0.5)
        try:
            rx.bind(("0.0.0.0", self.repair_port))
        except OSError:
            rx.close()
            return
        try:
            with self.file_path.open("rb") as fh:
                while self.running and not self._cancel.is_set():
                    try:
                        data, _ = rx.recvfrom(2048)
                    except socket.timeout:
                        continue
                    txt = data.decode("ascii", errors="ignore").strip()
                    if not txt.startswith("NAK:"):
                        continue
                    for tok in txt[4:].split(",")[:64]:
                        try:
                            seq = int(tok)
                        except ValueError:
                            continue
                        if 0 <= seq < total_chunks:
                            fh.seek(seq * CHUNK_SIZE)
                            chunk = fh.read(CHUNK_SIZE)
                            hdr = struct.pack(HEADER_FMT, MAGIC, PKT_REPAIR, 0, seq, total_chunks, len(chunk))
                            tx_sock.sendto(hdr + chunk, (self.group_ip, self.port))
                            self.repaired_chunks += 1
        finally:
            rx.close()

    def send_blocking(self) -> dict:
        if not self.file_path.exists():
            return {"ok": False, "error": f"Image file missing: {self.file_path}"}

        self.running = True
        total_bytes = self.file_path.stat().st_size
        total_chunks = max(1, math.ceil(total_bytes / CHUNK_SIZE))
        target_bps = (self.bandwidth_mbps * 1_000_000) / 8.0
        hasher = hashlib.sha256()

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        try:
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, struct.pack("b", self.ttl))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 0)
            repair_thread = threading.Thread(
                target=self._run_nak_repair_listener, args=(sock, total_chunks), daemon=True, name="lf-mcast-nak"
            )
            repair_thread.start()

            start = time.monotonic()
            last_report = start
            sent_bytes = self.start_chunk * CHUNK_SIZE
            seq = self.start_chunk

            with self.file_path.open("rb") as fh:
                if self.start_chunk > 0:
                    fh.seek(sent_bytes)
                while not self._cancel.is_set():
                    chunk = fh.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    if self.start_chunk == 0:
                        hasher.update(chunk)
                    hdr = struct.pack(HEADER_FMT, MAGIC, PKT_DATA, 0, seq, total_chunks, len(chunk))
                    sock.sendto(hdr + chunk, (self.group_ip, self.port))
                    sent_bytes += len(chunk)
                    self.bytes_sent = sent_bytes
                    self.last_chunk = seq
                    seq += 1

                    # Pace control for stable lab switch queues
                    delta_bytes = sent_bytes - (self.start_chunk * CHUNK_SIZE)
                    elapsed = time.monotonic() - start
                    expected = delta_bytes / target_bps
                    if expected > elapsed:
                        time.sleep(expected - elapsed)

                    now = time.monotonic()
                    if self.on_progress and (now - last_report >= 0.4):
                        pct = min(100.0, (sent_bytes / max(1, total_bytes)) * 100.0)
                        mbps = (delta_bytes / max(0.001, now - start)) / (1024 * 1024)
                        self.on_progress(pct, mbps, sent_bytes, seq)
                        last_report = now

            if self._cancel.is_set():
                return {"ok": False, "cancelled": True, "bytesSent": sent_bytes, "lastChunk": self.last_chunk}

            digest = hasher.hexdigest() if self.start_chunk == 0 else "RESUMED_TAIL"
            self.sha256_hex = digest
            eof_payload = digest.encode("ascii")
            eof_hdr = struct.pack(HEADER_FMT, MAGIC, PKT_EOF, 0, total_chunks, total_chunks, len(eof_payload))
            for _ in range(3):
                sock.sendto(eof_hdr + eof_payload, (self.group_ip, self.port))
                time.sleep(0.02)

            if self.on_progress:
                elapsed = max(0.001, time.monotonic() - start)
                delta_bytes = max(0, sent_bytes - self.start_chunk * CHUNK_SIZE)
                self.on_progress(100.0, (delta_bytes / elapsed) / (1024 * 1024), sent_bytes, seq)

            return {
                "ok": True,
                "group": f"{self.group_ip}:{self.port}",
                "bytesSent": sent_bytes,
                "chunks": seq,
                "repairedChunks": self.repaired_chunks,
                "sha256": digest,
            }
        except OSError as exc:
            return {"ok": False, "error": str(exc), "lastChunk": self.last_chunk}
        finally:
            self.running = False
            sock.close()
