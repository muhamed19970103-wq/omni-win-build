"""هارنس الـsoak بتاع `DF-267` لازم يقيس، ومهما حصل ما يمنعش الدورات من إنها تجري.

أول تشغيل للجوب (`50006368411`، جوب `154144769650`) وقع **قبل الدورة الأولى**:
`OSError: GetProcessMemoryInfo failed` على ويندوز، فصفر دورة اشتغلت ومفيش قياس
للانهيار. السبب إن `ctypes` بيرجّع مقبض العملية `c_int` افتراضيًا (٣٢ بت) والنظام
محتاج ٦٤، وإن النداء مكنش عليه `argtypes` (`DF-268`). التستات دي بتمسك الحاجتين:
تعريف الـstruct مطابق، وفشل قراءة الذاكرة **ما بيوقفش** الدورات.
"""

from __future__ import annotations

import ctypes
import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "soak_ui.py"
WORKFLOW = ROOT / ".github" / "workflows" / "soak-windows.yml"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("soak_ui", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def soak() -> Any:
    return _load()


@pytest.fixture
def stub_application(monkeypatch: pytest.MonkeyPatch) -> None:
    """`create_app` بديل: التست مش بيفتح Qt، بيسأل عن منطق القياس بس."""
    package = sys.modules.get("omni.ui")
    if package is None:
        package = types.ModuleType("omni.ui")
        package.__path__ = []  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "omni.ui", package)
    module = types.ModuleType("omni.ui.app")
    module.create_app = lambda *args, **kwargs: object()  # noqa: ARG005 - the signature is what main() calls  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "omni.ui.app", module)


def test_the_counters_struct_is_the_one_windows_declares(soak: Any) -> None:
    """`PROCESS_MEMORY_COUNTERS`: مقاسان ٤ بايت وبعدهم ٨ مقاسات، ٧٢ بايت على x64."""
    expected = soak._COUNTER_DWORD_FIELDS * 4 + soak._COUNTER_SIZE_FIELDS * ctypes.sizeof(
        ctypes.c_size_t
    )
    assert soak.counters_size() == expected, soak.counters_size()
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        assert soak.counters_size() == 72, soak.counters_size()
    names = [name for name, _ in soak.ProcessMemoryCounters._fields_]
    assert names[:2] == ["cb", "PageFaultCount"], names
    assert names[-1] == "PeakPagefileUsage", names


def test_this_machine_can_read_its_own_working_set(soak: Any) -> None:
    """القراءة على المنصة اللي بنشغّل عليها لازم ترجّع رقمًا موجبًا، مش صفر ولا استثناء."""
    assert soak.working_set_bytes() > 0


def test_a_platform_that_refuses_the_reading_gives_none_instead_of_raising(
    soak: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse() -> int:
        raise OSError("GetProcessMemoryInfo failed")

    monkeypatch.setattr(soak, "working_set_bytes", refuse)
    assert soak.memory_bytes_or_none() is None


def test_the_cycles_run_even_when_the_memory_is_unreadable(
    soak: Any,
    monkeypatch: pytest.MonkeyPatch,
    stub_application: None,  # noqa: ARG001 - a fixture, not an argument the test reads  # noqa: ARG001 - a fixture, not an argument the test reads  # noqa: ARG001 - a fixture, not an argument the test reads
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`DF-268`: قراءة الذاكرة الفاشلة ما تمنعش ولا دورة — الانهيار هو اللي بنقيسه."""
    builds: list[int] = []
    monkeypatch.setattr(soak, "_build_and_destroy", lambda: (builds.append(1), (0.1, 0.2))[1])

    def refuse() -> int:
        raise OSError("GetProcessMemoryInfo failed")

    monkeypatch.setattr(soak, "working_set_bytes", refuse)
    assert soak.main(["--cycles", "3"]) == 0
    assert len(builds) == 3, len(builds)
    printed = capsys.readouterr().out
    assert "SOAK baseline bytes=unavailable" in printed, printed
    assert "SOAK cycle=1 build=" in printed, printed
    assert "SOAK done cycles=3 bytes=unavailable" in printed, printed
    assert "SOAK memory unreadable readings=" in printed, printed
    assert "delta=" not in printed, printed


def test_every_reading_carries_the_delta_from_the_baseline(
    soak: Any,
    monkeypatch: pytest.MonkeyPatch,
    stub_application: None,  # noqa: ARG001 - a fixture, not an argument the test reads  # noqa: ARG001 - a fixture, not an argument the test reads  # noqa: ARG001 - a fixture, not an argument the test reads
    capsys: pytest.CaptureFixture[str],
) -> None:
    """الفرق بيتحسب من الأساس، والقراءة بتحصل كل ١٠ دورات وزي الدورة الأولى."""
    builds: list[int] = []
    monkeypatch.setattr(soak, "_build_and_destroy", lambda: (builds.append(1), (0.1, 0.2))[1])
    readings = iter([1_000, 1_100, 1_200, 1_300, 1_400, 1_500])
    monkeypatch.setattr(soak, "working_set_bytes", lambda: next(readings))
    assert soak.main(["--cycles", "25"]) == 0
    assert len(builds) == 25, len(builds)
    printed = capsys.readouterr().out
    assert "SOAK baseline bytes=1000" in printed, printed
    assert "SOAK cycle=1 build=0.1s close=0.2s bytes=1100 delta=100" in printed, printed
    assert "SOAK cycle=10 build=0.1s close=0.2s bytes=1200 delta=200" in printed, printed
    assert "SOAK cycle=20 build=0.1s close=0.2s bytes=1300 delta=300" in printed, printed
    assert "SOAK done cycles=25 bytes=1400" in printed, printed
    assert "elapsed=" in printed, printed
    assert "unreadable" not in printed, printed


def test_a_reading_without_a_baseline_never_invents_a_delta(soak: Any) -> None:
    """لو الأساس مش مقروء، السطر بيقول `delta=unavailable` مش رقم مخترع."""
    assert (
        soak._reading_line(10, None, 5_000, 1.2, 3.4)
        == "SOAK cycle=10 build=1.2s close=3.4s bytes=5000 delta=unavailable"
    )
    assert (
        soak._reading_line(10, 4_000, 5_000, 1.2, 3.4)
        == "SOAK cycle=10 build=1.2s close=3.4s bytes=5000 delta=1000"
    )
    assert (
        soak._reading_line(10, 4_000, None, 1.2, 3.4)
        == "SOAK cycle=10 build=1.2s close=3.4s bytes=unavailable"
    )


def test_the_workflow_runs_the_two_hundred_cycles_and_prints_the_exit_code() -> None:
    """الجوب نفسه: ٢٠٠ دورة، سطر كود الخروج، والأرتيفاكت — عشان الفشل يبان في اللوج."""
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "python scripts/soak_ui.py --cycles 100 --every 1 --max-seconds 1800" in text, text[
        -400:
    ]
    assert "SOAK EXIT CODE = " in text
    assert "name: soak-log" in text
    assert "  reporting-libreoffice:" in text
    assert "REPORTING EXIT CODE = " in text
    assert "CONVERTER SKIPS = " in text
    assert "Add-Content -Path $env:GITHUB_ENV" in text
    assert "shadowing the setup-python interpreter" in text


def test_the_time_limit_hands_back_a_log_instead_of_being_killed(
    soak: Any,
    monkeypatch: pytest.MonkeyPatch,
    stub_application: None,  # noqa: ARG001 - a fixture, not an argument the test reads  # noqa: ARG001 - a fixture, not an argument the test reads
    capsys: pytest.CaptureFixture[str],
) -> None:
    """جوب بيتقتل بالسقف بيضيّع آخر سطر — فالسكربت بيوقف نفسه وبيقو�� وقف فين."""
    builds: list[int] = []
    monkeypatch.setattr(soak, "_build_and_destroy", lambda: (builds.append(1), (0.1, 0.2))[1])
    monkeypatch.setattr(soak, "working_set_bytes", lambda: 1_000)
    clock = iter([0.0, 5.0, 10.0, 99.0, 99.0, 99.0])
    monkeypatch.setattr(soak.time, "monotonic", lambda: next(clock))
    assert soak.main(["--cycles", "200", "--max-seconds", "60"]) == 0
    printed = capsys.readouterr().out
    assert "SOAK stopped cycles=" in printed, printed
    assert len(builds) < 200, len(builds)
    assert "limit=60s" in printed, printed


def test_every_one_prints_the_cycle_that_hangs(
    soak: Any,
    monkeypatch: pytest.MonkeyPatch,
    stub_application: None,  # noqa: ARG001 - a fixture, not an argument the test reads
    capsys: pytest.CaptureFixture[str],
) -> None:
    """لما الجوب يعلّق، الطباعة كل دورة هي اللي بتقول وقف فين — مش كل عشرة."""
    monkeypatch.setattr(soak, "_build_and_destroy", lambda: (0.1, 0.2))
    monkeypatch.setattr(soak, "working_set_bytes", lambda: 1_000)
    assert soak.main(["--cycles", "4", "--every", "1", "--max-seconds", "0"]) == 0
    printed = capsys.readouterr().out
    for cycle in (1, 2, 3, 4):
        assert f"SOAK cycle={cycle} build=" in printed, printed
