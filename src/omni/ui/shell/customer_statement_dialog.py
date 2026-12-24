"""كشف حساب عميل: حركات العميل وأرصدتها التراكمية، من الجدول المفتوح.

`omni.reporting.statements.customer_statement` بتبني تقرير صفحات كامل، واللي
كان ناقص هو الطريق من الجدول المفتوح للشاشة. الحوار ده بياخد الجدول المفتوح،
ويسأل عن الأعمدة اللي بيلعب كل واحد دورها (تاريخ · مدين · دائن · رصيد · بيان)،
ويحسب الرصيد التراكمي: كل رصيد = اللي قبله + مدين − دائن، وأول حركة = الرصيد
الافتتاحي + حركتها، وآخر رصيد = الختامي.

القاعدة: **لو الجدول فيه عمود رصيد مطبوع والرقم المحسوب يخالفه، السطر بيتعلَّم
ومابيتصدّرش كأنه سليم.** كشف حساب برصيد مش مطابق أسوأ من كشف مش موجود.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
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

from omni.branding.catalog import t
from omni.core.sql_ident import quote_name
from omni.format.numbers import to_numerals as counts_digits
from omni.reporting.statements_from_table import (
    BALANCE_NAMES,
    CREDIT_NAMES,
    CUSTOMER_NAMES,
    DATE_NAMES,
    DEBIT_NAMES,
    DOCUMENT_NAMES,
)
from omni.storage.xlsx_stream import export_sheet_rows
from omni.ui.components.buttons import Button
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.fields import Field, SelectField
from omni.ui.components.numbers import format_amount

__all__ = ["CustomerStatementDialog", "read_statement_rows"]

#: أسماء الأعمدة اللي بتدل على الدور. الأسماء نفسها في وحدة التقارير
#: (`omni.reporting.statements_from_table`)، لأن الشاشة ما بتحملش نص عربي
#: بإيدها — ولا كلمة عمود.
_ROLE_WORDS: dict[str, tuple[str, ...]] = {
    "date": DATE_NAMES,
    "debit": DEBIT_NAMES,
    "credit": CREDIT_NAMES,
    "balance": BALANCE_NAMES,
    "description": DOCUMENT_NAMES,
    "customer": CUSTOMER_NAMES,
}


def _role_of(column: str) -> str:
    """دور العمود من اسمه، أو فاضي لو الاسم مش معروف."""
    folded = column.strip().lower()
    for role, words in _ROLE_WORDS.items():
        if any(folded == word.lower() for word in words):
            return role
    for role, words in _ROLE_WORDS.items():
        if any(word.lower() in folded for word in words):
            return role
    return ""


def _money(value: Any) -> Decimal | None:  # noqa: PLR0911 - كل نوع خلية ليه مساره
    """رقم من خلية الجدول، أو None لو الخلية مش رقم."""
    if value is None or value == "":
        return Decimal(0)
    if isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    text = str(value).strip().replace(",", "")
    if not text or text in {"-", "—"}:
        return Decimal(0)
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def _cells(connection: Any, source: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """عناوين الجدول وصفوفه كما هي في القاعدة."""
    described = connection.execute(f"DESCRIBE {quote_name(source)}").fetchall()
    columns = [str(row[0]) for row in described]
    rows = connection.execute(f"SELECT * FROM {quote_name(source)}").fetchall()  # noqa: S608
    return columns, list(rows)


def read_statement_rows(
    columns: list[str],
    rows: list[tuple[Any, ...]],
    *,
    date_column: str,
    debit_column: str,
    credit_column: str,
    balance_column: str = "",
    description_column: str = "",
    opening: Any = "0",
) -> dict[str, Any]:
    """ارصدة تراكمية لكل حركة، وتحقّق من عمود الرصيد المطبوع.

    بيرجّع قاموس فيه الصفوف (`rows`)، الرصيد الافتتاحي والختامي كنص، عدد
    الصفوف اللي رصيدها المطبوع مش مطابق (`mismatches`)، وأول/آخر تاريخ.
    """
    opening_value = _money(opening)
    if opening_value is None:
        raise ValueError(t("shell.customer_statement.bad_opening", value=str(opening)))
    index = {name: position for position, name in enumerate(columns)}
    for role, name in (
        ("date", date_column),
        ("debit", debit_column),
        ("credit", credit_column),
    ):
        if not name:
            raise ValueError(
                t(
                    "shell.customer_statement.pick_column",
                    role=t(f"shell.customer_statement.columns.{role}"),
                )
            )
        if name not in index:
            raise ValueError(t("shell.customer_statement.missing_column", name=name))
    order = index[date_column]
    ordered = sorted(
        rows,
        key=lambda row: (str(row[order] or ""), [str(cell) for cell in row]),
    )
    running = opening_value
    out: list[dict[str, Any]] = []
    mismatches = 0
    for position, row in enumerate(ordered, start=1):
        debit = _money(row[index[debit_column]])
        credit = _money(row[index[credit_column]])
        if debit is None or credit is None:
            raise ValueError(
                t("shell.customer_statement.unreadable_amount", row=counts_digits(position))
            )
        running = running + debit - credit
        printed = None
        if balance_column and balance_column in index:
            printed = _money(row[index[balance_column]])
        matches = printed is None or printed == running
        if not matches:
            mismatches += 1
        out.append(
            {
                "index": position,
                "date": str(row[order] or ""),
                "description": (
                    str(row[index[description_column]] or "")
                    if description_column and description_column in index
                    else ""
                ),
                "debit": format_amount(debit, 2) if debit else "",
                "credit": format_amount(credit, 2) if credit else "",
                "balance": format_amount(running, 2),
                "printed": "" if printed is None else format_amount(printed, 2),
                "check": t("shell.customer_statement.matches")
                if matches
                else t("shell.customer_statement.mismatch"),
                "_matches": matches,
            }
        )
    return {
        "rows": out,
        "opening": format_amount(opening_value, 2),
        "closing": format_amount(running, 2),
        "mismatches": mismatches,
        "first": out[0]["date"] if out else "",
        "last": out[-1]["date"] if out else "",
    }


class CustomerStatementDialog(QDialog):
    """حوار كشف حساب عميل: الأعمدة والرصيد الافتتاحي، ثم الجدول والتصدير."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: Any = None
    ) -> None:
        """اختار الأعمدة المتوقعة من أسمائها، وسيب الباقي للمستخدم."""
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowTitle(t("shell.customer_statement.title"))
        self.resize(1000, 620)
        self._connection = connection
        self._source = source
        self._columns = list(columns)
        self._statement: dict[str, Any] | None = None
        self.result_table: list[dict[str, Any]] = []

        self.summary = QLabel(t("shell.customer_statement.empty"), self)
        self.summary.setObjectName("CardSub")
        self.summary.setWordWrap(True)

        detected = {_role_of(name): name for name in self._columns if _role_of(name)}
        self._pickers: dict[str, SelectField] = {}
        form = QWidget(self)
        form_layout = QHBoxLayout(form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        for role, key, title_key in (
            ("date", "date", "shell.customer_statement.columns.date"),
            ("debit", "debit", "shell.customer_statement.columns.debit"),
            ("credit", "credit", "shell.customer_statement.columns.credit"),
            ("balance", "balance", "shell.customer_statement.columns.balance"),
            ("description", "description", "shell.customer_statement.columns.description"),
        ):
            choices = ["", *self._columns]
            picker = SelectField(t(title_key), choices, "light", form)
            wanted = detected.get(role, "")
            if wanted:
                index = picker.combo.findText(wanted)
                if index >= 0:
                    picker.combo.setCurrentIndex(index)
            self._pickers[key] = picker
            form_layout.addWidget(picker, 1)

        self.opening = Field(t("shell.customer_statement.opening"), "0", "light", self)

        self.build_button = Button(t("shell.customer_statement.build"), "primary", parent=self)
        self.build_button.setObjectName("CustomerStatementBuild")
        self.build_button.clicked.connect(self.build_statement)
        self.export_button = Button(t("shell.customer_statement.export"), "secondary", parent=self)
        self.export_button.setObjectName("CustomerStatementExport")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.choose_export)

        buttons = QWidget(self)
        buttons_layout = QHBoxLayout(buttons)
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        buttons_layout.addWidget(self.opening, 1)
        buttons_layout.addWidget(self.export_button, 0)
        buttons_layout.addWidget(self.build_button, 0)

        self.table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column(
                    "date",
                    t("shell.customer_statement.columns.date"),
                    kind="text",
                    width=120,
                ),
                Column(
                    "description",
                    t("shell.customer_statement.columns.description"),
                    kind="text",
                    prose=True,
                ),
                Column(
                    "debit", t("shell.customer_statement.columns.debit"), kind="number", align="end"
                ),
                Column(
                    "credit",
                    t("shell.customer_statement.columns.credit"),
                    kind="number",
                    align="end",
                ),
                Column(
                    "balance",
                    t("shell.customer_statement.columns.balance"),
                    kind="number",
                    align="end",
                ),
                Column(
                    "check",
                    t("shell.customer_statement.columns.check"),
                    kind="text",
                    align="center",
                    width=110,
                ),
            ],
            rows=[],
            mode="light",
            page_size=20,
            parent=self,
            label=t("shell.customer_statement.title"),
        )

        layout = QVBoxLayout(self)
        layout.addWidget(form)
        layout.addWidget(buttons)
        layout.addWidget(self.summary)
        layout.addWidget(self.table, 1)

    # --------------------------------------------------------------- values

    def chosen(self, key: str) -> str:
        """العمود المختار لدور معيّن."""
        return str(self._pickers[key].combo.currentText())

    def build_statement(self) -> dict[str, Any] | None:
        """احسب الكشف واعرضه. بيرجّع الحصيلة أو None لو المدخلات ناقصة."""
        try:
            columns, rows = _cells(self._connection, self._source)
            statement = read_statement_rows(
                columns,
                rows,
                date_column=self.chosen("date"),
                debit_column=self.chosen("debit"),
                credit_column=self.chosen("credit"),
                balance_column=self.chosen("balance"),
                description_column=self.chosen("description"),
                opening=self.opening.text.strip() or "0",
            )
        except ValueError as error:
            self._statement = None
            self.result_table = []
            self.table.set_rows([])
            self.export_button.setEnabled(False)
            self.summary.setText(str(error))
            return None
        self._statement = statement
        self.result_table = [dict(row) for row in statement["rows"]]
        self.table.set_rows(self.result_table)
        self.export_button.setEnabled(True)
        parts = [
            t(
                "shell.customer_statement.summary",
                rows=counts_digits(len(self.result_table)),
                opening=statement["opening"],
                closing=statement["closing"],
            )
        ]
        if statement["mismatches"]:
            parts.append(
                t(
                    "shell.customer_statement.mismatch_note",
                    count=counts_digits(statement["mismatches"]),
                )
            )
        self.summary.setText(" • ".join(parts))
        return statement

    def statement(self) -> dict[str, Any] | None:
        """حصيلة آخر كشف، للاختبار والعرض."""
        return self._statement

    # --------------------------------------------------------------- export

    def choose_export(self) -> Path | None:
        """اختار ملف التصدير واكتب الكشف."""
        if self._statement is None:
            return None
        suggested = str(Path.home() / "customer-statement.xlsx")
        chosen, _ = QFileDialog.getSaveFileName(
            self, t("shell.customer_statement.export_title"), suggested, "Excel (*.xlsx)"
        )
        if not chosen:
            return None
        target = Path(chosen)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        return self.export(target)

    def export(self, target: str | Path) -> Path:
        """اكتب الكشف في إكسل: الافتتاحي، الحركات بأرصدتها، والختامي."""
        statement = self._statement
        if statement is None:
            raise ValueError("no statement to export")
        header = [
            t("shell.customer_statement.columns.date"),
            t("shell.customer_statement.columns.description"),
            t("shell.customer_statement.columns.debit"),
            t("shell.customer_statement.columns.credit"),
            t("shell.customer_statement.columns.balance"),
            t("shell.customer_statement.columns.check"),
        ]
        body: list[list[Any]] = [
            [t("shell.customer_statement.export_opening"), "", "", "", statement["opening"], ""],
            header,
        ]
        for row in self.result_table:
            body.append(
                [
                    row["date"],
                    row["description"],
                    row["debit"],
                    row["credit"],
                    row["balance"],
                    row["check"],
                ]
            )
        body.append(
            [t("shell.customer_statement.export_closing"), "", "", "", statement["closing"], ""]
        )
        if statement["mismatches"]:
            body.append(
                [
                    t(
                        "shell.customer_statement.mismatch_note",
                        count=counts_digits(statement["mismatches"]),
                    ),
                    "",
                    "",
                    "",
                    "",
                    "",
                ]
            )
        path = Path(target)
        export_sheet_rows([(t("shell.customer_statement.sheet"), body)], path, right_to_left=True)
        return path
