"""켠 사람이 적은 말 하나가 지금 걸려 있는 일(맡은 일 · 에이전트끼리의 부탁 · 전용 에이전트) 가운데 어느 것에 하신 말인지 한 자리에서 가른다. 손마다 귀를 두면 먼저 걸린 손이 남의 것까지 받아 간다.

부르는 꼴::

    ear = Ear(floor, open_, beyond)      # ``open_()`` 은 지금 걸려 있는 일(``Open``)들, ``beyond(m, late)`` 는 어느 일의 말도 아닌 글을 이어 받는 손
    ear.takes(m, late)                   # 걸려 있는 일에 하신 말이면 그 일의 손(``Open.hear``)에 넘기고, 읽어 봐야 알면 맡아 두고 참
    ear.claims(m)                        # 여기서 볼 글인가 — 아무것도 바꾸지 않는다
    ear.tick()                           # 다 읽은 글을 차례로 넘긴다
    ear.settled()                        # 읽는 말이 없어질 때까지 기다린다 — 나가는 글은 그 뒤에 보낸다: 방금 하신 말이 그 일을 멈추는 말일 수 있다. ``tick`` 과 다른 스레드에서 부른다
    ear.quiet() · ear.close()

또렷한 짧은 말(「응」 · 「그만」)이고 그 일이 하나로 서면 글자로 듣고, 나머지는 작은 모델이 걸려 있는 일들에 대어 읽는다(``owner-sense.md``). 켠 사람과 둘이 말하는 방에서는 그냥 적은 말도 보고, 다른 방에서는 에이전트를 부른
말과 에이전트의 글에 건 답장, 여쭌 바로 뒤에 적은 말만 본다 — 나머지는 방 사람에게 하시는 말이다. 읽는 동안 그 방에 온 말은 줄에서 기다린다. 받은 글로 적는 것은 다 읽은 뒤라, 읽다가 꺼지면 다시 떠서 다시 읽는다.
"""

from __future__ import annotations

import functools
import pathlib
import queue
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import NamedTuple

import agent_marks as M
import agent_settings as S
import agent_work_orders as O
import agent_work_pick as I
import agent_work_seats as Q
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_home import called
from agent_lines import Lines
from agent_small import judged
from agent_work_floor import Floor, posted_in
from agent_work_words import asks

GUIDE = pathlib.Path(__file__).resolve().parents[1] / "owner-sense.md"
ALLOW, DENY, ASK, STOP, HOW, DO, REAL = "allow", "deny", "ask", "stop", "how", "do", "real"      # 하라 · 하지 마라 · 되묻는다 · 그만 · 어떻게 됐나 · 그 밖의 말 · 연습을 실제로
WHATS = {"허락": ALLOW, "거절": DENY, "물음": ASK, "멈춤": STOP, "진행": HOW, "시킴": DO, "실제로": REAL}
FOR_REAL = re.compile(r"(?:이제|그럼|좋아)?\s*(?:진짜로?|실제로|실전으로|연습\s*(?:끝|그만))\s*(?:내고|하고)?\s*(?:해|하자|시작|보내|부탁)?\s*(?:줘|주세요|요|자|해)?[\s.!~]*")
LINE = re.compile(r"^[ *`]*(어느 것|무엇|나머지)[ *`]*[:：](.*)$", re.M)
TRIM, NONE, UNSURE = " \t*`「」.", "없음", "모름"
ONLY_STOPS = frozenset((STOP, DENY))      # 방 사람에게 하신 말일 수 있는 글에서 듣는 것
WHICH_ONLY = re.compile(r"\d+(?:\s*,\s*\d+)*|없음|모름")
READ_S = 90                   # 다 읽기를 기다리는 끝(초) — 도구마다 30초씩 물어본다
MOST, BEFORE = 600, 400       # 읽는 쪽에 건네는 말의 끝 · 바로 앞의 에이전트의 말의 끝
WHICH = "제가 챙기는 일에 하신 말씀인지 모르겠습니다. 맞으면 상대의 이름을 함께 적어 주시거나, 그 일의 글에 답장으로 적어 주세요. 새로 시키신 일이면 그렇다고 적어 주세요.\n{lines}"
BOTH = "지금 두 가지가 답을 기다립니다: {names} · 업무 모드가 여쭌 것. 답하실 글에 답장으로 다시 적어 주세요."
THERE = "{home}에 적어 두었습니다."


class Order(NamedTuple):
    what: str
    words: str
    m: T.Message


class Open(NamedTuple):
    """걸려 있는 일 하나."""
    key: str
    name: str                               # 무슨 일인가 — 「김민수 님께 맡은 일: …」
    state: str                              # 지금 어떤가 — 읽는 쪽이 본다
    hear: Callable[[Order], None]
    room: str = ""                          # 그 일을 하는 방 — 거기서 하신 「그만」은 그 일의 것이다
    asked: int = 0                          # 답을 기다리는 글
    asked_in: str = R.SELF_CHAT
    told: tuple[int, ...] = ()              # 그 일로 올린 글들 — 답장을 걸면 그 일의 말이다
    over: bool = False                      # 끝난 일처럼, 그 글에 답장하셨을 때만 볼 것인가
    here_only: bool = False                 # 이 일의 말은 켠 사람과 둘이 말하는 방에만 적히나 — 다른 방에서 말씀하셨으면 거기 적었다고 그 방에 알린다
    does: frozenset[str] = frozenset(WHATS.values()) - {ASK}      # 그 일의 손이 하는 것 — 나머지는 그 방의 대화가 듣는다. 되묻는 말을 따로 안 받는 손에는 그 밖의 말로 간다
    names: tuple[str, ...] = ()             # (전용 에이전트) 이 이름으로 부른 말만 이 일의 것이다
    bot: str = ""                           # (전용 에이전트가 하는 일) 그 에이전트의 ``key``
    since: int = 0                          # 이 일이 선 때(밀리초) — 그 전에 적으신 글은 이 일을 두고 하신 말이 아니다. 에이전트가 다시 뜨면 묵은 글도 다시 온다

    by_talk: bool = False                   # 여쭌 것이 그 방의 대화가 방금 부른 물음인가 — 대화의 답이 물음으로 끝났어도 「응」은 뒤에 선 이 물음의 답이다


class _Read(NamedTuple):
    m: T.Message
    late: bool
    here: list[Open]
    said: str


def exact(words: str) -> str:
    """온 글이 통째로 짧은 말일 때의 뜻 — 아니면 ""."""
    plain = I.of_sending(words)
    if FOR_REAL.fullmatch(words.strip()):
        return REAL
    if O.order_of(words).kind in (O.STOP, O.END):
        return STOP
    return ALLOW if I.agrees(plain) else DENY if I.declines(plain) else ""


def since(at: float, told: Iterable[int]) -> int:
    """일이 선 때 — 이 PC 의 시계가 앞서 있어도 그 일로 처음 올린 글보다 늦지 않게."""
    return min([int(at * 1000), *told])


def _quoted(m: T.Message, items: list[Open]) -> list[Open]:
    return [x for x in items if m.quoted and m.quoted in (*x.told, x.asked)][:1]


def _answer(said: str) -> dict[str, str]:
    """읽은 쪽이 적은 줄들 — 줄의 이름을 빼고 값만 차례로 적기도 하고, 「무엇」 뒤에 까닭을 붙이기도 한다. 맨 앞의 「누구에게 무엇을」은 가르기 전에 헤아리게 하는 줄이라 안 쓴다. 못 읽었으면 비어 있다."""
    got = {name: line.strip(TRIM) for name, line in LINE.findall(said)}
    if not got:
        lines = [line.strip(TRIM) for line in said.splitlines() if line.strip()]
        which, what, *_ = [*(lines if lines and WHICH_ONLY.fullmatch(lines[0]) else lines[1:]), "", ""]
        got = {"어느 것": which, "무엇": what} if WHICH_ONLY.fullmatch(which) and (what in WHATS or what.startswith(NONE)) else {}
    if "무엇" in got:
        got["무엇"] = next((x for x in WHATS if re.match(rf"{x}(?![가-힣])", got["무엇"])), got["무엇"])
    return got


class Ear:
    def __init__(self, floor: Floor, open_: Callable[[], list[Open]], beyond: Callable[[T.Message, bool], None]) -> None:
        self._floor, self._open, self._beyond = floor, open_, beyond
        self._lines, self._read = Lines(S.note), queue.SimpleQueue()
        self._reading: dict[str, str] = {}        # 읽고 있거나 넘기기를 기다리는 글 → 그 방
        self._not_ours: set[str] = set()          # 읽어 보니 어느 일의 말도 아니었다

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message, late: bool = False) -> bool:
        if m.cmid in self._reading:
            return True
        if not m.mine:
            return False
        here, words = self._concerns(m)
        what = exact(words)
        if not here and m.conv not in self._reading.values():
            return False
        if what in (ALLOW, DENY) and not m.quoted and self._floor.asks(m.conv) and (asked := [x for x in here if x.asked]) and not all(x.by_talk and x.asked_in == m.conv for x in asked):
            S.answered(self._floor.state, m.cmid)
            self._floor.voice.say(m.conv, BOTH.format(names=" · ".join(x.name for x in asked)), m.id, of_work=False)
            return True
        if here and m.conv not in self._reading.values() and what and (sure := self._sure(m, here, what)) is not None:
            return self._hear(m, sure, what, words)
        self._reading[m.cmid] = m.conv
        self._lines.put(m.conv, functools.partial(self._sense, m, late, here, words))
        return True

    def claims(self, m: T.Message) -> bool:
        return m.mine and bool(self._concerns(m)[0])

    def _concerns(self, m: T.Message) -> tuple[list[Open], str]:
        """(이 글이 두고 하는 말일 수 있는 일들, 부르는 말을 뗀 글)."""
        if m.deleted or D.by_hand(m.id) or m.cmid in self._floor.state["done"] or m.cmid in self._not_ours or not R.posted([m]) or M.any_bot(m.own) \
                or M.by_bot(S.with_name(m), S.names_of(m.conv, S.alias_of(m.conv))):
            return [], ""
        items = [x for x in self._open() if x.since <= m.id]
        called = next((x for name in S.names_of(m.conv, S.alias_of(m.conv)) if (x := M.called(m.words, name)) is not None), None)
        clerk, said = self._clerk(m, items)
        if clerk and m.conv != R.SELF_CHAT:        # 그 에이전트에게 일을 물으시는 것일 수 있다 — 에이전트를 다루시는 말만 여기 것이다
            return [clerk._replace(does=frozenset((STOP, REAL)))], said
        if clerk:                                  # 여쭌 것에 에이전트의 이름을 부르며 답하시기도 한다
            return [clerk, *(_quoted(m, items) or [x for x in items if x.bot == clerk.key and x.asked])], said
        words = m.words if called is None else called
        if called is None and m.own.startswith(M.CALL) or not words.strip() or O.order_of(words).kind == O.START:      # 앞의 것은 다른 에이전트를, 끝의 것은 업무 모드를 부른 말이다
            return [], words
        if quoted := _quoted(m, items):
            return quoted, words
        asked, original = self._just_asked(m, items), self._original(m)
        if m.conv != R.SELF_CHAT and called is None and self._answers(m, asked):
            return asked, words
        ours = original and D.by_hand(original.id) and M.any_bot(original.own) and not M.of_errand(original.own) and not M.of_work(S.with_name(original), S.names_of(m.conv, S.alias_of(m.conv)))
        if m.conv != R.SELF_CHAT and called is None and not ours:     # 업무 모드에 하신 「멈춰」는 그 대화가 다른 분께 걸어 둔 부탁도 멈춘다
            here = [x for x in items if x.room == m.conv and not (x.over or x.names)]
            named = "" if self._floor.in_work(m.conv) else M.typed(m.own, S.alias_of(m.conv))
            if named or original and M.of_errand(original.own) and M.by_bot(S.with_name(original), S.names_of(m.conv, S.alias_of(m.conv))):      # 느낌표 없이 부르셨거나 이 일로 올린 글에 답장하셨다 — 방 사람에게 하신 말일 수 있어 멈추라는 말만 듣는다
                return [x._replace(does=ONLY_STOPS) for x in here], named or words
            return here if self._floor.in_work(m.conv) and O.order_of(words).kind == O.STOP else [], words
        if original and (M.of_work(S.with_name(original), S.names_of(m.conv, S.alias_of(m.conv))) or exact(words) in (ALLOW, DENY) and not M.of_errand(original.own)):
            return [], words                       # 그 글에 하신 답이다
        if not asked and (last := self._last(m)) and M.of_work(S.with_name(last), S.names_of(m.conv, S.alias_of(m.conv))) and (exact(words) in (ALLOW, DENY) and asks(last.own) or f"「{words.strip()}」" in last.own):
            return [], words                       # 그 방의 대화가 바로 앞에서 여쭌 것의 답이거나, 적으라고 대 준 말이다
        busy, order = self._floor.busy(m.conv), O.order_of(words).kind
        if busy and (order or exact(words)) and not asked:      # 그 방에서 하던 업무 모드에 하신 말이다
            return [x for x in items if x.room == m.conv and order == O.STOP and not (x.over or x.names)], words
        return [x for x in items if not (x.over or x.names)], words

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
        if what == STOP and m.conv != R.SELF_CHAT and (there := [x for x in here if x.room == m.conv]):
            return there
        if m.quoted:
            return here if _quoted(m, here) and not here[0].over else None
        if asked := self._just_asked(m, here):
            return asked if len(asked) == 1 else None
        return here if what == STOP and len(here) == 1 and not self._floor.in_work(m.conv) else None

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

    # ── 읽기 ──────────────────────────────────────────────────────────────

    def _sense(self, m: T.Message, late: bool, here: list[Open], words: str) -> None:
        said = ""
        if here:
            said = judged(Q.ears(Q.Seat("")), GUIDE, self._told(m, here, words))
            S.note(f"owner sensed {len(here)}" if said else "owner sense failed")
        self._read.put(_Read(m, late, here, said))

    def _told(self, m: T.Message, here: list[Open], words: str) -> str:
        with self._floor.held:
            work = self._floor.rooms.get(m.conv)
            doing = (work.called or work.replied) if work else ""
        before = last.own if (last := self._last(m)) else ""
        rows = [f"{n}. {x.name}. 상태: {x.state}" for n, x in enumerate(here, 1)]
        return "\n".join(["걸려 있는 일", *rows, "", *([f"함께 하는 일: {doing[:BEFORE]}"] if doing else []), *([f"답장을 건 글: {original.text[:BEFORE]}"] if (original := self._original(m)) else [f"바로 앞의 에이전트의 말: {before[:BEFORE]}"] if before else []), f"적은 말: {words[:MOST]}"])

    def tick(self) -> None:
        while not self._read.empty():
            read = self._read.get()
            try:
                self._act(read)
            finally:
                self._reading.pop(read.m.cmid, None)

    def _act(self, read: _Read) -> None:
        m, live = read.m, {x.key: x for x in self._open()}
        here = [live.get(x.key, x)._replace(does=x.does) for x in read.here]      # 읽는 사이 달라졌을 수 있다
        got = _answer(read.said)
        words = self._concerns(m)[1] or m.words
        which, what = got.get("어느 것", ""), WHATS.get(got.get("무엇", ""), "")
        bare = m.conv != R.SELF_CHAT and not m.quoted and M.CALL not in m.own      # 방 사람에게 하신 말일 수 있다
        answers = not bare and (_quoted(m, here) or not m.quoted and self._just_asked(m, here))
        if which.startswith(UNSURE) and len(here) == 1 and not answers:      # 걸린 일이 하나뿐인데 갈렸으면 새로 시키신 말이다 — 멈추라는 말만 그 일에 한 것으로 듣는다
            which = "1" if what in ONLY_STOPS else NONE
        if not here or which.startswith(NONE) or not answers and (not got or which[:1].isdigit() and got.get("무엇", "").startswith(NONE)) or bare and not re.search(r"\d", which):
            if m.conv == R.SELF_CHAT and (clerk := next((x for x in here if x.names), None)):      # 에이전트의 이름으로 시작했을 뿐 비서에게 하신 말이다 — 비서가 꺼져 있으면 그 에이전트가 무엇을 듣는지 알린다
                S.answered(self._floor.state, m.cmid)
                return self._rest(m, m.words.lstrip(M.CALL), read.late) if S.room_of(S.config(), m.conv) else clerk.hear(Order(DO, words, m))
            self._not_ours.add(m.cmid)
            return self._beyond(m, read.late)
        if not got:                                # 못 읽었다 — 여쭌 것의 답이거나 그 글에 건 답장이다
            asked = _quoted(m, here) or ([] if m.quoted else self._just_asked(m, here))
            picked, what = asked if len(asked) == 1 else [], exact(words) or DO
        else:
            picked = [here[int(n) - 1] for n in dict.fromkeys(re.findall(r"\d+", which)) if 0 < int(n) <= len(here)]
        if not (picked and what) and (_quoted(m, here) or len(here) == 1 and self._just_asked(m, here)):
            picked, what = _quoted(m, here) or here, DO if what in ("", ALLOW) else what      # 덜 읽힌 답으로는 허락하지 않는다
        if not (picked and what) and m.conv != R.SELF_CHAT and not any(DO in x.does for x in here):      # 멈추라는 말인가만 본 글이다
            self._not_ours.add(m.cmid)
            return self._beyond(m, read.late)
        if not (picked and what):
            S.answered(self._floor.state, m.cmid)
            return self._say(m, WHICH.format(lines="\n".join(f"- {x.name}" for x in here)))
        rest = got.get("나머지", NONE)
        more = "" if rest.startswith(NONE) or rest == words.strip() else rest
        if what == ALLOW and more:                 # 붙은 말이 그 일의 조건일 수 있다 — 고쳐 다시 보인다
            what, more = DO, ""
        if what == DENY and exact(words) != DENY and not any(x.asked for x in picked):      # 여쭌 것이 없는데 하지 말라고 하셨다
            what = STOP
        if what == ALLOW != exact(words) and bare:      # 「네 알겠습니다」를 방 사람에게 하셨을 수 있다 — 허락으로 듣지 않고 다시 여쭌다
            what = DO
            if not any(DO in x.does for x in picked):
                self._not_ours.add(m.cmid)
                return self._beyond(m, read.late)
        if not self._hear(m, picked, what, words):
            return self._pass(m, here, what, words, read.late)
        if more:
            self._rest(m, more, read.late)

    def _pass(self, m: T.Message, here: list[Open], what: str, words: str, late: bool) -> None:
        """그 일의 손이 못 하는 말을 그 방의 대화에 넘긴다 — 부르지 않고 적으셨으면 부르신 것으로 넘긴다: 그대로 넘기면 방 사람에게 하신 말로 읽고 버린다."""
        to_work = (original := self._original(m)) and M.of_work(S.with_name(original), S.names_of(m.conv, S.alias_of(m.conv)))
        if what == STOP or M.CALL in m.own or all(x.does == ONLY_STOPS for x in here) or to_work or self._floor.in_work(m.conv) and m.conv == R.SELF_CHAT:
            return self._beyond(m, late)
        S.answered(self._floor.state, m.cmid)
        self._rest(m, words, late)

    def _rest(self, m: T.Message, words: str, late: bool) -> None:
        """걸려 있는 일의 말을 뺀 나머지를 그 방의 에이전트를 부른 말로 넘긴다."""
        self._beyond(replace(m, words=f"{M.CALL}{S.alias_of(m.conv)} {words}", cmid=f"{m.cmid}/rest", quoted=0), late)

    def _hear(self, m: T.Message, items: list[Open], what: str, words: str) -> bool:
        """그 일의 손에 넘긴다 — 그 방의 대화도 들어야 하는 말이면 거짓: 거기서 하던 일도 함께 멈추시는 말이거나, 그 일의 손이 못 하는 말이다."""
        does = [(x, to) for x in items if (to := DO if what == ASK and ASK not in x.does else what) in x.does]
        both = not does or what == STOP == exact(words) and self._floor.busy(m.conv) and any(x.room == m.conv for x, _ in does)
        if both:
            self._not_ours.add(m.cmid)
        else:
            S.answered(self._floor.state, m.cmid)
        for x, to in does:
            S.note(f"owner {to} {x.key[:8]}")
            x.hear(Order(to, words, m))
        if m.conv != R.SELF_CHAT and any(x.here_only for x, _ in does):
            self._floor.voice.say(m.conv, THERE.format(home=called()), of_work=False)
        return not both

    def _say(self, m: T.Message, text: str) -> None:
        self._floor.voice.say(R.SELF_CHAT, text, m.id if m.conv == R.SELF_CHAT else 0, head=M.CHARGED)

    def settled(self) -> None:
        end = time.time() + READ_S
        while self._reading and time.time() < end:
            time.sleep(0.1)

    def quiet(self) -> bool:
        return not self._reading

    def close(self) -> None:
        self._lines.close()
