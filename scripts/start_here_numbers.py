"""كل رقم في `docs/START-HERE.md` بيتولد من هنا، مش مكتوب بإيد.

الملف ده هو أول حاجة أي حد بيقراها، وفيه أرقام بتتغيّر مع كل دفعة: عدد
اختبارات الفازنج، عدد الملفات المنسّقة، عدد ملفات الاختبارات، عدد أهداف
الفازنج وبذوره، والكوميتات اللي شهادات التشغيل بتشاور عليها. لما الأرقام دي
اتكتبت بإيد، الملف قال 656 اختبار فازنج والفعلي 1,081، و«739 ملف» والفعلي
996، وشهادتين على كوميتين مش موجودين في الهيستوري أصلًا.

الأمر:
    python scripts/start_here_numbers.py            # اطبع الأرقام JSON
    python scripts/start_here_numbers.py --write     # حدّث البلوك في الملف
    python scripts/start_here_numbers.py --check     # اختبار الحرس
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/START-HERE.md"
BEGIN = "<!-- start-here-numbers:start -->"
END = "<!-- start-here-numbers:end -->"


def _run(command: list[str]) -> str:
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return (result.stdout or "") + (result.stderr or "")


def _collected(path: str) -> int:
    """عدد الاختبارات اللي pytest بيجمعها في مسار."""
    output = _run([sys.executable, "-m", "pytest", path, "-q", "--collect-only"])
    match = re.search(r"(\d+) tests? collected", output)
    return int(match.group(1)) if match else 0


def _formatted_files() -> int:
    """عدد الملفات اللي `ruff format --check` شافها."""
    output = _run([sys.executable, "-m", "ruff", "format", "--check", "src", "tests", "scripts"])
    match = re.search(r"(\d+) files? already formatted", output)
    return int(match.group(1)) if match else 0


def _test_files() -> tuple[int, int]:
    """(ملفات tests كلها، اللي فيها `def test_`) — الاتنين من الشجرة نفسها."""
    files = sorted(
        path for path in (ROOT / "tests").rglob("*.py") if "__pycache__" not in path.parts
    )
    with_tests = [
        path
        for path in files
        if re.search(r"^def test_|^    def test_", path.read_text(encoding="utf-8"), re.M)
    ]
    return len(files), len(with_tests)


def _fuzz_shape() -> tuple[int, int]:
    """(أهداف الفازنج، بذوره) من تعريفهم في `tests/fuzz/hostile.py`."""
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        from fuzz import hostile
    finally:
        sys.path.pop(0)
    return len(hostile.TARGETS), len(hostile.SEEDS)


def _fuzz_result() -> tuple[int, int]:
    """(passed، skipped) من تشغيل الفازنج فعلًا.

    الرقم القديم كان عدد تستات مجمّعة، و«passed» مكانش بيتقاس. على مكنة من غير
    بيانات عربي تستين بيتخطّوا دلوقتي (مش بيفشلوا)، فالبلوك بيقول الاتنين.
    """
    output = _run([sys.executable, "-m", "pytest", "-q", "tests/fuzz", "-p", "no:randomly"])
    passed = re.search(r"(\d+) passed", output)
    skipped = re.search(r"(\d+) skipped", output)
    return (int(passed.group(1)) if passed else 0, int(skipped.group(1)) if skipped else 0)


def _version() -> str:
    """سطر الإصدار اللي `omni --version` بيطبعه."""
    output = _run([sys.executable, "-m", "omni.cli.main", "version"])
    # أول سطر فيه رقم إصدار فعلي؛ سطور التحذيرات بتتخطّى.
    for line in output.splitlines():
        if re.search(r"\b\d+\.\d+\.\d+", line) and "Warning" not in line:
            return line.strip()
    return ""


#: العلامة اللي بتخلّي كوميت مش موجود مقبول: شهادة على هيستوري اتلاشى، مش ادعاء
#: على الشجرة الحالية. السطر اللي فيه العلامة بيتخطّى، وأي ذكر تاني بيترفض.
OLD_HISTORY_MARK = "مش قابل للتحقق من الشجرة الحالية"

#: الملفين اللي فيهم استشهادات كوميتات.
CITED_FILES = (DOC, ROOT / "docs" / "OPEN-DEFECTS.md")


def _cited_commits(text: str) -> list[str]:
    """كل كوميت مذكور في نص، عشان يتأكد إنه في الهيستوري."""
    found = set(re.findall(r"`([0-9a-f]{7,40})`", text))
    # معرّفات تشغيل GitHub أرقام خالصة، مش كوميتات.
    return sorted(sha for sha in found if not sha.isdigit())


def _missing_commits(overrides: dict[Path, str] | None = None) -> list[str]:
    """كوميتات مذكورة ومش في الهيستوري، من غير علامة الهيستوري القديم.

    `overrides` بيخلي التست يبني نص بنفسه بدل ما يقرا الملفات.
    """
    missing: list[str] = []
    for path in CITED_FILES:
        text = (overrides or {}).get(path) or path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), start=1):
            if OLD_HISTORY_MARK in line:
                continue
            for sha in _cited_commits(line):
                result = subprocess.run(
                    ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                    cwd=ROOT,
                    capture_output=True,
                    check=False,
                )
                if result.returncode != 0:
                    missing.append(f"{path.name}:{number}:{sha}")
    return missing


def numbers() -> dict[str, Any]:
    """الأرقام الحقيقية دلوقتي، على الـhead اللي الشجرة واقفة عليه."""
    files, with_tests = _test_files()
    fuzz = _fuzz_result()
    targets, seeds = _fuzz_shape()
    head = _run(["git", "rev-parse", "--short", "HEAD"]).strip()
    return {
        "head": head,
        "fuzz_tests": _collected("tests/fuzz"),
        "fuzz_passed": fuzz[0],
        "fuzz_skipped": fuzz[1],
        "fuzz_targets": targets,
        "fuzz_seeds": seeds,
        "formatted_files": _formatted_files(),
        "test_files": files,
        "test_files_with_tests": with_tests,
        "version": _version(),
        "missing_commits": _missing_commits(),
    }


def block(values: dict[str, Any]) -> str:
    """البلوك اللي بيتكتب في الملف، والأرقام جواه من الحساب مش من الإيد."""
    lines = [
        BEGIN,
        "<!-- الأرقام دي متولدة بـ`python scripts/start_here_numbers.py --write`؛ متعدّلهاش بإيد. -->",
        "",
        "| الرقم | القيمة | الأمر |",
        "| --- | --- | --- |",
        f"| الرأس | `{values['head']}` | `git rev-parse --short HEAD` |",
        f"| مسموح بتأخر الرأس | {ALLOWED_LAG} كوميت | `git rev-list --count <الرأس>..HEAD` |",
        f"| الفازنج | {values['fuzz_tests']} تست · {values['fuzz_passed']} passed · {values['fuzz_skipped']} skipped على المكنة دي (بيانات ara) | `pytest tests/fuzz -q` |",
        f"| اختبارات الفازنج | {values['fuzz_tests']} | `pytest tests/fuzz -q --collect-only` |",
        f"| أهداف الفازنج | {values['fuzz_targets']} | `tests/fuzz/hostile.py` (`TARGETS`) |",
        f"| بذور الفازنج | {values['fuzz_seeds']} | `tests/fuzz/hostile.py` (`SEEDS`) |",
        f"| ملفات منسّقة | {values['formatted_files']} | `ruff format --check src tests scripts` |",
        f"| ملفات `tests/` | {values['test_files']} | `find tests -name '*.py'` |",
        f"| منها فيها اختبارات | {values['test_files_with_tests']} | نفس الملفات + `def test_` |",
        f"| الإصدار | `{values['version']}` | `omni --version` |",
        f"| كوميتات مذكورة مش موجودة من غير علامة | {len(values['missing_commits'])} | `git cat-file -e <sha>` |",
        "",
        END,
    ]
    return "\n".join(lines)


def block_head(text: str | None = None) -> str:
    """الرأس اللي البلوك بيقول إن الأرقام اتقاست عليه."""
    body = DOC.read_text(encoding="utf-8") if text is None else text
    match = re.search(r"\| الرأس \| `([0-9a-f]{7,40})` \|", body)
    return match.group(1) if match else ""


#: أقصى تأخر مسموح بين الرأس المكتوب والرأس الحالي. الصفر مش عملي: الكوميت اللي
#: بيكتب البلوك بيحرّك الرأس بنفسه. أي تأخر أكبر من كده معناه إن الأرقام قِدمت.
ALLOWED_LAG = 1


def _head_problem(head: str) -> str:
    """الرأس اللي في البلوك لازم يكون كوميت في الهيستوري وسلف للرأس الحالي."""
    if not head:
        return "the block has no head row"
    exists = subprocess.run(
        ["git", "cat-file", "-e", f"{head}^{{commit}}"], cwd=ROOT, capture_output=True, check=False
    )
    if exists.returncode != 0:
        return f"the head row cites {head}, which is not a commit in the history"
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", head, "HEAD"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if ancestor.returncode != 0:
        return f"the head row cites {head}, which is not an ancestor of HEAD"
    counted = subprocess.run(
        ["git", "rev-list", "--count", f"{head}..HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    lag = int((counted.stdout or "0").strip() or 0)
    if lag > ALLOWED_LAG:
        return (
            f"the head row cites {head}, which is {lag} commits behind HEAD; "
            f"the declared allowance is {ALLOWED_LAG}. Run --write."
        )
    return ""


def write(values: dict[str, Any]) -> None:
    """بدّل البلوك في الملف، أو حطه بعد أول عنوان لو مش موجود."""
    text = DOC.read_text(encoding="utf-8")
    fresh = block(values)
    if BEGIN in text and END in text:
        pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
        text = pattern.sub(fresh, text, count=1)
    else:
        lines = text.splitlines()
        title = next((index for index, line in enumerate(lines) if line.startswith("# ")), 0)
        lines[title + 1 : title + 1] = ["", fresh]
        text = "\n".join(lines) + "\n"
    DOC.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="أرقام START-HERE من الشجرة نفسها")
    parser.add_argument("--write", action="store_true", help="حدّث البلوك في الملف")
    parser.add_argument("--check", action="store_true", help="ارجع بخطأ لو الأرقام مش مطابقة")
    arguments = parser.parse_args()
    values = numbers()
    if arguments.write:
        write(values)
    if arguments.check:
        text = DOC.read_text(encoding="utf-8")
        problems = [
            f"the doc does not carry the generated block ({BEGIN})" if BEGIN not in text else "",
            _head_problem(block_head(text)),
            *(
                [
                    f"commit {sha} is cited but not in the history"
                    for sha in values["missing_commits"]
                ]
                if values["missing_commits"]
                else []
            ),
        ]
        problems = [problem for problem in problems if problem]
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    print(json.dumps(values, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
