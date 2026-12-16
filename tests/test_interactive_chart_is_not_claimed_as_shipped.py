"""الرسم التفاعلي على شاشة، والادعاء عنه لازم يطابق اللي في الشجرة.

قرار ١٥ ديسمبر ٢٠٢٦ (main agent): plotly **مش** في بناء ويندوز — مفيش سبب ندفع
٣٨٫٦ ميجا في حجم النسخة. والشاشة اللي المستخدم بيشوفها (١٦ ديسمبر ٢٠٢٦) اتعملت
بـQt خالص (`InteractiveLineChart` + LTTB) فمابتحتاجش الباكدج أصلًا.
الحارس ده بيقفل تلات أبواب: الرقم في قايمة البناء، والاستيراد من غير الباكدج،
والصف اللي في السجل اللي بيقول إن الشاشة موجودة وإيه اللي بتحتاجه.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from omni.viz import entry
from omni.viz.interactive import line_figure

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
WIN_BUILD = ROOT / "packaging" / "requirements-win-build.txt"
REGISTER = ROOT / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md"


def _names(lines: list[str]) -> set[str]:
    out: set[str] = set()
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        out.add(re.split(r"[<>=!~\[; ]", stripped, maxsplit=1)[0].lower())
    return out


def test_the_windows_build_does_not_install_plotly() -> None:
    assert "plotly" not in _names(WIN_BUILD.read_text(encoding="utf-8").splitlines())


def test_plotly_is_not_a_runtime_dependency_but_is_still_an_extra() -> None:
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    runtime = _names(data["project"]["dependencies"])
    assert "plotly" not in runtime, "plotly رجع تبعية تشغيل: البناء هيدفع تمنها"

    extras = data["project"].get("optional-dependencies", {})
    assert "plotly" in _names(extras.get("viz-interactive", [])), (
        "الـextra اللي بيجيب plotly اختفى، فمفيش طريقة تنصّبه"
    )


def test_the_module_imports_without_plotly_and_the_call_names_the_extra() -> None:
    """الموديول بيتستورد من غير الباكدج، والنداء بيقول اسم الـextra مش traceback غامض."""
    probe = (
        f"import sys; sys.path.insert(0, {str(ROOT / 'src')!r});"
        "import omni.viz.interactive;"
        "assert 'plotly' not in sys.modules, 'plotly اتستوردت مع الموديول';"
        "print('clean')"
    )
    done = subprocess.run(  # noqa: S603 - مقطع ثابت، مفيش مدخل من بره
        [sys.executable, "-c", probe], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert "clean" in done.stdout

    saved = sys.modules.get("plotly", "absent")
    sys.modules["plotly"] = None  # type: ignore[assignment]
    try:
        with pytest.raises(ImportError, match="viz-interactive"):
            line_figure([0.0, 1.0], [0.0, 1.0])
    finally:
        if saved == "absent":
            del sys.modules["plotly"]
        else:
            sys.modules["plotly"] = saved


def test_the_entry_still_offers_the_capability_by_name() -> None:
    names = {capability.name for capability in entry.capabilities()}
    assert "viz.interactive.line_figure" in names


def test_the_register_says_the_screen_exists_and_needs_no_extra() -> None:
    text = REGISTER.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| UI-01 |")]
    assert len(rows) == 1, "صف UI-01 مش موجود أو متكرر"
    row = rows[0]
    # الشاشة اتعملت (P1-45/P1-48): الرسم التفاعلي على شاشة المصمّم، Qt خالص،
    # وplotly باقية extra اختياري مش في بناء ويندوز.
    assert "| خلص |" in row
    assert "InteractiveLineChart" in row
    assert "extra اختياري" in row
