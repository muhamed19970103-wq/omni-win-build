# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for the desktop app.

Build from the folder that holds this repository:

    pyinstaller packaging/omnianalyzer.spec

The result lands in ``dist/OmniAnalyzer/`` and starts with
``OmniAnalyzer.exe``; nothing else has to be installed on the machine.
"""

import os
import re
import sys
import tempfile
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules
import PySide6  # noqa: E402 - the translation path is read from the installed package

ROOT = Path(SPECPATH).parent
PKG = ROOT / "src" / "omni"

# The commercial gates are a build-time choice, burnt into the executable so an
# installed copy cannot open itself with an environment variable. Default: off,
# which is the build the office runs - every feature open. `OMNI_COMMERCIAL=1
# pyinstaller packaging/omnianalyzer.spec` makes the edition that needs a licence.
COMMERCIAL = os.environ.get("OMNI_COMMERCIAL", "0").strip().lower() in {"1", "true", "yes", "on"}
FLAGS_DIR = ROOT / "build" / "_flags"
FLAGS_DIR.mkdir(parents=True, exist_ok=True)
(FLAGS_DIR / "omni_build_flags.py").write_text(
    '"""Baked in by packaging/omnianalyzer.spec at build time; do not edit."""\n\n'
    f"COMMERCIAL = {COMMERCIAL!r}\n",
    encoding="utf-8",
)

# Qt's own Arabic strings: the buttons on a message box («OK», «Cancel») and the
# menus inside a text field are drawn by Qt, not by our catalogue, so an Arabic
# screen answered an error with an English button. PyInstaller does not follow
# these files because nothing imports them — they are data the translator loads
# by name at run time — so a build without them falls back to English silently.
#
# PySide6 does not put them in the same place on every platform: the wheel this
# build ran against on Windows kept them outside `Qt/`, and PyInstaller stopped
# with `Unable to find ...\PySide6\Qt\translations\qtbase_ar.qm`. The directory
# is found by looking for the file itself, and a build that cannot find it says
# where it looked and what it saw instead of shipping English buttons.
_QT_TRANSLATION_CANDIDATES = (
    Path(PySide6.__file__).parent / "Qt" / "translations",
    Path(PySide6.__file__).parent / "translations",
)


def _qt_translations() -> Path:
    """The directory that actually holds `qtbase_ar.qm` in this environment."""
    for candidate in _QT_TRANSLATION_CANDIDATES:
        if (candidate / "qtbase_ar.qm").is_file():
            return candidate
    seen = {
        str(candidate): (sorted(p.name for p in candidate.iterdir())[:8] if candidate.is_dir() else None)
        for candidate in _QT_TRANSLATION_CANDIDATES
    }
    raise SystemExit(f"qtbase_ar.qm is not where PySide6 keeps its translations: {seen}")


_QT_TRANSLATIONS = _qt_translations()

# --- The icon and the version the file reports (DF-115) ---------------------
#
# Without these the exe carries PyInstaller's default icon and an empty
# Properties tab: the taskbar shows a generic mark, and SmartScreen and the AV
# engines have one less fact about the binary. Both are read from the tree, so a
# version bump moves them without an edit here.
_ICON = Path(SPECPATH) / "omnianalyzer.ico"


def _product_version() -> str:
    """The version the package declares, read from the package itself."""
    text = (PKG / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("src/omni/__init__.py carries no __version__")
    return match.group(1)


def _version_file(version: str) -> Path:
    """The version resource PyInstaller bakes into the exe's Properties tab."""
    numbers = [int(part) for part in re.findall(r"\d+", version)][:4]
    numbers += [0] * (4 - len(numbers))
    quadruple = ", ".join(str(number) for number in numbers)
    body = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({quadruple}),
    prodvers=({quadruple}),
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'OmniAnalyzer'),
        StringStruct('FileDescription', 'OmniAnalyzer'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('InternalName', 'OmniAnalyzer'),
        StringStruct('OriginalFilename', 'OmniAnalyzer.exe'),
        StringStruct('ProductName', 'OmniAnalyzer'),
        StringStruct('ProductVersion', '{version}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    target = Path(tempfile.mkdtemp(prefix="omni-version-")) / "version_info.txt"
    target.write_text(body, encoding="utf-8")
    return target


_VERSION = _product_version()
_VERSION_FILE = _version_file(_VERSION)


datas = [
    (str(_QT_TRANSLATIONS / "qtbase_ar.qm"), "PySide6/Qt/translations"),
    (str(PKG / "ui" / "tokens"), "omni/ui/tokens"),
    (str(PKG / "ui" / "fonts"), "omni/ui/fonts"),
    # خط التقرير اللي word.py بيطلبه باسمه: من غير الملف ده الورق بيطلع على
    # جهاز المستخدم بخط تاني غير اللي التقديرات اتحسبت عليه (DF-130).
    (str(PKG / "reporting" / "fonts"), "omni/reporting/fonts"),
    (str(PKG / "ui" / "assets" / "theme"), "omni/ui/assets/theme"),
    (str(PKG / "ui" / "assets" / "domains"), "omni/ui/assets/domains"),
    (str(PKG / "ui" / "assets" / "theme" / "screens"), "omni/ui/assets/theme/screens"),
    (str(PKG / "ui" / "assets" / "theme" / "assets" / "fonts"), "omni/ui/assets/theme/assets/fonts"),
    # The interface reads its words from these files while it imports, so a
    # build without them opens a traceback instead of a window: the packaged
    # app failed on 'No such file: _internal/omni/branding/strings/ar.json'.
    (str(PKG / "branding" / "strings"), "omni/branding/strings"),
    # The decree, gazette and holiday texts the assurance rules read at run time:
    # without them the rules that arrived with assurance v15 are silently missing
    # from the packaged application.
    (str(PKG / "assurance" / "data"), "omni/assurance/data"),
    # pack ledger and the Law 151/2026 income pack (read by omni.fiscal)
    (str(PKG / "fiscal" / "data"), "omni/fiscal/data"),
    # The Arabic numeral reader loads its digit model from here: a build
    # without it has the reader but no model, and every numeral it was
    # written to read comes back unread.
    (str(PKG / "extract"), "omni/extract"),
    (str(ROOT / "schemas"), "schemas"),
    (str(ROOT / "config"), "config"),
    # The fiscal integrity check reads docs/sources/source-manifest.json at run
    # time — and **only** that file (DF-103). The rest of the folder is the
    # research material: 10.5 MB, including a CRAN vignette under GPL and AICPA
    # copyrighted text, which must not ship inside a closed product. It stays in
    # the repository; the built application gets the manifest.
    (str(ROOT / "docs" / "sources" / "source-manifest.json"), "docs/sources"),
    # The month-end sign-off screen reads its records from docs/signoff. Without
    # them a built application says "not reviewed" about packs that were reviewed.
    (str(ROOT / "docs" / "signoff"), "docs/signoff"),
    # DF-101 + DF-102: كل حزمة بيشحنها البرنامج بتطلب إن نص ترخيصها يسافر معاه،
    # والـLGPL بتطلب نصها كامل + إمكانية استبدال Qt. الملف ده بيتولّد بسكربت
    # (`scripts/gen_third_party_notices.py`) وبيتحط جنب ملف التشغيل في مجلد
    # التثبيت، وشاشة «التراخيص» جوه البرنامج بتقراه من هناك.
    (str(ROOT / "docs" / "legal" / "THIRD-PARTY-NOTICES.txt"), "."),
]
# The public keys this installation trusts for a licence or an update. The folder
# is a vendor input: when the owner has placed his key there, it must travel with
# the build, because load_trusted_keys() reads it next to the module and a build
# that carries none falls back to the state folder or the environment.
_trusted = PKG / "commercial" / "trusted_keys"
if _trusted.is_dir():
    datas.append((str(_trusted), "omni/commercial/trusted_keys"))
datas += collect_data_files("hijridate")

# The OCR engine and its Arabic/English language data, carried inside the build
# so the user does not install Tesseract themselves. Fill vendor/tesseract from
# the official UB Mannheim installer first (packaging/BUNDLED-OCR.md).
#
# A build without it is stopped here rather than shipped: an installer that
# advertises OCR and answers "unavailable" is worse than no build at all. A build
# that is not an installer can opt out with OMNI_ALLOW_NO_OCR=1, and then says
# what it is missing.
sys.path.insert(0, str(ROOT / "packaging"))
from ocr_bundle import ALLOW_ENV, VENDOR_FOLDER, problems  # noqa: E402

OCR_PROBLEMS = problems(ROOT)
if OCR_PROBLEMS:
    if os.environ.get(ALLOW_ENV) == "1":
        sys.stderr.write("WARNING: building without OCR: " + "; ".join(OCR_PROBLEMS) + "\n")
        sys.stderr.flush()
    else:
        raise SystemExit(
            "this build would ship without OCR: "
            + "; ".join(OCR_PROBLEMS)
            + f". Fill {VENDOR_FOLDER} as packaging/BUNDLED-OCR.md says, or set "
            + f"{ALLOW_ENV}=1 for a build that is not an installer."
        )
else:
    datas.append((str(ROOT / VENDOR_FOLDER), "tesseract"))

hiddenimports = [
    "omni_build_flags",
    # hijridate is reached through importlib.import_module in
    # omni/values/temporal.py, so PyInstaller never sees it. collect_data_files
    # below adds its data, not the module: without this line the packaged build
    # answers "the Umm al-Qura calendar is unavailable".
    "hijridate",
    "omni.launcher",
    "omni.desktop",
    "omni.readers.worker",
    # Same reason for the plugin sandbox: the exe is started with
    # ``--omni-plugin-worker`` and the module is imported by name at run time.
    "omni.plugins.worker",
    "omni.ui.grid",
    "omni.ui.designer",
    "omni.ui.pipeline",
    "omni.ui.inspector",
    "omni.ui.shell",
    # Packages the window reaches through a screen or a command rather than
    # through a top-level import: PyInstaller follows imports from desktop.py,
    # so a package only a screen loads was left out of the build in silence.
    "omni.analysis",
    "omni.analysis.cross_source",
    # The optional assistant is switched on by settings, so nothing imports
    # it at start-up and PyInstaller would leave it out of the build.
    "omni.assistant",
    "omni.api",
    "omni.assurance",
    "omni.audit",
    "omni.bank",
    "omni.batch",
    "omni.business",
    "omni.cli",
    "omni.datasci",
    "omni.domain",
    "omni.dataset",
    "omni.engineering",
    "omni.fiscal",
    "omni.normalization",
    "omni.notebook",
    "omni.oplog",
    # The five persona tasks (P17-20) are reached from scripts/persona_tasks.py
    # and the tests, not from omni.desktop, so PyInstaller never sees the import.
    "omni.personas",
    "omni.provenance",
    "omni.reporting",
    "omni.rules",
    "omni.security",
    "omni.service",
    # The package still holds the mock dashboards screen, which left the tab
    # strip but stays as code; the connections and licence screens that used to
    # live beside it are now design/reference/views, outside the package.
    "omni.ui.views",
    "omni.ui.widgets",
    "omni.validation",
    # `omni.reporting.fonts` بيسجّل خطوط التقرير على ويندوز بـ
    # `importlib.import_module("winreg")` و`("ctypes")` — أسماء مش imports عادية،
    # فPyInstaller مش شايفها، والحزمة بتطلع من غيرها (رن `50052147252` كشفها لما
    # البوابة بقت بتشغّل تست `test_every_module_imported_by_name_is_in_the_spec`).
    "winreg",
    "ctypes",
    "cv2",
    "duckdb",
    "pyarrow",
    "polars",
]

# The domain packs name their modules as strings and resolve them with
# importlib.import_module (omni/domain/registry.py), so nothing imports these at
# start-up and PyInstaller leaves them out. A package name in the list above
# brings in its ``__init__`` only: these are the modules that are imported by
# name and by nothing else.
hiddenimports += [
    "omni.business.budget",
    "omni.business.cashflow",
    "omni.business.cohorts",
    "omni.business.kpi",
    "omni.business.scenarios",
    "omni.datasci.automl",
    "omni.datasci.baseline",
    "omni.datasci.explain",
    "omni.datasci.leakage",
    "omni.datasci.tracking",
    "omni.engineering.bom",
    "omni.engineering.reliability",
    "omni.engineering.series",
    "omni.engineering.spc",
    "omni.engineering.tolerance",
    "omni.engineering.units",
    "omni.fiscal.auditfile",
    "omni.fiscal.bank",
    "omni.fiscal.brackets",
    "omni.fiscal.classify",
    "omni.fiscal.consolidation",
    "omni.fiscal.depreciation",
    "omni.fiscal.einvoice",
    "omni.fiscal.framework",
    "omni.fiscal.fx",
    "omni.fiscal.incometax",
    "omni.fiscal.ledger",
    "omni.fiscal.mapping",
    "omni.fiscal.packlock",
    "omni.fiscal.ratios",
    "omni.fiscal.recompute",
    "omni.fiscal.risk",
    "omni.fiscal.settings",
    "omni.fiscal.sourcecheck",
    "omni.fiscal.taxcase",
    "omni.fiscal.transferpricing",
    "omni.fiscal.variance",
    "omni.fiscal.vat",
    "omni.fiscal.withholding",
]

# numpy 2.5 moved its compiled modules under ``numpy._core``; PyInstaller 6.11.1
# predates that layout, so name the submodules explicitly instead of relying on
# the bundled hook.
hiddenimports += collect_submodules("numpy")

# cv2 loads its own compiled library from beside its package, which the numpy
# rule does not cover: name the binaries so the packaged app can preprocess a scan.
binaries = collect_dynamic_libs("cv2")

a = Analysis(
    [str(ROOT / "src" / "omni" / "launcher.py")],
    pathex=[str(ROOT / "src"), str(FLAGS_DIR)],
    binaries=binaries,
    datas=datas,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        "paddleocr",
        "paddlepaddle",
        "matplotlib.tests",
        "pandas.tests",
        "PySide6.QtWebEngineCore",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="OmniAnalyzer",
    debug=False,
    strip=False,
    upx=False,
    # A console build is what the diagnosis job compares against the shipped
    # windowed one: the same code, one difference, so a hang can be attributed.
    console=os.environ.get("OMNI_CONSOLE", "0") == "1",
    # The bootloader's own traceback dialog is a window that answers the mouse,
    # so a "is it alive and responding" check would pass on a crash. Our own
    # startup log records the failure instead, and the check reads that.
    disable_windowed_traceback=True,
    icon=str(_ICON),
    version=str(_VERSION_FILE),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="OmniAnalyzer",
)
