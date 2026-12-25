"""«ليه القيمة دي كده؟»: سجل التوحيد لكل قيمة في العمود، بالخطوات والشرح.

`omni.normalization` بترجّع لكل قيمة سجلًا: القيمة الأصلية، اللي اتوحّدت،
الخطوات (كل قاعدة ورقمها واللي عملته)، وجملة عربية بتشرح النتيجة. الطبقة دي
كانت بتشتغل جوه الاستيراد ومفيش شاشة بتوريها، فاللي بيسأل «ليه الاسم اتكتب
كده؟» ما كانش يلاقي جواب.

الشاشة دي بتاخد عمود من الجدول المفتوح، وتوري أول N قيمة مختلفة بسجلها.
مفيش تخمين: النوع إما تختاره بنفسك، أو «تلقائي» بيجرّب رقم ← تاريخ ← اسم
وبيقول على أي أساس اختار.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.branding.catalog import t
from omni.core.sql_ident import quote_name
from omni.format.reasons import arabic_reason
from omni.normalization.dates import read_date
from omni.normalization.names import read_name
from omni.normalization.numbers import read_number
from omni.normalization.text import normalize_arabic_text
from omni.storage.xlsx_stream import export_sheet_rows
from omni.ui.components.buttons import Button
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.fields import SelectField

__all__ = ["ExplainDialog", "explain_value"]

#: أقصى عدد قيم مختلفة بتتشرح في مرة: العمود كله شرحه مش مقروء.
EXPLAIN_VALUES = 200

#: الأنواع اللي الشاشة بتعرفها، وترتيب «تلقائي».
KINDS: tuple[str, ...] = ("auto", "number", "date", "name", "text")


def _steps(trace: Any) -> str:
    """الخطوات اللي غيّرت القيمة فعلًا، بأرقام قواعدها."""
    changed = [step for step in getattr(trace, "steps", ()) if step.changed]
    if not changed:
        return ""
    return " → ".join(f"{step.rule_id}: {step.after}" for step in changed)


def explain_value(text: str | None, kind: str = "auto") -> dict[str, Any]:
    """سجل قيمة واحدة: الأصلية · الموحدة · الخطوات · الشرح · النوع اللي اشتغل."""
    raw = "" if text is None else str(text)
    if kind in ("auto", "number"):
        number = read_number(raw)
        if kind == "number" or number.ok:
            return {
                "original": raw,
                "value": "" if number.value is None else str(number.value),
                "steps": _steps(number.trace),
                "explanation": number.explain_ar(),
                "kind": t("shell.explain.kind.number"),
            }
    if kind in ("auto", "date"):
        date = read_date(raw)
        if kind == "date" or date.ok:
            return {
                "original": raw,
                "value": "" if date.value is None else date.value.isoformat(),
                "steps": _steps(date.trace),
                "explanation": date.explain_ar(),
                "kind": t("shell.explain.kind.date"),
            }
    if kind in ("auto", "name"):
        name = read_name(raw)
        if kind == "name" or name.key:
            return {
                "original": raw,
                "value": name.key,
                "steps": _steps(name.trace),
                "explanation": name.explain_ar(),
                "kind": t("shell.explain.kind.name"),
            }
    normalized = normalize_arabic_text(raw)
    return {
        "original": raw,
        "value": normalized.key,
        "steps": _steps(normalized.trace),
        "explanation": normalized.explain_ar(),
        "kind": t("shell.explain.kind.text"),
    }


class ExplainDialog(QDialog):
    """حوار الشرح: عمود ونوع، وجدول بكل قيمة وسجلها."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: Any = None
    ) -> None:
        """اختار العمود والنوع، ثم «اشرح»."""
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowTitle(t("shell.explain.title"))
        self.resize(1120, 640)
        self._connection = connection
        self._source = source
        self._columns = list(columns)
        self._rows: list[dict[str, Any]] = []

        self.summary = QLabel(t("shell.explain.empty"), self)
        self.summary.setObjectName("CardSub")
        self.summary.setWordWrap(True)

        self.column_picker = SelectField(t("shell.explain.column"), self._columns, "light", self)
        self.kind_picker = SelectField(
            t("shell.explain.kind"),
            [t(f"shell.explain.kind.{kind}") for kind in KINDS],
            "light",
            self,
        )
        self.run_button = Button(t("shell.explain.run"), "primary", parent=self)
        self.run_button.setObjectName("ExplainRun")
        self.run_button.clicked.connect(self.explain)
        self.export_button = Button(t("shell.explain.export"), "secondary", parent=self)
        self.export_button.setObjectName("ExplainExport")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.choose_export)

        controls = QWidget(self)
        row = QHBoxLayout(controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.column_picker, 2)
        row.addWidget(self.kind_picker, 1)
        row.addWidget(self.export_button, 0)
        row.addWidget(self.run_button, 0)

        self.table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column("original", t("shell.explain.columns.original"), kind="text", align="start"),
                Column("value", t("shell.explain.columns.value"), kind="text", align="start"),
                Column(
                    "kind", t("shell.explain.columns.kind"), kind="text", align="start", width=90
                ),
                Column(
                    "steps",
                    t("shell.explain.columns.steps"),
                    kind="text",
                    align="start",
                    width=210,
                ),
                Column(
                    "explanation",
                    t("shell.explain.columns.explanation"),
                    kind="text",
                    align="start",
                    prose=True,
                ),
            ],
            rows=[],
            mode="light",
            page_size=20,
            parent=self,
            label=t("shell.explain.title"),
        )

        layout = QVBoxLayout(self)
        layout.addWidget(controls)
        layout.addWidget(self.summary)
        layout.addWidget(self.table, 1)

    # ---------------------------------------------------------------- inputs

    def column(self) -> str:
        """العمود المختار."""
        return str(self.column_picker.combo.currentText())

    def kind(self) -> str:
        """النوع المختار (`auto` أو نوع صريح)."""
        index = self.kind_picker.combo.currentIndex()
        return KINDS[index] if 0 <= index < len(KINDS) else "auto"

    def set_kind(self, kind: str) -> None:
        """اختار النوع بالإسم — للاختبار."""
        self.kind_picker.combo.setCurrentIndex(KINDS.index(kind))

    def values(self, limit: int = EXPLAIN_VALUES) -> list[str]:
        """أول قيم مختلفة في العمود، بترتيب ظهورها."""
        name = self.column()
        if not name:
            return []
        query = (
            f"SELECT DISTINCT CAST({quote_name(name)} AS VARCHAR) AS value "  # noqa: S608
            f"FROM {quote_name(self._source)} "
            f"WHERE {quote_name(name)} IS NOT NULL LIMIT {limit}"
        )
        return [str(row[0]) for row in self._connection.execute(query).fetchall()]

    # ---------------------------------------------------------------- explain

    def explain(self) -> list[dict[str, Any]]:
        """اشرح كل قيمة في العمود، واعرض الجدول. بيرجّع الصفوف."""
        if not self.column():
            self._refuse(t("shell.explain.needs_column"))
            return []
        try:
            values = self.values()
        except Exception as error:
            self._refuse(t("shell.explain.failed", reason=arabic_reason(error)))
            return []
        if not values:
            self._refuse(t("shell.explain.no_values", column=self.column()))
            return []
        kind = self.kind()
        rows = []
        for position, value in enumerate(values, start=1):
            record = explain_value(value, kind)
            record["index"] = position
            rows.append(record)
        self._rows = rows
        self.table.set_rows(rows)
        self.export_button.setEnabled(True)
        changed = sum(1 for row in rows if row["original"] != row["value"])
        self.summary.setText(
            t(
                "shell.explain.summary",
                count=f"{len(rows):,}",
                changed=f"{changed:,}",
                column=self.column(),
            )
        )
        return rows

    def rows(self) -> list[dict[str, Any]]:
        """صفوف جدول الشرح."""
        return [dict(row) for row in self._rows]

    def _refuse(self, message: str) -> None:
        """مفيش شرح: السبب مكتوب والجدول فاضي."""
        self._rows = []
        self.table.set_rows([])
        self.export_button.setEnabled(False)
        self.summary.setText(message)

    # ---------------------------------------------------------------- export

    def choose_export(self) -> Path | None:
        """اختار ملف التصدير واكتب الشرح."""
        if not self._rows:
            return None
        suggested = str(Path.home() / "explain-values.xlsx")
        chosen, _filter = QFileDialog.getSaveFileName(
            self, t("shell.explain.export_title"), suggested, "Excel (*.xlsx)"
        )
        if not chosen:
            return None
        target = Path(chosen)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        return self.export(target)

    def export(self, target: str | Path) -> Path:
        """اكتب الشرح في إكسل: الأصلية · الموحدة · النوع · الخطوات · الشرح."""
        if not self._rows:
            raise ValueError("nothing to export")
        header = [
            t("shell.explain.columns.original"),
            t("shell.explain.columns.value"),
            t("shell.explain.columns.kind"),
            t("shell.explain.columns.steps"),
            t("shell.explain.columns.explanation"),
        ]
        body: list[list[Any]] = [header]
        for row in self._rows:
            body.append(
                [row["original"], row["value"], row["kind"], row["steps"], row["explanation"]]
            )
        path = Path(target)
        export_sheet_rows([(t("shell.explain.sheet"), body)], path, right_to_left=True)
        return path
