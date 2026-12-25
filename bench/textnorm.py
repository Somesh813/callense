"""Text clean-up used before counting word errors, the same for both sides."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from callense.prices.lexicon import norm_dev  # noqa: E402

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_PUNCT = re.compile(r"[^\w\s\u0900-\u0963\u0966-\u097F]|_")


def normalize(text: str) -> str:
    text = text.translate(_DEV_DIGITS).lower()
    text = text.replace("।", " ").replace("॥", " ")
    text = _PUNCT.sub(" ", text)
    words = [norm_dev(w) if re.search("[\u0900-\u097F]", w) else w for w in text.split()]
    return " ".join(words)
