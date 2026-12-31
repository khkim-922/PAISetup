"""웹 Teams 에서 내 글 하나를 지우고, 회의 주소로 연 「새 모임」 창을 보내고, 보낸 회의를 고치거나 취소하고, 끝난 회의의 전사를 받고, 회의의 자동 기록을 켠다 — 화면에서 누르는 것은 ``teams_web.js``(지우기) ·
``teams_web_meeting.js``(회의 보내기) · ``teams_web_fix.js``(고치기 · 취소) · ``teams_web_transcript.js``(전사 받기) · ``teams_web_options.js``(자동 기록 켜기) · ``teams_web_login.js``(로그인), 창을 띄워 방을 찾는 바탕은 ``teams_web_page.js`` 다(뜰 때 최근 방이 저절로 열려 그 방의 새 글이 읽음이 될 수 있다). 여기는 그것을 한 번 부르고 띄운 Edge 를 거둔다.
Edge 프로필은 자료 폴더의 하나를 두고 쓴다 — 윈도에 든 회사 로그인으로 저절로 들어가고, 로그인을 물으면 ``run`` 이 그 프로필의 창을 띄워 사람이 로그인하기를 기다렸다가 하던 일을 마저 한다. 사람이 평소 쓰는 Edge 의 로그인은 이 프로필에 안 온다.

부르는 꼴 — ``delete(방 열쇠, 방 이름들, 나에게 채팅인가, 글 id, 글자)`` · ``send_meeting(회의 주소, 본 판)``. 내는 것은 ``Outcome(deleted, why)`` 다:
참은 지워진 · 보내진 것을 봤다, 거짓은 누르지 않았다, ``None`` 은 눌렀는데 결과를 못 봤다. ``fix_meeting(일)`` · ``transcript(전사 주소)`` 는 스크립트의 끝 줄을 그대로 낸다. ``record_auto(방 열쇠나 참가 링크)`` 는
사람에게 할 말까지 지은 ``Auto(state, why)`` 를 낸다. 사람의 확인을 받는 일은 부르는 쪽(``company_teams.cmd_delete`` ·
스킬 company-calendar 의 ``teams_send`` · ``teams_change``)이 한다. 웹 Teams 를 다루는 다른 손(스킬 company-teams-agent 의 ``agent_face_web``)은 ``run`` 으로 제
스크립트를 같은 꼴로 돌린다.
"""

from __future__ import annotations

import json
import msvcrt
import pathlib
import re
import shutil
import subprocess
import threading
import time
from collections.abc import Iterable
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

import teams_graph as G
from teams_unseen import keep_unseen

ELSEWHERE = "다른 웹 Teams 일이 끝나지 않아 못 돌았다"      # 잠깐 뒤면 된다
SCRIPT = pathlib.Path(__file__).resolve().parent / "teams_web.js"
MEETING_SCRIPT = SCRIPT.with_name("teams_web_meeting.js")
FIX_SCRIPT = SCRIPT.with_name("teams_web_fix.js")
TRANSCRIPT_SCRIPT = SCRIPT.with_name("teams_web_transcript.js")
OPTIONS_SCRIPT = SCRIPT.with_name("teams_web_options.js")
LOGIN_SCRIPT = SCRIPT.with_name("teams_web_login.js")
URL = "https://teams.microsoft.com/v2/"
OPTIONS_URL = "https://teams.microsoft.com/meetingOptions/"      # 회의 옵션 화면 — 뒤에 붙는 것은 teams_web_options.js 의 optionsUrl 이 짓는다
MEETING_ROOM = re.compile(r"19:meeting_[^@/?#&\s\"']+@thread\.v2", re.I)
LINK_ORGANIZER = re.compile(r'"Oid"\s*:\s*"([0-9a-f-]{36})"', re.I)       # 참가 링크의 context 에 적힌 주최자
WINDOW = "web"                          # 이 프로필의 로그인 창 — teams_graph.window_said 의 이름
PROFILE = "web-edge"                    # 자료 폴더에 두고 쓰는 Edge 프로필
LOCK_WAIT_S = 2
RUN_S = 240                             # teams_web.js 의 TOTAL_SECONDS 에 Edge 를 닫는 틈을 더한 것보다 길다
LOOK_S, LET_IN_S = 45, 180              # 창 없이 들어가지나 · 사람이 창에서 로그인하는 동안 — 둘을 더해도 부르는 도구의 시한 5 분 안이다
CLOSING_S = 40                          # Edge 를 띄우고 닫는 틈
CHECK_ROOM = "다시 지우지 말고 사람이 Teams 에서 그 글을 본다"


class Outcome(NamedTuple):
    deleted: bool | None
    why: str


class Auto(NamedTuple):
    """자동 기록을 켜려 한 끝 — ``why`` 는 사람에게 그대로 할 말이다."""
    state: str      # on 켰다 · was_on 이미 켜져 있었다 · not_organizer · no_option 칸이 없거나 잠겼다 · login 로그인이 끊겼다 · stopped 못 켰다(안 바꿨다) · unsure 켜졌는지 모른다
    why: str

    @property
    def ok(self) -> bool:
        return self.state in ("on", "was_on")


BY_HAND = "회의 때 「대화 내용 기록 시작」을 눌러 주세요"
AUTO_SAID = {
    "on": "자동 기록을 켰습니다 — 회의가 시작되면 대화 내용 기록(전사)이 저절로 돌고, 참석자에게 기록 중이라는 알림이 뜹니다",
    "was_on": "자동 기록이 이미 켜져 있습니다",
    "not_organizer": "이 회의의 주최자가 아니라 자동 기록을 켤 수 없습니다",
    "no_option": f"이 회의에서는 자동 기록을 켤 수 없습니다({{why}}) — {BY_HAND}",
    "login": "자동 기록을 못 켰습니다 — {why}",
    "stopped": f"자동 기록을 못 켰습니다({{why}}) — 다시 해도 안 되면 {BY_HAND}",
    "unsure": "자동 기록이 켜졌는지 확인하지 못했습니다({why}) — Teams 에서 그 회의의 「회의 옵션」을 열어 봐 주세요",
}
NO_ROOM_KEY = "준 말에 회의 방의 열쇠(19:meeting_…@thread.v2)가 없습니다. 열쇠는 rooms --topic <회의 제목> 의 room 이나 긴 참가 링크에 들고, 짧은 링크(…/meet/…)에는 없습니다"


def _kill_tree(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def _hold(lock, seconds: float) -> bool:
    """프로필을 쥔다 — 다른 판이 쓰는 동안은 기다리고, 시한 안에 못 쥐면 거짓."""
    end = time.time() + seconds
    while True:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            if time.time() >= end:
                return False
            time.sleep(LOCK_WAIT_S)


def busy() -> bool:
    """지금 웹 Teams 를 다루는 판이 있나 — 어느 프로그램의 것이든."""
    with open(G.home() / f"{PROFILE}.lock", "a+b") as lock:
        lock.seek(0)
        if not _hold(lock, 0):
            return True
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        return False


def _listen(lines: Iterable[bytes], said: list[dict], over: threading.Event, shown: bool) -> None:
    """낸 줄을 ``said`` 에 모은다 — Edge 를 띄웠다는 줄이 오면, 사람이 볼 창(``shown``)이 아닌 한 그때부터 그 창을 감춘다."""
    for line in filter(bytes.strip, lines):
        said.append(json.loads(line))
        if "edge" in said[-1] and not shown:
            threading.Thread(target=keep_unseen, args=(said[-1]["edge"], over), daemon=True).start()


def _run(script: pathlib.Path, job: dict, seconds: float) -> list[dict]:
    """한 번 띄워 낸 JSON 줄들 — 도는 동안 Edge 의 창을 감추고(일의 ``shown`` 이 참이면 보인다), 시한을 넘기면 node 와 그것이 띄운 Edge 를 끝낸다."""
    proc = subprocess.Popen(["node", str(script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    said, over = [], threading.Event()
    listening = threading.Thread(target=_listen, args=(proc.stdout, said, over, job.get("shown", False)), daemon=True)
    listening.start()
    try:
        with proc.stdin:
            proc.stdin.write(json.dumps(job).encode())
        proc.wait(seconds)
        listening.join()
    except subprocess.TimeoutExpired:
        proc.kill()
        listening.join()
        for pid in (x["edge"] for x in said if "edge" in x):
            _kill_tree(pid)
    finally:
        over.set()
    return said


def run(script: pathlib.Path, job: dict, seconds: float) -> tuple[list[dict], str] | None:
    """``_once`` 한 판 — 아무것도 하기 전에 회사 로그인을 묻는 화면에 멈췄으면, 창을 띄워 로그인을 잇고 처음부터 한 번 더 돈다."""
    got = _once(script, job, seconds)
    if got and _asks_login(got[0]) and not G.window_rests(WINDOW) and let_in(seen=True).state == "ok":
        return _once(script, job, seconds)
    return got


def _asks_login(said: list[dict]) -> bool:
    return bool(said) and bool(said[-1].get("login")) and all({"edge", "open"} & x.keys() for x in said[:-1])


def _once(script: pathlib.Path, job: dict, seconds: float) -> tuple[list[dict], str] | None:
    """웹 Teams 를 다루는 스크립트 한 판 — 두고 쓰는 프로필과 웹 Teams 주소를 일에 얹어 돌리고, 낸 줄들과 덧붙일 말을 낸다.
    이 PC 에 Node 가 없으면 None."""
    if not shutil.which("node"):
        return None
    profile = G.home() / PROFILE
    with open(G.home() / f"{PROFILE}.lock", "a+b") as lock:
        lock.seek(0)
        if not _hold(lock, seconds):
            return [], f" · {ELSEWHERE}"
        try:
            return _run(script, {"url": URL, "profile": str(profile), **job}, seconds), ""
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def let_in(seen: bool = False) -> G.Outcome:
    """두고 쓰는 프로필을 웹 Teams 에 들인다 — 창 없이 들어가지면 그대로 끝내고, 로그인을 묻는 것을 본 때만 창을 띄워 사람을 기다린다(``seen`` 은
    그것을 앞 판이 이미 봤나다).
    ``ok`` 들어갔다 · ``login`` 사람이 로그인을 안 마쳤다 · ``broken`` 화면을 못 열었다(로그인 탓이 아니다)."""
    for shown, wait in ((False, LOOK_S), (True, LET_IN_S))[seen:]:
        if shown:
            G.window_said(WINDOW, False)
        got = _once(LOGIN_SCRIPT, {"shown": shown, "seconds": wait}, wait + CLOSING_S)
        if got is None:
            return G.Outcome("broken", "이 PC 에 Node 가 없다")
        said, left = got
        last = said[-1] if said else {}
        if last.get("in"):
            G.window_said(WINDOW, True)
            return G.Outcome("ok")
        why = last.get("why", "웹 Teams 를 다루다 멈췄다") + left
        if not shown and not last.get("login"):      # 창은 로그인을 묻는 것을 본 뒤에만 뜬다 — 사람이 닫아도 로그인을 안 마친 것이다
            return G.Outcome("broken", why)
    return G.Outcome("login", why)


def delete(conv: str, names: list[str], is_self: bool, message: int, text: str) -> Outcome:
    got = run(SCRIPT, {"room": conv, "names": names, "self": is_self, "id": str(message), "text": text}, RUN_S)
    if got is None:
        return Outcome(False, "안 지웠다 — 이 PC 에 Node 가 없다")
    said, left = got
    last = said[-1] if said else {}
    if "deleted" in last:
        got = Outcome(last["deleted"], last["why"])
    elif any(x.get("step") == "clicking" for x in said):
        got = Outcome(None, "삭제를 누르다 멈췄다")
    else:
        got = Outcome(False, "안 지웠다 — 웹 Teams 를 다루다 멈췄다")
    return Outcome(got.deleted, got.why + (f" — {CHECK_ROOM}" if got.deleted is None else "") + left)


def send_meeting(link: str, expect: dict) -> Outcome:
    """회의 주소(``link``)의 경로로 「새 모임」 창을 열어 칸이 ``expect``(``teams_web_meeting.js`` 머리말의 꼴)와 같을 때만 보낸다 — ``deleted`` 칸이
    보냈나를 든다(참 · 거짓 · ``None`` 의 뜻은 ``delete`` 와 같다). 주소 자체로는 안 간다 — 까닭은 그 스크립트의 머리말."""
    parts = urlsplit(link)
    got = run(MEETING_SCRIPT, {"route": f"#{parts.path}?{parts.query}", "expect": expect}, RUN_S)
    if got is None:
        return Outcome(False, "안 보냈다 — 이 PC 에 Node 가 없다")
    said, left = got
    last = said[-1] if said else {}
    if "sent" in last:
        return Outcome(last["sent"], last["why"] + left)
    if any(x.get("step") == "clicking" for x in said):
        return Outcome(None, "보내기를 누르다 멈췄다" + left)
    return Outcome(False, "안 보냈다 — 웹 Teams 를 다루다 멈췄다" + left)


def transcript(source: str) -> dict:
    """끝난 회의의 전사 글을 주소(``source``)에서 받는다 — ``{vtt}`` 받은 글, 아니면 ``{why, status, login}``(꼴은 ``teams_web_transcript.js`` 머리말)."""
    got = run(TRANSCRIPT_SCRIPT, {"source": source}, RUN_S)
    if got is None:
        return {"status": 0, "login": False, "why": "이 PC 에 Node 가 없다"}
    said, left = got
    last = said[-1] if said else {}
    return last if "vtt" in last else {"status": last.get("status", 0), "login": last.get("login", False), "why": last.get("why", "웹 Teams 를 다루다 멈췄다") + left}


def meeting_of(said: str) -> tuple[str, str]:
    """참가 링크나 방 열쇠에서 (회의 방 열쇠, 주최자의 계정 id) — 없는 것은 빈 글자. 메일이 감싼 링크는 여러 겹으로 싸여 온다."""
    while (bare := unquote(said)) != said:
        said = bare
    room, organizer = MEETING_ROOM.search(said), LINK_ORGANIZER.search(said)
    return room[0] if room else "", organizer[1].lower() if organizer else ""


def record_auto(meeting: str) -> Auto:
    """내가 주최한 회의의 자동 기록을 켠다 — ``meeting`` 은 회의 방 열쇠(``19:meeting_…@thread.v2``)나 참가 링크다. 옵션 화면을 다시 열어 켜진 것을 본
    판만 ``on`` 이다. 켤 값과 화면의 자리는 ``teams_web_options.js`` 머리가 든다."""
    room, organizer = meeting_of(meeting)
    if not room:
        return Auto("stopped", AUTO_SAID["stopped"].format(why=NO_ROOM_KEY))
    got = run(OPTIONS_SCRIPT, {"options": OPTIONS_URL, "room": room, "organizer": organizer}, RUN_S)
    if got is None:
        return Auto("stopped", AUTO_SAID["stopped"].format(why="이 PC 에 Node 가 없습니다"))
    said, left = got
    last = said[-1] if said else {}
    pressed = any(x.get("step") == "clicking" for x in said)
    auto = last.get("auto", None if pressed else False)
    state = auto or ("unsure" if auto is None else "login" if last.get("login") else "stopped")
    return Auto(state, AUTO_SAID[state].format(why=last.get("why", "웹 Teams 를 다루다 멈췄다") + left))


def joining(links: list[str]) -> dict:
    """그 회의의 화면(편집 양식의 설명 · 미리 보기)에 든 참가 링크에서 ``meeting_url``(참가 링크)과 ``room``(방 열쇠) — 못 읽은 것은 None 이고 까닭이 ``link_why`` 에 선다."""
    link = next(iter(links), None)
    room = meeting_of(link)[0] if link else ""
    why = "" if room else "참가 링크에 방 열쇠(19:meeting_…@thread.v2)가 없습니다" if link else "그 회의에 참가 링크가 없습니다"
    return {"meeting_url": link, "room": room or None, "link_why": why}


def fix_meeting(job: dict) -> dict:
    """보낸 회의 한 건을 읽거나 · 고치거나 · 취소한다 — ``job`` 과 답(``state`` …)의 꼴은 ``teams_web_fix.js`` 머리말이 든다. 답 없이 끝난 판은 단추를
    누르기 전이면 stopped, 뒤면 unsure 다. 읽은 답(seen · moved)의 ``meeting`` 에는 ``links`` 대신 ``joining`` 의 세 칸이 선다."""
    got = run(FIX_SCRIPT, job, RUN_S)
    if got is None:
        return {"state": "stopped", "why": "이 PC 에 Node 가 없다"}
    said, left = got
    last = said[-1] if said else {}
    if "state" not in last:
        last = {"state": "unsure" if any(x.get("step") == "clicking" for x in said) else "stopped", "why": "웹 Teams 를 다루다 멈췄다"}
    if "meeting" in last:
        links = last["meeting"].pop("links", [])
        last["meeting"].update(joining(links))
    return {**last, "why": last.get("why", "") + left}
