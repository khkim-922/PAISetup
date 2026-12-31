"""파견의 대화를 이 PC 의 Claude Code 로 잇는 손가락 — 이 도구에만 있는 깃발과, 그것이 내는 사건 줄을 읽는 법. 띄우지 않는다.

    ready()                              # 로그인 말고 더 볼 것이 있나 — 이 도구는 없다
    line = dispatched(cli, session, new, got, fenced, seat, cwd) · opens(글)      # 대화 한 차례의 명령줄 — 모델 자리는 비었다. ``got`` 은 건 조건(``launch_options.Options``), ``seat`` 은 자리 글의 파일 · 그 글을 첫 말 앞에 실어야 하는 앱이면 그 글
    attached(pictures)                   # 글에 자리를 적어 둔 그림들을 보게 하는 인자
    at_desk(session)                     # 자리에서 그 대화를 여는 인자
    env(given) · over(session, given) · record(session)      # 자식의 환경 · 맺었다고 알리기 · 그 대화의 기록 파일
    usual(cli) · model_args(model) · effort_args(effort, args)     # 늘 쓰는 모델의 인자(시도할 차례) · 파견서에 적힌 모델 · 그 모델의 인자(``args``)에 붙일 노력 정도의 인자
    model = pick(want) · efforts(model)  # 파견서에 적힌 말에 맞는 모델(없으면 Failed) · 그 모델에서 고를 수 있는 노력 정도
    got = Reader(pictured).heard(event)  # 사건 하나를 ``Heard`` 로 · 프로그램이 끝나면 ``ended(code)``. ``pictured`` 는 이 차례에 그림을 붙였나
    SQUEEZE · SILENT                     # 대화를 요약해 두라는 말 · 그 말에 답을 안 내는 도구인가
    warm(session, last)                  # 쉬는 대화를 요약해 둘 때(초) — (이때부터, 캐시가 식는 때). ``last`` 는 마지막 차례가 끝난 때. 안 하는 도구면 None
    FRONT · rereads(session)             # 앞말보다 앞에 서는 깃발 · 그것이 바뀌면 그 대화의 앞말을 처음부터 다시 읽나
    ran(row)                             # 기록의 한 줄이 이 도구의 답이면 그 답을 낸 (모델, 노력 정도)
    REFUSED · NO_SESSION · REASONS       # 그 모델을 안 내준다 · 그 대화가 없다 · 그 밖의 아는 까닭

같은 허락으로 띄우는 깃발은 일일 보고의 ``talk_line`` 이 든다. 앱의 물음 창(AskUserQuestion)은 뺀다 — 화면 없는 판에는 그 답을 줄 사람이 없다.
"""

from __future__ import annotations

import http.client
import json
import pathlib
import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

import agent_run as B
from dispatch_heard import SPENT, Heard, noted
from dispatch_model import EFFORTS
import talk_line as TL  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
import unattended_const as C
from brief_const import CLI_CLAUDE, FOR_TASKS
from launch_base import Cli, Line
from launch_options import Options

NAME, KIND = "Claude", CLI_CLAUDE
SQUEEZE, SILENT = "/compact", False      # 대화를 요약해 두라는 말 — 여느 말처럼 한 차례로 넘긴다
RESTS_S, COLD_S = 15 * 60, 18 * 60      # 끝은 회사 프록시가 쉬는 대화의 캐시를 데워 두는 데까지다. 개인 구독의 캐시는 그보다 오래 산다
WINDOW = {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(B.CONTEXT_MOST)}      # 설정 파일로 준다 — 자식의 환경이나 ``--autocompact`` 로 주면 홈 설정의 ``env`` 가 이긴다
MODELS = ("fable", "opus", "sonnet", "haiku")      # 명령줄이 받는 별칭 — 가리키는 판은 Claude 가 정한다
REFUSED = re.compile(r"issue with the selected model", re.I)
NO_SESSION = re.compile(r"no conversation found", re.I)
FRONT = re.compile(r"--tools ")      # 앞말보다 앞에 서는 깃발
REWRITES = re.compile(r"-[34]-|sonnet-5(?!-\d\b)")      # 도중에 바꾼 도구를 앞말 뒤에 덧붙이지 못하고 도구 목록째 다시 적는 모델
RAN = re.compile(r'"model": ?"(claude-[^"]+)"')
RETURNS, OVER_PATH, OVER_S = "; returns", "/runner-wait", 0.5      # 회사 프록시(posco/pgpt-proxy/opus5_proxy.py)와 맺은 글자 — ``RUNNER_RETURNS`` · ``RUNNER_WAIT_PATH``. 끝은 알림 한 번을 기다리는 초
REASONS = (SPENT,
           (re.compile(r"not logged in|/login|oauth|\b401\b|invalid api key|authentication", re.I),
            "Claude 가 로그인이나 회사 키를 받아 주지 않습니다. 회사 키를 쓰시면 키가 회수됐을 수 있고, 아니면 PC 에서 Claude 를 열어 다시 로그인하셔야 합니다."),
           (re.compile(r"usage limit|hit your .{0,20}limit|rate limit|\b429\b|budget", re.I), "Claude 사용 한도가 찼습니다. 한도가 풀린 뒤 다시 적어 주세요."))


def ready() -> None:
    """로그인이 풀렸나는 띄워 봐야 안다 — 그때 ``REASONS`` 가 말한다."""


def dispatched(cli: Cli, session: str, new: bool, got: Options, _fenced: bool, seat: pathlib.Path, _cwd: pathlib.Path) -> Line:
    settings = seat.with_name("settings.json")
    settings.write_text(json.dumps({**got.settings, "env": {**got.settings.get("env", {}), **WINDOW}}, ensure_ascii=False), encoding="utf-8")
    asks = [] if "--tools" in got.args else ["--disallowedTools", "AskUserQuestion"]      # 보일 도구를 댄 판에는 물음 창이 처음부터 없다
    return Line([str(cli.path), *TL.base_args(KIND), *got.args, *asks],
                ["--settings", str(settings), "--append-system-prompt-file", str(seat), *(["--session-id", session] if new else TL.resumed_args(KIND, session))])


def opens(_seat: str) -> str:
    return ""


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    """그림은 Claude 가 Read 로 연다 — 작업 폴더 밖이라, 허락을 묻는 설정의 PC 에서는 그 폴더를 열어 주어야 읽는다."""
    return [arg for folder in dict.fromkeys(p.parent for p in pictures) for arg in ("--add-dir", str(folder))]


def at_desk(session: str) -> list[str]:
    return TL.resumed_args(KIND, session)


def env(given: dict[str, str]) -> dict[str, str]:
    """회사 프록시를 지나는 요청에만 선 표 머리(``launch_base.child_env``)에 「사람이 돌아온다」를 붙인다 — 말마다 프로그램이 꺼져도 프록시가 대화의 캐시를 데워 둔다."""
    head = f"{C.RUNNER_HEADER}: "
    lines = [line + RETURNS if line.startswith(head) else line for line in given.get(C.CUSTOM_HEADERS_ENV, "").splitlines()]
    return {**given, C.CUSTOM_HEADERS_ENV: "\n".join(lines)} if lines else given


def over(session: str, given: dict[str, str]) -> None:
    """맺은 대화라고 회사 프록시에 알린다 — 더 데우지 않게. 프록시가 없거나 못 닿으면 그만둔다: 그때는 프록시가 제 횟수에서 멈춘다."""
    if not given.get(C.CUSTOM_HEADERS_ENV, "").endswith(RETURNS):
        return
    at = urlsplit(given[C.BASE_URL_ENV])
    door = http.client.HTTPConnection(at.hostname or "", at.port, timeout=OVER_S)
    try:
        door.request("POST", OVER_PATH, json.dumps({"session": session, "over": True}).encode("utf-8"), {"Content-Type": "application/json"})
        door.getresponse().read()
    except (OSError, http.client.HTTPException):
        pass
    finally:
        door.close()


def warm(_session: str, last: float) -> tuple[float, float]:
    return last + RESTS_S, last + COLD_S


def rereads(session: str) -> bool:
    path = record(session)
    ran = RAN.findall(path.read_text(encoding="utf-8", errors="replace")) if path else []
    return bool(ran) and bool(REWRITES.search(ran[-1].replace(".", "-")))


def record(session: str) -> pathlib.Path | None:
    return next((pathlib.Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl"), None)


# ── 모델 ───────────────────────────────────────────────────────────────────

def usual(cli: Cli) -> list[list[str]]:
    return TL.tries_of(FOR_TASKS, cli)


def model_args(model: str) -> list[str]:
    return ["--model", model]


def effort_args(effort: str, _model: list[str]) -> list[str]:
    return ["--effort", effort]


def ran(e: dict[str, Any]) -> tuple[str, str] | None:
    return (e["message"]["model"], e["effort"]) if e.get("type") == "assistant" and e.get("effort") and not e.get("isSidechain") else None


def efforts(_model: str) -> list[str]:
    """그 모델에 없는 정도면 명령줄이 그 아래 되는 것으로 낮춘다."""
    return list(EFFORTS)


def pick(want: str) -> str:
    if want in MODELS or want.startswith("claude-"):
        return want
    raise B.Failed(f"{NAME} 에는 그 모델이 없습니다")


class Reader:
    def __init__(self, _pictured: bool = False) -> None:
        pass

    def heard(self, e: dict[str, Any]) -> Heard:
        """사건 하나 — 뒤에서 돌린 일이 끝나 스스로 다시 말하면 ``result`` 가 한 판에 여럿 온다. 하위 에이전트의 일은 지나친다."""
        if e.get("type") == "result":
            told = e.get("result") or " ".join(map(str, e.get("errors") or [])) or ("" if not e.get("is_error") else str(e.get("subtype")))
            return Heard(failed=told) if e.get("is_error") else Heard(answer=told)
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            parts = (e.get("message") or {}).get("content") or []
            used = [c for c in parts if c.get("type") == "tool_use"]
            return Heard(used=bool(used), doing=noted(used[-1].get("input")) if used else "",
                         said="\n".join(str(c.get("text") or "") for c in parts if c.get("type") == "text"))
        return Heard()

    def ended(self, code: int) -> Heard:
        return Heard(failed=f"종료 값 {code}") if code else Heard()
