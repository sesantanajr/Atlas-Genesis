"""Atlas Genesis for Windows: ``pythonw -m atlas_desktop`` (the Start menu shortcut).

Starts the local server (loopback only) and opens the app in a window of its
own. When the window closes, the server stops and the memory is saved.

    python -m atlas_desktop               open the app
    python -m atlas_desktop --selftest    check the installation and exit
    python -m atlas_desktop --no-window   serve only (open the printed address)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
import urllib.request
from pathlib import Path

from atlas_genesis import __version__
from atlas_genesis.compute.profiles import PROFILES

from . import window
from .actions import HostActions

APP_NAME = "Atlas Genesis"
PREFERRED_PORT = 8765
IDLE_LIMIT = 90.0      # seconds without any request from a window before stopping
GOODBYE_GRACE = 6.0    # seconds after a window closed before stopping (reloads come back)


def data_dir() -> Path:
    from atlas_lab.__main__ import default_data_dir
    return default_data_dir()


def _quiet_streams(log_file: Path) -> None:
    """pythonw has no console: send output to a log file instead of nowhere."""
    if sys.stdout is None or sys.stderr is None:
        fh = open(log_file, "a", encoding="utf-8", buffering=1)  # noqa: SIM115 - process lifetime
        sys.stdout = sys.stdout or fh
        sys.stderr = sys.stderr or fh
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _running_instance(info_file: Path):
    """The address of an Atlas Genesis already running for this user, if any."""
    try:
        info = json.loads(info_file.read_text(encoding="utf-8"))
        url = f"http://127.0.0.1:{int(info['port'])}/"
    except (OSError, ValueError, KeyError, TypeError):
        return None
    req = urllib.request.Request(url + "api/status", headers={"X-Atlas-Lab": "1"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=2) as resp:
            if resp.status == 200 and "version" in json.loads(resp.read().decode("utf-8")):
                return url
    except (OSError, ValueError):
        return None
    return None


def _set_app_id() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AtlasGenesis.Desktop")
        except (OSError, AttributeError):
            pass


def serve(args) -> int:
    from atlas_lab.server import LabApp

    base = Path(args.data).expanduser() if args.data else data_dir()
    base.mkdir(parents=True, exist_ok=True)
    _quiet_streams(base / "desktop.log")
    info_file = base / "desktop.json"
    existing = _running_instance(info_file)
    if existing and not args.no_window:
        print(f"{APP_NAME} is already running at {existing}; opening a window.")
        if window.open_window(existing, base / "window-profile") is None:
            import webbrowser
            webbrowser.open(existing)
        return 0

    updater = None
    if sys.platform == "win32" and not args.no_window and not args.studio:
        from .updater import UpdateManager
        updater = UpdateManager(base / "updates", __version__)
    app = LabApp(str(base / "atlas-lab.db"), args.profile, host_actions=HostActions(), updater=updater)
    port = args.port
    try:
        port = app.start("127.0.0.1", port, background=True)
    except OSError:
        port = app.start("127.0.0.1", 0, background=True)   # preferred port taken
    url = app.url
    info_file.write_text(json.dumps({"port": port, "pid": os.getpid(), "version": __version__}),
                         encoding="utf-8")
    print(f"{APP_NAME} {__version__} at {url} (memory: {base / 'atlas-lab.db'})", flush=True)
    proc = None
    try:
        if args.no_window:
            print("Press Ctrl+C to stop.", flush=True)
            while True:
                time.sleep(3600)
        proc = window.open_window(url, base / "window-profile")
        if proc is None:
            import webbrowser
            webbrowser.open(url)
            window.message_box(APP_NAME, "Atlas Genesis está aberto no seu navegador.\n"
                                         "Clique em OK para encerrar.\n\n"
                                         "Atlas Genesis is open in your browser.\nClick OK to quit.")
            return 0
        _wait_for_windows(app, proc)
    except KeyboardInterrupt:
        pass
    finally:
        print("Stopping...", flush=True)
        app.stop()
        try:
            info_file.unlink()
        except OSError:
            pass
        if app.pending_installer and sys.platform == "win32":
            # Normal Windows Installer UI and UAC; no shell, silent flags or bypass.
            try:
                if proc is not None and proc.poll() is None:
                    proc.terminate()
                os.startfile(str(updater.installer()))
            except Exception as exc:
                window.message_box(APP_NAME, "Não foi possível abrir o instalador: " + str(exc))
    return 0


def _wait_for_windows(app, proc) -> None:
    """Until the window process ends, or no window has talked to us for a while."""
    started = time.monotonic()
    while True:
        time.sleep(1.0)
        if app.pending_installer:
            return
        now = time.monotonic()
        if proc.poll() is not None and now - started > 5:
            # The browser may hand the window to a process it already had; keep
            # serving while a page still polls.
            if not app.last_request or now - app.last_request > 8:
                return
        if app.goodbye and now - app.goodbye > GOODBYE_GRACE and app.last_request <= app.goodbye:
            return
        if app.last_request and now - app.last_request > IDLE_LIMIT:
            return
        if not app.last_request and now - started > 120:
            return  # the window never connected


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="atlas-desktop", description=f"{APP_NAME} desktop app")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--selftest", action="store_true", help="check the installation and exit")
    ap.add_argument("--no-window", action="store_true", help="serve only, do not open a window")
    ap.add_argument("--port", type=int, default=PREFERRED_PORT)
    ap.add_argument("--profile", default="medium-8gb", choices=sorted(PROFILES))
    ap.add_argument("--data", help="data folder (default: the per-user Atlas Genesis folder)")
    ap.add_argument("--studio", action="store_true", help="isolated preview with MSI updates disabled")
    args = ap.parse_args(argv)
    if args.studio and not args.data:
        args.data = str(data_dir().with_name("AtlasGenesisStudio"))
    _set_app_id()
    if args.selftest:
        from .selftest import run_selftest
        return run_selftest()
    try:
        return serve(args)
    except Exception:  # noqa: BLE001 - last resort for a GUI process without console
        text = traceback.format_exc()
        print(text, file=sys.stderr, flush=True)
        window.message_box(APP_NAME, "Atlas Genesis não conseguiu iniciar / could not start.\n\n"
                           + text[-1500:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
