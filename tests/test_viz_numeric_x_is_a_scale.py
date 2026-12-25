"""المحور الرقمي محور قيم، مش قايمة فئات.

DF-17: سكاتر بـ١٠٠٠ صف ومحور x رقمي كان بيترسم ٣١ علامة والكابشن يقول
«top 30 + الباقي»، والمحور بيعرض القيم كتسميات مش كمقياس. الاختبار ده بيمسك
التلاتة: عدد العلامات، ونوع التسميات، وسلوك الفئات لما تكون فئات فعلًا.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import pytest
from tests.factories import chart_spec

from omni.viz import render
from omni.viz.models import Channel, DataRef, FieldRef, Integrity, MarkType

matplotlib.use("Agg")

#: عدد الصفوف في الرسمة الرقمية: أكبر من سقف الفئات (٣٠) عشان السقف يبان.
ROWS = 40


def _numeric_rows(count: int = ROWS) -> list[dict[str, object]]:
    """صفوف بمحور x رقمي حقيقي: ١٠، ٢٠، ٣٠ … مش ١، ٢، ٣."""
    return [{"x": float(index * 10), "y": float(index % 7)} for index in range(1, count + 1)]


def _text_rows(count: int = ROWS) -> list[dict[str, object]]:
    """نفس الشكل بمحور فئات: أسماء عملاء مش أرقام."""
    return [{"x": f"عميل {index}", "y": float(index % 7)} for index in range(1, count + 1)]


def _spec(mark: MarkType, dtype: str) -> object:
    return chart_spec(
        mark=mark,
        data=DataRef(
            dataset_id="dataset:sales",
            dataset_hash="0" * 64,
            row_count=ROWS,
            columns=["x", "y"],
        ),
        integrity=Integrity(plotted_row_count=ROWS, source_row_count=ROWS),
        encoding={
            Channel.X: FieldRef(field="x", dtype=dtype),  # type: ignore[arg-type]
            Channel.Y: FieldRef(field="y", dtype="number"),  # type: ignore[arg-type]
        },
    )


def _draw(mark: MarkType, rows: list[dict[str, object]], dtype: str, target: Path) -> object:
    return render.render(_spec(mark, dtype), rows, target)


@pytest.mark.parametrize("mark", [MarkType.POINT, MarkType.LINE, MarkType.AREA])
def test_a_numeric_x_keeps_every_mark_and_is_not_capped(mark: MarkType, tmp_path: Path) -> None:
    """كل صف بيرسم علامة: مفيش «top 30 + الباقي» على محور رقمي."""
    result = _draw(mark, _numeric_rows(), "number", tmp_path / "numeric.png")

    assert result.marks_drawn == ROWS
    assert "top 30" not in result.integrity_text


@pytest.mark.parametrize("mark", [MarkType.POINT, MarkType.LINE, MarkType.AREA])
def test_a_numeric_x_axis_reads_as_a_scale(mark: MarkType, tmp_path: Path) -> None:
    """التسميات على المحور قيم من المقياس، مش ٤٠ تسمية فئة متقطّعة."""
    result = _draw(mark, _numeric_rows(), "number", tmp_path / "scale.png")

    labels = [label for label in result.tick_labels if label.strip()]
    assert 1 < len(labels) <= 14, labels
    # علامة السالب على المحور ممكن تيجي «−» (U+2212) مش «-».
    numbers = [float(label.replace(",", "").replace("\u2212", "-")) for label in labels]
    assert max(numbers) >= 300  # القيمة الأخيرة ٤٠٠، فالمحور واصلها
    assert min(numbers) <= 100


def test_a_text_x_keeps_the_category_cap(tmp_path: Path) -> None:
    """الفئات الحقيقية لسه بتتقصّ على ٣٠ + «الباقي»: الإصلاح مش شال الحماية."""
    result = _draw(MarkType.POINT, _text_rows(), "text", tmp_path / "text.png")

    assert result.marks_drawn == 31
    assert "top 30" in result.integrity_text


def _date_rows(count: int = ROWS) -> list[dict[str, object]]:
    """صفوف بمحور x تواريخ يومية متتالية."""
    import datetime  # noqa: PLC0415 - وقت الحاجة

    start = datetime.date(2026, 1, 1)
    return [
        {"x": (start + datetime.timedelta(days=index)).isoformat(), "y": float(index % 7)}
        for index in range(count)
    ]


@pytest.mark.parametrize("mark", [MarkType.POINT, MarkType.LINE, MarkType.AREA])
def test_a_date_x_keeps_every_mark_and_is_not_capped(mark: MarkType, tmp_path: Path) -> None:
    """سلسلة يومية أطول من ٣٠ يوم: كل يوم علامة، ومفيش «top 30 + الباقي»."""
    result = _draw(mark, _date_rows(), "text", tmp_path / "dates.png")

    assert result.marks_drawn == ROWS
    assert "top 30" not in result.integrity_text


@pytest.mark.parametrize("mark", [MarkType.POINT, MarkType.LINE, MarkType.AREA])
def test_a_date_x_axis_reads_as_dates(mark: MarkType, tmp_path: Path) -> None:
    """التسميات تواريخ متفرّقة على المحور، مش ٤٠ اسم فئة فوق بعض."""
    result = _draw(mark, _date_rows(), "text", tmp_path / "date-axis.png")

    labels = [label for label in result.tick_labels if label.strip()]
    assert 1 < len(labels) <= 14, labels
    assert all("-" in label for label in labels), labels


def _two_point_rows() -> list[dict[str, object]]:
    """صفين بس: واحد تحت على الشمال، والتاني فوق على اليمين — لو المحور عادي."""
    return [{"x": 10.0, "y": 1.0}, {"x": 20.0, "y": 10.0}]


def _leftmost_blue_row(path: Path) -> tuple[int, int, int]:
    """(عمود أقصى الشمال، صفه، ارتفاع الحبر) للعلامات الزرقاء في الصورة.

    البحث باللون مش بالحبر: الحبر الداكن فيه كمان إطار المحور وتسمياته.
    الرسمة فيها علامتين بس، واللي قيمته أكبر هو اللي لازم يكون على الشمال لو
    المحور مقلوب — وصفّه بيقول هو العلامة العليا ولا السفلية.
    """
    import numpy as np  # noqa: PLC0415 - وقت الحاجة
    from PIL import Image  # noqa: PLC0415 - وقت الحاجة

    image = np.asarray(Image.open(path).convert("RGB"), dtype=int)
    blue = (image[:, :, 2] > 120) & (image[:, :, 0] < 90) & (image[:, :, 1] > 60)
    rows = np.where(blue.any(axis=1))[0]
    columns = np.where(blue.any(axis=0))[0]
    assert len(rows)
    assert len(columns)
    left = int(columns[0])
    left_rows = np.where(blue[:, left])[0]
    return left, int(left_rows.mean()), int(rows[-1] - rows[0])


def test_the_x_axis_points_one_way_in_every_chart(tmp_path: Path) -> None:
    """اتجاه محور x واحد عبر POINT/LINE/AREA × رقمي/تاريخ/فئوي، ومتطابق بصريًا.

    تقرير فيه سكاتر مقلوب ولاين عادي = اتجاهين متناقضين في نفس الورقة. التست
    بيقيس الاتجاه المعلن من كل رسمة، وبيتأكد إن الصورة نفسها بتمشي معاه:
    العلامة اللي قيمتها أكبر على نفس الناحية في التلاتة.
    """
    directions: dict[tuple[str, str], bool] = {}
    for mark in (MarkType.POINT, MarkType.LINE, MarkType.AREA):
        for kind, rows, dtype in (
            ("number", _numeric_rows(), "number"),
            ("date", _date_rows(), "text"),
            ("text", _text_rows(), "text"),
        ):
            result = _draw(mark, rows, dtype, tmp_path / f"{mark.value}-{kind}.png")
            directions[(mark.value, kind)] = result.x_inverted

    assert len(set(directions.values())) == 1, directions
    inverted = directions[(MarkType.POINT.value, "number")]

    for mark in (MarkType.POINT, MarkType.LINE, MarkType.AREA):
        two = _draw(mark, _two_point_rows(), "number", tmp_path / f"{mark.value}-two.png")
        assert two.marks_drawn == 2
        _left, row, height = _leftmost_blue_row(tmp_path / f"{mark.value}-two.png")
        # العلامة اللي قيمتها أكبر (y=10) هي العليا: لو المحور مقلوب لازم تكون
        # هي اللي على الشمال — يعني أول لون أزرق من الشمال في النص العلوي.
        assert (row < height / 2) == inverted, (mark.value, row, height)
