"""أول شاشة بعد التثبيت فيها كلام: التحليل والفحص مش فاضيين.

DF-216 (١٢ ديسمبر ٢٠٢٦): `build_window([])` كان بيعرض ٣٦ صف في الشبكة،
و`shell.analysis.summary()` و`shell.assurance.summary()` بيرجّعوا نص فاضي —
يعني أول حاجة بيشوفها محمد بعد التثبيت جدول بلا كلمة تقول له هو بيشوف إيه.
التست ده بيثبّت السلوك اللي اتصلح (مع DF-156): الشاشتين بيتكلموا من غير ما
المستخدم يدوس حاجة.
"""

from __future__ import annotations

import os
import re

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.desktop import build_window

_ARABIC = re.compile(r"[\u0600-\u06FF]")


#: النافذة والتطبيق بيتحفظوا في متغيرات الملف: لو الـQApplication اتجمع كنفاية
#: بعد أول تست، كل ويدجت بيتحول لكائن C++ متمسوح واللي بعده بيرمي RuntimeError.
_KEPT: list[object] = []


def _first_run() -> tuple[object, dict]:
    if not _KEPT:
        app, window, facts = build_window([])
        _KEPT.extend([app, window, facts])
    return _KEPT[1], _KEPT[2]


@pytest.fixture(scope="module")
def first_run():
    return _first_run()


def test_the_analysis_screen_says_what_it_is_showing(first_run) -> None:
    window, facts = first_run
    summary = window.shell.analysis.summary()
    assert summary.strip(), "التحليل فاضي في التشغيل الافتراضي"
    assert _ARABIC.search(summary), summary
    assert str(facts["rows"]) in summary, (summary, facts["rows"])


def test_the_assurance_screen_says_something_before_any_click(first_run) -> None:
    window, _facts = first_run
    summary = window.shell.assurance.summary()
    assert summary.strip(), "الفحص فاضي في التشغيل الافتراضي"
    assert _ARABIC.search(summary), summary
    assert len(summary) > 20, summary


def test_the_review_screen_says_how_much_is_waiting() -> None:
    # نافذة خاصة بالتست ده: لوحدة المراجعة كائنات Qt بتتمسح بعد أول استخدام في
    # نفس النافذة، فالاعتماد على نافذة مشتركة بيرمي RuntimeError.
    _app, window, _facts = build_window([])
    summary = window.shell.review_screen.summary()
    assert summary.strip(), "المراجعة فاضية في التشغيل الافتراضي"
    assert _ARABIC.search(summary), summary
