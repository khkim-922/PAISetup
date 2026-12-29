"""무엇으로 할지 여쭙고 그 답을 듣는다 — 시작할 때 한 번, 일하는 중에 고르셨을 때, 고르신 것이 안 됐을 때. 온 말의 뜻(``Heard``)은 ``agent_work_sense`` 가 가른 것을 받는다.

부르는 꼴::

    asking = Asking(floor)
    asking.ask(work, MODE | ONE | WHICH, lead)      # 지금 정해진 것으로 할지, 또는 무엇을 두고 한 말인지 여쭌다 — 답이 올 때까지 줄의 말은 하지 않는다
    asking.which(work, said)                # 누가 할지를 두고 한 말인지 일을 두고 한 말인지 갈린다 — 아무것도 안 하고 여쭌다
    asking.again(work)                      # 다시 여쭌다
    said = asking.replied(work, said, heard)     # 여쭌 참에 온 말 — 이제 할 말이면 그것
    said = asking.repick(work, said, heard)      # 일하는 중에 고르신 말 — 이어서 할 일도 들었으면 그 말
    asking.fall_back(work, said, end, …)    # 고르신 것이 첫 차례부터 안 됐다 — 되던 것으로
    asking.off(work, ending)                # 하지 말자고 하셨다
    asking.let_go(work)                     # 들고 있던 말들을 하게 한다
    asking.go_back(work, n)                 # 막 연 새 대화에서 「이어서」 — 이 방에서 앞서 하던 대화(새것부터 ``n`` 번째)로 바꾼다. 바꿀 것이 없으면 거짓
    asking.begun(work, …)                   # 이제부터 듣는다고 말한다

- 한 말에 고르는 말과 일이 함께 들 수 있다 — 고르는 말은 여기서 따르고, 일이 든 말만 줄에 남는다
- 물음을 보신 뒤에 적은 여느 말은 그대로 하자는 뜻이고, 물음이 방에 서기 전에 적은 말은 답이 아니라 함께 든다
- 오늘 안 되던 것을 고르시면(``work.wish``) 바꾸기 앞에 언제 왜 안 됐는지 대고 여쭌다. 그래도 하자고 하시면 해 본다
- 고르신 것이 처음부터 안 되면 되던 것으로 되돌리고, 하려던 말은 든 채 다시 여쭌다
"""

from __future__ import annotations

import functools
import time
from collections import deque

import agent_chatted as CH
import agent_run as B
import agent_settings as S
import agent_work_pick as I
import agent_work_run as X
import agent_work_seats as Q
import agent_work_sense as C
import agent_work_told as A
import agent_work_words as W
from agent_work_floor import Floor
from agent_work_orders import START
from agent_work_room import HELD, MODE, ONE, READY, WHICH, Said, Work
from agent_work_seats import Seat
from agent_work_sense import Heard


class Asking:
    def __init__(self, floor: Floor) -> None:
        self._floor = floor

    def ask(self, work: Work, what: str, lead: str = "") -> None:
        floor = self._floor
        if not floor.holds(work):                  # 그 사이 끝내셨다
            return
        if work.ending:                            # 끝내자고 하신 뒤다 — 여쭈면 그 답을 들을 데가 없다
            work.asking = what
            return self.off(work, ending=True)
        with floor.held:
            work.asking, work.asked, work.last = what, 0, time.time()
            jobs = [x.m.words for x in work.waiting if x.state == HELD]
            floor.save(work)
        floor.ask(work, "\n".join(filter(None, (lead, _question(work, what, jobs)))), went=functools.partial(self._landed, work))

    def _landed(self, work: Work, ids: list[int], _wrong: list[str]) -> None:
        with self._floor.held:
            if work.asking:
                work.asked = ids[-1] if ids else 0
                self._floor.save(work)

    def again(self, work: Work) -> None:
        self._floor.later(work, lambda work: self.ask(work, work.asking, W.NOT_YET if work.asking == MODE else "") if work.asking else None)

    def off(self, work: Work, ending: bool) -> None:
        """들고 있던 말은 이름으로 댄다."""
        what, thrown = work.answered(), work.drop()
        if what == MODE:
            self._floor.close_out(work)
            return self._floor.say_chat(work, W.not_started(S.alias_of(work.conv), Q.examples(work.seat)) + W.dropped(thrown))
        self._floor.save(work)
        self._floor.say(work, W.NOT_DONE + ("" if ending else W.FROM_NEXT.format(by=I.by(Q.name(work.seat)))) + W.dropped(thrown))
        if ending:
            self._floor.finish(work)

    def begun(self, work: Work, resumed: float, earlier: float, picked: str) -> None:
        S.note(f"work open {work.tool} {work.model or '-'} {work.session}")
        if work.handed and not (resumed or picked or work.halted):      # 채팅에서 넘어온 일은 말없이 이어받는다 — 글머리가 모드를 보이고, 오래 걸리면 대화가 적은 첫 글이 선다
            return
        work.greeted = work.handed
        chatted = bool(CH.untold(work.conv))
        self._floor.say(work, W.handed(work.tool, picked, resumed, chatted, bool(work.halted), work.alone, S.alias_of(work.conv)) if work.handed
                        else W.begun(picked or Q.name(work.seat), resumed, earlier, chatted, bool(work.halted), self._floor.how(work)))

    def let_go(self, work: Work) -> None:
        """아직 안 읽은 말은 제 차례에 읽는다 — 거기에도 고르는 말이 있을 수 있다."""
        with self._floor.held:
            n = sum(x.state == HELD for x in work.waiting)
            work.waiting = deque(x._replace(state=READY) if x.state == HELD else x for x in work.waiting)
            self._floor.save(work)
        self._floor.next(work, n)

    def _go_ahead(self, work: Work, to: Seat | None = None, lead: str = "") -> None:
        """여쭌 것에 답이 왔다 — ``to`` 를 고르셨으면 그것으로 한다. ``lead`` 는 그 앞에 적을 말."""
        if to:
            self._move(work, to)
        name = Q.name(work.seat)
        with self._floor.held:
            what = work.answered()
            work.first = work.first if what == ONE and work.done else work.seat
            work.fresh = what == MODE and not work.waiting
        if what == MODE:
            self.begun(work, 0, 0, name)
        else:
            self._floor.say(work, lead + W.GOES.format(by=I.by(name)))
        work.greeted = True
        self.let_go(work)

    def go_back(self, work: Work, n: int = 1) -> bool:
        if not ((work.fresh or work.asking == MODE) and work.earlier and work.tool):
            return False
        row = work.earlier[n - 1]
        if why := self._floor.gone(row):
            self._floor.say(work, why)
            return True
        with self._floor.held:
            work.answered()
            self._floor.back_to(work, row)
        self.let_go(work)
        self._floor.say(work, self._floor.gone_back(work, row))
        return True

    def replied(self, work: Work, said: Said, heard: Heard) -> Said | None:
        """여쭌 것의 답인가, 다른 것을 고르는 말인가, 함께 들 일인가."""
        if work.asking == WHICH:
            return self._cleared(work, said, heard)
        floor, stays = self._floor, heard.job or heard.unsure
        with floor.held:
            if said not in work.waiting or not work.asking:
                return None
            if heard.back and work.asking == MODE:
                return self._back_with(work, said, heard)
            self._settle_line(work, said, HELD if stays else "", heard)
            asked = work.asked
        if heard.pick:
            return self._answer_picks(work, heard)
        if heard.what == C.LIST:
            return floor.say(work, W.choices(*menu(work.wish or work.seat), asking=True))
        if heard.what == START:
            return self._go_ahead(work, work.wish)
        if heard.what == C.NO and not stays:
            return self._declined(work)
        if heard.what == C.NO:
            return self._instead(work, said)
        if heard.what == C.ASKS:
            return self.ask(work, work.asking, W.ABOUT.format(tool=work.tool))
        if heard.unsure and I.cued(said.m.words):
            return floor.say(work, W.WHICH)
        if stays and asked and said.m.id > asked and not said.calls:      # 물음을 보고 적은 여느 말이다
            return self._go_ahead(work)
        if stays and not asked and floor.voice.busy(work.conv) or stays and asked and said.m.id < asked:
            return floor.say(work, W.HELD)         # 물음이 이 말 뒤에 섰다
        return self.ask(work, work.asking, W.NOT_YET if work.asking == MODE else "")

    def _answer_picks(self, work: Work, heard: Heard) -> None:
        try:
            to = Q.settle(heard.pick, work.seat, work.first or work.seat)
        except B.Failed as e:
            return self._floor.say(work, W.cannot_pick(str(e), *menu(work.wish or work.seat), asking=True))
        if Q.trouble(to) and not (work.wish and work.wish.tool == to.tool):
            return self._doubt(work, to, work.asking)
        return self._go_ahead(work, to)

    def _doubt(self, work: Work, to: Seat, what: str) -> None:
        """오늘 안 되던 것을 고르셨다."""
        with self._floor.held:
            work.wish = to
        self.ask(work, what)

    def _declined(self, work: Work) -> None:
        """「아니」 — 안 되던 것을 그래도 해 볼지 여쭌 참이면 지금 것으로 하자는 말이다."""
        return self._go_ahead(work) if work.wish and work.asking == ONE else self.off(work, ending=False)

    def _instead(self, work: Work, said: Said) -> None:
        """「아니 그거 말고 …」 — 들고 있던 일은 놓는다. 이미 시작한 자리면 이 말을 지금 것으로 하고, 시작할지 여쭌 참이면 다시 여쭌다."""
        with self._floor.held:
            thrown = [x.m.words for x in work.waiting if x.state == HELD and x.m.cmid != said.m.cmid]
            work.waiting = deque(x for x in work.waiting if x.state != HELD or x.m.cmid == said.m.cmid)
        if work.asking == ONE:
            return self._go_ahead(work, lead=W.dropped(thrown).strip() + "\n" if thrown else "")
        self.ask(work, work.asking, W.dropped(thrown).strip())

    def _back_with(self, work: Work, said: Said, heard: Heard) -> None:
        """시작할지 여쭌 참에 앞 대화를 이으라고 하셨다 — 함께 시킨 일은 그 대화에 넘기고, 고르신 것도 있으면 그 대화에서 따른다."""
        rest = heard._replace(what="", back=0)
        if heard.job or heard.pick:
            said = work.put(said, state=HELD)
        else:
            work.waiting.remove(said)
        self.go_back(work, heard.back)
        if heard.pick and not work.asking:
            work.put(said._replace(state=READY), state="", heard=rest)

    def repick(self, work: Work, said: Said, heard: Heard) -> Said | None:
        """고르신 것이 안 되는데 일도 시키셨으면 지금 것으로 할지 여쭌다."""
        floor, now, first = self._floor, work.seat, work.first or work.seat
        with floor.held:
            if said not in work.waiting:
                return None
            ready = self._settle_line(work, said, READY if heard.job else "", heard)
        if heard.pick is None:
            floor.say(work, W.choices(*menu(now), asking=False))
            return ready
        try:
            to = Q.settle(heard.pick, now, first)
        except B.Failed as e:
            if not heard.job:
                return floor.say(work, W.cannot_pick(str(e), *menu(now), asking=False))
            self._hold_all(work)
            return self.ask(work, ONE, f"{str(e).rstrip('.')}.")
        name, back = Q.name(to), heard.pick.model == I.BACK
        if to == now:
            if not heard.job:
                floor.say(work, (W.SAME_FIRST if back else W.SAME).format(by=I.by(name)))
            return ready
        if Q.trouble(to):
            if heard.job:
                self._hold_all(work)
            return self._doubt(work, to, ONE)
        self._move(work, to)
        floor.say(work, W.switched(name, bool(work.moved), to.tool == now.tool, Q.name(work.first or first), back))
        return ready

    def which(self, work: Work, said: Said) -> None:
        with self._floor.held:
            if said not in work.waiting:
                return
            work.waiting = deque(x._replace(state=HELD) for x in work.waiting)
        self.ask(work, WHICH)

    def _cleared(self, work: Work, said: Said, heard: Heard) -> Said | None:
        """누가 할지를 두고 한 말이었으면 여쭌 말은 그것으로 풀렸고, 아니면 두 말을 함께 대화에 넘긴다. 물음이 방에 서기 전에 적은 말은 답이 아니라 함께 든다."""
        floor = self._floor
        with floor.held:
            if said not in work.waiting:
                return None
            if not (work.asked and said.m.id > work.asked):
                work.put(said, state=HELD)
                return None if work.asked or floor.voice.busy(work.conv) else self.ask(work, WHICH)
            if heard.what == C.NO and not heard.job:
                work.waiting.remove(said)
                return self.off(work, ending=False)
            if heard.what != C.LIST or heard.job or heard.pick:
                about = next((x for x in work.waiting if x.state == HELD), None)
                work.answered()
                if about:
                    work.waiting.remove(about)
                    said = said if heard.pick and not heard.job else work.put(said, notes=(A.UNCLEAR.format(words=about.m.words),))
                held = sum(x.state == HELD for x in work.waiting)
                work.waiting = deque(x._replace(state="") if x.state == HELD else x for x in work.waiting)
                floor.save(work)
                floor.next(work, held)
        return self.repick(work, said, heard) if heard.chooses else said

    def fall_back(self, work: Work, said: Said, end: X.End, opened: bool) -> None:
        """아무것도 안 했으면 그 말을 든 채 되던 것으로 할지 여쭙고, 하다가 그랬으면 어디까지 됐는지 모르니 다시 안 한다."""
        floor, name, touched = self._floor, Q.name(work.seat), work.run.touched
        why = W.REFUSED if end.how == X.REFUSED else end.why.rstrip(" .\n")
        with floor.held:
            work.rest()
            if not opened:
                work.renumber()
            if not touched:
                work.waiting.appendleft(said._replace(state=HELD))
        back = work.trail[-1]
        work.first = back if work.first == work.seat and not work.done else work.first      # 시작하자마자 안 된 것은 시작한 것이 아니다
        self._move(work, back)
        lead = W.CHOSEN_FAILED.format(by=I.by(name), why=why)
        if not touched:
            self._hold_all(work)
            return self.ask(work, ONE, lead)
        with floor.held:
            if said.typed:
                floor.missed(work.conv)
            work.halted, thrown = work.halted or X.FAILED, floor.throw(work)
            floor.save(work)
        floor.say(work, lead + W.PUT_BACK.format(by=I.by(Q.name(work.seat))) + W.UNTIL.format(call=work.call) + W.dropped(thrown))

    def _settle_line(self, work: Work, said: Said, state: str, heard: Heard) -> Said | None:
        """읽은 말을 줄에 둔다(``state``) — 고르기만 한 말이면 뺀다."""
        kept = work.put(said, state=state, notes=(*said.notes, *([A.PICKED] if heard.chooses and heard.job else []))) if state else work.waiting.remove(said)
        self._floor.save(work)
        return kept

    def _hold_all(self, work: Work) -> None:
        """줄의 말을 다 든다 — 고르는 말이 섞였을 수 있는 것은 제 차례에 읽게 둔다."""
        with self._floor.held:
            work.waiting = deque(x._replace(state=HELD) if x.state == READY or not I.cued(x.m.words) else x for x in work.waiting)
            self._floor.save(work)

    def _move(self, work: Work, to: Seat) -> None:
        """막 고르신 참으로 둔다 — 다음 말은 그것을 두고 하신 말일 수 있다."""
        with self._floor.held:
            now = work.seat
            work.move(to)
            work.just = f"{Q.name(now)}에서 {I.by(Q.name(to))}" if to != now else work.just
            self._floor.save(work)


def _question(work: Work, what: str, jobs: list[str]) -> str:
    if what == WHICH:
        return W.UNCLEAR.format(asked=W.short(jobs[0] if jobs else ""))
    name, wish, examples, was = Q.name(work.seat), Q.name(work.wish) if work.wish else "", Q.examples(work.seat), Q.trouble(work.wish or work.seat)
    lead = W.not_working(*was) if was else ""
    if what == ONE:
        return lead + W.ask_job(name, wish, examples, jobs)
    return lead + W.ask(name, wish, Q.tiered(work.wish or work.seat), examples, jobs, work.earlier[0]["last"] if work.earlier else 0)


def menu(seat: Seat) -> tuple[list[tuple[str, list[str], str]], str, list[str]]:
    """고를 수 있는 것 · 지금 것의 이름 · 고르는 말의 보기."""
    return Q.offers(seat.tool), Q.name(seat), Q.examples(seat)
