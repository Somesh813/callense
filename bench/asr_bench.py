"""Time one transcription model on the test clips under office-PC limits.

Prints only numbers. Transcripts are saved on this computer
(results/transcripts/...) and are never printed.

Usage:
  python bench/asr_bench.py --model whisper-small [--threads 4] [--low-priority]
         [--cleanup none|basic] [--clips testdata/standin]
Clips: any audio file whose name starts with english_, hindi_, marathi_,
hinglish_ or marathimix_; a matching <name>.ref.txt (checked transcript)
enables word error counting.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
import limits  # noqa: E402  (hides the graphics card before any model loads)
from textnorm import normalize  # noqa: E402

FFMPEG = next((ROOT / "runtime" / "tools").rglob("ffmpeg.exe"))
AUDIO_EXT = {".m4a", ".mp3", ".amr", ".wav", ".aac", ".ogg", ".opus", ".3gp"}
WHISPER_LANG = {"english": "en", "hindi": "hi", "marathi": "mr", "hinglish": "hi",
                "marathimix": "mr"}
CLEANUP = {"none": None,
           "basic": "highpass=f=80,afftdn=nf=-25,dynaudnorm=f=150:g=15"}
LOW_CONF_LOGPROB = -1.0  # segments below this go to the night re-check


def clip_language(path: Path) -> str:
    return path.name.split("_", 1)[0].lower()


def prepare(src: Path, cleanup: str, tmp: Path) -> tuple[Path, float]:
    out = tmp / (src.stem + f".{cleanup}.wav")
    cmd = [str(FFMPEG), "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", "16000"]
    if CLEANUP[cleanup]:
        cmd += ["-af", CLEANUP[cleanup]]
    t0 = time.perf_counter()
    subprocess.run(cmd + [str(out)], check=True)
    return out, time.perf_counter() - t0


def run(args) -> dict:
    info = limits.apply(cores=args.cores, mem_gb=args.mem_gb, low_priority=args.low_priority)
    import jiwer
    import psutil
    import soundfile
    from faster_whisper import WhisperModel

    clips = sorted(p for p in Path(args.clips).rglob("*")
                   if p.suffix.lower() in AUDIO_EXT and clip_language(p) in WHISPER_LANG)
    tmp = ROOT / "runtime" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    run_name = (f"{args.model}_t{args.threads}{'_low' if args.low_priority else ''}"
                f"_b{args.beam}{'_nofb' if args.no_fallback else ''}_{args.cleanup}")
    tdir = ROOT / "results" / "transcripts" / run_name
    tdir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    model = WhisperModel(str(ROOT / "runtime" / "models" / args.model), device="cpu",
                         compute_type="int8", cpu_threads=args.threads)
    load_s = time.perf_counter() - t0

    rows = []
    for clip in clips:
        lang = clip_language(clip)
        wav, prep_s = prepare(clip, args.cleanup, tmp)
        audio, _sr = soundfile.read(str(wav), dtype="float32")  # 16 kHz mono from ffmpeg
        t0 = time.perf_counter()
        extra = {"temperature": 0.0} if args.no_fallback else {}
        segments, meta = model.transcribe(
            audio, language=WHISPER_LANG[lang], beam_size=args.beam,
            vad_filter=True, condition_on_previous_text=False, **extra)
        segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text,
                 "avg_logprob": round(s.avg_logprob, 3),
                 "no_speech_prob": round(s.no_speech_prob, 3)} for s in segments]
        wall = time.perf_counter() - t0
        wav.unlink(missing_ok=True)
        speech = sum(s["end"] - s["start"] for s in segs) or 1e-9
        low = sum(s["end"] - s["start"] for s in segs if s["avg_logprob"] < LOW_CONF_LOGPROB)
        hyp = " ".join(s["text"] for s in segs)
        (tdir / f"{clip.stem}.json").write_text(
            json.dumps({"clip": clip.name, "segments": segs}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        row = {"clip": clip.name, "language": lang, "audio_s": round(meta.duration, 1),
               "prep_s": round(prep_s, 2), "transcribe_s": round(wall, 1),
               "speed_x_realtime": round(meta.duration / wall, 2),
               "low_conf_share": round(low / speech, 3)}
        ref_file = clip.with_name(clip.stem + ".ref.txt")
        if ref_file.exists():
            ref = normalize(ref_file.read_text(encoding="utf-8"))
            h = normalize(hyp)
            row["wer"] = round(jiwer.wer(ref, h), 3) if ref else None
            row["cer"] = round(jiwer.cer(ref, h), 3) if ref else None
            # far more words than the reference = the model repeated itself
            row["words_vs_reference"] = round(len(h.split()) / max(1, len(ref.split())), 2)
        rows.append(row)
        print(json.dumps(row), flush=True)

    mem = psutil.Process().memory_info()
    return {"run": run_name, "model": args.model, "threads": args.threads,
            "beam": args.beam, "no_fallback": args.no_fallback,
            "cleanup": args.cleanup, "limits": info,
            "load_s": round(load_s, 1),
            "peak_ram_gb": round(getattr(mem, "peak_wset", mem.rss) / 1024 ** 3, 2),
            "peak_committed_gb": round(limits.job_peak_memory_gb() or 0, 2),
            "clips": rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--cores", type=int, default=4)
    ap.add_argument("--mem-gb", type=float, default=6.0)
    ap.add_argument("--low-priority", action="store_true")
    ap.add_argument("--beam", type=int, default=5)
    ap.add_argument("--cleanup", choices=list(CLEANUP), default="none")
    ap.add_argument("--no-fallback", action="store_true",
                    help="decode once (temperature 0) instead of retrying unsure parts")
    ap.add_argument("--clips", default=str(ROOT / "testdata" / "standin"))
    args = ap.parse_args()
    result = run(args)
    out = ROOT / "results" / "asr" / f"{result['run']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"load {result['load_s']} s, peak RAM {result['peak_ram_gb']} GB -> {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
