"""Teams 앱(새 Teams · MSTeams 패키지)이 이 PC 에 받아 둔 채팅을 읽는 손 — 캐시를 임시 폴더로 떠서 메시지 줄로 푼다.

원천은 앱의 IndexedDB(Chromium LevelDB) 폴더 ``https_teams.microsoft.com_0.indexeddb.leveldb`` 다. 공식 형식이 아니라 앱 판이 바뀌면 칸
이름 · 꼴이 바뀔 수 있다 — 그래서 메시지 줄을 하나도 못 푼 판은(레코드를 못 풀었든 꼴이 다르든) 0 건이 아니라 ``CacheError`` 로
멈춘다(``read_cache``).

- 뜨기 — 앱이 쥔 ``LOCK`` 만 빼고 ``*.ldb`` · ``*.log`` 를 임시 폴더로 복사해 거기서 읽고, 끝나면 그 폴더를 지운다(``snapshot``). 뜨는
  사이 앱이 파일을 갈아 끼우면(압축) 다시 뜬다. 원본은 열기만 한다 — 앱이 쓰는 중이라 원본을 붙잡지 않는다
- 풀기 — ``.ldb`` 는 테이블(블록 · 색인 · Snappy 압축), ``.log`` 는 아직 테이블로 안 간 쓰기다. 둘 다 이 파일의 작은 풀이로 연다 —
  사내 PC 에 패키지를 더 깔지 않는다
- 값 — IndexedDB 값은 V8 직렬화 꼴이다. 칸 이름(한 바이트 글자 ``0x22 <길이> <이름>``) 바로 뒤의 값만 읽는다: 글자(``0x22`` · 두 바이트
  ``0x63``) · 수(``0x4e`` double). 객체 전체를 푸는 해석기는 짓지 않는다 — 쓰는 칸만 잰 꼴로 읽는다(``references/SOURCES.md``)
- 레코드 — LevelDB 열쇠마다 순번이 가장 큰 레코드 하나만 산다. 그것이 지우기면 그 열쇠는 없다(``live_values``) — 테이블 · 로그에 옛 판과
  앱이 지운 것이 함께 남는다
- 메시지 — ``clientMessageId`` 를 든 값이 메시지 한 줄이다. 같은 메시지가 열쇠를 달리해 여러 벌 남아 (방, clientMessageId) 로 하나로
  친다 — 판 번호(``version``)가 큰 판이 이긴다. 방 레코드(``rosterSummary``)는 마지막 글을 품어 메시지 칸도 들므로 방으로 먼저 가른다
- 밖으로 싼 값 — 앱이 큰 값을 blob 폴더 · 압축으로 싸 둔 것(머리 ``WRAPPED``)은 풀지 않고 센다 — 부르는 쪽이 그 수를 사람에게 댄다
- 남기지 않는다 — 풀어낸 글을 파일로 쓰지 않는다. 부르는 쪽이 받은 줄을 대화로만 낸다
"""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import struct
import tempfile
import time
from dataclasses import dataclass

PACKAGE = "MSTeams_8wekyb3d8bbwe"
DB_DIR = ("LocalCache", "Microsoft", "MSTeams", "EBWebView", "WV2Profile_tfw", "IndexedDB",
          "https_teams.microsoft.com_0.indexeddb.leveldb")
ENV_DB = "TEAMS_CACHE_DIR"        # 캐시 폴더를 바로 대는 자리 — 검사의 가짜 캐시 · 프로필이 다른 PC
SNAP_PREFIX = "company-teams-"    # 임시 폴더 이름 머리 — 남은 것이 있으면 다음 판이 지운다(``sweep_old``)
SWEEP_AFTER_S = 600               # 이만큼 지난 임시 폴더만 남은 것으로 본다 — 한 판은 1 분이 안 걸린다
COPY_TRIES = 3                    # 뜨는 사이 앱이 테이블을 갈아 끼우면 다시 뜨는 수
TEXT_TYPES = ("RichText/Html", "Text")
MESSAGE_KEY = b"clientMessageId"
TRAILER = 8                       # LevelDB 내부 열쇠의 꼬리 — 순번 7 바이트와 종류 1 바이트
PUT = 1                           # 레코드 종류 — 넣기(0 은 지우기)
WRAPPED = b"\xff\x11"            # Blink 가 큰 값을 밖(blob 폴더) · 압축으로 싼 값의 머리 — 이 손은 풀지 않고 센다
PADDING = 0x00                    # V8 이 두 바이트 글자를 짝수 자리에 맞추려 값 앞에 끼우는 바이트


class CacheError(Exception):
    """캐시를 못 찾았거나 읽었는데 메시지 꼴을 못 알아봤다 — 0 건으로 넘기지 않는다."""


@dataclass
class Message:
    conv: str
    cmid: str
    at: float          # 받은 시각 — epoch 밀리초
    sender: str
    kind: str          # messageType
    thread: str        # threadType — chat · meeting · space · …
    text: str
    deleted: bool
    version: float


# ── 자리 ────────────────────────────────────────────────────────────────────

def cache_dir() -> pathlib.Path:
    """캐시 폴더 — ``TEAMS_CACHE_DIR`` 이 있으면 그 자리, 없으면 이 사용자의 새 Teams 패키지 자리."""
    if os.environ.get(ENV_DB):
        p = pathlib.Path(os.environ[ENV_DB])
    else:
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            raise CacheError("LOCALAPPDATA 가 없다 — Windows 의 새 Teams 앱 자리를 못 찾는다")
        p = pathlib.Path(base, "Packages", PACKAGE, *DB_DIR)
    if not p.is_dir():
        raise CacheError(f"Teams 앱의 캐시 폴더가 없다: {p} — 새 Teams 앱이 이 PC 에 깔려 로그인된 적이 있어야 한다")
    return p


def sweep_old() -> None:
    """앞 판이 죽어 못 지운 임시 폴더를 지운다 — 채팅 글이 든 사본이 임시 폴더에 남지 않게. 한 판보다 젊은 폴더는 함께 도는 판의
    것이라 둔다."""
    root = pathlib.Path(tempfile.gettempdir())
    for old in root.glob(SNAP_PREFIX + "*"):
        try:
            young = time.time() - old.stat().st_mtime < SWEEP_AFTER_S
        except OSError:
            continue
        if not young:
            shutil.rmtree(old, ignore_errors=True)


class snapshot:
    """``with snapshot() as d:`` — 캐시를 임시 폴더로 떠서 그 자리를 주고, 나올 때 지운다."""

    def __enter__(self) -> pathlib.Path:
        src = cache_dir()
        sweep_old()
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix=SNAP_PREFIX))
        try:
            for _ in range(COPY_TRIES):
                if self._copy(src):
                    return self.dir
            raise CacheError("캐시를 뜨는 동안 Teams 앱이 파일을 거듭 갈아 끼웠다 — 잠시 뒤 다시 부른다")
        except BaseException:
            shutil.rmtree(self.dir, ignore_errors=True)
            raise

    def _copy(self, src: pathlib.Path) -> bool:
        """한 벌 뜬다 — 뜬 뒤 원본의 파일 목록이 뜨기 전과 같고 하나도 안 놓쳤으면 참(앱이 그 사이 압축해 갈아 끼우지 않았다)."""
        for old in self.dir.iterdir():
            old.unlink()
        before = sorted(f.name for f in src.iterdir() if f.suffix in (".ldb", ".log"))
        for name in before:
            try:
                shutil.copyfile(src / name, self.dir / name)
            except OSError:
                return False
        return sorted(f.name for f in src.iterdir() if f.suffix in (".ldb", ".log")) == before

    def __exit__(self, *exc) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)


# ── LevelDB 풀이 ────────────────────────────────────────────────────────────

def varint(b: bytes, p: int) -> tuple[int, int]:
    n = sh = 0
    while True:
        c = b[p]
        p += 1
        n |= (c & 0x7F) << sh
        sh += 7
        if c < 0x80:
            return n, p


def unsnappy(b: bytes) -> bytes:
    _, p = varint(b, 0)
    o = bytearray()
    while p < len(b):
        t = b[p]
        p += 1
        k = t & 3
        if k == 0:
            n = t >> 2
            if n >= 60:
                w = n - 59
                n = int.from_bytes(b[p:p + w], "little")
                p += w
            n += 1
            o += b[p:p + n]
            p += n
            continue
        if k == 1:
            n = ((t >> 2) & 7) + 4
            off = ((t >> 5) << 8) | b[p]
            p += 1
        elif k == 2:
            n = (t >> 2) + 1
            off = int.from_bytes(b[p:p + 2], "little")
            p += 2
        else:
            n = (t >> 2) + 1
            off = int.from_bytes(b[p:p + 4], "little")
            p += 4
        if off == 0 or off > len(o):
            raise ValueError("snappy: 어긋난 되짚기")
        for _ in range(n):
            o.append(o[-off])
    return bytes(o)


def _block(f: bytes, off: int, size: int) -> bytes:
    raw = f[off:off + size]
    return unsnappy(raw) if f[off + size] == 1 else raw


def _entries(blk: bytes):
    restarts = struct.unpack("<I", blk[-4:])[0]
    end = len(blk) - 4 - 4 * restarts
    p = 0
    key = b""
    while p < end:
        shared, p = varint(blk, p)
        own, p = varint(blk, p)
        vlen, p = varint(blk, p)
        key = key[:shared] + blk[p:p + own]
        p += own
        yield key, blk[p:p + vlen]
        p += vlen


def table_records(path: pathlib.Path):
    """``.ldb`` 테이블 하나의 레코드 — (사용자 열쇠, 순번, 종류, 값). 열쇠의 끝 8 바이트가 순번과 종류(1 넣기 · 0 지우기)다. 깨진
    블록은 건너뛴다(앱이 쓰는 중에 뜬 사본)."""
    f = path.read_bytes()
    if len(f) < 48:
        return
    foot = f[-48:]
    _, p = varint(foot, 0)
    _, p = varint(foot, p)
    io, p = varint(foot, p)
    isz, p = varint(foot, p)
    for _, handle in _entries(_block(f, io, isz)):
        o, q = varint(handle, 0)
        s, _ = varint(handle, q)
        try:
            for k, v in _entries(_block(f, o, s)):
                if len(k) >= TRAILER:
                    tail = int.from_bytes(k[-TRAILER:], "little")
                    yield k[:-TRAILER], tail >> 8, tail & 0xFF, v
        except (ValueError, IndexError, struct.error):
            continue


def log_records(path: pathlib.Path):
    """``.log`` 하나의 레코드 — 조각을 이어 쓰기 묶음으로 풀고, 묶음 안의 넣기 · 지우기를 (사용자 열쇠, 순번, 종류, 값)으로 낸다."""
    data = path.read_bytes()
    batch = bytearray()
    p = 0
    while p + 7 <= len(data):
        block_left = 32768 - (p % 32768)
        if block_left < 7:
            p += block_left
            continue
        length = int.from_bytes(data[p + 4:p + 6], "little")
        kind = data[p + 6]
        frag = data[p + 7:p + 7 + length]
        p += 7 + length
        if kind == 0 and length == 0:
            continue
        if kind in (1, 2):           # 온 묶음 · 첫 조각
            batch = bytearray(frag)
        else:                        # 가운데 · 끝 조각
            batch += frag
        if kind in (1, 4):
            yield from _batch_records(bytes(batch))
            batch = bytearray()


def _batch_records(b: bytes):
    if len(b) < 12:
        return
    seq = int.from_bytes(b[:8], "little")
    count = struct.unpack("<I", b[8:12])[0]
    p = 12
    try:
        for i in range(count):
            tag = b[p]
            p += 1
            klen, p = varint(b, p)
            k = b[p:p + klen]
            p += klen
            v = b""
            if tag == PUT:
                vlen, p = varint(b, p)
                v = b[p:p + vlen]
                p += vlen
            yield k, seq + i, tag, v
    except IndexError:
        return


# ── 값의 칸 ─────────────────────────────────────────────────────────────────

def _field_at(v: bytes, key: bytes) -> int:
    return v.find(b"\x22" + bytes([len(key)]) + key)


def text_field(v: bytes, key: bytes) -> str | None:
    i = _field_at(v, key)
    if i < 0:
        return None
    j = i + 2 + len(key)
    while j < len(v) and v[j] == PADDING:
        j += 1
    if j >= len(v):
        return None
    t = v[j]
    if t not in (0x22, 0x63):
        return None
    n, p = varint(v, j + 1)
    raw = v[p:p + n]
    if t == 0x63:
        return raw.decode("utf-16-le", "replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def number_field(v: bytes, key: bytes) -> float | None:
    i = _field_at(v, key)
    if i < 0:
        return None
    j = i + 2 + len(key)
    while j < len(v) and v[j] == PADDING:
        j += 1
    if v[j:j + 1] != b"\x4e" or j + 9 > len(v):
        return None
    return struct.unpack("<d", v[j + 1:j + 9])[0]


TAG = re.compile(r"<[^>]+>")
SPACE = re.compile(r"\s+")
ENTITIES = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'"}


def plain(html: str) -> str:
    s = TAG.sub(" ", html)
    for k, r in ENTITIES.items():
        s = s.replace(k, r)
    return SPACE.sub(" ", s).strip()


def message_of(v: bytes) -> Message | None:
    if MESSAGE_KEY not in v:
        return None
    at = number_field(v, b"originalArrivalTime")
    conv = text_field(v, b"conversationId")
    if not at or not conv:
        return None
    body = text_field(v, b"content") or ""
    return Message(
        conv=conv,
        cmid=text_field(v, MESSAGE_KEY) or str(at),
        at=at,
        sender=text_field(v, b"imDisplayName") or "",
        kind=text_field(v, b"messageType") or "",
        thread=text_field(v, b"threadType") or "",
        text=plain(body),
        deleted=(number_field(v, b"deletionTime") or 0) > 0 or (number_field(v, b"deleteTime") or 0) > 0,
        version=_version(v),
    )


@dataclass
class Room:
    conv: str
    topic: str
    members: list[str]     # 캐시의 방 레코드에 든 참여자 이름 — 1:1 방은 상대 한 사람이다
    version: float = 0.0


ROOM_KEY = b"rosterSummary"      # 이 칸을 든 값이 방 레코드다
ROOM_ID = "19:"                   # 방 열쇠의 머리 — 레코드의 다른 id(사람 · 앱)와 가른다


def _all_texts(v: bytes, key: bytes) -> list[str]:
    tag = b"\x22" + bytes([len(key)]) + key
    out = []
    for m in re.finditer(re.escape(tag), v):
        s = text_field(v[m.start():], key)
        if s:
            out.append(s)
    return out


def room_of(v: bytes) -> Room | None:
    if ROOM_KEY not in v:
        return None
    conv = next((x for x in _all_texts(v, b"id") if x.startswith(ROOM_ID)), None)
    if not conv:
        return None
    return Room(conv=conv, topic=text_field(v, b"topic") or "", members=_all_texts(v, b"displayName"), version=_version(v))


def live_values(d: pathlib.Path) -> tuple[list[bytes], int]:
    """떠 온 폴더의 산 값과 읽은 레코드 수 — 열쇠마다 순번이 가장 큰 레코드 하나만 서고, 그것이 지우기면 그 열쇠는 없다. 테이블 ·
    로그에 같은 열쇠의 옛 판과 앱이 지운 것이 함께 남기 때문이다."""
    latest: dict[bytes, tuple[int, int, bytes]] = {}
    seen = 0
    for f in sorted(d.glob("*.ldb")) + sorted(d.glob("*.log")):
        records = table_records(f) if f.suffix == ".ldb" else log_records(f)
        try:
            for k, seq, kind, v in records:
                seen += 1
                old = latest.get(k)
                if old is None or seq > old[0]:
                    latest[k] = (seq, kind, v)
        except (ValueError, IndexError, struct.error):
            continue
    return [v for _, kind, v in latest.values() if kind == PUT], seen


def _version(v: bytes) -> float:
    """판 번호 — 앱은 글자(밀리초 시각)로 적는다. 못 읽으면 0 이라 다른 판에 진다."""
    raw = text_field(v, b"version")
    try:
        return float(raw) if raw else 0.0
    except ValueError:
        return 0.0


@dataclass
class Cache:
    messages: list[Message]      # (방, clientMessageId) 하나에 큰 판 하나 · 받은 시각 차례
    rooms: dict[str, Room]       # 방 열쇠마다 큰 판 하나 — 방 레코드가 없는 방(앱이 아직 안 받은 방)은 빠진다
    wrapped: int                 # 밖으로 싸 둔 큰 값의 수 — 이 손이 안 읽은 값이다(긴 글 한 줄일 수 있다)


def read_cache(d: pathlib.Path) -> Cache:
    """떠 온 폴더를 한 번 훑어 메시지 줄과 방 레코드를 낸다. 메시지를 하나도 못 알아보면 ``CacheError`` 다 — 레코드를 하나도 못 풀었든,
    풀었는데 꼴이 다르든 0 건으로 넘기지 않는다."""
    if not any(d.glob("*.ldb")) and not any(d.glob("*.log")):
        raise CacheError("캐시 폴더에 테이블(.ldb) · 로그(.log)가 없다")
    values, seen = live_values(d)
    best: dict[tuple[str, str], Message] = {}
    rooms: dict[str, Room] = {}
    wrapped = 0
    for v in values:
        if v.startswith(WRAPPED):
            wrapped += 1
            continue
        r = room_of(v)                 # 방 레코드가 먼저다 — 마지막 글을 품은 방 레코드도 메시지 칸을 든다
        if r is not None:
            if r.conv not in rooms or r.version >= rooms[r.conv].version:
                rooms[r.conv] = r
            continue
        m = message_of(v)
        if m is not None:
            k = (m.conv, m.cmid)
            old = best.get(k)
            if old is None or m.version >= old.version:
                best[k] = m
    if not best:
        raise CacheError(f"캐시 레코드 {seen} 개를 읽었는데 메시지를 하나도 못 알아봤다 — Teams 앱 판이 바뀌어 꼴이 달라졌을 수 있다")
    return Cache(sorted(best.values(), key=lambda m: m.at), rooms, wrapped)
