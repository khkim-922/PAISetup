"""방의 글에서 봇을 부른 말과 봇이 올린 글, 모델의 답에 선 표지를 가르는 표 — 글자만 본다.

부르는 꼴::

    question = called(m.own, alias)      # 봇을 부른 말이면 이름 뒤의 말(없으면 ""), 아니면 None — 줄바꿈이 든 글(``m.words``)도 받는다
    by_bot(m.own, names)                 # 봇이 올린 글인가 — 앞서 쓴 이름이 빠지면 제 답을 사람의 말로 읽는다
    of_work(own, names)                  # 그 가운데 맡은 일을 두고 올린 글인가
    alone(said, mark)                    # 답에 그 표지만 선 줄이 있나 — 꾸며 적은 것도 듣는다
    HEAD · WORKING · HANDED (``.format(alias=…)``)      # 봇의 글 앞에 서는 표 — 가벼운 답 · 업무 모드인 방 · 켜지 않고 맡긴 일
"""

from __future__ import annotations

from collections.abc import Iterable

TRIM = " `*>「」"               # 표지를 꾸며 적은 것
ORIGINAL_CHARS = 4000         # 답장을 건 원글을 모델에 건네는 끝
CALL = "!"                    # 봇을 부르는 글의 머리 — 뒤에 이름이 붙는다
HEAD = "[{alias}]"
WORKING = "[{alias} · 업무 모드]"      # 켠 사람이 아직 켜져 있는 줄 글마다 알게 한다
HANDED = "[{alias} · 맡은 일]"        # 이 표가 선 글에 답장을 걸면 그 일에 하는 말이다


def called(said: str, alias: str) -> str | None:
    head = CALL + alias
    rest = said[len(head):]
    if not said.startswith(head) or (rest and rest[0] not in " ,:\n"):
        return None
    return rest.lstrip(" ,:\n")


def alone(said: str, mark: str) -> bool:
    return any(line.strip(TRIM) == mark for line in said.splitlines())


def by_bot(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, HEAD, WORKING, HANDED)


def of_work(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, WORKING, HANDED)


def _headed(own: str, names: Iterable[str], *heads: str) -> bool:
    return own.startswith(tuple(head.format(alias=n) for n in names for head in heads))
