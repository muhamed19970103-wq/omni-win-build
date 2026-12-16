"""سطر الحماية في الشريط بيتغذّى من مشروع حقيقي، ومابيقولش حاجة عن حالة مجهولة.

اللقطتين قبل كده اتعملوا بتمرير نص من برّه — ده كان زينة. التستات دي بتفتح ملفاً
حقيقياً وتتأكد إن السطر بيظهر لما الملف جوه مشروع تخزين، وبيختفي لما يكون ملفاً
عادياً، من غير أي نص يتسلّم للنافذة.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.storage.project import Project
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.protection import protection_headline_for


def _model() -> DuckTableModel:
    frame = pd.DataFrame({"finding": ["نقص مستندات"], "amount": [1200.5]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module")
def app():
    return create_app([])


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "profile"
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(base))
    return base


def _csv(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "ledger.csv"
    target.write_text("finding,amount\nنقص مستندات,1200.5\n", encoding="utf-8")
    return target


def test_a_file_inside_a_storage_project_shows_its_state(
    app, tmp_path: Path, profile: Path
) -> None:
    _ = profile
    project = Project.create(tmp_path / "proj", "مشروع", encrypt=True)
    project.close()
    source = _csv(tmp_path / "proj")

    window = main_window(_model(), dataset_label="دفتر")
    window.resize(1200, 800)
    window.show()
    window.load_path(source)
    app.processEvents()

    label = getattr(window, "protection_label", None)
    assert label is not None, "the line did not appear for a project that has a key"
    assert label.text() == protection_headline_for(source)
    assert "مش مشفّر" in label.text() or "محمي" in label.text()
    window.close()


def test_a_plain_file_outside_any_project_shows_nothing(app, tmp_path: Path) -> None:
    source = _csv(tmp_path / "loose")

    window = main_window(_model(), dataset_label="دفتر")
    window.resize(1200, 800)
    window.show()
    window.load_path(source)
    app.processEvents()

    assert getattr(window, "protection_label", None) is None, (
        "the bar claimed a protection state for a file that has no project"
    )
    window.close()


def test_an_unencrypted_storage_project_says_storage_is_not_encrypted(app, tmp_path: Path) -> None:
    project = Project.create(tmp_path / "plainproj", "عادي")
    project.close()
    source = _csv(tmp_path / "plainproj")

    window = main_window(_model(), dataset_label="دفتر")
    window.resize(1200, 800)
    window.show()
    window.load_path(source)
    app.processEvents()

    label = getattr(window, "protection_label", None)
    assert label is not None
    assert label.text() == protection_headline_for(source)
    assert "مش مشفّر" in label.text()
    window.close()


def test_the_line_is_empty_when_the_key_is_nowhere_we_know(tmp_path: Path, profile: Path) -> None:
    """مشروع مشفّر ومفتاحه مش في المجلد ولا في البروفايل: منقولش حاجة."""
    _ = profile
    project = Project.create(tmp_path / "gone", "غايب", encrypt=True)
    project.close()
    source = _csv(tmp_path / "gone")
    entry = next((tmp_path / "profile" / "projects").glob("*.json"))
    entry.unlink()

    assert protection_headline_for(source) == ""
