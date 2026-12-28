"""일감 대화를 쥔 방들 — 켠 사람이 그 방에 적는 말을 친 그대로 정식 명령줄 대화(Claude Code · Copilot CLI · Codex)에 차례로 넘기고, 온 답을 그대로 방에 올린다.
일하는 법도 답의 꼴도 여기서 정하지 않는다 — 그 대화가 든다. 방은 두 길로 업무 모드가 된다: 사용자가 켜거나, 채팅하다 적은 일감을 가벼운 답이 넘긴다(맡은 일, ``handed``). 대화 하나를
차례로 돌리는 몸은 같고, 부르지 않고 적은 말을 듣나(``bot_work_ear``)와 방에 하는 말이 다르다. 방을 맡은 동안 켠 사람이 부른 말은 다 여기로 온다. 여기는 온 글을 듣고 짧은 말(멈춰 · 끝 · 어디까지)을 따른다.

부르는 꼴::

    desk = Desk(state, heard, pass_on)      # 앞 판이 업무 모드로 두고 멈춘 방을 이어 받는다 — ``heard`` 는 앞 판이 어디까지 들었나(밀리초), ``pass_on(m)`` 은 가벼운 답에 넘기는 손
    desk.takes(m)               # 새 글 하나 — 업무 모드가 맡았으면 참. 곧 돌아온다
    desk.takes_now(m)           # 가벼운 답의 줄에서 기다린 글 — 그 사이 업무 모드가 된 방이면 맡는다
    desk.hand(m)                # 가벼운 답이 일감이라고 가른, 켠 사람의 글 — 친 말 그대로 넘긴다
    desk.came_late(m)           # 프로그램이 꺼져 있던 동안의 글이 이제 온 것
    desk.tick()                 # 지켜보는 판마다 — 하는 중이라는 알림 · 끈 방 · 오래 말 없는 방
    desk.quiet()                # 하는 일도 기다리는 말도 아직 못 올린 답도 없나
    desk.close()                # 하던 일을 멈추고 남은 말을 올린 뒤 돌아온다

켠 사람이 친 말만 넘긴다 — 남의 글, 봇의 글, 이 손이 보낸 글(``teams_send.by_hand``)은 아니다. 앞의 일이 도는 동안 온 말은 줄을 서고, 그 말이 도는 일을 두고 한 말인지 뜻으로 가려
(``bot_work_sense``) 멈추거나 · 어디까지 됐는지 대거나 · 그대로 줄에 둔다. 한 말에 둘이 들었으면 둘 다 한 번씩 한다.

조각마다 일 하나다 — 방 하나의 지금 ``bot_work_room`` · 방의 표와 줄 ``bot_work_floor`` · 대화를 여는 것 ``bot_work_open`` · 무엇으로 할지 여쭙는 것 ``bot_work_asking`` · 말 하나를 하는 것
``bot_work_turn`` · 방을 지켜보는 것 ``bot_work_keep`` · 꺼졌다 뜬 뒤 ``bot_work_back`` · 짧은 말의 뜻 ``bot_work_orders`` · 한 차례를 돌리는 것 ``bot_work_run`` · 어느 도구인가 ``bot_work_tool`` · 방에 하는 말 ``bot_work_words`` · 올리는 것
``bot_voice`` · 적어 두는 것 ``bot_work_book``.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import replace

import bot_marks as M
import bot_settings as S
import bot_work_ear as E
import bot_work_orders as O
import bot_work_run as X
import bot_work_seats as Q
import bot_work_sense as C
import bot_work_told as A
import bot_work_words as W
import teams_cache as T
from bot_lines import Lines
from bot_link import Links
from bot_link_book import Link
from bot_work_asking import Asking, menu
from bot_work_back import Back
from bot_work_floor import Floor, posted_in
from bot_work_keep import Keeping, off, progress
from bot_work_open import Opening
from bot_work_room import HELD, READY, Said, Work
from bot_work_sense import Heard
from bot_work_turn import Turns
from teams_shelf import shelf


class Desk:
    def __init__(self, state: dict, heard: float = 0, pass_on: Callable[[T.Message], None] = lambda m: None) -> None:
        self._floor, self._senses = Floor(state), Lines(S.note)
        self._held, self._rooms, self._book = self._floor.held, self._floor.rooms, self._floor.book
        self._lines, self._voice = self._floor.lines, self._floor.voice
        self._asking, self._pass_on = Asking(self._floor), self._to_light(pass_on)
        self._opening = Opening(self._floor, self._asking, self._pass_on)
        self._links = Links(self._floor, self._from_bot)
        Turns(self._floor, self._asking, self._pass_on, self._links.ask)
        self._back = Back(self._floor, self._asking, heard)
        self.short_gap, self._keeping = self._back.short_gap, Keeping(self._floor, self._back)
        self._back.take_over()

    def _to_light(self, pass_on: Callable[[T.Message], None]) -> Callable[[T.Message], None]:
        """가벼운 답에 넘기는 손 — 부르는 말까지 적으신 그대로. 거기서 일감이라고 되돌아올 수 있어 넘긴 글을 적어 둔다."""
        self._passed: set[str] = set()

        def passing(m: T.Message) -> None:
            self._passed.add(m.cmid)
            pass_on(_latest(m))
        return passing

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message, waited: bool = False) -> bool:
        if self._links.takes(m):
            return True
        room = S.room_of(S.config(), m.conv)
        if not room:
            return False
        with self._held:
            work = self._rooms.get(m.conv)
            came, (what, order, m, bare, loose) = m, self._floor.heard(m, room, work)
            if bare and not waited and self._senses.busy(m.conv):      # 앞의 글이 업무 모드를 부른 것인지 읽는 중이다 — 다 읽은 뒤에 듣는다
                self._senses.put(m.conv, functools.partial(self.takes, came, waited=True))
                return True
            if what == E.OTHER:
                return False
            if what == E.AGAIN:
                return self._changed(work, m)
            S.answered(self._floor.state, m.cmid)
            if what == E.BEGIN:
                self._start(work, m, order.how, loose)
            elif what in (E.HAND, E.BACK):
                self._hand(m, O.RESUME if what == E.BACK else "", bare)
            elif what == E.HINT:
                self._voice.say(m.conv, W.CALL_ME.format(alias=room["alias"]), m.id)
            else:
                self._order(work, m, order.kind, bare)
            return True

    def came_late(self, m: T.Message) -> None:
        """꺼져 있던 동안의 글 — 다른 분의 봇과 하는 일은 늦게 와도 그대로 잇는다."""
        if not self._links.takes(m):
            self._back.came_late(m)

    def tick(self) -> None:
        self._keeping.tick()
        self._links.tick()

    def takes_now(self, m: T.Message) -> bool:
        """기다리는 동안 지우셨거나 고치셨으면 그대로 따른다."""
        return self.takes(_latest(m))

    def hand(self, m: T.Message) -> None:
        """부르는 말만 떼고 친 그대로 넘긴다. 가르는 동안 지우셨거나 그 방을 끄셨으면 안 하고, 고치셨으면 고친 말로 한다."""
        m = _latest(m)
        if m.deleted or not S.room_of(S.config(), m.conv):
            return
        said = M.called(m.words, S.alias_of(m.conv))
        m = replace(m, words=m.words if said is None else said)
        with self._held:
            self._hand(m, O.RESUME if O.BACK.fullmatch(m.own) else "")

    def _hand(self, m: T.Message, how: str, bare: bool = False) -> None:
        """이 방이 맡은 일이 있으면 그 줄에, 없으면 대화를 하나 열어 넘긴다 — ``how`` 가 RESUME 이면 이 방에서 앞서 하던 대화로."""
        notes = (A.NOT_SETTING,) if m.cmid in self._passed else ()
        if work := self._rooms.get(m.conv):
            work.ending = False
            return self._queue(work, m, bare=bare, notes=notes)
        self._queue(self._open(Work(m.conv, since=m.at, handed=True), how, m), m, late=False, bare=bare, notes=notes)

    def _from_bot(self, link: Link, note: str) -> bool | None:
        """다른 분의 봇이 보낸 것을, 그 부탁을 건 대화에 그때 시키신 말과 함께 넘긴다 — 그 방이 일하거나 여쭙는 중이면 None(줄에 세우면 앞의 일이 멈출 때 함께 버려진다), 그 대화를 이미 끝내셨으면 거짓."""
        with self._held:
            work = self._rooms.get(link.conv)
            if self._floor.busy(link.conv):
                return None
            m = posted_in(link.conv).get(link.m)
            if m is None or work and work.ending or not S.room_of(S.config(), link.conv):
                return False
            if work is None:
                row = next(iter(self._book.earlier(link.conv)), None)
                if row is None or row["over"] or row["session"] != link.session:
                    return False
                work = self._open(Work(link.conv, since=m.at, handed=True), O.RESUME, m)
            said = M.called(m.words, S.alias_of(link.conv))
            m = replace(m, words=m.words if said is None else said, cmid=f"{m.cmid}/{link.id}/{link.got}")
            work.waiting.append(Said(m, late=False, state=READY, notes=(note,)))
            self._floor.save(work)
            self._floor.next(work)
            return True

    def _open(self, work: Work, how: str, m: T.Message, loose: bool = False) -> Work:
        self._rooms[work.conv] = work
        self._floor.later(work, self._opening.open, how, m, loose)
        return work

    def _start(self, work: Work | None, m: T.Message, how: str, loose: bool = False, read: bool = False) -> None:
        """업무 모드를 부른 글 — 함께 적은 일이나 붙인 파일이 있으면 그것부터 줄에 세운다. 맡은 일이 있던 방이면 그 대화 그대로 업무 모드가 된다. ``read`` 는 묻기만 한 말이 아닌 줄 이미 아나."""
        if not m.mine:
            return self._voice.say(m.conv, W.ONLY_OWNER.format(alias=S.alias_of(m.conv)), m.id, of_work=False)
        if work and how == O.NEW and not (work.run or work.waiting or work.ending):      # 켜 둔 채 새 대화를 청했다
            self._book.end(work.conv)
            work.release()
            work = None
        if m.words and not read and work and work.handed:      # 묻기만 하신 것이면 맡은 일의 방을 그대로 둔다
            return self._senses.put(work.conv, functools.partial(self._called_amid, work, m, how, loose))
        if not work:
            work = self._open(Work(m.conv, since=m.at), how, m, loose)
            return self._queue(work, m, late=False) if m.words or m.files else None
        handed, work.handed = work.handed, False
        if work.asking and not (m.words or m.files):
            return None if how == O.RESUME and self._asking.go_back(work) else self._asking.again(work)
        work.ending = False                        # 끝내기를 기다리던 중이면 거둔다
        if handed:
            self._floor.save(work)
            if work.tool:                          # 아직 대화를 고르는 중이면 고른 뒤에 말한다
                self._floor.say(work, W.kept(Q.name(work.seat), self._floor.how(work)))
        if m.words or m.files:
            self._queue(work, m, calls=True)
        elif not handed and not (how == O.RESUME and self._asking.go_back(work)):
            self._floor.say(work, W.ALREADY)

    def _called_amid(self, work: Work, m: T.Message, how: str, loose: bool) -> None:
        """맡은 일이 있는 방에서 다른 말과 함께 부른 글 — 업무 모드를 두고 묻기만 하셨으면 가벼운 답에 넘기고, 부르신 것이면 그제야 바꾼다."""
        heard = C.read(Q.ears(work.seat), m, C.Scene(C.CALLED)) if work.tool else Heard(unsure=True)
        if heard.what == C.ASKS or loose and heard.unsure:
            return self._pass_on(m)
        with self._held:
            self._start(self._rooms.get(m.conv), replace(m, words=m.words if heard.job or heard.unsure or heard.chooses else ""), how, loose, read=True)

    def _order(self, work: Work, m: T.Message, order: str, bare: bool = False) -> None:
        say = functools.partial(self._floor.say, work)
        if work.asking and order in (O.STOP, O.END, O.STATUS):
            return self._asking.again(work) if order == O.STATUS else self._asking.off(work, order == O.END)
        if order == O.STOP and (work.run or work.waiting):
            self._halt(work)
        elif order == O.STOP and O.HALT_WORD in m.own:
            say(W.HANDED_NOTHING if work.handed else W.NOTHING)
        elif work.ending and order != O.END and not (order == O.STATUS and work.run):
            if work.handed:
                return self._hand(m, "", bare)
            say(W.ENDING_SOON.format(asked=W.short(m.words), alias=S.alias_of(work.conv)), m.id)
        elif order == O.END:
            self._floor.finish(work)
        elif order == O.STATUS and work.run:
            work.told = work.told or work.run.seconds()      # 어디까지 됐는지 댔으면 받았다는 말은 따로 안 한다
            say(progress(work))
        elif not m.words and not m.files:
            say(W.UNREADABLE, m.id)
        elif not (O.BACK.fullmatch(m.own) and self._asking.go_back(work)):
            self._queue(work, m, bare=bare)

    def _halt(self, work: Work) -> None:
        """하던 일을 자식까지 끊는다 — 도는 일이 없으면(막 시작하려던 참이면) 기다리던 말만 버린다."""
        if work.run:
            return work.run.stop(X.STOPPED)
        self._floor.say(work, (W.HANDED_NOTHING if work.handed else W.NOTHING) + W.dropped(work.drop()))
        self._floor.save(work)

    # ── 줄에 세우기 ────────────────────────────────────────────────────────

    def _queue(self, work: Work, m: T.Message, late: bool | None = None, bare: bool = False, calls: bool = False, notes: tuple[str, ...] = ()) -> None:
        """일이 도는 동안 온 말이면 뜻을 가린 뒤에 받았다고 한다 — 그 사이 제 차례가 오면 말하지 않는다."""
        busy, work.fresh = bool(work.run or work.waiting) and not work.asking, False
        work.waiting.append(Said(m, busy if late is None else late, bare, calls, notes=notes))
        self._floor.save(work)
        if work.run and m.words:
            self._senses.put(work.conv, functools.partial(self._sensed, work, m, work.now.cmid))
        elif busy and (work.tool or work.handed):      # 아직 무엇으로 할지 고르는 중이면 곧 여쭙는다
            self._say_queued(work, m, sure=True)
        self._floor.next(work)

    def _say_queued(self, work: Work, m: T.Message, sure: bool) -> None:
        if any(x.bare and x.m.cmid == m.cmid for x in work.waiting) and not work.alone:
            return                                 # 방 사람에게 한 말일 수 있다 — 대화가 가릴 때까지 받았다고 하지 않는다
        self._floor.say(work, W.queued(m.words, len(work.waiting), sure, work.call if work.handed else None))

    def _sensed(self, work: Work, m: T.Message, turn: str) -> None:
        """일(``turn`` — 그 일을 시킨 글)이 도는 동안 온 말을 읽어, 이 자리를 다루는 말은 곧바로 따르고 AI 에게 갈 말과 고르신 것은 읽은 뜻과 함께 줄에 둔다."""
        with self._held:
            if not work.run:
                return
            scene, seat = self._floor.scene(work), work.seat
        heard = C.read(Q.ears(seat), m, scene)
        with self._held:
            said = next((x for x in work.waiting if x.m.cmid == m.cmid), None)
            if said is None or not work.now or work.now.cmid != turn:
                return
            if said.m.version != m.version:        # 읽는 사이 고치셨다
                return self._senses.put(work.conv, functools.partial(self._sensed, work, said.m, turn))
            now = heard.what if heard.what in (O.STOP, O.STATUS, O.END, C.LIST) else ""
            if now and not heard.job and heard.pick is None:
                work.waiting.remove(said)
            else:
                work.put(said, heard=heard._replace(what="", job=heard.job or heard.pick is None), spared=now == O.STOP or heard.pick is not None and not heard.job)
            self._floor.save(work)
            S.note(f"work sensed {now or '-'}{' job' if heard.job else ''}{' pick' if heard.pick else ''}")
            if now == C.LIST:
                self._floor.say(work, W.choices(*menu(seat), asking=False))
            elif now:
                self._order(work, m, now)
            elif heard.pick and not heard.job:
                self._floor.say(work, W.QUEUED_PICK.format(call=work.call))
            else:
                self._say_queued(work, m, sure=heard.what != C.VAGUE)

    def _changed(self, work: Work | None, m: T.Message) -> bool:
        """이미 받은 말이 다시 왔다 — 고치거나 지운 것이면 기다리던 말은 그대로 따르고, 하고 있는 말이면 이미 하고 있다고 알린다."""
        if not work:
            return False
        for n, old in enumerate(work.waiting):
            if old.m.cmid == m.cmid:
                if m.deleted:
                    del work.waiting[n]
                elif m.version > old.m.version and m.words:
                    work.waiting[n] = old._replace(m=m, heard=None)
                self._floor.save(work)
                return True
        if work.now and work.now.cmid == m.cmid:
            if m.version > work.now.version and (m.deleted or m.words != work.now.words):
                self._floor.say(work, (W.DELETED if m.deleted else W.EDITED).format(call=work.call), 0 if m.deleted else m.id)
                work.now = m
            return True
        return False

    # ── 쉬기와 나가기 ─────────────────────────────────────────────────────────

    def quiet(self) -> bool:
        with self._held:
            return self._voice.quiet() and self._links.quiet() and not any(w.run or any(x.state != HELD for x in w.waiting) or w.ending or not w.tool for w in self._rooms.values())

    def close(self, again: bool = False) -> None:
        """``again`` 이면 곧 새 판이 이어 받는다 — 방을 업무 모드로 둔 채 말없이 나온다."""
        with self._held:
            for work in [] if again else list(self._rooms.values()):
                self._floor.leave(work, off(work))
        self._links.close()
        self._senses.close()
        self._lines.close()
        self._voice.close()


def _latest(m: T.Message) -> T.Message:
    try:
        return next((x for x in shelf.read().messages if x.conv == m.conv and x.cmid == m.cmid and x.version >= m.version), m)
    except T.CacheError:
        return m
