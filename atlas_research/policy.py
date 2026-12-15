"""Use the packaged Rust decision functions. Only primitive numbers cross the ABI."""
from __future__ import annotations

from ctypes import CDLL, c_double, c_uint32
from pathlib import Path
import sys

from atlas_genesis.knowledge.adaptive import Policy


def load_policy():
    name = {"win32": "atlas_policy.dll", "darwin": "libatlas_policy.dylib"}.get(sys.platform, "libatlas_policy.so")
    path = Path(__file__).resolve().with_name(name)
    if not path.is_file():
        return Policy()
    lib = CDLL(str(path))
    policy = Policy()
    policy.engine = "Rust"
    u, d = c_uint32, c_double
    for method, signature in (("affinity", [u, u, u]), ("decay", [d, d]),
                              ("rank", [d, d, d]), ("retention", [u, u, d]), ("interval", [u, d, u])):
        fn = getattr(lib, "atlas_" + method)
        fn.argtypes = signature
        fn.restype = d
        setattr(policy, method, fn)
    return policy
