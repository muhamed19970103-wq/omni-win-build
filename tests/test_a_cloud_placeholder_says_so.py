"""ملف سحابي مش منزّل بالكامل: الرسالة بتقول السبب، مش «محمي أو تالف».

محمد على ويندوز ومجلداته متزامنة مع OneDrive، واسم الملف فيه «(1)» — أثر تنزيل
متكرر. الملف في الحالة دي placeholder: الاسم والحجم على القرص والبايتات على
السحابة، وأول قراية بترمي. الرسالة القديمة كانت بتقول «محمي بكلمة سر أو تالف».
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from omni.core.cloud_files import is_cloud_placeholder
from omni.extract.pdf import open_document
from omni.format.reasons import ARABIC_BY_CODE


def test_a_normal_file_is_not_a_placeholder(tmp_path: Path) -> None:
    """ملف عادي مش placeholder — الحالة الافتراضية."""
    plain = tmp_path / "plain.pdf"
    plain.write_bytes(b"%PDF-1.4\n")
    assert is_cloud_placeholder(plain) is False


def test_the_message_for_a_placeholder_is_arabic_and_actionable() -> None:
    """الجملة عربية، وفيها الخطوة اللي المستخدم يعملها."""
    sentence = ARABIC_BY_CODE["OMNI-EXT-038"]
    assert "سحابي" in sentence
    assert "نزّله" in sentence or "نزّله على الجهاز" in sentence


def test_a_missing_file_is_not_reported_as_a_placeholder(tmp_path: Path) -> None:
    """ملف مش موجود: الرسالة تفضل «الملف مش موجود»، مش «سحابي»."""
    from omni.extract.pdf import PdfError  # noqa: PLC0415

    with pytest.raises(PdfError) as caught:
        open_document(tmp_path / "ghost.pdf")
    assert getattr(caught.value, "code", "") == "OMNI-EXT-011"


@pytest.mark.skipif(os.name != "nt", reason="attributes بتاعة ويندوز")
def test_an_offline_attribute_is_seen_as_a_placeholder(tmp_path: Path) -> None:
    """لما ويندوز يحطّ OFFLINE على الملف، البرنامج بيعرف إنه placeholder."""
    import ctypes  # noqa: PLC0415

    target = tmp_path / "كشف حساب (1).pdf"
    target.write_bytes(b"%PDF-1.4\n")
    assert is_cloud_placeholder(target) is False
    ctypes.windll.kernel32.SetFileAttributesW(str(target), 0x1000)  # OFFLINE
    try:
        assert is_cloud_placeholder(target) is True
    finally:
        ctypes.windll.kernel32.SetFileAttributesW(str(target), 0x80)  # NORMAL
    assert is_cloud_placeholder(target) is False
