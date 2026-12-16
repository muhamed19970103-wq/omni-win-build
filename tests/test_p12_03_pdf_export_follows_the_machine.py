"""P12-03: the report offers PDF only on a machine that can make one.

PDF is written by converting the Word file through LibreOffice. A filter that offers
PDF where `soffice` is missing hands the reader a choice that fails at the end, so the
filter and the accepted suffixes both follow the machine.
"""

from __future__ import annotations

from omni.ui.shell.controller import report_filters, report_suffixes


def test_pdf_is_offered_when_a_converter_is_present() -> None:
    assert ".pdf" in report_suffixes(True)
    assert "PDF (*.pdf)" in report_filters(True)


def test_pdf_is_not_offered_without_a_converter() -> None:
    """Negative control: no converter, no PDF in the filter and no `.pdf` accepted."""
    assert ".pdf" not in report_suffixes(False)
    assert "PDF" not in report_filters(False)


def test_the_other_two_formats_are_always_offered() -> None:
    """Word and HTML do not need a converter, so neither answer may drop them."""
    for available in (True, False):
        assert {".docx", ".html", ".htm"} <= report_suffixes(available)
