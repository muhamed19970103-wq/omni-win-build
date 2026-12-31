"""Build the source archive a release carries, with the generated COMMIT inside.

git archive holds only tracked files, and COMMIT is generated rather than
tracked (`COMMIT` is in `.gitignore`), so this writes the stamp itself instead of
reading one: on a clean checkout there is no COMMIT file, and reading it crashed
this script where the delivery pipeline calls it (DF-176, 31 December 2026).
The archive is rebuilt with exactly one COMMIT entry: any COMMIT the committed
tree still carries is dropped first, so the archive can never hold a stale stamp
beside the real one. The file is then read back out of the finished zip, so the
archive proves it carries the commit it is named for.

The name and the folder inside match `scripts/make_source_zip.sh`: one source
zip, `omnianalyzer-src-<short>.zip`, holding `omnianalyzer/`.
"""

from __future__ import annotations

import datetime as dt
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def main() -> int:
    sha = git("rev-parse", "HEAD")
    short = git("rev-parse", "--short", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    oneline = git("log", "-1", "--pretty=%h %s", "HEAD")
    commit = (
        f"sha: {sha}\n"
        f"short: {short}\n"
        f"tree: {tree}\n"
        f"oneline: {oneline}\n"
        f"cut_at: {dt.datetime.now(dt.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
    )
    name = f"omnianalyzer-src-{short}.zip"
    # The folder inside the archive is the first thing a reader sees when they
    # open it, and the build guide tells them `cd` into it: `omnianalyzer/`, the
    # same folder `make_source_zip.sh` writes.
    prefix = "omnianalyzer/"
    raw = ROOT / f".{name}.raw"
    subprocess.run(
        ["git", "archive", "--format=zip", f"--prefix={prefix}", "HEAD", "-o", str(raw)],
        cwd=ROOT,
        check=True,
    )
    dropped = 0
    with (
        zipfile.ZipFile(raw) as source,
        zipfile.ZipFile(ROOT / name, "w", zipfile.ZIP_DEFLATED) as archive,
    ):
        for item in source.infolist():
            if item.filename == prefix + "COMMIT":
                dropped += 1
                continue
            archive.writestr(item, source.read(item.filename))
        archive.writestr(prefix + "COMMIT", commit)
    raw.unlink()
    with zipfile.ZipFile(ROOT / name) as archive:
        stamps = [name_ for name_ in archive.namelist() if name_.endswith("/COMMIT")]
        inside = archive.read(prefix + "COMMIT").decode("utf-8") if stamps else ""
    stamped = next(
        (line.split(":", 1)[1].strip() for line in inside.splitlines() if line.startswith("sha:")),
        "",
    )
    if len(stamps) != 1:
        print(f"source archive: FAILED - the archive carries {len(stamps)} COMMIT entries, not one")
        return 1
    if stamped != sha:
        print(
            f"source archive: FAILED - the COMMIT inside says {stamped or 'nothing'} but HEAD is {sha}"
        )
        return 1
    print(
        f"source archive: {name} {(ROOT / name).stat().st_size} bytes, "
        f"one COMMIT naming {sha} (dropped {dropped} stale entr{'y' if dropped == 1 else 'ies'} from the tree)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
