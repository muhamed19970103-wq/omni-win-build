"""سجل البناء (BUILD-RECORD.md) من أرقام البناء نفسه، مش مكتوب بالإيد.

الفكرة: الرقم اللي بيتكتب في الوثيقة هو اللي الوركفلو شافه فعلًا — الرأس،
رقم التشغيل، اسم المثبت وحجمه وبصمته. مفيش قيمة افتراضية: أي رقم ناقص
بيوقف السكربت بدل ما يكتب رقم مخترع.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from datetime import UTC, date, datetime
from pathlib import Path

#: الحقول اللي لازم تيجي من البناء. فاضية = البناء مش عارف نفسه.
REQUIRED = ("version", "sha", "run", "asset", "bytes", "sha256")


def md5_of(path: Path) -> str:
    """بصمة MD5 للملف — بعض أدوات ويندوز بتعرضها، فبتتكتب مع SHA-256."""
    digest = hashlib.md5()  # noqa: S324 - للعرض بس، والتأمين بـSHA-256
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def changes_for(version: str, changelog: Path) -> str:
    """عنوان قسم النسخة من CHANGELOG، أو سطر بيقول إن مفيش قسم."""
    if not changelog.is_file():
        return f"no CHANGELOG.md next to this build; the version is {version}."
    text = changelog.read_text(encoding="utf-8")
    found = re.search(rf"^## {re.escape(version)}\b.*$", text, re.MULTILINE)
    if found is None:
        return f"CHANGELOG.md has no section for {version}."
    return found.group(0).lstrip("# ").strip()


def after_tag_lines(entries: list[str]) -> list[str]:
    """بلوك بالكوميتات اللي جت بعد الـtag — مش داخل الحزمة، ولازم تتفسّر في السجل."""
    if not entries:
        return []
    lines = ["after the tag (not in this package):"]
    for entry in entries:
        sha, _, reason = entry.partition(":")
        sha, reason = sha.strip(), reason.strip()
        if not sha or not reason:
            raise SystemExit(f"--after-tag needs <sha>:<reason>, got {entry!r}")
        lines.append(f"  {sha} — {reason}")
    lines.append("")
    return lines


def build_record(values: dict[str, str], *, when: date, changelog: Path) -> str:
    """نص السجل من قيم البناء."""
    missing = [name for name in REQUIRED if not str(values.get(name, "")).strip()]
    if missing:
        raise SystemExit(f"build record needs {', '.join(missing)} — مفيش رقم بيتكتب بالإيد")
    asset_bytes = int(values["bytes"])
    lines = [
        f"version: {values['version']}",
        f"sha: {values['sha']}",
        f"cut_at: {when.isoformat()}",
        f"built_by: {values.get('workflow', '.github/workflows/public-build.yml')},"
        f" run {values['run']} on {values['sha']}.",
        "",
        f"changes: {changes_for(values['version'], changelog)}",
        "",
        *after_tag_lines(values.get("after_tag") or []),
        "the release asset:",
        f"  {values['asset']}, {asset_bytes:,} bytes,",
        f"  sha256 {values['sha256']}",
    ]
    if values.get("md5"):
        lines.append(f"  md5 {values['md5']}")
    if values.get("suite"):
        lines += ["", "measured:", f"  suite: {values['suite']}"]
    if values.get("installer_check"):
        lines.append(f"  installer: {values['installer_check']}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """اكتب السجل من أرقام البناء، واطبعه على الشاشة كمان."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--asset", required=True, help="installer file name")
    parser.add_argument("--asset-path", required=True, help="installer path, for bytes and md5")
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--suite", default="")
    parser.add_argument("--after-tag", action="append", default=[],
                        metavar="SHA:REASON", help="commit after the tag, and why it is not in the package")
    parser.add_argument("--installer-check", default="")
    parser.add_argument("--workflow", default=".github/workflows/public-build.yml")
    parser.add_argument("--changelog", default="CHANGELOG.md")
    parser.add_argument("--out", default="BUILD-RECORD.md")
    args = parser.parse_args(argv)
    asset = Path(args.asset_path)
    if not asset.is_file():
        print(f"asset not found: {asset}", file=sys.stderr)
        return 2
    text = build_record(
        {
            "version": args.version,
            "sha": args.sha,
            "run": args.run,
            "asset": args.asset,
            "bytes": str(asset.stat().st_size),
            "sha256": args.sha256,
            "md5": md5_of(asset),
            "suite": args.suite,
            "after_tag": args.after_tag,
            "installer_check": args.installer_check,
            "workflow": args.workflow,
        },
        when=datetime.now(tz=UTC).date(),
        changelog=Path(args.changelog),
    )
    Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
