"""Put the typed sample call (testdata/standin/sample_call_transcript.txt) through
the trial's analysis and Excel steps. It has no audio, so transcription and
speaker separation are skipped: the speakers are given as A and B and the AI
must work out which one is the employee."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from callense.trial import config, offline, pipeline  # noqa: E402
from callense.trial.__main__ import ExcelWriter  # noqa: E402
from callense.trial.analysis import Line  # noqa: E402
from callense.trial.store import Store  # noqa: E402

SRC = ROOT / "testdata" / "standin" / "sample_call_transcript.txt"


def main() -> int:
    offline.enable()
    store = Store(config.DB)
    sha = hashlib.sha256(SRC.read_bytes()).hexdigest()
    cid = store.add_file(SRC, sha, "Test (typed sample)")
    lines, roles = [], {}
    for raw in SRC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\[(\d+):(\d+)\] (\w+): (.*)", raw)
        if not m:
            continue
        start = int(m[1]) * 60 + int(m[2])
        if m[3] not in roles:
            roles[m[3]] = "AB"[len(roles)]  # hide who is who from the AI
        spk = roles[m[3]]
        if lines:
            lines[-1].end = start
        lines.append(Line(start, start + 5, spk, m[4]))
    t = {"duration": lines[-1].end + 5, "probe": {"tags": {}}, "checks": ["Typed sample call: no audio"],
         "lines": lines, "language": "Marathi + Hindi + English (typed sample)", "language_code": "mr",
         "engine": "none (typed text)", "timings": {}}
    store.start(cid)
    result = pipeline.analyse_and_row(store.get(cid), SRC, t)
    store.finish(cid, result)
    ExcelWriter(store).flush(force=True)
    print(cid, "done in", result["timings"].get("analysis_s"), "s on", result["llm_device"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
