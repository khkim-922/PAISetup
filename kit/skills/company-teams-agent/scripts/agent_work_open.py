"""방에서 일감 대화를 여는 손 — 어느 앱 · 어느 모델 · 어느 대화로 할지 정한다. 앞서 하던 대화를 잇거나, 새로 열고 무엇으로 할지 여쭙는다(``agent_work_asking``).

부르는 꼴::

    opening = Opening(floor, asking, pass_on)      # ``pass_on(m)`` 은 업무 모드를 두고 묻기만 하신 글을 가벼운 답에 넘기는 손
    opening.open(work, how, m, loose)              # 방의 줄에서 맨 먼저 돈다. ``how`` 는 부르신 꼴(``RESUME`` · ``NEW`` · ""), ``m`` 은 부르신 글, ``loose`` 는 부르는 말이 글의 가운데에 섰나

켜지 않고 맡긴 일은 새 대화로 하고, 앞의 대화는 사용자가 거기에 하는 말일 때만 잇는다 — 그 대화를 하던 앱으로.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

import agent_run as B
import agent_settings as S
import agent_work_orders as O
import agent_work_pick as I
import agent_work_seats as Q
import agent_work_sense as C
import agent_work_told as A
import agent_work_words as W
import teams_cache as T
from agent_work_asking import Asking, menu
from agent_work_book import Row
from agent_work_floor import Floor, told_earlier
from agent_work_room import HELD, MODE, ONE, READY, Said, Work
from agent_work_seats import Seat
from agent_work_sense import Heard


class Opening:
    def __init__(self, floor: Floor, asking: Asking, pass_on: Callable[[T.Message], None]) -> None:
        self._floor, self._asking, self._pass_on = floor, asking, pass_on

    def open(self, work: Work, how: str, m: T.Message, loose: bool = False) -> None:
        usual, gone = _usual()
        earlier = self._floor.book.earlier(work.conv)
        opener = next((x for x in work.waiting if x.m.cmid == m.cmid), None)
        scene = C.Scene(C.WORKING) if work.handed else C.Scene(C.CALLED, earlier=told_earlier(work.conv, earlier))
        heard = C.read(Q.ears(usual or Seat("")), opener.m, scene) if opener else Heard(O.START)
        if self._called_off(work, heard, loose):
            return self._pass_on(m)
        row, lead = earlier[heard.back - 1] if heard.back else self._goes_on(work, how, usual, earlier), ""
        if row and (why := self._floor.gone(row)):
            row, lead = None, why
        if row is None:
            return self._anew(work, opener, heard, usual, gone, earlier, lead)
        with self._floor.held:
            work.earlier = earlier
            self._floor.back_to(work, row)
            self._opener_stays(work, opener, heard, state="" if heard.chooses else READY)
            self._floor.save(work)
        self._asking.begun(work, 0 if how == O.GOES_ON else row["last"], 0, "")

    def _called_off(self, work: Work, heard: Heard, loose: bool) -> bool:
        """업무 모드를 두고 묻기만 하셨으면 열던 방을 거둔다 — 거뒀으면 참. 그 사이 다른 말도 적으셨으면 일로 본다. 부르는 말이 가운데에 선 글은 뜻을 못 물었을 때도 물음으로 둔다."""
        with self._floor.held:
            if not (heard.what == C.ASKS or loose and heard.unsure) or len(work.waiting) != 1 or not self._floor.holds(work):
                return False
            self._floor.unopen(work)
        return True

    def _goes_on(self, work: Work, how: str, usual: Seat | None, earlier: list[Row]) -> Row | None:
        """이을 앞 대화의 줄 — 새로 시작할 것이면 None. 이으라고 하신 것이면 어느 앱의 것이든, 저절로 이을 때는 이 PC 가 쓰는 앱으로 시작한 것만."""
        if how in (O.RESUME, O.GOES_ON):
            return next(iter(earlier), None)
        goes = how != O.NEW and not work.handed and usual and self._floor.book.resumable(work.conv, usual.tool)
        return earlier[0] if goes else None

    def _anew(self, work: Work, opener: Said | None, heard: Heard, usual: Seat | None, gone: B.Failed | None, earlier: list[Row], lead: str) -> None:
        """부르시며 함께 적은 말에 고르신 것이 있으면 그것으로 시작하고, 없으면 시작하기 전에 여쭌다."""
        heard, seat, why = _settled(heard, usual)
        lead = why or lead
        if seat is None:
            return self._cannot(work, gone or B.Failed(lead.rstrip(".")))
        wish = seat if usual and heard.pick and Q.trouble(seat) else None      # 오늘 안 되던 것을 고르셨다 — 그래도 할지 여쭌다
        if wish:
            seat = usual
        picked = heard.pick is not None and not wish
        with self._floor.held:
            work.tool, work.model, work.session, work.earlier = seat.tool, seat.model, str(uuid.uuid4()), earlier
            work.first, work.trail, work.wish = seat, [usual] if usual and usual != seat else [], wish
            work.just = I.by(Q.name(seat)) if picked else ""
            self._opener_stays(work, opener, heard, state=READY if picked or work.handed and not (lead or wish) else HELD)
            work.fresh = not work.waiting
            self._floor.save(work)
        if work.handed and (wish or lead and work.waiting):
            return self._asking.ask(work, ONE, lead)
        if work.handed or picked:
            return self._asking.begun(work, 0, earlier[0]["last"] if earlier else 0, Q.name(seat) if picked else "")
        self._asking.ask(work, MODE, lead)
        if heard.what == C.LIST and not lead:
            self._floor.say(work, W.choices(*menu(work.wish or work.seat), asking=True))

    def _opener_stays(self, work: Work, opener: Said | None, heard: Heard, state: str) -> None:
        """부르시며 적은 말을 줄에 어떻게 두나 — 할 일이 안 든 말이면 빼고, ``state`` 가 비면 고르신 것을 제 차례에 따르게 둔다. 읽는 사이 고치셨으면 제 차례에 다시 읽게 둔다."""
        now = next((x for x in work.waiting if opener and x.m.cmid == opener.m.cmid), None)
        if now is None or now != opener:
            return
        if not state:
            work.put(now, heard=heard._replace(back=0))
        elif heard.job or heard.unsure:
            work.put(now, state=state, notes=(*now.notes, A.PICKED) if heard.chooses else now.notes)
        else:
            work.waiting.remove(now)

    def _cannot(self, work: Work, e: B.Failed) -> None:
        """이 PC 가 쓰는 앱을 못 띄운다 — 다른 앱이 되면 그것을 고르는 말을 함께 댄다."""
        with self._floor.held:
            thrown = self._floor.throw(work)
            self._floor.unopen(work)
        S.note(f"work cannot open {e} {e.detail}")
        others = [app for app, _, down in Q.offers() if not down]
        self._floor.say_chat(work, W.cannot(str(e), work.handed, S.alias_of(work.conv), I.by(I.app_word(others[0])) if others else "", thrown))


def _settled(heard: Heard, usual: Seat | None) -> tuple[Heard, Seat | None, str]:
    """(그 말의 갈래, 무엇으로 할지, 고르신 것이 안 되는 까닭)."""
    if heard.pick is None:
        return heard, usual, ""
    try:
        return heard, Q.settle(heard.pick, usual or Seat(""), usual or Seat("")), ""
    except B.Failed as e:
        return heard._replace(pick=None, what=C.LIST), usual, f"{str(e).rstrip('.')}."


def _usual() -> tuple[Seat | None, B.Failed | None]:
    """이 PC 가 늘 쓰는 것 — 못 쓰면 None 과 그 까닭."""
    try:
        return Q.usual(), None
    except B.Failed as e:
        return None, e
