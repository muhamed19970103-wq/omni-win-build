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
from typing import Final

from omni.analysis.content_kind import ContentKind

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
)

#: اسم النوع كما يظهر لمحمد.
KIND_LABELS: Final[dict[ContentKind, str]] = {
    "accounting": "محاسبي",
    "engineering": "هندسي",
    "text": "نص",
    "text_numbers": "نص وأرقام",
    "unsure": "مش متأكد",
}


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
        return f"الملف ده: {KIND_LABELS[self.kind]}"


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


def layout_for(kind: ContentKind) -> TabLayout:
    """ترتيب التابات لنوع ملف."""
    primary, default = _PRIMARY[kind]
    order = tuple(dict.fromkeys((*primary, *TABS)))
    return TabLayout(kind=kind, order=order, primary=tuple(primary), default=default)


def layout_for_choice(kind: ContentKind | None) -> TabLayout:
    """نوع اختاره محمد بضغطة، أو «مش متأكد» لو مفيش اختيار."""
    return layout_for(kind or "unsure")


#: اسم الزرار اللي بيفتح كل التابات — ظاهر في كل الأنواع.
ALL_TABS_LABEL: Final = "كل التابات"


#: صفحات الشريط العلوي الظاهرة — دي اللي محمد بيشوفها قبل أي قائمة.
RIBBON_PAGES: Final = ("home", "data", "analysis", "review", "reports")

#: عناصر القائمة الجانبية، بنفس ترتيبها الحالي.
NAV_KEYS: Final = ("home", "dashboards", "data", "import", "quality", "tax", "reviewers")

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
    "accounting": ("home", "tax", "quality", "data", "import", "dashboards", "reviewers"),
    "engineering": ("home", "data", "quality", "import", "dashboards", "tax", "reviewers"),
    "text": ("home", "data", "import", "quality", "dashboards", "tax", "reviewers"),
    "text_numbers": ("home", "data", "quality", "tax", "import", "dashboards", "reviewers"),
    "unsure": NAV_KEYS,
}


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
