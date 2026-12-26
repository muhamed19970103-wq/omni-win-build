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


#: الفاصل اللي بيسبق الوسم: شرطة عربية أو طويلة أو نقطة وسط أو نقطتان.
SEPARATOR = re.compile(r"[—–·:]|\s-\s")
#: أي حرف عربي: لو جه بعد الكود يبقى الكود قطع الجملة.
ARABIC = re.compile(r"[\u0600-\u06ff]")


def _cuts_the_sentence(value: str, match: re.Match[str]) -> bool:
    """الكود جوّه الجملة (ممنوع) ولا وسم في آخرها (مسموح)؟

    القاعدة (الوالد، ٢٦ ديسمبر ٢٠٢٦): الكود ممنوع يقطع الجملة. يجوز بس لو جه
    بعد آخر فاصل في السطر ومفيش أي حرف عربي بعده.
    """
    tail = value[match.end() :]
    if ARABIC.search(tail):
        return True
    head = value[: match.start()]
    return bool(ARABIC.search(head)) and not SEPARATOR.search(head)


@pytest.mark.parametrize("name", ["ar.json", "en.json"])
def test_no_message_lets_a_code_cut_its_sentence(name: str) -> None:
    """DF-206b: «الملف مرفوض — OMNI-EXT-017: …» code inside an Arabic sentence.

    A code as a trailing tag («مش قادر أفتح x — OMNI-IO-015») is allowed: the
    Arabic sentence is complete before it and nothing follows it.
    """
    bad = {
        key: value
        for key, value in _catalogue(name).items()
        if isinstance(value, str) and CODE_ID.search(value) and _cuts_the_sentence(value, CODE_ID.search(value))
    }
    assert not bad, f"messages whose sentence a code cuts: {bad}"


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
