"""خريطة المشروع: كل رقم فيها بيتحسب من الشجرة، مفيش رقم مكتوب بالإيد.

الخريطة بتتولّد على الرأس الحالي، وبتنزل على درايف مع حزمة الاستعادة، فأي أداة
تانية تقدر تكمّل من نفس النقطة. الأرقام: عدد ملفات كل باك، مين موصول بالواجهة،
عدد الاختبارات، وعدد العيوب المفتوحة — كلها من الملفات نفسها.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "src" / "omni"
UI = SOURCE / "ui"
#: المحرّكات موصولة بتبويب «المحرّكات» جوه الواجهة، فالباك اللي بيتنده منها
#: موصول بالواجهة كمان — مش بس اللي مكتوب في `src/omni/ui` مباشرة.
ENGINES = SOURCE / "engines"
TESTS = REPO / "tests"
START_HERE = REPO / "docs" / "START-HERE.md"
DEFECTS = REPO / "docs" / "OPEN-DEFECTS.md"
OPEN = "الحالة: مفتوح"


def _git(*args: str) -> str:
    """ناتج أمر git على الشجرة."""
    return subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def packages() -> list[str]:
    """أسماء الباكّات تحت `src/omni`."""
    return sorted(
        path.name for path in SOURCE.iterdir() if path.is_dir() and path.name != "__pycache__"
    )


def files_in(package: str) -> int:
    """عدد ملفات `.py` في باك."""
    return sum(1 for _ in (SOURCE / package).rglob("*.py"))


def wired(package: str) -> bool:
    """الباك بيتستورد من الواجهة أو من محرّكات تبويب «المحرّكات».

    الاستيراد مش مجرد ذكر الاسم: كروت الحالة بتكتب `omni.bank` في نص الكارت
    وبتقول «مش موصول»، فالاسم لوحده مش دليل وصل.
    """
    pattern = re.compile(rf"^\s*(?:from|import)\s+omni\.{re.escape(package)}\b", re.MULTILINE)
    for root in (UI, ENGINES):
        for path in root.rglob("*.py"):
            if pattern.search(path.read_text(encoding="utf-8", errors="replace")):
                return True
    return False


def tests_for(package: str) -> int:
    """عدد ملفات الاختبار اللي اسمها فيه اسم الباك."""
    return sum(1 for path in TESTS.rglob(f"test_*{package}*.py"))


def open_defects() -> tuple[int, int]:
    """(عدد المداخل المفتوحة، عددها اللي بيشاور على تست)."""
    text = DEFECTS.read_text(encoding="utf-8")
    marks = [
        (m.group(1), m.start()) for m in re.finditer(r"^## (DF-[0-9A-Za-z]+)", text, re.MULTILINE)
    ]
    opened = with_test = 0
    for index, (_name, start) in enumerate(marks):
        end = marks[index + 1][1] if index + 1 < len(marks) else len(text)
        body = text[start:end]
        if OPEN in body:
            opened += 1
            if re.search(r"tests/[\w./-]+\.py", body):
                with_test += 1
    return opened, with_test


def start_here_numbers() -> dict[str, str]:
    """جدول الأرقام المولّد في `docs/START-HERE.md` كما هو."""
    text = START_HERE.read_text(encoding="utf-8")
    block = re.search(
        r"start-here-numbers:start -->(.*?)<!-- start-here-numbers:end", text, re.DOTALL
    )
    numbers: dict[str, str] = {}
    if block is None:
        return numbers
    for line in block.group(1).splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] and not set(cells[0]) <= set("- "):
            numbers[cells[0]] = cells[1]
    return numbers


def build() -> str:
    """نص الخريطة كامل."""
    head = _git("rev-parse", "--short", "HEAD")
    commits = _git("rev-list", "--count", "HEAD")
    branches = _git("branch", "--show-current") or "(detached)"
    numbers = start_here_numbers()
    opened, with_test = open_defects()
    names = packages()
    wired_names = [name for name in names if wired(name)]
    unwired = [name for name in names if name not in wired_names]
    total_files = sum(files_in(name) for name in names)
    test_files = sum(1 for _ in TESTS.rglob("test_*.py"))

    lines = [
        f"# خريطة المشروع — OmniAnalyzer @ {head}",
        "",
        "كل رقم في الملف ده محسوب من الشجرة بـ`python scripts/project_map.py`.",
        "متعدّلش رقم بإيد: شغّل السكربت تاني.",
        "",
        f"- الرأس: `{head}` · الفرع: `{branches}` · الكوميتات: {commits}",
        f"- ملفات الكود تحت `src/omni`: {total_files} في {len(names)} باك",
        f"- ملفات الاختبار: {test_files}",
        f"- العيوب المفتوحة: {opened} · منها بيشاور على تست: {with_test}",
        "",
        "## الأقسام",
        "",
        "| الباك | ملفات | موصول بالواجهة | ملفات اختبار |",
        "| --- | --- | --- | --- |",
    ]
    for name in names:
        mark = "أيوه" if name in wired_names else "لأ"
        lines.append(f"| `omni.{name}` | {files_in(name)} | {mark} | {tests_for(name)} |")

    lines += [
        "",
        f"## مش موصول بالواجهة ({len(unwired)} باك)",
        "",
        "الباكّات دي موجودة في الكود ومش بيتنده من `src/omni/ui` — أي حاجة فيها بتشتغل",
        "من سطر الأوامر أو من الاختبارات بس. اللي ظاهر منها في تبويب «المحرّكات» كارت",
        "حالة بيقول الحقيقة، واللي ليه محرك تحليلي بيشتغل على الجدول المفتوح.",
        "",
    ]
    lines += [f"- `omni.{name}`" for name in unwired] or ["- مفيش"]

    lines += ["", "## الأرقام المولّدة في `docs/START-HERE.md`", ""]
    if numbers:
        lines += ["| الرقم | القيمة |", "| --- | --- |"]
        lines += [f"| {key} | {value} |" for key, value in numbers.items()]
    else:
        lines.append("الجدول مش موجود في `docs/START-HERE.md`.")

    lines += [
        "",
        "## إزاي تبني وتختبر من الصفر",
        "",
        "```",
        'python -m pip install -e ".[dev]"',
        "python -m pytest -q                     # السويت كلها",
        "python -m ruff check src tests scripts  # اللينت",
        "python -m mypy                          # الأنواع (بخط أساس)",
        "bash scripts/gate.sh                    # كل حاجة بكود خروج واحد",
        "```",
        "",
        "بناء المثبت على ويندوز:",
        "",
        "```",
        "python -m pip install -r packaging\\requirements-win-build.txt",
        "pyinstaller packaging\\omnianalyzer.spec --noconfirm",
        '"C:\\Program Files (x86)\\NSIS\\makensis.exe" /INPUTCHARSET UTF8 packaging\\installer.nsi',
        "```",
        "",
        "رقم النسخة مصدره `pyproject.toml` وحده — الوركفلو بيقراه من هناك.",
        "",
        "## مين مالك إيه",
        "",
        "- الريبو: `muhamed19970103-wq/omnianalyzer-platform` (شجرة العمل: فرع `next`).",
        "- الريبو العام للبناء: `muhamed19970103-wq/omni-win-build` — بيتبني منه المثبت.",
        "- `main` في ريبو المشروع متجمّد بقرار محمد لحد ما 0.1.11 تخلص.",
        "",
        "## الحالة بالأرقام",
        "",
        f"- عيوب مفتوحة: {opened} (اللي بيشاور على تست: {with_test}).",
        "- الخطوة `open defects cite real tests` في البوابة بتمنع زيادة العدد ده.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """اطبع الخريطة، أو اكتبها في ملف."""
    args = argv if argv is not None else sys.argv[1:]
    text = build()
    if args and args[0] == "--out" and len(args) > 1:
        Path(args[1]).write_text(text, encoding="utf-8")
        print(f"wrote {args[1]} ({len(text)} bytes)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
