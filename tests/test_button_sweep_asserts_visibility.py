"""The button sweep must prove a result reached the screen, not just the status bar.

DF-21 shipped green because the sweep only noticed that *something* changed: the
summary line updates on every rules check, so a closed results panel still passed.
These checks keep the sweep's declared result containers wired to real widgets.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SWEEP = (ROOT / "scripts" / "button_sweep.py").read_text(encoding="utf-8")


def _declared() -> dict[str, str]:
    block = re.search(r"_RESULT_CONTAINERS[^=]*=\s*\{(.*?)\}", SWEEP, re.S)
    assert block, "scripts/button_sweep.py has no _RESULT_CONTAINERS table"
    return dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', block.group(1)))


def _object_names_used_in_app() -> set[str]:
    names: set[str] = set()
    for path in (ROOT / "src" / "omni").rglob("*.py"):
        names.update(re.findall(r'setObjectName\(\s*"([^"]+)"', path.read_text(encoding="utf-8")))
    return names


def test_the_sweep_checks_a_container_after_the_click() -> None:
    assert "_assert_result_container(page, button, errors)" in SWEEP, (
        "the sweep no longer asserts a result container after each click"
    )
    assert "isVisibleTo" in SWEEP and "height()" in SWEEP, (
        "the assertion must ask for visibility and height, not just a changed snapshot"
    )


def test_declared_containers_and_controls_exist_in_the_application() -> None:
    """Every declared pair must name a real control and a real container."""
    names = _object_names_used_in_app()
    for control, container in _declared().items():
        assert control in names, f"{control} is not an objectName in src/omni: the click never fires"
        assert container in names, f"{container} is not an objectName in src/omni: nothing to check"


def test_the_dead_rules_panel_is_not_mounted_in_the_screen() -> None:
    """DF-21: the panel had no caller and nothing to feed it, so 0.1.38 unmounted it.

    If it comes back without a declared container here, it can go dead again with the
    sweep still green — the exact way it shipped in 0.1.37.
    """
    screen = (ROOT / "src" / "omni" / "ui" / "shell" / "assurance_screen.py").read_text(
        encoding="utf-8"
    )
    assert "RulesPanel(" not in screen, (
        "the rules panel is mounted again; declare its container in _RESULT_CONTAINERS "
        "so the sweep fails when it stays closed"
    )
    assert '"RulesCheckRun"' in screen, "the rules check button is gone: the user lost the check"
