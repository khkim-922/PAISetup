"""파견 · 바꾸기 · 전하기 · 거두기 · 현황 · 역할 틀 명령을 받아 파견서를 고치고 다음 걸음을 낸다.

부르는 꼴 — ``teams_ai.py dispatch …`` 의 걸음이다::

    fill(parser)              # 하위 명령과 도움말을 단다
    out = run(args)           # 사람에게 전할 사실과 ``next``. 못 하면 까닭을 든 ``teams_rooms.Refused``

누구의 허락으로 고치나는 이 명령을 부른 대화의 차례가 정한다(``dispatch_turn`` 이 환경에 적는다). 현장의 대화는 못 부르고, 제작자의 말로 도는 차례는 그 제작자의 파견만 고친다.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import time
import tomllib
from dataclasses import replace

import agent_settings as S
import dispatch_app as W
import dispatch_book as B
import dispatch_leave as E
import dispatch_note as N
import dispatch_rooms as F
import dispatch_shift as H
import dispatch_terms as T
import teams_rooms as R
from agent_home import registered
from agent_intro import owner_name
from agent_run import Failed
from dispatch_carry import carried
from dispatch_hub import settle
from dispatch_model import last_ran
from dispatch_place import NoPlace, cleared, may_leave, ready, tree_cleared, unmerged
from dispatch_sheet import AS_OWNER, BACK, CELLS, HEAVY, LIGHT, MAKES, MINE, NOTHING, SEP, WEIGHTS, WORKING, Bad, Sheet, differs, shown, weighed, with_cells
from dispatch_turn import BY, WHO
from dispatch_words import ASK
from skill_kinds import menu
from teams_body import called_name
from teams_bot import face_name
from teams_shelf import shelf

ROLES, WEIGHT = pathlib.Path(__file__).resolve().parents[1] / "roles.toml", "무게"
HERE_WORDS = ("여기", "나", R.SELF_CHAT)
STOP_S = 20                   # 도는 차례가 끊기기를 기다리는 끝
FIELD = f"파견 명령은 켠 사람과의 1:1 채팅에서만 돈다 — 필요한 것은 [{ASK}] 으로 여쭌다"
NO_ONE = "누구의 말로 도는 차례인지 몰라 파견을 안 고쳤다. 다음: 무엇을 하려 했는지 켠 사람께 여쭙고, 답이 온 차례에 다시 부른다"
NOT_MAKER = "이 말을 한 제작자의 파견이 아니다 — 켠 사람께 여쭌다"
NO_SUCH = "「{name}」이라는 파견은 없다 — 있는 것: {names}"
MANY = "「{name}」이 여럿이다. 방까지 대어 짚는다 — {names}"
NOT_ON = "에이전트가 아직 꺼져 있다 — `teams_ai.py on` 으로 먼저 켠다"
NOT_REGISTERED = "에이전트가 이름과 아이콘을 아직 등록하지 않아 멈춰 있다 — `teams_ai.py face` 로 먼저 등록한다"
SAME = "「{room}」에는 「{name}」이 이미 있다 — 바꾸려면 change, 새로 보내려면 recall 을 먼저 한다"
THEIRS = "「{name}」은 {who}의 에이전트가 쓰는 이름이다 — 다른 이름을 댄다"
NO_MAKER = "「{room}」에서 「{name}」 님을 한 분으로 못 가렸다 — 그 방에서 말한 적이 있는 분의 온 이름을 댄다: {people}"
SENT = "보냈다. 누구를 어디에 무슨 조건으로 보냈는지 두 줄 안으로 알린다{cannot}. 그 방에서 {how} 답하고, 켠 사람이 이어 하는 말은 다른 분이 말하기 전까지 부르지 않아도 듣는다"
HOW = {"누구나": "누가 적어도", "자유대화": "이야기를 듣다가 할 말이 있으면", "켠 사람만": "켠 사람이 「!{name}」으로 부르면", "부를 때만": "「!{name}」으로 부르거나 그 글에 답장하면"}
TELL_CANNOT = ". `cannot` 은 하나도 빼지 않고 그대로 전한다"
MOVED = "다음 차례부터 이대로 한다{once}{woke}{cannot}"
ONCE, WOKE, STILL = " — 그 한 차례가 끝나면 저절로 되돌아간다", ". 바로 이어서 한다", ". 지금 이어서 하게 하려면 tell 로 말을 건넨다"
TOLD, CLOSED = "전했다. 답은 그 방에 선다", "안 된다고 전했다. 그것 없이 할 수 있는 데까지 한다"
NOT_RUN = "이 대화의 기록에 모델과 노력 정도가 아직 없다 — 말을 한 번 주고받은 뒤에 다시 본다"
LEFT = "다시 안 여쭌다. 그 방에서 또 부르면 새로 여쭌다"
KEPT = "안 합친 고침이 `kept` 에 남아 있다. 합칠지 버릴지 여쭙는다 — 합치기와 push 는 켠 사람의 「네」 뒤에 여기서 한다"
PASSES = ". 하던 대화는 이번 차례가 끝나면 이어받을 글을 써 두고 끝나고, 다음 말부터 새 대화가 한다"
MEANWHILE = "고치는 사이에 이 파견서가 바뀌어 안 고쳤다 — 같은 명령을 다시 부른다"
SHIFTS = ("앱", "모델")
UNSEEN = (*SHIFTS, "노력 정도")      # 바뀌어도 대화가 달리 할 것이 없는 칸
NO_EFFORT = "모델을 앱이 스스로 고르는 동안에는 노력 정도를 못 정한다. 다음: 「모델=<opus 같은 가문이나 이름>」 을 함께 댄다"
NOT_ONCE = "앱과 모델은 새 대화로 넘기며 바꾸는 것이라 「이번만」이 없다. 다음: --once 없이 바꾼다 — 다시 바꾸실 때까지 그대로다"
STANDS = "등록한 이름과 아이콘은 그대로 있다 — 더 안 쓰시면 face --agent {name} --off 로 걷는다"
CELL_HELP = f"「칸=값」. 목록인 칸은 「칸+=값」 · 「칸-=값」 으로 넣고 뺀다. 칸: {SEP.join(c.label + (f'({c.form})' if c.form else '') for c in CELLS if not c.fixed)}"


def fill(p: argparse.ArgumentParser) -> None:
    sub = p.add_subparsers(dest="do", required=True)

    def named(word: str, about: str, cells: bool = False) -> argparse.ArgumentParser:
        one = sub.add_parser(word, help=about, description=about)
        one.add_argument("name", help="파견의 이름 — 같은 이름이 여럿이면 list 의 id")
        if cells:
            one.add_argument("cells", nargs="*", metavar="칸=값", help=CELL_HELP)
            one.add_argument("--room", default="", help="방 이름이나 열쇠. 「여기」 는 켠 사람과의 1:1 채팅 — 오래 걸리는 일을 따로 맡길 때다")
            one.add_argument("--person", default="", help="그분과의 1:1 채팅")
            one.add_argument("--mail", default="", help="그분과 1:1 채팅을 한 적이 없을 때 새로 열 회사 메일")
            one.add_argument("--say", default="", help="이 조건으로 바로 할 일이나 덧붙일 말 — 안 대면 보낸 파견은 말이 올 때까지 기다리고, 여쭌 것이 있던 파견은 그 일을 잇는다")
            one.add_argument("--maker", default="", help="켠 사람 말고도 조건을 바꾸게 할 분 — 그 방에 있는 분의 이름")
        return one
    send = named("send", "방에 에이전트를 보낸다", True)
    send.add_argument("--as", dest="role", default="", help="역할 틀(roles) — 댄 칸이 틀을 이긴다")
    send.add_argument("--weight", choices=WEIGHTS, help=f"{SEP.join(f'{k}({v})' for k, v in WEIGHTS.items())}. 안 대면 켠 사람의 에이전트 이름으로 보낸 것과 여기는 {HEAVY}, 따로 이름을 준 것은 {LIGHT}")
    change = named("change", "조건을 바꾼다 — 권한을 더하고 빼는 것도 이것이다", True)
    change.add_argument("--once", action="store_true", help="다음 한 차례만 — 끝나면 저절로 되돌아간다")
    named("tell", "말을 전하거나 일을 시킨다").add_argument("words")
    named("close", "여쭌 것을 안 된다고 하거나, 아무도 안 보낸 방에서 부른 말을 두고 넘긴다 — 이름 자리에 그 방의 이름을 댄다")
    named("renew", "새 대화로 넘긴다 — 하던 대화가 이어받을 글을 써 두고 끝난다. 앱이나 모델을 바꾸면 저절로 이렇게 된다")
    named("recall", "거둔다 — 도는 일은 끊는다")
    named("show", "파견서 한 장을 통째로 보고, 마지막 차례가 실제로 돈 앱 · 모델 · 노력 정도(ran)를 본다")
    sub.add_parser("list", help="어느 방에 누가 무슨 조건으로 가 있고 무엇을 여쭙고 있나")
    sub.add_parser("roles", help="역할 틀과 그 칸 · 스킬 칸에 댈 일의 성격들")


def run(a: argparse.Namespace) -> dict:
    who, by = os.environ.get(WHO, ""), os.environ.get(BY, "")
    if who not in ("", B.HUB):
        raise R.Refused(FIELD)
    if who and not by:
        raise R.Refused(NO_ONE)
    by = "" if by == B.BY_OWNER else by
    if by and a.do in ("send", "recall") or by and getattr(a, "maker", ""):
        raise R.Refused(NOT_MAKER)
    settle()
    carried()
    try:
        return {"ok": True, **{"send": _send, "change": _change, "tell": _tell, "close": _close, "renew": _renew, "recall": _recall, "show": _show, "list": _list, "roles": _roles}[a.do](a, by)}
    except (Bad, NoPlace, F.NoRoom, Failed) as e:
        raise R.Refused(str(e)) from None


# ── 찾기 ──────────────────────────────────────────────────────────────────

def _the(name: str, by: str = "") -> Sheet:
    here = [x for x in B.every() if x.state != BACK]
    got = [x for x in here if x.id == name] or [x for x in here if x.name == name.lstrip("!@") and x.id != B.HUB]
    if len(got) != 1:
        raise R.Refused((MANY if got else NO_SUCH).format(name=name, names=SEP.join(f"{x.id}(「{x.room}」)" for x in got or here) or "없다"))
    if by and got[0].maker_id != by:
        raise R.Refused(NOT_MAKER)
    return got[0]


def _room_opened(a: argparse.Namespace) -> tuple[str, str]:
    """(열쇠, 이름) — 메일을 대면 그분과의 1:1 채팅을 새로 연다. 다른 것을 다 가린 뒤에 부른다."""
    cache = shelf.read()
    if a.person:
        return F.opened(a.person, a.mail) if a.mail else F.alone(cache, a.person)
    if a.room in HERE_WORDS:
        return R.SELF_CHAT, B.one(B.HUB).room
    return (a.room, S.called_room(a.room)) if a.room in cache.rooms else F.titled(cache, a.room)


def _made_by(sheet: Sheet, name: str) -> Sheet:
    if name == MINE:
        return replace(sheet, maker=MINE, maker_id="")
    cache = shelf.read()
    ids = R.ids_in(sheet.conv, cache.messages, cache.rooms)
    got = F.named({x: x for x in ids}, called_name(name).removesuffix("씨"))
    if len(got) != 1:
        raise R.Refused(NO_MAKER.format(room=sheet.room, name=name, people=SEP.join(map(called_name, ids)) or "없다"))
    full = next(iter(got))
    return replace(sheet, maker=called_name(full), maker_id=ids[full])


def _speaker(sheet: Sheet, by: str) -> str:
    return f"제작자 {sheet.maker}" if by else MINE


def _said(sheet: Sheet, by: str, words: str) -> str:
    return f"{_speaker(sheet, by) if by or not owner_name() else f'{owner_name()} 님'}: {words}"


# ── 보내기와 바꾸기 ───────────────────────────────────────────────────────────

def _fits(sheet: Sheet) -> tuple[Sheet, list[str]]:
    """(그 앱의 이름으로 고친 모델이 든 파견서, 못 거는 조건 · 다른 분도 말을 거는 대화가 가진 것) — 자리를 세워 보고 옵션까지 지어 본다."""
    tool = T.tool_of(sheet)
    if sheet.model:
        sheet = replace(sheet, model=tool.pick(sheet.model))
    if sheet.effort and sheet.effort not in (can := tool.efforts(sheet.model)):
        raise Bad(f"그 모델에서 고를 수 있는 노력 정도는 {SEP.join(can)} 이다" if can else NO_EFFORT)
    return sheet, T.cannot(sheet, tool, ready(sheet))


def _only(sheet: Sheet) -> None:
    """한 방에 같은 이름이 둘 서면 부를 때 함께 답한다."""
    if any(x.id != sheet.id and x.name == sheet.name and x.conv == sheet.conv and x.state != BACK for x in B.every()):
        raise Bad(SAME.format(room=sheet.room, name=sheet.name))


def _send(a: argparse.Namespace, _by: str) -> dict:
    if not S.listening(S.config()):
        raise R.Refused(NOT_ON)
    if not registered():
        raise R.Refused(NOT_REGISTERED)
    if not (a.room or a.person):
        raise Bad("어느 방인지 --room 이나 --person 으로 댄다")
    sheet, _ = with_cells(Sheet(""), [f"이름={a.name.lstrip('!@')}"])
    _as_asked(sheet, a)                        # 잘못 댄 칸은 방을 열기 전에 거절한다
    conv, room = _room_opened(a)
    if sheet.name != S.alias_of(conv) and (who := S.namesake(sheet.name, conv)):
        raise Bad(THEIRS.format(name=sheet.name, who=who))
    sheet = _as_asked(replace(sheet, room=room, conv=conv), a)
    _only(sheet)
    sheet, cannot = _fits(replace(_made_by(sheet, a.maker) if a.maker else sheet, id=B.fresh(sheet.name)))      # 큰 저장소를 꺼내는 데 몇 분이 걸린다 — 그동안 파견서들을 잠그지 않는다
    with B.writing():
        _only(sheet)
        with B.edit(sheet.id) as state:
            state.since = int(time.time() * 1000)
        if a.say:
            N.hand(sheet.id, words=a.say)
        B.write(sheet, MINE, "보냈다")
    _room_on(conv, room)
    return {**_told(sheet, cannot), "next": SENT.format(cannot=TELL_CANNOT if cannot else "", how=HOW[sheet.listens].format(name=sheet.name))}


def _as_asked(sheet: Sheet, a: argparse.Namespace) -> Sheet:
    """무게 → 역할 틀 → 댄 칸의 차례로 덮는다."""
    role = _role(a.role)
    weight = a.weight or role.pop(WEIGHT, "") or (HEAVY if sheet.conv == R.SELF_CHAT or sheet.name == S.alias_of(sheet.conv) else LIGHT)
    said = {WEIGHT, *(x.partition("=")[0].strip() for x in a.cells)}
    face = next((x.bot for x in B.every() if x.name == sheet.name and x.bot), "")      # 등록해 둔 이름이면 그 얼굴로 말한다
    return with_cells(replace(weighed(sheet, weight), bot=face), [*(f"{k}={v}" for k, v in role.items() if k not in said), *a.cells])[0]


def _room_on(conv: str, room: str) -> None:
    """파견이 서는 방은 켜 둔다 — 안 켠 방의 글은 지켜보는 손이 안 듣는다."""
    if S.room_of(S.config(), conv) is None:
        S.turn_on(conv, [room], S.alias_of(conv), sent=True)


def _told(sheet: Sheet, cannot: list[str]) -> dict:
    return {"id": sheet.id, "sheet": str(B.folder(sheet.id) / B.SHEET), "cells": {k: v for k, v in shown(sheet).items() if v not in (NOTHING, AS_OWNER)}, **({"cannot": cannot} if cannot else {})}


def _change(a: argparse.Namespace, by: str) -> dict:
    moved = a.room or a.person
    if not (a.cells or a.maker or moved):
        raise Bad(CELL_HELP)
    if a.once and (a.maker or moved):
        raise Bad("한 번만 고칠 수 있는 것은 칸뿐이다")
    held = _the(a.name, by)
    if held.id == B.HUB and moved:
        raise Bad("켠 사람과의 1:1 채팅은 옮기지 않는다")
    sheet, before = with_cells(held, a.cells)
    if a.once and {*SHIFTS} & set(before):
        raise Bad(NOT_ONCE)
    may_leave(held, sheet)
    if moved:
        sheet = replace(sheet, **dict(zip(("conv", "room"), _room_opened(a))))
    sheet, cannot = _fits(_made_by(sheet, a.maker) if a.maker else sheet)      # 잠그기 전에 — 큰 저장소를 꺼내는 데 몇 분이 걸린다
    before = {cell: was for cell, was in differs(held, sheet).items() if cell in before}
    with B.writing():
        if B.one(held.id) != held:
            raise Bad(MEANWHILE)
        if (sheet.name, sheet.conv) != (held.name, held.conv):
            _only(sheet)
        now = shown(sheet)
        what = SEP.join(filter(None, (*(f"{cell} → {now[cell]}" for cell in before), f"방 → {sheet.room}" if moved else "", f"제작자 → {sheet.maker}" if a.maker else "")))
        shifts = H.due(sheet, B.State.of(held.id))
        N.hand(held.id, words=_said(held, by, a.say) if a.say else "", renew=shifts, changed={cell: now[cell] for cell in (*before, *([MAKES] if a.maker else [])) if cell not in UNSEEN}, moved=bool(moved), once={cell: [old, now[cell]] for cell, old in before.items()} if a.once else {})
        B.write(sheet, _speaker(held, by), f"{'이번만 ' if a.once else ''}{what or '그대로다'}")
    if sheet.tree != held.tree:
        tree_cleared(held)
    if moved:
        _room_on(sheet.conv, sheet.room)
    woke = "" if held.id == B.HUB else WOKE if a.say or B.State.of(held.id).asks else STILL
    return {**_told(sheet, cannot), "next": MOVED.format(once=ONCE if a.once else "", woke=woke, cannot=TELL_CANNOT if cannot else "") + (PASSES if shifts else "")}


def follow_app() -> list[str]:
    """켠 사람이 쓰는 AI 를 바꾼 뒤 — 그것을 따르는 파견을 새 대화로 넘긴다. 정해 둔 모델과 노력 정도는 앞 앱의 이름이라 비우고, 비운 파견의 이름을 낸다."""
    follows = [x for x in B.every() if x.app == AS_OWNER and x.state != BACK]
    with B.writing():
        emptied = [B.write(replace(x, model="", effort=""), MINE, "쓰는 AI 가 바뀌어 모델과 노력 정도를 비웠다").name for x in follows if x.model or x.effort]
    for sheet in follows:
        N.hand(sheet.id, renew=True)
    return emptied


# ── 전하기 · 거두기 · 보기 ──────────────────────────────────────────────────────

def _tell(a: argparse.Namespace, by: str) -> dict:
    sheet = _the(a.name, by)
    if sheet.state != WORKING:
        raise Bad(f"「{sheet.name}」은 쉬고 있다 — change 로 「상태={WORKING}」 을 먼저 준다")
    N.hand(sheet.id, words=_said(sheet, by, a.words))
    return {"next": TOLD}


def _close(a: argparse.Namespace, by: str) -> dict:
    waits = [x["conv"] for x in B.State.of(B.HUB).asks if x.get("conv") and a.name.removesuffix("방").strip() in (x["conv"], S.called_room(x["conv"]).removesuffix("방").strip())]
    if waits and not by:
        N.hand(B.HUB, passed_over=waits[0])
        return {"next": LEFT}
    sheet = _the(a.name, by)
    if not B.State.of(sheet.id).asks:
        raise Bad(f"「{sheet.name}」이 여쭤 둔 것이 없다")
    N.hand(sheet.id, refused=True)
    return {"next": CLOSED}


def _renew(a: argparse.Namespace, by: str) -> dict:
    sheet = _the(a.name, by)
    if not B.State.of(sheet.id).session:
        raise Bad(f"「{sheet.name}」은 아직 연 대화가 없다 — 다음 말이 새 대화다")
    N.hand(sheet.id, renew=True)
    return {"next": PASSES.removeprefix(". ")}


def _recall(a: argparse.Namespace, _by: str) -> dict:
    sheet = _the(a.name)
    if sheet.id == B.HUB:
        raise Bad("켠 사람과의 1:1 채팅은 거두지 않는다 — 끄려면 `teams_ai.py off` 다")
    N.hand(sheet.id, stop=True)
    end = time.monotonic() + STOP_S
    while B.State.of(sheet.id).running and time.monotonic() < end:
        time.sleep(0.5)
    with B.writing():
        kept = cleared(sheet)
        B.back(B.one(sheet.id), MINE, kept)
    face = STANDS.format(name=sheet.name) if face_name(sheet.bot) and sheet.bot and not any(x.bot == sheet.bot and x.state != BACK for x in B.every()) else ""
    return {"id": sheet.id, **({"kept": kept} if kept else {}), "next": ". ".join(filter(None, ("거뒀다", E.said(sheet), KEPT if kept else "", face)))}


def _show(a: argparse.Namespace, by: str) -> dict:
    sheet = _the(a.name, by)
    return {"sheet": str(B.folder(sheet.id) / B.SHEET), "text": (B.folder(sheet.id) / B.SHEET).read_text(encoding="utf-8"), "ran": _ran(sheet)}


def _ran(sheet: Sheet) -> dict[str, str] | str:
    state = B.State.of(sheet.id)
    tool = W.TOOLS.get(state.app)
    got = last_ran(tool.record(state.session), tool.ran) if tool and state.session else None
    return {"앱": state.app, "모델": got[0], "노력 정도": got[1]} if got else NOT_RUN


def listed() -> list[dict]:
    got = []
    for x in B.every():
        if x.state == BACK:
            continue
        state, cells = B.State.of(x.id), shown(x)
        rest = {"여쭌 것": [ask["text"] or S.called_room(ask["conv"]) for ask in state.asks], "안 합친 고침": _left(x)}
        got.append({"id": x.id, **{k: cells[k] for k in B.PAGE_CELLS if cells[k] != NOTHING}, "지금 답하는 중": state.running, **{k: v for k, v in rest.items() if v}})
    return got


def _left(sheet: Sheet) -> str:
    try:
        return unmerged(sheet)
    except NoPlace as e:                     # 저장소를 옮기거나 지우셨다 — 그 파견만 못 본다
        return str(e)


def _list(_a: argparse.Namespace, _by: str) -> dict:
    broken = B.broken()
    return {"page": str(B.folder(B.PAGE)), "dispatches": listed(), **({"broken": broken} if broken else {})}


def _roles_in() -> dict[str, dict[str, str]]:
    return tomllib.loads(ROLES.read_text(encoding="utf-8"))


def _role(name: str) -> dict[str, str]:
    roles = _roles_in()
    if name and name not in roles:
        raise Bad(f"「{name}」이라는 역할 틀은 없다 — 있는 것: {SEP.join(roles)}")
    return dict(roles.get(name, {}))


def _roles(_a: argparse.Namespace, _by: str) -> dict:
    return {"roles": _roles_in(), "weights": WEIGHTS, "skills": menu().splitlines(), "next": "맞는 틀이 없으면 --as 없이 「하는 일=…」 로 바로 적는다"}

