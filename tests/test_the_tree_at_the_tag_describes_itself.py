"""الشجرة عند الـtag لازم توصف نفسها، والجوب التشخيصي ما يسقّطش الرن.

الحالتين دول حصلوا فعلًا:

- **v0.1.13**: الـtag اتحط على كوميت البناء، والسجل (`BUILD-RECORD.md`) اتولّد
  بعده في جوب الريل وطلع **asset** بس. فالشجرة عند الـtag كانت لسه بتوصف 0.1.12.
- **الرن 50227071112**: جوب «Which UI file kills the interpreter» رجّع
  `SUITE EXIT CODE = -1073741819` (access violation في عملية واحدة) مع إن كل ملف
  لوحده عدّى والأرتفاكت سليم — فبقى الرن أحمر.

التستات دي بتقرا الوركفلو نفسه (YAML) وبتتأكد إن الشكل اللي بيمنع التكرار موجود،
وبضابط سالب على الشكل القديم عشان الحارس يبقى مقيس مش مأمول.
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
PUBLIC_BUILD = REPO / ".github/workflows/public-build.yml"
GOLDENS = REPO / ".github/workflows/goldens-windows.yml"


def _steps(path: Path, job: str) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"][job]["steps"]


def _runs(steps: list[dict]) -> str:
    return "\n".join(step.get("run", "") for step in steps)


def record_is_committed_before_the_tag(text: str) -> bool:
    """السجل بيتعمل commit قبل إنشاء الـtag، والـtag بيتحط على كوميت السجل."""
    if "gh release create" not in text:
        return False
    tag_at = text.index("gh release create")
    commit_at = text.find("commit -m")
    push_at = text.find("git push")
    if commit_at < 0 or push_at < 0:
        return False
    if not (commit_at < push_at < tag_at):
        return False
    return "target=$(git rev-parse HEAD)" in text and '--target "$target"' in text


def record_carries_the_measured_lines(text: str) -> bool:
    """السويت ودورة التثبيت بيتكتبوا في السجل من الأرتيفاكت، مش من اليد."""
    return '--suite "$(cat suite-line.txt)"' in text and (
        '--installer-check "$(cat installer-check.txt)"' in text
    )


def one_process_run_never_gates(text: str) -> bool:
    """جوب التشخيص بيسجّل كود الخروج ويخرج 0؛ مش بوابة."""
    if "SUITE EXIT CODE" not in text:
        return False
    tail = text.rstrip().splitlines()[-1].strip()
    return tail == "exit 0"


def per_file_run_is_the_gate(text: str) -> bool:
    """البوابة على ملف-ملف: أي ملف بيرجع غير صفر بيسقّط الجوب."""
    return "ALONE EXITCODE" in text and "$bad" in text and "throw" in text


def test_the_record_is_in_the_tree_before_the_tag() -> None:
    text = _runs(_steps(PUBLIC_BUILD, "release"))
    assert record_is_committed_before_the_tag(text), (
        "جوب الريل لازم يعمل commit للسجل ويدفع قبل gh release create، "
        "والـtag يتحط على كوميت السجل — وإلا الشجرة عند الـtag بتوصف النسخة اللي قبله"
    )


def test_the_record_is_built_from_the_run_artifacts() -> None:
    text = _runs(_steps(PUBLIC_BUILD, "release"))
    assert record_carries_the_measured_lines(text), (
        "السجل لازم ياخد سطر السويت وسطر دورة التثبيت من الأرتيفاكت"
    )


def test_the_suite_job_emits_its_own_summary_line() -> None:
    text = _runs(_steps(PUBLIC_BUILD, "suite"))
    assert "suite-line.txt" in text, "جوب السويت لازم يكتب سطر الملخص في ملف"
    assert "Select-String -Path suite.log" in text, "السطر لازم يتقري من اللوج نفسه"


def test_the_installer_job_emits_its_check_line() -> None:
    text = _runs(_steps(PUBLIC_BUILD, "installer"))
    assert "installer-check.txt" in text, "جوب التثبيت لازم يكتب سطر الدورة في ملف"


def test_the_one_process_crash_does_not_fail_the_goldens_run() -> None:
    steps = _steps(GOLDENS, "crash")
    one_process = [s for s in steps if "one process" in (s.get("name") or "")]
    assert one_process, "خطوة التشغيل في عملية واحدة مش موجودة"
    assert one_process_run_never_gates(one_process[0]["run"])


def test_the_per_file_run_is_the_gate() -> None:
    steps = _steps(GOLDENS, "crash")
    per_file = [s for s in steps if "isolated" in (s.get("name") or "")]
    assert per_file, "خطوة الملفات المنفصلة مش موجودة"
    assert per_file_run_is_the_gate(per_file[0]["run"])


def test_the_old_shape_is_rejected() -> None:
    """الضابط السالب: الشكل اللي كان شغّال قبل الإصلاح لازم يفشل الفحصين."""
    old_release = (
        "python3 scripts/build_record.py --out BUILD-RECORD.md\n"
        'gh release create "v${version}" "$setup" BUILD-RECORD.md'
    )
    assert not record_is_committed_before_the_tag(old_release)
    assert not record_carries_the_measured_lines(old_release)
    old_crash = (
        "python -m pytest -v | Tee-Object -FilePath crash.log\n"
        'Write-Host ("SUITE EXIT CODE = " + $LASTEXITCODE)\n'
        "Get-Content crash.log -Tail 40"
    )
    assert not one_process_run_never_gates(old_crash)


def test_the_golden_round_compares_and_never_regenerates_by_default() -> None:
    """الجولة الافتراضية على ويندوز حارس: بتقارن بس، ومفيش توليد بيمرّ منها.

    قبل كده كان كل تشغيل بيولّد المرجع الأول بـ`OMNI_REGEN_GOLDEN=1` وبعدين
    يقارن في نفس الجولة — يعني الحارس كان بيثبّت اللي يلاقيه وعمره ما هيمسك
    تغيير تصميم. التوليد بقى مدخل `regen` في `workflow_dispatch` وبس.
    """
    steps = _steps(GOLDENS, "goldens")
    regenerating = [step for step in steps if "OMNI_REGEN_GOLDEN" in (step.get("env") or {})]
    assert len(regenerating) == 1, "خطوة التوليد لازم تكون واحدة"
    condition = str(regenerating[0].get("if") or "")
    assert "workflow_dispatch" in condition
    assert "inputs.regen" in condition
    comparing = [step for step in steps if "Compare" in (step.get("name") or "")]
    assert comparing, "خطوة المقارنة مش موجودة"
    for step in comparing:
        assert "OMNI_REGEN_GOLDEN" not in (step.get("env") or {}), "المقارنة ما تولّدش"


def installed_selftest_is_a_gate(steps: list[dict]) -> bool:
    """`--selftest` runs on the installed exe, gates it, and keeps its log."""
    run = _runs(steps)
    invocation = "-FilePath $installed -ArgumentList '--selftest'"
    exit_check = '$selftestCode -ne 0) { throw "the installed exe failed --selftest:'
    artifacts = [
        step
        for step in steps
        if str(step.get("with", {}).get("path", "")) == "installed-selftest.log"
    ]
    ordered = (
        run.find(invocation) < run.find(exit_check) < run.find("Start-Process -FilePath $uninst")
    )
    return (
        invocation in run
        and exit_check in run
        and "the installed exe did not finish --selftest" in run
        and "'^selftest: ok$'" in run
        and run.find("Start-Process -FilePath $uninst") >= 0
        and ordered
        and bool(artifacts)
        and artifacts[0].get("if") == "always()"
    )


def test_the_installed_executable_must_pass_its_selftest_before_release() -> None:
    """Booting is not enough: the installed exe must pass its own self-test."""
    jobs = yaml.safe_load(PUBLIC_BUILD.read_text(encoding="utf-8"))["jobs"]
    assert installed_selftest_is_a_gate(jobs["installer"]["steps"])
    assert "installer" in jobs["release"]["needs"], "the release must need the installer job"


def test_removing_the_installed_selftest_step_is_refused() -> None:
    """الضابط السالب: الشكل اللي كان قبل البند لازم يفشل الحارس."""
    jobs = yaml.safe_load(PUBLIC_BUILD.read_text(encoding="utf-8"))["jobs"]
    old_steps = [
        step
        for step in jobs["installer"]["steps"]
        if "'--selftest'" not in step.get("run", "")
        and step.get("with", {}).get("path") != "installed-selftest.log"
    ]
    assert not installed_selftest_is_a_gate(old_steps)


def installer_runs_alongside_the_suite(jobs: dict) -> bool:
    """المثبّت مايستناش السويت، والـrelease بيستنى الاتنين."""
    needs = jobs["installer"].get("needs") or []
    release_needs = jobs["release"].get("needs") or []
    if isinstance(needs, str):
        needs = [needs]
    if isinstance(release_needs, str):
        release_needs = [release_needs]
    return (
        "suite" not in needs
        and "suite" in release_needs
        and "installer" in release_needs
    )


def test_the_installer_job_does_not_wait_for_the_suite() -> None:
    """السويت ~١٠٠ دقيقة، وخطوة فحص في المثبّت كانت بتاكلها كلها قبل ما توصل.

    تلات رنات (52312471978 · 52334415844 · 52357485091) خلّصوا السويت أخضر
    وبعدها وقعوا في المثبّت. المثبّت بقى بالتوازي، والـrelease هو البوابة.
    """
    jobs = yaml.safe_load(PUBLIC_BUILD.read_text(encoding="utf-8"))["jobs"]
    assert installer_runs_alongside_the_suite(jobs)


def test_putting_the_suite_back_in_front_of_the_installer_is_refused() -> None:
    """الضابط السالب: الشكل القديم (installer needs suite) لازم يفشل الحارس."""
    jobs = yaml.safe_load(PUBLIC_BUILD.read_text(encoding="utf-8"))["jobs"]
    old = {name: dict(spec) for name, spec in jobs.items()}
    old["installer"]["needs"] = ["suite", "button-sweep"]
    assert not installer_runs_alongside_the_suite(old)


def test_the_setup_exe_is_kept_even_when_a_check_fails() -> None:
    """الـexe بيتبني قبل خطوات الفحص؛ لو الرفع `if: success()` الفحص البايظ يحرقه."""
    jobs = yaml.safe_load(PUBLIC_BUILD.read_text(encoding="utf-8"))["jobs"]
    uploads = [
        step
        for step in jobs["installer"]["steps"]
        if step.get("with", {}).get("name") == "omnianalyzer-windows-setup"
    ]
    assert len(uploads) == 1, uploads
    assert uploads[0].get("if") == "always()", uploads[0].get("if")
