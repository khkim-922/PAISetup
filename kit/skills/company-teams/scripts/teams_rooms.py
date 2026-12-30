"""캐시에서 푼 글을 방과 사람의 말로 가린다 — 채팅 명령(``company_teams``)과 Teams 에이전트가 함께 쓴다. 파일도 망도 안 연다.

부르는 꼴::

    conv, names = people_in("나", messages, rooms)   # (방 열쇠, 사람이 알아볼 그 방의 이름) — 캐시에 없는 방이면 Refused
    conv = room_key(room)                            # 사람이 부른 말을 방 열쇠로
    here = posted(messages)                          # 방에 지금 서 있는 것 — Teams 가 남긴 통화 기록도 든다. 어느 방이 있나는 이것으로 본다
    said = by_people(messages)                       # 그 가운데 사람이 올린 글 — 글자나 파일 이름을 보일 수 있는 것은 shown, 나머지는 wordless
    ids = ids_in(conv, messages, rooms)              # 그 방 사람의 이름 → 회사 계정 id
    when = stamp(message.at)                         # 앱 화면과 같은, 이 PC 의 시각
"""

from __future__ import annotations

import re
from datetime import datetime

import teams_cache as T

SELF_CHAT = "48:notes"     # 나 자신과의 채팅 — 방 레코드가 없다
APP_PREFIX = "48:"        # 앱이 제 일에 쓰는 자리의 머리 — 임시저장함(48:drafts) · 멘션 · 알림. 사람이 말하는 방은 SELF_CHAT 하나다
SELF_WORD = "나"           # 사람이 그 방을 부르는 말
SYSTEM_PREFIX = "ThreadActivity/"   # 사람 · 주제 바뀜 같은 방 알림 — 글 줄에 안 싣는다
CALL_PREFIX = "Event/"     # 통화 · 회의의 시작과 끝 — 글자가 없으면 올린 것이 아니다
NO_ROOM = "그 방이 캐시에 없다: {room}"
ROOM_AGAIN = "rooms 로 방 열쇠를 다시 본다"


class Refused(Exception):
    """인자가 틀렸다 — 종료 2 와 그 까닭 한 줄로 맺는다."""


def no_room(conv: str) -> Refused:
    return Refused(f"{NO_ROOM.format(room=conv)} — {ROOM_AGAIN}")


def stamp(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M")


def posted(ms: list[T.Message]) -> list[T.Message]:
    """지금 방에 서 있는 것 — 사람이 올린 글과, 통화 · 녹화 · 전사가 남긴 기록. 아무도 말하지 않은 회의의 방은 기록으로만 선다."""
    return [m for m in ms if not m.deleted and not m.kind.startswith(SYSTEM_PREFIX) and (m.text or not m.kind.startswith(CALL_PREFIX))]


def by_people(ms: list[T.Message]) -> list[T.Message]:
    """사람이 올린 글 — 글자가 없는 그림 · 파일도 든다. 통화 기록은 ``teams_calls`` 가 읽는다."""
    return [m for m in posted(ms) if not m.raw]


def shown(ms: list[T.Message]) -> list[T.Message]:
    return [m for m in by_people(ms) if m.text or m.files]


def wordless(ms: list[T.Message]) -> list[T.Message]:
    """사람이 올린 글 가운데 보일 것이 없는 것 — 그림이거나, 이름을 못 읽은 파일이다."""
    return [m for m in by_people(ms) if not m.text and not m.files]


def _bare(text: str) -> str:
    return "".join(text.split()).lower()


def has(text: str, word: str) -> bool:
    """``text`` 에 ``word`` 가 드나 — 띄어쓰기와 대소문자는 안 가리고, ``워크샵|워크숍|MT`` 처럼 ``|`` 로 이은 것은 하나만 들면 된다. 빈 말은 어디에나 든다."""
    ways, text = [w for w in map(_bare, word.split("|")) if w], _bare(text)
    return not ways or any(w in text for w in ways)


def worded(m: T.Message, words: list[str]) -> bool:
    """글자와 붙은 파일의 이름에 ``words`` 가 다 드나."""
    said = "\n".join((m.text, *(name for name, _ in m.files)))
    return all(has(said, w) for w in words)


def kind_of(conv: str, thread: str) -> str:
    if "meeting_" in conv or thread == "meeting":
        return "meeting"
    if conv.endswith("@unq.gbl.spaces"):
        return "1:1"
    return "group"


def room_key(room: str) -> str:
    return SELF_CHAT if room == SELF_WORD else room


def spoken_in(conv: str) -> bool:
    """사람이 말하는 방인가 — 앱이 제 일에 쓰는 자리면 거짓. 임시저장함에는 입력칸에 치다 만 글이 내가 보낸 글과 같은 꼴로 선다."""
    return conv == SELF_CHAT or not conv.startswith(APP_PREFIX)


def title_names(room: T.Room) -> set[str]:
    """Teams 창 제목이 그 방일 때 드는 이름 — 1:1 은 상대, 그 밖은 방 이름."""
    names = room.members if kind_of(room.conv, "") == "1:1" else [room.topic]
    return {" ".join(n.split()) for n in names if n}


ONE_TO_ONE = re.compile(r"19:([0-9a-f-]{36})_([0-9a-f-]{36})@unq\.gbl\.spaces")     # 1:1 방 열쇠는 두 사람의 id 다


def ids_in(conv: str, ms: list[T.Message], rooms: dict[str, T.Room]) -> dict[str, str]:
    """그 방 사람의 이름 → 회사 계정 id. 앱이 글에 적은 보낸 이의 id 와 1:1 방 열쇠에서 읽는다 — 못 읽은 사람은 빠진다."""
    mine = {m.by for m in ms if m.mine and m.by}
    said = {m.sender: m.by for m in ms if m.sender and m.by}
    room = rooms.get(conv)
    names = {*(room.members if room else ()), *(m.sender for m in ms if m.conv == conv)}
    ids = {n: said[n] for n in names if n in said}
    pair = ONE_TO_ONE.fullmatch(conv)
    other = [i for i in pair.groups() if i not in mine] if pair and mine else []
    if len(other) == 1 and room and len(room.members) == 1:
        ids[room.members[0]] = other[0]
    return ids


def people_in(room: str, ms: list[T.Message], rooms: dict[str, T.Room]) -> tuple[str, list[str]]:
    """(방 열쇠, 사람이 알아볼 그 방의 이름) — 캐시에 없는 열쇠는 거절한다."""
    conv = room_key(room)
    here = [m for m in posted(ms) if m.conv == conv]
    if conv == SELF_CHAT:
        return conv, ["나에게 채팅"]
    if conv in rooms:
        r = rooms[conv]
        return conv, sorted(title_names(r)) or r.members
    if not here:
        raise no_room(conv)
    return conv, sorted({m.sender for m in here if m.sender})
