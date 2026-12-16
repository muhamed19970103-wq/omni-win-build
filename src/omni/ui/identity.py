"""The person at the bottom of the side bar: read from the licence, never typed in.

The card used to carry one person's name and job written into the catalog, so
every copy sold would open showing him as the one signed in (DF-186). The name
belongs to whoever the licence is issued to: the licence already carries
``holder`` and ``edition``, and a copy with no licence shows a neutral «مستخدم»
rather than somebody's name.
"""

from __future__ import annotations

from omni.branding.catalog import t
from omni.commercial import active

__all__ = ["initials_of", "user_card"]

#: How many letters the avatar shows. The design draws two.
_INITIALS = 2


def initials_of(name: str) -> str:
    """The letters the avatar shows, taken from the name itself.

    Two words give two letters separated by a dot, the way the design spells it
    («م.ش»); one word gives its first letter; nothing gives the neutral mark.
    """
    words = [word for word in str(name).split() if word]
    if not words:
        return t("shell.sidebar.user_initials_guest")
    return ".".join(word[0] for word in words[:_INITIALS])


def user_card() -> tuple[str, str, str]:
    """``(initials, name, role)`` for the side bar's footer.

    A licence holder is the name. With no licence the card says «مستخدم» and
    «حساب محلي», which is true of any copy and names nobody.
    """
    status = active.current()
    holder = str(getattr(status, "holder", "") or "").strip()
    edition = str(getattr(status, "edition", "") or "").strip()
    if not holder:
        return (
            t("shell.sidebar.user_initials_guest"),
            t("shell.sidebar.user_name_guest"),
            edition or t("shell.sidebar.user_role_guest"),
        )
    return (
        initials_of(holder),
        holder,
        edition or t("shell.sidebar.user_role_licensed"),
    )
