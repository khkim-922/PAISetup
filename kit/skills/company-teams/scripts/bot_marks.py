"""방의 글에서 봇을 부른 말과 봇이 올린 글, 모델의 답에 선 표지를 가르는 표 — 글자만 본다.

부르는 꼴::

    question = called(m.own, alias)      # 봇을 부른 말이면 이름 뒤의 말(없으면 ""), 아니면 None — 줄바꿈이 든 글(``m.words``)도 받는다
    by_bot(m.own, names)                 # 봇이 올린 글인가 — 앞서 쓴 이름이 빠지면 제 답을 사람의 말로 읽는다
    of_work(own, names)                  # 그 가운데 업무 모드가 올린 글인가
    bare(words, names)                   # 부르는 말이나 봇의 표를 뗀 글
    alone(said, mark)                    # 답에 그 표지만 선 줄이 있나 — 꾸며 적은 것도 듣는다
    CHATTING · WORKING · LINKING (``.format(alias=…)``)      # 봇의 글 앞에 서는 표 — 채팅 모드 · 업무 모드 · 다른 분의 봇에게 주소를 알리는 글
"""

from __future__ import annotations

from collections.abc import Iterable

TRIM = " `*>「」"               # 표지를 꾸며 적은 것
ORIGINAL_CHARS = 4000         # 답장을 건 원글을 모델에 건네는 끝
CALL = "!"                    # 봇을 부르는 글의 머리 — 뒤에 이름이 붙는다
CHATTING, WORKING = "[{alias} · 채팅 모드]", "[{alias} · 업무 모드]"      # 누가 답했는지 글마다 알게 한다. 업무 모드의 글에 답장을 걸면 그 일에 하는 말이다
LINKING = "[{alias} · 봇 연결]"      # 다른 분의 봇에게 제 주소를 알리는 글
PLAIN, HANDED = "[{alias}]", "[{alias} · 맡은 일]"      # 새로 달지 않지만 방에 이미 선 글에 있다 — 빠뜨리면 봇의 글을 사람의 말로 읽는다


def called(said: str, alias: str) -> str | None:
    head = CALL + alias
    rest = said[len(head):]
    if not said.startswith(head) or (rest and rest[0] not in " ,:\n"):
        return None
    return rest.lstrip(" ,:\n")


def alone(said: str, mark: str) -> bool:
    return any(line.strip(TRIM) == mark for line in said.splitlines())


def by_bot(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, CHATTING, WORKING, LINKING, PLAIN, HANDED)


def of_work(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, WORKING, HANDED)



def bare(words: str, names: list[str]) -> str:
    said = next((x for n in names if (x := called(words, n)) is not None), None)
    return said if said is not None else words.partition("]")[2].strip() if by_bot(words, names) else words


def _headed(own: str, names: Iterable[str], *heads: str) -> bool:
    return own.startswith(tuple(head.format(alias=n) for n in names for head in heads))
