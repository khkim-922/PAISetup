"""방 하나에 공유된 것(채팅에 붙인 파일 · 글에 적힌 문서함 링크와 웹 주소)을 이 PC 가 받아 둔 글에서 뽑아 한 줄씩의 목록으로 낸다.

부르는 꼴::

    got = shared(messages)          # 방 하나의 글(``teams_cache.Message``) → ``Shared`` 의 목록, 올라온 차례
    since = first(messages)         # 이 PC 가 가진 그 방의 가장 앞 글의 때(밀리초) — 목록은 여기부터의 것이다. 글이 없으면 0

주소가 문서인지 뉴스인지는 가르지 않고 다 낸다 — 무엇이 물음에 맞나는 읽는 쪽이 고른다.
"""

from __future__ import annotations

from typing import NamedTuple

import teams_cache as T
from teams_ecm import key_in
from teams_rooms import by_people

FILE, DOCUMENT, LINK = "파일", "문서함", "링크"


class Shared(NamedTuple):
    id: int            # 그것이 붙은 글
    at: float
    who: str
    kind: str
    name: str          # 제목 없이 주소만 적은 링크면 빈 글자
    link: str
    key: str = ""      # 문서함 문서면 그 열쇠


def shared(ms: list[T.Message]) -> list[Shared]:
    return [row for m in sorted(by_people(ms), key=lambda m: m.at) for row in _in(m)]


def _in(m: T.Message) -> list[Shared]:
    files = [Shared(m.id, m.at, m.sender, FILE, name, link) for name, link in m.files]
    attached = {link for _, link in m.files}
    keys = [(name, link, key_in(link)) for name, link in m.links if link not in attached]
    return files + [Shared(m.id, m.at, m.sender, DOCUMENT if key else LINK, name, link, key) for name, link, key in keys]


def first(ms: list[T.Message]) -> float:
    return min((m.at for m in by_people(ms)), default=0)
