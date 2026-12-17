r"""يولّد `docs/legal/THIRD-PARTY-NOTICES.txt` من الحزم المثبتة — مش مكتوب بإيد.

DF-102: البرنامج بيشحن عشرات الحزم (pyarrow وopencv وnumpy وpandas وTesseract
وغيرهم) وكل واحدة منها بتطلب إن نص ترخيصها يسافر معاها. الملف ده بيتولّد من
`packaging/requirements-win-build.txt` (المجموعة اللي بتشحن فعلًا) + نصوص
التراخيص اللي جوه كل حزمة مثبّتة.

DF-101: Qt/PySide6 وpython-bidi تحت LGPL، والـLGPL بتطلب تلاتة: الإشعار، ونص
الترخيص كامل، وإن المستخدم يقدر يستبدل المكتبة بنسخة بتاعته. التلاتة مكتوبين
في أول الملف، ونسخة Qt اللي بتشحن (`PySide6\\`) هي اللي بتتستبدل.

    scripts/gen_third_party_notices.py --write   # جدّد الملف

**متى يتشغّل:** على **جهاز البناء** قبل الإصدار، لأن نصوص التراخيص بتتقرا من
الحزم المثبّتة هناك — وهي اللي بتشحن فعلًا. الملف اللي في الشجرة لقطة من جهاز
تطوير، والاختبار بيقيس إنه شايل كل حزم البناء وإن نص LGPL كامل، مش إنه مطابق
بالبايت لجهاز تاني (ده مستحيل: نسخ الحزم بتختلف).
"""

from __future__ import annotations

import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "packaging" / "requirements-win-build.txt"
OUT = ROOT / "docs" / "legal" / "THIRD-PARTY-NOTICES.txt"
LGPL3 = ROOT / "docs" / "legal" / "lgpl-3.0.txt"
GPL3 = ROOT / "docs" / "legal" / "gpl-3.0.txt"

_LICENCE_FILE = re.compile(r"(LICEN[CS]E|COPYING|NOTICE)", re.I)

#: أول الملف: إشعارات LGPL بلغة محمد، وكل جملة فيها سببها.
HEADER = """\
إشعارات تراخيص الأطراف التالتة — OmniAnalyzer
=============================================

الملف ده بيتولّد بسكربت `scripts/gen_third_party_notices.py` من الحزم المثبتة
اللي البرنامج بيشحنها، ومكتوب فيه نص ترخيص كل حزمة زي ما الحزمة نفسها بتشحنه.
مفيش سطر هنا مكتوب بإيد.

ليه الملف ده موجود
------------------
OmniAnalyzer بيستخدم عشرات المكتبات المجانية، وكل واحدة منها بتسمح باستخدامها
في برنامج مدفوع بشرط واحد: إن نص ترخيصها يوصل للمستخدم. الملف ده هو الشرط ده،
وبيتحط في مجلد التثبيت، وشاشة «التراخيص» جوه البرنامج بتقراه من نفس المكان.

Qt / PySide6 — LGPL-3.0
-----------------------
واجهة البرنامج مبنية على Qt عن طريق PySide6، والـQt متوزّعة تحت
GNU Lesser General Public License الإصدار 3 (نصها كامل تحت). الـLGPL بتسمح
ببرنامج مغلق المصدر بثلاث شروط، والتلاتة منفّذين هنا:

1. **الإشعار**: السطور اللي بتقراها دي.
2. **نص الترخيص كامل**: تحت، من غير أي تعديل.
3. **إنك تقدر تستبدل Qt بنسخة تانية**: مكتبات Qt في مجلد التثبيت موجودة في
   مجلد اسمه `PySide6` جنب ملف التشغيل. لو حبيت تستبدلها بنسخة Qt من عندك
   (بنفس الإصدار 6.12 أو متوافق معاه)، استبدل الملفات في المجلد ده وافتح
   البرنامج تاني — البرنامج مش بيتحقق من بصمة المكتبات دي ومش بيرفض تشتغل
   بيها. ده كل اللي مطلوب: مفيش إعادة بناء ولا مفتاح.

python-bidi — LGPL-2.1
----------------------
مكتبة `python-bidi` بتستخدم في ترتيب النص العربي جوه تقارير الـPDF، وهي كمان
تحت LGPL. نفس القاعدة: نص ترخيصها تحت، ومكتبتها (`bidi/`) موجودة في مجلد
التثبيت، وتقدر تستبدلها بنسخة من عندك.

باقي المكتبات
--------------
كل حزمة في قايمة البناء ليها قسم تحت فيه اسمها وإصدارها وترخيصها ونص ترخيصها
زي ما الحزمة بتشحنه. لو حزمة معندهاش ملف ترخيص جوه الحزمة، السطر بيقول كده
وبيتحط ترخيصها من بيانات الحزمة نفسها.
"""


def pins() -> list[tuple[str, str]]:
    """`(اسم, إصدار)` لكل حزمة في مجموعة بناء ويندوز، بترتيب الملف."""
    out: list[tuple[str, str]] = []
    for raw in PINS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#")[0].strip()
        if not line or "==" not in line:
            continue
        name, version = line.split("==")[:2]
        out.append((name.strip(), version.strip()))
    return out


def _licence_expression(dist: metadata.Distribution) -> str:
    """ترخيص الحزمة من بياناتها: License-Expression، وإلا License، وإلا التصنيف."""
    meta = dist.metadata
    for key in ("License-Expression", "License"):
        value = (meta.get(key) or "").strip()
        if value and value.upper() != "UNKNOWN" and len(value) < 200:
            return " ".join(value.split())
    for classifier in meta.get_all("Classifier") or []:
        if classifier.startswith("License ::"):
            return classifier.rsplit("::", 1)[-1].strip()
    return "غير مذكور في بيانات الحزمة"


def _licence_texts(dist: metadata.Distribution) -> list[tuple[str, str]]:
    """نصوص الترخيص اللي جوه الحزمة، بلا تكرار."""
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for entry in dist.files or []:
        if not _LICENCE_FILE.search(entry.name):
            continue
        try:
            text = (dist.locate_file(entry)).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        stripped = text.strip()
        if not stripped or stripped in seen:
            continue
        seen.add(stripped)
        out.append((str(entry), text.rstrip()))
    return out


def section(name: str, version: str) -> str:
    """قسم حزمة واحدة: اسمها وإصدارها وترخيصها ونصوصها."""
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return (
            f"\n{'=' * 78}\n{name}=={version}\n{'=' * 78}\n"
            "الحزمة دي مش مثبّتة على الجهاز اللي ولّد الملف، فمفيش نص ترخيص اتقرا منها.\n"
            "الملف بيتولّد على جهاز البناء اللي فيه مجموعة `requirements-win-build.txt` كاملة.\n"
        )
    expression = _licence_expression(dist)
    lines = [
        "",
        "=" * 78,
        f"{name}=={version}",
        "=" * 78,
        f"الترخيص: {expression}",
    ]
    if dist.version != version:
        lines.append(f"(المثبّت على جهاز توليد الملف: {dist.version} — اللي بيشحن هو {version})")
    lines.append("")
    texts = _licence_texts(dist)
    if not texts:
        if "GPL" in expression.upper() or "LESSER" in expression.upper():
            lines.append(
                "الحزمة دي مش شايحة ملف ترخيص جوّاها، والترخيص فوق مأخوذ من بياناتها "
                "(METADATA). نص الـLGPL والـGPL كامل في آخر الملف ده، وهو اللي بيغطيها."
            )
        else:
            lines.append(
                "الحزمة دي مش شايحة ملف ترخيص جوّاها، والترخيص فوق مأخوذ من بياناتها "
                "(METADATA). لو الترخيص بيطلب نص كامل، نزّله من صفحة الحزمة على PyPI."
            )
    for where, text in texts:
        lines.append(f"--- {where} ---")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def build() -> str:
    """الملف كامل كنص — دالة واحدة، عشان الاختبار يقارنها بالملف اللي في الشجرة."""
    parts = [HEADER.rstrip(), "", "-" * 78, "نصوص تراخيص الحزم", "-" * 78]
    for name, version in pins():
        parts.append(section(name, version))
    parts.append("")
    parts.append("=" * 78)
    parts.append("نص GNU Lesser General Public License الإصدار 3 (كامل)")
    parts.append("=" * 78)
    parts.append(LGPL3.read_text(encoding="utf-8").rstrip())
    parts.append("")
    parts.append("=" * 78)
    parts.append("نص GNU General Public License الإصدار 3 (كامل، والـLGPL-3 بتحيل عليه)")
    parts.append("=" * 78)
    parts.append(GPL3.read_text(encoding="utf-8").rstrip())
    parts.append("")
    return "\n".join(parts)


if __name__ == "__main__":
    text = build()
    if "--write" in sys.argv[1:]:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8")
        print(
            f"wrote {OUT.relative_to(ROOT)} — {len(text.splitlines())} سطر، {len(text.encode())} بايت"
        )
        raise SystemExit(0)
    print(f"{len(text.splitlines())} سطر، {len(text.encode())} بايت")
