"""الـtag بيتحط على شجرة عدّت حارسها هي — والحارس بيشغّل قبل الـtag مش بعده.

المراجعين (٢٩ ديسمبر ٢٠٢٦) قالوا بالحرف إن «الشجرة اللي بتتسلّم عمرها ما هي
الشجرة اللي اتستت»: جوب النشر بيكتب `BUILD-RECORD.md` **بعد** السويت،
و`docs/START-HERE.md` بياخد رأسه من السجل، فالكوميت اللي بيتحط عليه الـtag
سجلُه 0.1.49 وبلوك ملفه لسه 0.1.48. الإصلاح اتنين حاجات، والاتنين متحرسين هنا:

١. جوب السويت بيقيس أرقام `START-HERE` على نفس الشجرة وبيسلّمها كملف.
٢. جوب النشر بيولّد البلوك من الملف ده، وبيشغّل `--check` **قبل** الـtag:
   لو سقط، مفيش release.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/public-build.yml"


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _release_script() -> str:
    jobs = _workflow()["jobs"]
    steps = jobs["release"]["steps"]
    named = [step for step in steps if "build_record.py" in str(step.get("run", ""))]
    assert named, "the release job no longer runs build_record.py"
    return named[0]["run"]


def test_the_suite_job_measures_the_numbers_the_doc_is_built_from() -> None:
    """الأرقام اللي محتاجة pytest/ruff بتتقاس في الجوب اللي عنده الحزمة."""
    jobs = _workflow()["jobs"]
    measured = [step for step in jobs["suite"]["steps"] if "start_here_numbers.py" in str(step.get("run", ""))]
    assert measured, "the suite job does not measure start_here_numbers.py"
    assert "start-here-numbers.json" in measured[0]["run"]

    uploaded = [
        step
        for step in jobs["suite"]["steps"]
        if str(step.get("with", {}).get("name", "")) == "start-here-numbers"
    ]
    assert uploaded, "the suite job does not upload start-here-numbers"


def test_the_release_job_has_the_history_the_guard_reads() -> None:
    """الحارس بيدوّر على كوميتات في الهيستوري، وعمق ١ بيخليه يتخطى بدل ما يفحص."""
    steps = _workflow()["jobs"]["release"]["steps"]
    checkout = next(step for step in steps if str(step.get("uses", "")).startswith("actions/checkout"))
    assert checkout.get("with", {}).get("fetch-depth") == 0


def test_the_release_job_downloads_the_measured_numbers() -> None:
    steps = _workflow()["jobs"]["release"]["steps"]
    names = {str(step.get("with", {}).get("name", "")) for step in steps}
    assert "start-here-numbers" in names


def test_the_guard_runs_before_the_tag_exists() -> None:
    """`--check` لازم يجي قبل `gh release create`، وإلا الـtag بيتحط والفشل بعده."""
    script = _release_script()
    write_at = script.find("--write --from")
    check_at = script.find("--check --from")
    tag_at = script.find("gh release create")
    assert write_at != -1, "the record step does not regenerate START-HERE"
    assert check_at != -1, "the record step does not run the START-HERE guard"
    assert tag_at != -1, "the release job does not create the tag"
    assert write_at < check_at < tag_at
    assert "exit 1" in script[check_at:tag_at], "a failed guard does not stop the tag"
    assert "docs/START-HERE.md" in script[check_at:tag_at], "the regenerated doc is not committed"


def test_the_measured_file_carries_every_row_the_block_needs() -> None:
    """`numbers_from` بياخد اللي يتقاس بس؛ لو الملف ناقص، السجل بيطلع بأرقام ناقصة."""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import start_here_numbers as script

    assert set(script.MEASURED) >= {
        "fuzz_tests",
        "fuzz_passed",
        "fuzz_skipped",
        "fuzz_targets",
        "fuzz_seeds",
        "formatted_files",
        "test_files",
        "test_files_with_tests",
        "version",
    }

    measured = {key: 1 for key in script.MEASURED}
    path = ROOT / "start-here-numbers.test.json"
    path.write_text(json.dumps(measured), encoding="utf-8")
    try:
        values = script.numbers_from(path)
        assert values["head"] == script.record_head()
        assert "missing_commits" in values
    finally:
        path.unlink()
