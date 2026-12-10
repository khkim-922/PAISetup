"""사내 세션 — 회사 메일 손의 `session` 한 번으로 사내 세션이 살았나를 보고, 보고 시각을 건 PC 에서는 그 시각에 형제 스킬 ep-login 의
입구를 사람 없는 꼴로 부르고, 그 로그인을 다 쓰면 같은 입구의 돌려주는 문으로 사람에게 돌려준다. 살피기는 로그인 화면을 열지 않는다.

    got = look(hand)                    # LIVE · LOST · ERROR — 살았다 · 없다 · 손이 답을 못 냈다
    cmd = login_command(hand)           # 스스로 로그인이 부를 명령 — 입구나 node 가 없으면 None(거는 명령이 이것으로 거절한다)
    signed = sign_in(hand, at)          # 입구 한 번 — {at, ok: True, ordinary?} 나 {at, ok: False, said}
                                        # ordinary 는 그 세션이 사람의 평소 Edge 로그인으로 섰다는 뜻 — 이 PC 가 로그인하지 않아 돌려줄 것이 없다
    given = give_back(hand, at)         # 돌려주는 문 한 번 — {at, ok, line} · 못 했으면 {at, ok: False, said}
                                        # 두 부름 모두 입구의 말 전부를 사용자 폴더의 `LOGIN_LOG_FILE` 에 잇는다(`keep_said`)

언제 로그인하고 언제 안 하나는 `references/DESIGN.md` 「정한 시각의 보고」가 든다.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
from datetime import datetime
from typing import Any

import clock as tm
import proc_base as P
import unattended_const as C
from cli import end_line
from secretary_base import home, skills_root


LIVE, LOST, ERROR = C.SESSION_LIVE, C.SESSION_LOST, C.SESSION_ERROR   # 살펴보기의 답(값의 자리는 unattended_const)


def look(hand: pathlib.Path | None) -> str:
    """사내 세션이 살았나 — 손의 `session` 한 번의 종료 값. 로그인 화면을 열지 않는다. 손이 없거나 · 시한을 넘기거나 · 못 띄웠거나 · 출력을
    UTF-8 로 못 풀면 ERROR(손이 답을 못 냈다)."""
    if hand is None:
        return ERROR
    try:
        done = P.run_python(hand, ["session"], C.HAND_TIMEOUT_S)
        done.stdout.decode("utf-8")
    except (subprocess.TimeoutExpired, OSError, UnicodeDecodeError):
        return ERROR
    return LIVE if done.returncode == C.HAND_EXIT_OK else LOST if done.returncode == C.HAND_EXIT_SESSION else ERROR


def entrance(hand: pathlib.Path | None) -> pathlib.Path | None:
    """형제 스킬 ep-login 의 입구 — `LOGIN_ENTRANCE_ENV`, 없으면 손과 같은 스킬 뿌리의 그 스킬. 없으면 None."""
    given = os.environ.get(C.LOGIN_ENTRANCE_ENV, "").strip()
    if given:
        path = pathlib.Path(given)
    elif hand is not None:
        path = skills_root(hand) / C.SESSION_SKILL / pathlib.Path(*C.LOGIN_ENTRANCE)
    else:
        return None
    return path if path.is_file() else None


def login_parts(hand: pathlib.Path | None) -> tuple[pathlib.Path | None, str | None]:
    """스스로 로그인이 부를 것 — (입구 · 없으면 None, node · 없으면 None)."""
    return entrance(hand), shutil.which(C.LOGIN_NODE)


def login_command(hand: pathlib.Path | None) -> list[str] | None:
    """스스로 로그인이 부를 명령 — 입구나 node 가 없으면 None(거는 줄 · `--dry-run` 이 그 PC 에서는 로그인이 안 선다고 말한다)."""
    return command_of(*login_parts(hand))


def command_of(script: pathlib.Path | None, node: str | None, args: tuple[str, ...] = C.LOGIN_ARGS) -> list[str] | None:
    """입구 · node 로 입구의 명령줄(`args` — 스스로 로그인 · 돌려주기) — 하나라도 없으면 None."""
    return [node, str(script), *args] if script is not None and node is not None else None


def call(hand: pathlib.Path | None, at: datetime, args: tuple[str, ...], timeout: int) -> tuple[dict[str, Any], int | None, str]:
    """입구 한 번을 사람 없는 꼴로 부른다(사람이 쳐야 하는 자리에서는 입구가 기다리지 않고 끝난다). 내는 것 — ({at, ok, said?}, 종료 값 · 못
    불렀으면 None, 표준 출력의 끝 줄). 못 섰으면 `said` 에 입구의 끝말(표준 오류의 끝 줄)이나 까닭을 줄여 싣는다."""
    def failed(said: str, code: int | None = None, out: str = "") -> tuple[dict[str, Any], int | None, str]:
        """입구가 못 한 끝 — 그 끝말을 줄여 싣는다."""
        return {"at": tm.utc_stamp(at), "ok": False, "said": said[:C.LOGIN_SAID_CHARS]}, code, out
    script, node = login_parts(hand)
    if script is None:
        return failed("로그인 입구(스킬 ep-login)를 못 찾았다")
    if node is None:
        return failed("node 를 못 찾았다")
    try:
        done = subprocess.run(command_of(script, node, args), capture_output=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, **P.quiet())
    except subprocess.TimeoutExpired as exc:
        keep_said(at, args, None, exc.stderr or b"")
        return failed(f"로그인 입구가 {timeout}초 안에 안 끝났다")
    except OSError as exc:
        return failed(f"{type(exc).__name__}: {exc}")
    keep_said(at, args, done.returncode, done.stderr)
    out = end_line(done.stdout.decode("utf-8", "replace"))
    if done.returncode == 0:
        return {"at": tm.utc_stamp(at), "ok": True}, 0, out
    return failed(end_line(done.stderr.decode("utf-8", "replace")) or f"로그인 입구가 종료 {done.returncode} 로 끝났다", done.returncode, out)


def keep_said(at: datetime, args: tuple[str, ...], code: int | None, said: bytes) -> None:
    """입구가 한 판에 낸 말(표준 오류 — 걸음마다 한 줄) 전부를 사용자 폴더의 `LOGIN_LOG_FILE` 에 머리 줄과 함께 잇는다. 장부에는 끝말 한 줄만
    들어, 어느 걸음에서 멈췄나는 이 말에만 남는다. 날이 바뀐 뒤 첫 판은 새로 쓴다. `code` 는 종료 값 · 시한에 끊겼으면 None. 못 쓰면 넘어간다 —
    남기기가 로그인을 막지 않는다."""
    path = home() / C.LOGIN_LOG_FILE
    try:
        fresh = not path.is_file() or tm.seoul(tm.utc_now(), "%Y-%m-%d") != tm.seoul(datetime.fromtimestamp(path.stat().st_mtime).astimezone(), "%Y-%m-%d")
        head = f"── {tm.seoul(at, '%Y-%m-%d %H:%M:%S')} · {' '.join(args)} · " + ("시한에 끊겼다" if code is None else f"종료 {code}") + " ──\n"
        with path.open("w" if fresh else "a", encoding="utf-8") as f:
            f.write(head + said.decode("utf-8", "replace").rstrip() + "\n")
    except OSError:
        pass


def sign_in(hand: pathlib.Path | None, at: datetime) -> dict[str, Any]:
    """스스로 로그인 한 번 — 내는 것 — {at, ok: True} 나 {at, ok: False, said}. 입구가 사람의 평소 Edge 로그인으로 섰으면(`borrowed`) `ordinary`
    를 참으로 단다 — 포트 창이 로그인하지 않아 돌려줄 것이 없다."""
    got, code, out = call(hand, at, C.LOGIN_ARGS, C.LOGIN_TIMEOUT_S)
    if code == 0 and borrowed(out):
        got["ordinary"] = True
    return got


def borrowed(out: str) -> bool:
    """입구가 낸 세션 파일(`out` — 표준 출력의 끝 줄)이 사람의 평소 Edge 쿠키로 선 것인가 — 그 파일에 포트 칸(`SESSION_PORT_KEY`)이 없다(ep-login 의
    `session_file.js` 가 포트 Edge 에서 받은 세션에만 그 칸을 적는다). 파일을 못 읽으면 False — 돌려줄 로그인으로 둔다(전처럼)."""
    try:
        data = json.loads(pathlib.Path(out).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and C.SESSION_PORT_KEY not in data


def give_back(hand: pathlib.Path | None, at: datetime) -> dict[str, Any]:
    """사람의 로그인을 돌려준다 — 같은 입구의 돌려주는 문(`GIVE_BACK_ARGS`) 한 번: 평소 Edge 에 로그인을 다시 열고 쓸모가 끝난 EP 탭을 닫는다.
    내는 것 — {at, ok: True, line: 끝 줄} · 못 했으면 {at, ok: False, said}."""
    got, _, out = call(hand, at, C.GIVE_BACK_ARGS, C.GIVE_BACK_TIMEOUT_S)
    if got["ok"]:
        got["line"] = out[:C.LOGIN_SAID_CHARS]
    return got
