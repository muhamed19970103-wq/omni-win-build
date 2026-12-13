"""نفس الملف ما يدّيش رقمين: المعاينة والجدول بيقروا الخلية بقاعدة واحدة (DF-140).

المعاينة بتختار فاصل عشري للعمود مرة واحدة، والجدول بيقرا كل خلية. عمود فيه أكتر
من شكل (نقطة لوحدها، فاصلة لوحدها، الفاصلتين مع بعض) مبقاش ليه قاعدة واحدة،
فالاتنين بيرجعوا لقاعدة كل قيمة — والقاعدتين كانوا مختلفين: «1.234» كانت ألفًا
في المعاينة و1.234 في الجدول، يعني نفس الملف برقمين فرقهم ألف مرة.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from omni.imports.service import ImportRequest, preview
from omni.storage.columnar import write_parquet

#: الأعمدة اللي في الإدخال، وزيادة عليها أشكال بتظهر في ملفات حقيقية.
COLUMNS = {
    "one_shape_dot": ("1.234", "12.500"),
    "one_shape_comma": ("48,5678", "50,1234"),
    "thousands_comma": ("1,234", "12,500"),
    "european": ("1.234,50", "900,00"),
    "mixed": ("1.234", "48,5678", "12,500", "1.234,50"),
    "arabic_digits": ("١٢٣٤", "٢٬٥٠٠"),
    "parentheses": ("(1,234)", "(900,00)"),
}

#: عمود الفاصلتين فيه معنيين: لسه مفتوح في DF-140 (القاعدة على مستوى العمود).
STILL_OPEN = {"parentheses"}


def _read_both(
    tmp_path: Path, column: str, values: tuple[str, ...]
) -> tuple[list[object], list[object]]:
    source = tmp_path / f"{column}.csv"
    lines = ["name,amount"] + [f'row{index},"{value}"' for index, value in enumerate(values)]
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")
    shown = [row[1] for row in preview(ImportRequest(source, "src")).rows]
    target = tmp_path / f"{column}.parquet"
    connection = duckdb.connect()
    write_parquet(connection, source=source, target=target, delimiter=",", encoding="utf-8")
    stored = [
        row[0]
        for row in connection.execute(
            f"SELECT amount FROM read_parquet('{target}')"  # noqa: S608 - a temp path this test wrote
        ).fetchall()
    ]
    return shown, stored


@pytest.mark.parametrize("column", sorted(set(COLUMNS) - STILL_OPEN))
def test_the_preview_and_the_table_read_the_same_value(tmp_path: Path, column: str) -> None:
    shown, stored = _read_both(tmp_path, column, COLUMNS[column])
    assert len(shown) == len(stored) == len(COLUMNS[column])
    for index, (first, second) in enumerate(zip(shown, stored, strict=True)):
        assert Decimal(str(first)) == Decimal(str(second)).normalize(), (
            f"{column}: value {index} reads {first} in the preview and {second} in the table"
        )


def test_a_mixed_column_keeps_each_value_in_its_own_scale(tmp_path: Path) -> None:
    """الأرقام نفسها، مش بس الاتفاق: 1.234 مش 1234، و12,500 مش 12.5."""
    shown, _stored = _read_both(tmp_path, "mixed", COLUMNS["mixed"])
    assert [Decimal(str(value)) for value in shown] == [
        Decimal("1.234"),
        Decimal("48.5678"),
        Decimal("12500"),
        Decimal("1234.50"),
    ]


def test_the_documented_single_shape_columns_still_read_as_before(tmp_path: Path) -> None:
    shown, _stored = _read_both(tmp_path, "one_shape_dot", COLUMNS["one_shape_dot"])
    assert [Decimal(str(value)) for value in shown] == [Decimal("1.234"), Decimal("12.500")]
    shown, _stored = _read_both(tmp_path, "one_shape_comma", COLUMNS["one_shape_comma"])
    assert [Decimal(str(value)) for value in shown] == [Decimal("48.5678"), Decimal("50.1234")]
