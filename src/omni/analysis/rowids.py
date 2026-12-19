"""رقم الصف في جدول أو في عرض: `rowid` أو رقم الصف بالترتيب.

الجداول المستوردة بتتسجّل كـviews فوق DataFrame، والـview **مالوش `rowid`**،
فأي أداة بتفترض وجوده بتفشل على أي ملف استيراد: «Referenced column "rowid"
not found in FROM clause». الدالة دي بتقول التعبير الصح للجدول اللي قدامها.
"""

from __future__ import annotations

from typing import Any


def _quote(name: str) -> str:
    """اسم جدول أو عمود بين علامتي تنصيص، حتى لو فيه مسافة أو كلمة محجوزة."""
    return '"' + name.replace('"', '""') + '"'


def has_rowid(connection: Any, source: str) -> bool:
    """هل الجدول الأساسي ده له `rowid`؟ (الـview لأ)."""
    try:
        connection.execute(f"SELECT rowid FROM {_quote(source)} LIMIT 1").fetchone()  # noqa: S608
    except Exception:  # noqa: BLE001 - الـview بيرفض rowid، وده مش خطأ
        return False
    return True


def row_number_expression(connection: Any, source: str) -> str:
    """التعبير اللي بيرجّع رقم كل صف: `rowid` لو موجود، وإلا رقم الصف بالترتيب."""
    if has_rowid(connection, source):
        return "rowid"
    return "row_number() over ()"
