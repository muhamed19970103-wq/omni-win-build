"""حساب ضريبي مطبوع: الرقم، والأساس القانوني، وبصمة المستند اللي جواه النص.

الشاشة بتعرض الحساب، والتقرير ده هو اللي بيتسلّم. الرقم في التقرير مش رقم سايب:
كل خانة رقمية بتشاور على ملف على القرص ببصمة `sha256` — نسخة المستند اللي النسبة
مقروءة منه، وملف المدخلات اللي المستخدم كتبها. الحالة اللي البرنامج مايعرفش
يحسبها مش بتتطبع بصفر: التقرير بيقول «مش محسوب — محتاج قرار» وبيسيب الأرقام
بره خالص، لأن صفر مطبوع في ورقة بيتقري «الحساب طلع كده».
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from omni.branding.catalog import t
from omni.fiscal.taxcase import TaxOutcome
from omni.reporting.engine import build, number, paragraph, section, table
from omni.reporting.model import Report
from omni.reporting.provenance import ProvenanceRef, file_sha256

__all__ = ["TaxReportFile", "build_tax_report", "write_tax_report"]

#: معرّف مصدر المدخلات في التقرير: الملف اللي المستخدم كتب فيه البند والمبلغ.
REQUEST_ID = "tax-request"

#: الصيغ اللي تقرير الضريبة بيتكتب بيها.
TAX_SUFFIXES: tuple[str, ...] = (".docx", ".xlsx", ".pdf", ".html")


@dataclass(frozen=True)
class TaxReportFile:
    """اللي اتصدّر: التقرير، وملفه، وملف المدخلات، وبصمة الدليل."""

    report: Report
    path: Path
    request: Path
    evidence: Path
    sha256: str


def _request_file(outcome: TaxOutcome, inputs: dict[str, Any], path: Path) -> Path:
    """سجّل البند والمدخلات والنتيجة جنب التقرير، عشان الرقم يكون له أصل على القرص."""
    payload = {
        "case_id": outcome.case_id,
        "title_ar": outcome.title_ar,
        "inputs": {key: str(value) for key, value in inputs.items()},
        "status": outcome.status,
        "status_ar": outcome.status_ar,
        "pack": outcome.pack,
        "source_id": outcome.source.source_id,
        "source_path": outcome.source.path,
        "source_sha256": outcome.source.sha256,
        # الرقم اللي في التقرير لازم الملف ده يثبته كله: الوعاء اللي النسبة
        # اتحسبت عليه، والنسبة نفسها، والنتيجة. من غيرهم المراجع مش عارف
        # 3% اتحسبت على أي أساس ولا يقدر يعيد الحساب.
        "base": None if outcome.base is None else str(outcome.base),
        "rate": None if outcome.rate is None else str(outcome.rate),
        "tax": None if outcome.tax is None else str(outcome.tax),
        "citation": outcome.citation,
        "pack_approved": outcome.pack_approved,
        "verified": outcome.verified,
        "notes_ar": list(outcome.notes_ar),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _evidence_copy(outcome: TaxOutcome, target: Path, root: Path) -> Path:
    """انسخ المستند اللي النسبة مقروءة منه جنب التقرير، بنفس بايتاته.

    التقرير بيسيب الورشة: القارئ بيفتحه بعد شهور على جهاز تاني، فالمستند لازم
    يكون معاه. البصمة في التقرير هي بصمة الحزمة نفسها، والنسخة دي بتتأكد إنها
    بتطابقها قبل ما تتكتب.
    """
    original = root / outcome.source.path
    suffix = original.suffix or ".txt"
    copy = target.with_name(f"{target.stem}-evidence{suffix}")
    shutil.copyfile(original, copy)
    copied = file_sha256(copy)
    if copied != outcome.source.sha256:
        raise ValueError(
            f"نسخة الدليل لا تطابق بصمة الحزمة: {copied[:16]}… بدل {outcome.source.sha256[:16]}…"
        )
    return copy


def build_tax_report(
    outcome: TaxOutcome,
    inputs: dict[str, Any],
    *,
    out: str | Path,
    root: str | Path,
    client: str = "",
    moment: datetime | None = None,
) -> TaxReportFile:
    """ابنِ تقرير الحساب الضريبي واكتب ملفاته جنب `out`، ورجّع مكانها."""
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    stamp = moment or datetime.now().astimezone()
    base = Path(root)
    request = _request_file(outcome, inputs, target.with_name(f"{target.stem}-request.json"))
    request_sha = file_sha256(request)
    evidence = _evidence_copy(outcome, target, base)
    evidence_sha = file_sha256(evidence)

    request_ref = ProvenanceRef(
        source_id=REQUEST_ID,
        path=request.name,
        sha256=request_sha,
        quote=outcome.case_id,
        anchor=outcome.case_id,
        # على الورق كان بيكتب المعرّف الداخلي «tax-request» مكان اسم مصدر
        # يفهمه القارئ. الـid بيفضل في السطر جنب العنوان.
        title="ملف المدخلات اللي كتبها المستخدم",
    )
    evidence_ref = ProvenanceRef(
        source_id=outcome.source.source_id,
        path=evidence.name,
        sha256=evidence_sha,
        quote=outcome.citation or outcome.source.quote,
        anchor=outcome.source.source_id,
        title=outcome.source.title_ar,
    )

    summary = paragraph(
        t(
            "report.tax.summary",
            case=outcome.title_ar,
            status=outcome.status_ar,
            pack=outcome.pack,
        ),
        f"{outcome.case_id}: {outcome.status}",
    )
    blocks: list[Any] = [summary]
    rows: list[tuple[Any, ...]] = []
    if outcome.base is not None:
        rows.append(
            (
                t("report.tax.base"),
                number(
                    t("report.tax.base"),
                    "base",
                    lambda value=outcome.base: value,
                    # الأساس مبلغ بالجنيه مش عدد مجرّد: بلا وحدة كان بيتطبع
                    # «10,000» على الورق و«10,000.00» على الشاشة، ومش عارف
                    # جنيه ولا حاجة تانية (قرار محمد 13 ديسمبر: المبالغ على
                    # الورق بخانتين دايمًا).
                    unit="EGP",
                    ref=request_ref,
                    places=2,
                ),
            )
        )
    if outcome.rate is not None:
        rows.append(
            (
                t("report.tax.rate"),
                number(
                    t("report.tax.rate"),
                    "rate",
                    lambda value=outcome.rate: value * Decimal(100),
                    unit="%",
                    ref=evidence_ref,
                    # خانة واحدة زي الشاشة: «2.5 %» مش «2.5000 %».
                    places=1,
                ),
            )
        )
    if outcome.tax is None:
        # الحالة المستبعدة كانت بتطبع الأساس في جدول «الحساب» من غير صف ضريبة
        # ومن غير كلمة «مش محسوب» جوّه الجدول: اللي بيقرا الجدول بس يفهمها صفر.
        rows.append((t("report.tax.status"), outcome.status_ar))
    if outcome.tax is not None:
        rows.append(
            (
                t("report.tax.due"),
                number(
                    t("report.tax.due"),
                    "tax",
                    lambda value=outcome.tax: value,
                    unit="EGP",
                    ref=evidence_ref,
                    places=2,
                ),
            )
        )
    calc = (
        [
            table(
                # The section heading above this table already says «الحساب», and
                # the printed page showed the word twice, one under the other.
                "",
                "Tax computation",
                [t("report.tax.item"), t("report.tax.value")],
                ["Item", "Value"],
                rows,
            )
        ]
        if rows
        else [paragraph(t("report.tax.no_figure"), "No figure is produced for this case.")]
    )
    legal = paragraph(
        t(
            "report.tax.legal",
            citation=outcome.citation or "—",
            source=outcome.source.title_ar or outcome.source.source_id,
            path=outcome.source.path,
            sha=outcome.source.sha256,
        ),
        f"{outcome.source.source_id}: {outcome.citation}",
    )
    notes = [paragraph(note, "") for note in outcome.notes_ar]
    evidence_block = paragraph(
        t(
            "report.tax.evidence",
            request=request.name,
            request_sha=request_sha,
            evidence=evidence.name,
            evidence_sha=evidence_sha,
            pack=outcome.pack,
        ),
        f"{request.name} {request_sha}; {evidence.name} {evidence_sha}",
    )

    sections = [section(t("report.tax.sec_summary"), "Summary", blocks)]
    sections.append(section(t("report.tax.sec_calc"), "Computation", calc))
    sections.append(section(t("report.tax.sec_legal"), "Legal basis", [legal]))
    if notes:
        sections.append(section(t("report.tax.sec_notes"), "Notes", notes))
    sections.append(section(t("report.tax.sec_evidence"), "Evidence", [evidence_block]))

    report = build(
        t("report.tax.title"),
        "Tax computation",
        profession="accountant",
        sections=sections,
        sources={
            REQUEST_ID: {
                "path": request.name,
                "sha256": request_sha,
                "quote": outcome.case_id,
                "anchor": outcome.case_id,
                # على الورق كان بيكتب المعرّف الداخلي «tax-request» مكان اسم
                # مصدر يفهمه القارئ. الـid بيفضل في السطر جنب العنوان.
                "title": "ملف المدخلات اللي كتبها المستخدم",
            },
            outcome.source.source_id: {
                "path": evidence.name,
                "sha256": evidence_sha,
                "quote": outcome.citation or outcome.source.quote,
                "title": outcome.source.title_ar,
            },
        },
        root=target.parent,
        client_ar=client,
        client_en=client,
        stamp=stamp.strftime("%Y-%m-%d"),
        # اللافتة بتتبع الحزمة نفسها: حزمة موقّعة ما بتاخدش «غير معتمد»، ولو
        # الحزمة مش موقّعة اللافتة بتسمّيها. قبل كده كانت بتتحط على طول،
        # فالتقرير كان بيكذّب على حزمة موقّعة.
        unreviewed_packs=() if outcome.pack_approved else (outcome.pack,),
        # التقرير بيقتبس المصدرين دول في نصه (الأساس القانوني وملف المدخلات)،
        # فلازم يظهروا في ملحق المصادر حتى لو مفيش رقم واحد بيشاور عليهم —
        # ودي بالظبط حالة «مش محسوب».
        cited=(REQUEST_ID, outcome.source.source_id),
    )
    return TaxReportFile(
        report=report,
        path=target,
        request=request,
        evidence=evidence,
        sha256=evidence_sha,
    )


def write_tax_report(
    outcome: TaxOutcome,
    inputs: dict[str, Any],
    *,
    out: str | Path,
    root: str | Path,
    client: str = "",
    moment: datetime | None = None,
) -> TaxReportFile:
    """ابنِ التقرير واكتبه بالصيغة اللي امتداد الملف بيقولها."""
    built = build_tax_report(outcome, inputs, out=out, root=root, client=client, moment=moment)
    suffix = built.path.suffix.lower()
    # `.xlsx` بيتكتب هنا قبل ما التقرير يروح للمصدّر العام، فالرسالة لازم تذكر
    # الأربعة كلهم وإلا القارئ يفكر إن الإكسل مش متاح أصلًا.
    if suffix not in TAX_SUFFIXES:
        from omni.core.exceptions import OmniValueError  # noqa: PLC0415 - عند الخطأ بس

        raise OmniValueError(
            f"مفيش مصدّر للامتداد {suffix or '(بدون امتداد)'}؛ المتاح: {', '.join(TAX_SUFFIXES)}",
            code="OMNI-RPT-001",
        )
    if suffix == ".xlsx":
        from omni.reporting.xlsx import to_xlsx  # noqa: PLC0415 - بيتحمّل عند الكتابة

        to_xlsx(built.report, built.path)
        return built
    from omni.reporting.table_report import write_report  # noqa: PLC0415 - بيتحمّل عند الكتابة

    write_report(built.report, built.path)
    return built
