"""Callense trial: watch the inbox folder and process each new recording.

    python -m callense.trial            keep watching (Ctrl+C to stop)
    python -m callense.trial --once     process what is in the inbox, then stop
    python -m callense.trial --rebuild-excel   write every call from the database again
    python -m callense.trial CALL-0003  process that call again (its row is updated)
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path

from . import config, offline
from .store import Store

_k32 = ctypes.windll.kernel32


def say(msg: str) -> None:
    print(f"{datetime.now():%H:%M:%S}  {msg}", flush=True)


def _still_being_written(path: Path) -> bool:
    """True if another program still has the file open for writing."""
    _k32.CreateFileW.restype = ctypes.c_void_p
    h = _k32.CreateFileW(str(path), 0x80000000, 0x1, None, 3, 0, None)  # read, share read only
    if h in (None, ctypes.c_void_p(-1).value):
        return True
    _k32.CloseHandle(ctypes.c_void_p(h))
    return False


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _employee(path: Path) -> str | None:
    rel = path.relative_to(config.INBOX)
    return rel.parts[0] if len(rel.parts) > 1 else None


class Inbox:
    """Finds recordings that are completely copied."""

    def __init__(self, store: Store):
        self.store = store
        self.seen: dict[Path, tuple[int, float, float]] = {}  # size, mtime, unchanged since
        self.done: set[tuple[Path, int, float]] = set()

    def scan(self) -> None:
        now = time.time()
        for p in config.INBOX.rglob("*"):
            if (not p.is_file() or p.suffix.lower() not in config.AUDIO_EXT
                    or p.name.startswith(("~", "."))):
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            key = (p, st.st_size, st.st_mtime)
            if key in self.done:
                continue
            old = self.seen.get(p)
            if not old or old[:2] != (st.st_size, st.st_mtime):
                self.seen[p] = (st.st_size, st.st_mtime, now)
                continue
            if now - old[2] < config.SETTLE_S or st.st_size == 0 or _still_being_written(p):
                continue
            self.done.add(key)
            sha = _sha256(p)
            known = self.store.known_hash(sha)
            if known:
                if Path(self.store.get(known)["source_path"]) != p:
                    say(f"{p.name}: same recording as {known}, not added again")
                continue
            cid = self.store.add_file(p, sha, _employee(p))
            say(f"New recording {p.name} -> {cid}")


def _excel_row(call: dict) -> dict:
    if call["status"] == "done":
        row = json.loads(call["result_json"])["row"]
    else:
        row = {"Call ID": call["call_id"], "Employee": call.get("employee") or config.NOT_KNOWN,
               "Recording file": call["source_path"],
               "Needs checking": f"Processing failed: {call['error']}",
               "Status": "FAILED - " + config.TRIAL_NOTE}
    if isinstance(row.get("Date"), str) and row["Date"][:2] == "20":
        row["Date"] = date.fromisoformat(row["Date"])
    return row


class ExcelWriter:
    def __init__(self, store: Store):
        self.store, self.last_try, self.waiting_msg = store, 0.0, False

    def flush(self, force: bool = False) -> None:
        from .excel import ExcelLocked, upsert_rows
        pending = self.store.pending_excel()
        if not pending or (not force and time.time() - self.last_try < config.EXCEL_RETRY_S
                           and self.waiting_msg):
            return
        self.last_try = time.time()
        try:
            upsert_rows(config.EXCEL, [_excel_row(c) for c in pending])
        except ExcelLocked:
            if not self.waiting_msg:
                say(f"Excel file is open: {len(pending)} row(s) will be added when you close it")
            self.waiting_msg = True
            return
        except Exception as e:  # never stop watching because of Excel; rows stay in the database
            if not self.waiting_msg:
                say(f"Excel could not be updated ({type(e).__name__}: {e}); will try again")
                with open(config.ERRORS, "a", encoding="utf-8") as f:
                    f.write(f"\n{datetime.now():%Y-%m-%d %H:%M:%S} Excel\n{traceback.format_exc()}")
            self.waiting_msg = True
            return
        self.store.mark_excel_done([c["call_id"] for c in pending])
        self.waiting_msg = False
        say(f"Excel updated: {', '.join(c['call_id'] for c in pending)}")


def process_next(store: Store) -> bool:
    from .pipeline import process
    call = store.next_waiting()
    if not call:
        return False
    cid = call["call_id"]
    store.start(cid)
    say(f"Processing {cid} ({call['file_name']}), attempt {store.get(cid)['attempts']} of 3")
    t0 = time.perf_counter()
    try:
        result = process(call, say=lambda m: say(m))
    except Exception as e:  # one bad recording never stops the others
        msg = _plain_error(e)
        store.fail(cid, msg)
        with open(config.ERRORS, "a", encoding="utf-8") as f:
            f.write(f"\n{datetime.now():%Y-%m-%d %H:%M:%S} {cid} {call['file_name']}\n")
            f.write(traceback.format_exc())
        state = store.get(cid)["status"]
        say(f"ERROR {cid} ({call['file_name']}): {msg}"
            + ("  - will try again" if state == "waiting" else "  - gave up after 3 tries"))
        return True
    result["timings"]["total_s"] = round(time.perf_counter() - t0, 1)
    store.finish(cid, result)
    say(f"Done {cid} in {result['timings']['total_s']:.0f} s")
    return True


def _plain_error(e: Exception) -> str:
    from .audio import AudioError
    from .llm import LLMError
    if isinstance(e, (AudioError, LLMError, FileNotFoundError)):
        return str(e)
    return f"unexpected problem ({type(e).__name__}: {e}); details in trial/errors.log"


def main(argv: list[str]) -> int:
    offline.enable()
    _k32.SetThreadExecutionState(0x80000000 | 0x00000001)  # stay awake while watching
    for d in (config.INBOX, config.TRANSCRIPTS):
        d.mkdir(parents=True, exist_ok=True)
    store = Store(config.DB)
    excel = ExcelWriter(store)
    if "--rebuild-excel" in argv:
        for c in store.all_calls():
            if c["status"] in ("done", "failed"):
                store.db.execute("UPDATE calls SET excel_done=0 WHERE call_id=?", (c["call_id"],))
        excel.flush(force=True)
        return 0
    for cid in [a for a in argv if a.upper().startswith("CALL-")]:
        store.redo(cid.upper())  # python -m callense.trial CALL-0003  -> process it again
        say(f"{cid.upper()} will be processed again")
    once = "--once" in argv
    print("=" * 64)
    print(f" Callense TRIAL - {config.TRIAL_NOTE}. Runs offline.")
    print(f" Copy recordings into:  {config.INBOX}")
    print("   (put them in a sub-folder named after the employee, if you like)")
    print(f" Excel file:            {config.EXCEL}")
    print(f" Transcripts:           {config.TRANSCRIPTS}")
    print(" Close this window or press Ctrl+C to stop. Nothing is lost when you stop.")
    print("=" * 64, flush=True)
    inbox = Inbox(store)
    idle_since = time.time()
    try:
        while True:
            inbox.scan()
            worked = process_next(store)
            excel.flush(force=worked)
            if worked:
                idle_since = time.time()
                continue
            if once and time.time() - idle_since > config.SETTLE_S * 2 + 2:
                excel.flush(force=True)
                break
            time.sleep(config.SCAN_EVERY_S)
    except KeyboardInterrupt:
        say("Stopped. Unfinished calls continue next time.")
    if offline.blocked:
        say(f"Note: blocked {len(offline.blocked)} internet connection attempt(s): {set(offline.blocked)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
