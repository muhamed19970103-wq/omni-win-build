"""`azure-pipelines.yml` بيمشي نفس خطوات `windows.yml`، والتست بيمنع إنهم يفترقوا.

GitHub Actions اتقفل على الحساب بسبب الفوترة، وAzure Pipelines بيدي وكيل ويندوز
من غير كارت. الملف مش نسخة تانية من الخطة: نفس الخطوات بنفس الأوامر، عشان رن
أخضر هناك يعني نفس الحاجة زي رن أخضر هنا. وأي خطوة تتغير في واحد لازم تتغير في
التاني، وإلا التست ده بيفشل.
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
GITHUB = REPO / ".github" / "workflows" / "windows.yml"
AZURE = REPO / "azure-pipelines.yml"

#: خطوات اتضافت في Azure مالهاش مقابل في GitHub (شرحها جوه الملف نفسه).
AZURE_ONLY = {"Re-materialise the working tree with LF line endings"}


def github_steps() -> list[str]:
    workflow = yaml.safe_load(GITHUB.read_text(encoding="utf-8"))
    return [
        step["name"]
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if step.get("name")
    ]


def azure_steps() -> list[str]:
    pipeline = yaml.safe_load(AZURE.read_text(encoding="utf-8"))
    return [
        step["displayName"]
        for job in pipeline["jobs"]
        for step in job["steps"]
        if step.get("displayName")
    ]


def test_every_github_step_is_in_the_azure_pipeline() -> None:
    azure = set(azure_steps())
    missing = [name for name in github_steps() if name not in azure]
    assert not missing, "خطوات في windows.yml ومش في azure-pipelines.yml:\n" + "\n".join(missing)


def test_the_azure_pipeline_adds_nothing_unexplained() -> None:
    github = set(github_steps())
    extra = [name for name in azure_steps() if name not in github and name not in AZURE_ONLY]
    assert not extra, "خطوات في Azure مالهاش مقابل ومش مذكورة في AZURE_ONLY:\n" + "\n".join(extra)


def test_the_azure_pipeline_runs_manually_only() -> None:
    pipeline = yaml.safe_load(AZURE.read_text(encoding="utf-8"))
    assert pipeline["trigger"] == "none"
    assert pipeline["pr"] == "none"


def test_the_azure_pipeline_carries_no_secret() -> None:
    """التوكنات بتيجي من service connection أو variable group، مش من الملف."""
    text = AZURE.read_text(encoding="utf-8")
    for marker in ("ghp_", "github_pat_", "password:", "BEGIN PRIVATE KEY", "client_secret"):
        assert marker not in text, f"azure-pipelines.yml carries {marker!r}"
