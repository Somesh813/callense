"""Collect every stage 1 result into one readable table: results/summary.md.

Usage: python bench/summarize.py [--office-pc-factor 1.6]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _pct(x) -> str:
    return "-" if x is None else f"{x * 100:.0f}%"


def asr_table(lines: list[str]) -> list[dict]:
    runs = [_load(p) for p in sorted((RES / "asr").glob("*.json"))]
    lines += ["## Transcription (each clip is 5 minutes)", "",
              "| Run | Language | Speed (x real time) | Words wrong | Letters wrong | "
              "Unsure parts | Words vs checked text | Memory |",
              "|---|---|---|---|---|---|---|---|"]
    for r in runs:
        for c in r["clips"]:
            lines.append(f"| {r['run']} | {c['language']} | {c['speed_x_realtime']} | "
                         f"{_pct(c.get('wer'))} | {_pct(c.get('cer'))} | "
                         f"{_pct(c.get('low_conf_share'))} | {c.get('words_vs_reference', '-')} | "
                         f"{r['peak_ram_gb']} GB |")
    lines.append("")
    return runs


def diar_table(lines: list[str]) -> None:
    for p in sorted((RES / "diar").glob("*.json")):
        r = _load(p)
        lines += [f"## Speaker separation ({p.stem})", "",
                  "| Clip | Seconds for 5 min | Speed (x real time) |", "|---|---|---|"]
        lines += [f"| {c['clip']} | {c['diarize_s']} | {c['speed_x_realtime']} |" for c in r["clips"]]
        lines += [f"\nMemory: {r['peak_ram_gb']} GB", ""]


def llm_table(lines: list[str]) -> None:
    for p in sorted((RES / "llm").glob("*_t*.json")):
        if p.stem.endswith("_outputs"):
            continue
        r = _load(p)
        a = r["analysis"]
        lines += [f"## Call analysis ({p.stem})", "",
                  f"- {a['total_s']} s for a {r['transcript_minutes']}-minute call "
                  f"({a.get('output_tokens')} word-pieces written); all answers valid: "
                  f"{a.get('all_valid_json')}",
                  f"- Quoted lines that exist in the transcript: {a.get('lines_cited_that_exist')}"
                  f" of {a.get('lines_cited')}",
                  f"- AI prices that agree with the rules: {a.get('ai_prices_agreeing_with_rules')};"
                  f" disagreeing (marked needs checking): {a.get('ai_prices_disagreeing_needs_checking')}",
                  f"- Memory: {r.get('server_peak_ram_gb')} GB; transcript size per audio minute "
                  f"(word-pieces): {r.get('reference_tokens_per_audio_minute')}", "",
                  "| Task | Seconds | Read | Written |", "|---|---|---|---|"]
        lines += [f"| {t['task']} | {t['wall_s']} | {t['prompt_tokens']} | {t['output_tokens']} |"
                  for t in a["tasks"]]
        lines.append("")
        ps = r.get("price_sentences")
        if ps:
            lines += ["### Prices in test sentences: AI alone, rules alone, both together", "",
                      "| Set | Language | Sentences | AI alone | Rules alone | Both: right | "
                      "Both: wrong, marked | Both: wrong, NOT marked | Both: missed |",
                      "|---|---|---|---|---|---|---|---|---|"]
            for set_name, per in ps.items():
                for lang, row in per.items():
                    lines.append(
                        f"| {set_name} | {lang} | {row['total']} | {row.get('ai_correct', 0)} | "
                        f"{row.get('rules_correct', 0)} | {row.get('combined_correct', 0)} | "
                        f"{row.get('combined_wrong_marked', 0)} | "
                        f"{row.get('combined_wrong_not_marked', 0)} | {row.get('combined_missed', 0)} |")
            lines.append("")


def capacity(lines: list[str], asr_runs: list[dict], factor: float) -> None:
    llm4 = next((p.stem for p in (RES / "llm").glob("*_t4.json")), None)
    llm2 = next((p.stem for p in (RES / "llm").glob("*_t2_low.json")), None)
    diar = next((p.stem for p in (RES / "diar").glob("diar_t4.json")), None)
    lines += [f"## Calls per 24 hours (slowest language; office PC assumed {factor}x slower "
              "than this laptop)", "",
              "| Transcription run | Minutes per call (night) | Minutes per call (office hours) | "
              "Calls per 24 h | Pass mark 100 |", "|---|---|---|---|---|"]
    for r in asr_runs:
        if r["threads"] != 4:
            continue
        office = next((o["run"] for o in asr_runs if o["model"] == r["model"] and o["threads"] == 2
                       and o.get("beam") == r.get("beam")
                       and o.get("no_fallback") == r.get("no_fallback")), None)
        cmd = [sys.executable, str(ROOT / "bench" / "capacity.py"), "--asr", r["run"],
               "--office-pc-factor", str(factor)]
        for flag, val in (("--asr-office", office), ("--llm", llm4), ("--llm-office", llm2),
                          ("--diar", diar)):
            if val:
                cmd += [flag, val]
        out = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
        lines.append(f"| {r['run']} | {out['minutes_per_call_night']} | "
                     f"{out['minutes_per_call_office']} | {out['calls_per_24h']} | "
                     f"{'PASS' if out['passes'] else 'FAIL'} |")
    lines.append("")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--office-pc-factor", type=float, default=1.6)
    a = ap.parse_args()
    lines = ["# Stage 1 results (generated by bench/summarize.py)", ""]
    runs = asr_table(lines)
    diar_table(lines)
    llm_table(lines)
    if runs:
        capacity(lines, runs, a.office_pc_factor)
    (RES / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
