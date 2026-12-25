"""DF-07: الـscheme الحقيقي على مكنة ويندوز بيتقاس، مش بيتفترض.

التستات التانية بتثبّت backend مزيّف، فبتثبت إن الشكل والضوابط صح — مش إن
`CryptProtectData` اتنادى على حساب ويندوز حقيقي. السكربت ده هو اللي بيقيسها في
جوب ويندوز، والتستات هنا بتثبت إنه (أ) متوصّل بالجوب، (ب) بيرفض أي scheme مش
`dpapi`، (ج) بيرفض مفتاح سايب جنب الداتا — والتلاتة بتتحقق بضوابط سالبة.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import ModuleType

import pytest

from omni.storage import keyprotect
from omni.storage.project import Project
from tests.test_key_protection import FakeDpapi, use_backend

yaml = pytest.importorskip("yaml")

REPO = Path(__file__).resolve().parents[1]
WORKFLOW = REPO / ".github" / "workflows" / "public-build.yml"
SCRIPT = REPO / "scripts" / "prove_dpapi_on_this_machine.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("prove_dpapi", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def restore_profile_env():
    """السكربت بيضبط `OMNI_PROFILE_DIR`؛ منسيبش الأثر لباقي التستات."""
    before = os.environ.get("OMNI_PROFILE_DIR")
    yield
    if before is None:
        os.environ.pop("OMNI_PROFILE_DIR", None)
    else:
        os.environ["OMNI_PROFILE_DIR"] = before


def _suite_steps() -> list[dict]:
    document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    jobs = document["jobs"]
    suite = [
        job
        for job in jobs.values()
        if any("pytest" in str(step.get("run", "")) for step in job.get("steps", []))
    ]
    assert len(suite) == 1, f"expected one job that runs the suite, found {len(suite)}"
    return list(suite[0]["steps"])


def test_the_windows_job_runs_the_dpapi_proof() -> None:
    """الخطوة موجودة في جوب السويت، وبتشغّل السكربت، وبتفشل لو رجع بكود."""
    steps = _suite_steps()
    proof = [step for step in steps if "prove_dpapi_on_this_machine" in str(step.get("run", ""))]
    assert proof, "the build job never proves the key wrapping on this machine"
    run = str(proof[0]["run"])
    assert "python scripts/prove_dpapi_on_this_machine.py" in run
    assert "throw" in run, "a non-zero exit must fail the job, not just print"


def test_the_proof_passes_when_the_key_is_wrapped_by_this_account(monkeypatch) -> None:
    use_backend(monkeypatch, FakeDpapi("machine-a"))
    assert _script().main() == 0


def test_the_proof_fails_when_the_key_is_not_wrapped(monkeypatch, capsys) -> None:
    """الضابط السالب: مكنة بلا DPAPI (المفتاح `plain-v1`) لازم تفشل وبتسمّي الـscheme."""
    use_backend(monkeypatch, None)
    assert _script().main() == 3
    caught = capsys.readouterr()
    assert "plain" in caught.err or "scheme" in caught.err


def test_the_proof_fails_when_a_key_is_left_beside_the_data(monkeypatch, capsys) -> None:
    """الضابط السالب التاني: مفتاح سايب جنب الداتا بيسقّط الإثبات حتى لو الـscheme صح."""
    use_backend(monkeypatch, FakeDpapi("machine-a"))
    original = Project.create.__func__

    def create_with_a_key_file(cls, root, name, **kwargs):  # noqa: ANN001, ANN202
        project = original(cls, root, name, **kwargs)
        keys = Path(root) / "keys"
        keys.mkdir(exist_ok=True)
        (keys / "project.key").write_text("leaked", encoding="utf-8")
        return project

    monkeypatch.setattr(Project, "create", classmethod(create_with_a_key_file))
    assert _script().main() == 3
    caught = capsys.readouterr()
    assert "inside the project folder" in caught.err
    assert "keys/project.key beside the data: True" in caught.out


def test_the_script_is_not_a_silent_pass_on_this_machine() -> None:
    """على مكنة بلا DPAPI (زي لينكس) السكربت بيرفض — مش بيقول «تم» وهو مش عارف."""
    assert keyprotect.SCHEME_PLAIN == "plain-v1"
    if keyprotect.backend() is not None:  # pragma: no cover - ويندوز حقيقي
        pytest.skip("this machine has a real DPAPI backend")
    assert _script().main() == 3
