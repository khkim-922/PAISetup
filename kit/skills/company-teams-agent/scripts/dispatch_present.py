"""그 방에 먼저 와 있는 에이전트를 댄다 — 내 파견과, 거기서 말한 적이 있는 남의 에이전트 · 앱.

부르는 꼴::

    rows = present(sheet)           # 한 줄에 하나 — 없으면 []
    names = names_of(sheet)         # 그 이름만 — 켠 사람에게 여쭙는 글에 선다
    rows = answering(sheet)         # 그 가운데 부르지 않은 말에도 답하는 이 — 남의 것은 무엇을 듣는지 몰라 다 든다

내 파견은 파견서로, 남의 것은 이 PC 에 받아 둔 글로 안다. 들어와만 있고 말한 적 없는 남의 에이전트는 안 보인다 — 방의 앱 목록을 읽는 권한은 관리자 동의가 든다.
"""

from __future__ import annotations

import time

import dispatch_book as B
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_settings import NAMESAKE_DAYS
from dispatch_route import from_agent
from dispatch_sheet import BACK, HEARS_ALL, LISTENS, Sheet, shown
from teams_shelf import shelf

DOES, FIRST_CHARS = "하는 일", 120      # 남의 에이전트가 누구의 것이고 무엇을 하는지는 처음 한 말에 선다 — 그 글을 싣는 길이
OURS = "- 내 파견 「{name}」({state}) — {does} · {listens_label}: {listens}"
THEIRS = "- 남의 에이전트나 앱 「{name}」 — 마지막 글 {last} · 받아 둔 첫 글: {first}"
NAMELESS = "이름 모름"


def present(sheet: Sheet) -> list[str]:
    return [*_ours(sheet), *_theirs(sheet.conv)]


def names_of(sheet: Sheet) -> list[str]:
    return list(dict.fromkeys([*(x.name for x in _mine(sheet)), *_said(sheet.conv)]))


def answering(sheet: Sheet) -> list[str]:
    return [*_ours(sheet, HEARS_ALL), *_theirs(sheet.conv)]


def _ours(sheet: Sheet, listens: tuple[str, ...] = ()) -> list[str]:
    """``listens`` 를 주면 그렇게 듣는 것만."""
    here = [(x, shown(x)) for x in _mine(sheet) if not listens or x.listens in listens]
    return [OURS.format(name=x.name, state=x.state, does=cells[DOES], listens_label=LISTENS, listens=cells[LISTENS]) for x, cells in here]


def _mine(sheet: Sheet) -> list[Sheet]:
    return [x for x in B.every() if x.conv == sheet.conv and x.id != sheet.id and x.state != BACK and not x.boss]


def _theirs(conv: str) -> list[str]:
    return [THEIRS.format(name=name, last=R.stamp(ms[-1].at), first=ms[0].own[:FIRST_CHARS]) for name, ms in _said(conv).items()]


def _said(conv: str) -> dict[str, list[T.Message]]:
    """보낸 이마다 한 줄 — 내 에이전트가 제 이름으로 올린 글도 남의 글로 적혀 있어 보낸 기록으로 뺀다."""
    since = (time.time() - NAMESAKE_DAYS * 86400) * 1000
    said: dict[str, list[T.Message]] = {}
    for m in R.posted(shelf.read().messages):
        if m.conv == conv and m.at >= since and from_agent(m) and not D.by_hand(m.id):
            said.setdefault(m.sender or NAMELESS, []).append(m)
    return said
