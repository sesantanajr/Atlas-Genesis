"""Load native scoring and the bounded in-memory Studio ABI from our package."""
from __future__ import annotations

from ctypes import CDLL, POINTER, c_char_p, c_double, c_int32, c_size_t, c_uint32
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
    # Older scoring libraries do not have the text API. Keep the portable
    # engine available when using an earlier installation.
    if hasattr(lib, "atlas_studio_v1"):
        run = lib.atlas_studio_v1
        run.argtypes = [u, u, c_char_p, c_size_t, POINTER(u), c_size_t]
        run.restype = c_int32

        def studio(op, text, seed=0):
            source = text.encode("utf-8")
            result = (u * 360)()
            count = run(op, seed, source, len(source), result, len(result))
            if not 0 <= count <= len(result):
                raise ValueError("invalid Studio input")
            return result[:count]

        policy.studio = studio
    return policy
