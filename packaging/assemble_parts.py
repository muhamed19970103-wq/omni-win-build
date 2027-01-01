"""تجميع أجزاء المثبت والتحقق منها قبل التشغيل.

الدرايف بيقبل ملفات لحد ٢٥ ميجا، فالمثبت بينزل أجزاء. الملف ده بيجمعهم ويتأكد
إن كل جزء هو اللي اتبعت بالحرف: الحجم والبصمة، وبعد التجميع حجم الملف النهائي
وبصمته. لو أي حاجة مش مطابقة بيقف ويقول أي جزء بالظبط، مش بيكمّل ويسيب ملفًا
ناقصًا اسمه زي الصح.

الاستخدام (ويندوز أو لينكس، بايثون ٣ بدون أي حزمة زيادة):

    python assemble_parts.py PARTS.json

كود الخروج: 0 تم · 1 جزء ناقص · 2 حجم غلط · 3 بصمة غلط · 4 الملف النهائي مش مطابق.
"""

# ruff: noqa: T201 - الأداة دي بتتكلم مع المستخدم على الشاشة، مفيش كتالوج هنا.
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

CHUNK = 1024 * 1024


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            block = handle.read(CHUNK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _fail(code: int, message: str) -> int:
    print(message, file=sys.stderr)
    return code


def assemble(manifest_path: Path) -> int:
    """اجمع الأجزاء اللي في البيان، وتأكد من كل خطوة قبل اللي بعدها."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    folder = manifest_path.parent
    target = folder / manifest["target"]

    for part in manifest["parts"]:
        path = folder / part["name"]
        if not path.is_file():
            return _fail(1, f"الجزء «{part['name']}» مش موجود في نفس فولدر الملف ده.")
        size = path.stat().st_size
        if size != part["size"]:
            return _fail(
                2,
                f"الجزء «{part['name']}» حجمه {size} بايت، والمفروض {part['size']}. "
                "نزّله تاني.",
            )
        digest = _digest(path)
        if digest != part["sha256"]:
            return _fail(
                3,
                f"الجزء «{part['name']}» محتواه مش هو اللي اتبعت (البصمة مختلفة). "
                "نزّله تاني.",
            )

    with target.open("wb") as out:
        for part in manifest["parts"]:
            with (folder / part["name"]).open("rb") as handle:
                while True:
                    block = handle.read(CHUNK)
                    if not block:
                        break
                    out.write(block)

    size = target.stat().st_size
    if size != manifest["size"]:
        return _fail(
            4,
            f"الملف النهائي «{manifest['target']}» طلع {size} بايت، والمفروض "
            f"{manifest['size']}. امسحه ونزّل الأجزاء تاني.",
        )
    digest = _digest(target)
    if digest != manifest["sha256"]:
        return _fail(
            4,
            f"الملف النهائي «{manifest['target']}» بصمته مش مطابقة. "
            "امسحه ونزّل الأجزاء تاني.",
        )

    print(f"تم: «{manifest['target']}» اتجمّع كامل، الحجم {size} بايت، والبصمة مطابقة.")
    return 0


def main() -> int:
    """نقطة الدخول: بيان واحد على سطر الأوامر، وكود خروج بيفسّر نفسه."""
    usage_arguments = 2  # اسم السكربت + مسار البيان
    if len(sys.argv) != usage_arguments:
        return _fail(1, "الاستخدام: python assemble_parts.py PARTS.json")
    manifest = Path(sys.argv[1]).resolve()
    if not manifest.is_file():
        return _fail(1, f"ملف البيان «{manifest.name}» مش موجود.")
    return assemble(manifest)


if __name__ == "__main__":
    raise SystemExit(main())
