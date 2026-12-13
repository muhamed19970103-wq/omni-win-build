"""P21-61: a tax pack's sign-off record must go stale the moment the pack changes.

`tests/test_signoff_gate.py` checks that every pack has a record with the fields
A9 names. It cannot tell whether the record still describes the pack that is in
the tree: a rate edited after the record was written leaves a page that reads
signed-off and says nothing true.

These tests close that: each record carries the SHA-256 of the pack file it was
written against, and every source the pack cites is named on the page. Editing a
pack without re-reading its record turns these red, which is the point.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SIGNOFF = ROOT / "docs" / "signoff"

#: (record id, pack file) for every tax pack whose record this file pins.
PACKS: tuple[tuple[str, str], ...] = (
    ("tax-eg-accounting", "config/packs/accounting-eg-2026.json"),
    ("tax-eg-income", "src/omni/fiscal/data/eg-income-2026.json"),
    ("tax-eg-income-91", "src/omni/fiscal/data/eg-income-91-2005.json"),
    ("tax-eg-vat", "config/packs/eg-vat-2026.json"),
    ("tax-eg-wht", "config/packs/eg-wht-2026.json"),
)


def pack_hash(pack_path: Path) -> str:
    """The SHA-256 of a pack file, as written on its sign-off record."""
    return hashlib.sha256(pack_path.read_bytes()).hexdigest()


def check_pins_pack(record_path: Path, pack_path: Path) -> None:
    """Fail unless the record was written against the pack that is in the tree."""
    text = record_path.read_text(encoding="utf-8")
    assert pack_hash(pack_path) in text, (
        f"{record_path.name} does not carry the current hash of {pack_path.name}: "
        "the pack changed after the record was written, so the record needs re-reading"
    )
    payload = json.loads(pack_path.read_text(encoding="utf-8"))
    assert f"(الإصدار {payload['version']})" in text, (
        f"{record_path.name} does not name version {payload['version']} of {pack_path.name}"
    )
    for source in payload["sources"]:
        assert source["id"] in text, (
            f"{record_path.name} does not name source {source['id']!r}, which the pack cites"
        )


@pytest.mark.parametrize(("record_id", "pack_file"), PACKS, ids=[row[0] for row in PACKS])
def test_every_tax_record_pins_the_pack_in_the_tree(record_id: str, pack_file: str) -> None:
    """The record's hash, version and sources are the pack's, today."""
    check_pins_pack(SIGNOFF / f"{record_id}.md", ROOT / pack_file)


def test_a_record_written_against_an_older_pack_is_refused(tmp_path: Path) -> None:
    """The check itself, on a record whose hash no longer matches its pack."""
    record_id, pack_file = PACKS[0]
    body = (SIGNOFF / f"{record_id}.md").read_text(encoding="utf-8")
    stale = body.replace(pack_hash(ROOT / pack_file), "0" * 64)
    path = tmp_path / f"{record_id}.md"
    path.write_text(stale, encoding="utf-8")
    with pytest.raises(AssertionError, match="does not carry the current hash"):
        check_pins_pack(path, ROOT / pack_file)


def test_a_record_that_forgets_a_cited_source_is_refused(tmp_path: Path) -> None:
    """A page that does not name every document behind the pack is incomplete."""
    record_id, pack_file = PACKS[2]
    body = (SIGNOFF / f"{record_id}.md").read_text(encoding="utf-8")
    dropped = "npi-eg-income-rates-2026"
    assert dropped in body
    path = tmp_path / f"{record_id}.md"
    path.write_text(body.replace(dropped, "مصدر-محذوف"), encoding="utf-8")
    with pytest.raises(AssertionError, match="does not name source"):
        check_pins_pack(path, ROOT / pack_file)


def test_every_tax_record_names_the_pack_that_is_on_disk() -> None:
    """كل سجل لازم فيه بصمة حزمة = بصمة الحزمة على القرص.

    قبل كده القايمة كانت 3 سجلات بس، و`eg-vat` اترقّى لـ2026.2.10 والسجل فضل
    2026.2.9 من غير ما تست يحمرّ (عدسة القانون، جولة ٤).
    """
    for record_id, pack in PACKS:
        record = SIGNOFF / f"{record_id}.md"
        assert record.is_file(), record
        text = record.read_text(encoding="utf-8")
        assert "**بصمة الحزمة:**" in text, f"{record_id} has no pack hash line"
        assert pack_hash(ROOT / pack) in text, f"{record_id} is not pinned to {pack}"


def test_every_tax_pack_in_the_tree_has_a_record() -> None:
    """ومفيش حزمة ضريبية بلا سجل: القايمة نفسها بتتقارن بالملفات."""
    # لقطات الإصدارات القديمة (`accounting-eg-2026.1.0.json`) مش حزم حالية.
    packs = {
        path.name
        for path in (ROOT / "config" / "packs").glob("*.json")
        if not re.search(r"\.\d+\.\d+\.json$", path.name)
    }
    recorded = {Path(pack).name for _record, pack in PACKS}
    missing = {
        name for name in packs if name.startswith(("eg-vat", "eg-wht", "accounting-eg"))
    } - recorded
    assert missing == set(), missing
