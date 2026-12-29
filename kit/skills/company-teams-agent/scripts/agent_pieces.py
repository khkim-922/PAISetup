"""에이전트의 글을 방에 올릴 꼴로 — 앞에 표를 달고, 길면 여러 글로 나눈다. 보내지 않는다.

부르는 꼴::

    pieces = numbered(text)              # 방에 올릴 글들 — 여럿이면 몇째인지 단다
    said = headed(alias, piece)          # 앞에 표를 단 글
"""

from __future__ import annotations

import re

from agent_marks import HEAD

PART_CHARS = 4000        # 글 하나의 끝 — 휴대폰에서 한 글로 읽을 만하고 서버가 받는 크기에 넉넉히 든다
FENCE = "```"
BLOCK = re.compile(r"- |1\. |\||#{1,6} |```")     # 줄 머리에 서야 꾸밈이 되는 것


def _parts(text: str) -> list[str]:
    """글을 ``PART_CHARS`` 자 안쪽의 조각으로 — 빈 줄, 줄, 글자의 차례로 끊을 자리를 찾고, 코드 블록 안에서 끊으면 블록을 닫고 다시 연다."""
    got = []
    while len(text) > PART_CHARS:
        head = text[:PART_CHARS]
        cut = next((at for at in (head.rfind("\n\n"), head.rfind("\n")) if at > PART_CHARS // 2), PART_CHARS)
        piece, text = text[:cut].rstrip(), text[cut:].lstrip("\n")
        if piece.count(FENCE) % 2:
            piece, text = f"{piece}\n{FENCE}", f"{FENCE}\n{text}"
        got.append(piece)
    return [*got, text]


def numbered(text: str) -> list[str]:
    """방에 올릴 글들 — 하나면 그대로, 여럿이면 몇째인지 단다."""
    pieces = _parts(text)
    return [f"({n}/{len(pieces)})\n{piece}" for n, piece in enumerate(pieces, 1)] if len(pieces) > 1 else pieces


def headed(alias: str, text: str) -> str:
    """표 · 목록으로 시작하는 글은 다음 줄에서 시작해야 그 꼴로 선다."""
    return f"{HEAD.format(alias=alias)}{chr(10) if BLOCK.match(text) else ' '}{text}"
