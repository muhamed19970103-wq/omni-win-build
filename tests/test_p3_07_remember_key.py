"""P3-07 (أ): «افتكر على الجهاز» بيحفظ المفتاح في البروفايل مش جنب الداتا."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from omni.cli.main import app
from omni.storage import keyprotect

PASSPHRASE = "correct horse battery staple 7"  # noqa: S105 - test value
MARKER = "OMNI-P3-07-REMEMBER-9d1e"


class _FakeOs:
    """A stand-in for DPAPI: the platform is not Windows in CI."""

    name = keyprotect.SCHEME_DPAPI

    def protect(self, data: bytes, _entropy: bytes) -> bytes:
        return b"OS" + data

    def unprotect(self, blob: bytes, _entropy: bytes) -> bytes:
        assert blob[:2] == b"OS"
        return blob[2:]


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "profile"
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(base))
    return base


def test_without_an_os_backend_remember_is_refused(tmp_path: Path, profile: Path) -> None:
    source = tmp_path / "invoice.txt"
    source.write_text(f"note: {MARKER}\n", encoding="utf-8")
    root = tmp_path / "store"
    keyprotect.set_backend(None)

    result = CliRunner().invoke(
        app,
        [
            "store",
            "put",
            str(source),
            "--root",
            str(root),
            "--encrypt",
            "--remember",
            "--passphrase-stdin",
        ],
        input=PASSPHRASE + "\n",
    )

    assert result.exit_code != 0, result.output
    assert not (profile / "remembered").exists()


def test_remembered_key_opens_the_object_without_a_passphrase(
    tmp_path: Path, profile: Path
) -> None:
    source = tmp_path / "invoice.txt"
    body = f"note: {MARKER}\n"
    source.write_text(body, encoding="utf-8")
    root = tmp_path / "store"
    keyprotect.set_backend(_FakeOs())
    try:
        put = CliRunner().invoke(
            app,
            [
                "store",
                "put",
                str(source),
                "--root",
                str(root),
                "--encrypt",
                "--remember",
                "--passphrase-stdin",
            ],
            input=PASSPHRASE + "\n",
        )
        assert put.exit_code == 0, put.output
        saved: list[Path] = list((profile / "remembered").glob("*.json"))
        assert len(saved) == 1
        assert root not in saved[0].parents, "the key was saved inside the store"

        key = put.output.split('"key": "', 1)[1].split('"', 1)[0]
        out = tmp_path / "back.txt"
        got = CliRunner().invoke(app, ["store", "get", key, "--out", str(out), "--root", str(root)])
        assert got.exit_code == 0, got.output
        assert out.read_text(encoding="utf-8") == body
    finally:
        keyprotect.set_backend(None)


def test_a_remembered_key_is_useless_on_another_machine(tmp_path: Path, profile: Path) -> None:
    _ = profile  # the fixture points the profile at tmp_path; the test only needs that
    source = tmp_path / "invoice.txt"
    source.write_text(f"note: {MARKER}\n", encoding="utf-8")
    root = tmp_path / "store"
    keyprotect.set_backend(_FakeOs())
    try:
        put = CliRunner().invoke(
            app,
            [
                "store",
                "put",
                str(source),
                "--root",
                str(root),
                "--encrypt",
                "--remember",
                "--passphrase-stdin",
            ],
            input=PASSPHRASE + "\n",
        )
        assert put.exit_code == 0, put.output
    finally:
        keyprotect.set_backend(None)
    key = put.output.split('"key": "', 1)[1].split('"', 1)[0]
    out = tmp_path / "back.txt"

    got = CliRunner().invoke(app, ["store", "get", key, "--out", str(out), "--root", str(root)])

    assert got.exit_code != 0, got.output
    assert not out.exists()
