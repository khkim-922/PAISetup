"""Teams 앱(새 Teams · MSTeams 패키지)이 이 PC 에 받아 둔 채팅의 꼴 — 캐시 파일의 바이트를 메시지 줄과 방으로 푼다. 파일을 읽고 푼
것을 들고 있는 일은 ``teams_shelf`` 가 한다.

원천은 앱의 IndexedDB(Chromium LevelDB) 폴더 ``https_teams.microsoft.com_0.indexeddb.leveldb`` 다. 공식 형식이 아니라 앱 판이 바뀌면 칸
이름 · 꼴이 바뀔 수 있다 — 그래서 메시지 줄을 하나도 못 푼 판은(레코드를 못 풀었든 꼴이 다르든) 0 건이 아니라 ``CacheError`` 로
멈춘다(``gathered``).

- 풀기 — ``.ldb`` 는 테이블(블록 · 색인 · Snappy 압축), ``.log`` 는 아직 테이블로 안 간 쓰기다. 둘 다 이 파일의 작은 풀이로 연다 —
  사내 PC 에 패키지를 더 깔지 않는다
- 값 — IndexedDB 값은 V8 직렬화 꼴이다. 칸 이름(한 바이트 글자 ``0x22 <길이> <이름>``) 바로 뒤의 값만 읽는다: 글자(``0x22`` · 두 바이트
  ``0x63``) · 수(``0x4e`` double). 객체 전체를 푸는 해석기는 짓지 않는다 — 쓰는 칸만 잰 꼴로 읽는다(``references/SOURCES.md``)
- 레코드 — LevelDB 열쇠마다 순번이 가장 큰 레코드 하나만 산다. 그것이 지우기면 그 열쇠는 없다(``gathered``) — 테이블 · 로그에 옛 판과
  앱이 지운 것이 함께 남는다
- 메시지 — ``clientMessageId`` 를 든 값이 메시지 한 줄이다. 같은 메시지가 열쇠를 달리해 여러 벌 남아 (방, clientMessageId) 로 하나로
  친다 — 판 번호(``version``)가 큰 판이 이긴다. 방 레코드(``ROOM_KEYS``)는 마지막 글을 품어 메시지 칸도 들므로 방으로 먼저 가른다
- 밖으로 싼 값 — 앱이 큰 값을 blob 폴더 · 압축으로 싸 둔 것(머리 ``WRAPPED``)은 풀지 않고 센다 — 부르는 쪽이 그 수를 사람에게 댄다
- 남기지 않는다 — 풀어낸 글을 파일로 쓰지 않는다. 부르는 쪽이 받은 줄을 대화로만 낸다
"""

from __future__ import annotations

import contextlib
import html
import json
import re
import struct
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

MESSAGE_KEY = b"clientMessageId"
TRAILER = 8                       # LevelDB 내부 열쇠의 꼬리 — 순번 7 바이트와 종류 1 바이트
PUT = 1                           # 레코드 종류 — 넣기(0 은 지우기)
WRAPPED = b"\xff\x11"            # Blink 가 큰 값을 밖(blob 폴더) · 압축으로 싼 값의 머리 — 이 손은 풀지 않고 센다
KEPT_RAW = ("Event/Call", "RichText/Media_Call")      # 통화의 시작 · 끝, 녹화, 전사 — 뜻이 글자가 아니라 꾸밈(칸 · 속성)에 든 글의 종류 머리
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
    text: str          # 답장 상자를 뗀 글
    words: str         # 답장 · 전달 · 따옴 상자를 다 뗀, 보낸 사람이 친 말 — 줄바꿈까지 그대로
    quoted: int        # 답장이면 원글의 id, 아니면 0
    preview: str       # 답장 상자에 앱이 넣은 원글 미리보기 — 잘리거나 비기도 한다
    deleted: bool
    version: float
    mine: bool = False   # 이 PC 의 사용자가 보낸 글 — 앱이 그 레코드에 적은 표지
    by: str = ""         # 보낸 사람의 회사 계정 id — 앱이 안 적었으면 빈 글자
    pictured: bool = False                    # 보낸 사람이 붙인 그림이 있다 — 스티커 · 움직이는 그림도 든다
    files: tuple[tuple[str, str], ...] = ()   # 붙은 파일마다 (이름, 링크) — 앱이 적은 꼴을 못 알아보면 비어 있다
    links: tuple[tuple[str, str], ...] = ()   # 글에 적힌 웹 주소마다 (제목, 주소) — 주소만 적었으면 제목이 빈 글자다. 답장 상자의 것은 없다
    boxed: str = ""                           # 답장 상자 말고 함께 든 상자의 글 — 전달하거나 따온 남의 글
    pictures: tuple[str, ...] = ()            # 붙인 그림마다 화면 캐시에서 찾을 id(그림을 꺼내는 것은 스킬 company-teams-agent 의 ``agent_picture_cache``) — 아직 보내는 중이면 빈 글자, 스티커 · 움직이는 그림은 없다
    raw: str = ""                             # 통화 글(``KEPT_RAW``)만 드는 본문 그대로 — 읽는 것은 ``teams_calls`` 다. 다른 글은 빈 글자다

    @property
    def own(self) -> str:
        """``words`` 를 한 줄로."""
        return SPACE.sub(" ", self.words).strip()

    @property
    def attached(self) -> bool:
        """친 말 말고 AI 가 열어 볼 것(파일 · 그림)이 붙었나 — 스티커 · 움직이는 그림은 아니다."""
        return bool(self.files or self.pictures)

    @property
    def id(self) -> int:
        """공식 API · 웹 화면 · 답장 상자가 이 글을 가리키는 번호 — 받은 시각과 같다(``cmid`` 가 아니다)."""
        return int(self.at)


# ── LevelDB 풀이 ────────────────────────────────────────────────────────────

Record = tuple[bytes, int, int, bytes]      # 사용자 열쇠 · 순번 · 종류 · 값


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


def _table_records(f: bytes) -> Iterator[Record]:
    """``.ldb`` 테이블 하나의 레코드 — (사용자 열쇠, 순번, 종류, 값). 열쇠의 끝 8 바이트가 순번과 종류(1 넣기 · 0 지우기)다. 깨진
    블록은 건너뛴다(앱이 쓰는 중에 뜬 사본)."""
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


def _log_batches(data: bytes, start: int) -> Iterator[tuple[bytes, int]]:
    """``.log`` 의 쓰기 묶음마다 (조각을 이은 묶음, 그 끝 자리) — ``data`` 는 파일의 ``start`` 자리부터의 바이트다. 앱이 쓰는 중이라 덜 온 끝은
    내지 않는다."""
    batch = bytearray()
    p, end = start, start + len(data)
    while p + 7 <= end:
        block_left = 32768 - (p % 32768)
        if block_left < 7:
            p += block_left
            continue
        head = data[p - start:p - start + 7]
        length, kind = int.from_bytes(head[4:6], "little"), head[6]
        if p + 7 + length > end:
            return
        frag = data[p - start + 7:p - start + 7 + length]
        p += 7 + length
        if kind == 0 and length == 0:
            continue
        if kind in (1, 2):           # 온 묶음 · 첫 조각
            batch = bytearray(frag)
        else:                        # 가운데 · 끝 조각
            batch += frag
        if kind in (1, 4):
            yield bytes(batch), p
            batch = bytearray()


def _batch_records(b: bytes) -> Iterator[Record]:
    """묶음 안의 넣기 · 지우기."""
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


def true_field(v: bytes, key: bytes) -> bool:
    i = _field_at(v, key)
    return i >= 0 and v[i + 2 + len(key):i + 3 + len(key)] == b"T"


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
QUOTE = re.compile(r"<blockquote\b[^>]*>(?:(?!<blockquote\b).)*?</blockquote>", re.S | re.I)   # 가장 안쪽 인용 하나
QUOTES = re.compile(r"<blockquote\b.*(?:</blockquote>|$)", re.S | re.I)      # 첫 인용의 머리부터 끝 인용의 꼬리까지
QUOTE_OPEN = re.compile(r"<blockquote\b.*", re.S | re.I)                                       # 안 닫힌 인용 — 끝까지 인용으로 친다
LINKED = re.compile(r"""<a\b[^>]*\bhref=["']([^"']+)["'][^>]*>(.*?)</a>""", re.I | re.S)
ADDRESS = re.compile(r"https?://[^\s<>\"']+")
AFTER_ADDRESS = ".,;:!?)]}」』”’"                # 주소 뒤에 붙은 글의 부호
WRITTEN = (                                    # 꾸밈을 글자로 — 이 차례다. 나머지 꾸밈은 벗긴다
    (SPACE, " "),
    (LINKED, lambda m: m[2] if plain(m[2]) == html.unescape(m[1]) else f"{m[2]} ({m[1]})"),
    (re.compile(r"""<(?:emoji\b|img\b(?=[^>]*schema\.skype\.com/Emoji))[^>]*\balt=["']([^"']*)["'][^>]*>""", re.I), r"\1"),
    (re.compile(r" ?<li\b[^>]*> ?", re.I), "- "),
    (re.compile(r" ?(?:<br ?/?>|</(?:p|div|li|tr|pre|h[1-6])>) ?", re.I), "\n"),
    (re.compile(r" ?</t[dh]> ?", re.I), "\t"))
PICTURE = re.compile(r"<img\b(?![^>]*schema\.skype\.com/Emoji)", re.I)
ATTACHED = re.compile(r"""<img\b(?![^>]*schema\.skype\.com/Emoji)[^>]*?\bsrc=["'](?:blob:|[^"']*/objects/([\w.-]+)/)""", re.I)      # 붙인 그림 — 보내는 동안은 ``blob:`` 이다가 보관소의 주소로 바뀐다
BEFORE_CALL = re.compile("^[\\s\u2600-\u27bf\ufe0f\u200d\U0001f000-\U0001faff]+(?=!\\w)")      # 부르는 말 앞의 이모티콘 — 따옴표나 글머리표 뒤의 것은 부른 말이 아니라 보기다
REPLY = re.compile(r"""<blockquote\b(?=[^>]*\bitemtype=["']http://schema\.skype\.com/Reply["'])[^>]*?\bitemid=["'](\d+)["'][^>]*>(.*?)(?:</blockquote>|$)""",
                   re.S | re.I)
PREVIEW = re.compile(r"""<p\b[^>]*itemprop=["']preview["'][^>]*>(.*?)</p>""", re.S | re.I)


def plain(body: str) -> str:
    return SPACE.sub(" ", html.unescape(TAG.sub(" ", body))).strip()


def own_part(body: str) -> str:
    """이 글에서 보낸 사람의 몫만 — 답장 · 전달 · 따옴 상자를 다 뗀다. 남의 말이 여기 섞이면 남이 부른 것에 에이전트가 움직인다."""
    n = 1
    while n:
        body, n = QUOTE.subn(" ", body)
    return QUOTE_OPEN.sub(" ", body)


def as_typed(body: str) -> str:
    """꾸밈을 벗긴 글자 — 문단 · 목록 · 링크의 주소 · 이모티콘은 글자로 남긴다."""
    if not TAG.search(body):                       # 꾸밈 없는 글 — 줄바꿈이 글자로 온다
        return html.unescape(body).strip()
    for shape, as_text in WRITTEN:
        body = shape.sub(as_text, body)
    lines = html.unescape(TAG.sub("", body)).replace("\xa0", " ").split("\n")
    return BEFORE_CALL.sub("", "\n".join(line.rstrip() for line in lines).strip())


def split_reply(body: str) -> tuple[str, int, str]:
    """답장이면 (답장 상자를 뗀 본문, 원글의 id, 앱이 넣은 원글 미리보기), 아니면 (본문, 0, ""). 상자가 글 머리에 없어도 뗀다."""
    m = REPLY.search(body)
    if not m:
        return body, 0, ""
    preview = PREVIEW.search(m.group(2))
    return body[:m.start()] + " " + body[m.end():], int(m.group(1)), plain(preview.group(1)) if preview else ""


PERSON = re.compile(r"8:orgid:([0-9a-f-]{36})", re.I)     # 회사 계정 하나를 가리키는 꼴


def person_of(v: bytes) -> str:
    m = PERSON.fullmatch(text_field(v, b"creator") or "")
    return m[1].lower() if m else ""


def files_of(v: bytes) -> tuple[tuple[str, str], ...]:
    """붙은 파일의 (이름, 링크) — ``files`` 칸의 JSON 글자에서 읽는다. 이름이나 링크를 못 알아본 것은 싣지 않고, 그 글은
    글자 없는 글로 세어진다."""
    try:
        rows = json.loads(text_field(v, b"files") or "[]")
    except ValueError:
        return ()
    found = []
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict):
            continue
        info = row["fileInfo"] if isinstance(row.get("fileInfo"), dict) else {}
        name = row.get("fileName") or row.get("title")
        link = info.get("shareUrl") or info.get("fileUrl") or row.get("objectUrl")
        if name and str(link).startswith("https://"):
            found.append((str(name), link))
    return tuple(found)


def links_of(body: str) -> tuple[tuple[str, str], ...]:
    """글에 적힌 웹 주소의 (제목, 주소) — 같은 주소는 하나로, 제목이 있는 쪽을 남긴다."""
    if "http" not in body:
        return ()
    found: dict[str, str] = {}
    for m in LINKED.finditer(body):
        url, title = html.unescape(m[1]), plain(m[2])
        if ADDRESS.match(url):
            found[url] = found.get(url) or ("" if ADDRESS.match(title) else title)
    for url in ADDRESS.findall(html.unescape(TAG.sub(" ", LINKED.sub(" ", body)))):
        found.setdefault(url.rstrip(AFTER_ADDRESS), "")
    return tuple((title, url) for url, title in found.items())


def message_of(v: bytes) -> Message | None:
    if MESSAGE_KEY not in v:
        return None
    at = number_field(v, b"originalArrivalTime")
    conv = text_field(v, b"conversationId")
    if not at or not conv:
        return None
    body = text_field(v, b"content") or ""
    said, quoted, preview = split_reply(body)
    own, boxes = own_part(body), QUOTES.search(said)
    kind = text_field(v, b"messageType") or ""
    return Message(
        conv=conv,
        cmid=text_field(v, MESSAGE_KEY) or str(at),
        at=at,
        sender=text_field(v, b"imDisplayName") or "",
        kind=kind,
        thread=text_field(v, b"threadType") or "",
        text=plain(said),
        words=as_typed(own),
        quoted=quoted,
        preview=preview,
        deleted=(number_field(v, b"deletionTime") or 0) > 0 or (number_field(v, b"deleteTime") or 0) > 0,
        version=_version(v),
        mine=true_field(v, b"isSentByCurrentUser"),
        by=person_of(v),
        pictured=bool(PICTURE.search(own)),
        files=files_of(v),
        links=links_of(said) if not kind.startswith(KEPT_RAW) else (),
        boxed=as_typed(boxes[0]) if boxes else "",
        pictures=tuple(m[1] or "" for m in ATTACHED.finditer(own)),
        raw=body if kind.startswith(KEPT_RAW) else "",
    )


@dataclass
class Room:
    conv: str
    topic: str
    members: list[str]     # 캐시의 방 레코드에 든 참여자 이름 — 1:1 방은 상대 한 사람이다
    version: float = 0.0
    exchange: str = ""     # 회의 방이면 그 회의의 Exchange 항목 id(``threadProperties.meeting``)


ROOM_KEYS = (b"rosterSummary", b"memberInfoForConversation")   # 어느 하나를 든 값이 방 레코드다 — 상대가 먼저 연 1:1 방은 앞 칸 없이 뒤 칸만 들고 서기도 한다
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
    if not any(key in v for key in ROOM_KEYS):
        return None
    conv = next((x for x in _all_texts(v, b"id") if x.startswith(ROOM_ID)), None)
    if not conv:
        return None
    return Room(conv=conv, topic=text_field(v, b"topic") or "", members=_all_texts(v, b"displayName"), version=_version(v), exchange=text_field(v, b"exchangeId") or "")


Item = Message | Room | bytes | None                # 읽은 값 — ``WRAPPED`` 는 싸 둔 값, None 은 우리가 안 쓰는 값
Row = tuple[bytes, int, int, Item]                  # 사용자 열쇠 · 순번 · 종류 · 읽은 값


def keep_newest(best: dict[tuple[str, str], Message], m: Message) -> None:
    """같은 글의 옛 판과 새 판이 함께 남는다 — 판이 큰 쪽을 남긴다."""
    old = best.get((m.conv, m.cmid))
    if old is None or m.version >= old.version:
        best[(m.conv, m.cmid)] = m


def _value(v: bytes) -> Item:
    """값 하나를 읽는다 — 방 레코드가 먼저다: 마지막 글을 품은 방 레코드도 메시지 칸을 든다."""
    if v.startswith(WRAPPED):
        return WRAPPED
    return room_of(v) or message_of(v)


def table_rows(data: bytes) -> list[Row]:
    """테이블 하나를 푼 줄들 — 깨진 자리부터는 버린다(앱이 쓰는 중이다)."""
    rows: list[Row] = []
    try:
        for k, seq, kind, v in _table_records(data):
            rows.append((k, seq, kind, _value(v)))
    except (ValueError, IndexError, struct.error):
        pass
    return rows


def log_rows(data: bytes, start: int) -> tuple[list[Row], int]:
    """로그의 ``start`` 자리부터를 푼 줄들과, 다 온 묶음의 끝 자리 — 다음에는 거기서부터 읽는다. 못 푸는 묶음은 건너뛴다 —
    거기서 멈추면 그 뒤의 글을 영영 못 듣는다."""
    rows: list[Row] = []
    for batch, end in _log_batches(data, start):
        with contextlib.suppress(ValueError, IndexError, struct.error):
            rows += [(k, seq, kind, _value(v)) for k, seq, kind, v in _batch_records(batch)]
        start = end
    return rows, start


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


def messages_in(items: Iterable[Item]) -> list[Message]:
    """받은 시각 차례의 글 — 같은 글은 큰 판 하나다."""
    best: dict[tuple[str, str], Message] = {}
    for item in items:
        if isinstance(item, Message):
            keep_newest(best, item)
    return sorted(best.values(), key=lambda m: m.at)


def gathered(rows: Iterable[Row]) -> Cache:
    """푼 줄들에서 산 것만 모은다 — 열쇠마다 순번이 가장 큰 줄 하나만 서고, 그것이 지우기면 그 열쇠는 없다. 메시지를 하나도 못 알아보면
    ``CacheError`` 다 — 레코드를 하나도 못 풀었든, 풀었는데 꼴이 다르든 0 건으로 넘기지 않는다."""
    latest: dict[bytes, Row] = {}
    seen = 0
    for row in rows:
        seen += 1
        old = latest.get(row[0])
        if old is None or row[1] > old[1]:
            latest[row[0]] = row
    items = [item for _, _, kind, item in latest.values() if kind == PUT]
    rooms: dict[str, Room] = {}
    for r in items:
        if isinstance(r, Room) and (r.conv not in rooms or r.version >= rooms[r.conv].version):
            rooms[r.conv] = r
    best = messages_in(items)
    if not best:
        raise CacheError(f"캐시 레코드 {seen} 개를 읽었는데 메시지를 하나도 못 알아봤다 — Teams 앱 판이 바뀌어 꼴이 달라졌을 수 있다")
    return Cache(best, rooms, sum(item is WRAPPED for item in items))
