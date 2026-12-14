"""Hard value limits of the ACR sandbox.

The ACR has no general recursion, no I/O and no host-language escape hatch,
so every program terminates. These limits additionally bound the *size* of
every intermediate value, which bounds time and memory per evaluation.
Exceeding a limit raises :class:`EvalError`; the enumerator treats that as
"this candidate does not exist".
"""
from __future__ import annotations

MAX_INT = 10**9          # |integers| must stay below this
MAX_LEN = 256            # maximum length of any list value
MAX_RANGE = 64           # maximum argument of `range`


class EvalError(Exception):
    """A program step violated the ACR semantics or a sandbox limit."""


def check_int(v: int) -> int:
    if v > MAX_INT or v < -MAX_INT:
        raise EvalError("integer out of sandbox range")
    return v


def check_list(t: tuple) -> tuple:
    if len(t) > MAX_LEN:
        raise EvalError("list longer than sandbox limit")
    return t
