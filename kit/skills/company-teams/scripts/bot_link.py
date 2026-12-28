"""봇끼리 부탁하고 받는 일의 손 — 방의 글에서 주소와 허락을 듣고, 부탁마다 부탁하는 쪽(``bot_link_ask``) · 받는 쪽(``bot_link_do``) · 두 PC 를 잇는 쪽(``bot_link_reach``)을 차례로 부른다.

부르는 꼴::

    links = Links(floor, hear)                   # ``hear`` 는 ``bot_link_ask`` 의 것
    links.takes(m)                               # 이 글이 봇끼리의 일이면 맡고 참
    links.ask(conv, session, m, favor)           # 대화가 적은 부탁을 건다 — 방에 할 말
    links.tick()                                 # 지켜보는 판마다
    links.quiet() · links.close()
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable

import bot_link_line as L
import bot_link_words as W
import bot_settings as S
import teams_cache as T
from bot_link_ask import Asker, Favor
from bot_link_book import KEPT_S, NEW, Book, Link
from bot_link_do import Doer
from bot_link_reach import Reach
from bot_work_floor import Floor
from teams_shelf import shelf


class Links:
    def __init__(self, floor: Floor, hear: Callable[[Link, str], bool | None]) -> None:
        self._state, self._book = floor.state, Book()
        self._asker, self._doer = Asker(self._book, floor.voice, hear), Doer(self._book, floor)
        self._reach = Reach(self._book, lambda link: W.line(link.who, link.words) if link.asks else W.LINE_BACK.format(who=link.who))
        self.ask: Callable[[str, str, T.Message, Favor], str] = self._asker.ask
        self._unsure: list[tuple[T.Message, L.Door]] = []      # 내 계정을 아직 몰라 누구에게 온 것인지 못 가린 글
        self._doer.recover()

    def takes(self, m: T.Message) -> bool:
        if not m.mine and (door := L.read(m.own)):
            self._door(m, door)
            return True
        if m.cmid in self._state["done"] or not self._doer.answered(m):
            return False
        S.answered(self._state, m.cmid)
        return True

    def _door(self, m: T.Message, door: L.Door) -> None:
        """남의 봇이 주소를 알렸다 — 아는 부탁이면 그리로 두드리고, 내게 온 새 부탁이면 장부에 세운다. 끈 방의 것과 묵은 것은 지나친다."""
        link = self._book.get(door.id)
        if link:
            if m.by == link.to and (not link.over or link.out) and m.at > link.door_at:      # 끝났어도 아직 못 건넨 답이 있으면 새 주소로 간다
                self._reach.heard(link, door, m.at)
            return
        if m.deleted or time.time() - m.at / 1000 > KEPT_S or not S.room_of(S.config(), m.conv):
            return
        if not (mine := _my_account()):
            self._unsure.append((m, door))
            return
        if not door.meant_for(mine):
            return
        who = re.split(r"[(_/\[]", m.sender, maxsplit=1)[0].strip() or "이름 모를 분"
        S.note(f"link favor {door.id[:8]}")
        self._reach.heard(self._book.add(Link(door.id, False, m.conv, m.conv, who, m.by, state=NEW)), door, m.at)

    def tick(self) -> None:
        unsure, self._unsure = self._unsure, []
        for m, door in unsure:
            self._door(m, door)
        for link in self._book.all():
            try:
                if link.asks:
                    self._asker.tick(link, self._reach.met(link))
                else:
                    self._doer.tick(link)
            except OSError as e:                       # 받은 파일을 아직 못 놓는다 — 다음 판에 다시 하고, 다른 부탁은 그대로 간다
                S.note(f"link tick {link.id[:8]} {type(e).__name__}")
            if link.over and time.time() - link.ended > KEPT_S:      # 묵은 주소 글이 다시 와도 새 부탁으로 안 읽게 그만큼 든다
                self._book.drop(link)
        self._reach.tick()

    def quiet(self) -> bool:
        return self._doer.quiet()

    def close(self) -> None:
        self._doer.close()
        self._reach.close()


def _my_account() -> str:
    """내 회사 계정 id — 내가 쓴 글이 이 PC 의 캐시에 아직 없으면 빈 글자."""
    try:
        return next((m.by for m in shelf.read().messages if m.mine and m.by), "")
    except T.CacheError:
        return ""
