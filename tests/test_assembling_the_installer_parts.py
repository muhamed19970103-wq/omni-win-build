"""أداة تجميع أجزاء المثبت: الأربع حالات اللي لازم تتعامل صح.

الدرايف بيقبل ٢٥ ميجا للملف، فالمثبت بينزل أجزاء + ملف بيان فيه حجم كل جزء
وبصمته. الأداة دي بتجمّع، وبترفض بأربع طرق مختلفة — وكل رفض ليه كود خروجه:

0 تم · 1 جزء ناقص · 2 حجم غلط · 3 بصمة غلط · 4 الملف النهائي مش مطابق

الحالات دي بتتجرّب على ويندوز في جوب السويت (windows-2022) زيها زي أي تست تاني،
وعلى لينكس في نفس الملف.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "packaging" / "assemble_parts.py"


def _write_package(folder: Path, payload: bytes, *, parts: int = 3) -> Path:
    """اكتب أجزاء الملف + البيان اللي بيوصفهم، وارجّع مسار البيان."""
    chunk = (len(payload) + parts - 1) // parts
    described = []
    for index in range(parts):
        block = payload[index * chunk : (index + 1) * chunk]
        name = f"part{index + 1:02d}.bin"
        (folder / name).write_bytes(block)
        described.append(
            {"name": name, "size": len(block), "sha256": hashlib.sha256(block).hexdigest()}
        )
    manifest = {
        "target": "setup.exe",
        "size": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "parts": described,
    }
    path = folder / "PARTS.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _run(manifest: Path) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - our own tool, our own interpreter
        [sys.executable, str(TOOL), str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_a_complete_package_assembles_and_matches(tmp_path: Path) -> None:
    payload = b"omni-installer-" * 5000
    manifest = _write_package(tmp_path, payload)
    done = _run(manifest)
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "setup.exe").read_bytes() == payload


def test_a_missing_part_is_named(tmp_path: Path) -> None:
    manifest = _write_package(tmp_path, b"x" * 9000)
    (tmp_path / "part02.bin").unlink()
    done = _run(manifest)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "part02.bin" in done.stderr


def test_a_wrong_size_is_refused(tmp_path: Path) -> None:
    manifest = _write_package(tmp_path, b"y" * 9000)
    with (tmp_path / "part02.bin").open("ab") as handle:
        handle.write(b"extra")
    done = _run(manifest)
    assert done.returncode == 2, done.stdout + done.stderr
    assert not (tmp_path / "setup.exe").exists(), "مفيش ملف نهائي يتكتب من أجزاء غلط"


def test_a_corrupted_part_is_refused(tmp_path: Path) -> None:
    manifest = _write_package(tmp_path, b"z" * 9000)
    part = tmp_path / "part02.bin"
    data = bytearray(part.read_bytes())
    data[0] ^= 0xFF  # نفس الحجم، محتوى مختلف
    part.write_bytes(bytes(data))
    done = _run(manifest)
    assert done.returncode == 3, done.stdout + done.stderr
    assert "البصمة" in done.stderr


def test_an_assembled_file_that_does_not_match_the_declared_hash_is_refused(
    tmp_path: Path,
) -> None:
    """الأجزاء سليمة والبيان بيقول بصمة تانية: الرفض عند الملف النهائي."""
    payload = b"q" * 6000
    manifest = _write_package(tmp_path, payload)
    described = json.loads(manifest.read_text(encoding="utf-8"))
    described["sha256"] = "0" * 64
    manifest.write_text(json.dumps(described, ensure_ascii=False), encoding="utf-8")
    done = _run(manifest)
    assert done.returncode == 4, done.stdout + done.stderr
