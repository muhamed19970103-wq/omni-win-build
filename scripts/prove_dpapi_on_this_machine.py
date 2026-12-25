"""Prove on this machine that the project key is wrapped by the OS account.

The tests pin a fake key-wrapping backend, so they prove the shape and the
guards, not that `CryptProtectData` is actually called on a real Windows
account. This script closes that gap where it matters: it creates an encrypted
project on the machine it runs on, reads back the scheme the key was wrapped
with, and fails unless the scheme is DPAPI and no key file is left beside the
data.

    python scripts/prove_dpapi_on_this_machine.py

Exit 0 only when the profile entry says `dpapi` and `<project>/keys/project.key`
does not exist. Exit 3 with the measured scheme otherwise, so a job log says
what happened instead of "the proof failed".
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path


def main() -> int:
    """Create an encrypted project here and report how its key is wrapped."""
    workdir = Path(tempfile.mkdtemp(prefix="omni-dpapi-"))
    os.environ["OMNI_PROFILE_DIR"] = str(workdir / "profile")

    from omni.storage.keyprotect import SCHEME_DPAPI  # noqa: PLC0415
    from omni.storage.project import Project, profile_entry_path  # noqa: PLC0415

    root = workdir / "project"
    project = Project.create(root, "dpapi proof", encrypt=True)
    project.close()
    entry = profile_entry_path(str(project.manifest["project_id"]))
    payload = json.loads(entry.read_text(encoding="utf-8"))
    scheme = str(payload.get("scheme", ""))
    beside = (root / "keys" / "project.key").exists()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    location = str(manifest.get("encryption", {}).get("key_location", ""))

    print(f"profile entry: {entry}")
    print(f"scheme: {scheme}")
    print(f"key_location in the manifest: {location}")
    print(f"keys/project.key beside the data: {beside}")

    if beside:
        print("FAILED: the key is still inside the project folder", file=sys.stderr)
        return 3
    if location != "profile":
        print(f"FAILED: the manifest does not point at the profile ({location!r})", file=sys.stderr)
        return 3
    if scheme != SCHEME_DPAPI:
        print(
            f"FAILED: the key is not wrapped by this account (scheme {scheme!r})",
            file=sys.stderr,
        )
        return 3
    print("the key is wrapped by this Windows account, and it is not beside the data")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
