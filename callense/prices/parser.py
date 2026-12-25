"""Find prices in a transcript with code rules (no AI).

`find_prices(text)` returns every rupee amount and percentage it can read,
in English, Hindi, Marathi and Hinglish, written in digits or words. Phone
numbers, dates, times, quantities and order numbers are left out. Anything
the rules are unsure about is returned with `needs_checking=True`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz, process

from . import lexicon as L

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_DEV_NUM_KEYS = list(L.DEV_NUM)

TOKEN_RE = re.compile(
    r"(?P<num>[0-9\u0966-\u096F]+(?:[.,][0-9\u0966-\u096F]+)*)"
    r"|(?P<lat>[A-Za-z]+)"
    r"|(?P<dev>[\u0900-\u0963\u0971-\u097F\u200c\u200d]+)"
    r"|(?P<sym>₹|/-|%|[-–/#])"
)
# 10+ digits in groups of 3 or more (98765 43210, 9876543210, +91 ...)
PHONE_RE = re.compile(r"(?<![\d.,])(?:\+?91[\s-]?)?\d{3,}(?:[\s-]\d{3,})*")
DATE_RE = re.compile(r"(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}(?!\d)")
TIME_RE = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d)")  # 10:30, [01:41]
_SEP_RE = re.compile(r"[,;:.!?।]")

_SYMBOLS = {"₹": "CUR", "/-": "CUR", "%": "PCT", "-": "RANGE", "–": "RANGE",
            "/": "PER", "#": "ORDER"}
_NUM_START = {"NUM", "SCALE", "PREFIX", "FRAC", "HALF"}


@dataclass
class PriceMention:
    amount: float
    kind: str  # "amount" (rupees) or "percent"
    text: str  # the exact words in the transcript
    start: int
    end: int
    needs_checking: bool = False
    reason: str | None = None
    unit: str | None = None
    currency_said: bool = False


@dataclass
class _Tok:
    text: str
    start: int
    end: int
    script: str  # num | lat | dev | sym
    key: str = ""
    cls: str | None = None
    val: float | None = None
    hundreds: bool = False  # Marathi पाचशे: value already x100
    frac: bool = False  # value came from a fraction word (साडेतीन)
    tens_word: bool = False  # English "twenty" can take "five" after it
    glued: bool = False  # touches the previous token (15k, 5pm)
    blocked: bool = False  # inside a phone number or a date
    fuzzy: bool = False  # number word matched by close spelling
    after_sep: bool = False  # a comma or full stop comes just before it


@dataclass
class _Span:
    i: int
    j: int
    value: float
    scales: list = field(default_factory=list)
    used100: bool = False
    bare: bool = False
    implicit: str | None = None
    has_k: bool = False
    word_based: bool = False
    digit_only: bool = False
    fuzzy: bool = False
    partner: "_Span | None" = None


# ---------------------------------------------------------------- tokens

def _digit_value(text: str) -> float:
    return float(text.translate(_DEV_DIGITS).replace(",", ""))


def _dev_number(k: str, depth: int = 0):
    """Value of a Devanagari number word, or None. Returns (value, hundreds, frac)."""
    if k in L.DEV_NUM:
        return L.DEV_NUM[k], False, False
    if depth > 1:
        return None
    if k.endswith("शे") and len(k) > 2:  # पाचशे, दीडशे, साडेतीनशे, सव्वाशे
        stem = k[:-2]
        if stem in L.DEV_FRAC_FIXED:
            return L.DEV_FRAC_FIXED[stem] * 100, True, False
        if L.DEV_FRAC_PREFIX.get(stem) == 0.25:
            return 125.0, True, False
        r = _dev_number(stem, depth + 1)
        if r and not r[1]:
            return r[0] * 100, True, False
    for prefix, delta in L.DEV_FRAC_PREFIX.items():  # साडेतीन, सव्वादोन
        if k.startswith(prefix) and k[len(prefix):] in L.DEV_NUM:
            return L.DEV_NUM[k[len(prefix):]] + delta, False, True
    return None


def _dev_scale(k: str):
    for stem, value in L.DEV_SCALE.items():
        if k.startswith(stem) and k[len(stem):] in L.SCALE_SUFFIXES_DEV:
            return value
    return None


def _classify_dev(t: _Tok) -> None:
    k = t.key = L.norm_dev(t.text)
    num = _dev_number(k)
    if num is not None:
        t.cls, (t.val, t.hundreds, t.frac) = "NUM", num
        return
    scale = _dev_scale(k)
    if scale is not None:
        t.cls, t.val = "SCALE", scale
    elif k in L.DEV_FRAC_PREFIX:
        t.cls, t.val = "PREFIX", L.DEV_FRAC_PREFIX[k]
    elif k in L.DEV_FRAC_FIXED:
        t.cls, t.val = "FRAC", L.DEV_FRAC_FIXED[k]
    elif k in L.DEV_CURRENCY or k.startswith("रुपय"):
        t.cls = "CUR"
    # exact words first, so बजेट (budget) is not read as बजे (o'clock)
    elif k in L.DEV_CONTEXT:
        t.cls = "CTX"
    elif k in L.DEV_ORDER:
        t.cls = "ORDER"
    elif k in L.DEV_PER:
        t.cls = "PER"
    elif k in L.DEV_AND:
        t.cls = "AND"
    elif k in L.DEV_RANGE:
        t.cls = "RANGE"
    elif k.startswith(L.DEV_PERCENT_PREFIX):
        t.cls = "PCT"
    elif k.startswith(L.DEV_DATE_PREFIX):
        t.cls = "DATE"
    elif k.startswith(L.DEV_TIME_PREFIX):
        t.cls = "TIME"
    elif k.startswith(L.DEV_UNIT_PREFIX):
        t.cls = "UNIT"
    elif len(k) >= 5:  # close misspelling of a number word (पंचाहत्तर)
        best = process.extractOne(k, _DEV_NUM_KEYS, scorer=fuzz.ratio, score_cutoff=85)
        if best is not None:
            t.cls, t.val, t.fuzzy = "NUM", L.DEV_NUM[best[0]], True


def _classify_latin(t: _Tok, prev: _Tok | None) -> None:
    raw = t.text.lower()
    k = t.key = L.latin_key(raw)
    after_num = prev is not None and prev.script == "num"
    if after_num and t.glued and raw in L.GLUED_DATE:
        t.cls = "DATE"
    elif after_num and raw == "k":
        t.cls, t.val = "SCALE", 1000
    elif k in L.LATIN_NUM:
        t.cls, t.val = "NUM", L.LATIN_NUM[k]
        t.tens_word = k in L.ENGLISH_TENS
    elif k in L.LATIN_SCALE:
        t.cls, t.val = "SCALE", L.LATIN_SCALE[k]
    elif k in L.LATIN_FRAC_PREFIX:
        t.cls, t.val = "PREFIX", L.LATIN_FRAC_PREFIX[k]
    elif k in L.LATIN_FRAC_FIXED:
        t.cls, t.val = "FRAC", L.LATIN_FRAC_FIXED[k]
    elif raw == "half":
        t.cls = "HALF"
    elif raw in ("a", "an"):
        t.cls = "ART"
    elif L.CURRENCY_LATIN_RE.match(raw):
        t.cls = "CUR"
    elif k in L.LATIN_PERCENT:
        t.cls = "PCT"
    elif k in L.LATIN_DATE:
        t.cls = "DATE"
    elif k in L.LATIN_TIME:
        t.cls = "TIME"
    elif k in L.LATIN_UNIT:
        t.cls = "UNIT"
    elif k in L.LATIN_ORDER:
        t.cls = "ORDER"
    elif k in L.LATIN_PER:
        t.cls = "PER"
    elif k in L.LATIN_AND:
        t.cls = "AND"
    elif k in L.LATIN_RANGE:
        t.cls = "RANGE"
    elif k in L.LATIN_CONTEXT:
        t.cls = "CTX"


def tokenize(text: str) -> list[_Tok]:
    toks: list[_Tok] = []
    for m in TOKEN_RE.finditer(text):
        t = _Tok(m.group(), m.start(), m.end(), m.lastgroup)
        t.glued = bool(toks) and toks[-1].end == t.start
        t.after_sep = bool(toks) and bool(_SEP_RE.search(text, toks[-1].end, t.start))
        toks.append(t)

    digits = text.translate(_DEV_DIGITS)  # same length as text
    blocked = [m.span() for m in PHONE_RE.finditer(digits)
               if sum(c.isdigit() for c in m.group()) >= 10]
    blocked += [m.span() for m in DATE_RE.finditer(digits)]
    blocked += [m.span() for m in TIME_RE.finditer(digits)]

    for i, t in enumerate(toks):
        t.blocked = any(s < t.end and t.start < e for s, e in blocked)
        if t.script == "num":
            t.cls, t.val = "NUM", _digit_value(t.text)
        elif t.script == "sym":
            t.cls = _SYMBOLS.get(t.text)
        elif t.script == "lat":
            _classify_latin(t, toks[i - 1] if i else None)
        else:
            _classify_dev(t)
    return toks


# ---------------------------------------------------------------- numbers

def _parse(toks: list[_Tok], i: int) -> _Span | None:
    """Read one spoken or written number starting at toks[i]."""
    n = len(toks)
    total = 0.0
    group = None
    group_frac = False
    group_start = None
    last = None  # num | hund | frac | big | prefix
    tens = False
    big = None
    scales: list[float] = []
    used100 = bare = False
    pending = None
    j = i
    while j < n:
        t = toks[j]
        if t.blocked or (j > i and t.after_sep):
            break
        c = t.cls
        if c == "PREFIX":
            if pending is not None or (group is not None and last != "big"):
                break
            pending, group_start, last = t.val, j, "prefix"
        elif c == "FRAC":
            if pending is not None or (group is not None and last != "big"):
                break
            group, group_frac, group_start, last = t.val, True, j, "frac"
        elif c == "HALF":
            if group is not None or pending is not None or last not in (None, "big"):
                break
            group, group_frac, group_start, last = 0.5, True, j, "frac"
            if j + 1 < n and toks[j + 1].cls == "ART":
                j += 1
        elif c == "NUM":
            v = t.val
            if t.fuzzy and (j + 1 >= n or toks[j + 1].cls != "SCALE"):
                break  # accept a misspelt number only right before हजार/लाख
            if pending is not None:
                group, group_frac, pending, last = v + pending, True, None, "frac"
            elif group is None:
                group, group_start, tens = v, j, t.tens_word
                group_frac = t.frac and not t.hundreds
                last = "hund" if t.hundreds else ("frac" if t.frac else "num")
            elif last == "hund" and v < 100 and not (t.hundreds or t.frac):
                group, last = group + v, "num"  # पाचशे पन्नास, five hundred fifty
            elif (last == "num" and tens and t.script == "lat" and v < 10
                  and toks[j - 1].script == "lat"):
                group, tens = group + v, False  # twenty five
            else:
                break
        elif c == "SCALE":
            s = t.val
            if pending is not None:
                if pending == 0.25:
                    group = 1.25  # sava lakh
                elif pending == -0.25:
                    group = 0.75  # paune lakh
                else:
                    break
                pending, group_frac = None, True
            if s == 100:
                if last == "hund":
                    break
                if group is None:
                    group, group_start = 1.0, j
                    bare = bare or total == 0
                group, group_frac, last, used100 = group * 100, False, "hund", True
            else:
                if big is not None and s >= big:
                    break
                if group is None:
                    if total:
                        break
                    group, bare = 1.0, True
                total += group * s
                scales.append(s)
                big, group, group_frac, group_start, last = s, None, False, None, "big"
        elif c == "AND":
            nxt = toks[j + 1] if j + 1 < n else None
            nxt2 = toks[j + 2] if j + 2 < n else None
            if group is not None and last == "num" and nxt is not None and (
                    nxt.cls == "HALF" or (nxt.cls == "ART" and nxt2 is not None
                                          and nxt2.cls == "HALF")):
                group, group_frac, last = group + 0.5, True, "frac"  # one and a half
                j += 2 if nxt.cls == "HALF" else 3
                continue
            if last in ("big", "hund") and nxt is not None and nxt.cls in ("NUM", "FRAC", "PREFIX"):
                j += 1
                continue
            break
        else:
            break
        j += 1

    end = j
    if pending is not None:  # a fraction word with nothing after it
        end = group_start
    implicit = None
    if group is not None and pending is None:
        if group_frac and last == "frac":  # "dedh" with no lakh/hazaar after it
            end, group = group_start, None
        elif big is not None and last == "num" and group < 100:
            nxt = toks[end] if end < n else None
            if nxt is not None and nxt.cls in ("DATE", "TIME", "UNIT", "PCT"):
                end, group = group_start, None
            elif big == 100000:
                group, implicit = group * 1000, "after_lakh"  # ek lakh pachchis
            elif big == 10**7:
                group, implicit = group * 100000, "after_crore"
            elif big == 1000:
                group = group * 100 if group < 10 else group
                implicit = "after_thousand"
            else:
                implicit = "unclear"
    elif pending is not None:
        group = None
    if end is None or end <= i:
        return None
    value = total + (group or 0)
    if value == 0 and not scales:
        return None
    span_toks = toks[i:end]
    return _Span(
        i=i, j=end, value=value, scales=scales, used100=used100, bare=bare,
        implicit=implicit,
        has_k=any(t.cls == "SCALE" and t.key == "k" for t in span_toks),
        word_based=any(t.script in ("lat", "dev") for t in span_toks),
        digit_only=all(t.script == "num" for t in span_toks),
        fuzzy=any(t.fuzzy for t in span_toks),
    )


def _link_ranges(toks: list[_Tok], spans: list[_Span]) -> None:
    """'50 se 60 hazaar', 'दोन ते अडीच लाख': the first number takes the second's scale."""
    for a, b in zip(spans, spans[1:]):
        between = toks[a.j:b.i]
        if (len(between) == 1 and between[0].cls in ("RANGE", "AND")
                and not a.scales and not a.used100 and a.value < 1000
                and (b.scales or b.used100)):
            scale = b.scales[0] if b.scales else 100
            a.value *= scale
            a.scales = [scale]
            a.has_k = b.has_k
            a.partner = b


def _unit_after(text: str, toks: list[_Tok], k: int) -> str | None:
    if k >= len(toks):
        return None
    t = toks[k]
    if t.cls == "PER":
        last = k
        while last + 1 < len(toks) and last + 1 <= k + 2 and toks[last + 1].cls == "UNIT":
            last += 1
        return text[t.start:toks[last].end] if last > k else None
    if t.cls == "UNIT":
        last = k
        if k + 1 < len(toks) and toks[k + 1].cls == "UNIT" and not toks[k + 1].after_sep:
            last = k + 1  # square foot, sq ft
        return text[t.start:toks[last].end]
    return None


def _ctx(toks: list[_Tok], lo: int, hi: int) -> bool:
    return any(t.cls == "CTX" for t in toks[max(0, lo):max(0, hi)])


def _mention(text: str, toks: list[_Tok], sp: _Span) -> PriceMention | None:
    n = len(toks)
    prev = toks[sp.i - 1] if sp.i > 0 else None
    nxt = toks[sp.j] if sp.j < n else None
    cur_before = prev is not None and prev.cls == "CUR"
    cur_after = nxt is not None and nxt.cls == "CUR"
    partner_cur = (sp.partner is not None and sp.partner.j < n
                   and toks[sp.partner.j].cls == "CUR")
    currency = cur_before or cur_after or partner_cur
    money = any(s >= 100000 for s in sp.scales) or sp.has_k
    thousand = 1000 in sp.scales
    ctx_near = _ctx(toks, sp.i - 4, sp.i) or _ctx(toks, sp.j, sp.j + 3)
    ctx_tight = _ctx(toks, sp.i - 2, sp.i) or _ctx(toks, sp.j, sp.j + 1)

    first = sp.i - 1 if cur_before else sp.i
    last = sp.j if cur_after else sp.j - 1

    if nxt is not None and nxt.cls == "PCT":
        return PriceMention(round(sp.value, 2), "percent",
                            text[toks[sp.i].start:nxt.end], toks[sp.i].start, nxt.end)
    if nxt is not None and nxt.cls in ("DATE", "TIME") and not cur_before:
        return None
    if prev is not None and prev.cls == "ORDER" and not (currency or money):
        return None

    reasons: list[str] = []
    if nxt is not None and nxt.cls == "UNIT" and not cur_before:
        if not money:
            return None  # a quantity: 500 pieces, 2000 square feet
        reasons.append("a quantity word follows the amount")
    if (sp.digit_only and not (currency or money or ctx_near)
            and 1900 <= sp.value <= 2099 and sp.value.is_integer()):
        return None  # a year

    if currency or money:
        if sp.bare and not currency:
            reasons.append("amount word without a number")
    elif thousand or sp.used100 or (sp.digit_only and sp.value >= 1000):
        if not ctx_near:
            reasons.append("no rupee or price word nearby")
    elif ctx_near:
        if sp.word_based and sp.value < 10:
            return None  # "ek rate batao": one rate, not ₹1
        if not ctx_tight or sp.value < 100:
            reasons.append("price word not next to the number")
    else:
        return None
    if sp.implicit in ("after_thousand", "unclear"):
        reasons.append("unclear how the last part adds up")
    if sp.fuzzy:
        reasons.append("number word spelled unusually")

    amount = round(sp.value, 2)
    if float(amount).is_integer():
        amount = int(amount)
    unit = _unit_after(text, toks, last + 1)
    start, end = toks[first].start, toks[last].end
    return PriceMention(
        amount=amount, kind="amount", text=text[start:end], start=start, end=end,
        needs_checking=bool(reasons), reason="; ".join(reasons) or None,
        unit=unit, currency_said=currency,
    )


def find_numbers(text: str) -> list[tuple[str, float, int, int]]:
    """Every spoken or written number, price or not: (text, value, start, end).
    Phone numbers and dates are left out."""
    toks = tokenize(text)
    out = []
    i = 0
    while i < len(toks):
        t = toks[i]
        if not t.blocked and t.cls in _NUM_START:
            sp = _parse(toks, i)
            if sp is not None and not sp.bare:
                s, e = toks[sp.i].start, toks[sp.j - 1].end
                v = round(sp.value, 2)
                out.append((text[s:e], int(v) if float(v).is_integer() else v, s, e))
                i = sp.j
                continue
        i += 1
    return out


def find_prices(text: str) -> list[PriceMention]:
    toks = tokenize(text)
    spans: list[_Span] = []
    i = 0
    while i < len(toks):
        t = toks[i]
        if not t.blocked and t.cls in _NUM_START:
            sp = _parse(toks, i)
            if sp is not None:
                spans.append(sp)
                i = sp.j
                continue
        i += 1
    _link_ranges(toks, spans)
    out = []
    for sp in spans:
        m = _mention(text, toks, sp)
        if m is not None:
            out.append(m)
    return out
