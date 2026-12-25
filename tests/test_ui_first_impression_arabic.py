"""أول انطباع عربي: اسم واحد للمنتج، واسم المستخدم من الترخيص، وعدّ بصيغته.

أربعة عيوب من عدسة العربي (DF-186 · DF-187 · DF-190 · DF-192)، وكل واحد ليه
تست باسمه: العميل اللي بيفتح البرنامج أول مرة بيقرا الشريط الجانبي وسطر الحصيلة
وشرايح المشروع، ومش لازم يشوف اسم محمد مكتوب عليه، ولا اسمين لمنتج واحد، ولا
«3 صف».
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.branding.catalog import available_keys, load_catalog, t
from omni.branding.counts import count_of
from omni.commercial import active
from omni.commercial.activation import LicenceStatus
from omni.ui.app import create_app
from omni.ui.identity import initials_of, user_card

#: الاسم اللي كان مطبوعًا في الكتالوج وفي الشريط الجانبي (DF-186).
OWNER_NAME = "محمد حسين شيديد"
OWNER_ROLE = "محاسب قانوني"

#: الاسم التاني اللي كان المنتج بيتنادى بيه (DF-187).
SECOND_NAME = "المحلل الاحترافي"


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture(autouse=True)
def _no_licence(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """كل تست بيبدأ من غير ترخيص، واللي عايز ترخيص بيثبّته بنفسه."""
    monkeypatch.setattr(active, "_current", None)


# --------------------------------------------------------------- DF-186


def test_the_sidebar_names_the_licence_holder_and_nobody_else() -> None:
    """الترخيص بيقول اسم مين، فالشريط بيكتبه هو — مش اسمًا مكتوب في الكود."""
    active.install(
        LicenceStatus(state="valid", message_ar="سارية", holder="أحمد فتحي", edition="مكتب محاسبة")
    )
    assert user_card() == ("أ.ف", "أحمد فتحي", "مكتب محاسبة")


def test_a_copy_without_a_licence_names_nobody() -> None:
    """نسخة مفيهاش ترخيص: «مستخدم» و«حساب محلي»، ومفيش اسم شخص."""
    assert user_card() == (
        t("shell.sidebar.user_initials_guest"),
        t("shell.sidebar.user_name_guest"),
        t("shell.sidebar.user_role_guest"),
    )


def test_the_sidebar_widget_shows_the_neutral_card() -> None:
    """الشريط نفسه: النص اللي بيتعرض مش فيه اسم صاحب البرنامج ولا وظيفته."""
    from omni.ui.shell.b_shell import SideNav  # noqa: PLC0415 - inside the test on purpose

    nav = SideNav(None)
    shown = (nav.avatar.text(), nav.user.text(), nav.user_role.text())
    assert OWNER_NAME not in " ".join(shown)
    assert OWNER_ROLE not in " ".join(shown)
    assert nav.user.text() == t("shell.sidebar.user_name_guest")


def test_no_person_is_written_into_the_catalog_or_the_widgets() -> None:
    """الاسم والوظيفة مش في الكتالوج ولا في ويدجت الشل: مكانهم الترخيص بس."""
    from pathlib import Path  # noqa: PLC0415 - inside the test on purpose

    catalog = "\n".join(text for text in load_catalog("ar").values() if isinstance(text, str))
    assert OWNER_NAME not in catalog
    assert OWNER_ROLE not in catalog
    root = Path(__file__).resolve().parents[1] / "src" / "omni"
    for path in [*root.rglob("*.py"), *root.rglob("*.json")]:
        text = path.read_text(encoding="utf-8")
        assert OWNER_NAME not in text, f"{path.relative_to(root)} فيه اسم صاحب البرنامج"


def test_initials_come_from_the_name_two_letters_at_most() -> None:
    """الحرفان اللي في الأفاتار من الاسم نفسه، والاسم الفاضي بياخد العلامة المحايدة."""
    assert initials_of("محمد حسين شعيد") == "م.ح"
    assert initials_of("Ahmed Fathy") == "A.F"
    assert initials_of("   ") == t("shell.sidebar.user_initials_guest")


# --------------------------------------------------------------- DF-187


def test_the_product_has_one_name() -> None:
    """اسم المنتج OmniAnalyzer في الكتالوج والترحيب، ومفيش اسم تاني في الكتالوج."""
    assert t("shell.home.product_name") == "OmniAnalyzer"
    assert t("shell.onboarding.welcome_title").endswith("OmniAnalyzer")
    assert SECOND_NAME not in "\n".join(load_catalog("ar").values())
    assert SECOND_NAME not in "\n".join(load_catalog("en").values())


def test_no_source_file_still_carries_the_second_name() -> None:
    """الاسم التاني مابقاش في الكود ولا في عناوين الوثائق (DF-187)."""
    root = Path(__file__).resolve().parents[1]
    checked = [root / "src", root / "README-BUILD.md", root / "docs" / "feature-sheet.md"]
    offenders = []
    for target in checked:
        paths = target.rglob("*") if target.is_dir() else [target]
        for path in paths:
            if path.is_dir() or "__pycache__" in path.parts:
                continue
            if path.suffix not in {".py", ".md", ".json", ".txt", ".nsi", ".ps1"}:
                continue
            if path.name == "OPEN-DEFECTS.md":
                continue  # السجل بيسمّي العيب نفسه
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if SECOND_NAME in text:
                offenders.append(str(path.relative_to(root)))
    assert not offenders, offenders


def test_the_home_screen_title_is_the_product_name() -> None:
    """الشاشة الرئيسية بتكتب اسم المنتج زي شريط العنوان، مش اسم تاني."""
    from omni.ui.shell.home import HomeScreen  # noqa: PLC0415 - inside the test on purpose

    home = HomeScreen("دفتر أستاذ تجريبي", "light", None)
    assert home.title.text() == "OmniAnalyzer"


# --------------------------------------------------------------- DF-190


# --------------------------------------------------------------- DF-196


def test_the_unread_counter_names_what_it_counts() -> None:
    """«3 غير مقروء» كلمة مكسورة؛ العدّاد لازم يقول الاسم بصيغته: تنبيه/تنبيهان/تنبيهات."""
    assert count_of(1, "shell.notifications.unread", latin=True) == "تنبيه واحد غير مقروء"
    assert count_of(2, "shell.notifications.unread", latin=True) == "تنبيهان غير مقروءين"
    assert count_of(3, "shell.notifications.unread", latin=True) == "3 تنبيهات غير مقروءة"
    assert count_of(11, "shell.notifications.unread", latin=True) == "11 تنبيهًا غير مقروءًا"


def test_the_notifications_header_shows_that_phrase_not_a_bare_adjective() -> None:
    """نفس الجملة على الويدجت اللي المستخدم بيشوفها."""
    from omni.ui.shell.notifications import NotificationCenter  # noqa: PLC0415 - Qt widget

    centre = NotificationCenter()
    centre.push("sales.xlsx اتقرا")
    centre.push("3 تحذيرات")
    centre.push("الحزمة اتحدثت")
    shown = centre.counter.text()
    assert shown == "3 تنبيهات غير مقروءة", shown


def test_the_analysis_summary_counts_in_their_own_form() -> None:
    """سطر الحصيلة: «3 صفوف» و«عمودين» و«11 صفًا»، مش «3 صفًا» ولا «2 عمود»."""
    assert (
        t(
            "shell.analysis.summary",
            rows=count_of(3, "shell.analysis.noun.rows", latin=True),
            columns=count_of(2, "shell.analysis.noun.columns", latin=True),
            duplicates=t("shell.analysis.duplicates.none"),
        )
        == "3 صفوف · عمودين · مفيش صفوف مكررة"
    )
    assert count_of(11, "shell.analysis.noun.rows", latin=True) == "11 صفًا"
    assert count_of(1, "shell.analysis.noun.rows", latin=True) == "صف واحد"


def test_the_analysis_screen_prints_that_summary_for_a_real_frame() -> None:
    """الشاشة على إطار حقيقي: 3 صفوف وعمودين ومفيش مكرر."""
    import duckdb  # noqa: PLC0415 - inside the test on purpose

    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - inside the test on purpose

    frame = (
        duckdb.connect()
        .execute("select 1 as a, 'x' as b union all select 2, 'x' union all select 3, 'y'")
        .pl()
    )
    screen = AnalysisScreen(None, "light", None)
    screen.set_frame(frame)
    # السطر بقى فيه حكم الفلوس كمان (0.1.17): الجدول ده مفيهوش عمود مبلغ،
    # والسطر بيقوله بدل ما يسكت — والشرط القديم كان بيثبت السطر قبل الإضافة.
    # السطر بقى تلات حقائق (قرار الوالد، ٢٥ ديسمبر ٢٠٢٦): الصفوف، الأعمدة،
    # وأهم رقم. «مفيش صفوف مكررة» مكانها تفاصيل الشاشة مش السطر.
    assert screen.summary() == (
        "3 صفوف · عمودين · مفيش عمود مبلغ في الجدول، فمفيش تحليل فلوس."
    )


# --------------------------------------------------------------- DF-192


def test_the_project_chips_count_in_their_own_form() -> None:
    """شرائح شريط المشروع: «3 صفوف» و«5 أعمدة»، مش «3 صف» و«5 عمود»."""
    assert count_of(3, "shell.project.rows", latin=True) == "3 صفوف"
    assert count_of(5, "shell.project.columns", latin=True) == "5 أعمدة"
    assert count_of(2, "shell.project.rows", latin=True) == "صفّان"
    assert count_of(1, "shell.project.columns", latin=True) == "عمود واحد"
    assert count_of(11, "shell.project.rows", latin=True) == "11 صفًا"


def test_a_big_count_keeps_its_thousands_separator() -> None:
    """عدّاد كبير على الشاشة بيفضل بفاصل الآلاف: «1,234,567 صفًا»."""
    assert count_of(1_234_567, "shell.project.rows", latin=True, group=True) == "1,234,567 صفًا"
    assert count_of(1_234, "shell.project.rows", latin=True) == "1234 صفًا"


def test_the_keys_the_screens_ask_for_all_exist() -> None:
    """كل مفتاح بيطلبه الكود موجود في الكتالوجين، ومفيش مفتاح عدّ ناقص صيغة."""
    keys = available_keys("ar")
    for key in (
        "shell.analysis.summary",
        "shell.analysis.duplicates.none",
        "shell.sidebar.user_name_guest",
        "shell.home.product_name",
        "shell.onboarding.welcome_title",
    ):
        assert key in keys
    for stem in (
        "shell.analysis.noun.rows",
        "shell.analysis.noun.columns",
        "shell.analysis.noun.duplicates",
        "shell.project.rows",
        "shell.project.columns",
    ):
        for form in ("one", "two", "few", "many"):
            assert f"{stem}.{form}" in keys, f"{stem}.{form} ناقص"
