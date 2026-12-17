"""قارئ CAMT.053 بيرفض قنابل XML بدل ما يحلّها (DF-62).

كان بيستخدم `xml.etree.ElementTree` الخام، فملف كشف حساب من مصدر خارجي
يقدر يعرّف كيانات تتضخّم لحد ما تفجّر الرام. باقي القرّاء في المشروع
بيستخدموا defusedxml؛ ده بقى زيهم.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.bank.camt053 import read_camt053
from omni.bank.model import StatementError

BOMB = """<?xml version="1.0"?>
<!DOCTYPE lolz [
  <!ENTITY lol "lol">
  <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
  <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
]>
<Document><BkToCstmrStmt><Stmt><Id>&lol3;</Id></Stmt></BkToCstmrStmt></Document>
"""

EXTERNAL = """<?xml version="1.0"?>
<!DOCTYPE r [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>
<Document><BkToCstmrStmt><Stmt><Id>&xxe;</Id></Stmt></BkToCstmrStmt></Document>
"""


@pytest.mark.parametrize("payload", [BOMB, EXTERNAL])
def test_a_hostile_statement_is_refused_with_a_reason(payload: str) -> None:
    with pytest.raises(StatementError) as raised:
        read_camt053(payload)
    assert "XML" in str(raised.value) or "ملف" in str(raised.value)


def test_the_reader_does_not_use_the_raw_parser() -> None:
    """الحارس المصدري: مفيش `import xml.etree.ElementTree as ET` للتحليل."""
    source = Path(__file__).resolve().parents[1] / "src" / "omni" / "bank" / "camt053.py"
    text = source.read_text(encoding="utf-8")
    assert "ElementTree.fromstring" not in text.replace("SafeET.fromstring", "")
    assert "defusedxml" in text
