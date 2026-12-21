"""كارت «تحليل النوع»: أرقام نوع المستند من الجدول المستورد، ومعاها مصادرها.

الملف هو اللي بيقول هو إيه (فاتورة/عقد/بنود)، والكارت ده بيحطّ التحليل اللي
يخصه فوق شاشة التحليل: سطر حصيلة، وسطور أحكام (مطابقة/ناقص/أعمار)، وسطور
تفاصيل كل واحدة فيها رقم الصف أو مرجع الفاتورة.

مفيش رقم هنا مكتوب بإيد: الكارت بيعرض تقريرًا اتحسب على نفس الجدول المفتوح.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import QLabel

from omni.branding.catalog import t
from omni.ui.components.cards import Card

__all__ = ["KindCard"]

#: أقصى عدد سطور تفاصيل بيتعرضوا: القايمة الطويلة بتتحول جدول، والكارت مش جدول.
MAX_DETAIL_LINES = 6


class KindCard(Card):
    """كارت واحد بيعرض تحليل النوع اللي الملف اتعرف عليه."""

    def __init__(self, theme_name: str = "light", parent: Any = None) -> None:
        """ابني الكارت فاضي ومخفي لحد ما نوع معروف يجي بتحليله."""
        super().__init__(t("shell.kind_card.title"), theme_name, parent, stretch=False)
        self._kind_label = QLabel("", self)
        self._kind_label.setObjectName("CardSub")
        self._headline = QLabel("", self)
        self._headline.setWordWrap(True)
        self._lines = [QLabel("", self) for _ in range(3)]
        for line in self._lines:
            line.setObjectName("CardSub")
            line.setWordWrap(True)
        self._details = QLabel("", self)
        self._details.setObjectName("CardSub")
        self._details.setWordWrap(True)
        self.add(self._kind_label)
        self.add(self._headline)
        for line in self._lines:
            self.add(line)
        self.add(self._details)
        self._report: Any = None
        self._kind = ""
        self.setVisible(False)

    def show_report(self, kind: str, label: str, report: Any) -> bool:
        """اعرض تقرير النوع: اسمه، وحصيلته، وأحكامه، وتفاصيله."""
        if report is None or not getattr(report, "usable", False):
            self.clear()
            return False
        self._kind = kind
        self._report = report
        self._kind_label.setText(label)
        self._headline.setText(report.headline())
        sentences = [
            report.matching_sentence() if hasattr(report, "matching_sentence") else "",
            report.missing_sentence() if hasattr(report, "missing_sentence") else "",
            report.dates_sentence() if hasattr(report, "dates_sentence") else "",
            report.sign_sentence() if hasattr(report, "sign_sentence") else "",
            report.aging_sentence() if hasattr(report, "aging_sentence") else "",
        ]
        unique = list(dict.fromkeys(sentence for sentence in sentences if sentence))
        shown = unique[: len(self._lines)]
        for line, sentence in zip(self._lines, shown, strict=False):
            line.setText(sentence)
            line.setVisible(True)
        for line in self._lines[len(shown) :]:
            line.setText("")
            line.setVisible(False)
        details = list(getattr(report, "details", lambda: ())())
        self._details.setText("\n".join(details[:MAX_DETAIL_LINES]))
        self._details.setVisible(bool(details))
        self.setVisible(True)
        return True

    def clear(self) -> None:
        """مفيش نوع معروف: الكارت بيتخفي بدل ما يفضل فاضي."""
        self._report = None
        self._kind = ""
        self._kind_label.setText("")
        self._headline.setText("")
        for line in self._lines:
            line.setText("")
        self._details.setText("")
        self.setVisible(False)

    @property
    def report(self) -> Any:
        """التقرير المعروض — للتستات وللتقرير."""
        return self._report

    def text(self) -> str:
        """كل اللي الكارت بيقوله في سطر واحد — للتستات."""
        parts = [self._kind_label.text(), self._headline.text()]
        parts.extend(line.text() for line in self._lines if line.text())
        if self._details.text():
            parts.append(self._details.text())
        return " ".join(part for part in parts if part)
