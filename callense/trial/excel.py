"""One Excel row per call, found by its Call ID, so a call is never added twice.

If the file is open in Excel, nothing is written: ExcelLocked is raised and
the caller tries again later. The database keeps every row until then.
"""
from __future__ import annotations

import os
from datetime import date, time
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

COLUMNS = [
    "Call ID", "Date", "Time", "Employee", "Client name", "Number", "Duration", "Language",
    "What the employee said", "What the client said", "Summary", "Prices", "Final price",
    "Green flags", "Red flags", "Important details", "Next step", "Needs checking",
    "Transcript file", "Recording file", "Status",
]
_WIDTH = {"Call ID": 11, "Date": 11, "Time": 9, "Duration": 9, "Language": 14, "Number": 16,
          "Summary": 50, "Prices": 45, "What the employee said": 40, "What the client said": 40,
          "Green flags": 35, "Red flags": 35, "Important details": 40, "Next step": 30,
          "Needs checking": 40, "Transcript file": 30, "Recording file": 30, "Status": 22}


class ExcelLocked(Exception):
    """The Excel file is open, so the row has to wait."""


def _lock_file(path: Path) -> Path:
    return path.with_name("~$" + path.name)


def _new_book() -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "Calls"
    ws.append(COLUMNS)
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="1F4E78")
    for i, name in enumerate(COLUMNS, 1):
        c = ws.cell(1, i)
        c.font, c.fill = head, fill
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = _WIDTH.get(name, 18)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    return wb


def _write_cell(ws, r: int, col: int, value) -> None:
    c = ws.cell(r, col)
    c.value = value
    c.alignment = Alignment(wrap_text=True, vertical="top")
    if isinstance(value, date):
        c.number_format = "dd-mm-yyyy"
    elif isinstance(value, time):
        c.number_format = "hh:mm"


def upsert_rows(path: Path, rows: list[dict]) -> None:
    path = Path(path)
    if _lock_file(path).exists():
        raise ExcelLocked(str(path))
    try:
        wb = load_workbook(path) if path.exists() else _new_book()
    except PermissionError:
        raise ExcelLocked(str(path)) from None
    ws = wb.active
    header = [c.value for c in ws[1]]
    for name in COLUMNS:  # tolerate columns the user added or moved
        if name not in header:
            header.append(name)
            ws.cell(1, len(header), name)
    where = {ws.cell(r, header.index("Call ID") + 1).value: r for r in range(2, ws.max_row + 1)}
    for row in rows:
        r = where.get(row["Call ID"]) or ws.max_row + 1
        where[row["Call ID"]] = r
        for name, value in row.items():
            if name in header:
                _write_cell(ws, r, header.index(name) + 1, value)
    ws.auto_filter.ref = ws.dimensions
    tmp = path.with_name(path.stem + ".saving.xlsx")
    wb.save(tmp)
    try:
        if _lock_file(path).exists():
            raise PermissionError
        os.replace(tmp, path)
    except PermissionError:
        tmp.unlink(missing_ok=True)
        raise ExcelLocked(str(path)) from None
