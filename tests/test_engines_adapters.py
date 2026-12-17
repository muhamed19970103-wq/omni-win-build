"""المُهايئات: كل محرك بيشتغل على جدول حقيقي، وبيقول لما الجدول مش كفاية."""

from __future__ import annotations

import pytest

from omni.engines import EngineError, adapter, run_engine
from omni.engines.adapters import status_cards


def test_the_pii_engine_finds_personal_data_in_a_table() -> None:
    """الفحص بيلاقي إيميل وتليفون في عمود نصي وبيقول مكانهم."""
    columns = ("العميل", "المبلغ")
    rows = (("أحمد · ahmed@example.com", 100), ("سارة · 01012345678", 200), ("محمد", 300))
    result = run_engine("pii", columns, rows)
    assert result.engine == "security.pii"
    kinds = {row[2] for row in result.rows}
    assert "email" in kinds or "eg_phone" in kinds, result.rows
    assert all(row[1] == "العميل" for row in result.rows), result.rows


def test_the_pii_engine_never_shows_the_raw_value() -> None:
    """المعاينة مخفية: الإيميل الكامل مش بيظهر في النتيجة."""
    result = run_engine("pii", ("العميل",), (("ahmed@example.com",),))
    assert result.rows, "الفحص مالقاش الإيميل أصلًا"
    for row in result.rows:
        assert "ahmed@example.com" not in row[3], row


def test_a_table_without_text_says_why_it_cannot_run() -> None:
    """جدول أرقام بس: رسالة بالعربي، مش نتيجة فاضية كدليل نجاح."""
    with pytest.raises(EngineError) as raised:
        run_engine("pii", ("المبلغ", "الكمية"), ((100, 2), (200, 3)))
    assert "عمود نصي" in str(raised.value)


def test_an_unknown_engine_names_what_is_available() -> None:
    with pytest.raises(EngineError) as raised:
        run_engine("nope", ("أ",), (("ب",),))
    assert "pii" in str(raised.value)


def test_the_spc_engine_reports_a_point_outside_the_control_limits() -> None:
    """سلسلة فيها نقطة شاردة: قاعدة الضبط بتلتقطها وبتقول رقم الصف."""
    values = [10, 10.2, 9.8, 10.1, 9.9, 10.0, 10.3, 9.7, 10.1, 9.9, 16.0]
    columns = ("القياس",)
    rows = tuple((value,) for value in values)
    result = run_engine("spc", columns, rows)
    assert result.engine == "engineering.spc"
    assert result.rows, "النقطة الشاردة ما اتلقطتش"
    assert any(row[2] == "11" for row in result.rows), result.rows


def test_the_spc_engine_refuses_a_short_series() -> None:
    """أقل من ٨ نقاط: سبب واضح، مش نمط مخترع."""
    with pytest.raises(EngineError) as raised:
        run_engine("spc", ("القياس",), ((1,), (2,), (3,)))
    assert "نقاط" in str(raised.value)


def test_the_kpi_engine_uses_named_inputs_and_names_what_is_missing() -> None:
    """Revenue وcogs موجودين: النسبة بتتحسب. وغيرهم بيظهر ناقص بالاسم."""
    columns = ("revenue", "cogs")
    rows = ((1000, 600), (2000, 1200))
    result = run_engine("kpi", columns, rows)
    gross = next(row for row in result.rows if row[0] == "gross_margin")
    assert gross[2] == "0.4000", gross
    missing = next(row for row in result.rows if row[0] == "current_ratio")
    assert missing[2] == "—", missing
    assert "ناقص:" in missing[3], missing


def test_the_kpi_engine_never_guesses_columns() -> None:
    """أعمدة بأسماء عربية عادية: المحرك بيقول مش عارف، مش بيخمّن تطابق."""
    with pytest.raises(EngineError) as raised:
        run_engine("kpi", ("الإيراد", "التكلفة"), ((1000, 600),))
    assert "revenue" in str(raised.value)


def test_the_baseline_engine_gives_the_number_a_model_has_to_beat() -> None:
    """خط الأساس = المتوسط، والخطأ = متوسط الفرق المطلق."""
    result = run_engine("baseline", ("القياس",), ((10,), (20,), (30,)))
    row = result.rows[0]
    assert row[1] == "3", row
    assert row[2] == "20.0000", row
    assert row[3] == "6.6667", row


def test_the_baseline_engine_refuses_two_values() -> None:
    with pytest.raises(EngineError) as raised:
        run_engine("baseline", ("القياس",), ((1,), (2,)))
    assert "قيم" in str(raised.value)


def test_status_cards_say_a_pack_is_not_wired_and_list_its_real_functions() -> None:
    """كروت الحالة بتقول الحقيقة: الباك مش موصول، ووظايفه موجودة في الكود."""
    cards = {card.engine: card for card in status_cards()}
    # `bank` خرج من الكروت بعد ما بقى له مسار «حمّل كشف» شغال.
    assert set(cards) == {"batch", "service", "notebook"}
    for key, card in cards.items():
        assert "مش موصول" in card.title, key
        assert card.rows, key
        assert all(state.startswith("متاحة في الكود") for _, state in card.rows), key


def test_every_adapter_declares_what_it_needs() -> None:
    """كل مُهايئ بيقول محتاجه من الجدول قبل ما يشتغل."""
    for key in ("pii", "spc", "kpi", "baseline"):
        entry = adapter(key)
        assert entry.needs.strip(), key
        assert entry.pack.startswith("omni."), key
