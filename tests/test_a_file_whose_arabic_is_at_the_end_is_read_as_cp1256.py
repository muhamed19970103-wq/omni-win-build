"""ملف عربي في آخر صف بيتقرا بالترميز الصح، مش «utf-8 بثقة ١٠٠٪».

DF-144 (١٢ ديسمبر ٢٠٢٦): ملف ٤٠٠٠ صف إنجليزي والعربي في آخر صف، محفوظ من ويندوز
بـcp1256. المعاينة كانت بتقول «الترميز: utf-8 (تلقائي، ثقة ١٠٠٪)» والتحميل بعدها
بيفشل بـ`Invalid unicode` — أول ٦٤ كيلو كلهم ASCII، والـASCII لوحده مش بيفرّق بين
UTF-8 وcp1256. الإصلاح: الذيل بيروح للمكتشف كدليل تاني لما الرأس ASCII.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from omni.imports.service import ImportRequest, execute, preview, resolved_encoding

_LAST_ROW = "أحمد,900.00"


def _rows(count: int = 4000) -> list[str]:
    return ["name,amount"] + [f"item{index},{index}.00" for index in range(count)] + [_LAST_ROW]


def _write(path: Path, encoding: str, rows: list[str] | None = None) -> Path:
    path.write_bytes(("\n".join(rows or _rows()) + "\n").encode(encoding))
    return path


def _encoding_note(path: Path) -> str:
    result = preview(ImportRequest(path, "t"))
    notes = [note for note in (result.notes or []) if "الترميز" in note]
    assert notes, "المعاينة لازم تقول الترميز اللي هتقرا بيه"
    return notes[0]


def test_a_cp1256_file_whose_arabic_is_past_the_head_is_read_as_cp1256(tmp_path: Path) -> None:
    path = _write(tmp_path / "windows.csv", "cp1256")
    assert path.stat().st_size > 65536, "الملف لازم يكون أطول من عيّنة الكشف"

    guess = resolved_encoding(ImportRequest(path, "t"))
    assert guess.encoding == "cp1256", (guess.encoding, guess.method)

    last_line = path.read_text(encoding=guess.encoding).splitlines()[-1]
    assert last_line == _LAST_ROW, last_line


def test_the_screen_names_cp1256_instead_of_utf8(tmp_path: Path) -> None:
    note = _encoding_note(_write(tmp_path / "windows.csv", "cp1256"))
    assert "cp1256" in note, note
    assert "utf-8" not in note, note


def test_the_same_shape_saved_as_utf8_stays_utf8(tmp_path: Path) -> None:
    note = _encoding_note(_write(tmp_path / "utf8.csv", "utf-8"))
    assert "utf-8" in note, note


def test_a_pure_ascii_file_is_still_utf8(tmp_path: Path) -> None:
    path = _write(tmp_path / "ascii.csv", "ascii", _rows()[:-1])
    note = _encoding_note(path)
    assert "utf-8" in note, note


def test_the_import_itself_reads_the_last_row_as_arabic(tmp_path: Path) -> None:
    """المعاينة الصح لوحدها مش كفاية: التحميل هو اللي كان بيفشل بـ`Invalid unicode`."""
    path = _write(tmp_path / "windows.csv", "cp1256")
    connection = duckdb.connect()
    rows = execute(ImportRequest(path, "t"), connection)
    assert rows == 4001, rows
    arabic = connection.execute("select count(*) from t where name like '%حمد%'").fetchone()
    assert arabic == (1,), arabic
