"""P21-32: الضبط مايشوفش الـtest split — البوابة، مش الحارس اللي محدش بينده.

الحارس `assert_not_test` كان موجود ومتست، بس مفيش أي كود بيندَه، فالبند فضل
«جزئي». `corpus/manifest.py::tuning_entries` بقى نقطة العبور الوحيدة: بيرجّع
صفوف train وdev بس، وبيعدّي كل صف على الحارس قبل ما يرجّعه.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "corpus" / "manifest.py"


def _manifest() -> ModuleType:
    spec = importlib.util.spec_from_file_location("corpus_manifest", MANIFEST)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_tuning_gateway_never_returns_a_test_row() -> None:
    manifest = _manifest()

    splits = {entry["split"] for entry in manifest.tuning_entries()}

    assert splits, "البوابة رجعت صفر صفوف: يبقى مش بتقرا المانيفست أصلًا"
    assert "test" not in splits


def test_the_gateway_returns_every_train_and_dev_row() -> None:
    manifest = _manifest()
    everything = manifest.load()["files"]
    expected = [entry["name"] for entry in everything if entry["split"] != "test"]

    assert [entry["name"] for entry in manifest.tuning_entries()] == expected


def test_the_gateway_calls_the_guard_on_every_row(monkeypatch) -> None:
    """لو الحارس اشتغل على صف، البوابة ما ترجّعوش — يعني النداء حقيقي مش شكلي."""
    manifest = _manifest()
    calls: list[str] = []

    def refuse(name: str, *_args: object) -> None:
        calls.append(name)
        raise AssertionError("الحارس اتنادى")

    monkeypatch.setattr(manifest, "assert_not_test", refuse)

    try:
        manifest.tuning_entries()
    except AssertionError:
        pass
    else:  # pragma: no cover - الفشل هنا معناه إن الحارس مش بيتنادى
        raise AssertionError("البوابة ماعدّتش على الحارس خالص")

    assert calls, "الحارس ما اتناداش ولا مرة"


def test_the_test_split_files_are_on_disk_and_still_excluded() -> None:
    """الضابط: فيه ملفات test فعلية في المانيفست، وبرضه مش بترجع من البوابة."""
    manifest = _manifest()
    test_names = {entry["name"] for entry in manifest.load()["files"] if entry["split"] == "test"}

    assert test_names, "مفيش أي ملف test في المانيفست: التست ده مش بيقيس حاجة"
    returned = {entry["name"] for entry in manifest.tuning_entries()}
    assert test_names & returned == set()
