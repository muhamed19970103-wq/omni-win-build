#!/usr/bin/env python3
"""Refuse a commit that reaches into the accountant's analyser project.

The two projects are separate: this repository is OmniAnalyzer, and the
accountant's analyser (``mohasib-analyzer``, its test repository, and its Drive
folder) is not part of it. Nothing moves between them — not a file, not a
commit, not a fixture, not a path in a comment.

The rule is enforced here, before the commit exists, because a rule that lives
in a conversation is a rule that is forgotten on a busy night. A staged path
that belongs to the other project stops the commit, and so does a staged file
whose text names it: a shared file is how the two projects start to drift into
each other.

Run it as a hook: ``git config core.hooksPath .githooks``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Names that belong to the other project, and to nothing in this one. Matching
#: is case-insensitive on purpose: a path is not safer because it is spelled
#: differently.
FOREIGN_NAMES = (
    "mohasib-analyzer",
    "mohasib_analyzer",
    "mohasib",
    "1szev1vmqwhrlr8cmkiq4w3gsxhcprscn",
)

#: Where a foreign name may legitimately appear: this checker and the test that
#: proves it works both have to name what they refuse.
ALLOWED_PATHS = frozenset({"scripts/pre_commit_scope.py", "tests/test_pre_commit_scope.py"})

#: Text files are scanned; a binary is judged by its path alone, because reading
#: bytes as text finds nothing and pretending otherwise is worse.
TEXT_SUFFIXES = frozenset(
    {".py", ".md", ".json", ".yml", ".yaml", ".txt", ".toml", ".cfg", ".ini", ".csv", ".tsv"}
)


def staged_paths() -> list[str]:
    """The paths this commit would record, one per line from git."""
    done = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return [line.strip() for line in done.stdout.splitlines() if line.strip()]


def foreign_hits(path: str) -> list[str]:
    """The foreign names a path carries, lowercased for comparison."""
    lowered = path.lower()
    return [name for name in FOREIGN_NAMES if name in lowered]


def content_hits(path: str) -> list[str]:
    """The foreign names a staged text file mentions inside itself."""
    target = ROOT / path
    if target.suffix.lower() not in TEXT_SUFFIXES or not target.is_file():
        return []
    try:
        text = target.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return []
    return [name for name in FOREIGN_NAMES if name in text]


def refusals(paths: list[str]) -> list[str]:
    """Everything that stops this commit, each with the path it came from."""
    problems: list[str] = []
    for path in paths:
        if path in ALLOWED_PATHS:
            continue
        for name in foreign_hits(path):
            problems.append(f"{path}: the path names {name}, which belongs to the other project")
        for name in content_hits(path):
            problems.append(
                f"{path}: the file's text names {name}, which belongs to the other project"
            )
    return problems


def main() -> int:
    """Refuse, or say the staged tree stays inside this project."""
    paths = staged_paths()
    problems = refusals(paths)
    if not problems:
        print(
            f"scope: OmniAnalyzer only — {len(paths)} staged path(s), nothing from the other project"
        )
        return 0
    print("COMMIT REFUSED: this repository is OmniAnalyzer only.", file=sys.stderr)
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    print(
        "The accountant's analyser is a separate project: no file, path or fixture "
        "crosses between them. Remove the staged change, or report it first.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
