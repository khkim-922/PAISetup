"""맡은 일을 한 방에 하나씩 챙기는 손 — 켠 사람의 허락을 켠 사람과 둘이 말하는 방(``agent_home``)에서 받고, 그 방의 말을 부르지 않아도 들으며, 제 차례에만 답하고, 정하실 것은 여쭙고, 다 되면 「나에게 채팅」에 보고하고 조용해진다.
전용 에이전트(``agent_clerk_book``)이 선 방에서는 말을 거는 분마다 건 하나를 열어 같은 길로 챙긴다 — 허락은 에이전트를 만드실 때 받았다.

부르는 꼴::

    charges = Charges(floor, links, settled, to_desk)      # ``to_desk(id, job, note)`` 는 업무 대화에 할 일을 넘기는 손(참 · 넘길 수 없으면 거짓 · 그 방이 일하거나 답을 기다리면 None). ``settled()`` 는 켠 사람의 말을 대화가 다 읽을 때까지 기다린다. ``links`` 는 에이전트끼리의 손(``agent_link``) — 상대도 에이전트를 켜 두셨으면 방 대신 그 길로 주고받는다
    told = charges.take(conv, wish, errand)      # 대화가 적은 맡기기나 전하기(``agent_charge_sheet.Wish``)를 받는다 — ``errand`` 는 그 대화가 쥔 일의 열쇠. 맡긴 방에 할 말(없으면 "")
    charges.takes(m)                     # 새 글 하나 — 상대가 이 에이전트를 부른 글이면 참
    charges.open()                       # 켠 사람이 두고 말씀하실 수 있는 일들(``agent_owner_ear.Open``) — 어느 일에 하신 말인지는 귀가 가른다
    charges.tick()                       # 지켜보는 판마다 — 할 차례가 온 일을 그 일의 줄에 세운다
    charges.from_bot(id, what, text, paths)      # 상대의 에이전트가 보낸 것 — 받았으면 참
    charges.quiet() · charges.close(again)

무엇을 할 차례인가는 온 글이 아니라 장부와 방에 선 글에서 낸다(``_due``) — 온 글은 언제 볼지만 정한다. 그래서 꺼져 있던 동안의 글도, 다시 온 글도 한 번만 답한다. 일마다 한 줄이라 한 일의 차례는
겹치지 않는다.

조각 — 장부 ``agent_charge_book`` · 한 장 ``agent_charge_sheet`` · 방 ``agent_charge_room`` · AI 에 묻기 ``agent_charge_turn`` · 하는 말 ``agent_charge_words`` · 귀에 대는 꼴 ``agent_charge_ear`` · 방에서 누구로 말하나 ``agent_charge_speaker`` ·
전용 에이전트에 온 말 받기 ``agent_clerk_door`` · 이슈 ``agent_issue``.
"""

from __future__ import annotations

import functools
import pathlib
import time
import uuid
from collections.abc import Callable

import agent_charge_book as K
import agent_charge_ear as E
import agent_charge_room as L
import agent_charge_sheet as C
import agent_charge_turn as A
import agent_charge_words as W
import agent_clerk_book as B
import agent_clerk_files as CF
import agent_intro as N
import agent_issue as I
import agent_link_book as LK
import agent_link_words as LW
import agent_marks as M
import agent_owner_ear as H
import agent_post as P
import agent_send
import agent_settings as S
import agent_skills
import agent_stand as J
import agent_work_told as WT
import teams_bot
import teams_cache as T
import teams_rooms as R
from agent_charge_book import Book, Charge
from agent_charge_speaker import speaker, whom
from agent_clerk_door import Door
from agent_run import Failed
from agent_home import called
from agent_lines import Lines
from agent_link import Links
from agent_link_ask import SILENT_S, has_bot
from agent_owner_ear import Open, Order
from agent_voice import NOT_WENT, File, given, last_at, unsendable
from agent_work_floor import Floor
from teams_body import called_name

SETTLE_S = 20                  # 방의 말이 이만큼 멎은 뒤에 본다 — 이어 적는 말의 가운데에 끼어들지 않게
LANDS_S = 10                   # 방금 올린 글이 이 PC 의 캐시에 서기를 기다린다 — 제가 한 말을 모르고 또 하지 않게
LINGER_S = 5 * 60              # 인사까지 한 뒤 이만큼 답할 말이 없으면 마쳤다고 알린다
LISTENS_S = 24 * 60 * 60       # 마쳤다고 알린 뒤에도 이만큼은 상대의 말을 듣는다 — 인사 뒤에 생각난 것을 물으시기도 한다
NUDGE_S = 2 * 24 * 60 * 60     # 상대의 말이 이만큼 없으면 한 번 챙긴다
AGAIN_S = 10 * 60              # AI 나 보내기가 안 된 뒤 다시 해 보는 틈
MOST_SAID = 20                 # 한 일에서 이만큼 올렸는데 안 끝났으면 계속할지 여쭙는다
MOST_REDO = 2                  # 답을 짓는 사이 방에 새 말이 서면 다시 짓는 수 — 말이 안 멎는 방에서도 답은 나간다
OFFICE = range(9, 18)          # 먼저 말을 거는 시각
KEPT_HANDLED = 500
QUIET_S = 3 * 24 * 60 * 60     # 전용 에이전트의 건은 이만큼 말이 없으면 접는다
LOOK_EACH_S = 60 * 60          # 올린 이슈가 닫혔나 보는 틈
WAITED_S = 90 * 24 * 60 * 60   # 이만큼 지나도 안 닫힌 이슈는 그만 기다린다


class NoSend(Exception):
    """처음 글을 보이는 그대로 보낼 수 없다 — 까닭을 든다."""


class Charges:
    def __init__(self, floor: Floor, links: Links, settled: Callable[[], None], to_desk: Callable[[str, str, str], bool | None]) -> None:
        self._links, self._settled, self._to_desk = links, settled, to_desk
        self._floor, self._voice, self._book, self._lines = floor, floor.voice, Book(), Lines(S.note)
        self._stirred: dict[str, float] = {}      # 방에 말이 선 때 — 볼 것이 있을 수 있다
        self._after: dict[str, float] = {}        # 이때까지는 안 해 본다
        self._redone: dict[str, int] = {}
        self._looked: dict[str, float] = {}       # 올린 이슈를 마지막으로 본 때
        self._door, self._clerks, self._knocked = Door(), [], True      # 지금 있는 전용 에이전트 · 그 에이전트들이 볼 것이 있을 수 있다
        self._sorry: set[str] = set()             # 안 된다고 알린 일 — 되기 전에는 또 안 알린다
        self._recover()

    def _recover(self) -> None:
        """도중에 꺼졌다 떴다 — 올리던 글은 갔는지 모르니 다시 안 올리고 봐 달라고 한다."""
        for charge in self._book.all():
            if charge.live:
                self._stirred[charge.id] = time.time()
            if charge.live and charge.sending:
                self._book.write(charge, sending=False)
                self._not_sure(charge)
            elif charge.state == K.ASKED and not charge.asked:      # 여쭌 글이 못 섰다
                self._book.write(charge, state=K.NEW)
            elif charge.live and charge.asking:
                self._tell(charge, charge.asking, waits=True)

    # ── 맡기 ──────────────────────────────────────────────────────────────

    def take(self, conv: str, wish: C.Wish, errand: str = "") -> str:
        who = called_name(wish.who)
        if wish.report:
            return self._reported(errand, who, wish.words)
        try:
            sheet = _sendable(C.read(wish.words.replace(C.OWNER_NAME, N.owner_name() or W.NAMELESS)))
            at, room, who = _placed(conv, who, sheet)
        except NoSend as e:
            return W.CANNOT.format(who=who, why=e)
        except C.Lacking as e:
            return W.CANNOT.format(who=who, why=W.LACKING.format(why=e))
        except L.NoRoom as e:
            return W.CANNOT.format(who=who, why=e)
        if not S.room_of(S.config(), at):
            return W.CANNOT.format(who=who, why=W.ROOM_OFF.format(room=room))
        here = [x for x in self._book.all() if x.conv == at and not (x.over or x.bot)]
        if any(_holds_room(x) for x in here):
            return W.CANNOT.format(who=who, why=W.BUSY_ROOM.format(room=room, home=called()))
        for old in here:                       # 아직 허락 전인 한 장은 새것이 대신한다
            if not old.live:
                self._book.write(old, state=K.REFUSED)
        charge = self._book.add(Charge(uuid.uuid4().hex, at, room, who, sheet._asdict(), most=MOST_SAID))
        S.note(f"charge asked {charge.id[:8]}")
        return "" if conv == R.SELF_CHAT else W.ASKING.format(home=called())

    def _ask_leave(self, charge: Charge) -> None:
        sheet = A.sheet_of(charge)
        first, files = given(sheet.first)
        name = teams_bot.face_name("")
        speaks = W.AS_OWNER.format(alias=S.alias_of(charge.conv)) if not name else "" if teams_bot.attached("", charge.conv) else W.JOINS.format(alias=name)
        bots = _by_bots(sheet) and has_bot(charge.conv, charge.who)
        self._book.write(charge, state=K.ASKED, asked=0, by_bots=bots)
        self._ask(charge, W.leave(sheet, charge.who, charge.room, N.introduced("", charge.conv, first), [name for _, name in files], agent_skills.readable(), speaks, bots, SILENT_S // 60))

    def _revise(self, charge: Charge, words: str) -> None:
        if charge.over:
            return
        try:
            sheet = _sendable(A.revised(charge, words))
            at, room, _ = _placed(charge.conv, charge.who, sheet) if (sheet.room, sheet.mail) != (charge.sheet["room"], charge.sheet.get("mail", "")) else (charge.conv, charge.room, "")
        except (Failed, C.Lacking, NoSend, L.NoRoom) as e:      # 못 고친 것에 하신 「네」가 고치기 전의 한 장을 허락한 것이 되지 않게, 한 장을 다시 보인다
            self._tell(charge, W.NOT_REVISED.format(why=str(e).rstrip(".")))
            return self._book.write(charge, state=K.NEW)
        self._book.write(charge, sheet=sheet._asdict(), conv=at, room=room, state=K.NEW)

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message) -> bool:
        """방에 말이 섰다고 적어 둔다 — 상대가 이 에이전트를 부른 글이면 참: 챙기는 쪽이 답한다."""
        self._knocked = True
        charges = self._book.all()
        for charge in charges:
            if charge.live and charge.conv == m.conv:
                self._stirred[charge.id] = time.time()
        return not m.mine and E.calls(m, charges)

    def open(self) -> list[Open]:
        """켠 사람이 두고 말씀하실 수 있는 일들."""
        return [*(E.of_charge(x, functools.partial(self._heard, x)) for x in self._book.all()), *(E.of_clerk(x, functools.partial(self._ordered, x)) for x in B.every())]

    def _ordered(self, clerk: B.Clerk, said: Order) -> None:
        """전용 에이전트를 부르신 말 — 건 하나가 아니라 에이전트에 선다."""
        if clerk.rests:
            told = W.RESTING
        elif said.what in (H.STOP, H.DENY):
            B.wrote(clerk.id, rests=True)
            told = W.RESTS
        elif said.what == H.REAL and clerk.sheet["practice"]:
            B.wrote(clerk.id, sheet={**clerk.sheet, "practice": False}, since=int(time.time() * 1000))
            for charge in self._book.all():
                if charge.bot == clerk.id:
                    self._fold(charge)
            told = W.FOR_REAL
        else:
            told = W.CLERK_HOW
        self._voice.say(R.SELF_CHAT, told.format(alias=clerk.name), head=M.CHARGED)

    def _heard(self, charge: Charge, said: Order) -> None:
        if said.what == H.HOW:
            self._tell(charge, E.progress(charge))
        elif charge.over:
            self._tell(charge, W.IS_OVER)
        elif charge.bot and said.what == H.REAL:
            if clerk := B.by_id(charge.bot):
                self._ordered(clerk, said)
        elif charge.live and not charge.began and said.what == H.DENY:
            self._while_on(charge, said._replace(what=H.STOP))
        elif charge.live and not charge.began and said.what == H.DO:      # 허락하셨지만 아직 안 보냈다 — 고친 한 장을 다시 보이고, 그때까지 안 보낸다
            self._book.write(charge, state=K.ASKED, asked=0)
            self._lines.put(charge.id, functools.partial(self._revise, charge, said.words))
        elif charge.live:
            self._while_on(charge, said)
        elif said.what == H.ALLOW:
            self._agreed(charge, said.m)
        elif said.what in (H.DENY, H.STOP):
            self._finish(charge, K.REFUSED, W.REFUSED.format(who=charge.who))
        else:
            self._lines.put(charge.id, functools.partial(self._revise, charge, said.words))

    def _agreed(self, charge: Charge, m: T.Message) -> None:
        """마지막으로 보여 드린 한 장에 하신 「응」만 허락이다 — 앞의 한 장에 하셨으면 지금 것을 다시 보여 드리고, 고치는 중이면 고친 것이 곧 선다."""
        if self._lines.busy(charge.id) or charge.state == K.NEW:
            return
        if C.passed(A.sheet_of(charge).until):
            return self._finish(charge, K.EXPIRED, W.NOT_BEGUN.format(who=charge.who))
        there = [x for x in self._book.all() if x.live and not x.bot and x.conv == charge.conv]
        if any(map(_holds_room, there)):
            return self._tell(charge, W.CANNOT.format(who=charge.who, why=W.BUSY_ROOM.format(room=charge.room, home=called())))
        now = m.quoted == charge.asked if m.quoted else 0 < charge.asked < m.id
        for old in there if now else []:       # 마치고 듣기만 하던 일은 새 일에 자리를 내준다
            self._finish(old, K.DONE, "")
        self._book.write(charge, state=K.ON if now else K.NEW, asked=0, last=time.time())
        if now and C.waits(A.sheet_of(charge)):
            self._tell(charge, E.progress(charge))

    def _while_on(self, charge: Charge, said: Order) -> None:
        """챙기는 중에 하신 말 — 여쭌 것의 답이거나 새로 시키신 것이다. 무엇인지는 챙기는 AI 가 읽는다."""
        if said.what == H.STOP:
            return self._finish(charge, K.STOPPED, (W.STOPPED_CASE if charge.bot else W.STOPPED).format(who=whom(charge), room=charge.room, alias=speaker(charge).alias))
        if said.what == H.REAL and charge.sheet["practice"]:
            return self._book.write(charge, sheet={**charge.sheet, "practice": False}, began=0, asked=0, notes=[], state=K.ON)
        self._book.noted(charge, L.OWNER, said.words, unread=True)
        self._book.write(charge, asked=0, most=charge.said + MOST_SAID)
        self._after.pop(charge.id, None)

    # ── 차례 ──────────────────────────────────────────────────────────────

    def tick(self) -> None:
        self._receive()
        for charge in self._book.all():
            if charge.over:
                if time.time() - charge.ended > K.KEPT_S:
                    self._book.drop(charge)
            elif self._lines.busy(charge.id):
                continue
            elif not speaker(charge).on:
                self._turned_off(charge)
            elif charge.state == K.NEW:
                if not self._floor.busy(R.SELF_CHAT):      # 그 방의 대화가 여쭙는 참이면 「응」이 어느 것의 답인지 모른다
                    self._ask_leave(charge)
            elif charge.state == K.ASKED:
                if C.passed(A.sheet_of(charge).until):
                    self._finish(charge, K.EXPIRED, W.NOT_BEGUN.format(who=charge.who))
            elif charge.doing and self._floor.errand(R.SELF_CHAT) != charge.id:
                self._lost(charge)
            elif self._waits_word(charge):
                continue
            elif not agent_send.needs_login(charge.conv, charge.bot) and (do := self._due(charge)):
                self._lines.put(charge.id, do)

    def _waits_word(self, charge: Charge) -> bool:
        """켠 사람의 말을 끝내 못 읽어 다음 말씀을 기다리나 — 전용 에이전트의 건은 켠 사람의 말로 안 움직인다."""
        return not charge.bot and self._floor.waits_word(charge.conv)

    def _receive(self) -> None:
        """전용 에이전트가 선 방에 온 말로 건을 연다 — 새 말이 왔거나 에이전트가 바뀐 판에만 방을 본다."""
        clerks = B.every()
        if self._knocked or clerks != self._clerks:
            self._clerks, self._knocked = clerks, False
            sheets = {x.id: x.sheet for x in clerks}
            for charge in self._book.all():      # 한 장을 바꾸셨으면 하던 건도 그대로 한다 — 이미 올린 이슈만 올린 저장소에서 본다
                if not charge.over and charge.bot in sheets and (now := {**sheets[charge.bot], **({"repo": charge.sheet["repo"]} if charge.issues else {})}) != charge.sheet:
                    self._book.write(charge, sheet=now)
            try:
                came = self._door.arrivals(clerks, self._book.all())
            except (OSError, T.CacheError):      # Teams 가 파일을 갈아 끼우는 중이다 — 다음 판에 다시 본다
                self._knocked = True
                raise
            for charge in came:
                charge.most, self._stirred[charge.id] = MOST_SAID, time.time()
                self._book.add(charge)

    def _due(self, charge: Charge) -> functools.partial | None:
        """이 일에 지금 할 것 — 없으면 None."""
        now, turn = time.time(), functools.partial(self._turn, charge)
        if now < self._after.get(charge.id, 0):
            return None
        if not charge.began:
            return None if C.waits(A.sheet_of(charge)) else functools.partial(self._start, charge)
        if charge.link and self._links.silent(charge.link):
            return functools.partial(self._to_person, charge)
        if charge.todo and self._desk_free(charge):
            return functools.partial(self._hand_over, charge)
        if charge.unread:
            by = {who for who, _ in charge.notes[-charge.unread:]}
            return functools.partial(turn, W.OWNER_SAID if L.OWNER in by else W.DESK_SAID if L.DESK in by else W.BOT_SAID.format(who=charge.who)) if now - charge.last >= LANDS_S else None
        if charge.id in self._stirred:
            return functools.partial(turn, W.CAME) if now - self._stirred[charge.id] >= SETTLE_S else None
        if charge.todo or charge.doing:            # 하라고 하신 일이 남았다 — 기한이 지났거나 말이 멎었다고 맺지 않는다
            return None
        if charge.state == K.CLOSING:
            return functools.partial(self._close_up, charge) if now - charge.last >= LINGER_S else None
        if charge.bot:
            return self._due_quiet(charge, now)
        if charge.state == K.WAITING:
            return functools.partial(self._finish, charge, K.DONE, "") if now - charge.last >= LISTENS_S else None
        if C.passed(A.sheet_of(charge).until):
            return functools.partial(turn, W.LATE)
        waits = now - charge.last >= NUDGE_S and not (charge.nudged or charge.asked or charge.sheet["practice"])
        return functools.partial(turn, W.SILENT) if waits and _office() else None

    def _due_quiet(self, charge: Charge, now: float) -> functools.partial | None:
        """말이 멎은 전용 에이전트의 건에 할 것 — 올린 이슈가 닫혔나 보거나, 오래됐으면 접는다."""
        if now - charge.last >= (WAITED_S if charge.issues else QUIET_S) and not charge.asked:
            return functools.partial(self._finish, charge, K.DONE, "")
        return functools.partial(self._look_issues, charge) if charge.issues and now - self._looked.get(charge.id, 0) >= LOOK_EACH_S else None

    def _close_up(self, charge: Charge) -> None:
        if charge.bot and not charge.issues:
            return self._finish(charge, K.DONE, "")
        self._book.write(charge, state=K.WAITING)
        if not charge.bot:
            self._tell(charge, W.DONE.format(who=charge.who, text=charge.report))

    def _look_issues(self, charge: Charge) -> None:
        self._looked[charge.id] = time.time()
        for n in charge.issues:
            try:
                text = I.closed(charge.sheet["repo"], n)
            except I.NoIssue as e:
                return S.note(f"charge issue {charge.id[:8]} {type(e).__name__}")
            if text is not None:
                return self._turn(charge, W.FIXED.format(n=n, text=text or W.NO_CLOSING), fixed=n)

    def _start(self, charge: Charge) -> None:
        self._settled()                            # 「응」에 이어 말리셨을 수 있다 — 나간 글은 못 거둔다
        if charge.state != K.ON or self._waits_word(charge):
            return
        if charge.sheet["practice"]:
            self._book.write(charge, began=int(time.time() * 1000))
            return self._tell(charge, W.STARTED_PRACTICE.format(room=charge.room))
        first, files = given(charge.sheet["first"])
        if charge.by_bots and (link := self._links.begin(charge.id, charge.conv, charge.who, first, files)):
            self._book.write(charge, link=link.id, began=int(time.time() * 1000), last=time.time())
            return self._tell(charge, W.STARTED_BOTS.format(who=charge.who))
        if self._post(charge, first, 0, files, began=int(time.time() * 1000)):
            self._tell(charge, W.STARTED.format(who=charge.who))

    def _to_person(self, charge: Charge) -> None:
        """그분의 에이전트가 안 이어진다 — 거두고, 허락받은 그 글을 그분께 바로 보낸다."""
        S.note(f"charge to person {charge.id[:8]}")
        self._links.drop(charge.link)
        self._book.write(charge, link="", by_bots=False)
        if charge.said or E.spoke(charge):      # 그 사이 그분이 방에서 말씀하셨다 — 거기에 이어 말하지, 처음 글을 또 보내지 않는다
            self._stirred[charge.id] = time.time()
            return
        self._book.write(charge, began=0)
        self._start(charge)

    def from_bot(self, id: str, what: str, text: str, paths: list[pathlib.Path]) -> bool:
        charge = next((x for x in self._book.all() if x.id == id and not x.over), None)
        if charge and what == LK.WORKING:
            self._tell(charge, text)
        elif charge:
            files = f" (붙은 파일: {' · '.join(p.name for p in paths)}. 켠 사람에게 이미 건넸다)" if paths else ""
            self._book.noted(charge, L.THEIR_BOT, f"({LW.WHY[what]}) {text}{files}", unread=True)
            self._book.write(charge, last=time.time(), nudged=0.0)
            if paths:
                self._tell(charge, W.FROM_BOT.format(who=charge.who, files="\n".join(f"[파일 {p}]" for p in paths)))
        return True

    # ── 업무 대화에 시키기 ─────────────────────────────────────────────────────

    def _desk_free(self, charge: Charge) -> bool:
        """업무 대화에 이 일의 할 것을 넘겨도 되나 — 다른 일의 결과를 아직 안 돌려줬으면 기다린다: 결과가 누구의 것인지 섞이지 않게."""
        other = self._floor.errand(R.SELF_CHAT)
        return not (self._floor.busy(R.SELF_CHAT) or self._floor.asks(R.SELF_CHAT) or any(x.doing and x.live and x.id == other != charge.id for x in self._book.all()))

    def _wish(self, charge: Charge, job: str, told: bool) -> None:
        """말로 안 끝나는 일 — 켠 사람이 방금 하라고 하신 것(``told``)은 이미 줄에 섰고(``_follow``), 아니면 여쭙는다: 상대의 말만으로 켠 사람의 계정이 움직이지 않게."""
        if charge.sheet["practice"]:
            self._book.noted(charge, "네가 연습으로 보인 할 일", job)
            self._tell(charge, W.WOULD_DO.format(job=job))
        elif told:
            self._book.noted(charge, "네가 업무 대화에 시킨 일", job)
            if not self._desk_free(charge):
                self._tell(charge, W.IN_LINE.format(who=whom(charge)))
        else:
            self._ask(charge, W.ASK.format(who=whom(charge), text=W.MAY_DO.format(job=job)))

    def _hand_over(self, charge: Charge) -> None:
        try:
            files = [WT.attached(m) for m in L.brought(charge)]
            note = W.job(C.written(A.sheet_of(charge)), whom(charge), charge.who, charge.room, L.looked(charge, speaker(charge).names).lines, files)
        except T.CacheError:                       # Teams 가 파일을 갈아 끼우는 중이다 — 다음 판에 다시 본다
            return
        went = self._to_desk(charge.id, charge.todo, note)
        if went is None or charge.over:
            return
        S.note(f"charge to desk {charge.id[:8]} {went}")
        self._book.write(charge, todo="", doing=went)
        if not went:
            self._book.noted(charge, "프로그램이 업무 대화에 못 넘긴 일", "다시 하라고 하시면 다시 시킨다")
            self._tell(charge, W.NOT_HANDED.format(who=whom(charge)))

    def _lost(self, charge: Charge) -> None:
        """업무 대화가 결과를 안 돌려주고 끝났다 — 상대가 말없이 기다리지 않게 켠 사람에게 알린다."""
        self._book.write(charge, doing=False)
        self._book.noted(charge, "프로그램이 알린 것", "업무 대화가 끝났다는 말 없이 멈췄다. 했는지는 모른다. 켠 사람이 다시 하라고 하시면 다시 시킨다")
        self._tell(charge, W.LOST.format(who=whom(charge)))

    def _reported(self, errand: str, who: str, words: str) -> str:
        """업무 대화가 시킨 일을 마쳤다 — 그 대화가 쥔 일(``errand``)에 적어 둔다. 쥔 것이 그분의 일이 아니면 하나뿐인 그분의 일에. 켠 사람에게 보일 말을 낸다: 상대에게 갈 것은 켠 사람도 본다."""
        his = [x for x in self._book.all() if x.live and x.began and who in (called_name(x.who), called_name(whom(x)))]
        charge = next((x for x in his if x.id == errand), his[0] if len(his) == 1 else None)
        if charge is None:
            return W.NO_CHARGE.format(who=who)
        self._book.noted(charge, L.DESK, words, unread=True)
        self._book.write(charge, doing=False)
        text, files = given(words)
        return W.REPORTED.format(who=whom(charge), text=text) + (W.WITH.format(names=" · ".join(name for _, name in files)) if files else "")

    def _turn(self, charge: Charge, happened: str, fixed: int = 0) -> None:
        stirred, owner = self._stirred.pop(charge.id, None), (charge.unread, charge.began)
        if charge.over:
            return
        try:
            scene = L.looked(charge, speaker(charge).names)
            if happened == W.CAME:
                happened = self._called_for(charge, scene)
            if not happened:
                return self._folded(charge)
            open_issues = I.open_ones(charge.sheet["repo"]) if charge.bot and charge.sheet["repo"] else []
            turn = A.answered(charge, scene, happened + _besides(charge, happened == W.OWNER_SAID), open_issues, CF.texts(scene.files))
            if charge.over or self._moved_on(charge, scene, happened, owner):
                return
        except (Failed, T.CacheError, I.NoIssue) as e:
            return self._not_now(charge, happened, str(e), stirred)
        if turn.amend and happened == W.OWNER_SAID and not charge.bot:
            self._amend(charge, turn.amend)
            return self._turn(charge, W.AMENDED_SO)
        if turn.issues and not self._file(charge, turn.issues, stirred):
            return
        self._sorry.discard(charge.id)
        if turn == A.Turn() and happened == W.CAME:
            S.note(f"charge quiet {charge.id[:8]}")
            self._book.write(charge, handled=_with(charge.handled, scene.ids))
            return self._folded(charge)
        self._follow(charge, scene, turn, happened, owner[0], fixed)

    def _amend(self, charge: Charge, words: str) -> None:
        """켠 사람이 챙기는 중에 바꾸신 칸을 고친다 — 그 말씀이 곧 허락이다."""
        old = A.sheet_of(charge)
        try:
            new = C.amended(old, words)
        except C.Lacking as e:
            return self._tell(charge, W.NOT_REVISED.format(why=e))
        self._book.write(charge, sheet=new._asdict())
        if told := W.amended(charge.who, old, new, agent_skills.readable()):
            self._tell(charge, told)

    def _called_for(self, charge: Charge, scene: L.Scene) -> str:
        """방에 선 새 말이 AI 에 물을 까닭, 한 일에 할 말을 다 썼으면 "". 답할 말인가는 AI 가 정한다."""
        if not scene.fresh:
            return ""
        self._book.write(charge, last=time.time(), nudged=0.0)
        if charge.said >= charge.most:
            if not charge.asked:
                self._ask(charge, W.MANY.format(who=whom(charge), n=charge.said))
        else:
            return W.CALLED if scene.calls else W.CAME
        self._book.write(charge, handled=_with(charge.handled, scene.ids))
        return ""

    def _moved_on(self, charge: Charge, scene: L.Scene, happened: str, owner: tuple[int, int]) -> bool:
        """답을 짓는 사이 말이 더 섰나 — 그 말까지 보고 다시 짓는다. 켠 사람이 그 사이 직접 답하셨거나, 이 일을 두고 달리 시키셨을 수 있다(``owner`` 는 짓기 전의 그 자리)."""
        self._settled()                            # 방금 하신 말이 이 일을 멈추거나 바꾸시는 말일 수 있다
        if not self._wanted(charge):
            return True
        if (charge.unread, charge.began) != owner or self._waits_word(charge):
            self._stirred[charge.id] = time.time()
            return True
        now = L.looked(charge, speaker(charge).names)
        if happened == W.LATE or not set(now.ids) - set(scene.ids) or self._redone.get(charge.id, 0) >= MOST_REDO:
            self._redone.pop(charge.id, None)
            return False
        self._redone[charge.id] = self._redone.get(charge.id, 0) + 1
        self._stirred[charge.id] = time.time()
        return True

    def _not_now(self, charge: Charge, happened: str, why: str, stirred: float | None) -> None:
        S.note(f"charge turn {charge.id[:8]} failed")
        if happened == W.LATE:
            return self._finish(charge, K.EXPIRED, W.EXPIRED.format(who=charge.who, text="").rstrip())
        self._again(charge, stirred, W.AI_FAILED.format(who=whom(charge), why=why.rstrip("."), room=charge.room))

    def _again(self, charge: Charge, stirred: float | None, told: str) -> None:
        self._after[charge.id] = time.time() + AGAIN_S
        if stirred:
            self._stirred[charge.id] = stirred
        if charge.id not in self._sorry:
            self._sorry.add(charge.id)
            self._tell(charge, told)

    # ── 전용 에이전트 ────────────────────────────────────────────────────────────

    def _file(self, charge: Charge, issues: tuple[tuple[int, str], ...], stirred: float | None) -> bool:
        """이슈를 올리고 켠 사람에게 알린다 — 다 됐으면 참. 못 올렸으면 이 차례를 뒤에 다시 한다: 방에는 아직 올렸다고 하지 않는다."""
        alias, repo, kept = speaker(charge).alias, charge.sheet["repo"], {"who": charge.who}
        for n, text in issues if repo else ():
            title, _, body = text.partition("\n")
            if charge.sheet["practice"]:
                self._book.noted(charge, "네가 연습으로 보인 이슈", text)
                self._tell(charge, W.WOULD_FILE.format(repo=repo, how=W.WOULD_ADD.format(n=n) if n else W.WOULD_OPEN, text=text))
                continue
            try:
                if n:
                    I.added(repo, n, text)
                else:
                    number = I.opened(repo, title.strip(" #*"), body.strip() or title)
            except I.NotSure:
                self._book.noted(charge, "네가 올리다 끊긴 이슈", text)
                self._ask(charge, W.MAYBE_FILED.format(alias=alias, repo=repo, **kept))
                continue
            except I.NoIssue as e:
                self._again(charge, stirred, W.NOT_FILED.format(alias=alias, repo=repo, why=str(e).rstrip("."), **kept))
                return False
            number = n or number
            S.note(f"charge issue {charge.id[:8]} {'added' if n else 'opened'}")
            self._book.write(charge, issues=list(dict.fromkeys([*charge.issues, number])))
            self._book.noted(charge, f"네가 이슈 #{number} 에 {'덧붙인' if n else '올린'} 글", text)
            self._tell(charge, W.FILED.format(alias=alias, repo=repo, how=(W.ADDED if n else W.OPENED).format(n=number), text=title if not n else text, **kept))
        return True

    def _folded(self, charge: Charge) -> None:
        """할 말이 없다 — 전용 에이전트가 아직 한마디도 안 나눈 분의 건이면 접는다."""
        if charge.bot and not (charge.said or charge.notes):
            self._fold(charge)

    def _fold(self, charge: Charge) -> None:
        """말할 것이 없던 건을 자취 없이 접는다."""
        self._door.left(charge)
        self._book.drop(charge)
        self._knocked = True                       # 가르는 사이 그분이 이어 적으셨을 수 있다

    # ── 따르기 ─────────────────────────────────────────────────────────────

    def _follow(self, charge: Charge, scene: L.Scene, turn: A.Turn, happened: str, read: int, fixed: int) -> None:
        S.note(f"charge turn {charge.id[:8]}{''.join(f' {k}' for k, v in turn._asdict().items() if v)}")
        if happened == W.LATE:
            return self._finish(charge, K.EXPIRED, W.EXPIRED.format(who=charge.who, text=turn.tell or turn.over).rstrip())
        seen = {"handled": _with(charge.handled, scene.ids), "unread": max(charge.unread - read, 0), **({"nudged": time.time()} if happened == W.SILENT else {}),
                **({"issues": [n for n in charge.issues if n != fixed]} if fixed else {})}
        told = happened in (W.OWNER_SAID, W.AMENDED_SO)
        if turn.do and told and not charge.sheet["practice"]:      # 방에 말하는 도중에 꺼져도 하라고 하신 것은 남는다
            seen["todo"] = "\n\n".join(filter(None, (charge.todo, turn.do)))
        room, files = given(turn.room)
        files = [f for f in files if any(who == L.DESK and f[0] in words for who, words in charge.notes)]      # 켠 사람이 주라고 하신 파일만 나간다
        by_line = happened not in (W.CAME, W.CALLED) and self._links.hears(charge.link)
        if not by_line and (why := unsendable(files)):      # 두 PC 가 바로 건네는 파일은 Teams 를 안 거친다
            files = []
            self._tell(charge, W.NOT_ATTACHED.format(who=whom(charge), why=why))
        turn = turn._replace(room=room or (W.HERE if files else ""))
        by_line, brings = by_line and turn.room, W.WITH.format(names=" · ".join(name for _, name in files)) if files else ""
        if by_line and self._links.asked_back(charge.link) and turn.ask:      # 켠 사람의 답을 듣고 나서 답한다 — 확인해 보겠다는 말은 그 에이전트에게 답이 된다
            self._book.write(charge, **seen)
        elif by_line and (link := self._links.reworded(charge.link, turn.room, files)):      # 그분이 아직 허락하시기 전이다
            self._book.write(charge, link=link.id, **seen)
            self._book.noted(charge, "네가 상대의 에이전트에게 고쳐 한 부탁", turn.room + brings)
            self._tell(charge, W.REWORDED.format(who=whom(charge), text=turn.room + brings))
        elif by_line and self._links.asked_back(charge.link):
            self._links.say(charge.link, turn.room, files)
            self._book.write(charge, said=charge.said + 1, last=time.time(), **seen)
            self._book.noted(charge, "네가 상대의 에이전트에게 한 말", turn.room + brings)
            self._tell(charge, W.TO_BOT.format(who=charge.who, text=turn.room + brings))
        elif turn.room and not charge.sheet["practice"]:
            to = 0 if R.kind_of(charge.conv, "") == "1:1" else charge.began if fixed else scene.last      # 고쳐졌다는 말은 처음 하신 말씀에 건다
            if not self._post(charge, turn.room, to, files, **seen):
                return
        else:
            self._book.write(charge, **seen)
            if turn.room:
                self._book.noted(charge, "네가 연습으로 보인 말", turn.room)
                self._tell(charge, W.WOULD_SAY.format(room=charge.room, text=turn.room))
        if turn.tell:
            self._tell(charge, W.TELL.format(who=whom(charge), text=turn.tell))
        if turn.over and not turn.do and not (charge.state == K.WAITING and not turn.room):      # 다 된 것이 그대로면 마쳤다고 또 알리지 않는다
            self._book.write(charge, state=K.CLOSING, report=turn.over, last=time.time())
        elif charge.state in (K.CLOSING, K.WAITING) and (turn.room or turn.ask or turn.do):      # 다 된 줄 알았는데 아니었다
            self._book.write(charge, state=K.ON)
        if turn.ask:
            self._ask(charge, W.ASK.format(who=whom(charge), text=turn.ask))
        if turn.do and (told or not turn.ask):
            self._wish(charge, turn.do, told)

    def _post(self, charge: Charge, text: str, reply_to: int, files: list[File] = (), **seen: object) -> bool:
        """방에 올린다 — ``seen`` 은 이 글로 끝나는 차례의 칸들이라 올리기 전에 적는다: 도중에 꺼져도 같은 답을 두 번 안 올린다. 저절로 풀릴 까닭으로 못 갔으면 되돌려 뒤에 다시 한다."""
        was = {key: getattr(charge, key) for key in seen}
        me = speaker(charge)
        self._book.write(charge, sending=True, **seen)
        try:
            text_there = P.headed(me.alias, P.chat_text(text), me.head)
            state = why = ""
            for to in dict.fromkeys((reply_to, 0)):      # 답장을 걸 글이 지워졌으면 답장만 거절된다
                if state in ("", *NOT_WENT) and self._wanted(charge):
                    got = P.deliver(charge.conv, text_there, to, list(files), wanted=lambda: self._wanted(charge), bot=charge.bot, tell=False)
                    state, why = got.state, got.got.why
        except (OSError, R.Refused) as e:
            state = type(e).__name__
        self._book.write(charge, sending=False)
        S.note(f"charge post {charge.id[:8]} {state}")
        if state in P.RETRY or state == agent_send.LOGIN.state:
            self._book.write(charge, **was)
            self._after[charge.id] = time.time() + AGAIN_S
            self._stirred[charge.id] = time.time()
        elif state == agent_send.SHUT and not (charge.said or charge.bot):      # 본인 이름으로는 안 보낸다 — 까닭을 말하고 한 장을 다시 보여, 풀린 뒤에 「응」이면 다시 들어가 본다
            self._tell(charge, W.NOT_IN.format(who=whom(charge), why=why.rstrip(".")))
            J.again("", charge.conv)
            self._book.write(charge, **was, state=K.NEW)
        elif files and state not in ("", agent_send.DROPPED, *agent_send.WENT):      # 회사 서버가 파일을 안 받는다 — 말은 간다
            self._tell(charge, W.NOT_ATTACHED.format(who=whom(charge), why="회사 서버가 받지 않았습니다"))
            return self._post(charge, text, reply_to, **seen)
        elif state in agent_send.WENT:
            self._book.write(charge, said=charge.said + 1, last=time.time())
            if state != "sent":
                self._not_sure(charge)
        elif state and state != agent_send.DROPPED:
            self._finish(charge, K.STOPPED, W.NOT_SENT.format(who=whom(charge), text=text))
        return state in agent_send.WENT

    def _wanted(self, charge: Charge) -> bool:
        return not charge.over and speaker(charge).on

    # ── 켠 사람에게 ─────────────────────────────────────────────────────────

    def _finish(self, charge: Charge, state: str, told: str) -> None:
        if not charge.over:
            self._book.write(charge, state=state, asked=0, unread=0)
            S.note(f"charge {state} {charge.id[:8]}")
            self._links.drop(charge.link)
            if charge.bot:
                self._door.left(charge)
            if told:                    # 전용 에이전트의 건은 맺을 때마다 알리지 않는다
                self._tell(charge, told)

    def _turned_off(self, charge: Charge) -> None:
        self._finish(charge, K.STOPPED, "" if charge.bot or charge.state == K.WAITING else W.STOPPED_OFF.format(who=charge.who, room=charge.room))

    def _ask(self, charge: Charge, text: str) -> None:
        """답을 기다리는 말 — 챙기는 중이면 그 답을 읽을 AI 도 무엇을 여쭸는지 알게 적어 둔다."""
        if charge.live:
            self._book.noted(charge, "여쭌 것", text)
        if self._floor.in_work(R.SELF_CHAT) or self._floor.busy(R.SELF_CHAT) or self._floor.asks(R.SELF_CHAT):
            text += W.BY_REPLY
        self._book.write(charge, asking=text)
        self._tell(charge, text, waits=True)

    def _not_sure(self, charge: Charge) -> None:
        self._ask(charge, W.NOT_SURE.format(who=whom(charge), room=charge.room))

    def _tell(self, charge: Charge, text: str, waits: bool = False) -> None:
        def went(ids: list[int], wrong: list[str]) -> None:
            at = last_at(ids, wrong)
            self._book.write(charge, told=[*charge.told, *ids], **({"asked": at, "asking": ""} if waits and at and not charge.over else {}))
        self._voice.say(R.SELF_CHAT, text, head=M.CHARGED, went=went)

    def quiet(self) -> bool:
        return self._lines.quiet()

    def close(self, again: bool) -> None:
        """``again`` 이 아니면 에이전트를 다 끄신 것이다 — 뒤에 다시 켜셔도 그때의 허락으로 말하지 않는다."""
        for charge in [] if again else self._book.all():
            self._turned_off(charge)
        self._lines.close()


def _with(handled: list[int], ids: tuple[int, ...]) -> list[int]:
    return list(dict.fromkeys([*handled, *ids]))[-KEPT_HANDLED:]


def _holds_room(charge: Charge) -> bool:
    """그 방에서 새 일을 못 맡게 하나 — 마쳤다고 알리고 듣기만 하는 일은 자리를 내준다."""
    return charge.live and charge.state != K.WAITING


def _placed(conv: str, who: str, sheet: C.Sheet) -> tuple[str, str, str]:
    """일을 챙길 방 — 회사 메일을 적었으면 그 주소의 분과의 1:1 방이다(없으면 연다). 이름만으로 찾으면 이름이 같은 다른 분일 수 있다."""
    return L.opened(who, sheet.mail) if sheet.mail and L.alone_with(conv, sheet.room) else L.found(conv, who, sheet.room)


def _sendable(sheet: C.Sheet) -> C.Sheet:
    """처음 글을 보이신 그대로 보낼 수 있나 — 못 보낼 것이면 허락을 여쭙기 전에 ``NoSend``."""
    first, files = given(sheet.first)
    if not first or len(first) > P.ANSWER_CHARS:
        raise NoSend(W.TOO_LONG.format(most=P.ANSWER_CHARS)) if first else C.Lacking(C.FIRST)
    if why := unsendable(files):
        raise NoSend(W.NO_FILE.format(why=why))
    return sheet


def _besides(charge: Charge, by_owner: bool) -> str:
    """무슨 일이 있었나에 덧붙일 것 — 다 된 뒤에 온 말이면 조용한 쪽을 고르게 한다. 켠 사람이 하신 말이면 그대로 따를 일이라 안 붙인다."""
    if by_owner:
        return "" if charge.bot else _may_amend()
    return W.CLOSING if charge.state == K.CLOSING or charge.state == K.WAITING and not charge.bot else ""


def _may_amend() -> str:
    return W.MAY_AMEND.format(names=" · ".join(C.NAMES[key] for key in C.AMENDS), skills=" · ".join(sorted(agent_skills.readable())))


def _by_bots(sheet: C.Sheet) -> bool:
    """상대도 에이전트를 켜 두셨으면 에이전트끼리 할 일인가 — 방을 고르셨거나 그분께 바로 하라고 하셨거나 연습이면 아니다."""
    return not (sheet.room or sheet.human or sheet.practice)


def _office() -> bool:
    now = time.localtime()
    return now.tm_wday < 5 and now.tm_hour in OFFICE
