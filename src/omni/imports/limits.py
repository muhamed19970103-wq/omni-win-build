"""سقف واحد لحجم أي ملف بيتبني عليه استيراد، لكل الصيغ.

DF-149 (١٢ ديسمبر ٢٠٢٦): الحجم كان بيتفحص في JSON (٦٤ ميجا) وPDF (١٢٨ ميجا) بس.
ملف CSV أو XML أو صورة بلا سقف بيوصل للرام قبل أي رفض، والفشل بيطلع بعدها كرسالة
«تالف» — يعني المستخدم بيتقاله إن ملفه باظ، مش إنه أكبر من اللي البرنامج بيقراه.

السقف ده بيتفحص بـ`stat` قبل أي قراءة، فالرفض فوري ومش بيكلّف ذاكرة.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from omni.branding.catalog import t
from omni.core.exceptions import OmniValueError
from omni.format.numbers import number_text

#: أكبر ملف استيراد بيتقبل. ٥١٢ ميجا: المصنف بيتقرا في الرام أكتر من مرة، ولابتوب
#: ٨ جيجا بيقف على ملف بحجم ده قبل ما يوصل لنص الذاكرة. الرقم ده قرار هندسي قابل
#: للتغيير في مكان واحد — ومسجّل في DF-149 كي ما يتغيّرش بالغلط.
INPUT_MAX_BYTES: Final[int] = 512 * 1024 * 1024

#: كود الخطأ: نفس عائلة القراءة، ورقم جديد مش مستخدم.
TOO_BIG_CODE: Final[str] = "OMNI-RDR-046"


def megabytes(size: int) -> str:
    """الحجم بالميجا برقم واحد بعد الفاصلة، للرسالة اللي القارئ بيشوفها.

    الصيغة من `number_text` (الوحدة الوحيدة لصيغة الأرقام) مش من سطر بيلزق
    فاصلة آلاف بإيده — `tests/test_format_numbers.py` بيمنع ده.
    """
    return number_text(size / (1024 * 1024), "number", places=1, grouped=False)


def check_input_size(path: str | Path, *, limit: int = INPUT_MAX_BYTES) -> None:
    """ارفض الملف قبل قراءته لو أكبر من السقف، وقل السبب والحجم والحد."""
    target = Path(path)
    try:
        size = target.stat().st_size
    except OSError:
        return  # ملف مش موجود أو مش مقروء: المسار ده بيقول السبب بنفسه بعدين
    if size <= limit:
        return
    raise OmniValueError(
        t(
            "import.limit.too_big",
            name=target.name,
            size=megabytes(size),
            limit=megabytes(limit),
        ),
        code=TOO_BIG_CODE,
        context={"path": str(target), "size": size, "limit": limit},
    )
