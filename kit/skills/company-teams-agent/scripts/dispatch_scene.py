"""방에 선 글에서 파견이 볼 것을 고른다 — 글이 온 방의 사정, 이번 차례에 건넬 글과 그림. 이 PC 의 Teams 캐시를 읽는다.

부르는 꼴::

    room = room_at(m, conv)                      # ``dispatch_route.Room`` — 파견이 일하거나 승인을 기다리는 방이다. 아니면 None
    name, bot = summoned(m, conv)                # 켠 사람이 제 계정으로 적은 「!이름 소환」 이면 그 에이전트, 아니면 None — 안 보낸 방에서 듣는 것은 이것뿐이다. ``bot`` 은 나의 에이전트면 ""
    stands(sheet, cfg)                           # 그 방에서 듣고 있나 — 켠 사람이 끈 방이면 거짓
    crowd(conv) · said(conv)                     # 여럿이 말하는 방인가 · 그 방에서 사람들이 한 말의 (선 때(초), 누가)
    here(conv)                                   # 그 방에 사람과 에이전트가 올린 글 전부 — 선 차례대로
    got = scene(sheet, state, due, new)          # ``Scene`` — ``due`` 는 답할 글의 id 들, ``new`` 면 새 대화라 앞의 글도 싣는다
"""

from __future__ import annotations

import pathlib
from dataclasses import replace
from typing import NamedTuple

import agent_marks as M
import agent_settings as S
import dispatch_book as B
import dispatch_groups as GR
import dispatch_route as Q
import teams_cache as T
import teams_posts as P
import teams_rooms as R
import teams_send as D
from agent_home import stands_in
from agent_intro import owner_name
from dispatch_files import placed
from dispatch_place import GOT
from dispatch_sheet import AGENTS, ANYONE, OFFERED, PROGRAM, WORKING, Sheet
from dispatch_words import ROW_LOST, ROW_OF
from teams_body import called_name
from teams_shelf import shelf

ORIGINAL_CHARS = 4000         # 답할 글과 그 글에 옮겨 온 글의 끝
BEFORE = 20                   # 새 대화에 싣는 앞 글의 수
ROW_CHARS, ALL_CHARS = 1500, 8000      # 함께 싣는 글 하나의 끝 · 그 합의 끝 — 답할 글은 여기 안 든다
LEFT_OUT = "(이보다 앞의 못 본 글 {n}개는 여기 싣지 않았다)"
ME = "너"
ANSWERS = "({name}의 여쭘에 단 답장) "


class Scene(NamedTuple):
    text: str
    pictures: tuple[pathlib.Path, ...]
    upto: int                 # 여기까지 건넸다(밀리초)
    reply_to: int
    by: str                   # 켠 사람의 말이면 ``dispatch_book.BY_OWNER``, 제작자의 말이 섞였으면 그 계정 — 둘 다 없으면 ""
    words: str                # 켠 사람과 제작자가 한 말 — 줄마다 누구의 말인지 든다. 없으면 ""
    rows: frozenset[str]      # 답할 글을 쓴 다른 분과 에이전트에게 서는 줄의 <누가> — 못 가린 이면 들 수도 있는 줄들


def called(m: T.Message) -> str:
    return called_name(m.sender) or "이름 모를 분"


def stands(sheet: Sheet, cfg: dict) -> bool:
    if sheet.id == B.HUB:                 # 여쭘이 서는 방이라, 켠 사람이 끄지 않은 한 듣는다
        return not cfg.get("rooms", {}).get(sheet.conv, {}).get("off")
    return S.room_of(cfg, sheet.conv) is not None or bool(sheet.bot) and sheet.conv not in S.off_rooms(cfg)


def here(conv: str) -> list[T.Message]:
    there = stands_in(conv)
    return sorted((m for m in R.by_people(shelf.read().messages) if m.conv == there), key=lambda m: m.at)


def crowd(conv: str) -> bool:
    return conv != R.SELF_CHAT and R.kind_of(conv, "") != "1:1"


def said(conv: str) -> list[tuple[float, str]]:
    return [(m.at / 1000, m.by or m.sender) for m in here(conv) if not Q.from_agent(m)]


def summoned(m: T.Message, conv: str) -> tuple[str, str] | None:
    if not m.mine or m.deleted or conv == R.SELF_CHAT or Q.from_agent(m) or D.by_hand(m.id) or not R.spoken_in(conv):
        return None
    faces = {**{x.name: x.bot for x in B.every() if not x.boss}, S.alias_of(conv): ""}      # 거둔 것도 이름으로 다시 부르신다
    return next(((name, bot) for name, bot in faces.items() if M.summons(m.own, name)), None)


def room_at(m: T.Message, conv: str) -> Q.Room | None:
    if m.conv == R.SELF_CHAT:             # 켠 사람의 메모다 — 에이전트는 못 들어가는 방이고, 시키는 말은 1:1 방에서 듣는다
        return None
    cfg = S.config()
    sent = [x for x in B.every() if x.conv == conv and x.state in (WORKING, OFFERED) and stands(x, cfg)]
    sheets, helpers = [x for x in sent if not x.boss], [x for x in sent if x.boss]
    if not sheets:
        return None
    posts = {post: x.boss or x.id for x in sent for post in B.State.of(x.id).posts}
    working = [x for x in sheets if x.state == WORKING]      # 승인은 부르거나 답장한 말로만 받는다 — 옆 분께 하신 「좋아요」 가 허락이 되지 않는다
    theirs = {post: id for post, id in posts.items() if any(x.id == id for x in working)}
    talking = Q.talks_with([x for x in here(conv) if x.at < m.at], working, theirs) if m.mine and not m.quoted and conv != R.SELF_CHAT else ""
    return Q.Room(sheets, S.alias_of(conv), D.by_hand(m.id), posts.get(m.quoted, ""), talking, helpers, next((x.id for x in helpers if m.quoted in B.State.of(x.id).posts), ""), B.HUB if conv == R.SELF_CHAT else "")


class Picked(NamedTuple):
    """이번 차례가 볼 것."""
    here: list[T.Message]             # 그 방의 글 전부 — 선 차례대로
    whose: dict[int, Sheet]           # 파견이 올린 글 → 그 파견
    asked: dict[int, Sheet]           # 여쭌 글 → 여쭌 파견
    fresh: list[T.Message]            # 이 대화가 못 본 글
    among: list[T.Message]            # 곁에 실어 볼 글 — 못 본 글과, 요약한 뒤면 너의 마지막 답
    answers: list[T.Message]          # 답할 글
    rows: GR.Stands                   # 말한 분이 표의 어느 줄에 드나(``dispatch_groups.stands``)


def scene(sheet: Sheet, state: B.State, due: list[int], new: bool) -> Scene:
    got = _picked(sheet, state, due, new)
    files = {m.id: placed(m, B.folder(sheet.id) / GOT) for m in got.answers}
    by, words = _allowed(got.answers, sheet, got.whose)
    last = got.answers[-1] if got.answers and crowd(sheet.conv) else None
    return Scene("\n".join(_rows(got, sheet, {id: lines for id, (lines, _) in files.items()})), tuple(x for _, pictures in files.values() for x in pictures),
                 max([state.seen, *(int(m.at) for m in (*got.among, *got.answers))]), last.id if last else 0, by, words,
                 frozenset(x for m in got.answers if (row := _row(m, sheet, got.whose, got.rows)) for x in row.shown))


def _picked(sheet: Sheet, state: B.State, due: list[int], new: bool) -> Picked:
    stood, sheets = here(sheet.conv), B.every()
    whose = {post: x for x in sheets for post in B.State.of(x.id).posts}
    asked = {ask["id"]: x for x in sheets for ask in B.State.of(x.id).asks if ask["id"] and x.id != B.HUB}
    past = [m for m in stood if m.id not in asked and not (m.id in whose and whose[m.id].id == sheet.id and not new)]
    fresh = past if new else [m for m in past if m.at > state.seen]
    among = fresh[-BEFORE:] if new else fresh
    if state.rested == B.RESTED and not new:      # 요약이 흘렸을 수 있다 — 너의 마지막 답은 그대로 다시 싣는다
        among = [*[m for m in stood if m.id in whose and whose[m.id].id == sheet.id][-1:], *among]
    return Picked(stood, whose, asked, fresh, among, [m for m in stood if m.id in due], GR.stands(sheet, B.roster(sheet).homes))


def _rows(got: Picked, sheet: Sheet, files: dict[int, list[str]]) -> list[str]:
    """``files`` 는 답할 글 → 거기 붙은 그림과 파일을 어디에 두었나."""
    beside = _beside([m for m in got.among if m.id not in files], sheet, got.whose, got.rows)
    left = sum(m.id not in beside and m.id not in files for m in got.fresh)
    rows = beside | {m.id: _to_answer(m, sheet, got.whose, got.asked, files[m.id], got.rows) for m in got.answers}
    return [*([LEFT_OUT.format(n=left)] if left else []), *(rows[m.id] for m in got.here if m.id in rows)]


def _beside(among: list[T.Message], sheet: Sheet, whose: dict[int, Sheet], stands_on: GR.Stands) -> dict[int, str]:
    """답할 글 곁에 싣는 글 → 줄. 가까운 글부터 담아 끝(``ALL_CHARS``)을 안 넘긴다."""
    got, left = {}, ALL_CHARS
    for m in reversed(among):
        row = P.row(_unmarked(m, sheet), _who(m, sheet, whose, stands_on), ROW_CHARS)
        if (left := left - len(row)) < 0:
            break
        got[m.id] = row
    return got


def _unmarked(m: T.Message, sheet: Sheet) -> T.Message:
    """프로그램이 읽는 표를 뗀다 — 에이전트의 글 앞에 단 표와, 이 에이전트를 부른 느낌표. 대화가 보면 앞엣것은 답에 따라 적고, 뒤엣것은 안 붙여도 된다고 되풀이해 말한다."""
    return replace(m, words=M.uncalled(M.bare(m.words).strip(), sheet.name))


def _allowed(answers: list[T.Message], sheet: Sheet, whose: dict[int, Sheet]) -> tuple[str, str]:
    """(누구의 허락으로 도는 차례인가, 그분들이 한 말) — 켠 사람과 제작자의 말이 섞였으면 좁은 쪽인 제작자의 것이다."""
    allowed = [m for m in answers if Q.speaker(m, sheet) in (Q.MINE, Q.MAKER)]
    by = "" if not allowed else B.BY_OWNER if all(Q.speaker(m, sheet) == Q.MINE for m in allowed) else sheet.maker_id
    return by, "\n".join(f"{_name(m, sheet, whose)}: {m.words.strip()}" for m in allowed)


def _who(m: T.Message, sheet: Sheet, whose: dict[int, Sheet], stands_on: GR.Stands) -> str:
    """표를 대어 볼 이면 어느 줄에 드는지까지 — 이름만으로는 같은 이름의 두 분과 조직에 드는 분을 못 가른다."""
    name, row = _name(m, sheet, whose), _row(m, sheet, whose, stands_on)
    return name if row is None else ROW_OF.format(name=name, row=row.on) if row.on else ROW_LOST.format(name=name)


class Row(NamedTuple):
    on: str                   # 드는 줄의 <누가> — 못 가렸으면 ""
    shown: set[str]           # 글 아래에 실을 줄 — 거기 없는 부탁을 가를 기본 줄까지


def _row(m: T.Message, sheet: Sheet, whose: dict[int, Sheet], stands_on: GR.Stands) -> Row | None:
    """표를 대어 볼 이가 아니면 — 켠 사람 · 제작자 · 너 · 프로그램 — None."""
    kind = Q.AGENT if m.id in whose else Q.speaker(m, sheet)
    if kind == Q.OTHER:
        on = stands_on.on(m.by)
        return Row(on, {ANYONE} | ({on} if on else stands_on.maybe(m.by)))
    if kind != Q.AGENT or _name(m, sheet, whose) in (ME, PROGRAM):
        return None
    on = stands_on.agent(whose[m.id].name if m.id in whose else m.sender)
    return Row(on, {AGENTS} | ({on} if on else stands_on.maybe()))


def _name(m: T.Message, sheet: Sheet, whose: dict[int, Sheet]) -> str:
    if m.id in whose:
        return ME if whose[m.id].name == sheet.name else f"{Q.AGENT} {whose[m.id].name}"      # 거뒀다 다시 보낸 파견은 번호가 달라도 방에서 한 이름이다
    kind = Q.speaker(m, sheet)
    if kind == Q.AGENT:
        return PROGRAM if D.by_hand(m.id) else f"{Q.AGENT} {called(m)}"
    name = called(m)
    if kind != Q.OTHER:
        return f"{name} 님" if kind == Q.MINE else f"{kind} {name}"
    return f"{kind} {name}" if name == owner_name() else name


def _to_answer(m: T.Message, sheet: Sheet, whose: dict[int, Sheet], asked: dict[int, Sheet], lines: list[str], stands_on: GR.Stands) -> str:
    """답할 글은 줄바꿈까지 그대로 싣고 줄마다 들여 쓴다 — 글에 남의 이름을 달아 적은 줄이 그분의 말로 읽히지 않는다."""
    answers = ANSWERS.format(name=asked[m.quoted].name) if m.quoted in asked else P.REPLIES.format(preview=P.cut(" ".join(m.preview.split()), P.PREVIEW_CHARS)) if m.preview else ""
    said = "\n".join(filter(None, (P.cut(_unmarked(m, sheet).words, ORIGINAL_CHARS), P.BOXED.format(text=P.cut(m.boxed, ORIGINAL_CHARS)) if m.boxed else "", *lines)))
    return f"▶ ({R.stamp(m.at)} {_who(m, sheet, whose, stands_on)}) {answers}" + said.replace("\n", "\n  ")
