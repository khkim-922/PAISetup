"""보고 창에서 누르신 것을 누름 종류 표(`KINDS` — 열쇠 · 거둘 때인가 · 할 일 · 돌려 적을 칸)대로 거둬 그 할 일을 부르고 끝을 그 창에 돌려
적는다 — 일일 보고 스킬의 창 곁의 손. 「일정에 넣기」는 사람이 누른 카드의 값과 열쇠로만 일정 손(형제 스킬 company-calendar 의 `add`)을
부른다. 모델은 이 길에 없다. 부르는 꼴은 거두는 손 `ticks.py` 의 `--watch` · `--presses` 문이다(그 손의 `--help`).

누름은 창(file://)의 localStorage `brief-cal:<열쇠>` 에 있다(`assets/report.js`) — 누른 때와 누른 창의 이름만 든다. 넣을 값은 그 창의 보고
글(같은 이름의 .md)에서 그 열쇠의 카드를 찾아 읽는다 — 창이 사람에게 보인 글과 같은 글이다. 일정 손은 미리 보기의 판을 다시 지어 열쇠가
다르면 안 넣는다(그 사이 일정이 바뀌었다).

한 누름은 한 번만 넣는다 — 넣기는 사용자 폴더의 기록(`records.LEDGER_FILE`)을 OS 잠금(`records.LEDGER_LOCK`) 아래에서 고친다: 일정 손을 부르기 전에 그
열쇠를 「넣는 중」으로 굳히고, 끝을 받은 뒤 그 끝으로 고친다. 잠금을 쥐고 「넣는 중」을 만나면 앞 손이 넣다 죽은 것이다 — 들었는지
모르니 다시 안 넣고 「확인 안 됨」으로 맺는다(두 벌이 들 수 있다). 창 곁의 손과 시계 판이 같은 누름을 함께 봐도 기록이 한 번을 지킨다.

창 곁의 손은 「보고 맞추기」의 두 스위치(「이메일 보고」 `brief-away` · 「문서함 읽기」 `brief-ecm`)와 보고 시각 고름(`brief-times`)도 바로
거둔다 — 시계 판이 부르는 것과 같은 자로 재는 시계의 명령(같은 스킬 `unattended/clock.py away|ecm … --chosen-at <누른 때>` · `clock.py window-times …
--window-base … --chosen-at <누른 때>`)으로 걸고, 그 끝 줄을 그 창에 돌려 적는다. 못 부르면 남겨 두어 시계 판이 받는다.
창 머리의 「비서에게 부탁하기」(`brief-ask`)도 이 손만 거둔다 — 곁의 `asks.py` 가 VS Code 의 작업 폴더 창에 대화를 연다. 시계 판은 부탁을 안
거두고, 손은 누른 지 오래된 부탁을 안 연다 — 자리를 뜬 뒤에 VS Code 가 뜨면 놀란다. 맡길 일의 누름(`brief-run:`)도 이 손만 거둔다 — 곁의
`runs.py` 가 맡긴 일의 입구(`unattended/handed.py`)으로 뒤의 실행에 넘기고 그 기록을 따라 일마다의 끝을 창에 적는다. 맡긴 판이 도는 동안 손은 열린 창이 없어도
남고, 오래 걸리는 부름(일정 손 · 시계의 명령 · VS Code 기다리기) 사이에도 숨 표를 적고 그 판을 돌본다(`Hand.tend`). 시계 판의 뒷받침(곁의 `ticks.py`)도 표의 같은 줄로 재고 적는다.

내는 것 — `--presses` 는 끝 줄 하나(거둔 것이 없으면 「거둘 누름 없음」). `--watch` 는 아무것도 안 찍고 열린 보고 창이 없어지거나 로그인
Edge 에 못 닿으면 끝난다. 종료 값 — 0 거뒀다(거둘 것이 없었던 것도) · 3 로그인 Edge 에 못 닿았다. 무엇을 지키고 왜 그런가는
`references/DESIGN.md` 「일정에 넣기」가 든다.
"""

from __future__ import annotations

import functools
import json
import os
import pathlib
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손 · 손가락들 — `-I` 로 돌아도 싣는다
import asks as A  # noqa: E402
import brief_const as C  # noqa: E402
import cli  # noqa: E402
import edge as E  # noqa: E402
import press_kinds as M  # noqa: E402
import proc_base as P  # noqa: E402
import runs as R  # noqa: E402
import state as V  # noqa: E402
import clock as T  # noqa: E402
import unattended_link as L  # noqa: E402
import store as S  # noqa: E402
from oslock import OsLock  # noqa: E402
from detach import start_detached  # noqa: E402
from records import (ADDED, ALREADY, ENTERING, FAILED, LEDGER_LOCK, MOVED, PAST, SESSION, UNSURE, read_ledger,  # noqa: E402
                     write_ledger)
from hand_wanted import hand_wanted  # noqa: E402
from brief_put import PUT_KEY, Put, put_moment  # noqa: E402
from brief_inline import APPROVAL as APPROVAL_ID, approvals_in, mails_in  # noqa: E402
from brief_tasks import cards_of  # noqa: E402
from task_kinds import CAL, Cells  # noqa: E402
from secretary_base import decode, skills_root  # noqa: E402
from render_base import mailbox_in  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
TICKS = HERE / "ticks.py"
CALENDAR = skills_root(pathlib.Path(__file__).resolve()) / "company-calendar" / "scripts" / "company_calendar.py"   # 형제 스킬
APPROVAL = skills_root(pathlib.Path(__file__).resolve()) / "company-approval" / "scripts" / "approval.py"          # 형제 스킬 — 결재 창을 띄우는 손(open) · 승인한 휴가(leaves --passed)
MAIL = skills_root(pathlib.Path(__file__).resolve()) / "company-mail" / "scripts" / "mail.py"                      # 형제 스킬 — 메일을 사람의 Edge 에 띄우는 손(open)
UNATTENDED = HERE.parent / C.UNATTENDED_DIR   # 같은 스킬의 사람 없는 실행 — 보고 시각 · 「이메일 보고」 · 맡긴 일의 명령(clock.py · handed.py)의 자리
WAIT_STEP_S = 0.5                              # 다른 프로그램의 끝을 기다리는 동안 숨 표 · 맡긴 일을 돌보는 사이
HAND_LOCK = "daily-brief-hand.lock"            # 창 곁의 손 하나 — 쥔 동안 산다. 둘째 손은 못 쥐고 바로 끝난다
HAND_LOG = "daily-brief-hand.log"              # 그 손이 언제 떴고 왜 끝났나 — 마지막 판만(뜰 때마다 새로 쓴다)
CALENDAR_TIMEOUT_S = 180                       # 일정 손 한 번의 시한 — 넣기는 세션 받기 · 등록 · 다시 읽기까지 한다. 넘기면 들었는지 모른다
PREVIEW_TIMEOUT_S = 90                         # 미리 보기 한 번의 시한 — 세션 받기 · 그날 일정 읽기. 넘기면 그 줄에 넣기 단추를 안 단다(보고는 선다)
LEAVES_TIMEOUT_S = 120                         # 승인한 휴가 읽기 한 번의 시한 — 세션 받기 · 결재 완료함 · 근태 결재마다 세부 거래. 넘기면 표 대신 못 읽었다는 말이 선다
STEP_S = 1.0                                   # 창 곁의 손이 누름을 보는 사이 — 이 PC 의 디버깅 포트만 부른다
ERRORS_MOST = 5                                # 창 곁의 손이 Edge 와 연달아 이만큼 못 주고받으면 끝난다(Edge 가 닫혔다)
NO_TAB_GRACE_S = 10                            # 열린 보고 창이 이만큼 내리 안 보여야 창 곁의 손이 끝난다 — 막 연 탭은 잠깐 file: 주소가 아니다

TAIL = "대화에서 「그 약속 넣어 줘」 하시면 지금 판으로 다시 보여 드립니다"
WORDS = {
    ADDED: "일정에 넣었습니다 · {when}. 빼시려면 대화에서 「그 일정 지워 줘」",
    ALREADY: "같은 일정이 이미 있어 넣지 않았습니다",
    UNSURE: "넣었는지 확인하지 못했습니다 — 일정 화면에서 보시고, 없으면 대화에서 「그 약속 넣어 줘」",
    PAST: CAL.late,                            # 창이 누르기 전부터 지난 줄에 다는 말과 같은 말이다 — 종류 표가 든다
    SESSION: "사내 로그인이 끊겨 아직 못 넣었습니다 — 로그인이 살아나면 그때 넣습니다(그 사이 일정이 바뀌면 안 넣습니다)",
    FAILED: "넣지 못했습니다 — {why}. 대화에서 「그 약속 넣어 줘」 하시면 넣습니다",
}
MOVED_MINE = "앞서 넣으신 「{title}」 일정이 그 시각에 들어 넣지 않았습니다. " + TAIL
MOVED_NEW = "보여 드린 뒤 그 시각에 「{title} {when}」 일정이 새로 들어 넣지 않았습니다. " + TAIL
MOVED_ELSE = "보여 드린 뒤 일정이 달라져 넣지 않았습니다. " + TAIL
# 곁의 손(일정 · 결재)의 멈춤 답(ep-login 바탕)이 대는 `error` 갈래 — 세션 없음, 그리고 일정 손이 넣기 전에 멈춰 아무것도 안 바꾼 까닭과
# 그 말. 인자 오류는 argparse 가 JSON 없이 종료 2 로도 낸다(표준 라이브러리의 값). 그 밖의 실패는 들었는지 모른다
SESSION_ERROR, ARGS_ERROR, URL_ERROR = "session", "args", "url"
UNCHANGED = {ARGS_ERROR: "카드의 값을 일정 손이 받지 않았습니다", URL_ERROR: "일정 앱 주소를 찾지 못했습니다"}
ARGPARSE_EXIT = 2


# ── 결재 손 — 승인한 휴가 ─────────────────────────────────────────────────────

def run_leaves(since: str, until: str, start: int = 0) -> tuple[int | None, dict]:
    """결재 손 `leaves --passed` 한 번 — 내가 거쳐 결재가 끝난 팀원 휴가 가운데 `since` ~ `until` 에 걸린 것(`start` 째 줄부터). (종료 값 · 답) —
    결재 스킬이 곁에 없으면 (None, {}), 손을 못 띄웠으면 (None, {message}), 시한을 넘겼으면 (`unattended_link.TIMED_OUT`, {})."""
    if not APPROVAL.is_file():
        return None, {}
    cmd = P.python_argv(APPROVAL, "leaves", "--passed", "--since", since, "--until", until, *(["--from", str(start)] if start else []))
    try:
        code, out = run_waited(lambda: subprocess.Popen(cmd, **piped()), LEAVES_TIMEOUT_S)
    except OSError as exc:
        return None, {"message": f"결재 손을 못 띄웠습니다({type(exc).__name__})"}
    return code, answer_of(out)


# ── 일정 손 ─────────────────────────────────────────────────────────────────

def run_calendar(put: Put, preview: bool = False) -> tuple[int | None, dict]:
    """일정 손 한 번 — 넣기(카드의 값과 열쇠 그대로), `preview` 면 같은 값의 미리 보기(일정을 안 바꾼다 — 그 판과 열쇠를 받는다. 넣기는 같은
    값으로 같은 판을 다시 지어 열쇠를 견준다). (종료 값 · 답) — 손을 못 띄웠으면 (None, {message}), 시한을 넘겼으면 (`unattended_link.TIMED_OUT`, {})."""
    if not CALENDAR.is_file():
        return None, {"message": "일정 스킬이 곁에 없습니다"}
    cmd = P.python_argv(CALENDAR, "preview" if preview else "add", "--title", put.title, "--start", put.start, "--end", put.end)
    cmd += ["--place", put.place] if put.place else []
    cmd += ["--private"] if put.private else []
    cmd += [] if preview else ["--confirm", put.key]
    try:
        code, out = run_waited(lambda: subprocess.Popen(cmd, **piped()), PREVIEW_TIMEOUT_S if preview else CALENDAR_TIMEOUT_S)
    except OSError as exc:
        return None, {"message": f"일정 손을 못 띄웠습니다({type(exc).__name__})"}
    return code, answer_of(out)


def moved_words(answer: dict, card_text: str, ledger: dict) -> str:
    """그 사이 바뀜의 말 — 지금 판의 겹침 가운데 카드에 안 보였던 일정을 짚는다. 이 창에서 앞서 넣은 카드면 그렇다고. 겹침 말고 다른 것이
    달랐으면 그저 달라졌다고."""
    clash = [c for c in ((answer.get("preview") or {}).get("clash") or []) if isinstance(c, dict) and c.get("title")]
    new = [c for c in clash if str(c["title"]) not in card_text]
    mine = [c for c in new if any(r.get("state") == ADDED and r.get("title") == c["title"] and r.get("start") == c.get("start")
                                  for r in ledger.values() if isinstance(r, dict))]
    if mine:
        return MOVED_MINE.format(title=mine[0]["title"])
    if new:
        return MOVED_NEW.format(title=new[0]["title"], when=new[0].get("when") or "")
    return MOVED_ELSE


def outcome(code: int | None, answer: dict, card_text: str, ledger: dict) -> tuple[str, str]:
    """일정 손의 끝 → (끝, 사람에게 할 말) — 답의 칸(`error` · `state`)으로 가른다. 들었는지 모르는 끝(시한 · 손 오류 · 모르는 답)은 다
    「확인 안 됨」이다 — 다시 넣으면 두 벌이 든다."""
    if code is None:
        return FAILED, WORDS[FAILED].format(why=answer.get("message") or "일정 손을 못 띄웠습니다")
    error = answer.get("error") or (ARGS_ERROR if code == ARGPARSE_EXIT and not answer else "")
    if error == SESSION_ERROR:
        return SESSION, WORDS[SESSION]
    if error in UNCHANGED:
        return FAILED, WORDS[FAILED].format(why=UNCHANGED[error])
    state = answer.get("state")
    if state == MOVED:                             # 보인 판과 달라 안 넣었다 — 답의 지금 판에서 무엇이 달라졌나를 짚는다
        return MOVED, moved_words(answer, card_text, ledger)
    state = state if code == 0 else None
    if state == ADDED:
        return ADDED, WORDS[ADDED].format(when=T.moment_words(T.seoul_now()))
    if state == ALREADY:
        return ALREADY, WORDS[ALREADY]
    return UNSURE, WORDS[UNSURE]


# ── 돌려준 로그인을 잠깐 빌린다 ───────────────────────────────────────────────────

class Borrow:
    """단추의 일 하나가 돌려준 사내 로그인을 잠깐 빌리는 판 — 같은 스킬 시계의 명령(`clock.py lend · release` — `unattended/loan.py`)으로 묻는다.
    일을 하기 전에 그 세션을 쓴다고 적고(`hold_on` — 시계 판이
    도중에 돌려주지 않게), 세션이 없다는 끝(`SESSION`)을 처음 받으면 한 번만 빌리고(`take`), 그 걸음의 일을 다 하면 놓는다(`give`) — 한 걸음의 누름 여럿이 로그인
    하나를 함께 쓰고 그 걸음 끝에 한 번 돌려준다. 오늘 이 PC 가 로그인을 돌려준 적이 없으면 시계가 안 빌려 준다 — 전처럼 대화의 로그인을 청한다."""

    def __init__(self, folder: pathlib.Path, why: str, ceiling_s: int):
        self.folder, self.why, self.ceiling, self.tried, self.held, self.lent, self.futile = folder, why, ceiling_s, False, False, False, False

    def hold_on(self) -> None:
        """그 일이 산 세션을 쓰기 시작한다 — 시계에 쓰는 일로 적어(빌리지 않는다) 그 도중에 시계 판이 돌려주지 않게. 이 판에서 한 번만."""
        if self.held:
            return
        self.held = True
        self.lend()

    def take(self) -> bool:
        """세션이 없다는 끝을 받았다 — 이 판에서 처음이면 시계에 빌리기를 청한다. 내는 것 — 빌렸나(다시 해 볼까)."""
        if self.tried:
            return False
        self.tried = self.held = True
        return self.lend("--lost")

    def lend(self, *more: str) -> bool:
        """시계의 `lend` 한 번(`more` — 그 일이 방금 세션 없음을 냈다면 `--lost`) — 빌렸나 · 쓴다고 적었나를 `lent` 에 두고 낸다."""
        code, _ = run_unattended(self.folder, [C.CLOCK_ENTRY, "lend", "--why", self.why, "--ceiling", str(self.ceiling), *more], C.LEND_CALL_S)
        self.lent = code == 0
        return self.lent

    def give(self, hold: bool = False, futile: bool = False) -> None:
        """쓴다고 적었으면(`hold` 면 안 적었어도 — 결재 창은 사람이 그 세션의 창에서 누른다) 시계에 놓는다고 알린다 — 쓰는 일이 더 없으면 시계가 곧
        돌려준다. `futile` — 빌린 로그인 위에서도 세션 없음이었다(그 일에는 오늘 다시 안 빌린다). 못 알려도 빌림의 쓸 끝이 지나면 시계 판이 돌려준다."""
        if self.lent or hold:
            run_unattended(self.folder, [C.CLOCK_ENTRY, "release", "--why", self.why, *(["--hold"] if hold else []),
                                         *(["--futile"] if futile and self.lent else [])], C.LEND_CALL_S)
        self.lent = False


# ── 누름 하나 ───────────────────────────────────────────────────────────────

def card_for(folder: pathlib.Path, press: dict, key: str) -> tuple[Put, str] | None:
    """누름이 가리키는 카드 — 누른 창(`brief` — 그 창의 파일 이름)의 보고 글(`store.page_brief`)에서 그 열쇠의 카드. 글 · 카드가 없으면 None."""
    got = S.page_brief(folder, str(press.get("brief") or ""))
    if got is None:
        return None
    _, text = got
    return cards_of(text).get(key)


# 기록에서 본 누름 하나의 형편 — 넣다 죽은 기록 · 같은 누름의 맺은 끝 · 앞서 넣은 카드의 새 누름 · 새 누름
DEAD, REPLAY, ENTERED, NEW = "dead", "replay", "entered", "new"


def settle(folder: pathlib.Path, ledger: dict, key: str, press: dict, still=lambda: True) -> tuple[str, str] | None:
    """누름 하나를 맺는다 — (끝, 말) · 일정 손을 부르기 직전에 누름이 사라졌으면(사람이 다시 눌러 취소했다) None. 잠금을 쥔 채 부른다.
    차례가 곧 지킴이다 — 넣다 죽은 기록 맺기 → 같은 누름이면 그 끝 → 앞서 넣었나 → 카드 없음 · 지난 약속 → `still` → 넣기(`enter` — 「넣는 중」을
    먼저 적는다) → 끝 적기(`record_end` — 넣은 기록은 더 나쁜 끝으로 안 덮는다). `still` 은 그 누름이 창에 그대로 있나를 묻는다."""
    rec = ledger.get(key) if isinstance(ledger.get(key), dict) else None
    if standing(rec, press) == DEAD:
        rec = close_dead(folder, ledger, key, rec)
    stand = standing(rec, press)
    if stand == REPLAY:
        return str(rec.get("state")), str(rec.get("said") or "")
    entered = rec if stand == ENTERED else None
    found = card_for(folder, press, key)
    verdict = put_verdict(found)
    if verdict is None:
        if not still():
            return None
        verdict = enter(folder, ledger, key, press, found, entered)
    return record_end(folder, ledger, key, press, found, entered, verdict)


def standing(rec: dict | None, press: dict) -> str:
    """기록에서 본 그 누름의 형편 하나 — DEAD(잠금을 쥐었는데 「넣는 중」 — 앞 손이 넣다 죽었다) · REPLAY(같은 누름 — 누른 때가 기록의 것과
    같거나 앞 — 의 맺은 끝: 창에 적은 끝이 사라져도 두 벌을 안 넣는다. 세션 없음은 맺은 것이 아니라 늘 다시 해 본다) · ENTERED(앞서 넣은 카드의
    새 누름 — 지운 일정을 다음 보고가 같은 판으로 다시 세운 카드 · 다른 창의 같은 카드: 일정 손이 판을 또 견주어, 이미 든 일정이면 열쇠가 달라
    안 넣는다) · NEW."""
    if rec and rec.get("state") == ENTERING:
        return DEAD
    if rec and rec.get("state") != SESSION and str(press.get("at") or "") <= str(rec.get("pressed") or ""):
        return REPLAY
    return ENTERED if rec and rec.get("state") == ADDED else NEW


def close_dead(folder: pathlib.Path, ledger: dict, key: str, rec: dict) -> dict:
    """넣다 죽은 기록을 맺어 기록에 적고 낸다 — 들었는지 모르니: 앞서 넣은 열쇠면 그 넣음으로, 아니면 「확인 안 됨」으로. 어느 쪽이든 죽은 그
    누름은 다시 안 부른다(넣고 죽었으면 두 벌). 못 쓰면 OSError."""
    was = rec.get("was")
    rec = {**was, "pressed": str(rec.get("pressed") or "")} if isinstance(was, dict) else \
        {**rec, "state": UNSURE, "said": WORDS[UNSURE], "at": T.stamp(T.seoul_now())}
    ledger[key] = rec
    write_ledger(folder, ledger)
    return rec


def put_verdict(found: tuple[Put, str] | None) -> tuple[str, str] | None:
    """넣기 전에 맺을 끝 — 카드를 못 찾았으면 못 넣음, 지난 약속이면 지난 약속, 넣을 것이면 None. 시작은 일정 넣기 종류의 시작(`CAL.start`)이다 —
    창의 늦음 잠금이 읽는 줄의 시작(`brief_tasks.Task.start`)과 같은 자."""
    put = found[0] if found else None
    if found is None:
        return FAILED, WORDS[FAILED].format(why="누르신 카드를 그 보고 글에서 찾지 못했습니다")
    elif put_moment(CAL.start(Cells(), put)) <= T.seoul_now():
        return PAST, WORDS[PAST]
    return None


def enter(folder: pathlib.Path, ledger: dict, key: str, press: dict, found: tuple[Put, str], entered: dict | None) -> tuple[str, str]:
    """「넣는 중」을 기록에 굳힌 뒤 일정 손을 한 번 부른다 — (끝, 말). 기록을 못 쓰면 OSError — 부르는 쪽이 일정 손을 안 부르고 멈춘다."""
    put = found[0]
    ledger[key] = {"state": ENTERING, "at": T.stamp(T.seoul_now()), "pressed": str(press.get("at") or ""), "title": put.title, "start": put.start,
                   **({"was": entered} if entered else {})}
    write_ledger(folder, ledger)
    code, answer = run_calendar(put)
    return outcome(code, answer, found[1], ledger)


def record_end(folder: pathlib.Path, ledger: dict, key: str, press: dict, found: tuple[Put, str] | None, entered: dict | None,
               verdict: tuple[str, str]) -> tuple[str, str]:
    """끝을 기록에 적고 창에 돌려 적을 끝을 낸다. 넣은 열쇠의 기록은 더 나쁜 끝으로 안 덮는다 — 다른 창에서 같은 카드를 또 눌러도 그 일정은
    들어 있다. 일정 손이 그 일정이 없는 판을 보였을 때(moved · 지운 뒤 그 시각에 다른 일정)와 다시 넣었을 때만 새 끝이다. 세션 없음은 누름을
    남겨 다시 해 보게 그 끝을 창에 적고, 나머지는 그 넣음을 그대로 창에 돌려 적는다. 카드를 못 찾은 누름은 기록에 안 남긴다."""
    state, said = verdict
    if entered and state not in (ADDED, MOVED):
        ledger[key] = entered if state == SESSION else \
            {**entered, "pressed": max(str(press.get("at") or ""), str(entered.get("pressed") or ""))}
        write_ledger(folder, ledger)
        if state == SESSION:
            return state, said
        return ADDED, str(entered.get("said") or "")
    if found is None:
        return state, said
    put = found[0]
    ledger[key] = {"state": state, "said": said, "at": T.stamp(T.seoul_now()), "pressed": str(press.get("at") or ""), "title": put.title,
                   "start": put.start, "end": put.end}
    write_ledger(folder, ledger)
    return state, said


def put_presses(kind: "Kind", tab: E.Tab, folder: pathlib.Path, until: float | None = None, eager: bool = False) -> dict[str, int]:
    """창의 「일정에 넣기」 누름을 거둬 맺고 끝을 그 창에 돌려 적는다 — 끝마다의 수. 기록의 잠금을 못 쥐면(다른 손이 넣는 중) 아무것도 안
    한다 — {"busy": 1}. `until`(monotonic)을 주면 그 안에 일정 손의 시한이 다 들어가는 누름만 시작한다. `eager` 는 `due` 의 것."""
    pending = [(k, v) for k, v in E.stored(tab.read(M.HAND_KEYS), kind.key) if PUT_KEY.match(k) and kind.due(v, eager) is not None]
    if not pending:
        return {}
    lock = OsLock(folder / LEDGER_LOCK)
    if not lock.take():
        return {"busy": 1}
    counts: dict[str, int] = {}
    borrow = Borrow(folder, "put", CALENDAR_TIMEOUT_S * len(pending) + C.LEND_CALL_S)
    try:
        try:
            ledger = read_ledger(folder)
        except S.Unreadable:                      # 그 위에 쓰지 않는다 — 누름은 그대로 두고 다음에
            return {"unread": len(pending)}
        for key, press in pending:
            if until is not None and time.monotonic() + CALENDAR_TIMEOUT_S > until:
                counts["later"] = counts.get("later", 0) + 1
                continue
            try:
                still = lambda k=key, v=press: dict(E.stored(tab.read(M.HAND_KEYS), kind.key)).get(k) == v   # noqa: E731 — 그 누름이 창에 그대로 있나
                borrow.hold_on()
                got = kind.job(folder, ledger, key, press, still)
                if got is not None and got[0] == SESSION and (until is None or time.monotonic() + C.LEND_CALL_S + CALENDAR_TIMEOUT_S <= until) \
                        and borrow.take():                # 돌려준 로그인을 잠깐 빌려 그 누름을 다시 넣는다 — 세션 없음은 아무것도 안 바꿨다
                    got = kind.job(folder, ledger, key, press, still)
                    borrow.futile = borrow.futile or (got is not None and got[0] == SESSION)
            except OSError:                       # 기록을 못 썼다 — 일정 손을 안 불렀거나 끝을 못 남겼다. 누름은 그대로 두고 다음에
                counts["unwritten"] = counts.get("unwritten", 0) + 1
                continue
            if got is None:                       # 부르기 직전에 사람이 취소했다 — 아무것도 안 하고 창에도 안 적는다
                counts["cancelled"] = counts.get("cancelled", 0) + 1
                continue
            state, said = got
            counts[state] = counts.get(state, 0) + 1
            tab.write([[kind.key + key, json.dumps(kind.back(press, state, said), ensure_ascii=False)]])
    finally:
        lock.release()
        borrow.give(futile=borrow.futile)         # 이 걸음의 누름을 다 넣었다 — 빌렸으면 곧 돌려준다
    return counts


def collect_puts(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창 곁의 손이 「일정에 넣기」 누름을 거두는 걸음 — 기록에 남길 한 구절(거둔 것이 없으면 "")."""
    counts = put_presses(kind, tab, folder)
    return "거뒀다 — " + count_said(counts) if counts else ""


# ── 이메일 보고 ────────────────────────────────────────────────────────

def run_unattended(folder: pathlib.Path, args: list[str], timeout: float) -> tuple[int | None, str]:
    """사람 없는 실행의 명령 한 번(`unattended/<args[0]> <args[1:]> --dir <사용자 폴더>`) — (종료 값, 표준 출력). 못 띄웠거나 입구가 없으면
    (None, ""), 시한을 넘겼으면 (`unattended_link.TIMED_OUT`, "") — 그 프로세스는 끊는다. 기다리는 동안 숨 표 · 맡긴 일을 돌본다(`wait_out`)."""
    entry = UNATTENDED / args[0]
    if not entry.is_file():
        return None, ""
    cmd = P.python_argv(entry, *args[1:], "--dir", str(folder))
    try:
        code, out = run_waited(lambda: subprocess.Popen(cmd, **piped()), timeout)
    except OSError:
        return None, ""
    return code, out.decode("utf-8", "replace")


def run_waited(start: Callable[[], subprocess.Popen], timeout: float) -> tuple[int, bytes]:
    """`start()` 가 띄운 곁의 파이썬 손 하나가 끝나기를 기다린다 — (종료 값, 표준 출력). 시한을 넘기면 끊고 (`unattended_link.TIMED_OUT`, b"").
    띄우는 명령줄은 부르는 쪽이 정해 둔 스크립트로 든다(검사의 띄우는 자리 표가 함수마다 잰다) — 못 띄우면 `start` 의 OSError 를 그대로 낸다."""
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
    """곁의 파이썬 손 한 번을 기다려 출력을 받는 `Popen` 인자 — 창 없이 · UTF-8 로(`proc_base`), 표준 입력은 닫고 출력 · 오류는 받는다."""
    return {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "stdin": subprocess.DEVNULL, "env": P.utf8_env(), **P.quiet()}


def wait_out(proc, timeout: float) -> bytes | None:
    """그 프로세스가 끝나기를 기다려 표준 출력을 낸다 — 시한을 넘기면 끊고 None. 기다리는 동안 `WAIT_STEP_S` 마다 `ticker` 를 부른다 — 창 곁의
    손이 오래 걸리는 부름 사이에도 숨 표를 적고 맡긴 일의 끝을 받는다(안 적으면 창이 손을 없다고 읽어 도는 일을 「못 끝냄」으로 맺는다)."""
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


def run_switch(name: str, folder: pathlib.Path, on: bool, at: str) -> tuple[bool | None, str]:
    """시계의 켜고 끄는 명령(`name` — away · ecm) 한 번 — `clock_said` 의 답."""
    return L.clock_said(functools.partial(run_unattended, folder), L.switch_args(name, on, at))


# ── 보고 시각 ───────────────────────────────────────────────────────────────

def run_times(folder: pathlib.Path, times: list[str], base: list[str], at: str) -> tuple[bool | None, str]:
    """시계의 창 시각을 거는 명령 한 번 — `clock_said` 의 답. 시계 판이 창의 시각을 받을 때와 같은 자로 재고 건다 — 보던 시각(`base`)에서
    더하고 빼신 것만 지금 걸린 시각표 위에 얹고, 그 뒤 대화에서 바꾸셨으면 안 건다."""
    return L.clock_said(functools.partial(run_unattended, folder), L.times_args(times, base, at))


def eul(word: str) -> str:
    """조사 「을/를」 — 끝 글자에 받침이 있으면 「을」."""
    last = word[-1:]
    return "을" if "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 else "를"


def collect_said(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창의 고름 하나(이메일 보고 · 문서함 읽기 · 보고 시각)를 거둔다 — 거둘 때면 시계의 명령으로 걸고 받았나 · 까닭을 그 창에 적는다. 못 부른 고름은
    「해 본 때」를 적어 `press_kinds.SESSION_RETRY_S` 뒤에 다시 해 보고, 그 사이 시계 판이 받는다(나중의 말씀이 이긴다 — 두 길이 같은 자로 잰다).
    내는 것 — 기록에 남길 한 구절(거둔 것이 없으면 "")."""
    row = dict(E.stored(tab.read(M.HAND_KEYS), kind.key)).get("")
    got = kind.due(row)
    if got is None:
        return ""
    refused, said = kind.job(folder, *got)
    if refused is None:
        tab.write([[kind.key, json.dumps({**row, "tried": T.stamp(T.seoul_now())}, ensure_ascii=False)]], quiet=True)
        return f"{kind.name}{eul(kind.name)} 못 걸었다({said}) — 시계 판이 받는다"
    tab.write([[kind.key, json.dumps(kind.back(row, said, refused), ensure_ascii=False)], V.row(folder)])
    return f"{kind.name} — {said}"


# ── 비서에게 부탁하기 ────────────────────────────────────────────────────────

def open_ask(folder: pathlib.Path, words: str, page: str, session: str, tick, cli: str = "") -> tuple[str, str]:
    """부탁 하나를 연다(곁의 `asks.take` — VS Code 의 Claude Code 나 Copilot) — (끝, 그 창에 적을 말). `tick` 은 기다리는 동안 거듭 부를 것,
    `cli` 는 그 세션을 낸 명령줄."""
    try:
        return A.take(folder, words, page, f"{T.seoul_now():%H:%M}", tick, session, cli)
    except Exception as exc:  # noqa: BLE001 — 맡은 부탁은 끝을 꼭 적는다: 손이 넘어지면 창이 「여는 중」에 묶이고 다른 누름도 멈춘다
        return A.FAILED, A.WORDS[A.FAILED].format(why=type(exc).__name__)


def collect_ask(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창 머리의 부탁을 거둔다 — 거둘 때면 맡고(창의 값이 그대로일 때만) 대화를 연 뒤(VS Code 나 Copilot) 끝을 그 창에 적는다. 부탁이 세션을 들었으면(「대화로
    이어 가기」) 그 세션이 이 손이 넘긴 판의 것(`Runs.sessions`)일 때만 잇는다 — 아니면 말만 채워 연다.
    내는 것 — 기록에 남길 한 구절(거둔 것이 없으면 "")."""
    raw = next((v for k, v in tab.read(M.HAND_KEYS) if k == kind.key), None)
    row = dict(E.stored([[kind.key, raw]], kind.key)).get("") if isinstance(raw, str) else None
    got = kind.due(row)
    if got is None:
        return ""
    words, page, session = got
    taken = {**row, "taken": T.stamp(T.seoul_now())}
    if not tab.swap(kind.key, raw, json.dumps(taken, ensure_ascii=False)):
        return ""
    # VS Code 가 뜨기를 기다리는 동안에도 손의 돌봄(`Hand.tend` — 숨 표 · 맡긴 일)을 부른다 — 창이 손을 없다고 읽지 않게
    cli = hand.runs.sessions().get(session, "")
    state, said = kind.job(folder, words, page, session if cli else "", ticker[0], cli)
    tab.write([[kind.key, json.dumps(kind.back(taken, state, said), ensure_ascii=False)]])
    return f"{kind.name} — {state}"


# ── 띄워 두고 거두는 누름(결재 창 열기 · 메일 열기) ─────────────────────────────

def collect_spawned(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand", target: Callable[[str], str], done: Callable[..., Any],
                    borrow: Callable[[], Borrow] | None = None, again: Callable[..., bool] | None = None) -> str:
    """띄워 두고 거두는 누름 한 종류의 걸음 — 거둘 때인 누름을 맡아 곁의 손을 띄워 두고(`spawn_due`), 끝난 것의 끝을 창에 적는다(`reap`).
    기다리지 않아 여는 동안 다른 누름을 제때 맡는다. 내는 것 — 기록에 남길 한 구절."""
    held = hand.spawned.setdefault(kind.key, {})        # 칸 → (맡은 값, 끝 · 없으면 None, 프로세스, 띄운 때, 빌림 · 없으면 None)
    spawn_due(kind, tab, folder, held, target, borrow)
    said = reap(kind, tab, held, done, again)
    return f"{kind.name} — {' · '.join(said)}" if said else ""


def spawn_due(kind: "Kind", tab: E.Tab, folder: pathlib.Path, held: dict, target: Callable[[str], str],
              borrow: Callable[[], Borrow] | None) -> None:
    """거둘 때인 누름마다 맡고(창의 값이 그대로일 때만 — 한 누름은 한 번 띄운다) 곁의 손을 띄워 `held` 에 둔다(`kind.job(폴더, target(칸),
    누름)` — 프로세스, 또는 바로 맺을 (끝, 말)). `borrow` 면 띄우는 동안 세션을 쓴다고 적는다."""
    for cell, (raw, press) in E.cells(tab.read(M.HAND_KEYS), kind.key).items():
        if kind.due(press) is None or press.get("taken") or cell in held:
            continue
        taken = json.dumps({**press, "taken": T.stamp(T.seoul_now())}, ensure_ascii=False)
        if not tab.swap(kind.key + cell, raw, taken):
            continue
        got = kind.job(folder, target(cell), press)
        lent = borrow() if borrow else None
        if lent and not isinstance(got, tuple):
            lent.hold_on()                         # 띄우는 동안 시계 판이 그 세션을 돌려주지 않게
        held[cell] = (taken, got if isinstance(got, tuple) else None, None if isinstance(got, tuple) else got, time.monotonic(), lent)


def reap(kind: "Kind", tab: E.Tab, held: dict, done: Callable[..., Any], again: Callable[..., bool] | None) -> list[str]:
    """띄워 둔 것 가운데 끝난 것(`done(프로세스, 띄운 때)`)의 끝을 맡은 값 그대로일 때만 그 창에 적고 `held` 에서 뺀다 — 끝을 적기 전
    `again(held, 칸, 끝)` 이 참이면(다시 띄웠다) 아직 안 맺는다. 내는 것 — 맺은 끝의 낱말들."""
    said = []
    for cell, (taken, end, proc, started, _) in list(held.items()):
        end = end or done(proc, started)
        if end is None or (again and again(held, cell, end)):
            continue
        tab.swap(kind.key + cell, taken, json.dumps(kind.back(json.loads(taken), *end), ensure_ascii=False))
        del held[cell]
        said.append(end[0])
    return said


def spawn_answer(proc, started: float, limit: float, failed: Callable[[str], tuple[str, str]]) -> dict | tuple[str, str] | None:
    """띄운 곁의 손이 끝났으면 그 JSON 답(`answer_of`), 아직이면 None. 시한(`limit` 초)을 넘기면 끊고 못 띄움의 끝(`failed(까닭)`)."""
    if proc.poll() is None:
        if time.monotonic() - started < limit:
            return None
        proc.kill()
        proc.communicate()
        return failed("시한 안에 끝나지 않았습니다")
    return answer_of(proc.communicate()[0])


# ── 결재 창 열기 ────────────────────────────────────────────────────────────
APPR_OPENED, APPR_FAILED, APPR_SESSION = C.OPENED, "failed", "session"
APPR_WORDS = {
    APPR_OPENED: "결재 창을 띄웠습니다 — 결재 · 반려는 그 창에서 누르시면 됩니다. 띄운 자리: {where}",   # 자리는 결재 손의 답(`where` — 그 손이 고른 Edge)
    APPR_SESSION: "사내 로그인이 끊겨 결재 창을 못 띄웠습니다 — 대화에서 「EP 로그인 해 줘」 하신 뒤 다시 누르시면 됩니다",
    APPR_FAILED: "결재 창을 못 띄웠습니다 — {why}. 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다",
}


def start_approval(doc: str):
    """결재 손 open 한 번을 띄우고 기다리지 않는다 — 그 프로세스 · 못 띄웠으면 (None, 까닭). 창 곁의 손은 걸음마다 끝났나만 본다
    (`approval_done`) — 열기를 기다리는 동안에도 다른 누름(부탁 · 다른 결재)을 제때 맡는다."""
    if not APPROVAL.is_file():
        return None, "결재 스킬이 곁에 없습니다"
    try:
        return subprocess.Popen(P.python_argv(APPROVAL, "open", doc), **piped()), ""
    except OSError as exc:
        return None, f"결재 손을 못 띄웠습니다({type(exc).__name__})"


def approval_done(proc, started: float) -> tuple[str, str] | None:
    """띄운 open 이 끝났으면 (끝, 말), 아직이면 None. `C.APPR_OPEN_S` 를 넘기면 끊고 못 띄움으로 맺는다."""
    answer = spawn_answer(proc, started, C.APPR_OPEN_S, lambda why: (APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why=why)))
    if not isinstance(answer, dict):
        return answer
    if proc.returncode == 0 and answer.get("state") == "opened":
        return APPR_OPENED, APPR_WORDS[APPR_OPENED].format(where=answer.get("where") or "결재 손이 대지 않았다")
    if answer.get("error") == SESSION_ERROR:
        return APPR_SESSION, APPR_WORDS[APPR_SESSION]
    return APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why=cli.person_said(str(answer.get("message") or "결재 손이 답하지 않았습니다")))


def open_approval(folder: pathlib.Path, doc: str, press: dict):
    """누른 결재 문서 하나의 창을 띄우기 시작한다 — 그 프로세스, 또는 바로 맺을 (끝, 말). 누른 창의 보고 글에 링크로 선 문서만 연다 —
    창의 저장소는 file: 창끼리 하나라 거기 적힌 id 를 믿지 않는다."""
    got = S.page_brief(folder, str(press.get("brief") or ""))
    if not APPROVAL_ID.match(doc) or got is None or doc not in approvals_in(got[1]):
        return APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why="누르신 결재를 그 보고 글에서 찾지 못했습니다")
    proc, why = start_approval(doc)
    return (APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why=why)) if proc is None else proc


def retry_or_release(held: dict, doc: str, end: tuple[str, str]) -> bool:
    """결재 창 열기의 끝을 적기 전 빌림의 갈림 — 세션 없음이면 돌려준 로그인을 잠깐 빌려 다시 띄우고 참(아직 안 맺는다), 아니면 빌린 세션을
    놓고 거짓(띄운 결재 창은 사람이 그 세션에서 누르니 돌려주기를 그만큼 미룬다)."""
    taken, _, _, _, borrow = held[doc]
    if end[0] == APPR_SESSION and borrow.tried and borrow.lent:   # 빌린 로그인 위에서도 세션 없음 — `hold_on` 만 한 판의 `lent` 는 빌림이 아니다
        borrow.futile = True
    if end[0] == APPR_SESSION and borrow.take():
        again, why = start_approval(doc)
        held[doc] = (taken, None if again else (APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why=why)), again, time.monotonic(), borrow)
        return True
    borrow.give(hold=end[0] == APPR_OPENED, futile=borrow.futile)
    return False


def collect_approvals(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """「결재 창 열기」 누름을 거둔다(`collect_spawned`) — 결재 손을 띄워 두고, 세션 없음이면 돌려준 로그인을 빌려 한 번 더 띄운다(`retry_or_release`)."""
    return collect_spawned(kind, tab, folder, hand, str, approval_done, lambda: Borrow(folder, "appr", C.APPR_OPEN_S + C.LEND_CALL_S), retry_or_release)


# ── 메일 열기 ──────────────────────────────────────────────────────────────
# 보고 창은 비서 쪽 Edge 에 뜨고, 그 창이 로그인한 판은 보고가 끝나면 로그인이 사람의 평소 Edge 로 돌아가 비서 쪽 메일 세션이 끊긴다. 그래서 손이 있으면 창은 링크를
# 바로 열지 않고 누름을 남기고, 손이 메일 손의 open 으로 세션이 사는 Edge 에 연다. 손이 없거나 늦으면 창이 누를 때 쥔 탭을 링크로 보낸다(report.js)
MAIL_OPENED, MAIL_FAILED = C.OPENED, "failed"
MAIL_WORDS = {MAIL_OPENED: "메일을 열었습니다 — {where}", MAIL_FAILED: "메일을 못 열었습니다 — {why}"}


def open_mail(folder: pathlib.Path, unid: str, press: dict):
    """누른 메일 한 통을 메일 손의 open 으로 띄우기 시작한다 — 그 프로세스, 또는 바로 맺을 (끝, 말). 기다리지 않는다 — 창 곁의 손은 걸음마다
    끝났나만 본다(`mail_done`). 누른 창의 보고 글에 링크로 선 메일만, 그 창이 지은 메일함 주소로 연다 — 창의 저장소는 file: 창끼리 하나라
    거기 적힌 번호를 믿지 않는다."""
    name = str(press.get("brief") or "")
    got = S.page_brief(folder, name)
    if got is None or unid not in mails_in(got[1]):
        return MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why="누르신 메일을 그 보고 글에서 찾지 못했습니다")
    box = window_mailbox(folder, name)
    if box is None or not MAIL.is_file():
        return MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why="메일함 주소나 메일 손이 없습니다")
    try:
        return subprocess.Popen(P.python_argv(MAIL, "--url", box, "open", unid, "--json"), **piped())
    except OSError as exc:
        return MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why=f"메일 손을 못 띄웠습니다({type(exc).__name__})")


def mail_done(proc, started: float) -> tuple[str, str] | None:
    """띄운 open 이 끝났으면 (끝, 말), 아직이면 None. `C.MAIL_OPEN_S` 를 넘기면 끊고 못 엶으로 맺는다(창이 쥔 탭을 링크로 보낸다)."""
    answer = spawn_answer(proc, started, C.MAIL_OPEN_S, lambda why: (MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why=why)))
    if not isinstance(answer, dict):
        return answer
    if proc.returncode == 0 and answer.get("where"):
        return MAIL_OPENED, MAIL_WORDS[MAIL_OPENED].format(where=str(answer.get("said") or "").strip().split(" — ")[0])
    return MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why=cli.person_said(str(answer.get("said") or "메일 손이 답하지 않았습니다")))


def window_mailbox(folder: pathlib.Path, name: str) -> str | None:
    """그 창 HTML 이 남긴 메일함 주소 — 창이 링크를 지은 그 주소다. 없거나 못 읽으면 None."""
    try:
        raw = S.read_bytes(folder / name)
    except S.Unreadable:
        return None
    return mailbox_in(decode(raw)) if raw else None


def collect_mails(kind: "Kind", tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """메일 링크 누름을 거둔다(`collect_spawned`) — 메일 손을 띄워 둔다(메일 번호는 큰 글자로 넘긴다)."""
    return collect_spawned(kind, tab, folder, hand, str.upper, mail_done)


# ── 누름 종류 표 ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Kind:
    """누름 종류 한 줄 — 새 누름은 이 표의 줄 하나와 할 일 함수 하나다. `key` 창의 저장소 열쇠(끝이 「:」 면 머리 — 누름마다 그 뒤가 열쇠) ·
    `due` · `back` 은 재는 반(`press_kinds` 의 같은 줄) · `job` 할 일 · `collect(줄, 창,
    폴더, 손)` 창 곁의 손이 이 종류를 거두는 걸음(기록에 남길 한 구절). 시계 판의 뒷받침(곁의 `ticks.py` 의 `--presses` · `--times-done` ·
    `--away-done` · 창의 문 `window_door.read_choices`)도 같은 줄의 `due` · `job` · `back` 을 부른다 — 두 길이 같은 자로 재고 같은 칸을 적는다."""
    name: str
    key: str
    due: Callable[..., Any]
    job: Callable[..., Any]
    back: Callable[..., dict]
    collect: Callable[..., str]


ASK = Kind(M.ASK.name, M.ASK.key, M.ASK.due, open_ask, M.ASK.back, collect_ask)
PUT = Kind(M.PUT.name, M.PUT.key, M.PUT.due, settle, M.PUT.back, collect_puts)
AWAY = Kind(M.AWAY.name, M.AWAY.key, M.AWAY.due, functools.partial(run_switch, "away"), M.AWAY.back, collect_said)
ECM = Kind(M.ECM.name, M.ECM.key, M.ECM.due, functools.partial(run_switch, "ecm"), M.ECM.back, collect_said)
TIMES = Kind(M.TIMES.name, M.TIMES.key, M.TIMES.due, run_times, M.TIMES.back, collect_said)
APPR = Kind(M.APPR.name, M.APPR.key, M.APPR.due, open_approval, M.APPR.back, collect_approvals)
MAIL_LINK = Kind(M.MAIL.name, M.MAIL.key, M.MAIL.due, open_mail, M.MAIL.back, collect_mails)
# 창 곁의 손이 걸음마다 거두는 차례 — 부탁이 맨 앞이다(사람이 VS Code 를 기다리고 있다). 메일 열기 · 결재 창 열기가 그다음이다(사람이 창을 기다린다). 맡길 일의 누름(`brief_const.RUN_PREFIX`)은 이 표에
# 없다 — 누른 지 `brief_const.RUN_TAKE_S` 안에 맡아야 해서, 표의 줄이 오래 걸리는 동안(일정 손 · 시계의 명령 · VS Code 기다리기)에도
# `Hand.tend` 가 맡는다(곁의 `runs.py`). 표의 줄은 한 걸음에 한 번 돈다
KINDS = (ASK, MAIL_LINK, APPR, PUT, AWAY, ECM, TIMES)


# ── 시계 판의 뒷받침 ────────────────────────────────────────────────────────

COUNT_WORDS = {ADDED: "넣음", ALREADY: "이미 있음", MOVED: "그 사이 바뀜", UNSURE: "확인 안 됨", PAST: "지난 약속", SESSION: "세션 없음",
               FAILED: "못 넣음", "later": "다음 판으로", "unwritten": "기록을 못 씀", "busy": "창 곁의 손이 넣는 중",
               "cancelled": "부르기 전에 취소됨", "unread": "기록을 못 읽음"}


ROUND_NO_EDGE = "거둘 누름을 못 봤다 — 로그인 Edge 에 못 닿았다"
ROUND_EDGE_LOST = "거둘 누름을 다 못 봤다 — 로그인 Edge 와 주고받다 멈췄다({exc})"
ROUND_NO_WINDOW = "거둘 누름 없음 — 열린 보고 창이 없다"
ROUND_NOT_FILED = "거둘 누름 없음 — 보고 창이 아직 다 안 섰다"
ROUND_NONE = "거둘 누름 없음"
ROUND_REHANDED = " · 창 곁의 손을 다시 띄웠다"


def round_once(folder: pathlib.Path, within: int = 0) -> int:
    """시계 판 한 번 — 열린 보고 창에 붙어 「일정에 넣기」 누름을 거둬 맺고, 지금 모습을 그 창에 적고, 창 곁의 손이 없으면 띄운 뒤 끝 줄을
    낸다(손은 그 손을 띄울 창일 때만 — `hand_wanted`). 열린 보고 창이 없으면 아무것도 안 연다. 종료 값 — 0 · 3 로그인 Edge 에 못 닿았다."""
    try:
        with E.connected() as cdp:
            tabs = E.brief_tabs(cdp)
            tab = filed_tab(cdp, tabs)
            counts = put_presses(PUT, tab, folder, time.monotonic() + within if within > 0 else None, eager=True)
            tab.write([V.row(folder)])          # 창이 시계가 돈다는 것을 안다 — 누름 직후의 말이 그것으로 갈린다
            cli.say([round_words(counts, rehand(folder, tabs))])
            return C.EXIT_OK
    except E.NoEdge:
        cli.say([ROUND_NO_EDGE])
        return C.EXIT_NO_EDGE
    except cli.Stop as stop:
        cli.say([stop.line])
        return stop.code
    except E.EdgeGone as exc:
        cli.say([ROUND_EDGE_LOST.format(exc=exc)])
        return C.EXIT_NO_EDGE


def filed_tab(cdp: E.Cdp, tabs: list[tuple[str, str]]) -> E.Tab:
    """열린 보고 창 가운데 첫 것에 붙는다 — 창이 없거나 아직 다 안 섰으면 `cli.Stop`(종료 0 — 거둘 누름 없음)."""
    if not tabs:
        raise cli.Stop(ROUND_NO_WINDOW, C.EXIT_OK)
    tab = E.Tab(cdp, tabs[0][0])
    if not tab.filed():
        raise cli.Stop(ROUND_NOT_FILED, C.EXIT_OK)
    return tab


def rehand(folder: pathlib.Path, tabs: list[tuple[str, str]]) -> bool | None:
    """열린 보고 창 가운데 하나라도 창 곁의 손을 띄울 창이면 손을 띄운다(이미 돌면 안 띄운다 — `start_hand`) — 그 답, 안 띄울 창뿐이면 None."""
    if not tabs:
        return None
    scheduled, ready = V.schedule_of(folder)[0] is not None, A.opener()
    if any(hand_wanted((S.page_brief(folder, name) or (None, ""))[1], scheduled, ready) for _, name in tabs):
        return start_hand(folder)
    return None


def round_words(counts: dict[str, int], started: bool | None) -> str:
    """시계 판의 끝 줄 — 「일정에 넣기」의 끝마다의 수(없으면 「거둘 누름 없음」), 창 곁의 손을 다시 띄웠으면 그 말."""
    said = count_said(counts)
    return (C.ROUND_HEAD + said if said else ROUND_NONE) + (ROUND_REHANDED if started else "")


def count_said(counts: dict[str, int]) -> str:
    """「일정에 넣기」 끝마다의 수 — 「넣음 2 · 세션 없음 1」."""
    return " · ".join(f"{COUNT_WORDS.get(k, k)} {n}" for k, n in counts.items())


# ── 창 곁의 손 ──────────────────────────────────────────────────────────────

def start_hand(folder: pathlib.Path) -> bool | None:
    """창 곁의 손을 띄운다 — True 띄웠다 · False 이미 돈다(그 손이 잠금을 쥐고 있다) · None 못 띄웠다. 기다리지 않는다."""
    probe = OsLock(folder / HAND_LOCK)
    if not probe.take():
        return False
    probe.release()
    cmd = P.python_argv(TICKS, "--dir", str(folder), "--watch")
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                                         close_fds=True, cwd=str(folder), **kw))
    return True if failed is None else None


def log(folder: pathlib.Path, line: str, fresh: bool = False) -> None:
    """창 곁의 손의 기록 파일에 때와 한 줄을 남긴다(`fresh` 면 새로 쓴다) — 못 쓰면 그냥 지나간다."""
    try:
        with (folder / HAND_LOG).open("w" if fresh else "a", encoding="utf-8") as f:
            f.write(f"{T.stamp(T.seoul_now())} {line}\n")
    except OSError:
        pass


def beat_row() -> list[str]:
    """창 곁의 손이 살아 있다는 숨 표 한 줄 — 창은 `brief_const.HAND_STALE_S` 넘게 이것이 없으면 손이 없다고 본다."""
    return [C.HAND_KEY, json.dumps({"beat": T.stamp(T.seoul_now()), "pid": os.getpid()})]


class Hand:
    """창 곁의 손의 한 판 — 붙은 창 · 숨 표를 적은 때 · 맡긴 일(`runs.Runs`)을 든다. `tend` 는 걸음마다, 그리고 오래 걸리는 부름(일정 손 · 사람 없는
    실행의 명령 · VS Code 를 기다리기)의 사이에도 불린다 — 숨 표를 적고, 새로 맡긴 누름을 맡고, 도는 판의 끝을 창에 적는다. 그 안에서 다시 불리면
    숨 표를 적고 새 누름만 맡는다 — 다른 프로그램을 안 불러, 넘기는 부름이 기다리는 동안 또 넘기지 않는다."""

    def __init__(self, folder: pathlib.Path):
        self.folder, self.tab, self.beat, self.inside, self.stepped = folder, None, 0.0, False, 0.0
        self.spawned: dict = {}                     # 띄워 둔 결재 창 열기 · 메일 열기 — 종류의 열쇠 → 칸 → (`collect_spawned` 의 기록)
        self.runs = R.Runs(folder, functools.partial(run_unattended, folder))

    def tend(self) -> None:
        """걸음 하나 — 숨 표를 적을 때면 적고, 새로 맡긴 누름을 맡고, 도는 판의 끝을 창에 적는다(맡는 걸음 안에서 다시 불리면 새 누름만 맡는다)."""
        try:
            if self.tab is not None and time.monotonic() - self.beat >= C.HAND_BEAT_S:
                self.tab.write([beat_row()], quiet=True)
                self.beat = time.monotonic()
            if time.monotonic() - self.stepped < WAIT_STEP_S:
                return                              # 기다리는 손이 잦게 불러도 저장소는 이 사이보다 잦게 안 읽는다
            self.stepped = time.monotonic()
            if self.inside:                         # 넘기거나 따르는 걸음 안 — 새 누름만 맡는다(다른 프로그램을 안 부른다)
                for said in self.runs.take(self.tab):
                    log(self.folder, said)
                return
            self.inside = True
            try:
                for said in self.runs.step(self.tab):
                    log(self.folder, said)
            finally:
                self.inside = False
        except E.EdgeGone:
            self.tab = None                         # 창이 닫혔거나 Edge 가 멈췄다 — 다음 걸음이 다시 붙는다. 도는 판은 기록에서 계속 따른다
        except Exception as exc:  # noqa: BLE001 — 돌보다 넘어져도 손은 산다: 기다리던 부름(일정 손 · 시계의 명령)을 버려 두지 않고 다음 걸음이 기록을 다시 읽는다
            log(self.folder, f"맡긴 일을 돌보다 넘어졌다 — {type(exc).__name__}: {exc}")
            self.runs.presses, self.runs.pending = None, {}


@dataclass
class WatchState:
    """창 곁의 손이 걸음(`step`) 사이에 이어 드는 것 — `cdp` 로그인 Edge 와의 이음(None 이면 다음 걸음이 다시 붙는다) · `errors` 연달아 못
    주고받은 수 · `seen` 열린 보고 창을 마지막으로 본 때."""
    cdp: E.Cdp | None = None
    errors: int = 0
    seen: float = field(default_factory=time.monotonic)


def watch(folder: pathlib.Path) -> int:
    """창 곁의 손 — `STEP_S` 마다 한 걸음(`step`)을 걷고, 걸음이 끝을 내면 그 까닭을 기록에 남기고 끝난다. 둘째 손은 잠금을 못 쥐고 바로 끝난다."""
    hand = OsLock(folder / HAND_LOCK)
    if not hand.take():
        return C.EXIT_OK
    log(folder, f"떴다 — pid {os.getpid()}", fresh=True)
    me, link = Hand(folder), WatchState()
    ticker[0] = me.tend
    try:
        while (end := step(me, link)) is None:
            time.sleep(STEP_S)
        log(folder, end[1])
        return end[0]
    finally:
        ticker[0] = lambda: None
        if link.cdp is not None:
            link.cdp.close()
        hand.release()


def step(me: Hand, link: WatchState) -> tuple[int, str] | None:
    """창 곁의 손의 걸음 하나 — 로그인 Edge 에 (다시) 붙어 열린 보고 창에 붙고, 다 선 창이면 돌봄(숨 표 · 맡긴 일) 뒤 누름 종류 표의 차례대로
    거둔다. 창이 없어도 · Edge 와 못 주고받아도 도는 판은 따른다. 내는 것 — 계속이면 None, 끝이면 (종료 값, 기록에 남길 까닭): 열린 보고 창이
    `NO_TAB_GRACE_S` 내리 안 보였다(0) · Edge 와 연달아 `ERRORS_MOST` 번 못 주고받았다(3). 맡긴 판이 도는 동안은 둘 다 기다린다(그 판의 끝을
    기록에 받아 두고, 창이 다시 열리면 바로 적는다)."""
    try:
        if link.cdp is None:
            link.cdp, me.tab = E.Cdp(E.port()), None
        tabs = E.brief_tabs(link.cdp)
        if not tabs:
            me.tab = None
            me.tend()                               # 창이 없어도 도는 판은 따른다
            if time.monotonic() - link.seen >= NO_TAB_GRACE_S and not me.runs.busy():
                return C.EXIT_OK, "끝났다 — 열린 보고 창이 없다"
            return None
        link.seen = time.monotonic()
        if me.tab is None or me.tab.target not in {t for t, _ in tabs}:
            me.tab = E.Tab(link.cdp, tabs[0][0])
        if me.tab.filed():
            me.tend()                               # 맨 앞 — 숨 표 · 맡긴 일(누른 지 몇 초 안에 맡아야 한다)
            for kind in KINDS:                      # 그다음 — 누름 종류 표의 차례대로
                said = kind.collect(kind, me.tab, me.folder, me)
                if said:
                    log(me.folder, said)
        link.errors = 0
    except E.EdgeGone as exc:
        link.errors += 1
        if link.cdp is not None:
            link.cdp.close()
        link.cdp, me.tab = None, None
        me.tend()
        if link.errors >= ERRORS_MOST and not me.runs.busy():
            return C.EXIT_NO_EDGE, f"끝났다 — 로그인 Edge 와 {link.errors}번 못 주고받았다({exc})"
    return None
