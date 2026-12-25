"""Keep the trial Excel file locked for N seconds, the way an open Excel window
does, to check that rows wait and are added later."""
import ctypes
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from callense.trial import config  # noqa: E402

seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 60
k = ctypes.windll.kernel32
k.CreateFileW.restype = ctypes.c_void_p
h = k.CreateFileW(str(config.EXCEL), 0x80000000, 0, None, 3, 0, None)  # read, share nothing
print("locked" if h not in (None, ctypes.c_void_p(-1).value) else "could not lock", flush=True)
time.sleep(seconds)
k.CloseHandle(ctypes.c_void_p(h))
print("released", flush=True)
