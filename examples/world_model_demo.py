"""World model: learn dynamics by intervention, plan, ask counterfactuals.

    python examples/world_model_demo.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas_genesis import AtlasConfig, AtlasGenesis  # noqa: E402
from atlas_genesis.world_model.model import WorldModel  # noqa: E402


def warehouse(state, action):
    """The real environment. Its rules are hidden from Atlas Genesis."""
    if action == "receive_3":
        return tuple(sorted(state + (3,)))
    if action == "ship_smallest":
        if not state:
            raise ValueError("empty")
        return tuple(sorted(state))[1:]
    if action == "double_stock":
        return tuple(2 * x for x in state)
    raise KeyError(action)


with AtlasGenesis(":memory:", AtlasConfig(profile="small-4gb")) as atlas:
    wm = WorldModel(atlas, "warehouse")
    log = wm.explore(warehouse, ["receive_3", "ship_smallest", "double_stock"],
                     seed_states=[(3, 1), (4, 2, 9), (7,), (1, 1, 6)])
    for entry in log:
        print(f"{entry['action']:14s} learned {entry['program']}  "
              f"(experiments run: {entry['experiments']}, confidence {entry['confidence']:.2f})")
    print("one-step accuracy on unseen states:",
          wm.accuracy(warehouse, [(2, 8), (5, 3, 1), (6,), (9, 0, 4)]))
    plan = wm.plan((1, 3), lambda s: s == (3, 6), max_depth=4)
    print("plan from (1, 3) to (3, 6):", plan, "->", wm.simulate((1, 3), plan)[-1])
    cf = wm.counterfactual((3, 1), ["receive_3", "double_stock"], 1, "ship_smallest")
    print("counterfactual: had we shipped instead of doubling at step 2:",
          cf["actual"][-1], "would have been", cf["counterfactual"][-1])
