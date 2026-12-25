"""P1-37: نسبة `provisional` ماتطلعش في أي مخرج كأنها معتمدة.

تسع نسب خصم وإضافة في الحزمة مصادرها سكان مش نص رسمي، ومحمد لسه ما أكّدش. الخطر
مش إن النسبة مؤقتة — الخطر إن حد يقراها كأنها نهائية. التستات دي بتقفل الطريق من
تلات نُقط:

1. كل حالة خصم وإضافة في الحزمة، نتيجتها على طبقة الحالات مش «محسوب» طول ما
   القاعدة مش متحققة، وفيها سطر بيقول كده.
2. الضابط السالب: نفس القاعدة لما تكون متحققة، النتيجة بتبقى «محسوب» والسطر
   المؤقت بيختفي — يعني العلامة بتتحرك مع الحقيقة مش مع النص.
3. حارس مصدر: مفيش ملف برّه `fiscal/withholding.py` و`fiscal/taxcase.py` بيقرا
   `withholding_rules` أو `rates` من الحزمة — فأي تقرير جديد مايقدرش يلفّ حوالين
   طبقة الحالات ويطبع نسبة عريانة.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from omni.fiscal import taxcase
from omni.fiscal.packs import load_pack
from omni.fiscal.taxcase import COMPUTED, PROVISIONAL, cases, compute_case

ROOT = Path(__file__).resolve().parents[1]
WHT_PACK = ROOT / "config/packs/eg-wht-2026.json"
DAY = "2026-12-12"

#: الملفات المسموح لها تقرا `rates`/`withholding_rules`، وكل واحد بسبب مكتوب:
ALLOWED = {
    # بيقرا نسب الخصم وبيحمّلها بقواعدها وحالتها (`verified`) — دي الطبقة نفسها.
    "src/omni/fiscal/withholding.py",
    # طبقة الحالات: هي اللي بتحوّل `verified=False` لـ`provisional` + سطر بيقوله.
    "src/omni/fiscal/taxcase.py",
    # بيقرا `rates` من حزمة **الدخل** (شرائح)، مش الخصم، وبيعلّم المؤقت بنفسه
    # (`PROVISIONAL_LABEL_AR`).
    "src/omni/fiscal/brackets.py",
    # مابيعرضش رقم: بيسأل بس «فيه نسبة مؤقتة في الحزمة؟» لملخص الجاهزية.
    "src/omni/fiscal/integrity.py",
}


def _wht_cases() -> list[taxcase.TaxCase]:
    return [definition for definition in cases() if definition.case_id.startswith("wht_")]


def _outcome(case_id: str):
    return compute_case(case_id, {"amount": "100000", "day": DAY})


def test_every_withholding_case_is_marked_provisional_until_verified() -> None:
    """تسع حالات، وكلها لازم تعلن إن النسبة مؤقتة — مفيش حالة بتعدّي بصمت."""
    definitions = _wht_cases()
    assert definitions, "no withholding cases were found in the pack"
    unmarked = []
    for definition in definitions:
        outcome = _outcome(definition.case_id)
        if outcome.status != PROVISIONAL:
            unmarked.append((definition.case_id, outcome.status))
            continue
        words = " ".join([*outcome.notes_ar, outcome.title_ar])
        if "مؤقتة" not in words and "حالة القاعدة" not in words:
            unmarked.append((definition.case_id, "no provisional note"))
    assert unmarked == [], unmarked


def test_a_verified_rule_stops_being_marked(monkeypatch: pytest.MonkeyPatch) -> None:
    """الضابط السالب: لما القاعدة تبقى متحققة، العلامة تختفي والحالة تبقى محسوب."""
    pack = load_pack(WHT_PACK)
    raw = pack.raw
    rules = [dict(entry) for entry in raw["withholding_rules"]]
    for entry in rules:
        entry["verified"] = True
    patched = dict(raw)
    patched["withholding_rules"] = rules

    real_load = taxcase.load_pack

    def load_patched(path, *args, **kwargs):  # noqa: ANN001, ANN202
        loaded = real_load(path, *args, **kwargs)
        if Path(path).name == WHT_PACK.name:
            object.__setattr__(loaded, "raw", patched) if not isinstance(loaded, dict) else None
            try:
                loaded.raw = patched  # type: ignore[misc]
            except Exception:  # noqa: BLE001 - الحزمة ممكن تكون frozen
                pass
        return loaded

    monkeypatch.setattr(taxcase, "load_pack", load_patched)
    case_id = _wht_cases()[0].case_id
    outcome = _outcome(case_id)
    assert outcome.status == COMPUTED, outcome.status
    assert "مؤقتة" not in " ".join(outcome.notes_ar)


def _reads_a_rate(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
            if node.slice.value in {"withholding_rules", "rates"}:
                return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "get" and node.args and isinstance(node.args[0], ast.Constant):
                if node.args[0].value in {"withholding_rules", "rates"}:
                    return True
    return False


def test_only_the_two_layers_read_the_rates() -> None:
    """حارس مصدر: أي ملف جديد بيقرا النسب من الحزمة بيلفّ حوالين العلامة."""
    offenders = []
    for path in (ROOT / "src" / "omni").rglob("*.py"):
        relative = path.relative_to(ROOT).as_posix()
        if relative in ALLOWED:
            continue
        if _reads_a_rate(path):
            offenders.append(relative)
    assert offenders == [], offenders
