"""بوابة الأنواع في `ci.yml` بتنادي سكربت الباسلاين، مش mypy الخام.

`python -m mypy` بيرجع exit 1 على الـ66 خطأ المسجّلة، فالخطوة كانت حمرا على main
من أول يوم وكل عيب جديد كان بيغرق في الضجة. البوابة بقت `scripts/check_mypy_baseline.py`
(0 على الباسلاين، فشل على أي زيادة)، والتست ده بيمنع رجوع الأمر القديم.
"""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"
BASELINE = Path(__file__).resolve().parents[1] / "scripts" / "check_mypy_baseline.py"


def test_the_types_step_runs_the_baseline_script() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    step = re.search(r"- name: Types[^\n]*\n(?:.*?\n)*?\s+run: (.+)", text)
    assert step is not None, "the types step is gone or changed shape; update this test with it"
    command = step.group(1).strip()
    assert command == "python scripts/check_mypy_baseline.py", command


def test_the_baseline_script_exists_and_is_not_a_stub() -> None:
    assert BASELINE.exists()
    body = BASELINE.read_text(encoding="utf-8")
    assert "baseline" in body.lower()
    assert "def main" in body


def test_the_pdf_export_tests_have_a_schedule_and_not_only_a_button() -> None:
    """مسار تصدير PDF (LibreOffice) كان `workflow_dispatch` يدوي بس.

    ١٧ تست بتشتغل في `soak-windows.yml` جوب `reporting-libreoffice`، والملف
    ماكانش ليه `schedule` — يعني حارس محدش بينده (مراجعة ٢٩ ديسمبر ٢٠٢٦).
    الجوب التقيل (٢٠٠ دورة) بيفضل يدوي عشان ماياكلش ٩٠ دقيقة كل أسبوع.
    """
    import yaml

    workflow = (
        Path(__file__).resolve().parents[1] / ".github/workflows/soak-windows.yml"
    )
    data = yaml.safe_load(workflow.read_text(encoding="utf-8"))
    triggers = data.get(True) or data.get("on") or {}
    assert "schedule" in triggers, "soak-windows.yml مفيش له schedule"
    assert triggers["schedule"], "schedule فاضي"
    assert "workflow_dispatch" in triggers
    soak = data["jobs"]["soak-ui"]
    assert "workflow_dispatch" in str(soak.get("if", "")), (
        "جوب ٢٠٠ دورة لازم يفضل يدوي، مش كل أسبوع"
    )
