"""「일정에 넣기」 누름을 넣는 손 — 창의 누름을 거둬 누른 창의 보고 글에서 그 열쇠의 카드를 찾고, 일정 손으로 넣고, 끝을 기록과 그 창에 적는다(`put_presses`). 넣은 것을
도로 빼는 것(`undo_entry`)도 여기 산다.

- **넣을 값은 누른 창의 보고 글(같은 이름의 .md)에서 찾는다** — file: 창끼리 하나인 저장소라 거기 적힌 값을 믿지 않는다. 창이 사람에게 보인 글과 같은 글이다
- **한 누름에 한 번** — 기록(`records`)을 OS 잠금 아래에서 고친다: 일정 손을 부르기 전에 그 열쇠를 「넣는 중」으로 굳히고 끝을 받아 고친다. 잠금을 쥐고 「넣는 중」을
  만나면 앞 손이 넣다 죽은 것이라 「확인 안 됨」으로 맺는다(다시 넣으면 두 벌이 들 수 있다)
"""

from __future__ import annotations

import collections
import pathlib
import subprocess
import time
from typing import Any

import brief_const as C
import cli
import clock as T
import edge as E
import press_kinds as M
import proc_base as P
import store as S
import unattended_link as L
from brief_put import PUT_KEY, Put, put_moment
from brief_tasks import cards_of
from call_hand import EXIT_SESSION, SESSION_ERROR, Borrow, answer_of, piped, run_unattended, run_waited
from oslock import OsLock
from records import (ADDED, ALREADY, ENTERING, FAILED, LEDGER_LOCK, MOVED, PAST, SESSION, UNDONE, UNSURE, read_ledger,
                     write_ledger)
from secretary_base import skills_root
from task_kinds import CAL

CALENDAR = skills_root(pathlib.Path(__file__).resolve()) / "company-calendar" / "scripts" / "company_calendar.py"
CALENDAR_TIMEOUT_S = 180                       # 일정 손 한 번의 시한 — 넣기는 세션 받기 · 등록 · 다시 읽기까지 한다. 넘기면 들었는지 모른다
PREVIEW_TIMEOUT_S = 90                         # 미리 보기 한 번의 시한 — 세션 받기 · 그날 일정 읽기. 넘기면 그 줄에 넣기 단추를 안 단다(보고는 선다)
CHORES = "chores.py"                            # 저절로 넣은 일정을 도로 빼는 손 — `unattended/` 에 산다
UNDO_LOST = "빠졌는지 확인하지 못했습니다 — 일정에서 봐 주세요"

TAIL = "대화에서 「그 약속 넣어 줘」 하시면 지금 판으로 다시 보여 드립니다"
WORDS = {
    ADDED: "일정에 넣었습니다 · {when}",
    ALREADY: "같은 일정이 이미 있어 넣지 않았습니다",
    UNSURE: "넣었는지 확인하지 못했습니다 — 일정 화면에서 보시고, 없으면 대화에서 「그 약속 넣어 줘」",
    PAST: CAL.late,                            # 창이 누르기 전부터 지난 줄에 다는 말과 같은 말이다 — 종류 표가 든다
    SESSION: "사내 로그인이 끊겨 아직 못 넣었습니다 — 로그인이 살아나면 그때 넣습니다(그 사이 일정이 바뀌면 안 넣습니다)",
    FAILED: "넣지 못했습니다 — {why}. 대화에서 「그 약속 넣어 줘」 하시면 넣습니다",
}
MOVED_MINE = "앞서 넣으신 「{title}」 일정이 그 시각에 들어 넣지 않았습니다. " + TAIL
MOVED_NEW = "보여 드린 뒤 그 시각에 「{title} {when}」 일정이 새로 들어 넣지 않았습니다. " + TAIL
MOVED_ELSE = "보여 드린 뒤 일정이 달라져 넣지 않았습니다. " + TAIL
# 일정 손이 넣기 전에 멈춰 아무것도 안 바꾼 까닭(답의 `error` 갈래)과 그 말 — 인자 오류는 argparse 가 JSON 없이 종료 2 로도 낸다(표준 라이브러리의 값). 그 밖의
# 실패는 들었는지 모른다
ARGS_ERROR, URL_ERROR = "args", "url"
UNCHANGED = {ARGS_ERROR: "카드의 값을 일정 손이 받지 않았습니다", URL_ERROR: "일정 앱 주소를 찾지 못했습니다"}
ARGPARSE_EXIT = 2


# ── 일정 손 ─────────────────────────────────────────────────────────────────

def run_calendar(put: Put, preview: bool = False) -> tuple[int | None, dict]:
    """일정 손 한 번 — 넣기(카드의 값과 열쇠 그대로), `preview` 면 같은 값의 미리 보기. 넣기는 같은 값으로 그 판을 다시 지어 열쇠를 견주고, 다르면 안
    넣는다. (종료 값, 답) — 손을 못 띄웠으면 (None, {message}), 시한을 넘겼으면 (`unattended_link.TIMED_OUT`, {})."""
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
    """그 사이 바뀜의 말 — 지금 판의 겹침 가운데 카드에 안 보였던 일정을 짚는다."""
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
    """일정 손의 끝 → (끝, 사람에게 할 말). 들었는지 모르는 끝(시한 · 손 오류 · 모르는 답)은 다 「확인 안 됨」이다 — 다시 넣으면 두 벌이 든다."""
    if code is None:
        return FAILED, WORDS[FAILED].format(why=answer.get("message") or "일정 손을 못 띄웠습니다")
    error = answer.get("error") or (ARGS_ERROR if code == ARGPARSE_EXIT and not answer else "")
    if error == SESSION_ERROR:
        return SESSION, WORDS[SESSION]
    if error in UNCHANGED:
        return FAILED, WORDS[FAILED].format(why=UNCHANGED[error])
    state = answer.get("state")
    if state == MOVED:
        return MOVED, moved_words(answer, card_text, ledger)
    state = state if code == 0 else None
    if state == ADDED:
        return ADDED, WORDS[ADDED].format(when=T.moment_words(T.seoul_now()))
    if state == ALREADY:
        return ALREADY, WORDS[ALREADY]
    return UNSURE, WORDS[UNSURE]


# ── 누름 하나 ───────────────────────────────────────────────────────────────

# 기록에서 본 누름 하나의 형편 — 넣다 죽은 기록 · 같은 누름의 맺은 끝 · 앞서 넣은 카드의 새 누름 · 새 누름
DEAD, REPLAY, ENTERED, NEW = "dead", "replay", "entered", "new"


def card_for(folder: pathlib.Path, press: dict, key: str) -> tuple[Put, str] | None:
    """누름이 가리키는 카드 — 누른 창(`brief`)의 보고 글에서 그 열쇠의 카드. 글 · 카드가 없으면 None."""
    got = S.page_brief(folder, str(press.get("brief") or ""))
    if got is None:
        return None
    text = got[1]
    return cards_of(text).get(key)


def settle(folder: pathlib.Path, ledger: dict, key: str, press: dict, still=lambda: True) -> tuple[str, str] | None:
    """누름 하나를 맺는다 — (끝, 말) · 일정 손을 부르기 직전에 누름이 사라졌으면(`still` — 사람이 다시 눌러 취소했다) None. 잠금을 쥔 채 부른다. 차례가
    곧 지킴이다 — 넣다 죽은 기록 맺기 → 같은 누름이면 그 끝 → 카드 없음 · 지난 약속 → `still` → 넣기 → 끝 적기."""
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
    """기록에서 본 그 누름의 형편 — DEAD(「넣는 중」인데 잠금은 이 손이 쥐었다) · REPLAY(누른 때가 기록의 것과 같거나 앞 — 창에 적은 끝이 사라져도 두
    벌을 안 넣는다. 세션 없음은 맺은 것이 아니라 늘 다시 해 본다) · ENTERED(앞서 넣은 카드의 새 누름 — 일정 손이 판을 또 견주어 이미 든 일정이면 안
    넣는다) · NEW."""
    if rec and rec.get("state") == ENTERING:
        return DEAD
    if rec and rec.get("state") != SESSION and str(press.get("at") or "") <= str(rec.get("pressed") or ""):
        return REPLAY
    return ENTERED if rec and rec.get("state") == ADDED else NEW


def close_dead(folder: pathlib.Path, ledger: dict, key: str, rec: dict) -> dict:
    """넣다 죽은 기록을 맺어 적고 낸다 — 앞서 넣은 열쇠면 그 넣음으로, 아니면 「확인 안 됨」으로. 죽은 그 누름은 다시 안 부른다."""
    was = rec.get("was")
    rec = {**was, "pressed": str(rec.get("pressed") or "")} if isinstance(was, dict) else \
        {**rec, "state": UNSURE, "said": WORDS[UNSURE], "at": T.seoul_stamp()}
    ledger[key] = rec
    write_ledger(folder, ledger)
    return rec


def put_verdict(found: tuple[Put, str] | None) -> tuple[str, str] | None:
    """넣기 전에 맺을 끝 — 카드를 못 찾았으면 못 넣음, 시작이 지났으면 지난 약속, 넣을 것이면 None."""
    if found is None:
        return FAILED, WORDS[FAILED].format(why="누르신 카드를 그 보고 글에서 찾지 못했습니다")
    if put_moment(found[0].start) <= T.seoul_now():
        return PAST, WORDS[PAST]
    return None


def enter(folder: pathlib.Path, ledger: dict, key: str, press: dict, found: tuple[Put, str], entered: dict | None) -> tuple[str, str]:
    """「넣는 중」을 기록에 굳힌 뒤 일정 손을 한 번 부른다 — (끝, 말). 기록을 못 쓰면 일정 손을 안 부르고 OSError 로 멈춘다."""
    put = found[0]
    ledger[key] = {"state": ENTERING, "at": T.seoul_stamp(), "pressed": str(press.get("at") or ""), "title": put.title, "start": put.start,
                   **({"was": entered} if entered else {})}
    write_ledger(folder, ledger)
    code, answer = run_calendar(put)
    ledger[key]["handle"] = str((answer.get("event") or {}).get("handle") or "")   # 「일정에서 빼기」가 지울 그 일정 하나
    return outcome(code, answer, found[1], ledger)


def record_end(folder: pathlib.Path, ledger: dict, key: str, press: dict, found: tuple[Put, str] | None, entered: dict | None,
               verdict: tuple[str, str]) -> tuple[str, str]:
    """끝을 기록에 적고 창에 돌려 적을 끝을 낸다. 넣은 열쇠의 기록은 더 나쁜 끝으로 안 덮는다 — 다른 창에서 같은 카드를 또 눌러도 그 일정은 들어
    있다. 새 끝이 되는 것은 다시 넣었을 때와 일정 손이 그 일정이 없는 판을 보였을 때(moved)뿐이다. 카드를 못 찾은 누름은 기록에 안 남긴다."""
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
    put, handle = found[0], (ledger.get(key) or {}).get("handle") if state == ADDED else ""
    ledger[key] = {"state": state, "said": said, "at": T.seoul_stamp(), "pressed": str(press.get("at") or ""), "title": put.title,
                   "start": put.start, "end": put.end, **({"handle": handle} if handle else {})}
    write_ledger(folder, ledger)
    return state, said


def put_presses(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, until: float | None = None, eager: bool = False) -> dict[str, int]:
    """창의 「일정에 넣기」 누름을 거둬 맺고 끝을 그 창에 돌려 적는다 — 끝마다의 수. 기록의 잠금을 못 쥐면(다른 손이 넣는 중) 아무것도 안
    한다 — {"busy": 1}. `until`(monotonic)을 주면 그 안에 일정 손의 시한이 다 들어가는 누름만 시작한다."""
    pending = [(k, v) for k, v, _ in M.waiting(kind, tab, eager) if PUT_KEY.match(k)]
    if not pending:
        return {}
    lock = OsLock(folder / LEDGER_LOCK)
    if not lock.take():
        return {"busy": 1}
    counts: collections.Counter[str] = collections.Counter()
    borrow = Borrow(folder, "put", CALENDAR_TIMEOUT_S * len(pending) + C.LEND_CALL_S)
    fits = lambda seconds: until is None or time.monotonic() + seconds <= until   # noqa: E731
    try:
        try:
            ledger = read_ledger(folder)
        except S.Unreadable:                      # 그 위에 쓰지 않는다 — 누름은 그대로 두고 다음에
            return {"unread": len(pending)}
        for key, press in pending:
            if not fits(CALENDAR_TIMEOUT_S):
                counts["later"] += 1
                continue
            still = lambda k=key, v=press: dict(E.stored(tab.read(M.HAND_KEYS), kind.key)).get(k) == v   # noqa: E731 — 그 누름이 창에 그대로 있나
            try:
                got = borrow.run(lambda k=key, v=press, s=still: kind.job(folder, ledger, k, v, s), lambda: fits(C.LEND_CALL_S + CALENDAR_TIMEOUT_S))
            except OSError:                       # 기록을 못 썼다 — 일정 손을 안 불렀거나 끝을 못 남겼다. 누름은 그대로 두고 다음에
                counts["unwritten"] += 1
                continue
            if got is None:
                counts["cancelled"] += 1
                continue
            counts[got[0]] += 1
            M.hand_back(kind, tab, key, press, kind.back(press, *got))
            tab.write([])                         # 창이 바로 다시 그리게
    finally:
        lock.release()
        borrow.give()
    return counts


def undo_entry(folder: pathlib.Path, key: str) -> tuple[str, str]:
    """넣은 일정 하나를 뺀다(`unattended/chores.py undo`) — (끝, 창에 적을 말). 여기서 넣은 것인지는 그 손이 기록에서 가린다."""
    code, out = run_unattended(folder, [CHORES, "undo", key], CALENDAR_TIMEOUT_S)
    if code in (None, L.TIMED_OUT):
        return UNSURE, UNDO_LOST
    said = cli.person_said(out.strip().splitlines()[-1]) if out.strip() else UNDO_LOST
    return (UNDONE if code == 0 else SESSION if code == EXIT_SESSION else FAILED), said


def collect_undos(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: Any, eager: bool = False) -> str:
    """「빼기」 누름마다 그 일정을 지우고 끝을 돌려 적는다 — 세션이 없으면 돌려준 로그인을 한 번 빌려 다시 하고, 그래도 없으면 남겨 다음에 한다."""
    ended = []
    for key, press, _ in M.waiting(kind, tab, eager):
        if not PUT_KEY.match(key):
            continue
        borrow = Borrow(folder, "put", CALENDAR_TIMEOUT_S + C.LEND_CALL_S)
        try:
            got = borrow.run(lambda k=key: kind.job(folder, k))
        finally:
            borrow.give()
        M.hand_back(kind, tab, key, press, kind.back(press, *got))
        tab.write([])
        ended.append(got[0])
    return M.summed(kind, ended)
