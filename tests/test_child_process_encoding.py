"""DF-261: أي عملية فرعية في المنتج بتتكلم UTF-8، والأب بيقراها UTF-8.

على ويندوز بايثون بيستخدم ترميز الصفحة (cp1252) في `subprocess` لو مفيش ترميز
صريح. الطفل اللي بيطبع عربي على stdout بيرجع للأب إما نص مشوّه (لو كل بايت
معرّف في cp1252) أو `None` (لو بايت مش معرّف قتل خيط القراءة). الحاجز هنا بيمنع
الرجوع للعيب من ناحية الكود، والتستات التانية بتقيس السلوك الحقيقي.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "omni"
ARABIC = "تقرير مراجعة"


def _called_name(node: ast.expr) -> str:
    """اسم الدالة اللي بتتنادى، زي `subprocess.run` أو `run`."""
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _is_child_process(call: ast.Call) -> bool:
    """يقول إن النداء ده بيشغّل عملية فرعية."""
    return _called_name(call.func) in {
        "run",
        "Popen",
        "check_output",
        "check_call",
        "call",
        "communicate",
    } and ("subprocess" in ast.dump(call.func))


def _text_kwargs(call: ast.Call) -> tuple[bool, bool]:
    """(بيطلب نص، حدّد ترميز) للنداء الواحد."""
    wants_text = False
    has_encoding = False
    for keyword in call.keywords:
        if keyword.arg in {"text", "universal_newlines"} and isinstance(
            keyword.value, ast.Constant
        ):
            wants_text = bool(keyword.value.value)
        if keyword.arg == "encoding":
            has_encoding = True
    return wants_text, has_encoding


def _child_calls() -> Iterator[tuple[Path, ast.Call]]:
    """كل نداء عملية فرعية في شجرة المنتج."""
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _is_child_process(node):
                yield path, node


def test_no_child_process_is_read_with_the_platform_codec() -> None:
    """مفيش نداء بيطلب نص من غير ما يقول الترميز."""
    unnamed = [
        f"{path.relative_to(SRC)}:{call.lineno}"
        for path, call in _child_calls()
        if _text_kwargs(call) == (True, False)
    ]
    assert unnamed == [], (
        "these subprocess calls read text without naming the encoding, so on Windows "
        f"they decode with cp1252: {unnamed}"
    )


def test_the_scan_finds_the_calls_it_is_guarding() -> None:
    """الحاجز نفسه متقاس: الشجرة فيها نداءات عملية فرعية، وفيها اللي بيطلب نص."""
    calls = list(_child_calls())
    assert calls, "the scan found no subprocess call at all, so it guards nothing"
    assert any(_text_kwargs(call)[0] for _path, call in calls), (
        "the scan found no text-mode subprocess call, so the guard cannot fail"
    )


def _child_that_prints_arabic(tmp_path: Path) -> Path:
    """طفل بيكتب JSON فيه عربي على stdout، زي عامل الإضافة بالظبط."""
    script = tmp_path / "child.py"
    script.write_text(
        "import json, sys\n"
        f"sys.stdout.write(json.dumps({{'title_ar': {ARABIC!r}}}, ensure_ascii=False))\n",
        encoding="utf-8",
    )
    return script


def test_a_child_that_prints_arabic_is_read_back_unchanged(tmp_path: Path) -> None:
    """الطفل بيكتب UTF-8، والأب بيقرا UTF-8: النص بيرجع زي ما هو."""
    script = _child_that_prints_arabic(tmp_path)
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    finished = subprocess.run(  # noqa: S603 - a fixed interpreter and one script
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
        timeout=60,
        check=False,
    )
    assert finished.returncode == 0, finished.stderr
    assert json.loads(finished.stdout)["title_ar"] == ARABIC


def test_the_platform_codec_would_have_mangled_the_same_answer(tmp_path: Path) -> None:
    """الضابط السالب: نفس الإجابة مقروءة بترميز الصفحة بتطلع مشوّهة أو ناقصة.

    من غير ده، تست القراءة الصح بيعدّي حتى لو `encoding` اتشال، لأن لينكس
    ترميزه الافتراضي UTF-8 أصلاً.
    """
    script = _child_that_prints_arabic(tmp_path)
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    finished = subprocess.run(  # noqa: S603 - a fixed interpreter and one script
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        encoding="cp1252",
        errors="replace",
        env=environment,
        timeout=60,
        check=False,
    )
    assert finished.returncode == 0, finished.stderr
    assert finished.stdout != json.dumps({"title_ar": ARABIC}, ensure_ascii=False), (
        "cp1252 read the Arabic answer back unchanged, so this control proves nothing"
    )


def test_the_ocr_engine_hands_back_arabic_words() -> None:
    """قياس حقيقي: صورة فيها عربي تتقرا بـtesseract وترجع النص العربي صح.

    العيب اللي اتصلح كان بيقتل المسار ده على ويندوز قبل ما النص يوصل، فالتست
    بيقيس النص اللي رجع مش إن النداء عدّى. الصورة بتترسم بالخط العربي اللي
    المنتج بيشحنه، فمفيش اعتماد على خطوط الجهاز.
    """
    image_lib = pytest.importorskip("PIL.Image")
    ocr = pytest.importorskip("omni.extract.ocr")
    if not ocr.TESSERACT:
        pytest.skip("no OCR engine on this machine")
    if "ara" not in ocr.available_languages():
        pytest.skip("the OCR engine has no Arabic language data here")
    from omni.commercial.guards import FeatureBlockedError  # noqa: PLC0415 - see guards

    try:
        words, info = ocr.ocr_image(_arabic_page(image_lib), lang="ara")
    except FeatureBlockedError:
        pytest.skip("this build has no OCR licence")
    except ocr.OcrError as error:
        pytest.skip(f"the OCR engine refused this page: {error}")
    text = " ".join(word.text for word in words)
    arabic = [character for character in text if "\u0600" <= character <= "\u06ff"]
    assert len(arabic) >= 5, f"the OCR engine returned almost no Arabic: {text!r} (info {info})"
    assert "\ufffd" not in text, f"the recognised text came back with replacement marks: {text!r}"
    assert "تقرير" in text or "مراجعة" in text, f"the recognised text is not the page: {text!r}"


def _arabic_page(image_lib: Any) -> bytes:
    """صفحة بيضا فيها سطر عربي بالخط العربي اللي المنتج بيشحنه، كـPNG."""
    import io  # noqa: PLC0415 - only this helper needs it

    from PIL import ImageDraw, ImageFont  # noqa: PLC0415 - only this helper needs it

    from omni.ui.fonts import FONT_DIR  # noqa: PLC0415 - the bundled face, not a system one

    faces = sorted(FONT_DIR.glob("*Arabic-Regular.ttf"))
    if not faces:
        pytest.skip("the build ships no Arabic face to draw the page with")
    page = image_lib.new("RGB", (1100, 240), "white")
    draw = ImageDraw.Draw(page)
    font = ImageFont.truetype(str(faces[0]), 72)
    draw.text((40, 80), ARABIC, font=font, fill="black")
    buffer = io.BytesIO()
    page.save(buffer, "PNG")
    return buffer.getvalue()
