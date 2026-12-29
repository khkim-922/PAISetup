"""일정 넣기 · 뉴스 알리기 · 시계 명령처럼 다른 프로그램이 하는 일을 불러 끝나거나 시한을 넘길 때까지 기다리고, 사내 로그인이 없어 못 했으면 돌려준 로그인을 한 번만 빌려 다시 해 본다. 기다리는 사이에도 창 곁의 손의 돌봄(`ticker`)을 부른다.
돌려준 사내 로그인을 잠깐 빌려 다시 해 보는 판(`Borrow`)도 여기 산다. 창에 닿지 않는다."""

from __future__ import annotations

import json
import pathlib
import subprocess
import time
from collections.abc import Callable
from typing import Any

import brief_const as C
import cli
import proc_base as P
import unattended_link as L
from records import SESSION

UNATTENDED = pathlib.Path(__file__).resolve().parent.parent / C.UNATTENDED_DIR   # 같은 스킬의 사람 없는 실행
WAIT_STEP_S = 0.5                              # 다른 프로그램의 끝을 기다리는 동안 숨 표와 맡긴 일을 돌보는 사이(초)
NEWS_HAND, NEWS_S = "news.py", 90                # 뉴스 서버에 알리는 손과 한 번의 시한 — 처음이면 주소록에 본인 주소를 묻는다
NEWS_LOST = "뉴스 브리핑 서버에 알렸는지 확인하지 못했습니다. 다음 보고 때 다시 알립니다"
SESSION_ERROR = "session"                      # 회사 손의 멈춤 답(ep-login 바탕)이 대는 `error` 갈래 — 세션 없음
EXIT_SESSION = 3                               # 사람 없는 실행의 종료 값 — 사내 세션이 없다


def run_unattended(folder: pathlib.Path, args: list[str], timeout: float) -> tuple[int | None, str]:
    """사람 없는 실행의 명령 한 번(`unattended/<args[0]> <args[1:]> --dir <사용자 폴더>`) — (종료 값, 표준 출력). 못 띄웠으면 (None, ""), 시한을
    넘겨 끊었으면 (`unattended_link.TIMED_OUT`, "")."""
    entry = UNATTENDED / args[0]
    if not entry.is_file():
        return None, ""
    cmd = P.python_argv(entry, *args[1:], "--dir", str(folder))
    try:
        code, out = run_waited(lambda: subprocess.Popen(cmd, **piped()), timeout)
    except OSError:
        return None, ""
    return code, out.decode("utf-8", "replace")


def tell_news(folder: pathlib.Path) -> str:
    """「뉴스 브리핑 받기」를 바꾸신 것을 사내 서버에 알린다(`unattended/news.py`) — 사람에게 할 말."""
    _, out = run_unattended(folder, [NEWS_HAND], NEWS_S)
    return cli.end_line(out) or NEWS_LOST


def run_waited(start: Callable[[], subprocess.Popen], timeout: float) -> tuple[int, bytes]:
    """`start()` 가 띄운 곁의 파이썬 손 하나가 끝나기를 기다린다 — (종료 값, 표준 출력). 시한을 넘기면 끊고 (`unattended_link.TIMED_OUT`, b"").
    띄우는 명령줄은 부르는 쪽이 든다(검사의 띄우는 자리 표가 함수마다 잰다) — 못 띄우면 OSError."""
    proc = start()
    got = wait_out(proc, timeout)
    return (L.TIMED_OUT, b"") if got is None else (proc.returncode, got)


def answer_of(out: bytes) -> dict:
    """곁의 손이 표준 출력에 낸 JSON 답 하나 — 꼴이 아니면 빈 사전."""
    try:
        answer = json.loads(out.decode("utf-8", "replace"))
    except ValueError:
        return {}
    return answer if isinstance(answer, dict) else {}


def piped() -> dict[str, Any]:
    """곁의 파이썬 손 하나의 출력을 받는 `Popen` 인자 — 창 없이 · UTF-8 로."""
    return {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "stdin": subprocess.DEVNULL, "env": P.utf8_env(), **P.quiet()}


def wait_out(proc, timeout: float) -> bytes | None:
    """그 프로세스가 끝나기를 기다려 표준 출력을 낸다 — 시한을 넘기면 끊고 None. 기다리는 동안에도 `ticker` 를 부른다 — 숨 표를 안 적으면 창이 손을
    없다고 읽어 도는 일을 「못 끝냄」으로 맺는다."""
    end = time.monotonic() + timeout
    while True:
        try:
            return proc.communicate(timeout=WAIT_STEP_S)[0]
        except subprocess.TimeoutExpired:
            if time.monotonic() >= end:
                proc.kill()
                proc.communicate()
                return None
            ticker[0]()


ticker = [lambda: None]                            # 창 곁의 손이 걸어 두는 돌봄 — 그 밖에서 부르면 아무것도 안 한다


class Borrow:
    """단추의 일이 돌려준 사내 로그인을 잠깐 빌리는 판 — 같은 스킬 시계의 명령(`clock.py lend · release`)으로 묻는다. 일을 하기 전에 그 세션을 쓴다고
    적고(시계 판이 도중에 돌려주지 않게), 세션 없음을 처음 받으면 한 번만 빌리고, 다 하면 놓는다 — 한 걸음의 누름 여럿이 로그인 하나를 함께 쓴다.
    오늘 이 PC 가 로그인을 돌려준 적이 없으면 시계가 안 빌려 준다. `futile` — 빌린 로그인 위에서도 세션 없음이었다(그 일에는 오늘 다시 안 빌린다)."""

    def __init__(self, folder: pathlib.Path, why: str, ceiling_s: int):
        self.folder, self.why, self.ceiling, self.tried, self.held, self.lent, self.futile = folder, why, ceiling_s, False, False, False, False

    def hold_on(self) -> None:
        """그 일이 산 세션을 쓰기 시작한다 — 이 판에서 한 번만 적는다."""
        if not self.held:
            self.held = True
            self.lend()

    def take(self) -> bool:
        """세션 없음을 받았다 — 이 판에서 처음이면 빌리기를 청한다. 내는 것 — 빌렸나(다시 해 볼까)."""
        if self.tried:
            return False
        self.tried = self.held = True
        return self.lend("--lost")

    def lend(self, *more: str) -> bool:
        """시계의 `lend` 한 번 — 빌렸나 · 쓴다고 적었나를 `lent` 에 두고 낸다. 방금 세션 없음을 받았으면 `--lost` 를 더한다."""
        code, _ = run_unattended(self.folder, [C.CLOCK_ENTRY, "lend", "--why", self.why, "--ceiling", str(self.ceiling), *more], C.LEND_CALL_S)
        self.lent = code == 0
        return self.lent

    def run(self, job: Callable[[], tuple | None], may: Callable[[], bool] = lambda: True) -> tuple | None:
        """그 세션 위에서 일(`job`) 하나를 하고 그 끝을 낸다 — 세션 없음이면 빌려 한 번 더 한다(`may` 가 참일 때만). 세션 없음은 아무것도 안 바꾼 끝이다."""
        self.hold_on()
        got = job()
        if got is not None and got[0] == SESSION and may() and self.take():
            got = job()
            self.futile = self.futile or (got is not None and got[0] == SESSION)
        return got

    def give(self, hold: bool = False) -> None:
        """시계에 놓는다고 알린다 — 쓰는 일이 더 없으면 시계가 곧 돌려준다. `hold` 면 안 적었어도 알리고 그만큼 미룬다(결재 창은 사람이 그 세션의
        창에서 누른다). 못 알려도 빌림의 쓸 끝이 지나면 시계 판이 돌려준다."""
        if self.lent or hold:
            run_unattended(self.folder, [C.CLOCK_ENTRY, "release", "--why", self.why, *(["--hold"] if hold else []),
                                         *(["--futile"] if self.futile and self.lent else [])], C.LEND_CALL_S)
        self.lent = False
