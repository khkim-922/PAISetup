"""봇끼리 연결할 주소를 방의 글 한 줄로 적고, 남의 봇이 올린 그 줄에서 주소를 읽는다. 글자만 본다.

부르는 꼴::

    text = written(alias, said, door)      # 방에 올릴 글 — ``said`` 는 사람이 읽을 말
    door = read(m.own)                     # 그런 글이면 ``Door``, 아니면 None
    door.meant_for(account)                # 이 회사 계정에 온 것인가

누가 보냈나는 글이 말하지 않는다 — Teams 가 그 글에 적은 보낸 이(``Message.by``)가 참이다.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from bot_marks import LINKING

TO_CHARS = 8                  # 받는 이의 회사 계정 id 에서 적는 앞자리 — 한 방의 사람을 가르기에 넉넉하다
IP = r"\d{1,3}(?:\.\d{1,3}){3}"
DOOR = re.compile(rf"\(봇 연결 ({IP}(?:,{IP})*):(\d{{1,5}})/([0-9a-f]{{32}})/([0-9a-f-]{{{TO_CHARS}}})\)")
HEAD = re.compile(re.escape(LINKING).replace(re.escape("{alias}"), r"[^\]\n]+"))


class Door(NamedTuple):
    addresses: tuple[str, ...]
    port: int
    id: str                   # 어느 부탁인가
    to: str

    def meant_for(self, account: str) -> bool:
        return account.lower().startswith(self.to)


def written(alias: str, said: str, door: Door) -> str:
    return f"{LINKING.format(alias=alias)} {said} 아래 글자는 봇끼리만 쓰는 것이라 안 보셔도 됩니다.\n(봇 연결 {','.join(door.addresses)}:{door.port}/{door.id}/{door.to[:TO_CHARS].lower()})"


def read(own: str) -> Door | None:
    found = DOOR.search(own) if HEAD.match(own) else None
    return Door(tuple(found[1].split(",")), int(found[2]), found[3], found[4]) if found else None
