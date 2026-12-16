"""يبني fixture مشروع `.omni` بالنسخة الحالية، ويتحفظ كمرجع للشكل القديم.

السبب: أي تغيير في شكل المشروع على القرص لازم يفضل بيفتح المشاريع اللي محمد
عنده بالفعل. والمرجع لازم يكون ملف اتعمل **قبل** التغيير، مش بيتولّد تاني بعده —
عشان كده الأمر ده بيرفض يكتب فوق fixture موجود: لو محتاج واحد جديد، غيّر الاسم
وسجّل السبب.

الاستخدام: `python scripts/make_project_fixture.py tests/fixtures/project-v1-plainkey`
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="يبني fixture مشروع بالنسخة الحالية")
    parser.add_argument("target", type=Path, help="مجلد الـfixture (لازم ما يكونش موجود)")
    parser.add_argument(
        "--after-move",
        action="store_true",
        help="افتح المشروع مرة قبل التجميد، عشان المفتاح يتنقل للبروفايل (شكل ما بعد DF-07 أ)",
    )
    args = parser.parse_args(argv)
    target = args.target if args.target.is_absolute() else (Path.cwd() / args.target)
    if target.exists():
        print(f"{target} exists: a fixture is frozen, not regenerated", file=sys.stderr)
        return 1
    sys.path.insert(0, str(ROOT / "src"))
    from omni.storage import project

    target.parent.mkdir(parents=True, exist_ok=True)
    created = project.Project.create(target, "مشروع مرجعي — شكل 1", encrypt=True)
    created.close()
    if args.after_move:
        # فتح واحد بينقل المفتاح لبروفايل المستخدم ويمسحه من المجلد — الشكل اللي
        # المشاريع بقت عليه بعد DF-07 (أ). البروفايل هنا مؤقت، والـfixture بيتجمّد
        # من غير مفتاح: ده اللي بيتست حقاً (مجلد لوحده مش بيفتح).
        import os
        import tempfile

        with tempfile.TemporaryDirectory(prefix="omni-fixture-profile-") as scratch:
            os.environ["OMNI_PROFILE_DIR"] = scratch
            project.Project.open(target).close()
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    print(
        f"wrote {target}: format_version={manifest['format_version']} "
        f"key_protection={manifest['encryption']['key_protection']} "
        f"recovery={manifest['encryption']['recovery']}"
    )
    for path in sorted(target.rglob("*")):
        if path.is_file():
            print(f"  {path.relative_to(target)} {path.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
