"""일감 대화를 쥔 방을 때마다 살핀다 — 오래 걸리는 일은 하는 중이라 알리고, 끈 방 · 오래 말 없는 방 · 자리에서 열려는 방은 내어 준다.

부르는 꼴::

    keeping = Keeping(floor, back)      # ``back`` 은 꺼져 있던 동안의 말을 알리는 손(``bot_work_back``)
    keeping.tick()                      # 지켜보는 판마다
    progress(work) · off(work)          # 어디까지 했나 · 척척박사가 꺼진다 — 방에 할 말
"""

from __future__ import annotations

import time

import bot_settings as S
import bot_work_words as W
from bot_work_back import Back
from bot_work_book import LEAVE
from bot_work_floor import IDLE_S, Floor
from bot_work_room import MODE, Work

ACK_S = 10                    # 이보다 오래 걸리면 받았다고 말한다 — 곧 오는 답 앞에 말을 보태지 않는다
PROGRESS_S, PROGRESS_EACH_S = 3 * 60, 5 * 60      # 하는 중이라는 첫 알림과 그 뒤의 틈


class Keeping:
    def __init__(self, floor: Floor, back: Back) -> None:
        self._floor, self._back = floor, back

    def tick(self) -> None:
        cfg, wanted = S.config(), S.load(LEAVE, {})
        with self._floor.held:
            if wanted:
                S.save(LEAVE, {})
                for conv in wanted:
                    self._to_desk(conv)
            for work in list(self._floor.rooms.values()):
                if not S.room_of(cfg, work.conv):
                    self._floor.leave(work, off(work))
                elif self._back.tell(work):
                    continue
                elif work.run and not work.run.answers:
                    self._reassure(work, work.run.seconds())
                elif not work.run and (not work.waiting or work.asking) and not work.ending and time.time() - work.last > IDLE_S:
                    self._floor.leave(work, "" if work.handed else (W.NOT_ASKED_BACK if work.asking == MODE else W.IDLE).format(hours=IDLE_S // 3600, alias=S.alias_of(work.conv)))

    def _to_desk(self, conv: str) -> None:
        """자리에서 이 방의 대화를 열려고 한다 — 쉬고 있으면 내어 주고, 일하는 중이거나 끝내는 중이면 둔다(여는 쪽이 못 연다고 말한다)."""
        work = self._floor.rooms.get(conv)
        if work and (work.run or work.waiting or work.ending or not work.tool):
            return
        if work:
            self._floor.leave(work, "" if work.handed else W.DESK_NOW)
        self._floor.book.opened_at_desk(conv)

    def _reassure(self, work: Work, spent: float) -> None:
        if not work.told and spent > ACK_S:
            work.told = spent
            self._floor.voice.say_if_idle(work.conv, (W.LOOKING if work.looks else W.TAKEN).format(asked=W.short(work.called)))
        elif spent > max(PROGRESS_S, work.told + (PROGRESS_EACH_S if work.told >= PROGRESS_S else 0)):
            work.told = spent
            self._floor.voice.say_if_idle(work.conv, progress(work))


def progress(work: Work) -> str:
    return W.still(work.called, work.run.seconds(), work.run.doing, bool(work.run.answers), len(work.waiting))


def off(work: Work) -> str:
    """척척박사가 꺼질 때 방에 할 말 — 켜지 않고 맡긴 일은 하던 것이 있을 때만."""
    return "" if work.handed and not work.run and not work.waiting else W.HANDED_OFF if work.handed else W.BOT_OFF
