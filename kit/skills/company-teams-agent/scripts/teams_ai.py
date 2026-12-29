"""Teams 의 어느 대화에서든 사용자 본인이 ``!<이름> 질문`` 을 치면 사용자의 회사 AI(Copilot 이나 Codex)가 답해, 사용자 이름으로 ``[이름] …`` 을 보낸다 — 켜고 ·
끄고 · 맞추고 · 살피는 명령이다.

부르는 꼴::

    python -X utf8 -I teams_ai.py on --alias <이름> [--style <말투 · 성격>] [--ai copilot | api] [--calm]      # 모든 대화에 켠다 — 돌발 한마디를 끈다
    python -X utf8 -I teams_ai.py on <방 열쇠 | 나> [--alias <이름>] [--calm] [--everyone]
                                                                       # 그 방만 따로 정한다 — 돌발 한마디를 끈다 · 방 사람 누구나 부르게 한다
    python -X utf8 -I teams_ai.py off [<방 열쇠 | 나>]                 # 방 하나 · 안 주면 모두 — 켠 데가 없으면 손이 멈춘다
    python -X utf8 -I teams_ai.py restart                              # 손을 새 판으로 바꿔 띄운다 — 방마다의 설정과 업무 모드는 그대로다
    python -X utf8 -I teams_ai.py adopt                                # (설치가 새 판을 놓은 뒤 부른다) 켜 두었으면 restart 하고 끝 줄 하나를 낸다
    python -X utf8 -I teams_ai.py ai <copilot | api>                   # 쓰는 AI 를 바꾼다 — 일일 보고도 함께 바뀐다
    python -X utf8 -I teams_ai.py tune "<글>"                          # 말투 · 성격을 내 식으로 — 켠 데 모두에 다음 물음부터 선다. 빈 글이면 기본으로
    python -X utf8 -I teams_ai.py desk [<방 열쇠 | 나>]                # 방에서 하던 마지막 일감 대화를 이 PC 에 연다
    python -X utf8 -I teams_ai.py icon <그린 SVG> [--agent <이름>]        # 에이전트의 아이콘을 만든다
    python -X utf8 -I teams_ai.py face [--agent <이름>] [--room <방 열쇠> …] [--pin | --refit | --off [--anyway]]   # 에이전트의 이름과 아이콘을 회사 Teams 에 등록하고 고른 방에 붙인다 · 채팅 목록의 구역에만 넣는다 · 옛 카드가 선 방을 새 카드로 바꾼다 · 떼고 걷는다
    python -X utf8 -I teams_ai.py agent [make | stand | rest | rename | drop] …     # 정해진 일만 하는 에이전트를 따로 만들고 다룬다(``agent_clerk_make``) — 안 주면 만든 에이전트들을 보인다
    python -X utf8 -I teams_ai.py status                               # 켠 데 · 손이 도는가 · 무엇으로 도나 · 지난 일

- 부르는 사람은 이 PC 의 사용자 하나다 — 캐시가 「내가 보낸 글」이라 적은 줄만 읽고 남이 치는 ``!이름`` 은 지나친다. ``--everyone`` 으로 켠 방만 누구에게나
  답하고, 켠 사람이 아닌 이의 물음에는 켠 사람의 메일 · 일정 · 결재를 안 연다
- 이름과 AI 는 켜는 사람이 정한다 — 이름을 지은 적이 없거나, 되는 AI 가 둘인데 고른 적이 없거나, 같은 방에서 남의 에이전트가 그 이름으로 답하고 있으면 켜지 않고 답의
  ``ask`` 에 여쭐 말을 든다
- 부르는 꼴 셋 — ``!이름 질문``(그 질문에 답한다) · 어느 글에 답장을 걸고 ``!이름``(그 글에 인용 답장을 단다) · ``!이름 아까 그 질문에
  답해 줘``(이 방의 최근 글에서 그 글을 골라 인용 답장을 단다 — 방 전체를 두고 물으면 답장 없이 답하고, 못 가리면 되묻는다). 인용 상자 안의 ``!이름`` 은 부른 것이 아니다
- 듣는 손은 ``agent_watch``, 방마다 온 차례로 답하는 줄은 ``agent_lines``, 물음 하나의 답은 ``agent_light``, 설정과 기록은 ``agent_settings``, 어느 AI 인가는 ``agent_side``,
  PC 를 다시 켜면 다시 뜨게 하는 작업은 ``agent_wake`` 가 든다
- 보내기는 공식 API 로 한다(``teams_send``) — 갔는지 모르는 글은 다시 안 보낸다. 로그인이 끊기면 손은 다시 붙지 않고 기다리며 ``status`` 의
  ``login_needed`` 가 참이 된다 — 사람이 채팅 손(스킬 company-teams)의 ``company_teams.py login`` 으로 잇는다
- 남기는 것은 설정 · 답한 글의 id · 채팅 모드에서 오간 말의 id · 방마다 쓴 돌발 한마디의 꼴 · 때와 상태 · 쓴 토큰이다 — 주고받은 글이 사는 자리는 ``agent_room`` 이 든다
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import agent_beside  # noqa: E402,F401 — 곁에 깔린 스킬의 자리를 sys.path 에 넣는다
import agent_charge_book as KB  # noqa: E402
import agent_clerk_book as CB  # noqa: E402
import agent_clerk_make as CM  # noqa: E402
import agent_desk as DK  # noqa: E402
import agent_face as F  # noqa: E402
import agent_home as H  # noqa: E402
import agent_icon as I  # noqa: E402
import agent_send as D  # noqa: E402
import agent_settings as S  # noqa: E402
import agent_side as A  # noqa: E402
import agent_skills as SK  # noqa: E402
import agent_section as L  # noqa: E402
import agent_talk as K  # noqa: E402
import agent_wake as V  # noqa: E402
import agent_watch as W  # noqa: E402
import agent_wish as N  # noqa: E402
import agent_work_book as B  # noqa: E402
import agent_work_seats as Q  # noqa: E402
import teams_cache as T  # noqa: E402
import teams_graph as G  # noqa: E402
import teams_rooms as R  # noqa: E402
from agent_work_room import MODE  # noqa: E402
import app_sides as AS  # noqa: E402 — 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from agent_talk import Failed  # noqa: E402

EXIT_OK, EXIT_STOPPED, EXIT_ARGS, EXIT_CACHE = 0, 1, 2, 4   # 됐다 · 손이 안 섰다 · 인자가 틀렸거나 못 켰거나 여쭐 것이 있다 · 캐시를 못 읽었다
START_S, STOP_S = 10, 15    # 지켜보는 손이 뜨기 · 멈추기를 기다리는 끝 — 묻는 도중이면 더 걸려 기다리지 않고 그렇다고 말한다
BACK_TRIES, BACK_EACH_S = 10, 60      # 로그인한 뒤 회사 망과 앱이 서기를 기다리며 다시 해 보는 수와 틈
NAME_ASK = "에이전트를 무엇이라고 부를까요? 방에서 「!이름 질문」으로 부르십니다. 같은 방에 에이전트를 켠 분이 또 있으면 이름이 달라야 섞이지 않습니다"
STYLE_ASK = "말투나 성격을 정해 두시겠어요? 예: 「친구처럼 편한 반말로」 · 「짧고 차분하게」 · 「나를 대장님이라고 불러 줘」. 안 정하셔도 되고, 언제든 방에서 말로 바꾸실 수 있습니다"
TAKEN_ASK = "「{name}」은 {who}의 에이전트가 이미 쓰는 이름입니다. 같은 이름이면 부르실 때 둘이 함께 답합니다. 다른 이름을 하나 정해 주세요"
DRAW = "「{name}」에 어울리는 아이콘을 agent-face.md 의 「아이콘을 그린다」대로 지금 그려 icon 으로 만들고 사람에게 보인 뒤, 같은 글의 「등록한다」로 잇는다 — 등록해야 에이전트가 제 이름으로 말한다"
NO_WAKE = "PC 를 다시 켜면 저절로 안 켜진다 — 작업 스케줄러가 받지 않았다({why}). 그때는 다시 켜 달라고 하셔야 한다"
ADOPTED = "[Teams 에이전트 — {said}]"
CANNOT_BACK = ("Teams 에이전트 「{name}」을 다시 켰지만 지금은 답할 수 없습니다.\n\n{why}\n\n이 PC 의 Claude 나 Copilot 대화창에서 「Teams 에이전트가 답을 안 해」라고 말씀하시면 고치는 "
               "길을 함께 봅니다.")
LOGIN_OFF = "회사 Teams 로그인이 풀렸습니다. 대화창에서 「Teams 로그인 이어 줘」라고 하시면 로그인 창이 뜹니다."


class Asks(R.Refused):
    """여쭐 것이 있어 안 켰다 — ``ask`` 는 사람에게 할 물음들, ``guide`` 는 처음 켜는 사람에게 먼저 보일 글."""

    def __init__(self, ask: list[str], guide: str = "") -> None:
        super().__init__("안 켰다 — 여쭐 것이 있다")
        self.ask, self.guide = ask, guide


def _started() -> bool:
    """손이 안 돌면 띄우고, 도는지를 낸다."""
    if not W.watching():
        W.start()
    return _stands()


def _stands() -> bool:
    """띄운 손이 서기를 기다리고, 섰는지를 낸다."""
    end = time.monotonic() + START_S
    while not (alive := W.watching()) and time.monotonic() < end:
        time.sleep(0.5)
    return alive


def _wakes() -> str:
    why = V.hang()
    return NO_WAKE.format(why=why) if why else "PC 를 다시 켜고 로그인하면 저절로 다시 듣는다"


def _name(given: str, conv: str, cfg: dict, everyone: bool) -> tuple[str, str]:
    """(이 자리에서 부를 이름, 여쭐 말). 이미 쓰던 이름은 그대로 두되, 방을 누구에게나 열 때는 다시 본다."""
    held = (S.room_of(cfg, conv) if conv else cfg.get("all")) or {}
    alias = given.lstrip("!@") or held.get("alias") or S.named(cfg)
    if not alias:
        return "", NAME_ASK
    if not N.fits(alias):
        raise R.Refused(N.NOT_ONE_WORD)
    fresh = alias not in (held.get("alias"), S.named(cfg)) or (everyone and not held.get("everyone"))
    who = S.namesake(alias, conv) if fresh else ""
    return alias, TAKEN_ASK.format(name=alias, who=who) if who else ""


def _cannot(got: AS.Settled, here: dict[str, AS.Side]) -> str:
    """정해진 AI 로 답할 수 없는 까닭 — 되면 ""."""
    if got.kind:
        other = here[AS.OTHER[got.kind]]
        return here[got.kind].why and here[got.kind].why + (f". {other.name} 은 됩니다. 그쪽으로 켜 달라고 하시면 일일 보고도 함께 바뀝니다" if other.works else "")
    return " / ".join(side.why for side in here.values()) if got.how == AS.NONE else ""


def _side(given: str) -> tuple[str, dict[str, AS.Side], AS.Settled]:
    """(이번에 고르신 AI — 없으면 "", 이 PC 의 AI 들, 정해진 것)."""
    here, kind = A.sides(), A.SIDES.get(given, "")
    return kind, here, AS.Settled(kind, AS.CHOSEN) if kind else A.settle(here, W.wanted())


def cmd_on(a) -> dict:
    if a.everyone and not a.room:
        raise R.Refused("누구나 부르게 하는 것은 방을 짚어야 한다 — 그 방의 열쇠를 함께 준다")
    cfg = S.config()
    conv, names = S.looked_up(a.room) if a.room else ("", [])
    alias, ask_name = _name(a.alias, conv, cfg, a.everyone)
    kind, here, got = _side(a.ai)
    ask_style = STYLE_ASK if not S.named(cfg) and a.style is None else ""      # 처음 켤 때 한 번만
    if asks := [x for x in (ask_name, ask_style, AS.question(here) if got.how == AS.ASK else "") if x]:
        raise Asks(asks, "" if alias else SK.setup())
    why = _cannot(got, here)
    if why and not (S.listening(cfg) and got.kind and here[got.kind].blocked):      # 이미 켜진 에이전트면 방의 설정은 받는다 — 지금 답만 안 온다
        raise Failed(why)
    ready = G.check()
    if ready.state != "ok":
        raise R.Refused(f"안 켰다 — {ready.say()}")
    changed = {"changed": A.change(kind, here)} if kind else {}
    AS.note(A.home(), got)
    before = S.named(cfg)
    cfg = S.turn_on(conv, names, W.from_now(), alias, calm=a.calm, everyone=a.everyone)
    if a.style is not None:
        S.tune(a.style.strip())
    watching = _started()
    draw = {} if S.named(cfg) == before and I.drawn() else {"draw": DRAW.format(name=S.named(cfg))}
    return {"ok": True, "room": conv or "모든 대화", "to": names, "name": alias, "off": S.off_rooms(cfg), "ai": AS.said(got, here), **({"warning": f"지금은 답하지 못한다 — {why}"} if why else {}), **changed, **A.now(),
            "watching": watching, "wakes": _wakes(), **draw,
            "next": f"{'그 방에' if conv else '어느 대화에서든'} 「!{alias} 질문」을 치거나 어느 글에 답장을 걸고 「!{alias}」를 치면 답한다"}


def cmd_off(a) -> dict:
    conv = R.room_key(a.room) if a.room else None
    if conv:
        cfg = S.config()
        if not S.room_of(cfg, conv):
            on = " · ".join(f"{' '.join(r['names'])}({c})" for c, r in cfg.get("rooms", {}).items() if not r.get("off"))
            raise R.Refused(f"그 방에는 켜져 있지 않아 끈 것이 없다 — 켜진 방: {on or '없다'}")
        if conv not in cfg.get("rooms", {}):
            S.looked_up(conv)      # 없는 방이면 거절한다
    cfg = S.turn_off(conv)
    on = W.wanted()
    if not on:
        V.take_down()
    alive = _stopped() if not on else W.watching()
    if not alive:                # 도는 손이 있으면 그 손이 지운다 — 묻는 도중일 수 있다
        K.close(G.home())
        B.clear(conv)
    still = {"next": "손이 답하던 중이라 아직 안 멈췄다 — status 의 watching 이 거짓이 된 뒤에 on 한다"} if alive and not on else {}
    return {"ok": True, "everywhere": bool(cfg.get("all")), "rooms": [c for c, r in cfg["rooms"].items() if not r.get("off")],
            "off": S.off_rooms(cfg), "watching": alive, **still}


def _stopped() -> bool:
    """손이 멈추기를 기다리고, 아직 도는지를 낸다."""
    end = time.monotonic() + STOP_S
    while (alive := W.watching()) and time.monotonic() < end:
        time.sleep(1)
    return alive


def cmd_restart(a) -> dict:
    if not W.wanted():
        raise R.Refused("켜져 있지 않다 — on 으로 켠다")
    changed = True
    if not W.watching():
        W.start()
    else:
        changed = W.anew(START_S + STOP_S)
    return {"ok": True, "watching": _stands(), "changed": changed, "wakes": _wakes(), **({} if changed else {"next": "하던 일을 마치고 못 올린 답까지 올리는 대로 저절로 새 판으로 바뀐다"})}


def cmd_adopt() -> int:
    """설치가 새 판을 놓은 뒤 부른다 — 켜 둔 에이전트를 새 판으로 바꿔 띄우고 끝 줄 하나(``[Teams 에이전트 — …]``)를 낸다. 켠 데가 없으면 아무 말도 없다. 지금 못 바꾸는
    것은 실패가 아니다: 하던 일을 끊지 않으려 남겨 둔 것이라 그렇다고 말한다."""
    if not W.wanted():
        return EXIT_OK
    out = cmd_restart(None)
    print(ADOPTED.format(said=(out.get("next") or "새 판으로 바꿔 듣는다") if out["watching"] else "다시 못 켰다 — 대화에서 「Teams 에이전트가 답을 안 해」라고 말씀하신다"))
    return EXIT_OK if out["watching"] else EXIT_STOPPED


def cmd_ai(a) -> dict:
    said = A.change(A.SIDES[a.which], A.sides())
    rooms = [S.called_room(conv) for conv, row in B.rows().items() if row["on"]]
    more = {"next": f"일을 맡아 둔 방({' · '.join(rooms)})은 거기서 하던 대화를 앞의 AI 로 마저 한다 — 그 방에 「!{S.named(S.config())} 끝」이라고 적으면 다음 일부터 바뀐 AI 로 한다"} if rooms else {}
    return {"ok": True, "changed": said, **A.now(), **more}


def cmd_tune(a) -> dict:
    mine = a.text.strip()
    S.tune(mine)
    return {"ok": True, "mine": mine, "next": "다음 물음부터 이대로 답한다 — 그때 새 대화로 열려 앞말은 잊는다"}


def cmd_desk(a) -> dict:
    return {"ok": True, **DK.open_last(R.room_key(a.room) if a.room else None)}


def _bot(name: str) -> tuple[str, str]:
    """(그 에이전트의 id, 이름) — 안 주면 비서다."""
    if not name:
        return "", S.named(S.config())
    clerk = CM.the(name)
    return clerk.id, clerk.name


def cmd_bot(a) -> dict:
    if a.do == "make":
        return CM.make(a.name, a.sheet.read_text(encoding="utf-8-sig"))
    if a.do == "rest":
        return _after(CM.rest(a.name, a.room))
    if a.do == "rename":
        return CM.rename(a.name, a.new)
    if a.do == "drop":
        return _after(CM.drop(a.name, a.anyway))
    if a.do != "stand":
        return {"ok": True, "bots": CM.shown(), "watching": W.watching()}
    CM.the(a.name)
    kind, here, got = _side(a.ai)
    if got.how == AS.ASK:
        raise Asks([AS.question(here)])
    if why := _cannot(got, here):
        raise Failed(why)
    ready = G.check()
    if ready.state != "ok":
        raise R.Refused(f"안 세웠다 — {ready.say()}")
    changed = {"changed": A.change(kind, here)} if kind else {}
    AS.note(A.home(), got)
    return {**CM.stand(a.name, a.room), "ai": AS.said(got, here), **changed, "watching": _started(), "wakes": _wakes()}


def _after(out: dict) -> dict:
    """에이전트가 쉬거나 없어진 뒤 — 들을 데가 하나도 안 남았으면 지켜보는 손과 다시 켜는 작업도 걷는다."""
    if W.wanted():
        return out
    V.take_down()
    return {**out, "watching": _stopped()}


def cmd_icon(a) -> dict:
    bot, _ = _bot(a.bot)
    icons = I.draw(a.svg, bot)
    stays = "Teams 에 등록한 에이전트의 아이콘은 face 를 다시 부르면 바뀐다" if F.shown(bot) else "Teams 에는 face 로 등록할 때 붙는다"
    return {"ok": True, "color": str(icons.color), "line": str(icons.line), "next": f"color 를 열어 보고 어색하면 고쳐 다시 부른다. 됐으면 사람에게 보인다. {stays}"}


NOW_SPEAKS = ("이제 에이전트가 제 이름과 아이콘으로 말한다 — 처음 말하는 방에는 스스로 들어가고(방 사람에게 알림이 선다), 그 첫 답은 몇 분 늦다. 못 들어간 방에는 켠 분 이름으로 대신 말하지 않고 까닭을 켠 분께 알린다. "
              "켠 분께 여쭙고 알리는 말은 에이전트와의 1:1 채팅에 선다(home 이 거짓이면 그 채팅이 아직 없다 — Teams 에서 에이전트를 찾아 한마디 적으시고 restart 하면 선다)")
NOT_NEW = "까닭을 그대로 전한다. face 를 다시 부르면 깔린 판부터 읽고 옛 판일 때만 다시 올린다. 두 번 같은 까닭이면 더 부르지 않는다"
OLD_ROOMS = ("old_rooms 의 방에는 옛 이름 · 아이콘 · 카드가 아직 서 있다 — 새것으로 바꾸려면 에이전트가 그 방에서 나갔다 들어오고 방 사람 모두에게 알림이 간다고 "
             "여쭙고, 하라고 하시면 face --refit 을 부른다(고른 방만이면 --room 을 붙인다). 여쭙기 전에는 부르지 않는다")


def cmd_face(a) -> dict:
    bot, name = _bot(a.bot)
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
    return {"ok": True, "face": {}, **({"left": left} if left else {})}


def _face_pinned(bot: str) -> dict:
    if not F.shown(bot):
        raise R.Refused("아직 등록하지 않은 에이전트다 — face 로 등록하면 채팅 목록의 구역에도 넣는다")
    got = L.put(bot, asked=True)
    return {"ok": bool(got["pinned"]), **got}


def _face_refitted(bot: str, icons: I.Icons, convs: list[str]) -> dict:
    if not F.shown(bot):
        raise R.Refused("아직 등록하지 않은 에이전트다 — face 로 먼저 등록한다")
    got = F.refit(bot, icons, convs)
    return {"ok": not got["not_refitted"] and not got["later"], **got,
            "next": "바꾼 방 · 못 바꾼 방과 까닭을 전한다" + (". later 의 방은 시간이 모자라 안 건드렸다 — face --refit 을 다시 부른다" if got["later"] else "")}


def _face_made(bot: str, name: str, icons: I.Icons, convs: list[str]) -> dict:
    """등록하거나 새 판으로 맞춘다 — ``next`` 는 이 판에서 전하고 여쭐 것을 차례로 잇는다."""
    got = F.make(bot, name, icons, convs)
    home = {} if bot else {"home": H.settle() != R.SELF_CHAT}
    pin, stale, shut = L.put(bot), got.get("not_updated"), H.blocked(bot)
    steps = ["못 붙인 방과 까닭을 전한다" if got.get("not_attached") or got.get("unsure") else "", NOT_NEW if stale else NOW_SPEAKS, pin.get("next"),
             OLD_ROOMS if got.get("old_rooms") else "", f"1:1 채팅이 막혀 있다고 그대로 전한다: {D.BLOCKED}" if shut else ""]
    return {"ok": not stale, **({"error": f"등록은 새 이름 · 아이콘 · 카드로 섰지만 Teams 에 깔린 앱이 새 판이 된 것을 못 봤다 — {stale}"} if stale else {}), "face": got, **home,
            **({"pinned": pin["pinned"]} if pin else {}), **({"blocked": True} if shut else {}), "next": ". ".join(filter(None, steps))}


def _mode(row: dict) -> str:
    return "업무 모드(부른 말과 답장만 듣는다)" if row["handed"] else "업무 모드로 할지 여쭌 참" if row["asking"] == MODE else "업무 모드"


CHARGED = {KB.NEW: "허락을 여쭐 참", KB.ASKED: "허락을 기다린다", KB.ON: "챙기는 중", KB.CLOSING: "인사까지 하고 맺는 참"}
JOB_CHARS = 60


def cmd_status(a) -> dict:
    cfg = S.config()
    try:
        tail = (G.home() / "log.txt").read_text(encoding="utf-8").splitlines()[-10:]
    except FileNotFoundError:
        tail = []
    working = [f"{S.called_room(conv)} — {_mode(row)}{f', {Q.name(Q.Seat(row['tool'], row['model']))}' if row['tool'] else ''}{', 일하는 중' if row['now'] else ''}"
               for conv, row in B.rows().items() if row["on"]]
    charged = [f"{c.who} 님({c.room}) — {c.sheet['job'][:JOB_CHARS]} · {CHARGED[c.state]}{' · 여쭙고 답을 기다린다' if c.live and c.asked else ''}{' · 연습' if c.sheet['practice'] else ''}" for c in KB.Book().all() if not (c.over or c.bot)]
    return {"ok": True, "watching": W.watching(), "wakes": V.hung(), "name": S.named(cfg), **A.now(), "working": working, "charged": charged,
            "everywhere": cfg.get("all"), "rooms": cfg.get("rooms", {}),
            "mine": cfg.get("mine", ""), "rules": cfg.get("rules", {}), "face": F.shown(""), "bots": CM.shown(), "login_needed": G.login_needed(), "log": tail}


def cmd_wake(a) -> dict:
    """(로그인할 때 작업이 부른다) 켜 두었으면 손을 다시 띄우고 답할 수 있나 본다 — 못 하면 PC 의 화면에 까닭을 띄운다."""
    if a.dry_run:
        print(V.task_xml())
        return {"ok": True}
    cfg = S.config()
    if not W.wanted():
        V.take_down()
        return {"ok": True, "watching": False}
    watching = _started()
    for n in range(BACK_TRIES):
        why = _why_not()
        if not why:
            return {"ok": True, "watching": watching}
        S.note(f"wake {n} {why[:120]}")
        if why == LOGIN_OFF:             # 기다린다고 안 풀린다
            break
        time.sleep(BACK_EACH_S)
    V.tell(CANNOT_BACK.format(name=S.named(cfg) or " · ".join(x.name for x in CB.every()), why=why))
    return {"ok": False, "error": why}


def _why_not() -> str:
    """지금 답할 수 없는 까닭 — 답할 수 있으면 ""."""
    try:
        K.ready()
    except Failed as e:
        return str(e)
    if not G.login_needed():             # 풀린 것을 이미 알면 붙어 보지 않는다 — 붙을 때마다 로그인 창이 뜰 수 있다
        got = G.check()
        if got.state == "ok" or not G.login_needed():
            return "" if got.state == "ok" else got.say()
    return LOGIN_OFF


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="teams_ai.py", description="Teams 대화에서 내가 !이름 으로 물으면 내 회사 AI 가 답한다")
    sub = p.add_subparsers(dest="cmd", required=True)
    on = sub.add_parser("on", help="모든 대화에, 또는 방 하나에 켜고 지켜보는 손을 띄운다")
    on.add_argument("room", nargs="?", help="그 방만 따로 정할 때 — rooms 가 낸 room(열쇠) 또는 나(나에게 채팅). 안 주면 모든 대화")
    on.add_argument("--alias", default="", help="부르는 이름 — !이름 질문. 처음 켤 때는 사람이 정한 것을 준다. 안 주면 쓰던 이름이다")
    on.add_argument("--style", help="여쭤서 정하신 말투 · 성격 — 모든 방에 선다. 안 정하셨으면 빈 글. 안 주면 정해 둔 것 그대로다")
    on.add_argument("--ai", choices=sorted(A.SIDES), help="여쭤서 고르신 AI — 일일 보고도 함께 바뀐다. 안 주면 정해 둔 것이다")
    on.add_argument("--calm", action="store_true", help="시키지 않은 돌발 한마디를 안 한다 — 다시 켤 때 빼면 한다")
    on.add_argument("--everyone", action="store_true", help="방 사람 누구나 부른다 — 켠 사람의 메일 · 일정 · 결재는 안 연다. 다시 켤 때 빼면 나만 부른다")
    off = sub.add_parser("off", help="방을 끈다 — 방을 안 주면 모두")
    off.add_argument("room", nargs="?")
    sub.add_parser("restart", help="지켜보는 손을 새 판으로 바꿔 띄운다 — 설정은 그대로다. 스킬을 새 판으로 바꾼 뒤에 부른다")
    sub.add_parser("adopt", help="(설치가 부른다) 켜 두었으면 새 판으로 바꿔 띄우고 끝 줄 하나를 낸다")
    ai = sub.add_parser("ai", help="쓰는 AI 를 바꾼다 — 일일 보고도 함께 바뀐다")
    ai.add_argument("which", choices=sorted(A.SIDES), help="copilot — 회사 Copilot · api — 회사 API 나 쓰시는 Claude · Codex")
    tune = sub.add_parser("tune", help="에이전트의 말투 · 성격을 내 식으로 정한다")
    tune.add_argument("text", help="정할 글 전부 — 앞에 정한 것을 갈아 끼운다. 빈 글이면 기본으로")
    desk = sub.add_parser("desk", help="방에서 하던 마지막 일감 대화를 이 PC 에 연다")
    desk.add_argument("room", nargs="?", help="그 방의 것 — 안 주면 가장 나중 것")
    icon = sub.add_parser("icon", help="에이전트의 아이콘을 만든다 — 모델이 그린 SVG 를 Teams 가 받는 그림 둘로 뽑는다")
    icon.add_argument("svg", type=pathlib.Path, help="그린 SVG 파일")
    face = sub.add_parser("face", help="에이전트의 이름과 아이콘을 회사 Teams 에 등록하고 고른 방에 붙인다")
    for one in (icon, face):
        one.add_argument("--agent", dest="bot", default="", help="따로 만든 에이전트의 이름 — 안 주면 비서(나의 에이전트)다")
    face.add_argument("--room", action="append", default=[], help="붙일 방 — rooms 가 낸 room(열쇠). 여럿이면 거듭 준다. 이미 붙인 방은 건너뛴다")
    face.add_argument("--pin", action="store_true", help="등록해 둔 에이전트와의 채팅을 Teams 채팅 목록의 「즐겨찾기」 구역에 넣는다 — 회사 계정의 허락이 없으면 그 창을 띄운다")
    face.add_argument("--refit", action="store_true", help="옛 카드가 선 방(--room 을 주면 그 방만)에서 에이전트를 떼고 곧바로 새 카드로 다시 붙인다 — 방 사람에게 알림이 간다")
    face.add_argument("--off", action="store_true", help="붙인 방에서 떼고 등록한 앱 · 에이전트 · 비밀 키를 걷는다 — 못 뗀 방이 있으면 등록은 둔다")
    face.add_argument("--anyway", action="store_true", help="(--off 와 함께) 못 뗀 방이 있어도 등록을 걷는다")
    bot = sub.add_parser("agent", help="정해진 일만 하는 에이전트를 따로 만들고 다룬다 — 하위 명령을 안 주면 만든 에이전트들을 보인다")
    bot.set_defaults(do="")
    does = bot.add_subparsers(dest="do")
    make = does.add_parser("make", help="한 장으로 에이전트를 만든다 — 있는 이름이면 그 에이전트의 한 장을 바꾼다")
    make.add_argument("name", help="에이전트의 이름 — 띄어쓰기 없는 한 낱말")
    make.add_argument("sheet", type=pathlib.Path, help="하는 일의 한 장을 적은 글 파일")
    stand = does.add_parser("stand", help="방에 세우고 깨운다 — 방을 안 주면 있던 방에서 깨운다")
    stand.add_argument("name")
    stand.add_argument("--room", action="append", default=[], help="세울 방 — rooms 가 낸 room(열쇠). 여럿이면 거듭 준다")
    stand.add_argument("--ai", choices=sorted(A.SIDES), help="여쭤서 고르신 AI — on 의 것과 같다")
    rest = does.add_parser("rest", help="쉬게 한다 — 방을 주면 그 방에서만 뺀다")
    rest.add_argument("name")
    rest.add_argument("--room", default="")
    rename = does.add_parser("rename", help="이름을 바꾼다")
    rename.add_argument("name")
    rename.add_argument("new")
    drop = does.add_parser("drop", help="등록까지 걷고 지운다")
    drop.add_argument("name")
    drop.add_argument("--anyway", action="store_true", help="못 뗀 방이 있어도 지운다")
    sub.add_parser("status", help="켠 데 · 손이 도는가 · 무엇으로 도나 · 지난 일")
    sub.add_parser("watch", help="(on 이 띄운다) 새 글을 지켜본다")
    wake = sub.add_parser("wake", help="(로그인할 때 작업이 부른다) 켜 두었으면 다시 띄운다")
    wake.add_argument("--dry-run", action="store_true", help="걸 작업의 정의만 보인다")
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    if a.cmd == "watch":
        return W.watch()
    if a.cmd == "adopt":
        return cmd_adopt()
    run = {"on": cmd_on, "off": cmd_off, "restart": cmd_restart, "ai": cmd_ai, "tune": cmd_tune, "desk": cmd_desk, "icon": cmd_icon, "agent": cmd_bot, "face": cmd_face, "status": cmd_status, "wake": cmd_wake}[a.cmd]
    try:
        out = run(a)
    except (R.Refused, Failed) as e:
        ask = {}
        if isinstance(e, Asks):
            first = {"guide": e.guide} if e.guide else {}
            ask = {**first, "ask": e.ask, "next": f"{'guide 를 줄이지 말고 통째로 보인 뒤 ' if first else ''}이 물음을 한 번에 여쭙고, 답을 --alias · --style(안 정하셨으면 빈 글) · --ai 로 주어 다시 부른다"}
        print(json.dumps({"ok": False, "error": f"{e} {getattr(e, 'detail', '')}".strip(), **ask}, ensure_ascii=False))
        return EXIT_ARGS
    except T.CacheError as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return EXIT_CACHE
    print(json.dumps(out, ensure_ascii=False))
    return EXIT_OK


if __name__ == "__main__":
    if sys.stdout:                       # 창 없는 파이썬에는 없다
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
