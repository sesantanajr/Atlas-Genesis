"""Atlas Genesis - Universal Adaptive Intelligence (research prototype).

One intelligence. Continuous evolution. Minimal computation.

Public API::

    from atlas_genesis import AtlasGenesis, AtlasConfig, Task
    from atlas_genesis.language.controlled import parse_examples

    with AtlasGenesis("atlas.db") as atlas:
        result = atlas.solve(parse_examples("[1, 2, 3] -> [3, 2, 1]; [5, 4] -> [4, 5]"))
        print(result.program_text, result.confidence)

See README.md and docs/ for the architecture, the scientific hypotheses and
the measured results (positive and negative).
"""
from .core.atlas import AtlasConfig, AtlasGenesis
from .core.task import Task
from .reasoning.engine import SolveResult

__version__ = "0.7.0"
__all__ = ["AtlasGenesis", "AtlasConfig", "Task", "SolveResult", "__version__"]
