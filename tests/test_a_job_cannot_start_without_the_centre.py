"""Every long job opens the job centre; a job that starts silently is invisible.

`JobCenter.track` alone records the job in a dock that ships hidden, so a job
started that way runs with nothing on screen. DF-280 found the two real job
sites (sort, find errors) calling it directly while `track_job` — the wrapper
that opens the dock — had no caller at all.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = (ROOT / "src" / "omni" / "ui" / "shell" / "controller.py").read_text(encoding="utf-8")


def test_no_job_starts_behind_a_hidden_dock() -> None:
    """The only JobCenter.track call left is the wrapper that opens the dock."""
    occurrences = CONTROLLER.count("self.jobs.track(")
    assert occurrences == 1, (
        f"{occurrences} calls reach JobCenter.track directly: the dock ships hidden, so a job "
        "started that way runs with nothing on screen. Route it through self.track_job."
    )
    wrapper = CONTROLLER.split("def track_job(", 1)[1]
    assert "self.jobs.track(" in wrapper.split("def ", 1)[0], (
        "the single JobCenter.track call is no longer inside track_job"
    )


def test_the_job_sites_go_through_the_wrapper_that_opens_the_dock() -> None:
    assert CONTROLLER.count("self.track_job(") >= 5, (
        "the known job sites (sort, find, group, find errors, load) no longer route through track_job"
    )
    body = CONTROLLER.split("def track_job(", 1)[1].split("def ", 1)[0]
    assert "setVisible(True)" in body, "track_job must open the dock, not only record the job"
