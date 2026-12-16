"""P21-63: every rule points at a reference a reader can open, or says it has none.

The user's decision (13 December 2026) is that the reference is the law text itself,
so a rule whose source document is not stored in the repository has no reference at
all. This file holds the live packs to that: each rule's source must be stored with
a matching digest, or the rule must carry an explicit «no reference» mark.

What this does not prove: that the stored document says what the rule claims. That is
the review the sign-off records track, and it stays with a person.
"""

from __future__ import annotations

import json
from pathlib import Path

from omni.fiscal.packs import load_pack
from omni.fiscal.sourcecheck import rules_without_a_reference

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "config" / "packs"


def _live_packs() -> list[Path]:
    """One file per pack id: the highest version of each, which is what ships."""
    newest: dict[str, tuple[tuple[int, ...], Path]] = {}
    for path in sorted(PACKS.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        pack_id = str(payload.get("pack_id", ""))
        version = tuple(int(part) for part in str(payload.get("version", "0")).split("."))
        if pack_id not in newest or version > newest[pack_id][0]:
            newest[pack_id] = (version, path)
    return sorted(path for _version, path in newest.values())


def test_every_live_pack_rule_has_a_stored_reference() -> None:
    """The three shipping packs: no rule is left pointing at nothing."""
    packs = _live_packs()
    assert len(packs) >= 3, [path.name for path in packs]
    problems = {}
    for path in packs:
        pack = load_pack(path)
        missing = rules_without_a_reference(pack, ROOT)
        if missing:
            problems[path.name] = missing
    assert not problems, f"rules with no reference and no mark: {problems}"


def test_a_rule_with_no_stored_source_and_no_mark_is_reported(tmp_path: Path) -> None:
    """Negative control: drop a source's file and the rule citing it is reported."""
    source = json.loads((PACKS / "eg-vat-2026.json").read_text(encoding="utf-8"))
    dropped = source["sources"][0]["id"]
    source["sources"][0]["local_file"] = f"docs/sources/{dropped}-not-here.pdf"
    copy = tmp_path / "pack.json"
    copy.write_text(json.dumps(source, ensure_ascii=False), encoding="utf-8")

    pack = load_pack(copy)
    # The other sources are still in the repository, so only the dropped one is
    # missing: a temporary root would report every source and prove nothing.
    reported = rules_without_a_reference(pack, ROOT)

    assert reported, "a rule whose source file is missing was not reported"
    assert set(reported) == {
        str(rule["rule_id"]) for rule in source["rules"] if rule.get("source_id") == dropped
    }


def test_a_rule_that_says_it_has_no_reference_is_accepted(tmp_path: Path) -> None:
    """The mark is the other honest answer, and it stops the report."""
    source = json.loads((PACKS / "eg-vat-2026.json").read_text(encoding="utf-8"))
    dropped = source["sources"][0]["id"]
    source["sources"][0]["local_file"] = f"docs/sources/{dropped}-not-here.pdf"
    for rule in source["rules"]:
        if rule.get("source_id") == dropped:
            rule["no_reference"] = True
    copy = tmp_path / "pack.json"
    copy.write_text(json.dumps(source, ensure_ascii=False), encoding="utf-8")

    assert rules_without_a_reference(load_pack(copy), ROOT) == []
