"""الوركفلو بتاع ويندوز بيفضل أصغر سطح ممكن قبل ما يشتغل على جهاز محمد.

المشغّل هيكون جوب واحد (ephemeral) على الجهاز اليومي، فالحاجات اللي بتتغير من
غير ما حد يبص — زناد تلقائي، صلاحية زيادة، أكشن على tag بيتحرك، سر جوّه الجوب —
كلها ممنوعة هنا، والاختبار ده هو اللي بيمسكها.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "windows.yml"

#: owner/repo@<40 hex>. A tag, a branch or a short SHA is not a pin.
PINNED = re.compile(r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")


def _document() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _triggers() -> set[str]:
    document = _document()
    # YAML 1.1 reads the bare key ``on`` as the boolean True.
    block = document.get("on", document.get(True))
    if isinstance(block, str):
        return {block}
    if isinstance(block, list):
        return set(block)
    return set(block or {})


def _steps() -> list[dict]:
    jobs = _document()["jobs"]
    windows = [job for job in jobs.values() if "ubuntu" not in str(job.get("runs-on", ""))]
    assert len(windows) == 1, f"the workflow must carry one Windows job, found {len(windows)}"
    return list(windows[0]["steps"])


def test_the_workflow_never_starts_itself() -> None:
    """زناد تلقائي واحد على جهاز شخصي معناه كود بيشتغل من غير ما حد يقرر."""
    assert _triggers() == {"workflow_dispatch"}


def test_the_token_can_only_read_the_repository() -> None:
    assert _document()["permissions"] == {"contents": "read"}


def test_no_job_asks_for_more_permissions() -> None:
    for name, job in _document()["jobs"].items():
        assert "permissions" not in job, f"{name} widens the workflow's permissions"


def test_every_action_is_pinned_to_a_full_commit() -> None:
    """الـtag اللي بيتحرك = كود جديد بيشتغل على الجهاز من غير ما نغيّر حاجة."""
    used = [step["uses"] for step in _steps() if "uses" in step]
    assert used, "the job runs no actions at all, so this guard proves nothing"
    unpinned = [uses for uses in used if not PINNED.match(uses.split(" #")[0].strip())]
    assert not unpinned, f"not pinned to a full commit: {unpinned}"


def test_the_job_carries_no_secrets() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in text
    assert "secrets:" not in text


def test_the_dispatch_requires_the_commit_it_must_build() -> None:
    """`workflow_dispatch` بيتشغّل على أي ref، فالـcommit لازم يتطلب بالاسم."""
    document = _document()
    inputs = document.get("on", document.get(True))["workflow_dispatch"]["inputs"]
    expected = inputs.get("expected_sha")
    assert expected is not None, "the dispatch has no expected_sha input"
    assert expected["required"] is True
    assert expected["type"] == "string"


def test_the_first_step_stops_the_job_on_a_different_commit() -> None:
    first = _steps()[0]
    body = first["run"]
    assert "GITHUB_SHA" in body
    assert "GITHUB_REF" in body
    assert "exit 1" in body
    assert "40" in body  # the 40-character check on the input
    assert first["env"]["EXPECTED_SHA"] == "${{ inputs.expected_sha }}"
    # A dispatch input is text from outside: it reaches the script through the
    # environment and is never pasted into it.
    assert "${{ inputs." not in body


def test_nothing_is_built_before_that_check() -> None:
    names = [step["name"] for step in _steps()]
    build = [index for index, name in enumerate(names) if name.lower().startswith("build exe")]
    assert build, "the job has no build step at all"
    assert build[0] > 0, "the build step is the first step, so nothing checks the commit first"
    assert "commit" in names[0].lower()


def test_the_last_step_cleans_the_work_folder_whatever_happened() -> None:
    last = _steps()[-1]
    assert "clean" in last["name"].lower()
    assert last.get("if") == "always()"
    assert "_work" in last["run"] or "GITHUB_WORKSPACE" in last["run"]
