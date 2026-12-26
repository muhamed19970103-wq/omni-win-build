"""DF-285: فتح ملف بيغيّر التاب اللي بيفتح، مش ترتيب الشريط.

كان `apply_content_kind` بيعيد ترتيب الشاشات بـ`moveTab` على كل ملف بيتفتح،
فاللي اتعوّد على مكان تاب معيّن كان بيلاقيه اتنقل تحت إيده. الترتيب بقى ثابت،
واللي بيتغيّر هو التحديد.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _order(window) -> list[str]:
    return [window.tabs.tabText(index) for index in range(window.tabs.count())]


@pytest.fixture(scope="module")
def app():
    from omni.ui.app import create_app  # noqa: PLC0415 - يحتاج Qt

    return create_app([])


def test_a_ledger_opens_without_moving_a_single_tab(app, tmp_path: Path) -> None:
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt

    ledger = tmp_path / "ledger.csv"
    ledger.write_text(
        "التاريخ,البيان,مدين,دائن\n"
        "2026-01-05,فاتورة,1200.50,0\n"
        "2026-01-09,سداد,0,1200.50\n",
        encoding="utf-8",
    )
    _app, window, _facts = build_window([])
    try:
        before = _order(window)
        window.shell.load_path(ledger)
        window.shell.wait_for_load(30)
        app.processEvents()
        after = _order(window)
        assert after == before, f"the bar reordered itself when a file opened: {before} -> {after}"
        # التحديد هو اللي بيتغيّر: التاب النشط هو تاب نوع المستند، مش تاب ثابت.
        from omni.ui.shell.tab_policy import document_tab_for  # noqa: PLC0415

        kind = getattr(window.shell, "_document_kind", None)
        key = document_tab_for(getattr(kind, "kind", None)) if kind is not None else None
        if key is None:
            key = window.shell._content_layout.default
        active = window.tabs.currentWidget()
        assert active is window.shell._tab_widgets.get(key), (
            f"the file opened on «{window.tabs.tabText(window.tabs.currentIndex())}» "
            f"instead of «{key}»"
        )
    finally:
        window.close()


def test_the_chip_choice_keeps_the_order_too(app) -> None:
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt

    _app, window, _facts = build_window([])
    try:
        before = _order(window)
        for kind in ("accounting", "engineering", "text", "text_numbers", "unsure"):
            window.shell.apply_content_kind(kind)
            assert _order(window) == before, f"«{kind}» moved the tabs"
    finally:
        window.close()
