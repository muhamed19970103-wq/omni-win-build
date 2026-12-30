"""The exe carries the product's own icon and the version it was built from (DF-115).

Without both, a built application shows PyInstaller's default mark in the taskbar and an
empty Properties tab, and the binary tells SmartScreen nothing about itself.

The guard reads the spec, not just the disk: a file sitting in `packaging/` that the spec
passes as `icon=None` ships nothing. So it asks the spec three questions — is `icon` a
path rather than None, is `version` given, and does the version the spec computes equal
`omni.__version__` — and it runs the spec's own two helpers rather than a copy of them.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import omni
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "packaging" / "omnianalyzer.spec"
ICON = ROOT / "packaging" / "omnianalyzer.ico"

START = "_ICON = Path(SPECPATH)"
END = "_VERSION_FILE = _version_file(_VERSION)"


def _spec_helpers() -> dict[str, object]:
    """Run the spec's icon/version block the way the build does, without PyInstaller."""
    text = SPEC.read_text(encoding="utf-8")
    start = text.index(START)
    end = text.index(END) + len(END)
    namespace: dict[str, object] = {
        "PKG": ROOT / "src" / "omni",
        "SPECPATH": str(ROOT / "packaging"),
        "Path": Path,
        "re": re,
        "tempfile": tempfile,
    }
    exec(compile(text[start:end], str(SPEC), "exec"), namespace)  # noqa: S102 - the spec's own code
    return namespace


def test_the_spec_passes_an_icon_that_exists() -> None:
    """`icon=None` was the defect: the file has to be named by the spec, not just present."""
    text = SPEC.read_text(encoding="utf-8")
    assert re.search(r"^\s+icon=None,\s*$", text, re.MULTILINE) is None, "the spec still says icon=None"
    assert re.search(r"^\s+icon=str\(_ICON\),\s*$", text, re.MULTILINE), "the spec does not pass _ICON"
    assert ICON.is_file(), "packaging/omnianalyzer.ico is missing"
    with Image.open(ICON) as image:
        assert image.format == "ICO"
        sizes = {size[0] for size in image.info.get("sizes", set())}
    assert {16, 32, 256} <= sizes, f"the icon is missing a size a taskbar uses: {sorted(sizes)}"


def test_the_spec_passes_a_version_resource() -> None:
    """An empty Properties tab is the symptom; a named file is the fix."""
    text = SPEC.read_text(encoding="utf-8")
    assert re.search(r"^\s+version=str\(_VERSION_FILE\),\s*$", text, re.MULTILINE), (
        "the spec does not pass a version resource"
    )


def test_the_version_resource_is_the_package_version() -> None:
    """Read from `src/omni/__init__.py`, so a version bump moves the exe with it."""
    namespace = _spec_helpers()
    assert namespace["_VERSION"] == omni.__version__
    written = Path(str(namespace["_VERSION_FILE"])).read_text(encoding="utf-8")
    assert f"StringStruct('ProductVersion', '{omni.__version__}')" in written
    assert f"StringStruct('FileVersion', '{omni.__version__}')" in written
