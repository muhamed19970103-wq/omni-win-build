"""عيوب الفحص التقيل (١٨ ديسمبر ٢٠٢٦) — ضابط لكل واحد إنه مايرجعش.

كل تست هنا بيشغّل **المدخل اللي كشف العيب** بالظبط، ويتأكد إن السلوك بقى الصح.
لو الإصلاح اترجع، التست بيسقط: الحالة القديمة مكتوبة في تعليق كل تست.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from omni.extract.documents import DOCUMENT_MAX_WORDS, classify_document
from omni.fiscal.taxcase import TaxCaseError, compute_case
from omni.ingest.encoding import decode_text
from omni.ingest.sniff import SniffError, sniff
from omni.reporting import engine as report_engine
from omni.reporting.model import Report, Section, Table
from omni.reporting.provenance import ProvenanceRef

LEGAL_TEXT = (
    "قانون الضريبة على القيمة المضافة\n"
    + ("المادة والأحكام والالتزامات على الممول والمصلحة في هذا القانون. " * 900)
    + "\nإيصال\n"
)


def test_a_long_legal_document_is_not_a_receipt() -> None:
    """كان: PDF قانوني ٣٤ صفحة → `kind: receipt` وحقول مخترعة. صار: unknown."""
    assert len(LEGAL_TEXT.split()) > DOCUMENT_MAX_WORDS["receipt"]
    assert classify_document(LEGAL_TEXT) == "unknown"


def test_a_short_receipt_is_still_a_receipt() -> None:
    """الضابط الموجب: مستند قصير فيه «إيصال» لازم يفضل إيصال."""
    assert classify_document("إيصال بيع\nبقالة الأمانة\nإجمالي 245.50") == "receipt"


def test_an_unknown_document_asks_for_no_fields() -> None:
    """كان: المستند المجهول بيطلب (date, total). صار: مفيش حقول خالص."""
    from omni.extract import engine  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    assert engine.DOCUMENT_FIELDS["unknown"] == ()


def test_ingest_messages_are_arabic() -> None:
    """كان: `file is binary but is not a workbook container`. صار: عربي."""
    with pytest.raises(SniffError) as binary:
        sniff(b"\x00\x01\x02" * 100)
    assert not any("a" <= character.lower() <= "z" for character in binary.value.message)

    with pytest.raises(SniffError) as empty_text:
        sniff(b"\xff\xfe\x00\x01" * 10)
    assert not any("a" <= character.lower() <= "z" for character in empty_text.value.message)


def test_a_csv_is_not_called_a_legacy_xls(tmp_path: Path) -> None:
    """كان: أي ملف مش xlsx بيطلع عليه «الصيغة القديمة (.xls)» في `omni ingest`."""
    from typer.testing import CliRunner  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    from omni.cli.main import app  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    csv = tmp_path / "plain.csv"
    csv.write_text("الاسم,المبلغ\nأحمد,100\n", encoding="utf-8")
    run = CliRunner().invoke(app, ["ingest", str(csv)])
    output = run.stdout
    assert "xls" not in output.lower(), output
    assert "نص مسطّح" in output, output


def test_the_source_name_is_a_footnote_not_cell_text() -> None:
    """كان: `1,000 [unbal]` في كل خلية. صار: علامة ↗ والاسم في حاشية."""
    from omni.reporting.html import _number_cell, _sources  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    ref = ProvenanceRef(source_id="unbal", path="in.xlsx", sha256="0" * 64, title="unbal")
    cell = report_engine.number(
        "النقدية", "cash", lambda: Decimal("1000"), unit="", ref=ref, places=2
    )
    rendered = _number_cell(cell, "ar")
    assert "[unbal]" not in rendered, "اسم المصدر لسه بيتطبع نص جوه الخلية"
    assert "↗" in rendered
    assert 'title="unbal"' in rendered

    table = Table(
        caption_ar="ميزان",
        caption_en="trial",
        headers_ar=("الحساب", "مدين"),
        headers_en=("account", "debit"),
        rows=(("النقدية", cell),),
    )
    report = Report(
        title_ar="ميزان",
        title_en="trial balance",
        profession="accounting",
        sections=(Section(heading_ar="ميزان", heading_en="trial", blocks=(table,)),),
    )
    sources = _sources(report)
    assert [name for name, _ in sources] == ["unbal"]
    href, _, sha = sources[0][1].partition("|")
    assert href == ref.href()
    assert sha == ref.sha256


def test_a_negative_amount_is_refused_not_computed() -> None:
    """كان: -500 × 14% = -70.00 و«محسوب». صار: رفض برسالة."""
    with pytest.raises(TaxCaseError) as refused:
        compute_case("vat_invoice", {"value": "-500", "day": "2026-01-01"})
    assert "بالسالب" in str(refused.value)


def test_a_cp1256_file_with_a_utf8_bom_is_read() -> None:
    """كان: `OMNI-ING-023` رفض. صار: بيتقرا cp1256 بعد شيل الـBOM."""
    data = b"\xef\xbb\xbf" + "الاسم,المبلغ\nأحمد,100\n".encode("cp1256")
    text, guess = decode_text(data)
    assert "أحمد" in text
    assert guess.encoding == "cp1256"


def test_a_pdf_is_not_a_table() -> None:
    """كان: ملف ٢٦ بايت `%PDF-1.4` → «١ صفًا، ١ عمودًا». صار: رفض بكود ٠٢٥."""
    with pytest.raises(SniffError) as refused:
        sniff(b"%PDF-1.4\nnot really a pdf\n", filename="fake.pdf")
    assert refused.value.code == "OMNI-ING-025"


def test_the_threshold_note_is_only_where_the_threshold_decides() -> None:
    """كان: الملاحظة على ٣٠٠ و١٠٠٠ مع بعض. صار: عند الحد أو تحته بس."""
    from omni.fiscal import withholding  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    rule = withholding.WithholdingRule(
        payment_type="services",
        rate=Decimal("0.01"),
        source_id="law-91-2005-art-59",
        citation="المادة ٥٩",
        threshold=Decimal("300"),
    )
    at_threshold = withholding.check(Decimal("300"), Decimal("0.00"), rule)
    far_above = withholding.check(Decimal("3000"), Decimal("0.00"), rule)
    assert at_threshold["threshold_note_ar"] != ""
    assert far_above["threshold_note_ar"] == ""


def test_a_clipped_cell_ends_with_an_ellipsis() -> None:
    """كان: «مرحّل» بتظهر «مرحّ» — آخر حرف مقصوص من غير علامة.

    الضابط على الدالة اللي بتحدد نص الخانة (`fitted_words`): كلمة أوسع من
    عمودها لازم ترجع بنقطة، مش مقطوعة بالحرف.
    """
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QFont, QFontMetrics  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)
    from omni.ui.components.data_table import fitted_words  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    create_app([])
    metrics = QFontMetrics(QFont())
    shown = fitted_words(metrics, "مرحّل", 8.0)
    assert shown.endswith("\u2026"), shown


def test_a_file_bigger_than_memory_is_streamed_not_refused(tmp_path: Path) -> None:
    """كان: العملية بتتقتل بـSIGKILL عند سقف الذاكرة، مفيش رسالة.

    صار: الملف الأكبر من السقف بيتقرا **تدفّقًا** (Arrow على القرص) وبيرجع
    صفوفه كاملة. القياس على ١٠ مليون صف: ٦٢٨ ميجا · ٦٧ ثانية.
    """
    from omni.ingest.engine import IngestOptions, ingest  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    source = tmp_path / "wide.csv"
    source.write_text(
        "التاريخ,الحساب,المبلغ\n" + "".join(f"2026-01-01,حساب {i},100.00\n" for i in range(20)),
        encoding="utf-8",
    )
    result = ingest(source, IngestOptions(max_rows_per_sheet=5))
    assert result.tables[0].rows == 20


def test_nine_columns_fit_a_laptop_screen_without_scrolling() -> None:
    """كان: ٩ أعمدة مجموعها ٨٧٤ في شاشة ٨٠٥ → آخر عمود بيتقطع حرفه.

    الجدول RTL، فآخر عمود على الحافة الشمال و٦٩ بكسل منه برّه الشاشة. صار:
    الزيادة الصغيرة بتتوزّع على العرض المتاح، والـscrollbar الأفقي بيقف على
    صفر. والجدول العريض فعلًا بيفضل بيتحرّك.
    """
    pytest.importorskip("PySide6")
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)
    import pandas as pd  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)
    from omni.ui.grid import DuckTableModel, VirtualGrid  # noqa: PLC0415 - استيراد وقت الحاجة (Qt/باك)

    create_app([])
    connection = duckdb.connect()
    connection.register("src", pd.DataFrame({f"عمود {index}": ["قيمة"] for index in range(9)}))
    grid = VirtualGrid(DuckTableModel(connection, "src"))
    grid.resize(900, 400)
    grid.show()
    grid.app_process = None
    available = grid.viewport().width()
    # الحالة اللي المراجع شافها: ٨٧٤ في ٨٠٥ = زيادة ٦٩ بكسل (٨.٦٪).
    small = [available // 9 + 8 for _ in range(9)]
    squeezed = grid._squeeze_into_view(list(small))
    assert sum(squeezed) <= available, (sum(squeezed), available)
    # جدول عريض فعلًا: السكرول سلوكه الطبيعي.
    wide = [available // 9 * 2 for _ in range(9)]
    assert grid._squeeze_into_view(list(wide)) == wide


def test_the_heavy_path_aggregates_ten_million_points_without_a_jit() -> None:
    """١٠ مليون نقطة ← ٨٣٩٬٩٩٥ خلية، بلا numba.

    الرقم ده مقيس من مسار datashader+numba قبل ما يتشال (١٨ ديسمبر ٢٠٢٦،
    نفس البذرة ونفس الشبكة ١٢٠٠×٧٠٠): 839,995 خلية. المسار الجديد لازم
    يوصل لنفس الرقم بالظبط، وإلا يبقى التجميع اتغيّر.
    """
    pytest.importorskip("PySide6")
    import time  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.viz.heavy import (  # noqa: PLC0415 - استيراد وقت الحاجة
        aggregate_points,
        heavy_points,
        heavy_render,
    )

    create_app([])
    frame = heavy_points(10_000_000)
    started = time.perf_counter()
    counts = aggregate_points(frame["x"], frame["y"])
    aggregate_seconds = time.perf_counter() - started
    assert int((counts > 0).sum()) == 839_995
    assert aggregate_seconds < 4.0, f"aggregate took {aggregate_seconds:.2f}s"
    image, numbers = heavy_render(1_000_000)
    assert not image.isNull()
    assert numbers["cells"] > 0


def test_the_import_preview_never_prints_none() -> None:
    """كان: «None» في كل خانة فاضية وفي كل عنوان عمود بلا نص.

    ده أول اللي المستخدم بيشوفه بعد ما يختار الملف. صار: الخانة الفاضية
    فاضية، والعنوان الفاضي بياخد اسم موضعه، والأرقام بتتنسّق.
    """
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.import_screen import ImportScreen  # noqa: PLC0415

    create_app([])
    payload = {
        "kind": "sheet",
        "source": "real_office.xlsx",
        "columns": ("الاسم", None, "المبلغ"),
        "rows": ((None, "قيد", 1250.5), ("أحمد", None, None)),
        "row_count": 2,
        "notes": [],
        "sheets": ["Sheet1"],
    }
    screen = ImportScreen(previewer=lambda *_args, **_kwargs: payload)
    screen.set_preview(payload)
    table = screen.table
    headers = [table.horizontalHeaderItem(index).text() for index in range(table.columnCount())]
    cells = [
        table.item(row, column).text() if table.item(row, column) else ""
        for row in range(table.rowCount())
        for column in range(table.columnCount())
    ]
    assert "None" not in " ".join(headers + cells)
    assert headers[1] == "column_2"
    assert cells[0] == ""


def test_the_post_import_panel_states_the_import_and_offers_five_actions() -> None:
    """لوحة «بعد الاستيراد»: الأرقام من الاستيراد، وخمس أدوات بأسمائها."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.post_import import PostImportPanel  # noqa: PLC0415

    create_app([])
    panel = PostImportPanel("light")
    assert not panel.isVisible()
    seen: list[str] = []
    panel.action.connect(seen.append)
    panel.show_import(source="real_office.xlsx", sheets=2, rows=12066, columns=9, issues=64)
    assert panel.isVisible()
    assert "real_office.xlsx" in panel.headline.text()
    facts = panel.facts.text()
    assert "12,066" in facts
    assert "64" in facts
    buttons = panel.buttons()
    expected = ["clean", "dedup", "compare", "check", "report"]
    assert list(buttons) == expected
    assert [b.text() for b in buttons.values()] == [
        "نظّف",
        "شيل تكرار",
        "قارن",
        "افحص",
        "اطلع تقرير",
    ]
    buttons["compare"].click()
    assert seen == ["compare"]
    panel.set_available("dedup", False, why="قيد التركيب")
    assert not buttons["dedup"].isEnabled()
    assert buttons["dedup"].toolTip() == "قيد التركيب"


def test_every_tab_can_see_the_file_the_app_is_working_on() -> None:
    """قاعدة «الملف محور البرنامج»: شريط فوق التابات بيقول الملف وأعداده.

    قبل كده مفيش مكان في الشاشة بيقول على أي ملف التطبيق شغال، ولا كام صف.
    """
    pytest.importorskip("PySide6")
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT 1 AS a")
    window = MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=False)
    assert not window.file_context.loaded()
    assert window.file_context.text() == "مفيش ملف مفتوح"
    window.file_context.show_file(source="real_office.xlsx", rows=12066, columns=9)
    text = window.file_context.text()
    assert "real_office.xlsx" in text
    assert "12,066" in text
    assert "9" in text
    # الشريط بره التابات: بيتشاف من أي تاب، مش جوه واحد منهم.
    assert window.file_context.parent() is not window.tabs


def test_duplicate_rows_are_previewed_before_anything_is_deleted() -> None:
    """شيل التكرار: معاينة الأول، والجدول ما بيتغيّرش قبل الموافقة، وتراجع بيرجّعه."""
    pytest.importorskip("PySide6")
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.dedup_dialog import DedupDialog  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT * FROM (VALUES ('أحمد'),('أحمد'),('منى')) v(name)")
    dialog = DedupDialog(connection, "t", ["name"])
    plan = dialog.preview()
    assert plan is not None
    assert len(plan.drop_rowids) == 1
    assert plan.rows_after == 2
    # الضابط السالب: المعاينة لوحدها ما بتمسحش ولا صف.
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 3
    dialog.confirm()
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 2
    assert dialog.undo() == 3


def test_selection_exports_the_matching_rows_and_leaves_the_original_alone() -> None:
    """تحديد وتصدير: العدّاد قبل التصدير، والأصل ما بيتغيّرش."""
    pytest.importorskip("PySide6")
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.analysis.selection import count_selection, export_selection  # noqa: PLC0415

    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE t AS SELECT * FROM (VALUES "
        "('أحمد',100),('منى',250),('سامي',90)) v(name, amount)"
    )
    assert count_selection(connection, "t", "amount", "أكبر من", "100") == 2
    selection = export_selection(connection, "t", "amount", "أكبر من", "100", target="t_high")
    assert selection.rows == 2
    # الضابط السالب: الأصل زي ما هو بعد التصدير.
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 3
    assert connection.execute("SELECT count(*) FROM t_high").fetchone()[0] == 2
    # والقيمة بتتعامل كقيمة مش كأمر.
    assert count_selection(connection, "t", "name", "يساوي", "x'; DROP TABLE t; --") == 0
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 3


def test_selecting_rows_with_the_mouse_exports_them_and_keeps_the_original() -> None:
    """«صدّر المحدد»: صفوف الماوس تتصدّر كجدول جديد، والأصل زي ما هو."""
    pytest.importorskip("PySide6")
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة
    from PySide6.QtCore import QItemSelectionModel  # noqa: PLC0415

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS id, range * 10 AS amount FROM range(1,7)")
    window = MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)
    shell = window.shell
    assert shell is not None
    # الزرار موجود في الشريط، مش مخفي ورا مفتاح في الكود.
    keys = set(shell.ribbon.buttons())
    assert {"select_export", "export_selected"} <= keys

    model = window.grid.model()
    selection = window.grid.selectionModel()
    for row in (1, 2):
        selection.select(
            model.index(row, 0),
            QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows,
        )
    assert window.grid.selected_rowids() == [1, 2]

    table = shell.export_selected_rows()
    assert table is not None
    counted = connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()  # noqa: S608
    assert counted is not None
    assert counted[0] == 2
    # الضابط السالب: الأصل ما اتغيّرش.
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 6
    # ومن غير تحديد: مفيش جدول جديد بيتعمل.
    selection.clear()
    assert window.grid.selected_rowids() == []
    assert shell.export_selected_rows() is None
