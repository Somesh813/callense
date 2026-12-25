"""Count how many price sentences the code rules get right, per language.

A sentence is correct when the rules find exactly the expected rupee amounts
and percentages. Wrong answers are split into "marked needs checking" (safe)
and "not marked" (unsafe). Usage: python bench/price_rules_report.py
Writes results/price_rules.json.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from callense.prices import find_prices  # noqa: E402
from tests.price_cases import CASES  # noqa: E402
from tests.price_cases_holdout import HOLDOUT  # noqa: E402


def score(cases):
    per = defaultdict(lambda: {"total": 0, "correct": 0, "wrong_flagged": 0,
                               "wrong_unflagged": 0, "failures": []})
    for lang, text, amounts, percents in cases:
        found = find_prices(text)
        got_a = sorted(m.amount for m in found if m.kind == "amount")
        got_p = sorted(m.amount for m in found if m.kind == "percent")
        row = per[lang]
        row["total"] += 1
        if got_a == sorted(amounts) and got_p == sorted(percents):
            row["correct"] += 1
            continue
        flagged = bool(found) and all(m.needs_checking for m in found if m.kind == "amount")
        row["wrong_flagged" if flagged else "wrong_unflagged"] += 1
        row["failures"].append({"text": text, "expected": amounts, "got": got_a,
                                "flagged": flagged})
    return dict(per)


def main() -> None:
    report = {"development_set": score(CASES), "held_out_set": score(HOLDOUT)}
    out = ROOT / "results" / "price_rules.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, per in report.items():
        print(f"\n{name}")
        for lang, r in per.items():
            print(f"  {lang:9s} {r['correct']:3d}/{r['total']:<3d} correct"
                  f"   wrong but marked: {r['wrong_flagged']}"
                  f"   wrong and NOT marked: {r['wrong_unflagged']}")
    print(f"\nsaved {out}")


if __name__ == "__main__":
    main()
