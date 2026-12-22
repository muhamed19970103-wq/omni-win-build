"""ملف سحابي مش منزّل بالكامل: الحالة اللي بتخلّي قراية سليمة تفشل.

OneDrive (وDropbox وiCloud) بيخلّي الملف placeholder: الاسم والحجم موجودين على
القرص، والبايتات على السحابة. أول قراية بتحاول تنزّله؛ ولو الجهاز مش متصل أو
التنزيل ما تمّش، القراية بترمي — والبرنامج كان بيقول «محمي أو تالف» على ملف
سليم. الدالة هنا بتقرا الـattributes بتاعة ويندوز، ومفيش أي حاجة تانية: مفيش
نداء شبكة ولا محاولة تنزيل.
"""

from __future__ import annotations

import os
from pathlib import Path

#: من `winnt.h`: الملف موجود بالاسم بس، ومحتاجه يتنزّل قبل ما يتقرا.
FILE_ATTRIBUTE_OFFLINE = 0x00001000
FILE_ATTRIBUTE_RECALL_ON_OPEN = 0x00040000
FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS = 0x00400000

#: أي واحدة من دول معناها: البايتات مش مضمون إنها على الجهاز.
PLACEHOLDER_ATTRIBUTES = (
    FILE_ATTRIBUTE_OFFLINE | FILE_ATTRIBUTE_RECALL_ON_OPEN | FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS
)


def is_cloud_placeholder(path: str | Path) -> bool:
    """هل الملف placeholder سحابي (مش منزّل بالكامل)؟.

    على غير ويندوز الإجابة False: الحالات دي مش موجودة بالشكل ده.
    """
    if os.name != "nt":
        return False
    try:
        attributes = Path(path).stat().st_file_attributes  # type: ignore[attr-defined]
    except (OSError, AttributeError):
        return False
    return bool(attributes & PLACEHOLDER_ATTRIBUTES)
