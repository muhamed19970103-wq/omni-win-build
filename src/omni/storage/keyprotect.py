"""Wrap the project key so a copied project folder is not a copied key.

The keyfile used to hold the AES key as plain base64 inside
``<project>/keys/project.key``: the key sat in the same folder as the data it
was supposed to protect, so anyone who copied the folder could decrypt it.

On Windows the key is now wrapped with DPAPI (``CryptProtectData``) under the
current Windows user. The wrapped blob only unwraps for that user on that
machine, so a copied folder is useless elsewhere.

Other platforms have no equivalent OS facility. There the key is stored
unwrapped and the project records the lower protection level instead of
claiming encryption at rest that does not exist.
"""

from __future__ import annotations

import base64
import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass
from typing import Any, Final, Protocol, cast

from omni.core.exceptions import OmniError

#: Scheme tag for a key wrapped by the Windows DPAPI.
SCHEME_DPAPI: Final[str] = "dpapi-v1"
#: Scheme tag for a key stored unwrapped: no OS-level protection at all.
SCHEME_PLAIN: Final[str] = "plain-v1"
#: Scheme tag for a key wrapped under a passphrase the user chose (DF-277).
SCHEME_PASSPHRASE: Final[str] = "passphrase-v1"
#: Extra entropy bound into the DPAPI blob, so another app cannot unwrap it.
ENTROPY: Final[bytes] = b"omni.project.key.v1"
#: Error codes owned by this module.
CODE_WRONG_MACHINE: Final[str] = "OMNI-STORE-018"
CODE_UNKNOWN_SCHEME: Final[str] = "OMNI-STORE-019"
#: The entry is wrapped under a passphrase: it needs one to open (DF-277).
CODE_NEEDS_PASSPHRASE: Final[str] = "OMNI-STORE-020"

#: The Windows-only ctypes entry points, looked up instead of written directly.
#: ``ctypes.WinDLL`` and ``ctypes.get_last_error`` do not exist on other
#: platforms, so naming them here would fail the type gate on Linux before the
#: platform guard ever runs. ``getattr`` states the fact: they are optional, and
#: only the Windows path reaches them.
_WinDLL: Any = getattr(ctypes, "WinDLL", None)
_get_last_error: Any = getattr(ctypes, "get_last_error", None)

#: Whether this process is on Windows. Deliberately not ``Final``: mypy narrows
#: ``sys.platform`` to a Literal for the platform it runs on, which makes the
#: Windows branch below "unreachable" on Linux and fails the type gate there.
_IS_WINDOWS = sys.platform == "win32"


class KeyProtectionError(OmniError):
    """Raised when a wrapped key cannot be unwrapped on this machine."""

    def __init__(
        self, message: str, *, code: str = CODE_WRONG_MACHINE, context: dict[str, Any] | None = None
    ) -> None:
        """Build the error with a taxonomy code and a context mapping."""
        super().__init__(message, code=code, context=context or {})


class Backend(Protocol):
    """The two calls a key-wrapping backend has to provide."""

    #: Read-only on purpose: nothing ever sets a backend's name, and a mutable
    #: attribute in a Protocol excludes every frozen dataclass from matching it.
    @property
    def name(self) -> str:
        """The scheme tag this backend writes into the manifest."""

    def protect(self, data: bytes, entropy: bytes) -> bytes:
        """Return the wrapped form of ``data``."""

    def unprotect(self, blob: bytes, entropy: bytes) -> bytes:
        """Return the plaintext of ``blob`` or raise :class:`KeyProtectionError`."""


class _DataBlob(ctypes.Structure):
    """``DATA_BLOB`` from ``dpapi.h``."""

    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob_of(payload: bytes) -> tuple[_DataBlob, Any]:
    """Build a DATA_BLOB and hand back its buffer so the caller keeps it alive."""
    buffer = ctypes.create_string_buffer(payload, len(payload))
    pointer = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))
    return _DataBlob(len(payload), pointer), buffer


def _crypt32() -> Any:
    """Load crypt32 with argument types declared, so x64 pointers are not cut."""
    api = _WinDLL("crypt32", use_last_error=True)
    blob = ctypes.POINTER(_DataBlob)
    for name in ("CryptProtectData", "CryptUnprotectData"):
        entry = getattr(api, name)
        entry.argtypes = [
            blob,
            ctypes.c_void_p,
            blob,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob,
        ]
        entry.restype = wintypes.BOOL
    return api


def _local_free(pointer: Any) -> None:
    """Free a buffer that DPAPI allocated."""
    kernel32 = _WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    kernel32.LocalFree(ctypes.cast(pointer, ctypes.c_void_p))


@dataclass(frozen=True, slots=True)
class _WindowsDpapi:
    """DPAPI through crypt32, with no third-party dependency."""

    name: str = SCHEME_DPAPI

    def protect(self, data: bytes, entropy: bytes) -> bytes:
        """Wrap ``data`` for the current Windows user on this machine."""
        blob_in, keep_in = _blob_of(data)
        blob_entropy, keep_entropy = _blob_of(entropy)
        blob_out = _DataBlob()
        ok = _crypt32().CryptProtectData(
            ctypes.byref(blob_in),
            None,
            ctypes.byref(blob_entropy),
            None,
            None,
            0,
            ctypes.byref(blob_out),
        )
        del keep_in, keep_entropy
        if not ok:
            raise KeyProtectionError(
                "DPAPI could not wrap the project key",
                code=CODE_WRONG_MACHINE,
                context={"winerror": _get_last_error()},
            )
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            _local_free(blob_out.pbData)

    def unprotect(self, blob: bytes, entropy: bytes) -> bytes:
        """Unwrap a blob produced by :meth:`protect` on this machine."""
        blob_in, keep_in = _blob_of(blob)
        blob_entropy, keep_entropy = _blob_of(entropy)
        blob_out = _DataBlob()
        ok = _crypt32().CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            ctypes.byref(blob_entropy),
            None,
            None,
            0,
            ctypes.byref(blob_out),
        )
        del keep_in, keep_entropy
        if not ok:
            raise KeyProtectionError(
                "this project key was wrapped for another Windows user or another machine",
                code=CODE_WRONG_MACHINE,
                context={"winerror": _get_last_error()},
            )
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            _local_free(blob_out.pbData)


_STATE: dict[str, Any] = {"backend": None, "resolved": False}


def _detect() -> Backend | None:
    """Return the OS backend for this platform, or ``None`` when there is none."""
    if not _IS_WINDOWS:
        return None
    try:
        return _WindowsDpapi()
    except OSError:  # pragma: no cover - only when crypt32 is missing
        return None


def backend() -> Backend | None:
    """Return the active wrapping backend (``None`` means unwrapped storage)."""
    if not _STATE["resolved"]:
        _STATE["backend"] = _detect()
        _STATE["resolved"] = True
    return cast("Backend | None", _STATE["backend"])


def set_backend(value: Backend | None) -> None:
    """Force a backend. Tests use this to run the Windows path on Linux."""
    _STATE["backend"] = value
    _STATE["resolved"] = True


def active_scheme() -> str:
    """Return the scheme a freshly written keyfile would use on this machine."""
    return SCHEME_DPAPI if backend() is not None else SCHEME_PLAIN


def wrap(raw: bytes) -> dict[str, str]:
    """Wrap ``raw`` and return the ``scheme``/``blob`` fields for the keyfile."""
    active = backend()
    if active is None:
        return {"scheme": SCHEME_PLAIN, "blob": base64.b64encode(raw).decode("ascii")}
    blob = active.protect(raw, ENTROPY)
    return {"scheme": active.name, "blob": base64.b64encode(blob).decode("ascii")}


def unwrap(payload: dict[str, Any]) -> bytes:
    """Recover the raw key from a ``scheme``/``blob`` pair."""
    scheme = str(payload.get("scheme", ""))
    blob = base64.b64decode(str(payload.get("blob", "")))
    if scheme == SCHEME_PLAIN:
        return blob
    if scheme == SCHEME_PASSPHRASE:
        raise KeyProtectionError(
            "this project key is wrapped under a passphrase: it cannot be unwrapped without one",
            code=CODE_NEEDS_PASSPHRASE,
            context={"scheme": scheme},
        )
    if scheme != SCHEME_DPAPI:
        raise KeyProtectionError(
            "unknown key protection scheme",
            code=CODE_UNKNOWN_SCHEME,
            context={"scheme": scheme},
        )
    active = backend()
    if active is None:
        raise KeyProtectionError(
            "this project key is wrapped by Windows DPAPI and cannot be unwrapped on this platform",
            code=CODE_WRONG_MACHINE,
            context={"scheme": scheme, "platform": sys.platform},
        )
    return active.unprotect(blob, ENTROPY)


def is_os_bound(payload: dict[str, Any]) -> bool:
    """True when the keyfile is wrapped by the operating system."""
    return str(payload.get("scheme", "")) == SCHEME_DPAPI


#: What the interface tells an Arabic reader, in the same three states.
NOTE_AR_DPAPI: Final[str] = (
    "مفتاح المشروع ملفوف بحساب ويندوز بتاعك على الجهاز ده: نسخ مجلد المشروع على جهاز "
    "تاني أو حساب تاني مش هيفتحه."
)
NOTE_AR_PLAIN: Final[str] = (
    "مفتاح المشروع مخزّن صريح: أي حد يفتح مجلد المشروع يقدر يقراه. "
    "الجهاز ده مفيهوش DPAPI، فمفيش حماية من نظام التشغيل."
)
NOTE_AR_LEGACY: Final[str] = (
    "مفتاح المشروع مخزّن صريح بالصيغة القديمة: أي حد يفتح مجلد المشروع يقدر يقراه."
)
NOTE_AR_NONE: Final[str] = "التخزين غير مشفّر: أي حد يفتح مجلد المشروع يقرا كل حاجة."
#: بعد DF-07 (أ) المفتاح بقى في بروفايل المستخدم مش في مجلد المشروع، فالجملة
#: القديمة بقت كذب: المجلد لوحده مابقاش فيه المفتاح. الحالتين ليهم نصّهم.
NOTE_AR_PROFILE_PLAIN: Final[str] = (
    "المشروع ده مش مشفّر: مفتاحه محفوظ في بروفايل المستخدم على الجهاز ده من غير حماية من "
    "نظام التشغيل، فأي برنامج يشتغل بحسابك يقدر يقراه. مجلد المشروع لوحده مابقاش فيه المفتاح."
)
NOTE_AR_PROFILE_DPAPI: Final[str] = (
    "مفتاح المشروع ملفوف بحساب ويندوز بتاعك ومحفوظ في بروفايل المستخدم: مجلد المشروع لوحده "
    "مابقاش فيه المفتاح، والنقل لجهاز تاني بمفتاح الاسترجاع المطبوع."
)


#: سطر الشريط: قصير عشان يقعد في شريط الحالة، ومن نفس المصدر عشان مايختلفش
#: مع `protection_note_ar` اللي بيقراه `omni project info`.
NOTE_HEADLINE_AR_PROFILE_PLAIN: Final[str] = (
    "المشروع ده مش مشفّر: مفتاحه في بروفايل المستخدم من غير حماية من نظام التشغيل"
)
NOTE_HEADLINE_AR_PROFILE_DPAPI: Final[str] = (
    "المفتاح في بروفايل المستخدم، ملفوف بحساب ويندوز بتاعك، ومش بينتقل مع المجلد"
)
NOTE_HEADLINE_AR_PLAIN: Final[str] = "المشروع ده مش مشفّر: أي حد يفتح المجلد يقرا كل حاجة"
NOTE_AR_PASSPHRASE: Final[str] = (
    "المشروع ده مشفّر، ومفتاحه ملفوف بعبارة إنت اللي اخترتها: من غير العبارة مفيش حد "
    "يقرا الداتا، ولا نسخة من مجلد المشروع تكفي. مفتاح الاسترجاع المطبوع هو الطريق "
    "الراجع لو العبارة ضاعت."
)
NOTE_HEADLINE_AR_PASSPHRASE: Final[str] = (
    "المفتاح محمي بعبارة: من غير العبارة مفيش حد يقرا الداتا"
)


def protection_headline_ar(payload: dict[str, Any], location: str = "project") -> str:
    """سطر واحد قصير للحماية، من نفس الحالة اللي بيوصفها النص الطويل."""
    scheme = str(payload.get("scheme", ""))
    if scheme == SCHEME_PASSPHRASE:
        return NOTE_HEADLINE_AR_PASSPHRASE
    if location == "profile":
        return (
            NOTE_HEADLINE_AR_PROFILE_DPAPI
            if scheme == SCHEME_DPAPI
            else NOTE_HEADLINE_AR_PROFILE_PLAIN
        )
    if scheme == SCHEME_DPAPI:
        return NOTE_HEADLINE_AR_PROFILE_DPAPI
    return NOTE_HEADLINE_AR_PLAIN


def protection_note_ar(payload: dict[str, Any], location: str = "project") -> str:
    """The same statement in Arabic, for the reader the product is written for.

    ``location`` is where the key lives: ``project`` (the keyfile beside the data)
    or ``profile`` (the user profile, after DF-07 (أ)). The sentence has to say
    which one, or it describes a file that is not there any more.
    """
    scheme = str(payload.get("scheme", ""))
    if scheme == SCHEME_PASSPHRASE:
        return NOTE_AR_PASSPHRASE
    if location == "profile":
        return NOTE_AR_PROFILE_DPAPI if scheme == SCHEME_DPAPI else NOTE_AR_PROFILE_PLAIN
    if scheme == SCHEME_DPAPI:
        return NOTE_AR_DPAPI
    if scheme == SCHEME_PLAIN:
        return NOTE_AR_PLAIN
    if not scheme:
        return NOTE_AR_NONE
    return NOTE_AR_LEGACY


def protection_note(payload: dict[str, Any], location: str = "project") -> str:
    """Say plainly what the stored key protects against, and where it lives."""
    if location == "profile":
        if is_os_bound(payload):
            return (
                "the project key is wrapped by Windows DPAPI for this user and kept in the "
                "user profile: the project folder alone no longer holds it"
            )
        return (
            "the project key is stored unwrapped in the user profile on this machine: this "
            "platform has no DPAPI, so any program running as this user can read it. The "
            "project folder alone no longer holds the key"
        )
    if is_os_bound(payload):
        return "the project key is wrapped by Windows DPAPI for this user on this machine"
    return (
        "the project key is stored unwrapped: this platform has no DPAPI, so the keyfile "
        "protects nothing beyond file permissions"
    )
