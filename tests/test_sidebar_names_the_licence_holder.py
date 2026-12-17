"""اسم اللي في الشريط الجانبي جاي من الترخيص، مش مكتوب في الكتالوج (DF-186).

الكتالوج كان فيه اسم شخص ووظيفته، فكل نسخة بتتباع كانت بتفتح على إنه هو
اللي داخل. الاسم بقى من `holder` في الترخيص، ونسخة بلا ترخيص بتقول «مستخدم»
و«حساب محلي».
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from omni.branding.catalog import t
from omni.commercial import active
from omni.commercial.activation import LicenceStatus
from omni.ui import identity


@pytest.fixture
def catalogue() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "src" / "omni" / "branding" / "strings" / "ar.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_no_persons_name_is_written_into_the_strings(catalogue: dict[str, str]) -> None:
    """مفيش اسم شخص في نصوص الواجهة: اللي بيظهر هو اللي الترخيص بيقوله."""
    joined = " ".join(catalogue.values())
    for word in ("شديد", "shedeed", "Muhamed", "محلل احترافي شخصي"):
        assert word not in joined, word


def test_without_a_licence_the_card_names_nobody(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(active, "_current", None)
    initials, name, role = identity.user_card()
    assert name == t("shell.sidebar.user_name_guest")
    assert role in {t("shell.sidebar.user_role_guest"), ""}
    assert initials == t("shell.sidebar.user_initials_guest")


def test_the_licence_holder_is_the_name_on_the_card(monkeypatch: pytest.MonkeyPatch) -> None:
    status = LicenceStatus(
        state="valid", message_ar="", holder="شركة النور للتجارة", edition="احترافي"
    )
    monkeypatch.setattr(active, "_current", status)
    initials, name, role = identity.user_card()
    assert name == "شركة النور للتجارة"
    assert role == "احترافي"
    assert initials == "ش.ا"
