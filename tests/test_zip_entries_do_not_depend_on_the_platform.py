"""The zip entries the product writes do not depend on the machine that wrote them.

``ZipInfo`` takes "version made by" from the platform: 0 on Windows, 3 elsewhere, so the
same workbook or support bundle came out with different bytes depending on where it was
written. Both writers pin it now (DF-43), and this holds them to it: an entry whose
platform byte follows the machine would make one export two different files.
"""

from __future__ import annotations

import zipfile
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from omni.commercial.support import build_bundle
from omni.storage.xlsx_direct import export_query_direct
from omni.storage.xlsx_stream import ExportResult

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


def _create_systems(path: Path) -> set[int]:
    """The "version made by" platform byte of every entry in ``path``."""
    with zipfile.ZipFile(path) as archive:
        return {info.create_system for info in archive.infolist()}


def test_an_exported_workbook_pins_the_platform_byte(tmp_path: Path) -> None:
    """Including the sheet, which is written through a stream rather than writestr."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT 1 AS a, 'x' AS b")
    target = tmp_path / "book.xlsx"
    export_query_direct(connection, "SELECT * FROM t", target, result_factory=ExportResult)
    assert _create_systems(target) == {0}


def test_a_support_bundle_pins_the_platform_byte(tmp_path: Path) -> None:
    """Every entry, including the manifest and the summary, not just the logs."""
    log = tmp_path / "startup.log"
    log.write_text("OMNI-STARTUP-OK 0.1.0\n", encoding="utf-8")
    bundle = build_bundle(
        tmp_path / "bundle.zip",
        facts={"app_version": "0.1.0"},
        logs=[log],
        now=NOW,
    )
    assert _create_systems(bundle.path) == {0}
