"""حارس الذاكرة نفسه: بيعدّي على مكنة كفاية، وبيتخطّى على مكنة صغيرة."""

from __future__ import annotations

from tests.memory_guard import FLOOR_BYTES, available_bytes, guard, required_bytes

GIB = 1024 * 1024 * 1024


def test_a_machine_with_enough_memory_gets_no_reason() -> None:
    """على مكنة رامها كفاية، الحارس مابيمنعش التست."""
    need = required_bytes(10_000_000, 2)
    assert guard(rows=10_000_000, columns=2, available=need * 4) == ""


def test_a_small_machine_gets_a_reason_with_the_numbers() -> None:
    """على مكنة صغيرة، السبب بيقول المتاح والمطلوب والحجم — مش skip صامت."""
    reason = guard(rows=10_000_000, columns=2, available=100 * 1024 * 1024)
    assert reason
    assert "100 ميجا" in reason
    assert "10,000,000" in reason
    assert "OOM" in reason


def test_the_estimate_grows_with_the_table() -> None:
    """التقدير مش رقم ثابت: بيزيد مع الصفوف والأعمدة."""
    assert required_bytes(1_000_000, 2) < required_bytes(10_000_000, 2)
    assert required_bytes(1_000_000, 2) < required_bytes(1_000_000, 4)
    assert required_bytes(1, 1) >= FLOOR_BYTES


def test_the_real_reading_is_a_positive_number_on_this_platform() -> None:
    """القراءة الحقيقية على المنصة دي رقم موجب، مش صفر."""
    assert available_bytes() > 0
