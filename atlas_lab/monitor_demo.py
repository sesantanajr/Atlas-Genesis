"""Private demonstration with an explicit simulated clock and read-only inventory.

Run with python -m atlas_lab.monitor_demo --port 0
Use Enter for the next sample. Type restart or quit in the terminal.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from atlas_genesis.commitments import Device, Group, Inventory, Scope, Snapshot
from atlas_lab.server import LabApp


class SimulatedFleet:
    scope = Scope()
    groups = (Group("notebooks", "Piloto móvel", 24, "Windows 11"),
              Group("desktops", "Piloto escritório", 6, "Windows 10"))
    offsets = (0, 300, 600, 900, 1200, 7200)
    start = datetime.fromisoformat("2026-11-09T14:00:00-03:00").timestamp()

    def __init__(self):
        self.step = 0
        self._extra = 0

    def clock(self):
        return self.start + self.offsets[self.step] + self._extra

    def catalogue(self, now):
        samples = []
        for group in self.groups:
            devices = tuple(Device(f"{group.key}-{i}", f"PC-{i:02d}",
                                   self.start - 7200 if self.step <= 2 and i == 1 else now - 30)
                            for i in range(1, group.count + 1))
            samples.append(Snapshot(f"sim-{self.step}-{self._extra}", group.key, now, devices,
                                    "unavailable" if self.step == 1 else ""))
        return Inventory(self.scope, "Inventário simulado", self.groups, tuple(samples))

    def advance(self, app):
        def check(atlas, job):
            # Include every five-minute sample in the final accelerated interval.
            if self.step == len(self.offsets) - 2:
                for delta in range(300, self.offsets[-1] - self.offsets[-2], 300):
                    self._extra = delta
                    app.worker.check_goals()
                self._extra = 0
            self.step = min(len(self.offsets) - 1, self.step + 1)
            app.worker.check_goals()
        job = app.worker.submit("chat", check)
        if not job.wait(10) or job.state != "done":
            raise RuntimeError("check failed")


class NoActions:
    def execute(self, *args, **kwargs):
        return {"status": "denied", "message": "Simulação sem ações do sistema."}


def start(db, fleet, port):
    app = LabApp(str(db), "test", autopilot=False, host_actions=NoActions(),
                 clock=fleet.clock, catalogue=fleet.catalogue)
    port = app.start(port=port, background=True)
    app.research.update({"internet": "deny"})
    return app, port


def main(default_port=0):
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--show-test-db", action="store_true",
                        help="display the temporary synthetic database path in a private terminal")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / "synthetic.db"
        fleet = SimulatedFleet()
        app, port = start(db, fleet, args.port)
        try:
            print(f"Simulação local http://127.0.0.1:{port}/ · Enter / restart / quit", flush=True)
            if args.show_test_db:
                print(f"Banco temporário de teste · {db}", flush=True)
            for line in sys.stdin:
                command = line.strip()
                if command == "quit":
                    break
                if command == "restart":
                    app.stop()
                    app, port = start(db, fleet, port)
                else:
                    fleet.advance(app)
                print(f"Simulação · etapa {fleet.step}", flush=True)
        finally:
            app.stop()


if __name__ == "__main__":
    main()
