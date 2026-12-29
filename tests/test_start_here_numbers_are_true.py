"""أرقام `docs/START-HERE.md` مطابقة للشجرة، ومفيش كوميت مذكور مش موجود.

الملف ده أول حاجة أي حد بيقراها. لما أرقامه اتكتبت بإيد، قال 656 اختبار فازنج
والفعلي 1,081، و«739 ملف» والفعلي 996، وشهادتين على كوميتين مش في الهيستوري
أصلًا. الحرس هنا بيمنع الرجوع: الأرقام اللي بتتحسب بسرعة بتتقارن بالبلوك، وأي
كوميت مذكور لازم يكون في الهيستوري.

الأرقام البطيئة (تشغيل pytest وruff) بيتولدها `scripts/start_here_numbers.py`
وقت الكتابة، مش هنا: الحرس بيفحص إن البلوك موجود وإن اللي يتقاس بسرعة مطابق.
"""

from __future__ import annotations

import importlib.util
import re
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
DOC = ROOT / "docs/START-HERE.md"


def _script() -> ModuleType:
    path = ROOT / "scripts/start_here_numbers.py"
    spec = importlib.util.spec_from_file_location("start_here_numbers", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _block() -> str:
    text = DOC.read_text(encoding="utf-8")
    pattern = r"<!-- start-here-numbers:start -->(.*?)<!-- start-here-numbers:end -->"
    match = re.search(pattern, text, re.S)
    assert match is not None, "the generated block is missing from docs/START-HERE.md"
    return match.group(1)


def test_the_doc_carries_the_generated_block() -> None:
    assert "start_here_numbers.py" in _block()


@pytest.mark.skipif(commit_count() < 2, reason=REASON)
def test_no_commit_cited_in_the_doc_is_missing_from_the_history() -> None:
    missing = _script()._missing_commits()
    assert missing == [], f"commits cited but not in the history: {missing}"


@pytest.mark.skipif(commit_count() < 2, reason=REASON)
def test_a_cited_commit_that_does_not_exist_is_caught() -> None:
    """الضابط السالب: كوميت وهمي في السجل لازم يتلقط، مش يعدّي."""
    script = _script()
    text = DOC.read_text(encoding="utf-8") + "\nشهادة تشغيل على `deadbeef0` هنا.\n"
    missing = script._missing_commits(overrides={DOC: text})
    assert any("deadbeef0" in item for item in missing), missing


def test_the_head_row_matches_the_release_record() -> None:
    """الرأس اللي الملف بيقوله هو اللي في `BUILD-RECORD.md` — حقيقة المرآة."""
    script = _script()
    assert script.block_head() == script.record_head() != ""


def test_the_fuzz_shape_in_the_block_is_the_one_in_the_code() -> None:
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        from fuzz import hostile  # noqa: PLC0415 - the definition itself
    finally:
        sys.path.pop(0)
    block = _block()
    assert f"| أهداف الفازنج | {len(hostile.TARGETS)} |" in block
    assert f"| بذور الفازنج | {len(hostile.SEEDS)} |" in block


def test_the_test_file_counts_in_the_block_are_the_ones_on_disk() -> None:
    files, with_tests = _script()._test_files()
    block = _block()
    assert f"| ملفات `tests/` | {files} |" in block
    assert f"| منها فيها اختبارات | {with_tests} |" in block


def test_the_head_row_names_a_commit_that_is_really_behind_this_one() -> None:
    """الرأس في البلوك كان `370eae8` و`--check` ما كانش بيفحصه أصلًا."""
    script = _script()
    head = script.block_head()
    assert head, "the block has no head row"
    assert script._head_problem(head) == "", script._head_problem(head)


def test_a_commit_outside_the_history_is_refused_unless_it_carries_the_mark() -> None:
    """OPEN-DEFECTS فيه 15 سطر على هيستوري اتلاشى؛ العلامة بتقبلهم، وغيرها بيترفض."""
    script = _script()
    gone = "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef"
    plain = f"شهادة على `{gone}` من غير علامة"
    marked = f"شهادة على `{gone}` — {script.OLD_HISTORY_MARK}"
    # الملفين الاتنين بيتقرأوا: لازم التجاوز يغطيهم، وإلا سطر في التاني بيخرّب التست.
    both_plain = dict.fromkeys(script.CITED_FILES, plain)
    both_marked = dict.fromkeys(script.CITED_FILES, marked)
    assert script._missing_commits(both_plain), "an unmarked missing commit slipped through"
    assert script._missing_commits(both_marked) == [], "the mark did not cover the line"


def test_the_fuzz_row_reports_a_tree_number_and_the_machine_split() -> None:
    """الرقم في البلوك لازم يكون رقم شجرة، والانقسام (passed/skipped) بتاع المكنة."""
    block = _block()
    row = next(line for line in block.splitlines() if line.startswith("| الفازنج |"))
    total = _script()._collected("tests/fuzz")
    assert f"| الفازنج | {total} تست" in row, row
    assert "passed" in row, row
    assert "skipped" in row, row
    assert "على المكنة دي" in row, row
