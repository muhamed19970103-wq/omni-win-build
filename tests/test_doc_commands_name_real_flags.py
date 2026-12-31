"""Every `python scripts/<name>.py --flag` a doc tells someone to run names a real flag.

DF-184 (12 December 2026): `docs/windows-ui-run.md` told a Windows runner to pass
`--out` to `scripts/ui_screens.py`, which read no arguments at all, and to hand
`check_baseline.py --test-log` a PowerShell array literal as one string. Nobody
ran it, so nobody found out. This guard checks the cheap half of it: the flag has
to exist in the script the doc names.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMAND = re.compile(r"python\s+(?:-m\s+)?(scripts/[\w/]+\.py)([^\n`]*)")
FLAG = re.compile(r"(--[A-Za-z0-9][\w-]*)")
#: Run records quote the command as it was typed on the day. The script may have
#: moved on since, and rewriting the line would falsify the record, so those files
#: are out of scope: the record carries a note saying the flags were the day's.
RECORDS = re.compile(r"^00-phase\d+.*\.md$")


def documents() -> list[Path]:
    """Every doc that tells a person what to run now."""
    docs = sorted((ROOT / "docs").rglob("*.md"))
    for name in ("CI.md", "README.md", "AGENTS.md"):
        path = ROOT / name
        if path.exists():
            docs.append(path)
    return [doc for doc in docs if not RECORDS.match(doc.name)]


def problems() -> list[str]:
    """Each doc line whose flag the named script does not define."""
    found: list[str] = []
    for doc in documents():
        text = doc.read_text(encoding="utf-8", errors="replace")
        for match in COMMAND.finditer(text):
            script = ROOT / match.group(1)
            flags = FLAG.findall(match.group(2))
            if not flags:
                continue
            if not script.exists():
                found.append(f"{doc.relative_to(ROOT)}: مفيش {match.group(1)}")
                continue
            source = script.read_text(encoding="utf-8", errors="replace")
            for flag in flags:
                if f'"{flag}"' not in source and f"'{flag}'" not in source:
                    found.append(f"{doc.relative_to(ROOT)}: {match.group(1)} مالوش {flag}")
    return found


def test_docs_only_name_flags_their_script_defines() -> None:
    found = problems()
    assert found == [], "أوامر في الوثائق بأعلام مش موجودة في السكربت: " + " · ".join(found)
