"""Who spoke when. Two voices are expected: the employee and the client.

Separate channels are used when the recording has them. Otherwise the voices
are told apart by sound (sherpa-onnx); which one is the employee is decided
later from what they say.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import config
from .audio import SR

MAX_CHUNK_S = 25.0


@dataclass
class Turn:
    start: float
    end: float
    speaker: str  # "A", "B" or "?"


_engine = None


def _diarizer():
    global _engine
    if _engine is None:
        import sherpa_onnx
        cfg = sherpa_onnx.OfflineSpeakerDiarizationConfig(
            segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
                pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                    model=str(config.DIAR / "sherpa-onnx-pyannote-segmentation-3-0" / "model.int8.onnx")),
                num_threads=4),
            embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
                model=str(config.DIAR / "3dspeaker_campplus_zh_en_advanced.onnx"), num_threads=4),
            clustering=sherpa_onnx.FastClusteringConfig(num_clusters=2),
            min_duration_on=0.3, min_duration_off=0.5)
        _engine = sherpa_onnx.OfflineSpeakerDiarization(cfg)
    return _engine


def _relabel(turns: list[Turn]) -> list[Turn]:
    """First voice heard is A, the other B."""
    names: dict[str, str] = {}
    for t in sorted(turns, key=lambda t: t.start):
        if t.speaker not in names:
            names[t.speaker] = "AB"[len(names)] if len(names) < 2 else "?"
        t.speaker = names[t.speaker]
    return turns


def _merge(turns: list[Turn], gap: float = 1.0) -> list[Turn]:
    out: list[Turn] = []
    for t in sorted(turns, key=lambda t: t.start):
        if t.end - t.start < 0.3:
            continue
        if out and out[-1].speaker == t.speaker and t.start - out[-1].end < gap:
            out[-1].end = max(out[-1].end, t.end)
        else:
            out.append(Turn(t.start, t.end, t.speaker))
    return out


def by_voice(mono: np.ndarray) -> list[Turn]:
    segs = _diarizer().process(mono).sort_by_start_time()
    return _merge(_relabel([Turn(s.start, s.end, str(s.speaker)) for s in segs]))


def by_channel(stereo: np.ndarray) -> list[Turn]:
    """Each channel is one side of the call: louder channel speaks."""
    hop = int(0.03 * SR)
    n = len(stereo) // hop
    e = np.sqrt(np.mean(stereo[: n * hop].reshape(n, hop, 2) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(e)
    floor = np.percentile(db, 10, axis=0)
    active = db > (floor + 15)
    turns: list[Turn] = []
    for i in range(n):
        if not active[i].any():
            continue
        spk = "A" if db[i, 0] - floor[0] >= db[i, 1] - floor[1] else "B"
        t0, t1 = i * hop / SR, (i + 1) * hop / SR
        if turns and turns[-1].speaker == spk and t0 - turns[-1].end < 0.5:
            turns[-1].end = t1
        else:
            turns.append(Turn(t0, t1, spk))
    return _merge(turns)


def chunks(turns: list[Turn]) -> list[Turn]:
    """Turns cut to at most MAX_CHUNK_S seconds, for transcription."""
    out: list[Turn] = []
    for t in turns:
        n = max(1, int(np.ceil((t.end - t.start) / MAX_CHUNK_S)))
        step = (t.end - t.start) / n
        out += [Turn(t.start + k * step, t.start + (k + 1) * step, t.speaker) for k in range(n)]
    return out


def speaker_at(turns: list[Turn], start: float, end: float) -> str:
    best, overlap = "?", 0.0
    for t in turns:
        o = min(end, t.end) - max(start, t.start)
        if o > overlap:
            best, overlap = t.speaker, o
    if overlap == 0.0:
        mid = (start + end) / 2
        near = min(turns, key=lambda t: min(abs(mid - t.start), abs(mid - t.end)), default=None)
        if near and min(abs(mid - near.start), abs(mid - near.end)) < 1.0:
            best = near.speaker
    return best
