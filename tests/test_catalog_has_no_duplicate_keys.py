"""الكتالوج مابيقولش نفس المفتاح مرتين بقيمتين.

`json.loads` بياخد الأخير بيسكت، فمفتاح مكرر معناه قيمة أولى ميتة: حد عدّل
الجملة في مكان ونسي المكان التاني، والجملة اللي بتوصل للمستخدم هي اللي محدش
كان بيبص عليها. الملف ده بيقرا النص الخام مش الـJSON، لأن الـJSON نفسه مابيوري
التكرار.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

STRINGS = Path(__file__).resolve().parents[1] / "src" / "omni" / "branding" / "strings"


def keys_in(lang: str) -> list[str]:
    """كل مفتاح زي ما هو مكتوب في الملف، بالترتيب، بالتكرار."""
    return re.findall(
        r'^\s*"([^"]+)":', (STRINGS / f"{lang}.json").read_text(encoding="utf-8"), re.M
    )


def test_no_key_is_written_twice() -> None:
    for lang in ("ar", "en"):
        duplicated = {key: count for key, count in Counter(keys_in(lang)).items() if count > 1}
        assert not duplicated, f"{lang}.json writes the same key twice: {duplicated}"


def test_the_two_catalogues_name_the_same_keys() -> None:
    """مفتاح في واحد ومش في التاني = جملة بتختفي في لغة."""
    arabic = set(keys_in("ar"))
    english = set(keys_in("en"))
    assert arabic == english, {
        "only in ar": sorted(arabic - english)[:10],
        "only in en": sorted(english - arabic)[:10],
    }


def test_every_value_is_a_string() -> None:
    """قيمة مش نص بترمي عند أول `t()`، والملف بيعدّي `json.loads`."""
    for lang in ("ar", "en"):
        data = json.loads((STRINGS / f"{lang}.json").read_text(encoding="utf-8"))
        wrong = sorted(key for key, value in data.items() if not isinstance(value, str))
        assert not wrong, f"{lang}.json has non-string values: {wrong[:10]}"
