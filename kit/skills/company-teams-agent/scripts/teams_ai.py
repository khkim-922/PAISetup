"""「나의 Teams 에이전트」를 켜고 · 끄고 · 맞추고 · 살피고, 방에 파견을 보내고 바꾸고 거두는 명령이다.

명령과 인자는 ``--help`` 가 든다.

- 이름과 AI 는 켜는 사람이 정한다 — 이름을 지은 적이 없거나, 되는 AI 가 둘인데 고른 적이 없거나, 같은 방에서 남의 에이전트가 그 이름으로 답하고 있으면 켜지 않고 답의
  ``ask`` 에 여쭐 말을 든다
- 보내기는 공식 API 로 한다(``teams_send``) — 갔는지 모르는 글은 다시 안 보낸다. 로그인이 끊겼으면 붙는 자리(``teams_graph.Line``)가 창을
  띄워 스스로 잇는다. PC 를 켠 직후에는 망이 덜 섰을 수 있어 ``wake`` 가 창 없이 몇 번 붙어 본 뒤에 띄운다
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import pathlib
import sys
import time
from collections.abc import Callable
from dataclasses import replace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import agent_beside  # noqa: E402,F401 — 곁에 깔린 스킬의 자리를 sys.path 에 넣는다
import agent_copilot as AC  # noqa: E402
import agent_run as AR  # noqa: E402
import agent_desk as DK  # noqa: E402
import agent_enroll as E  # noqa: E402
import agent_doorway as EN  # noqa: E402
import agent_face as F  # noqa: E402
import agent_home as H  # noqa: E402
import agent_icon as I  # noqa: E402
import agent_marks as M  # noqa: E402
import agent_settings as S  # noqa: E402
import agent_side as A  # noqa: E402
import agent_wake as V  # noqa: E402
import agent_watch as W  # noqa: E402
import dispatch_app as WT  # noqa: E402
import dispatch_book as B  # noqa: E402
import dispatch_command as DC  # noqa: E402
import dispatch_hub  # noqa: E402
import dispatch_minutes as MM  # noqa: E402
import dispatch_minutes_book as MB  # noqa: E402
import dispatch_minutes_mine as MI  # noqa: E402
import dispatch_note as N  # noqa: E402
import dispatch_turn as DT  # noqa: E402
import teams_cache as T  # noqa: E402
import teams_graph as G  # noqa: E402
import teams_rooms as R  # noqa: E402
import app_sides as AS  # noqa: E402 — 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from agent_run import Failed  # noqa: E402
from dispatch_sheet import MINE, OFFERED, RESTS, WORKING  # noqa: E402

GUIDE = pathlib.Path(__file__).resolve().parents[1] / "agent-setup.md"      # 처음 켜는 사람에게 보일 글
EXIT_OK, EXIT_STOPPED, EXIT_ARGS, EXIT_CACHE = 0, 1, 2, 4   # 됐다 · 손이 안 섰다 · 인자가 틀렸거나 못 켰거나 여쭐 것이 있다 · 캐시를 못 읽었다
STOP_S = 15                 # 지켜보는 손이 멈추기를 기다리는 끝 — 묻는 도중이면 더 걸려 기다리지 않고 그렇다고 말한다
PROBE_S, PROBE_TRIES = 30, 2      # Copilot 시작 프로브의 끝과 연속 실패의 수 — 한 번의 일시적 실패로 전역 AI를 바꾸지 않는다
PROBE_DETAIL = 200         # 프로브 실패 기록에 남길 stderr의 끝부분 글자 수
BACK_TRIES, BACK_EACH_S = 10, 60      # 로그인한 뒤 회사 망과 앱이 서기를 기다리며 다시 해 보는 수와 틈
QUIET_TRIES = 3             # Teams 로그인이 안 되면 이만큼은 창 없이 해 보고 그다음에 로그인 창을 띄운다 — 켠 직후에는 망이 덜 서 지기도 한다
NAME_ASK = "에이전트를 무엇이라고 부를까요? 원하시는 이름을 직접 정해 주세요. 띄어쓰기와 기호 없는 한 낱말이면 됩니다. 보내 두신 방에서 「!이름 할 말」로 부르십니다. 같은 방에 에이전트를 켠 분이 또 있으면 이름이 달라야 섞이지 않습니다"
STYLE_ASK = """이름만 지으셔도 에이전트가 이름에 어울리게 말합니다. 더 꾸미고 싶으시면 원하시는 것만 알려 주세요. 안 정하셔도 되고, 나중에 언제든 말로 바꾸실 수 있습니다.
- 성격과 특징: 어떤 인물인지, 말투와 말버릇, 나를 부르는 호칭. 예: 「무뚝뚝하지만 일은 확실한 집사, 나를 대장님이라고 불러 줘」
- 소환 대사: 에이전트가 방에 들어올 때 하는 첫마디
- 소환 그림: 들어올 때 보이는 짧은 애니메이션. 장면을 말씀하시면 그려 드리거나 웹에서 어울리는 GIF 를 찾아 드리고, 갖고 계신 GIF 도 됩니다
- 퇴장 대사와 퇴장 그림: 방에서 나갈 때 하는 끝인사와 짧은 애니메이션"""
TAKEN_ASK = "「{name}」은 {who}의 에이전트가 이미 쓰는 이름입니다. 같은 이름이면 부르실 때 둘이 함께 답합니다. 다른 이름을 하나 정해 주세요"
HOW = "에이전트와의 1:1 채팅에 그냥 적으시면 된다. 보내신 방에서는 「!{name} 할 말」로 부르시고, 아직 안 보내신 방에서는 「!{name} 소환」으로 부르신다"
ONLY_SENT = "방에서는 보낸 에이전트만 듣는다 — 보내려면 dispatch send 다. on 에 방을 대는 것은 off 로 끈 방을 다시 켤 때뿐이다"
SENDS = ". 다른 방에 에이전트를 보내는 것도 거기서 말로 하시면 된다 — 여기서 하라고 하시면 dispatch send 를 부른다"
STILL_BUSY = "하던 일을 마치고 못 올린 답까지 올리는 대로 저절로 새 판으로 바뀐다"
NEW_TALKS = "모든 방이 새 판으로 듣는다. 스킬이 바뀌었으면 방마다 하던 대화는 다음 말이 왔을 때 이어받을 글을 쓰고 끝나고, 새 대화가 새 판의 안내로 잇는다 — 그 첫 답만 조금 늦다"
ADOPTED = "[Teams 에이전트 — {said}]"
PARKED = "이름과 아이콘을 등록해야 일한다 — 대화에서 「에이전트 이름과 아이콘 붙여 줘」라고 말씀하신다"
CANNOT_BACK = ("Teams 에이전트 「{name}」을 다시 켰지만 지금은 답할 수 없습니다.\n\n{why}\n\n이 PC 의 Claude 나 Copilot 대화창에서 「Teams 에이전트가 답을 안 해」라고 말씀하시면 고치는 "
               "길을 함께 봅니다.")
LOGIN_OFF = "회사 Teams 로그인이 풀렸습니다. 대화창에서 「Teams 로그인 이어 줘」라고 하시면 로그인 창이 뜹니다."


class Asks(R.Refused):
    """여쭐 것이 있어 안 켰다 — ``ask`` 는 사람에게 할 물음들, ``guide`` 는 처음 켜는 사람에게 먼저 보일 글."""

    def __init__(self, ask: list[str], guide: str = "") -> None:
        super().__init__("안 켰다 — 여쭐 것이 있다")
        self.ask, self.guide = ask, guide


def _name(given: str, conv: str, cfg: dict) -> tuple[str, str]:
    """(이 자리에서 부를 이름, 여쭐 말). 이미 쓰던 이름은 그대로 둔다."""
    alias = given.lstrip("!@") or S.named(cfg)
    if not alias:
        return "", NAME_ASK
    if not M.ONE_WORD.fullmatch(alias):
        raise R.Refused(M.NOT_NAME)
    who = S.namesake(alias, conv) if alias != S.named(cfg) else ""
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
    return kind, here, AS.Settled(kind, AS.CHOSEN) if kind else A.settle(here, W.on())


def cmd_on(a) -> dict:
    cfg = S.config()
    conv, names = S.looked_up(a.room) if a.room else ("", [])
    if conv and conv not in S.off_rooms(cfg):
        raise R.Refused(ONLY_SENT)
    alias, ask_name = _name(a.alias, conv, cfg)
    kind, here, got = _side(a.ai)
    ask_style = STYLE_ASK if not S.named(cfg) and a.style is None else ""      # 처음 켤 때 한 번만
    if asks := [x for x in (ask_name, ask_style, AS.question(here) if got.how == AS.ASK else "") if x]:
        raise Asks(asks, "" if alias else GUIDE.read_text(encoding="utf-8").strip())
    why = _cannot(got, here)
    if why and not (S.listening(cfg) and got.kind and here[got.kind].blocked):      # 이미 켜진 에이전트면 방의 설정은 받는다 — 지금 답만 안 온다
        raise Failed(why)
    ready = G.login()
    if ready.state != "ok":
        raise R.Refused(f"안 켰다 — {ready.say()}")
    changed = {"changed": A.change(kind, here)} if kind else {}
    AS.note(A.home(), got)
    before = S.named(cfg)
    cfg = S.turn_on(conv, alias)
    dispatch_hub.settle()
    if a.style is not None:
        S.tune(a.style.strip())
    left = E.not_yet()
    runs = {"watching": False} if left else {"watching": W.started(), "wakes": V.said(V.hang())}
    draw = {} if S.named(cfg) == before and I.drawn() else {"draw": E.DRAW.format(name=S.named(cfg))}
    return {"ok": True, **({"room": conv} if conv else {}), "to": names, "name": alias, "off": S.off_rooms(cfg), "ai": AS.said(got, here), **({"warning": f"지금은 답하지 못한다 — {why}"} if why else {}), **changed,
            **runs, **draw, "next": f"아직 안 켜졌다 — {left}" if left else HOW.format(name=alias) + SENDS}


def cmd_off(a) -> dict:
    conv = R.room_key(a.room) if a.room else None
    if conv:
        cfg = S.config()
        if not S.room_of(cfg, conv):
            raise R.Refused("그 방은 이미 꺼져 있다")
        if conv not in cfg.get("rooms", {}):
            S.looked_up(conv)      # 없는 방이면 거절한다
    cfg = S.turn_off(conv)
    rests = [] if conv else _all_rest()
    on = W.wanted()
    if not on:
        V.take_down()
    alive = _stopped() if not on else W.watching()
    if not (on or alive):
        S.save(B.HEARD, {})      # 다시 켜면 그 사이의 글은 안 듣는다
    still = {"next": "손이 답하던 중이라 아직 안 멈췄다 — status 의 watching 이 거짓이 된 뒤에 on 한다"} if alive and not on else {}
    return {"ok": True, "off": S.off_rooms(cfg), "watching": alive, **({"rests": rests} if rests else {}), **still}


def _all_rest() -> list[str]:
    """다 끄면 제 이름으로 등록한 에이전트도 쉰다 — 켠 방이 없어도 듣는 것들이라 따로 재운다."""
    with B.writing():
        got = [B.write(replace(x, state=RESTS), MINE, "다 껐다 — 다시 일하게 하려면 상태를 일하는 중으로 바꾼다") for x in B.every() if x.bot and x.state in (WORKING, OFFERED)]
    return [f"{x.name}({x.room})" for x in got]


def _stopped() -> bool:
    """손이 멈추기를 기다리고, 아직 도는지를 낸다."""
    end = time.monotonic() + STOP_S
    while (alive := W.watching()) and time.monotonic() < end:
        time.sleep(1)
    return alive


def cmd_restart(a, cut: bool = True) -> dict:
    """하던 일이 곧 안 끝나면 끊고 바꾼다 — ``cut`` 이 거짓이면 답을 만드는 중에는 안 끊고, 파견의 대화 안에서 부르면 그 대화가 제 손을 끊게 되니 기다리기만 한다."""
    if not W.wanted():
        raise R.Refused(E.not_yet() if W.on() else "켜져 있지 않다 — on 으로 켠다")
    changed = True
    if not W.watching():
        W.start()
    elif os.environ.get(DT.WHO):
        changed = W.anew(W.START_S + STOP_S)
    else:
        changed = W.replace(W.START_S + STOP_S, spare=not cut)
    old = F.shown("").get("old_rooms")      # 방에 선 이름 · 아이콘 · 카드는 손을 바꿔 띄워도 그대로다
    steps = [NEW_TALKS if changed else STILL_BUSY, E.OLD_ROOMS if old else ""]
    return {"ok": True, "watching": W.stands(), "changed": changed, "wakes": V.said(V.hang()), **({"old_rooms": old} if old else {}), "next": ". ".join(filter(None, steps))}


def _probe_copilot() -> tuple[bool, int | None, str]:
    """Copilot CLI 가 ``--help`` 에 대답하나 — 에이전트와 같은 ``npm-loader`` 길로 띄우고 종료 값 0 만 성공으로 친다. (성공, 종료 값 · 못 띄우면 ``None``, stderr의 끝부분)"""
    try:
        done = AR.run([*AC.command(), "--help"], "", pathlib.Path.home(), AR.child_env(), PROBE_S)
    except Failed as e:
        return False, None, e.detail
    return done.returncode == 0, done.returncode, " ".join(done.stderr.split())[-PROBE_DETAIL:]


def _version_of(cmd: list[str]) -> str:
    """``--version`` 의 첫 줄 — 못 읽으면 빈 것."""
    try:
        lines = AR.run(cmd, "", pathlib.Path.home(), AR.child_env(), PROBE_S).stdout.splitlines()
    except Failed:
        return ""
    return lines[0].strip()[:120] if lines else ""


def _versions() -> dict[str, str]:
    """두 CLI의 ``--version`` 한 줄씩 — 프로브 실패 기록에 함께 남긴다."""
    cmds: dict[str, list[str]] = {}
    try:
        cmds["copilot"] = [*AC.command(), "--version"]
    except Failed:
        pass
    try:
        tool = next(t for t in WT.TOOLS.values() if t.KIND == A.SIDES["api"])
        cmds["api"] = [str(WT.program(tool).path), "--version"]
    except (Failed, StopIteration):
        pass
    return {name: _version_of(cmd) for name, cmd in cmds.items()}


def _probe_twice(versions: dict[str, str]) -> bool:
    """프로브를 연속으로 두 번 한다 — 한 번이라도 성공하면 참. 실패할 때마다 기록에 남긴다."""
    for _ in range(PROBE_TRIES):
        ok, code, tail = _probe_copilot()
        if ok:
            return True
        S.note(f"adopt probe copilot failed code={code if code is not None else '-'} stderr={tail or '-'} copilot={versions.get('copilot') or '-'} api={versions.get('api') or '-'}")
    return False


def _adopt_restart() -> dict:
    """지켜보는 손을 새 판으로 바꾸고, 못 바꾸면 손이 안 서는 것으로 낸다."""
    try:
        return cmd_restart(None, cut=False)
    except R.Refused:
        return {"watching": False, "changed": False}


def _adopt_said(out: dict, head: str = "") -> str:
    """``adopt`` 끝 줄의 말 — 손이 서면 새 판으로 듣는 것, 아니면 못 켠 것."""
    body = ("새 판으로 바꿔 듣는다" if out["changed"] else STILL_BUSY) if out["watching"] else "다시 못 켰다 — 대화에서 「Teams 에이전트가 답을 안 해」라고 말씀하신다"
    return f"{head} {body}" if head else body


def _adopt_switch(was: str, out: dict) -> int:
    """재시작해도 Copilot이 안 서면 ``api`` 로 간다 — ``api`` 가 안 되거나 바꾸지 못하면 재시작한 판을 그대로 두고, 못 켠 사실까지 한 줄에 적는다."""
    kind = A.SIDES["api"]
    down = "" if out["watching"] else " — 지켜보는 손은 다시 못 켰다 — 대화에서 「Teams 에이전트가 답을 안 해」라고 말씀하신다"
    try:
        here = A.sides()
    except Failed as e:
        print(ADOPTED.format(said=f"재시작해도 Copilot이 안 서서 api로 바꾸지 못했습니다 — {e}{down}"))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    if not here[kind].works:
        print(ADOPTED.format(said=f"재시작해도 Copilot이 안 서서 api로 바꾸지 못했습니다 — {here[kind].why}{down}"))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    try:
        said = A.change(kind, here)
    except Failed as e:
        print(ADOPTED.format(said=f"재시작해도 Copilot이 안 서서 api로 바꾸지 못했습니다 — {e}{down}"))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    _follow_after_change(was)
    print(ADOPTED.format(said=f"Copilot이 안 서서 api로 바꿨습니다 — {said}{down}"))
    return EXIT_OK if out["watching"] else EXIT_STOPPED


def _follow_after_change(was: str) -> None:
    """전환 뒤 파견을 새 대화로 넘긴다 — 다시 읽은 이름이 달라졌을 때, 읽지 못했을 때도(전환은 이미 적혀 있으니) 하고, 못 넘기면 다음 차례가 잇는다."""
    try:
        changed = WT.tool_now().NAME != was
    except Failed:
        changed = True
    if changed:
        with contextlib.suppress(Failed):
            DC.follow_app()


def cmd_adopt() -> int:
    """설치와 세션 시작 훅이 새 판을 놓은 뒤 부른다 — 켜 둔 에이전트를 새 판으로 바꿔 띄우고 끝 줄 하나(``[Teams 에이전트 — …]``)를 낸다. 켠 데가 없으면 아무 말도 없다. 지금 못 바꾸는
    것은 실패가 아니다: 만들던 답을 끊지 않으려 남겨 둔 것이라 그렇다고 말한다. 전역 AI가 Copilot이면 먼저 시작을 프로브하고, 연속으로 실패하면 같은 쪽을 재시작해 다시 프로브하고,
    그래도 실패하고 ``api`` 가 될 때만 ``api`` 로 바꾼다 — ``api`` 에서의 자동 복귀는 없다."""
    if not W.on():
        return EXIT_OK
    if not H.registered():
        W.step_aside()
        print(ADOPTED.format(said=PARKED))
        return EXIT_OK
    try:
        was = WT.tool_now().NAME
    except Failed:
        was = ""
    if was != "Copilot":
        out = _adopt_restart()
        print(ADOPTED.format(said=_adopt_said(out)))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    versions = _versions()
    if _probe_twice(versions):
        out = _adopt_restart()
        print(ADOPTED.format(said=_adopt_said(out)))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    out = _adopt_restart()
    if _probe_twice(versions):
        print(ADOPTED.format(said=_adopt_said(out, "재시작으로 정상화")))
        return EXIT_OK if out["watching"] else EXIT_STOPPED
    return _adopt_switch(was, out)


def cmd_ai(a) -> dict:
    was = WT.tool_now().NAME
    said = A.change(A.SIDES[a.which], A.sides())
    emptied = DC.follow_app() if WT.tool_now().NAME != was else []
    return {"ok": True, "changed": said, "ai": A.now(), **({"emptied": emptied} if emptied else {}),
            "next": ("`emptied` 는 정해 둔 모델이 풀렸다고 알린다. " if emptied else "") + "파견서에 앱을 따로 안 댄 에이전트는 하던 대화가 이어받을 글을 써 두고, 다음 말부터 바뀐 AI 의 새 대화가 한다"}


def cmd_tune(a) -> dict:
    mine = a.text.strip()
    S.tune(mine)
    for sheet in B.every():
        if sheet.state == WORKING:
            N.hand(sheet.id, news={"말투와 성격": mine or "처음대로"})
    return {"ok": True, "mine": mine, "next": "다음 말부터 이대로 한다"}


def cmd_minutes(a) -> dict:
    if a.what in ("on", "off"):
        S.minutes(a.what == "on")
    elif a.what == "mine":
        if not W.on():
            raise R.Refused(DC.NOT_ON)
        return {"ok": True, **MI.ask(S.looked_up(R.room_key(a.room))[0] if a.room else "", a.vtt)}
    elif a.what:
        MB.put(MB.STOPS, S.looked_up(R.room_key(a.what))[0], since=time.time())
    return {"ok": True, "minutes": S.minutes_on(S.config()), "meetings": MM.listed()}


def cmd_desk(a) -> dict:
    return {"ok": True, **DK.open_last(R.room_key(a.room) if a.room else None)}


def cmd_dispatch(a) -> dict:
    out = DC.run(a)
    if W.wanted() and not W.watching():
        W.start()
    return {**out, **E.parked()}


def cmd_status(a) -> dict:
    cfg = S.config()
    try:
        tail = (G.home() / "log.txt").read_text(encoding="utf-8").splitlines()[-10:]
    except FileNotFoundError:
        tail = []
    return {"ok": True, "watching": W.watching(), "wakes": V.hung(), "name": S.named(cfg), "ai": A.now(), "dispatches": DC.listed(B.every()),
            "off": S.off_rooms(cfg), "mine": cfg.get("mine", ""), EN.COMES: EN.told(EN.kept("", EN.COMES)), EN.GOES: EN.told(EN.kept("", EN.GOES)), "face": F.shown(""), **E.parked(), **({"login": G.check().say()} if W.on() else {}), "log": tail}


def cmd_wake(a) -> dict:
    """(작업이 부른다) 켜 두었으면 손을 다시 띄운다. 로그인한 뒤 첫 판만 답할 수 있나까지 보고, 못 하면 PC 의 화면에 까닭을 띄운다 — 되풀이 판은 사람이 없는 밤에도 돌아 창을 안 띄운다."""
    if a.dry_run:
        print(V.task_xml())
        return {"ok": True}
    cfg = S.config()
    if not W.wanted():
        if W.on():
            W.step_aside()
        V.take_down()
        return {"ok": True, "watching": False}
    if not V.first_here():
        if not W.watching() and V.may_revive():
            S.note("wake again")
            W.start()
        return {"ok": True, "watching": W.watching()}
    watching = W.started()
    for n in range(BACK_TRIES):
        window = n + 1 >= QUIET_TRIES
        why, cause = _why_not((lambda: G.login(asked=False)) if window else G.check)
        if not why:
            return {"ok": True, "watching": watching}
        S.note(f"wake {n} {cause[:300]}")
        if window and why == LOGIN_OFF:             # 창을 띄웠는데 로그인하지 않으셨다
            break
        time.sleep(BACK_EACH_S)
    V.tell(CANNOT_BACK.format(name=S.named(cfg) or S.FEATURE, why=why))
    return {"ok": False, "error": why}


def _why_not(joined: Callable[[], G.Outcome]) -> tuple[str, str]:
    """지금 답할 수 없다고 사람에게 할 말과 기록에 남길 까닭 — 답할 수 있으면 둘 다 "". ``joined`` 는 Teams 에 붙어 보는 손이다."""
    if why := A.why_not():
        return why, why
    got = joined()
    if got.state == "ok":
        return "", ""
    return (LOGIN_OFF, f"login {got.why}") if got.state == "login" else (got.say(), got.say())


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="teams_ai.py", description="Teams 방에서 답하고 일하는 나의 에이전트를 켜고 맞추고, 방마다 보내고 거둔다")
    sub = p.add_subparsers(dest="cmd", required=True)
    on = sub.add_parser("on", help="에이전트를 켠다 — 켠 사람과의 1:1 채팅과, 에이전트를 보낸 방만 듣는다")
    on.add_argument("room", nargs="?", help="off 로 끈 방을 다시 켤 때만 — rooms 가 낸 room(열쇠) 또는 나(에이전트와의 1:1 채팅)")
    on.add_argument("--alias", default="", help="부르는 이름 — !이름 할 말. 처음 켤 때는 사람이 정한 것을 준다. 안 주면 쓰던 이름이다")
    on.add_argument("--style", help="여쭤서 정하신 성격 · 특징 · 말투 — 모든 방에 선다. 안 정하셨으면 빈 글. 안 주면 정해 둔 것 그대로다")
    on.add_argument("--ai", choices=sorted(A.SIDES), help="여쭤서 고르신 AI — 일일 보고도 함께 바뀐다. 안 주면 정해 둔 것이다")
    off = sub.add_parser("off", help="방을 안 주면 다 끈다. 주면 그 방만 — 보낸 에이전트가 거기서 안 듣고, 그 방의 회의에는 회의록도 안 여쭌다")
    off.add_argument("room", nargs="?")
    sub.add_parser("restart", help="지켜보는 손을 새 판으로 바꿔 띄운다 — 설정은 그대로다. 하던 일이 곧 안 끝나면 끊고, 끊긴 차례는 새 판이 다시 한다. 스킬을 새 판으로 바꾼 뒤에 부른다")
    sub.add_parser("adopt", help="(설치와 세션 시작 훅이 부른다) 켜 두었으면 만들던 답을 마치는 대로 새 판으로 바꾸고 끝 줄 하나를 낸다")
    DC.fill(sub.add_parser("dispatch", help="방에 에이전트를 보내고 · 조건을 바꾸고 · 말을 전하고 · 거두고 · 어디에 누가 있나 본다"))
    ai = sub.add_parser("ai", help="쓰는 AI 를 바꾼다 — 일일 보고도 함께 바뀐다")
    ai.add_argument("which", choices=sorted(A.SIDES), help="copilot — 회사 Copilot · api — 회사 API 나 쓰시는 Claude")
    tune = sub.add_parser("tune", help="에이전트의 성격 · 특징 · 말투를 내 식으로 정한다")
    tune.add_argument("text", help="정할 글 전부 — 앞에 정한 것을 갈아 끼운다. 빈 글이면 기본으로")
    minutes = sub.add_parser("minutes", help="끝난 회의의 회의록을 방에 여쭙고 지어 1:1 채팅에 드리는 일 — 여쭌 회의마다 어디까지 갔나를 낸다")
    minutes.add_argument("what", nargs="?", metavar="on | off | <방 열쇠> | mine", help="모든 회의에 켜고 끈다 · 그 방에서 이제까지 끝난 회의는 짓지 않는다 · mine 은 남이 연 회의라도 회의록을 지어 나에게만 준다")
    minutes.add_argument("room", nargs="?", metavar="<방 열쇠>", help="mine 의 회의 — 안 주면 지금 하고 있는 회의, 주면 그 방의 마지막 회의")
    minutes.add_argument("--vtt", type=pathlib.Path, metavar="<파일>", help="mine 에서 주최자께 받은 전사 파일(.vtt) — 끊겨 다시 연 회의라 파일이 여럿이면 앞의 것부터 하나씩 준다")
    desk = sub.add_parser("desk", help="방에서 하던 마지막 대화를 이 PC 에 연다")
    desk.add_argument("room", nargs="?", help="그 방의 것 — 안 주면 가장 나중 것")
    E.fill(sub)
    sub.add_parser("status", help="켠 데 · 손이 도는가 · 무엇으로 도나 · 파견들 · 지난 일")
    sub.add_parser("watch", help="(on 이 띄운다) 새 글을 지켜본다")
    wake = sub.add_parser("wake", help="(작업이 로그인할 때와 몇 분마다 부른다) 켜 두었으면 다시 띄운다")
    wake.add_argument("--dry-run", action="store_true", help="걸 작업의 정의만 보인다")
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    if a.cmd == "watch":
        return W.watch()
    if a.cmd == "adopt":
        return cmd_adopt()
    run = {"on": cmd_on, "off": cmd_off, "restart": cmd_restart, "ai": cmd_ai, "tune": cmd_tune, "minutes": cmd_minutes, "desk": cmd_desk, "icon": E.cmd_icon, "entrance": E.cmd_entrance, "farewell": E.cmd_farewell, "dispatch": cmd_dispatch, "face": E.cmd_face, "status": cmd_status, "wake": cmd_wake}[a.cmd]
    try:
        out = run(a)
    except (R.Refused, Failed) as e:
        ask = {}
        if isinstance(e, Asks):
            first = {"guide": e.guide} if e.guide else {}
            ask = {**first, "ask": e.ask, "next": f"{'guide 를 줄이지 말고 통째로 보인 뒤 ' if first else ''}이 물음을 한 번에 여쭙고(이름은 사람이 스스로 짓는다 — 본보기나 고를 후보를 대지 않는다), 답을 --alias · --style(성격과 특징 — 안 정하셨으면 빈 글) · --ai 로 주어 다시 부른다. 소환 · 퇴장의 대사나 그림을 말씀하셨으면 켠 다음에 바로 agent-face.md 의 「소환과 퇴장의 대사 · 그림」 대로 정해 둔다"}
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
