"""Teams 앱이 화면에 그리려고 이 PC 에 받아 둔 그림 하나를 그 앱의 화면 캐시에서 꺼낸다. 메시지 캐시에는 그림의 주소만 있다(``teams_cache``). 쓰지도 망에 나가지도 않는다.

부르는 꼴::

    got = picture("0-skr-d3-…")     # ``Message.pictures`` 의 id 하나 → Picture(state, data, suffix)

``state`` 는 셋이다 — ``GOT``(``data`` 가 그림의 바이트) · ``NOT_YET``(캐시의 꼴은 알아봤는데 그 그림이 없거나 덜 받았다 — 조금 뒤면 설 수 있다) ·
``UNREADABLE``(캐시가 없거나 꼴을 못 알아봤거나 그림이 아닌 것이 들었다 — 기다려도 안 된다). 꼴을 못 알아본 것을 「아직 없다」로 내지 않는다.

원천은 Chromium 의 blockfile 디스크 캐시다. 공식 형식이 아니라 앱 판이 바뀌면 꼴이 바뀔 수 있다 — 머리의 표지와 판을 먼저 본다.

- ``index`` — 머리 뒤에 열쇠의 해시로 고르는 칸들. 칸마다 항목의 자리 하나고, 같은 칸의 항목은 사슬로 이어진다
- ``data_N`` — 크기가 같은 덩이들의 파일. 항목(256 바이트 덩이)과 작은 본문이 산다. 큰 본문은 ``f_xxxxxx`` 파일 하나다
- 항목 — 열쇠(주소가 든 글자)와 본문의 자리. 지운 항목의 바이트도 덩이에 남는다 — 색인에서 닿는 항목만 산 것이다
- 그림 하나가 두 벌이다 — 원래 크기(``imgps``)와 줄인 것(``imgo``). 캡처의 작은 글씨까지 읽히게 원래 크기를 먼저 본다
"""

from __future__ import annotations

import ctypes
import msvcrt
import os
import pathlib
import re
import struct
from collections.abc import Iterator
from ctypes import wintypes
from typing import NamedTuple

import teams_cache as T
from teams_shelf import cache_dir

GOT, NOT_YET, UNREADABLE = "got", "not yet", "unreadable"
SCREEN = ("Cache", "Cache_Data")             # 메시지 캐시와 같은 프로필 폴더 아래의 화면 캐시
VIEWS = ("imgps", "imgo")                    # 먼저 볼 것부터 — 원래 크기 · 가로를 줄인 것
MOST_BYTES = 5_000_000                       # 원래 크기가 이보다 크면(휴대폰 사진) 줄인 것을 먼저 본다 — 모델에 실어 보내는 요청의 위에 걸리지 않게
KINDS = ((b"\x89PNG\r\n\x1a\n", b"IEND\xaeB`\x82", ".png"), (b"\xff\xd8\xff", b"\xff\xd9", ".jpg"))      # 머리 · 끝 · 꼬리 이름

INDEX_MAGIC, BLOCK_MAGIC = 0xC103CAC3, 0xC104CAC3
VERSIONS = (2, 3)                            # 머리의 판 번호에서 위 두 바이트 — 항목의 꼴이 같은 판들
INDEX_HEAD, BLOCK_HEAD = 368, 8192
TABLE_AT, TABLE_USUAL = 28, 0x10000          # 색인 칸의 수가 적힌 자리 · 0 이라고 적혔을 때의 수
UNITS = {2: 256, 3: 1024, 4: 4096}           # 자리의 갈래 → 덩이의 크기. 0 은 따로 선 파일이다
ENTRY = 256
ENTRY_MOST = 4                               # 항목 하나가 차지하는 덩이의 위
KEY_AT = 96
CHAIN_MOST = 1000                            # 한 칸의 사슬을 따라가는 끝 — 앱이 고치는 중에 떠 고리가 된 사슬에서 안 돈다
READ, SHARE_ALL, OPEN_EXISTING = 0x80000000, 0x7, 3


class Picture(NamedTuple):
    state: str
    data: bytes = b""
    suffix: str = ""


class Unknown(Exception):
    """캐시의 꼴을 못 알아봤다."""


class _Entry(NamedTuple):
    key: bytes
    size: int          # 본문의 크기
    at: int            # 본문의 자리


def picture(ident: str) -> Picture:
    try:
        cache = _Cache(cache_dir().parents[1].joinpath(*SCREEN))
        found = {view: entry for entry in cache.entries(ident) if (view := _view(entry.key, ident))}
        order = [v for v in VIEWS if v in found]
        got = [_checked(found[v], cache) for v in sorted(order, key=lambda v: found[v].size > MOST_BYTES)]
    except (Unknown, T.CacheError, OSError, struct.error, IndexError):
        return Picture(UNREADABLE)
    return next((p for state in (GOT, NOT_YET) for p in got if p.state == state), got[0] if got else Picture(NOT_YET))


def _view(key: bytes, ident: str) -> str:
    """열쇠가 그 그림의 어느 벌인가 — 다른 그림이거나 모르는 벌이면 빈 글이다."""
    m = re.search(rb"/objects/%b/views/(\w+)(?:\?.*)?$" % re.escape(ident.encode()), key)
    return m[1].decode() if m and m[1].decode() in VIEWS else ""


def _checked(entry: _Entry, cache: _Cache) -> Picture:
    try:
        data = cache.body(entry)
    except FileNotFoundError:            # 읽는 사이 앱이 그 그림을 갈았다
        return Picture(NOT_YET)
    for head, tail, suffix in KINDS:
        if data.startswith(head):
            return Picture(GOT, data, suffix) if data.endswith(tail) else Picture(NOT_YET)
    return Picture(UNREADABLE if data else NOT_YET)


class _Cache:
    """한 순간의 화면 캐시 — 앱이 고치는 중이라 물을 때마다 새로 연다."""

    def __init__(self, folder: pathlib.Path) -> None:
        self._folder, self._files = folder, {}
        index = _shared(folder / "index")
        magic, version = struct.unpack_from("<II", index)
        if magic != INDEX_MAGIC or version >> 16 not in VERSIONS:
            raise Unknown("index")
        self._size = struct.unpack_from("<i", index, TABLE_AT)[0] or TABLE_USUAL
        if self._size & (self._size - 1) or len(index) < INDEX_HEAD + 4 * self._size:
            raise Unknown("index table")
        self._index = index

    def entries(self, ident: str) -> Iterator[_Entry]:
        """열쇠에 ``ident`` 가 든 산 항목들. 덩이 파일에서 그 글자를 찾고, 그 덩이를 품은 항목이 색인에서 닿나를 본다."""
        for number in self._entry_files():
            data = self._block_file(number, ENTRY)
            at = data.find(ident.encode(), BLOCK_HEAD)
            while at >= 0:
                block = (at - BLOCK_HEAD) // ENTRY
                yield from (e for n in range(max(block - ENTRY_MOST + 1, 0), block + 1) if (e := self._alive(number, n)) and ident.encode() in e.key)
                at = data.find(ident.encode(), at + 1)

    def body(self, entry: _Entry) -> bytes:
        return self._at(entry.at)[:entry.size] if entry.at else b""

    def _entry_files(self) -> Iterator[int]:
        """항목이 사는 덩이 파일의 번호들 — 차면 다음 파일로 이어진다."""
        number, seen = 1, set()
        while number and number not in seen:
            seen.add(number)
            yield number
            number = struct.unpack_from("<h", self._block_file(number, ENTRY), 10)[0]

    def _alive(self, number: int, block: int) -> _Entry | None:
        """그 덩이에서 시작하는 산 항목 — 항목의 머리가 아니거나 색인에서 안 닿으면 None."""
        raw = self._block_file(number, ENTRY)[BLOCK_HEAD + block * ENTRY:][:ENTRY * ENTRY_MOST]
        if len(raw) < ENTRY:
            return None
        at = struct.unpack_from("<I", self._index, INDEX_HEAD + 4 * (struct.unpack_from("<I", raw)[0] & (self._size - 1)))[0]
        for _ in range(CHAIN_MOST):
            if not at:
                return None
            if (at >> 16 & 0xFF, at & 0xFFFF) == (number, block) and at >> 28 & 7 == 2:
                break
            at = struct.unpack_from("<I", self._at(at), 4)[0]
        else:
            return None
        key_size, long_key = struct.unpack_from("<iI", raw, 32)      # 열쇠가 따로 사는 항목은 주소가 아주 긴 것이라 그림이 아니다
        return None if long_key else _Entry(raw[KEY_AT:KEY_AT + key_size], struct.unpack_from("<i", raw, 44)[0], struct.unpack_from("<I", raw, 60)[0])

    def _at(self, address: int) -> bytes:
        """자리 하나가 가리키는 덩이들이나 파일의 바이트."""
        kind = address >> 28 & 7
        if kind == 0:
            return _shared(self._folder / f"f_{address & 0xFFFFFFF:06x}")
        if kind not in UNITS:
            raise Unknown(f"address {address:x}")
        unit = UNITS[kind]
        start = BLOCK_HEAD + (address & 0xFFFF) * unit
        return self._block_file(address >> 16 & 0xFF, unit)[start:start + unit * ((address >> 24 & 3) + 1)]

    def _block_file(self, number: int, unit: int) -> bytes:
        if number not in self._files:
            data = _shared(self._folder / f"data_{number}")
            magic, version, _, _, size = struct.unpack_from("<IIhhi", data)
            if magic != BLOCK_MAGIC or version >> 16 not in VERSIONS or size != unit:
                raise Unknown(f"data_{number}")
            self._files[number] = data
        return self._files[number]


def _shared(path: pathlib.Path) -> bytes:
    """앱이 쥐고 고치는 파일을 읽는다 — 남이 쓰고 지우는 것을 막지 않는다고 대고 열어야 열린다(보통 ``open`` 은 거절된다)."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    handle = kernel.CreateFileW(str(path), READ, SHARE_ALL, None, OPEN_EXISTING, 0, None)
    if handle in (None, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    with os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), "rb") as f:
        return f.read()
