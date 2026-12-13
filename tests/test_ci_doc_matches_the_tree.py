"""`CI.md` بيوصف المستودع ده، والتست بيمنع إنه يوصف مستودع تاني.

الملف كان بيقول «الوركفلو الوحيد windows.yml ومفيش زناد تلقائي» وفيه ٩ ملفات
وركفلو، ٤ منهم بيشتغلوا لوحدهم (DF-178). الجدولين اللي في الملف بيتقارنوا بالـYAML
نفسه، فأي وركفلو جديد أو زناد جديد بيفشل التست لحد ما الوثيقة تتكلم عنه.
"""

from __future__ import annotations

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

REPO = Path(__file__).resolve().parents[1]
DOC = REPO / "CI.md"
WORKFLOWS = REPO / ".github" / "workflows"

#: الزنادات اللي بتشغّل الوركفلو من غير ما حد يطلبه.
AUTOMATIC = {"push", "pull_request", "schedule"}


def _document(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _triggers(path: Path) -> set[str]:
    document = _document(path)
    block = document.get("on", document.get(True))
    if isinstance(block, str):
        return {block}
    if isinstance(block, list):
        return set(block)
    names = set()
    for name, value in (block or {}).items():
        branches = (value or {}).get("branches") if isinstance(value, dict) else None
        names.add(f"{name} ({', '.join(branches)})" if branches else name)
    return names


def _trigger_names(path: Path) -> set[str]:
    """الزنادات بأسمائها من غير شروط، للمقارنة مع قايمة الزنادات التلقائية."""
    document = _document(path)
    block = document.get("on", document.get(True))
    if isinstance(block, str):
        return {block}
    if isinstance(block, list):
        return set(block)
    return set(block or {})


def _table(begin: str, end: str) -> list[list[str]]:
    text = DOC.read_text(encoding="utf-8")
    body = text.split(begin, 1)[1].split(end, 1)[0]
    rows = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        head = cells[0]
        if set(head) <= set("- ") or head.startswith(("الملف", "الزناد")):
            continue
        rows.append(cells)
    return rows


def _workflow_rows() -> dict[str, tuple[set[str], set[str]]]:
    out: dict[str, tuple[set[str], set[str]]] = {}
    for cells in _table("<!-- workflows:begin -->", "<!-- workflows:end -->"):
        name = cells[0]
        triggers = {part.replace("`", "").strip() for part in cells[1].split("·")}
        jobs = {part.replace("`", "").strip() for part in cells[2].split("·")}
        out[name] = (triggers, jobs)
    return out


def test_the_doc_lists_every_workflow_in_the_tree() -> None:
    in_tree = {path.name for path in WORKFLOWS.glob("*.yml")}
    listed = set(_workflow_rows())
    missing = sorted(in_tree - listed)
    extra = sorted(listed - in_tree)
    assert listed == in_tree, f"missing from CI.md: {missing}, not in the tree: {extra}"


def test_every_row_names_the_triggers_the_file_has() -> None:
    for name, (triggers, _jobs) in _workflow_rows().items():
        assert triggers == _triggers(WORKFLOWS / name), f"{name}: CI.md says {triggers}"


def test_every_row_names_the_jobs_the_file_has() -> None:
    for name, (_triggers_in_doc, jobs) in _workflow_rows().items():
        actual = set((_document(WORKFLOWS / name).get("jobs") or {}).keys())
        assert jobs == actual, f"{name}: CI.md says {jobs}, the file has {actual}"


def test_the_doc_names_every_workflow_that_starts_on_its_own() -> None:
    automatic = {path.name for path in WORKFLOWS.glob("*.yml") if _trigger_names(path) & AUTOMATIC}
    listed = {cells[1] for cells in _table("<!-- automatic:begin -->", "<!-- automatic:end -->")}
    assert listed == automatic, (
        f"starts by itself and is not in the doc: {sorted(automatic - listed)}"
    )


def test_the_windows_workflow_is_still_the_one_that_builds_windows() -> None:
    """`windows.yml` هو المسار الوحيد اللي بيطلّع exe، ويدوي دايماً."""
    assert _triggers(WORKFLOWS / "windows.yml") == {"workflow_dispatch"}
    document = _document(WORKFLOWS / "windows.yml")
    windows = [
        name for name, job in document["jobs"].items() if "windows" in str(job.get("runs-on", ""))
    ]
    assert windows == ["build-and-gate"]
