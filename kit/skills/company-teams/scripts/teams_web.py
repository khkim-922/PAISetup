"""웹 Teams 에서 내 글 하나를 지운다 — 방을 열어 누르는 것은 ``teams_web.js``, 창을 띄워 방을 찾는 바탕은 ``teams_web_page.js`` 다(뜰 때 최근 방이 저절로 열려 그 방의 새 글이 읽음이 될 수 있다). 여기는 그것을 한 번 부르고 띄운 Edge 를 거둔다.
Edge 프로필은 자료 폴더의 하나를 두고 쓴다 — 한 번 로그인한 뒤로는 그 로그인을 그대로 쓴다.

부르는 꼴 — ``delete(방 열쇠, 방 이름들, 나에게 채팅인가, 글 id, 글자)``. 내는 것은 ``Outcome(deleted, why)`` 다: 참은 지워진 것을 봤다,
거짓은 삭제를 안 눌렀다, ``None`` 은 눌렀는데 결과를 못 봤다. 사람의 확인을 받는 일은 부르는 쪽(``company_teams.cmd_delete``)이 한다.
웹 Teams 를 다루는 다른 손(스킬 company-teams-agent 의 ``agent_face_web``)은 ``run`` 으로 제 스크립트를 같은 꼴로 돌린다.
"""

from __future__ import annotations

import json
import msvcrt
import pathlib
import shutil
import subprocess
import threading
import time
from collections.abc import Iterable
from typing import NamedTuple

import teams_graph as G
from teams_unseen import keep_unseen

ELSEWHERE = "다른 웹 Teams 일이 끝나지 않아 못 돌았다"      # 잠깐 뒤면 된다
SCRIPT = pathlib.Path(__file__).resolve().parent / "teams_web.js"
URL = "https://teams.microsoft.com/v2/"
PROFILE = "web-edge"                    # 자료 폴더에 두고 쓰는 Edge 프로필
LOCK_WAIT_S = 2
RUN_S = 240                             # teams_web.js 의 TOTAL_SECONDS 에 Edge 를 닫는 틈을 더한 것보다 길다
CHECK_ROOM = "다시 지우지 말고 사람이 Teams 에서 그 글을 본다"


class Outcome(NamedTuple):
    deleted: bool | None
    why: str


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
            if time.time() > end:
                return False
            time.sleep(LOCK_WAIT_S)


def _listen(lines: Iterable[bytes], said: list[dict], over: threading.Event) -> None:
    """낸 줄을 ``said`` 에 모은다 — Edge 를 띄웠다는 줄이 오면 그때부터 그 창을 감춘다."""
    for line in filter(bytes.strip, lines):
        said.append(json.loads(line))
        if "edge" in said[-1]:
            threading.Thread(target=keep_unseen, args=(said[-1]["edge"], over), daemon=True).start()


def _run(script: pathlib.Path, job: dict, seconds: float) -> list[dict]:
    """한 번 띄워 낸 JSON 줄들 — 도는 동안 Edge 의 창을 감추고, 시한을 넘기면 node 와 그것이 띄운 Edge 를 끝낸다."""
    proc = subprocess.Popen(["node", str(script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    said, over = [], threading.Event()
    listening = threading.Thread(target=_listen, args=(proc.stdout, said, over), daemon=True)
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
