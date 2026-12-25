import pytest
from openpyxl import load_workbook

from callense.trial.excel import COLUMNS, ExcelLocked, upsert_rows
from callense.trial.store import Store


def _row(call_id, summary="s"):
    return {"Call ID": call_id, "Summary": summary}


# ---------------------------------------------------------------- database

def test_same_recording_added_twice_is_one_call(tmp_path):
    s = Store(tmp_path / "c.db")
    a = s.add_file(tmp_path / "x.m4a", "abc123", "Asha")
    b = s.add_file(tmp_path / "copy of x.m4a", "abc123", "Asha")
    assert a == b
    assert len(s.all_calls()) == 1


def test_call_ids_are_stable_and_readable(tmp_path):
    s = Store(tmp_path / "c.db")
    first = s.add_file(tmp_path / "a.m4a", "h1", None)
    second = s.add_file(tmp_path / "b.m4a", "h2", None)
    assert (first, second) == ("CALL-0001", "CALL-0002")


def test_unfinished_call_is_resumed_after_restart(tmp_path):
    s = Store(tmp_path / "c.db")
    cid = s.add_file(tmp_path / "a.m4a", "h1", None)
    assert s.next_waiting()["call_id"] == cid
    s.start(cid)
    s2 = Store(tmp_path / "c.db")  # power cut, program started again
    assert s2.next_waiting()["call_id"] == cid


def test_failed_call_is_retried_three_times_then_stops(tmp_path):
    s = Store(tmp_path / "c.db")
    cid = s.add_file(tmp_path / "a.m4a", "h1", None)
    for _ in range(3):
        s.start(cid)
        s.fail(cid, "could not read the audio")
    assert s.next_waiting() is None
    row = s.get(cid)
    assert row["status"] == "failed" and row["attempts"] == 3
    assert row["excel_done"] == 0  # the failure still goes to Excel


# ---------------------------------------------------------------- excel

def test_excel_gets_header_and_one_row_per_call(tmp_path):
    f = tmp_path / "calls.xlsx"
    upsert_rows(f, [_row("CALL-0001"), _row("CALL-0002")])
    ws = load_workbook(f).active
    assert [c.value for c in ws[1]] == COLUMNS
    assert ws.max_row == 3


def test_same_call_written_again_updates_its_row(tmp_path):
    f = tmp_path / "calls.xlsx"
    upsert_rows(f, [_row("CALL-0001", "old")])
    upsert_rows(f, [_row("CALL-0001", "new")])
    ws = load_workbook(f).active
    assert ws.max_row == 2
    assert ws.cell(2, COLUMNS.index("Summary") + 1).value == "new"


def test_open_excel_file_is_not_touched(tmp_path):
    f = tmp_path / "calls.xlsx"
    upsert_rows(f, [_row("CALL-0001")])
    before = f.read_bytes()
    (tmp_path / "~$calls.xlsx").write_bytes(b"owner")  # Excel's own lock file
    with pytest.raises(ExcelLocked):
        upsert_rows(f, [_row("CALL-0002")])
    assert f.read_bytes() == before


def test_excel_file_held_open_by_another_program_waits(tmp_path):
    import ctypes
    f = tmp_path / "calls.xlsx"
    upsert_rows(f, [_row("CALL-0001")])
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = ctypes.c_void_p
    h = k.CreateFileW(str(f), 0x80000000, 0, None, 3, 0, None)  # share nothing
    try:
        with pytest.raises(ExcelLocked):
            upsert_rows(f, [_row("CALL-0002")])
    finally:
        k.CloseHandle(ctypes.c_void_p(h))
    upsert_rows(f, [_row("CALL-0002")])
    assert load_workbook(f).active.max_row == 3
