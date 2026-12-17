"""DF-141: مصنف صغير بيعلن عضوًا بيفك لكبير بيتترفض قبل فك أي بايت.

القياس اللي سجّل العيب: xlsx حجمه ١٥٠ كيلوبايت بيفك لـ١٥٧ ميجا — المعاينة قبلته
وزادت الذاكرة ٣٨٤ ميجا، والتحميل وصل ١.٢٥ جيجا وفشل بـ`MemoryError`، ونفس الملف
كـdocx كان بيترفض فورًا بـ`OMNI-RDR-015` لأن `readers/bounds.py` مكانش على مسار
المصنفات. الحارس موجود في الكود دلوقتي على المسارين (المعاينة وقارئ المصنف)،
والتست ده هو اللي بيثبت إنه شغّال على الاتنين.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from omni.core.exceptions import OmniError
from omni.imports.service import ImportRequest, preview
from omni.ingest.readers import read_workbook

#: عضو واحد بيفك لـ١٦ ميجا من نص صفري: بضغطه بيبقى كام كيلوبايت، والنسبة
#: (أكبر من ١٠٠ ضعف وفوق أرضية الـ٨ ميجا) هي شكل القنبلة بالظبط.
BOMB_BYTES = 16 * 1024 * 1024


def _bomb(path: Path) -> Path:
    """مصنف صغير على القرص، ضخم لو اتفك."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/worksheets/sheet1.xml", b"\0" * BOMB_BYTES)
    return path


def test_the_workbook_reader_refuses_it_before_it_expands(tmp_path: Path) -> None:
    path = _bomb(tmp_path / "bomb.xlsx")
    assert path.stat().st_size < 200_000, "الملف المفروض يبقى صغير على القرص"
    with pytest.raises(OmniError) as caught:
        read_workbook(path)
    assert caught.value.code == "OMNI-ING-047", caught.value.code


def test_the_preview_refuses_the_same_workbook(tmp_path: Path) -> None:
    """المعاينة كمان: الرفض بيحصل بالحارس نفسه قبل أي فك.

    المعاينة بتلفّ خطأ القارئ في رسالة عربية واحدة (`OMNI-IO-010`)، فالسبب
    الأصلي بيتقرا من الـ`detail` في الـcontext — وهو اللي بيقول إن الحارس هو
    اللي رفض، مش إن الملف «تالف».
    """
    path = _bomb(tmp_path / "bomb.xlsx")
    with pytest.raises(OmniError) as caught:
        preview(ImportRequest(path, "src"))
    context = getattr(caught.value, "context", {}) or {}
    detail = str(context.get("detail", ""))
    assert "OMNI-ING-047" in detail, detail
    assert "expanded" in detail, detail


def test_without_the_guard_the_same_file_is_refused_for_something_else(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """تجربة عكسية: التست بيقيس الحارس نفسه، مش أي رفض.

    لو شيلنا `expansion_problem` (الحارس)، نفس الملف بيرجع يترفض لسبب تاني
    (`OMNI-ING-041`: مش مصنف مقروء) — يعني الكود اللي فوق فعلاً بيقيس الحارس.
    """
    from omni.readers import bounds

    monkeypatch.setattr(bounds, "expansion_problem", lambda _info: None)
    path = _bomb(tmp_path / "bomb.xlsx")
    with pytest.raises(OmniError) as caught:
        read_workbook(path)
    assert caught.value.code != "OMNI-ING-047", "الحارس اتشال والكود لسه بيرفض بيه"
