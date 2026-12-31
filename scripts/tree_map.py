"""Keep the tree map in `docs/START-HERE.md` counting what the tree actually holds.

The map is what a person reads first: how many files are in `docs/`, how many in
`scripts/`, and one row per package under `src/omni/`. It said 101 docs and 20
scripts while the tree held 190 and 103, and two packages were missing from the
package table entirely (DF-181, 12 December 2026). A number a person cannot trust
is worse than no number, so this rewrites them from the tree and `--check` fails
when they drift.

    python scripts/tree_map.py --write   # rewrite the numbers
    python scripts/tree_map.py --check   # exit 1 if any number is stale
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "START-HERE.md"
PACKAGE_HEADING = "### `src/omni/` — كل باكدج فيه إيه"
ROOT_ROW = re.compile(r"^\| `([a-z_]+)/` \| (\d+) ملف")
PACKAGE_ROW = re.compile(r"^\| (`[a-z_]+/`(?: · `[a-z_]+/`)*) \| ([0-9]+(?: · [0-9]+)*) \|")
NAME = re.compile(r"`([a-z_]+)/`")

#: A package the map never had a row for: (name, what it does).
NEW_ROWS = [
    ("format", "صيغ العرض المشتركة: الرقم، ونظام أرقامه، والقيمة اللي المستخدم بيشوفها"),
    ("assistant", "المساعد المحلي الاختياري: الأمر بيتحوّل خطوات، والشخص بيوافق عليها"),
    ("engines", "المحرّكات اللي كانت مبنية وبلا طريق من الشاشة، متجمّعة في مكان واحد"),
    ("pdf", "طبقة الـPDF الحرّة: العمليات اللي البرنامج بيحتاجها من غير PyMuPDF (DF-100)"),
    ("personas", "مهام الشخصيات: لكل شخصية مهمة مكتوبة، ومعيار نجاح/فشل بيقيس ناتج حقيقي"),
]


def py_count(folder: Path) -> int:
    """Every `.py` under the folder, subpackages included, caches left out."""
    return len([p for p in folder.rglob("*.py") if "__pycache__" not in p.parts])


def packages() -> dict[str, int]:
    """Package name → `.py` count, for every folder under `src/omni` with an `__init__`."""
    base = ROOT / "src" / "omni"
    return {
        folder.name: py_count(folder)
        for folder in sorted(base.iterdir())
        if folder.is_dir() and (folder / "__init__.py").exists()
    }


def root_counts() -> dict[str, int]:
    """Folder name → file count, for the folders the root table counts."""
    found: dict[str, int] = {}
    for name in ("docs", "packaging", "scripts", "schemas", "benchmarks"):
        found[name] = len(
            [p for p in (ROOT / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        )
    return found


def rewrite(text: str) -> str:
    """The document with every number the tree decides replaced by the real one."""
    counts = root_counts()
    wanted = packages()
    lines = text.splitlines()
    out: list[str] = []
    seen: set[str] = set()
    in_packages = False
    for line in lines:
        if line.startswith(PACKAGE_HEADING):
            in_packages = True
            out.append(line)
            continue
        root = ROOT_ROW.match(line)
        if root and root.group(1) in counts:
            out.append(f"| `{root.group(1)}/` | {counts[root.group(1)]} ملف" + line[root.end() :])
            continue
        row = PACKAGE_ROW.match(line)
        if in_packages and row:
            names = NAME.findall(row.group(1))
            numbers = " · ".join(str(wanted.get(name, 0)) for name in names)
            seen.update(names)
            out.append(f"| {row.group(1)} | {numbers} |" + line[row.end() :])
            continue
        out.append(line)
    # A package the table never had a row for is the gap this script exists to
    # close, so its row goes right after the last row of the package table.
    if in_packages or any(name not in seen for name, _ in NEW_ROWS):
        rows = [index for index, line in enumerate(out) if PACKAGE_ROW.match(line)]
        if rows:
            missing = [
                f"| `{name}/` | {wanted[name]} | {description} |"
                for name, description in NEW_ROWS
                if name in wanted and name not in seen
            ]
            out[rows[-1] + 1 : rows[-1] + 1] = missing
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite the numbers")
    parser.add_argument("--check", action="store_true", help="exit 1 when a number is stale")
    arguments = parser.parse_args(argv)
    text = DOC.read_text(encoding="utf-8")
    fixed = rewrite(text)
    if arguments.write:
        DOC.write_text(fixed, encoding="utf-8")
        print("tree map: rewritten from the tree")
        return 0
    if fixed != text:
        diff = difflib.unified_diff(
            text.splitlines(), fixed.splitlines(), "START-HERE.md", "the tree", lineterm="", n=0
        )
        for line in list(diff)[:40]:
            print(line)
        print("tree map: FAILED - the numbers do not match the tree; run --write")
        return 1
    print(f"tree map: {len(packages())} packages and 5 folder counts match the tree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
