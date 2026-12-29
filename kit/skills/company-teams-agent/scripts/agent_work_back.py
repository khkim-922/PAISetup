"""프로그램이 꺼졌다 다시 뜬 뒤 — 앞 판이 일감 대화를 쥔 채 멈춘 방을 이어 받고, 끊긴 일과 하지 않은 말을 이름으로 알린다(이어서 할지는 사람이 적어야 한다). 어디까지 됐는지 모르는 일이라 아무것도 다시 하지 않는다.

부르는 꼴::

    back = Back(floor, asking, heard, claimed)      # ``heard`` 는 앞 판이 어디까지 들었나(밀리초), ``claimed(m)`` 은 다른 손이 들을 말인가 — 여기서 받은 것으로 안 적는다
    back.take_over()                       # 적어 둔 방마다 한 번
    back.came_late(m)                      # 꺼져 있던 동안의 글이 이제 온 것
    back.tell(work)                        # 그렇게 온 글이 잦아들었으면 한 번에 알린다
"""

from __future__ import annotations

import time
import uuid
from collections import deque
from collections.abc import Callable
from typing import NamedTuple

import agent_settings as S
import agent_work_ear as E
import agent_work_orders as O
import agent_work_pick as I
import agent_work_run as X
import agent_work_told as A
import agent_work_words as W
import teams_cache as T
from agent_work_asking import Asking
from agent_work_book import Row
from agent_work_floor import IDLE_S, Floor, posted_in
from agent_work_room import HELD, Said, Work, named
from agent_work_tool import TOOLS

SHORT_GAP_S = 4 * 60          # 이보다 짧게 멈췄으면 그 사이의 글도 온 대로 듣는다 — 새 판으로 바꿔 뜨는 틈이다
SETTLE_S = 6                  # 꺼져 있던 동안의 글은 한꺼번에 도착한다 — 잦아든 뒤 한 번에 알린다


class Undone(NamedTuple):
    """앞 판이 멈추며 남긴 것."""
    cut: str | None          # 도중에 끊긴 말 — 없으면 None
    missed: list[str]        # 하지 않은 말들
    unnamed: int             # 글을 못 찾은 그런 말의 수


class Back:
    def __init__(self, floor: Floor, asking: Asking, heard: float, claimed: Callable[[T.Message], bool]) -> None:
        self._floor, self._asking, self._claimed = floor, asking, claimed
        self.short_gap = time.time() - heard / 1000 < SHORT_GAP_S      # 새 판으로 바꿔 뜬 것인가

    def take_over(self) -> None:
        floor, cfg = self._floor, S.config()
        for conv, row in floor.book.stood():
            room, posted = S.room_of(cfg, conv), posted_in(conv)
            work, lately = self._stood(conv, row, posted), time.time() - row["last"] <= IDLE_S
            if room and work.asking and row["tool"] in TOOLS and lately:
                self._still_asking(work, row, room, posted)
                continue
            left = self._undone(work, row, room, posted)
            if any(i in posted for i in (row["now"], *row["waiting"])):
                floor.missed(conv)
            cut = left.cut is not None
            stays = bool(room) and row["tool"] in TOOLS and (cut or lately)
            if stays:
                floor.rooms[conv] = work
                work.halted, work.missed = X.OFF if cut else work.halted or (A.NOT_DONE if left.missed or left.unnamed else ""), left.missed
                floor.save(work)
            else:
                floor.book.leave(conv)
            if room and (cut or any(left) or not stays or not work.handed and not self.short_gap):      # 그대로 선 맡은 일은 끊기거나 빠뜨린 것이 있을 때만 말한다
                told = W.back(*left, stays, S.alias_of(conv), work.call if work.handed else None)
                floor.say(work, told, row["now"] if cut else 0) if stays else floor.say_chat(work, told)

    def _stood(self, conv: str, row: Row, posted: dict[int, T.Message]) -> Work:
        """끝낸 대화의 줄이 남았으면 새 대화를 여는 도중에 끊긴 것이라 새 대화로 선다."""
        if row["over"]:
            return Work(conv, row["tool"], str(uuid.uuid4()), since=row["since"], earlier=self._floor.book.earlier(conv), handed=row["handed"])
        work = Work.stood(conv, row)
        work.job = posted.get(row["job"])
        return work

    def _still_asking(self, work: Work, row: Row, room: dict, posted: dict[int, T.Message]) -> None:
        """무엇으로 할지 여쭌 채 멈췄다 — 들고 있던 말을 그대로 든다. 오래 멈췄으면 그 사이의 말도 들고 다시 여쭌다: 답이었을 말은 버린다."""
        floor = self._floor
        floor.rooms[work.conv] = work
        held = [posted[i] for i in row["waiting"] if i in posted]
        if not self.short_gap:
            held += [m for m in _in_order(posted.values()) if m not in held and self._take_unheard(m, room, work)]
        said = [floor.heard(m, room, work).m for m in held]
        work.waiting = deque(Said(m, late=False, state=HELD, typed=time.time()) for m in said if (m.words or m.attached) and not I.answers(m.words))
        floor.save(work)
        if not self.short_gap:
            floor.later(work, self._asking.ask, work.asking, W.BACK)

    def _undone(self, work: Work, row: Row, room: dict | None, posted: dict[int, T.Message]) -> Undone:
        """짧게 비켰다 떴으면 그 사이의 글은 온 대로 듣는다. 끊긴 일이 있으면 그 사이의 말도 그것을 두고 한 말이라 안 듣고 댄다."""
        cut = named(posted.get(row["now"]), work.job) if row["now"] else None
        missed = [posted[i].words for i in row["waiting"] if i in posted]
        unnamed = len(row["waiting"]) - len(missed)
        if room and (not self.short_gap or cut is not None or missed):
            missed += [m.words for m in _in_order(posted.values()) if self._take_unheard(m, room, work)]
        return Undone(cut, missed, unnamed)

    def _take_unheard(self, m: T.Message, room: dict, work: Work) -> bool:
        """꺼져 있던 동안 이 방에 하신 말을 받은 것으로 적는다(다시 안 듣는다) — 하지 않은 말로 댈 것이면 참. 멈추라 · 어디까지냐는 말은 그때의 일을 두고 한 것이라 안 댄다."""
        what, order, *_ = self._floor.heard(m, room, work)
        if what not in (E.BEGIN, E.OURS, E.HAND, E.BACK) or not m.mine or self._claimed(m):
            return False
        S.answered(self._floor.state, m.cmid)
        return order.kind not in (O.STOP, O.STATUS)

    def came_late(self, m: T.Message) -> None:
        room = S.room_of(S.config(), m.conv)
        with self._floor.held:
            work = self._floor.rooms.get(m.conv)
            if room and work and self._take_unheard(m, room, work):
                work.arrived.append(m)
                work.arrived_at = time.time()

    def tell(self, work: Work) -> bool:
        """알렸으면 참."""
        if not work.arrived or time.time() - work.arrived_at <= SETTLE_S:
            return False
        missed = [m.words for m in _in_order(work.arrived)]
        work.arrived, work.missed, work.halted = [], work.missed + missed, work.halted or A.NOT_DONE
        self._floor.save(work)
        self._floor.say(work, W.later(missed, work.call))
        return True


def _in_order(messages) -> list[T.Message]:
    return sorted(messages, key=lambda m: m.at)
