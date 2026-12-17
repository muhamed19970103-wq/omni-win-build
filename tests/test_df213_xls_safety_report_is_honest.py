"""DF-213: تقرير سلامة `.xls` بيقول «مش معروف»، مش صفر كدبة.

القياس اللي سجّل العيب: `omni ingest tests/fuzz/fixtures/seed.xls` كان بيطبع
«محتوى مخفي: أوراق 0، صفوف 0، أعمدة 0 · ماكرو: لا · روابط خارجية: 0» على ملف
اتقرا **11 صف**. الصفر هناك كان معناه «مش قادر أفحص»، مش «مفيش» — والفرق بين
الاتنين هو الفرق بين تقرير يتوثق فيه وتقرير بيكدب.
"""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from omni.cli.main import app
from omni.ingest.reports import hidden_content_known, macro_report

runner = CliRunner()

#: الملف اللي في البند نفسه: `.xls` قديم فيه ١١ صفًا و٣ أعمدة.
SEED = Path(__file__).resolve().parent / "fuzz" / "fixtures" / "seed.xls"


def test_the_old_format_is_reported_as_unknown_not_as_empty() -> None:
    """الحاوية OLE مش ZIP، فالمحتوى المخفي «مش معروف» — والدالة بتقول كده."""
    assert SEED.is_file(), "ملف البند مش موجود"
    assert hidden_content_known(SEED) is False
    # `MacroReport` مالوش علم «معروف»: القرار في اللي بيطبع، وهو اللي بيتحقق
    # في التست اللي تحت — التقرير بيقول «مش معروف» مش «لا».
    assert macro_report(SEED).present is False


def test_the_printed_report_says_unknown_and_keeps_the_real_counts() -> None:
    """الطباعة: العدد الحقيقي للصفوف موجود، وسطر المحتوى المخفي «مش معروف»."""
    done = runner.invoke(app, ["ingest", str(SEED)])
    assert done.exit_code == 0, done.output
    text = done.stdout
    assert "11 صفًا" in text, text
    assert "مش معروف" in text, text
    # الصفر الكدّاب اللي كان في البند: «أوراق 0، صفوف 0، أعمدة 0».
    assert "أوراق 0" not in text, text
    assert "صفوف 0" not in text, text
