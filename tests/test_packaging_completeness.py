"""الـspec لازم يحمل كل حاجة البرنامج بيوصلها وقت التشغيل.

النسخة المثبَّتة بتختلف عن الشجرة في حاجة واحدة: PyInstaller بيدخل اللي بيشوفه
في الاستيراد الساكن بس. أي موديول بيتحل بالاسم، أو أي ملف بيتقرا من جوه الحزمة،
مش بيبان في التطوير وبيسقط في النسخة اللي محمد بيستلمها. التستات دي ستاتيك
وبتشتغل على لينكس، فبتمسك العيب قبل الـexe مش بعده.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPEC = REPO / "packaging" / "omnianalyzer.spec"
NSI = REPO / "packaging" / "installer.nsi"
REGISTRY = REPO / "src" / "omni" / "domain" / "registry.py"


def spec_tree() -> ast.Module:
    return ast.parse(SPEC.read_text(encoding="utf-8"))


def hiddenimports() -> set[str]:
    """كل اسم موديول مكتوب بالحرف في hiddenimports (بما فيه `+=`)."""
    names: set[str] = set()
    for node in ast.walk(spec_tree()):
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AugAssign):
            targets = [node.target]
        else:
            continue
        if not any(isinstance(t, ast.Name) and t.id == "hiddenimports" for t in targets):
            continue
        value = node.value
        if isinstance(value, ast.List):
            names.update(
                element.value
                for element in value.elts
                if isinstance(element, ast.Constant) and isinstance(element.value, str)
            )
    return names


def qt_translations() -> Path:
    r"""نفس المجلد اللي الـspec بيقرا منه ملفات Qt نفسها (`_QT_TRANSLATIONS`).

    PySide6 مش بيحط الترجمة في نفس المكان على كل منصة: على ويندوز في الرن
    `49092196268` مكانتش في `Qt/translations` والبناء وقف على
    `Unable to find ...\\PySide6\\Qt\\translations\\qtbase_ar.qm`. فالبحث عن
    الملف نفسه، مش عن مسار مفترض.
    """
    import PySide6  # noqa: PLC0415 - the spec resolves it the same way, at build time

    base = Path(PySide6.__file__).parent
    for candidate in (base / "Qt" / "translations", base / "translations"):
        if (candidate / "qtbase_ar.qm").is_file():
            return candidate
    raise AssertionError(f"qtbase_ar.qm is not under {base} in either known layout")


def test_the_spec_looks_for_qt_translations_in_both_layouts() -> None:
    """حراسة: مسار واحد مفترض هو اللي وقّف بناء ويندوز."""
    text = SPEC.read_text(encoding="utf-8")
    assert 'Path(PySide6.__file__).parent / "Qt" / "translations"' in text
    assert 'Path(PySide6.__file__).parent / "translations"' in text


def datas_paths() -> list[Path]:
    """مسارات المصدر في قايمة datas، محسوبة بـPKG/ROOT الحقيقيين."""
    pkg = REPO / "src" / "omni"
    found: list[Path] = []
    for node in ast.walk(spec_tree()):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "datas" for t in node.targets):
            continue
        if not isinstance(node.value, ast.List):
            continue
        for element in node.value.elts:
            if not isinstance(element, ast.Tuple) or not element.elts:
                continue
            source = ast.Expression(body=element.elts[0])
            ast.fix_missing_locations(source)
            value = eval(  # noqa: S307 - the file is this repository's own spec
                compile(source, str(SPEC), "eval"),
                {
                    "PKG": pkg,
                    "ROOT": REPO,
                    "str": str,
                    "_QT_TRANSLATIONS": qt_translations(),
                    "__builtins__": {},
                },
            )
            found.append(Path(value))
    return found


def registry_modules() -> set[str]:
    """الموديولات اللي الـdomain packs بتحلّها بالاسم."""
    text = REGISTRY.read_text(encoding="utf-8")
    return set(re.findall(r'"(omni\.[a-z_]+\.[a-z_0-9]+)"', text))


def named_imports() -> dict[str, str]:
    """استيرادات بالاسم بنص حرفي: `{module: "path:line"}`."""
    found: dict[str, str] = {}
    for path in sorted((REPO / "src").rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            name = getattr(func, "attr", None) or getattr(func, "id", None)
            if name not in {"import_module", "__import__"}:
                continue
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                found[first.value] = f"{path.relative_to(REPO)}:{node.lineno}"
    return found


def test_every_domain_pack_module_is_in_the_spec() -> None:
    declared = hiddenimports()
    missing = sorted(module for module in registry_modules() if module not in declared)
    assert not missing, "domain packs resolve these by name and the spec drops them:\n" + "\n".join(
        missing
    )


def test_every_module_imported_by_name_is_in_the_spec() -> None:
    declared = hiddenimports()
    missing = {
        module: where
        for module, where in named_imports().items()
        if module.split(".")[0] not in {name.split(".")[0] for name in declared}
    }
    assert not missing, "imported by name at run time but not in hiddenimports:\n" + "\n".join(
        f"  {module}  ({where})" for module, where in sorted(missing.items())
    )


def test_the_declared_duckdb_floor_accepts_the_encoding_argument() -> None:
    """`read_csv(..., encoding=?)` مش موجود في duckdb 1.0/1.1، والحد المعلن كان بيسمح بيهم (DF-148).

    البيئة اللي ركّبت الحد المعلن كانت بترفض كل ملف CSV بـ
    `Invalid named parameter "encoding"`.
    """
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'"duckdb>=([0-9.]+),<', text)
    assert match is not None, "pyproject.toml no longer declares a duckdb floor"
    floor = tuple(int(part) for part in match.group(1).split("."))
    assert floor >= (1, 2), f"the floor {match.group(1)} predates read_csv(encoding=...)"


def test_the_installer_version_matches_the_program() -> None:
    init = (REPO / "src" / "omni" / "__init__.py").read_text(encoding="utf-8")
    version = re.search(r'__version__ = "([^"]+)"', init)
    assert version is not None, "__version__ is not in src/omni/__init__.py"
    nsi = NSI.read_text(encoding="utf-8")
    declared = re.search(r'!define VERSION "([^"]+)"', nsi)
    assert declared is not None, "installer.nsi no longer defines VERSION"
    assert declared.group(1) == version.group(1), (
        f"installer.nsi says {declared.group(1)} and the program says {version.group(1)}"
    )


def _shown(path: Path) -> str:
    """اسم المسار في التقرير: نسبي للريبو لو جواه، ومطلق لو بره.

    مش كل مسار في `datas` جوه الريبو: ترجمات Qt بتتقرا من `PySide6` في
    site-packages، و`relative_to` بيرمي `ValueError` على ويندوز (المسار على
    قرص تاني)، فالتست كان بيسقط هناك على مسار سليم.
    """
    try:
        return path.relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def test_every_data_path_in_the_spec_exists() -> None:
    missing = [_shown(path) for path in datas_paths() if not path.exists()]
    assert not missing, "the spec ships paths that are not in the tree:\n" + "\n".join(missing)


def test_a_data_path_outside_the_repo_is_named_absolutely(tmp_path: Path) -> None:
    """مسارات site-packages (ترجمات Qt) بتتسمّى بمسارها المطلق، مش بترمي استثناء."""
    outside = tmp_path / "qtbase_ar.qm"
    assert _shown(outside) == str(outside)
    assert _shown(REPO / "pyproject.toml") == "pyproject.toml"


def test_the_spec_declares_some_data() -> None:
    """حماية من قايمة فاضية: تست بيمر على لا شيء بيبان أخضر وهو مش بيفحص حاجة."""
    assert len(datas_paths()) >= 10
    assert len(hiddenimports()) >= 30
