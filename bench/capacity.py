"""Turn measured timings into calls per day, against the pass mark:
100 calls of 5 minutes finished within 24 hours, including slower office
hours and the night re-check, using the slowest language.

Usage: python bench/capacity.py --asr <run> [--asr-office <run>] [--recheck <run>]
       [--llm <run>] [--diar <run>] [--office-pc-factor 1.6]
<run> is a results file name without .json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"

CALL_S = 300            # average call: 5 minutes
CALLS_NEEDED = 100      # busiest day
OFFICE_H, NIGHT_H = 9, 15
MODEL_SWITCH_S = 60     # load one model at a time: switches per batch


def load(kind: str, name: str | None) -> dict | None:
    if not name:
        return None
    return json.loads((RES / kind / f"{name}.json").read_text(encoding="utf-8"))


def asr_s_per_audio_s(run: dict) -> tuple[float, str, float]:
    """Seconds of work per second of audio for the slowest language."""
    worst = max(run["clips"], key=lambda c: c["transcribe_s"] / c["audio_s"])
    return worst["transcribe_s"] / worst["audio_s"], worst["language"], worst.get("low_conf_share", 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--asr", required=True, help="transcription run at 4 threads")
    ap.add_argument("--asr-office", help="same model at 2 threads, low priority")
    ap.add_argument("--recheck", help="second model used for the night re-check")
    ap.add_argument("--llm", help="analysis model run at 4 threads")
    ap.add_argument("--llm-office", help="analysis model at 2 threads, low priority")
    ap.add_argument("--diar", help="speaker separation run at 4 threads")
    ap.add_argument("--office-pc-factor", type=float, default=1.6,
                    help="how much slower the real office PC is than this laptop")
    a = ap.parse_args()

    f = a.office_pc_factor
    asr4, lang, low_share = asr_s_per_audio_s(load("asr", a.asr))
    asr2 = asr_s_per_audio_s(load("asr", a.asr_office))[0] if a.asr_office else asr4 * 2.0
    rc = load("asr", a.recheck)
    recheck = (asr_s_per_audio_s(rc)[0] if rc else asr4 * 2.5) * low_share * CALL_S
    llm = load("llm", a.llm)
    llm4 = llm["analysis"]["total_s"] * (CALL_S / 60 / llm["transcript_minutes"]) if llm else 240.0
    llm_o = load("llm", a.llm_office)
    llm2 = (llm_o["analysis"]["total_s"] * (CALL_S / 60 / llm_o["transcript_minutes"])
            if llm_o else llm4 * 2.0)
    diar = load("diar", a.diar)
    diar4 = (max(c["diarize_s"] / c["audio_s"] for c in diar["clips"]) * CALL_S) if diar else 30.0

    per_call_night = f * (asr4 * CALL_S + diar4 + llm4 + recheck)
    per_call_office = f * (asr2 * CALL_S + diar4 * 2 + llm2)
    night_s = NIGHT_H * 3600 - 4 * MODEL_SWITCH_S
    office_s = OFFICE_H * 3600 - 4 * MODEL_SWITCH_S
    # the night re-check only runs at night; office hours do first passes only
    capacity = office_s / per_call_office + night_s / per_call_night
    out = {
        "slowest_language": lang,
        "office_pc_factor": f,
        "per_call_s": {"transcribe_4_threads": round(f * asr4 * CALL_S),
                       "transcribe_2_threads_low": round(f * asr2 * CALL_S),
                       "speakers": round(f * diar4), "analysis_4_threads": round(f * llm4),
                       "analysis_2_threads_low": round(f * llm2),
                       "night_recheck": round(f * recheck)},
        "minutes_per_call_night": round(per_call_night / 60, 1),
        "minutes_per_call_office": round(per_call_office / 60, 1),
        "calls_per_24h": int(capacity),
        "pass_mark": CALLS_NEEDED,
        "passes": capacity >= CALLS_NEEDED,
        "assumed": [k for k, v in {"office_asr": a.asr_office, "recheck": a.recheck,
                                   "llm": a.llm, "llm_office": a.llm_office,
                                   "diar": a.diar}.items() if not v],
    }
    print(json.dumps(out, indent=1))
    name = f"{a.asr}__{a.llm or 'llm-est'}"
    (RES / "capacity").mkdir(parents=True, exist_ok=True)
    (RES / "capacity" / f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
