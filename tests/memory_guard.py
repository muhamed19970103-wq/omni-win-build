"""حارس ذاكرة للتستات اللي بتبني جداول ضخمة.

تست `test_ten_million_rows_scatter_through_render_with_a_notice` بيبني 10 مليون
صف، وعلى مكنة فيها ~100 ميجا رام فاضية بيتقتل بـ`SIGKILL` (exit 137) **وبياخد
معاه أي دفعة فيها**. الحارس بيحوّل ده لسطر skip فيه الأرقام، بدل ما يقتل السويت.

مش تقليل تغطية: على مكنة رامها كفاية التست بيشتغل زي ما هو. القرار في
`docs/OPEN-DEFECTS.md` (DF-256)، والقاعدة: الـskip لازم يقول الذاكرة المتاحة
والمطلوب التقديري والسبب.
"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

#: بايت لكل خلية: عمود `Float64`.
BYTES_PER_CELL = 8
#: مضاعف الأمان: polars/numpy بيحجزوا نسخ وسيطة وقت البناء والتحويل.
OVERHEAD = 4
#: أرضية إضافية للناتج والصور والنسخ الوسيطة.
FLOOR_BYTES = 256 * 1024 * 1024


def available_bytes() -> int:
    """الذاكرة المتاحة الآن، بالبايت. صفر لو مش معروف."""
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            return 0
        return 0
    if sys.platform == "win32":  # pragma: no cover - بيتقاس على ويندوز بس

        class _Status(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = _Status()
        status.dwLength = ctypes.sizeof(_Status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
            return int(status.ullAvailPhys)
        return 0
    return 0  # pragma: no cover - منصات تانية مش مقاسة


def required_bytes(rows: int, columns: int) -> int:
    """تقدير الذاكرة اللي جدول بالحجم ده محتاجها: الخلايا × مضاعف الأمان + أرضية."""
    return rows * columns * BYTES_PER_CELL * OVERHEAD + FLOOR_BYTES


def skip_reason(rows: int, columns: int, available: int | None = None) -> str:
    """سبب الـskip بالأرقام، أو نص فاضي لو المكنة تقدر تشيل الجدول."""
    free = available_bytes() if available is None else available
    need = required_bytes(rows, columns)
    if free <= 0 or free >= need:
        return ""
    return (
        f"الذاكرة المتاحة {free // (1024 * 1024)} ميجا والمطلوب التقديري "
        f"{need // (1024 * 1024)} ميجا لجدول {rows:,} صف × {columns} أعمدة "
        f"(رندر 10 مليون صف بيقتل العملية بـOOM على مكنة صغيرة — DF-256)"
    )


def guard(rows: int, columns: int, available: int | None = None) -> str:
    """نفس `skip_reason`، باسم أقصر للاستخدام جوه التست."""
    return skip_reason(rows, columns, available)
