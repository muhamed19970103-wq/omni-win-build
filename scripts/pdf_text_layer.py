"""طبقة النص العربي في الـPDF المصدَّر: قياس، مش تخمين.

الفشل اللي الملف ده بيقيسه (رن `50010839419`، جوب `reporting-libreoffice`): على
ويندوز، خمس تستات بتصدّر تقرير عربي وتقراه رجوع، والنص اللي بيرجع حروف مفصولة
ومبعثرة (`'م ل ا ة ي ق'` بدل `'الجالون'`). على لينكس نفس التستات بتعدّي.

السؤال: العيب في الخط اللي متضمّن في الـPDF (مفيش `ToUnicode`)، ولا الـdocx
نفسه، ولا التحويل؟ الملف ده بيطبع الأربع حقائق اللي بتفرّق:

1. البرنامج اللي بيحوّل، ومساره بالحرف.
2. خطوط الـPDF المتضمّنة: `BaseFont` و`FontFile` و`ToUnicode` لكل خط.
3. نص الـdocx لنفس الخلية (لو ده مكسور، المشكلة قبل التحويل).
4. نص الـPDF لنفس الخلية، وهل فيه عربي أصلًا.

التشغيل::

    python scripts/pdf_text_layer.py --json-out text-layer.json
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "sources" / "nist-sp811-2008.pdf"
#: الكلمة اللي بنقيس عليها: من التقرير اللي التستات بتستعمله.
WORD = "الجالون"
REVERSED = WORD[::-1]


def _report() -> object:
    from omni.reporting import engine
    from omni.reporting.provenance import ProvenanceRef, file_sha256

    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(SOURCE),
        sha256=file_sha256(SOURCE),
        page=62,
        quote="1 gallon (US liquid) = 3.785 412 E-03 m3",
    )
    first = engine.number(
        "الجالون الأمريكي", "US gallon", lambda: Decimal("0.003785412"), unit="m3", ref=ref
    )
    table = engine.table(
        "تحويلات",
        "conversions",
        ["البند", "القيمة"],
        ["Item", "Value"],
        [["الجالون الأمريكي", first]],
    )
    return engine.build(
        "تقرير المليون",
        "million report",
        profession="accountant",
        sections=[engine.section("قسم", "section", [table])],
        sources={"nist-sp811": {"path": str(SOURCE), "sha256": ref.sha256, "page": 62}},
        root=str(ROOT),
    )


def converter_facts() -> dict[str, object]:
    """كل اسم بيدوّر بيه المنتج، ومسار كل واحد منهم على المكنة دي."""
    from omni.reporting.pdf import find_converter

    names = ["soffice", "soffice.exe", "soffice.COM", "libreoffice", "libreoffice.exe"]
    return {
        "platform": sys.platform,
        "chosen": find_converter(),
        "which": {name: shutil.which(name) for name in names},
    }


def font_inventory(pdf_path: Path) -> list[dict[str, object]]:
    """الخطوط المتضمّنة في الـPDF: الاسم، ونوع الملف، وهل فيه `ToUnicode`."""
    import pymupdf

    document = pymupdf.open(pdf_path)
    seen: dict[int, dict[str, object]] = {}
    for page in document:
        for entry in page.get_fonts(full=True):
            xref = entry[0]
            if xref in seen:
                continue
            to_unicode = document.xref_get_key(xref, "ToUnicode")
            # ملف الخط بيتسجّل في `FontDescriptor`، مش على كائن الخط نفسه.
            descriptor = document.xref_get_key(xref, "FontDescriptor")
            descriptor_xref = 0
            if descriptor[0] == "xref":
                descriptor_xref = int(descriptor[1].split()[0])
            embedded = [
                key
                for key in ("FontFile", "FontFile2", "FontFile3")
                if descriptor_xref and document.xref_get_key(descriptor_xref, key)[0] != "null"
            ]
            seen[xref] = {
                "xref": xref,
                "basefont": entry[3],
                "type": entry[2],
                "encoding": entry[5],
                "embedded": embedded,
                "to_unicode": to_unicode[1] if to_unicode[0] != "null" else "",
            }
    document.close()
    return list(seen.values())


def docx_cell_text(docx_path: Path) -> str:
    """نص أول جدول في الـdocx — لو ده مكسور، العيب قبل التحويل."""
    from docx import Document

    document = Document(str(docx_path))
    rows = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return " | ".join(rows)[:600]


def measure(
    keep_in: Path | None = None, out: Path | None = None, filter_spec: str | None = None
) -> dict[str, object]:
    """يصدّر تقرير عربي ويقيس طبقة نصه، ويرجّع القياس كـdict."""
    from omni.reporting import pdf as pdf_module
    from omni.reporting import word as word_module

    workdir = Path(tempfile.mkdtemp(prefix="omni-text-layer-"))
    if keep_in is not None:
        keep_in.mkdir(parents=True, exist_ok=True)
        workdir = keep_in
    docx_path = workdir / "report.docx"
    pdf_path = out or workdir / "report.pdf"
    word_module.to_docx(_report(), docx_path)  # type: ignore[arg-type]
    facts: dict[str, object] = {"converter": converter_facts(), "docx": str(docx_path)}
    facts["docx_text"] = docx_cell_text(docx_path)
    try:
        pdf_module.to_pdf(_report(), pdf_path, filter_spec=filter_spec)  # type: ignore[arg-type]
    except Exception as error:  # the failure itself is the measurement
        facts["pdf_error"] = f"{type(error).__name__}: {error}"
        return facts
    facts["pdf"] = str(pdf_path)
    facts["pdf_bytes"] = pdf_path.stat().st_size
    facts["fonts"] = font_inventory(pdf_path)
    texts = pdf_text_by_extractor(pdf_path)
    facts["extractors"] = sorted(texts)
    primary = "poppler" if "poppler" in texts else "pymupdf"
    facts["extractor"] = primary
    text = texts[primary]
    plain = _plain(text)
    facts["pdf_text"] = text[:800]
    wanted_words = [
        token for token in _arabic_words(str(facts.get("docx_text", ""))) if len(token) >= 3
    ]
    for name, raw in texts.items():
        normalized = _plain(raw)
        facts[f"texts_match_{name}"] = all(_plain(word) in normalized for word in wanted_words)
        facts[f"words_missing_{name}"] = [
            word for word in wanted_words if _plain(word) not in normalized
        ]
    facts["word_present"] = WORD in plain
    facts["word_reversed_present"] = REVERSED in plain
    facts["arabic_present"] = any("\u0600" <= character <= "\u06ff" for character in plain)
    # شرط القبول: كل كلمة عربية في الـdocx لازم تتلاقى في الـPDF بنفس حروفها،
    # **بأداة الاستخراج المرجعية** (poppler لو موجودة).
    missing = facts.get(f"words_missing_{primary}") or []
    facts["words_checked"] = len(wanted_words)
    facts["words_missing"] = missing
    facts["texts_match"] = facts.get(f"texts_match_{primary}")
    facts["spans"] = sum(1 for _ in _spans(pdf_path))
    return facts


def _plain(text: str) -> str:
    """تطبيع للمقارنة: NFKC، وبعدين شيل المسافات ومحارف التوجيه.

    الأدوات المختلفة بتحط مسافات بين الحروف أو تحط محارف اتجاه (`\u2066`)،
    والمقارنة الحرفية بتفشل بسببها من غير ما يكون فيه عيب في الملف.
    """
    text = unicodedata.normalize("NFKC", text)
    for mark in ("\u200f", "\u200e", "\u2066", "\u2069", "\u202a", "\u202b", "\u202c", "\u00a0"):
        text = text.replace(mark, "")
    return "".join(text.split())


def pdf_text_by_extractor(pdf_path: Path) -> dict[str, str]:
    """نص الـPDF من كل أداة استخراج متاحة.

    **poppler (`pdftotext`) هو المرجع**: pymupdf و`mutool` بيطلعوا الحروف
    مكرّرة على نفس الملف اللي poppler بيقراه صح (١٧ ديسمبر، أرتيفاكت ويندوز:
    `ةصففح` في pymupdf مقابل `صفحة` في poppler). القياس على أداة واحدة كان
    بيبلّغ عن عيب في المنتج مكانه في الأداة.
    """
    import pymupdf

    texts: dict[str, str] = {}
    document = pymupdf.open(pdf_path)
    texts["pymupdf"] = "".join(page.get_text() for page in document)
    document.close()
    poppler = shutil.which("pdftotext")
    if poppler:
        done = subprocess.run(
            [poppler, str(pdf_path), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
        if done.returncode == 0:
            texts["poppler"] = done.stdout
    return texts


def _arabic_words(text: str) -> list[str]:
    """الكلمات العربية في نص، بلا علامات ولا مسافات زيادة."""
    cleaned = unicodedata.normalize("NFKC", text)
    words: list[str] = []
    current = ""
    for character in cleaned:
        if "\u0600" <= character <= "\u06ff":
            # التشكيل جزء من الكلمة، مش فاصل بين كلمتين.
            if not unicodedata.combining(character):
                current += character
        elif current:
            words.append(current)
            current = ""
    if current:
        words.append(current)
    return words


def _spans(pdf_path: Path) -> list[str]:
    """كل span نصي في الـPDF — العدد نفسه بيقول لو النص اتقسّم أكتر من اللازم."""
    import pymupdf

    document = pymupdf.open(pdf_path)
    texts = [
        span["text"]
        for page in document
        for block in page.get_text("dict")["blocks"]
        for line in block.get("lines", [])
        for span in line.get("spans", [])
    ]
    document.close()
    return texts


#: فلاتر تصدير LibreOffice اللي بنجرّبها لعلاج طبقة النص العربي (DF-269).
#: الاسم بيظهر في السطر، والقيمة هي اللي بتتمرّر لـ`--convert-to`.
FILTERS: tuple[tuple[str, str | None], ...] = (
    ("baseline", None),
    (
        "tagged",
        'pdf:writer_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"}}',
    ),
    (
        "pdfa2",
        'pdf:writer_pdf_Export:{"SelectPdfVersion":{"type":"long","value":"2"}}',
    ),
    (
        "tagged_pdfa2",
        'pdf:writer_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"},'
        '"SelectPdfVersion":{"type":"long","value":"2"}}',
    ),
    (
        "no_embed_standard",
        'pdf:writer_pdf_Export:{"EmbedStandardFonts":{"type":"boolean","value":"false"}}',
    ),
)


def _measure_odt_route() -> dict[str, object]:
    """Docx → odt → pdf: مسار تحويل تاني، ساعات بيصلّح الـCMap (DF-269)."""
    import pymupdf

    from omni.reporting import word as word_module

    workdir = Path(tempfile.mkdtemp(prefix="omni-odt-route-"))
    docx_path = workdir / "report.docx"
    word_module.to_docx(_report(), docx_path)  # type: ignore[arg-type]
    facts: dict[str, object] = {"docx_text": docx_cell_text(docx_path)}
    from omni.reporting.pdf import find_converter

    converter = find_converter()
    if converter is None:
        facts["pdf_error"] = "no converter"
        return facts
    odt = workdir / "report.odt"
    steps = (
        ["--convert-to", "odt", "--outdir", str(workdir), str(docx_path)],
        ["--convert-to", "pdf", "--outdir", str(workdir), str(odt)],
    )
    for arguments in steps:
        done = subprocess.run(
            [converter, "--headless", "--norestore", *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
            check=False,
        )
        if done.returncode != 0:
            facts["pdf_error"] = f"{arguments[1]} step failed: {done.stderr[-300:]}"
            return facts
    pdf_path = workdir / "report.pdf"
    if not pdf_path.exists():
        facts["pdf_error"] = "no pdf produced by the odt route"
        return facts
    facts["pdf_bytes"] = pdf_path.stat().st_size
    facts["fonts"] = font_inventory(pdf_path)
    document = pymupdf.open(pdf_path)
    text = "".join(page.get_text() for page in document)
    document.close()
    plain = unicodedata.normalize("NFKC", text)
    facts["pdf_text"] = text[:800]
    wanted = [token for token in _arabic_words(str(facts.get("docx_text", ""))) if len(token) >= 3]
    missing = [token for token in wanted if token not in plain]
    facts["words_checked"] = len(wanted)
    facts["words_missing"] = missing
    facts["texts_match"] = not missing
    facts["spans"] = sum(1 for _ in _spans(pdf_path))
    return facts


def _try_filters(json_out: Path | None) -> int:
    """حوّل نفس التقرير بكل فلتر وقيس طبقة نصه — رقم لكل فلتر، مفيش «بان أحسن»."""
    results: list[dict[str, object]] = []
    for name, spec in FILTERS:
        facts = measure(filter_spec=spec)
        results.append({"filter": name, "spec": spec, **facts})
        missing = facts.get("words_missing")
        count = len(missing) if isinstance(missing, list) else "?"
        print(
            f"== FILTER {name} TEXTS MATCH = {facts.get('texts_match')} "
            f"SPANS = {facts.get('spans')} WORDS MISSING = {count}",
            flush=True,
        )
        if facts.get("pdf_error"):
            print(f"== FILTER {name} ERROR = {facts['pdf_error']}", flush=True)
    odt = _measure_odt_route()
    results.append({"filter": "odt_route", "spec": "docx -> odt -> pdf", **odt})
    missing = odt.get("words_missing")
    count = len(missing) if isinstance(missing, list) else "?"
    print(
        f"== FILTER odt_route TEXTS MATCH = {odt.get('texts_match')} "
        f"SPANS = {odt.get('spans')} WORDS MISSING = {count}",
        flush=True,
    )
    if odt.get("pdf_error"):
        print(f"== FILTER odt_route ERROR = {odt['pdf_error']}", flush=True)
    if json_out is not None:
        json_out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = [item["filter"] for item in results if item.get("texts_match")]
    print(f"== FILTERS THAT PASS = {passed}", flush=True)
    return 0 if passed else 1


def _utf8_stdout() -> None:
    """الطبع بالعربي ما يوقّعش على ويندوز.

    الـstdout على ويندوز بيبقى cp1252، وطباعة قايمة كلمات عربية بترمي
    `UnicodeEncodeError: 'charmap' codec can't encode characters` (رن
    `50048612445`: السكربت قاس صح وبعدين مات وهو بيطبع `WORDS MISSING`).
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    """Measure the Arabic text layer of the exported PDF and print it."""
    _utf8_stdout()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, default=None)
    #: مجلد يحتفظ بالـdocx والـPDF عشان يترفعوا كأرتيفاكت ويتحللوا بره الـCI.
    parser.add_argument("--keep-in", type=Path, default=None)
    #: جرّب كل فلاتر التصدير وقارن — للتحقيق في DF-269.
    parser.add_argument("--filters", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.filters:
        return _try_filters(arguments.json_out)
    facts = measure(arguments.keep_in)
    # الملف الأول: على ويندوز الطرفية بـcp1252 والحروف العربية بتكسر `print`
    # (`UnicodeEncodeError: 'charmap' codec`، رن `50028886251`)، فالملف بيتكتب
    # UTF-8 قبل أي طباعة، والطباعة نفسها بـ`ensure_ascii` عشان ما تكسرش الجوب.
    if arguments.json_out is not None:
        arguments.json_out.write_text(
            json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print("== PDF TEXT LAYER ==", flush=True)
    print(json.dumps(facts, ensure_ascii=True, indent=2), flush=True)
    print(f"== WORD PRESENT = {facts.get('word_present')} ==", flush=True)
    print(f"== WORD REVERSED PRESENT = {facts.get('word_reversed_present')} ==", flush=True)
    print(f"== TEXTS MATCH = {facts.get('texts_match')} ==", flush=True)
    print(f"== SPANS = {facts.get('spans')} ==", flush=True)
    print(f"== WORDS MISSING = {facts.get('words_missing')} ==", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
