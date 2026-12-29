"""방에 선 글에서 파견이 볼 것을 고른다 — 글이 온 방의 사정, 이번 차례에 건넬 글과 그림. 이 PC 의 Teams 캐시를 읽는다.

부르는 꼴::

    room = room_at(m, conv)                      # ``dispatch_route.Room`` — 듣지 않는 방이면 None
    stands(sheet, cfg)                           # 그 방에서 듣고 있나 — 켠 사람이 끈 방이면 거짓
    got = scene(sheet, state, due, new)          # ``Scene`` — ``due`` 는 답할 글의 id 들, ``new`` 면 새 대화라 앞의 글도 싣는다
"""

from __future__ import annotations

import pathlib
from dataclasses import replace
from typing import NamedTuple

import agent_marks as M
import agent_posts as P
import agent_settings as S
import dispatch_book as B
import dispatch_route as Q
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_home import learned, rooms_of
from agent_intro import owner_name
from dispatch_files import placed
from dispatch_place import GOT
from dispatch_sheet import PROGRAM, WORKING, Sheet
from teams_body import called_name
from teams_shelf import shelf

ORIGINAL_CHARS = 4000         # 답할 글과 그 글에 옮겨 온 글의 끝
BEFORE = 20                   # 새 대화에 싣는 앞 글의 수
ROW_CHARS, ALL_CHARS = 1500, 8000      # 함께 싣는 글 하나의 끝 · 그 합의 끝 — 답할 글은 여기 안 든다
ME = "너"
ANSWERS = "({name}의 여쭘에 단 답장) "


class Scene(NamedTuple):
    text: str
    pictures: tuple[pathlib.Path, ...]
    upto: int                 # 여기까지 건넸다(밀리초)
    reply_to: int
    by: str                   # 켠 사람의 말이면 ``dispatch_book.BY_OWNER``, 제작자의 말이 섞였으면 그 계정 — 둘 다 없으면 ""
    words: str                # 켠 사람과 제작자가 한 말 — 줄마다 누구의 말인지 든다. 없으면 ""


def called(m: T.Message) -> str:
    return called_name(m.sender) or "이름 모를 분"


def stands(sheet: Sheet, cfg: dict) -> bool:
    if sheet.id == B.HUB:                 # 여쭘이 서는 방이라, 켠 사람이 끄지 않은 한 듣는다
        return not cfg.get("rooms", {}).get(sheet.conv, {}).get("off")
    return S.room_of(cfg, sheet.conv) is not None or bool(sheet.bot) and sheet.conv not in S.off_rooms(cfg)


def _here(conv: str) -> list[T.Message]:
    there = rooms_of(conv)
    return sorted((m for m in R.shown(shelf.read().messages) if m.conv in there), key=lambda m: m.at)


def room_at(m: T.Message, conv: str) -> Q.Room | None:
    cfg = S.config()
    sheets = [x for x in B.every() if x.conv == conv and x.state == WORKING and stands(x, cfg)]
    if not sheets and S.room_of(cfg, conv) is None:
        return None
    alone, ours = learned(m.conv), D.by_hand(m.id)
    replies = next((x.id for x in sheets if m.quoted in B.State.of(x.id).posts), "") if m.quoted else ""
    command = B.HUB if conv == R.SELF_CHAT else ""
    return Q.Room(sheets, S.alias_of(conv), ours, alone, replies, command, bool(command) and not alone and not ours and m.mine and _follows(m, conv))


def _follows(m: T.Message, conv: str) -> bool:
    before = next((x for x in reversed(_here(conv)) if x.at < m.at), None)
    return before is not None and M.any_bot(before.own)


def scene(sheet: Sheet, state: B.State, due: list[int], new: bool) -> Scene:
    here, sheets = _here(sheet.conv), B.every()
    whose = {post: x for x in sheets for post in B.State.of(x.id).posts}
    asked = {ask["id"]: x for x in sheets for ask in B.State.of(x.id).asks if ask["id"] and x.id != B.HUB}
    past = [m for m in here if m.id not in asked and not (m.id in whose and whose[m.id].id == sheet.id and not new)]
    among = past[-BEFORE:] if new else [m for m in past if m.at > state.seen]
    if state.rested == B.RESTED and not new:      # 요약이 흘렸을 수 있다 — 너의 마지막 답은 그대로 다시 싣는다
        among = [*[m for m in here if m.id in whose and whose[m.id].id == sheet.id][-1:], *among]
    answers = [m for m in here if m.id in due]
    beside = _beside([x for x in among if x.id not in due], sheet, whose)
    pictures: list[pathlib.Path] = []
    for m in answers:
        lines, shown = placed(m, B.folder(sheet.id) / GOT)
        pictures += shown
        beside[m.id] = _to_answer(m, sheet, whose, asked, lines)
    by, words = _allowed(answers, sheet, whose)
    last = answers[-1] if answers and sheet.conv != R.SELF_CHAT and R.kind_of(sheet.conv, "") != "1:1" else None
    return Scene("\n".join(beside[m.id] for m in here if m.id in beside), tuple(pictures), max([state.seen, *(int(m.at) for m in (*among, *answers))]),
                 last.id if last else 0, by, words)


def _beside(among: list[T.Message], sheet: Sheet, whose: dict[int, Sheet]) -> dict[int, str]:
    """답할 글 곁에 싣는 글 → 줄. 가까운 글부터 담아 끝(``ALL_CHARS``)을 안 넘긴다."""
    got, left = {}, ALL_CHARS
    for m in reversed(among):
        row = P.row(_unmarked(m), _who(m, sheet, whose), ROW_CHARS)
        if (left := left - len(row)) < 0:
            break
        got[m.id] = row
    return got


def _unmarked(m: T.Message) -> T.Message:
    """에이전트의 글 앞에 프로그램이 단 표를 뗀다 — 누구의 글인지는 줄 머리가 말하고, 제 글에서 표를 본 대화는 답에 따라 적는다."""
    return replace(m, words=M.bare(m.words))


def _allowed(answers: list[T.Message], sheet: Sheet, whose: dict[int, Sheet]) -> tuple[str, str]:
    """(누구의 허락으로 도는 차례인가, 그분들이 한 말) — 켠 사람과 제작자의 말이 섞였으면 좁은 쪽인 제작자의 것이다."""
    allowed = [m for m in answers if Q.speaker(m, sheet) in (Q.MINE, Q.MAKER)]
    by = "" if not allowed else B.BY_OWNER if all(Q.speaker(m, sheet) == Q.MINE for m in allowed) else sheet.maker_id
    return by, "\n".join(f"{_who(m, sheet, whose)}: {m.words.strip()}" for m in allowed)


def _who(m: T.Message, sheet: Sheet, whose: dict[int, Sheet]) -> str:
    if m.id in whose:
        return ME if whose[m.id].id == sheet.id else f"{Q.AGENT} {whose[m.id].name}"
    kind = Q.speaker(m, sheet)
    if kind == Q.AGENT:
        return PROGRAM if D.by_hand(m.id) else f"{Q.AGENT} {called(m)}"
    name = called(m)
    return {Q.MINE: f"{name} 님", Q.MAKER: f"{kind} {name}"}.get(kind) or (f"{kind} {name}" if name == owner_name() else name)


def _to_answer(m: T.Message, sheet: Sheet, whose: dict[int, Sheet], asked: dict[int, Sheet], lines: list[str]) -> str:
    """답할 글은 줄바꿈까지 그대로 싣고 줄마다 들여 쓴다 — 글에 남의 이름을 달아 적은 줄이 그분의 말로 읽히지 않는다."""
    answers = ANSWERS.format(name=asked[m.quoted].name) if m.quoted in asked else P.REPLIES.format(preview=P.cut(" ".join(m.preview.split()), P.PREVIEW_CHARS)) if m.preview else ""
    said = "\n".join(filter(None, (P.cut(m.words.strip(), ORIGINAL_CHARS), P.BOXED.format(text=P.cut(m.boxed, ORIGINAL_CHARS)) if m.boxed else "", *lines)))
    return f"▶ ({R.stamp(m.at)} {_who(m, sheet, whose)}) {answers}" + said.replace("\n", "\n  ")
