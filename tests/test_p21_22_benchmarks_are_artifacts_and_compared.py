"""P21-22: البنشماركات بتتقاس، بتترفع كأرتيفاكت، وبتتقارن بعتبة معلنة.

البند كان «جزئي» لأن الميكانيزم (`check_baseline.py --benchmark-result` +
`benchmark_errors`) موجود ومتست، بس **مفيش أي job في أي workflow بيشغّله**،
ومفيش `upload-artifact` لنتيجة بنشمارك. التست ده بيقفل الباب على المستوى اللي
ممكن يتأكد منه محليًا (CI محجوب لحد ١ يناير): الشكل الحقيقي للوركفلو، وإن
المقارنة نفسها بترفض انحدار لما العتبة تتعلن.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
NIGHTLY = ROOT / ".github" / "workflows" / "nightly.yml"
CHECK_BASELINE = ROOT / "scripts" / "check_baseline.py"


def _nightly() -> str:
    return NIGHTLY.read_text(encoding="utf-8")


def test_the_nightly_workflow_measures_the_benchmarks() -> None:
    text = _nightly()

    assert "python -m benchmarks.run" in text, "مفيش job بيقيس البنشماركات"
    assert "python -m benchmarks.dataset" in text, "مفيش بناء للبيانات اللي بيتقاس عليها"


def test_the_nightly_workflow_uploads_the_result_as_an_artifact() -> None:
    text = _nightly()

    assert "actions/upload-artifact" in text
    assert "benchmark-results" in text
    assert "benchmarks/results/*.json" in text
    assert "if-no-files-found: error" in text, "أرتيفاكت فاضي لازم يفشّل الـjob"


def test_the_nightly_workflow_compares_against_the_declared_thresholds() -> None:
    text = _nightly()

    assert "check_baseline.py --benchmark-result" in text


def _checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_baseline", CHECK_BASELINE)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_a_declared_threshold_refuses_a_regression() -> None:
    """الضابط: العتبة المعلنة بتمنع، مش بس بتتطبع."""
    checker = _checker()
    gates = [{"metric": "open_csv", "machine_id": "m-1", "data_id": "d-1", "maximum": 1.0}]
    slow = {"machine_id": "m-1", "data_id": "d-1", "metrics": {"open_csv": 2.5}}

    errors = checker.benchmark_errors(gates, slow)

    assert errors, "انحدار فوق العتبة عدّى من غير خطأ"
    fast = {"machine_id": "m-1", "data_id": "d-1", "metrics": {"open_csv": 0.5}}
    assert checker.benchmark_errors(gates, fast) == []


def test_a_result_from_another_machine_is_not_comparable() -> None:
    checker = _checker()
    gates = [{"metric": "open_csv", "machine_id": "m-1", "data_id": "d-1", "maximum": 1.0}]
    other = {"machine_id": "m-2", "data_id": "d-1", "metrics": {"open_csv": 0.1}}

    errors = checker.benchmark_errors(gates, other)

    assert errors, "نتيجة من مكنة تانية ماينفعش تتقارن بعتبة مكنة مرجعية"


def test_the_baseline_declares_the_thresholds_it_measured() -> None:
    """٣١ ديسمبر ٢٠٢٦: العتبات بقت معلنة، وكل واحدة مسجّلة بمصدرها.

    كان التست ده بيثبّت الحالة اللي قبلها («مفيش عتبة، والحالة not measured»). الحالة
    اتغيّرت بالقياس مش بالكلام: ٣ رنات على `windows-2022` على صفين مختلفين، وعتبة
    على كل عملية اتفق فيها الرنات في حدود ١٥٪.
    """
    baseline = json.loads((ROOT / "tests" / "BASELINE.json").read_text(encoding="utf-8"))
    block = baseline["benchmarks"]

    assert block["gates"], "العتبات المعلنة لازم تكون موجودة"
    assert block["status"].startswith("measured"), block["status"]
    assert block["reference_machine"].startswith("windows-2022"), block["reference_machine"]
    measured = block["measured_2026_12_31"]
    for gate in block["gates"]:
        assert gate["data_id"] in {"trial_balance-1000000", "trial_balance-10000000"}, gate
        assert gate["maximum"] > gate["measured_median"], gate
        assert gate["metric"] in measured["operations"] or gate["metric"] in measured["one_million_operations"], gate
