"""شاشة التحليل: ما في الجدول المفتوح فعلًا، لا نسخة من اللوحة.

اللوحة تعرض أرقامًا مختارة ومخططًا يُضغط عليه. هذه الشاشة تعرض الجدول نفسه:
صفوفه كما هي، في جدول يُقرأ ويُمرَّر، وفوقه سطر الحصيلة. وتحت الجدول لوحة
«تفاصيل الصف والمصدر»: لكل عمود نوعه، ونسبة الفراغ فيه، وعدد قيمه المختلفة،
وأكثر قيمه تكرارًا. ثم ارتباط أقوى عمودين رقميين، ثم الشواذ على حدود Tukey، ثم
ترتيب أكثر القيم ظهورًا في أول عمود نصي.

كل رقم هنا محسوب من `omni.analysis.profile.profile_frame` و
`omni.analysis.anomaly.iqr_flags` على نفس الإطار المعروض. لا رقم مكتوب بيد، ولا
صورة ملصقة: لو تغيّر الجدول تغيّر كل سطر في الشاشة.
"""

from __future__ import annotations

from typing import Any, Final

import polars as pl
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QVBoxLayout,
)

from omni.analysis.anomaly import iqr_flags
from omni.analysis.money_flow import MoneyReport, analyse_money
from omni.analysis.profile import profile_frame
from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.format.numbers import number_text
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable, _as_number
from omni.ui.shell.kind_card import KindCard

__all__ = ["AnalysisScreen"]

#: هامش كارت «تعريف الأعمدة» حول الجدول والعناوين (نفس محتوى الكارت).
NOTE_PADDING: Final = 28

#: أقل عدد قيم يسمح بحساب حدود IQR؛ أقل من ذلك لا يكفي لحكم على شاذ.
MIN_FENCE_VALUES = 4

#: أقل عدد أعمدة رقمية يسمح بحساب ارتباط.
MIN_CORRELATION_COLUMNS = 2

#: أنواع الأعمدة اللي الكتالوج بيسميها. النوع اللي مش هنا بيتقال عليه «غير معروف».
_KIND_KEYS = frozenset({"numeric", "money", "text", "date", "boolean", "other"})

#: مفاتيح كتالوج أعمدة جدول الأعمدة، بالترتيب الذي تُعرض به.
COLUMN_HEADER_KEYS = (
    "shell.analysis.columns.column",
    "shell.analysis.columns.kind",
    "shell.analysis.columns.nulls",
    "shell.analysis.columns.distinct",
    "shell.analysis.columns.top",
)

#: كم قيمة تُعرض في ترتيب أكثر القيم ظهورًا.
RANKING_SIZE = 5

#: كم شاذًا يُسمّى في الشاشة؛ الباقي يُعدّ فقط.
NAMED_ANOMALIES = 3


#: مفتاح عمود الترقيم في جدول الشاشة؛ مش عمود في الملف.
INDEX_COLUMN = "index"


class AnalysisScreen(TokenWidget):
    """تحليل الجدول المفتوح: توزيعات، ارتباط، شواذ، وترتيب."""

    def __init__(  # noqa: PLR0915 - بناء الشاشة كلها في مكان واحد أقرأ
        self, frame: Any = None, theme_name: str = "light", parent: Any = None
    ) -> None:
        """شاشة فارغة تقول إنها تنتظر جدولًا، ثم تُملأ بـ`set_frame`."""
        super().__init__(theme_name, parent)
        self.setObjectName("analysisScreen")
        self._theme = theme_name
        self._frame = frame
        self._rows: list[tuple[str, str, str, str, str]] = []
        self._kinds: dict[str, str] = {}
        self._data_columns: list[str] = []
        self._anomalies: list[str] = []
        self._summary = ""
        self._correlation = ""

        # الجسم هو الجدول: stretch=False بتخلّي الكارت يسلّم المساحة للجسم.
        self._card = Card(t("shell.analysis.title"), theme_name, self, stretch=False)
        self._summary_label = QLabel(t("shell.analysis.empty"), self._card)
        self._summary_label.setObjectName("CardSub")

        # الجدول في وسط الشاشة هو بيانات الجدول المفتوح: صف لكل صف، زي التصميم.
        # تعريف الأعمدة مكانه لوحة «تفاصيل الصف والمصدر» تحت، مش هنا.
        self._table = DataTable(
            columns=[
                Column(
                    INDEX_COLUMN,
                    t("shell.analysis.columns.index"),
                    kind="number",
                    align="end",
                )
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=self._card,
        )
        # الترقيم في التصميم عمود «#»، فرأس الجدول الرأسي بتاع Qt هيكرره.
        self._table.view.verticalHeader().setVisible(False)
        self._profile = DataTable(
            columns=[
                Column("column", t(COLUMN_HEADER_KEYS[0]), kind="text", align="start"),
                Column("kind", t(COLUMN_HEADER_KEYS[1]), kind="text", align="start"),
                Column("nulls", t(COLUMN_HEADER_KEYS[2]), kind="number"),
                Column("distinct", t(COLUMN_HEADER_KEYS[3]), kind="number", decimals=0),
                Column("top", t(COLUMN_HEADER_KEYS[4]), kind="text", align="start"),
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=None,
            # الجدول بارتفاع محتواه: الكارت اللي حواليه بياخد قد الأعمدة بالظبط
            # بدل ما يقصّ آخر صفوفها ورا شريط تمرير جوه كارت بارتفاع ثابت.
            fit_content=True,
        )
        self._correlation_label = QLabel("", self._card)
        self._correlation_label.setObjectName("CardSub")
        self._anomaly_label = QLabel("", self._card)
        self._anomaly_label.setObjectName("CardSub")
        self._money_direction = "expense"
        self._money: MoneyReport | None = None
        self._ranking_label = QLabel("", self._card)
        self._ranking_label.setObjectName("CardSub")
        for label in (
            self._correlation_label,
            self._anomaly_label,
            self._ranking_label,
        ):
            label.setWordWrap(True)

        self._card.add(self._summary_label)
        self._card.add(self._table)

        # القراءة التحليلية (الارتباط والشواذ والترتيب) مكانها مع تفاصيل الأعمدة،
        # عشان الجدول ياخد الارتفاع كله زي التصميم.
        self._details = Card(
            t("shell.analysis.details.title"), theme_name, self, stretch=True, header=True
        )
        # تعريف الأعمدة مرجع مش شغل: مطوي افتراضيًا، والجدول بياخد الارتفاع.
        self._profile_visible = False
        self._profile_toggle = Button(
            t("shell.analysis.profile.show"), "secondary", parent=self._details
        )
        self._profile_toggle.clicked.connect(self.toggle_profile)
        self._details.add_header_widget(self._profile_toggle)
        self._profile.setVisible(False)
        self._details.add(self._profile)
        self._details.add(self._correlation_label)
        self._details.add(self._anomaly_label)
        self._details.add(self._ranking_label)

        # الصفحة بتتمرّر رأسيًا: على ٩٠٠px كارت التعريف بيتزنق تحت حاجته
        # (٢٥١ من ٣٧٧)، فيرسم عناوينه فوق جدول الأعمدة — تراكب نص. بالتمرير
        # كل كارت بياخد ارتفاعه، ومفيش عنصر بيرسم فوق عنصر.
        self._layout = QVBoxLayout(self)
        # الهوامش الرأسية أصغر من الأفقية: ١٢px فوق و١٢ تحت كانوا بيدفعوا
        # الصفحة ١٢px فوق مساحة التاب على ١٠٢٤×٧٦٨، والفرق مش باين للعين.
        self._layout.setContentsMargins(
            self.tokens.space["md"],
            4,
            self.tokens.space["md"],
            4,
        )
        self._layout.setSpacing(0)
        # كارت تحليل النوع فوق: بيظهر لما الملف يتعرف عليه (فاتورة/عقد/بنود)،
        # وبيختفي على الملف اللي نوعه مش معروف — مفيش كارت فاضي.
        self.kind_card = KindCard(theme_name, self)
        self._layout.addWidget(self.kind_card, 0)
        self._layout.addWidget(self._card, 1)
        # الكارت اللي فوق بيتنازل عن الارتفاع للوحة التعريف: الجدول بيمرّر جواه،
        # ولو التعريف طلع بره الشاشة يبقى القارئ بيدوّر عليه بشريط تمرير.
        self._card.setMinimumHeight(0)
        self._table.setMinimumHeight(0)
        # لوحة التعريف بارتفاع محتواها دايمًا، والجدول هو اللي ياخد الباقي:
        # على الشاشة الكبيرة الجدول يتمدد، وعلى الصغيرة الجدول هو اللي يمرّر
        # جواه، مش الصفحة.
        self._details.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        # لوحة التعريف بارتفاع محتواها: كل الأعمدة ظاهرة، ومفيش تمرير جوه كارت
        # مقصوص. الحد الأقصى القديم كان بيقصّ الصفوف الأخيرة.
        self._details.setMaximumHeight(16777215)
        self._layout.addWidget(self._details, 0)

        self._refit_page()

        if frame is not None:
            self.set_frame(frame)

    @staticmethod
    def _top_of(frame: Any, column: Any) -> str:
        """أكثر قيمة ظهورًا في العمود — للأرقام كمان، مش للنص بس.

        التوصيف كان بيسيب «الأكثر تكرارًا = —» لكل عمود رقمي، مع إن نفس
        القيمة مطبوعة في العمود النصي اللي جانبه. الأرقام بتتقرا بنفس الصيغة
        اللي الجدول بيعرض بيها، عشان 12.0 ما تطلعش «12.0» جنب «12».
        """
        if column.top_values:
            return str(column.top_values[0][0])
        if column.kind not in {"numeric", "money"}:
            return "—"
        try:
            counts = frame.get_column(column.name).drop_nulls().value_counts(sort=True)
        except Exception:  # عمود مش قابل للعد: بيتساب «—» مش صفر
            return "—"
        if counts.height == 0:
            return "—"
        value = counts[0, 0]
        number = _as_number(value)
        return f"{number:g}" if number is not None else str(value)

    def _note_labels(self) -> tuple[Any, ...]:
        """عناوين القراءة التحليلية اللي تحت جدول الأعمدة."""
        return (
            self._correlation_label,
            self._anomaly_label,
            self._ranking_label,
        )

    def _refit_page(self) -> int:
        """بلّغ النافذة إن ارتفاع الصفحة اتغيّر، فتعيد قياس التمرير.

        لوحة «تعريف الأعمدة» بتكبر بعد ما البيانات توصل (٣٧٧px بدل ٢٥١)، والنافذة
        كانت بتفضل على المقاس القديم فبتضغط الكارت لحد ما عناوينه ترسم فوق
        جدول الأعمدة. النداء ده بيخلّي تمرير الصفحة يعرف الارتفاع الجديد.
        """
        window = self.window()
        fit = getattr(window, "_fit_content_to_viewport", None)
        if fit is None:
            return 0
        return int(fit())

    # -- ما تعرضه الشاشة، للاختبار وللقراءة -------------------------------

    def rows(self) -> list[tuple[str, str, str, str, str]]:
        """سطر لكل عمود: الاسم، النوع، نسبة الفراغ، القيم المختلفة، أكثر قيمة."""
        return list(self._rows)

    def data_rows(self) -> int:
        """كم صف بيانات مرسوم في جدول الشاشة الآن."""
        return self._table.view.model().rowCount() if self._table.view.model() else 0

    def data_columns(self) -> list[str]:
        """أعمدة الجدول المفتوح كما تُعرض في جدول الشاشة."""
        return list(self._data_columns)

    def anomalies(self) -> list[str]:
        """الشواذ المسمّاة، بوصف كل واحد منها."""
        return list(self._anomalies)

    def summary(self) -> str:
        """سطر الحصيلة: عدد الصفوف والأعمدة والتكرار."""
        return self._summary

    def correlation(self) -> str:
        """سطر الارتباط بين أقوى عمودين رقميين، أو سبب غيابه."""
        return self._correlation

    def ranking(self) -> str:
        """سطر ترتيب أكثر القيم ظهورًا في أول عمود نصي."""
        return self._ranking_label.text()

    def has_source(self) -> bool:
        """هل الشاشة دي شايفة جدول مفتوح دلوقتي."""
        return self._frame is not None

    def set_source(self, connection: Any, source: str) -> int:
        """اقرأ الجدول المفتوح من اتصاله، ثم احسب عليه.

        هذا هو مسار الشاشة الحقيقي: نفس الاتصال ونفس العرض الذي يقرأ منه
        الجدول المعروض، فلا يمكن أن تعرض الشاشة رقمًا عن جدول آخر.
        """
        frame = connection.execute(f"SELECT * FROM {source}").pl()  # noqa: S608 - source is an identifier
        return self.set_frame(frame)

    # -- الحساب ----------------------------------------------------------

    def set_frame(self, frame: Any) -> int:
        """أعد حساب كل سطر من الإطار المعطى، وأرجع عدد أسطر الأعمدة."""
        self._frame = frame
        if frame is None:
            self._rows, self._anomalies = [], []
            self._summary, self._correlation = "", ""
            self._summary_label.setText(t("shell.analysis.empty"))
            self._correlation_label.setText("")
            self._anomaly_label.setText("")
            self._ranking_label.setText("")
            self._money = None
            self._rebuild_table()
            return 0

        profile = profile_frame(frame)
        self._kinds = {column.name: column.kind for column in profile.profiles}
        # كل عدّاد بياخد صيغته: «3 صفوف» مش «3 صفًا» و«صفّان» مش «2 صف» (DF-190).
        # سطر واحد: العدّاد ثم المبلغ. «مفيش صفوف مكررة» شرح مكانه مش هنا —
        # الصفوف المكررة بتتقال لما تبقى موجودة، وسطر طويل بياخد صفوف الجدول.
        duplicates = (
            t(
                "shell.analysis.summary.duplicates",
                duplicates=count_of(
                    profile.duplicate_rows,
                    "shell.analysis.noun.duplicates",
                    latin=True,
                    group=True,
                ),
            )
            if profile.duplicate_rows
            # «مفيش مكرر» جزء من الحصيلة زي عدد الصفوف: السطر كان بيسيبها لما
            # مفيش مكرر، فالمستخدم ما كانش عارف إذا اتفحصت ولا لأ.
            else t("shell.analysis.summary.no_duplicates")
        )
        self._money = analyse_money(frame, direction=self._money_direction)
        self._summary = t(
            "shell.analysis.summary.line",
            rows=count_of(profile.rows, "shell.analysis.noun.rows", latin=True, group=True),
            columns=count_of(profile.columns, "shell.analysis.noun.columns", latin=True),
            duplicates=duplicates,
            money=self._money_text(self._money),
        )
        self._rows = [
            (
                column.name,
                # الخانة كانت بتطبع `column.kind` الإنجليزي (numeric/money) في
                # جدول عربي؛ النوع ليه اسم عربي في الكتالوج، والمجهول بيقول
                # إنه مجهول بدل ما يطبع كلمة إنجليزي.
                (
                    t(f"shell.analysis.kind.{column.kind}")
                    if column.kind in _KIND_KEYS
                    else t("shell.analysis.kind.other")
                ),
                f"{column.null_share:.0%}",
                str(column.distinct),
                self._top_of(frame, column),
            )
            for column in profile.profiles
        ]
        self._correlation = self._correlate(frame, profile)
        self._anomalies = self._find_anomalies(frame, profile)

        self._correlation_label.setText(self._correlation)
        self._anomaly_label.setText(
            " · ".join(self._anomalies) if self._anomalies else t("shell.analysis.anomalies.none")
        )
        self._ranking_label.setText(self._rank(profile))
        self._money = analyse_money(frame, direction=self._money_direction)
        # سطر واحد فيه العدّاد والمبلغ مع بعض.
        self._summary_label.setText(self._summary.replace("{money}", self._money_text(self._money)))
        self._rebuild_table()
        # الكارت بياخد أدنى ارتفاعه الحقيقي بعد ما الأعمدة اتعرّفت: من غيره
        # التخطيط بيضغطه (٢٥١ من ٣٧٧) وعناوينه ترسم فوق جدول الأعمدة.
        # القيد على تخطيط الكارت نفسه: `Card.minimumSizeHint` بيرجّع ١٤٣px بس
        # لأن الجدول جوّاه بيقدر ينضغط، والتخطيط بيضغطه لعناوين فوق الصفوف.
        # SetMinimumSize بيخلّي الكارت يساوي أدنى احتياج أطفاله فعلًا.
        self._sync_details_height()
        self._refit_page()
        return len(self._rows)

    def show_kind_report(self, kind: str, label: str, report: Any) -> bool:
        """اعرض تحليل نوع الملف فوق شاشة التحليل (فاتورة/عقد/بنود)."""
        return self.kind_card.show_report(kind, label, report)

    def clear_kind_report(self) -> None:
        """نوع مش معروف: الكارت بيتخفي، والشاشة تفضل زي ما هي."""
        self.kind_card.clear()

    def set_money_direction(self, direction: str) -> int:
        """مصاريف ولا إيرادات: الكلمة في السطر بتتغيّر، والحساب واحد."""
        if direction not in {"expense", "revenue"} or direction == self._money_direction:
            return 0
        self._money_direction = direction
        if self._frame is not None:
            # السطر بيتبني من الأرقام المعروفة، مش بتقطيع نص السطر القديم:
            # التقطيع كان بياخد «عمود» بدل «عمودين» فيبوّظ القالب (DF-190).
            self._summary = self._summary_with_money()
            self._summary_label.setText(self._summary)
        return 1

    def _summary_with_money(self) -> str:
        """سطر الحصيلة بعد ما اتجاه الفلوس اتغيّر، من نفس عدّادات الشاشة."""
        profile = profile_frame(self._frame)
        self._money = analyse_money(self._frame, direction=self._money_direction)
        duplicates = (
            t(
                "shell.analysis.summary.duplicates",
                duplicates=count_of(
                    profile.duplicate_rows,
                    "shell.analysis.noun.duplicates",
                    latin=True,
                    group=True,
                ),
            )
            if profile.duplicate_rows
            else t("shell.analysis.summary.no_duplicates")
        )
        return t(
            "shell.analysis.summary.line",
            rows=count_of(profile.rows, "shell.analysis.noun.rows", latin=True, group=True),
            columns=count_of(profile.columns, "shell.analysis.noun.columns", latin=True),
            duplicates=duplicates,
            money=self._money_text(self._money),
        )

    def _money_text(self, report: MoneyReport) -> str:
        """سطر المبلغ: الإجمالي، مجموع أكبر بند، وأكبر شهر — أرقام بلا شرح.

        «مجموع «رواتب» 288,000.00» مش «أكبر بند»: الرقم ده تجميع صفوف، والصف
        الواحد في الجدول 96,000.00 — من غير كلمة «مجموع» القارئ بيفتكر الرقم غلط.
        """
        if not report.usable:
            return t("shell.analysis.money.none")
        total = number_text(report.total, "money")
        word = "expense_short" if report.direction == "expense" else "revenue_short"
        parts = [t(f"shell.analysis.money.{word}", total=total)]
        if report.lines:
            top = report.lines[0]
            parts.append(
                t(
                    "shell.analysis.money.top",
                    label=top.label,
                    amount=number_text(top.amount, "money"),
                    share=f"{top.share:.1f}",
                )
            )
        if report.months:
            biggest = max(report.months, key=lambda line: line.amount)
            parts.append(
                t(
                    "shell.analysis.money.month_short",
                    month=biggest.label,
                    amount=number_text(biggest.amount, "money"),
                )
            )
        return " · ".join(part for part in parts if part)

    @property
    def money(self) -> MoneyReport | None:
        """آخر تحليل مبلغ اتعرض على الشاشة."""
        return self._money

    def toggle_profile(self) -> bool:
        """اعرض/اطوِ تعريف الأعمدة، وأعد حساب ارتفاع اللوحة بعده."""
        self._profile_visible = not self._profile_visible
        self._profile.setVisible(self._profile_visible)
        self._profile_toggle.setText(
            t(
                "shell.analysis.profile.hide"
                if self._profile_visible
                else "shell.analysis.profile.show"
            )
        )
        self._sync_details_height()
        self._refit_page()
        return self._profile_visible

    def _sync_details_height(self) -> None:
        """ارتفاع اللوحة على قد اللي ظاهر منها: التعريف لو مفتوح، والملاحظات دايمًا."""
        profile_height = self._profile.height() if self._profile_visible else 0
        self._details.setMinimumHeight(
            profile_height
            + sum(label.sizeHint().height() for label in self._note_labels())
            + NOTE_PADDING
        )

    def set_priority(self, kinds: tuple[str, ...]) -> int:
        """قدّم في جدول التوصيف أنواع الأعمدة اللي تهم نوع الملف.

        المحاسبي بيبدأ بالمبالغ، والهندسي بالأرقام والوحدات، والنص بالنص.
        الترتيب بيغيّر اللي القارئ بيشوفه أولًا، ومابيشيلش عمود.
        """
        if not kinds or not self._rows:
            return 0
        order = {kind: index for index, kind in enumerate(kinds)}
        # النوع المخزّن في الصف نص عربي معروض؛ بنقارن بمفتاحه الإنجليزي.
        keys = dict(self._kinds)
        self._rows.sort(key=lambda row: order.get(keys.get(row[0], "other"), len(order)))
        self._rebuild_table()
        return len(self._rows)

    def _numeric_columns(self, profile: Any) -> list[str]:
        """أسماء الأعمدة الرقمية، بترتيب ظهورها في الجدول."""
        return [column.name for column in profile.profiles if column.kind in {"numeric", "money"}]

    def _correlate(self, frame: Any, profile: Any) -> str:
        """أقوى ارتباط بين عمودين رقميين، بالأسماء لا بالأرقام فقط."""
        numeric = self._numeric_columns(profile)
        if len(numeric) < MIN_CORRELATION_COLUMNS:
            return t("shell.analysis.correlation.needs_two")
        best: tuple[float, str, str] | None = None
        for index, first in enumerate(numeric):
            for second in numeric[index + 1 :]:
                try:
                    value = frame.select(
                        pl.corr(frame[first].cast(float), frame[second].cast(float))
                    ).item()
                except (pl.exceptions.ComputeError, pl.exceptions.InvalidOperationError):
                    # عمود لا يقبل التحويل إلى رقم لا يدخل في الارتباط.
                    continue
                if value is None:
                    continue
                strength = abs(float(value))
                if best is None or strength > abs(best[0]):
                    best = (float(value), first, second)
        if best is None:
            return t("shell.analysis.correlation.not_enough")
        value, first, second = best
        return t(
            "shell.analysis.correlation.value",
            first=first,
            second=second,
            value=f"{value:+.2f}",
        )

    def _find_anomalies(self, frame: Any, profile: Any) -> list[str]:
        """شواذ IQR لكل عمود رقمي، مع اسم العمود."""
        found: list[str] = []
        for name in self._numeric_columns(profile):
            values = [float(value) for value in frame[name].drop_nulls().to_list()]
            if len(values) < MIN_FENCE_VALUES:
                continue
            try:
                flags = iqr_flags(values)
            except ValueError:
                continue
            for flag in flags[:NAMED_ANOMALIES]:
                # جملة عربية، لا نص الاستثناء الإنجليزي: القارئ يقرأ «القيمة 900
                # خارج الحد» لا `value 900 is 885.812 outside the fence`.
                found.append(
                    t(
                        "shell.analysis.anomaly",
                        name=name,
                        value=f"{flag.value:g}",
                        distance=f"{flag.score:.2f}",
                    )
                )
        return found

    def _rank(self, profile: Any) -> str:
        """أكثر القيم ظهورًا في أول عمود نصي، بعددها."""
        for column in profile.profiles:
            if column.kind != "text" or not column.top_values:
                continue
            ranked = " · ".join(
                f"{value} ({count})" for value, count in column.top_values[:RANKING_SIZE]
            )
            return t("shell.analysis.ranking", column=column.name, ranked=ranked)
        return t("shell.analysis.ranking.none")

    @staticmethod
    def _totals_for(frame: Any, numeric: set[str]) -> dict[str, Any]:
        """مجموع كل عمود رقمي، بمفتاح العمود اللي الجدول بيرسمه (``c<رقم>``)."""
        totals: dict[str, Any] = {}
        for position, name in enumerate(frame.columns):
            if str(name) not in numeric:
                continue
            column = frame.get_column(name)
            # العمود الرقمي بيتجمع؛ اللي مش قابل للجمع بيتساب فاضي، مش صفر.
            value = column.drop_nulls().sum() if column.dtype.is_numeric() else None
            if value is not None:
                totals[f"c{position}"] = value
        return totals

    def _rebuild_table(self) -> None:
        """ارسم بيانات الجدول المفتوح، واملأ لوحة تفاصيل الأعمدة."""
        self._rebuild_data()
        keys = ("column", "kind", "nulls", "distinct", "top")
        self._profile.set_rows([dict(zip(keys, cells, strict=False)) for cells in self._rows])

    def _rebuild_data(self) -> None:
        """جدول الشاشة: صف لكل صف في الجدول المفتوح، وعمود لكل عمود فيه."""
        frame = self._frame
        if frame is None or not len(frame):
            self._data_columns = []
            self._table.set_columns(
                [
                    Column(
                        INDEX_COLUMN,
                        t("shell.analysis.columns.index"),
                        kind="number",
                        align="end",
                    )
                ]
            )
            self._table.set_rows([])
            self._table.set_total(None)
            return
        numeric = {name for name, kind in self._kinds.items() if kind in {"numeric", "money"}}
        columns = [Column(INDEX_COLUMN, t("shell.analysis.columns.index"), kind="index")]
        for position, name in enumerate(frame.columns):
            columns.append(
                Column(
                    f"c{position}",
                    str(name),
                    kind="number" if name in numeric else "text",
                    align="end" if name in numeric else "start",
                )
            )
        self._data_columns = [str(name) for name in frame.columns]
        # الصفوف القديمة بعرض الملف القديم: لو الأعمدة اتغيّرت (ملف تاني، أو
        # عمود مشتق جديد) لازم تتمسح قبل ما الجدول يعيد الرسم، وإلا الصف
        # بستة قيم بيتقري على عشرة أعمدة.
        self._table.set_rows([])
        self._table.set_columns(columns)
        self._table.set_rows(
            [[row_number, *list(values)] for row_number, values in enumerate(frame.rows(), start=1)]
        )
        # صف «الإجمالي» بيتحسب من نفس الجدول اللي على الشاشة: أي عمود رقمي
        # (وأي عمود مشتق جديد بقى رقمي) بياخد مجموعه. الصف كان بيترسم فاضي
        # لأن محدش كان بيحسبه أصلًا.
        self._table.set_total(self._totals_for(frame, numeric))
