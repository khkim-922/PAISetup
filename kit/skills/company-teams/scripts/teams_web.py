"""웹 Teams 에서 내 글 하나를 지운다 — ``teams_web.js`` 를 한 번 부르고, 띄운 Edge 와 쓴 프로필이 남지 않게 거둔다.

부르는 꼴 — ``delete(방 열쇠, 방 이름들, 나에게 채팅인가, 글 id, 글자)``. 내는 것은 ``Outcome(deleted, why)`` 다: 참은 지워진 것을 봤다,
거짓은 삭제를 안 눌렀다, ``None`` 은 눌렀는데 결과를 못 봤다. 사람의 확인을 받는 일은 부르는 쪽(``company_teams.cmd_delete``)이 한다.
"""

from __future__ import annotations

import contextlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import time
from typing import NamedTuple

SCRIPT = pathlib.Path(__file__).resolve().parent / "teams_web.js"
URL = "https://teams.microsoft.com/v2/"
PROFILE_PREFIX = "company-teams-web-"
LEFT_AFTER_S = 600                      # 이보다 젊은 프로필은 함께 도는 판의 것이다
RUN_S = 240                             # teams_web.js 의 TOTAL_SECONDS 에 Edge 를 닫는 틈을 더한 것보다 길다
RMTREE_TRIES = 20                       # 막 끝난 Edge 가 파일을 놓기까지
RMTREE_WAIT_S = 0.5
CHECK_ROOM = "다시 지우지 말고 사람이 Teams 에서 그 글을 본다"


class Outcome(NamedTuple):
    deleted: bool | None
    why: str


def _kill_tree(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def _run(job: dict) -> list[dict]:
    """한 번 띄워 낸 JSON 줄들 — 시한을 넘기면 node 와 그것이 띄운 Edge 를 끝낸다."""
    proc = subprocess.Popen(["node", str(SCRIPT)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        out, _ = proc.communicate(json.dumps(job).encode(), timeout=RUN_S)
        return [json.loads(x) for x in out.splitlines() if x.strip()]
    except subprocess.TimeoutExpired:
        proc.kill()
        said = [json.loads(x) for x in proc.communicate()[0].splitlines() if x.strip()]
        for pid in (x["edge"] for x in said if "edge" in x):
            _kill_tree(pid)
        return said


def _drop(profile: pathlib.Path) -> bool:
    for _ in range(RMTREE_TRIES):
        shutil.rmtree(profile, ignore_errors=True)
        if not profile.exists():
            return True
        time.sleep(RMTREE_WAIT_S)
    return False


def _sweep() -> None:
    """죽은 판이 못 지운 프로필을 지운다."""
    for old in pathlib.Path(tempfile.gettempdir()).glob(PROFILE_PREFIX + "*"):
        with contextlib.suppress(OSError):
            if time.time() - old.stat().st_mtime > LEFT_AFTER_S:
                shutil.rmtree(old, ignore_errors=True)


def delete(conv: str, names: list[str], is_self: bool, message: int, text: str) -> Outcome:
    if not shutil.which("node"):
        return Outcome(False, "안 지웠다 — 이 PC 에 Node 가 없다")
    _sweep()
    profile = pathlib.Path(tempfile.mkdtemp(prefix=PROFILE_PREFIX))
    said: list[dict] = []
    try:
        said = _run({"url": URL, "profile": str(profile), "room": conv, "names": names, "self": is_self, "id": str(message), "text": text})
    finally:
        left = "" if _drop(profile) else f" · ⚠ 쓰고 버릴 Edge 프로필이 남았다: {profile}"
    last = said[-1] if said else {}
    if "deleted" in last:
        got = Outcome(last["deleted"], last["why"])
    elif any(x.get("step") == "clicking" for x in said):
        got = Outcome(None, "삭제를 누르다 멈췄다")
    else:
        got = Outcome(False, "안 지웠다 — 웹 Teams 를 다루다 멈췄다")
    return Outcome(got.deleted, got.why + (f" — {CHECK_ROOM}" if got.deleted is None else "") + left)
