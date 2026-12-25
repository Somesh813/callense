"""Run every stage 1 speed and accuracy test, one after another.

On a laptop it waits until the charger is plugged in, because battery mode
slows the processor and the timings would be wrong.

Usage (from D:\\projects\\Callense):
  .venv\\Scripts\\python.exe bench\\run_all.py            # everything (about 2-3 hours)
  .venv\\Scripts\\python.exe bench\\run_all.py llm diar   # only some steps
Results go to results\\ ; the summary is results\\run_log.json.
"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
B = ROOT / "bench"

STEPS = {
    "small": [B / "asr_bench.py", "--model", "whisper-small"],
    "turbo": [B / "asr_bench.py", "--model", "whisper-large-v3-turbo"],
    "turbo_greedy": [B / "asr_bench.py", "--model", "whisper-large-v3-turbo",
                     "--beam", "1", "--no-fallback"],
    "turbo_cleanup": [B / "asr_bench.py", "--model", "whisper-large-v3-turbo",
                      "--beam", "1", "--no-fallback", "--cleanup", "basic"],
    "diar": [B / "diar_bench.py"],
    "llm": [B / "llm_bench.py"],
    "turbo_office": [B / "asr_bench.py", "--model", "whisper-large-v3-turbo",
                     "--beam", "1", "--no-fallback", "--threads", "2", "--low-priority"],
    "llm_office": [B / "llm_bench.py", "--threads", "2", "--low-priority", "--skip-prices"],
    "medium": [B / "asr_bench.py", "--model", "whisper-medium"],
}


class _Power(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]


def on_battery() -> bool:
    s = _Power()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
    return s.ACLineStatus == 0  # 0 = battery, 1 = charger, 255 = unknown (desktop)


def wait_for_charger() -> None:
    if on_battery():
        print("On battery: waiting for the charger to be plugged in ...", flush=True)
        while on_battery():
            time.sleep(30)
        print("Charger connected.", flush=True)
        time.sleep(30)  # let the processor return to full speed


def main() -> int:
    # keep the computer awake while the tests run (screen may still turn off)
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    wanted = sys.argv[1:] or list(STEPS)
    log_file = ROOT / "results" / "run_log.json"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    log = json.loads(log_file.read_text()) if log_file.exists() else {}
    for name in wanted:
        wait_for_charger()
        cmd = [PY, *map(str, STEPS[name])]
        print(f"== {name}", flush=True)
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        tail = [ln for ln in proc.stdout.splitlines() if ln.strip()][-1:] or [""]
        log[name] = {"ok": proc.returncode == 0, "minutes": round((time.time() - t0) / 60, 1),
                     "battery_seen": on_battery(), "last_line": tail[0][:200],
                     "error": proc.stderr.strip().splitlines()[-1][:300]
                     if proc.returncode and proc.stderr.strip() else None}
        print(f"   {'ok' if proc.returncode == 0 else 'FAILED'} in {log[name]['minutes']} min",
              flush=True)
        log_file.write_text(json.dumps(log, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
