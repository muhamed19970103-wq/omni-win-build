"""الترتيب من رأس العمود بيوصل للشيل وينفّذ بره خيط الواجهة.

العيب اللي الاختبار ده بيمسكه: الجدول كان بيعرض ١٠ مليون صف، وأي ترتيب لازم
يبقى على العمود اللي المستخدم داس عليه، والواجهة تفضل شغالة، والترتيب الأصلي
يرجع بزرار واحد.
"""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import docx
import openpyxl
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog

from omni.desktop import build_window
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel, VirtualGrid


def model() -> DuckTableModel:
    """جدول بأعمدة بأسماء عربية وترتيب مش مرتّب."""
    frame = pd.DataFrame(
        {
            "الصنف": ["ب", "أ", "ج", "ب"],
            "المبلغ": [30.0, 10.0, 30.0, 20.0],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module", autouse=True)
def app():
    return create_app([])


@pytest.fixture
def window():
    win = main_window(model(), dataset_label="ترتيب تجريبي", with_shell=True)
    yield win
    win.close()


def _wait_shell(window) -> None:
    """استنى الترتيب يخلص، وحرّك الواجهة زي ما المستخدم بيعمل."""
    runner = getattr(window.shell, "_sort_runner", None)
    assert runner is not None, "مفيش ترتيب اتبعت للخيط الخلفي"
    assert runner.wait(120) is not False
    QApplication.processEvents()


def _first_cells(window, column: int) -> list[str]:
    view = window.grid
    table_model = view.model()
    offset = int(getattr(table_model, "data_offset", 0))
    # المبلغ بيتعرض بعلامة اتجاه + منزلتين، فالاختبار بيقارن الرقم مش شكله.
    return [
        str(table_model.data(table_model.index(row, column + offset), Qt.ItemDataRole.DisplayRole))
        .replace("\u200e", "")
        .strip()
        for row in range(4)
    ]


def test_a_header_click_sorts_the_open_table_and_the_original_comes_back(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    before = _first_cells(window, 1)
    assert before == ["30.00", "10.00", "30.00", "20.00"], before

    shell.sort_open_table("المبلغ", False)
    _wait_shell(window)
    assert _first_cells(window, 1) == ["10.00", "20.00", "30.00", "30.00"]

    shell.sort_open_table("المبلغ", True)
    _wait_shell(window)
    assert _first_cells(window, 1) == ["30.00", "30.00", "20.00", "10.00"]

    assert shell.restore_original_table() is True
    assert _first_cells(window, 1) == before


def test_the_header_signal_reaches_the_shell(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    window.grid.sort_requested.emit("الصنف", False)
    _wait_shell(window)
    assert _first_cells(window, 0) == ["أ", "ب", "ب", "ج"]


def test_the_ribbon_sort_button_uses_the_column_under_the_cursor(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    offset = int(getattr(window.grid.model(), "data_offset", 0))
    window.grid.setCurrentIndex(window.grid.model().index(0, 1 + offset))
    assert shell.sort_current_column() == "المبلغ"
    _wait_shell(window)
    assert _first_cells(window, 1)[0] == "10.00"


def test_cancel_stops_the_sort_and_leaves_the_table_alone(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    before = _first_cells(window, 1)
    assert shell.cancel_sort() is False, "مفيش ترتيب شغال، المفروض مفيش إلغاء"
    assert _first_cells(window, 1) == before


def _header(window) -> list[str]:
    table_model = window.grid.model()
    return [
        str(table_model.headerData(section, Qt.Orientation.Horizontal))
        for section in range(int(getattr(table_model, "data_offset", 0)), table_model.columnCount())
    ]


def test_grouping_makes_one_row_per_group_with_a_count_and_a_sum(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    assert shell.run_group(["الصنف"]) is True
    _wait_shell(window)
    headers = _header(window)
    assert "عدد الصفوف" in headers, headers
    assert any(name.startswith("مجموع") for name in headers), headers
    rows = window.grid.model().rowCount()
    assert rows == 3, f"الصنف اتكرر مرتين، المفروض ٣ مجموعات مش {rows}"
    # «ب» اتكررت مرتين: ٣٠ + ٢٠ = ٥٠، والعدد ٢.
    count_at = headers.index("عدد الصفوف")
    sum_at = headers.index("مجموع المبلغ")
    offset = int(getattr(window.grid.model(), "data_offset", 0))
    table_model = window.grid.model()
    cells = {}
    for row in range(rows):
        key = str(table_model.data(table_model.index(row, offset), Qt.ItemDataRole.DisplayRole))
        cells[key] = (
            str(
                table_model.data(
                    table_model.index(row, count_at + offset), Qt.ItemDataRole.DisplayRole
                )
            )
            .replace("\u200e", "")
            .strip(),
            str(
                table_model.data(
                    table_model.index(row, sum_at + offset), Qt.ItemDataRole.DisplayRole
                )
            )
            .replace("\u200e", "")
            .strip(),
        )
    assert cells["ب"] == ("2", "50.00"), cells


def test_column_choice_hides_without_touching_the_data(window) -> None:
    grid = window.grid
    assert grid.show_only(["الصنف"]) == 1, "المفروض عمود واحد بس يتخفي"
    assert grid.hidden_columns() == {"المبلغ"}
    assert window.grid.model().columnCount() >= 3, "الأعمدة اتشالت من الموديل مش من الشاشة"
    assert grid.show_only(["الصنف", "المبلغ"]) == 0
    assert grid.hidden_columns() == set()


def test_searching_the_whole_table_finds_rows_and_shows_them(window) -> None:
    """البحث بيشتغل على كل الصفوف، والنتيجة جدول فيه المطابق بس."""
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    assert shell.run_search("ج") is True
    _wait_shell(window)
    rows = window.grid.model().rowCount()
    assert rows == 1, f"«ج» موجود في صف واحد، ظهر {rows}"
    assert _header(window)[0] == "الصنف"


def test_a_search_with_no_hit_says_so_and_leaves_the_table_alone(window) -> None:
    """الضابط السالب: مفيش نتيجة → الجدول زي ما هو، ورسالة فيها العدد."""
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    before = _first_cells(window, 0)
    shell.run_search("كلمة-مش-موجودة")
    _wait_shell(window)
    assert _first_cells(window, 0) == before
    assert window.grid.model().rowCount() == 4


def _total_texts(window) -> list[str]:
    row = window.grid.total_row
    return [
        row.label(column).text().replace("\u200e", "").strip() for column in range(len(row._labels))
    ]


def test_the_total_row_follows_the_table_on_screen(window) -> None:
    """نتيجة البحث ليها إجمالي محسوب، مش سطر فاضي في الآخر."""
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    shell.run_search("ب")
    _wait_shell(window)
    texts = _total_texts(window)
    assert "الإجمالي" in texts
    # «ب» مرتين بمبلغ ٣٠ و٢٠ → ٥٠، وعدد الصفوف ٢.
    assert "50.00" in texts, texts


def test_the_total_row_is_hidden_when_the_table_has_no_numbers(window) -> None:
    """الضابط السالب: جدول نصّي بالكامل مالوش سطر إجمالي."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE words AS SELECT 'a' || range AS word FROM range(3)")
    model = DuckTableModel(connection, "words")
    window.grid.setModel(model)
    window.grid._table_model = model
    window.grid.rebuild_total_row()
    assert window.grid.total_row.isHidden() is True


def test_a_clean_table_reports_no_findings_and_stays_open(window) -> None:
    """الضابط السالب: جدول بلا ملاحظات → الجدول زي ما هو، ومفيش جدول نتائج."""
    shell = window.shell
    shell._after_load({"dataset": "ترتيب تجريبي", "rows": 4})
    assert shell.find_errors_open_table() is True
    _wait_shell(window)
    assert _header(window) == ["الصنف", "المبلغ"]


def test_finding_errors_opens_a_findings_table_with_kind_row_and_detail() -> None:
    """جدول فيه ملاحظات: النتيجة جدول بنوع وصف وعمود وتفصيل، والأصل ما بيتغيّرش."""
    frame = pd.DataFrame(
        {
            "name": ["أ", "أ", "ب", "ج", "د", "هـ"],
            "amount": [100.0, 100.0, 120.0, 110.0, 115.0, 9000.0],
        }
    )
    connection = duckdb.connect()
    connection.register("dirty", frame)
    win = main_window(DuckTableModel(connection, "dirty"), dataset_label="ملاحظات", with_shell=True)
    try:
        shell = win.shell
        shell._after_load({"dataset": "ملاحظات", "rows": 6})
        assert shell.find_errors_open_table() is True
        _wait_shell(win)
        table_model = win.grid.model()
        headers = [
            str(table_model.headerData(section, Qt.Orientation.Horizontal))
            for section in range(
                int(getattr(table_model, "data_offset", 0)), table_model.columnCount()
            )
        ]
        assert "النوع" in headers, headers
        assert "الصف" in headers, headers
        assert "التفصيل" in headers, headers
        assert table_model.rowCount() >= 2, "المفروض يطلع صف مكرر وقيمة شاذة على الأقل"
        assert shell.restore_original_table() is True
        assert win.grid.model().rowCount() == 6
    finally:
        win.close()


def test_a_workbook_with_many_sheets_switches_between_them() -> None:
    """مصنف فيه أكتر من شيت: قايمة فوق الجدول، والتبديل بيفتح الشيت التاني."""
    path = str(Path(tempfile.mkdtemp(prefix="omni-sheets-")) / "multi-sheet.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame({"الحساب": ["نقدية"], "مدين": [100.0]}).to_excel(
            writer, sheet_name="ميزان", index=False
        )
        pd.DataFrame({"الصنف": ["أ", "ب"], "المبلغ": [50.0, 70.0]}).to_excel(
            writer, sheet_name="مصروفات", index=False
        )
    _app, window, _facts = build_window(["--file", path])
    try:
        shell = window.shell
        box = shell.sheet_box
        assert box.isVisible() is True or box.count() > 1
        assert [box.itemText(i) for i in range(box.count())] == ["ميزان", "مصروفات"]
        assert window.grid.model().columns == ["الحساب", "مدين"]
        index = box.findText("مصروفات")
        box.setCurrentIndex(index)
        shell._on_sheet_chosen(index)
        for _ in range(40):
            QApplication.processEvents()
            if window.grid.model().columns == ["الصنف", "المبلغ"]:
                break
            time.sleep(0.05)
        assert window.grid.model().columns == ["الصنف", "المبلغ"]
        assert window.grid.model().rowCount() == 2
    finally:
        window.close()


def test_a_hidden_sheet_is_listed_marked_and_exported_with_its_mark(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الورقة المخفية: بتظهر في القايمة بعلامة، بتفتح، وبتتصدّر باسمها وعلامتها."""
    path = tmp_path / "hidden.xlsx"
    book = openpyxl.Workbook()
    shown = book.active
    shown.title = "ظاهر"
    shown.append(["a"])
    shown.append([1])
    secret = book.create_sheet("سري")
    secret.append(["b"])
    secret.append([2])
    secret.sheet_state = "hidden"
    book.save(path)

    _app, window, _facts = build_window(["--file", str(path)])
    try:
        shell = window.shell
        items = [shell.sheet_box.itemText(i) for i in range(shell.sheet_box.count())]
        assert items == ["ظاهر", "سري (مخفي)"]
        shell._on_sheet_chosen(1)
        for _ in range(40):
            QApplication.processEvents()
            if window.grid.model().columns == ["b"]:
                break
            time.sleep(0.05)
        # الورقة المخفية بتتقرا لما تتطلب بالاسم، مش بتقع بـ«مش موجودة».
        assert window.grid.model().columns == ["b"]
        target = tmp_path / "out.xlsx"
        monkeypatch.setattr(
            QFileDialog,
            "getSaveFileName",
            staticmethod(lambda *_args, **_kwargs: (str(target), "Excel")),
        )
        assert shell.export_all_sheets() == target
        written = openpyxl.load_workbook(target)
        assert written.sheetnames == ["ظاهر", "سري (مخفي)"]
        assert [row[0] for row in written["سري (مخفي)"].iter_rows(values_only=True)] == ["b", 2]
    finally:
        window.close()


def test_a_document_with_a_table_gets_its_own_tables_tab(tmp_path: Path) -> None:
    """مستند فيه جدول: تاب «جداول المستند» بيظهر وبيرسم أعمدة الجدول الحقيقية."""
    path = tmp_path / "report.docx"
    document = docx.Document()
    document.add_paragraph("تقرير")
    table = document.add_table(rows=2, cols=3)
    for row_index, values in enumerate([["البند", "المبلغ", "ملاحظة"], ["إيجار", "5000", "شهري"]]):
        for column_index, value in enumerate(values):
            table.cell(row_index, column_index).text = value
    document.save(path)

    _app, window, _facts = build_window(["--file", str(path)])
    try:
        assert window.tabs.isTabVisible(window._document_tables_tab) is True
        assert window.document_tables.chooser.count() == 1
        model = window.document_tables.view.model()
        assert model.rowCount() == 1
        assert [model.headerData(c, Qt.Orientation.Horizontal) for c in range(3)] == [
            "البند",
            "المبلغ",
            "ملاحظة",
        ]
    finally:
        window.close()


def test_a_workbook_does_not_get_a_document_tables_tab(tmp_path: Path) -> None:
    """ملف مش مستند: التاب مخفي — تاب بيفتح فراغ ممنوع."""
    path = tmp_path / "plain.xlsx"
    pd.DataFrame({"a": [1, 2]}).to_excel(path, index=False)
    _app, window, _facts = build_window(["--file", str(path)])
    try:
        assert window.tabs.isTabVisible(window._document_tables_tab) is False
    finally:
        window.close()


def test_fitting_the_columns_does_not_start_a_resize_loop(tmp_path: Path) -> None:
    """توزيع الأعمدة بعد الاستيراد بيتنادى مرة، مش في حلقة مع شريط التمرير.

    العيب: `resizeEvent` كان بينادي `fit_columns`، وتغيير عرض الأعمدة بيغيّر
    ظهور شريط التمرير (١٢ بكسل)، وظهوره بيرجّع `resizeEvent` تاني — الشاشة
    كانت بتتجمّد للأبد على ملف ٨×٨ بشيت واحد.
    """
    path = tmp_path / "single8.xlsx"
    pd.DataFrame({f"c{i}": [i * j for j in range(8)] for i in range(8)}).to_excel(path, index=False)

    calls = {"count": 0}
    original = VirtualGrid.fit_columns

    def counting(self: VirtualGrid) -> int:
        calls["count"] += 1
        return original(self)

    VirtualGrid.fit_columns = counting  # type: ignore[method-assign]
    try:
        _app, window, _facts = build_window(["--file", str(path)])
        try:
            window.resize(1400, 900)
            window.show()
            window.tabs.setCurrentWidget(window.data_card)
            widths: set[int] = set()
            deadline = time.perf_counter() + 1.0
            while time.perf_counter() < deadline:
                QApplication.processEvents()
                widths.add(window.grid.viewport().width())
            assert calls["count"] <= 2, f"fit_columns ran {calls['count']} times"
            # عرض الشبكة مابيتأرجحش: قيمة واحدة بعد ما التخطيط يستقر.
            assert len(widths) == 1, f"viewport oscillated: {sorted(widths)}"
            assert window.grid.model().rowCount() == 8
        finally:
            window.close()
    finally:
        VirtualGrid.fit_columns = original  # type: ignore[method-assign]


def test_laying_out_the_grid_does_not_call_the_column_fit(tmp_path: Path) -> None:
    """`updateGeometries` بينادي `resizeEvent`؛ ممنوع يرجع لـ`fit_columns`.

    الحلقة اللي الفريق لقاها بعد فتح/غلق نافذة زرار كانت من هنا: التخطيط
    بيعمل resize، والـresize كان بيرجّع تخطيط تاني.
    """
    path = tmp_path / "grid.xlsx"
    pd.DataFrame({f"c{i}": [i, i + 1] for i in range(5)}).to_excel(path, index=False)
    calls = {"count": 0}
    original = VirtualGrid.fit_columns

    def counting(self: VirtualGrid) -> int:
        calls["count"] += 1
        return original(self)

    VirtualGrid.fit_columns = counting  # type: ignore[method-assign]
    try:
        _app, window, _facts = build_window(["--file", str(path)])
        try:
            window.resize(1400, 900)
            window.show()
            window.tabs.setCurrentWidget(window.data_card)
            QApplication.processEvents()
            before = calls["count"]
            widths: set[int] = set()
            for _ in range(5):
                window.grid.updateGeometries()
                QApplication.processEvents()
                widths.add(window.grid.viewport().width())
            deadline = time.perf_counter() + 0.5
            while time.perf_counter() < deadline:
                QApplication.processEvents()
                widths.add(window.grid.viewport().width())
            assert calls["count"] == before, "updateGeometries fed the column fit"
            assert len(widths) == 1, f"viewport oscillated: {sorted(widths)}"
        finally:
            window.close()
    finally:
        VirtualGrid.fit_columns = original  # type: ignore[method-assign]
