"""Date, time, phone number and contact name from a recording's file name,
or from the recording's own details (metadata). Nothing is guessed: what
cannot be found stays None and is shown as "not known".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

OFFICE_TZ = timezone(timedelta(hours=5, minutes=30))  # India

_SEP = r"[-_. ]"
# 20231225143022, 2023-12-25 14-30-22, 2023_12_25_14_30, 2023-12-25T14:30:22
_LONG = re.compile(r"(?<!\d)(20\d{2})" + _SEP + r"?(\d{2})" + _SEP + r"?(\d{2})"
                   r"(?:[ _T-]*(\d{2})[-_.:]?(\d{2})(?:[-_.:]?(\d{2}))?)?(?!\d)")
# 231225_143022 (Samsung)
_SHORT = re.compile(r"(?<!\d)(\d{2})(\d{2})(\d{2})[-_ ](\d{2})(\d{2})(\d{2})(?!\d)")
_PHONE = re.compile(r"(?<![\d+])(?:\+?91[\s-]?|0)?([6-9]\d{4})[\s-]?(\d{5})(?!\d)")
_NOISE_WORDS = re.compile(
    r"\b(call ?recording|recording|record|call|rec|audio|voice|incoming|outgoing|in|out)\b",
    re.IGNORECASE)


@dataclass
class CallInfo:
    date: date | None = None
    time: time | None = None
    number: str | None = None
    name: str | None = None
    date_source: str | None = None  # "file name" or "file details"


def _valid(y, mo, d, h=0, mi=0, s=0) -> tuple[date, time | None] | None:
    try:
        return date(y, mo, d), time(h, mi, s)
    except ValueError:
        return None


def _find_datetime(stem: str) -> tuple[date, time | None, tuple[int, int]] | None:
    for m in _LONG.finditer(stem):
        y, mo, d, h, mi, s = m.groups()
        ok = _valid(int(y), int(mo), int(d), int(h or 0), int(mi or 0), int(s or 0))
        if ok:
            return ok[0], ok[1] if h else None, m.span()
    for m in _SHORT.finditer(stem):
        y, mo, d, h, mi, s = (int(g) for g in m.groups())
        ok = _valid(2000 + y, mo, d, h, mi, s)
        if ok:
            return ok[0], ok[1], m.span()
    return None


def _from_details(tags: dict) -> tuple[date, time] | None:
    for key in ("creation_time", "date", "com.apple.quicktime.creationdate"):
        raw = (tags or {}).get(key)
        if not raw:
            continue
        try:
            dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if dt.year < 2010:  # empty "1970" or "1904" stamps
            continue
        if dt.tzinfo is not None:
            dt = dt.astimezone(OFFICE_TZ)
        return dt.date(), dt.time().replace(microsecond=0)
    return None


def call_info(file_name: str, tags: dict | None = None) -> CallInfo:
    stem = Path(file_name).stem
    info = CallInfo()
    rest = stem

    found = _find_datetime(stem)
    if found:
        info.date, info.time, (a, b) = found
        info.date_source = "file name"
        rest = stem[:a] + " " + stem[b:]
    else:
        det = _from_details(tags or {})
        if det:
            info.date, info.time = det
            info.date_source = "file details"

    m = _PHONE.search(rest)
    if m:
        info.number = f"+91 {m.group(1)} {m.group(2)}"
        rest = rest[:m.start()] + " " + rest[m.end():]

    # leftover words are the phone's saved contact name, but only in names that
    # look like a dialer's (with a date or a number); "hindi_5min" is not a client
    if info.number or (info.date_source == "file name"):
        name = _NOISE_WORDS.sub(" ", rest)
        name = re.sub(r"[\d()\[\]_+\-.,@#]+", " ", name)
        name = " ".join(name.split())
        if len(name) >= 2 and re.search(r"[A-Za-z\u0900-\u097F]{2}", name):
            info.name = name
    return info
