"""طبقة الضريبة: البند، والحد، والاستبعاد، والمصدر — مقاسة على اللي كان بيحصل.

كل اختبار هنا بيعيد إنتاج الفشل المسجّل في `docs/OPEN-DEFECTS.md` برقمه:

* DF-72 — الخصم والإضافة كان بيتحسب عند الحد بالظبط (300 × 1% = 3.00)، والنص
  «every amount more than three hundred pounds» يعني عند 300 الناتج صفر.
* DF-73 — ست حالات استبعاد في المادتين 43 و56 مكررًا مالهاش باراميتر، فالدالة
  كانت بترجّع رقم ضريبة مكانش المفروض يطلع.
* DF-74 — مفيش شاشة ولا أمر ولا تصدير بيوصل لأي حساب ضريبي.
* DF-75 — شاشة الإهلاك مش بتقول دفتري ولا ضريبي.
* DF-76 — وصف المادة 43 في الحزمة «العقارات العينية» بدل «المبنية».
* DF-77 — رابط مصدر حزمة المحاسبة جذر موقع الوزارة بدل الوثيقة.

الاختبارات اللي بتفتح نافذة أو تكتب ملف بتتقاس في `tests/test_tax_screen.py`؛
ده الملف اللي بيقيس المحرك والحزم من غير واجهة.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from random import Random
from typing import Any

import pytest

from omni.domain import registry
from omni.fiscal import incometax, taxcase, withholding
from omni.fiscal.packs import load_pack
from omni.fiscal.taxcase import NOT_COMPUTED, PROVISIONAL, cases, compute_case

ROOT = Path(__file__).resolve().parents[1]
INCOME_PACK = ROOT / "src/omni/fiscal/data/eg-income-2026.json"
ACCOUNTING_PACK = ROOT / "config/packs/accounting-eg-2026.json"
WHT_PACK = ROOT / "config/packs/eg-wht-2026.json"
LEDGER = ROOT / "src/omni/fiscal/data/pack-ledger.json"
DAY = date(2026, 12, 12)


# --------------------------------------------------------------------- DF-72


def _rule(payment_type: str) -> withholding.WithholdingRule:
    pack = load_pack(WHT_PACK)
    return withholding.load_rules(pack.raw["withholding_rules"])[payment_type]


def test_the_services_threshold_is_an_exclusion_and_not_a_computation() -> None:
    """DF-72: فاتورة خدمات بـ300 جنيه بالظبط مفيش عليها خصم، و300.01 عليها 9.00."""
    rule = _rule("services")
    assert rule.threshold == Decimal("300")
    assert withholding.compute("300", rule) == Decimal("0")
    assert withholding.compute("300.01", rule) == Decimal("9.00")


def test_the_professions_threshold_is_the_same_rule_at_one_hundred() -> None:
    """DF-72: «in excess of 100 LE» — عند 100 الناتج صفر، وفوقها 5%."""
    pack = load_pack(WHT_PACK)
    rule = withholding.load_rates(pack.raw["rates"])["non_commercial_professions"]
    assert rule.threshold == Decimal("100")
    assert withholding.compute("100", rule) == Decimal("0")
    assert withholding.compute("100.01", rule) == Decimal("5.00")


def test_the_case_layer_reports_the_threshold_boundary_the_same_way() -> None:
    """DF-72 من الشاشة: نفس الحد، ونفس الصفر، والسبب مكتوب معاه."""
    at_limit = compute_case("wht_services", {"amount": "300", "day": DAY.isoformat()})
    assert at_limit.tax == Decimal("0")
    assert any("مستبعد" in note for note in at_limit.notes_ar)
    over = compute_case("wht_services", {"amount": "301", "day": DAY.isoformat()})
    assert over.tax == Decimal("9.03")


# --------------------------------------------------------------------- DF-73


EXCLUDED_DISPOSALS = (
    "forced_sale",
    "expropriation",
    "gift_to_public_bodies",
    "gift_to_relatives",
    "in_kind_capital_share",
)


@pytest.mark.parametrize("disposal", EXCLUDED_DISPOSALS)
def test_an_excluded_disposal_has_no_figure_at_all(disposal: str) -> None:
    """DF-73: الحالة اللي المادة 43 بتستبعدها مالهاش رقم — لا ضريبة ولا صفر."""
    result = incometax.real_estate_tax("1000000", day=DAY, disposal=disposal)
    assert result["status"] == NOT_COMPUTED
    assert result["tax"] is None
    assert result["rate"] is None
    assert result["status_ar"] == incometax.NOT_COMPUTED_AR
    assert result["exclusion"] == disposal
    assert result["exclusion_quoted_ar"], "الاقتباس لازم يكون مع الحالة"


def test_a_resident_intercompany_dividend_has_no_figure() -> None:
    """DF-73: المادة 56 مكررًا بتستبعد توزيعات الشركة المقيمة من شركة مقيمة."""
    result = incometax.dividend_tax("100000", day=DAY, recipient="resident_intercompany_dividend")
    assert result["status"] == NOT_COMPUTED
    assert result["tax"] is None


def test_a_plain_disposal_still_computes_the_article_rate() -> None:
    """الاستبعاد مش شغّال على كل حاجة: بيع عادي على 2.5% زي ما هو."""
    result = incometax.real_estate_tax("1000000", day=DAY)
    assert result["status"] == "computed"
    assert result["tax"] == "25000.00"


def test_an_unknown_disposal_is_refused_by_name_not_taxed() -> None:
    """اسم غلط مش بيبقى تصرف خاضع: بيترفض بالاسم مع قايمة الأسماء المعروفة."""
    with pytest.raises(incometax.IncomeTaxError) as refusal:
        incometax.real_estate_tax("1000", day=DAY, disposal="forced_salee")
    assert "forced_sale" in str(refusal.value)


def test_the_six_exclusions_are_data_in_the_pack_with_their_article() -> None:
    """الست حالات في الحزمة بمصدرها واقتباسها، مش أرقام مكتوبة في الشفرة."""
    pack = load_pack(INCOME_PACK)
    found = incometax.exclusions(pack)
    assert set(found) == {
        *EXCLUDED_DISPOSALS,
        "resident_intercompany_dividend",
        "resident_intercompany_dividend_base",
    }
    for kind, entry in found.items():
        assert entry["source_id"] in pack.sources, kind
        assert entry["citation"], kind
        assert entry["quoted_ar"], kind
        assert entry["verified"] is True, kind


# --------------------------------------------------------------------- DF-74


def test_every_case_answers_with_a_figure_or_a_named_refusal() -> None:
    """DF-74: كل بند بيوصل لنهاية — رقم بمصدره، أو «مش محسوب» بسببه، ومش صفر."""
    inputs: dict[str, dict[str, str]] = {
        "dividend": {"amount": "100000", "day": DAY.isoformat()},
        "real_estate": {"amount": "1000000", "day": DAY.isoformat()},
        "presumptive": {
            "turnover": "1500000",
            "period_start": "2023-01-01",
            "period_end": "2023-12-31",
        },
        "natural_person": {"income": "500000", "period_end": "2026-12-31"},
        "corporate": {"profit": "1000000", "period_end": "2026-12-31"},
        "vat_invoice": {"value": "10000", "day": DAY.isoformat()},
        "tax_depreciation": {"base": "120000", "kind": "depreciation_other_assets"},
    }
    for definition in cases():
        values = inputs.get(definition.case_id, {"amount": "1000", "day": DAY.isoformat()})
        outcome = compute_case(definition.case_id, values)
        assert outcome.status in {taxcase.COMPUTED, taxcase.PROVISIONAL, NOT_COMPUTED}
        if outcome.computed:
            assert outcome.tax is not None
            assert outcome.source.sha256, "الرقم لازم يجيب بصمة مصدره"
            assert outcome.citation or outcome.case_id == "tax_depreciation"
        else:
            assert outcome.notes_ar, f"{definition.case_id} وقف من غير سبب مكتوب"
            assert outcome.status_ar == taxcase.STATUS_AR[NOT_COMPUTED]


def test_the_layer_is_registered_and_reachable_from_three_doors() -> None:
    """DF-74: الشاشة والأمر والتصدير بيستوردوا نفس الطبقة، مش نسخة لكل واحد."""
    assert "omni.fiscal.taxcase" in registry.get("tax").modules

    from omni.ui.shell.b_shell import NAV_ITEMS  # noqa: PLC0415 - inside the test on purpose

    assert "tax" in dict(NAV_ITEMS), "«الضرائب» مش في الشريط الجانبي"

    from omni.cli.main import app  # noqa: PLC0415 - inside the test on purpose

    assert "tax" in {group.name for group in app.registered_groups}, "مفيش أمر tax"

    from omni.reporting.tax_report import write_tax_report  # noqa: PLC0415 - inside the test on purpose

    assert callable(write_tax_report)


def test_an_unsupported_period_is_a_refusal_and_not_a_zero() -> None:
    """فترة بره نص المادة الرابعة: البرنامج بيوقف ويقول، مش بيرجّع صفر."""
    outcome = compute_case(
        "presumptive",
        {"turnover": "1500000", "period_start": "2022-01-01", "period_end": "2022-12-31"},
    )
    assert outcome.status == NOT_COMPUTED
    assert outcome.tax is None


# --------------------------------------------------------------------- DF-75


def test_the_tax_depreciation_case_is_on_the_tax_screen() -> None:
    """DF-75: المسار الضريبي للإهلاك ليه شاشة، ونسبه من المادة 25 في الحزمة."""
    outcome = compute_case(
        "tax_depreciation",
        {"kind": "depreciation_buildings_ships_aircraft", "base": "120000"},
    )
    assert outcome.tax == Decimal("6000.00")
    assert outcome.rate == Decimal("0.05")
    assert "المادة 25" in outcome.citation
    assert outcome.source.path.endswith(".pdf")


def test_a_non_depreciable_asset_says_so_instead_of_zero() -> None:
    """الأراضي مش أصل قابل للإهلاك: الحالة بتقول السبب، مش إهلاك صفر."""
    outcome = compute_case("tax_depreciation", {"kind": "land", "base": "120000"})
    assert outcome.status == NOT_COMPUTED
    assert outcome.tax is None
    assert any("المادة 25" in note for note in outcome.notes_ar)


# --------------------------------------------------------------------- DF-76


def test_article_43_describes_built_property_after_the_corrigendum() -> None:
    """DF-76: وصف الوعاء في الحزمة بقى «العقارات المبنية» زي عمود الصواب."""
    raw = json.loads(INCOME_PACK.read_text(encoding="utf-8"))
    entry = next(rate for rate in raw["rates"] if rate["kind"] == "real_estate_disposal")
    assert "المبنية" in entry["note_ar"]
    assert "العينية" not in entry["note_ar"]


def test_the_pack_release_is_a_new_version_and_the_old_one_is_kept() -> None:
    """الحزم مابتتعدلش بعد الإصدار: الإصلاح إصدار جديد، والقديم بيتحفظ للتدقيق."""
    raw = json.loads(INCOME_PACK.read_text(encoding="utf-8"))
    assert raw["version"] == "2026.1.9"
    archive = ROOT / "src/omni/fiscal/data/eg-income-2026.1.8.json"
    assert archive.is_file()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    old = next(
        row for row in ledger if row["pack_id"] == "eg-income" and row["version"] == "2026.1.8"
    )
    assert old["superseded_by"] == "2026.1.9"
    new = next(
        row for row in ledger if row["pack_id"] == "eg-income" and row["version"] == "2026.1.9"
    )
    digest = hashlib.sha256(INCOME_PACK.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert new["sha256"] == digest


# --------------------------------------------------------------------- DF-77


def test_the_accounting_pack_cites_the_document_and_not_the_site_root() -> None:
    """DF-77: الرابط بقى عنوان المستند، ومطابق للهاش المخزّن ولنفس المصدر في حزمة الخصم."""
    pack = load_pack(ACCOUNTING_PACK)
    source = pack.sources["eg-income-tax-law-91-2005"]
    url = str(source["url"])
    assert url != "https://www.mof.gov.eg/"
    assert url.count("/") > 3, "رابط جذر موقع مش بيوصل لوثيقة"
    assert (
        source["document_sha256"]
        == "72becc61c56f5e097866dd44ff75d5132338dd91ce33bb15b107a1c266adfab8"
    )

    stored = ROOT / str(source["local_file"])
    assert hashlib.sha256(stored.read_bytes()).hexdigest() == source["document_sha256"]

    wht = load_pack(WHT_PACK)
    assert wht.sources["eg-income-tax-law-91-2005"]["url"] == url, (
        "نفس المصدر بيتكتب برابط واحد في الحزمتين"
    )


def test_the_accounting_release_is_a_new_version_with_its_ledger_row() -> None:
    """DF-77: الإصلاح إصدار 2026.3.1، و2026.3.0 محفوظ ومربوط في السجل."""
    raw = json.loads(ACCOUNTING_PACK.read_text(encoding="utf-8"))
    assert raw["version"] == "2026.3.1"
    assert (ROOT / "config/packs/accounting-eg-2026.3.0.json").is_file()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    old = next(
        row for row in ledger if row["pack_id"] == "accounting-eg" and row["version"] == "2026.3.0"
    )
    assert old["superseded_by"] == "2026.3.1"


# ------------------------------------------------------------------ provenance


def test_a_computed_figure_names_a_source_file_that_is_on_disk() -> None:
    """كل ناتج محسوب بيشاور على مستند مخزّن، وبصمته هي بصمة الملف."""
    for case_id, values in (
        ("real_estate", {"amount": "1000000", "day": DAY.isoformat()}),
        ("vat_invoice", {"value": "10000", "day": DAY.isoformat()}),
        ("natural_person", {"income": "500000", "period_end": "2026-12-31"}),
    ):
        outcome = compute_case(case_id, values)
        stored = ROOT / outcome.source.path
        assert stored.is_file(), f"{case_id}: {outcome.source.path} مش على القرص"
        assert hashlib.sha256(stored.read_bytes()).hexdigest() == outcome.source.sha256


def test_a_provisional_rate_is_labelled_and_not_hidden() -> None:
    """النسبة اللي ماقابلتش النص الرسمي بتفضل معلّمة على الناتج."""
    outcome = compute_case("wht_services", {"amount": "1000", "day": DAY.isoformat()})
    assert outcome.status == PROVISIONAL
    assert "مؤقتة" in outcome.status_ar
    assert any("مش متحققة" in note for note in outcome.notes_ar)


def _unused(value: Any) -> Any:  # pragma: no cover - keeps the import honest
    return value


def test_an_amount_under_the_threshold_says_so_in_numbers() -> None:
    """صفر من غير سبب بيبان عطل: 190.27 تحت حد 300.00 لازم يتقال بالنص.

    wht_services بـ190.271 كان بيطلع «محسوب» وضريبة 0.00، والملاحظة اللي
    معاه عامة عن الحد ومش بتقول إن المبلغ ده تحت الحد. القارئ مش عارف إذا
    الصفر صح ولا البرنامج مالقاش حاجة.
    """
    from omni.fiscal.taxcase import compute_case  # noqa: PLC0415 - الحالة هي الموضوع

    outcome = compute_case("wht_services", {"amount": "190.271", "day": "2026-06-01"})
    assert outcome.tax == 0
    reason = [note for note in outcome.notes_ar if "أقل من حد المادة" in note]
    assert reason, outcome.notes_ar
    assert "190.27" in reason[0]
    assert "300.00" in reason[0]


def test_the_printed_base_times_the_rate_is_the_printed_tax() -> None:
    """الورق لازم يثبت نفسه: الأساس المطبوع × النسبة = الضريبة المطبوعة.

    قبل القرار ده، 22 حالة من 1,366 كان فيها فرق قرش: المدخل 2,869.497 كان
    بيتحسب عليه 3% قبل التقريب (86.085 → 86.08) والورق بيطبع الأساس 2,869.50
    (× 3% = 86.09). المبالغ بتقيّد لخانتين عند المدخل، فالحساب كله على المبلغ
    اللي على الورق (DEC-02).
    """
    from decimal import ROUND_HALF_UP, Decimal  # noqa: PLC0415

    from omni.fiscal.taxcase import compute_case  # noqa: PLC0415

    # مولّد بذرة ثابتة: نفس الحالات على كل رن، وفشل بيتكرر بنفس الأرقام.
    random = Random(20261213)  # noqa: S311 - بذرة ثابتة لاختبار حسابي، مش سر
    checked = 0
    for _ in range(120):
        amount = f"{random.randint(301000, 900000) / 1000:.3f}"
        outcome = compute_case("wht_services", {"amount": amount, "day": "2026-06-01"})
        if outcome.tax is None or outcome.tax == 0:
            continue
        checked += 1
        assert outcome.base == Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        assert (outcome.base * outcome.rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ) == outcome.tax, (amount, outcome.base, outcome.rate, outcome.tax)
    assert checked > 100, "the sweep did not reach the amounts this test is about"


# ------------------------------------------------ the corrigendum, by the letter
def test_no_active_income_rule_cites_article_43_for_the_disposal() -> None:
    """الاستدراك الرسمي بيصحح رقم المادة من 43 لـ«مادة (42)».

    الاستدراك (الوقائع المصرية العدد 32 مكرر، 2026-08-08، صفحة 8) في صف «مادة
    (43)»: «رقم المادة خطأ» والصواب «مادة (42)»، وفي نفس الصف «العقارات العينية»
    تصحيحها «العقارات المبنية». نص 91 لسنة 2005 بالإنجليزية يحمل النسبة 2.5% في
    Article 42، وArticle 43 للإعفاءات.
    """
    text = INCOME_PACK.read_text(encoding="utf-8")
    assert "المادة 43" not in text
    assert text.count("المادة 42") >= 7
    raw = json.loads(text)
    corrigendum = next(s for s in raw["sources"] if s["id"] == "eg-income-151-2026-corrigendum")
    assert "مادة (42)" in corrigendum["citation"]
    assert "رقم المادة خطأ" in corrigendum["citation"]
    stored = ROOT / corrigendum["local_file"]
    assert stored.is_file()
    assert hashlib.sha256(stored.read_bytes()).hexdigest() == corrigendum["document_sha256"]


def test_every_bracket_slice_cites_the_article_it_came_from() -> None:
    """22 شريحة في جدول المادة 8 كانت أرقام بلا إسناد جوّه الحزمة."""
    raw = json.loads((ROOT / "src/omni/fiscal/data/eg-income-91-2005.json").read_text("utf-8"))
    sources = {source["id"]: source for source in raw["sources"]}
    counted = 0
    for schedule in raw["natural_person"]["schedules"]:
        for one in schedule["slices"]:
            assert one["source_id"] in sources, one
            assert one["citation"], one
            assert one["source_sha256"] == sources[one["source_id"]]["document_sha256"], one
            assert one["verified"] is True, one
            counted += 1
    assert counted == 22


def test_the_sixth_exclusion_names_the_base_it_excludes_from() -> None:
    """نص الحالة السادسة استبعاد من وعاء أرباح الأشخاص الاعتبارية، مش من التوزيعات.

    المادة 56 مكررًا فيها فقرتين: واحدة بتستبعد التوزيع ومقابله من تكلفة من وعاء
    أرباح الأشخاص الاعتبارية (الكتاب الثالث)، وتانية بتستبعد التوزيع من وعاء
    ضريبة التوزيعات. الحالة كانت مسمّاة بالتانية ومقتبسة الأولى.
    """
    pack = load_pack(INCOME_PACK)
    base = incometax.exclusions(pack, applies_to="corporate_profit_tax")
    assert "resident_intercompany_dividend_base" in base
    assert (
        "وعاء الضريبة على أرباح الأشخاص الاعتبارية"
        in base["resident_intercompany_dividend_base"]["quoted_ar"]
    )
    dividend = incometax.exclusions(pack, applies_to="dividend_tax")
    entry = dividend["resident_intercompany_dividend"]
    assert "من وعاء ضريبة التوزيعات" in entry["quoted_ar"]
    assert "الكتاب الثالث" not in entry["quoted_ar"]


# ------------------------------------------------ the report tells the truth
def _outcome(case_id: str, **values: str) -> Any:
    definition = taxcase.case(case_id)
    inputs = {spec.key: spec.default for spec in definition.inputs if spec.default}
    inputs.update(values)
    return compute_case(case_id, inputs)


def test_an_approved_pack_gets_no_unreviewed_banner(tmp_path: Path) -> None:
    """اللافتة «غير معتمد» كانت بتتحط على طول، حتى على حزمة موقّعة."""
    from dataclasses import replace  # noqa: PLC0415 - inside the test on purpose

    from omni.reporting.tax_report import build_tax_report  # noqa: PLC0415

    outcome = _outcome("vat_invoice", value="10000", day=DAY.isoformat())
    approved = replace(outcome, pack_approved=True)
    unreviewed = replace(outcome, pack_approved=False)
    for value, flag_expected in ((approved, False), (unreviewed, True)):
        built = build_tax_report(
            value, {"value": "10000", "day": DAY.isoformat()}, out=tmp_path / "r.docx", root=ROOT
        )
        assert bool(built.report.approval_flag) is flag_expected
        if flag_expected:
            assert value.pack in built.report.approval_flag


def test_a_bad_amount_is_an_arabic_message_and_not_a_traceback(tmp_path: Path) -> None:
    """`--amount abc` كان بيرمي MoneyError (وارث ValueError) بره الـtry."""
    from typer.testing import CliRunner  # noqa: PLC0415 - inside the test on purpose

    from omni.cli.main import app  # noqa: PLC0415

    runner = CliRunner()
    for command in ("compute", "export"):
        arguments = [
            "tax",
            command,
            "--case",
            "vat_invoice",
            "--amount",
            "abc",
            "--day",
            "2026-12-12",
        ]
        if command == "export":
            arguments += ["--out", str(tmp_path / "r.docx")]
        result = runner.invoke(app, arguments)
        assert result.exit_code == 2, (command, result.exit_code, result.output)
        assert "Traceback" not in result.output, command
        assert "المبلغ مش رقم" in result.output, (command, result.output)
        assert "is not a number" not in result.output, (command, result.output)


def test_an_excluded_case_says_it_inside_the_table_not_only_above_it(tmp_path: Path) -> None:
    """جدول «الحساب» كان بيطبع الأساس وبس: اللي بيقرا الجدول يفهمها صفر."""
    from omni.reporting.model import Table  # noqa: PLC0415 - inside the test on purpose
    from omni.reporting.tax_report import build_tax_report  # noqa: PLC0415

    outcome = _outcome("real_estate", amount="1000000", day=DAY.isoformat(), disposal="forced_sale")
    assert outcome.status == NOT_COMPUTED
    built = build_tax_report(
        outcome,
        {"amount": "1000000", "day": DAY.isoformat(), "disposal": "forced_sale"},
        out=tmp_path / "r.docx",
        root=ROOT,
    )
    tables = [
        block
        for section in built.report.sections
        for block in section.blocks
        if isinstance(block, Table)
    ]
    rows = [(str(label), str(value)) for table_block in tables for label, value in table_block.rows]
    assert any(label == "الحالة" and "مش محسوب" in value for label, value in rows), rows


def test_an_unsupported_extension_lists_every_format_that_works(tmp_path: Path) -> None:
    """رسالة الامتداد كانت بتذكر .docx/.pdf/.html وتنسى .xlsx اللي شغال فعلًا."""
    from typer.testing import CliRunner  # noqa: PLC0415 - inside the test on purpose

    from omni.cli.main import app  # noqa: PLC0415

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "tax",
            "export",
            "--case",
            "vat_invoice",
            "--amount",
            "10000",
            "--day",
            "2026-12-12",
            "--out",
            str(tmp_path / "r.txt"),
        ],
    )
    assert result.exit_code == 2, result.output
    assert ".xlsx" in result.output
    assert ".docx" in result.output


def test_a_land_choice_is_a_declared_kind_and_answers_with_its_reason() -> None:
    """«الأرض» قيمة معلنة في الحزمة (`non_depreciable`)، والرد سبب مش صفر."""
    definition = taxcase.case("tax_depreciation")
    kind = next(spec for spec in definition.inputs if spec.key == "kind")
    assert "land" in [choice.key for choice in kind.choices]
    outcome = compute_case("tax_depreciation", {"kind": "land", "base": "120000"})
    assert outcome.status == NOT_COMPUTED
    assert outcome.tax is None
    assert any("المادة 25" in note for note in outcome.notes_ar)


def test_a_choice_outside_the_declared_list_is_an_input_error() -> None:
    """قيمة برّه القايمة المعلنة خطأ إدخال عربي وخروج 2، مش «مش محسوب»."""
    from typer.testing import CliRunner  # noqa: PLC0415 - inside the test on purpose

    from omni.cli.main import app  # noqa: PLC0415

    with pytest.raises(taxcase.TaxCaseError):
        compute_case("tax_depreciation", {"kind": "nope", "base": "120000"})
    result = CliRunner().invoke(
        app,
        [
            "tax",
            "compute",
            "--case",
            "tax_depreciation",
            "--amount",
            "120000",
            "--set",
            "kind=nope",
        ],
    )
    assert result.exit_code == 2, result.output
    assert "مش من الاختيارات" in result.output, result.output
    assert "Traceback" not in result.output


def test_the_screen_and_the_paper_show_a_rate_the_same_way() -> None:
    """الشاشة كانت «2.5%» والملف «2.50 %» لنفس النسبة."""
    from omni.format.numbers import number_text  # noqa: PLC0415 - inside the test on purpose
    from omni.reporting.numbers import report_number  # noqa: PLC0415

    outcome = _outcome("vat_invoice", value="10000", day=DAY.isoformat())
    shown = outcome.row()["rate"]
    assert shown == number_text(Decimal("14"), "percent")
    assert shown == "14.0%"
    printed = report_number(Decimal("14.0"), "%", places=1)
    assert printed == shown


def test_a_tax_that_rounds_to_zero_says_it_is_rounded() -> None:
    """0.01 × 2.5% = 0.00025 جنيه، وكان بيتطبع «0.00» بحالة «محسوب» كأنه صفر."""
    outcome = _outcome("real_estate", amount="0.01", day=DAY.isoformat(), disposal="sale")
    assert outcome.status == taxcase.COMPUTED
    assert outcome.tax == Decimal("0.00")
    assert any("نصف قرش" in note for note in outcome.notes_ar), outcome.notes_ar
    big = _outcome("real_estate", amount="1000000", day=DAY.isoformat(), disposal="sale")
    assert big.tax == Decimal("25000.00")
    assert not any("نصف قرش" in note for note in big.notes_ar)


def test_the_input_file_is_named_on_the_paper_not_by_its_internal_id(tmp_path: Path) -> None:
    """ملحق المصادر كان بيكتب «tax-request» — معرّف داخلي مش اسم يفهمه القارئ."""
    from omni.reporting.tax_report import REQUEST_ID, build_tax_report  # noqa: PLC0415

    outcome = _outcome("vat_invoice", value="10000", day=DAY.isoformat())
    built = build_tax_report(
        outcome, {"value": "10000", "day": DAY.isoformat()}, out=tmp_path / "r.docx", root=ROOT
    )
    request = next(ref for ref in built.report.sources() if ref.source_id == REQUEST_ID)
    assert request.title.strip()
    assert "المدخلات" in request.title


def test_an_excluded_case_still_lists_the_source_its_text_quotes(tmp_path: Path) -> None:
    """ملحق المصادر كان بيتبنى من خلايا الأرقام، فالحالة المستبعدة (بلا أرقام) تطلع ناقصة."""
    from omni.reporting.tax_report import build_tax_report  # noqa: PLC0415

    outcome = _outcome("real_estate", amount="1000000", day=DAY.isoformat(), disposal="forced_sale")
    assert outcome.status == NOT_COMPUTED
    built = build_tax_report(
        outcome,
        {"amount": "1000000", "day": DAY.isoformat(), "disposal": "forced_sale"},
        out=tmp_path / "r.docx",
        root=ROOT,
    )
    ids = {ref.source_id for ref in built.report.sources()}
    assert outcome.source.source_id in ids, ids
    assert "tax-request" in ids, ids


def test_the_provisional_reason_names_the_right_document_for_each_rate() -> None:
    """سبب الـprovisional كان بيقول إن التسعة كلهم من مسح p2 — مش صحيح."""
    import json as _json  # noqa: PLC0415 - inside the test on purpose

    raw = _json.loads((ROOT / "config/packs/eg-wht-2026.json").read_text(encoding="utf-8"))
    rules = raw["withholding_rules"]
    from_p1 = [rule for rule in rules if rule["source_id"] == "eg-mof-405-2018-p1"]
    from_p2 = [rule for rule in rules if rule["source_id"] == "eg-mof-405-2018-p2"]
    assert (len(from_p1), len(from_p2)) == (2, 6), (len(from_p1), len(from_p2))
    professions = next(
        rate for rate in raw["rates"] if rate["kind"] == "non_commercial_professions"
    )
    assert professions["source_id"] == "eg-income-tax-law-91-2005"
    source = next(item for item in raw["sources"] if item["id"] == "eg-income-tax-law-91-2005")
    assert source["local_file"].endswith("-en.pdf")


def test_an_unknown_case_is_an_arabic_message_and_not_a_crash(tmp_path: Path) -> None:
    """`--case <اسم غلط>` كان بيرمي `UnboundLocalError` لأن `definition` جوه try."""
    from typer.testing import CliRunner  # noqa: PLC0415 - inside the test on purpose

    from omni.cli.main import app  # noqa: PLC0415

    runner = CliRunner()
    for command in ("compute", "export"):
        arguments = ["tax", command, "--case", "nope", "--amount", "100"]
        if command == "export":
            arguments += ["--out", str(tmp_path / "r.docx")]
        result = runner.invoke(app, arguments)
        assert result.exit_code == 2, (command, result.exit_code, result.output)
        assert "Traceback" not in result.output, command
        assert "UnboundLocalError" not in result.output, command
        assert "مفيش بند ضريبي بالاسم ده" in result.output, (command, result.output)


def test_a_malformed_set_pair_is_arabic_with_no_typer_prefix() -> None:
    """`--set bad` كان بيطلع «Invalid value:» وسطور استخدام إنجليزي حوالين العربي."""
    from typer.testing import CliRunner  # noqa: PLC0415 - inside the test on purpose

    from omni.cli.main import app  # noqa: PLC0415

    result = CliRunner().invoke(
        app,
        [
            "tax",
            "compute",
            "--case",
            "vat_invoice",
            "--amount",
            "10000",
            "--day",
            "2026-12-12",
            "--set",
            "bad",
        ],
    )
    assert result.exit_code == 2, result.output
    assert "Invalid value" not in result.output, result.output
    assert "Usage:" not in result.output, result.output
    assert "مفتاح=قيمة" in result.output, result.output
