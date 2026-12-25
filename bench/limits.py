"""Make this laptop behave like a basic office PC: 4 cores, no graphics card,
a memory ceiling, and optionally low priority (office hours).

Child processes (llama-server) inherit the core and memory limits.
"""
from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

import psutil

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"  # hide the NVIDIA card from every library

_k32 = ctypes.WinDLL("kernel32", use_last_error=True) if sys.platform == "win32" else None
_JOB = None


class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _BasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD)]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", _BasicLimits),
                ("IoInfo", _IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


_EXTENDED_INFO = 9
_LIMIT_JOB_MEMORY = 0x200
_KILL_ON_CLOSE = 0x2000


def office_cores(n: int = 4) -> list[int]:
    """n physical cores, one logical CPU each (no hyper-threading twins)."""
    logical = psutil.cpu_count(logical=True)
    physical = psutil.cpu_count(logical=False) or logical
    step = logical // physical if physical else 1
    return [i * step for i in range(n)]


def _cap_memory(gb: float) -> None:
    global _JOB
    k = _k32
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                          ctypes.c_void_p, wintypes.DWORD]
    job = k.CreateJobObjectW(None, None)
    info = _ExtendedLimits()
    info.BasicLimitInformation.LimitFlags = _LIMIT_JOB_MEMORY | _KILL_ON_CLOSE
    info.JobMemoryLimit = int(gb * 1024 ** 3)
    if not k.SetInformationJobObject(job, _EXTENDED_INFO, ctypes.byref(info),
                                     ctypes.sizeof(info)):
        raise OSError(ctypes.get_last_error(), "SetInformationJobObject failed")
    if not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
    _JOB = job


def job_peak_memory_gb() -> float | None:
    """Peak committed memory of this process and its children together."""
    if _JOB is None:
        return None
    info = _ExtendedLimits()
    _k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                               ctypes.c_void_p, wintypes.DWORD,
                                               ctypes.c_void_p]
    _k32.QueryInformationJobObject(_JOB, _EXTENDED_INFO, ctypes.byref(info),
                                   ctypes.sizeof(info), None)
    return info.PeakJobMemoryUsed / 1024 ** 3


def apply(cores: int = 4, mem_gb: float = 6.0, low_priority: bool = False) -> dict:
    proc = psutil.Process()
    cpus = office_cores(cores)
    proc.cpu_affinity(cpus)
    if low_priority:
        proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    if _k32 is not None and mem_gb:
        _cap_memory(mem_gb)
    return {"cpus": cpus, "mem_cap_gb": mem_gb, "low_priority": low_priority,
            "gpu_hidden": True}
