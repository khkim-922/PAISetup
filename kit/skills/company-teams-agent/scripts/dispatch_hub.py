"""켠 사람과의 1:1 채팅을 맡은 파견(지휘소)을 세워 두고, 켠 사람이 부르는 이름을 파견서에 맞춘다.

부르는 꼴::

    settle()      # 지켜보는 손이 뜰 때와 이름을 정한 바로 뒤, 파견 명령 앞에 부른다 — 맞출 것이 없으면 아무것도 안 한다
"""

from __future__ import annotations

from dataclasses import replace

import agent_settings as S
import dispatch_book as B
import teams_rooms as R
from dispatch_sheet import BACK, HEAVY, OWNER, PROGRAM, Sheet, weighed

HERE, DOES = "켠 사람과의 1:1 채팅", "켠 사람이 시키는 일을 하고, 다른 방의 파견을 보내고 바꾸고 거둔다"


def settle() -> None:
    name = S.alias_of(R.SELF_CHAT).replace(" ", "")
    with B.writing():
        if not (B.folder(B.HUB) / B.SHEET).is_file():
            with B.edit(B.HUB) as state:
                state.since = B.heard_from()
            B.write(weighed(Sheet(B.HUB, name, HERE, R.SELF_CHAT, role=DOES, listens=OWNER), HEAVY), PROGRAM, "지휘소를 세웠다")
        elif (was := B.one(B.HUB).name) != name:
            for sheet in B.every():      # 나의 에이전트를 그 이름으로 보낸 파견도 새 이름으로 듣는다
                if sheet.id == B.HUB or sheet.name == was and not sheet.bot and sheet.state != BACK:
                    B.write(replace(sheet, name=name), PROGRAM, f"이름을 {name} 으로 맞췄다")
