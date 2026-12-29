"""الأرقام المنشورة في `START-HERE.md` ممنوع تطلع صفر من قياس فشل (DF-309).

رن `52455515346` نشر `"formatted_files": 0` والرقم الحقيقي ~١٢٤٨، لأن
`_formatted_files()` كانت بتقرا سطر حصيلة واحد وترجع 0 لما السطر يتغيّر شكله.
الصفر مش رقم: إما قياس حقيقي أو خطأ. الحارس هنا على الاتنين.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import start_here_numbers as numbers  # noqa: E402


def _fake(monkeypatch: pytest.MonkeyPatch, output: str, code: int, tracked: int = 10) -> None:
    monkeypatch.setattr(numbers, "_tracked_python_files", lambda: ["f.py"] * tracked)
    monkeypatch.setattr(numbers, "_run_status", lambda command: (output, code))


def test_the_count_comes_from_the_per_file_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    """مخرج فيه سطر لكل ملف، ومن غير جملة حصيلة — الرقم لسه صح."""
    output = "\n".join(f"Would reformat: src/omni/mod{index}.py" for index in range(3))
    _fake(monkeypatch, output, 1, tracked=10)
    assert numbers._formatted_files() == 7


def test_the_other_marker_spelling_counts_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """ruff 0.17.6 بيكتب `unformatted: File would be reformatted` تحت كل ملف."""
    output = "unformatted: File would be reformatted\n   --> src/a.py:1:1\n" * 4
    _fake(monkeypatch, output, 1, tracked=10)
    assert numbers._formatted_files() == 6


def test_a_summary_line_alone_still_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    """لو المخرج حصيلة بس، بنقراها."""
    _fake(monkeypatch, "1277 files already formatted\n", 0, tracked=1277)
    assert numbers._formatted_files() == 1277


def test_no_count_at_all_is_an_error_not_a_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """ده بالظبط اللي حصل في 0.1.50: مفيش عدّ — والصح إننا نسقط، مش نكتب 0."""
    _fake(monkeypatch, "", 0, tracked=1277)
    with pytest.raises(SystemExit):
        numbers._formatted_files()


def test_a_broken_ruff_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """أداة خرجت بكود مش 0/1 فشلت، مش «كل الملفات متنسّقة»."""
    _fake(monkeypatch, "error: Failed to parse src/a.py", 2, tracked=10)
    with pytest.raises(SystemExit):
        numbers._formatted_files()


def test_more_reformatted_than_tracked_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """عدّ أكبر من الشجرة معناه إن الحساب مش على نفس الملفات."""
    output = "\n".join("Would reformat: x.py" for _index in range(11))
    _fake(monkeypatch, output, 1, tracked=10)
    with pytest.raises(SystemExit):
        numbers._formatted_files()


def test_the_suite_job_refuses_to_ship_a_zero() -> None:
    """خطوة القياس في جوب السويت بتفشل لو أي رقم طلع صفر."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/public-build.yml").read_text(encoding="utf-8"))
    step = next(
        step
        for step in workflow["jobs"]["suite"]["steps"]
        if "start_here_numbers.py" in str(step.get("run", ""))
    )
    run = step["run"]
    for row in ("formatted_files", "fuzz_tests", "test_files"):
        assert row in run, f"the measurement step does not check {row}"
    assert "throw" in run or "exit 1" in run, "the step has no failure path"
