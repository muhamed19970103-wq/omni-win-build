"""صورة للتاب «PDF → إكسل» وهو شغّال على ملف حقيقي، والمصنف الناتج.

بيحمّل ملف من `tests/corpus/pdf-fixtures/`، يقرا جداوله، يكتب مصنف في مجلد
مؤقت، وبعدين ياخد صورة للنافذة كاملة — الشريط والتاب وسطر النتيجة. الصورة هي
الدليل، مش الكلام.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import duckdb  # noqa: E402
import pandas as pd  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from omni.ui.app import create_app, main_window  # noqa: E402
from omni.ui.grid import DuckTableModel  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """صوّر التاب على ملف، واطبع مسار المصنف والصورة."""
    parser = argparse.ArgumentParser(description="screenshot the PDF to Excel tab")
    parser.add_argument("--pdf", default=str(ROOT / "tests" / "corpus" / "pdf-fixtures" / "ar6.pdf"))
    parser.add_argument("--out", default="/downloads/pdf-excel-tab-ar6.png")
    args = parser.parse_args(argv)

    # اللقطة دي للدليل: التاب بيتعرض حتى لو الفلاج مقفول، والمنتج ما بيتغيّرش.
    from omni.ui.shell import tab_policy

    tab_policy.PDF_TO_EXCEL_ENABLED = True
    app = create_app([])  # noqa: F841 - التطبيق لازم يتعمل قبل أي ودجت
    frame = pd.DataFrame({"finding": ["نقص مستندات", "فرق جرد"], "amount": [1200.5, 42.0]})
    connection = duckdb.connect()
    connection.register("src", frame)
    window = main_window(
        DuckTableModel(connection, "src"), dataset_label="مجموعة تجريبية", with_shell=True
    )
    window.resize(1366, 768)
    window.show()
    QApplication.instance().processEvents()

    shell = window.shell
    screen = shell.pdf_excel
    window.tabs.setCurrentWidget(screen)
    QApplication.instance().processEvents()
    shell.show_tab(screen)
    QApplication.instance().processEvents()
    screen.resize(1180, 700)
    found = screen.load(Path(args.pdf))
    QApplication.instance().processEvents()

    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / f"{Path(args.pdf).stem} - جداول.xlsx"
        # حوار الحفظ مش بيتفتح في وضع offscreen: بنديله المسار على طول.
        from PySide6.QtWidgets import QFileDialog

        QFileDialog.getSaveFileName = staticmethod(lambda *_a, **_k: (str(target), ""))
        screen._new.setChecked(True)
        screen._index.setChecked(True)
        written = screen.write()
        QApplication.instance().processEvents()
        QApplication.instance().processEvents()
        screen.repaint()
        QApplication.instance().processEvents()
        print("current tab:", window.tabs.tabText(window.tabs.currentIndex()))
        # التقط التاب نفسه: `window.grab()` في وضع offscreen بيرجّع الشاشة اللي
        # كانت معروضة قبل التبديل.
        screen.grab().save(args.out)
        print("found tables:", found)
        print("written:", written, "bytes:", written.stat().st_size if written else 0)
        print("status:", screen._status.text())
        print("count:", screen._count.text())
        print("screenshot:", args.out, Path(args.out).stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
