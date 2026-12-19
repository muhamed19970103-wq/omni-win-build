"""رقم الصف في جدول أو في عرض: `rowid` أو رقم الصف بالترتيب.

الجداول المستوردة بتتسجّل كـviews فوق DataFrame، والـview **مالوش `rowid`**،
فأي أداة بتفترض وجوده بتفشل على أي ملف استيراد: «Referenced column "rowid"
not found in FROM clause». الدالة دي بتقول التعبير الصح للجدول اللي قدامها.
"""

from __future__ import annotations

from typing import Any

#: بادئة كل جدول وسيط بتبنيه أداة، عشان مايتعرضش كجدول للمستخدم.
WORK_PREFIX = "__omni_work__"


def _quote(name: str) -> str:
    """اسم جدول أو عمود بين علامتي تنصيص، حتى لو فيه مسافة أو كلمة محجوزة."""
    return '"' + name.replace('"', '""') + '"'


def has_rowid(connection: Any, source: str) -> bool:
    """هل الجدول الأساسي ده له `rowid`؟ (الـview لأ)."""
    try:
        connection.execute(f"SELECT rowid FROM {_quote(source)} LIMIT 1").fetchone()  # noqa: S608
    except Exception:
        return False
    return True


def row_number_expression(connection: Any, source: str) -> str:
    """التعبير اللي بيرجّع رقم كل صف: `rowid` لو موجود، وإلا رقم الصف بالترتيب.

    الترتيب بأسماء الأعمدة نفسها، مش `ORDER BY ALL`: DuckDB بيرفض
    `ORDER BY ALL` جوه دالة نافذة (`ParserException: Cannot ORDER BY ALL in a
    window expression`). والترتيب لازم يكون ثابت عشان استعلامين (المعاينة
    والتنفيذ) يتفقوا على نفس أرقام الصفوف.
    """
    if has_rowid(connection, source):
        return "rowid"
    described = connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    columns = [str(row[0]) for row in described if row and row[0]]
    if not columns:
        return "row_number() over ()"
    order = ", ".join(_quote(column) for column in columns)
    return f"row_number() over (ORDER BY {order})"


def drop_relation(connection: Any, name: str) -> None:
    """يشيل الجدول أو العرض بالاسم، أياً كان نوعه.

    `DROP VIEW IF EXISTS` بيرمي Catalog Error لو الاسم بتاع **جدول**، والعكس.
    الأدوات بتستبدل المصدر بعد التعديل، فنوعه بيتغيّر من تشغيل للتاني.
    """
    row = connection.execute(
        "SELECT table_type FROM information_schema.tables WHERE table_name = ?", [name]
    ).fetchone()
    kind = str(row[0]).upper() if row and row[0] else ""
    if kind == "VIEW":
        connection.execute(f"DROP VIEW IF EXISTS {_quote(name)}")
    else:
        connection.execute(f"DROP TABLE IF EXISTS {_quote(name)}")


def materialise_with_id(connection: Any, source: str) -> str:
    """جدول أساسي فيه معرّف ثابت `__rid`، من أي مصدر (view أو جدول).

    المعاينة والتنفيذ لازم يشتغلوا على **نفس** المعرّف: حساب الأرقام في استعلام
    والتنفيذ على الترتيب الفيزيائي في استعلام تاني بيدّي صفوف مختلفة، وده كان
    بيحذف صفوف غلط والعدد يفضل صح.
    """
    # بادئة محفوظة: الجداول الوسيطة دي مش جداول المستخدم، وممنوع تظهر في
    # قوايم الجداول (زي «دمج جدولين»).
    base = f"{WORK_PREFIX}{source}"
    drop_relation(connection, base)
    connection.execute(
        f"CREATE TABLE {_quote(base)} AS SELECT *, row_number() over () AS __rid "  # noqa: S608
        f"FROM {_quote(source)}"
    )
    return base
