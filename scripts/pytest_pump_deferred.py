"""بلجن pytest بيحرّق الحذف المؤجّل بعد كل تست.

`deleteLater()` بيحجز الحذف في `DeferredDelete`، والـevent loop الحقيقي بيحرقه.
التستات ما بتشغّلش event loop، فالويدجت اللي التستات بتحجزها للحذف بتفضل عايشة
لآخر العملية — وده يفسّر تراكم العملية في السويت الكاملة (`0xC0000005`).

ده بلجن **للقياس**، مش جزء من السويت: بيتحمّل بـ`-p pytest_pump_deferred` عشان
نقارن نفس السويت بالحذف المؤجّل ومن غيره.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def pump_deferred_deletes() -> Iterator[None]:
    """بعد كل تست: حرّق أي حذف مؤجّل، زي ما الـevent loop بيعمل."""
    yield
    try:
        from PySide6.QtCore import QCoreApplication, QEvent
        from PySide6.QtWidgets import QApplication
    except ImportError:  # مكنة بلا Qt
        return
    application = QApplication.instance()
    if application is None:
        return
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    application.processEvents()
