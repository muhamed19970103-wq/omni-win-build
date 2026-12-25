"""DF-279: `nan` بايثون الخام ممنوع يوصل للشاشة.

الصورة اللي الوالد بصّ عليها فيها «أقوى ارتباط: مدين مع دائن = nan+». السبب:
`pl.corr` بيرجّع NaN (مش None) لما التباين صفر أو الصفوف قليلة، و`abs(nan) > x`
دايمًا False فالحلقة كانت بتاخد NaN وتنسّقه `f"{nan:+.2f}"`.

التست بيمشي على الحالتين: عمود رقمي ثابت (تباين صفر) لازم يقول جملة عربية،
والعمود اللي فيه ارتباط حقيقي لازم يطلع رقم منسّق.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import polars as pl
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.shell.analysis import AnalysisScreen  # noqa: E402

RAW = re.compile(r"\b(nan|inf|-inf|None)\b", re.IGNORECASE)


class _Profile:
    """أقل بروفايل يكفي `_correlate`: أسماء وأنواع."""

    class _Column:
        def __init__(self, name: str, kind: str) -> None:
            self.name = name
            self.kind = kind

    def __init__(self, columns: list[tuple[str, str]]) -> None:
        self.profiles = [self._Column(name, kind) for name, kind in columns]


def _screen() -> AnalysisScreen:
    return AnalysisScreen.__new__(AnalysisScreen)


def test_a_constant_column_does_not_print_nan() -> None:
    frame = pl.DataFrame({"مدين": [5.0, 5.0, 5.0], "دائن": [1.0, 2.0, 3.0]})
    profile = _Profile([("مدين", "money"), ("دائن", "money")])
    text = _screen()._correlate(frame, profile)
    assert not RAW.search(text), text
    assert "الارتباط" in text


def test_a_real_correlation_still_prints_a_number() -> None:
    frame = pl.DataFrame({"مدين": [1.0, 2.0, 3.0, 4.0], "دائن": [2.0, 4.0, 6.0, 8.0]})
    profile = _Profile([("مدين", "money"), ("دائن", "money")])
    text = _screen()._correlate(frame, profile)
    assert not RAW.search(text), text
    assert re.search(r"[+-]\d\.\d\d", text), text
