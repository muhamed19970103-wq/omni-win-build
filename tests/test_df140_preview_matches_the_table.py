"""نفس الملف ما يدّيش رقمين: المعاينة والجدول بيقروا العمود بقاعدة واحدة (DF-140).

القاعدة على مستوى العمود، مرة واحدة، ومصدرها أقوى دليل في العمود: قيمة فيها
فاصلة وبعدها مش ٣ منازل (زي «48,5678» أو «900,00») معناها إن الفاصلة عشرية في
العمود كله، فالنقطة فيه آلاف وبتتشال — ودي القراءة الوحيدة اللي بتخلّي كل قيم
العمود صالحة. من غيرها كان العمود الواحد بيتقرا بقاعدتين: «1.234» بـ1.234
و«48,5678» بـ48.5678، يعني رقم من الاتنين غلط ألف مرة.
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
    "comma_three": ("1,234", "12,500"),
    "european": ("1.234,50", "900,00"),
    "mixed": ("1.234", "48,5678", "12,500", "1.234,50"),
    "arabic_digits": ("١٢٣٤", "٢٬٥٠٠"),
    "parentheses": ("(1,234)", "(900,00)"),
    "grouped_dot": ("1.234.567", "12.500"),
    "grouped_comma": ("1,234,567", "12,500"),
    "euro_millions": ("1.234.567,89", "2.000,00"),
    "us_millions": ("1,234,567.89", "2,000.00"),
    "three_decimals": ("0.125", "0.5"),
}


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


@pytest.mark.parametrize("column", sorted(COLUMNS))
def test_the_preview_and_the_table_read_the_same_value(tmp_path: Path, column: str) -> None:
    shown, stored = _read_both(tmp_path, column, COLUMNS[column])
    assert len(shown) == len(stored) == len(COLUMNS[column])
    for index, (first, second) in enumerate(zip(shown, stored, strict=True)):
        assert Decimal(str(first)) == Decimal(str(second)).normalize(), (
            f"{column}: value {index} reads {first} in the preview and {second} in the table"
        )


def test_a_mixed_column_takes_the_one_convention_that_fits_it(tmp_path: Path) -> None:
    """العمود المختلط بياخد القاعدة اللي بتخلّي كل قيمه صالحة، مش قاعدة لكل قيمة.

    «48,5678» بأربع منازل بعد الفاصلة مينفعش تكون آلاف، فالفاصلة عشرية في العمود
    كله: «1.234» بقى 1234 (النقطة آلاف) و«12,500» بقى 12.5 (٣ منازل عشرية).
    """
    shown, stored = _read_both(tmp_path, "mixed", COLUMNS["mixed"])
    expected = [Decimal("1234"), Decimal("48.5678"), Decimal("12.5"), Decimal("1234.50")]
    assert [Decimal(str(value)) for value in shown] == expected
    assert [Decimal(str(value)).normalize() for value in stored] == expected


def test_a_column_whose_comma_can_only_be_thousands_is_read_that_way(tmp_path: Path) -> None:
    """«1,234» و«12,500»: مفيش قيمة بتفرض الفاصلة عشرية، فهي آلاف في العمود كله."""
    shown, stored = _read_both(tmp_path, "comma_three", COLUMNS["comma_three"])
    assert [Decimal(str(value)) for value in shown] == [Decimal("1234"), Decimal("12500")]
    assert [Decimal(str(value)) for value in stored] == [Decimal("1234"), Decimal("12500")]


def test_the_documented_single_shape_columns_still_read_as_before(tmp_path: Path) -> None:
    shown, _stored = _read_both(tmp_path, "one_shape_dot", COLUMNS["one_shape_dot"])
    assert [Decimal(str(value)) for value in shown] == [Decimal("1.234"), Decimal("12.500")]
    shown, _stored = _read_both(tmp_path, "one_shape_comma", COLUMNS["one_shape_comma"])
    assert [Decimal(str(value)) for value in shown] == [Decimal("48.5678"), Decimal("50.1234")]


def test_two_dot_groups_are_thousands_not_a_fraction(tmp_path: Path) -> None:
    """«1.234.567» مجموعتا آلاف: النقطة آلاف في العمود كله، فـ«12.500» 12500."""
    shown, stored = _read_both(tmp_path, "grouped_dot", COLUMNS["grouped_dot"])
    expected = [Decimal("1234567"), Decimal("12500")]
    assert [Decimal(str(value)) for value in shown] == expected
    assert [Decimal(str(value)) for value in stored] == expected
