"""Speech to text. Whisper large-v3-turbo for every language; AI4Bharat
IndicConformer for Hindi and Marathi when it is installed and tested better.
One model is in memory at a time."""
from __future__ import annotations

import gc
from dataclasses import dataclass

import numpy as np

from . import config, gpu
from .audio import SR

UNSURE_WORD_P = 0.45


@dataclass
class Word:
    start: float
    end: float
    text: str
    p: float  # confidence 0..1


class Whisper:
    name = "Whisper large-v3-turbo"

    def __init__(self):
        from faster_whisper import WhisperModel
        self.device = "cuda" if gpu.cuda_works() else "cpu"
        try:
            self.model = WhisperModel(str(config.WHISPER), device=self.device,
                                      compute_type="float16" if self.device == "cuda" else "int8")
            if self.device == "cuda":  # prove the card really runs it
                self.model.detect_language(np.zeros(SR, dtype=np.float32))
        except Exception:
            self.device = "cpu"
            self.model = WhisperModel(str(config.WHISPER), device="cpu", compute_type="int8")

    def language_probs(self, audio: np.ndarray) -> dict[str, float]:
        _lang, _p, probs = self.model.detect_language(
            audio, vad_filter=True, language_detection_segments=3)
        d = dict(probs)
        return {"en": d.get("en", 0.0), "hi": d.get("hi", 0.0) + d.get("ur", 0.0),
                "mr": d.get("mr", 0.0)}

    def words(self, audio: np.ndarray, lang: str) -> list[Word]:
        segments, _ = self.model.transcribe(
            audio, language=lang, beam_size=5, vad_filter=True, word_timestamps=True,
            condition_on_previous_text=False)
        out: list[Word] = []
        for s in segments:
            for w in s.words or []:
                if w.word.strip():
                    out.append(Word(w.start, w.end, w.word.strip(), w.probability))
        return out

    def close(self):
        del self.model
        gc.collect()


def indic_available() -> bool:
    return (config.INDIC / "assets" / "encoder.onnx").exists()
