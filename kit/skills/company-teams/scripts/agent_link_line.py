"""에이전트끼리 연결할 주소를 방의 글 한 줄로 적고, 남의 에이전트가 올린 그 줄에서 주소를 읽는다. 글자만 본다.

부르는 꼴::

    text = written(alias, said, door)      # 방에 올릴 글 — ``said`` 는 사람이 읽을 말
    door = read(m.own)                     # 그런 글이면 ``Door``, 아니면 None
    door.meant_for(account)                # 이 회사 계정에 온 것인가

글은 에이전트의 이름으로 선다 — 누구의 에이전트인지는 ``Door.by`` 와 ``Door.name`` 이 든다. 켠 사람의 이름으로 선 글에는 비어 있고, 그때는 Teams 가 적은 보낸 이가 그 사람이다.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from agent_marks import LINKED, LINKING

TO_CHARS = 8                  # 받는 이의 회사 계정 id 에서 적는 앞자리 — 한 방의 사람을 가르기에 넉넉하다
IP = r"\d{1,3}(?:\.\d{1,3}){3}"
DOOR = re.compile(rf"\((?:봇|에이전트) 연결 ({IP}(?:,{IP})*):(\d{{1,5}})/([0-9a-f]{{32}})/([0-9a-f-]{{{TO_CHARS}}})\)")
OWNER = re.compile(r"\(보낸 이 ([0-9a-f-]{36}) ([^()\n]{1,60})\)")
HEAD = re.compile("|".join(re.escape(head).replace(re.escape("{alias}"), r"[^\]\n]+") for head in (LINKING, LINKED)))


class Door(NamedTuple):
    addresses: tuple[str, ...]
    port: int
    id: str                   # 어느 부탁인가
    to: str
    by: str = ""              # 보낸 에이전트를 켠 사람의 회사 계정 id
    name: str = ""

    def meant_for(self, account: str) -> bool:
        return account.lower().startswith(self.to)


def written(alias: str, said: str, door: Door) -> str:
    return f"{LINKING.format(alias=alias)} {said} 아래 글자는 에이전트끼리만 쓰는 것이라 안 보셔도 됩니다.\n(봇 연결 {','.join(door.addresses)}:{door.port}/{door.id}/{door.to[:TO_CHARS].lower()})" + (f" (보낸 이 {door.by.lower()} {door.name})" if door.by and door.name else "")


def read(own: str) -> Door | None:
    found = DOOR.search(own) if HEAD.match(own) else None
    owner = OWNER.search(own)
    return Door(tuple(found[1].split(",")), int(found[2]), found[3], found[4], *(owner.groups() if owner else ())) if found else None
