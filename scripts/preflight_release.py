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
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Final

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


def run(work: Path, build: Path) -> int:
    """نفّذ الفحوصات الستة بالترتيب، واطبع سطر لكل واحد."""
    checks = (
        ("١ الإصدار في شجرة البناء", lambda: version_of(build)),
        ("٢ الوثائق", None),
        ("٣ CHANGELOG", None),
        ("٤ شجرة البناء = شجرة العمل", lambda: check_trees_match(work, build)),
        ("٥ أرقام السجل", lambda: check_numbers(work)),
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
    args = parser.parse_args(argv)
    return run(Path(args.work_repo).resolve(), Path(args.build_repo).resolve())


if __name__ == "__main__":
    raise SystemExit(main())
