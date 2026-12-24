"""맡긴 일 — 보고 창에서 사람이 골라 맡긴 일들을 작업 폴더에서 명령줄(claude · copilot) 한 번으로 차례로 하게 뒤에 띄우고, 도는 동안 일마다의 끝을
프로그램이 읽는 기록으로 낸다. 사람 없는 실행의 입구 하나다 — 어느 모듈도 이 파일을 싣지 않는다.

    python -X utf8 -I handed.py start --tasks <맡긴 일 JSON> [--work <작업 폴더>] [--claude <claude> | --copilot <copilot>] [--hand <mail.py>] [--dir <사용자 폴더>]
    python -X utf8 -I handed.py show --id <맡긴 판> [--dir <사용자 폴더>]
    python -X utf8 -I handed.py list [--dir <사용자 폴더>]
    python -X utf8 -I handed.py watch --id <맡긴 판> [--dir <사용자 폴더>]          지킴이 — start 가 떼어 띄운다

start — 맡긴 일을 받아 기록을 곧 쓰고 지킴이를 떼어 띄운 뒤 기다리지 않고 기록 하나(JSON)를 낸다. 지킴이가 사내 세션을 한 번 보고(없으면 — 오늘
    이 PC 가 로그인을 돌려준 뒤면 잠깐 다시 로그인하고(`loan.lend`), 아니면 claude 를 안 띄우고 로그인으로 맺는다), claude 를 작업 폴더에서 세션을 남긴 채 띄워 그 출력을 때와 함께 받아 적고, 끝나면 까닭을 적고 세션을 놓는다(`loan.release` —
    빌린 로그인은 쓰는 일이 더 없으면 곧 돌려준다).
    실행이 결과 글만 쓰고 맺어 손대지 않은 일이 남으면 같은 세션을 한 번 이어 남은 일을 하게 한다(`untouched` · `RESUME_MOST`).
    명령줄은 보고와 같은 자리(`launch_base.pick_cli`)가 고른다. claude 는 사람의 평소 설정으로 돌고, copilot 은 묻지 않는 판이라 허락 없는
    것을 다 거절해, 셸을 입구(`brief_hand`) 한 이름만 열고 그 입구가 회사 손만 「아무 인자나」로 연 권한 파일(판 폴더)로 거른다.
show — 그 판의 지금 기록(JSON 하나). list — 아직 도는 판의 기록(줄마다 JSON 하나). 판의 폴더는 사용자 폴더의 `daily-brief-handed/` 에
    선다. `--dir` 이 없으면 사용자 폴더를 곁의 스캔(`scan.py status --json`)에 묻는다.

이 손은 일의 글을 읽어 무엇을 가르지 않는다 — 받은 것을 그대로 넘기고, 돌아온 것을 그대로 적는다. 일마다의 끝은 실행이 결과 글의 첫 줄에
다는 표지(`MARK`)에서 읽는다 — 흐름에는 일을 가르는 다른 표가 없다. Copilot 의 흐름은 읽는 자리에서 claude 의 꼴로 옮겨 읽는다(`as_claude`). 입력 · 기록의 칸과 상태 낱말은 `references/DESIGN.md` 「맡긴 일의 파일과 기록」 표가
든다.

종료 값 — 0 됐다 · 2 인자가 틀렸다(맡긴 일 파일의 꼴 · 그런 판이 없다) · 5 띄울 수 없다(작업 폴더 · 명령줄 · 메일 손이 없다 — 기록을 안 쓴다).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timedelta
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
from secretary_base import utf8_out  # noqa: E402
from app_choice import wanted  # noqa: E402
import asks as A  # noqa: E402 — 작업 폴더 읽기 · 걷는 표지는 보고 창의 여는 손과 한 벌이다
import brief_schedule as S  # noqa: E402
import claude_launch as L  # noqa: E402
# 일의 상태 · 판의 끝 낱말 — 바탕이 든다(도는 판의 `end` 는 null)
from brief_const import (RUN_CUT as CUT, RUN_DIED as DIED, RUN_FINISHED as FINISHED, RUN_LOGIN as LOGIN, TASK_ASKED as ASKED,  # noqa: E402
                         TASK_DOING as DOING, TASK_DONE as DONE, TASK_FAILED as FAILED, TASK_UNKNOWN as UNKNOWN, TASK_WAITING as WAITING)
import clock as tm  # noqa: E402
import launch_base as LB  # noqa: E402
import loan as LN  # noqa: E402
from detach import start_detached  # noqa: E402
import proc_base as P  # noqa: E402
import scan_door as D  # noqa: E402
import session_login as SL  # noqa: E402
import unattended_const as C  # noqa: E402
import unattended_store as st  # noqa: E402

# ── 이름 붙은 값 ─────────────────────────────────────────────────────────────────
FORMAT = 1                                   # 기록의 꼴 번호 — 칸의 뜻을 바꾸면 올린다(읽는 창이 모르는 판을 안 그린다)
MADE_DIR = "맡기신 일"                       # 작업 폴더 안 — 실행이 지어 드린 파일(문서 · 표)의 자리. 판을 걷어도(`prune`) 남는다
FILES_DIR = "handed"                         # 작업 폴더 안 — 판마다 그 실행이 쓰는 파일(메일 본문 따위)의 자리
RUN_FILE, TASKS_FILE, PROMPT_FILE, RESUME_FILE = "run.json", "tasks.json", "prompt.txt", "prompt-resume.txt"
RESUME_MOST = 1                              # 표지만 쓰고 차례를 마쳐 끝난 실행을 같은 세션으로 잇는 수 — 이어도 또 멈추면 남은 일은 못 함으로 맺는다
STREAM_FILE = "stream.jsonl"                 # claude 의 출력 한 줄마다 {t: 받은 때, line: 그 줄} — 지킴이가 받는 대로 덧붙인다
ERR_FILE, WATCH_LOG = "claude-stderr.log", "watch.log"
PROMPT_TEXT = HERE / "handed-run.md"         # 실행이 받는 글의 틀 — 사람이 읽고 고치는 자리
CEILING_S = 90 * 60                          # 한 판의 claude 가 이보다 오래 돌면 멈춘 것으로 보고 끊는다 — 값이 정해진 일은 몇십 초지만, 자료를 모아 문서를
                                             # 짓는 일은 하나에 십여 분도 가고 한 판에 여럿이 든다
STALE_S = CEILING_S + 3 * C.HAND_TIMEOUT_S + 120   # 끝이 안 적힌 판이 이보다 오래됐으면 지킴이 번호를 남이 받았어도 죽은 것으로 본다 —
                                                    # 지킴이의 가장 긴 판: 띄우기 전 · 잇기 전 · 맺기 전의 세션 보기 셋과 claude 의 천장, 출력 거두기
START_GRACE_S = 120                          # 지킴이가 제 번호를 적기 전의 틈 — 이 안에는 번호가 없어도 도는 판이다
KEEP_DAYS = 30                               # 끝난 판을 두는 날 — Claude Code 가 세션을 두는 기본(cleanupPeriodDays)과 같다. 넘으면 이어 갈 대화가 없다
TAIL_CHARS = 400                             # 죽은 판의 출력에서 옮겨 두는 끝 글자 수
# 띄울 claude 가 세션에 적는 띄운 쪽의 이름 — 그 세션은 사람이 VS Code 에서 이어 갈 대화다. 이 값을 안 주면 `claude -p` 는 세션을 프로그램의
# 것(`sdk-cli`)으로 적고, VS Code 확장은 그런 세션(`sdk-*`)을 창의 세션 목록에서 빼 `session=` 주소가 그 대화를 못 찾고 새 대화를 연다.
# `sdk-*` 가 아닌 값이면 목록에 든다 — 띄운 이를 그대로 댄다. 우회다: 이 환경값은 Claude Code 문서에 없고 CLI · 확장 2.1.330 에서 잰 꼴이다.
# 확장이 `-p` 세션을 목록에 넣거나 문서가 사람이 이을 세션을 적는 길을 내면 걷는다
ENTRYPOINT_ENV, ENTRYPOINT = "CLAUDE_CODE_ENTRYPOINT", "daily-brief-handed"
# 띄우는 꼴 — 권한 깃발 · 도구 · 모델을 안 준다: 사람의 설정이 그대로 실려 대화에서 시킨 것과 같은 판이 된다. 세션은 남긴다(이어 갈 대화)
CLAUDE_ARGS = ("-p", "--output-format", "stream-json", "--verbose")
# Copilot 의 꼴(사람이 대화를 다 허락하는 모드로 정해 둔 PC — `claude_launch.copilot_open`) — 그 허락을 깃발로 옮긴다: claude 판처럼 대화와 같은 판이다
COPILOT_OPEN_ARGS = ("--no-ask-user", "--output-format", "json", "--allow-all")
# Copilot 의 꼴(그 밖의 PC) — 사람의 설정(지시 글 · 스킬)은 싣되, 묻지 않고(-p 와 같다) 흐름을 JSON 줄로 낸다. 도구는 읽기 · 셸 · 편집만 보이고, 셸은
# 입구 한 이름만 · 쓰기는 그 판의 파일 자리(띄우는 폴더) 안만 허락한다 — 임시 폴더도 뺀다. 세션은 남긴다(이어 가기)
COPILOT_ARGS = ("--no-ask-user", "--output-format", "json", "--available-tools", *C.COPILOT_TOOLS, *C.COPILOT_EDIT_TOOLS,
                "--allow-tool", C.COPILOT_GATE_RULE, "--allow-tool", "write", "--disallow-temp-dir")
# ⚠ Copilot 의 편집 도구는 띄운 폴더와 `--add-dir` 로 더한 폴더에 다 쓴다 — 손 스킬 폴더를 더하면 입구가 「아무 인자나」로 연 손(scripts)
#   자체를 고칠 수 있다. 그래서 스킬 글은 판 폴더의 이 자리에 사본(SKILL.md · references)으로 떠서 그것만 더한다
DOCS_DIR = "skills"

# 결과 글 첫 줄의 표지 — 「[일 2 · 됨]」. 낱말이 그 일의 상태다. 실행이 받는 글(`handed-run.md` 의 `{marks}` · `{close}` · `{next}`)은
# 이 낱말로 채운다(`prompt_of`) — 표지 곁의 말(`MARK_NOTES`)도 함께
MARK_WORDS = {"됨": DONE, "여쭐 것": ASKED, "못 함": FAILED, "확인 안 됨": UNKNOWN}
MARK_NOTES = {UNKNOWN: "바꾸는 부름을 했는데 됐는지 모를 때"}
CLOSE_WORD = "맺음"                          # 「[맺음]」 — 여러 일을 묶는 맺는 글의 머리. 그 뒤 글은 어느 카드에도 안 붙는다
NEXT_WORD = "넘어감"                         # 「[넘어감]」 — 다음 일로 넘어간다는 말의 머리. 맺는 글처럼 그 뒤 글은 어느 카드에도 안 붙는다
MARK = re.compile(r"^[ \t>*_#`]*\[\s*(?:일\s*(\d{1,3})\s*[·:|-]\s*(" + "|".join(MARK_WORDS) + r")|(" + CLOSE_WORD + "|" + NEXT_WORD
                  + r"))\s*\][ \t*_`]*(.*)$", re.M)
# 결과의 꼴 — 표지 아래 글이 JSON 객체 하나(코드 블록 하나로 감싸도 된다)이고 칸이 이 꼴일 때만 `result` 로 싣는다. 아니면 글 그대로다 —
# 고쳐 읽지 않는다(창은 그 글을 온 그대로 보인다). 칸의 뜻은 `references/DESIGN.md` 「맡긴 일」 기록 표
RESULT_FENCE = re.compile(r"^```(?:json)?[ \t]*\n(.*)\n```$", re.S)
RESULT_KEYS, ITEM_KEYS = {"said", "facts", "items", "more"}, {"label", "unid", "note"}
EXIT_OK, EXIT_ARGS, EXIT_CANNOT = 0, 2, 5
STREAMED = "_streamed"                       # `run_state` 가 죽은 판의 흐름을 읽었으면 그 (맡긴 일, 흐름) 을 드는 칸 — 기록 파일 · 내보이는 기록에는 안 선다
RUN_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")   # 맡긴 때(서울) · 겹치지 않게 붙인 여섯 글자


class Refused(Exception):
    """맡길 수 없다 — `code` 는 종료 값, `body` 는 낼 JSON."""

    def __init__(self, code: int, body: dict[str, Any]):
        super().__init__(body.get("message", ""))
        self.code, self.body = code, body


# ── 작업 묶음 — 지킴이가 죽으면 claude 도 함께 끝난다 ─────────────────────────────────
JOB_EXTENDED_LIMIT = 9                       # JobObjectExtendedLimitInformation
JOB_KILL_ON_CLOSE = 0x2000                   # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE — 마지막 손잡이가 닫히면 묶음 안을 다 끝낸다


class Job:
    """윈도의 작업 묶음 하나 — 지킴이가 저를 넣고 claude 를 띄우면 claude 와 그 아래가 함께 든다. 손잡이는 지킴이만 쥐어, 지킴이가 어떻게든
    죽으면 OS 가 묶음 안을 끝낸다 — 기록이 「멈췄다」를 말하는데 claude 가 뒤에서 일을 이어 하는 판이 없다. 맺을 때는 `disarm` 으로 그 깃발을
    걷고 나간다 — 일이 띄운 창(처음 뜬 브라우저 따위)이 지킴이와 함께 닫히지 않게. 윈도가 아니거나 묶음을 못 지으면 `armed` 가 거짓이다."""

    def __init__(self) -> None:
        self.handle, self.armed = None, False
        if sys.platform != "win32":
            return
        import ctypes
        import ctypes.wintypes as wt
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wt.HANDLE
        k.GetCurrentProcess.restype = wt.HANDLE
        k.AssignProcessToJobObject.argtypes = (wt.HANDLE, wt.HANDLE)
        k.SetInformationJobObject.argtypes = (wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD)
        self._k, self._ct = k, ctypes
        handle = k.CreateJobObjectW(None, None)
        if handle and self._limit(handle, JOB_KILL_ON_CLOSE) and k.AssignProcessToJobObject(handle, k.GetCurrentProcess()):
            self.handle, self.armed = handle, True

    def _limit(self, handle: Any, flags: int) -> bool:
        """묶음의 한도 깃발을 `flags` 로 바꿔 건다 — 걸었으면 True."""
        ct = self._ct

        class Basic(ct.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ct.c_int64), ("PerJobUserTimeLimit", ct.c_int64), ("LimitFlags", ct.c_uint32),
                        ("MinimumWorkingSetSize", ct.c_size_t), ("MaximumWorkingSetSize", ct.c_size_t), ("ActiveProcessLimit", ct.c_uint32),
                        ("Affinity", ct.c_size_t), ("PriorityClass", ct.c_uint32), ("SchedulingClass", ct.c_uint32)]

        class Extended(ct.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", ct.c_uint64 * 6), ("ProcessMemoryLimit", ct.c_size_t),
                        ("JobMemoryLimit", ct.c_size_t), ("PeakProcessMemoryUsed", ct.c_size_t), ("PeakJobMemoryUsed", ct.c_size_t)]
        info = Extended()
        info.BasicLimitInformation.LimitFlags = flags
        return bool(self._k.SetInformationJobObject(handle, JOB_EXTENDED_LIMIT, ct.byref(info), ct.sizeof(info)))

    def disarm(self) -> None:
        """「마지막 손잡이가 닫히면 묶음 안을 끝낸다」 깃발을 걷는다 — 걷었으면 `armed` 가 거짓이 된다."""
        if self.armed:
            self.armed = not self._limit(self.handle, 0)


# ── 맡긴 일 — 받는 꼴 ─────────────────────────────────────────────────────────────

def text_of(value: Any) -> str | None:
    """빈칸만이 아닌 글이면 그 글, 아니면 None."""
    return value if isinstance(value, str) and value.strip() else None


def read_tasks(path: pathlib.Path) -> dict[str, Any]:
    """맡긴 일 파일 → {brief, tasks: [{id, kind, line, card: {title, lines}}]}. 꼴이 아니면 `Refused(EXIT_ARGS)` — 무엇이 틀렸나를 댄다.
    값은 손대지 않는다 — 실행에 그대로 넘긴다."""
    def bad(why: str) -> Refused:
        return Refused(EXIT_ARGS, {"error": "args", "message": f"맡긴 일 파일의 꼴이 아니다 — {why}: {path}"})
    try:
        data = json.loads(path.read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise bad(f"못 읽었다({type(exc).__name__})") from None
    tasks = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(tasks, list) or not tasks:
        raise bad("tasks 가 빈 목록이거나 없다")
    out, seen = [], set()
    for n, t in enumerate(tasks, 1):
        card = t.get("card") if isinstance(t, dict) else None
        lines = card.get("lines") if isinstance(card, dict) else None
        if not (isinstance(t, dict) and text_of(t.get("id")) and text_of(t.get("kind")) and text_of(t.get("line"))):
            raise bad(f"{n}번째 일에 id · kind · line 가운데 빈 것이 있다")
        if not (isinstance(card, dict) and isinstance(card.get("title"), str) and isinstance(lines, list)
                and all(isinstance(x, str) for x in lines)):
            raise bad(f"{n}번째 일의 card 가 {{title: 글, lines: [글 …]}} 이 아니다")
        if t["id"] in seen:
            raise bad(f"id {t['id']!r} 가 겹친다")
        labels = t.get("labels", [])
        if not (isinstance(labels, list) and all(text_of(x) for x in labels)):
            raise bad(f"{n}번째 일의 labels 가 [글 …] 이 아니다")
        seen.add(t["id"])
        out.append({"id": t["id"], "kind": t["kind"], "line": t["line"], "card": {"title": card["title"], "lines": list(lines)}, "labels": list(labels),
                    **({"body": t["body"]} if text_of(t.get("body")) else {})})
    brief = data.get("brief")
    return {"brief": brief if isinstance(brief, str) else "", "tasks": out}


def work_folder(given: str | None) -> pathlib.Path:
    """작업 폴더 — `--work`, 없으면 `PAISETUP_WORK`(보고 창의 여는 손과 같은 차례 — 사용자 환경값을 먼저). 없거나 폴더가
    아니면 `Refused(EXIT_CANNOT)`."""
    raw = (given or A.work_value()).strip().strip('"')
    if not raw:
        raise Refused(EXIT_CANNOT, {"cannot": "nowork", "message": f"작업 폴더가 없습니다 — 사용자 환경값 {A.WORK_ENV} 가 비었습니다. 설치(PAI Setup)를 "
                                                                  "한 번 돌리시면 생깁니다"})
    place = pathlib.Path(os.path.expandvars(raw)).expanduser()
    if not place.is_dir():
        raise Refused(EXIT_CANNOT, {"cannot": "nowork", "message": f"작업 폴더 {place} 가 없습니다. 설치(PAI Setup)를 한 번 돌리시면 생깁니다"})
    return place.resolve()


# ── 기록 — 판마다 폴더 하나 ─────────────────────────────────────────────────────────

def run_dirs(home: pathlib.Path) -> list[pathlib.Path]:
    """판 폴더 전부 — 판 이름 꼴(`RUN_ID`)인 것만. 자리가 아직 없으면 빈 것."""
    root = home / C.HANDED_DIR
    return [d for d in root.iterdir() if d.is_dir() and RUN_ID.match(d.name)] if root.is_dir() else []


def run_dir(home: pathlib.Path, run_id: str) -> pathlib.Path:
    """그 판의 폴더."""
    return home / C.HANDED_DIR / run_id


def read_run(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 기록 — 없거나 글이 깨졌거나 꼴이 아니면 None(기다려도 안 바뀐다 — 걷기는 폴더의 때로 잰다), 있는데 못 읽으면 `st.Unreadable`."""
    if not RUN_ID.match(run_id or ""):
        return None
    try:
        data = st.read_json(run_dir(home, run_id) / RUN_FILE)
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        return None
    return data if data and data.get("format") == FORMAT else None


def read_tasks_of(here: pathlib.Path) -> dict[str, Any]:
    """그 판의 맡긴 일(start 가 한 번 쓴다) — 없으면 빈 목록, 있는데 못 읽으면 `st.Unreadable`(빈 목록으로 읽으면 일 없는 실행을 띄우거나 다 했다로 맺는다)."""
    return st.read_json(here / TASKS_FILE) or {"tasks": []}


def update_run(home: pathlib.Path, run_id: str, change: dict[str, Any]) -> dict[str, Any]:
    """기록을 다시 읽고 `change` 를 얹어 새 파일로 바꿔 끼운다 — 쓰는 것은 start 와 그 판의 지킴이뿐이라(읽는 쪽은 안 쓴다) 잠금이 없다.
    기록이 없으면 OSError, 못 읽으면 `st.Unreadable` — 빈 것에 얹어 쓰면 칸이 다 빠진 기록이 서서 그 판이 「없는 판」이 된다."""
    data = read_run(home, run_id)
    if data is None:
        raise OSError(f"맡긴 판의 기록이 없다: {run_id}")
    data.update(change)
    st.write_json(run_dir(home, run_id) / RUN_FILE, data)
    return data


def new_id() -> str:
    """새 판의 번호 — 서울 시각(초까지)과 무작위 16 진 여섯 글자."""
    return f"{tm.seoul(tm.utc_now(), '%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"


def stamp() -> str:
    """기록의 때 — UTC ISO 8601 을 천분의 일 초까지. 한 판의 때는 다 이 꼴이라 글자끼리 견줘도 시간순이다(일의 끝과 다음 부름은 1 초 안에
    붙기도 한다)."""
    return tm.utc_now().isoformat(timespec="milliseconds")


def prune(home: pathlib.Path) -> None:
    """끝난 지 `KEEP_DAYS` 가 지난 판을 걷는다 — 기록 폴더와 그 판이 작업 폴더에 쓴 파일 자리. 도는 판은 안 건드린다."""
    edge = tm.utc_now() - timedelta(days=KEEP_DAYS)
    for d in run_dirs(home):
        try:
            rec = run_state(home, d.name)
        except st.Unreadable:
            continue                                # 있는데 못 읽는 판 — 끝났는지 모르니 안 걷는다
        if rec is None:                             # 못 읽는 판 — 막 짓는 중일 수 있어 폴더의 때로만 잰다
            last = datetime.fromtimestamp(d.stat().st_mtime, tm.utc_now().tzinfo)
        else:
            last = tm.parse(str(rec.get("ended") or rec.get("started") or ""))
        if (rec is not None and rec["alive"]) or last is None or last > edge:
            continue
        files = pathlib.Path(str((rec or {}).get("files") or ""))
        if rec is not None and files.name == d.name and files.parent.name == FILES_DIR:
            shutil.rmtree(files, ignore_errors=True)
        shutil.rmtree(d, ignore_errors=True)


# ── start — 맡기고 곧 돌아온다 ───────────────────────────────────────────────────────

def start(home: pathlib.Path, tasks_path: str, work: str | None, given: dict[str, str | None], hand: str | None) -> dict[str, Any]:
    """맡긴 일 하나를 받는다 — 기록을 쓰고 지킴이를 떼어 띄운 뒤 지금 기록을 낸다. 명령줄은 준 것(`given` — 갈래 → 자리) · 쓰시는 앱 ·
    보고가 건 것 · PATH 차례로 고른다(`launch_base.pick_cli`). 못 맡기면 `Refused`(기록을 안 쓴다)."""
    handed = read_tasks(pathlib.Path(tasks_path))
    place = work_folder(work)
    setting, want = S.load(home)[0], wanted(home)
    cli = LB.pick_cli(given, S.cli_of(setting) if setting else None, want)
    if cli is None and want.picked:
        raise Refused(EXIT_CANNOT, {"cannot": "noapp", "message": f"고르신 {C.APP_NAMES[want.kind]} 의 명령줄이 이 PC 에 없거나 대답하지 않아 맡기지 "
                                                                  "못했습니다 — 창의 「보고 맞추기」에서 앱을 바꾸시거나 그 앱을 다시 깐 뒤 맡겨 주세요"})
    if cli is None:
        raise Refused(EXIT_CANNOT, {"cannot": "noclaude", "message": "띄울 명령줄을 못 찾았습니다 — Claude Code(claude)도 Copilot CLI(copilot)도 "
                                                                    "없습니다. --claude · --copilot 으로 그 자리를 줍니다"})
    mail, missing = D.mail_hand(hand)
    if mail is None:
        raise Refused(EXIT_CANNOT, {"cannot": "nohand", "message": missing})
    prune(home)
    run_id = new_id()
    here = run_dir(home, run_id)
    here.mkdir(parents=True)
    st.write_json(here / TASKS_FILE, handed)
    st.write_json(here / RUN_FILE, {"format": FORMAT, "id": run_id, "brief": handed["brief"], "started": stamp(), "work": str(place),
                                    "files": str(place / FILES_DIR / run_id), "cli": cli.kind, "program": str(cli.path), "hand": str(mail), "pid": None,
                                    "claude_pid": None, "job": None, "end": None, "ended": None, "said": "", "exit": None})
    cmd = P.python_argv(HERE / C.HANDED_ENTRY, "watch", "--id", run_id, "--dir", str(home))

    def watcher(kw: dict[str, Any]) -> None:
        with (here / WATCH_LOG).open("wb") as log:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, close_fds=True, cwd=str(here), **kw)
    failed = start_detached(watcher)
    if failed is not None:
        update_run(home, run_id, {"end": DIED, "ended": stamp(), "said": f"지킴이를 못 띄웠다 — {type(failed).__name__}: {failed}"})
    return record(home, run_id) or {}


# ── 실행이 받는 글 ──────────────────────────────────────────────────────────────────

TASK_BLOCK = """### 일 {n} — {kind}
- 누르신 줄: {line}
{body}{labels}- 카드 「{title}」 — 보고 글에 적힌 그대로(`(mail:번호)` 가 그 메일의 번호입니다):
{lines}
"""
LABELS_LINE = "- 결과의 이름표: {labels}\n"
BODY_LINE = "- 메일의 글: {path}\n"
BODY_FILE = "body-{n}.txt"                      # 메일의 글 한 편 — 그 판의 파일 자리에 이 손이 써 두고, 실행은 메일 손에 그 파일을 그대로 준다
MARK_LINES = "\n".join(f"[일 1 · {word}]" + (f"   ← {MARK_NOTES[state]}" if state in MARK_NOTES else "") for word, state in MARK_WORDS.items())


COPILOT_CALLS = """
## 회사 손을 부르는 법

이 실행의 셸에서 열린 명령은 입구 {gate} 뒤에 회사 손을 붙인 것뿐입니다 — 손마다 아래 머리를 경로와 따옴표까지 그대로 쓰고, 「…」 자리에 그 스킬 글이 적은 인자를 둡니다. {gate} 로 시작하지 않는 명령은 막혀 있습니다. 손을 부르는 꼴과 인자는 각 스킬의 글({skills})이 듭니다 — 스킬 글의 명령 머리(python -X utf8 -I "<이 스킬>/scripts/…")는 아래 머리로 바꿔 씁니다.
{commands}
글을 표준 입력으로 줘야 하는 자리(heredoc)는 PowerShell 의 here-string 을 파이프로 줍니다 — 첫 줄 「@'」와 끝 줄 「'@」 사이에 글을 두고, 끝 줄 뒤에 「 | {gate} <머리> …」를 붙입니다. 한 부름에는 {gate} 하나만 둡니다 — 「;」 · 「&&」 · 「|」 로 다른 명령을 잇지 않습니다. 「{gate}: 이 명령은 열린 꼴이 아니라 돌리지 않았다」(종료 값 126)는 머리가 위와 달랐다는 뜻입니다 — 위 머리 그대로 다시 부릅니다. 파일(메일 본문 따위)은 편집 도구로 위 파일 자리에 씁니다 — 쓰기는 그 자리 안만 됩니다. 스킬 글은 읽기 전용 사본입니다.
"""


def copilot_calls(opened: list[str], skills: list[pathlib.Path]) -> str:
    """Copilot 판의 실행이 받는 글에 더하는 절 — 입구 뒤에 붙일 회사 손의 머리(`opened` — 권한 파일의 열린 꼴)와 그 스킬 글의 자리."""
    return COPILOT_CALLS.format(gate=C.HAND_GATE, skills=" · ".join(f"{d.as_posix()}/SKILL.md" for d in skills) or "회사 메일 스킬 company-mail",
                                commands="\n".join(f"- {C.HAND_GATE} {c.replace(' *', ' …')}" for c in opened))


def prompt_of(handed: dict[str, Any], files: pathlib.Path, made: pathlib.Path, calls: str = "") -> str:
    """실행이 받는 글 — 틀(`PROMPT_TEXT`)의 자리(맡긴 일 · 표지 · 손을 부르는 법 — claude 판은 빈 글)를 채운다. 맡긴 일의 값은 손대지 않고
    그대로 싣는다."""
    blocks = "\n".join(TASK_BLOCK.format(n=n, kind=t["kind"], line=t["line"], title=t["card"]["title"],
                                         body=BODY_LINE.format(path=(files / BODY_FILE.format(n=n)).as_posix()) if t.get("body") else "",
                                         labels=LABELS_LINE.format(labels=" · ".join(t["labels"])) if t.get("labels") else "",
                                         lines="\n".join(f"  > {x}" for x in t["card"]["lines"]) or "  > (없음)")
                       for n, t in enumerate(handed["tasks"], 1))
    text = PROMPT_TEXT.read_text(encoding="utf-8")
    for key, value in (("{count}", str(len(handed["tasks"]))), ("{files}", files.as_posix()), ("{made}", made.as_posix()),
                       ("{now}", tm.seoul(tm.utc_now(), "%Y-%m-%d %H:%M")), ("{marks}", MARK_LINES), ("{close}", CLOSE_WORD),
                       ("{next}", NEXT_WORD), ("{calls}", calls), ("{tasks}", blocks)):   # 맡긴 일이 맨 끝 — 카드의 글에 든 「{…}」을 또 채우지 않는다
        text = text.replace(key, value)
    return text


RESUME_TEXT = ("아직 결과 글이 없는 일({left})을 이어서 합니다 — 처음 받은 글의 약속 그대로입니다. 한 일을 마치면 결과 글을 그 표지로 열고, 글만 쓰고 "
               "멈추지 말고 곧바로 다음 일의 부름을 잇습니다. 이 실행이 끝나면 남은 일은 하지 못합니다.\n")


def untouched(tasks: list[dict[str, Any]], seen: dict[str, Any]) -> list[int]:
    """끝난 실행에서 아직 손대지 않은 일의 번호 — 표지가 없고, 마지막 표지 뒤로 부름이 하나도 없을 때만(하다 만 일이 있으면 빈 목록 —
    이으면 두 번 들 수 있다). 표지를 하나도 안 단 판도 무엇이라도 불렀으면 빈 목록이다."""
    if seen["called_since_mark"]:
        return []
    return [n for n in range(1, len(tasks) + 1) if n not in seen["marks"]]


def child_env(env: dict[str, str], kind: str) -> dict[str, str]:
    """띄울 명령줄(`kind`)의 환경 — 보고의 실행과 같은 손질(`launch_base.child_env`)에 물려받았을 표지(`asks.CARRIED_MARKS`)를 더 걷고, 띄운 쪽의
    이름(`ENTRYPOINT`)을 준다 — 그래야 「대화로 이어 가기」 가 그 세션을 연다."""
    return {**{k: v for k, v in LB.child_env(env, kind).items() if k.upper() not in A.CARRIED_MARKS}, ENTRYPOINT_ENV: ENTRYPOINT}


# ── watch — 지킴이 ─────────────────────────────────────────────────────────────────

def kill_tree(pid: int) -> None:
    """그 claude 와 그것이 띄운 셸 · 손을 함께 끝낸다 — 쥔 프로세스의 번호로만."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, **P.quiet())
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def watch(home: pathlib.Path, run_id: str) -> int:
    """지킴이 한 판 — 작업 묶음에 저를 넣고, 사내 세션을 보고, 맡긴 일을 claude 로 하게 한 뒤(`converse`) 끝의 까닭을 적는다. 어디서 지든 끝을
    적는다(띄운 명령줄은 `run_once` 가 거둔다)."""
    rec = read_run(home, run_id)
    if rec is None or rec.get("end"):
        return EXIT_ARGS
    job = Job()
    rec = update_run(home, run_id, {"pid": os.getpid(), "job": job.armed})
    borrowed = False
    try:
        hand = pathlib.Path(rec["hand"])
        lost = SL.look(hand) == SL.LOST
        # 쓴다고 적었나(산 세션 · 오늘 돌려준 로그인을 잠깐 빌림) — 못 적었으면(잠금 · 빌림 파일을 그 순간 못 다룸) 끝에 놓지도 않는다
        borrowed = LN.lend(home, hand, tm.utc_now(), LN.RUN, CEILING_S + C.LEND_CALL_S, lost)
        if not borrowed and lost:
            update_run(home, run_id, {"end": LOGIN, "ended": stamp(), "said": "띄우기 전에 보니 사내 세션이 없어 실행을 띄우지 않았다"})
            return EXIT_OK
        code, end, handed, seen = converse(home, run_id, rec, hand)
        update_run(home, run_id, settle(run_dir(home, run_id), hand, code, end, handed, seen))
        return EXIT_OK
    except BaseException as exc:   # noqa: BLE001 — 어디서 지든 끝을 적는다
        update_run(home, run_id, {"end": DIED, "ended": stamp(), "said": f"지킴이가 멈췄다 — {type(exc).__name__}: {exc}"[:TAIL_CHARS]})
        return EXIT_OK
    finally:
        if borrowed:
            LN.release(home, pathlib.Path(rec["hand"]), tm.utc_now(), LN.RUN)   # 세션을 놓는다 — 빌린 로그인을 쓰는 일이 더 없으면 곧 돌려준다
        job.disarm()


def run_cli(rec: dict[str, Any]) -> LB.Cli:
    """그 판의 명령줄 — 기록의 `cli` · `program`(옛 기록은 `claude` 칸 하나 — claude 다)."""
    return LB.Cli(rec.get("cli") or C.CLI_CLAUDE, pathlib.Path(rec.get("program") or rec[C.CLI_CLAUDE]))


def skill_docs(skills: list[pathlib.Path], dest: pathlib.Path) -> list[pathlib.Path]:
    """손 스킬의 글(SKILL.md · references)을 `dest` 아래 스킬 이름 폴더로 새로 뜬다(`DOCS_DIR` 의 까닭). 내는 것 — 뜬 폴더들."""
    got = []
    for d in skills:
        to = dest / d.name
        shutil.rmtree(to, ignore_errors=True)
        to.mkdir(parents=True)
        if (d / "SKILL.md").is_file():
            shutil.copy2(d / "SKILL.md", to / "SKILL.md")
        if (d / "references").is_dir():
            shutil.copytree(d / "references", to / "references")
        got.append(to)
    return got


def runner(home: pathlib.Path, here: pathlib.Path, rec: dict[str, Any], hand: pathlib.Path) -> tuple[list[str], dict[str, str], str, str]:
    """그 판의 명령줄을 띄울 (머리 — 실행 파일과 인자, 환경, 받는 글에 더할 절, 띄울 폴더). Claude 와, 대화를 다 허락해 두신 Copilot 은 작업 폴더에서 대화와
    같은 허락으로 띄운다. 그 밖의 Copilot 이면 회사
    손을 「아무 인자나」로 연 권한 파일과 입구 이름표를 판 폴더(`here`)에 짓고 그 이름표를 PATH 맨 앞에 두며, 손들의 스킬 글 사본을 더하고
    그 판의 파일 자리(`files`)에서 띄운다 — 쓰기가 그 자리에 갇힌다. 부작용 — Copilot 판의 그 파일들."""
    cli = run_cli(rec)
    env = child_env(dict(os.environ), cli.kind)
    if cli.kind != C.CLI_COPILOT:
        return [str(cli.path), *CLAUDE_ARGS], env, "", rec["work"]
    if L.copilot_open():
        return [str(cli.path), *COPILOT_OPEN_ARGS], env, "", rec["work"]
    p = L.places(hand, home)
    opened, docs = L.hand_commands(p), skill_docs(L.skill_dirs(p), here / DOCS_DIR)
    st.write_json(here / C.HAND_POLICY_FILE, {"permissions": {"allow": [f"Bash({c})" for c in opened], "deny": []}})
    return ([str(cli.path), *COPILOT_ARGS, "--add-dir", str(here / DOCS_DIR), "--add-dir", str(pathlib.Path(rec["work"]) / MADE_DIR)],
            LB.gate_env(env, LB.write_gate(here, C.HAND_POLICY_FILE)), copilot_calls(opened, docs), rec["files"])


def resumed_args(kind: str, session: str) -> list[str]:
    """같은 세션을 잇는 인자 — 명령줄마다 꼴이 다르다."""
    return [f"--resume={session}"] if kind == C.CLI_COPILOT else ["--resume", session]


def converse(home: pathlib.Path, run_id: str, rec: dict[str, Any], hand: pathlib.Path) -> tuple[int, str | None, dict[str, Any], dict[str, Any]]:
    """맡긴 일을 그 판의 명령줄로 한다 — 실행이 받는 글을 쓰고 띄운다(`run_once`). 표지만 쓰고 차례를 마쳐 끝난 실행은 하다 만 일이 없고
    사내 세션이 살았을 때만 같은 세션을 `RESUME_MOST` 번까지 잇는다(두 번 들지 않게). 내는 것 — 마지막 실행의 (종료 값, 끝 · 끊었으면 `CUT`,
    맡긴 일, 그 뒤 흐름을 읽은 것 — `settle` 이 다시 안 읽는다)."""
    here = run_dir(home, run_id)
    files = pathlib.Path(rec["files"])
    made = pathlib.Path(rec["work"]) / MADE_DIR
    files.mkdir(parents=True, exist_ok=True)
    made.mkdir(parents=True, exist_ok=True)
    handed = read_tasks_of(here)
    head, env, calls, cwd = runner(home, here, rec, hand)
    for n, t in enumerate(handed["tasks"], 1):
        if t.get("body"):
            (files / BODY_FILE.format(n=n)).write_text(t["body"], encoding="utf-8")
    (here / PROMPT_FILE).write_text(prompt_of(handed, files, made, calls), encoding="utf-8")
    cmd, began, resumed, given_path = head, datetime.now(), 0, here / PROMPT_FILE
    while True:
        code, end = run_once(home, run_id, cmd, cwd, env, given_path, CEILING_S - (datetime.now() - began).total_seconds(), resumed)
        seen = parse_stream(here / STREAM_FILE, len(handed["tasks"]))
        left, session = untouched(handed["tasks"], seen), seen["session"]
        if end or code != 0 or not left or not session or resumed >= RESUME_MOST or SL.look(hand) == SL.LOST:
            return code, end, handed, seen
        resumed += 1
        cmd, given_path = [*head, *resumed_args(run_cli(rec).kind, session)], here / RESUME_FILE
        given_path.write_text(RESUME_TEXT.format(left=" · ".join(f"일 {n}" for n in left)), encoding="utf-8")


def run_once(home: pathlib.Path, run_id: str, cmd: list[str], cwd: str, env: dict[str, str], given_path: pathlib.Path,
             left_s: float, resumed: int) -> tuple[int, str | None]:
    """명령줄 한 번 — 받는 글(`given_path`)을 주어 `cwd` 에서 `cmd` 를 띄우고, 출력을 흐름 파일에 받아 적으며 남은 시한(`left_s` 초 · 적어도
    1 초)까지 기다린다. 내는 것 — (종료 값, 끝): 시한을 넘기면 끊고 끝은 `CUT`, 아니면 None. 어디서 지든 띄운 것을 거두고 다시 던진다."""
    here = run_dir(home, run_id)
    with given_path.open("rb") as given, (here / ERR_FILE).open("ab") as err:
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=given, stdout=subprocess.PIPE, stderr=err,
                                env=env, close_fds=True, **P.quiet())
    try:
        update_run(home, run_id, {"claude_pid": proc.pid, "resumed": resumed})
        reader = threading.Thread(target=pump, args=(proc, here / STREAM_FILE), daemon=True)
        reader.start()
        try:
            code, end = proc.wait(timeout=max(1.0, left_s)), None
        except subprocess.TimeoutExpired:
            kill_tree(proc.pid)
            code, end = proc.wait(), CUT
        reader.join(timeout=30)
        return code, end
    except BaseException:
        if proc.poll() is None:
            kill_tree(proc.pid)
        raise


def pump(proc: subprocess.Popen, path: pathlib.Path) -> None:
    """claude 의 출력을 줄마다 받은 때와 함께 덧붙인다 — 한 줄씩 디스크로 내려, 읽는 쪽이 도는 동안 그 줄까지 본다."""
    with path.open("a", encoding="utf-8") as out:
        for raw in proc.stdout:
            out.write(json.dumps({"t": stamp(), "line": raw.decode("utf-8", "replace").rstrip("\r\n")}, ensure_ascii=False) + "\n")
            out.flush()


def settle(here: pathlib.Path, hand: pathlib.Path, code: int, end: str | None, handed: dict[str, Any], seen: dict[str, Any]) -> dict[str, Any]:
    """끝난 claude(판 폴더 `here` · 맡긴 일 · 마지막 실행 뒤 흐름을 읽은 것) → 기록에 얹을 끝. 맺음 사건이 성공이고 종료 0 이면 다 했다, 아니면
    죽었다(끊었으면 끊겼다). 못 끝낸 일이 있으면 사내 세션을 한 번 보고, 없으면 로그인이 끊긴 끝이다 — 손이 종료 3 을 낸 뒤의 일들은 그래서
    못 했다."""
    result = seen["result"] or {}
    if end is None:
        end = FINISHED if code == 0 and result.get("subtype") == "success" and not result.get("is_error") else DIED
    open_left = len(seen["marks"]) < len(handed["tasks"])   # 표지 없이 남은 일 — 실행이 제 까닭으로 「못 함」을 단 일은 안 센다
    if end != CUT and open_left and SL.look(hand) == SL.LOST:
        end = LOGIN
    said = "" if end == FINISHED else tail(here, seen)
    return {"end": end, "ended": stamp(), "said": said, "exit": code}


def tail(here: pathlib.Path, seen: dict[str, Any]) -> str:
    """죽은 판이 남긴 말 — claude 의 오류 출력, 없으면 맺음 글(`seen` — 그 판의 흐름을 읽은 것)의 끝."""
    try:
        err = (here / ERR_FILE).read_bytes().decode("utf-8", "replace").strip()
    except OSError:
        err = ""
    return (err or str((seen["result"] or {}).get("result") or "").strip())[-TAIL_CHARS:]


# ── 읽기 — 흐름에서 일마다의 끝 ──────────────────────────────────────────────────────

def split_marks(text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """글 한 덩이 → (첫 표지 앞의 글, [(일 번호, 상태, 표지 뒤의 글) …]). 맺는 글의 머리는 번호 0 · 상태 빈 글이다."""
    found = list(MARK.finditer(text))
    if not found:
        return text, []
    out = []
    for i, m in enumerate(found):
        rest = text[m.end():found[i + 1].start() if i + 1 < len(found) else len(text)]
        head = (0, "") if m.group(3) else (int(m.group(1)), MARK_WORDS[m.group(2)])
        out.append((*head, (m.group(4) + rest).strip()))
    return text[:found[0].start()], out


COPILOT_RESULT = "sessionId"                 # Copilot 의 맺음 사건(`result`)에만 서는 칸 — claude 의 맺음 사건은 `session_id` 다


def as_claude(e: dict[str, Any], memo: dict[str, Any]) -> dict[str, Any] | None:
    """Copilot 의 흐름 사건 하나 → claude 의 꼴(`parse_stream` 이 읽는 것) · 옮길 것이 없으면 None. claude 의 사건은 그대로 낸다.
    `memo` 는 앞 사건에서 기억할 것 — 마지막 답 글(`text`) · 세션 오류(`error`) · 모델(`model`). 꼴의 원본은 Copilot CLI 에 함께 든
    `schemas/session-events.schema.json` 이다 — 답 글과 부름은 `assistant.message`(data.content · data.toolRequests), 새 부탁은
    `user.message`, 맺음은 최상위 `sessionId` · `exitCode` 를 든 `result`, 실패는 `session.error`."""
    kind, data = e.get("type"), e.get("data") if isinstance(e.get("data"), dict) else {}
    if kind in ("assistant.turn_start", "session.tools_updated") and isinstance(data.get("model"), str):
        memo["model"] = data["model"]
        return None
    if kind == "user.message":                     # 이은 실행의 첫 사건 — claude 의 시작 사건처럼 앞 실행의 마지막 카드를 닫는다
        memo["error"] = None
        return {"type": "system", "subtype": "init", "model": memo.get("model")}
    if kind == "assistant.message":
        text = data.get("content") if isinstance(data.get("content"), str) else ""
        memo["text"] = text if text.strip() else memo.get("text", "")
        calls = data.get("toolRequests") if isinstance(data.get("toolRequests"), list) else []
        return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}, *({"type": "tool_use"} for _ in calls)]}}
    if kind == "session.error":
        memo["error"] = str(data.get("message") or data.get("errorType") or "session.error")
        return None
    if kind == "result" and COPILOT_RESULT in e:
        failed = bool(memo.get("error")) or e.get("exitCode") not in (0, None)
        return {"type": "result", "subtype": "error" if failed else "success", "is_error": failed, "session_id": e.get(COPILOT_RESULT),
                "result": (memo.get("error") if failed else None) or memo.get("text", "")}
    if isinstance(kind, str) and "." in kind:      # Copilot 의 다른 사건(도구 실행 · MCP · 생각 따위) — 읽을 것이 없다
        return None
    return e


def parse_stream(path: pathlib.Path, tasks: int) -> dict[str, Any]:
    """흐름 파일 → {session, model, result(마지막 맺음 사건), cost · turns(맺음마다 더한 것), marks: {번호: {state, t, text}}, tools: [부른 때 …],
    called_since_mark: 마지막 표지 뒤에 부름이 있었나(흐름의 차례로 — 때는 같은 천분의 일 초에 겹칠 수 있다), loose: 마지막 부름 뒤 표지에 안
    딸린 글, first · last: 첫 줄 · 끝 줄의 때}. `tasks` 는 맡긴 일의 수 — 그 밖의 번호를 단 표지는 안 센다. 표지를 단 글 뒤로 다음 부름 전까지
    온 글은 그 일의 결과 글에 붙는다. 같은 번호의 표지가 다시 서면 나중 것이다."""
    seen: dict[str, Any] = {"session": None, "model": None, "result": None, "marks": {}, "tools": [], "loose": [], "first": None,
                            "last": None, "cost": None, "turns": None, "called_since_mark": False}
    current, memo = None, {}
    for row in st.read_jsonl(path):
        t = str(row.get("t") or "")
        seen["last"] = t or seen["last"]
        try:
            e = json.loads(str(row.get("line") or ""))
        except ValueError:
            continue
        if not isinstance(e, dict) or (e := as_claude(e, memo)) is None:
            continue
        seen["first"] = seen["first"] or t
        kind = e.get("type")
        if kind == "system" and e.get("subtype") == "init":
            seen["session"], seen["model"] = e.get("session_id") or seen["session"], e.get("model") or seen["model"]
            current, seen["loose"] = None, []      # 이은 실행의 첫 글이 앞 실행의 마지막 카드에 붙지 않게
        elif kind == "result":                     # 이은 실행마다 하나 — 끝은 마지막 것, 값 · 턴은 더한다
            current, seen["result"] = None, e
            seen["session"] = e.get("session_id") or seen["session"]
            for key, field in (("cost", "total_cost_usd"), ("turns", "num_turns")):
                if isinstance(e.get(field), (int, float)):
                    seen[key] = (seen[key] or 0) + e[field]
        elif kind == "assistant":
            for c in (e.get("message") or {}).get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use":
                    seen["tools"].append(t)
                    current, seen["loose"], seen["called_since_mark"] = None, [], True
                elif c.get("type") == "text" and str(c.get("text") or "").strip():
                    before, marks = split_marks(str(c["text"]))
                    if before.strip():
                        if current is not None:
                            seen["marks"][current]["text"] = (seen["marks"][current]["text"] + "\n\n" + before.strip()).strip()
                        else:
                            seen["loose"].append(before.strip())
                    for n, state, body in marks:
                        if 1 <= n <= tasks:
                            seen["marks"][n] = {"state": state, "t": t, "text": body}
                            seen["called_since_mark"] = False
                        current = n if 1 <= n <= tasks else None
    return seen


def result_of(text: str) -> dict[str, Any] | None:
    """결과 글 → 꼴대로 쓴 결과({said, facts, items, more} — 빈 칸은 뺀다), 꼴이 아니면 None. 꼴 — JSON 객체 하나(코드 블록 하나로 감싸도
    된다) · 칸은 `RESULT_KEYS` 안 · said · more 는 글, facts 는 [이름표, 값] 글 짝의 목록, items 는 {label(빈 글 아님), unid, note} 의 목록 ·
    said · facts · items 가운데 하나는 비지 않는다. 글을 고쳐 꼴을 맞추지 않는다."""
    body = text.strip()
    fenced = RESULT_FENCE.match(body)
    try:
        data = json.loads(fenced.group(1) if fenced else body)
    except ValueError:
        return None
    if not isinstance(data, dict) or not data or not set(data) <= RESULT_KEYS:
        return None
    said, more, facts, items = data.get("said", ""), data.get("more", ""), data.get("facts", []), data.get("items", [])
    if not (isinstance(said, str) and isinstance(more, str) and isinstance(facts, list) and isinstance(items, list)):
        return None
    if not all(isinstance(f, list) and len(f) == 2 and all(isinstance(x, str) and x.strip() for x in f) for f in facts):
        return None
    if not all(isinstance(i, dict) and set(i) <= ITEM_KEYS and text_of(i.get("label")) and all(isinstance(v, str) for v in i.values())
               for i in items):
        return None
    if not (said.strip() or facts or items):
        return None
    out = {"said": said.strip(), "facts": facts, "items": items, "more": more.strip()}
    return {k: v for k, v in out.items() if v}


def task_states(tasks: list[dict[str, Any]], seen: dict[str, Any], ended: bool, ended_at: str | None) -> list[dict[str, Any]]:
    """일마다 {id, kind, state, at, text, result}. `result` 는 결과 글이 꼴대로면 그 칸들(`result_of`), 아니면 None. 표지가 선 일은 그 낱말 ·
    그 때 · 그 글이다. 표지가 없는 일은 —
    도는 중이면 첫째가 하는 중(앞 일의 표지 뒤부터) · 나머지는 기다림.
    끝났으면, 표지를 하나도 안 단 판이 무엇이라도 불렀으면 다 확인 안 됨이다(무엇을 했는지 가를 수 없다). 그 밖에는 첫째가 마지막 표지 뒤에 부름이
    있었으면 확인 안 됨(하다 멈췄다 — 바꾸는 부름이었는지 모른다), 없었으면 못 함이고, 나머지는 못 함(차례대로 하므로 시작하지 않았다)이다."""
    marks = seen["marks"]
    first_open = next((n for n in range(1, len(tasks) + 1) if n not in marks), None)
    called_after = seen["called_since_mark"]
    out = []
    for n, task in enumerate(tasks, 1):
        row = {"id": task["id"], "kind": task["kind"], "state": WAITING, "at": None, "text": ""}
        if n in marks:
            row.update(state=marks[n]["state"], at=marks[n]["t"], text=marks[n]["text"])
        elif not ended:
            if n == first_open:
                row.update(state=DOING, at=max((m["t"] for k, m in marks.items() if k < n), default=seen["first"]))
        elif not marks and seen["tools"]:
            row.update(state=UNKNOWN, at=ended_at, text="\n\n".join(seen["loose"]) if n == 1 else "")
        else:
            row.update(state=UNKNOWN if n == first_open and called_after else FAILED, at=ended_at,
                       text="\n\n".join(seen["loose"]) if n == first_open else "")
        row["result"] = result_of(row["text"]) if n in marks else None   # 표지 없이 맺은 일의 글은 실행이 그 일의 결과로 쓴 글이 아니다
        out.append(row)
    return out


def watcher_alive(rec: dict[str, Any]) -> bool:
    """지킴이가 아직 도나 — 번호를 적기 전이면 맡긴 지 `START_GRACE_S` 안일 때만, 적었으면 그 프로세스가 살았나로. 맡긴 지 `STALE_S` 가
    지났으면 번호를 남이 받았어도 죽은 것이다."""
    started = tm.parse(str(rec.get("started") or ""))
    age = (tm.utc_now() - started).total_seconds() if started else STALE_S
    if age >= STALE_S:
        return False
    if not isinstance(rec.get("pid"), int):
        return age < START_GRACE_S
    return LB.process_alive(rec["pid"]) is not False


def run_state(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 기록과 살았나(`alive`) — 아무것도 안 쓴다. 끝이 안 적혔는데 지킴이가 없으면 죽은 판으로 낸다(작업 묶음이 claude 도 함께
    끝냈다). 흐름 파일은 그 죽은 판에만 연다(끝의 때 · 남긴 말) — 걷기 · 도는 판 목록이 판마다 흐름을 접지 않게. 연 판은 읽은 것을
    `STREAMED` 칸에 들려 보낸다(`described` 가 다시 안 읽는다)."""
    rec = read_run(home, run_id)
    if rec is None:
        return None
    if rec.get("end") is None and not watcher_alive(rec):
        rec = read_run(home, run_id) or rec              # 지킴이가 끝을 적고 막 나갔을 수 있다 — 다시 읽는다
        if rec.get("end") is None:
            here = run_dir(home, run_id)
            handed, seen = streamed(here)
            left = tail(here, seen)
            rec = {**rec, "end": DIED, "ended": seen["last"] or rec.get("started"),
                   "said": "지킴이가 끝을 적지 못하고 멈췄다" + (f" — {left}" if left else ""), STREAMED: (handed, seen)}
    return {**rec, "alive": rec.get("end") is None}


def record(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 지금 기록 — 기록과 살았나(`run_state`)에 일마다의 끝을 얹는다(`described`). 아무것도 안 쓴다."""
    rec = run_state(home, run_id)
    return None if rec is None else described(home, rec)


def described(home: pathlib.Path, rec: dict[str, Any]) -> dict[str, Any]:
    """판의 기록과 살았나(`run_state` 가 낸 것) → 내보일 기록 — 흐름 파일에서 세션 · 모델 · 값 · 일마다의 끝을 읽어 얹는다(`run_state` 가 이미
    읽었으면 그것을). `session` 은 보고 창의 「대화로 이어 가기」가 이어 갈 대화고, `cli` 는 그 세션을 낸 명령줄이다(이어 갈 앱을 가른다)."""
    handed, seen = rec.get(STREAMED) or streamed(run_dir(home, rec["id"]))
    result = seen["result"] or {}
    return {"format": FORMAT, "id": rec["id"], "brief": rec.get("brief") or "", "started": rec.get("started"), "ended": rec.get("ended"),
            "alive": rec["alive"], "end": rec.get("end"), "said": rec.get("said") or "", "session": seen["session"],
            "cli": rec.get("cli") or C.CLI_CLAUDE, "work": rec.get("work"),
            "files": rec.get("files"), "model": seen["model"], "cost": seen["cost"], "turns": seen["turns"], "resumed": rec.get("resumed") or 0,
            "end_text": result.get("result") if isinstance(result.get("result"), str) else "",
            "tasks": task_states(handed["tasks"], seen, not rec["alive"], rec.get("ended"))}


def streamed(here: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """판 폴더 → (맡긴 일, 흐름을 읽은 것). 맡긴 일의 글이 깨졌으면 일 없이 낸다 — 보이기만 하는 자리다(판을 걷는 잣대는 기록이다)."""
    try:
        handed = read_tasks_of(here)
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        handed = {"tasks": []}
    return handed, parse_stream(here / STREAM_FILE, len(handed["tasks"]))


def alive_runs(home: pathlib.Path) -> list[dict[str, Any]]:
    """사용자 폴더의 판 가운데 아직 도는 것의 기록 — 새 판부터, 그 순간 못 읽은 판은 뺀다. 흐름은 도는 판의 것만 읽는다(`run_state`)."""
    names = sorted((d.name for d in run_dirs(home)), reverse=True)
    out = []
    for n in names:
        try:
            rec = run_state(home, n)
            if rec is not None and rec["alive"]:
                out.append(described(home, rec))
        except st.Unreadable:
            continue                                # 그 순간 못 읽은 판은 이번 목록에서만 빠진다 — 다음에 물으면 읽는다
    return out


# ── 명령줄 ──────────────────────────────────────────────────────────────────────

def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 하위 명령(start · show · watch · list) · 인자 · 도움말."""
    ap = argparse.ArgumentParser(prog=C.HANDED_ENTRY, description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="action", required=True)
    s = sub.add_parser("start", help="맡긴 일을 받아 뒤에서 띄우고 곧 돌아온다")
    s.add_argument("--tasks", required=True, help="맡긴 일 JSON 파일(꼴은 references/DESIGN.md 「맡긴 일」)")
    s.add_argument("--work", help=f"작업 폴더 — 없으면 {A.WORK_ENV}")
    which = s.add_mutually_exclusive_group()
    for kind in C.CLI_NAMES:
        which.add_argument(f"--{kind}", help=f"띄울 {kind} — 둘 다 없으면 보고가 건 것, 그것도 없으면 PATH 의 claude, 그다음 copilot")
    s.add_argument("--hand", help="회사 메일 손 mail.py — 없으면 형제 스킬 company-mail 의 것")
    s.add_argument("--dir", help=D.DIR_HELP)
    for name, words in (("show", "그 판의 지금 기록"), ("watch", "지킴이 — start 가 띄운다")):
        one = sub.add_parser(name, help=words)
        one.add_argument("--id", required=True)
        one.add_argument("--dir", help=D.DIR_HELP)
    sub.add_parser("list", help="아직 도는 판의 기록 — 줄마다 하나").add_argument("--dir", help=D.DIR_HELP)
    return ap


def emit(obj: Any) -> None:
    """JSON 한 줄을 표준 출력에 낸다."""
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 사용자 폴더를 정하고(`--dir` · 없으면 스캔에 묻는다) 받은 명령을 그 손에 나눈다."""
    utf8_out()
    a = parser().parse_args(argv)
    home = D.home_of(a.dir)
    if home is None:
        emit({"cannot": "nohome", "message": D.NO_HOME})
        return EXIT_CANNOT
    if a.action == "watch":
        return watch(home, a.id)
    if a.action == "list":
        for r in alive_runs(home):
            emit(r)
        return EXIT_OK
    if a.action == "show":
        try:
            got, why = record(home, a.id), f"그런 판이 없다: {a.id}"
        except st.Unreadable as exc:
            got, why = None, f"그 판의 기록을 그 순간 못 읽었다({exc}) — 다시 물으면 읽는다: {a.id}"
        emit(got if got else {"error": "args", "message": why})
        return EXIT_OK if got else EXIT_ARGS
    try:
        emit(start(home, a.tasks, a.work, {kind: getattr(a, kind) for kind in C.CLI_NAMES}, a.hand))
        return EXIT_OK
    except Refused as exc:
        emit(exc.body)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
