"""DF-277 على الشاشة: التحذير بيبقى ليه زرار، والزرار بيغيّر السطر فعلاً.

التست بيفتح نافذة حقيقية على ملف جوه مشروع مشفّر: قبل الحماية الزرار موجود والسطر
بيقول «مش مشفّر»؛ بعد الحماية (بمربع حوار مستبدل) الزرار اختفى والسطر بقى «محمي
بعبارة» والـscheme على القرص اتغيّر. والضوابط السالبة: مشروع مش مشفّر أو ملف عادي
مالهمش زرار، لأن مفيش مفتاح يتلفّ.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.storage.keyprotect import NOTE_HEADLINE_AR_PASSPHRASE, SCHEME_PASSPHRASE
from omni.storage.project import Project
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.protection import passphrase_offer_for, protection_headline_for


def _model() -> DuckTableModel:
    frame = pd.DataFrame({"finding": ["نقص مستندات"], "amount": [1200.5]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _csv(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "ledger.csv"
    target.write_text("finding,amount\nنقص مستندات,1200.5\n", encoding="utf-8")
    return target


@pytest.fixture(scope="module")
def app():
    return create_app([])


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "profile"
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(base))
    return base


def _window(app, source: Path):
    window = main_window(_model(), dataset_label="دفتر")
    window.resize(1366, 768)
    window.show()
    window.load_path(source)
    app.processEvents()
    return window


def test_the_screen_offers_the_step_and_it_changes_the_line(
    app, tmp_path: Path, profile: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = Project.create(tmp_path / "proj", "مشروع", encrypt=True)
    project.close()
    source = _csv(tmp_path / "proj")
    window = _window(app, source)

    button = getattr(window, "protect_button", None)
    assert button is not None, "the warning came with no way to act on it"
    assert button.text() == "احمي بعبارة"
    # السطر بيفرق بالمنصة (DPAPI على ويندوز، «مش مشفّر» على لينكس): بنسأل
    # المنصة بدل ما نثبّت نص واحدة منهم.
    from omni.storage.keyprotect import (  # noqa: PLC0415 - داخل التست بقصد
        NOTE_HEADLINE_AR_PROFILE_DPAPI,
        NOTE_HEADLINE_AR_PROFILE_PLAIN,
        active_scheme,
    )

    expected = (
        NOTE_HEADLINE_AR_PROFILE_DPAPI
        if active_scheme() == "dpapi-v1"
        else NOTE_HEADLINE_AR_PROFILE_PLAIN
    )
    assert window.protection_label.text() == expected

    # مربع الحوار بيتبدل في التست: نفس المسار اللي الزرار بينده عليه.
    monkeypatch.setattr(
        "PySide6.QtWidgets.QInputDialog.getText",
        staticmethod(lambda *args, **kwargs: ("عبارة-قوية-للمشروع", True)),
    )
    button.click()
    app.processEvents()

    assert getattr(window, "protect_button", None) is None, "the button stayed after the key was wrapped"
    # الحذف المؤجّل بيسيب الزرار على الشاشة لحد ما الحلقة تلف (درس DF-16): لازم
    # يختفي في نفس اللحظة، وإلا المستخدم يشوف زرار بيعمل حاجة خلصت.
    from PySide6.QtWidgets import QPushButton  # noqa: PLC0415

    assert window.findChild(QPushButton, "protectWithPassphrase") is None
    assert window.protection_label.text() == NOTE_HEADLINE_AR_PASSPHRASE
    manifest = json.loads((tmp_path / "proj" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["encryption"]["key_protection"] == SCHEME_PASSPHRASE
    assert protection_headline_for(source) == NOTE_HEADLINE_AR_PASSPHRASE
    window.close()


def test_an_unencrypted_project_gets_no_button(app, tmp_path: Path) -> None:
    project = Project.create(tmp_path / "plain", "عادي")
    project.close()
    source = _csv(tmp_path / "plain")
    assert passphrase_offer_for(source) is None
    window = _window(app, source)
    assert getattr(window, "protect_button", None) is None
    window.close()


def test_a_loose_file_gets_no_button(app, tmp_path: Path) -> None:
    source = _csv(tmp_path / "loose")
    assert passphrase_offer_for(source) is None
    window = _window(app, source)
    assert getattr(window, "protect_button", None) is None
    window.close()
