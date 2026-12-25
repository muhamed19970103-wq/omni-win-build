"""مقارنة نسختين: إيه اللي اتغيّر بين الجدول المفتوح وملف تاني.

`omni.analysis.diff.diff_rows` كانت مكتوبة ومتستة ومفيش شاشة بتنادي عليها،
والفرق بين نسختين من نفس الملف كان بيتعمل بالعين. الحوار ده بياخد الجدول
المفتوح كنسخة أولى، وملف تاني كنسخة تانية، ومفتاح الصف اللي بيتقارن بيه،
وبيعرض: صفوف اتضافت · صفوف اتشالت · صفوف اتغيّرت (وبأي عمود)، وبعدين يصدّر.

قاعدة: **المفتاح المكرر مش بيتخمّن**. لو المفتاح مش وحيد في أي ناحية، الفرق
بيقول كده وما بيدّعيش إنه عرف الصف الصح.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from omni.analysis.diff import diff_rows
from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.core.sql_ident import quote_name
from omni.format.reasons import arabic_reason
from omni.ingest import ingest
from omni.storage.xlsx_stream import export_sheet_rows
from omni.ui.components.buttons import Button
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.fields import SelectField

__all__ = ["CompareDialog", "records_of_table"]

#: أقصى عدد صفوف بيتقارن: الفرق على ٥٠ ألف صف بلا فايدة، وأول ٥٠ ألف بيكفي.
COMPARE_ROWS = 50_000


def shown_value(value: Any) -> str:
    """الخلية زي ما بتتعرض: المقارنة على اللي المستخدم شايفه مش على نوع البايثون.

    الجدول المفتوح بيرجّع النص «100» والملف التاني بيرجّع الرقم 100؛ الاتنين
    بيتعرضوا «100»، فمقارنة النوع كانت بتطلع «صف اتغيّر» قبل وبعد زي بعض.
    """
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def records_of_connection(connection: Any, source: str) -> list[dict[str, Any]]:
    """صفوف الجدول المفتوح كقواميس، بعناوين أعمدته."""
    described = connection.execute(f"DESCRIBE {quote_name(source)}").fetchall()
    columns = [str(row[0]) for row in described]
    rows = connection.execute(
        f"SELECT * FROM {quote_name(source)} LIMIT {COMPARE_ROWS}"  # noqa: S608
    ).fetchall()
    return [
        {name: shown_value(value) for name, value in zip(columns, row, strict=False)}
        for row in rows
    ]


def records_of_table(table: Any) -> list[dict[str, Any]]:
    """صفوف جدول Arrow (اللي `omni.ingest` بيرجّعه) كقواميس."""
    return [
        {name: shown_value(value) for name, value in record.items()} for record in table.to_pylist()
    ]


class CompareDialog(QDialog):
    """حوار «قارن نسختين»: الملف التاني، والمفتاح، والفرق على الشاشة."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: Any = None
    ) -> None:
        """اختر المفتاح من أعمدة الجدول المفتوح، والملف التاني من القرص."""
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowTitle(t("shell.compare.title"))
        self.resize(1000, 620)
        self._connection = connection
        self._source = source
        self._columns = list(columns)
        self._other: Path | None = None
        self._diff: Any = None
        self._rows: list[dict[str, Any]] = []

        self.summary = QLabel(t("shell.compare.empty"), self)
        self.summary.setObjectName("CardSub")
        self.summary.setWordWrap(True)

        self.key_picker = SelectField(t("shell.compare.key"), self._columns, "light", self)
        self.file_button = Button(t("shell.compare.pick_file"), "secondary", parent=self)
        self.file_button.setObjectName("ComparePickFile")
        self.file_button.clicked.connect(self.choose_file)
        self.run_button = Button(t("shell.compare.run"), "primary", parent=self)
        self.run_button.setObjectName("CompareRun")
        self.run_button.clicked.connect(self.compare)
        self.export_button = Button(t("shell.compare.export"), "secondary", parent=self)
        self.export_button.setObjectName("CompareExport")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.choose_export)

        buttons = QWidget(self)
        layout_row = QHBoxLayout(buttons)
        layout_row.setContentsMargins(0, 0, 0, 0)
        layout_row.addWidget(self.key_picker, 2)
        layout_row.addWidget(self.file_button, 0)
        layout_row.addWidget(self.export_button, 0)
        layout_row.addWidget(self.run_button, 0)

        self.table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column(
                    "kind", t("shell.compare.columns.kind"), kind="text", align="start", width=110
                ),
                Column(
                    "key", t("shell.compare.columns.key"), kind="text", align="start", width=160
                ),
                Column(
                    "field",
                    t("shell.compare.columns.field"),
                    kind="text",
                    align="start",
                    width=140,
                ),
                Column("before", t("shell.compare.columns.before"), kind="text", align="start"),
                Column("after", t("shell.compare.columns.after"), kind="text", align="start"),
            ],
            rows=[],
            mode="light",
            page_size=20,
            parent=self,
            label=t("shell.compare.title"),
        )

        layout = QVBoxLayout(self)
        layout.addWidget(buttons)
        layout.addWidget(self.summary)
        layout.addWidget(self.table, 1)

    # ---------------------------------------------------------------- inputs

    def choose_file(self) -> Path | None:
        """اختار الملف اللي بيتقارن بالجدول المفتوح."""
        chosen, _filter = QFileDialog.getOpenFileName(
            self, t("shell.compare.pick_file"), "", "*.xlsx *.xlsm *.csv"
        )
        if not chosen:
            return None
        self._other = Path(chosen)
        self.summary.setText(t("shell.compare.picked", name=self._other.name))
        return self._other

    def set_other(self, path: str | Path) -> None:
        """حدّد الملف التاني من غير الحوار — للاختبار وللسكربتات."""
        self._other = Path(path)

    def key_column(self) -> str:
        """عمود المفتاح اللي الصفوف بتتقارن بيه."""
        return str(self.key_picker.combo.currentText())

    # --------------------------------------------------------------- compare

    def compare(self) -> Any:  # noqa: PLR0911 - كل رفض له سببه ورسالته
        """اقارن النسختين واعرض الفرق. بيرجّع `TableDiff` أو None."""
        if self._other is None:
            self._refuse(t("shell.compare.needs_file"))
            return None
        key = self.key_column()
        if not key:
            self._refuse(t("shell.compare.needs_key"))
            return None
        try:
            before = records_of_connection(self._connection, self._source)
        except Exception as error:
            self._refuse(t("shell.compare.failed", reason=arabic_reason(error)))
            return None
        try:
            result = ingest(self._other)
            [table] = result.tables
            after = records_of_table(table.table)
        except Exception as error:
            self._refuse(t("shell.compare.failed", reason=arabic_reason(error)))
            return None
        if not before or key not in before[0]:
            self._refuse(t("shell.compare.key_missing", name=key))
            return None
        if after and key not in after[0]:
            self._refuse(t("shell.compare.key_missing", name=key))
            return None
        diff = diff_rows(before, after, key=key)
        self._diff = diff
        self._rows = self._rows_of(diff)
        self.table.set_rows(self._rows)
        self.export_button.setEnabled(True)
        self.summary.setText(self._sentence(diff))
        return diff

    def diff(self) -> Any:
        """حصيلة آخر مقارنة، للاختبار والعرض."""
        return self._diff

    def rows(self) -> list[dict[str, Any]]:
        """صفوف جدول الفرق."""
        return [dict(row) for row in self._rows]

    def _refuse(self, message: str) -> None:
        """مفيش مقارنة: الحصيلة بتقول السبب والجدول بيفضل فاضي."""
        self._diff = None
        self._rows = []
        self.table.set_rows([])
        self.export_button.setEnabled(False)
        self.summary.setText(message)

    def _rows_of(self, diff: Any) -> list[dict[str, Any]]:
        """الفرق كصفوف جدول: مضاف · مشال · متغيّر (عمود لكل تغيير)."""
        rows: list[dict[str, Any]] = []
        for key in diff.added:
            rows.append(
                {
                    "kind": t("shell.compare.kind.added"),
                    "key": key,
                    "field": "",
                    "before": "",
                    "after": "",
                }
            )
        for key in diff.removed:
            rows.append(
                {
                    "kind": t("shell.compare.kind.removed"),
                    "key": key,
                    "field": "",
                    "before": "",
                    "after": "",
                }
            )
        for change in diff.changed:
            for field in change.changes:
                rows.append(
                    {
                        "kind": t("shell.compare.kind.changed"),
                        "key": change.key,
                        "field": field.name,
                        "before": shown_value(field.before),
                        "after": shown_value(field.after),
                    }
                )
        for position, row in enumerate(rows, start=1):
            row["index"] = position
        return rows

    def _sentence(self, diff: Any) -> str:
        """سطر الحصيلة: الأعداد بصيغتها، وتحذير لو المفتاح مش وحيد."""
        parts = [
            t(
                "shell.compare.summary",
                added=count_of(len(diff.added), "shell.compare.noun.row", latin=True),
                removed=count_of(len(diff.removed), "shell.compare.noun.row", latin=True),
                changed=count_of(len(diff.changed), "shell.compare.noun.row", latin=True),
                same=count_of(diff.unchanged, "shell.compare.noun.row", latin=True),
            )
        ]
        if diff.duplicate_keys:
            parts.append(t("shell.compare.duplicate_keys", count=f"{len(diff.duplicate_keys):,}"))
        if not diff.total_changes:
            parts.append(t("shell.compare.no_change"))
        return " • ".join(parts)

    # ---------------------------------------------------------------- export

    def choose_export(self) -> Path | None:
        """اختار ملف التصدير واكتب الفرق."""
        if self._diff is None:
            return None
        suggested = str(Path.home() / "compare.xlsx")
        chosen, _filter = QFileDialog.getSaveFileName(
            self, t("shell.compare.export_title"), suggested, "Excel (*.xlsx)"
        )
        if not chosen:
            return None
        target = Path(chosen)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        return self.export(target)

    def export(self, target: str | Path) -> Path:
        """اكتب الفرق في إكسل: نوع التغيير · المفتاح · العمود · قبل · بعد."""
        if self._diff is None:
            raise ValueError("no comparison to export")
        header = [
            t("shell.compare.columns.kind"),
            t("shell.compare.columns.key"),
            t("shell.compare.columns.field"),
            t("shell.compare.columns.before"),
            t("shell.compare.columns.after"),
        ]
        body: list[list[Any]] = [header]
        for row in self._rows:
            body.append([row["kind"], row["key"], row["field"], row["before"], row["after"]])
        body.append([])
        body.append([self._sentence(self._diff)])
        path = Path(target)
        export_sheet_rows([(t("shell.compare.sheet"), body)], path, right_to_left=True)
        return path
