"""Quick check for the trial: words wrong and speed per language on the test
clips, using the trial's own transcription engines (graphics card if it works).
Prints numbers only."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bench"))

import jiwer  # noqa: E402

from callense.trial import asr, audio, offline  # noqa: E402
from textnorm import normalize  # noqa: E402

LANG = {"english": "en", "hindi": "hi", "marathi": "mr"}


def main() -> int:
    offline.enable()
    engines = sys.argv[1:] or ["whisper"]
    results = []
    clips = sorted((ROOT / "testdata" / "standin").glob("*_5min.m4a"))
    for name in engines:
        t0 = time.perf_counter()
        eng = asr.Whisper() if name == "whisper" else asr.IndicConformer()
        load = time.perf_counter() - t0
        for clip in clips:
            lang = LANG[clip.name.split("_")[0]]
            if name == "indic" and lang == "en":
                continue
            a = audio.decode(clip)
            t0 = time.perf_counter()
            probs = eng.language_probs(a) if hasattr(eng, "language_probs") else {}
            words = eng.words(a, lang)
            wall = time.perf_counter() - t0
            hyp = normalize(" ".join(w.text for w in words))
            ref = normalize((clip.with_name(clip.stem + ".ref.txt")).read_text(encoding="utf-8"))
            row = {"engine": name, "device": getattr(eng, "device", "cpu"), "language": lang,
                   "seconds": round(wall, 1), "speed_x_realtime": round(len(a) / 16000 / wall, 1),
                   "words_wrong": round(jiwer.wer(ref, hyp), 3),
                   "letters_wrong": round(jiwer.cer(ref, hyp), 3),
                   "unsure_words": round(sum(w.p < asr.UNSURE_WORD_P for w in words) / max(1, len(words)), 3),
                   "language_guess": {k: round(v, 2) for k, v in probs.items()},
                   "load_s": round(load, 1)}
            results.append(row)
            print(json.dumps(row), flush=True)
        eng.close()
    out = ROOT / "results" / "trial_asr_check.json"
    old = json.loads(out.read_text()) if out.exists() else []
    out.write_text(json.dumps(old + results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
