"""업무 모드의 대화를 이 PC 의 Claude Code 로 잇는 손가락 — 이 도구에만 있는 깃발과, 그것이 내는 사건 줄을 읽는 법. 띄우지 않는다.

    ready()                              # 로그인 말고 더 볼 것이 있나 — 이 도구는 없다
    line = talk(cli, session, new, look, source, cwd) · judge(cli, guide)      # 대화 한 차례의 명령줄 · 글 하나(``guide``)대로 가르는 판의 명령줄. 모델 자리는 비었다
    attached(pictures)                   # 글에 자리를 적어 둔 그림들을 보게 하는 인자
    opening(copied) · judge_head(guide)  # 새 대화의 첫 말 · 가를 말 앞에 싣는 글
    copied(source) · at_desk(session)    # 복제가 설 번호 · 자리에서 그 대화를 여는 인자
    env(given) · over(session, given) · record(session)      # 자식의 환경 · 맺었다고 알리기 · 그 대화의 기록 파일
    usual(cli) · model_args(model) · model_of(session)       # 늘 쓰는 모델의 인자(시도할 차례) · 고른 모델의 인자 · 그 대화가 쓰는 모델(모르면 "")
    model = pick(want, now) · offers()   # 고르신 말에 맞는 모델(없으면 Failed) — 가벼운 쪽은 한 단계씩이다 · 고를 수 있는 것
    got = Reader(pictured).heard(event)  # 사건 하나를 ``Heard`` 로 · 프로그램이 끝나면 ``ended(code)``. ``pictured`` 는 이 차례에 그림을 붙였나
    SQUEEZE · squeeze(session, model, cwd, env)      # 대화를 요약해 두라는 말 · 그런 말이 없는 명령줄(``SQUEEZE`` 가 빈 도구)이 대신 드는 손. ``model`` 은 모델의 인자
    REFUSED · NO_SESSION · REASONS       # 그 모델을 안 내준다 · 그 대화가 없다 · 그 밖의 아는 까닭

자리에서 쓰는 설정(규범 · 스킬 · 훅 · 허락) 그대로 뜬다 — 같은 허락으로 띄우는 깃발은 일일 보고의 ``talk_line`` 이 든다. 여기서 빼는 것은 앱의 물음 창(AskUserQuestion)
하나다 — 화면 없는 판에는 그 답을 줄 사람이 없다.
"""

from __future__ import annotations

import http.client
import json
import pathlib
import re
import uuid
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

import agent_run as B
from agent_codex import SPENT
from agent_model import table
from agent_work_heard import Heard, stage
from agent_work_pick import BETTER, BOTTOM, CLAUDE, HOME, LIGHTER, TOP, family
from agent_work_seat import seat, seat_file, settings_file
import talk_line as TL  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
import unattended_const as C
from brief_const import CLI_CLAUDE, FOR_TASKS
from launch_base import Cli, Line

NAME, KIND = CLAUDE, CLI_CLAUDE
SQUEEZE = "/compact"      # 대화를 요약해 두라는 말 — 여느 말처럼 한 차례로 넘긴다
WINDOW = {"env": {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(B.CONTEXT_MOST)}}      # 설정 파일로 준다 — 자식의 환경이나 ``--autocompact`` 로 주면 홈 설정의 ``env`` 가 이긴다
LOOK = ("--tools", "Read,Glob,Grep", "--strict-mcp-config")       # 보기만 하는 차례 — 읽고 찾는 도구만 있다. 바꾸는 도구도 MCP 도 없다
JUDGE = ("--safe-mode", "--tools", "", "--strict-mcp-config", "--no-session-persistence")      # 말뜻 하나를 가르는 판 — 규범도 도구도 기록도 없다
MODELS = tuple(family for family, app in HOME.items() if app == CLAUDE)      # 명령줄이 받는 별칭, 높은 것부터 — 가리키는 판은 Claude 가 정한다
REFUSED = re.compile(r"issue with the selected model", re.I)
NO_SESSION = re.compile(r"no conversation found", re.I)
RETURNS, OVER_PATH, OVER_S = "; returns", "/runner-wait", 0.5      # 회사 프록시(posco/pgpt-proxy/opus5_proxy.py)와 맺은 글자 — ``RUNNER_RETURNS`` · ``RUNNER_WAIT_PATH``. 끝은 알림 한 번을 기다리는 초
REASONS = (SPENT,
           (re.compile(r"not logged in|/login|oauth|\b401\b|invalid api key|authentication", re.I),
            "Claude 가 로그인이나 회사 키를 받아 주지 않습니다. 회사 키를 쓰시면 키가 회수됐을 수 있고, 아니면 PC 에서 Claude 를 열어 다시 로그인하셔야 합니다."),
           (re.compile(r"usage limit|hit your .{0,20}limit|rate limit|\b429\b|budget", re.I), "Claude 사용 한도가 찼습니다. 한도가 풀린 뒤 다시 적어 주세요."))


def ready() -> None:
    """로그인이 풀렸나는 띄워 봐야 안다 — 그때 ``REASONS`` 가 말한다."""


def opening(copied: bool) -> str:
    """새 대화의 첫 말 앞에 싣는 글 — 이 자리를 알리는 글은 깃발(``talk``)이 싣는다. 복제한 대화에는 그 깃발이 안 먹는다: 처음 열릴 때의 시스템 글을 그대로 쓴다(잰 것은
    ``references/SOURCES.md``). 그래서 첫 말에 싣는다."""
    return f"{seat(table(KIND, 'deep'))}\n---\n\n" if copied else ""


def talk(cli: Cli, session: str, new: bool, look: bool, source: str, _cwd: pathlib.Path) -> Line:
    """``source`` 가 있으면 그 대화를 복제한 것으로 연다. 원래 기록은 그대로다."""
    opens = [*(["--resume", source, "--fork-session"] if source else []), "--session-id", session]
    return Line([str(cli.path), *TL.base_args(KIND), *(LOOK if look else ())],
                ["--settings", str(settings_file(json.dumps(WINDOW))), "--disallowedTools", "AskUserQuestion", "--append-system-prompt-file", str(seat_file(table(KIND, "deep"))), *(opens if new else TL.resumed_args(KIND, session))])


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    """그림은 Claude 가 Read 로 연다 — 작업 폴더 밖이라, 허락을 묻는 설정의 PC 에서는 그 폴더를 열어 주어야 읽는다."""
    return [arg for folder in dict.fromkeys(p.parent for p in pictures) for arg in ("--add-dir", str(folder))]


def judge(cli: Cli, guide: pathlib.Path) -> Line:
    return Line([str(cli.path), *TL.BASE[KIND], *JUDGE, "--system-prompt-file", str(guide)], [])


def judge_head(_guide: pathlib.Path) -> str:
    return ""


def copied(source: str) -> str:
    """``source`` 의 복제가 설 새 번호 — 복제는 첫 말과 함께 된다(``talk``)."""
    return str(uuid.uuid4())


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


def record(session: str) -> pathlib.Path | None:
    return next((pathlib.Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl"), None)


# ── 모델 ───────────────────────────────────────────────────────────────────

def usual(cli: Cli) -> list[list[str]]:
    return TL.tries_of(FOR_TASKS, cli)


def model_args(model: str) -> list[str]:
    return ["--model", model]


def model_of(_session: str) -> str:
    return ""


def pick(want: str, now: str) -> str:
    if want == BETTER:
        best = table(KIND, "deep")
        if best not in MODELS or family(now) in MODELS[:MODELS.index(best) + 1]:
            raise B.Failed(TOP.format(app=NAME))
        return best
    if want == LIGHTER:
        below = MODELS[MODELS.index(family(now)) + 1:] if family(now) in MODELS else (table(KIND, "errand"),)
        if not below:
            raise B.Failed(BOTTOM.format(app=NAME))
        return below[0]
    if want in MODELS or want.startswith("claude-"):
        return want
    raise B.Failed(f"{NAME} 에는 그 모델이 없습니다")


def offers() -> list[str]:
    return list(MODELS)


class Reader:
    def __init__(self, _pictured: bool = False) -> None:
        self._said = ""

    def heard(self, e: dict[str, Any]) -> Heard:
        """사건 하나 — 뒤에서 돌린 일이 끝나 스스로 다시 말하면 ``result`` 가 한 판에 여럿 온다. 하위 에이전트의 일은 지나친다."""
        if e.get("type") == "result":
            told = e.get("result") or " ".join(map(str, e.get("errors") or [])) or ("" if not e.get("is_error") else str(e.get("subtype")))
            return Heard(failed=told) if e.get("is_error") else Heard(answer=told)
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            parts = (e.get("message") or {}).get("content") or []
            self._said = next((c["text"] for c in reversed(parts) if c.get("type") == "text" and c.get("text")), self._said)
            for c in reversed(parts):
                if c.get("type") == "tool_use":
                    return Heard(doing=stage(str(c.get("name") or ""), c.get("input")), said=self._said)
        return Heard()

    def ended(self, code: int) -> Heard:
        return Heard(failed=f"종료 값 {code}") if code else Heard()
