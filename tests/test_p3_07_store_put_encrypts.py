"""P3-07 (أ): `omni store put --encrypt` must not leave the value readable.

The negative control is the plain path: without ``--encrypt`` the marker has to
be findable in the stored bytes, otherwise this test proves nothing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from omni.cli.main import app

MARKER = "OMNI-P3-07-MARKER-2f4c9a"
PASSPHRASE = "correct horse battery staple 7"  # noqa: S105 - test value, not a real secret


def _put(runner: CliRunner, source: Path, root: Path, *extra: str) -> Any:
    return runner.invoke(
        app,
        ["store", "put", str(source), "--root", str(root), *extra],
        input=PASSPHRASE + "\n",
    )


def _raw_bytes(root: Path) -> bytes:
    files = sorted(path for path in (root / "objects").rglob("*") if path.is_file())
    return b"".join(path.read_bytes() for path in files)


def test_plain_put_leaves_the_marker_readable(tmp_path: Path) -> None:
    source = tmp_path / "invoice.txt"
    source.write_text(f"vendor: ACME\nnote: {MARKER}\n", encoding="utf-8")
    root = tmp_path / "store"

    result = _put(CliRunner(), source, root)

    assert result.exit_code == 0, result.output
    assert '"encrypted": false' in result.output
    assert MARKER.encode() in _raw_bytes(root)


def test_encrypted_put_hides_the_marker_and_round_trips(tmp_path: Path) -> None:
    source = tmp_path / "invoice.txt"
    body = f"vendor: ACME\nnote: {MARKER}\n"
    source.write_text(body, encoding="utf-8")
    root = tmp_path / "store"

    put = _put(CliRunner(), source, root, "--encrypt", "--passphrase-stdin")

    assert put.exit_code == 0, put.output
    assert '"encrypted": true' in put.output
    assert '"key_id": null' not in put.output
    stored = _raw_bytes(root)
    assert MARKER.encode() not in stored, "marker readable in stored bytes"

    key = put.output.split('"key": "', 1)[1].split('"', 1)[0]
    out = tmp_path / "back.txt"
    got = CliRunner().invoke(
        app,
        ["store", "get", key, "--out", str(out), "--root", str(root), "--passphrase-stdin"],
        input=PASSPHRASE + "\n",
    )
    assert got.exit_code == 0, got.output
    assert out.read_text(encoding="utf-8") == body


def test_wrong_passphrase_cannot_open_the_object(tmp_path: Path) -> None:
    source = tmp_path / "invoice.txt"
    source.write_text(f"note: {MARKER}\n", encoding="utf-8")
    root = tmp_path / "store"

    put = _put(CliRunner(), source, root, "--encrypt", "--passphrase-stdin")
    assert put.exit_code == 0, put.output
    key = put.output.split('"key": "', 1)[1].split('"', 1)[0]
    out = tmp_path / "back.txt"

    got = CliRunner().invoke(
        app,
        ["store", "get", key, "--out", str(out), "--root", str(root), "--passphrase-stdin"],
        input="a different passphrase\n",
    )

    assert got.exit_code != 0, got.output
    assert not out.exists()
