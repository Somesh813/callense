"""Time the light speaker separation (who spoke when) under office-PC limits.

Uses sherpa-onnx with the pyannote segmentation model (int8) and a small
voice-matching model, told there are 2 speakers. Stage 1 measures speed only;
how well it separates employee and customer is checked on real calls in stage 2.

Usage: python bench/diar_bench.py [--threads 4] [--low-priority]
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
import limits  # noqa: E402

FFMPEG = next((ROOT / "runtime" / "tools").rglob("ffmpeg.exe"))
MODELS = ROOT / "runtime" / "models" / "diarization"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--low-priority", action="store_true")
    args = ap.parse_args()
    info = limits.apply(cores=4, mem_gb=6.0, low_priority=args.low_priority)

    import numpy as np
    import psutil
    import sherpa_onnx

    cfg = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(MODELS / "sherpa-onnx-pyannote-segmentation-3-0" / "model.int8.onnx")),
            num_threads=args.threads),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(MODELS / "3dspeaker_campplus_zh_en_advanced.onnx"),
            num_threads=args.threads),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=2),
        min_duration_on=0.3, min_duration_off=0.5)
    sd = sherpa_onnx.OfflineSpeakerDiarization(cfg)

    rows = []
    for clip in sorted((ROOT / "testdata" / "standin").glob("*_5min.m4a")):
        raw = subprocess.run([str(FFMPEG), "-loglevel", "error", "-i", str(clip), "-ac", "1",
                              "-ar", str(sd.sample_rate), "-f", "f32le", "-"],
                             check=True, capture_output=True).stdout
        audio = np.frombuffer(raw, dtype=np.float32)
        t0 = time.perf_counter()
        segs = sd.process(audio).sort_by_start_time()
        wall = time.perf_counter() - t0
        secs = len(audio) / sd.sample_rate
        rows.append({"clip": clip.name, "audio_s": round(secs, 1), "diarize_s": round(wall, 1),
                     "speed_x_realtime": round(secs / wall, 1), "turns": len(segs)})
        print(json.dumps(rows[-1]), flush=True)

    mem = psutil.Process().memory_info()
    result = {"threads": args.threads, "limits": info, "clips": rows,
              "peak_ram_gb": round(getattr(mem, "peak_wset", mem.rss) / 1024 ** 3, 2)}
    out = ROOT / "results" / "diar" / f"diar_t{args.threads}{'_low' if args.low_priority else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"peak RAM {result['peak_ram_gb']} GB -> {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
