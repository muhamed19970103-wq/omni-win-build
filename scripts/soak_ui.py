"""بناء الشل وتهديمه ٢٠٠ مرة في عملية واحدة، مع قياس الانهيار والذاكرة.

`DF-267`: تشغيل السويت كلها في عملية واحدة على `windows-2022` انتهى بكود خروج
`-1073741819` (`0xC0000005`، access violation) ومكدّس المنتج كان:

    ui/app.py:120 main_window → ui/window.py:149 __init__
    → ui/window.py:506 _build_review_queue → ui/shell/trust.py:64 ConfidenceBadge.__init__

يعني الانهيار جوه بناء الشل الحقيقي. السؤال اللي الملف ده بيجاوبه: هل بيحصل من
البناء والتهديم المتكرر لوحده (يعني المستخدم اللي بيفتح ويقفل الشل كتير هيشوفه)،
ولا محتاج تراكم أوسع من كل السويت؟

`DF-268`: أول تشغيل للجوب ده (`50006368411`، جوب `154144769650`) وقع **قبل الدورة
الأولى** لأن قراءة الذاكرة على ويندوز رمت `OSError: GetProcessMemoryInfo failed`.
العيب كان في الهارنس نفسه: `GetCurrentProcess()` بيرجّع مقبض ٦٤ بت و`ctypes` بيرجّعه
`c_int` افتراضيًا فبيتقص لـ٣٢ بت، و`GetProcessMemoryInfo` مكنش عليها `argtypes`.
دلوقتي: `restype = c_void_p` و`argtypes` صريحة، وقراءة الذاكرة **مش قاتلة** —
لو فشلت السطر بيقول `bytes=unavailable` والدورات تكمّل، لأن المطلوب الحقيقي هو
كشف الانهيار مش الرقم.

التشغيل::

    python scripts/soak_ui.py --cycles 200

بيطبع سطر لكل ١٠ دورات بالذاكرة، و`faulthandler` مظبّوط فالانهيار بيطبع مكانه.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import faulthandler
import sys
import time
from pathlib import Path
from typing import Any

#: عدد الدورات الافتراضي: أكبر بكتير من أي استخدام عادي في جلسة واحدة.
DEFAULT_CYCLES = 200
#: كل قد إيه نطبع قراءة الذاكرة.
REPORT_EVERY = 10
#: سقف زمني افتراضي: أقل من مهلة الجوب، فالسكربت بيسلّم لوج بنفسه بدل ما الجوب يتقتل.
DEFAULT_MAX_SECONDS = 2400
#: مقاسات `PROCESS_MEMORY_COUNTERS` اللي النظام بيقبلها: مقاسان صغيران وبعدهم ٨ مقاسات.
_COUNTER_DWORD_FIELDS = 2
_COUNTER_SIZE_FIELDS = 8


class ProcessMemoryCounters(ctypes.Structure):
    """`PROCESS_MEMORY_COUNTERS` بتاع ويندوز، معرّف هنا عشان الـlayout يتست على أي منصة.

    الترتيب والمقاسات لازم يطابقوا تعريف النظام بالحرف، وأي غلط فيهم بيخلّي
    `GetProcessMemoryInfo` ترجّع ٠ (ده نص `DF-268`). ٧٢ بايت على x64.
    """

    _fields_ = [
        ("cb", ctypes.c_uint32),
        ("PageFaultCount", ctypes.c_uint32),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def counters_size() -> int:
    """مقاس الـstruct اللي بيتبعت للنظام في `cb`، بالبايت."""
    return ctypes.sizeof(ProcessMemoryCounters)


def _windows_working_set_bytes() -> int:  # pragma: no cover - Windows only
    """الذاكرة المقيمة من `GetProcessMemoryInfo`، بالمقبض الصح وبالـargtypes الصح."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    current = kernel32.GetCurrentProcess
    current.restype = ctypes.c_void_p  # من غير السطر ده المقبض بيتقص لـ٣٢ بت
    current.argtypes = []

    failures: list[str] = []
    candidates = (
        (psapi, "GetProcessMemoryInfo"),
        (kernel32, "K32GetProcessMemoryInfo"),
    )
    for library, name in candidates:
        function = getattr(library, name, None)
        if function is None:
            continue
        function.restype = ctypes.c_int
        function.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ProcessMemoryCounters),
            ctypes.c_uint32,
        ]
        counters = ProcessMemoryCounters()
        counters.cb = counters_size()
        if function(current(), ctypes.byref(counters), counters.cb):
            return int(counters.WorkingSetSize)
        failures.append(f"{name} error={ctypes.get_last_error()}")
    raise OSError("GetProcessMemoryInfo failed: " + (", ".join(failures) or "no entry point"))


def working_set_bytes() -> int:
    """الذاكرة المقيمة للعملية دلوقتي، بالبايت، على المنصتين."""
    if sys.platform == "win32":
        return _windows_working_set_bytes()
    statm = Path("/proc/self/statm")
    if not statm.is_file():
        raise OSError("no /proc/self/statm to read the working set from")
    pages = int(statm.read_text(encoding="utf-8").split()[1])
    return pages * 4096


def memory_bytes_or_none() -> int | None:
    """قراءة الذاكرة، أو `None` لو المنصة رفضت — القياس ما يوقفش الدورات."""
    try:
        return working_set_bytes()
    except OSError:
        return None


def _build_shell() -> tuple[Any, Any]:
    """يفتح الشل بنفس مسار `ui/app.py:120` ويرجّع النافذة والاتصال."""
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
    return window, connection


def _destroy_shell(window: Any, connection: Any) -> None:
    """يهدم الشل زي ما المستخدم بيقفل البرنامج، ويسيب Qt يخلّص."""
    window.close()
    window.deleteLater()
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    if application is not None:
        application.processEvents()
        # `deleteLater()` بيحجز الحذف في `DeferredDelete`، و`processEvents()` لوحدها
        # ما بتحرّقهوش. من غير السطر ده النوافذ القديمة بتفضل عايشة، فالبناء بيتبطّأ
        # والذاكرة بتطلع — وده كان عيب في الهارنس مش في المنتج.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        application.processEvents()
    connection.close()


def _build_and_destroy() -> tuple[float, float]:
    """دورة واحدة، وبترجّع (ثواني البناء، ثواني القفل) — الفتح والقفل مش نفس الحكاية."""
    started = time.monotonic()
    window, connection = _build_shell()
    built = time.monotonic()
    _destroy_shell(window, connection)
    return built - started, time.monotonic() - built


def _reading_line(
    cycle: int, baseline: int | None, current: int | None, build_s: float, close_s: float
) -> str:
    """سطر القراءة: البناء والقفل والذاكرة، أو `unavailable` لما المنصة ترفض القراءة."""
    head = f"SOAK cycle={cycle} build={build_s:.1f}s close={close_s:.1f}s"
    if current is None:
        return f"{head} bytes=unavailable"
    if baseline is None:
        return f"{head} bytes={current} delta=unavailable"
    return f"{head} bytes={current} delta={current - baseline}"


def main(argv: list[str] | None = None) -> int:
    """Build and destroy the shell, reporting memory, until the cycles run out."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles", type=int, default=DEFAULT_CYCLES)
    parser.add_argument("--max-seconds", type=float, default=DEFAULT_MAX_SECONDS)
    #: كل قد إيه نطبع: ١ معناها كل دورة، وده اللي بيحدد الدورة اللي بتعلّق بالظبط.
    parser.add_argument("--every", type=int, default=REPORT_EVERY)
    arguments = parser.parse_args(argv)

    # pytest capture بيشيل fileno؛ الانهيار بيتطبع في التشغيل الحقيقي
    with contextlib.suppress(OSError, ValueError):
        faulthandler.enable()
    from omni.ui.app import create_app

    create_app([])
    print(f"SOAK counters cb={counters_size()}", flush=True)
    baseline = memory_bytes_or_none()
    unreadable = 1 if baseline is None else 0
    print(
        f"SOAK baseline bytes={baseline}"
        if baseline is not None
        else "SOAK baseline bytes=unavailable",
        flush=True,
    )
    started = time.monotonic()
    reached = 0
    for cycle in range(1, arguments.cycles + 1):
        build_s, close_s = _build_and_destroy()
        reached = cycle
        every = max(1, arguments.every)
        if cycle % every == 0 or cycle == 1:
            current = memory_bytes_or_none()
            if current is None:
                unreadable += 1
            print(
                f"{_reading_line(cycle, baseline, current, build_s, close_s)}"
                f" elapsed={time.monotonic() - started:.1f}s",
                flush=True,
            )
        if arguments.max_seconds and time.monotonic() - started > arguments.max_seconds:
            # السقف الزمني بيسلّم اللوج بنفسه: جوب بيتقتل بالسقف بيضيّع آخر سطر.
            print(
                f"SOAK stopped cycles={reached} of {arguments.cycles} elapsed={time.monotonic() - started:.1f}s"
                f" limit={arguments.max_seconds:.0f}s",
                flush=True,
            )
            return 0
    final = memory_bytes_or_none()
    if final is None:
        unreadable += 1
    elapsed = time.monotonic() - started
    print(
        f"SOAK done cycles={arguments.cycles} bytes={final} elapsed={elapsed:.1f}s"
        if final is not None
        else f"SOAK done cycles={arguments.cycles} bytes=unavailable elapsed={elapsed:.1f}s",
        flush=True,
    )
    if unreadable:
        print(f"SOAK memory unreadable readings={unreadable}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
