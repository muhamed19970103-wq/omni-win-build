"""خط التقرير بيتحط مع البرنامج، وبيتثبّت على جهاز المستخدم قبل أول تقرير.

التقرير بيطلب «Noto Naskh Arabic» (word.py)، والخط ده مش موجود على ويندوز
أصلًا ومش كان متحطوط مع البرنامج، فالمستند اللي بيوصل للعميل بيتطبع بخط تاني
غير اللي التقديرات والحسابات اتعملت عليه (DF-130). الحل: الخط نفسه بيتشحن
جوّه البناء، وبيتنسخ لمجلد خطوط المستخدم قبل ما يتولّد أي تقرير.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

__all__ = ["FONT_FILE", "bundled_font", "install_report_font"]

#: اسم ملف الخط المتحطوط مع البرنامج.
FONT_FILE = "NotoNaskhArabic-Regular.ttf"


def bundled_font() -> Path:
    """مكان الخط جوّه الحزمة (أو جوّه الشجرة وقت التطوير)."""
    return Path(__file__).with_name("fonts") / FONT_FILE


def _is_windows() -> bool:
    """هل إحنا على ويندوز؟ (دالة، عشان الفحص النوعي ميشوفهاش ثابتة على لينكس)."""
    return sys.platform.startswith("win")


def _is_linux() -> bool:
    """هل إحنا على لينكس؟ (نفس السبب)."""
    return sys.platform.startswith("linux")


def _user_font_dir() -> Path:
    """مجلد خطوط المستخدم: من غير صلاحيات مدير على ويندوز، ومن غير root على لينكس."""
    if _is_windows():
        base = Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Fonts"
    else:
        base = Path.home() / ".local" / "share" / "fonts"
    return base


def _register_windows(path: Path) -> None:
    """ويندوز مابيقراش خط من مجلد المستخدم غير لما يتكتب في الريجستري."""
    if not _is_windows():
        return
    try:  # pragma: no cover - ويندوز بس
        winreg = __import__("winreg")

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows NT\CurrentVersion\Fonts",
            0,
            winreg.KEY_SET_VALUE,
        )
        with key:
            winreg.SetValueEx(key, "Noto Naskh Arabic (TrueType)", 0, winreg.REG_SZ, str(path))
    except OSError:
        # مش قاتل: الخط موجود على القرص، والبرنامج بيقول للمستخدم لو لسه
        # مش شايفه. الفشل هنا مايوقفش تقرير.
        return


def _refresh_cache(directory: Path) -> None:
    """لينكس بيكاش الخطوط، فلازم يتقاله إن فيه ملف جديد."""
    if not _is_linux():
        return
    try:  # pragma: no cover - بيتنفّذ على جهاز فيه fc-cache
        cache_tool = shutil.which("fc-cache") or "fc-cache"
        subprocess.run(  # noqa: S603 - الأمر ثابت ومفيش مدخلات من المستخدم
            [cache_tool, "-f", str(directory)],
            check=False,
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return


def install_report_font(target_dir: Path | None = None) -> Path:
    """ينسخ الخط لمجلد خطوط المستخدم ويرجّع مكانه. تكرار النداء آمن."""
    source = bundled_font()
    if not source.is_file():
        raise FileNotFoundError(
            f"خط التقرير مش متحطوط مع البرنامج: {source}. التقرير بيطلبه باسمه،"
            " ومن غير الملف ده هيطلع على جهاز المستخدم بخط تاني."
        )
    directory = Path(target_dir) if target_dir is not None else _user_font_dir()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / FONT_FILE
    same = target.is_file() and target.stat().st_size == source.stat().st_size
    if not same:
        shutil.copyfile(source, target)
    _register_windows(target)
    _refresh_cache(directory)
    return target
