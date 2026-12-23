"""Review all extracted bank PDF tables without treating a fragment as a statement."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import pairwise
from typing import TYPE_CHECKING

from omni.fiscal.money import ZERO, as_decimal
from omni.imports.statement import (
    _BALANCE_NAMES,
    _CREDIT_NAMES,
    _DATE_NAMES,
    _DEBIT_NAMES,
    _DESC_NAMES,
    _pick_column,
)
from omni.rules.normalize import parse_date_text

if TYPE_CHECKING:
    from omni.export.pdf_workbook import TableBlock


@dataclass(frozen=True)
class PdfMovement:
    """One parsed movement, still in document order."""

    day: date
    description: str
    debit: Decimal
    credit: Decimal
    balance: Decimal

    @property
    def movement(self) -> Decimal:
        """Return the effect on the running balance."""
        return self.credit - self.debit


@dataclass(frozen=True)
class PdfReviewIssue:
    """Position in the on-screen document order, plus balance evidence if it exists."""

    position: int
    previous: int | None = None
    expected: Decimal | None = None
    read: Decimal | None = None


@dataclass(frozen=True)
class PdfStatementReview:
    """Evidence for review, not approval to reconcile with the ledger."""

    tables: int
    movement_tables: int
    entries: tuple[PdfMovement | None, ...]
    issues: tuple[PdfReviewIssue, ...]
    descending: bool
    #: صفوف اتقرا تاريخها من جوار الخانة (بره الشبكة) — بتتعرض متعلَّمة ومش بتدخل المطابقة.
    beside: tuple[int, ...] = ()

    @property
    def rows(self) -> tuple[PdfMovement, ...]:
        """Parsed candidates; undecoded lines stay in their original display positions."""
        return tuple(row for row in self.entries if row is not None)

    @property
    def unreadable(self) -> int:
        """Rows the parser could not read as complete movements."""
        return self.entries.count(None)

    @property
    def balance_breaks(self) -> int:
        """Count comparisons where expected and read balances differ."""
        return sum(
            issue.expected is not None and issue.expected != issue.read for issue in self.issues
        )


def _day(text: str) -> date | None:
    """Handle the two date layouts produced by Arabic PDF extraction."""
    iso_named = re.fullmatch(r"(\d{4})-([^\d\s-]+)-(\d{1,2})", text)
    bidi_named = re.fullmatch(r"-(\d{1,2})\s+([^\d\s-]+)-(\d{4})", text)
    if iso_named:
        text = f"{iso_named[3]} {iso_named[2]} {iso_named[1]}"
    elif bidi_named:
        text = f"{bidi_named[1]} {bidi_named[2]} {bidi_named[3]}"
    return parse_date_text(text).value


def _columns(block: TableBlock) -> tuple[int, int | None, int, int, int] | None:
    """Treat a table as a movement table only if it has all four core roles."""
    day = _pick_column(block.header, _DATE_NAMES)
    debit = _pick_column(block.header, _DEBIT_NAMES)
    credit = _pick_column(block.header, _CREDIT_NAMES)
    balance = _pick_column(block.header, _BALANCE_NAMES)
    if day is None or debit is None or credit is None or balance is None:
        return None
    if len({day, debit, credit, balance}) != 4:  # noqa: PLR2004 - four distinct core roles
        return None
    return day, _pick_column(block.header, _DESC_NAMES), debit, credit, balance


def _movement(
    cells: list[str],
    roles: tuple[int, int | None, int, int, int],
    *,
    day: date | None = None,
) -> PdfMovement | None:
    day_at, description_at, debit_at, credit_at, balance_at = roles
    if max(day_at, debit_at, credit_at, balance_at) >= len(cells):
        return None
    day = day or _day(cells[day_at].strip())
    if day is None:
        return None
    try:
        debit = as_decimal(cells[debit_at].strip() or "0")
        credit = as_decimal(cells[credit_at].strip() or "0")
        balance = as_decimal(cells[balance_at].strip())
    except ValueError:
        return None
    if not all(value.is_finite() for value in (debit, credit, balance)):
        return None
    if min(debit, credit) < ZERO or (debit == ZERO) == (credit == ZERO):
        return None
    description = (
        cells[description_at].strip()
        if description_at is not None and description_at < len(cells)
        else ""
    )
    return PdfMovement(day, description, debit, credit, balance)


def _breaks(entries: list[PdfMovement | None], *, descending: bool) -> tuple[PdfReviewIssue, ...]:
    """Check exact balances across tables and retain positions for reviewers."""
    numbered = [(index, row) for index, row in enumerate(entries) if row is not None]
    if descending:
        numbered.reverse()
    return tuple(
        PdfReviewIssue(right_at, left_at, left.balance + right.movement, right.balance)
        for (left_at, left), (right_at, right) in pairwise(numbered)
        if left.day > right.day or left.balance + right.movement != right.balance
    )


def review_pdf_statement(
    blocks: list[TableBlock], *, beside: dict[int, list[str]] | None = None
) -> PdfStatementReview:
    """Classify tables and review every movement-shaped row in document order.

    Keep all occurrences. Date, amount and description alone do not identify a
    transaction. A repeated appearance needs separate proof before removal.
    Balance continuity alone also cannot certify the first and last movement.
    """
    entries: list[PdfMovement | None] = []
    beside_rows: list[int] = []
    used: dict[int, int] = {}
    movements = 0
    ordered = sorted(enumerate(blocks), key=lambda pair: (pair[1].pages or (-1,), pair[0]))
    for _, block in ordered:
        roles = _columns(block)
        if roles is None:
            continue
        movements += 1
        page = (block.pages or (-1,))[0]
        for cells in block.rows:
            if not any(cell.strip() for cell in cells):
                continue
            row = _movement(cells, roles)
            if row is None and not cells[roles[0]].strip():
                # تاريخ مرسوم بجوار الصف بره الخانة: بيتاخد من شريط الصف نفسه بس،
                # وبيفضل متعلَّم عشان يبان للمراجع ومش يدخل المطابقة.
                candidates = (beside or {}).get(page, [])
                taken = used.get(page, 0)
                if taken < len(candidates):
                    printed = _day(candidates[taken])
                    if printed is not None:
                        row = _movement(cells, roles, day=printed)
                        if row is not None:
                            beside_rows.append(len(entries))
                used[page] = taken + 1
            entries.append(row)
    forward, backward = _breaks(entries, descending=False), _breaks(entries, descending=True)
    descending = len(backward) < len(forward)
    issues = [PdfReviewIssue(index) for index, row in enumerate(entries) if row is None]
    issues.extend(backward if descending else forward)
    return PdfStatementReview(
        len(blocks),
        movements,
        tuple(entries),
        tuple(sorted(issues, key=lambda issue: issue.position)),
        descending,
        tuple(beside_rows),
    )
