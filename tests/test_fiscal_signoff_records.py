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
import importlib.util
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


def current_pack_files() -> list[Path]:
    """كل حزمة ضرائب حالية في الشجرة، في مكانيها الاتنين.

    الحزم مش في مكان واحد: `config/packs/` فيها VAT وWHT والمحاسبة، والحزمتين
    الضريبتين على الدخل في `src/omni/fiscal/data/`. الـglob القديم كان على
    `config/packs` بس، فحزم `eg-income*` كانت خارج الفحص أصلاً.
    """
    folders = (
        (ROOT / "config" / "packs", "*.json"),
        (ROOT / "src" / "omni" / "fiscal" / "data", "eg-*.json"),
    )
    packs: list[Path] = []
    for folder, pattern in folders:
        for path in sorted(folder.glob(pattern)):
            # لقطات الإصدارات القديمة (`accounting-eg-2026.1.0.json`) مش حزم حالية.
            if re.search(r"\.\d+\.\d+\.json$", path.name):
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            if "version" not in payload or "sources" not in payload:
                continue  # `pack-ledger.json` مش حزمة
            packs.append(path)
    return packs


def records_covering(packs: list[Path], records: dict[Path, str] | None = None) -> dict[str, Path]:
    """سجل واحد لكل حزمة: الملف موجود، وبينص على مسار الحزمة، وبصمتها الحالية.

    `records` بيتحدد في التستات اللي بتشيل سجل عمدًا؛ في الشغل العادي بيتقرا
    من `docs/signoff/`.
    """
    if records is None:
        records = {path: path.read_text(encoding="utf-8") for path in sorted(SIGNOFF.glob("*.md"))}
    covering: dict[str, Path] = {}
    for pack in packs:
        relative = pack.relative_to(ROOT).as_posix()
        linked = [path for path, text in records.items() if relative in text]
        assert linked, f"{relative} has no sign-off record naming it"
        # حزمة واحدة ممكن يكون ليها أكتر من سجل (المحاسبة ليها سجل الاستحقاقات
        # وسجل الإهلاك كمان)، فالمطلوب واحد منهم على الأقل بيحمل بصمتها الحالية.
        pinned = [path for path in linked if pack_hash(pack) in path.read_text(encoding="utf-8")]
        assert pinned, (
            f"no sign-off record of {relative} carries its current hash: "
            f"{[path.name for path in linked]}"
        )
        covering[relative] = pinned[0]
    return covering


def test_every_tax_pack_in_the_tree_has_a_record() -> None:
    """كل حزمة في الشجرة ليها سجل **يتفتح** ومربوط بيها — في المكانين.

    التست كان اسمه بيوعد بأكتر من اللي بيعمله: بيقارن قايمة `PACKS` المكتوبة
    بإيد بأسماء ملفات الحزم، ومش بيفتح سجل واحد. القياس: مسح
    `docs/signoff/tax-eg-wht.md` كان بيسيبه أخضر (عدسة القانون، جولة ٥).
    """
    packs = current_pack_files()
    assert len(packs) >= 5, [path.name for path in packs]
    covering = records_covering(packs)
    assert any(name.startswith("config/packs/") for name in covering)
    assert any(name.startswith("src/omni/fiscal/data/") for name in covering)


def test_a_pack_whose_record_was_deleted_is_refused() -> None:
    """التحكم السالب: شيل سجل من الدايرة، والتست لازم يحمرّ."""
    packs = current_pack_files()
    records = {path: path.read_text(encoding="utf-8") for path in sorted(SIGNOFF.glob("*.md"))}
    dropped = SIGNOFF / "tax-eg-wht.md"
    assert dropped in records
    del records[dropped]
    with pytest.raises(AssertionError, match="has no sign-off record naming it"):
        records_covering(packs, records)


SCRIPT = ROOT / "scripts" / "signoff_numbers.py"


def _signoff_numbers():  # noqa: ANN202 - وحدة سكربت محمّلة من مسارها
    """`scripts/signoff_numbers.py` محمّل من مساره، زي باقي تستات السكربتات."""
    spec = importlib.util.spec_from_file_location("signoff_numbers", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_record_carries_the_numbers_its_pack_generates() -> None:
    """الأرقام الحرجة في السجل بتتولّد من الحزمة، والسجل لازم يطابقها النهاردة.

    النِسَب والحدود كانت مكتوبة بإيد في السجلات. العدسة راجعتها على الحزم ولقت
    صفر انحراف، بس حد يعدّل نسبة في الحزمة والسجل يفضل يقول الرقم القديم،
    والصفحة تفضل تقرا «موقّعة». الجدول دلوقتي مولّد، والتست بيعيد حسابه.
    """
    module = _signoff_numbers()
    for record_id, pack_file in PACKS:
        text = (SIGNOFF / f"{record_id}.md").read_text(encoding="utf-8")
        expected = module.block(ROOT / pack_file, record_id)
        assert expected in text, (
            f"{record_id}.md does not carry the numbers {pack_file} produces today: "
            "run python scripts/signoff_numbers.py --write"
        )


def test_a_changed_rate_changes_the_guarded_numbers() -> None:
    """التحكم السالب: نسبة اتغيرت في الحزمة → الجدول بيتغير، فالسجل القديم غلط."""
    module = _signoff_numbers()
    pack = json.loads((ROOT / "config/packs/eg-vat-2026.json").read_text(encoding="utf-8"))
    before = dict(module.guarded_numbers(pack))
    assert "14%" in before.values(), before
    changed = json.loads(json.dumps(pack))
    changed["rates"][0]["rate"] = "0.15"
    after = dict(module.guarded_numbers(changed))
    assert "15%" in after.values(), after
    assert after != before


def test_the_critical_values_the_review_asked_for_are_all_guarded() -> None:
    """اللي العدسة سمّته بالاسم: 2.5 · 10 · 5 · 13/14 · 22.5 · 100 · 10,000."""
    module = _signoff_numbers()
    guarded: set[str] = set()
    for _record_id, pack_file in PACKS:
        pack = json.loads((ROOT / pack_file).read_text(encoding="utf-8"))
        guarded |= {number for _item, number in module.guarded_numbers(pack)}
    for wanted in ("2.5%", "5%", "10%", "13%", "14%", "22.5%", "100", "10,000"):
        assert wanted in guarded, (wanted, sorted(guarded))


def test_the_wht_record_says_how_the_300_limit_is_guarded() -> None:
    """حد الـ300 مش حقل مهيكل في الحزمة، فالسجل بيقول إزاي هو محروس.

    القرار (الأب، ١٣ ديسمبر ٢٠٢٦): مفيش حقل جديد ومفيش رفع إصدار للحزمة — رفع
    الإصدار بيعيد فتح كل السجلات من غير مكسب. الحماية سلوكية: تست الحدود بيمسك
    الرقم من نتيجته (300 → صفر · 300.01 → 9.00). والسجل لازم يسمّي التستات دي،
    والتستات لازم تكون موجودة فعلًا.
    """
    text = (SIGNOFF / "tax-eg-wht.md").read_text(encoding="utf-8")
    assert "حد الـ300" in text, "the wht record does not name the 300 limit at all"
    assert "نص القاعدة" in text, "the record does not say the limit lives in the rule text"
    for name in (
        "test_the_services_threshold_is_an_exclusion_and_not_a_computation",
        "test_the_professions_threshold_is_the_same_rule_at_one_hundred",
    ):
        assert name in text, f"the record does not name {name}"
        assert f"def {name}(" in (ROOT / "tests" / "test_tax_layer.py").read_text(
            encoding="utf-8"
        ), f"{name} is named in the record but does not exist in tests/test_tax_layer.py"
    pack = json.loads((ROOT / "config" / "packs" / "eg-wht-2026.json").read_text(encoding="utf-8"))
    ceiling = [rule for rule in pack["rules"] if rule["rule_id"] == "eg-wht-commercial-ceiling"]
    assert ceiling, "the pack no longer has the commercial ceiling rule"
    assert "300" in ceiling[0]["statement_ar"], "the rule text no longer says 300"
