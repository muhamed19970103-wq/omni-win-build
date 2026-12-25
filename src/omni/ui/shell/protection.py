"""سطر الحماية في شريط الحالة، مقروء من حالة المشروع الحقيقية.

القاعدة: السطر مايقولش حاجة عن حالة مش معروفة. الملف اللي بيتفتح لو جوه مجلد
مشروع تخزين (فيه `manifest.json` و`keys/`) → السطر بيوصف المشروع ده من بيانه
ومن مكان مفتاحه الفعلي. ولو الملف عادي أو المفتاح مش في مكان معروف → السطر فاضي.

القراءة هنا **مابتلمسش** المشروع: مفيش `Project.open`، فمفيش ترحيل ولا إصلاح
ولا كتابة في الـjournal بسبب فتح ملف بيانات.
"""

from __future__ import annotations

import json
from pathlib import Path

from omni.storage.keyprotect import (
    NOTE_HEADLINE_AR_PLAIN,
    SCHEME_PASSPHRASE,
    protection_headline_ar,
)
from omni.storage.project import profile_entry_path, profile_key_scheme

#: الملفات اللي بتخلّي المجلد مشروع تخزين.
MANIFEST_NAME = "manifest.json"


def project_root_for(source: Path) -> Path | None:
    """أقرب مجلد فوق الملف ده فيه مشروع تخزين، أو None."""
    folder = Path(source).resolve().parent
    for candidate in (folder, *folder.parents):
        manifest = candidate / MANIFEST_NAME
        if not manifest.is_file():
            continue
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        # ملف اسمه manifest.json مش كفاية: لازم يبقى بيان مشروع فعلاً.
        if isinstance(payload, dict) and "project_id" in payload and "format_version" in payload:
            return candidate
    return None


def protection_headline_for(source: Path | None) -> str:  # noqa: PLR0911 - كل خروج بيقول حالة مختلفة
    """سطر واحد عن حماية المشروع اللي الملف جواه، أو نص فاضي."""
    if source is None:
        return ""
    root = project_root_for(Path(source))
    if root is None:
        return ""
    try:
        manifest = json.loads((root / MANIFEST_NAME).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    encryption = manifest.get("encryption", {})
    if not encryption.get("enabled"):
        return NOTE_HEADLINE_AR_PLAIN
    project_id = str(manifest.get("project_id", ""))
    keyfile = root / "keys" / "project.key"
    if keyfile.exists():
        return protection_headline_ar(
            {"scheme": str(encryption.get("key_protection", ""))}, "project"
        )
    if project_id and profile_key_scheme(project_id) is not None:
        return protection_headline_ar(
            {"scheme": str(encryption.get("key_protection", ""))}, "profile"
        )
    # مشفّر ومفتاحه مش في مكان معروف: منقولش حاجة عن حالة مش إحنا عارفينها.
    return ""


def passphrase_offer_for(source: Path | None) -> Path | None:
    """DF-277: جذر المشروع اللي محتاج خطوة «احمي بعبارة»، أو None.

    الخطوة بتتعرض لما يكون الملف جوه مشروع مشفّر ومفتاحه موجود فعلًا (في البروفايل
    أو جنب الداتا) ولسه **مش** ملفوف بعبارة. مشروع مش مشفّر مالوش مفتاح يتلفّ،
    والمشروع اللي مفتاحه ضايع مالوش حاجة نحميها — الاتنين بيرجّعوا None.
    """
    if source is None:
        return None
    root = project_root_for(Path(source))
    if root is None:
        return None
    try:
        manifest = json.loads((root / MANIFEST_NAME).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    encryption = manifest.get("encryption", {})
    if not encryption.get("enabled"):
        return None
    project_id = str(manifest.get("project_id", ""))
    if not project_id:
        return None
    if profile_key_scheme(project_id) == SCHEME_PASSPHRASE:
        return None
    if not profile_entry_path(project_id).exists() and not (root / "keys" / "project.key").exists():
        return None
    return root
