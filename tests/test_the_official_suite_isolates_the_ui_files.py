"""الحراس: السويت الرسمية لازم تفضل بتعزل ملفات الواجهة، ومفيش وركفلو بيتشال.

السبب مقاس: تشغيل السويت كلها في عملية واحدة على `windows-2022` بيموّت مفسّر
بايثون عند ~٨٥٪ بلا traceback ولا سطر ملخص (الرن `49994177845`: اللوج وقف عند
`85%` بـ`7538` بايت، والعملية خرجت بكود غير صفر بعد ٢٤ دقيقة). الوركفلو الرسمي
بيعزل ثمانية ملفات واجهة بـ`--ignore` وبيشغّل كل واحد في عملية لوحده، وده اللي
بيخلّي السويت تعدّي. القاعدة دي مكتوبة في الوركفلو، ومكتوبة مش محروسة — فأول ما
حد يبسّط الوركفلو، الرن بيرجع يموت بعد ٢٤ دقيقة من غير سبب ظاهر.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "public-build.yml"
TESTS = Path(__file__).resolve().parent

#: الملفات اللي لازم تتشغّل كل واحد في عملية لوحده.
ISOLATED = (
    "tests/test_ui_access.py",
    "tests/test_ui_review_screen.py",
    "tests/test_ui_b_theme.py",
    "tests/test_ui_theme_repaint.py",
    "tests/test_dashboards_states.py",
    "tests/test_ui_design.py",
    "tests/test_theme_switch_is_cheap_and_fonts_are_shipped.py",
    "tests/test_ui_windows_do_not_accumulate.py",
)


@pytest.fixture(scope="module")
def workflow() -> str:
    """نص الوركفلو الرسمي."""
    assert WORKFLOW.is_file(), f"the official workflow is gone: {WORKFLOW}"
    return WORKFLOW.read_text(encoding="utf-8")


def test_the_isolated_ui_files_still_exist() -> None:
    """الملفات الثمانية نفسها موجودة، فالحراسة على أسماء حقيقية."""
    missing = [name for name in ISOLATED if not (TESTS.parent / name).is_file()]
    assert missing == [], f"the workflow isolates files that are gone: {missing}"


def test_the_suite_still_ignores_every_isolated_file(workflow: str) -> None:
    """كل ملف من الثمانية لسه مستثنى من نداء السويت."""
    ignore_block = re.search(r"\$uiFiles = @\((.*?)\)", workflow, re.S)
    assert ignore_block is not None, "the workflow no longer declares a UI file list"
    declared = re.findall(r'"(tests/[^"]+\.py)"', ignore_block.group(1))
    assert tuple(declared) == ISOLATED, (
        "the workflow's isolated UI list changed; every file in it must be run in its own "
        f"process: {declared}"
    )
    assert re.search(r"--ignore=.*\$file", workflow), (
        "the workflow builds --ignore arguments from the list but no longer passes them"
    )


def test_each_isolated_file_is_run_in_its_own_process(workflow: str) -> None:
    """وفيه لوب بيشغّل كل ملف لوحده، مش نداء واحد على القايمة."""
    loops = re.findall(r"foreach \(\$file in \$uiFiles\) \{(.*?)\}", workflow, re.S)
    assert loops, (
        "the workflow no longer loops over the isolated UI files; a single process for all of "
        "them aborts the interpreter on windows-2022 after ~24 minutes"
    )
    # الوركفلو فيه لوبين: واحد بيبني `--ignore` وواحد بيشغّل كل ملف لوحده.
    # المطلوب التاني، مش أي واحد.
    running = [body for body in loops if "python -m pytest" in body and "$file" in body]
    assert running, f"no loop runs each file through pytest: {loops!r}"
