"""After a file opens, the home screen says what the next step is.

The home screen left a large empty area under the preview and the user had to
guess that «فحص الجدول» comes next. The card names the step, shows where the
user is in the five steps, and carries real buttons — not a second path.
"""

from __future__ import annotations

import os

import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.branding.catalog import t  # noqa: E402
from omni.ui.app import create_app  # noqa: E402
from omni.ui.grid import DuckTableModel  # noqa: E402
from omni.ui.window import MainWindow  # noqa: E402


@pytest.fixture
def app():
    yield create_app([])


def _window() -> MainWindow:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE src (amount DOUBLE)")
    connection.execute("INSERT INTO src VALUES (1.0), (2.0)")
    window = MainWindow(
        DuckTableModel(connection, "src"), dataset_label="ledger.csv", with_shell=True
    )
    window.resize(1200, 800)
    return window


def test_the_card_is_hidden_until_a_file_is_open(app) -> None:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE src (amount DOUBLE)")
    window = MainWindow(
        DuckTableModel(connection, "src"), dataset_label="فاضي", with_shell=True
    )
    window.show()
    app.processEvents()
    window.shell.update_kpis()
    assert not window.shell.home.next_card.isVisible(), "the card promises a step with no file"
    window.close()


def test_the_card_names_the_step_and_carries_real_buttons(app) -> None:
    window = _window()
    window.show()
    app.processEvents()
    window.shell.update_kpis()
    home = window.shell.home
    assert home.next_card.isVisible(), "the card never appeared with a table open"
    assert t("shell.steps.quality") in home.next_state.text()
    roles = set(home.next_buttons)
    assert roles == {"quality", "clean", "analysis"}, roles
    window.close()


def test_each_button_role_has_a_handler(app) -> None:
    """A role nothing claims answers with a notice — that is a dead button."""
    window = _window()
    window.show()
    app.processEvents()
    source = (
        __import__("pathlib").Path(__file__).resolve().parents[1]
        / "src"
        / "omni"
        / "ui"
        / "shell"
        / "controller.py"
    ).read_text(encoding="utf-8")
    for role in ("quality", "clean", "analysis"):
        assert f'role == "{role}"' in source, f"no handler claims the «{role}» button"
    window.close()


def test_the_step_has_one_name_on_the_bar_and_on_the_card(app) -> None:
    """«فحص الجودة» على الشريط و«افحص الجدول» على الزرار = خطوتين في نظر القارئ."""
    window = _window()
    window.show()
    app.processEvents()
    window.shell.update_kpis()
    home = window.shell.home
    assert home.next_primary.text() == t("shell.steps.quality"), (
        "the button and the step bar name the same step differently"
    )
    assert t("shell.steps.quality") in home.next_state.text()
    window.close()
