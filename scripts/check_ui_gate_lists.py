"""Fail if the gate lists and the tree disagree about the UI test files.

The UI job runs a fixed list of test files, one process each, and the suite job
ignores that same list because those files run there instead. The two lists are
the only thing that decides which UI file runs where, so drift between them is
silent: a file can end up in neither and nothing runs it at all.

Three questions, each answered by name when it fails:

  1. do the two lists name the same files?
  2. does every name in them exist in the tree?
  3. does every tests/test_ui_*.py on disk sit in the UI job's list, or in
     ui_gate_suite_only.txt, the committed list of files deliberately left to
     the suite job?

The lists are read out of the workflow itself, so there is no third copy to
keep in step. A tree that adds a screen and its test has to put the file in the
UI job's list or in ui_gate_suite_only.txt, and that edit is the decision.

`--workflow` names the file to read. `windows.yml` keeps two lists and all three
questions apply to it. `public-build.yml`, the workflow that delivers the
installer, keeps one list: the same names are excluded from its suite and then
run one process each. There question 1 has nothing to compare, and the question
that matters is the third one, which is the one that catches a file no gate
chose (30 December 2026).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "windows.yml"
SUITE_ONLY = ROOT / "scripts" / "ui_gate_suite_only.txt"
UI_JOB_MARKER = "$files = @("
SUITE_IGNORE_MARKER = "$uiFiles = @("
NAME = re.compile(r'"(tests/[^"]+\.py)"')


def listed(text: str, marker: str) -> set[str] | None:
    """The quoted test paths inside the PowerShell array that starts at marker."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if marker in line:
            names: set[str] = set()
            for later in lines[index:]:
                names.update(NAME.findall(later))
                if later.strip() == ")":
                    return names
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the UI gate lists against the tree.")
    parser.add_argument(
        "--workflow",
        default=WORKFLOW.relative_to(ROOT).as_posix(),
        help="the workflow whose gate lists are read (default: the one this file is written for)",
    )
    args = parser.parse_args(argv)
    workflow = Path(args.workflow)
    if not workflow.is_absolute():
        workflow = ROOT / workflow
    text = workflow.read_text(encoding="utf-8")
    ui_job = listed(text, UI_JOB_MARKER)
    suite_ignored = listed(text, SUITE_IGNORE_MARKER)
    problems: list[str] = []
    # One list rather than two: the workflow runs the per-file set and excludes the
    # same set from its suite, so there is no pair to compare.
    two_lists = ui_job is not None
    if not two_lists:
        ui_job = suite_ignored
        if ui_job is None:
            problems.append(
                f"could not read a gate list ({UI_JOB_MARKER} or {SUITE_IGNORE_MARKER}) "
                f"out of {workflow.name}"
            )
    if two_lists and suite_ignored is None:
        problems.append(
            f"could not read the suite's ignore list ({SUITE_IGNORE_MARKER}) out of {workflow.name}"
        )
    if problems:
        return report(problems)

    if two_lists:
        for name in sorted(suite_ignored - ui_job):
            problems.append(
                f"{name}: the suite ignores it and the UI job does not run it, so nothing runs it"
            )
        for name in sorted(ui_job - suite_ignored):
            problems.append(
                f"{name}: the UI job runs it and the suite does not ignore it, so it runs twice"
            )
    for name in sorted(ui_job | (suite_ignored or set())):
        if not (ROOT / name).is_file():
            problems.append(f"{name}: named in a gate list but not in the tree")

    suite_only = {
        line.strip()
        for line in SUITE_ONLY.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    on_disk = {path.relative_to(ROOT).as_posix() for path in ROOT.glob("tests/test_ui_*.py")}
    for name in sorted(on_disk - ui_job - suite_only):
        problems.append(
            f"{name}: on disk but in neither the UI job's list nor ui_gate_suite_only.txt, "
            "so no gate was chosen for it"
        )
    for name in sorted(suite_only - on_disk):
        problems.append(f"{name}: in ui_gate_suite_only.txt but not in the tree")

    if problems:
        return report(problems)
    print(
        f"ui gate lists ({workflow.name}): ok - {len(ui_job)} files run one process each, "
        f"{len(suite_only)} left to the suite, {len(on_disk)} tests/test_ui_*.py on disk"
    )
    return 0


def report(problems: list[str]) -> int:
    print(f"ui gate lists: FAILED - {len(problems)} problem(s)")
    for problem in problems:
        print(f"  {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
