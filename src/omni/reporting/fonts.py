"""تثبيت خطوط التقرير في ويندوز قبل أي تحويل.

مسار تصدير PDF بيمر على LibreOffice، وLibreOffice بيقرا **الخطوط المثبّتة في
ويندوز** مش اللي جوه حزمة التطبيق. فلو الخط مش متثبّت على جهاز المستخدم،
التحويل بيروح لخط تاني، وطبقة النص العربية بتطلع حروف مكرّرة: «البند» بتبقى
«ال بنندة» و«صفحة» بتبقى «ةصففح» (رن `50048612445`: `TEXTS MATCH = False`،
`WORDS MISSING = ['البند', 'القيمة', 'الجالون', 'الأمريكي']`).

التثبيت هنا **لمستخدم** (`%LOCALAPPDATA%` + `HKCU`)، مش للنظام: مفيش صلاحيات
مسؤول، ومفيش كتابة في مجلد ويندوز. و`AddFontResourceW` بتخلي الخط متاح
للعمليات الجديدة في نفس الجلسة، فLibreOffice بيشوفه من غير تسجيل خروج.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Any

#: خطوط التقرير اللي التطبيق بيشيلها معاه (رخصة OFL في نفس المجلد).
FONT_DIR = Path(__file__).resolve().parents[1] / "ui" / "fonts"
#: خط الورق اللي `word.ARABIC_FONT` بيطلبه باسمه. كان بيطلب «Noto Naskh Arabic»
#: وهو مش متحطوط مع البرنامج ومش على ويندوز أصلًا، فالورق كان بيطلع بخط تاني
#: غير اللي التقديرات اتحسبت عليه (DF-130). الملف بقى هنا وبيتثبّت زي غيره.
REPORT_FONT_DIR = Path(__file__).resolve().parent / "fonts"

#: الخط اللي التقرير بيتكتب بيه. الـ`ToUnicode` بتاعه بيرجّع الحروف صح، بخلاف
#: Noto Naskh اللي كان بيرجّع كل شكل سياقي كحرف زيادة.
REPORT_FONT = "IBM Plex Sans Arabic"

#: خط احتياطي لو Plex مش موجود في الحزمة (مش بنكسر التقرير عشان خط).
FALLBACK_FONT = "Noto Naskh Arabic"


def report_font() -> str:
    """اسم الخط اللي التقرير بيتكتب بيه، واحتياطي لو الحزمة ناقصاها."""
    if (FONT_DIR / "IBMPlexSansArabic-Regular.ttf").exists():
        return REPORT_FONT
    return FALLBACK_FONT


#: ثابت مش `sys.platform` مباشرة: مایبي على لينكس بيشوف الشرط دائمًا صح فيقول
#: إن كود ويندوز اللي بعده «unreachable» — وهو اللي بيتنفّذ عند المستخدم.
_IS_WINDOWS = sys.platform.startswith("win")


def _user_font_dir() -> Path:
    """مجلد خطوط المستخدم على ويندوز."""
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Microsoft" / "Windows" / "Fonts"


def _register(path: Path) -> None:
    """سجّل الخط للمستخدم الحالي وخلي العمليات الجديدة تشوفه.

    الوحدات بتتستورد بـ`importlib` عشان مایبي على غير ويندوز ما يشوفش
    `winreg` و`ctypes.windll` اللي مش موجودين هناك.
    """
    import importlib  # noqa: PLC0415 - ويندوز بس

    winreg: Any = importlib.import_module("winreg")
    key_path = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
        winreg.SetValueEx(key, f"{path.stem} (TrueType)", 0, winreg.REG_SZ, str(path))
    ctypes_module: Any = importlib.import_module("ctypes")
    # السيجة معلنة قبل النداء: `ctypes` بيفترض `int` لكل حاجة، وعلى win64 ده
    # بيقصّ المقبض. الحارس `tests/test_windows_ctypes_signatures.py` بيلقط أي
    # نداء DLL من غير `argtypes`/`restype` (وقع على الكود ده في رن `50057913053`).
    add_font = ctypes_module.windll.gdi32.AddFontResourceW
    add_font.argtypes = [ctypes_module.c_wchar_p]
    add_font.restype = ctypes_module.c_int
    add_font(str(path))


def ensure_report_fonts() -> list[str]:
    """ثبّت خطوط التقرير لو إحنا على ويندوز، ورجّع أسماء اللي اتثبّتت.

    بتتنادى قبل التحويل وبترجّع قايمة فاضية على أي منصة تانية. **ما بترميش
    استثناء أبدًا**: تقرير بخط تاني أحسن من تقرير مش بيطلع.
    """
    if not _IS_WINDOWS:
        return []
    try:
        files = sorted(FONT_DIR.glob("*.ttf")) + sorted(REPORT_FONT_DIR.glob("*.ttf"))
    except OSError:
        return []
    installed: list[str] = []
    destination = _user_font_dir()
    for source in files:
        try:
            destination.mkdir(parents=True, exist_ok=True)
            target = destination / source.name
            if not target.exists() or target.stat().st_size != source.stat().st_size:
                shutil.copyfile(source, target)
            _register(target)
        except (OSError, ImportError):
            # التثبيت مش حاجة تسقّط التقرير: تقرير بخط تاني أحسن من تقرير مش بيطلع.
            continue
        installed.append(source.stem)
    return installed


def bundled_report_font() -> tuple[int, int, int, int] | None:
    """مقاييس سطر خط التقرير: (ascent, descent, lineGap, unitsPerEm).

    `descent` سالب في ملف الخط، وبنرجّعه زي ما هو عشان الحساب
    `ascent − descent + lineGap` يطلع ارتفاع السطر.
    """
    import struct  # noqa: PLC0415 - قراءة ملف الخط مرة واحدة

    for path in sorted(REPORT_FONT_DIR.glob("*.ttf")):
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if data[:4] not in (b"\x00\x01\x00\x00", b"true", b"OTTO"):
            continue
        num_tables = struct.unpack(">H", data[4:6])[0]
        offsets: dict[str, int] = {}
        for index in range(num_tables):
            start = 12 + index * 16
            tag = data[start : start + 4].decode("latin-1")
            offsets[tag] = struct.unpack(">I", data[start + 8 : start + 12])[0]
        if "head" not in offsets or "hhea" not in offsets:
            continue
        units = struct.unpack(">H", data[offsets["head"] + 18 : offsets["head"] + 20])[0]
        hhea = offsets["hhea"]
        ascent, descent, line_gap = struct.unpack(">hhh", data[hhea + 4 : hhea + 10])
        return ascent, descent, line_gap, units
    return None
