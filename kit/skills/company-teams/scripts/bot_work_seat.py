"""업무 모드의 대화에 이 자리를 알리는 글을 짓는다 — 바탕은 ``work-seat.md`` 이고, 「깊게 봐 줘」를 맡길 모델(``deep``)과 PC 의 창을 읽는 손의 자리를 채운다.

부르는 꼴::

    text = seat(deep)          # 채운 글
    path = seat_file(deep)     # 그 글을 봇의 자료 폴더에 적은 자리 — 명령줄이 파일로 받는다
"""

from __future__ import annotations

import pathlib

import bot_settings as S
import teams_graph as G

SEAT = pathlib.Path(__file__).resolve().parents[1] / "work-seat.md"
FILLED = "work-seat.md"
DEEP, WINDOWS = "{deep}", "{windows}"            # 모델 이름 · 창을 읽는 손이 설 자리
HAND = pathlib.Path(__file__).resolve().with_name("bot_windows.py")


def seat(deep: str) -> str:
    """깊은 모델의 이름이 없으면 그 줄을 뺀다 — 이름 없이 시키면 아무 모델이나 댄다."""
    lines = SEAT.read_text(encoding="utf-8").replace(WINDOWS, HAND.as_posix()).splitlines()
    return "\n".join(line.replace(DEEP, deep) for line in lines if deep or DEEP not in line) + "\n"


def seat_file(deep: str) -> pathlib.Path:
    path, text = G.home() / FILLED, seat(deep)
    with S.HELD:
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8", newline="\n")
    return path
