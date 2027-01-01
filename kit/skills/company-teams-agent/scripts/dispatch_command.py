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
from typing import NamedTuple

import agent_doorway as EN
import agent_settings as S
import dispatch_app as W
import dispatch_book as B
import dispatch_helpers as L
import dispatch_leave as E
import dispatch_note as N
import dispatch_rooms as F
import dispatch_shift as H
import dispatch_terms as T
import teams_rooms as R
from agent_home import registered
from agent_intro import owner_name
from agent_run import Failed
from dispatch_carries import carries
from dispatch_carry import carried
from dispatch_hub import settle
from dispatch_model import last_ran
from dispatch_place import NoPlace, may_leave, ready, recalled, tree_cleared, unmerged_or_why
from dispatch_present import Here, look
from dispatch_roster import present, seen, tied
from dispatch_sheet import AS_OWNER, BACK, CALLED, CELLS, HEARS_ALL, LISTENS, MAKES, MINE, NOTHING, OFFERED, OPEN, OTHERS, PICKED, RETIRES, SEP, SHIFTS, ELSEWHERE, UNSEEN, WEIGHTS, WORKING, Bad, Sheet, differs, shown, weighed, whose, with_cells
from dispatch_turn import BY, WHO
from dispatch_words import ASK, plan
from skill_kinds import menu
from teams_body import called_name
from teams_bot import face_name
from teams_shelf import shelf

ROLES = pathlib.Path(__file__).resolve().parents[1] / "roles.toml"
HERE_WORDS = ("여기", "나", R.SELF_CHAT)
FIELD = f"파견 명령은 켠 사람과의 1:1 채팅에서만 돈다 — 필요한 것은 [{ASK}] 으로 여쭌다"
NO_ONE = "누구의 말로 도는 차례인지 몰라 파견을 안 고쳤다. 다음: 무엇을 하려 했는지 켠 사람께 여쭙고, 답이 온 차례에 다시 부른다"
NOT_MAKER = "이 말을 한 제작자의 파견이 아니다 — 켠 사람께 여쭌다"
NO_SUCH = "「{name}」이라는 파견은 없다 — 있는 것: {names}"
MANY = "「{name}」이 여럿이다. 방까지 대어 짚는다 — {names}"
NOT_ON = "에이전트가 아직 꺼져 있다 — `teams_ai.py on` 으로 먼저 켠다"
NOT_REGISTERED = "에이전트가 이름과 아이콘을 아직 등록하지 않아 멈춰 있다 — `teams_ai.py face` 로 먼저 등록한다"
FULL = "맡긴 대화가 {n}개라 새로 못 맡긴다.\n{rows}"
SAME = "「{room}」에는 「{name}」이 이미 있다 — 바꾸려면 change, 새로 보내려면 recall 을 먼저 한다"
THEIRS = "「{name}」은 {who}의 에이전트가 쓰는 이름이다 — 다른 이름을 댄다"
FIRST_CALLED = f". 먼저 와 있는 에이전트(already_here)와 같은 말에 함께 답하지 않게 「{CALLED}」 으로 보냈다 — 그렇다고 알리고, 바꾸라고 하셨거나 하시면 change 로 「{LISTENS}={{listens}}」 을 바로 준다"
SAME_MAKER = "「{room}」에 「{name}」 님이 여럿이다. 어느 분인지 여쭙고, 그 줄의 인자를 그대로 댄다.\n{rows}"
MAKER_ROW, MAKER_UNKNOWN = "- {name}: `--maker {id}`", "- {name}: 말한 적이 없어 아직 제작자로 못 정한다"
NO_MAKER = "「{room}」에서 「{name}」 님을 한 분으로 못 가렸다 — 그 방에서 말한 적이 있는 분의 온 이름을 댄다: {people}"
LOOK_LATER = ". 다른 분의 에이전트가 그 방에 와 있는지는 못 봤다 — others_unseen 을 전한다. 허락 창은 이 PC 에 뜨니 앞에 계실 때 띄운다"
NO_LIST = ". 그 방의 명단을 다 못 봐 「{names}」 의 줄을 계정에 못 묶었다 — 나가도 그 줄이 남는다고 알린다"
GROUP = ". 「{name}」 줄에 지금 드는 분은 {people} — 회사 주소록과 방의 명단을 견준 것이다. 그대로 알린다"
NOBODY_IN = "아무도 없다"
PLANNED = "아직 안 보냈다. plan 을 줄이지 말고 그대로 보이고 답을 기다린다. 답이 오면 말씀대로 고쳐 --agreed 를 더해 다시 부른다 — 누구에게 무엇을 해 줄지까지 이미 정해 시키셨거나 여쭙지 말고 보내라고 하셨으면 지금 바로 그렇게 부른다"
SENT = "보냈다. 누구를 어디에 무슨 조건으로 보냈는지 두 줄 안으로 알린다{cannot}. 그 방에서 {how} 답하고, 켠 사람이 이어 하는 말은 다른 분이 말하기 전까지 부르지 않아도 듣는다"
HOW = {"누구나": "누가 적어도", "자유대화": "이야기를 듣다가 할 말이 있으면", "켠 사람만": "켠 사람이 「!{name}」으로 부르면", "부를 때만": "「!{name}」으로 부르거나 그 글에 답장하면"}
HANDED = "맡겼다. 마쳐도 남으니 이어질 일은 tell 로 잇는다. 결과와 여쭐 것은 1:1 채팅의 대화로 온다{cannot}"
OFFERS = "이 조건을 프로그램이 그 방에 올려 승인을 여쭌다. 허락하기 전에는 아무 일도 안 하고, 켠 사람의 답은 이 대화로 온다{cannot}"
ONLY_MINE = f"「{{name}}」은 {MINE}의 승인을 기다린다 — 그 전에는 {MINE}만 고친다"
NOT_YET = f"「{{name}}」은 그 방에서 {MINE}의 승인을 기다려 아직 말을 못 받는다. 맡길 일이면 change 로 「하는 일」 에 더한다 — 고친 조건으로 다시 여쭌다"
REREADS = "하던 대화의 도구 · 폴더 · 일하는 자리가 바뀌어, 다음 차례에 앱이 앞말을 처음부터 다시 읽는다 — 긴 대화일수록 사용량이 더 든다{back}"
BACK_TOO = ". 「이번만」이라 되돌아갈 때 한 번 더 그럴 수 있다"
TELL_REREADS = ". `rereads` 도 함께 알린다"
TELL_CANNOT = ". `cannot` 은 하나도 빼지 않고 그대로 전한다"
MOVED = "다음 차례부터 이대로 한다{once}{woke}{cannot}"
ONCE, WOKE, STILL = " — 그 한 차례가 끝나면 저절로 되돌아간다. 그 차례가 여쭌 것이 있으면 답을 받아 마칠 때까지 열어 둔다", ". 바로 이어서 한다", ". 지금 이어서 하게 하려면 tell 로 말을 건넨다"
TOLD, TOLD_ON, CLOSED = "전했다. 답은 그 방에 선다", "전했다{after}. 결과는 1:1 채팅의 대화로 온다", "안 된다고 전했다. 그것 없이 할 수 있는 데까지 한다"
AFTER = " — 하던 일을 마친 뒤에 시작한다"
NOT_RUN = "이 대화의 기록에 모델과 노력 정도가 아직 없다 — 말을 한 번 주고받은 뒤에 다시 본다"
KEPT = "안 합친 고침이 `kept` 에 남아 있다. 합칠지 버릴지 여쭙는다 — 합치기와 push 는 켠 사람의 「네」 뒤에 여기서 한다"
PASSES = ". 하던 대화는 이번 차례가 끝나면 이어받을 글을 써 두고 끝나고, 다음 말부터 새 대화가 한다"
MEANWHILE = "고치는 사이에 이 파견서가 바뀌어 안 고쳤다 — 같은 명령을 다시 부른다"
ONLY_THESE = f"다 열린 파견이라 「읽을 폴더」 만으로는 못 좁힌다. 그 폴더만 보게 하라고 하셨으면 `--weight \"{PICKED}\"` 를 함께 대고, 거기서 찾아보라는 뜻이면 「하는 일」 에 그 경로를 적는다"
ALL_THESE = f"다 열려면 `--weight \"{OPEN}\"` 를 댄다"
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
            one.add_argument("--room", default="", help=f"방 이름이나 열쇠. 「여기」 는 켠 사람과의 1:1 채팅 — 오래 걸리는 일을 따로 맡길 때다. 마쳐도 남고 {B.HELPERS_MOST}개까지다")
            one.add_argument("--person", default="", help="그분과의 1:1 채팅 — 이름. 이름이 같은 분이 있으면 답이 댄 열쇠")
            one.add_argument("--mail", default="", help="그분과 1:1 채팅을 한 적이 없을 때 새로 열 회사 메일")
            one.add_argument("--say", default="", help="이 조건으로 바로 할 일이나 덧붙일 말 — 안 대면 보낸 파견은 말이 올 때까지 기다리고, 여쭌 것이 있던 파견은 그 일을 잇는다")
            one.add_argument("--maker", default="", help="켠 사람 말고도 조건을 바꾸게 할 분 — 그 방에 있는 분의 이름. 이름이 같은 분이 있으면 답이 댄 열쇠")
        return one
    send = named("send", "방에 에이전트를 보낸다", True)
    send.add_argument("--as", dest="role", default="", help="역할 틀(roles) — 댄 칸이 틀을 이긴다")
    weight = f"{SEP.join(f'{k}({v})' for k, v in WEIGHTS.items())}. 이름과 역할 틀은 권한을 안 바꾼다"
    send.add_argument("--weight", choices=WEIGHTS, help=f"{weight}. 안 대면 「여기」 에 맡긴 것은 {OPEN}, 다른 방은 {ELSEWHERE}다. {PICKED}은 켠 사람이 기능을 빼거나 정한 자료만 보게 하라고 하셨을 때 댄다")
    send.add_argument("--agreed", action="store_true", help="켠 사람이 누구에게 무엇을 해 주는지를 보고 그러라고 하셨다 — 없으면 안 보내고 보일 글(plan)을 낸다")
    send.add_argument("--plain", action="store_true", help="켠 사람이 정해 둔 소환 · 퇴장의 대사와 그림 없이 들고 난다 — 이번에는 빼라고 하셨을 때")
    change = named("change", "조건을 바꾼다 — 권한을 더하고 빼는 것도 이것이다", True)
    change.add_argument("--weight", choices=WEIGHTS, help=f"{weight}. {PICKED}으로 바꾸면 남길 스킬 · 폴더를 칸으로 함께 댄다")
    change.add_argument("--once", action="store_true", help="다음 한 차례만 — 끝나면 저절로 되돌아간다(여쭌 것이 남았으면 그것이 닫힐 때)")
    named("tell", "말을 전하거나 일을 시킨다 — 앞으로 늘 지킬 것은 change 로 칸에 적는다. 전한 말은 새 대화가 되면 잊힌다").add_argument("words")
    named("close", "여쭌 것을 안 된다고 한다")
    named("renew", "새 대화로 넘긴다 — 하던 대화가 이어받을 글을 써 두고 끝난다. 앱이나 모델을 바꾸면 저절로 이렇게 된다")
    named("recall", "거둔다 — 도는 일은 끊는다")
    named("show", "파견서 한 장을 통째로 보고, 마지막 차례가 실제로 돈 앱 · 모델 · 노력 정도(ran)를 본다")
    sub.add_parser("list", help="어느 방에 누가 무슨 조건으로 가 있고, 지금 무엇을 언제부터 하고, 무엇을 여쭙고 있나")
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


def _people(sheet: Sheet) -> tuple[dict[str, str], dict[str, str]]:
    """(그 방 사람의 계정 → 온 이름, 말한 적이 없어 계정을 모르는 분들) — 온 이름까지 같은 두 분이 하나로 안 합쳐지게 계정으로 든다."""
    cache = shelf.read()
    known = R.ids_in(sheet.conv, cache.messages, cache.rooms)
    ids = {id: full for full, id in known.items()} | {m.by: m.sender for m in cache.messages if m.conv == sheet.conv and m.by and m.sender}
    room = cache.rooms.get(sheet.conv)
    unknown = {x: x for x in (F.people_of(room) if room else ()) if x not in known}
    return ids, unknown


def _made_by(sheet: Sheet, name: str) -> Sheet:
    if name == MINE:
        return replace(sheet, maker=MINE, maker_id="")
    ids, unknown = _people(sheet)
    here = {**ids, **unknown}
    got = F.named(here, name if name in (*here, *here.values()) else called_name(name).removesuffix("씨"))
    if len(got) > 1:
        raise R.Refused(SAME_MAKER.format(room=sheet.room, name=called_name(name), rows="\n".join((MAKER_ROW if id in ids else MAKER_UNKNOWN).format(name=full, id=id) for id, full in got.items())))
    if not got or got.keys() & unknown.keys():
        raise R.Refused(NO_MAKER.format(room=sheet.room, name=name, people=SEP.join(map(called_name, ids.values())) or "없다"))
    (id, full), = got.items()
    return replace(sheet, maker=called_name(full), maker_id=id)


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


def _may_stand(sheet: Sheet) -> None:
    """한 방에 같은 이름이 둘 서면 부를 때 함께 답한다. 맡긴 대화는 마쳐도 남아 수를 둔다 — 무엇을 거둘지는 부른 대화가 정한다."""
    others = [x for x in B.every() if x.id != sheet.id and x.state != BACK]
    helpers = [x for x in others if B.helps(x) and not x.boss]
    if B.helps(sheet) and len(helpers) >= B.HELPERS_MOST:
        raise Bad(FULL.format(n=len(helpers), rows="\n".join(f"- 「{x.name}」 " + SEP.join(f"{k}: {v}" for k, v in L.facts(x).items()) for x in helpers)))
    if any(x.name == sheet.name and x.conv == sheet.conv for x in others):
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
    asks_first = not (a.agreed or a.room in HERE_WORDS)
    conv, room = ("", F.ONE_TO_ONE.format(who=a.person)) if asks_first and a.mail else _room_opened(a)      # 새 1:1 채팅은 그러라고 하신 뒤에 연다
    if sheet.name != S.alias_of(conv) and (who := S.namesake(sheet.name, conv)):
        raise Bad(THEIRS.format(name=sheet.name, who=who))
    sheet = _as_asked(replace(sheet, room=room, conv=conv), a)
    if B.helps(sheet):
        sheet = replace(sheet, until="")       # 마쳐도 남는다 — 역할 틀의 「끝나는 때」 는 다른 방에 보낸 파견의 것이다
    _may_stand(sheet)
    here = Here([], [], False, "") if B.helps(sheet) else look(sheet)
    sheet, loose, here = tied(sheet, (), here) if sheet.conv != R.SELF_CHAT else (sheet, [], here)      # 1:1 채팅에는 켠 사람뿐이다
    asked, after = sheet.listens, _loose(loose) + (LOOK_LATER if here.unseen else "")
    if here.clash and asked in HEARS_ALL:      # 처음 들어갈 때만 이렇게 한다 — 그 뒤에는 켠 사람의 말대로 바꾼다
        sheet = replace(sheet, listens=CALLED)
    if asks_first and sheet.state != OFFERED:                 # 「승인 기다림」 은 그 방에서 여쭙는다
        return {"plan": plan(sheet, owner_name() or MINE, *carries(sheet), present(sheet, here.people or {}, here.names, bool(here.unseen), here.homes), _cue(sheet, a, EN.COMES), _cue(sheet, a, EN.GOES)), **_met(here), "next": PLANNED + after}
    sheet, cannot = _fits(replace(_made_by(sheet, a.maker) if a.maker else sheet, id=B.fresh(sheet.name)))      # 큰 저장소를 꺼내는 데 몇 분이 걸린다 — 그동안 파견서들을 잠그지 않는다
    with B.writing():
        _may_stand(sheet)
        with B.edit(sheet.id) as state:
            state.since = int(time.time() * 1000)
            seen(state, here)
            state.enters, state.plain = sheet.state != OFFERED and bool(_cue(sheet, a, EN.COMES)), a.plain      # 소환하신 방에는 소환하실 때 이미 올렸다
        if a.say:
            N.hand(sheet.id, words=a.say)
        B.write(sheet, MINE, "보냈다")
    _room_on(conv)
    told = OFFERS if sheet.state == OFFERED else HANDED if B.helps(sheet) else SENT
    return {**_told(sheet, cannot), **_met(here), "next": told.format(cannot=TELL_CANNOT if cannot else "", how=HOW[sheet.listens].format(name=sheet.name)) + (FIRST_CALLED.format(listens=asked) if sheet.listens != asked else "") + after}


def _cue(sheet: Sheet, a: argparse.Namespace, at: str) -> str:
    """그 방에 들고 나며 올릴 것의 말 — 없으면 ""."""
    return "" if a.plain or sheet.rehearsal or sheet.conv == R.SELF_CHAT else EN.told(EN.of(sheet.name, sheet.bot, sheet.conv, at))


def _loose(names: list[str]) -> str:
    return NO_LIST.format(names=SEP.join(names)) if names else ""


def _grouped(sheet: Sheet, held: Sheet, here: Here) -> str:
    """새로 적은 조직 줄에 누가 드나 — 켠 사람이 생각하신 분들인지 보시게 한다."""
    return "".join(GROUP.format(name=who, people=SEP.join(names) or NOBODY_IN) for who, names in present(sheet, here.people or {}, here.names, False, here.homes).groups.items() if who not in map(whose, held.others) and names is not None)


def _met(here: Here) -> dict:
    return {**({"already_here": here.rows} if here.rows else {}), **({"others_unseen": here.unseen} if here.unseen else {})}


def _as_asked(sheet: Sheet, a: argparse.Namespace) -> Sheet:
    """자리의 기본 권한 → 역할 틀 → 댄 칸의 차례로 덮는다."""
    role, said = _role(a.role), {x.partition("=")[0].strip() for x in a.cells}
    face = next((x.bot for x in B.every() if x.name == sheet.name and x.bot), "")      # 등록해 둔 이름이면 그 얼굴로 말한다
    return _picked(replace(weighed(sheet, a.weight) if a.weight else B.based(sheet), bot=face), [*(f"{k}={v}" for k, v in role.items() if k not in said), *a.cells])


def _picked(sheet: Sheet, cells: list[str]) -> Sheet:
    """폴더 칸 하나로 무게까지 바뀌면 나머지 칸이 앞 무게로 남는다 — 무게는 무게로 바꾸게 한다."""
    now = with_cells(sheet, cells)[0]
    if now.fenced != sheet.fenced:
        raise Bad(ONLY_THESE if now.fenced else ALL_THESE)
    return now


def _room_on(conv: str) -> None:
    """파견이 서는 방은 켜 둔다 — 안 켠 방의 글은 지켜보는 손이 안 듣는다."""
    if S.room_of(S.config(), conv) is None:
        S.turn_on(conv, S.alias_of(conv))


def _told(sheet: Sheet, cannot: list[str]) -> dict:
    return {"id": sheet.id, "sheet": str(B.folder(sheet.id) / B.SHEET), "cells": {k: v for k, v in shown(sheet).items() if v not in (NOTHING, AS_OWNER)}, **({"cannot": cannot} if cannot else {})}


class Changed(NamedTuple):
    held: Sheet
    sheet: Sheet
    before: dict[str, str]    # 바뀐 칸 → 앞의 글
    cannot: list[str]
    moved: bool


def _change(a: argparse.Namespace, by: str) -> dict:
    got = _as_changed(_changeable(a, by), a)
    shows, loose = got.sheet.state == OFFERED or got.moved, ""      # 고친 조건을 다시 여쭐 글에 지금 와 있는 이가 선다
    if shows or OTHERS in got.before and got.sheet.conv != R.SELF_CHAT:
        here = look(got.sheet, asks=shows)
        sheet, names, here = tied(got.sheet, got.held.others, here)
        got, loose = got._replace(sheet=sheet), _loose(names) + _grouped(sheet, got.held, here)
        if not shows and here.people is not None:
            with B.edit(got.held.id) as state:
                state.homes |= here.homes      # 조직 줄에 누가 드는지 다음 차례가 바로 안다. 드나든 이는 지켜보는 손이 견주어 알리니 명단은 안 바꾼다
    if shows:
        with B.edit(got.held.id) as state:
            if got.moved:                        # 못 본 쪽에 남는 앞의 명단은 앞 방의 것이다
                state.people, state.first, state.homes = {}, [], {}
            seen(state, here)
    costs = not got.moved and T.rereads(got.held, got.sheet, B.State.of(got.held.id))
    shifts = _written(got, a, by)
    costs = costs and not shifts                 # 새 대화로 넘기면 앞말을 다시 읽지 않는다
    if got.moved or got.sheet.tree != got.held.tree:
        L.dismissed(got.held.id)                 # 앞 방과 앞 폴더의 일을 새 자리에 안 가져간다
    if got.sheet.tree != got.held.tree:
        tree_cleared(got.held)
    if got.moved:
        _room_on(got.sheet.conv)
    return {**_told(got.sheet, got.cannot), **({"rereads": REREADS.format(back=BACK_TOO if a.once else "")} if costs else {}),
            "next": _next_of(got, a.once, shifts, bool(a.say or B.State.of(got.held.id).asks)) + loose + (TELL_REREADS if costs else "")}


def _changeable(a: argparse.Namespace, by: str) -> Sheet:
    """고칠 파견서 — 고칠 것을 안 댔거나 이 사람이 못 고치는 것이면 거절한다."""
    moved = a.room or a.person
    if not (a.cells or a.maker or a.weight or moved):
        raise Bad(CELL_HELP)
    if a.once and (a.maker or moved):
        raise Bad("한 번만 고칠 수 있는 것은 칸뿐이다")
    held = _the(a.name, by)
    if by and held.state == OFFERED:
        raise R.Refused(ONLY_MINE.format(name=held.name))
    if held.id == B.HUB and (moved or a.weight):
        raise Bad("켠 사람과의 1:1 채팅은 옮기거나 좁히지 않는다")
    return B.one(held.boss) if held.boss and not a.once else held      # 방에서 맡은 대화의 조건은 맡긴 파견의 사본이다 — 원본을 고쳐야 다음 일에도 선다


def _as_changed(held: Sheet, a: argparse.Namespace) -> Changed:
    """댄 대로 고친 것 — 아직 안 적는다. 큰 저장소를 꺼내는 데 몇 분이 걸려 파견서들을 잠그기 전에 부른다."""
    sheet = _picked(B.reweighed(held, a.weight) if a.weight else held, a.cells)
    cells = differs(held, sheet)
    if a.once and {*SHIFTS} & set(cells):
        raise Bad(NOT_ONCE)
    may_leave(held, sheet)
    if moved := bool(a.room or a.person):
        sheet = replace(sheet, **dict(zip(("conv", "room"), _room_opened(a))))
        if ELSEWHERE == PICKED and not a.weight and B.helps(held) and not B.helps(sheet):      # 1:1 채팅에서 연 것을 다른 분이 있는 방에 안 가져간다
            sheet = _picked(B.reweighed(sheet, PICKED), a.cells)
            cells = differs(held, sheet)
    sheet, cannot = _fits(_made_by(sheet, a.maker) if a.maker else sheet)
    return Changed(held, sheet, {cell: was for cell, was in differs(held, sheet).items() if cell in cells}, cannot, moved)


def _shift(cell: str, old: str, now: str) -> str:
    """바뀐 기록 한 조각 — 여러 줄인 칸은 달라진 줄만 적는다."""
    return f"{cell} → {SEP.join(x for x in now.splitlines() if x not in old.splitlines()) or '줄을 뺐다'}"


def _written(got: Changed, a: argparse.Namespace, by: str) -> bool:
    """파견서를 고치고 지켜보는 손에 쪽지를 건넨다 — 새 대화로 넘기게 되면 참."""
    held, sheet = got.held, got.sheet
    with B.writing():
        if B.one(held.id) != held:
            raise Bad(MEANWHILE)
        if (sheet.name, sheet.conv) != (held.name, held.conv):
            _may_stand(sheet)
        now = shown(sheet)
        what = SEP.join(filter(None, (*(_shift(cell, old, now[cell]) for cell, old in got.before.items()), f"방 → {sheet.room}" if got.moved else "", f"제작자 → {sheet.maker}" if a.maker else "")))
        shifts = H.due(sheet, B.State.of(held.id))
        N.hand(held.id, words=_said(held, by, a.say) if a.say else "", renew=shifts, changed={cell: now[cell] for cell in (*got.before, *([MAKES] if a.maker else [])) if cell not in UNSEEN}, moved=got.moved, once={cell: [old, now[cell]] for cell, old in got.before.items()} if a.once else {})
        B.write(sheet, _speaker(held, by), f"{'이번만 ' if a.once else ''}{what or '그대로다'}")
        if not (a.once or got.moved):
            L.follow(sheet)
    return shifts


def _next_of(got: Changed, once: bool, shifts: bool, goes_on: bool) -> str:
    """``goes_on`` 은 건넨 말이나 열린 여쭘이 있어 바로 이어서 하는가."""
    cannot = TELL_CANNOT if got.cannot else ""
    if got.sheet.state == OFFERED:
        return OFFERS.format(cannot=cannot)
    woke = "" if got.held.id == B.HUB else WOKE if goes_on else STILL
    return MOVED.format(once=ONCE if once else "", woke=woke, cannot=cannot) + (PASSES if shifts else "")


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
    if sheet.state == OFFERED:
        raise Bad(NOT_YET.format(name=sheet.name))
    if sheet.state != WORKING:
        raise Bad(f"「{sheet.name}」의 상태는 「{sheet.state}」 이다 — change 로 「상태={WORKING}」 을 먼저 준다")
    state = B.State.of(sheet.id)
    N.hand(sheet.id, words=_said(sheet, by, a.words))
    return {"next": TOLD_ON.format(after=AFTER if state.running or state.waits else "") if B.helps(sheet) and not sheet.boss else TOLD}


def _close(a: argparse.Namespace, by: str) -> dict:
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
    end = time.monotonic() + L.STOP_S
    while B.State.of(sheet.id).running and time.monotonic() < end:
        time.sleep(0.5)
    L.dismissed(sheet.id)
    kept = recalled(sheet, MINE)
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


def listed(sheets: list[Sheet]) -> list[dict]:
    """맡긴 대화의 줄에는 「상태」 를 뺀다 — 일이 없어도 「일하는 중」 이라 「지금」 과 엇갈려 읽힌다. 1:1 채팅에는 다른 분이 없어 그 칸들도 뺀다."""
    got = []
    for x in sheets:
        if x.state == BACK:
            continue
        state, helps, cells = B.State.of(x.id), B.helps(x), shown(x)
        rest = {RETIRES: "" if x.retires else cells[RETIRES], "여쭌 것": [ask["text"] for ask in state.asks], "안 합친 고침": unmerged_or_why(x)}
        got.append({"id": x.id, **{k: cells[k] for k in B.PAGE_CELLS if cells[k] != NOTHING and not (helps and k in ("상태", OTHERS, LISTENS))}, **(L.facts(x) if helps else {"지금": L.now(x, state)}), **{k: v for k, v in rest.items() if v}})
    return got


def _list(_a: argparse.Namespace, _by: str) -> dict:
    sheets, broken = B.every_and_broken()
    return {"page": str(B.folder(B.PAGE)), "dispatches": listed(sheets), **({"broken": broken} if broken else {})}


def _roles_in() -> dict[str, dict[str, str]]:
    return tomllib.loads(ROLES.read_text(encoding="utf-8"))


def _role(name: str) -> dict[str, str]:
    roles = _roles_in()
    if name and name not in roles:
        raise Bad(f"「{name}」이라는 역할 틀은 없다 — 있는 것: {SEP.join(roles)}")
    return dict(roles.get(name, {}))


def _roles(_a: argparse.Namespace, _by: str) -> dict:
    return {"roles": _roles_in(), "weights": WEIGHTS, "skills": menu().splitlines(), "next": "틀은 맡을 일만 정한다 — 그 일에 드는 스킬 · 폴더 · 도구는 칸으로 댄다. 맞는 틀이 없으면 --as 없이 「하는 일=…」 로 바로 적는다"}

