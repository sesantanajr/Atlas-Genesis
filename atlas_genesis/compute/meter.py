"""Measurement of real resource consumption.

Nothing here is estimated silently: a quantity that cannot be measured on the
current platform is reported as ``None``.
"""
from __future__ import annotations

import os
import sys
import time
import tracemalloc
from typing import Optional


def peak_rss_mb() -> Optional[float]:
    """Peak resident memory of this process in MiB, or None if unavailable.

    POSIX: ``getrusage``. Windows: ``GetProcessMemoryInfo`` (peak working
    set) through ctypes - the only use of ctypes in the code base, read-only.
    """
    try:
        import resource  # POSIX only
    except ImportError:
        if sys.platform != "win32":
            return None
        info = _windows_memory_mb()
        return None if info is None else info[0]
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports KiB, macOS reports bytes.
    return peak / 1024.0 if sys.platform != "darwin" else peak / (1024.0 * 1024.0)


def current_rss_mb() -> Optional[float]:
    """Resident memory of this process *now*, in MiB, or None if unavailable.

    Linux: ``/proc/self/status`` (VmRSS). Windows: ``GetProcessMemoryInfo``
    (working set). Other systems (macOS): None - the standard library has no
    portable reader and this module does not guess.
    """
    if sys.platform == "win32":
        info = _windows_memory_mb()
        return None if info is None else info[1]
    try:
        with open("/proc/self/status", encoding="ascii", errors="replace") as fh:
            for line in fh:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024.0
    except (OSError, ValueError, IndexError):
        return None
    return None


def _windows_memory_mb():
    """(peak working set, working set) in MiB, or None."""
    try:
        import ctypes
        from ctypes import wintypes

        class _PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

        k32 = ctypes.WinDLL("kernel32")
        psapi = ctypes.WinDLL("psapi")
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PMC),
                                               wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            mib = 1024.0 * 1024.0
            return pmc.PeakWorkingSetSize / mib, pmc.WorkingSetSize / mib
    except (OSError, AttributeError, ValueError):
        return None
    return None


_RAPL = "/sys/class/powercap/intel-rapl:0/energy_uj"


def read_energy_uj() -> Optional[int]:
    """Package energy counter (Intel RAPL on Linux) if readable, else None."""
    try:
        with open(_RAPL, "r", encoding="ascii") as fh:
            return int(fh.read().strip())
    except (OSError, ValueError):
        return None


class Meter:
    """Context manager measuring CPU time, wall time and (optionally) memory."""

    def __init__(self, trace_memory: bool = False):
        self.trace_memory = trace_memory
        self.cpu_s = 0.0
        self.wall_s = 0.0
        self.peak_traced_mb: Optional[float] = None
        self.energy_j: Optional[float] = None

    def __enter__(self):
        self._c0 = time.process_time()
        self._w0 = time.perf_counter()
        self._e0 = read_energy_uj()
        self._started_trace = False
        if self.trace_memory and not tracemalloc.is_tracing():
            tracemalloc.start()
            self._started_trace = True
        if self.trace_memory:
            tracemalloc.reset_peak()
        return self

    def __exit__(self, *exc):
        self.cpu_s = time.process_time() - self._c0
        self.wall_s = time.perf_counter() - self._w0
        e1 = read_energy_uj()
        if self._e0 is not None and e1 is not None and e1 >= self._e0:
            self.energy_j = (e1 - self._e0) / 1e6
        if self.trace_memory:
            _, peak = tracemalloc.get_traced_memory()
            self.peak_traced_mb = peak / (1024 * 1024)
            if self._started_trace:
                tracemalloc.stop()
        return False


def _processor_name() -> Optional[str]:
    """CPU model, read without starting a process.

    The ``processor`` and ``platform`` helpers of the standard ``platform``
    module run ``uname -p`` in a subprocess on Linux and macOS, so they are
    avoided: the package never creates processes (see tests/test_security.py).
    """
    if sys.platform == "win32":
        return os.environ.get("PROCESSOR_IDENTIFIER") or None
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
            for line in f:
                key = line.split(":", 1)[0].strip().lower()
                if key in ("model name", "hardware", "cpu model", "processor") and ":" in line:
                    value = line.split(":", 1)[1].strip()
                    if value and not value.isdigit():
                        return value
    except OSError:
        pass
    return None


def environment() -> dict:
    """Description of the machine a measurement was taken on."""
    import platform
    info = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": f"{platform.system()}-{platform.release()}-{platform.version()}",
        "machine": platform.machine(),
        "processor": _processor_name(),
        "logical_cpus": os.cpu_count(),
        "energy_counter": read_energy_uj() is not None,
    }
    return info
