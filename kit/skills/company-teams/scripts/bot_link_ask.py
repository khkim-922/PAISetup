"""부탁하는 쪽 — 대화가 적은 부탁을 상대에게 걸고, 온 답을 그 대화에 돌려준다. 두 PC 를 잇는 일은 ``bot_link_reach`` 가 한다.

부르는 꼴::

    left, favors = favors_in(said)       # 대화의 답에서 부탁의 토막을 뗀다 — ``Favor(이름, 말, 거두는 말인가)``
    asker = Asker(book, voice, hear)     # ``hear(link, note)`` 는 그 부탁을 건 대화에 글을 넘기는 손 — 넘겼으면 참, 지금은 못 받으면 None, 그 대화가 끝났으면 거짓
    told = asker.ask(conv, session, m, favor)      # 부탁을 건다 — 방에 할 말(없으면 "")
    asker.tick(link, met)                # 온 것이 있으면 돌려준다. ``met`` 은 상대와 마지막으로 닿은 때
"""

from __future__ import annotations

import pathlib
import re
import time
import uuid
from collections.abc import Callable
from typing import NamedTuple

import bot_link_book as K
import bot_link_files as F
import bot_link_words as W
import bot_settings as S
import teams_cache as T
import teams_rooms as R
from bot_link_book import Book, Link
from bot_voice import Voice, given
from bot_work_words import short
from teams_body import short_name
from teams_shelf import shelf

MARK = re.compile(r"^[ \t>*`]*\[부탁( 거두기)? ([^\]\n]+)\][ \t*`]*$", re.M)
SILENT_S = 3 * 60             # 주소를 알린 뒤 이만큼 상대가 안 붙으면 그렇다고 한 번 알린다


class Favor(NamedTuple):
    who: str
    words: str
    withdraws: bool = False


class Unknown(Exception):
    """부탁할 분을 못 찾았다 — 까닭을 든다."""


def favors_in(said: str) -> tuple[str, list[Favor]]:
    marks = list(MARK.finditer(said))
    ends = [*(m.start() for m in marks[1:]), len(said)]
    return said[:marks[0].start()].strip() if marks else said, [Favor(m[2].strip(), said[m.end():end].strip(), bool(m[1])) for m, end in zip(marks, ends)]


class Asker:
    def __init__(self, book: Book, voice: Voice, hear: Callable[[Link, str], bool | None]) -> None:
        self._book, self._voice, self._hear = book, voice, hear

    # ── 걸기 ──────────────────────────────────────────────────────────────

    def ask(self, conv: str, session: str, m: T.Message, favor: Favor) -> str:
        who = _called(favor.who)
        open_ = [x for x in self._book.all() if x.asks and not x.over and x.conv == conv and x.who == who]
        if favor.withdraws:
            return self._withdraw(who, open_)
        words, files = given(favor.words)
        if not words:
            return W.CANNOT_ASK.format(who=who, why=W.NOTHING_SAID)
        back = next((x for x in open_ if x.state == K.BACK), None)
        try:
            link = back or self._new(conv, session, m, who, words)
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

    def _new(self, conv: str, session: str, m: T.Message, who: str, words: str) -> Link:
        via, account = whom(conv, who)
        return self._book.add(Link(uuid.uuid4().hex, True, conv, via, who, account, words, m.id, session))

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
        if time.time() - link.at > K.KEPT_S:
            self._voice.say(link.conv, W.EXPIRED.format(who=link.who, words=short(link.words)), of_work=False)
            self._book.put(link, K.CANCELED)
        elif link.posted and not link.silent and not met and link.state == K.NEW and time.time() - link.posted_at > SILENT_S:
            self._book.write(link, silent=True)
            self._voice.say(link.conv, W.SILENT.format(who=link.who), of_work=False)

    def _took(self, link: Link, item: K.Item) -> bool:
        """온 것 하나를 본다 — 대화가 지금 못 받으면 거짓이고, 다음 판에 다시 본다."""
        what = item["what"]
        if what in W.WHY:
            paths = F.placed(self._book, link, item)
            heard = self._hear(link, W.came(link.who, link.words, what, item["text"], paths))
            if heard is None:
                return False
            if not heard:
                self._voice.say(link.conv, W.told(link.who, what, item["text"], paths), link.m, of_work=False)
        S.note(f"link came {link.id[:8]} {what}")
        if what == K.SUBMITTED and link.silent:
            self._voice.say(link.conv, W.MET.format(who=link.who), of_work=False)
        if what == K.WORKING and link.via != link.conv and link.state != K.WORKING:      # 같은 방이면 그쪽 봇이 거기에 말한다
            self._voice.say(link.conv, W.WORKS.format(who=link.who), of_work=False)
        self._book.write(link, state=what)
        return True


def _called(name: str) -> str:
    """「@김민수 과장님」 → 「김민수」."""
    return short_name(name.strip().lstrip("@")).removesuffix("님")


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
            if there and room != conv and who not in map(_called, there.members):      # 1:1 방은 많다 — 그분의 것만 푼다
                continue
            ids = R.ids_in(room, cache.messages, cache.rooms)
            seen = seen or bool(there and who in map(_called, there.members))
            found |= {account: (room, name) for name, account in ids.items() if _called(name) == who and account not in mine}
        if len(found) > 1:
            raise Unknown(W.SAME_NAME.format(names=" · ".join(name for _, name in found.values())))
        if found:
            account, (room, _) = next(iter(found.items()))
            return room, account
    raise Unknown(W.NO_ACCOUNT if seen else W.NO_ONE)
