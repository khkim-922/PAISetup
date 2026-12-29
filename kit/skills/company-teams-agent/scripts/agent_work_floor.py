"""일감 대화를 쥔 방들과 그것을 다루는 손들(``agent_work`` · ``agent_work_asking`` · ``agent_work_turn`` · ``agent_work_back``)이 함께 쓰는 자리 — 방의 표, 잠금, 장부, 방마다의 줄, 말하는 손. 방을 맺고
놓는 것도 여기서 한다.

부르는 꼴::

    floor = Floor(state)                  # ``state`` 는 받은 글을 적어 두는 것(``agent_settings.answered``)
    floor.say(work, text) · floor.ask(work, text)      # 그 방에 말한다 · 여쭌다
    floor.how(work)                       # 업무 모드를 쓰는 법 — 이 방에서 이미 적었으면 ""
    floor.save(work)                      # 그 방의 지금을 장부에 적는다 — 이미 놓은 방이면 안 적는다
    floor.later(work, do, …)              # 그 방의 줄 끝에 세운다 — 제 차례에 ``do(work, …)`` 를 부른다
    floor.next(work, n)                   # 줄에 선 말 ``n`` 개를 차례로 하게 한다
    floor.busy(conv)                      # 그 방의 대화가 일하거나 여쭙는 중인가
    floor.scene(work)                     # 이 방에 이제 온 말이 어떤 자리에 온 것인가 — 그 뜻을 읽을 때 댄다
    floor.heard(m, room, work)            # 새 글이 이 방의 일에 무엇인가(``agent_work_ear``)
    posted_in(conv) · told_earlier(conv, rows)      # 그 방에 서 있는 글 · 앞 대화들이 언제까지 무슨 일이었나
    floor.finish(work) · floor.leave(work, said) · floor.close_out(work) · floor.unopen(work)      # 앞의 일을 마치면 맺는다 · 하던 일을 끊고 놓는다 · 시작하지 않고 놓는다 · 열려던 것을 없던 일로
    floor.missed(conv) · floor.read(conv, at) · floor.waits_word(conv) · floor.throw(work)      # 켠 사람의 말을 끝내 못 읽었다 · 말을 읽었다 · 다음 말을 기다려야 하는 일인가 · 일이 안 돼 줄의 말을 버린다
    floor.gone(row) · floor.gone_back(work, row)      # 앞 대화로 못 가면 그 까닭 · 갔다고 방에 할 말
    floor.back_to(work, row)              # 이 방에서 앞서 하던 대화로 돌아간다

방의 것을 고치는 쪽이 ``floor.held`` 를 쥔다.
"""

from __future__ import annotations

import functools
import threading
import time
from collections.abc import Callable

import agent_run as B
import agent_settings as S
import agent_work_ear as E
import agent_work_run as X
import agent_work_seats as Q
import agent_work_sense as C
import agent_work_tool as K
import agent_work_words as W
import teams_cache as T
import teams_rooms as R
from agent_home import rooms_of
from agent_lines import Lines
from agent_voice import Landed, Voice
from agent_work_book import Book, Row
from agent_work_pick import by
from agent_work_room import HELD, MODE, WHICH, Work
from teams_shelf import shelf

READ_S = 90                   # 대화가 말 하나를 읽기를 기다리는 끝(초) — 시키신 일이 오래 걸리면 그 말은 이미 읽은 것으로 본다
IDLE_S = 8 * 60 * 60          # 말 없이 이만큼 지나면 끝낸다 — 잊고 둔 방에서 동료에게 한 말을 일로 받지 않게


MODE_TOLD, DESK_TOLD = "mode", "desk"      # 방마다 한 번만 적는 것 — 업무 모드를 쓰는 법 · 자리에서 잇는 법


class Floor:
    def __init__(self, state: dict) -> None:
        self.state, self.held = state, threading.RLock()
        self.rooms: dict[str, Work] = {}
        self.book, self.lines, self.voice = Book(), Lines(S.note), Voice()
        self.turn: Callable[[Work], None] = lambda work: None      # 줄의 말 하나를 하는 손 — ``agent_work_turn`` 이 건다

    def holds(self, work: Work) -> bool:
        """아직 그 방이 이 일을 쥐고 있나."""
        return self.rooms.get(work.conv) is work

    def busy(self, conv: str) -> bool:
        """그 방의 일감 대화가 일하는 중이거나, 줄에 선 말이 있거나, 무엇을 여쭙는 중인가."""
        work = self.rooms.get(conv)
        return bool(work and (work.run or work.waiting or work.asking))

    def asks(self, conv: str) -> bool:
        """그 방의 대화가 답을 내며 물었고, 아직 그 답을 안 들었나."""
        work = self.rooms.get(conv)
        return bool(work and not work.run and W.asks(work.replied))

    def errand(self, conv: str) -> str:
        """그 방의 대화가 쥔, 챙기는 에이전트가 넘긴 일의 열쇠 — 없으면 ""."""
        work = self.rooms.get(conv)
        return work.errand if work else ""

    def in_work(self, conv: str) -> bool:
        """그 방에 그냥 적으시는 말이 업무 모드에 시키시는 일인가."""
        work = self.rooms.get(conv)
        return bool(work and not work.handed)

    def say(self, work: Work, text: str, reply_to: int = 0, went: Landed | None = None) -> None:
        self.voice.say(work.conv, text, reply_to, went=went)

    def say_chat(self, work: Work, text: str) -> None:
        """방이 업무 모드를 나온 뒤에 하는 말 — 채팅 모드의 표를 단다."""
        self.voice.say(work.conv, text, of_work=False)

    def ask(self, work: Work, text: str, reply_to: int = 0, went: Landed | None = None) -> None:
        """물음이 들었을 수 있는 말 — 그냥 적은 대답을 안 듣는 방이면 대답하는 법을 단다."""
        self.say(work, W.asking(text, S.alias_of(work.conv)) if work.handed and not work.alone else text, reply_to, went)

    def how(self, work: Work) -> str:
        """업무 모드를 쓰는 법 — 이 방에 한 번 적으면 그 뒤로는 비어 있다."""
        return W.how(work.tool, work.alone) if self.book.once(work.conv, MODE_TOLD) else ""

    def save(self, work: Work) -> None:
        if self.holds(work):
            (self.book.keep if work.tool else self.book.waits)(work.conv, work.row())

    def later(self, work: Work, do: Callable[..., object], *given: object) -> None:
        self.lines.put(work.conv, functools.partial(do, work, *given))

    def next(self, work: Work, n: int = 1) -> None:
        for _ in range(n):
            self.later(work, self.turn)

    def scene(self, work: Work) -> C.Scene:
        """이 방에 이제 온 말을 읽는 쪽에 댈 자리(``agent_work_sense``) — 잠금을 쥐고 부른다."""
        now, held = Q.name(work.seat), next((x.m.words for x in work.waiting if x.state == HELD), "")
        facts = {"now": now, "first": Q.name(work.first or work.seat), "just": work.just}
        if work.asking == WHICH:
            return C.Scene(C.WORKING, before=W.UNCLEAR.format(asked=W.short(held)), which=True, **facts)
        if work.asking:
            wish = work.wish and W.ASKED_STILL.format(by=by(Q.name(work.wish)))
            return C.Scene(C.ASKING, held=held, before=wish or W.ASKED.format(by=by(now)), earlier=told_earlier(work.conv, work.earlier) if work.asking == MODE else (), **facts)
        if work.run:
            return C.Scene(C.RUNNING, doing=work.called, **facts)
        return C.Scene(C.WORKING, before=work.replied, asks=W.asks(work.replied), **facts)

    def heard(self, m: T.Message, room: dict, work: Work | None) -> E.Meant:
        return E.meant(m, room, work, self.state["done"], work is None and self.book.left(m.conv))

    # ── 못 읽은 말 ───────────────────────────────────────────────────────

    @property
    def unread(self) -> dict[str, int | None]:
        """켠 사람이 적으신 말을 끝내 못 읽은 방마다, 그렇다고 알린 글의 id(아직이면 None) — 다시 떠도 남는다."""
        return self.state.get("unread", {})

    def missed(self, conv: str) -> None:
        """맡겨 둔 일을 멈추는 말이었을 수 있어, 알린 뒤에 하신 말을 읽을 때까지 그 일은 상대에게 아무것도 안 보낸다."""
        with self.held:
            S.keep(self.state, unread={**self.unread, conv: None})

    def told_missed(self, conv: str, at: int) -> None:
        with self.held:
            if conv in self.unread:
                S.keep(self.state, unread={**self.unread, conv: at})

    def read(self, conv: str, at: int) -> None:
        """켠 사람의 글(``at`` — 그 id)을 읽었다 — 켠 사람만 보는 방의 말은 어느 방의 일에나 하신 말이다."""
        with self.held:
            self.forget({x for x, told in self.unread.items() if told is not None and told < at and conv in (x, R.SELF_CHAT)})

    def forget(self, rooms: set[str]) -> None:
        with self.held:
            if rooms & self.unread.keys():
                S.keep(self.state, unread={x: told for x, told in self.unread.items() if x not in rooms})

    def held_long(self, conv: str) -> bool:
        """여쭌 것의 답을 기다리느라 못 읽고 있는 말이 그 방에 오래 있나."""
        work = self.rooms.get(conv)
        return bool(work) and any(x.typed and x.state == HELD and time.time() - x.typed >= READ_S for x in list(work.waiting))

    def waits_word(self, conv: str) -> bool:
        """이 방에서 하는 일이 켠 사람의 다음 말을 기다려야 하나."""
        return any(x in self.unread or self.held_long(x) for x in {R.SELF_CHAT, conv})

    def throw(self, work: Work, spare: bool = False) -> list[str]:
        """켠 사람의 뜻이 아니라 일이 안 돼 줄의 말을 버린다(``Work.drop``)."""
        if any(x.typed and not (spare and x.spared) for x in work.waiting):
            self.missed(work.conv)
        return work.drop(spare)

    # ── 맺고 놓기 ────────────────────────────────────────────────────────

    def finish(self, work: Work) -> None:
        work.ending = True
        if work.run or work.waiting:
            self.say(work, W.HANDED_ENDING.format(call=work.call) if work.handed else W.ENDING)
        self.later(work, self.end)

    def end(self, work: Work) -> None:
        """「끝」 — 앞에 선 일을 다 마친 뒤 제 차례에 온다. 그 사이 다시 부르셨으면 안 끝낸다. 자리에서 잇는 법은 켠 사람만 보는 방에, 방마다 한 번 적는다."""
        with self.held:
            if not work.ending or work.waiting or not self.holds(work):
                return
            del self.rooms[work.conv]
            self.book.end(work.conv)
        work.release()
        S.note("work end")
        if work.handed:
            return self.say_chat(work, W.OVER_NOW)
        self.say_chat(work, W.OVER_NOW + (W.AT_DESK.format(tool=work.tool) if work.opened and work.alone else ""))
        if work.opened and not work.alone and self.book.once(work.conv, DESK_TOLD):
            self.voice.say(R.SELF_CHAT, W.AT_DESK_OF.format(room=S.called_room(work.conv), tool=work.tool), of_work=False)

    def leave(self, work: Work, said: str) -> None:
        """방을 업무 모드에서 내보낸다. 대화의 번호는 남겨, 다시 부르면 잇는다."""
        self.close_out(work)
        busy = work.run is not None
        if work.run:
            work.run.stop(X.OFF)
        if work.squeezing:
            work.squeezing.stop(X.OFF)
        work.release()
        S.note(f"work left {'busy' if busy else 'idle'}")
        if told := W.left(said, busy, self.throw(work)):
            self.say_chat(work, told)

    def unopen(self, work: Work) -> None:
        """열려던 방을 없던 일로 한다 — 앞서 하던 대화의 줄은 그대로 남는다."""
        self.rooms.pop(work.conv, None)
        self.book.unopened(work.conv)

    def back_to(self, work: Work, row: Row) -> None:
        """이 방에서 앞서 하던 대화로 돌아간다 — 거기서 마지막으로 시킨 일도 그 이름으로 다시 든다."""
        work.back_to(row)
        work.job = posted_in(work.conv).get(row["job"])
        self.save(work)

    def gone(self, row: Row) -> str:
        """그 대화를 하던 앱을 못 쓰면 방에 할 말 — 쓸 수 있으면 ""."""
        try:
            K.usable(K.TOOLS[row["tool"]])
        except B.Failed as e:
            return W.CANNOT_RESUME.format(why=str(e).rstrip("."))
        return ""

    def gone_back(self, work: Work, row: Row) -> str:
        """앞서 하던 대화로 바꿨다고 방에 할 말."""
        return W.gone_back(row["last"], Q.name(work.seat), bool(work.halted))

    def close_out(self, work: Work) -> None:
        self.rooms.pop(work.conv, None)
        self.book.leave(work.conv)


def told_earlier(conv: str, rows: list[Row]) -> tuple[str, ...]:
    return W.earlier(rows, posted_in(conv)) if rows else ()


def posted_in(conv: str) -> dict[int, T.Message]:
    """그 방에 서 있는 글을 id 로 — 캐시를 못 읽으면 빈 것이다."""
    try:
        there = rooms_of(conv)
        return {m.id: m for m in R.posted(shelf.read().messages) if m.conv in there}
    except T.CacheError:
        return {}
