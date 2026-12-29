"""켠 사람이 적은 말 하나가 지금 걸려 있는 일(맡은 일 · 에이전트끼리의 부탁 · 전용 에이전트)에 하신 말인지 한 자리에서 가른다. 손마다 귀를 두면 먼저 걸린 손이 남의 것까지 받아 간다. 모델에 묻지 않는다.

부르는 꼴::

    ear = Ear(floor, open_)              # ``open_()`` 은 지금 걸려 있는 일(``Open``)들
    taken = ear.takes(m)                 # 그 일의 손에 넘겼거나(``HEARD``) 그 방의 대화가 읽어야 하는 말(``TALK``)이거나 에이전트의 이름으로 시작했을 뿐 비서에게 하신 말(``REST``)이다 — 어느 것도 아니면 None
    ear.claims(m)                        # 꺼져 있던 동안 적으셨어도 여기서 들을 말인가 — 아무것도 바꾸지 않는다
    ear.straight(m)                      # 그 방의 대화가 못 받는 말이다 — 여쭌 것의 답이거나 그 글에 건 답장이면 그 일의 손에 바로 넘기고 참
    items = ear.seen(conv)               # 그 방의 대화에 알릴 일들
    told = ear.obey(marks, keys, said)   # 대화가 답에 적은 표지(``agent_work_board``)를 따른다 — 못 따른 것을 방에 할 말로 낸다
    ear.tick()                           # 따르기로 한 것을 차례로 그 일의 손에 넘기고, 못 읽은 말 때문에 기다리는 일을 알린다
    ear.settled()                        # 켠 사람의 말을 대화가 읽는 동안 기다린다 — 나가는 글은 그 뒤에 보낸다: 방금 하신 말이 그 일을 멈추는 말일 수 있다. ``tick`` 과 다른 스레드에서 부른다
    ear.quiet()

또렷한 짧은 말(「응」 · 「그만」)이고 그 일이 하나로 서면 글자로 듣는다. 나머지는 그 방의 대화가 읽는다 — 앞에 오간 말을 다 아는 것이 대화뿐이라, 말 하나만 떼어 가르면 누구의 무슨 일인지 틀린다. 켠 사람과 둘이 말하는
방에서는 그냥 적은 말도 보고, 다른 방에서는 에이전트를 부른 말과 에이전트의 글에 건 답장, 여쭌 바로 뒤에 적은 말만 본다 — 나머지는 방 사람에게 하시는 말이다.
"""

from __future__ import annotations

import functools
import re
import time
from collections import deque
from collections.abc import Callable, Iterable
from typing import NamedTuple

import agent_marks as M
import agent_settings as S
import agent_work_board as BD
import agent_work_orders as O
import agent_work_pick as I
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_home import called
from agent_voice import last_at
from agent_work_floor import READ_S, Floor, posted_in
from agent_work_room import HELD, Said
from agent_work_words import asks

ALLOW, DENY, ASK, STOP, HOW, DO, REAL = "allow", "deny", "ask", "stop", "how", "do", "real"      # 하라 · 하지 마라 · 되묻는다 · 그만 · 어떻게 됐나 · 그 밖의 말 · 연습을 실제로
ALL = frozenset((ALLOW, DENY, ASK, STOP, HOW, DO, REAL))
HEARD, TALK, REST = "heard", "talk", "rest"
FOR_REAL = re.compile(r"(?:이제|그럼|좋아)?\s*(?:진짜로?|실제로|실전으로|연습\s*(?:끝|그만))\s*(?:내고|하고)?\s*(?:해|하자|시작|보내|부탁)?\s*(?:줘|주세요|요|자|해)?[\s.!~]*")
ONLY_STOPS = frozenset((STOP, DENY))      # 방 사람에게 하신 말일 수 있는 글에서 듣는 것
BOTH = "지금 두 가지가 답을 기다립니다: {names} · 업무 모드가 여쭌 것. 답하실 글에 답장으로 다시 적어 주세요."
UNREAD = "하신 말씀 가운데 못 읽은 것이 있습니다. 맡기신 일을 두고 하신 말씀일 수 있어, 다음 말씀을 주실 때까지 {names} 일로는 상대에게 말하지 않고 기다립니다."
UNANSWERED = "앞에 여쭌 것의 답을 주실 때까지 {names} 일로는 상대에게 말하지 않고 기다립니다. 들고 있는 말씀이 그 일을 두고 하신 말씀일 수 있습니다."
THERE = "{home}에 적어 두었습니다."
GONE = "그 일은 이미 끝나서 전하지 못했습니다. 더 하실 것이 있으면 새로 맡겨 주세요."
NOT_WAITING = "{name}: 지금 허락을 기다리는 글이 없어 보내지 않았습니다."
NO_MORE = "{name}: 이 일에는 말을 더 전할 수 없습니다. 거두고 새로 부탁하시려면 그렇게 적어 주세요."
BY_REPLY = "{name}: 허락하시는 말씀이면 여쭌 글에 답장으로 「응」이라고 적어 주세요."
NOT_TYPED = "맡겨 두신 일에는 직접 적어 주신 말씀만 전합니다. 전하려면 그렇게 적어 주세요."


class Order(NamedTuple):
    what: str
    words: str
    m: T.Message
    named: bool = False                     # 여러 일 가운데 이 일이라고 대화가 짚었나


class Open(NamedTuple):
    """걸려 있는 일 하나."""
    key: str
    name: str                               # 무슨 일인가 — 「김민수 님께 맡은 일: …」
    state: str                              # 지금 어떤가 — 대화가 본다
    hear: Callable[[Order], None]
    room: str = ""                          # 그 일을 하는 방 — 거기서 하신 「그만」은 그 일의 것이다
    asked: int = 0                          # 답을 기다리는 글
    asked_in: str = R.SELF_CHAT
    told: tuple[int, ...] = ()              # 그 일로 올린 글들 — 답장을 걸면 그 일의 말이다
    over: bool = False                      # 끝난 일이다 — 그 글에 답장하셨을 때만 본다
    rests: bool = False                     # 다 되었고 새 말만 듣는 중인가 — 이것뿐이면 둘이 말하는 방의 말을 대화로 돌리지 않는다
    reads: bool = False                     # 그 일의 손이 말의 뜻을 스스로 읽나
    here_only: bool = False                 # 이 일의 말은 켠 사람과 둘이 말하는 방에만 적히나 — 다른 방에서 말씀하셨으면 거기 적었다고 그 방에 알린다
    does: frozenset[str] = ALL - {ASK}      # 그 일의 손이 하는 것 — 나머지는 그 방의 대화가 듣는다. 되묻는 말을 따로 안 받는 손에는 그 밖의 말로 간다
    names: tuple[str, ...] = ()             # (전용 에이전트) 이 이름으로 부른 말만 이 일의 것이다
    bot: str = ""                           # (전용 에이전트가 하는 일) 그 에이전트의 ``key``
    since: int = 0                          # 이 일이 선 때(밀리초) — 그 전에 적으신 글은 이 일을 두고 하신 말이 아니다. 에이전트가 다시 뜨면 묵은 글도 다시 온다
    by_talk: bool = False                   # 여쭌 것이 그 방의 대화가 방금 부른 물음인가 — 대화의 답이 물음으로 끝났어도 「응」은 뒤에 선 이 물음의 답이다


class Taken(NamedTuple):
    how: str                                # ``HEARD`` · ``TALK`` · ``REST``
    words: str = ""                         # 부르는 말을 뗀 말
    bare: bool = False                      # 부르지 않고 적으셨나
    anchored: bool = False                  # 여쭌 것의 답이거나 그 일의 글에 건 답장인가


class _Weighed(NamedTuple):
    """글 하나를 지금 걸려 있는 일들에 대어 본 것."""
    here: list[Open]                        # 이 글이 두고 하는 말일 수 있는 일들
    words: str
    bare: bool
    what: str                               # 통째로 짧은 말이면 그 뜻
    sure: list[Open] | None                 # 글자만으로 어느 일인지 서면 그 일들
    anchored: list[Open]                    # 여쭌 것의 답이거나 그 일의 글에 건 답장이면 그 일들

    @property
    def for_talk(self) -> bool:
        """그 방의 대화가 읽어야 하나 — 멈추라는 말만 듣는 자리이거나 끝나고 듣기만 하는 일뿐이면 아니다."""
        return not all(x.does == ONLY_STOPS or x.over or x.rests and not self.anchored for x in self.here)


def exact(words: str) -> str:
    """온 글이 통째로 짧은 말일 때의 뜻 — 아니면 ""."""
    plain, order = I.of_sending(words), O.order_of(words).kind
    if FOR_REAL.fullmatch(words.strip()):
        return REAL
    if order in (O.STOP, O.END):
        return STOP
    return HOW if order == O.STATUS else ALLOW if I.agrees(plain) else DENY if I.declines(plain) else ""


def since(at: float, told: Iterable[int]) -> int:
    """일이 선 때 — 이 PC 의 시계가 앞서 있어도 그 일로 처음 올린 글보다 늦지 않게."""
    return min([int(at * 1000), *told])


def _quoted(m: T.Message, items: list[Open]) -> list[Open]:
    return [x for x in items if m.quoted and m.quoted in (*x.told, x.asked)][:1]


class Ear:
    def __init__(self, floor: Floor, open_: Callable[[], list[Open]]) -> None:
        self._floor, self._open = floor, open_
        self._orders: deque[tuple[str, Order]] = deque()      # 대화가 표지로 전한 것 — 다 넘긴 뒤에 뺀다
        self._told: set[str] = set()             # 못 읽은 말 때문에 기다린다고 말하는 중이거나 말한 방
        self._not_ours: set[str] = set()          # 그 방의 대화도 들을 말이라 이미 일의 손에 넘겼다

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message) -> Taken | None:
        if not m.mine or not (got := self._weighed(m)).here:
            return None
        waiting = [x for x in got.here if x.asked]
        if got.what in (ALLOW, DENY) and not m.quoted and waiting and self._floor.asks(m.conv) and not all(x.by_talk and x.asked_in == m.conv for x in waiting):
            S.answered(self._floor.state, m.cmid)
            self._floor.voice.say(m.conv, BOTH.format(names=" · ".join(x.name for x in waiting)), m.id, of_work=False)
            return Taken(HEARD)
        if got.sure is not None:
            return Taken(HEARD) if self._hear(m, got.sure, got.what, got.words) else None
        if got.here[0].names:
            return self._to_clerk(m, got)
        if got.bare and m.conv != R.SELF_CHAT and got.anchored and all(x.reads and x.room == m.conv for x in got.anchored):      # 그 방의 대화는 이 일을 모르고, 챙기는 쪽은 그 방의 말을 다 안다
            return Taken(HEARD) if self._hear(m, got.anchored, DO, got.words) else None
        return Taken(TALK, got.words, got.bare, bool(got.anchored)) if got.for_talk else None

    def claims(self, m: T.Message) -> bool:
        return m.mine and bool((got := self._weighed(m)).here) and (got.sure is not None or bool(got.anchored) or not got.here[0].names and got.for_talk)

    def straight(self, m: T.Message) -> bool:
        got = self._weighed(m)
        return len(got.anchored) == 1 and self._hear(m, got.anchored, DO, got.words)

    def _weighed(self, m: T.Message) -> _Weighed:
        here, words, bare = self._concerns(m)
        what = exact(words) if here else ""
        return _Weighed(here, words, bare, what, self._sure(m, here, what) if what else None, _quoted(m, here) or ([] if m.quoted else self._just_asked(m, here)))

    def _to_clerk(self, m: T.Message, got: _Weighed) -> Taken | None:
        """전용 에이전트를 부르신 말 — 그 에이전트가 여쭌 것의 답이 아니면 비서에게 하신 말이다. 비서가 꺼져 있으면 그 에이전트가 무엇을 듣는지 알린다."""
        if m.conv != R.SELF_CHAT:
            return None
        clerk, asked = got.here[0], [x for x in got.anchored if not x.names]
        if len(asked) != 1 and S.room_of(S.config(), m.conv):
            return Taken(REST, m.words.replace(M.CALL, ""))
        self._hear(m, asked if len(asked) == 1 else [clerk], DO, got.words)
        return Taken(HEARD)

    def _concerns(self, m: T.Message) -> tuple[list[Open], str, bool]:
        """(이 글이 두고 하는 말일 수 있는 일들, 부르는 말을 뗀 글, 부르지 않고 적었나)."""
        names, home = S.names_of(m.conv, S.alias_of(m.conv)), m.conv == R.SELF_CHAT
        if m.deleted or D.by_hand(m.id) or m.cmid in self._floor.state["done"] or m.cmid in self._not_ours or not R.posted([m]) or M.any_bot(m.own) or M.by_bot(S.with_name(m), names):
            return [], "", False
        items = [x for x in self._open() if x.since <= m.id]
        called_words = next((x for name in names if (x := M.called(m.words, name)) is not None), None)
        words, bare = m.words if called_words is None else called_words, called_words is None
        clerk, said = self._clerk(m, items)
        if clerk:                                  # 여쭌 것에 에이전트의 이름을 부르며 답하시기도 한다
            return [clerk, *((_quoted(m, items) or [x for x in items if x.bot == clerk.key and x.asked]) if home else [])], said, False
        if bare and m.own.startswith(M.CALL) or not words.strip() or O.order_of(words).kind == O.START:      # 앞의 것은 다른 에이전트를, 끝의 것은 업무 모드를 부른 말이다
            return [], words, bare
        if quoted := _quoted(m, items):
            return quoted, words, bare
        original = self._original(m)
        if home:
            return self._not_of_talk(m, [x for x in items if not (x.over or x.names)], original, words), words, bare
        return self._in_room(m, items, original, words, bare)

    def _not_of_talk(self, m: T.Message, here: list[Open], original: T.Message | None, words: str) -> list[Open]:
        """``here`` 가운데 이 말이 그 방의 대화에 하신 답이 아닐 때 볼 것."""
        names, answer, asked = S.names_of(m.conv, S.alias_of(m.conv)), exact(words) in (ALLOW, DENY), self._just_asked(m, here)
        if original and (M.of_work(S.with_name(original), names) or answer and not M.of_errand(original.own)):
            return []
        if not asked and (last := self._last(m)) and M.of_work(S.with_name(last), names) and (answer and asks(last.own) or f"「{words.strip()}」" in last.own):      # 그 방의 대화가 바로 앞에서 여쭌 것의 답이거나, 적으라고 대 준 말이다
            return []
        if self._floor.busy(m.conv) and exact(words) and not asked:      # 그 방에서 하던 업무 모드에 하신 말이다
            return [x for x in here if x.room == m.conv and O.order_of(words).kind == O.STOP]
        return here

    def _in_room(self, m: T.Message, items: list[Open], original: T.Message | None, words: str, bare: bool) -> tuple[list[Open], str, bool]:
        """여럿이 있는 방의 말 — 그 방에서 하거나 그 방에 여쭌 일만 본다: 다른 방의 일을 거기 답하지 않는다."""
        names, here = S.names_of(m.conv, S.alias_of(m.conv)), [x for x in items if m.conv in (x.room, x.asked_in) and not (x.over or x.names)]
        if not bare:
            return self._not_of_talk(m, here, original, words), words, bare
        if original and M.of_work(S.with_name(original), names):
            return [], words, bare
        if self._answers(m, asked := self._just_asked(m, items)):
            return asked, words, bare
        doing = [x for x in here if x.room == m.conv]
        if self._floor.in_work(m.conv):            # 업무 모드에 하신 「멈춰」는 그 대화가 다른 분께 걸어 둔 부탁도 멈춘다
            return doing if O.order_of(words).kind == O.STOP else [], words, bare
        named = M.typed(m.own, S.alias_of(m.conv))
        if named or original and M.of_errand(original.own) and M.by_bot(S.with_name(original), names):      # 느낌표 없이 부르셨거나 이 일로 올린 글에 답장하셨다 — 방 사람에게 하신 말일 수 있어 멈추라는 말만 듣는다
            return [x._replace(does=ONLY_STOPS) for x in doing], named or words, bare
        return [], words, bare

    def _clerk(self, m: T.Message, items: list[Open]) -> tuple[Open | None, str]:
        """(이 글이 부른 전용 에이전트, 이름을 뗀 글) — 그 에이전트가 방에 올린 글에 건 답장도 부르신 것이다."""
        for x in items:
            for name in x.names:
                if (said := M.called(m.words, name)) is not None:
                    return x, said
        original = None if m.own.startswith(M.CALL) else self._original(m)
        return next((x for x in items if original and M.by_bot(S.with_name(original), x.names)), None), m.words

    def _sure(self, m: T.Message, here: list[Open], what: str) -> list[Open] | None:
        """글자만으로 어느 일인지 서면 그 일들 — 읽어 봐야 알면 None."""
        if here[0].names:
            return here[:1] if what in (STOP, REAL) else None
        if here[0].does == ONLY_STOPS and what not in ONLY_STOPS:
            return None
        if what == STOP and m.conv != R.SELF_CHAT and (there := [x for x in here if x.room == m.conv]):
            return there
        if m.quoted:
            return here if _quoted(m, here) and not here[0].over else None
        if asked := self._just_asked(m, here):
            return asked if len(asked) == 1 else None
        alone = len(here) == 1 and (what == STOP and not self._floor.in_work(m.conv) or what == HOW and m.conv not in self._floor.rooms)      # 대화가 서 있으면 거기서 한 일을 물으시는 것일 수 있다
        return here if alone else None

    def _just_asked(self, m: T.Message, items: list[Open]) -> list[Open]:
        """이 방에서 답을 기다리는 일들 — 여쭌 뒤로 이 PC 의 에이전트가 다른 말을 했으면 그 말에 한 답일 수 있어 비어 있다. 다른 분의 에이전트가 한 말은 안 센다."""
        waits = [x for x in items if x.asked and x.asked_in == m.conv and x.asked < m.id]
        ours = {i for x in waits for i in (*x.told, x.asked)}
        since = max((x.asked for x in waits), default=0)
        return [] if any(since < i < m.id and i not in ours and M.any_bot(x.own) and D.by_hand(i) for i, x in posted_in(m.conv).items()) else waits

    def _answers(self, m: T.Message, asked: list[Open]) -> bool:
        """부르지 않고 적으셨지만 여쭌 것의 답인가 — 여쭌 글 뒤로 이 방에서 아무도 말하지 않았다."""
        since = max((x.asked for x in asked), default=0)
        return bool(since) and not m.quoted and not any(since < i < m.id and not M.any_bot(x.own) for i, x in posted_in(m.conv).items())

    def _last(self, m: T.Message) -> T.Message | None:
        """이 글 바로 앞에 선 에이전트의 글."""
        return next((x for i, x in sorted(posted_in(m.conv).items(), reverse=True) if i < m.id and M.any_bot(x.own)), None)

    def _original(self, m: T.Message) -> T.Message | None:
        return posted_in(m.conv).get(m.quoted) if m.quoted else None

    def _hear(self, m: T.Message, items: list[Open], what: str, words: str) -> bool:
        """그 일의 손에 넘긴다 — 그 방의 대화도 들어야 하는 말이면 거짓: 거기서 하던 일도 함께 멈추시는 말이거나, 그 일의 손이 못 하는 말이다."""
        does = [(x, to) for x in items if (to := DO if what == ASK and ASK not in x.does else what) in x.does]
        both = not does or what == STOP == exact(words) and self._floor.busy(m.conv) and any(x.room == m.conv for x, _ in does)
        if both:
            self._not_ours.add(m.cmid)
        else:
            S.answered(self._floor.state, m.cmid)
        self._floor.read(m.conv, m.id)
        for x, to in does:
            S.note(f"owner {to} {x.key[:8]}")
            x.hear(Order(to, words, m))
        if m.conv != R.SELF_CHAT and any(x.here_only and to != DO for x, to in does):      # 챙기는 쪽이 읽을 말은 아무 데도 안 적힌다
            self._floor.voice.say(m.conv, THERE.format(home=called()), of_work=False)
        return not both

    # ── 대화가 읽은 것 ─────────────────────────────────────────────────────────

    def seen(self, conv: str) -> list[Open]:
        """켠 사람과 둘이 말하는 방에서는 다, 다른 방에서는 그 방에서 하거나 그 방에 여쭌 일만."""
        return [x for x in self._open() if not (x.over or x.names) and (conv == R.SELF_CHAT or conv in (x.room, x.asked_in))]

    def obey(self, marks: list[BD.Mark], keys: list[str], said: Said) -> list[str]:
        if marks and not said.typed:               # 남의 에이전트가 보낸 글이나 프로그램이 넘긴 일을 읽고 낸 답이다
            return [NOT_TYPED]
        live, told = {x.key: x for x in self._open() if not x.over}, []
        for mark in marks:
            x = live.get(keys[mark.n - 1]) if 0 < mark.n <= len(keys) else None
            order = self._ordered(mark, x, said) if x else GONE
            if isinstance(order, Order):
                self._orders.append((x.key, order))
            else:
                told.append(order)
        return list(dict.fromkeys(told))

    def _ordered(self, mark: BD.Mark, x: Open, said: Said) -> Order | str:
        """그 일의 손에 넘길 말 — 못 넘기면 방에 할 말. 허락은 켠 사람이 적으신 말 그대로 넘긴다: 대화가 풀어 쓴 말로는 나가지 않는다."""
        m, order = said.m, lambda what, words: Order(what, words, said.m, named=True)
        if mark.what == BD.QUIT:
            return order(STOP, BD.QUIT)
        if mark.what == BD.SEND:
            if not (x.asked and ALLOW in x.does):
                return NOT_WAITING.format(name=x.name)
            if not said.bare or m.quoted or m.conv == R.SELF_CHAT:
                return order(ALLOW, m.words)
            return order(DO, m.words) if DO in x.does else BY_REPLY.format(name=x.name)      # 「네 알겠습니다」를 방 사람에게 하셨을 수 있다 — 다시 여쭌다
        words = mark.words or m.words
        if ASK in x.does and (asks(words) or DO not in x.does):
            return order(ASK, words)
        return order(DO, words) if DO in x.does else NO_MORE.format(name=x.name)

    def tick(self) -> None:
        while self._orders:
            key, order = self._orders[0]
            try:
                if x := next((x for x in self._open() if x.key == key), None):
                    S.note(f"owner told {order.what} {key[:8]}")
                    x.hear(order)
            finally:
                self._orders.popleft()
        self._tell_waits()

    def _tell_waits(self) -> None:
        """켠 사람의 말을 못 읽어 기다리는 일을 켠 사람만 보는 방에 한 번 알린다 — 그런 일이 없는 방이면 기다릴 것도 없다."""
        held = {x for x in list(self._floor.rooms) if self._floor.held_long(x)}
        missed = {x for x, told in self._floor.unread.items() if told is None}
        self._told &= held | missed
        for conv in (held | missed) - self._told:
            waits = [x for x in self.seen(conv) if x.room and not x.rests]
            if not waits:
                self._floor.forget({conv})
                continue
            self._told.add(conv)
            text = (UNREAD if conv in missed else UNANSWERED).format(names=" · ".join(x.name for x in waits))
            self._floor.voice.say(R.SELF_CHAT, text, of_work=False, went=functools.partial(self._landed, conv) if conv in missed else None)

    def _landed(self, conv: str, ids: list[int], wrong: list[str]) -> None:
        self._floor.told_missed(conv, last_at(ids, wrong))
        self._told.discard(conv)                   # 뒤에 또 못 읽으면 다시 알린다

    def _reading(self) -> bool:
        """켠 사람의 말이 아직 대화에서 안 풀렸나 — 걸려 있는 일을 아는 방만 본다. 줄을 선 말은 제 차례가 와 읽힐 때까지 기다리고, 여쭌 것의 답을 기다리는 말은 답을 안 하실 수 있어 잠깐만 기다린다."""
        with self._floor.held:
            rooms = [work.conv for work in self._floor.rooms.values() if any(x.typed and (x.state != HELD or time.time() - x.typed < READ_S) for x in work.waiting) or work.run and work.said and work.said.typed and work.run.seconds() < READ_S]
        return any(map(self.seen, rooms))

    def settled(self) -> None:
        while self._orders or self._reading():
            time.sleep(0.1)

    def quiet(self) -> bool:
        return not self._orders
