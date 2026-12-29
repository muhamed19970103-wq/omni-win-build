"""حارس START-HERE: البلوك المتكومّت بيطابق ملفات نفس الكوميت.

نفس الثقب اللي كان في عدّاد السجل: `verify()` بيقارن الملف بالشجرة، فالكوميت
اللي بيسلّم بلوكاً قديماً بيعدّي واللي بعده هو اللي بيحمرّ. الضوابط السالبة تحت
بتتأكد إن الحارس بيفشل فعلاً.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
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

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "start_here_numbers.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("start_here_head", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _git(root: Path, *arguments: str) -> None:
    git = shutil.which("git")
    assert git is not None
    subprocess.run(  # noqa: S603 - git بمسار كامل، وأوامر ثابتة في تست
        [git, "-c", "user.email=t@example.invalid", "-c", "user.name=t", *arguments],
        cwd=root,
        check=True,
        capture_output=True,
    )


def _repo(tmp_path: Path, *, files: int, with_tests: int) -> Path:
    """مستودع فيه ملفين اختبار (واحد فيهم `def test_`) وبلوك بيقول أرقاماً."""
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "tests").mkdir()
    _git(root, "init", "-q")
    (root / "docs" / "START-HERE.md").write_text(
        "# ابدأ من هنا\n\n"
        "| الرقم | القيمة | الأمر |\n| --- | --- | --- |\n"
        f"| ملفات `tests/` | {files} | `find tests -name '*.py'` |\n"
        f"| منها فيها اختبارات | {with_tests} | نفس الملفات + `def test_` |\n",
        encoding="utf-8",
    )
    (root / "tests" / "a.py").write_text(
        "def test_one() -> None:\n    assert True\n", encoding="utf-8"
    )
    (root / "tests" / "b.py").write_text("VALUE = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    return root


def test_a_matching_commit_passes(tmp_path: Path) -> None:
    root = _repo(tmp_path, files=2, with_tests=1)

    assert _script().committed_block_problem(root) is None


def test_a_commit_that_undercounts_its_tests_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, files=5, with_tests=4)

    problem = _script().committed_block_problem(root)

    assert problem is not None, "the guard passed a commit whose block is stale"
    assert "5 test files" in problem
    assert "carries 2 (1)" in problem


def test_no_head_means_no_verdict(tmp_path: Path) -> None:
    root = tmp_path / "empty"
    root.mkdir()
    _git(root, "init", "-q")

    assert _script().committed_block_problem(root) is None


def test_the_repository_head_is_self_consistent() -> None:
    assert _script().committed_block_problem() is None
