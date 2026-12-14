"""Baseline checks distinguish missing evidence from a passing run."""

from pathlib import Path
from runpy import run_path

CHECKER = run_path(str(Path(__file__).resolve().parents[1] / "scripts/check_baseline.py"))


def test_a_new_test_does_not_replace_a_missing_test() -> None:
    """A renamed test is a missing test AND a new one: both are said."""
    assert CHECKER["test_errors"]({"old": "PASSED"}, {"new": "PASSED"}) == [
        "Missing test: old",
        "New test not in the baseline: new",
    ]


def test_a_test_the_baseline_never_learned_about_is_refused() -> None:
    """The other direction: a test that runs and passes is invisible otherwise.

    The gate used to check only that every baseline test still runs, so a test
    added without its baseline line ran green for ever and the baseline quietly
    stopped describing the suite.
    """
    assert CHECKER["test_errors"]({"kept": "PASSED"}, {"kept": "PASSED", "extra": "PASSED"}) == [
        "New test not in the baseline: extra"
    ]


def test_a_recording_run_refuses_only_a_real_failure() -> None:
    """الرن اللي بيسجّل ما بيمنعش، بس ما بيسجّلش أحمر على إنه أخضر.

    البيزلاين ما ينفعش يتكتب بـ`PASSED` على اسم حد ما شغّلهوش، فالأول بيتسجّل
    زي ما طلع (SKIPPED وXFAIL كمان)، والمنع يرجع في الرن اللي بعده.
    """
    assert CHECKER["recording_errors"]({"a": "PASSED", "b": "SKIPPED", "c": "XFAIL"}) == []
    assert CHECKER["recording_errors"]({"a": "FAILED", "b": "XPASS"}) == ["FAILED: a", "XPASS: b"]


def test_a_passing_test_may_not_become_a_skip() -> None:
    assert CHECKER["test_errors"]({"test": "PASSED"}, {"test": "SKIPPED"})
    assert not CHECKER["test_errors"]({"test": "XFAIL"}, {"test": "PASSED"})


def test_only_the_file_part_of_a_node_is_normalized() -> None:
    assert CHECKER["nodes"](r"tests\test_one.py::test_value[a\b] PASSED [ 10%]") == {
        r"tests/test_one.py::test_value[a\b]": "PASSED"
    }


def test_benchmarks_need_comparable_evidence() -> None:
    gate = {"machine_id": "ref", "data_id": "10M", "metric": "seconds", "maximum": 3}
    assert CHECKER["benchmark_errors"]([gate], {})
    result = {"machine_id": "ref", "data_id": "10M", "metrics": {"seconds": 4}}
    assert CHECKER["benchmark_errors"]([gate], result)
    result["metrics"]["seconds"] = 2
    assert not CHECKER["benchmark_errors"]([gate], result)


def _fake_git(monkeypatch, *, commits: dict[str, bool], head: str, paths: int = 0) -> None:
    """A full clone without asking the real one: CI checks out one commit only."""

    def git(*arguments: str) -> str:
        if arguments[:1] == ("rev-parse",):
            return head
        if arguments[:1] == ("rev-list",):
            return "\n".join(commits)
        if arguments[:1] == ("ls-tree",):
            return "\n".join(f"file{number}.py" for number in range(paths))
        return ""

    def git_ok(*arguments: str) -> bool:
        return commits.get(arguments[-1].split("^")[0], False)

    # run_path gives back a copy of the globals, so patching CHECKER itself
    # leaves the function reading the originals. Patch where it really looks.
    scope = CHECKER["provenance_errors"].__globals__
    monkeypatch.setitem(scope, "_is_shallow", lambda: False)
    monkeypatch.setitem(scope, "_git", git)
    monkeypatch.setitem(scope, "_git_ok", git_ok)


def test_the_baseline_names_the_run_that_measured_it(monkeypatch) -> None:
    """البيزلاين بيسمّي الرن اللي قاس، والرأس، والرن اللي القائمة اتقرت منه."""
    _fake_git(monkeypatch, commits={"c6620d3": True, "5f3e06f": True}, head="5f3e06f")
    base = {
        "source_commit": "c6620d3",
        "head_commit": "5f3e06f",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "https://example.invalid/runs/2",
        "tracked_paths": 0,
    }
    assert CHECKER["provenance_errors"](base) == []


def test_a_baseline_without_its_head_run_is_refused() -> None:
    """رقم معلّق في الهوا مرفوض: كل حقل لازم يكون موجود."""
    base = {
        "source_commit": "c6620d3",
        "head_commit": "5f3e06f",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "",
    }
    assert CHECKER["provenance_errors"](base) == ["BASELINE.json carries no head_run"]


def test_a_head_commit_that_is_not_in_the_tree_is_refused(monkeypatch) -> None:
    """كوميت مش موجود في الريبو (ولا في طريق الـHEAD) بيتقال بالاسم."""
    _fake_git(monkeypatch, commits={"c6620d3": True, "5f3e06f": True}, head="5f3e06f")
    base = {
        "source_commit": "c6620d3",
        "head_commit": "0000000",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "https://example.invalid/runs/2",
    }
    errors = CHECKER["provenance_errors"](base)
    assert any("0000000" in line for line in errors), errors


def test_a_shallow_clone_does_not_fail_the_provenance_check() -> None:
    """CI بيجيب كوميت واحد بس: «مش موجود في الكلون» مش «رقم وهمي».

    قبل الإصلاح ده، جوب UI على 3193af4 وقع بتلات سطور
    «BASELINE.json ... is not a commit in this repository» لأن الـcheckout عمقه ١.
    """
    base = {
        "source_commit": "c6620d3",
        "head_commit": "5f3e06f",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "https://example.invalid/runs/2",
    }
    assert CHECKER["provenance_errors"](base, shallow=True) == []


def test_a_file_count_nobody_recomputes_is_refused(monkeypatch) -> None:
    """P21-12: the count in the baseline is checked against the tree it names."""
    _fake_git(monkeypatch, commits={"c6620d3": True, "5f3e06f": True}, head="5f3e06f", paths=7)
    base = {
        "source_commit": "c6620d3",
        "head_commit": "5f3e06f",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "https://example.invalid/runs/2",
        "tracked_paths": 7,
    }

    assert CHECKER["provenance_errors"](base) == []


def test_a_wrong_file_count_is_named_with_both_numbers(monkeypatch) -> None:
    """Negative control: a count that does not match the tree is refused, not tolerated."""
    _fake_git(monkeypatch, commits={"c6620d3": True, "5f3e06f": True}, head="5f3e06f", paths=7)
    base = {
        "source_commit": "c6620d3",
        "head_commit": "5f3e06f",
        "nodes_from_run": "https://example.invalid/runs/1",
        "head_run": "https://example.invalid/runs/2",
        "tracked_paths": 9,
    }

    errors = CHECKER["provenance_errors"](base)

    assert errors == ["BASELINE.json tracked_paths says 9, but c6620d3 tracks 7"]
