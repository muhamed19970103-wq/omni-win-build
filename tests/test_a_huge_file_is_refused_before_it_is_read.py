"""ملف أكبر من السقف بيترفض قبل ما يتقرا، وبسبب مفهوم.

DF-149 (١٢ ديسمبر ٢٠٢٦): الحجم كان بيتفحص في JSON وPDF بس. CSV ضخم كان بيوصل
للرام الأول، والفشل بيطلع بعدها كرسالة «تالف» — يعني المستخدم بيتبقاله إن ملفه
باظ، مش إنه أكبر من اللي البرنامج بيقراه.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.core.exceptions import OmniValueError
from omni.imports.limits import INPUT_MAX_BYTES, TOO_BIG_CODE, check_input_size
from omni.imports.service import ImportRequest, preview


def _sparse(path: Path, size: int) -> Path:
    """ملف بالحجم المطلوب بلا كتابة بايتات: `truncate` مش بياخد مساحة."""
    with path.open("wb") as handle:
        handle.truncate(size)
    return path


def test_a_file_over_the_ceiling_is_refused_with_its_size_and_the_limit(tmp_path: Path) -> None:
    big = _sparse(tmp_path / "big.csv", INPUT_MAX_BYTES + 1024)
    with pytest.raises(OmniValueError) as caught:
        check_input_size(big)
    assert caught.value.code == TOO_BIG_CODE
    assert "big.csv" in caught.value.message
    assert "512.0" in caught.value.message, caught.value.message


def test_the_import_path_refuses_it_before_reading(tmp_path: Path) -> None:
    big = _sparse(tmp_path / "huge.csv", INPUT_MAX_BYTES + 1024)
    with pytest.raises(OmniValueError) as caught:
        preview(ImportRequest(big, "huge"))
    assert caught.value.code == TOO_BIG_CODE, caught.value.code


def test_a_normal_file_still_previews(tmp_path: Path) -> None:
    small = tmp_path / "small.csv"
    small.write_text("amount,city\n100,Cairo\n200,Giza\n", encoding="utf-8")
    result = preview(ImportRequest(small, "small"))
    assert result.row_count == 2, result.row_count
