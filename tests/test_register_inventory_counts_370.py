"""السجل فيه 370 بند، وعدّاده ما بيعدّش صفوف الجداول اللي جوانه.

لما اتضاف «جدول أدلة التشغيل»، أول خانة في صفوفه كانت بتبدأ برقم بند، فعدّاد
`scripts/register_inventory.py` قرا 5 صفوف زيادة من الجدول نفسه وطلع 375.
الحارس ده بيمنع الرجوع: العدّ من الملف لازم يفضل 370.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

REGISTER = (
    Path(__file__).resolve().parents[1] / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md"
)
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "register_inventory.py"

#: عدد البنود في السجل نفسه (P1–P20 = 303، وP21 = 67).
ITEMS = 370


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("register_inventory", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # الـdataclass محتاجة الوحدة تكون في `sys.modules` وقت التنفيذ.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_parser_reads_exactly_the_register_rows() -> None:
    found = _script().items()
    assert len(found) == ITEMS, f"the parser read {len(found)} rows, the register has {ITEMS}"
    ids = [item.item_id for item in found]
    assert len(set(ids)) == len(ids), "a register row is counted twice"


def test_the_status_table_in_the_header_adds_up_to_the_register() -> None:
    text = REGISTER.read_text(encoding="utf-8")
    states = "خلص|جزئي|ناقص|لم يُختبر|غير متحقق|مؤجّل|قاعدة|مرفوض بقرار المستخدم"
    rows = re.findall(rf"^\| ({states}) \|[^\n]*\| (\d+) \|$", text, re.M)
    assert rows, "the status table is gone or changed shape; update this test with it"
    total = sum(int(count) for _, count in rows)
    assert total == ITEMS, f"the header counts add up to {total}, not {ITEMS}"


def test_the_header_numbers_are_the_ones_the_script_computes() -> None:
    """الهيدر والفقرة القديمة كانوا رقمين مختلفين لنفس الملف — رقم واحد بس دلوقتي."""
    script = _script()
    nodes = script.collected_nodes()
    rows = []
    for item in script.items():
        status, missing = script.verdict(item, nodes)
        rows.append((item, status, missing))
    counted = script.numbers(rows)
    text = REGISTER.read_text(encoding="utf-8")
    for label in ("خلص", "جزئي", "ناقص", "لم يُختبر", "مؤجّل", "قاعدة", "مرفوض بقرار المستخدم"):
        match = re.search(rf"^\| {re.escape(label)} \|[^\n]*\| (\d+) \|$", text, re.M)
        assert match is not None, label
        key = label if label != "مرفوض بقرار المستخدم" else "مرفوض"
        assert int(match.group(1)) == counted[key], (label, match.group(1), counted[key])


def test_the_file_count_comes_from_the_index_not_the_head() -> None:
    """الرقم في السجل بيتقاس من الـindex، فمش بيفضل قديم في كوميت بيضيف ملفات.

    `2a9a85e` ضاف ٣ ملفات والبلوك قال 1440 والرأس 1443: البلوك اتولّد قبل
    `git add` وهو بيعدّ من الـHEAD (عدسة الواجهة، جولة ٦). و`--others` صلّح
    المشكلة دي بس خلى الرقم يتأثر بحالة الـindex، فالحارس بقى بيقارن السجل
    المتكومّت بملفات نفس الكوميت (`tests/test_register_inventory_head_check.py`).
    """
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "register_inventory", root / "scripts" / "register_inventory.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    git = shutil.which("git")
    assert git is not None
    # الأساس هو الـindex وحده (14 ديسمبر 2026): `--others` كان بيخلّي الرقم
    # بيتغيّر بـ`git add` لوحده، فالتجديد قبل الإضافة بيسيب رقماً قديماً في
    # الكوميت (`2a9a85e`: 1440 والرأس 1443). الترتيب المعلن بقى: add، ثم
    # refresh_all.sh، ثم البوابة.
    staged = subprocess.run(  # noqa: S603 - git بمسار كامل، وأمر ثابت
        [git, "ls-files", "--cached"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    expected = len([line for line in staged.stdout.splitlines() if line.strip()])
    assert module.tree_files() == expected
    text = (root / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md").read_text(
        encoding="utf-8"
    )
    match = re.search(r"عدد الملفات اللي الكوميت هيمشي بيها .*?\*\*(\d+)\*\*", text, re.S)
    assert match is not None, "the register no longer carries the generated file count"
    assert int(match.group(1)) == expected, (match.group(1), expected)


def test_the_register_can_be_read_after_it_wrote_its_own_section(tmp_path, monkeypatch) -> None:
    """The generated section holds a three-cell table; reading it back must not crash.

    Hit for real on 14 December 2026: after `--write` produced the "evidence moved or
    missing" table, the next run died with IndexError, because those rows start with
    `| P… |` and have no evidence cell.
    """
    register = tmp_path / "register.md"
    register.write_text(
        "| البند | نص البرومبت | المطلوب | الحالة | الدليل |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| P1-01 | شيء | قصير | خلص | `docs/START-HERE.md` |\n"
        "\n"
        "<!-- inventory:begin -->\n"
        "\n"
        "| البند | الحالة | مسارات مش لاقية أثرها |\n"
        "| --- | --- | --- |\n"
        "| P1-01 | جزئي | `docs/missing.md` |\n"
        "\n"
        "<!-- inventory:end -->\n",
        encoding="utf-8",
    )
    module = _script()
    monkeypatch.setitem(module.items.__globals__, "REGISTER", register)

    parsed = module.items()

    assert [item.item_id for item in parsed] == ["P1-01"]
    assert parsed[0].status == "خلص"
