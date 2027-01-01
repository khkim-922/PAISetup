"""에이전트의 아이콘과, 방에 들고 날 때의 대사 · 그림을 정하고, 이름과 아이콘을 회사 Teams 에 등록하고 · 맞추고 · 걷는 명령을 받아 다음 걸음을 낸다. 등록하는 일은 ``agent_face`` 가 한다.

부르는 꼴 — ``teams_ai.py`` 의 ``icon`` · ``entrance`` · ``farewell`` · ``face`` 걸음이다::

    fill(sub)                                  # 하위 명령 넷과 도움말을 단다
    out = cmd_icon(args) · cmd_entrance(args) · cmd_farewell(args) · cmd_face(args)      # 사람에게 전할 사실과 ``next``. 못 하면 까닭을 든 ``teams_rooms.Refused``
    not_yet() · parked()                       # 켜 두었는데 아직 못 듣는 까닭이자 다음 걸음 — 등록까지 마쳤으면 "" · 그것을 명령의 답에 넣을 ``left`` 칸
"""

from __future__ import annotations

import argparse
import pathlib
import uuid
from dataclasses import replace

import agent_doorway as EN
import agent_face as F
import agent_home as H
import agent_icon as I
import agent_section as L
import agent_send as D
import agent_settings as S
import agent_wake as V
import agent_watch as W
import dispatch_book as B
import teams_graph as G
import teams_rooms as R
from dispatch_sheet import BACK, MINE, Sheet
from teams_folder import of_bot

DRAW = "「{name}」에 어울리는 아이콘을 agent-face.md 의 「아이콘을 그린다」대로 지금 그려 icon 으로 만들고 사람에게 보인 뒤, 같은 글의 「등록한다」로 잇는다 — 등록해야 에이전트가 제 이름으로 말한다"
LEFT = "이름과 아이콘을 회사 Teams 에 등록해야 듣기 시작한다. agent-face.md 의 「{step}」부터 그대로 잇는다"
STEPS = ("아이콘을 그린다", "이름과 아이콘을 등록한다")      # agent-face.md 의 제목
NOW_SPEAKS = ("이제 에이전트가 제 이름과 아이콘으로 말한다 — 처음 말하는 방에는 스스로 들어가고(방 사람에게 알림이 선다), 그 첫 답은 몇 분 늦다. 못 들어간 방에는 켠 분 이름으로 대신 말하지 않고 까닭을 켠 분께 알린다. "
              "켠 분께 여쭙고 알리는 말은 에이전트와의 1:1 채팅에 선다. home 이 참이면 에이전트가 그 채팅에 먼저 인사한다. 거짓이면 아직 안 열린 것이고, 에이전트가 이어서 열어 본다")
ALLOW = ("회사 계정의 허락({what})을 지금 한 번에 받는다 — 창이 한 번 뜨고 회사가 하나라도 막으면 하나씩 다시 뜬다고 알린 뒤 바로 스킬 company-teams 의 login --for all 을 부른다(도구 시한 10 분). "
         "받아 두면 밖에서 시키시는 중에 PC 앞으로 오실 일이 없다")
CHAT_S = 20                 # 막 깐 앱의 1:1 채팅이 서기를 기다리는 끝
NOT_NEW = "까닭을 그대로 전한다. face 를 다시 부르면 깔린 판부터 읽고 옛 판일 때만 다시 올린다. 두 번 같은 까닭이면 더 부르지 않는다"
OLD_ROOMS = ("old_rooms 의 방에는 옛 이름 · 아이콘 · 카드가 아직 서 있다 — 새것으로 바꾸려면 에이전트가 그 방에서 나갔다 들어오고 방 사람 모두에게 알림이 간다고 "
             "여쭙고, 하라고 하시면 face --refit 을 부른다(고른 방만이면 --room 을 붙인다). 여쭙기 전에는 부르지 않는다")


def fill(sub: argparse._SubParsersAction) -> None:
    icon = sub.add_parser("icon", help="에이전트의 아이콘을 만든다 — 모델이 그린 SVG 를 Teams 가 받는 그림 둘로 뽑는다")
    icon.add_argument("svg", type=pathlib.Path, help="그린 SVG 파일")
    cues = [sub.add_parser(name, help=f"에이전트가 방{when} 때 올릴 {called} 대사와 {called} 그림을 정한다 — 하나만 주면 다른 것은 그대로다. 아무것도 안 주면 지금 것을 보인다")
            for name, when, called in ((EN.COMES, "에 들어갈", "소환"), (EN.GOES, "에서 나갈", "퇴장"))]
    for cue in cues:
        cue.add_argument("--line", help="켠 사람이 정한 대사 그대로. 빈 글이면 걷는다")
        cue.add_argument("--picture", metavar="<파일>", help=f"{EN.LIMITS}. 어떻게 만들거나 구하나는 자유다. 빈 글이면 걷는다")
    face = sub.add_parser("face", help="에이전트의 이름과 아이콘을 회사 Teams 에 등록하고 고른 방에 붙인다")
    for one in (icon, *cues, face):
        one.add_argument("--agent", dest="bot", default="", help="보낸 에이전트의 이름 — 안 주면 나의 에이전트다")
    face.add_argument("--room", action="append", default=[], help="붙일 방 — rooms 가 낸 room(열쇠). 여럿이면 거듭 준다. 이미 붙인 방은 건너뛴다")
    face.add_argument("--pin", action="store_true", help="등록해 둔 에이전트와의 채팅을 Teams 채팅 목록의 「즐겨찾기」 구역에 넣는다 — 회사 계정의 허락이 없으면 그 창을 띄운다")
    face.add_argument("--refit", action="store_true", help="옛 카드가 선 방(--room 을 주면 그 방만)에서 에이전트를 떼고 곧바로 새 카드로 다시 붙인다 — 방 사람에게 알림이 간다")
    face.add_argument("--off", action="store_true", help="붙인 방에서 떼고 등록한 앱 · 에이전트 · 비밀 키를 걷는다 — 못 뗀 방이 있으면 등록은 둔다")
    face.add_argument("--anyway", action="store_true", help="(--off 와 함께) 못 뗀 방이 있어도 등록을 걷는다")


def not_yet() -> str:
    """켜 두었는데 아직 못 듣는 까닭이자 다음 걸음 — 등록까지 마쳤으면 ""."""
    return "" if H.registered() else LEFT.format(step=STEPS[bool(I.drawn())])


def parked() -> dict:
    """켜 두었는데 등록을 안 해 아무 방에도 말하지 않으면 그 까닭 — 답의 ``left`` 칸이다."""
    return {"left": why} if W.on() and (why := not_yet()) else {}


def _enrolled(name: str) -> tuple[str, str]:
    """(그 에이전트의 id, 이름) — 안 주면 나의 에이전트다."""
    if not name:
        return "", S.named(S.config())
    name = name.lstrip("!@")
    with B.writing():
        sheets = [x for x in B.every() if x.name == name and x.id != B.HUB]
        if not sheets:
            raise R.Refused(f"「{name}」이라는 파견이 없다 — dispatch send 로 먼저 보낸다. 있는 것: {' · '.join(dict.fromkeys(x.name for x in B.every() if x.state != BACK))}")
        return _given_id(sheets), name


def _given_id(sheets: list[Sheet]) -> str:
    """한 이름의 파견서 모두에 에이전트의 id 하나를 적는다 — 처음 등록하는 이름이면 짓는다."""
    bot = next((x.bot for x in sheets if x.bot), "") or uuid.uuid4().hex[:12]
    (G.home() / of_bot(bot, "")).mkdir(parents=True, exist_ok=True)
    for x in sheets:
        if x.bot != bot:
            B.write(replace(x, bot=bot), MINE, "제 이름과 아이콘을 갖는다")
    return bot


def cmd_icon(a: argparse.Namespace) -> dict:
    bot, _ = _enrolled(a.bot)
    icons = I.draw(a.svg, bot)
    stays = "Teams 에 등록한 에이전트의 아이콘은 face 를 다시 부르면 바뀐다" if F.shown(bot) else "Teams 에는 face 로 등록할 때 붙는다"
    return {"ok": True, "color": str(icons.color), "line": str(icons.line), "next": f"color 를 열어 보고 어색하면 고쳐 다시 부른다. 됐으면 사람에게 보인다. {stays}"}


def cmd_entrance(a: argparse.Namespace) -> dict:
    return _cued(a, EN.COMES, "다음에 소환하시거나 방에 보내실 때부터 들어가며 올린다", "정해 둔 것이 없다 — 들어갈 때 따로 올리는 것이 없다")


def cmd_farewell(a: argparse.Namespace) -> dict:
    return _cued(a, EN.GOES, "지금 가 있는 방에서도 다음에 나올 때 올린다", "정해 둔 것이 없다 — 나올 때는 짧은 인사만 한다")


def _cued(a: argparse.Namespace, at: str, when: str, none: str) -> dict:
    bot, _ = _enrolled(a.bot)
    got = EN.keep(bot, at, a.line, a.picture)
    shows = "picture 를 사람에게 보이고 바꿀 데가 있는지 묻는다. " if a.picture else ""
    return {"ok": True, "line": got.line, "picture": str(got.picture or ""), "next": shows + (when if any(got) else none)}


def cmd_face(a: argparse.Namespace) -> dict:
    bot, name = _enrolled(a.bot)
    if a.off:
        return _face_off(bot, a.anyway)
    if a.pin:
        return _face_pinned(bot)
    if not name:
        raise R.Refused("에이전트의 이름이 아직 없다 — 먼저 on 으로 켜고 이름을 정한다")
    icons = I.drawn(bot)
    if not icons:
        raise R.Refused(f"에이전트의 아이콘이 아직 없다 — {DRAW.format(name=name)}. 그 뒤 face 를 다시 부른다")
    convs = [S.looked_up(room)[0] for room in a.room]
    return _face_refitted(bot, icons, convs) if a.refit else _face_made(bot, name, icons, convs)


def _face_off(bot: str, anyway: bool) -> dict:
    left = F.drop(bot, anyway)
    if left and not anyway:
        return {"ok": False, "error": "다 못 떼어 등록을 그대로 두었다 — 등록을 먼저 걷으면 남은 에이전트를 다시 뗄 길이 없다", "face": F.shown(bot), "left": left,
                "next": "left 의 방은 사람이 Teams 의 그 방 참여자에서 에이전트를 빼고(깐 앱이 남았으면 Teams 의 앱에서 제거한다) face --off 를 다시 부른다. 그대로 남겨도 된다고 하시면 --anyway 를 붙인다"}
    with B.writing():
        for x in B.every() if bot else ():
            if x.bot == bot:
                B.write(replace(x, bot=""), MINE, "등록한 이름과 아이콘을 걷었다")
    stops = {} if bot or not W.on() else {"next": "나의 에이전트가 멈췄다. 정해 둔 것과 파견은 그대로이고, face 로 다시 등록하면 이어서 듣는다"}
    return {"ok": True, "face": {}, **({"left": left} if left else {}), **stops}


def _face_pinned(bot: str) -> dict:
    if not F.shown(bot):
        raise R.Refused("아직 등록하지 않은 에이전트다 — face 로 등록하면 채팅 목록의 구역에도 넣는다")
    got = L.put(bot, asked=True)
    return {"ok": bool(got["pinned"]), "link": F.shown(bot)["link"], **got}


def _face_refitted(bot: str, icons: I.Icons, convs: list[str]) -> dict:
    if not F.shown(bot):
        raise R.Refused("아직 등록하지 않은 에이전트다 — face 로 먼저 등록한다")
    got = F.refit(bot, icons, convs)
    return {"ok": not got["not_refitted"] and not got["later"], **got,
            "next": "바꾼 방 · 못 바꾼 방과 까닭을 전한다" + (". later 의 방은 시간이 모자라 안 건드렸다 — face --refit 을 다시 부른다" if got["later"] else "")}


def _face_made(bot: str, name: str, icons: I.Icons, convs: list[str]) -> dict:
    """등록하거나 새 판으로 맞춘다."""
    got = F.make(bot, name, icons, convs)
    H.chat(bot, CHAT_S)
    runs = {"watching": W.started(), "wakes": V.said(V.hang())} if not bot and W.wanted() else {}
    home = {} if bot else {"home": H.home() != R.SELF_CHAT}
    pin, stale, shut = L.put(bot), got.get("not_updated"), H.blocked(bot)
    return {"ok": not stale, **({"error": f"등록은 새 이름 · 아이콘 · 카드로 섰지만 Teams 에 깔린 앱이 새 판이 된 것을 못 봤다 — {stale}"} if stale else {}), "face": got, **home, **runs,
            **({"pinned": pin["pinned"]} if pin else {}), **({"blocked": True} if shut else {}), **parked(), "next": _made_next(got, pin.get("next", ""), shut)}


def _made_next(got: dict, pin: str, shut: bool) -> str:
    """이 판에서 전하고 여쭐 것을 차례로 잇는다 — ``pin`` 은 채팅 목록의 구역이 남긴 걸음이다."""
    allow = ALLOW.format(what=" · ".join(G.CALLED[a] for a in asks)) if (asks := G.never_asked()) else ""
    steps = ["못 붙인 방과 까닭을 전한다" if got.get("not_attached") or got.get("unsure") else "", NOT_NEW if got.get("not_updated") else NOW_SPEAKS, allow, pin,
             OLD_ROOMS if got.get("old_rooms") else "", f"1:1 채팅이 막혀 있다고 그대로 전한다: {D.BLOCKED}" if shut else ""]
    return ". ".join(filter(None, steps))
