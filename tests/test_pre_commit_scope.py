"""The scope hook: nothing from the accountant's analyser reaches a commit.

The two projects are separate, and a rule that lives in a conversation is a rule
that is forgotten. These tests hold the check itself: a path that names the
other project stops a commit, a file whose text names it stops one too, and this
project's own files never do.
"""

from __future__ import annotations

from scripts.pre_commit_scope import ALLOWED_PATHS, content_hits, foreign_hits, refusals


def test_a_path_that_names_the_other_project_is_refused() -> None:
    problems = refusals(["src/omni/mohasib-analyzer/fixtures.json"])
    assert problems
    assert "belongs to the other project" in problems[0]


def test_its_drive_folder_is_refused_by_identifier() -> None:
    problems = refusals(["docs/1sZeV1VmqwHrlr8cMkIQ4w3GSXhCPRScn/notes.md"])
    assert problems


def test_this_projects_own_paths_are_not_refused() -> None:
    assert (
        refusals(["src/omni/fiscal/taxcase.py", "docs/OPEN-DEFECTS.md", "tests/test_tax_layer.py"])
        == []
    )


def test_the_checker_itself_may_name_what_it_refuses() -> None:
    """The checker and its test are the two files allowed to spell the name."""
    assert refusals(list(ALLOWED_PATHS)) == []
    assert foreign_hits("scripts/pre_commit_scope.py") == []
    assert content_hits("scripts/pre_commit_scope.py")
    assert content_hits("scripts/pre_commit_scope.py")


def test_a_staged_file_whose_text_names_it_is_refused(tmp_path, monkeypatch) -> None:
    module = __import__("scripts.pre_commit_scope", fromlist=["ROOT"])
    monkeypatch.setattr(module, "ROOT", tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "shared.py").write_text("# moved from mohasib-analyzer\n", encoding="utf-8")
    assert content_hits("src/shared.py")
