"""Build stand-in test calls from Google FLEURS (CC-BY-4.0) until real calls arrive.

For each language it joins read sentences from several speakers into one
~5 minute clip, then makes it sound like a phone recording (300-3400 Hz,
8 kHz, AAC .m4a). The joined reference text is saved next to it.
These are read speech, not real calls: use them for speed, not for final accuracy.

Usage: python bench/make_standin_audio.py
"""
from __future__ import annotations

import csv
import os
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(ROOT / "runtime" / "cache" / "hf"))
from huggingface_hub import hf_hub_download  # noqa: E402

FFMPEG = next((ROOT / "runtime" / "tools").rglob("ffmpeg.exe"))
CACHE = ROOT / "runtime" / "cache" / "fleurs"
OUT = ROOT / "testdata" / "standin"
LANGS = {"hindi": "hi_in", "marathi": "mr_in", "english": "en_us"}
TARGET_SECONDS = 300
csv.field_size_limit(10**7)


def _safe_extract(tar_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path) as tar:
        members = [m for m in tar.getmembers()
                   if m.isfile() and m.name.endswith(".wav") and ".." not in m.name
                   and not m.name.startswith(("/", "\\"))]
        tar.extractall(dest, members=members, filter="data")


def build(lang: str, code: str) -> None:
    def local_or_download(rel: str) -> Path:
        p = CACHE / rel
        if p.exists() and p.stat().st_size > 0:
            return p
        return Path(hf_hub_download("google/fleurs", rel, repo_type="dataset",
                                    local_dir=CACHE))

    tsv = local_or_download(f"data/{code}/dev.tsv")
    tgz = local_or_download(f"data/{code}/audio/dev.tar.gz")
    wav_dir = CACHE / "wav" / code
    if not any(wav_dir.rglob("*.wav")):
        _safe_extract(tgz, wav_dir)
    wavs = {p.name: p for p in wav_dir.rglob("*.wav")}

    rows, seconds = [], 0.0
    seen_text = set()
    with open(tsv, encoding="utf-8", newline="") as fh:
        for r in csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
            fname, raw, samples = r[1], r[2], int(r[5])
            if fname not in wavs or raw in seen_text:
                continue
            seen_text.add(raw)
            rows.append((wavs[fname], raw))
            seconds += samples / 16000
            if seconds >= TARGET_SECONDS:
                break

    OUT.mkdir(parents=True, exist_ok=True)
    lst = OUT / f"{lang}_list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p, _ in rows), encoding="utf-8")
    out = OUT / f"{lang}_5min.m4a"
    subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-af", "highpass=f=300,lowpass=f=3400",
                    "-ar", "8000", "-ac", "1", "-c:a", "aac", "-b:a", "24k", str(out)],
                   check=True)
    lst.unlink()
    (OUT / f"{lang}_5min.ref.txt").write_text(" ".join(t for _, t in rows), encoding="utf-8")
    print(f"{lang}: {len(rows)} sentences, {seconds/60:.1f} min -> {out.name}", flush=True)


def main() -> int:
    for lang, code in LANGS.items():
        build(lang, code)
    return 0


if __name__ == "__main__":
    sys.exit(main())
