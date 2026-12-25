"""The program's row number is not the file's own «#» column.

A ledger whose first column is «#» showed two columns with the same header: the
file's numbers and the row numbers the grid adds. The added column now says
«ترتيب» so the two can be told apart; the file's column keeps its own name.
"""

from __future__ import annotations

import duckdb
import pytest

from omni.branding.catalog import t


@pytest.fixture
def model(qapp):
    connection = duckdb.connect()
    connection.execute('CREATE TABLE t ("#" INTEGER, "البيان" VARCHAR, "مدين" DOUBLE)')
    connection.execute("INSERT INTO t VALUES (1, 'فاتورة', 1200.5), (2, 'سداد', 0)")
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - يحتاج Qt

    return DuckTableModel(connection, "t")


def test_the_added_column_has_its_own_header(model) -> None:
    labels = [model.column_label(index) for index in range(model.columnCount())]
    assert t("shell.grid.row_number") in labels, labels
    assert labels.count("#") == 1, f"the file's «#» and the row number share a header: {labels}"


def test_the_files_own_column_keeps_its_name(model) -> None:
    labels = [model.column_label(index) for index in range(model.columnCount())]
    assert "#" in labels, f"the file's own «#» column was renamed: {labels}"


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    """The application, without pytest-qt: the build machine has no such plugin."""
    from PySide6.QtWidgets import QApplication as _App

    return _App.instance() or _App([])
