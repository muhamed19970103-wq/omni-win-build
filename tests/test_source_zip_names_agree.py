"""Both source-zip producers write one name, one folder and a COMMIT they generate.

DF-176 (12 December 2026): the build guide's step zero was `type COMMIT`, but the
producer the pipeline calls read a `COMMIT` file that `.gitignore` keeps out of the
tree, so it crashed on a clean checkout instead of writing one, and the guide named
an archive (`omnianalyzer-source.zip`) that neither producer made.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY_SCRIPT = ROOT / "scripts" / "make_source_zip.py"
SH_SCRIPT = ROOT / "scripts" / "make_source_zip.sh"
README = ROOT / "README-BUILD.md"
GITIGNORE = ROOT / ".gitignore"


def test_both_producers_write_the_same_archive_name_and_folder() -> None:
    for script in (PY_SCRIPT, SH_SCRIPT):
        text = script.read_text(encoding="utf-8")
        assert "omnianalyzer-src-" in text, f"{script.name} مابيسّميش الحزمة بالاسم المعتمد"
        assert "omnianalyzer/" in text, f"{script.name} مابيحطش الفولدر `omnianalyzer/`"


def test_the_python_producer_generates_the_commit_it_stamps() -> None:
    text = PY_SCRIPT.read_text(encoding="utf-8")
    assert 'ROOT / "COMMIT"' not in text, "السكربت بيقرا COMMIT من الشجرة، وهو في .gitignore"
    assert "sha: {sha}" in text, "السكربت مابيكتبش سطر sha بنفسه"
    assert "COMMIT" in GITIGNORE.read_text(encoding="utf-8"), "COMMIT مش مستثنى، فالفرضية اتغيّرت"


def test_the_build_readme_names_the_archive_the_producers_make() -> None:
    text = README.read_text(encoding="utf-8")
    assert "omnianalyzer-src-" in text, "الدليل مابيسمّيش اسم الحزمة الحقيقي"
    assert "omnianalyzer-source.zip" not in text, "الدليل لسه بيسمّي حزمة مفيش حد بيطلّعها"
    assert "type COMMIT" in text, "خطوة التحقق من الكوميت مش في الدليل"
