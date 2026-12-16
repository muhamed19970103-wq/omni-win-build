"""P1-27: محلي-أولًا، وتشفير على القرص، وRBAC، وتمويه بيانات شخصية، وسجل تدقيق مربوط.

البند كان «جزئي» ودليله في السجل قديم (كان بيقول DF-07 مفتوح، وده اتقفل جزئه (أ)).
التست ده بيقيس الأربع أجزاء على الـhead الحالي بدل ما يعيد الكلام:

1. نافذة الديسكتوب بتترسم والشبكة مقطوعة خالص (مفيش socket بيشتغل).
2. سجل التدقيق بيسلسل بالهاش وبيكشف أول سطر اتلاعب فيه.
3. التمويه بيخفي رقم قومي مصري ورقم تليفون ويسجّل كل تمويه.
4. الدور اللي مش ليه صلاحية بيترفض باسم الصلاحية الناقصة.

الأرقام في التست صناعية بالشكل بس (مفيش بيانات عميل).
"""

from __future__ import annotations

import os
import socket
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from omni.audit.log import AuditLog
from omni.security import pii
from omni.security.rbac import AccessControl, AccessDeniedError, Permission, Principal, Role

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

#: رقم قومي صناعي بالشكل المصري (١٤ رقم) ورقم تليفون محمول صناعي.
SYNTHETIC_ID = "29807150101234"
SYNTHETIC_PHONE = "01012345678"


def test_the_audit_log_links_every_entry_and_names_the_first_broken_one(
    tmp_path: Path,
) -> None:
    log = AuditLog(tmp_path / "audit.jsonl")
    first = log.append(actor="مراجع", action="open", target="مشروع-١")
    second = log.append(actor="مراجع", action="export", target="تقرير.pdf")

    assert second.previous_hash == first.event_hash, "السطر التاني مش مربوط بالأول"
    assert log.verify() == (True, None)
    assert log.head() == second.event_hash

    lines = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    tampered = lines[0].replace('"open"', '"closed"')
    (tmp_path / "audit.jsonl").write_text("\n".join([tampered, lines[1]]) + "\n", encoding="utf-8")

    assert AuditLog(tmp_path / "audit.jsonl").verify() == (False, 1), (
        "السطر اللي اتغيّر لازم يتقال رقمه"
    )


def test_masking_hides_the_national_id_and_the_phone_and_records_each_one() -> None:
    text = f"رقم البطاقة {SYNTHETIC_ID} والتليفون {SYNTHETIC_PHONE}"

    result = pii.mask(text)

    assert SYNTHETIC_ID not in result.masked
    assert SYNTHETIC_PHONE not in result.masked
    # آخر ٤ أرقام بتفضل مقروءة عشان المراجع يعرف يتكلم عن القيمة
    assert result.masked.endswith("5678")
    counts = dict(result.record.counts)
    assert counts.get("eg_national_id") == 1
    assert counts.get("eg_phone") == 1
    assert len(result.findings) == 2


def test_a_viewer_reads_and_is_refused_a_write_by_name() -> None:
    control = AccessControl.built_in()
    viewer = Principal(user_id="u-1", roles=(Role.VIEWER,))

    assert control.allows(viewer, Permission.DATASET_READ) is True
    with pytest.raises(AccessDeniedError) as refusal:
        control.require(viewer, Permission.DATASET_WRITE)
    assert "dataset.write" in str(refusal.value)


def test_the_desktop_draws_a_dataset_with_the_network_cut_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """المسار الحقيقي للبرنامج: نافذة، جدول، كتالوج — والشبكة مرفوضة من أول socket."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app, main_window  # noqa: PLC0415 - Qt بعد الـimportorskip
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - Qt بعد الـimportorskip

    application = create_app([])

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("الشبكة مقطوعة في التست ده")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)

    # الضابط: القطع حقيقي، مش patch بلا أثر. لو ده عدّى يبقى التست بيقيس حاجة تانية.
    with pytest.raises(OSError, match="الشبكة مقطوعة"):
        socket.socket()
    with pytest.raises(OSError, match="الشبكة مقطوعة"):
        socket.getaddrinfo("example.com", 443)

    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", "خطأ تسجيل"],
            "amount": [1200.5, -350.0],
        }
    )
    connection = duckdb.connect()
    try:
        connection.register("src", frame)
        window = main_window(DuckTableModel(connection, "src"), dataset_label="مجموعة صناعية")
        assert window.grid.model().rowCount() == 2
        assert window.catalog.topLevelItemCount() == 1
        assert window.cell_label.text() != ""
        window.close()
    finally:
        connection.close()
        application.quit()
