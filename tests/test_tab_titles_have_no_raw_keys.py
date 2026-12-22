"""«كل التابات» بتكتب عنوان عربي لكل تاب — مش مفتاح الكود.

`pdf_excel` ظهر في القايمة بالإنجليزي على شاشة عربية، لأن التاب كان في `TABS`
ومش في `_TAB_TITLES`، والقايمة بتقع على المفتاح الخام لما العنوان يغيب.
"""

from __future__ import annotations

import re

from omni.ui.shell.controller import _TAB_TITLES
from omni.ui.shell.tab_policy import TABS

# أسماء مسموحة في عنوان عربي: صيغة الملف.
ALLOWED = re.compile(r"PDF")
LATIN = re.compile(r"[A-Za-z]")


def test_every_tab_has_an_arabic_title() -> None:
    """كل تاب في `TABS` له عنوان، والعنوان مش مفتاح كود."""
    titles = dict(_TAB_TITLES)
    missing = [tab for tab in TABS if tab not in titles]
    assert not missing, f"تابات من غير عنوان: {missing}"
    for tab, title in titles.items():
        assert "_" not in title, (tab, title)
        assert not LATIN.search(ALLOWED.sub("", title)), (tab, title)


def test_no_title_is_repeated() -> None:
    """عنوانين متطابقين في نفس القايمة بيخلّي المستخدم مش عارف يختار."""
    titles = [title for _tab, title in _TAB_TITLES]
    assert len(titles) == len(set(titles)), titles
