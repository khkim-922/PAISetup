"""에이전트의 비밀 키를 이 PC 의 이 윈도 사용자만 풀 수 있게 잠가 둔다 — Teams 자료 폴더의 파일 하나를 만진다. 키를 찍거나 기록하지 않는다.

부르는 꼴::

    lock(secret, bot)        # 잠가 둔다 — ``bot`` 은 따로 등록한 에이전트의 id, 나의 에이전트면 ""
    secret = unlock(bot)     # 잠근 키 — 없거나 이 사용자가 못 풀면 ""
    drop(bot)                # 지운다
"""

from __future__ import annotations

import ctypes
import pathlib
from ctypes import wintypes

import teams_graph as G
from teams_folder import of_bot

FILE = "face-key.bin"
NO_WINDOW = 1              # CRYPTPROTECT_UI_FORBIDDEN — 사람에게 묻는 창을 안 띄운다


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def _through(call: str, data: bytes) -> bytes:
    """윈도의 사용자 잠금(DPAPI)을 한 번 지난다."""
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    given, got = _Blob(len(data), ctypes.create_string_buffer(data, len(data))), _Blob()
    if not getattr(crypt, call)(ctypes.byref(given), None, None, None, None, NO_WINDOW, ctypes.byref(got)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(got.data, got.size)
    finally:
        free(got.data)


def _file(bot: str) -> pathlib.Path:
    return G.home() / of_bot(bot, FILE)


def lock(secret: str, bot: str) -> None:
    _file(bot).write_bytes(_through("CryptProtectData", secret.encode("utf-8")))


def unlock(bot: str) -> str:
    try:
        return _through("CryptUnprotectData", _file(bot).read_bytes()).decode("utf-8")
    except OSError:                    # 없거나, 다른 윈도 사용자가 잠근 것이다
        return ""


def drop(bot: str) -> None:
    _file(bot).unlink(missing_ok=True)
