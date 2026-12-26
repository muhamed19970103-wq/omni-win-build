"""DF-281 و DF-282: مركز المهام الفاضي ما بيعرضش زرار شغّال، وبيقول إنه فاضي.

«إلغاء المهمة» كان مفعّل والمركز فاضي تمامًا: زرار ساكت بلبس تاني. والمساحة
الفاضية كانت بيضاء بلا كلمة، فالشاشة بتبان بايظة مش فاضية.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from omni.ui.app import create_app  # noqa: PLC0415 - يحتاج Qt

    return create_app([])


def _centre(window):
    from omni.ui.shell.jobs_center import JobCenter  # noqa: PLC0415 - يحتاج Qt

    return window.findChildren(JobCenter)[0]


def test_the_cancel_button_is_dead_while_the_centre_is_empty(app) -> None:
    from omni.branding.catalog import t  # noqa: PLC0415 - يحتاج Qt
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt

    _app, window, _facts = build_window([])
    try:
        centre = _centre(window)
        assert centre.rows == []
        assert centre.cancel_button.isEnabled() is False, "زرار الإلغاء مفعّل ومفيش مهمة"
        assert centre.empty.isVisibleTo(centre) is True, "المركز الفاضي مالوش سطر"
        assert centre.empty.text() == t("shell.jobs.empty")
    finally:
        window.close()


def test_the_button_lives_only_with_a_selected_running_job(app) -> None:
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt
    from omni.ui.jobs import TaskRunner  # noqa: PLC0415 - يحتاج Qt

    _app, window, _facts = build_window([])
    try:
        centre = _centre(window)
        runner = TaskRunner()
        row = centre.track("مهمة تجريبية", runner)
        item = centre.tree.topLevelItem(0)
        assert centre.empty.isVisibleTo(centre) is False, "السطر لسه ظاهر وفيه مهمة"

        # مفيش صف مختار: الزرار مقفول حتى لو فيه مهمة.
        assert centre.cancel_button.isEnabled() is False

        centre.tree.setCurrentItem(item)
        assert centre.cancel_button.isEnabled() is True, "مفيش زرار إلغاء لمهمة مختارة"

        # خلصت المهمة: الزرار بيتقفل تاني.
        centre._finish(row.job_id, "خلص", "")
        assert centre.cancel_button.isEnabled() is False, "الزرار فاضل شغّال بعد ما المهمة خلصت"
    finally:
        window.close()


def test_pressing_the_button_with_nothing_selected_changes_nothing(app) -> None:
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt

    _app, window, _facts = build_window([])
    try:
        centre = _centre(window)
        assert centre.cancel_current() is False
        assert centre.rows == []
    finally:
        window.close()
