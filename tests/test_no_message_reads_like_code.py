"""One rule over every message the user can read.

A sentence that carries a Python value («nan», «None», «True») or a line break
is a bug the user sees. The rule is checked over the whole Arabic catalogue at
once, so a new message cannot arrive with code in it, and the English one is
checked for the same tokens.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

STRINGS = Path(__file__).resolve().parents[1] / "src" / "omni" / "branding" / "strings"

#: قيم بايثون بتوصل للمستخدم لو حد كتبها في رسالة.
CODE_TOKENS = re.compile(r"(?<![\w{])(nan|NaN|inf|Infinity|None|True|False|null|undefined)(?![\w}])")
#: رسالة أطول من كده مش رسالة، دي فقرة. الأطول النهاردة ١٨١ حرف.
MAX_MESSAGE = 200


def _catalogue(name: str) -> dict[str, str]:
    return json.loads((STRINGS / name).read_text(encoding="utf-8"))


#: كود داخلي زي «OMNI-EXT-017» أو «DF-206»: لوج ونص نسخ، مش جملة للمستخدم.
CODE_ID = re.compile(r"\b[A-Z][A-Z0-9]{1,}-[A-Z0-9]{2,}-\d+\b|\bDF-\d+\b")


@pytest.mark.parametrize("name", ["ar.json", "en.json"])
def test_no_message_carries_an_internal_code(name: str) -> None:
    """DF-206b: «الملف مرفوض — OMNI-EXT-017: …» code inside an Arabic sentence."""
    bad = {
        key: value
        for key, value in _catalogue(name).items()
        if isinstance(value, str) and CODE_ID.search(value)
    }
    assert not bad, f"messages carrying an internal code in the sentence: {bad}"


@pytest.mark.parametrize("name", ["ar.json", "en.json"])
def test_no_message_carries_a_code_value(name: str) -> None:
    bad = {
        key: value
        for key, value in _catalogue(name).items()
        if isinstance(value, str) and CODE_TOKENS.search(value)
    }
    assert not bad, f"messages carrying a code value: {bad}"


@pytest.mark.parametrize("name", ["ar.json", "en.json"])
def test_no_message_is_a_paragraph_or_has_a_line_break(name: str) -> None:
    bad = {
        key: value
        for key, value in _catalogue(name).items()
        if isinstance(value, str) and ("\n" in value or len(value) > MAX_MESSAGE)
    }
    assert not bad, f"messages that are too long or carry a line break: {list(bad)}"


@pytest.mark.parametrize("name", ["ar.json", "en.json"])
def test_no_message_is_empty(name: str) -> None:
    empty = [key for key, value in _catalogue(name).items() if value == ""]
    assert not empty, f"empty messages: {empty}"
