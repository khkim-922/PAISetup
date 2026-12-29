"""에이전트끼리 부탁하고 받는 일의 손 — 방의 글에서 주소와 허락을 듣고, 부탁마다 부탁하는 쪽(``agent_link_ask``) · 받는 쪽(``agent_link_do``) · 여럿이 함께 하는 일(``agent_job``) · 두 PC 를 잇는
쪽(``agent_link_reach``)을 차례로 부른다.

부르는 꼴::

    links = Links(floor, hear, settled)          # ``hear`` 는 ``agent_link_ask`` 의 것, ``settled()`` 는 켠 사람의 말을 대화가 다 읽을 때까지 기다린다
    links.begin(charge, room, who, words, files) # 맡은 일을 그분의 에이전트에게 건다 — ``Link``, 그분이 에이전트를 안 켜셨으면 None
    links.silent(id) · links.asked_back(id)      # 건 지 한참인데 그 에이전트가 안 이어졌나 · 그 에이전트가 되묻고 기다리나
    links.hears(id)                              # 지금 한 말이 그 에이전트에게 가나 — 되묻고 기다리거나, 허락 전이라 고쳐 걸 수 있다
    links.say(id, words, files)                  # 되물은 것에 답한다 — ``files`` 는 (자리, 보일 이름)들(``agent_voice.given``)
    links.drop(id)                               # 아직 안 끝났으면 거둔다
    links.reworded(id, words, files)             # 그분이 아직 허락하시기 전이면 말을 더해 다시 건다 — 새 ``Link``, 아니면 None. 앞서 건넨 파일은 따라간다
    links.takes(m)                               # 다른 분의 에이전트가 주소를 알린 글이면 맡고 참
    links.open()                                 # 켠 사람이 두고 말씀하실 수 있는 부탁들(``agent_owner_ear.Open``)
    links.ask(conv, session, m, favor)           # 대화가 적은 부탁(``Favor``)이나 함께 하는 일(``agent_job_sheet.Share``)을 건다 — 방에 할 말
    links.tick()                                 # 지켜보는 판마다
    links.known()                                # 함께 하는 일(``agent_job``) 가운데 정식 대화가 알 것
    links.quiet() · links.close()
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable

import agent_link_book as K
import agent_link_line as L
import agent_link_words as W
import agent_settings as S
import teams_cache as T
import teams_send as D
from agent_charge_sheet import MOST_DAYS
from agent_job import Jobs
from agent_job_sheet import Share
from agent_link_ask import SILENT_S, Asker, Favor, Hear
from agent_link_book import KEPT_S, NEW, Book, Link
from agent_link_do import Doer
from agent_link_reach import Reach
from agent_owner_ear import Open
from agent_voice import File
from agent_work_floor import Floor
from teams_body import called_name
from teams_shelf import shelf


class Links:
    def __init__(self, floor: Floor, hear: Hear, settled: Callable[[], None]) -> None:
        self._book, self._up = Book(), time.time()      # 꺼져 있던 동안은 상대가 못 붙었으니 기다린 것으로 안 센다
        self._reach = Reach(self._book, _says, _me)
        self._jobs = Jobs(self._book, floor, _me, self._reach.met)
        self._asker, self._doer = Asker(self._book, floor.voice, hear, self._jobs.within), Doer(self._book, floor, settled, self._jobs.scope)
        self.known: Callable[[], str] = self._jobs.known
        self.begin: Callable[..., Link | None] = self._asker.begin
        self._unsure: list[tuple[T.Message, L.Door]] = []      # 내 계정을 아직 몰라 누구에게 온 것인지 못 가린 글
        self._doer.recover()

    def ask(self, conv: str, session: str, m: T.Message, favor: Favor | Share) -> str:
        return self._jobs.share(conv, favor) if isinstance(favor, Share) else self._asker.ask(conv, session, m, favor)

    # ── 맡은 일이 거는 것 ───────────────────────────────────────────────────

    def silent(self, id: str) -> bool:
        link = self._book.get(id)
        return bool(link) and link.state == NEW and not self._reach.met(link) and time.time() - max(link.posted_at or link.at, self._up) > SILENT_S

    def asked_back(self, id: str) -> bool:
        link = self._book.get(id)
        return bool(link) and link.state == K.BACK

    def hears(self, id: str) -> bool:
        link = self._book.get(id)
        return bool(link) and link.state in (NEW, K.SUBMITTED, K.BACK)

    def reworded(self, id: str, words: str, files: list[File] = ()) -> Link | None:
        link = self._book.get(id)
        return self._asker.reworded(link, words, files) if link and link.state in (NEW, K.SUBMITTED) else None

    def say(self, id: str, words: str, files: list[File] = ()) -> None:
        if link := self._book.get(id):
            self._asker.say(link, words, files)
            self._book.write(link, state=K.WORKING)

    def drop(self, id: str) -> None:
        link = self._book.get(id)
        if link and not link.over:
            self._book.put(link, K.CANCELED)

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message) -> bool:
        if not (m.mine or D.by_hand(m.id)) and (door := L.read(m.own)):
            self._door(m, door)
            return True
        return False

    def open(self) -> list[Open]:
        return [*self._asker.open(), *self._doer.open(), *self._jobs.open()]

    def _door(self, m: T.Message, door: L.Door) -> None:
        """남의 에이전트가 주소를 알렸다 — 아는 부탁이면 그리로 두드리고, 내게 온 새 부탁이면 장부에 세운다. 끈 방의 것과 묵은 것은 지나친다."""
        link = self._book.get(door.id)
        if link:
            if (m.by or door.by) == link.to and (not link.over or link.out) and m.at > link.door_at:      # 끝났어도 아직 못 건넨 답이 있으면 새 주소로 간다
                self._reach.heard(link, door, m.at)
            return
        if m.deleted or time.time() - m.at / 1000 > KEPT_S or not S.room_of(S.config(), m.conv):
            return
        if not (mine := _me()[0]):
            self._unsure.append((m, door))
            return
        if not door.meant_for(mine):
            return
        who = not m.by and door.name or re.split(r"[(_/\[]", m.sender, maxsplit=1)[0].strip() or "이름 모를 분"
        S.note(f"link favor {door.id[:8]}")
        self._reach.heard(self._book.add(Link(door.id, False, m.conv, m.conv, who, m.by or door.by, state=NEW)), door, m.at)

    def tick(self) -> None:
        unsure, self._unsure = self._unsure, []
        for m, door in unsure:
            self._door(m, door)
        for link in self._book.all():
            try:
                if link.hub or link.came and link.came[0]["what"] == K.INVITE:
                    self._jobs.took(link)
                elif link.asks:
                    self._asker.tick(link, self._reach.met(link))
                else:
                    self._doer.tick(link)
            except OSError as e:                       # 받은 파일을 아직 못 놓는다 — 다음 판에 다시 하고, 다른 부탁은 그대로 간다
                S.note(f"link tick {link.id[:8]} {type(e).__name__}")
            if link.over and time.time() - link.ended > (MOST_DAYS * 24 * 60 * 60 if link.hub and link.out else KEPT_S):      # 묵은 주소 글이 다시 와도 새 부탁으로 안 읽게 그만큼 든다. 함께 하던 일이 끝났다는 말은 오래 꺼져 있던 PC 에도 닿아야 한다
                self._book.drop(link)
        self._jobs.tick()
        self._reach.tick()

    def quiet(self) -> bool:
        return self._doer.quiet()

    def close(self) -> None:
        self._jobs.close()
        self._doer.close()
        self._reach.close()


def _says(link: Link) -> str:
    """방에 주소와 함께 적을, 사람이 읽을 말."""
    if link.hub and link.asks and not link.posted:
        return link.words
    return W.LINE_CHARGE.format(who=link.who) if link.charge else W.line(link.who, link.words) if link.asks and not link.hub else W.LINE_BACK.format(who=link.who)


def _me() -> tuple[str, str]:
    """나의 (회사 계정 id, 이름) — 내가 쓴 글이 이 PC 의 캐시에 아직 없으면 빈 글자들."""
    try:
        return next(((m.by, called_name(m.sender)) for m in shelf.read().messages if m.mine and m.by), ("", ""))
    except T.CacheError:
        return "", ""
