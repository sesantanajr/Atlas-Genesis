"""Opt-in pause/resume companion for a running Lab and a disposable CLI demo."""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from wsgiref.simple_server import make_server

from . import monitor_demo
from .presenter import Presenter
from .private import Companion


def serve(lab, host, device, goals, control_goals):
    """Run on the operator's terminal alongside an existing, authorised Lab.

    Only the private WSGI listener can be proxied. The Lab stays on loopback.
    The worker supplies the original inventory source when resuming a goal.
    """
    if not sys.stdout.isatty() or not (control_goals or lab.presenter):
        raise ValueError("interactive terminal and explicit controlled goals required")
    app = Companion(lab.db_path, host, device, goals, scope=lab.worker.scope,
                    control_goals=control_goals, worker=lab.worker, presenter=lab.presenter)
    with make_server("127.0.0.1", 18766, app) as server:
        if app.presenter:
            print("Canvas · apenas avançar e voltar páginas")
        else:
            print("Pausa e retomada autorizadas para", sorted(app.controls))
        print("Código de uso único, válido por dois minutos", app.pair(), flush=True)
        try:
            server.serve_forever()
        finally:
            app.revoke()


def main():
    parser = argparse.ArgumentParser(description="Temporary simulation. No real inventory or desktop actions.")
    parser.add_argument("--host", required=True)
    parser.add_argument("--device", required=True)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--demo", action="store_true")
    modes.add_argument("--canvas", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        if args.canvas:
            from .server import LabApp
            lab = LabApp(str(Path(folder) / "presentation.db"), autopilot=False,
                         host_actions=monitor_demo.NoActions())
            lab.presenter = Presenter()
            lab.start(port=0, background=True)
            lab.research.update({"internet": "deny"})
        else:
            fleet = monitor_demo.SimulatedFleet()
            lab, _ = monitor_demo.start(Path(folder) / "demo.db", fleet, 0)
        try:
            if args.canvas:
                print("Abra o Canvas e clique em Apresentar ·", lab.url)
                print("Sessão temporária. Exporte alterações antes de encerrar.")
                serve(lab, args.host, args.device, [], [])
                return
            for msg in ["Acompanhe o piloto até 16h. Avise após duas horas sem sincronizar.",
                        "Os 24 notebooks com Windows 11"]:
                job = lab.h_chat({}, {"message": msg, "lang": "pt-BR"})["job"]
                if job["state"] != "done":
                    raise RuntimeError("demo setup failed")
            print("Simulação local ·", lab.url)
            serve(lab, args.host, args.device, [1], [1])
        except KeyboardInterrupt:
            pass
        finally:
            lab.stop()


if __name__ == "__main__":
    main()
