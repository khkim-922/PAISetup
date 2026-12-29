"""채팅 모드에서 켠 사람과 오간 말 가운데 업무 모드의 대화가 아직 모르는 것(``chatted.json``) — 일이 넘어갈 때 첫 말과 함께 싣는다. 글은 안 적고 방에 선 id 만 적는다.

부르는 꼴::

    keep(conv, asked, answered)      # 켠 사람의 물음과 그 답 — 글의 id 둘
    pairs = untold(conv)             # 아직 안 넘긴 것 — 오래된 것부터 [물음, 답, 때(초)]
    told(conv, pairs)                # 넘겼다
    put_back(conv, pairs)            # 넘긴 대화를 다른 대화로 바꿨다 — 그 대화는 모른다
"""

from __future__ import annotations

import time

import agent_settings as S

FILE = "chatted.json"
KEPT = 10                     # 오간 말의 짝 — 「방금 그거」가 닿을 만한 데까지
LIFE_S = 3 * 60 * 60          # 이보다 오랜 채팅은 다음 일의 앞말이 아니다
Pair = list


def _change(conv: str, change) -> None:
    with S.HELD:
        rows = {one: fresh for one, pairs in S.load(FILE, {}).items() if (fresh := _fresh(pairs))}
        rows[conv] = change(rows.get(conv, []))
        S.save(FILE, rows)


def _fresh(pairs: list[Pair]) -> list[Pair]:
    return [x for x in pairs if time.time() - x[2] < LIFE_S]


def keep(conv: str, asked: int, answered: int) -> None:
    _change(conv, lambda pairs: [*pairs, [asked, answered, time.time()]][-KEPT:])


def untold(conv: str) -> list[Pair]:
    return _fresh(S.load(FILE, {}).get(conv, []))


def told(conv: str, pairs: list[Pair]) -> None:
    _change(conv, lambda now: [x for x in now if x not in pairs])


def put_back(conv: str, pairs: list[Pair]) -> None:
    _change(conv, lambda now: [*pairs, *(x for x in now if x not in pairs)][-KEPT:])
