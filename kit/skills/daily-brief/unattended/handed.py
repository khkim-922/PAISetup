"""보고 창에서 맡기신 일들을 뒤에서 차례로 끝낸다 — 값이 다 찬 일은 `coded` 로 바로 하고 나머지는 AI 한 번에 묶어 시키며, 곧 있을 회의를 검토보다 먼저 하고, 로그인이 없거나 시한을 넘기면 멈추고, 끝이 안 적힌 일은 한 번 더 잇고, 일마다의 끝을
기록으로 낸다. 값이 다 찬 일은 모델 없이 회사 손으로 바로 하고(`coded`), 남은 일만 작업 폴더에서 명령줄(claude · copilot) 한 번으로 차례로 하게 띄우며, 도는 동안 일마다의 끝을 프로그램이 읽는 기록으로 낸다. 사람 없는 실행의 입구 하나다
— 어느 모듈도 이 파일을 싣지 않는다.

    python -X utf8 -I handed.py start --tasks <맡긴 일 JSON> …      # 기록을 쓰고 지킴이를 떼어 띄운 뒤 기록 하나(JSON)를 낸다 — 기다리지 않는다
    python -X utf8 -I handed.py show --id <맡긴 판> · list           # 그 판의 지금 기록 · 아직 도는 판의 기록(줄마다 JSON 하나)
    python -X utf8 -I handed.py watch --id <맡긴 판>                 # 지킴이 — start 가 띄운다

이 손은 일의 글을 읽어 무엇을 가르지 않는다 — 받은 것을 그대로 넘기고, 일마다의 끝은 실행이 결과 글의 첫 줄에 다는 표지(`MARK`)에서 읽는다. 입력 ·
기록의 칸과 상태 낱말은 `references/DESIGN-unattended.md` 「맡긴 일의 파일과 기록」 표가 든다.

종료 값 — 0 됐다 · 2 인자가 틀렸다(맡긴 일 파일의 꼴 · 그런 판이 없다) · 5 띄울 수 없다(작업 폴더 · 명령줄 · 메일 손이 없다 — 기록을 안 쓴다)."""

from __future__ import annotations

import argparse
import functools
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
from collections.abc import Callable
from datetime import datetime
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
from secretary_base import utf8_out
from app_choice import copilot_open
from brief_hand import EXIT_REFUSED, REFUSED_HEAD
import asks as A  # 작업 폴더 읽기 · 걷는 표지는 보고 창의 여는 손과 한 벌이다
import claude_launch as L
import coded as K
# 일의 상태 · 판의 끝 낱말 — 바탕이 든다(도는 판의 `end` 는 null)
from brief_const import (DEED_ROOM, FOR_MEETING, FOR_REVIEW, FOR_TASKS, MADE_DIR, RUN_CUT as CUT, RUN_DIED as DIED, RUN_FINISHED as FINISHED, RUN_LOGIN as LOGIN,
                         TASK_DONE as DONE, TASK_FAILED as FAILED, TASK_UNKNOWN as UNKNOWN)
import clock as tm
import launch_base as LB
import loan as LN
from detach import start_detached
import proc_base as P
from run_records import ERR_FILE, TAIL_CHARS, alive_runs, open_run, prune, read_run, read_tasks_of, record, run_dir, tail, update_run
from run_stream import (CLOSE_WORD, MARK_WORDS, NEXT_WORD, RUN_OF, STEP_CALL, STEP_END, STEP_LEFT, STEP_START, STREAM_FILE, note, note_step,
                        parse_stream, pump, stamp, text_of)
import scan_door as D
import session_login as SL
import talk_line as TL
from task_kinds import ROOM_WAITING, ROOM_WAITS, UNBOOKED
import unattended_const as C
import store_base as st

# ── 이름 붙은 값 ─────────────────────────────────────────────────────────────────
RESUME_MOST = 1                              # 표지만 쓰고 차례를 마쳐 끝난 실행을 같은 세션으로 잇는 수 — 이어도 또 멈추면 남은 일은 못 함으로 맺는다
PROMPT_FILE, RESUME_FILE, WATCH_LOG = "prompt.txt", "prompt-resume.txt", "watch.log"
PROMPT_TEXT = HERE / "handed-run.md"         # 실행이 받는 글의 틀 — 사람이 읽고 고치는 자리
# 대화와 같은 판(`talk_line`)에서 막는 것은 하나 — 메일 손으로 첨부를 바로 받는 부름. 첨부는 보낸 주소를 가려 보는 손(`material.py`)으로만 받는다
NO_ATTACHMENT = (f"--disallowedTools=Bash({C.MAIL_ATTACHMENT}),PowerShell({C.MAIL_ATTACHMENT})",)
# Copilot 의 꼴(그 밖의 PC) — 사람의 설정(지시 글 · 스킬)은 싣되, 묻지 않고(-p 와 같다) 흐름을 JSON 줄로 낸다. 도구는 읽기 · 셸 · 편집만 보이고, 셸은
# 입구 한 이름만 · 쓰기는 그 판의 파일 자리(띄우는 폴더) 안만 허락한다 — 임시 폴더도 뺀다. 세션은 남긴다(이어 가기)
COPILOT_ARGS = (*TL.BASE[C.CLI_COPILOT], "--available-tools", *C.COPILOT_TOOLS, *C.COPILOT_EDIT_TOOLS,
                "--allow-tool", C.COPILOT_GATE_RULE, "--allow-tool", "write", "--disallow-temp-dir")
# ⚠ Copilot 의 편집 도구는 띄운 폴더와 `--add-dir` 로 더한 폴더에 다 쓴다 — 손 스킬 폴더를 더하면 입구가 「아무 인자나」로 연 손(scripts)
#   자체를 고칠 수 있다. 그래서 스킬 글은 판 폴더의 이 자리에 사본(SKILL.md · references)으로 떠서 그것만 더한다
DOCS_DIR = "skills"

MARK_NOTES = {UNKNOWN: "바꾸는 부름을 했는데 됐는지 모를 때"}
EXIT_OK, EXIT_ARGS, EXIT_CANNOT = 0, 2, 5
ORDER = (FOR_TASKS, FOR_MEETING, FOR_REVIEW)   # 함께 맡기신 일을 모델로 하는 차례 — 곧 들어가실 회의가 오래 걸리는 검토보다 먼저다
NO_MARK = "끝을 적지 않고 지나갔습니다"            # 앞 묶음의 실행이 결과를 안 남긴 일의 말


class Refused(Exception):
    """맡길 수 없다 — `code` 는 종료 값, `body` 는 낼 JSON."""

    def __init__(self, code: int, body: dict[str, Any]):
        super().__init__(body.get("message", ""))
        self.code, self.body = code, body


# ── 맡긴 일 — 받는 꼴 ─────────────────────────────────────────────────────────────


def read_tasks(path: pathlib.Path) -> dict[str, Any]:
    """맡긴 일 파일 → {brief, tasks: [{id, kind, line, card: {title, lines}, labels, run, body?, deed?}]} — `run` 은 어느 실행의 일인가, `deed` 는
    모델 없이 끝낼 값. 값은 손대지 않는다. 꼴이 아니면 `Refused(EXIT_ARGS)`."""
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
        deed = t.get("deed")
        if deed is not None and not (isinstance(deed, dict) and deed.get("hand") in K.DOERS):
            raise bad(f"{n}번째 일의 deed 가 모델 없이 하는 일의 꼴이 아니다")
        seen.add(t["id"])
        out.append({"id": t["id"], "kind": t["kind"], "line": t["line"], "card": {"title": card["title"], "lines": list(lines)}, "labels": list(labels),
                    "run": t["run"] if t.get("run") in ORDER else FOR_TASKS, **({"deed": deed} if deed else {}),
                    **({"body": t["body"]} if text_of(t.get("body")) else {})})
    brief = data.get("brief")
    return {"brief": brief if isinstance(brief, str) else "", "tasks": out}


def work_folder(given: str | None) -> pathlib.Path:
    """작업 폴더 — `--work`, 없으면 `PAISETUP_WORK`(보고 창의 여는 손과 같은 차례). 없거나 폴더가 아니면 `Refused(EXIT_CANNOT)`."""
    raw = (given or A.work_value()).strip().strip('"')
    if not raw:
        raise Refused(EXIT_CANNOT, {"cannot": "nowork", "message": f"작업 폴더가 없습니다 — 사용자 환경값 {A.WORK_ENV} 가 비었습니다. 설치(PAI Setup)를 "
                                                                  "한 번 돌리시면 생깁니다"})
    place = pathlib.Path(os.path.expandvars(raw)).expanduser()
    if not place.is_dir():
        raise Refused(EXIT_CANNOT, {"cannot": "nowork", "message": f"작업 폴더 {place} 가 없습니다. 설치(PAI Setup)를 한 번 돌리시면 생깁니다"})
    return place.resolve()


# ── start — 맡기고 곧 돌아온다 ───────────────────────────────────────────────────────

def start(home: pathlib.Path, tasks_path: str, work: str | None, given: dict[str, str | None], hand: str | None) -> dict[str, Any]:
    """맡긴 일을 받는다 — 기록을 쓰고 지킴이를 떼어 띄운 뒤 지금 기록을 낸다. 다 값이 찬 일이면 띄울 명령줄을 안 고른다(모델이 이어받을 일이 생기면
    지킴이가 고른다). 못 맡기면 `Refused` 이고 기록을 안 쓴다."""
    handed = read_tasks(pathlib.Path(tasks_path))
    place = work_folder(work)
    cli = None if all(t.get("deed") for t in handed["tasks"]) else choose_cli(home, given)
    mail, missing = D.mail_hand(hand)
    if mail is None:
        raise Refused(EXIT_CANNOT, {"cannot": "nohand", "message": missing})
    prune(home)
    run_id = open_run(home, handed, place, {**cli_cells(cli), "given": given, "hand": str(mail)})
    here = run_dir(home, run_id)
    cmd = P.python_argv(HERE / C.HANDED_ENTRY, "watch", "--id", run_id, "--dir", str(home))

    def watcher(kw: dict[str, Any]) -> None:
        with (here / WATCH_LOG).open("wb") as log:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, close_fds=True, cwd=str(here), **kw)
    failed = start_detached(watcher)
    if failed is not None:
        update_run(home, run_id, {"end": DIED, "ended": stamp(), "said": f"지킴이를 못 띄웠다 — {type(failed).__name__}: {failed}"})
    return record(home, run_id) or {}


def cli_cells(cli: LB.Cli | None) -> dict[str, Any]:
    """기록에 적는 명령줄의 칸 — 아직 안 골랐으면 빈 것."""
    return {"cli": cli.kind if cli else None, "program": str(cli.path) if cli else None}


def choose_cli(home: pathlib.Path, given: dict[str, str | None]) -> LB.Cli:
    """띄울 명령줄(`launch_base.pick_cli` 의 차례) — 없으면 `Refused`."""
    cli, want = TL.choose(home, given)
    if cli is None and want.picked:
        raise Refused(EXIT_CANNOT, {"cannot": "noapp", "message": f"고르신 {C.APP_NAMES[want.kind]} 의 명령줄이 이 PC 에 없거나 대답하지 않아 맡기지 "
                                                                  "못했습니다 — 창의 「보고 맞추기」에서 앱을 바꾸시거나 그 앱을 다시 깐 뒤 맡겨 주세요"})
    if cli is None:
        raise Refused(EXIT_CANNOT, {"cannot": "noclaude", "message": "띄울 명령줄을 못 찾았습니다 — Claude Code(claude)도 Copilot CLI(copilot)도 "
                                                                    "없습니다. --claude · --copilot 으로 그 자리를 줍니다"})
    return cli


# ── 실행이 받는 글 ──────────────────────────────────────────────────────────────────

TASK_BLOCK = """### 일 {n} — {kind}
- 누르신 줄: {line}
{body}{labels}{sofar}- 카드 「{title}」 — 보고 글에 적힌 그대로(`(mail:번호)` 가 그 메일의 번호입니다):
{lines}
"""
LABELS_LINE = "- 결과의 이름표: {labels}\n"
BODY_LINE = "- 메일의 글: {path}\n"
AFTER_UNDONE = ("같은 카드의 앞 일(일 {n} — {kind})이 적힌 대로 끝나지 않았는데({said}), 이 글은 그 일이 됐다고 쓴 것이라 두지 않았다. 그 일의 끝에 맞게 글을 고쳐 두거나, 둘 까닭이 "
                "없어졌으면 두지 않고 그렇다고 알린다. 그 앞 일이 「확인 안 됨」이면 다시 하지 않는다")
SOFAR_LINE = ("- 여기까지: {why}. 프로그램이 적힌 값으로 먼저 하다가 바꾸기 전에 멈춘 일입니다 — 아무것도 안 바뀌었습니다. 이 까닭부터 풀고, 위 약속과 이 줄이 다르면 이 줄을 "
              "따릅니다\n")
BODY_FILE = "body-{n}.txt"                      # 메일의 글 한 편 — 그 판의 파일 자리에 이 손이 써 두고, 실행은 메일 손에 그 파일을 그대로 준다
MARK_LINES = "\n".join(f"[일 1 · {word}]" + (f"   ← {MARK_NOTES[state]}" if state in MARK_NOTES else "") for word, state in MARK_WORDS.items())


COPILOT_CALLS = """
## 회사 손을 부르는 법

이 실행의 셸에서 열린 명령은 입구 {gate} 뒤에 회사 손을 붙인 것뿐입니다 — 손마다 아래 머리를 경로와 따옴표까지 그대로 쓰고, 「…」 자리에 그 스킬 글이 적은 인자를 둡니다. {gate} 로 시작하지 않는 명령은 막혀 있습니다. 손을 부르는 꼴과 인자는 각 스킬의 글({skills})이 듭니다 — 스킬 글의 명령 머리(python -X utf8 -I "<이 스킬>/scripts/…")는 아래 머리로 바꿔 씁니다.
{commands}
글을 표준 입력으로 줘야 하는 자리(heredoc)는 PowerShell 의 here-string 을 파이프로 줍니다 — 첫 줄 「@'」와 끝 줄 「'@」 사이에 글을 두고, 끝 줄 뒤에 「 | {gate} <머리> …」를 붙입니다. 한 부름에는 {gate} 하나만 둡니다 — 「;」 · 「&&」 · 「|」 로 다른 명령을 잇지 않습니다. 「{refused}」(종료 값 {code})는 머리가 위와 달랐다는 뜻입니다 — 위 머리 그대로 다시 부릅니다. 파일(메일 본문 따위)은 편집 도구로 위 파일 자리에 씁니다 — 쓰기는 그 자리 안만 됩니다. 스킬 글은 읽기 전용 사본입니다.
"""


def copilot_calls(opened: list[str], skills: list[pathlib.Path]) -> str:
    """Copilot 판의 실행이 받는 글에 더하는 절 — `opened` 는 권한 파일의 열린 꼴이다."""
    return COPILOT_CALLS.format(gate=C.HAND_GATE, refused=REFUSED_HEAD, code=EXIT_REFUSED, skills=" · ".join(f"{d.as_posix()}/SKILL.md" for d in skills) or "회사 메일 스킬 company-mail",
                                commands="\n".join(f"- {C.HAND_GATE} {c.replace(' *', ' …')}" for c in opened))


def prompt_of(tasks: list[dict[str, Any]], left: dict[int, str], files: pathlib.Path, made: pathlib.Path, home: pathlib.Path, calls: str = "") -> str:
    """실행이 받는 글 — 틀(`PROMPT_TEXT`)의 자리를 채운다. `left` 는 모델이 할 일(번호 → 여기까지 해 본 것)이고 그 차례로 싣는다. 번호는 맡긴 일의 번호
    그대로고 값은 손대지 않는다."""
    blocks = "\n".join(TASK_BLOCK.format(n=n, kind=t["kind"], line=t["line"], title=t["card"]["title"],
                                         body=BODY_LINE.format(path=(files / BODY_FILE.format(n=n)).as_posix()) if t.get("body") else "",
                                         labels=LABELS_LINE.format(labels=" · ".join(t["labels"])) if t.get("labels") else "",
                                         sofar=SOFAR_LINE.format(why=left[n]) if left[n] else "",
                                         lines="\n".join(f"  > {x}" for x in t["card"]["lines"]) or "  > (없음)")
                       for n, t in ((n, tasks[n - 1]) for n in left))
    text = PROMPT_TEXT.read_text(encoding="utf-8")
    material = L.material_command(home, True).removesuffix("*") + "keep --only --mail <메일 번호>"
    # 맡긴 일이 맨 끝이다 — 카드의 글에 든 「{…}」을 또 채우지 않는다
    for key, value in (("{count}", str(len(left))), ("{files}", files.as_posix()), ("{made}", made.as_posix()),
                       ("{now}", tm.seoul(tm.utc_now(), "%Y-%m-%d %H:%M")), ("{marks}", MARK_LINES), ("{close}", CLOSE_WORD),
                       ("{next}", NEXT_WORD), ("{material}", material), ("{calls}", calls), ("{tasks}", blocks)):
        text = text.replace(key, value)
    return text


RESUME_TEXT = ("아직 결과 글이 없는 일({left})을 이어서 합니다 — 처음 받은 글의 약속 그대로입니다. 한 일을 마치면 결과 글을 그 표지로 열고, 글만 쓰고 "
               "멈추지 말고 곧바로 다음 일의 부름을 잇습니다. 이 실행이 끝나면 남은 일은 하지 못합니다.\n")


def untouched(seen: dict[str, Any]) -> list[int]:
    """끝난 실행에서 아직 손대지 않은 일의 번호. 마지막 표지 뒤로 부름이 하나라도 있으면 빈 목록이다 — 하다 만 일을 이으면 두 번 들 수 있다."""
    if seen["called_since_mark"]:
        return []
    return [n for n in seen["order"] if n not in seen["marks"]]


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
    """지킴이 한 판 — 사내 세션을 보고, 맡긴 일을 끝낸 뒤(`finish`) 끝의 까닭을 적는다. 어디서 지든 끝을 적는다."""
    rec = read_run(home, run_id)
    if rec is None or rec.get("end"):
        return EXIT_ARGS
    job = TL.Job()                      # 지킴이가 어떻게든 죽으면 claude 도 함께 끝난다 — 기록이 「멈췄다」를 말하는데 뒤에서 일을 이어 하는 판이 없다
    rec = update_run(home, run_id, {"pid": os.getpid(), "job": job.hold_self()})
    borrowed = False
    try:
        hand = pathlib.Path(rec["hand"])
        lost = lost_now(home, run_id, hand)
        # 쓴다고 적었나(산 세션 · 오늘 돌려준 로그인을 잠깐 빌림) — 못 적었으면(잠금 · 빌림 파일을 그 순간 못 다룸) 끝에 놓지도 않는다
        borrowed = needs_company(home, run_id) and LN.lend(home, hand, tm.utc_now(), LN.RUN, TL.CEILING_S + C.LEND_CALL_S, lost)
        if not borrowed and lost:
            update_run(home, run_id, {"end": LOGIN, "ended": stamp(), "said": "띄우기 전에 보니 사내 세션이 없어 실행을 띄우지 않았다"})
            return EXIT_OK
        update_run(home, run_id, finish(home, run_id, rec, hand))
        return EXIT_OK
    except K.LoggedOut:
        update_run(home, run_id, {"end": LOGIN, "ended": stamp(), "said": "하는 도중 사내 세션이 끊겨 멈췄다"})
        return EXIT_OK
    except BaseException as exc:   # noqa: BLE001 — 어디서 지든 끝을 적는다
        update_run(home, run_id, {"end": DIED, "ended": stamp(), "said": f"지킴이가 멈췄다 — {type(exc).__name__}: {exc}"[:TAIL_CHARS]})
        return EXIT_OK
    finally:
        if borrowed:
            LN.release(home, pathlib.Path(rec["hand"]), tm.utc_now(), LN.RUN)   # 세션을 놓는다 — 빌린 로그인을 쓰는 일이 더 없으면 곧 돌려준다
        job.free()


def needs_company(home: pathlib.Path, run_id: str) -> bool:
    """맡긴 일 가운데 사내 세션이 드는 것이 있나 — 검토는 챙겨 둔 자료만 읽어 로그인이 없어도 된다."""
    return any(t["run"] != FOR_REVIEW for t in read_tasks_of(run_dir(home, run_id))["tasks"])


def lost_now(home: pathlib.Path, run_id: str, hand: pathlib.Path) -> bool:
    """맡긴 일에 드는 사내 세션이 지금 없나."""
    return needs_company(home, run_id) and SL.look(hand) == SL.LOST


def finish(home: pathlib.Path, run_id: str, rec: dict[str, Any], hand: pathlib.Path) -> dict[str, Any]:
    """맡긴 일을 다 한다 — 값이 다 찬 일은 제 손으로(`by_code`), 남은 일이 있으면 명령줄을 골라 모델로(`converse`). 내는 것 — 기록에 얹을 끝."""
    here, files = run_dir(home, run_id), pathlib.Path(rec["files"])
    tasks = read_tasks_of(here)["tasks"]
    write_bodies(tasks, files)
    left = by_code(here, files, tasks, L.places(hand, home))
    if left and not rec.get("program"):
        try:
            rec = update_run(home, run_id, cli_cells(choose_cli(home, rec["given"])))
        except Refused as exc:
            for n in left:
                note_step(here, n, STEP_END, K.ended(FAILED, exc.body["message"]))
            left = {}
    if not left:
        return {"end": FINISHED, "ended": stamp(), "exit": 0}
    code, end, seen = converse(home, run_id, rec, hand, tasks, left)
    return settle(here, code, end, tasks, seen, functools.partial(lost_now, home, run_id, hand))


def write_bodies(tasks: list[dict[str, Any]], files: pathlib.Path) -> None:
    """메일의 글이 든 일마다 그 글을 판의 파일 자리에 쓴다 — 회사 손도 모델도 이 파일을 그대로 쓴다."""
    files.mkdir(parents=True, exist_ok=True)
    for n, t in enumerate(tasks, 1):
        if t.get("body"):
            (files / BODY_FILE.format(n=n)).write_text(t["body"], encoding="utf-8")


def by_code(here: pathlib.Path, files: pathlib.Path, tasks: list[dict[str, Any]], places: dict[str, pathlib.Path]) -> dict[int, str]:
    """값이 다 찬 일(`deed`)을 적힌 차례로 모델 없이 끝낸다 — 걸음마다 흐름에 적어 읽는 쪽이 그 자리에서 본다. 내는 것 — 모델이 할 일의 {번호: 여기까지
    해 본 것}, 실행의 차례(`ORDER`)로. 같은 카드의 앞 일이 적힌 대로 안 끝났으면 그 뒤의 메일은 모델에게 넘긴다 — 글이 안 된 일을 됐다고 말할
    수 있다. 앞의 회의실이 승인을 기다리면 메일은 두되 그 카드가 그렇다고 말한다."""
    left: dict[int, str] = {}
    undone: dict[str, str] = {}                 # 카드 → 적힌 대로 안 끝난 앞 일
    waits: dict[str, str] = {}                  # 회의실이 승인을 기다리는 카드 → 그 뒤의 메일을 이어받을 모델에게 줄 말
    for n, t in enumerate(tasks, 1):
        card = t["card"]["title"]
        if not t.get("deed"):
            left[n] = undone.get(card) or waits.get(card, "") if t["run"] == FOR_TASKS else ""
            continue
        note_step(here, n, STEP_START)
        try:
            if t.get("body") and card in undone:
                raise K.Left(undone[card])
            deed = {**t["deed"], "unbooked": UNBOOKED.format(room=ROOM_WAITING)} if t.get("body") and card in waits else t["deed"]
            end = K.do(deed, files / BODY_FILE.format(n=n) if t.get("body") else None, places, lambda n=n: note_step(here, n, STEP_CALL))
            note_step(here, n, STEP_END, end)
            if end["state"] != DONE:
                undone[card] = AFTER_UNDONE.format(kind=t["kind"], n=n, said=end["said"])
            elif deed["hand"] == DEED_ROOM and ROOM_WAITS in end["said"]:
                waits[card] = AFTER_UNDONE.format(kind=t["kind"], n=n, said=end["said"])
        except K.Left as exc:
            left[n] = " ".join(filter(None, (str(exc), waits.get(card, ""))))
            undone.setdefault(card, AFTER_UNDONE.format(kind=t["kind"], n=n, said="적힌 대로 할 수 없어 멈췄다"))
            note_step(here, n, STEP_LEFT)
    return dict(sorted(left.items(), key=lambda x: (ORDER.index(tasks[x[0] - 1]["run"]), x[0])))


def run_cli(rec: dict[str, Any]) -> LB.Cli:
    """그 판의 명령줄 — 이 판의 `start` 나 `finish` 가 적었다."""
    return LB.Cli(rec["cli"], pathlib.Path(rec["program"]))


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


def runner(home: pathlib.Path, here: pathlib.Path, rec: dict[str, Any], hand: pathlib.Path) -> tuple[LB.Line, dict[str, str], str, str]:
    """그 판을 띄울 (모델 자리만 빈 명령줄, 환경, 받는 글에 더할 절, 띄울 폴더). Claude 와, 대화를 다 허락해 두신 Copilot 은 작업 폴더에서 대화와 같은
    허락으로 띄운다. 그 밖의 Copilot 은 회사 손을 「아무 인자나」로 연 권한 파일 · 입구 이름표 · 스킬 글 사본을 판 폴더(`here`)에 짓고 그 판의 파일
    자리(`files`)에서 띄운다 — 쓰기가 그 자리에 갇힌다."""
    cli = run_cli(rec)
    env = TL.talk_env(dict(os.environ), cli.kind, C.RUNNER_HEADER_VALUE)
    if cli.kind != C.CLI_COPILOT or copilot_open():
        return LB.Line([str(cli.path), *TL.base_args(cli.kind), *(() if cli.kind == C.CLI_COPILOT else NO_ATTACHMENT)], []), env, "", rec["work"]
    p = L.places(hand, home)
    opened, docs = L.hand_commands(p), skill_docs(L.skill_dirs(p), here / DOCS_DIR)
    st.write_json(here / C.HAND_POLICY_FILE, {"permissions": {"allow": [f"Bash({c})" for c in opened], "deny": [f"Bash({C.MAIL_ATTACHMENT})"]}})
    return (LB.Line([str(cli.path), *COPILOT_ARGS], ["--add-dir", str(here / DOCS_DIR), "--add-dir", str(pathlib.Path(rec["work"]) / MADE_DIR)]),
            LB.gate_env(env, LB.write_gate(here, C.HAND_POLICY_FILE)), copilot_calls(opened, docs), rec["files"])


def converse(home: pathlib.Path, run_id: str, rec: dict[str, Any], hand: pathlib.Path, tasks: list[dict[str, Any]],
             left: dict[int, str]) -> tuple[int, str | None, dict[str, Any]]:
    """남은 일(`left`)을 모델로 한다 — 실행의 이름(`run`)이 같은 일끼리 한 번에, 저마다의 모델로(`stretch`). 대화는 하나다: 사람이 이어 물으실 자리가
    하나라야 해서 뒤의 묶음이 앞 묶음의 세션을 잇는다. 앞 묶음이 끝을 못 단 일은 넘어가기 전에 끝을 적는다. 내는 것 — 마지막 실행의 (종료 값, 끝 ·
    끊었으면 `CUT`, 그 뒤 흐름을 읽은 것)."""
    here, began, session = run_dir(home, run_id), datetime.now(), None
    pathlib.Path(rec["work"], MADE_DIR).mkdir(parents=True, exist_ok=True)
    note(here, {"type": RUN_OF, "order": list(left)})
    groups = [(run, {n: said for n, said in left.items() if tasks[n - 1]["run"] == run}) for run in ORDER]
    groups = [g for g in groups if g[1]]
    for run, mine in groups:
        code, end, seen = stretch(home, run_id, rec, hand, tasks, mine, run, began, session)
        session = seen["session"]
        if mine is groups[-1][1] or end or code != 0 or lost_now(home, run_id, hand):
            return code, end, seen
        for n in mine.keys() - seen["marks"].keys():
            note_step(here, n, STEP_END, K.ended(UNKNOWN if seen["called_since_mark"] else FAILED, NO_MARK))
    raise AssertionError("맡긴 일이 없는 판은 여기 오지 않는다")


def stretch(home: pathlib.Path, run_id: str, rec: dict[str, Any], hand: pathlib.Path, tasks: list[dict[str, Any]], left: dict[int, str], run: str,
            began: datetime, session: str | None) -> tuple[int, str | None, dict[str, Any]]:
    """한 모델이 할 일들을 한다. `session` 이 있으면 그 대화를 잇고, Copilot 이 그 단계를 이 계정에 안 열면 다음 단계로 다시 띄운다. 표지만 쓰고 차례를
    마친 실행은 하다 만 일이 없고 사내 세션이 살았을 때만 같은 세션을 `RESUME_MOST` 번까지 잇는다. 내는 것은 `converse` 와 같다."""
    here, files, cli = run_dir(home, run_id), pathlib.Path(rec["files"]), run_cli(rec)
    tries, resumed, given_path = LB.model_tries(run, cli), 0, here / PROMPT_FILE
    line, env, calls, cwd = runner(home, here, rec, hand)
    given_path.write_text(prompt_of(tasks, left, files, pathlib.Path(rec["work"]) / MADE_DIR, home, calls), encoding="utf-8")

    def start(model: list[str]) -> tuple[int, str | None, bool]:
        """그 모델로 한 번 — (종료 값, 끝, 이 계정에 안 여는 단계인가)."""
        cmd = [*line.with_model(model), *(TL.resumed_args(cli.kind, session) if session else [])]
        before = err_size(here)
        code, end = run_once(home, run_id, cmd, cwd, env, given_path, TL.CEILING_S - (datetime.now() - began).total_seconds(), resumed, LB.model_word(model))
        return code, end, code != 0 and LB.tier_refused(err_since(here, before))
    while True:
        (code, end, _), tries = LB.step_down(tries, start, lambda got: got[2])
        seen = parse_stream(here / STREAM_FILE, len(tasks))
        rest, session = [n for n in untouched(seen) if n in left], seen["session"]
        if end or code != 0 or not rest or not session or resumed >= RESUME_MOST or lost_now(home, run_id, hand):
            return code, end, seen
        resumed += 1
        given_path = here / RESUME_FILE
        given_path.write_text(RESUME_TEXT.format(left=" · ".join(f"일 {n}" for n in rest)), encoding="utf-8")


def err_size(here: pathlib.Path) -> int:
    """지금까지 쌓인 오류 출력의 크기."""
    return (here / ERR_FILE).stat().st_size if (here / ERR_FILE).is_file() else 0


def err_since(here: pathlib.Path, size: int) -> str:
    """그 뒤로 쌓인 오류 출력."""
    return (here / ERR_FILE).read_bytes()[size:].decode("utf-8", "replace")


def run_once(home: pathlib.Path, run_id: str, cmd: list[str], cwd: str, env: dict[str, str], given_path: pathlib.Path,
             left_s: float, resumed: int, model: str) -> tuple[int, str | None]:
    """명령줄 한 번 — 받는 글을 주어 띄우고 출력을 흐름 파일에 받아 적으며 남은 시한(`left_s` 초 · 적어도 1 초)까지 기다린다. 내는 것 — (종료 값, 끝 —
    시한을 넘겨 끊었으면 `CUT`). 어디서 지든 띄운 것을 거두고 다시 던진다."""
    here = run_dir(home, run_id)
    with given_path.open("rb") as given, (here / ERR_FILE).open("ab") as err:
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=given, stdout=subprocess.PIPE, stderr=err,
                                env=env, close_fds=True, **P.quiet())
    try:
        update_run(home, run_id, {"claude_pid": proc.pid, "resumed": resumed, "model": model})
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


def settle(here: pathlib.Path, code: int, end: str | None, tasks: list[dict[str, Any]], seen: dict[str, Any], lost: Callable[[], bool]) -> dict[str, Any]:
    """끝난 실행 → 기록에 얹을 끝. 맺음 사건이 성공이고 종료 0 이면 다 했다, 아니면 죽었다(끊었으면 끊겼다). 표지 없이 남은 일이 있는데 사내 세션이
    없으면(`lost`) 로그인이 끊긴 끝이다."""
    result = seen["result"] or {}
    if end is None:
        end = FINISHED if code == 0 and result.get("subtype") == "success" and not result.get("is_error") else DIED
    open_left = len(seen["marks"]) < len(tasks)   # 표지 없이 남은 일 — 실행이 제 까닭으로 「못 함」을 단 일은 안 센다
    if end != CUT and open_left and lost():
        end = LOGIN
    said = "" if end == FINISHED else tail(here, seen)
    return {"end": end, "ended": stamp(), "said": said, "exit": code}


# ── 명령줄 ──────────────────────────────────────────────────────────────────────

def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 하위 명령(start · show · watch · list) · 인자 · 도움말."""
    ap = argparse.ArgumentParser(prog=C.HANDED_ENTRY, description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="action", required=True)
    s = sub.add_parser("start", help="맡긴 일을 받아 뒤에서 띄우고 곧 돌아온다")
    s.add_argument("--tasks", required=True, help="맡긴 일 JSON 파일(꼴은 references/DESIGN-unattended.md 「맡긴 일」)")
    s.add_argument("--work", help=f"작업 폴더 — 없으면 {A.WORK_ENV}")
    LB.add_cli(s)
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
    """명령 입구 — 받은 명령을 그 손에 나눈다."""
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
        emit(start(home, a.tasks, a.work, LB.cli_given(a), a.hand))
        return EXIT_OK
    except Refused as exc:
        emit(exc.body)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
