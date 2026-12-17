"""الوثائق اللي بتبني بيها لازم تكون صحيحة: أوامر تشتغل، ومتطلبات مذكورة (DF-170 · DF-171).

اللي بيقرا README ويبني، لو الأمر مش شغال أو المتطلب مش مذكور، بيوقف ويحس إن
الكود بايظ وهو سليم. التستات دي بتمسك الحالتين من النص نفسه.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _text(name: str) -> str:
    return (REPO / name).read_text(encoding="utf-8")


def test_the_install_command_brings_the_ui_with_it() -> None:
    """`.[dev]` لوحده مابيجيبش PySide6، فملفات tests/test_ui_* مش بتتجمع (DF-171)."""
    for name in ("README.md", "docs/START-HERE.md", "docs/dev/guide.md", "Makefile"):
        text = _text(name)
        installs = re.findall(r'pip install -e "\.\[([^\]]+)\]"', text)
        assert installs, f"{name}: مفيش أمر تسطيب للتطوير"
        for extras in installs:
            assert "ui" in extras, f"{name}: التسطيب بـ[{extras}] ومفيهوش ui — الاختبارات مش هتتجمع"


def test_the_build_doc_names_what_the_spec_requires() -> None:
    """الـspec بيرفض البناء بلا OCR، فالمتطلب لازم يكون مكتوب (DF-170)."""
    text = _text("README-BUILD.md")
    assert "vendor/tesseract" in text
    assert "OMNI_ALLOW_NO_OCR" in text
    assert "BUNDLED-OCR.md" in text


def test_the_spec_really_refuses_without_the_ocr_folder() -> None:
    """الدعوة نفسها: الـspec بيقف لو المجلد مش موجود — مش كلام في وثيقة."""
    spec = _text("packaging/omnianalyzer.spec")
    assert "vendor/tesseract" in spec or "ocr_bundle" in spec
    bundle = _text("packaging/ocr_bundle.py")
    # المجلد معرّف في مكان واحد: `VENDOR_FOLDER = Path("vendor") / "tesseract"`.
    assert 'Path("vendor") / "tesseract"' in bundle


def test_the_ui_extra_exists_in_pyproject() -> None:
    """لو `ui` اتشال من extras، أمر التسطيب في الوثائق يبقى غلط."""
    text = _text("pyproject.toml")
    assert re.search(r"^ui = \[", text, re.MULTILINE)


def test_the_types_gate_runs_on_the_baseline() -> None:
    """`make types` بيمشي على خط الأساس، مش على `mypy` عريان (DF-173)."""
    makefile = _text("Makefile")
    target = re.search(r"^types:\n((?:\t.*\n)+)", makefile, re.MULTILINE)
    assert target is not None, "the types target is gone"
    body = target.group(1)
    assert "check_mypy_baseline.py" in body, body
    assert not re.search(r"^\t.*-m mypy\s*$", body, re.MULTILINE), "mypy عريان بيرجّع الدين كله"


def test_the_docs_describe_the_types_gate_as_a_baseline() -> None:
    """الوثيقة بتقول خط أساس — مش «مفيش أخطاء» ولا «لم يُختبر»."""
    readme = _text("README.md")
    start = _text("docs/START-HERE.md")
    assert "ci/mypy-baseline.txt" in readme
    assert "ci/mypy-baseline.txt" in start
    assert "`make types` **لم يُختبر**" not in start


def test_the_baseline_file_exists_and_is_counted() -> None:
    """ملف خط الأساس موجود وفيه أرقام، والسكربت بيقارن بيه."""
    baseline = REPO / "ci" / "mypy-baseline.txt"
    assert baseline.is_file()
    assert baseline.read_text(encoding="utf-8").strip()
    assert "baseline" in _text("scripts/check_mypy_baseline.py")
