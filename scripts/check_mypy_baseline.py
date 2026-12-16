#!/usr/bin/env python3
"""Hold mypy's existing debt still: fail only when it grows.

`mypy` in strict mode over this tree reports errors in modules no recent patch
has opened. Fixing them all at once is a session of its own and a risk to code
that works; leaving them ungated means the count only goes up. So the debt is
recorded, per file, in ``ci/mypy-baseline.txt`` and the gate fails on two things
only:

* a file that carries more errors than the baseline says it carries;
* an error in a file the baseline does not mention.

A file that carries fewer is progress, and the baseline is rewritten by hand (or
with ``--write``) when that happens, so the improvement is recorded rather than
silently absorbed.

The count, not the message, is what is compared: mypy's wording changes between
versions, and a gate that fails on a reworded message teaches people to ignore it.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "ci" / "mypy-baseline.txt"
#: mypy sees the other platform's stubs: on win32 it reports the `resource` and
#: `os` calls that only exist on POSIX, and those modules are guarded at runtime.
#: The debt is therefore recorded per platform, and each platform is held to its
#: own file: a file that grows on Windows still fails the Windows run.
WINDOWS_BASELINE = ROOT / "ci" / "mypy-baseline-windows.txt"
LINE = re.compile(r"^(?P<path>[^:\n]+\.py):\d+: error: (?P<message>.*)$")


def baseline_for_this_platform() -> Path:
    """The baseline this interpreter's platform is held to."""
    return WINDOWS_BASELINE if sys.platform == "win32" else BASELINE


def run_mypy() -> str:
    """Mypy's own output, from the project's own configuration."""
    done = subprocess.run(
        [sys.executable, "-m", "mypy"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout + done.stderr


def counts(output: str) -> Counter[str]:
    """How many errors each file carries, by the path mypy printed."""
    found: Counter[str] = Counter()
    for line in output.splitlines():
        match = LINE.match(line)
        if match:
            found[match.group("path").replace("\\", "/")] += 1
    return found


def read_baseline(path: Path) -> Counter[str]:
    """The recorded debt: one `path<TAB>count` per line, `#` starts a comment."""
    recorded: Counter[str] = Counter()
    if not path.is_file():
        return recorded
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.split("#", 1)[0].strip()
        if not text:
            continue
        name, _, number = text.partition("\t")
        recorded[name.strip().replace("\\", "/")] = int(number.strip())
    return recorded


def write_baseline(path: Path, found: Counter[str]) -> None:
    """Record what is there now, biggest file first, with the total on top."""
    path.parent.mkdir(parents=True, exist_ok=True)
    total = sum(found.values())
    lines = [
        "# mypy debt as it stands: file<TAB>errors. The gate fails on growth only.",
        f"# total\t{total}",
    ]
    lines += [f"{name}\t{count}" for name, count in sorted(found.items())]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def problems(found: Counter[str], recorded: Counter[str]) -> list[str]:
    """Everything the gate refuses, each with the file it came from."""
    issues: list[str] = []
    for name, count in sorted(found.items()):
        if name not in recorded:
            issues.append(
                f"new mypy debt in {name}: {count} error(s), a file the baseline does not carry"
            )
        elif count > recorded[name]:
            issues.append(
                f"mypy debt grew in {name}: {count} now, {recorded[name]} in the baseline"
            )
    return issues


def main() -> int:
    """Report the debt, refuse growth, or record the current state."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="record the current counts")
    args = parser.parse_args()
    baseline = baseline_for_this_platform()
    found = counts(run_mypy())
    if args.write:
        write_baseline(baseline, found)
        print(
            f"baseline written to {baseline.relative_to(ROOT).as_posix()}: "
            f"{sum(found.values())} error(s) in {len(found)} file(s)"
        )
        return 0
    if not baseline.is_file():
        # No file for this platform is not "no debt": it is a platform that was
        # never recorded, and passing it would hide every error it carries.
        print(
            f"no mypy baseline for this platform ({sys.platform}): "
            f"{baseline.relative_to(ROOT).as_posix()} does not exist. "
            "Record it with `--write` on this platform first."
        )
        return 1
    recorded = read_baseline(baseline)
    issues = problems(found, recorded)
    for issue in issues:
        print(issue)
    total, before = sum(found.values()), sum(recorded.values())
    print(
        f"mypy debt: {total} error(s) in {len(found)} file(s); baseline {before} in {len(recorded)}"
    )
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
