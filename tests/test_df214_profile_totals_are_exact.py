"""DF-214: تقرير العمود بيجمع الفلوس بالضبط، مش بالـfloat.

القياس اللي سجّل العيب: عمود فيه `0.1` و`0.2` كان `total` بيطلع
«0.30000000000000004» — رقم مش موجود في الملف ولا في أي ورقة. التقرير ده بيتقدم
للعميل، فإجمالي غلط فيه أسوأ من إجمالي ناقص.
"""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from omni.cli.main import app

runner = CliRunner()


def _profile(tmp_path: Path, body: str, name: str = "money.csv") -> dict:
    table = tmp_path / name
    table.write_text(body, encoding="utf-8")
    done = runner.invoke(app, ["analyze", "profile", str(table)])
    assert done.exit_code == 0, done.output
    return json.loads(done.stdout)


def test_two_tenths_and_one_tenth_total_exactly(tmp_path: Path) -> None:
    """`0.1 + 0.2` = **`0.3`** في التقرير، مش `0.30000000000000004`."""
    report = _profile(tmp_path, "amount\n0.1\n0.2\n")
    column = report["profiles"][0]
    assert column["total"] == "0.3", column["total"]
    assert column["mean"] == "0.15", column["mean"]
    assert column["median"] == "0.15", column["median"]
    # مفيش أي حقل في التقرير كله بيحمل رقم الـfloat المشهور.
    assert "0.30000000000000004" not in json.dumps(report, ensure_ascii=False)


def test_a_money_column_with_piastres_keeps_its_piastres(tmp_path: Path) -> None:
    """عمود مبالغ حقيقي: الإجمالي بالقرش بالظبط، ومفيش كسر ثنائي."""
    report = _profile(
        tmp_path,
        "البند,المبلغ\nأ,1200.35\nب,84500.50\nج,-3200.05\n",
        name="ledger.csv",
    )
    amount = next(column for column in report["profiles"] if column["name"] == "المبلغ")
    assert amount["total"] == "82500.80", amount["total"]
    assert "e" not in amount["total"].lower(), amount["total"]
