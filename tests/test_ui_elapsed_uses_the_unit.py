"""سطر زمن التحميل بيكتب رقمه من وحدة الصيغة، مش من f-string.

DF-26: السطر كان بيحدد خاناته العشرية بنفسه (`f"{seconds:.2f}"`)، وده الرقم
الوحيد على الشاشة اللي مش بيسأل `omni/format/numbers.py`. الأثر مش ظاهر
النهارده (الأرقام لاتينية زي ما هي)، لكن أي تغيير في شكل الرقم في البرنامج
كان مش هيوصله.
"""

from __future__ import annotations

import inspect
from types import SimpleNamespace

from omni.branding.catalog import t
from omni.ui.shell.controller import Shell


def _elapsed(elapsed_ms: object) -> str:
    """نادِ السطر على كائن فيه حالة تحميل بس — من غير نافذة ولا شاشة."""
    return Shell._elapsed_text(SimpleNamespace(load_state={"elapsed_ms": elapsed_ms}))


def test_the_timing_line_comes_from_the_unit() -> None:
    """تحت العشرة ثواني: خانتين، وفوقها: خانة — بنفس صيغة الوحدة."""
    assert _elapsed(1234.5) == t("shell.kpi.elapsed.value", seconds="1.23")
    assert _elapsed(12345.0) == t("shell.kpi.elapsed.value", seconds="12.3")


def test_a_load_that_was_not_measured_says_so() -> None:
    """مفيش قياس = السطر بيقول كده، مش صفر."""
    assert _elapsed(None) == t("shell.kpi.elapsed.unmeasured")


def test_the_line_does_not_decide_its_own_decimals() -> None:
    """الحارس: السطر بينادي `number_text`، ومفيهوش صيغة رقم بإيده."""
    source = inspect.getsource(Shell._elapsed_text)
    assert "number_text(" in source
    assert ":.2f" not in source
    assert ":.1f" not in source
