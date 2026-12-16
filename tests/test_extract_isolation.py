"""A worker that overruns is killed with everything it started.

The isolation claim is only true if the recogniser a worker spawned dies with
it: on Windows the kill used to be a no-op (``os.killpg`` does not exist there)
and the child survived the timeout. This test gives the worker a real child
that writes a heartbeat, hangs the worker, and then checks the heartbeat stops.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from omni.extract.workers import run_isolated

CHILD_SCRIPT = """
import pathlib, sys, time
beat = pathlib.Path(sys.argv[1])
while True:
    beat.write_text(str(time.time()), encoding="utf-8")
    time.sleep(0.2)
"""


def test_a_hung_worker_is_reported_as_killed() -> None:
    outcome = run_isolated("sleep_forever", {}, timeout=1.5)
    assert outcome.ok is False
    assert outcome.killed is True
    assert outcome.code == "OMNI-EXT-043"
    assert "did not finish" in outcome.error


def test_the_parent_survives_and_keeps_working() -> None:
    assert run_isolated("sleep_forever", {}, timeout=1.0).killed is True
    assert run_isolated("echo", {"value": 7}).payload["echo"] == 7


def test_a_killed_worker_takes_its_child_with_it(tmp_path: Path) -> None:
    """The one that would have failed on Windows before the fix."""
    script = tmp_path / "child.py"
    script.write_text(CHILD_SCRIPT, encoding="utf-8")
    beat = tmp_path / "beat.txt"
    marker = tmp_path / "child.pid"

    # العامل بيعمل طفل وبعدها بيعلّق، والقتل بيحصل عند نهاية الميزانية — يعني
    # الميزانية هي زمن التست نفسه. كانت 80 ثانية على CPU واحد، فالتست كان بياخد
    # 84 ثانية في كل تشغيل (DF-256). سلّم الميزانيتين بيدي نفس الضمان: جرّب
    # قصيرة، ولو الطفل ما لحقش يبدأ على مكنة بطيئة أعد بواحدة واسعة.
    outcome = None
    for budget in (8.0, 40.0):
        outcome = run_isolated(
            "spawn_child_then_hang",
            {"script": str(script), "marker": str(marker), "beat": str(beat)},
            timeout=budget,
        )
        if marker.exists():
            break
    assert outcome is not None
    assert outcome.killed is True
    assert marker.exists(), "the worker never reported its child"
    assert int(marker.read_text(encoding="utf-8")) > 0
    assert beat.exists(), "the child never ran, so this test proves nothing"

    # Give the kill a moment, then require the heartbeat to have stopped.
    time.sleep(2.0)
    first = beat.stat().st_mtime_ns
    time.sleep(2.0)
    assert beat.stat().st_mtime_ns == first, "the worker's child still writes: tree not killed"


def test_a_platform_without_setpgid_runs_a_worker_anyway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ويندوز ما عندوش `os.setpgid`، والعامل لازم يشتغل عنده زي ما بيشتغل هنا.

    الحماية القديمة كانت `contextlib.suppress(OSError)`، و`AttributeError` مش
    `OSError`، فكل نداء لـ`run_isolated` على ويندوز كان بيموت على السطر ده.
    الاختبار ده بيشيل الخاصية بالطريقة اللي ويندوز بيشيلها بيها، ويطلب نتيجة
    حقيقية: عامل بيردّ، وعامل بيتقتل بعد مهلته.
    """
    # raising=False because on Windows there is nothing to delete: the attribute
    # this test is about is already absent, and the point is that the product runs
    # without it, not that the test can remove it.
    monkeypatch.delattr(os, "setpgid", raising=False)
    assert not hasattr(os, "setpgid")

    answered = run_isolated("echo", {"value": 11})
    assert answered.ok is True
    assert answered.payload["echo"] == 11

    killed = run_isolated("sleep_forever", {}, timeout=1.0)
    assert killed.killed is True
    assert killed.code == "OMNI-EXT-043"
