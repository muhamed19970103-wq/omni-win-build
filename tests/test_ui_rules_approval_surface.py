"""سطح نتائج القواعد: كل نتيجة بتتعرض، وغير المعتمد بيبان بكلمة المحرك نفسها."""

from __future__ import annotations

import os
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any

from omni.rules.approval import NOT_APPROVED_AR, ApprovalState
from omni.rules.engine import PackEvaluation, RuleOutcome
from omni.rules.models import RuleSeverity
from omni.ui.rules_panel import RulesPanel


@pytest.fixture(scope="module")
def app():
    """One application for the module."""
    from omni.ui.app import create_app  # noqa: PLC0415

    return create_app([])


def _outcome(rule_id: str, status: str, *, approved: bool, message: str = "") -> RuleOutcome:
    return RuleOutcome(
        rule_id=rule_id,
        status=status,  # type: ignore[arg-type]
        severity=RuleSeverity.HIGH,
        message_ar=message,
        approval=ApprovalState.REVIEWED if approved else ApprovalState.UNREVIEWED,
        rule_version="1.0",
        reviewed_by="م. سامي" if approved else None,
    )


def _evaluation(*outcomes: RuleOutcome) -> PackEvaluation:
    return PackEvaluation(
        pack_id="EG-VAT",
        version="1.0",
        content_hash="0" * 64,
        on_date=date(2026, 12, 10),
        outcomes=tuple(outcomes),
    )


@pytest.mark.usefixtures("app")
def test_every_outcome_is_on_screen_including_the_ones_that_passed() -> None:
    panel = RulesPanel()
    evaluation = _evaluation(
        _outcome("EG-VAT-001", "passed", approved=True),
        _outcome("EG-VAT-002", "violated", approved=True, message="الفرق أكبر من الحد"),
        _outcome("EG-VAT-003", "error", approved=True),
    )
    assert panel.show_evaluation(evaluation) == 3
    texts = panel.row_texts()
    assert len(texts) == 3
    assert any("عدّت" in text for text in texts)
    assert any("مخالفة" in text for text in texts)
    assert any("تعذّر التقييم" in text for text in texts)


@pytest.mark.usefixtures("app")
def test_an_unreviewed_rule_carries_the_engines_own_words_on_its_row() -> None:
    panel = RulesPanel()
    panel.show_evaluation(
        _evaluation(
            _outcome("EG-VAT-004", "passed", approved=False),
            _outcome("EG-VAT-005", "violated", approved=True, message="فرق"),
        )
    )
    unreviewed = panel.row_texts()[0]
    assert NOT_APPROVED_AR in unreviewed
    assert NOT_APPROVED_AR not in panel.row_texts()[1]


@pytest.mark.usefixtures("app")
def test_a_pack_with_an_unreviewed_rule_shows_the_banner() -> None:
    panel = RulesPanel()
    panel.show_evaluation(_evaluation(_outcome("EG-VAT-006", "passed", approved=False)))
    assert panel.is_banner_visible()
    assert panel.banner_text() == NOT_APPROVED_AR


@pytest.mark.usefixtures("app")
def test_a_fully_reviewed_pack_shows_nothing_at_all() -> None:
    panel = RulesPanel()
    panel.show_evaluation(_evaluation(_outcome("EG-VAT-007", "passed", approved=True)))
    assert not panel.is_banner_visible()
    assert panel.banner_text() == ""
    assert NOT_APPROVED_AR not in " ".join(panel.row_texts())


@pytest.mark.usefixtures("app")
def test_a_fiscal_pack_gets_a_banner_and_no_per_rule_rows() -> None:
    """حزم fiscal بترجّع أرقام مش نتايج، فالوسم على الحزمة بس."""

    class _Pack:
        is_approved = False
        approval_flag = NOT_APPROVED_AR

    panel = RulesPanel()
    assert panel.show_pack(_Pack()) == 0
    assert panel.banner_text() == NOT_APPROVED_AR
    assert panel.row_texts() == []

    class _Approved(_Pack):
        is_approved = True
        approval_flag = ""

    panel.show_pack(_Approved())
    assert not panel.is_banner_visible()


def _window_with_shell() -> Any:
    """نافذة كاملة بقشرة، عشان السطح يتجرّب من مكانه الحقيقي مش من الكلاس لوحده."""
    import duckdb  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    from omni.ui.app import main_window  # noqa: PLC0415
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415

    connection = duckdb.connect()
    connection.register("src", pd.DataFrame({"المبلغ": [100.0, 100.0]}))
    return main_window(DuckTableModel(connection, "src"), dataset_label="قيود", with_shell=True)






@pytest.mark.usefixtures("app")
def test_a_rule_that_does_not_apply_says_so_with_its_reason() -> None:
    """سطر القاعدة اللي مش منطبقة بيقول ليه، مش «خارج السريان» بس."""
    panel = RulesPanel()
    skipped = replace(
        _outcome("EG-VAT-004", "skipped", approved=True),
        detail="not in force on 2026-12-10",
    )
    evaluation = _evaluation(skipped, _outcome("EG-VAT-005", "passed", approved=True))
    panel.show_evaluation(evaluation)
    lines = panel.row_texts()
    assert "القاعدة مش منطبقة" in lines[0], lines
    assert "مش سارية في تاريخ التقييم" in lines[0], lines
    assert "القاعدة مش منطبقة" not in lines[1], "القاعدة اللي عدّت اتكتبت مش منطبقة"


@pytest.mark.usefixtures("app")
def test_the_summary_line_counts_the_rules_that_do_not_apply() -> None:
    """سطر واحد فوق القايمة يقول كام قاعدة مش منطبقة وليه."""
    panel = RulesPanel()
    skipped = [
        replace(
            _outcome(f"EG-VAT-10{i}", "skipped", approved=True),
            detail="jurisdiction does not match",
        )
        for i in range(3)
    ]
    panel.show_evaluation(_evaluation(*skipped, _outcome("EG-VAT-200", "passed", approved=True)))
    text = panel.not_applicable_text()
    assert "3" in text, text
    assert "اختصاص مختلف" in text, text


@pytest.mark.usefixtures("app")
def test_no_summary_line_when_every_rule_applies() -> None:
    """الضابط السالب: كل القواعد منطبقة → مفيش سطر."""
    panel = RulesPanel()
    panel.show_evaluation(_evaluation(_outcome("EG-VAT-001", "passed", approved=True)))
    assert panel.not_applicable_text() == ""
