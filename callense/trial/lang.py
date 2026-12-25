"""Hindi or Marathi? Decided from common words that only one language uses,
not from the script (both use Devanagari)."""
from __future__ import annotations

import re

from callense.prices.lexicon import norm_dev

_MR = {"आहे", "आहेत", "नाही", "नाहीत", "आणि", "मी", "तुम्ही", "आम्ही", "होते", "होता", "होती",
       "मला", "तुम्हाला", "आम्हाला", "पाहिजे", "कसं", "काय", "केलं", "केली", "झालं", "झाली",
       "सांगा", "बोला", "बरं", "नक्की", "आता", "पण", "म्हणून", "माझा", "माझे", "माझी", "तुमचा",
       "तुमचं", "तुमची", "आमचा", "आमची", "आमचं", "येतो", "जातो", "असेल", "करायचं", "नको",
       "मध्ये", "साठी", "किती", "कुठे", "उद्या", "आज", "बघा", "देतो", "घेतो", "करतो"}
_HI = {"है", "हैं", "नहीं", "और", "मैं", "आप", "हम", "था", "थी", "थे", "मुझे", "आपको", "हमें",
       "चाहिए", "कैसे", "क्या", "किया", "हुआ", "बताइए", "बोलिए", "अच्छा", "अब", "लेकिन",
       "इसलिए", "मेरा", "मेरी", "आपका", "आपकी", "हमारा", "रहा", "रही", "सकते", "होगा",
       "जाएगा", "करना", "हाँ", "हां", "वो", "यह", "ये", "में", "के", "लिए", "कितना", "कहाँ",
       "कल", "देखिए", "देता", "लेता", "करता", "से", "पर", "भी"}
_MR_N = {norm_dev(w) for w in _MR}
_HI_N = {norm_dev(w) for w in _HI}
_WORD = re.compile(r"[\u0900-\u097F]+")


def marker_counts(text: str) -> tuple[int, int]:
    words = [norm_dev(w) for w in _WORD.findall(text)]
    return sum(w in _HI_N for w in words), sum(w in _MR_N for w in words)


def hindi_or_marathi(text: str, default: str = "hi") -> str:
    hi, mr = marker_counts(text)
    if hi == mr:
        return default
    return "mr" if mr > hi else "hi"


def english_share(text: str) -> float:
    latin = len(re.findall(r"[A-Za-z]{2,}", text))
    dev = len(_WORD.findall(text))
    return latin / max(1, latin + dev)


NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}
