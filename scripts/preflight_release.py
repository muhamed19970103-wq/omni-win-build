"""بوّابة ما قبل الرن: الإصدار والأرقام متزامنة بين شجرة العمل وشجرة البناء.

السبب اللي خلى الشغل ده يتكتب: تلات رنات ويندوز ورا بعض سقطوا على نفس العيلة
من الأخطاء — رقم نسخة في مكان مش متزامن مع مكان تاني، وكوميت في شجرة العمل
ما اتصدّرش لريبو البناء أصلاً (الرن بيبني من ريبو البناء، فالشجرة الناقصة
بتطلع نسخة قديمة بوثائق جديدة).

الأمر بيتشغّل **قبل** أي dispatch، ولو سقط مفيش رن:

    python scripts/preflight_release.py --build-repo /path/to/build-checkout

الفحوصات الستة، وكل واحد بيطبع سطره:

1. الإصدار في **شجرة البناء** واحد في `pyproject.toml` و`src/omni/__init__.py`
   و`packaging/installer.nsi`.
2. `docs/START-HERE.md` و`docs/dev/guide.md` (في شجرة البناء) بيقولوا نفس الرقم.
3. `CHANGELOG.md` فيه قسم للرقم ده.
4. **شجرة البناء = شجرة العمل بالحرف**: `git diff` بين الشجرتين فاضي، فمفيش
   كوميت في شجرة العمل ناقص في ريبو البناء.
5. أرقام السجل متجددة: السكربتات بتاعة الأرقام بتتأكد بـ`--check` من غير ما
   تغيّر حاجة.
6. لو أي واحد فشل: بيتطبع إيه بالظبط، والخروج بكود 1 — والرن ما بيتشغّلش.
   والفحص الخامس بيشمل إشارات العيوب المفتوحة لتستاتها: اسم تست اتغيّر
   وسجل العيوب فضل بيشاور عليه = البوابة بتسقط قبل الرن، مش السويت بعده.

وفيه فحص سادس اختياري (`--package-dir`): بصمات وأرقام أي ملف نصي جوه حزمة
التسليم (اقرأني، MD5.txt، رابط المثبت) لازم تطابق `BUILD-RECORD` جوه نفس
الحزمة. السبب: حزمة 0.1.23 كان «اقرأني» بتاعها نسخة من 0.1.21 — كل أرقامها
بتوع إصدار تاني، والملف الوحيد اللي كان صح هو السجل، فبقى فيه تناقض جوه
نفس الفولدر.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Final, NamedTuple

ROOT = Path(__file__).resolve().parents[1]

#: الرقم اللي بيتطابق في الملفات التلاتة بتاعة الشجرة.
VERSION_SOURCES: tuple[tuple[str, str], ...] = (
    ("pyproject.toml", r'^version = "([^"]+)"'),
    ("src/omni/__init__.py", r'__version__ = "([^"]+)"'),
    ("packaging/installer.nsi", r'!define VERSION "([^"]+)"'),
)

#: الوثائق اللي لازم تقول نفس الرقم: سطر `omni X.Y.Z (engine ...)`.
DOC_SOURCES: tuple[str, ...] = ("docs/START-HERE.md", "docs/dev/guide.md")

#: ملفات موجودة في ريبو البناء بس، بيولّدها جوب النشر نفسه.
IGNORED_IN_BUILD: Final[frozenset[str]] = frozenset({"BUILD-RECORD.md"})

#: الأرقام المولّدة: كل واحد ليه أمر `--check` بيرفض لو الملف متأخر.
NUMBER_CHECKS: tuple[tuple[str, ...], ...] = (
    ("scripts/register_inventory.py", "--check"),
    ("scripts/start_here_numbers.py", "--check"),
    ("scripts/count_open_defects.py", "--check"),
    # كل مدخل عيب مفتوح بيشاور على تست موجود بالاسم ده. الحارس ده كان
    # بيسقط في السويت بعد ما تغيّر اسم تست، والبوابة عدّت من فوقه: البوابة
    # بتفحص اللي هي بتشغّله، فالتشغيل لازم يكون هنا.
    ("scripts/check_open_defects_cite_real_tests.py",),
)


#: فحوصات سياسة الشاشة: نص من الكتالوج، ورقم من وحدة الأرقام. التستين دول
#: كانوا في السويت بس، فعيب في الشاشة عدّى البوّابة وسقط بعد ٩٠ دقيقة رن
#: (رن 0.1.35). تشغيلهم هنا بيكلّف ثواني ويمنع الرن الأحمر.
POLICY_TESTS: tuple[str, ...] = (
    "tests/test_i18n.py",
    "tests/test_format_numbers.py",
    "tests/test_catalog_has_no_duplicate_keys.py",
)


class PreflightError(Exception):
    """فحص سقط: الرسالة هي اللي بتتطبع للمستخدم."""


def _read(repo: Path, relative: str) -> str:
    """نص ملف من الشجرة، أو رفض واضح لو مش موجود."""
    path = repo / relative
    if not path.is_file():
        raise PreflightError(f"الملف مش موجود في الشجرة: {relative}")
    return path.read_text(encoding="utf-8")


def version_of(repo: Path) -> str:
    """الإصدار من الملفات التلاتة، وبيرفض لو مش متساويين."""
    found: dict[str, str] = {}
    for relative, pattern in VERSION_SOURCES:
        match = re.search(pattern, _read(repo, relative), re.MULTILINE)
        if match is None:
            raise PreflightError(f"مفيش رقم إصدار في {relative}")
        found[relative] = match.group(1)
    numbers = set(found.values())
    if len(numbers) != 1:
        detail = " · ".join(f"{name} = {value}" for name, value in found.items())
        raise PreflightError(f"أرقام الإصدار مش متساوية: {detail}")
    return numbers.pop()


def check_docs(repo: Path, version: str) -> None:
    """الوثائق بتقول نفس رقم الإصدار."""
    for relative in DOC_SOURCES:
        claims = set(re.findall(r"omni (\d+\.\d+\.\d+) \(engine", _read(repo, relative)))
        wrong = sorted(claim for claim in claims if claim != version)
        if wrong:
            raise PreflightError(f"{relative} بيقول {wrong} والإصدار {version}")


def check_changelog(repo: Path, version: str) -> None:
    """CHANGELOG فيه قسم للرقم ده."""
    text = _read(repo, "CHANGELOG.md")
    if not re.search(rf"^## {re.escape(version)}\b", text, re.MULTILINE):
        raise PreflightError(f"CHANGELOG.md مفيهوش قسم «## {version}»")


def check_trees_match(work: Path, build: Path) -> None:
    """شجرة البناء = شجرة العمل: مفيش كوميت في العمل ناقص في البناء.

    المقارنة ببصمة كل ملف (`git ls-tree -r`)، مش بالكوميتات: الكوميت في ريبو
    البناء ليه SHA تاني (cherry-pick)، فاللي يهم إن **المحتوى** واحد.
    `BUILD-RECORD.md` مستثنى: الريبو بيولّده في جوب النشر، ومكانه هناك بس.
    """

    def git(repo: Path, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)
        return done.stdout

    def listing(repo: Path) -> dict[str, str]:
        head = git(repo, "rev-parse", "HEAD").strip()
        if not head:
            raise PreflightError(f"{repo} مش ريبو git فيه كوميت")
        entries: dict[str, str] = {}
        for line in git(repo, "ls-tree", "-r", "--full-tree", head).splitlines():
            meta, _, path = line.partition("\t")
            if path in IGNORED_IN_BUILD:
                continue
            entries[path] = meta
        return entries

    work_files = listing(work)
    build_files = listing(build)
    # بلوك الأرقام في START-HERE بيتقاس على المكنة اللي شغّالة (عدد الملفات،
    # وعدد الملفات المنسّقة، ورأس الكوميت) — فمقارنته بالبصمة بتفشل دايمًا
    # بين شجرتين. بيتشال من المقارنة، والفحص الخامس بيتأكد إنه متجدد في شجري.
    for files, repo in ((work_files, work), (build_files, build)):
        path = "docs/START-HERE.md"
        if path in files:
            files[path] = _numbers_free(repo)
    missing = sorted(set(work_files) - set(build_files))
    extra = sorted(set(build_files) - set(work_files))
    changed = sorted(
        path for path in set(work_files) & set(build_files) if work_files[path] != build_files[path]
    )
    if not missing and not extra and not changed:
        return
    lines = []
    if missing:
        lines.append("ناقص في شجرة البناء: " + " · ".join(missing[:10]))
    if extra:
        lines.append("زيادة في شجرة البناء: " + " · ".join(extra[:10]))
    if changed:
        lines.append("مختلف المحتوى: " + " · ".join(changed[:10]))
    raise PreflightError(
        "شجرة البناء مختلفة عن شجرة العمل — فيه كوميت في شجرتك ما اتصدّرش:\n" + "\n".join(lines)
    )


#: حدود بلوك الأرقام المولّد في `START-HERE.md`.
NUMBERS_START: Final = "<!-- start-here-numbers:start -->"
NUMBERS_END: Final = "<!-- start-here-numbers:end -->"


def _numbers_free(repo: Path) -> str:
    """بصمة START-HERE من غير بلوك الأرقام المولّد (المقاس على المكنة)."""
    text = (repo / "docs" / "START-HERE.md").read_text(encoding="utf-8")
    start = text.find(NUMBERS_START)
    end = text.find(NUMBERS_END)
    if start < 0 or end < 0:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    kept = text[:start] + text[end + len(NUMBERS_END) :]
    return hashlib.sha256(kept.encode("utf-8")).hexdigest()


def check_numbers(repo: Path) -> None:
    """أرقام السجل متجددة: أوامر `--check` بترفض لو الملفات متأخرة."""
    # البيئة بتتظبط هنا: الفحوصات بتشغّل pytest وruff على الريبو، ولو
    # PYTHONPATH جايّ من الشيل بيتقاس على شجرة تانية غير اللي بنفحصها.
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            [str(repo / "src"), str(repo), os.environ.get("PYTHONPATH", "")]
        ).strip(os.pathsep),
    }
    for command in NUMBER_CHECKS:
        done = subprocess.run(
            [sys.executable, *command],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        if done.returncode != 0:
            tail = (done.stdout + done.stderr).strip().splitlines()[-6:]
            raise PreflightError(f"{' '.join(command)} رفض:\n" + "\n".join(tail))


def check_policy(repo: Path) -> None:
    """الشاشة ما بتحملش نص عربي ولا صيغة رقم بإيدها — بالتستات نفسها."""
    if not all((repo / name).is_file() for name in POLICY_TESTS):
        # شجرة اختبار مصغّرة مش فيها tests/: البوّابة بتفحص اللي موجود.
        return
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            [str(repo / "src"), str(repo), os.environ.get("PYTHONPATH", "")]
        ).strip(os.pathsep),
    }
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:randomly", *POLICY_TESTS],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    if done.returncode != 0:
        tail = (done.stdout + done.stderr).strip().splitlines()[-8:]
        raise PreflightError("سياسة الشاشة رفضت:\n" + "\n".join(tail))


#: امتدادات الملفات النصية اللي بتشيل بصمات جوه حزمة التسليم.
PACKAGE_TEXT_SUFFIXES: Final[tuple[str, ...]] = (".txt", ".md")

#: طول المسافة اللي بعد اسم المثبت اللي بيتدور فيها على بصمته.
FINGERPRINT_WINDOW: Final = 400


class InstallerFacts(NamedTuple):
    """اللي `BUILD-RECORD` بيقوله عن المثبت المسلَّم."""

    version: str
    name: str
    size: int
    sha256: str
    md5: str


def read_build_record(package: Path) -> InstallerFacts:
    """أرقام المثبت من `BUILD-RECORD` جوه الحزمة."""
    records = sorted(package.glob("BUILD-RECORD*.md"))
    if not records:
        raise PreflightError(f"مفيش BUILD-RECORD في {package}")
    text = records[0].read_text(encoding="utf-8")
    version = re.search(r"^version: (\S+)$", text, re.MULTILINE)
    asset = re.search(
        r"the release asset:\s*\n\s*(\S+), ([\d,]+) bytes,\s*\n\s*sha256 ([0-9a-fA-F]{64})"
        r"\s*\n\s*md5 ([0-9a-fA-F]{32})",
        text,
    )
    if version is None or asset is None:
        raise PreflightError(f"BUILD-RECORD مش مفهوم: {records[0].name}")
    return InstallerFacts(
        version=version.group(1),
        name=asset.group(1),
        size=int(asset.group(2).replace(",", "")),
        sha256=asset.group(3).lower(),
        md5=asset.group(4).lower(),
    )


def _package_text_files(package: Path) -> list[Path]:
    """ملفات الحزمة النصية على المستوى الأول.

    فولدر «الكود الكامل بلغة واحدة لكل ملف» مستثنى: ده نص السورس نفسه، وفيه
    ذكر لكل إصدار قديم في CHANGELOG — مقارنته بالسجل بتطلع ضوضاء مش غلط.
    """
    found = [
        path
        for path in sorted(package.iterdir())
        if path.is_file()
        and path.suffix.lower() in PACKAGE_TEXT_SUFFIXES
        and not path.name.startswith("BUILD-RECORD")
    ]
    if not found:
        raise PreflightError(f"مفيش ملفات نصية في {package}")
    return found


def check_package_agrees_with_build_record(package: Path) -> None:
    """أي بصمة أو حجم في أي ملف نصي جوه الحزمة يطابق `BUILD-RECORD`.

    السبب: حزمة 0.1.23 كان «اقرأني» بتاعها نسخة من 0.1.21 — حجم المثبت
    وبصمتين وسويت كاملة كلهم بتوع إصدار تاني، ومحمد بيدوّر على الرقم في
    الملفات مش في السجل. الفحص ده بيمنع رفع حزمة فيها رقمين متضاربين.
    """
    facts = read_build_record(package)
    problems: list[str] = []
    named_installer = False
    for path in _package_text_files(package):
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(package).as_posix()
        for match in re.finditer(re.escape(facts.name), text):
            named_installer = True
            window = text[match.end() : match.end() + FINGERPRINT_WINDOW]
            for sha in re.findall(r"\b[0-9a-fA-F]{64}\b", window):
                if sha.lower() != facts.sha256:
                    problems.append(f"{relative}: sha256 للمثبت {sha[:12]}… ≠ {facts.sha256[:12]}…")
            for md5 in re.findall(r"\b[0-9a-fA-F]{32}\b", window):
                if md5.lower() != facts.md5:
                    problems.append(f"{relative}: md5 للمثبت {md5} ≠ {facts.md5}")
            for size in re.findall(r"([\d,]{9,})\s*(?:بايت|bytes)", window):
                if int(size.replace(",", "")) != facts.size:
                    problems.append(f"{relative}: حجم المثبت {size} ≠ {facts.size:,}")
        # الإصدار بيتقاس في سطر العنوان بس: باقي الملف بيذكر إصدارات قديمة عن قصد.
        title = "\n".join(text.splitlines()[:3])
        for claimed in re.findall(r"OmniAnalyzer (\d+\.\d+\.\d+)", title):
            if claimed != facts.version:
                problems.append(f"{relative}: بيقول نسخة {claimed} والسجل {facts.version}")
    if not named_installer:
        problems.append(f"مفيش ملف في الحزمة بيذكر اسم المثبت {facts.name}")
    if problems:
        raise PreflightError(
            "الحزمة بتقول أرقام غير BUILD-RECORD:\n" + "\n".join(sorted(set(problems))[:10])
        )
    _check_md5_list(package)


def _check_md5_list(package: Path) -> None:
    """`MD5.txt` جوه الحزمة: كل سطر بيتحسب من الملف نفسه."""
    listing = package / "MD5.txt"
    if not listing.is_file():
        return
    stale: list[str] = []
    for line in listing.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([0-9a-f]{32})  (.+)$", line.strip())
        if match is None:
            continue
        expected, name = match.group(1), match.group(2)
        target = package / name
        if not target.is_file():
            continue
        # md5 هنا للتحقق من ملف بصمات المستخدم، مش لحماية — مش سر ولا توقيع.
        actual = hashlib.md5(target.read_bytes()).hexdigest()  # noqa: S324
        if actual != expected:
            stale.append(f"MD5.txt: {name} = {expected} والملف {actual}")
    if stale:
        raise PreflightError("بصمات MD5.txt مش مطابقة للملفات:\n" + "\n".join(stale[:10]))


#: الحراس اللي بتفشل لما وركفلو يتغيّر والوثيقة أو الاستثناء مايتغيّرش معاه.
WORKFLOW_GUARDS = (
    "tests/test_ci_doc_matches_the_tree.py",
    "tests/test_workflows_are_manual_only.py",
)


def changed_workflows(work: Path) -> list[str]:
    """ملفات الوركفلو اللي اتغيّرت في الشجرة دي عن الكوميت اللي قبلها."""
    def git(*arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments], cwd=work, capture_output=True, text=True, check=False
        )
        return result.stdout if result.returncode == 0 else ""

    candidates: list[str] = []
    for arguments in (("diff", "--name-only", "HEAD~1", "HEAD"),
                      ("diff", "--name-only", "HEAD"),
                      ("ls-files", "--others", "--exclude-standard")):
        candidates.extend(git(*arguments).splitlines())
    return sorted({
        line.strip()
        for line in candidates
        if line.strip().startswith(".github/workflows/") and line.strip().endswith(".yml")
    })


def check_workflow_guards(work: Path) -> None:
    """لو الوركفلو اتغيّر، حرايسه لازم تعدّي — قبل الرن مش بعده.

    رن `52444144601` سقط بعد ٧٨ دقيقة سويت لأن `soak-windows.yml` أخد `schedule`
    و`CI.md` والاستثناء مااتغيّروش. الحارس كان موجود؛ محدش شغّله (٢٩ ديسمبر ٢٠٢٦).
    """
    touched = changed_workflows(work)
    if not touched:
        print("   مفيش تغيير تحت .github/workflows — الحراس مش محتاجين")
        return
    print(f"   الوركفلو اتغيّر: {', '.join(touched)}")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", *WORKFLOW_GUARDS, "-q", "-p", "no:randomly"],
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        tail = (result.stdout or "") + (result.stderr or "")
        raise PreflightError(
            "الوركفلو اتغيّر وحارسه سقط:\n" + tail.strip()[-1500:]
        )


def check_ui_gate_lists(work: Path) -> None:
    """كل ملف `tests/test_ui_*.py` له بوابة معلومة — قبل الرن مش بعده.

    رن `53142404536` (١ يناير ٢٠٢٧) سقط بعد ٣:٢٧ دقيقة قبل ما السويت تبدأ، لأن
    `tests/test_ui_rules_check_button_opens_the_table.py` كان في الشجرة ومش في
    قايمة جوب الواجهة ولا في `scripts/ui_gate_suite_only.txt`. الحارس موجود جوه
    الوركفلو؛ الفحص ده بيشغّله محليًا، فالرفض بيحصل قبل الـdispatch.
    """
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_ui_gate_lists.py",
            "--workflow",
            ".github/workflows/public-build.yml",
        ],
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        tail = ((result.stdout or "") + (result.stderr or "")).strip()[-1200:]
        raise PreflightError("ملف واجهة من غير بوابة:\n" + tail)


def run(work: Path, build: Path, package: Path | None = None) -> int:
    """نفّذ الفحوصات بالترتيب، واطبع سطر لكل واحد."""
    checks: tuple[tuple[str, Callable[[], object] | None], ...] = (
        ("١ الإصدار في شجرة البناء", lambda: version_of(build)),
        ("٢ الوثائق", None),
        ("٣ CHANGELOG", None),
        ("٤ شجرة البناء = شجرة العمل", lambda: check_trees_match(work, build)),
        ("٥ أرقام السجل", lambda: check_numbers(work)),
        ("٦ سياسة الشاشة (كتالوج وأرقام)", lambda: check_policy(work)),
        ("٧ حرايس الوركفلو", lambda: check_workflow_guards(work)),
        ("٨ كل ملف واجهة له بوابة", lambda: check_ui_gate_lists(work)),
    )
    if package is not None:
        checks = (
            *checks,
            (
                "٩ أرقام الحزمة تطابق BUILD-RECORD",
                lambda: check_package_agrees_with_build_record(package),
            ),
        )
    version = ""
    for label, action in checks:
        try:
            if label.startswith("١"):
                version = version_of(build)
                print(f"✅ {label}: {version}")
                continue
            if label.startswith("٢"):
                check_docs(build, version)
            elif label.startswith("٣"):
                check_changelog(build, version)
            elif action is not None:
                action()
            print(f"✅ {label}")
        except PreflightError as error:
            print(f"❌ {label}: {error}")
            print("مفيش رن: صلّح اللي فوق الأول.")
            return 1
    print(f"✅ البوّابة عدّت — {version} جاهز للرن.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """بوّابة الإصدار: `--build-repo` هو شجرة ريبو البناء."""
    parser = argparse.ArgumentParser(description="بوّابة ما قبل رن الإصدار")
    parser.add_argument(
        "--build-repo",
        required=True,
        help="مسار شجرة ريبو البناء (اللي الرن بيبني منها)",
    )
    parser.add_argument("--work-repo", default=str(ROOT), help="شجرة العمل (افتراضي: الريبو ده)")
    parser.add_argument(
        "--package-dir",
        default=None,
        help="فولدر حزمة التسليم: يضيف فحص إن بصماتها ونسختها تطابق BUILD-RECORD",
    )
    args = parser.parse_args(argv)
    package = Path(args.package_dir).resolve() if args.package_dir else None
    return run(Path(args.work_repo).resolve(), Path(args.build_repo).resolve(), package)


if __name__ == "__main__":
    raise SystemExit(main())
