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
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/START-HERE.md"
BEGIN = "<!-- start-here-numbers:start -->"
RECORD = ROOT / "BUILD-RECORD.md"
END = "<!-- start-here-numbers:end -->"


def _run(command: list[str]) -> str:
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        # UTF-8 صريح: على ويندوز `text=True` بيقرا بكوپة الجهاز (cp1252)، ومخرج
        # `ruff` فيه مسارات عربية — القراءة الغلط هي أول حاجة تتلف قبل أي عدّ.
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return (result.stdout or "") + (result.stderr or "")


def _run_status(command: list[str]) -> tuple[str, int]:
    """زي `_run`، ومعاه كود الخروج — عشان أداة فشلت تتفشل، مش ترجع صفر."""
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return (result.stdout or "") + (result.stderr or ""), result.returncode


def _collected(path: str) -> int:
    """عدد الاختبارات اللي pytest بيجمعها في مسار."""
    output = _run([sys.executable, "-m", "pytest", path, "-q", "--collect-only"])
    match = re.search(r"(\d+) tests? collected", output)
    return int(match.group(1)) if match else 0


#: علامات ruff لكل ملف محتاج تنسيق. الاتنين موجودين عبر الإصدارات: واحدة في
#: المخرج العادي وواحدة في المختصر — والاعتماد على واحدة بس هو اللي ضيّع الرقم
#: على ويندوز (DF-309).
PER_FILE_MARKERS = ("Would reformat: ", "unformatted: ")

#: جملة الحصيلة، بأشكالها: «N files would be reformatted» و«N files already formatted».
SUMMARY_ALREADY = re.compile(r"(\d+) files? already formatted")
SUMMARY_WOULD = re.compile(r"(\d+) files? would be reformatted")


def _tracked_python_files() -> list[str]:
    """ملفات `.py` المتتبَّعة تحت `src` و`tests` و`scripts` — نفس اللي ruff بيشوفه."""
    listed, _code = _run_status(["git", "ls-files", "src", "tests", "scripts"])
    return [line for line in listed.splitlines() if line.endswith(".py")]


def _formatted_files() -> int:
    """عدد الملفات اللي ruff بيفرمتها وهي متنسّقة فعلًا.

    قبل كده كان بيقرا سطر حصيلة واحد (`N files already formatted`)، وعلى ويندوز
    السطر جه بشكل تاني فالدالة رجعت **صفر**: رن `52455515346` كتب
    `"formatted_files": 0` في `START-HERE.md` والرقم الحقيقي ~١٢٤٨ (DF-309).
    الرقم دلوقتي من عدّ الملفات المتتبَّعة ناقص اللي ruff قال عليها «محتاجة
    تنسيق»، من أي من العلامتين أو من جملة الحصيلة — وأي فشل بيرفع خطأ بدل ما
    يرجع صفر.
    """
    tracked = _tracked_python_files()
    output, code = _run_status(
        [sys.executable, "-m", "ruff", "format", "--check", "src", "tests", "scripts"]
    )
    if code not in (0, 1):
        raise SystemExit(f"ruff format --check exited {code}: {output.strip()[:500]}")
    would = sum(1 for line in output.splitlines() if line.startswith(PER_FILE_MARKERS))
    if would == 0:
        found = SUMMARY_WOULD.search(output)
        would = int(found.group(1)) if found else 0
    already = SUMMARY_ALREADY.search(output)
    if would == 0 and already is None and tracked:
        raise SystemExit(
            "ruff format --check printed no count and no per-file line; "
            f"refusing to publish a number. output was: {output.strip()[:500]}"
        )
    if would > len(tracked):
        raise SystemExit(
            f"ruff would reformat {would} files but only {len(tracked)} are tracked"
        )
    if already is not None and would == 0:
        return int(already.group(1))
    return len(tracked) - would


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

#: الملفات اللي فيهم استشهادات كوميتات — السجل نفسه منهم: هيدر المرجع كان
#: بيستشهد بكوميت مش في الهيستوري والحارس مش بيقراه (عدسة أمانة السجل، جولة ٥).
CITED_FILES = (
    DOC,
    ROOT / "docs" / "OPEN-DEFECTS.md",
    ROOT / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md",
)


def _cited_commits(text: str) -> list[str]:
    """كل كوميت مذكور في نص، عشان يتأكد إنه في الهيستوري."""
    found = set(re.findall(r"`([0-9a-f]{7,40})`", text))
    # معرّفات تشغيل GitHub أرقام خالصة، مش كوميتات.
    return sorted(sha for sha in found if not sha.isdigit())


def _missing_commits(overrides: dict[Path, str] | None = None) -> list[str]:
    """كوميتات مذكورة ومش في الهيستوري، من غير علامة الهيستوري القديم.

    `overrides` بيخلي التست يبني نص بنفسه بدل ما يقرا الملفات.

    الفحص بيتبعت لـ`git cat-file --batch-check` مرة واحدة: النداء لكل كوميت لوحده
    كان بيعمل مئات العمليات على السجل والملفين التانيين، والحارس بقى بياخد دقيقة.
    """
    cited: list[tuple[str, int, str]] = []
    for path in CITED_FILES:
        text = (overrides or {}).get(path) or path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), start=1):
            if OLD_HISTORY_MARK in line:
                continue
            cited.extend((path.name, number, sha) for sha in _cited_commits(line))
    if not cited:
        return []
    unique = sorted({sha for _name, _number, sha in cited})
    checked = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objectname) %(objecttype)"],
        cwd=ROOT,
        input="\n".join(unique) + "\n",
        capture_output=True,
        text=True,
        check=False,
    )
    # `--batch-check` بيرجع سطر لكل مُدخل بنفس الترتيب، وبيكتب اسم الكوميت كامل
    # (40 حرف) مش المختصر اللي بعتناه — فالمقارنة بالترتيب مش بالنص.
    present: set[str] = set()
    for sha, line in zip(unique, checked.stdout.splitlines(), strict=False):
        if line.endswith(" commit"):
            present.add(sha)
    return [f"{name}:{number}:{sha}" for name, number, sha in cited if sha not in present]


def _together(*measurements: Callable[[], Any]) -> list[Any]:
    """بينفّذ القياسات المستقلة في نفس الوقت.

    السبب: القياسات دي بتشغّل أوامر خارجية (`pytest`, `ruff`, `git`) وكل واحد
    فيهم بيقضي وقته مستني العملية التانية، فتشغيلهم واحد ورا التاني كان بيجمع
    وقتهم. الرقم نفسه ما بيتغيّرش: كل قياس لسه بيقرا مخرج أمره.
    """
    with ThreadPoolExecutor(max_workers=len(measurements)) as pool:
        return [future.result() for future in [pool.submit(m) for m in measurements]]


def numbers() -> dict[str, Any]:
    """الأرقام الحقيقية دلوقتي، على الـhead اللي الشجرة واقفة عليه."""
    files, with_tests = _test_files()
    fuzz, fuzz_tests, formatted, version, head = _together(
        _fuzz_result,
        lambda: _collected("tests/fuzz"),
        _formatted_files,
        _version,
        lambda: _run(["git", "rev-parse", "--short", "HEAD"]).strip(),
    )
    targets, seeds = _fuzz_shape()
    return {
        "head": record_head(),
        "fuzz_tests": fuzz_tests,
        "fuzz_passed": fuzz[0],
        "fuzz_skipped": fuzz[1],
        "fuzz_targets": targets,
        "fuzz_seeds": seeds,
        "formatted_files": formatted,
        "test_files": files,
        "test_files_with_tests": with_tests,
        "version": version,
        "missing_commits": _missing_commits(),
    }


def _ara_suffix(skipped: int) -> str:
    """لاحقة سطر الفازنج: بيانات Tesseract/ara موجودة ولا ناقصة.

    كانت ثابتة في الكود، فعلى مكنة من غير بيانات ara السطر كان بيقول
    «1071 تست · 1069 passed · 2 skipped (بيانات ara)» — جملة بتناقض نفسها.
    """
    return "Tesseract/ara" if skipped == 0 else "من غير Tesseract/ara"


def block(values: dict[str, Any]) -> str:
    """البلوك اللي بيتكتب في الملف، والأرقام جواه من الحساب مش من الإيد."""
    lines = [
        BEGIN,
        "<!-- الأرقام دي متولدة بـ`python scripts/start_here_numbers.py --write`؛ متعدّلهاش بإيد. -->",
        "",
        "| الرقم | القيمة | الأمر |",
        "| --- | --- | --- |",
        f"| الرأس | `{values['head']}` | من `BUILD-RECORD.md` بتاع الإصدار المنشور |",
        f"| الفازنج | {values['fuzz_tests']} تست · {values['fuzz_passed']} passed · {values['fuzz_skipped']} skipped على المكنة دي ({_ara_suffix(values['fuzz_skipped'])}) | `pytest tests/fuzz -q` |",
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


def _declared_tests(text: str) -> int:
    """عدد اختبارات الفازنج من صف «اختبارات الفازنج» في الملف نفسه."""
    match = re.search(r"\| اختبارات الفازنج \| (\d+) \|", text)
    return int(match.group(1)) if match else 0


def cheap_numbers() -> dict[str, Any]:
    """الأرقام اللي بتتحسب من غير تشغيل الفازنج الكامل.

    `numbers()` بيشغّل `pytest tests/fuzz` كله (دقيقة). الحارس محتاج يعيد حساب
    الصفوف اللي بتتغيّر مع الشجرة (الرأس، عدّادات الملفات، أهداف وبذور الفازنج،
    الإصدار) من غير الدقيقة دي. ومش بيشغّل pytest.
    """
    files, with_tests = _test_files()
    targets, seeds = _fuzz_shape()
    return {
        "head": record_head(),
        "fuzz_tests": _collected("tests/fuzz"),
        "fuzz_targets": targets,
        "fuzz_seeds": seeds,
        "formatted_files": _formatted_files(),
        "test_files": files,
        "test_files_with_tests": with_tests,
        "version": _version(),
        "missing_commits": _missing_commits(),
    }


MEASURED = (
    "fuzz_tests",
    "fuzz_passed",
    "fuzz_skipped",
    "fuzz_targets",
    "fuzz_seeds",
    "formatted_files",
    "test_files",
    "test_files_with_tests",
    "version",
)


def numbers_from(path: Path) -> dict[str, Any]:
    """الأرقام المقيسة من ملف جوب السويت + اللي بيتحسب هنا (السجل والهيستوري).

    جوب النشر بيشغّل على مكنة من غير الحزمة، فمش قادر يشغّل `pytest` ولا `ruff`
    ولا `omni --version`. اللي بيشغّلهم هو جوب السويت — على **نفس الشجرة** —
    وبيسلّمهم كملف. الرأس بيتقرا من `BUILD-RECORD.md` اللي لسه متكتب،
    والكوميتات المذكورة من الهيستوري المحلي، فالحارس بيعدّي على شجرة الـtag.
    """
    if not path.is_file():
        raise SystemExit(f"no measured numbers at {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    missing = [key for key in MEASURED if key not in data]
    if missing:
        raise SystemExit(f"{path} is missing {', '.join(missing)}")
    values: dict[str, Any] = {key: data[key] for key in MEASURED}
    values["head"] = record_head()
    values["missing_commits"] = _missing_commits()
    return values


def _declared_fuzz(text: str) -> tuple[int, int]:
    """(passed، skipped) اللي في سطر الفازنج في الملف."""
    match = re.search(r"\| الفازنج \| (\d+) تست · (\d+) passed · (\d+) skipped", text)
    return (int(match.group(2)), int(match.group(3))) if match else (0, 0)


def record_head() -> str:
    """النسخة والكوميت من `BUILD-RECORD.md` — الحقيقة اللي الملف بيتنشر عليها.

    الرقم القديم كان `git rev-parse --short HEAD` من المستودع الخاص، والملف
    بيتنشر من المرآة العامة — فكان بيشاور على كوميت مش موجود في المستودع اللي
    الملف جوّه (مراجعة ٢٩ ديسمبر ٢٠٢٦). اللي أي حد يقدر يتأكد منه هو الـtag
    والكوميت بتاع الإصدار، وهما مكتوبين في السجل.
    """
    if not RECORD.is_file():
        return ""
    version = sha = ""
    for line in RECORD.read_text(encoding="utf-8").splitlines():
        if line.startswith("version:"):
            version = line.split(":", 1)[1].strip()
        elif line.startswith("sha:"):
            sha = line.split(":", 1)[1].strip()[:7]
    return f"v{version} @ {sha}" if version and sha else ""


def block_head(text: str | None = None) -> str:
    """الرأس اللي البلوك بيقول إن الأرقام اتقاست عليه."""
    body = DOC.read_text(encoding="utf-8") if text is None else text
    match = re.search(r"\| الرأس \| `([^`]+)` \|", body)
    return match.group(1) if match else ""


#: أقصى تأخر مسموح بين الرأس المكتوب والرأس الحالي. الصفر مش عملي: الكوميت اللي
#: بيكتب البلوك بيحرّك الرأس بنفسه. أي تأخر أكبر من كده معناه إن الأرقام قِدمت.
ALLOWED_LAG = 1


def _head_problem(cited: str) -> str:
    """الرأس المذكور لازم يطابق `BUILD-RECORD.md`، وساعتها هو كوميت موجود فعلًا.

    مفيش أي `git` هنا: الملف بيتنشر من المرآة، والسجل هو مصدر الحقيقة اللي
    بيقوله. الرقم اللي مش في السجل بيبقى ادّعاء مش قياس.
    """
    if not cited:
        return "the block has no head row"
    expected = record_head()
    if not expected:
        return "there is no BUILD-RECORD.md to take the head from"
    if cited.strip() != expected:
        return f"the head row cites {cited}, but the release record says {expected}"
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


DOC_RELATIVE = "docs/START-HERE.md"
_TESTS_ROW = re.compile(r"\| ملفات `tests/` \| (\d+) \|")
_WITH_TESTS_ROW = re.compile(r"\| منها فيها اختبارات \| (\d+) \|")


def _git(arguments: list[str], root: Path = ROOT) -> str | None:
    """مخرجات أمر git، أو None لو فشل (مفيش HEAD، مفيش ملف)."""
    result = subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


def committed_numbers(root: Path = ROOT) -> tuple[int, int] | None:
    """(ملفات tests في HEAD، منها فيها `def test_`) — من الكوميت مش من الشجرة."""
    listed = _git(["ls-tree", "-r", "--name-only", "HEAD", "--", "tests"], root)
    if listed is None:
        return None
    files = [line for line in listed.splitlines() if line.endswith(".py") and line.strip()]
    grepped = _git(
        ["grep", "-l", "-E", "-e", "^def test_", "-e", "^    def test_", "HEAD", "--", "tests"],
        root,
    )
    if grepped is None:
        return (len(files), 0)
    named = {line.split(":", 1)[1] for line in grepped.splitlines() if ":" in line}
    return (len(files), len(named))


def committed_block_problem(root: Path = ROOT) -> str | None:
    """البلوك المتكومّت في HEAD بيطابق ملفات نفس الكوميت، ولا لأ.

    نفس الثقب اللي كان في عدّاد السجل: `verify()` بيقارن الملف بالشجرة، فالكوميت
    اللي بيسلّم بلوكاً قديماً بيعدّي، واللي بعده هو اللي بيحمرّ. المقارنة هنا
    بين الـHEAD وبين نفسه، فمابتتأثرش بحالة الشجرة ولا بالـindex.
    """
    shown = _git(["show", f"HEAD:{DOC_RELATIVE}"], root)
    counted = committed_numbers(root)
    if shown is None or counted is None:
        return None
    files, with_tests = counted
    row_files = _TESTS_ROW.search(shown)
    row_with = _WITH_TESTS_ROW.search(shown)
    if row_files is None or row_with is None:
        return None
    said_files, said_with = int(row_files.group(1)), int(row_with.group(1))
    if (said_files, said_with) != (files, with_tests):
        return (
            f"the committed START-HERE says {said_files} test files "
            f"({said_with} with tests) but HEAD carries {files} ({with_tests}): "
            "the block was written before its files were added. "
            "Run `git add -A`, then `scripts/refresh_all.sh`, then the gate."
        )
    return None


def verify(deep: bool = False, measured: Path | None = None) -> list[str]:
    """حارس الأرقام: البلوك لازم يطابق الشجرة، مش بس يكون موجود.

    قبل كده `--check` كان بيتأكد إن البلوك موجود والرأس سليم، ومش بيقارن ولا
    رقم. القياس: تغيير صف الفازنج لـ`9999` كان بيرجع 0 (عدسة الواجهة، X3).
    """
    text = DOC.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return [f"the doc does not carry the generated block ({BEGIN})"]
    problems: list[str] = []
    if measured is not None:
        values = numbers_from(measured)
    else:
        values = cheap_numbers()
        values["fuzz_passed"], values["fuzz_skipped"] = _declared_fuzz(text)
    if measured is None and not deep:
        # عدّ pytest للفازنج بياخد دقيقة؛ الحارس السريع بياخد رقم الصف التاني
        # (`اختبارات الفازنج`) وبيقارن الاتنين. أي تعديل بإيد في واحد منهم
        # بيخليهم يتناقضوا، و`--write` (جوه البوابة) بيعيد الحساب الحقيقي.
        values["fuzz_tests"] = _declared_tests(text)
    if values["fuzz_passed"] + values["fuzz_skipped"] != values["fuzz_tests"]:
        problems.append(
            f"the fuzz row says {values['fuzz_passed']} passed and "
            f"{values['fuzz_skipped']} skipped but {values['fuzz_tests']} tests exist"
        )
    # صف الرأس بيتأخر كوميت واحد بالتصميم (الكوميت اللي بيكتب البلوك بيحرّك
    # الرأس)، فمقارنة الصفوف بتستخدم الرأس المعلن، و`_head_problem` هي اللي
    # بتحكم على تأخره.
    values["head"] = block_head(text)
    current = re.search(re.escape(BEGIN) + r".*?" + re.escape(END), text, re.S)
    expected = block(values)
    if current is None or current.group(0) != expected:
        problems.append("the generated block does not match the tree: run --write")
    problems.append(_head_problem(block_head(text)))
    problems.extend(
        f"commit {sha} is cited but not in the history" for sha in values["missing_commits"]
    )
    stale_commit = committed_block_problem()
    if stale_commit:
        problems.append(stale_commit)
    return [problem for problem in problems if problem]


def main() -> int:
    parser = argparse.ArgumentParser(description="أرقام START-HERE من الشجرة نفسها")
    parser.add_argument("--write", action="store_true", help="حدّث البلوك في الملف")
    parser.add_argument("--check", action="store_true", help="ارجع بخطأ لو الأرقام مش مطابقة")
    parser.add_argument(
        "--from",
        dest="measured",
        type=Path,
        default=None,
        metavar="JSON",
        help="الأرقام المقيسة من جوب السويت (المكنة اللي بتشغّل pytest وruff)",
    )
    parser.add_argument(
        "--check-deep",
        action="store_true",
        help="نفس الفحص، وكمان عدّ pytest الحقيقي لاختبارات الفازنج (دقيقة)",
    )
    arguments = parser.parse_args()
    # `numbers()` بيشغّل الفازنج كله (دقيقة)، والفحص مش محتاجه — كان بيتحسب
    # قبل الفحص فالحارس بياخد دقيقة وهو مش بيستخدمه.
    if arguments.check or arguments.check_deep:
        problems = verify(deep=arguments.check_deep, measured=arguments.measured)
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    values = numbers_from(arguments.measured) if arguments.measured else numbers()
    if arguments.write:
        write(values)
    print(json.dumps(values, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
