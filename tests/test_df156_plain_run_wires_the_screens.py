"""DF-156: التشغيل العادي بيوصل الشاشات بالجدول اللي قدام المستخدم.

القياس اللي سجّل العيب: تشغيل البرنامج من غير وسائط كان بيعرض ٣٦ صفًا في الشبكة،
و`shell.assurance._source = None` · `analysis.source = None` · `review._model = None` ·
`cross_source._source = None`؛ ودوسة «افحص» بترجّع «لا جدول مفتوح بعد.» — بيانات
ظاهرة قدام المستخدم وشاشات بتقول مفيش جدول.

السبب: `_after_load` (اللي بيوصل الشاشات) كان بيتنادى بس لو الملف جاي من سطر
الأوامر أو `--demo`، مش على مسار المشروع النموذجي الافتراضي.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.desktop import build_window
from omni.ui.shell import controller

#: مشروع نموذجي حقيقي، ومسار التشغيل الافتراضي (من غير `--file` ولا `--demo`).
SAMPLE = "ledger-sample"


def _window(argv: list[str]) -> tuple[object, object, dict]:
    app, window, facts = build_window(argv)
    return app, window, facts


def test_the_default_run_wires_analysis_review_assurance_and_cross_source() -> None:
    app, window, facts = _window(["--sample", SAMPLE])
    shell = window.shell
    assert facts["rows"] > 0, facts
    # التحليل: بيقرا نفس الجدول اللي على الشاشة.
    assert shell.analysis.data_rows() == facts["rows"], shell.analysis.data_rows()
    assert "مفيش جدول" not in shell.analysis.summary()
    # المراجعة: نفس الموديل.
    assert getattr(shell.review_screen, "_model", None) is not None
    # الضمان: نفس الاتصال ونفس العرض.
    assert getattr(shell.assurance, "_source", None) is not None
    # مقارنة المصادر: اتصال حقيقي، مش None.
    assert getattr(shell.cross_source, "_connection", None) is not None
    window.close()
    app.quit()


def test_without_the_wiring_call_the_screens_stay_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    """تجربة عكسية: من غير `_after_load` الشاشات بترجع «مفيش جدول» — فالتست بيقيس النداء.

    ده نفس السلوك اللي كان في البند: الشبكة مليانة والشاشات فاضية.
    """
    monkeypatch.setattr(controller.Shell, "_after_load", lambda *_args: None)
    app, window, facts = _window(["--sample", SAMPLE])
    shell = window.shell
    assert facts["rows"] > 0
    assert shell.analysis.data_rows() != facts["rows"], "من غير النداء التحليل عرف الجدول؟"
    assert getattr(shell.assurance, "_source", None) is None
    window.close()
    app.quit()
