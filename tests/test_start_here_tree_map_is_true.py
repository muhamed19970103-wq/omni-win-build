"""The tree map in START-HERE counts what the tree holds, and lists every package.

DF-181 (12 December 2026): the map said 101 docs and 20 scripts while the tree held
190 and 103, and `src/omni/format/` and `src/omni/assistant/` had no row at all.
`scripts/tree_map.py` rewrites the numbers; this runs its `--check`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_tree_map_matches_the_tree() -> None:
    done = subprocess.run(  # noqa: S603 - our own script, our own interpreter
        [sys.executable, str(ROOT / "scripts" / "tree_map.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_package_has_a_row() -> None:
    text = (ROOT / "docs" / "START-HERE.md").read_text(encoding="utf-8")
    base = ROOT / "src" / "omni"
    packages = [
        folder.name
        for folder in sorted(base.iterdir())
        if folder.is_dir() and (folder / "__init__.py").exists()
    ]
    missing = [name for name in packages if f"`{name}/`" not in text]
    assert missing == [], "باكدجات مش في خريطة الشجرة: " + " · ".join(missing)
