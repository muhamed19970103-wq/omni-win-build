"""The gate fails when a register row still calls a fixed defect open.

The check exists because the register lagged the tree four times in one morning. A row
that says "DF-81 مفتوح" after DF-81 was fixed sends the next reader to work that is done.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest
from tests.build_repo_history import REASON, commit_count, is_single_commit_tree

# مستودع بناء بشجرة واحدة مالوش تاريخ، والاختبارات دي بتقارن بالتاريخ.
# الحارس ده كان بيتخطى على شجرة كوميت واحد، والـcheckout الافتراضي في الرن
# (عمق ١) كان بيخلي أي مستودع يبان كده — يعني الحارس اللي بيصدر
# `docs/START-HERE.md` ماكانش بيشتغل في المكان الوحيد اللي بيصدر منه
# (مراجعة ٢٩ ديسمبر ٢٠٢٦). التخطي بقى على التست اللي محتاج تاريخ بس.

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_register_staleness.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_register_staleness", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_real_register_carries_no_stale_claim() -> None:
    """The tree as it stands: nothing claims a fixed defect is open."""
    module = _script()
    assert module.stale_rows() == []
    assert module.missing_commits() == []


def test_a_row_calling_a_fixed_defect_open_is_caught(tmp_path, monkeypatch) -> None:
    """Negative control: one stale row is enough to fail the check."""
    module = _script()
    defects = tmp_path / "defects.md"
    defects.write_text(
        "## DF-901 — something\n- الحالة: مفتوح — مسجّل\n\n"
        "## DF-901\n- الحالة: اتصلح (14 ديسمبر 2026)\n",
        encoding="utf-8",
    )
    register = tmp_path / "register.md"
    register.write_text(
        "| البند | نص | مطلوب | الحالة | الدليل |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| P9-99 | شيء | قصير | جزئي | DF-901 **مفتوح** ولسه |\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(module.stale_rows.__globals__, "REGISTER", register)
    monkeypatch.setitem(module.stale_rows.__globals__, "DEFECTS", defects)

    found = module.stale_rows()

    assert found, "a row calling a fixed defect open was not reported"
    assert found[0][0] == "P9-99"
    assert found[0][2] == ["DF-901"]


def test_a_row_mentioning_a_fixed_defect_as_lesson_is_not_flagged(tmp_path, monkeypatch) -> None:
    """A row may cite a closed defect as a lesson; that is not a claim it is open."""
    module = _script()
    defects = tmp_path / "defects.md"
    defects.write_text("## DF-901\n- الحالة: اتصلح (14 ديسمبر 2026)\n", encoding="utf-8")
    register = tmp_path / "register.md"
    register.write_text(
        "| البند | نص | مطلوب | الحالة | الدليل |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| P9-99 | شيء | قصير | جزئي | نفس درس DF-901 في الحد القوي |\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(module.stale_rows.__globals__, "REGISTER", register)
    monkeypatch.setitem(module.stale_rows.__globals__, "DEFECTS", defects)

    assert module.stale_rows() == []


def test_a_split_defect_does_not_inherit_its_siblings_status(tmp_path, monkeypatch) -> None:
    """`DF-902` المفتوح مش بيتقري مقفول عشان `DF-902a` اتقفل.

    العيوب المنفصلة بتاخد لاحقة حرفية، والنمط القديم كان بيقسم على `DF-\\d+` بس،
    فقسم `DF-902` كان بيبلع `DF-902a` و`DF-902b` وبياخد آخر سطر حالة فيهم. النتيجة:
    بند مفتوح بيتقري مقفول، والحارس بيفشل على صف سليم.
    """
    module = _script()
    defects = tmp_path / "defects.md"
    defects.write_text(
        "## DF-902 — الأب\n- الحالة: مفتوح — مستني مدخل\n\n"
        "## DF-902a — الجزء الأول\n- الحالة: اتصلح (30 ديسمبر 2026)\n\n"
        "## DF-902b — الجزء التاني\n- الحالة: مفتوح — لسه\n",
        encoding="utf-8",
    )
    register = tmp_path / "register.md"
    register.write_text(
        "| البند | نص | مطلوب | الحالة | الدليل |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| P9-98 | شيء | قصير | جزئي | DF-902 **مفتوح** ولسه |\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(module.stale_rows.__globals__, "REGISTER", register)
    monkeypatch.setitem(module.stale_rows.__globals__, "DEFECTS", defects)
    assert module.stale_rows() == []

    # والطرف التاني: صف بيقول إن `DF-902a` مفتوح وهو مقفول — لازم يتلقط.
    register.write_text(
        "| البند | نص | مطلوب | الحالة | الدليل |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| P9-97 | شيء | قصير | جزئي | DF-902a **مفتوح** ولسه |\n",
        encoding="utf-8",
    )
    assert module.stale_rows() == [("P9-97", "جزئي", ["DF-902a"])]
