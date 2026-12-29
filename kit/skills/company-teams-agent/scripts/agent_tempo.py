"""방의 글이 올라오는 속도로, 부르지 않은 이야기를 지금 읽어 볼 때인가를 가른다. 때를 초로 박지 않는다 — 몇 초에 하나씩 서는 방과 한 시간에 하나씩 서는 방의 「잠깐 멎었다」는 다르다. 파일도 망도 안 연다.

부르는 꼴::

    due(said, fresh, now)      # 글마다 (선 때, 누가) — ``said`` 는 사람들이 요즘 한 말, ``fresh`` 는 그 가운데 아직 안 읽은 끝. 때는 다 밀리초다
"""

from __future__ import annotations

import statistics

RECENT = 10       # 지금 속도를 재는 말의 수
LEAST = 3         # 틈이 이보다 적으면 속도를 모른다
LULL = 2          # 이 방의 여느 틈의 이 배만큼 말이 없으면 이야기가 한 번 멎은 것이다
MANY = 10         # 안 멎고 이만큼 이어지면 그 사이에라도 읽는다
Said = list[tuple[float, str]]


def _turns(said: Said) -> list[list[float]]:
    """한 사람이 이어 적은 글은 한 번 한 말이다 — 말마다 [처음 글의 때, 끝 글의 때]."""
    turns, last = [], None
    for at, who in said:
        if turns and who == last:
            turns[-1][1] = at
        else:
            turns.append([at, at])
        last = who
    return turns


def due(said: Said, fresh: Said, now: float) -> bool:
    if not fresh:
        return False
    if len(_turns(fresh)) >= MANY:
        return True
    turns = _turns(said)[-RECENT - 1:]
    gaps = [b[0] - a[1] for a, b in zip(turns, turns[1:])]
    return len(gaps) >= LEAST and now - fresh[-1][0] >= LULL * statistics.median(gaps)
