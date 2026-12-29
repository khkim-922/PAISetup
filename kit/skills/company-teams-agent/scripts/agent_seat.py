"""에이전트가 앉은 자리의 글(``seat.md``) — 누구와 무엇을 하든 같은 첫 문단에, 지금 자리(채팅 · 업무 · 맡은 일)의 절 하나를 붙인다.

부르는 꼴::

    text = styled(mine)                    # 켠 사람이 정한 말투와 성격을 자리의 글 끝에 붙일 꼴로 — 안 정했으면 ""
    text = at(CHAT, alias="똑똑이", …)      # 첫 문단 + 그 절. ``{칸}`` 은 준 값으로 채운다 — 안 준 칸은 KeyError
"""

from __future__ import annotations

import pathlib
import re

SEAT = pathlib.Path(__file__).resolve().parents[1] / "seat.md"
CHAT, WORK, CHARGE = "채팅", "업무", "맡은 일"
STYLED = "\n[켠 사람이 정한 말투와 성격 — 방에 하는 말에만 쓴다. 만드는 문서, 다른 분께 보낼 글, 사실과 숫자에는 안 쓴다]\n{mine}\n"
SECTION = re.compile(r"^## (.+)\n", re.M)
SLOT = re.compile(r"\{(\w+)\}")


def at(place: str, **slots: str) -> str:
    common, *parts = SECTION.split(SEAT.read_text(encoding="utf-8"))
    section = dict(zip(parts[::2], parts[1::2]))[place]
    return SLOT.sub(lambda m: slots[m[1]], f"{common.strip()}\n\n{section.strip()}\n")


def styled(mine: str) -> str:
    return STYLED.format(mine=mine) if mine else ""
