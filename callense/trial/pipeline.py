"""One recording in: transcript files and one Excel row out.
The recording itself is only read, never changed."""
from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from . import asr, audio, config, fileinfo, lang, speakers
from .analysis import Analysis, Line, analyse, mmss
from .llm import LocalLLM

NM, NK = config.NOT_MENTIONED, config.NOT_KNOWN

# which engine transcribes which language (chosen by bench/trial_asr_check.py results)
ENGINE = {"en": "whisper", "hi": "whisper", "mr": "whisper"}


def _lines(words: list[asr.Word], turns: list[speakers.Turn]) -> list[Line]:
    out: list[Line] = []
    for w in words:
        spk = speakers.speaker_at(turns, w.start, w.end) if turns else "?"
        unsure = w.p < asr.UNSURE_WORD_P
        if out and out[-1].speaker == spk and w.start - out[-1].end < 1.5 and w.end - out[-1].start < 30:
            last = out[-1]
            last.text += " " + w.text
            last.end = w.end
        else:
            last = Line(w.start, w.end, spk, w.text)
            out.append(last)
        if unsure:
            last.unsure.append(w.text)
    return out


def _language_label(code: str, probs: dict, text: str, checks: list[str]) -> str:
    if max(probs.values() or [1]) < 0.5:
        checks.append("Language unsure")
    if code == "en":
        return "English" + (" + Hindi" if probs.get("hi", 0) > 0.15 else "")
    eng = lang.english_share(text) > 0.12 or probs.get("en", 0) > 0.15
    if code == "hi":
        return "Hinglish (Hindi + English)" if eng else "Hindi"
    hi_n, mr_n = lang.marker_counts(text)
    mix = []
    if hi_n >= 0.3 * max(1, hi_n + mr_n):
        mix.append("Hindi")
    if eng:
        mix.append("English")
    return "Marathi" + (" + " + " + ".join(mix) if mix else "")


def transcribe(path: Path, say=print) -> dict:
    """Audio to speaker-labelled lines. Returns everything needed later."""
    t0 = time.perf_counter()
    pr = audio.probe(path)
    mono = audio.decode(path)
    duration = len(mono) / audio.SR
    checks: list[str] = []
    out = {"duration": duration, "probe": asdict(pr), "checks": checks, "lines": [],
           "language": NK, "language_code": None, "engine": None, "timings": {}}
    if audio.speech_level(mono) < 0.02:
        checks.append("No speech found (silent or empty recording)")
        return out

    say("  separating the two voices ...")
    turns: list[speakers.Turn] = []
    try:
        if pr.channels == 2:
            stereo = audio.decode(path, channels=2)
            if audio.separate_channels(stereo):
                turns = speakers.by_channel(stereo)
                out["speaker_method"] = "separate channels"
        if not turns and duration > 3:
            turns = speakers.by_voice(mono)
            out["speaker_method"] = "voice"
    except Exception as e:  # speakers are useful, not essential
        checks.append(f"Speakers could not be separated ({type(e).__name__})")
    if len({t.speaker for t in turns}) < 2:
        checks.append("Only one voice found: who said what needs checking")
    out["timings"]["speakers_s"] = round(time.perf_counter() - t0, 1)

    say("  transcribing ...")
    t1 = time.perf_counter()
    eng = asr.Whisper()
    try:
        probs = eng.language_probs(mono)
        code = "en" if probs["en"] >= max(probs["hi"], probs["mr"]) else (
            "mr" if probs["mr"] > probs["hi"] else "hi")
        words = eng.words(mono, code)
        if code in ("hi", "mr"):
            text = " ".join(w.text for w in words)
            hi_n, mr_n = lang.marker_counts(text)
            other = "mr" if code == "hi" else "hi"
            if (mr_n if other == "mr" else hi_n) >= max(5, 2 * (hi_n if other == "mr" else mr_n)):
                code = other  # the words say it is the other language: transcribe again
                words = eng.words(mono, code)
        out["engine"] = f"{eng.name} ({'graphics card' if eng.device == 'cuda' else 'processor'})"
    finally:
        eng.close()
    out["timings"]["transcribe_s"] = round(time.perf_counter() - t1, 1)
    lines = _lines(words, turns)
    text = " ".join(ln.text for ln in lines)
    out["language_code"] = code
    out["language_probs"] = {k: round(v, 2) for k, v in probs.items()}
    out["language"] = _language_label(code, probs, text, checks)
    unsure = sum(len(ln.unsure) for ln in lines)
    if words and unsure / len(words) > 0.10:
        checks.append(f"{unsure} unclear words (marked (?) in the transcript)")
    if not words:
        checks.append("No words recognised")
    out["lines"] = lines
    return out


def save_transcript(call_id: str, src: Path, t: dict, a: Analysis | None) -> Path:
    config.TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    base = config.TRANSCRIPTS / f"{call_id} {src.stem}"
    head = [f"Callense transcript - {config.TRIAL_NOTE}",
            f"Call: {call_id}    Recording: {src.name}",
            f"Language: {t['language']}    Length: {mmss(t['duration'])}    Engine: {t['engine']}",
            "Words marked (?) were unclear to the recogniser. Speakers are a guess.",
            ""]
    body = [f"[{mmss(ln.start)}] {ln.speaker if ln.speaker not in ('A', 'B', '?') else 'Speaker ' + ln.speaker}: "
            f"{ln.shown()}" for ln in t["lines"]]
    base.with_suffix(".txt").write_text("\n".join(head + body) + "\n", encoding="utf-8")
    data = {k: v for k, v in t.items() if k != "lines"}
    data["lines"] = [asdict(ln) for ln in t["lines"]]
    data["analysis"] = asdict(a) if a else None
    base.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str),
                                         encoding="utf-8")
    return base.with_suffix(".txt")


def _join(items: list[str]) -> str:
    return "\n".join(f"• {x}" for x in items) if items else NM


def process(call: dict, say=print) -> dict:
    """Full processing of one call row from the database. Returns the Excel row."""
    src = Path(call["source_path"])
    if not src.exists():
        raise FileNotFoundError("the recording is no longer in the inbox folder")
    t = transcribe(src, say)
    return analyse_and_row(call, src, t, say)


def analyse_and_row(call: dict, src: Path, t: dict, say=print) -> dict:
    info = fileinfo.call_info(src.name, t["probe"].get("tags"))
    a = None
    skip = None
    if not t["lines"]:
        skip = "not analysed: no speech"
    elif t["duration"] < config.SHORT_CALL_S:
        skip = "not analysed: call shorter than 20 seconds (transcript only)"
    else:
        say("  analysing with the local AI ...")
        t2 = time.perf_counter()
        llm = LocalLLM()
        try:
            a = analyse(t["lines"], llm)
            t["llm_device"] = llm.device
        finally:
            llm.close()
        t["timings"]["analysis_s"] = round(time.perf_counter() - t2, 1)
    transcript = save_transcript(call["call_id"], src, t, a)
    unclear = None
    if a and a.quality == "mostly unclear":
        unclear = "not filled in: transcript mostly unclear (listen to the recording)"

    checks = t["checks"] + (a.checks if a else [])
    if info.name:
        client = f"{info.name} (phone contact name)"
    elif a and a.client_name != NM:
        client = f"{a.client_name} (heard in call, check spelling)"
    else:
        client = NM if a else NK
    row = {
        "Call ID": call["call_id"],
        "Date": info.date.isoformat() if info.date else NK,
        "Time": info.time.strftime("%H:%M") if info.time else NK,
        "Employee": call.get("employee") or NK,
        "Client name": client,
        "Number": info.number or NK,
        "Duration": mmss(t["duration"]),
        "Language": t["language"],
        "What the employee said": skip or unclear or _join(a.employee_said),
        "What the client said": skip or unclear or _join(a.client_said),
        "Summary": skip or a.summary,
        "Prices": skip or _join(a.prices),
        "Final price": skip or unclear or a.final_price,
        "Green flags": skip or unclear or _join(a.green),
        "Red flags": skip or unclear or _join(a.red),
        "Important details": skip or unclear or _join(a.details),
        "Next step": skip or unclear or a.next_step,
        "Needs checking": _join(checks) if checks else "nothing flagged (still a trial: check)",
        "Transcript file": str(transcript),
        "Recording file": str(src),
        "Status": config.TRIAL_NOTE,
    }
    return {"row": row, "timings": t["timings"], "engine": t["engine"],
            "llm_device": t.get("llm_device"), "date_source": info.date_source}
