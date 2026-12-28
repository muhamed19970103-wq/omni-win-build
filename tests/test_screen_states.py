"""حراسة مولّد اللقطات: الحالة ما بتتصوّرش غير لما شرطها يتحقق (DF-295)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "screen_states", REPO / "scripts" / "screen_states.py"
)
assert SPEC is not None
assert SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
# السكربت فيه dataclass، والـdataclass بتقرا `sys.modules[cls.__module__]`،
# فالموديول لازم يكون مسجّل قبل التنفيذ.
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class _FakeApp:
    """A stand-in for the Qt application: the wait only needs processEvents."""

    def __init__(self) -> None:
        self.pumps = 0

    def processEvents(self) -> None:
        self.pumps += 1

    def sendPostedEvents(self, *args: object, **kwargs: object) -> None:
        """The wait also flushes deferred deletes (DF-298); a fake app needs the call."""
        return None


def test_a_state_whose_condition_never_comes_writes_no_image() -> None:
    """شرط ما اتحققش: مفيش صورة، والحالة بتتسجل فاشلة — صورة غلط أسوأ من مفيش صورة."""
    grabbed: list[str] = []
    states: list[object] = []
    app = _FakeApp()

    result = MODULE._capture_state(
        app,
        "analysis-after-import",
        condition=lambda: False,
        grab=lambda: grabbed.append("state-analysis-after-import.png"),
        states=states,
        timeout=0.05,
    )

    assert result is None
    assert grabbed == []
    assert len(states) == 1
    assert states[0].ok is False
    assert "مفيش صورة" in states[0].note


def test_a_state_is_grabbed_only_after_its_condition_holds() -> None:
    """الشرط بيتحقق بعد كام لفة: اللقطة بتتاخد مرة واحدة وبعده."""
    seen: list[int] = []
    states: list[object] = []
    app = _FakeApp()

    def _condition() -> bool:
        seen.append(app.pumps)
        return app.pumps >= 3

    def _grab() -> str:
        # اللقطة لازم تكون بعد ما الشرط بقى صحيح، مش قبله.
        assert app.pumps >= 3
        return "state.png"

    result = MODULE._capture_state(
        app,
        "jobs-centre-empty",
        condition=_condition,
        grab=_grab,
        states=states,
        timeout=5.0,
    )

    assert result == "state.png"
    assert states[0].ok is True
    assert app.pumps >= 3


def test_the_manifest_names_every_failed_state(tmp_path: Path) -> None:
    """الملف اللي جنب الصور بيقول بالاسم أي حالة فشلت، مش بيسكت عنها."""
    states = [
        MODULE.State("jobs-centre-empty", True, 0.2, "استنى ٠٫٢ ثانية"),
        MODULE.State("analysis-after-import", False, 240.0, "الشرط ما اتحققش — مفيش صورة"),
    ]

    path = MODULE._write_manifest(states, tmp_path)

    text = path.read_text(encoding="utf-8")
    assert "FAILED analysis-after-import" in text
    assert "OK   jobs-centre-empty" in text
    assert "analysis-after-import" in text.splitlines()[-1]


def test_every_state_in_the_generator_carries_a_condition() -> None:
    """كل حالة في السكربت بتستنى شرط: مفيش لقطة من غير `condition`، ومفيش sleep بديل."""
    source = (REPO / "scripts" / "screen_states.py").read_text(encoding="utf-8")
    body = source.split("def capture(", 1)[1]
    calls = body.count("_capture_state(")
    assert calls >= 5, f"الحالات اتقلّت لـ{calls}: التحليل ومركز المهام والرفض والحوار"
    # كل استدعاء لازم يمرّر شرطًا — ده اللي بيمنع لقطة «قبل ما الحالة تيجي».
    assert body.count("condition=") == calls
    # ومفيش انتظار ثابت بدل الشرط.
    assert "time.sleep" not in body
    # واللقطات نفسها لسه grab حقيقي للنافذة/الودجت.
    assert ".grab().save(" in body
