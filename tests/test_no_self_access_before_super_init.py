"""مفيش ويدجت بيلمس `self` قبل `super().__init__()`.

السبب (رن `50152814098`، جوب «Which UI file kills the interpreter» على ويندوز):
`Windows fatal exception: access violation` في نص بناء النافذة، والمكدس
`trust.py:86 _refresh` ← `trust.py:64 __init__` ← `window.py:519 _build_ribbon`
← `app.py:120 main_window`. السبب إن `ConfidenceBadge.__init__` كان بيكتب
`self._confidence` وبينادي `self._text()`/`self._tone()` **قبل** `super().__init__()`،
فأول استدعاء لـ`self.style()` بيقرا مؤشر Qt لسه مش متولّد.

التست بيمسح كل `__init__` في `src/omni/ui` ويرفض أي إسناد لـ`self.<attr>`
قبل نداء `super().__init__()`.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui"


def _super_init_line(node: ast.FunctionDef) -> int | None:
    for stmt in ast.walk(node):
        if not isinstance(stmt, ast.Call) or not isinstance(stmt.func, ast.Attribute):
            continue
        if stmt.func.attr != "__init__":
            continue
        inner = stmt.func.value
        if isinstance(inner, ast.Call) and getattr(inner.func, "id", "") == "super":
            return stmt.lineno
    return None


def _offenders() -> list[str]:
    found: list[str] = []
    for path in sorted(UI.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef) or node.name != "__init__":
                continue
            boundary = _super_init_line(node)
            if boundary is None:
                continue
            for stmt in node.body:
                if stmt.lineno >= boundary:
                    continue
                targets = []
                if isinstance(stmt, ast.Assign):
                    targets = stmt.targets
                elif isinstance(stmt, ast.AnnAssign):
                    targets = [stmt.target]
                for target in targets:
                    if (
                        isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"
                    ):
                        relative = path.relative_to(UI.parents[2])
                        found.append(f"{relative}:{stmt.lineno}")
    return found


def test_no_init_touches_self_before_super() -> None:
    offenders = _offenders()
    assert offenders == [], (
        "هذه الملفات بتكتب على `self` قبل `super().__init__()`، وده بيقرا كائن Qt "
        f"لسه مش متولّد: {offenders}"
    )


def test_the_badge_still_reads_a_score_and_its_absence() -> None:
    """بعد الإصلاح: الشارة لسه بتقول الدرجة وبتقول «بدون درجة» لما مفيش."""
    pytest.importorskip("PySide6")
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from omni.trust import Confidence
    from omni.ui.app import create_app
    from omni.ui.shell.trust import ConfidenceBadge

    create_app([])
    empty = ConfidenceBadge(None)
    assert empty.text()
    assert empty.property("tone") == "neutral"
    scored = ConfidenceBadge(Confidence(score=0.87, source="المحرك"))
    assert "87" in scored.text()
