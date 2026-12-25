"""Read any phone recording (m4a, mp3, amr, wav, aac, 3gp, ogg) without changing it."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import config

SR = 16000
_BIN = next(config.TOOLS.rglob("ffmpeg.exe")).parent
FFMPEG, FFPROBE = _BIN / "ffmpeg.exe", _BIN / "ffprobe.exe"
_NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW


class AudioError(Exception):
    """The recording cannot be read."""


@dataclass
class Probe:
    duration: float
    channels: int
    codec: str
    tags: dict = field(default_factory=dict)


def probe(path: Path) -> Probe:
    p = subprocess.run([str(FFPROBE), "-v", "error", "-print_format", "json", "-show_format",
                        "-show_streams", "-select_streams", "a:0", str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=_NO_WINDOW)
    if p.returncode != 0:
        raise AudioError("the file is damaged or is not an audio recording")
    info = json.loads(p.stdout or "{}")
    streams = info.get("streams") or []
    if not streams:
        raise AudioError("the file has no sound in it")
    fmt = info.get("format", {})
    tags = {k.lower(): v for k, v in {**fmt.get("tags", {}), **streams[0].get("tags", {})}.items()}
    try:
        duration = float(fmt.get("duration") or streams[0].get("duration") or 0)
    except ValueError:
        duration = 0.0
    return Probe(duration, int(streams[0].get("channels") or 1), streams[0].get("codec_name", "?"), tags)


def decode(path: Path, channels: int = 1) -> np.ndarray:
    """16 kHz float samples; shape (n,) for mono or (n, 2) for stereo."""
    p = subprocess.run([str(FFMPEG), "-v", "error", "-i", str(path), "-vn", "-ac", str(channels),
                        "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, creationflags=_NO_WINDOW)
    if p.returncode != 0 or not p.stdout:
        raise AudioError("the sound could not be decoded (damaged or unsupported file)")
    a = np.frombuffer(p.stdout, dtype=np.float32)
    return a.reshape(-1, channels) if channels > 1 else a


def separate_channels(stereo: np.ndarray) -> bool:
    """True when the two channels hold different voices (one side each)."""
    left, right = stereo[:, 0], stereo[:, 1]
    diff = np.mean(np.abs(left - right))
    level = np.mean(np.abs(left) + np.abs(right)) / 2 + 1e-9
    return diff / level > 0.5


def speech_level(a: np.ndarray) -> float:
    """Share of 30 ms frames that are clearly louder than the quietest ones."""
    n = len(a) // 480
    if n == 0:
        return 0.0
    e = np.sqrt(np.mean(a[: n * 480].reshape(n, 480) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(e)
    floor = np.percentile(db, 10)
    return float(np.mean(db > max(floor + 15, -50)))
