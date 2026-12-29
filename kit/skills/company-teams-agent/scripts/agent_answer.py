"""방에서 받은 물음 하나의 답을 짓는다 — 무엇을 함께 건넬지(질문만 · 답장을 건 원글 · 최근 글 · 방에서 오간 말 전체)를 고르고 AI 에 묻는다. 돌발 한마디가 읽을
그간의 글도 여기서 고른다. 보내지 않고, 설정도 안 연다.

부르는 꼴::

    text, reply_to = compose(m, question, names, ask)   # 보낼 글과 답장을 걸 글의 id(없으면 0). ``names`` 는 에이전트의 이름들(지금 것이 처음, 그 뒤로 앞서
                                                        # 쓴 것), ``ask`` 는 이어 온 대화에 물을 글 · 새로 여는 대화에 물을 글 · 함께 건넬 그림(``pictures``)을 받아 답 글을 내는 손
    among = since_calls(m, names, messages)             # 돌발 한마디가 읽을 그간의 글

그림은 부른 글과 답장을 건 원글의 것만 건넨다(``agent_pictures``) — 둘 다 묻는 이가 그 방에서 보는 그림이라 남의 물음에도 같다.
에이전트의 답과 에이전트를 부른 말은 ``names`` 로 가른다 — 앞서 쓴 이름이 빠지면 제 답을 사람의 말로 읽는다.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable

import agent_pictures as I
import agent_posts as P
import teams_cache as T
import teams_rooms as R
from agent_home import rooms_of
from agent_marks import ALL, EARLIER, by_bot, called, of_errand, of_work
from agent_settings import with_name
from teams_shelf import shelf

Ask = Callable[..., str]

RECENT, RECENT_DAYS = 30, 7  # 「아까 그 글」을 고를 때 함께 건네는 이 방의 글 — 사람이 「아까」라 부를 만한 데까지
LATELY, LATELY_DAYS, LATELY_CHARS, LATELY_MOST = 15, RECENT_DAYS, 1500, 8000      # 글 수 · 날 · 글 하나의 끝 · 다 합친 끝. 물음마다 앞에 붙이는 글 — 짧은 말(「네 생각은?」)이 무엇을 두고 한 말인지 보일 만큼
LINE_CHARS = 500            # 그 글 하나의 위
WHOLE, WHOLE_DAYS = 200, 30             # 방에서 오간 말 전체를 두고 물을 때 건네는 글
MOST_CHARS = 30_000         # 여러 글을 건넬 때 다 합친 위 — 대화가 agent_room 의 SIZE_MOST 를 넘으면 다음 물음이 앞말을 잊는다
SURPRISE_CALLS = 30         # 돌발 한마디에는 에이전트를 이만큼 전에 부른 때부터 방에서 오간 글을 건넨다
SURPRISE_MOST, SURPRISE_DAYS, SURPRISE_LINE = 200, 30, 200      # 그 글의 위 — 수 · 날 · 글 하나의 길이. 드물게 부르는 방에서 끝없이 쌓이지 않게 한다
# 물음의 꼴마다 하나 — 에이전트가 누구이고 어떻게 답하나는 대화의 소개 글(``agent_words``)이 든다. 여기는 그 물음에만 걸리는 것이다
LATER = f"{P.EARLIER}\n\n"
PLAIN = "질문: {question}"
QUOTED = "[답장을 건 글 — {who}]\n{original}\n[답장을 건 글 끝]\n\n질문: {question}"
PICK = ("[최근 글]\n{lines}\n[최근 글 끝]\n\n질문: {question}\n\n"
        "첫 줄에 「번호: 3」처럼 질문이 가리키는 글의 번호만, 둘째 줄부터 답을 적는다. 못 가리면 「번호: 없음」만 적는다. 방에서 오간 말 전체를 두고 한 질문이면 " + ALL + " 만 적는다.")
ROOM = "[이 방에서 {first} 부터 오간 글 — 그보다 앞은 못 읽었다]\n{lines}\n[글 끝]\n\n질문: {question}"
REST = re.compile(r"\[[^\]]+\] \((?!1/)\d+/\d+\) ")      # 나눠 올린 답의 둘째 글부터(``agent_post.numbered``)
PICKED = re.compile(r"\W*번호\s*[:：]\s*(\d+)\W*")
REPLY_ASK = "이 글에 답해 줘"     # 답장에 별명만 쳤을 때의 요청
NOT_FOUND = "답장을 건 원글이 이 PC 의 Teams 캐시에 없어 못 읽었습니다. 질문을 적어 다시 불러 주세요."
FILES = "[붙은 파일: {names} — 여기서는 못 연다]"
UNSEEN = "그림을 못 봤습니다. {why}"      # 그림 말고는 읽을 것이 없는 글인데 그림을 못 꺼냈다
NO_WORDS = "답장을 건 원글에 글자가 없어(그림) 못 읽었습니다. 질문을 적어 다시 불러 주세요."
WHICH = "어느 글을 말씀하시는지 찾지 못했습니다. 「!{alias} 어제 김민수 님이 올린 일정 글」처럼 누가 언제 쓴 무슨 글인지 조금만 더 적어 주세요."
NO_TALK = "이 PC 의 Teams 가 받아 둔 이 방의 글이 없어 답하지 못했습니다."
STILL_SHORT = "이 PC 의 Teams 가 받아 둔 이 방의 글을 다 읽지 못해 답하지 못했습니다. 기간이나 찾을 말을 좁혀 다시 불러 주세요."


def said_in_room(m: T.Message, names: list[str], messages: list[T.Message], days: int) -> list[T.Message]:
    """부른 글까지 ``days`` 일 동안 이 방에서 오간 말 — 이 에이전트의 가벼운 답은 뺀다: 대화가 이미 안다. 맡은 일로 올린 글은 든다."""
    since = m.at - days * 86400 * 1000
    there = rooms_of(m.conv)
    return [x for x in R.posted(messages) if x.conv in there and since <= x.at <= m.at and (of_errand(x.text) or not by_bot(with_name(x, x.text), names))]


def recent(m: T.Message, names: list[str], messages: list[T.Message], most: int = RECENT, days: int = RECENT_DAYS) -> list[T.Message]:
    """부른 글보다 앞선 이 방의 최근 글 — 에이전트를 부른 말은 뺀다."""
    return [x for x in said_in_room(m, names, messages, days) if all(called(x.own, n) is None for n in names)][-most:]


def lately(m: T.Message, names: list[str], messages: list[T.Message]) -> tuple[str, str]:
    """물음 앞에 붙일 방의 글 — (이어 온 대화에, 새로 여는 대화에). 이어 온 대화가 아는 것은 묻는 이와 채팅 모드로 나눈 말뿐이라 그 마지막 물음 뒤의 다른 글(업무 모드의 말 · 남에게 한 답도)을, 새 대화에는 마지막 글들을 다 붙인다."""
    since = m.at - LATELY_DAYS * 86400 * 1000
    there = rooms_of(m.conv)
    among = [x for x in R.posted(messages) if x.conv in there and since <= x.at <= m.at and x.id != m.id][-LATELY:]
    chat, last, told, waits = [_chat(x, names) for x in among], -1, set(), None      # waits — 채팅 모드의 답을 기다리는, 묻는 이의 마지막 말
    for n, x in enumerate(among):
        if chat[n] and waits is not None:
            last, told, waits = waits, {n}, None
        elif chat[n] and n - 1 in told and REST.match(x.own):
            told.add(n)
        elif by_bot(with_name(x, x.text), names):
            waits = None
        elif x.mine == m.mine and (any(called(x.own, name) is not None for name in names) or chat[n + 1:n + 2] == [True]):
            waits = n
    others = [x for n, x in enumerate(among) if n > last and n not in told]
    asker = functools.partial(_who, m, names)
    return tuple(LATER.format(lines=P.rows(xs, LATELY_CHARS, LATELY_MOST, asker)[0]) if xs else "" for xs in (others, among))


def _who(m: T.Message, names: list[str], x: T.Message) -> str:
    return x.sender + (" · 묻는 사람" if x.sender == m.sender and not by_bot(with_name(x, x.text), names) else "")


def _chat(x: T.Message, names: list[str]) -> bool:
    said = with_name(x, x.text)
    return by_bot(said, names) and not of_errand(said) and not of_work(said, names)


def since_calls(m: T.Message, names: list[str], messages: list[T.Message]) -> list[T.Message]:
    """에이전트를 ``SURPRISE_CALLS`` 번 전에 부른 때부터 이 방에서 오간 글 — 에이전트를 부른 말은 든다. 그만큼 안 불렀으면 처음부터다."""
    said = said_in_room(m, names, messages, SURPRISE_DAYS)
    calls = [i for i, x in enumerate(said) if any(called(x.own, n) is not None for n in names)]
    return said[calls[-SURPRISE_CALLS] if len(calls) >= SURPRISE_CALLS else 0:][-SURPRISE_MOST:]


def picked(answer: str, among: list[T.Message]) -> tuple[T.Message | None, str]:
    """AI 가 고른 글과 그 뒤의 답 — 준 번호 안에서 고른 것만 받는다. 못 가렸으면 글은 None, 답은 빈 글이다."""
    first, _, rest = answer.strip().partition("\n")
    m = PICKED.fullmatch(first)
    n = int(m[1]) if m else 0
    return (among[n - 1], rest) if 1 <= n <= len(among) and rest.strip() else (None, "")


def asked(m: T.Message, question: str, shown: I.Shown) -> str:
    """물음의 말과 그 글에 함께 온 것."""
    return "\n".join((question or REPLY_ASK, *P.beside(m, FILES, pictures=shown.marks(m))))


def answer_quoted(m: T.Message, question: str, names: list[str], ask: Ask, shown: I.Shown) -> tuple[str, int]:
    """답장을 걸고 부른 물음 — 그 원글을 두고 답한다."""
    messages = shelf.read().messages
    there = rooms_of(m.conv)
    original = next((x for x in R.posted(messages) if x.conv in there and x.id == m.quoted), None)
    if not original:
        return NOT_FOUND, 0
    pictures = shown.marks(original)
    if not original.text and not original.files and not shown.paths:
        why = shown.missed
        shown.marks(m)                       # 부른 글에 새로 붙인 그림이 있으면 그것으로 답한다
        if not shown.paths:
            return UNSEEN.format(why=why) if why else NO_WORDS, 0
    prompt, (since, before) = QUOTED.format(who=original.sender, original=P.whole(original, FILES, pictures), question=asked(m, question, shown)), lately(m, names, messages)
    return ask(since + prompt, before + prompt), original.id


def answer_plain(m: T.Message, question: str, names: list[str], ask: Ask, shown: I.Shown) -> tuple[str, int]:
    prompt = PLAIN.format(question=asked(m, question, shown))
    if shown.missed and not (question or shown.paths or m.files or m.boxed):
        return UNSEEN.format(why=shown.missed), 0
    try:
        since, before = lately(m, names, shelf.read().messages)
    except T.CacheError:           # 앞글은 거들 뿐이라 못 읽어도 묻는다
        since = before = ""
    return ask(since + prompt, before + prompt), 0


def answer_earlier(m: T.Message, question: str, names: list[str], ask: Ask, shown: I.Shown) -> tuple[str, int]:
    """방에 오간 앞글을 가리키는 물음 — 최근 글을 건네 고르게 한다. 못 가리면 되묻는다."""
    among = recent(m, names, shelf.read().messages)
    which = WHICH.format(alias=names[0]), 0
    if not among:
        return which
    lines = "\n".join(f"{i}. {P.row(x, x.sender + (' · 요청한 사람' if x.sender == m.sender else ''), LINE_CHARS)}" for i, x in enumerate(among, 1))
    answer = ask(PICK.format(lines=lines, question=asked(m, question, shown)))
    if ALL in answer:
        return answer_whole(m, question, names, ask, shown), 0
    target, answer = picked(answer, among)
    return (answer, target.id) if target else which


def answer_whole(m: T.Message, question: str, names: list[str], ask: Ask, shown: I.Shown) -> str:
    """방에서 오간 말 전체를 두고 한 요청(정리 · 분위기)."""
    lines, first = P.rows(recent(m, names, shelf.read().messages, WHOLE, WHOLE_DAYS), LINE_CHARS, MOST_CHARS)
    if not first:
        return NO_TALK
    answer = ask(ROOM.format(first=R.stamp(first.at), lines=lines, question=asked(m, question, shown)))
    return STILL_SHORT if ALL in answer or EARLIER in answer else answer      # 표지는 프로그램에게 하는 말이다 — 방에 올리지 않는다


def compose(m: T.Message, question: str, names: list[str], ask: Ask) -> tuple[str, int]:
    """(보낼 글, 답장을 걸 글의 id — 없으면 0)."""
    with I.held() as shown:
        def put(*said: str) -> str:
            return ask(*said, pictures=shown.paths) if shown.paths else ask(*said)
        answer, at = answer_quoted(m, question, names, put, shown) if m.quoted else answer_plain(m, question, names, put, shown)
        if ALL in answer:
            return answer_whole(m, question, names, put, shown), 0
        return answer_earlier(m, question, names, put, shown) if EARLIER in answer else (answer, at)
