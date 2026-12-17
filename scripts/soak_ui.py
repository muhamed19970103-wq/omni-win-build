"""بناء الشل وتهديمه ٢٠٠ مرة في عملية واحدة، مع قياس الانهيار والذاكرة.

`DF-267`: تشغيل السويت كلها في عملية واحدة على `windows-2022` انتهى بكود خروج
`-1073741819` (`0xC0000005`، access violation) ومكدّس المنتج كان:

    ui/app.py:120 main_window → ui/window.py:149 __init__
    → ui/window.py:506 _build_review_queue → ui/shell/trust.py:64 ConfidenceBadge.__init__

يعني الانهيار جوه بناء الشل الحقيقي. السؤال اللي الملف ده بيجاوبه: هل بيحصل من
البناء والتهديم المتكرر لوحده (يعني المستخدم اللي بيفتح ويقفل الشل كتير هيشوفه)،
ولا محتاج تراكم أوسع من كل السويت؟

التشغيل::

    python scripts/soak_ui.py --cycles 200

بيطبع سطر لكل ١٠ دورات بالذاكرة، و`faulthandler` مظبّوط فالانهيار بيطبع مكانه.
"""

from __future__ import annotations

import argparse
import faulthandler
import sys
from pathlib import Path

#: عدد الدورات الافتراضي: أكبر بكتير من أي استخدام عادي في جلسة واحدة.
DEFAULT_CYCLES = 200
#: كل قد إيه نطبع قراءة الذاكرة.
REPORT_EVERY = 10


def working_set_bytes() -> int:
    """الذاكرة المقيمة للعملية دلوقتي، بالبايت، على المنصتين."""
    if sys.platform == "win32":  # pragma: no cover - Windows only
        import ctypes
        from ctypes import wintypes

        class _Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        handle = kernel32.GetCurrentProcess()
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            raise OSError("GetProcessMemoryInfo failed")
        return int(counters.WorkingSetSize)
    statm = Path("/proc/self/statm")
    if not statm.is_file():  # pragma: no cover - depends on the machine
        return 0
    pages = int(statm.read_text(encoding="utf-8").split()[1])
    return pages * 4096


def _build_and_destroy() -> None:
    """يفتح الشل بنفس مسار `ui/app.py:120` ويهدمه."""
    import duckdb

    from omni.samples import payloads as sample_payloads
    from omni.templates import as_payload as template_payloads
    from omni.ui.app import main_window
    from omni.ui.grid import DuckTableModel

    connection = duckdb.connect()
    connection.execute("CREATE TABLE src AS SELECT * FROM (VALUES (1, 'أ')) t(id, name) LIMIT 0")
    window = main_window(
        DuckTableModel(connection, "src"),
        dataset_label="",
        with_shell=True,
        templates=template_payloads(),
        samples=sample_payloads(),
    )
    window.resize(1400, 900)
    window.close()
    window.deleteLater()
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    if application is not None:
        application.processEvents()
    connection.close()


def main(argv: list[str] | None = None) -> int:
    """Build and destroy the shell, reporting memory, until the cycles run out."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles", type=int, default=DEFAULT_CYCLES)
    arguments = parser.parse_args(argv)

    faulthandler.enable()
    from omni.ui.app import create_app

    create_app([])
    baseline = working_set_bytes()
    print(f"SOAK baseline bytes={baseline}", flush=True)
    for cycle in range(1, arguments.cycles + 1):
        _build_and_destroy()
        if cycle % REPORT_EVERY == 0 or cycle == 1:
            current = working_set_bytes()
            print(
                f"SOAK cycle={cycle} bytes={current} delta={current - baseline}",
                flush=True,
            )
    print(f"SOAK done cycles={arguments.cycles} bytes={working_set_bytes()}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
