"""سياسة التابات حسب نوع الملف — الملف هو اللي يرتّب الشاشات (DF-1xx).

القاعدة اللي بتحكم الملف ده: **مفيش تاب بيتشال**. التصنيف بيغيّر **الترتيب**،
و**التابات الأساسية** اللي بتظهر بعنوان كامل، و**التاب اللي بيفتح** بعد
الاستيراد. الباقي بيتلم في «المزيد» في نفس الشريط، وزرار «كل التابات» ظاهر
**دايمًا** في آخر الشريط — في كل نوع، مش في حالة «مش متأكد» بس.

الملف كمان بيقول اسم النوع اللي بيتعرض لمحمد جنب شريط الملف («الملف ده:
محاسبي») وعليه ضغطة تفتح الاختيار — عشان يعرف مين رتّب الشاشات وإزاي يرجّعها.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from omni.analysis.content_kind import ContentKind
from omni.branding.catalog import t

#: «PDF → إكسل» لسه مش موثوق على ملفات المستخدمين: التاب والأمر والقايمة
#: الجانبية بيظهروا بس لما الفلاج ده يبقى True. الكود والخدمة والتستات موجودين.
PDF_TO_EXCEL_ENABLED: Final = True

#: كل التابات، بالترتيب الافتراضي النهاردة.
TABS: Final = (
    "dashboards",
    "analysis",
    "review",
    "assurance",
    "bank",
    "cross_source",
    "reviewers",
    "month_end",
    "tax",
    "pdf_excel",
)

#: علاقة التاب بالملف المفتوح — الخريطة اللي بتحدد مصير كل تاب:
#: ``file`` التاب بيشتغل على الملف (من غيره بيقول «افتح ملف»)،
#: ``feed`` خطوة بتغذّي الملف (بتستورد أو تستكمل بياناته، وبتشتغل من غيره)،
#: ``tool`` أداة مش على الملف خالص — مكانها «أدوات».
TabNeed = Literal["file", "feed", "tool"]

#: الخريطة نفسها: تسعة تابات، كل واحد ليه منطقة واحدة بس.
TAB_NEEDS: Final[dict[str, TabNeed]] = {
    # بتقرا من الجدول المفتوح
    "dashboards": "file",
    "analysis": "file",
    "review": "file",
    "assurance": "file",
    "tax": "file",
    # خطوة بتغذّي الملف: كشف البنك بيتستورد، والمقارنة بتضيف مصدر،
    # والإقفال الشهري بيكمّل بيانات الشهر.
    "cross_source": "feed",
    "bank": "feed",
    "month_end": "feed",
    # مش على الملف: دليل المراجعين، و«PDF → إكسل» بياخد ملفه من نفسه.
    "reviewers": "tool",
    "pdf_excel": "tool",
}

#: اسم كل منطقة كما يظهر في «كل التابات».
ZONE_KEYS: Final[dict[TabNeed, str]] = {
    "file": "shell.tab_policy.zone.file",
    "feed": "shell.tab_policy.zone.feed",
    "tool": "shell.tab_policy.zone.tool",
}

#: ترتيب المناطق في القائمة.
ZONE_ORDER: Final[tuple[TabNeed, ...]] = ("file", "feed", "tool")

#: اسم النوع كما يظهر لمحمد.
KIND_KEYS: Final[dict[ContentKind, str]] = {
    "accounting": "shell.tab_policy.kind.accounting",
    "engineering": "shell.tab_policy.kind.engineering",
    "text": "shell.tab_policy.kind.text",
    "text_numbers": "shell.tab_policy.kind.text_numbers",
    "unsure": "shell.tab_policy.kind.unsure",
}


def content_kind_label(kind: ContentKind) -> str:
    """اسم النوع كما يظهر لمحمد، من الكتالوج."""
    return t(KIND_KEYS[kind])


def zone_label(zone: TabNeed) -> str:
    """اسم المنطقة كما يظهر في «كل التابات»، من الكتالوج."""
    return t(ZONE_KEYS[zone])


@dataclass(frozen=True, slots=True)
class TabLayout:
    """ترتيب التابات لنوع واحد: الأساسية، والباقي، والافتراضي."""

    kind: ContentKind
    order: tuple[str, ...]
    primary: tuple[str, ...]
    default: str

    @property
    def parked(self) -> tuple[str, ...]:
        """التابات اللي بتلم في «المزيد» — موجودة ومفتوحة، بس مش أساسية."""
        return tuple(tab for tab in self.order if tab not in self.primary)

    @property
    def reachable(self) -> tuple[str, ...]:
        """كل تاب ممكن توصل له من الشريط أو من «المزيد» — لازم يبقوا التسعة."""
        return tuple(dict.fromkeys((*self.primary, *self.parked)))

    @property
    def chip(self) -> str:
        """نص الشيب اللي بيتعرض جنب شريط الملف."""
        return t("shell.tab_policy.chip", kind=content_kind_label(self.kind))


#: لكل نوع: التابات الأساسية بالترتيب، والتاب اللي بيفتح.
_PRIMARY: Final[dict[ContentKind, tuple[tuple[str, ...], str]]] = {
    # ورقة حسابات: المراجعة أولًا، وبعدها التحليل والضرائب.
    "accounting": (("review", "analysis", "tax"), "review"),
    # ورقة قياس فني: التحليل واللوحات والفحص.
    "engineering": (("analysis", "dashboards", "assurance"), "analysis"),
    # كلام بس: التحليل والفحص.
    "text": (("analysis", "assurance"), "analysis"),
    # نص وأرقام: التحليل والمراجعة واللوحات.
    "text_numbers": (("analysis", "review", "dashboards"), "analysis"),
    # مش متأكد: زي النهاردة بالحرف — كل التابات أساسية.
    "unsure": (TABS, "analysis"),
}


#: نوع المستند المحاسبي بيفتح على تاب التحليل بتاعه: الملف هو اللي بيقول هو
#: إيه، والتحليل بيقع على الجدول المستورد نفسه. التصنيف بيغيّر التاب اللي
#: بيفتح وترتيبه — ومش بيشيل تاب، ومش بيتقال على نوع مش متأكد.
DOCUMENT_TABS: Final[dict[str, str]] = {
    "trial_balance": "month_end",
    "bank_statement": "bank",
    # الخمسة التانية تحليلها في شاشة «التحليل»: كارت النوع فوق الجدول.
    "invoice": "analysis",
    "expenses": "analysis",
    "revenues": "analysis",
    "line_items": "analysis",
    "contract": "analysis",
}


def document_tab_for(kind: str | None) -> str | None:
    """تاب التحليل اللي نوع المستند ده بيفتح عليه، أو None لو مفيش تاب مخصص."""
    return DOCUMENT_TABS.get(str(kind or ""))


def layout_for(kind: ContentKind) -> TabLayout:
    """ترتيب التابات لنوع ملف."""
    primary, default = _PRIMARY[kind]
    order = tuple(dict.fromkeys((*primary, *TABS)))
    return TabLayout(kind=kind, order=order, primary=tuple(primary), default=default)


def layout_for_choice(kind: ContentKind | None) -> TabLayout:
    """نوع اختاره محمد بضغطة، أو «مش متأكد» لو مفيش اختيار."""
    return layout_for(kind or "unsure")


def all_tabs_label() -> str:
    """اسم الزرار اللي بيفتح كل التابات — ظاهر في كل الأنواع."""
    return t("shell.tab_policy.all_tabs")


#: صفحات الشريط العلوي الظاهرة — دي اللي محمد بيشوفها قبل أي قائمة.
RIBBON_PAGES: Final = ("home", "data", "analysis", "review", "reports")

#: عناصر القائمة الجانبية، بنفس ترتيبها الحالي.
NAV_KEYS: Final = (
    "home",
    "dashboards",
    "data",
    "import",
    "quality",
    "tax",
    "reviewers",
    "pdf_excel",
)

#: ترتيب الصفحات الظاهرة لكل نوع: الملف بيقدّم الشاشة اللي بتخدمه.
_PAGE_ORDER: Final[dict[ContentKind, tuple[str, ...]]] = {
    # ورقة حسابات: المراجعة والتقارير قبل التحليل.
    "accounting": ("review", "data", "reports", "analysis", "home"),
    # ورقة قياس: التحليل والبيانات أولًا.
    "engineering": ("analysis", "data", "home", "review", "reports"),
    # كلام: التحليل وبعده البيانات.
    "text": ("analysis", "data", "home", "review", "reports"),
    # نص وأرقام: التحليل والمراجعة.
    "text_numbers": ("analysis", "review", "data", "reports", "home"),
    # مش متأكد: زي النهاردة.
    "unsure": RIBBON_PAGES,
}

#: ترتيب القائمة الجانبية لكل نوع.
_NAV_ORDER: Final[dict[ContentKind, tuple[str, ...]]] = {
    "accounting": (
        "home",
        "tax",
        "quality",
        "data",
        "import",
        "dashboards",
        "reviewers",
        "pdf_excel",
    ),
    "engineering": (
        "home",
        "data",
        "quality",
        "import",
        "dashboards",
        "tax",
        "reviewers",
        "pdf_excel",
    ),
    "text": (
        "home",
        "data",
        "import",
        "quality",
        "dashboards",
        "tax",
        "reviewers",
        "pdf_excel",
    ),
    "text_numbers": (
        "home",
        "data",
        "quality",
        "tax",
        "import",
        "dashboards",
        "reviewers",
        "pdf_excel",
    ),
    "unsure": NAV_KEYS,
}


def visible_tabs(tabs: tuple[str, ...] = TABS) -> tuple[str, ...]:
    """التابات اللي بتظهر للمستخدم: الميزة المقفولة بتتشال من الشريط."""
    if PDF_TO_EXCEL_ENABLED:
        return tabs
    return tuple(tab for tab in tabs if tab != "pdf_excel")


def zone_for(tab: str) -> TabNeed:
    """منطقة التاب: على الملف، ولا خطوة بتغذّيه، ولا أداة مستقلة."""
    return TAB_NEEDS[tab]


def tabs_by_zone(order: tuple[str, ...]) -> dict[TabNeed, tuple[str, ...]]:
    """التابات مقسومة على المناطق، بترتيب النوع اللي جاي من ``order``."""
    grouped: dict[TabNeed, list[str]] = {zone: [] for zone in ZONE_ORDER}
    for tab in order:
        grouped[TAB_NEEDS[tab]].append(tab)
    return {zone: tuple(tabs) for zone, tabs in grouped.items()}


def zone_problems() -> list[str]:
    """كل تاب من التسعة له منطقة، ومفيش تاب في الخريطة مش من التابات."""
    problems = [f"tab:{tab}" for tab in TABS if tab not in TAB_NEEDS]
    problems += [f"extra:{tab}" for tab in TAB_NEEDS if tab not in TABS]
    return problems


def page_order(kind: ContentKind) -> tuple[str, ...]:
    """ترتيب صفحات الشريط الظاهرة لنوع ملف."""
    return _PAGE_ORDER[kind]


def nav_order(kind: ContentKind) -> tuple[str, ...]:
    """ترتيب عناصر القائمة الجانبية لنوع ملف."""
    return _NAV_ORDER[kind]


def orders_are_permutations() -> list[str]:
    """يتأكد إن كل ترتيب هو نفسه المجموعة بترتيب مختلف — مفيش عنصر بيضيع."""
    problems: list[str] = []
    for kind, order in _PAGE_ORDER.items():
        if sorted(order) != sorted(RIBBON_PAGES):
            problems.append(f"pages:{kind}")
    for kind, order in _NAV_ORDER.items():
        if sorted(order) != sorted(NAV_KEYS):
            problems.append(f"nav:{kind}")
    return problems


#: الافتراضي جوه كل تاب لكل نوع: إيه اللي يتقدّم، وإيه اللي يتقاس بيه.
_DEFAULTS: Final[dict[ContentKind, dict[str, tuple[str, ...]]]] = {
    # ورقة حسابات: المبالغ أولًا، والبعد هو الحساب.
    "accounting": {"priority": ("money", "numeric", "date", "text")},
    # ورقة قياس: الأرقام والوحدات أولًا، والبعد هو المادة/المواصفة.
    "engineering": {"priority": ("numeric", "money", "text", "date")},
    # كلام: النص أولًا.
    "text": {"priority": ("text", "date", "numeric", "money")},
    # نص وأرقام: النص والأرقام مع بعض.
    "text_numbers": {"priority": ("text", "numeric", "money", "date")},
    # مش متأكد: ترتيب الأعمدة زي ما هي.
    "unsure": {},
}


def defaults_for(kind: ContentKind) -> dict[str, tuple[str, ...]]:
    """الافتراضي جوه التابات لنوع ملف: أي نوع عمود يتقدّم."""
    return _DEFAULTS[kind]
