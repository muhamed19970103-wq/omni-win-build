r"""تشخيص نص الـPDF الخام: الحروف، الخطوط، وهل فيه `ToUnicode`.

بيطبع لكل صفحة: عدد الحروف الخام، أول ٢٠٠ حرف قبل أي معالجة، الخطوط المستعملة،
وهل الخط المضمّن عنده خريطة `ToUnicode` (اللي من غيرها بيطلع `\\x00` بدل العربي).
بيشتغل على أي نظام — على ويندوز بينادي من جوب `diagnose-windows`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from omni.pdf.document import PdfDocument  # noqa: E402


def _fonts(path: Path) -> list[dict[str, object]]:
    """كل خط في الملف: اسمه، ونوعه، وهل عنده ToUnicode."""
    from pypdf import PdfReader

    found: list[dict[str, object]] = []
    reader = PdfReader(str(path))
    for number, page in enumerate(reader.pages):
        resources = page.get("/Resources")
        if resources is None:
            continue
        fonts = resources.get("/Font")
        if fonts is None:
            continue
        for name, reference in fonts.items():
            font = reference.get_object()
            descriptor = font.get("/FontDescriptor")
            embedded = []
            if descriptor is not None:
                for key in ("/FontFile", "/FontFile2", "/FontFile3"):
                    if descriptor.get(key) is not None:
                        embedded.append(key.lstrip("/"))
            found.append(
                {
                    "page": number,
                    "name": str(name),
                    "subtype": str(font.get("/Subtype")),
                    "base": str(font.get("/BaseFont")),
                    "tounicode": font.get("/ToUnicode") is not None,
                    "embedded": embedded,
                }
            )
    return found


def main(argv: list[str] | None = None) -> int:
    """اطبع التشخيص، وارجع 0 دايمًا (تقرير مش حارس)."""
    parser = argparse.ArgumentParser(description="diagnose raw PDF text and fonts")
    parser.add_argument("--pdf", required=True)
    args = parser.parse_args(argv)
    path = Path(args.pdf)
    print(f"file: {path.name} · bytes {path.stat().st_size}")
    document = PdfDocument(path)
    print(f"pages: {document.page_count}")
    for index in range(min(document.page_count, 3)):
        page = document[index]
        words = page.get_text("words")
        raw = page.get_text() if hasattr(page, "get_text") else ""
        text = str(raw) if raw else " ".join(str(word[4]) for word in words)
        nulls = text.count("\x00")
        print(f"page {index + 1}: chars {len(text)} · nulls {nulls} · words {len(words)}")
        print(f"  raw[0:200]: {text[:200]!r}")
    for font in _fonts(path):
        print(
            f"font p{font['page'] + 1} {font['name']} {font['base']} "
            f"subtype={font['subtype']} embedded={font['embedded']} "
            f"tounicode={font['tounicode']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
