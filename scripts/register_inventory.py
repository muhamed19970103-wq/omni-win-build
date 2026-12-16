"""جرد بنود سجل الـ370 على الشجرة الحالية، بأرقام بتتولد من الملف نفسه.

المرجعية هي `docs/register/OMNI-PROMPTS-REGISTER-370-items.md`، وده اللي محمد
بيقاس عليه. السكربت بيقرا الصفوف الـ370، وبيشوف على الـhead الحالي: كل مسار
مذكور في خانة الدليل لسه موجود؟ وكل ملف تست مذكور لسه بيتجمع في pytest؟ وبيكتب
النتيجة في قسم مولّد جوّه الملف، فأي رقم في الوثيقة بيتحسب مش بيتكتب بإيد.

الاستخدام: `python scripts/register_inventory.py` (بيطبع الأرقام)، و
`--write` بيحدّث القسم في الملف.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md"
BEGIN = "<!-- inventory:begin -->"
END = "<!-- inventory:end -->"

_ROW = re.compile(r"^\| *(P\d+-\d+) *\|")
_PATH = re.compile(r"`([^`]+)`")
#: الامتدادات اللي بتخلّي التوكِن مسار. غيره رقم أو اسم عمود.
_EXTENSIONS = (".py", ".md", ".json", ".yml", ".yaml", ".ps1", ".spec", ".txt", ".toml", ".cfg")
_PREFIXES = ("src/", "tests/", "docs/", "config/", "packaging/", ".github/", "scripts/")

#: الحالات اللي البند فيها مش خالص.
OPEN_STATUSES = ("جزئي", "ناقص", "لم يُختبر")

#: حالة خامسة: قرار هندسي أجّل البند. **مش رفض من المستخدم** — البند مفتوح
#: لو طلب المستخدم اللي بيفتحه، وكل صف «مؤجّل» لازم يقول مين أجّله وإيه اللي يفتحه.
DEFERRED_STATUS = "مؤجّل"


@dataclass(frozen=True)
class Item:
    """صف واحد من السجل: رقمه، ونص المطلوب، وحالته المسجّلة، ومسارات دليله."""

    item_id: str
    requirement: str
    status: str
    evidence: str
    paths: tuple[str, ...]


def items() -> list[Item]:
    """الصفوف الـ370، كل واحد بمسارات دليله."""
    out: list[Item] = []
    inside_section = False
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        # القسم المولّد آخر الملف بيتخطّى: جواه جدول تلات خانات للبنود اللي دليلها
        # ناقص، وقارئه كصف بند كان بيقع بـIndexError في أول تشغيل بعد الكتابة.
        if line.strip() == BEGIN:
            inside_section = True
            continue
        if line.strip() == END:
            inside_section = False
            continue
        if inside_section or not _ROW.match(line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        item_id, requirement, status, evidence = cells[0], cells[2], cells[3], cells[4]
        found = []
        for raw in _PATH.findall(evidence):
            token = raw.split(" ")[0].strip().rstrip(",.")
            # «framework.py:16» و«docs/adr/0001..0008» مش مسارات: بنشيل رقم السطر
            # وبنسيب المدى اللي مش ملف واحد برّه العدّ.
            token = re.sub(r":\d+(?:[-–,]\d+)*$", "", token)
            if "…" in token or ".." in token:
                continue
            if "…" in token or ".." in token or "phaseN" in token:
                continue
            if not (token.endswith(_EXTENSIONS) or token.startswith(_PREFIXES)):
                continue
            # «_en.py» جزء من اسم ملف، مش ملف: الأجزاء بتتخطى.
            if Path(token).name.startswith("_"):
                continue
            if not token.endswith(_EXTENSIONS) and not _exists(token):
                continue
            found.append(token)
        out.append(Item(item_id, requirement, status, evidence, tuple(dict.fromkeys(found))))
    return out


def collected_nodes() -> set[str]:
    """كل عقدة pytest اللي بتتجمع على الشجرة الحالية."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    nodes: set[str] = set()
    for raw in result.stdout.splitlines():
        line = raw.strip()
        if "::" in line and not line.startswith("="):
            nodes.add(line)
    return nodes


def verdict(item: Item, nodes: set[str]) -> tuple[str, list[str]]:
    """(الحالة على الشجرة الحالية، المسارات اللي مش لاقية أثرها)."""
    if item.status == "قاعدة":
        return "قاعدة", []
    missing = [path for path in item.paths if not _exists(path)]
    tests = [
        path
        for path in item.paths
        if path.startswith("tests/") and Path(path.split("::")[0]).name.startswith("test_")
    ]
    for path in tests:
        if path in missing:
            continue
        node, _, name = path.partition("::")
        if name:
            if not any(candidate.startswith(f"{node}::{name}") for candidate in nodes):
                missing.append(path)
        elif not any(candidate.startswith(node) for candidate in nodes):
            missing.append(path)
    return item.status, missing


def _exists(path: str) -> bool:
    """المسار موجود، أو هو جزء من مسار كامل زي ``viz/marks_extra.py``."""
    node = path.split("::", maxsplit=1)[0]
    if (ROOT / node).exists():
        return True
    if not node.startswith(_PREFIXES):
        name = Path(node).name
        if name:
            return any(ROOT.glob(f"*/**/{name}"))
    return False


def numbers(rows: list[tuple[Item, str, list[str]]]) -> dict[str, int]:
    out = {"total": len(rows), "خلص": 0, "جزئي": 0, "ناقص": 0, "لم يُختبر": 0, "قاعدة": 0}
    out["مرفوض"] = 0
    out[DEFERRED_STATUS] = 0
    out["دليله مش لاقي أثره"] = 0
    for _item, status, missing in rows:
        if status.startswith("مرفوض"):
            out["مرفوض"] += 1
        elif status.startswith(DEFERRED_STATUS):
            out[DEFERRED_STATUS] += 1
        elif status in out:
            out[status] += 1
        if missing:
            out["دليله مش لاقي أثره"] += 1
    return out


def tree_files() -> int:
    """عدد الملفات في الـindex: اللي الكوميت هيمشي بيه بالظبط.

    الرقم كان بيتقاس بـ`--cached --others`، فالملفات غير المتعقّبة كانت بتتحسب
    قبل `git add`، فقيمة الرقم كانت بتعتمد على حالة الـindex وقت التوليد مش على
    المحتوى. وده اللي خلّى `2a9a85e` يسلّم 1440 ورأسه 1443: البلوك اتكتب قبل
    إضافة الملفات، والحارس كان بيقيس بنفس الأساس اللي غلط. الأساس بقى الـindex
    وحده، والترتيب المعلن: `git add -A` الأول، وبعده `scripts/refresh_all.sh`،
    وبعده البوابة — فأي ملف مش متضاف مش من حقّه يتحسب.
    """
    result = subprocess.run(
        ["git", "ls-files", "--cached"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return len([line for line in result.stdout.splitlines() if line.strip()])


#: مسار السجل من جذر المستودع — بيتقرا من الـHEAD كمان، مش من الشجرة بس.
REGISTER_RELATIVE = "docs/register/OMNI-PROMPTS-REGISTER-370-items.md"
_COUNT_LINE = re.compile(r"عدد الملفات اللي الكوميت هيمشي بيها[^\n]*\*\*(\d+)\*\*")


def _git_lines(arguments: list[str], root: Path) -> list[str] | None:
    """سطور أمر git، أو None لو الأمر فشل (مفيش HEAD، مفيش ملف)."""
    result = subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        return None
    return result.stdout.splitlines()


def committed_number(root: Path = ROOT) -> int | None:
    """الرقم المكتوب في السجل المتكومّت (HEAD)، مش في ملف الشجرة."""
    shown = _git_lines(["show", f"HEAD:{REGISTER_RELATIVE}"], root)
    if shown is None:
        return None
    match = _COUNT_LINE.search("\n".join(shown))
    return int(match.group(1)) if match else None


def head_files(root: Path = ROOT) -> int | None:
    """عدد الملفات اللي الـHEAD نفسه شايلها."""
    listed = _git_lines(["ls-tree", "-r", "--name-only", "HEAD"], root)
    if listed is None:
        return None
    return len([line for line in listed if line.strip()])


def committed_number_problem(root: Path = ROOT) -> str | None:
    """الكوميت الأخير بيسلّم رقماً مطابق لملفاته، ولا لأ.

    ده الحارس اللي كان ناقص: `--check` كان بيقارن ملف الشجرة بالشجرة، فالكوميت
    اللي بيسيب رقماً قديماً بيعدّي، واللي بعده هو اللي بيحمرّ. المقارنة هنا
    بين السجل المتكومّت وقائمة ملفات نفس الكوميت، فمابتتأثرش بحالة الـindex.
    """
    written = committed_number(root)
    carried = head_files(root)
    if written is None or carried is None:
        return None
    if written != carried:
        return (
            f"the committed register says {written} files but HEAD carries {carried}: "
            "the block was written before its files were added. "
            "Run `git add -A`, then `scripts/refresh_all.sh`, then the gate."
        )
    return None


def section(rows: list[tuple[Item, str, list[str]]], counted: dict[str, int]) -> str:
    lines = [
        BEGIN,
        "",
        "## جرد آلي على الشجرة الحالية",
        "",
        "> القسم ده بيتولّد بـ`scripts/register_inventory.py` — متعدّلوش بإيد.",
        "> لكل صف: حالته المسجّلة، وهل كل مسار في دليله لسه موجود على الـhead،",
        "> وهل كل ملف تست مذكور لسه بيتجمع في pytest.",
        "",
        "| الحالة | العدد |",
        "| --- | --- |",
    ]
    for key in ("total", "خلص", "جزئي", "ناقص", "لم يُختبر", DEFERRED_STATUS, "قاعدة", "مرفوض"):
        label = "الإجمالي" if key == "total" else key
        lines.append(f"| {label} | {counted[key]} |")
    lines.append(
        f"| **بنود دليلها مش لاقي أثره على الشجرة** | **{counted['دليله مش لاقي أثره']}** |"
    )
    # عدّ الملفات كان مكتوب بإيد في هيدر السجل (1081) والواقع 1440. بيتولّد هنا
    # من `git ls-files` على الـhead اللي الجرد بيتقاس عليه.
    lines += [
        "",
        f"عدد الملفات اللي الكوميت هيمشي بيها "
        f"(`git ls-files --cached` — الـindex، يعني اللي هيتكومّت فعلاً): **{tree_files()}**.",
    ]
    lines += ["", "### البنود اللي دليلها اتغيّر أو ناقص", ""]
    stale = [(item, status, missing) for item, status, missing in rows if missing]
    if not stale:
        lines.append("مفيش: كل مسار مذكور في الأدلة موجود، وكل ملف تست مذكور بيتجمع.")
    else:
        lines += ["| البند | الحالة | مسارات مش لاقية أثرها |", "| --- | --- | --- |"]
        for item, status, missing in stale:
            lines.append(
                f"| {item.item_id} | {status} | "
                + " · ".join(f"`{path}`" for path in missing)
                + " |"
            )
    lines += ["", END]
    return "\n".join(lines)


#: صفوف جدول الحالات في مقدمة السجل، بلابلها زي ما هي مكتوبة.
HEADER_LABELS = (
    "خلص",
    "جزئي",
    "ناقص",
    "لم يُختبر",
    DEFERRED_STATUS,
    "قاعدة",
    "مرفوض بقرار المستخدم",
)


def sync_header_counts(text: str, counted: dict[str, int]) -> str:
    """رجّع النص وعدادات جدول الحالات في مقدمته مساوية للأرقام المحسوبة.

    الجدول في المقدمة كان مكتوب بالإيد والعدّاد في آخر الملف بيتولّد، فاتنين
    بيرقموا نفس الحاجة وبيختلفوا لما حالة بند تتغيّر. الخانة اللي بتتغيّر هي
    خانة الرقم بس، ووصف كل حالة بيفضل زي ما هو.
    """
    head, marker, rest = text.partition(BEGIN)
    # ``split("\n")`` مش ``splitlines()``: التانية بتاكل السطر الفاضي اللي قبل
    # العلامة، فالنص بيرجع ناقص سطر كل مرة تتشغّل فيها.
    lines = head.split("\n")
    for index, line in enumerate(lines):
        for label in HEADER_LABELS:
            key = "مرفوض" if label == "مرفوض بقرار المستخدم" else label
            if key not in counted:
                continue
            match = re.fullmatch(rf"\| {re.escape(label)} \|(.+)\| \d+ \|", line)
            if match is not None:
                lines[index] = f"| {label} |{match.group(1)}| {counted[key]} |"
                break
    return "\n".join(lines) + marker + rest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="جرد بنود السجل على الشجرة الحالية")
    parser.add_argument("--write", action="store_true", help="اكتب القسم في ملف السجل")
    parser.add_argument(
        "--check",
        action="store_true",
        help="ارجع بخطأ لو القسم في السجل مش مطابق للشجرة (البوابة بتفحص، مش بتصلّح)",
    )
    args = parser.parse_args(argv)
    nodes = collected_nodes()
    rows = []
    for item in items():
        status, missing = verdict(item, nodes)
        rows.append((item, status, missing))
    counted = numbers(rows)
    body = section(rows, counted)
    if args.check:
        problem = committed_number_problem()
        if problem:
            print(problem, file=sys.stderr)
            return 1
        text = REGISTER.read_text(encoding="utf-8")
        if BEGIN not in text or END not in text:
            print("the register carries no generated section", file=sys.stderr)
            return 1
        head, _, rest = text.partition(BEGIN)
        _, _, tail = rest.partition(END)
        if sync_header_counts(head + BEGIN + rest, counted) != text:
            print(
                "the register's status table at the top is stale: run scripts/refresh_all.sh",
                file=sys.stderr,
            )
            return 1
        if head + body + tail != text:
            print(
                "the register's generated section is stale: run scripts/refresh_all.sh",
                file=sys.stderr,
            )
            return 1
        return 0
    if args.write:
        text = REGISTER.read_text(encoding="utf-8")
        if BEGIN in text and END in text:
            head, _, rest = text.partition(BEGIN)
            _, _, tail = rest.partition(END)
            text = head + body + tail
        else:
            text = text.rstrip() + "\n\n" + body + "\n"
        text = sync_header_counts(text, counted)
        REGISTER.write_text(text, encoding="utf-8")
    print(
        "total={total} خلص={خلص} جزئي={جزئي} ناقص={ناقص} لم يُختبر={لم يُختبر} "
        "مؤجّل={مؤجّل} قاعدة={قاعدة} مرفوض={مرفوض} "
        "دليله-مش-لاقي-أثره={دليله مش لاقي أثره}".format(**counted)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
