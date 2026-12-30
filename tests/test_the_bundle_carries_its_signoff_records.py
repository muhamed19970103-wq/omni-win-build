"""The built application carries the sign-off records, and looks for them where they ship.

`docs/signoff` holds the records that say a pack was reviewed. A build that leaves the
folder out does not fail: every pack reads as «not reviewed», so the program states
something false about its own review state on a page the customer reads (DF-110).

These tests hold the two halves together — the spec has to ship the folder, and the
lookup has to find it in the folder the build puts it in.
"""

from __future__ import annotations

from pathlib import Path

from omni.assurance import signoff

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "packaging" / "omnianalyzer.spec"


def test_the_spec_ships_the_signoff_folder() -> None:
    """The one line that decides whether a built application knows it was reviewed.

    Read line by line and required to *start* the line, so a commented-out entry —
    the shape a quick "temporarily off" edit takes — is not read as shipping it.
    """
    entry = '(str(ROOT / "docs" / "signoff"), "docs/signoff"),'
    lines = [line.strip() for line in SPEC.read_text(encoding="utf-8").splitlines()]
    assert [line for line in lines if line.startswith(entry)]


def test_there_are_records_to_ship() -> None:
    """A folder that ships empty passes the line above and still says «not reviewed»."""
    assert list((ROOT / "docs" / "signoff").glob("*.md"))


def test_the_lookup_finds_the_folder_the_spec_ships(tmp_path: Path, monkeypatch) -> None:
    """`root()` asks the bundle for ``docs/signoff`` first, which is the spec's target."""
    bundle = tmp_path / "bundle"
    records = bundle / "docs" / "signoff"
    records.mkdir(parents=True)
    (records / "audit-benford.md").write_text("pack: audit-benford\n", encoding="utf-8")
    monkeypatch.setattr(signoff, "resource_root", lambda: bundle)
    assert signoff.root() == records
