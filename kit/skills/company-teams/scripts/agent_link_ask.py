"""부탁하는 쪽 — 대화가 적은 부탁을 상대에게 걸고, 온 답을 그 대화에 돌려준다. 두 PC 를 잇는 일은 ``agent_link_reach`` 가 한다.

부르는 꼴::

    left, favors = favors_in(said)       # 대화의 답에서 부탁의 토막을 뗀다 — ``Favor(이름, 말, 거두는 말인가, 함께 하는 일의 이름)``
    asker = Asker(book, voice, hear, within)      # ``hear(link, what, text, paths)`` 는 온 것을 그 부탁을 건 쪽에 넘기는 손 — 넘겼으면 참, 지금은 못 받으면 None, 그 대화가 끝났으면 거짓.
                                         # ``within(일의 이름, 상대)`` 는 그 일의 id 와 상대의 계정 — 함께 하는 분이 아니면 None 이고, 그때는 여느 부탁으로 건다
    told = asker.ask(conv, session, m, favor)      # 부탁을 건다 — 방에 할 말(없으면 "")
    asker.tick(link, met)                # 온 것이 있으면 돌려준다. ``met`` 은 상대와 마지막으로 닿은 때

맡은 일(``agent_charge``)이 거는 것::

    link = asker.begin(charge, room, who, words)      # 그분도 에이전트를 켜 두셨으면 건다 — 아니면 None. 이미 건 일이면 그것을 낸다
    asker.say(link, words, files)        # 말 하나를 더 보낸다 — 못 읽은 파일이 있으면 글만 가고, 상대와 켠 사람에게 그렇다고 한다
    like(conv, who)                      # 온 이름이 아닌 부름에 걸리는 온 이름들
    has_bot(room, who)                   # 그분의 에이전트가 요즘 이 PC 의 방에 글을 올린 적이 있나
"""

from __future__ import annotations

import functools
import pathlib
import re
import time
import uuid
from collections.abc import Callable
from typing import NamedTuple

import agent_link_book as K
import agent_link_files as F
import agent_link_words as W
import agent_marks as M
import agent_owner_ear as H
import agent_settings as S
import teams_cache as T
import teams_rooms as R
from agent_charge_sheet import FENCE
from agent_intro import sender_of, whose
from agent_link_book import Book, Link
from agent_owner_ear import Open, Order
from agent_voice import File, Voice, given
from agent_work_words import short, when
from teams_body import called_name
from teams_shelf import shelf

MARK = re.compile(r"^[ \t>*`]*\[부탁( 거두기)? ([^\]\n]+)\][ \t*`]*$", re.M)
SEEN_S = 14 * 24 * 60 * 60    # 그분의 에이전트가 이 안에 올린 글이 있으면 켜 두신 것으로 본다
SILENT_S = 3 * 60             # 주소를 알린 뒤 이만큼 상대가 안 붙으면 그렇다고 한 번 알린다


Hear = Callable[[Link, str, str, list[pathlib.Path]], bool | None]


class Favor(NamedTuple):
    who: str
    words: str
    withdraws: bool = False
    job: str = ""


class Unknown(Exception):
    """부탁할 분을 못 찾았다 — 까닭을 든다."""


def favors_in(said: str) -> tuple[str, list[Favor]]:
    said = FENCE.sub("", said) if MARK.search(said) else said      # 표지와 말을 코드 울타리로 감싸 적기도 한다
    marks = list(MARK.finditer(said))
    ends = [*(m.start() for m in marks[1:]), len(said)]
    return said[:marks[0].start()].strip() if marks else said, [Favor(m[2].partition("·")[0].strip(), said[m.end():end].strip(), bool(m[1]), m[2].partition("·")[2].strip()) for m, end in zip(marks, ends)]


class Asker:
    def __init__(self, book: Book, voice: Voice, hear: Hear, within: Callable[[str, str], tuple[str, str] | None]) -> None:
        self._book, self._voice, self._hear, self._within = book, voice, hear, within

    # ── 걸기 ──────────────────────────────────────────────────────────────

    def ask(self, conv: str, session: str, m: T.Message, favor: Favor) -> str:
        who = called_name(favor.who)
        open_ = [x for x in self._book.favors() if x.asks and not x.over and x.conv == conv and x.who == who]
        if favor.withdraws:
            return self._withdraw(who, open_)
        words, files = given(favor.words)
        if not words:
            return W.CANNOT_ASK.format(who=who, why=W.NOTHING_SAID)
        back = next((x for x in open_ if x.state == K.BACK or f"/{x.id}/" in m.cmid), None)      # 뒤의 것은 이 부탁이 되물어 연 차례다 — 답을 짓는 사이 그쪽 상태가 바뀌었을 수 있다
        try:
            link = back or self._new(conv, session, m, who, words, favor.job)
            self._book.put(link, K.MESSAGE, words, [pathlib.Path(p) for p, _ in files])
        except Unknown as e:
            return W.CANNOT_ASK.format(who=who, why=e)
        except OSError:
            if not back:
                self._book.drop(link)
            return W.CANNOT_ASK.format(who=who, why=W.NO_FILE)
        if back:
            self._book.write(link, state=K.WORKING)
        S.note(f"link asked {link.id[:8]}")
        return W.ANSWERED_BACK.format(who=who) if back else W.ASKED.format(who=who) if link.via != conv else ""

    def _new(self, conv: str, session: str, m: T.Message, who: str, words: str, job: str) -> Link:
        if job and (there := self._within(job, who)):
            return self._book.add(Link(uuid.uuid4().hex, True, conv, "", who, there[1], words, m.id, session, job=there[0], rides=True))
        if job and not has_bot(conv, who):
            raise Unknown(W.NO_BOT)
        via, account = whom(conv, who)
        return self._book.add(Link(uuid.uuid4().hex, True, conv, via, who, account, words, m.id, session))

    def begin(self, charge: str, room: str, who: str, words: str, files: list[File] = ()) -> Link | None:
        if link := next((x for x in self._book.all() if x.charge == charge), None):
            return link
        if not has_bot(room, who):
            return None
        via, account = whom(room, who)
        link = self._book.add(Link(uuid.uuid4().hex, True, R.SELF_CHAT, via, who, account, words, charge=charge, gives=list(map(list, files))))
        try:
            self._book.put(link, K.MESSAGE, words, [pathlib.Path(p) for p, _ in files])
        except OSError:                        # 건넬 파일이 그 사이 사라졌다
            self._book.drop(link)
            return None
        S.note(f"link charged {link.id[:8]}")
        return link

    def say(self, link: Link, words: str, files: list[File]) -> None:
        try:
            self._book.put(link, K.MESSAGE, words, [pathlib.Path(p) for p, _ in files])
        except OSError:
            lost = W.FILES_LOST.format(names=" · ".join(name for _, name in files))
            self._book.put(link, K.MESSAGE, f"{words}\n{lost}")
            self._say(link, f"{link.who} 님의 에이전트에게 글만 보냈습니다. {lost}")

    def reworded(self, link: Link, words: str, files: list[File]) -> Link:
        """맡은 일이 건 부탁을 거두고, 말을 더해 다시 건다."""
        self._book.put(link, K.CANCELED)
        again = self._book.add(Link(uuid.uuid4().hex, True, link.conv, link.via, link.who, link.to, f"{link.words}\n\n{words}", charge=link.charge, gives=[*link.gives, *(x for x in map(list, files) if x not in link.gives)]))
        self.say(again, again.words, again.gives)
        return again

    # ── 켠 사람이 하시는 말 ────────────────────────────────────────────────────

    def open(self) -> list[Open]:
        """대화가 건 부탁들 — 맡은 일이 건 것은 그 일로 듣는다. 거두라는 말과 어떻게 됐냐는 말만 여기 것이다."""
        return [Open(x.id, W.NAME_ASKED.format(who=x.who, words=short(x.words)), W.STATES[x.state], functools.partial(self._heard, x), x.conv, does=frozenset((H.STOP, H.DENY, H.HOW)), since=H.since(x.at, x.told))
                for x in self._book.favors() if x.asks and not x.over and not x.charge]

    def _heard(self, link: Link, said: Order) -> None:
        if said.what == H.HOW:
            return self._say(link, W.HOW_ASKED.format(who=link.who, words=short(link.words), at=when(link.at), state=W.SO_FAR[link.state]))
        if not link.over:
            self._book.put(link, K.CANCELED)
            self._say(link, W.TAKEN_BACK.format(who=link.who))

    def _withdraw(self, who: str, links: list[Link]) -> str:
        for link in links:
            self._book.put(link, K.CANCELED)
        return (W.TAKEN_BACK if links else W.NOTHING_ASKED).format(who=who)

    # ── 돌려주기 ───────────────────────────────────────────────────────────

    def tick(self, link: Link, met: float) -> None:
        while item := self._book.next(link):
            if not link.over and not self._took(link, item):
                return
            self._book.done(link)
        if link.over:
            return
        if time.time() - link.since > K.KEPT_S:
            if link.charge:
                self._hear(link, K.REJECTED, W.NO_LEAVE if link.state in (K.NEW, K.SUBMITTED) else W.NO_END, [])
            else:
                self._say(link, W.EXPIRED.format(who=link.who, words=short(link.words)))
            self._book.put(link, K.CANCELED)
        elif (link.posted or link.rides) and not link.charge and not link.silent and not met and link.state == K.NEW and time.time() - (link.posted_at or link.at) > SILENT_S:
            self._book.write(link, silent=True)
            self._say(link, W.SILENT.format(who=link.who))

    def _took(self, link: Link, item: K.Item) -> bool:
        """온 것 하나를 본다 — 대화가 지금 못 받으면 거짓이고, 다음 판에 다시 본다."""
        what = item["what"]
        if what in W.WHY:
            paths = F.placed(self._book, link, item)
            heard = self._hear(link, what, item["text"], paths)
            if heard is None:
                return False
            if not heard:
                self._say(link, W.told(link.who, what, item["text"], paths), link.m)
        S.note(f"link came {link.id[:8]} {what}")
        if what == K.SUBMITTED and link.silent:
            self._say(link, W.MET.format(who=link.who))
        if what == K.WORKING and link.via != link.conv and link.state != K.WORKING and not link.rides:      # 같은 방이면 그쪽 에이전트가 거기에 말한다
            works = W.WORKS.format(who=link.who)
            self._hear(link, what, works, []) if link.charge else self._say(link, works)
        self._book.write(link, state=what, moved=time.time())
        return True

    def _say(self, link: Link, text: str, reply_to: int = 0) -> None:
        self._voice.say(link.conv, text, reply_to, of_work=False)


def has_bot(room: str, who: str) -> bool:
    try:
        _, account = whom(room, who)
        messages = shelf.read().messages
        his = {account, *(bot for bot, owner in whose(messages).items() if owner == who)}      # 제 이름으로 말하는 에이전트는 소개한 글로 누구의 것인지 안다
        return any(sender_of(m) in his and M.any_bot(m.own) and time.time() - m.at / 1000 < SEEN_S for m in messages if not m.mine)
    except (Unknown, T.CacheError):
        return False


def whom(conv: str, who: str) -> tuple[str, str]:
    """(주소를 적을 방, 그분의 회사 계정 id) — 이 방에 계시면 이 방이고, 아니면 그분과의 1:1 채팅이다."""
    try:
        cache = shelf.read()
    except T.CacheError as e:
        raise Unknown(str(e)) from None
    mine = {m.by for m in cache.messages if m.mine and m.by}
    seen = False
    for rooms in ([conv], [x.conv for x in cache.rooms.values() if R.kind_of(x.conv, "") == "1:1"]):
        found: dict[str, tuple[str, str]] = {}
        for room in rooms:
            there = cache.rooms.get(room)
            if there and room != conv and who not in map(called_name, there.members):      # 1:1 방은 많다 — 그분의 것만 푼다
                continue
            ids = R.ids_in(room, cache.messages, cache.rooms)
            seen = seen or bool(there and who in map(called_name, there.members))
            found |= {account: (room, name) for name, account in ids.items() if called_name(name) == who and account not in mine}
        if len(found) > 1:
            raise Unknown(W.SAME_NAME.format(names=" · ".join(name for _, name in found.values())))
        if found:
            account, (room, _) = next(iter(found.items()))
            return room, account
    raise Unknown(W.NO_ACCOUNT if seen else W.NOT_FULL.format(who=who, names=" · ".join(near)) if (near := like(conv, who)) else W.NO_ONE)


def like(conv: str, who: str) -> list[str]:
    """성 없이 부른 이름(「민수」)에 걸리는, 이 방과 1:1 채팅의 온 이름들 — 고르지 않는다: 부탁은 확인 없이 가서, 잘못 고르면 다른 분이 받는다."""
    try:
        cache = shelf.read()
    except T.CacheError:
        return []
    who, here = called_name(who), {*R.ids_in(conv, cache.messages, cache.rooms), *(name for x in cache.rooms.values() if x.conv == conv or R.kind_of(x.conv, "") == "1:1" for name in x.members)}
    names = {called_name(x) for x in here - {m.sender for m in cache.messages if m.mine}}
    return sorted(x for x in names if x.endswith(who)) if len(who) > 1 and who not in names else []
