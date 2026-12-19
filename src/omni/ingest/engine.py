"""The ingestion engine: one file in, typed tables plus a safety report out.

The engine is the only place that decides the order of operations, and the order
is deliberate:

1. hash the source bytes and keep the hash;
2. sniff the container from bytes (never from the extension);
3. deal with encryption before anything tries to parse;
4. collect the safety reports (macros, hidden content, external links);
5. read the sheets, expand merged cells, detect tables and headers;
6. infer types with confidence and build Arrow tables with cell provenance;
7. compare formulas with their cached values;
8. re-hash the source and fail loudly if it changed.
"""

from __future__ import annotations

import hashlib
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyarrow as pa
from pyarrow import ipc

from omni.core.exceptions import OmniError
from omni.ingest.encoding import decode_text
from omni.ingest.formulas import audit_formulas
from omni.ingest.headers import detect_tables, expand_merged
from omni.ingest.infer import infer_table
from omni.ingest.locale import LocaleProfile
from omni.ingest.models import (
    CellRef,
    FormulaAudit,
    HiddenContentReport,
    IngestedTable,
    IngestReport,
    IngestResult,
    ProtectionReport,
    SheetInfo,
    SourceFormat,
)
from omni.ingest.protected import ProtectionError, is_encrypted, unlock
from omni.ingest.readers import RawSheet, read_text_sheet, read_workbook
from omni.ingest.reports import (
    defined_names,
    external_links,
    formula_cells,
    hidden_rows_and_columns,
    hidden_sheets,
    macro_report,
)
from omni.ingest.sniff import sniff
from omni.ingest.streaming import StreamResult, stream_text_to_arrow
from omni.storage.budget import MemoryBudget

LOW_CONFIDENCE: float = 0.9
MAX_TABLES_PER_FILE: int = 50


class IngestError(OmniError):
    """Raised when a file cannot be ingested safely."""

    def __init__(
        self, message: str, *, code: str = "OMNI-ING-001", context: dict[str, Any] | None = None
    ) -> None:
        """Build the error with a taxonomy code and a context mapping."""
        super().__init__(message, code=code, context=context or {})


#: أكبر ملف نصي بنحمّله في الذاكرة كامل. فوق كده بنقرا الرأس للـsniff
#: والباقي من المسار (تدفّقًا أو دفعات).
TEXT_BYTES_IN_MEMORY = 8 * 1024 * 1024

#: بايتات لكل صف في مسار القراءة الحالي، **مقيسة** مش مقدّرة: ملف CSV
#: مليون صف × ٤ أعمدة (٤٨ ميجا على القرص) طلّع peak RSS ٨٣٤ ميجا على صندوق
#: لينكس = ٨٣٤ بايت للصف. الرقم ده اللي بيتحسب بيه السقف قبل القراية.
BYTES_PER_ROW = 900
#: نسبة الذاكرة المتاحة اللي نسمح بيها لقراية واحدة. الباقي للنظام والواجهة.
MEMORY_SHARE_FOR_ROWS = 0.6


def _estimated_rows(path: Path, encoding: str | None = None) -> int | None:
    """عدد صفوف الملف تقديريًا من حجمه ومتوسط طول السطر (من عيّنة ٢٠٠ سطر)."""
    try:
        size = path.stat().st_size
    except OSError:
        return None
    total = 0
    lines = 0
    try:
        with path.open("r", encoding=encoding or "utf-8", errors="replace", newline="") as stream:
            for line in stream:
                total += len(line.encode("utf-8", errors="replace"))
                lines += 1
                if lines >= 200:
                    break
    except OSError:
        return None
    if not lines or not total:
        return None
    return int(size / (total / lines))


def row_budget(options: IngestOptions) -> int | None:
    """أقصى عدد صفوف يتقرا في الذاكرة على الجهاز ده، أو None لو مفيش قياس.

    قبل كده كان المستخدم يفتح ملف كبير فالعملية تتقتل بـSIGKILL عند سقف
    الذاكرة: مفيش رسالة ومفيش سبب. السقف هنا بيتحسب من الذاكرة المتاحة
    الفعلية، واللي بيتجاوزه بياخد رسالة فيها الرقمين.
    """
    if options.max_rows_per_sheet is not None:
        return options.max_rows_per_sheet
    try:
        import psutil
    except Exception:
        return None
    try:
        available = psutil.virtual_memory().available
    except Exception:
        return None
    return max(1_000, int(available * MEMORY_SHARE_FOR_ROWS / BYTES_PER_ROW))


@dataclass(frozen=True, slots=True)
class IngestOptions:
    """Everything the caller may decide about one ingestion."""

    locale: LocaleProfile | None = None
    encoding: str | None = None
    delimiter: str | None = None
    password: str | None = None
    include_hidden: bool = False
    max_rows_per_sheet: int | None = None
    max_tables: int = MAX_TABLES_PER_FILE
    workdir: Path | None = None
    #: Columns the caller knows hold amounts. Inference only sees a sample of the
    #: cells, and an amount column whose sample is whole numbers would otherwise be
    #: read as integers. Naming the column here keeps it decimal whatever the sample.
    decimal_columns: tuple[str, ...] = ()
    #: ورقة واحدة بالاسم: الطلب الصريح لورقة مش محتاج يقرا ولا يبني جداول
    #: الورقات التانية (فتح شيت واحد في مصنف ٣ ورقات كان بيدفع تمن التلاتة).
    only_sheet: str | None = None


def _clean_headers(row: list[Any]) -> list[str]:
    names: list[str] = []
    seen: dict[str, int] = {}
    for index, value in enumerate(row):
        name = "" if value is None else str(value).strip()
        if not name:
            name = f"column_{index + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 1
        names.append(name)
    return names


def _sheet_infos(sheets: list[RawSheet]) -> tuple[SheetInfo, ...]:
    return tuple(
        SheetInfo(
            name=sheet.name,
            index=sheet.index,
            visible=sheet.visible,
            rows=len(sheet.rows),
            columns=max((len(row) for row in sheet.rows), default=0),
            merged_ranges=sheet.merged_ranges,
        )
        for sheet in sheets
    )


def _build_tables(
    sheets: list[RawSheet],
    *,
    source_id: str,
    options: IngestOptions,
) -> tuple[list[IngestedTable], list[tuple[str, int, int]]]:
    """Build one table per block found in every sheet.

    ``max_tables`` is a ceiling **per sheet**, not per file: a real workbook
    with 26 sheets and a month per block needs 74 tables, and a file-wide
    ceiling of 50 silently emptied the last six sheets of it. A sheet that does
    exceed the ceiling comes back with the number it dropped, so the caller can
    say so instead of showing a short sheet as if it were the whole one.
    """
    tables: list[IngestedTable] = []
    dropped: list[tuple[str, int, int]] = []
    for sheet in sheets:
        if not sheet.visible and not options.include_hidden:
            continue
        # نسخة تانية من كل صف كانت بتتعمل هنا قبل أي شغل، وملف مليون صف
        # (٤ أعمدة) كان بيدفع ~٨٠٠ ميجا في النسخة دي لوحدها. النسخة بتتعمل
        # بس لما يكون فيه خلايا مدموجة محتاجة تتوسّع.
        if sheet.merged_ranges:
            rows, _expanded = expand_merged([list(row) for row in sheet.rows], sheet.merged_ranges)
        else:
            rows = sheet.rows
        if not rows:
            continue
        spans = detect_tables(rows)
        built_here = 0
        for span_index, span in enumerate(spans):
            if built_here >= options.max_tables:
                dropped.append((str(sheet.name), built_here, len(spans)))
                break
            header = _clean_headers(rows[span.header_row][: span.last_column + 1])
            if span.first_column == 0 and span.last_column + 1 >= len(header):
                # الجدول بياخد الأعمدة كلها: شريحة على القايمة نفسها، مش صف
                # جديد لكل صف.
                data_rows = rows[span.first_data_row : span.last_data_row + 1]
            else:
                data_rows = [
                    row[span.first_column : span.last_column + 1]
                    for row in rows[span.first_data_row : span.last_data_row + 1]
                ]
            if not data_rows:
                continue
            profiles, table = infer_table(
                header,
                data_rows,
                locale=options.locale,
                force_decimal=options.decimal_columns,
            )
            tables.append(
                IngestedTable(
                    name=f"{sheet.name}[{span_index + 1}]",
                    sheet=sheet.name,
                    table=table,
                    profiles=tuple(profiles),
                    header_row=span.header_row,
                    first_data_row=span.first_data_row,
                    first_column=span.first_column,
                    source_id=f"{source_id}:{sheet.name}:{span_index + 1}",
                )
            )
            built_here += 1
    return tables, dropped


def _issues_for(
    *,
    hidden: HiddenContentReport,
    macros_present: bool,
    links: tuple[str, ...],
    tables: list[IngestedTable],
    protection: ProtectionReport,
    skipped_formulas: int,
    missing_cached: int = 0,
    dropped: Sequence[tuple[str, int, int]] = (),
) -> tuple[dict[str, Any], ...]:
    issues: list[dict[str, Any]] = []
    for sheet_name, kept, total in dropped:
        # A ceiling that cuts a sheet in silence reads as a complete sheet on
        # screen. The number that was dropped is part of the result.
        issues.append(
            {
                "code": "OMNI-ING-050",
                "severity": "warning",
                "message_ar": (
                    f"الورقة «{sheet_name}» فيها {total} جدول، اتعرض {kept}؛ "
                    f"الباقي فوق سقف الجداول للورقة الواحدة"
                ),
                "message_en": (
                    f"sheet {sheet_name} holds {total} tables, {kept} were kept: "
                    "the rest is over the per-sheet table ceiling"
                ),
                "context": {"sheet": sheet_name, "tables": total, "kept": kept},
            }
        )
    if hidden.has_hidden_content:
        issues.append(
            {
                "code": "OMNI-ING-101",
                "severity": "warning",
                "message_ar": "الملف يحتوي على محتوى مخفي (شيتات أو صفوف أو أعمدة)",
                "message_en": "the file contains hidden content",
                "context": hidden.to_dict(),
            }
        )
    if macros_present:
        issues.append(
            {
                "code": "OMNI-ING-102",
                "severity": "warning",
                "message_ar": "الملف يحتوي على ماكروهات — تم رصدها وتجزئتها ولم تُنفَّذ",
                "message_en": "the file contains macros; they were reported and hashed, never executed",
            }
        )
    if links:
        issues.append(
            {
                "code": "OMNI-ING-103",
                "severity": "warning",
                "message_ar": "الملف يحتوي على روابط خارجية لم تُفتح",
                "message_en": "the file contains external links; none were opened",
                "context": {"links": list(links)},
            }
        )
    if protection.encrypted:
        issues.append(
            {
                "code": "OMNI-ING-104",
                "severity": "info",
                "message_ar": "الملف كان مشفّرًا وتم فتحه بكلمة مرور supplied من المستخدم",
                "message_en": "the file was encrypted and was opened with a supplied password",
                "context": protection.to_dict(),
            }
        )
    for table in tables:
        weak = [
            profile.to_dict() for profile in table.profiles if profile.confidence < LOW_CONFIDENCE
        ]
        if weak:
            issues.append(
                {
                    "code": "OMNI-ING-105",
                    "severity": "warning",
                    "message_ar": "أعمدة بثقة منخفضة في نوع البيانات",
                    "message_en": "columns with low type-inference confidence",
                    "context": {"table": table.name, "columns": weak},
                }
            )
    widened = [
        {"table": table.name, "column": profile.name, "widened_from": profile.widened_from}
        for table in tables
        for profile in table.profiles
        if profile.widened_from
    ]
    if widened:
        issues.append(
            {
                "code": "OMNI-ING-108",
                "severity": "warning",
                "message_ar": (
                    "عمود اتقري في الأول كأرقام صحيحة وفيه كسور بعد كده: "
                    "اتحفظ عشري بالكسور كاملة بدل ما تتقص"
                ),
                "message_en": (
                    "a column sampled as whole numbers holds decimals: it was kept decimal "
                    "with every value intact rather than truncated"
                ),
                "context": {"columns": widened},
            }
        )
    if missing_cached:
        issues.append(
            {
                "code": "OMNI-ING-107",
                "severity": "warning",
                "message_ar": "صيغ بدون قيمة مخزّنة: لم نخترع قيمة ولم نحسبها",
                "message_en": "formulas without a cached value: no value was invented or calculated",
                "context": {"cells": missing_cached},
            }
        )
    if skipped_formulas:
        issues.append(
            {
                "code": "OMNI-ING-106",
                "severity": "info",
                "message_ar": "صيغ خارج المجموعة المدعومة لم تُقارن",
                "message_en": "formulas outside the supported subset were not compared",
                "context": {"skipped": skipped_formulas},
            }
        )
    return tuple(issues)


def ingest(path: Path, options: IngestOptions | None = None) -> IngestResult:
    """Ingest one file and return its tables and report."""
    started = time.perf_counter()
    opts = options or IngestOptions()
    source_path = Path(path)
    if not source_path.exists():
        raise IngestError(
            "الملف المصدر مش موجود", code="OMNI-ING-002", context={"path": str(source_path)}
        )
    # البصمة بتتحسب على دفعات: قراية الملف كله في الذاكرة مرتين (بصمة + sniff)
    # كانت بتضيف حجم الملف كامل للقمة — ٤٦٥ ميجا على ملف ١٠ مليون صف.
    size = source_path.stat().st_size
    if size == 0:
        raise IngestError("الملف المصدر فاضي", code="OMNI-ING-003")
    digest = hashlib.sha256()
    head = b""
    with source_path.open("rb") as stream:
        while block := stream.read(1 << 20):
            if not head:
                head = block[: 256 * 1024]
            digest.update(block)
    source_sha = digest.hexdigest()
    # الملف كامل في الذاكرة بيتقرا بس لو صغير أو محتاج فحص حاوية (تشفير/ماكرو).
    # ملفات النص الكبيرة بتتقرا من المسار مباشرة.
    data = head if size > TEXT_BYTES_IN_MEMORY else source_path.read_bytes()
    # الملف الكبير بيوصل للفحص برأسه بس، والمسار بيوصله كامل.
    big = size > TEXT_BYTES_IN_MEMORY
    sniffed = sniff(
        head if big else data,
        filename=source_path.name,
        path=source_path if big else None,
    )

    protection = ProtectionReport(encrypted=sniffed.encrypted, method="none")
    read_path = source_path
    unlocked = None
    if sniffed.encrypted or is_encrypted(data):
        if not opts.password:
            raise ProtectionError(
                "the workbook is password protected; a password is required to read it",
                code="OMNI-ING-034",
                context={"path": str(source_path), "sha256": source_sha},
            )
        workdir = opts.workdir or (source_path.parent / ".omni-unlock")
        unlocked = unlock(data, opts.password, workdir=workdir, filename=source_path.name)
        protection = ProtectionReport(
            encrypted=True,
            unlocked=True,
            method=unlocked.method,
            detail="decrypted in memory to a temporary file",
        )
        read_path = unlocked.path

    try:
        encoding: str | None = None
        budget = row_budget(opts)
        streamed: StreamResult | None = None
        streamed_table: pa.Table | None = None
        if sniffed.format in {SourceFormat.CSV, SourceFormat.TSV}:
            # ملف أكبر من الذاكرة المتاحة: المسار التدفّقي بيكتب Arrow على
            # القرص دفعة دفعة، والقمة هي دفعة واحدة مش الملف كله.
            estimate = _estimated_rows(source_path, opts.encoding)
            if budget is not None and estimate is not None and estimate > budget:
                workdir = opts.workdir or (source_path.parent / ".omni-stream")
                workdir.mkdir(parents=True, exist_ok=True)
                target = workdir / f"{source_path.stem}.arrow"
                streamed = stream_text_to_arrow(
                    source_path,
                    target,
                    budget=MemoryBudget(limit_bytes=max(64 << 20, budget * 900 // 4)),
                    encoding=opts.encoding,
                    delimiter=opts.delimiter,
                    locale=opts.locale,
                )
                # قراية بالذاكرة المُخطَّطة: الجدول بيتقري من الملف مش بيتنسخ.
                with pa.memory_map(str(target), "r") as source_file:
                    streamed_table = ipc.open_stream(source_file).read_all()
        if streamed is not None:
            # الملف اتقرا تدفّقًا: مفيش صفوف في الذاكرة تتقرا تاني.
            sheets = []
        elif sniffed.format in {SourceFormat.CSV, SourceFormat.TSV}:
            raw_sheet, encoding = read_text_sheet(
                source_path,
                encoding=opts.encoding,
                delimiter=opts.delimiter or ("\t" if sniffed.format is SourceFormat.TSV else None),
                max_rows=None if budget is None else budget + 1,
            )
            if budget is not None and len(raw_sheet.rows) > budget:
                raise IngestError(
                    "الملف أكبر من ذاكرة الجهاز: "
                    f"{len(raw_sheet.rows):,} صف والمتاح {budget:,} صف. "
                    "قسّمه أو استورده على دفعات.",
                    code="OMNI-ING-026",
                    context={"rows": len(raw_sheet.rows), "budget": budget},
                )
            sheets = [raw_sheet]
        elif sniffed.format is SourceFormat.UNKNOWN:
            # Last resort: if it decodes as text with a delimiter, treat it as CSV.
            _text, guess = decode_text(data[: 256 * 1024])
            encoding = guess.encoding
            raw_sheet, encoding = read_text_sheet(
                source_path,
                encoding=encoding,
                delimiter=opts.delimiter,
                max_rows=opts.max_rows_per_sheet,
            )
            sheets = [raw_sheet]
        else:
            sheets = read_workbook(source_path, source=read_path, only=opts.only_sheet)

        macros = macro_report(source_path, data)
        hidden_names, very_hidden = hidden_sheets(source_path)
        hidden_rows, hidden_columns = hidden_rows_and_columns(source_path)
        hidden = HiddenContentReport(
            hidden_sheets=hidden_names,
            very_hidden_sheets=very_hidden,
            hidden_rows=hidden_rows,
            hidden_columns=hidden_columns,
            defined_names=defined_names(source_path),
        )
        links = external_links(source_path)

        dropped_tables: list[tuple[str, int, int]] = []
        if streamed is not None and streamed_table is not None:
            encoding = streamed.encoding
            tables = [
                IngestedTable(
                    name=source_path.stem,
                    sheet=source_path.stem,
                    table=streamed_table,
                    profiles=tuple(streamed.profiles),
                    header_row=0,
                    first_data_row=1,
                    first_column=0,
                    source_id=f"src-{source_sha[:12]}",
                )
            ]
        else:
            tables, dropped_tables = _build_tables(
                sheets, source_id=f"src-{source_sha[:12]}", options=opts
            )

        audits: list[FormulaAudit] = []
        suspects: list[CellRef] = []
        skipped = 0
        if sniffed.format in {SourceFormat.XLSX, SourceFormat.XLSM}:
            cells = formula_cells(read_path)
            # ملف بلا معادلة واحدة مش محتاج مراجعة معادلات: المراجعة كانت
            # بتلف على كل صف في المصنف (١٢٫٥ ثانية على ٦٠٠ ألف صف) وبترجع صفر.
            audits, suspects, skipped = (
                audit_formulas(cells, {sheet.name: sheet.rows for sheet in sheets})
                if cells
                else ([], [], 0)
            )
            suspects = [
                CellRef(
                    source_id=f"src-{source_sha[:12]}",
                    sheet=ref.sheet,
                    row=ref.row,
                    column=ref.column,
                )
                for ref in suspects
            ]

        after = hashlib.sha256(source_path.read_bytes()).hexdigest()
        if after != source_sha:
            raise IngestError(
                "source file changed during ingestion; refusing to report a result",
                code="OMNI-ING-004",
                context={"before": source_sha, "after": after},
            )

        report = IngestReport(
            source_path=str(source_path),
            source_sha256=source_sha,
            source_bytes=len(data),
            source_format=sniffed.format,
            encoding=encoding,
            sheets=_sheet_infos(sheets),
            hidden=hidden,
            macros=macros,
            protection=protection,
            external_links=links,
            formulas=tuple(audits),
            hardcoded_suspects=tuple(suspects),
            issues=_issues_for(
                hidden=hidden,
                macros_present=macros.present,
                links=links,
                tables=tables,
                protection=protection,
                skipped_formulas=skipped,
                missing_cached=sum(1 for audit in audits if audit.cached is None),
                dropped=dropped_tables,
            ),
            duration_seconds=time.perf_counter() - started,
        )
        return IngestResult(report=report, tables=tuple(tables))
    finally:
        if unlocked is not None:
            unlocked.cleanup()
