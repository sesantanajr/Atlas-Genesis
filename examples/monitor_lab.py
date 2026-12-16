"""Compatibility entry point for the local synthetic monitoring demo."""
from atlas_lab.monitor_demo import NoActions, SimulatedFleet, main, start

__all__ = ["NoActions", "SimulatedFleet", "start", "main"]

if __name__ == "__main__":
    main(default_port=18765)
