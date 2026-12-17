"""جلسة عمل واحدة: شل واحد، وتنقّل حقيقي، وذاكرة كل دقيقة.

`soak_ui.py` بيبني الشل ويهدمه مئات المرات — وده مش اللي محمد بيعمله. هو بيفتح
البرنامج مرة، وبيشتغل عليه ساعة، وبيقفله. والسؤال اللي الملف ده بيجاوبه: في
**جلسة واحدة**، هل الذاكرة بتطلع؟

اللي بيعمله بالظبط: بيبني الشل مرة واحدة (نفس مسار `desktop.build_window`)، وبعدها
بينقل بين التابات الحقيقية وبيبدّل الثيم بين الفاتح والغامق (زي مستخدم بيتنقّل)،
وكل `--every-seconds` بيطبع الذاكرة. مفيش بناء شل تاني ولا نافذة تانية.

التشغيل::

    python scripts/session_soak.py --minutes 30
"""

from __future__ import annotations

import argparse
import contextlib
import faulthandler
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from soak_ui import counters_size, memory_bytes_or_none

#: الدقايق الافتراضية: جلسة عمل قصيرة-متوسطة.
DEFAULT_MINUTES = 30
#: كل قد إيه نطبع.
DEFAULT_EVERY_SECONDS = 60


def build_shell() -> tuple[Any, Any]:
    """يبني الشل مرة واحدة بنفس مسار `ui/app.py:120`، ويرجّع النافذة والاتصال."""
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


def pump(application: Any) -> None:
    """يعالج الأحداث **و**الحذف المؤجّل، زي ما الـevent loop الحقيقي بيعمل.

    من غير `sendPostedEvents(DeferredDelete)` كل `deleteLater()` في المنتج بيتحوّل
    لتسريب في القياس: الويدجت بتتحجز للحذف وما بتتحذفش، فالذاكرة بتطلع والبناء
    بيبطأ. ده كان عيب في الهارنس مش في المنتج.
    """
    from PySide6.QtCore import QCoreApplication, QEvent

    application.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    application.processEvents()


def interact(window: Any, application: Any, *, toggle_theme: bool = False) -> int:
    """دورة تنقّل واحدة: كل تاب مرة، وبعدها تبديل ثيم لو اتطلب. بترجّع عدد التابات."""
    from omni.ui import b_theme

    tabs = getattr(window, "tabs", None)
    count = 0
    if tabs is not None:
        count = int(tabs.count())
        for index in range(count):
            tabs.setCurrentIndex(index)
            pump(application)
            time.sleep(0.05)
    if toggle_theme:
        mode = getattr(window, "theme_name", "light")
        b_theme.set_mode(application, "dark" if mode == "light" else "light")
        with contextlib.suppress(AttributeError):
            window.theme_name = "dark" if mode == "light" else "light"
    pump(application)
    return count


def main(argv: list[str] | None = None) -> int:
    """One shell, a realistic session, and the memory line every minute."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minutes", type=float, default=DEFAULT_MINUTES)
    parser.add_argument("--every-seconds", type=float, default=DEFAULT_EVERY_SECONDS)
    #: تبديل الثيم مع كل دورة مش استخدام عادي: الافتراضي تنقّل بس.
    parser.add_argument("--toggle-theme", action="store_true")
    arguments = parser.parse_args(argv)

    # pytest capture بيشيل fileno؛ الانهيار بيتطبع في التشغيل الحقيقي
    with contextlib.suppress(OSError, ValueError):
        faulthandler.enable()
    from PySide6.QtWidgets import QApplication

    from omni.ui.app import create_app

    create_app([])
    application = QApplication.instance()
    print(f"SESSION counters cb={counters_size()}", flush=True)
    window, connection = build_shell()
    tabs = interact(window, application)
    print(f"SESSION shell built tabs={tabs}", flush=True)
    baseline = memory_bytes_or_none()
    print(
        f"SESSION baseline bytes={baseline}"
        if baseline is not None
        else "SESSION baseline bytes=unavailable",
        flush=True,
    )
    started = time.monotonic()
    next_report = started + arguments.every_seconds
    minute = 0
    rounds = 0
    while time.monotonic() - started < arguments.minutes * 60:
        interact(window, application, toggle_theme=arguments.toggle_theme)
        rounds += 1
        if time.monotonic() >= next_report:
            minute += 1
            current = memory_bytes_or_none()
            if current is None:
                print(f"SESSION minute={minute} bytes=unavailable rounds={rounds}", flush=True)
            elif baseline is None:
                print(
                    f"SESSION minute={minute} bytes={current} delta=unavailable rounds={rounds}",
                    flush=True,
                )
            else:
                print(
                    f"SESSION minute={minute} bytes={current} delta={current - baseline} rounds={rounds}",
                    flush=True,
                )
            next_report += arguments.every_seconds
    final = memory_bytes_or_none()
    elapsed = time.monotonic() - started
    print(
        f"SESSION done minutes={arguments.minutes:.0f} bytes={final} rounds={rounds} elapsed={elapsed:.0f}s"
        if final is not None
        else f"SESSION done minutes={arguments.minutes:.0f} bytes=unavailable rounds={rounds}",
        flush=True,
    )
    window.close()
    connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
