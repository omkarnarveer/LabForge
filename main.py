"""LabForge Desktop & Server Launcher (Portable .exe / Installed Setup / Headless)."""
import io
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

# Prevent NoneType crash in PyInstaller --noconsole mode
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

from server.app import create_app
from server.config import APP_NAME, APP_VERSION, ASSETS_DIR, DEFAULT_HTTP_PORT, EDITION, LOGS_DIR


def find_free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return preferred


def wait_for_server(port: int, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def main():
    headless = "--headless" in sys.argv
    browser_only = "--browser" in sys.argv
    port = find_free_port(DEFAULT_HTTP_PORT)

    app, socketio = create_app(http_port=port)
    url = f"http://127.0.0.1:{port}"

    def run_server():
        socketio.run(
            app,
            host="0.0.0.0",
            port=port,
            debug=False,
            use_reloader=False,
            allow_unsafe_werkzeug=True,
        )

    if headless:
        print(f"[{APP_NAME} v{APP_VERSION} ({EDITION})] Listening on {url}")
        run_server()
        return

    server_thread = threading.Thread(target=run_server, daemon=True, name="labforge-http")
    server_thread.start()
    wait_for_server(port)

    if browser_only:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass
        return

    try:
        import webview

        icon_path = ASSETS_DIR / "labforge.ico"
        webview.create_window(
            title=f"{APP_NAME} v{APP_VERSION} — Computer Lab OS Deployment ({EDITION.title()})",
            url=url,
            width=1360,
            height=840,
            min_size=(960, 620),
            resizable=True,
        )
        webview.start(
            gui="edgechromium" if os.name == "nt" else None,
            icon=str(icon_path) if icon_path.exists() else None,
        )
    except Exception as exc:
        try:
            (LOGS_DIR / "ui_fallback.log").write_text(f"WebView fallback: {exc}\n", encoding="utf-8")
        except OSError:
            pass
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass
    finally:
        try:
            app.extensions["net_mgr"].stop_all()
            app.extensions["orch"].stop()
        except Exception:
            pass


if __name__ == "__main__":
    main()
