"""단체방에서 부르지 않은 이야기를 지금 읽어 볼 때인가를, 그 방의 말이 오가는 속도로 가른다. 파일도 망도 안 연다.

부르는 꼴::

    due(said, since, silent)      # ``said`` 는 사람들이 한 말의 (선 때, 누가), ``since`` 는 안 읽은 첫 말이 선 때, ``silent`` 는 끝 말을 들은 뒤로 흐른 틈. 다 초다

초 하나로 가르면 그보다 빠른 이야기는 끝날 때까지 못 읽고, 느린 이야기는 한 마디마다 읽는다. 속도는 지금 이어지는 이야기에서만 잰다 — 앞의 한산하던 때를 섞으면 갑자기 바빠진 방에서 오래 기다린다.
"""

from __future__ import annotations

import statistics

WORDS_S = 15      # 한 말을 여러 글로 나눠 적는 사이 — 속도를 아직 모르면 이만큼만 기다린다
OVER_S = 3 * 60   # 이만큼 말이 없으면 그 이야기는 끝난 것이다
LULL = 2          # 여느 틈의 이 배만큼 말이 없으면 이야기가 한 번 멎은 것이다
RECENT = 10       # 속도를 재는 틈의 수
MANY = 10         # 안 멎고 이만큼 주고받으면 그 사이에라도 읽는다
Said = list[tuple[float, str]]


def _turns(said: Said) -> list[tuple[float, float]]:
    """한 사람이 이어 적은 글은 한 번 한 말이다 — 지금 이어지는 이야기의 말마다 (첫 글의 때, 끝 글의 때)."""
    turns: list[tuple[float, float]] = []
    last = ""
    for at, who in said:
        if turns and at - turns[-1][1] > OVER_S:
            turns = []
        if turns and who == last:
            turns[-1] = (turns[-1][0], at)
        else:
            turns.append((at, at))
        last = who
    return turns


def _lull(turns: list[tuple[float, float]]) -> float:
    gaps = [later[0] - before[1] for before, later in zip(turns, turns[1:])][-RECENT:]
    return min(OVER_S, max(WORDS_S, LULL * statistics.median(gaps))) if gaps else WORDS_S


def due(said: Said, since: float, silent: float) -> bool:
    turns = _turns(said)
    return silent >= _lull(turns) or sum(end >= since for _, end in turns) >= MANY
