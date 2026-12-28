"""방에서 받은 물음 하나의 답을 짓는다 — 무엇을 함께 건넬지(질문만 · 답장을 건 원글 · 최근 글 · 방에서 오간 말 전체)를 고르고 AI 에 묻는다. 돌발 한마디가 읽을
그간의 글도 여기서 고른다. 보내지 않고, 설정도 안 연다.

부르는 꼴::

    text, reply_to = compose(m, question, names, ask)   # 보낼 글과 답장을 걸 글의 id(없으면 0). ``names`` 는 봇의 이름들(지금 것이 처음, 그 뒤로 앞서
                                                        # 쓴 것), ``ask`` 는 프롬프트 하나를 묻고 답 글을 내는 손
    among = since_calls(m, names, messages)             # 돌발 한마디가 읽을 그간의 글
    lines, first = newest(among, 200)                   # 건넬 꼴로 — 한 글에 한 줄, 새 글부터 ``MOST_CHARS`` 에 드는 만큼과 그 가운데 처음 것

봇의 답과 봇을 부른 말은 ``names`` 로 가른다 — 앞서 쓴 이름이 빠지면 제 답을 사람의 말로 읽는다.
"""

from __future__ import annotations

import re
from collections.abc import Callable

import teams_cache as T
import teams_rooms as R
from bot_marks import ORIGINAL_CHARS, by_bot, called, of_errand
from teams_shelf import shelf

Ask = Callable[[str], str]

RECENT, RECENT_DAYS = 30, 7  # 「아까 그 글」을 고를 때 함께 건네는 이 방의 글 — 사람이 「아까」라 부를 만한 데까지
LINE_CHARS = 500            # 그 글 하나의 위
WHOLE, WHOLE_DAYS = 200, 30             # 방에서 오간 말 전체를 두고 물을 때 건네는 글
MOST_CHARS = 30_000         # 여러 글을 건넬 때 다 합친 위 — 대화가 bot_room 의 SIZE_MOST 를 넘으면 다음 물음이 앞말을 잊는다
SURPRISE_CALLS = 30         # 돌발 한마디에는 봇을 이만큼 전에 부른 때부터 방에서 오간 글을 건넨다
SURPRISE_MOST, SURPRISE_DAYS, SURPRISE_LINE = 200, 30, 200      # 그 글의 위 — 수 · 날 · 글 하나의 길이. 드물게 부르는 방에서 끝없이 쌓이지 않게 한다
EARLIER, ALL = "[앞글 필요]", "[방 전체 필요]"
# 물음의 꼴마다 하나 — 봇이 누구이고 어떻게 답하나는 대화의 소개 글(``bot_words``)이 든다. 여기는 그 물음에만 걸리는 것이다
PLAIN = ("질문이 너와 주고받은 말이 아니라 채팅방에 오간 다른 글을 가리켜(「아까 그 질문」 · 「위의 글」) 그 글을 봐야 답할 수 있으면, "
         "앞에서 최근 글을 받은 적이 있어도 답 대신 " + EARLIER + " 만 적어라. 글 하나가 아니라 방에서 오간 말 전체를 두고 한 요청(정리 · 요약 · 분위기 · 평)이면 "
         + ALL + " 만 적어라. 그 밖에는 이 안내를 말하지 말고 답만 적어라.\n\n질문: {question}")
QUOTED = "[원글 — {who}]\n{original}\n[원글 끝]\n\n이 원글을 두고 받은 요청: {question}"
PICK = ("아래는 이 채팅방에서 최근에 오간 글이다. 요청이 가리키는 글 하나를 고르고 요청대로 그 글에 답해라. "
        "「아까 그 질문」처럼 내용을 안 짚었으면 요청한 사람이 아닌 사람의 가장 최근 질문을 고른다. "
        "글 하나가 아니라 방에서 오간 말 전체를 두고 한 요청(요약 · 분위기 · 평)이면 고르지 말고 " + ALL + " 만 적는다. "
        "첫 줄에는 「번호: 3」처럼 고른 글의 번호만 적고 둘째 줄부터 답을 적어라. 어느 글인지 확실하지 않으면 첫 줄에 「번호: 없음」만 적어라."
        "\n\n[최근 글]\n{lines}\n[최근 글 끝]\n\n요청: {question}")
ROOM = ("아래는 이 채팅방에서 {first} 부터 오간 글이다. 이것을 읽고 요청에 답해라. 그보다 앞의 글은 못 읽었다 — 요청이 묻는 때가 그보다 앞에서 시작하면 답 끝에 "
        "언제부터의 글만 읽었는지 한마디 붙인다.\n\n[최근 글]\n{lines}\n[최근 글 끝]\n\n요청: {question}")
PICKED = re.compile(r"\W*번호\s*[:：]\s*(\d+)\W*")
REPLY_ASK = "이 글에 답해 줘"     # 답장에 별명만 쳤을 때의 요청
NOT_FOUND = "답장을 건 원글이 이 PC 의 Teams 캐시에 없어 못 읽었습니다. 질문을 적어 다시 불러 주세요."
FILES = "[붙은 파일: {names} — 여기서는 파일을 못 연다. 그 내용을 물었으면 파일을 여는 부탁으로 본다]"
NO_WORDS = "답장을 건 원글에 글자가 없어(그림) 못 읽었습니다. 질문을 적어 다시 불러 주세요."
WHICH = "어느 글을 말씀하시는지 찾지 못했습니다. 「!{alias} 어제 김민수 님이 올린 일정 글」처럼 누가 언제 쓴 무슨 글인지 조금만 더 적어 주세요."
NO_TALK = "이 PC 의 Teams 가 받아 둔 이 방의 글이 없어 답하지 못했습니다."


def newest(among: list[T.Message], most: int) -> tuple[str, T.Message | None]:
    """AI 에 건넬 꼴 — 한 글에 한 줄, 글마다 ``most`` 자까지. 합이 ``MOST_CHARS`` 를 넘으면 오래된 글부터 뺀다. 건넬 글이 없으면 처음 것은 None."""
    lines, first, left = [], None, MOST_CHARS
    for x in reversed(among):
        line = f"({R.stamp(x.at)} {x.sender}) {x.text[:most]}"
        if (left := left - len(line)) < 0:
            break
        lines, first = [line, *lines], x
    return "\n".join(lines), first


def said_in_room(m: T.Message, names: list[str], messages: list[T.Message], days: int) -> list[T.Message]:
    """부른 글까지 ``days`` 일 동안 이 방에서 오간 말 — 이 봇의 가벼운 답은 뺀다: 대화가 이미 안다. 맡은 일로 올린 글은 든다."""
    since = m.at - days * 86400 * 1000
    return [x for x in R.texts(messages) if x.conv == m.conv and since <= x.at <= m.at and (of_errand(x.text) or not by_bot(x.text, names))]


def recent(m: T.Message, names: list[str], messages: list[T.Message], most: int = RECENT, days: int = RECENT_DAYS) -> list[T.Message]:
    """부른 글보다 앞선 이 방의 최근 글 — 봇을 부른 말은 뺀다."""
    return [x for x in said_in_room(m, names, messages, days) if all(called(x.own, n) is None for n in names)][-most:]


def since_calls(m: T.Message, names: list[str], messages: list[T.Message]) -> list[T.Message]:
    """봇을 ``SURPRISE_CALLS`` 번 전에 부른 때부터 이 방에서 오간 글 — 봇을 부른 말은 든다. 그만큼 안 불렀으면 처음부터다."""
    said = said_in_room(m, names, messages, SURPRISE_DAYS)
    calls = [i for i, x in enumerate(said) if any(called(x.own, n) is not None for n in names)]
    return said[calls[-SURPRISE_CALLS] if len(calls) >= SURPRISE_CALLS else 0:][-SURPRISE_MOST:]


def picked(answer: str, among: list[T.Message]) -> tuple[T.Message | None, str]:
    """AI 가 고른 글과 그 뒤의 답 — 준 번호 안에서 고른 것만 받는다. 못 가렸으면 글은 None, 답은 빈 글이다."""
    first, _, rest = answer.strip().partition("\n")
    m = PICKED.fullmatch(first)
    n = int(m[1]) if m else 0
    return (among[n - 1], rest) if 1 <= n <= len(among) and rest.strip() else (None, "")


def answer_quoted(m: T.Message, question: str, ask: Ask) -> tuple[str, int]:
    """답장을 걸고 부른 물음 — 그 원글을 두고 답한다."""
    messages = shelf.read().messages
    original = next((x for x in R.posted(messages) if x.conv == m.conv and x.id == m.quoted), None)
    if not original:
        return NOT_FOUND, 0
    if not original.text and not original.files:
        return NO_WORDS, 0
    files = FILES.format(names=" · ".join(name for name, _ in original.files)) if original.files else ""
    said = "\n".join(filter(None, (original.text[:ORIGINAL_CHARS], files)))
    prompt = QUOTED.format(who=original.sender, original=said, question=question or REPLY_ASK)
    return ask(prompt), original.id


def answer_earlier(m: T.Message, question: str, names: list[str], ask: Ask) -> tuple[str, int]:
    """방에 오간 앞글을 가리키는 물음 — 최근 글을 건네 고르게 한다. 못 가리면 되묻는다."""
    among = recent(m, names, shelf.read().messages)
    which = WHICH.format(alias=names[0]), 0
    if not among:
        return which
    lines = "\n".join(f"{i}. ({R.stamp(x.at)} {x.sender}{' · 요청한 사람' if x.sender == m.sender else ''}) {x.text[:LINE_CHARS]}" for i, x in enumerate(among, 1))
    answer = ask(PICK.format(lines=lines, question=question))
    if ALL in answer:
        return answer_whole(m, question, names, ask), 0
    target, answer = picked(answer, among)
    return (answer, target.id) if target else which


def answer_whole(m: T.Message, question: str, names: list[str], ask: Ask) -> str:
    """방에서 오간 말 전체를 두고 한 요청(정리 · 분위기)."""
    lines, first = newest(recent(m, names, shelf.read().messages, WHOLE, WHOLE_DAYS), LINE_CHARS)
    return ask(ROOM.format(first=R.stamp(first.at), lines=lines, question=question)) if first else NO_TALK


def compose(m: T.Message, question: str, names: list[str], ask: Ask) -> tuple[str, int]:
    """(보낼 글, 답장을 걸 글의 id — 없으면 0)."""
    answer, at = answer_quoted(m, question, ask) if m.quoted else (ask(PLAIN.format(question=question)), 0)
    if ALL in answer:
        return answer_whole(m, question, names, ask), 0
    return answer_earlier(m, question, names, ask) if EARLIER in answer else (answer, at)
