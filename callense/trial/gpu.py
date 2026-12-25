"""Use the graphics card when it works; otherwise fall back to the processor."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import config

_done = False


def add_cuda_libraries() -> None:
    """Let Whisper find NVIDIA's cuBLAS and cuDNN (installed as Python packages)."""
    global _done
    if _done:
        return
    _done = True
    dirs = [config.TOOLS / "llama.cpp-cuda"]
    for base in map(Path, sys.path):
        nv = base / "nvidia"
        if nv.is_dir():
            dirs += [p for p in nv.glob("*/bin") if p.is_dir()]
    for d in dirs:
        if d.is_dir():
            os.add_dll_directory(str(d))
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")


def cuda_works() -> bool:
    add_cuda_libraries()
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False
