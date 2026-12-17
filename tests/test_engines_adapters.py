"""المُهايئات: كل محرك بيشتغل على جدول حقيقي، وبيقول لما الجدول مش كفاية."""

from __future__ import annotations

import pytest

from omni.engines import EngineError, adapter, run


def test_the_pii_engine_finds_personal_data_in_a_table() -> None:
    """الفحص بيلاقي إيميل وتليفون في عمود نصي وبيقول مكانهم."""
    columns = ("العميل", "المبلغ")
    rows = (("أحمد · ahmed@example.com", 100), ("سارة · 01012345678", 200), ("محمد", 300))
    result = run("pii", columns, rows)
    assert result.engine == "security.pii"
    kinds = {row[2] for row in result.rows}
    assert "email" in kinds or "eg_phone" in kinds, result.rows
    assert all(row[1] == "العميل" for row in result.rows), result.rows


def test_the_pii_engine_never_shows_the_raw_value() -> None:
    """المعاينة مخفية: الإيميل الكامل مش بيظهر في النتيجة."""
    result = run("pii", ("العميل",), (("ahmed@example.com",),))
    assert result.rows, "الفحص مالقاش الإيميل أصلًا"
    for row in result.rows:
        assert "ahmed@example.com" not in row[3], row


def test_a_table_without_text_says_why_it_cannot_run() -> None:
    """جدول أرقام بس: رسالة بالعربي، مش نتيجة فاضية كدليل نجاح."""
    with pytest.raises(EngineError) as raised:
        run("pii", ("المبلغ", "الكمية"), ((100, 2), (200, 3)))
    assert "عمود نصي" in str(raised.value)


def test_an_unknown_engine_names_what_is_available() -> None:
    with pytest.raises(EngineError) as raised:
        run("nope", ("أ",), (("ب",),))
    assert "pii" in str(raised.value)


def test_every_adapter_declares_what_it_needs() -> None:
    """كل مُهايئ بيقول محتاجه من الجدول قبل ما يشتغل."""
    for key in ("pii",):
        entry = adapter(key)
        assert entry.needs.strip(), key
        assert entry.pack.startswith("omni."), key
