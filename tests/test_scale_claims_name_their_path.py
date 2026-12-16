"""رقم ١٠٠ مليون مايطلعش بلا مساره — والضابط السالب بيثبت إن الفلتر بيشتغل."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]


def _checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_scale_claims", ROOT / "scripts" / "check_scale_claims.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_claim_without_its_path_is_flagged() -> None:
    checker = _checker()

    assert checker.claim_problem("البرنامج بيحسب ١٠٠ مليون صف في ثانية") is not None
    assert checker.claim_problem("the program computes 100_000_000 rows") is None


def test_a_claim_that_names_the_streaming_path_passes() -> None:
    checker = _checker()

    assert checker.claim_problem("مسار بث: ١٠٠ مليون صف في ١٫٢٨ ثانية") is None
    assert checker.claim_problem("stream path: 100,000,000 rows") is None


def test_the_constant_definition_is_not_a_claim() -> None:
    checker = _checker()

    assert checker.claim_problem("PROMPT_ROW_TARGET = 100_000_000") is None


def test_the_tree_has_no_claim_without_its_path() -> None:
    checker = _checker()

    assert checker.scan() == []
