"""رسم خط تفاعلي جوه البرنامج: تكبير بعجلة الماوس، سحب، وقيمة تحت المؤشر.

البند `P1-45` بيطلب رسم لملايين النقط **من غير ما يجمّد الواجهة**، والبند `P1-48`
بيطلب مسار تفاعلي. الرسم هنا بيحل الاتنين جوه التطبيق نفسه: السلسلة بتتقلل بـLTTB
(`omni.viz.aggregate.downsample_series`) قبل ما تتخزن للعرض، فاللي بيترسم عشرين
ألف نقطة مهما كان طول السلسلة، والتقليل **معلن** فوق الرسم (مش مخفي)، والتكبير
والسحب بيشتغلوا على المدى مش على النقط كلها.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import QWidget

from omni.format.numbers import number_text
from omni.ui import b_theme
from omni.viz.aggregate import MIN_LTTB_POINTS, downsample_series
from omni.viz.axis import axis_ticks

#: أقصى عدد نقط بيوصل للرسم. فوقه LTTB بيقلّل، والرسم بيقول إنه قلّل.
DEFAULT_TARGET_POINTS = 20_000


@dataclass(frozen=True, slots=True)
class HoverReading:
    """القيمة اللي تحت المؤشر: التسمية والقيمة وموضعها في السلسلة."""

    index: int
    label: str
    value: float


class InteractiveLineChart(QWidget):
    """خط تفاعلي: عجلة الماوس تزوّم، السحب يحرّك، والوقوف يقول القيمة."""

    hovered = Signal(int)

    def __init__(self, parent: Any = None) -> None:
        """رسم فاضي، بمحور واحد ومؤشر بيتتبع الماوس."""
        super().__init__(parent)
        self.setObjectName("interactiveLineChart")
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self._labels: list[str] = []
        self._values: np.ndarray = np.zeros(0, dtype=float)
        self._source_points = 0
        self._visible = 1.0  # نسبة المدى المعروض من السلسلة
        self._offset = 0.0  # بداية المدى كنسبة
        self._hover: HoverReading | None = None
        self._mode = "light"
        self._dragging = False
        self._drag_from = QPoint()
        self._drag_offset = 0.0
        self._reduction_note = ""
        self._shape = "line"

    # ---- البيانات ------------------------------------------------------
    def set_series(
        self,
        series: Sequence[tuple[str, float]],
        *,
        target: int = DEFAULT_TARGET_POINTS,
    ) -> int:
        """يحط السلسلة (تسمية، قيمة) ويقلّلها لو طويلة، ويرجّع عدد النقط المعروضة."""
        pairs = [(str(label), float(value)) for label, value in series]
        self._source_points = len(pairs)
        if not pairs:
            self._labels = []
            self._values = np.zeros(0, dtype=float)
            self._reduction_note = ""
            self._visible = 1.0
            self._offset = 0.0
            self.update()
            return 0
        positions = [float(index) for index in range(len(pairs))]
        values = [value for _label, value in pairs]
        # ودجت ضيّق بيحسب هدف صغير (٢ مثلاً)؛ الحد الأدنى بيتحط هنا عشان الرسم
        # ما يضربش بدل ما يرسم، والسلسلة القصيرة أصلاً مش محتاجة تقليل.
        wanted = min(max(int(target), MIN_LTTB_POINTS), len(pairs))
        xs, ys, reduction = downsample_series(positions, values, wanted)
        # التسميات بتتختار بنفس مؤشرات التقليل عشان كل نقطة تفضل معاها تسميتها.
        keep = np.searchsorted(np.asarray(positions), xs).clip(0, len(pairs) - 1)
        self._labels = [pairs[int(index)][0] for index in keep]
        self._values = np.asarray(ys, dtype=float)
        self._reduction_note = (
            f"معروض {reduction.target_points:,} من {reduction.source_points:,} نقطة (LTTB)"
            if reduction.source_points > reduction.target_points
            else ""
        )
        self._visible = 1.0
        self._offset = 0.0
        self._hover = None
        self.update()
        return len(self._values)

    def points(self) -> tuple[list[str], np.ndarray]:
        """التسميات والقيم اللي بترسم فعلًا."""
        return list(self._labels), self._values.copy()

    def reduction_note(self) -> str:
        """جملة التقليل المعروضة فوق الرسم (فاضية لو مفيش تقليل)."""
        return self._reduction_note

    def source_points(self) -> int:
        """طول السلسلة قبل التقليل."""
        return self._source_points

    # ---- التفاعل -------------------------------------------------------
    def visible_range(self) -> tuple[int, int]:
        """المدى المعروض من السلسلة كنطاق فهارس [أول، آخر)."""
        count = len(self._values)
        if count == 0:
            return (0, 0)
        span = max(round(count * self._visible), 2)
        start = round(self._offset * count)
        start = max(0, min(start, max(count - span, 0)))
        return (start, start + span)

    def zoom_factor(self) -> float:
        """كام مرة اتزوّم الرسم (١ = كل السلسلة)."""
        return 1.0 / self._visible if self._visible > 0 else 1.0

    def zoom(self, factor: float) -> float:
        """يزوّم حوالين النص (factor > 1 يقرّب)، ويرجّع النسبة الجديدة."""
        if factor <= 0:
            raise ValueError("factor must be positive")
        self._visible = float(
            min(max(self._visible / factor, 2.0 / max(len(self._values), 2)), 1.0)
        )
        start, _end = self.visible_range()
        self._offset = start / max(len(self._values), 1)
        self.update()
        return self.zoom_factor()

    def pan(self, fraction: float) -> float:
        """يحرّك المدى بنسبة من طول السلسلة، ويرجّع البداية الجديدة."""
        self._offset = float(min(max(self._offset + fraction, 0.0), 1.0 - self._visible))
        self.update()
        return self._offset

    def reading_at(self, position: QPoint) -> HoverReading | None:
        """القيمة الأقرب لنقطة على الشاشة، أو ``None`` لو المؤشر بره الرسم."""
        start, end = self.visible_range()
        count = end - start
        if count <= 0:
            return None
        left, _top, right, _bottom = self._plot()
        if not (left <= position.x() <= right):
            return None
        x0, _x1, step = self._layout(count)
        if step <= 0:
            return None
        index = min(start + max(round((position.x() - x0) / step), 0), end - 1)
        local = index - start
        if not 0 <= local < len(self._values[start:end]):
            return None
        return HoverReading(
            index=index,
            label=self._labels[index] if index < len(self._labels) else str(index),
            value=float(self._values[index]),
        )

    def shape(self) -> str:
        """الشكل اللي بيترسم: ``line`` لسلسلة متصلة، ``bars`` لفئات منفصلة."""
        return self._shape

    def set_shape(self, shape: str) -> str:
        """يختار الشكل: خط للسلاسل المتصلة (تواريخ/فترات)، وأعمدة للفئات.

        الخط بين فئات منفصلة بيوحي باستمرار مش موجود: خط بين «نقص» و«خطأ» ممكن
        يتقرا اتجاه، والحقيقة إنهم فئات مالهاش ترتيب.
        """
        if shape not in ("line", "bars"):
            raise ValueError("shape must be 'line' or 'bars'")
        self._shape = shape
        self.update()
        return self._shape

    def tick_values(self) -> list[float]:
        """علامات المحور الرأسي: أرقام مستديرة من ``axis_ticks`` مش من البيانات."""
        start, end = self.visible_range()
        values = self._values[start:end]
        if len(values) == 0:
            return []
        return axis_ticks([float(value) for value in values])

    def set_theme(self, mode: str) -> None:
        """يرسم بألوان الوضع الحالي (فاتح/غامق)."""
        self._mode = mode
        self.update()

    # ---- الأحداث -------------------------------------------------------
    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 - اسم Qt
        """عجلة الماوس: فوق تقرّب، تحت تبعّد."""
        self.zoom(1.25 if event.angleDelta().y() > 0 else 0.8)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - اسم Qt
        """بداية السحب."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_from = event.position().toPoint()
            self._drag_offset = self._offset

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:  # noqa: N802 - اسم Qt
        """نهاية السحب."""
        self._dragging = False

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - اسم Qt
        """السحب بيحرّك المدى، والوقوف بيسجّل القيمة."""
        position = event.position().toPoint()
        if self._dragging:
            left, _top, right, _bottom = self._plot()
            shift = (self._drag_from.x() - position.x()) / max(right - left, 1)
            self._offset = float(min(max(self._drag_offset + shift, 0.0), 1.0 - self._visible))
            self.update()
            return
        reading = self.reading_at(position)
        self._hover = reading
        self.hovered.emit(reading.index if reading else -1)
        self.update()

    def leaveEvent(self, _event: Any) -> None:  # noqa: N802 - اسم Qt
        """المؤشر خرج: القيمة بتتشال."""
        self._hover = None
        self.hovered.emit(-1)
        self.update()

    # ---- الرسم ---------------------------------------------------------
    def _plot(self) -> tuple[int, int, int, int]:
        """مستطيل الرسم داخل الودجت: يسار، فوق، يمين، تحت.

        الهامش تحت واسع عشان أسماء الفئات تحت الأعمدة، واليمين فيه هامش متساوي
        مع الشمال عشان آخر عمود مايتقصّش على حرف الودجت.
        """
        return (self._pad(), 28, self.width() - 16, self.height() - 44)

    def _layout(self, count: int) -> tuple[float, float, float]:
        """حدود رسم السلسلة: أول موضع، آخر موضع، والمسافة بين نقطتين.

        الأعمدة بتاخد نص خانة هامش من كل ناحية، فالأول والتالي بيتقروا كاملين.
        """
        left, _top, right, _base = self._plot()
        if count <= 0:
            return (left, right, 0.0)
        if self._shape == "bars":
            slot = (right - left) / count
            return (left + slot / 2, right - slot / 2, slot)
        return (left, right, (right - left) / max(count - 1, 1))

    def _pad(self) -> int:
        """مساحة أرقام المحور الرأسي على جهة القراءة."""
        return 64

    def _value_y(self, value: float, *, low: float, high: float, top: int, base: int) -> int:
        """مكان قيمة على المحور الرأسي."""
        span = high - low
        if span <= 0:
            return base
        return int(base - (value - low) / span * (base - top))

    def _paint_axis(
        self,
        painter: QPainter,
        tokens: dict[str, str],
        *,
        low: float,
        high: float,
        left: int,
        top: int,
        right: int,
        base: int,
        ticks: list[float],
    ) -> None:
        """المحور: خط القاعدة، خط الصفر، وعلامات مستديرة على جهة القراءة."""
        painter.setPen(QPen(QColor(tokens["border_subtle"]), 1, Qt.PenStyle.DashLine))
        painter.drawLine(left, base, right, base)
        painter.drawLine(left, top, left, base)
        for step in ticks:
            y = self._value_y(step, low=low, high=high, top=top, base=base)
            painter.setPen(QPen(QColor(tokens["text_faint"])))
            # صيغة الرقم مكانها وحدة الأرقام، مش سطر جوّه الرسم.
            places = 0 if float(step).is_integer() else 2
            label = number_text(step, "number", places=places)
            painter.drawText(QRect(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight, label)
        self._paint_categories(painter, tokens, base=base)

    def _paint_categories(
        self,
        painter: QPainter,
        tokens: dict[str, str],
        *,
        base: int,
    ) -> None:
        """أسماء الفئات تحت المحور، مقصوصة بميل لو ماكانش فيه مكان."""
        start, end = self.visible_range()
        count = end - start
        if count <= 0 or not self._labels:
            return
        x0, _x1, step = self._layout(count)
        metrics = painter.fontMetrics()
        width = max(int(step * 0.95), 24)
        painter.setPen(QPen(QColor(tokens["text_secondary"])))
        shown = count if self._shape == "bars" else min(count, 6)
        stride = 1 if self._shape == "bars" else max(count // shown, 1)
        for local in range(0, count, stride):
            index = start + local
            if index >= len(self._labels):
                break
            text = metrics.elidedText(self._labels[index], Qt.TextElideMode.ElideRight, width)
            centre = int(x0 + local * step)
            # آخر تسمية كانت بتتقص على حد الودجت («2026-0»): المستطيل بيتزق
            # جوه الحد بدل ما يخرج عنه.
            left = min(max(centre - width // 2, 0), max(self.width() - width, 0))
            painter.drawText(
                QRect(left, base + 6, width, 18),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                text,
            )

    def _paint_series(
        self,
        painter: QPainter,
        tokens: dict[str, str],
        values: np.ndarray,
        *,
        low: float,
        high: float,
        left: int,
        top: int,
        right: int,
        base: int,
    ) -> None:
        """السلسلة: أعمدة للفئات، وخط للنقط المتصلة."""
        painter.setPen(QPen(QColor(tokens["accent_primary"]), 2))
        x0, _x1, step_x = self._layout(len(values))
        if self._shape == "bars":
            width = max(int(step_x * 0.6), 2)
            # العمود بيبدأ من **خط الصفر** مش من قاع الرسم: قاع الرسم هو أدنى علامة
            # على المحور، والرسم بيه من هناك كان بيطلّع أعمدة معلّقة من الصفر لتحت.
            zero_y = self._value_y(0.0, low=low, high=high, top=top, base=base)
            for index, value in enumerate(values):
                x = int(x0 + index * step_x)
                y = self._value_y(float(value), low=low, high=high, top=top, base=base)
                painter.fillRect(
                    QRect(x - width // 2, min(y, zero_y), width, abs(zero_y - y)),
                    QColor(tokens["accent_primary"]),
                )
            painter.setPen(QPen(QColor(tokens["border_default"]), 1))
            painter.drawLine(left, zero_y, right, zero_y)
            return
        previous: tuple[int, int] | None = None
        for index, value in enumerate(values):
            point = (
                int(left + index * step_x),
                self._value_y(float(value), low=low, high=high, top=top, base=base),
            )
            if previous is not None:
                painter.drawLine(previous[0], previous[1], point[0], point[1])
            previous = point

    def _paint_hover(
        self,
        painter: QPainter,
        tokens: dict[str, str],
        values: np.ndarray,
        *,
        low: float,
        high: float,
        left: int,
        top: int,
        right: int,
        base: int,
    ) -> None:
        """نقطة المؤشر وقيمتها فوق الرسم."""
        if self._hover is None:
            return
        start, _end = self.visible_range()
        local = self._hover.index - start
        if not 0 <= local < len(values):
            return
        x0, _x1, step_x = self._layout(len(values))
        x = int(x0 + local * step_x)
        y = self._value_y(float(values[local]), low=low, high=high, top=top, base=base)
        painter.setPen(QPen(QColor(tokens["text_primary"]), 1))
        painter.setBrush(QColor(tokens["accent_primary"]))
        painter.drawEllipse(QPoint(x, y), 4, 4)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        text = f"{self._hover.label}: {number_text(self._hover.value, 'number', places=2)}"
        box = QRect(left, max(top - 4, 0), right - left, 20)
        painter.drawText(box, Qt.AlignmentFlag.AlignLeft, text)

    def paintEvent(self, _event: Any) -> None:  # noqa: N802 - اسم Qt
        """يرسم المحور والسلسلة والتقليل والقيمة اللي تحت المؤشر."""
        tokens = b_theme.tokens()["color"][self._mode]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(tokens["bg_surface"]))
        left, top, right, base = self._plot()
        start, end = self.visible_range()
        values = self._values[start:end]
        if len(values) == 0:
            painter.setPen(QPen(QColor(tokens["text_faint"])))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "مفيش بيانات للرسم")
            painter.end()
            return
        # المدى بيتوسّع لعلامات المحور نفسها: العلامة المستديرة اللي فوق أعلى قيمة
        # أو تحت أقل قيمة لازم تبان، وإلا المحور بيقول أرقام مش على الرسم.
        ticks = self.tick_values()
        low = float(min([values.min(), 0.0, *(ticks[:1] or [0.0])]))
        high = float(max([values.max(), 0.0, *(ticks[-1:] or [0.0])]))
        if high == low:
            high = low + 1.0
        self._paint_axis(
            painter,
            tokens,
            low=low,
            high=high,
            left=left,
            top=top,
            right=right,
            base=base,
            ticks=ticks,
        )
        self._paint_series(
            painter, tokens, values, low=low, high=high, left=left, top=top, right=right, base=base
        )
        self._paint_hover(
            painter, tokens, values, low=low, high=high, left=left, top=top, right=right, base=base
        )
        if self._reduction_note:
            painter.setPen(QPen(QColor(tokens["text_faint"])))
            painter.drawText(
                QRect(left, self.height() - 20, right - left, 18),
                Qt.AlignmentFlag.AlignRight,
                self._reduction_note,
            )
        painter.end()
