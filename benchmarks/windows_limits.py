"""Restrict only this disposable benchmark process. No system-wide changes."""
from __future__ import annotations


def constrain(profile):
    import ctypes as c
    import os
    from ctypes import wintypes as w

    if os.name != "nt" or c.sizeof(c.c_void_p) != 8:
        raise OSError("Windows x64 only")

    class BasicLimits(c.Structure):
        _fields_ = [("process_time", c.c_longlong), ("job_time", c.c_longlong),
                    ("flags", w.DWORD), ("min_working_set", c.c_size_t), ("max_working_set", c.c_size_t),
                    ("active_count", w.DWORD), ("affinity", c.c_size_t), ("priority", w.DWORD),
                    ("scheduling", w.DWORD)]

    class ExtendedLimits(c.Structure):
        _fields_ = [("basic", BasicLimits), ("io_counters", c.c_ulonglong * 6),
                    ("commit", c.c_size_t), ("job_memory", c.c_size_t),
                    ("peak_commit", c.c_size_t), ("peak_job", c.c_size_t)]

    kernel = c.WinDLL("kernel32", use_last_error=True)

    def call(name, result, args, *values):
        fn = getattr(kernel, name)
        fn.argtypes = args
        fn.restype = result
        out = fn(*values)
        if not out:
            raise c.WinError(c.get_last_error())
        return out

    process = call("GetCurrentProcess", w.HANDLE, [])
    job = call("CreateJobObjectW", w.HANDLE, [c.c_void_p, w.LPCWSTR], None, None)
    try:
        def mask():
            enabled, system = c.c_size_t(), c.c_size_t()
            call("GetProcessAffinityMask", w.BOOL, [w.HANDLE, c.c_void_p, c.c_void_p],
                 process, c.byref(enabled), c.byref(system))
            return enabled.value

        initial = mask()
        cpus = [1 << i for i in range(64) if initial & (1 << i)]
        if len(cpus) < profile.vcpus:
            raise RuntimeError("Insufficient logical processors for this profile")
        bits = sum(cpus[:profile.vcpus])
        limits = ExtendedLimits()
        limits.basic.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        limits.commit = int(profile.ram_gb * 1024**3)
        call("SetInformationJobObject", w.BOOL, [w.HANDLE, c.c_int, c.c_void_p, w.DWORD],
             job, 9, c.byref(limits), c.sizeof(limits))
        call("AssignProcessToJobObject", w.BOOL, [w.HANDLE, w.HANDLE], job, process)
        call("SetProcessAffinityMask", w.BOOL, [w.HANDLE, c.c_size_t], process, bits)
        check = ExtendedLimits()
        call("QueryInformationJobObject", w.BOOL, [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p],
             job, 9, c.byref(check), c.sizeof(check), None)
        if mask() != bits or check.commit != limits.commit or not (check.basic.flags & 0x100):
            raise RuntimeError("Resource limits not in force")
        return dict(initial_cpus=len(cpus), allowed_logical_cpus=profile.vcpus,
                    private_commit_limit_bytes=check.commit)
    finally:
        # A job without KILL_ON_JOB_CLOSE survives as long as its process.
        call("CloseHandle", w.BOOL, [w.HANDLE], job)
