"""Start Atlas Lab: ``python -m atlas_lab`` or ``atlas-lab``."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from atlas_genesis import __version__
from atlas_genesis.compute.profiles import PROFILES

from .server import LabApp

DEFAULT_PORT = 8765
DEFAULT_PROFILE = "medium-8gb"


def default_data_dir() -> Path:
    """Per-user folder for the Lab's memory, so it persists between runs."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "AtlasGenesis"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "AtlasGenesis"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "atlas-genesis"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="atlas-lab",
        description="Atlas Lab - the local test app of Atlas Genesis. Serves a web app on "
                    "this computer only (loopback) and prints its address.")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--db", help="memory file (SQLite). Default: atlas-lab.db in "
                                 f"{default_data_dir()}")
    ap.add_argument("--profile", default=DEFAULT_PROFILE, choices=sorted(PROFILES),
                    help=f"resource profile (default {DEFAULT_PROFILE})")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help=f"port on the loopback interface (default {DEFAULT_PORT})")
    ap.add_argument("--ipv6", action="store_true", help="listen on ::1 instead of 127.0.0.1")
    ap.add_argument("--no-autopilot", action="store_true",
                    help="do not consolidate automatically when idle")
    ap.add_argument("--idle-seconds", type=float, default=20.0,
                    help="idle time before automatic consolidation (default 20)")
    ap.add_argument("--verbose", action="store_true", help="log every HTTP request")
    args = ap.parse_args(argv)

    if args.db:
        db = Path(args.db).expanduser()
    else:
        db = default_data_dir() / "atlas-lab.db"
    db.parent.mkdir(parents=True, exist_ok=True)

    app = LabApp(str(db), args.profile, autopilot=not args.no_autopilot,
                 idle_seconds=args.idle_seconds, verbose=args.verbose)
    try:
        app.start("::1" if args.ipv6 else "127.0.0.1", args.port)
    except OSError as exc:
        print(f"atlas-lab: cannot listen on port {args.port} ({exc}). "
              "Is Atlas Lab already running? Try --port with another number.",
              file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"atlas-lab: {exc}", file=sys.stderr)
        return 2
    print(f"Atlas Lab {__version__}")
    print(f"  open      {app.url}")
    print(f"  memory    {db}")
    print(f"  profile   {args.profile}"
          f"{'' if not args.no_autopilot else '  (automatic consolidation off)'}")
    print("  Press Ctrl+C to stop. Only this computer can reach the app.", flush=True)
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Atlas Lab...", flush=True)
    finally:
        app.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
