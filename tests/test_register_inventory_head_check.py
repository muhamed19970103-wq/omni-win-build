"""حارس عدّ الملفات: يقارن السجل **المتكومّت** بملفات نفس الكوميت.

العيب اللي الحارس ده بيمنعه: `2a9a85e` كتب بلوك الجرد قبل ما يضيف ٣ ملفات،
فالكوميت سلّم 1440 ورأسه 1443. و`--check` كان بيقارن ملف الشجرة بالشجرة،
فالكوميت الغلط بيعدّي واللي بعده هو اللي بيحمرّ. الضوابط السالبة تحت بتتأكد
إن الحارس بيفشل فعلاً على كوميت غلط، مش بيوافق على طول.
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

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "register_inventory.py"
REGISTER_RELATIVE = "docs/register/OMNI-PROMPTS-REGISTER-370-items.md"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("register_inventory_head", SCRIPT)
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


def _repo(tmp_path: Path, *, written: int) -> Path:
    """مستودع صغير فيه سجل بيقول ``written`` ملف، وبعده ملفين حقيقيين."""
    root = tmp_path / "repo"
    (root / "docs" / "register").mkdir(parents=True)
    _git(root, "init", "-q")
    register = root / REGISTER_RELATIVE
    register.write_text(
        "# السجل\n\n"
        f"عدد الملفات اللي الكوميت هيمشي بيها "
        f"(`git ls-files --cached` — الـindex، يعني اللي هيتكومّت فعلاً): **{written}**.\n",
        encoding="utf-8",
    )
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    return root


def test_a_commit_whose_number_matches_its_files_passes(tmp_path: Path) -> None:
    # الملفات: السجل + a.py = 2
    root = _repo(tmp_path, written=2)

    assert _script().committed_number_problem(root) is None


def test_a_commit_that_undercounts_its_own_files_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, written=1440)

    problem = _script().committed_number_problem(root)

    assert problem is not None, "the guard passed a commit whose number is wrong"
    assert "1440" in problem
    assert "carries 2" in problem


def test_no_head_means_no_verdict(tmp_path: Path) -> None:
    root = tmp_path / "empty"
    root.mkdir()
    _git(root, "init", "-q")

    assert _script().committed_number_problem(root) is None


def test_untracked_files_are_not_counted(tmp_path: Path) -> None:
    """الأساس هو الـindex: ملف مش متضاف مش من حقّه يزوّد الرقم."""
    module = _script()
    root = _repo(tmp_path, written=2)
    before = module.tree_files()  # الشجرة الحقيقية للمستودع اللي فيه التست
    (root / "scratch.py").write_text("y = 2\n", encoding="utf-8")

    assert module.tree_files() == before, "an untracked file changed the count"
    assert module.head_files(root) == 2


def test_the_repository_head_is_self_consistent() -> None:
    """الـHEAD الحالي بيسلّم رقماً مطابق لملفاته — وإلا الجولة دي هتحمرّ."""
    module = _script()

    assert module.committed_number_problem() is None
