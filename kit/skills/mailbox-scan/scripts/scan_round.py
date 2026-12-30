"""메일함을 한 판 다시 읽는 차례를 정한다 — 앞 판이 돌면 건너뛰거나 기다리고, 처음 보거나 바뀐 상자는 옛 메일까지 끝까지 · 그대로인 상자는 최근 메일만 읽고, 시간이 넘거나 세션이 끊기면 다 본 상자까지 남겨 다음 판이 잇고, 끊긴 세션을 언제 다시 두드리나 · 오래된 기록을 언제
접나를 가르며, 그 날수 · 시간은 `scan_const` 가 든다.

    code = cmd_run(args)                           # `scan.py run` — 종료 값(0 됐다 · 1 멈췄다)

세션을 기다리는 주기는 판을 안 맺는다 — 한 줄만 찍고 끝나 판 기록에도 안 남는다. 판 하나만 돈다 — 잠금을 못 쥐면 그 판은 건너뛴다. `--wait 초` 를 주면 앞 판의 잠금이 풀리기를 그 초 안에서 기다렸다 돌고, 시한이 지나면 건너뛴다.

판 하기는 상자마다 머리(통 수 · 맨 위 메일)를 받고, 머리가 지난 모습과 같은 상자는 최근 메일(`RECENT_DAYS`)만 다시 읽어 옛 메일은 지난 모습에서
싣고, 머리가 다른 상자 · 지난 모습이 없는 상자 · `--full` 은 끝까지 읽어, 메일함 한 모습을 지난 모습과 견준다. 손의 읽는 명령만 부른다 — 메일함 · 본문 · 모델에 안 닿는다. 왜 이 꼴인가는
`references/DESIGN.md` 가 든다.
"""

from __future__ import annotations

import os
import pathlib
import secrets
import sqlite3
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import hand_answer as HA
import kept_letters
import scan_const as C
import scan_diff as D
import scan_hand as H
import scan_identity as SI
import scan_store as st
import scan_time as tm
import scan_words as SW
import session_login as SL

EXIT_OK, EXIT_STOPPED = 0, 1
FULL = C.MODE_FULL
DONE, PARTIAL, SESSION, BUSY = C.RUN_DONE, C.RUN_PARTIAL, C.RUN_SESSION, C.RUN_BUSY
HAND_MISSING, HAND_ERROR, SHAPE, SWAP = C.RUN_HAND_MISSING, C.RUN_HAND_ERROR, C.RUN_SHAPE, C.RUN_SWAP
UNREAD = C.RUN_UNREAD
FIRST = C.RUN_FIRST      # 첫 판 — 바닥만 적었다
LOST_LOCK = "[스캔 — 이 판이 잠금을 잃었다(오래 멈춘 사이 다른 판이 돌았다). 아무것도 안 적었다]"


class SessionLost(Exception):
    """손이 종료 3 을 냈다 — 사내 세션이 없다 · 끊겼다."""


class HandFailed(Exception):
    """손이 0 · 3 밖의 종료 값을 냈다 — `said` 가 손의 말이다."""


class Run:
    """한 판의 셈 — 손 부르기 · 받은 줄 · 시간의 상한. 판 내내 손 하나에 잇달아 묻는다(`H.Served`)."""

    def __init__(self, hand: pathlib.Path):
        self.hand_path = hand
        self.served = H.Served(hand)
        self.calls = 0
        self.lines = 0
        self.began = time.monotonic()

    def over_budget(self) -> bool:
        """한 판의 시간 상한(`RUN_BUDGET_S`)을 넘었나."""
        return time.monotonic() - self.began >= C.RUN_BUDGET_S

    def hand(self, args: list[str]) -> H.Called:
        """손에 명령 하나를 묻고 셈한다 — 세션 없음(종료 3)이면 `SessionLost`."""
        self.calls += 1
        got = self.served.ask(args)
        self.lines += len(got.lines)
        if got.code == C.HAND_EXIT_SESSION:
            raise SessionLost(got.said)
        return got

    def close(self) -> None:
        """띄워 둔 손을 거둔다."""
        self.served.close()

    def seconds(self) -> float:
        """이 셈을 세운 뒤 지난 초 — 판 하기(손 부르기 · 풀기 · 견주기)가 다 든다."""
        return round(time.monotonic() - self.began, 1)


@dataclass
class Ended:
    """한 판의 끝 — 판의 갈래 · 끝 낱말 · 바뀜 · 판 값(판 기록에 싣는다)."""
    mode: str
    outcome: str
    events: list[dict[str, Any]] = field(default_factory=list)
    info: dict[str, Any] = field(default_factory=dict)


# ── 판 하나 — 손 ─────────────────────────────────────────────────────────────────

def cmd_run(args) -> int:
    """한 판(`scan.py run`) — 판 하나의 잠금을 쥐고(`--wait` 면 그 초 안에서 앞 판을 기다려) 판을 맡긴다(`play`). 못 쥐면 「건너뛰었다」를 판
    기록에 적고, 판이 기대는 파일을 못 읽으면 판 기록에만 적고 멈춘다(`unread`). 종료 값 — 0 됐다(앞 판이 돌아 건너뛴 것도) · 1 멈췄다."""
    folder = st.scan_dir(make=True)
    lock, held, at, waited = st.Lock.wait(folder, args.wait or 0)
    waited_s = round(waited)
    if lock is None:
        st.append(folder / C.RUNS_FILE, [busy_record(at, held, waited_s)])
        holder = tm.parse((held or {}).get("started"))
        print(SW.gave_up_words(holder, waited_s) if args.wait else SW.busy_words(holder))
        return EXIT_OK
    try:
        return play(args, folder, at, lock, held, waited_s)
    except st.Unreadable as exc:
        return unread(folder, at, exc)
    finally:
        lock.release()


def play(args, folder: pathlib.Path, at: datetime, lock: st.Lock, cleared: dict[str, Any] | None, waited_s: int) -> int:
    """판 하나를 엮는다 — 지금 모습 · 손을 갖추고, 세션을 기다리는 주기면 한 줄만 찍고 끝내고(판 기록에도 안 남는다), 아니면 판을 하고
    맺는다. 종료 값을 낸다."""
    state, notes = ready_state(folder, cleared, waited_s)
    try:
        hand = H.find_hand(args.hand)
    except H.HandMissing as exc:
        state.pop("session", None)
        return finish(folder, lock, state, at, Ended("-", HAND_MISSING, info={"note": str(exc)}), None, notes)
    go, lost_at, next_try = session_back(state, hand, at, args.now)
    if not go:
        print(f"[스캔 — {SW.waiting_words(lost_at, next_try)}]")
        return EXIT_STOPPED
    run = Run(hand)
    return finish(folder, lock, state, at, sweep(run, state, folder, at, args), run, notes)


def unread(folder: pathlib.Path, at: datetime, exc: st.Unreadable) -> int:
    """판이 기대는 파일을 못 읽어 멈춘다 — 지금 모습 · 바뀜은 안 건드리고(빈 것으로 읽어 덮으면 그 기록이 사라진다) 판 기록에만 적는다.
    다음 판이 다시 읽는다."""
    record = unread_record(at, exc)
    st.append(folder / C.RUNS_FILE, [record])
    print(f"{SW.summary(record)} {exc}")
    return EXIT_STOPPED


def busy_record(at: datetime, held: dict[str, Any] | None, waited_s: int) -> dict[str, Any]:
    """앞 판이 돌아 건너뛴 주기의 기록 한 줄 — 앞 판의 시작 때를 함께 적고, 기다렸으면(`--wait`) 기다린 초를 메모로 단다."""
    record = {"started": tm.stamp(at), "mode": "-", "outcome": BUSY, "holder": (held or {}).get("started")}
    if waited_s:
        record["note"] = SW.waited_note(waited_s)
    return record


def unread_record(at: datetime, exc: st.Unreadable) -> dict[str, Any]:
    """못 읽어 멈춘 판의 기록 한 줄 — 손을 안 불렀고 아무것도 안 바꿨다."""
    return {"started": tm.stamp(at), "ended": tm.stamp(tm.now()), "mode": "-", "outcome": UNREAD, "calls": 0, "lines": 0, "seconds": 0,
            "new": 0, "changes": 0, "note": str(exc)}


# ── 판 준비 ─────────────────────────────────────────────────────────────────────

def fresh_state() -> dict[str, Any]:
    """지금 모습이 없을 때의 빈 판."""
    return {"format": C.FORMAT, "mails": {}, "gone": {}}


def ready_state(folder: pathlib.Path, cleared: dict[str, Any] | None, waited_s: int) -> tuple[dict[str, Any], list[str]]:
    """판이 고칠 지금 모습 — 글이 깨진 판은 `.broken` 으로 옮겨 두고 새로 시작한다. 내는 것 — (지금 모습, 판 기록에 남길 메모 — 앞 판을
    기다렸으면 그 초도)."""
    state, broken = st.load_state(folder)
    notes: list[str] = [SW.waited_note(waited_s)] if waited_s else []
    if cleared is not None:
        notes.append(f"남은 잠금({tm.seoul(tm.parse(cleared.get('started'))) or '때 모름'} 시작)을 풀고 돌았다")
    if broken:
        notes.append(f"{broken} — 메일함에서 다시 짓는다")
        try:
            os.replace(folder / C.STATE_FILE, folder / (C.STATE_FILE + ".broken"))
        except OSError:
            pass
    return state or fresh_state(), notes


def session_back(state: dict[str, Any], hand: pathlib.Path | None, at: datetime, now_flag: bool) -> tuple[bool, datetime | None, datetime | None]:
    """세션이 끊긴 뒤 이번 주기에 두드려도 되나 — (돈다, 끊긴 때, 다음 두드림). 세션 파일이 마지막 두드림 뒤 새로 쓰였거나 다음 두드림 때가
    왔거나 `--now` 면 돈다."""
    lost = state.get("session")
    if not lost:
        return True, None, None
    lost_at, next_try = tm.parse(lost.get("lost_at")), tm.parse(lost.get("next_try"))
    knocked = tm.parse(lost.get("tried_at")) or lost_at   # 끊긴 때(처음)에 대면, 다시 로그인한 뒤 또 끊긴 세션을 주기마다 두드린다
    path = SL.session_file(hand) if hand else None
    # 수정 시각은 두드린 때의 정밀도(초 — tm.stamp)로 내려 견준다. 소수까지 견주면 두드린 같은 초에 쓰인 옛 세션 파일이 「뒤에 새로 쓰였다」로 읽혀 끊긴 세션을 또 두드린다
    try:
        relogged = path is not None and knocked is not None and int(path.stat().st_mtime) > knocked.timestamp()
    except OSError:
        relogged = False
    if now_flag or relogged or next_try is None or at >= next_try:
        return True, lost_at, next_try
    return False, lost_at, next_try


# ── 판 하기 ─────────────────────────────────────────────────────────────────────

def sweep(run: Run, state: dict[str, Any], folder: pathlib.Path, at: datetime, args) -> Ended:
    """판을 돌리고 손을 거둔 뒤, 손이 멈춘 까닭을 끝 낱말로 바꾼다. 손이 세션 없음 밖의 답을 낸 판은 세션 기다림을
    걷는다 — 남기면 읽는 명령이 멈춘 까닭을 옛 세션 끊김으로 댄다. 다 봤으면 본 때를 적는다."""
    mode = FULL
    try:
        try:
            outcome, events, info = run_full(run, state, folder, at, args.full)
        finally:
            run.close()                  # 판을 맺기 전에 손을 거둔다
    except SessionLost as exc:
        mark_session_lost(state, at, str(exc))
        return Ended(mode, SESSION, info={"said": str(exc)})
    except HandFailed as exc:
        state.pop("session", None)
        return Ended(mode, HAND_ERROR, info={"said": str(exc)})
    except HA.ShapeError as exc:
        state.pop("session", None)
        return Ended(mode, SHAPE, info={"note": str(exc)})
    settle(state, outcome, at)
    return Ended(mode, outcome, events, {**info, **identity_info(state, run.hand_path, at)})


def identity_info(state: dict[str, Any], hand: pathlib.Path, at: datetime) -> dict[str, Any]:
    """손이 답한 판의 끝에 보낸 분 신원을 붙인다(`scan_identity.attach`) — 판 값의 이름을 판 기록의 칸으로 옮긴다. 신원이 못 서도 판은 그대로다."""
    got = SI.attach(state, hand, at)
    return {"senders_asked": got.get("asked", 0), "senders_filled": got.get("filled", 0),
            **({"identity_note": got["note"]} if got.get("note") else {})}


def settle(state: dict[str, Any], outcome: str, at: datetime) -> None:
    """손이 답한 판의 지금 모습 — 세션 기다림을 걷고, 다 본 판이면 본 때를 적는다."""
    state.pop("session", None)
    if outcome in (DONE, FIRST):
        state["last_look"] = tm.stamp(at)


def mark_session_lost(state: dict[str, Any], at: datetime, said: str) -> None:
    """끊긴 세션을 적는다 — 처음 끊긴 때와 이번에 두드린 때, 두 배씩(상한까지) 늘린 다음 두드림 때."""
    old = state.get("session") or {}
    step = int(old.get("step", 0)) + 1
    wait = min(C.BACKOFF_FIRST_MIN * 2 ** (step - 1), C.BACKOFF_MAX_MIN)
    state["session"] = {"lost_at": old.get("lost_at") or tm.stamp(at), "tried_at": tm.stamp(at),
                        "next_try": tm.stamp(at + timedelta(minutes=wait)), "step": step, "said": said}


def add_new(state: dict[str, Any], mails: Iterable[dict[str, Any]], at: datetime, journal: D.Journal) -> list[dict[str, Any]]:
    """처음 보는 메일을 지금 모습에 더하고 그 바뀜을 낸다 — 아는 메일은 안 건드린다(바뀜은 전체 판의 견주기가 낸다)."""
    stamp, last_look = tm.stamp(at), tm.parse(state.get("last_look"))
    events: list[dict[str, Any]] = []
    for mail in mails:
        if mail["unid"] not in state["mails"]:
            state["mails"][mail["unid"]], made = D.new_mail(mail, stamp, last_look, state["gone"], journal)
            events += made
    return events


# ── 메일함 전체 판 ────────────────────────────────────────────────────────────────

@dataclass
class Frame:
    """판의 틀 — 폴더 목록 · 규칙 · 규칙을 이번에 읽었나 · 볼 상자들 · 상자마다의 머리(열쇠 → {total, top})."""
    folders: list[str]
    rules: list[dict[str, str]]
    rules_read: bool
    boxes: list[tuple[str, str]]
    heads: dict[str, dict[str, Any]] = field(default_factory=dict)


def sweep_box(run: Run, box: str, folder: str, until: str | None = None) -> dict[str, Any]:
    """상자 하나를 끝까지 — `until`(메일의 때 글자)을 주면 그보다 옛 줄이 선 쪽까지만 — 읽는다. 보기는 새것부터라 옛 줄이 서면 그 앞은 다
    받았다. 끝을 가르는 법은 `references/DESIGN.md` 「상자 하나를 끝까지」.
    내는 것 — {mails, complete, why, said, unfilled, read_at, paged — 한 번에 다 못 받은 상자인가(쪽이 찼거나 둘째 쪽에 줄이 왔다)}."""
    read_at = tm.stamp(tm.now())
    where = ["--folder", folder] if box == D.FOLDER else ["--sent"] if box == D.SENT else []
    size = C.RECENT_PAGE if until else C.PAGE
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    start, unfilled, paged = 1, 0, False
    for _ in range(C.PAGES_MOST):
        got = run.hand(["list", *where, "--count", str(size), "--start", str(start)])
        if got.why == C.HAND_WHY_NO_FOLDER:
            return {"mails": rows, "complete": False, "why": "folder-gone", "said": got.said, "read_at": read_at}
        if got.code != C.HAND_EXIT_OK:
            return {"mails": rows, "complete": False, "why": f"hand-{got.code}", "said": got.said, "read_at": read_at}
        page, page_unfilled = HA.listed_of(got.answer, got.command)
        unfilled += page_unfilled
        fresh = [m for m in page if m["unid"] not in seen]
        if not fresh:
            done = not page or (bool(rows) and all(m["unid"] == rows[-1]["unid"] for m in page))
            return {"mails": rows, "complete": done, "why": "" if done else "repeated", "unfilled": unfilled, "read_at": read_at,
                    "paged": paged}
        seen.update(m["unid"] for m in fresh)
        paged = paged or bool(rows) or len(page) >= size
        rows += fresh
        start += len(page)
        if until and any(m["date"] and m["date"] < until for m in page):
            return {"mails": rows, "complete": True, "why": "", "unfilled": unfilled, "read_at": read_at, "paged": paged}
        if run.over_budget():
            return {"mails": rows, "complete": False, "why": "budget", "read_at": read_at}
    return {"mails": rows, "complete": False, "why": "guard", "read_at": read_at}


def mailbox_frame(run: Run, state: dict[str, Any]) -> Frame:
    """폴더 목록 · 상자마다의 머리(`heads` — 상자마다 한 줄만 청한다)와 규칙을 손에서 받는다 — 규칙을 못 받으면 지난 모습의 규칙을 그대로
    쓴다. 볼 상자는 받은편지함 · 폴더마다 · 보낸편지함."""
    got = run.hand(["heads"])
    if got.code != C.HAND_EXIT_OK:
        raise HandFailed(got.said)
    folders, heads = HA.heads_of(got.answer)
    got = run.hand(["rules"])
    rules_read = got.code == C.HAND_EXIT_OK
    rules = HA.rules_of(got.answer) if rules_read else (state.get("picture") or {}).get("rules") or []
    return Frame(folders, rules, rules_read, [(D.INBOX, "")] + [(D.FOLDER, p) for p in folders] + [(D.SENT, "")],
                 {D.box_key(h["place"], h["folder"]): h for h in heads})


def recent_edge(at: datetime) -> str:
    """판마다 다시 읽는 최근 메일의 끝 — 이보다 늦은 때의 메일은 머리가 같은 상자에서도 다시 읽어 읽음 · 회수를 잡는다(`RECENT_DAYS`)."""
    return tm.seoul(at - timedelta(days=C.RECENT_DAYS), C.MAIL_DATE)


def unchanged(picture: dict[str, Any] | None, key: str, head: dict[str, Any] | None) -> bool:
    """그 상자의 머리(통 수 · 맨 위 메일)가 지난 모습에 적은 것과 같나 — 지난 모습에 머리가 없거나 이번 머리가 없으면 거짓(통째로 읽는다)."""
    old = ((picture or {}).get("boxes") or {}).get(key) or {}
    return head is not None and "total" in old and old.get("total") == head["total"] and old.get("top") == head["top"]


def carried(state: dict[str, Any], box: str, path: str, fresh: set[str], edge: str) -> list[dict[str, Any]]:
    """머리가 같은 상자에서 이번에 안 읽은 옛 메일 — 지난 모습의 그 상자 메일 가운데 이번에 읽은 것(`fresh`) 밖이고 때가 `edge` 보다 옛것(때가
    없는 것도). 확인 중인 메일이 든 상자는 머리가 같아도 끝까지 읽어(`walk_boxes`) 여기 오지 않는다."""
    return [m for u, m in (state.get("mails") or {}).items()
            if D.place(m) == (box, path) and u not in fresh and not m.get("missing_since") and (not m.get("date") or m["date"] < edge)]


def load_pending(folder: pathlib.Path, at: datetime) -> dict[str, Any] | None:
    """다 못 본 판의 다 본 상자들 — 없거나 못 읽으면 None(메일함에서 다시 읽으면 되는 이음 자료라 처음부터 본다). 기한(`PENDING_MAX_MIN`)을
    넘은 상자 그림은 버린다."""
    try:
        data = st.read_json(folder / C.PENDING_FILE)
    except st.Unreadable:
        return None
    if data is None or data.get("format") != C.FORMAT:
        return None
    oldest = at - timedelta(minutes=C.PENDING_MAX_MIN)
    boxes = {k: v for k, v in (data.get("boxes") or {}).items() if (tm.parse(v.get("read_at")) or oldest) > oldest}
    return {**data, "boxes": boxes}


def save_pending(folder: pathlib.Path, folders: list[str], done: dict[str, Any]) -> None:
    """다 본 상자들을 이어 볼 파일에 남긴다 — 다음 판이 잇는다."""
    st.write_json(folder / C.PENDING_FILE, {"format": C.FORMAT, "folders": folders, "boxes": done})


def drop_pending(folder: pathlib.Path) -> None:
    """다 본 판이 이어 볼 파일을 걷는다."""
    (folder / C.PENDING_FILE).unlink(missing_ok=True)


def recent_mails(run: Run, edge: str) -> dict[str, dict[str, Any]] | None:
    """`edge` 뒤의 메일을 상자를 가로질러 한 목록(`list --since`)으로 받는다 — 상자마다 따로 읽으면 폴더마다 보낸 분 채우기가 따로 돌아 몇
    배가 든다. 내는 것 — 상자 열쇠 → {mails}. 손이 훑는 상한에 닿았거나 · 쪽마다 댄 총수가 달라졌거나(받는 사이 목록이 바뀌어 `--start` 가
    밀렸다) · 판의 시간 상한 · 쪽의 안전 상한(`SINCE_PAGES_MOST`)을 넘으면 None(상자마다 읽는다)."""
    got: dict[str, dict[str, Any]] = {}
    totals: set[int] = set()
    start: int | None = 1
    for _ in range(C.SINCE_PAGES_MOST):
        if run.over_budget():
            return None
        answer = run.hand(["list", "--since", edge, "--start", str(start)])
        if answer.code != C.HAND_EXIT_OK:
            return None
        mails, start, stuck, total = HA.since_of(answer.answer, answer.command)
        totals.add(total)
        if stuck or len(totals) > 1:
            return None
        for m in mails:
            got.setdefault(D.box_key(*D.place(m)), {}).setdefault(m["unid"], m)
        if start is None:
            return {k: {"mails": list(v.values())} for k, v in got.items()}
    return None


def walk_boxes(run: Run, frame: Frame, state: dict[str, Any], done: dict[str, Any], edge: str, whole: bool) -> list[dict[str, str]]:
    """다 본 상자(`done`)를 건너 상자마다 읽어 `done` 에 더한다 — 머리가 지난 모습과 같은 상자는 `edge` 뒤의 최근 메일(한 목록 `recent_mails` —
    못 받으면 상자마다 최근 쪽)만 읽고 옛 메일은 지난 모습에서 싣고(`carried`), 다른 상자와 `whole` 이면 끝까지 읽는다. 판의 시간 상한을
    넘으면 남은 상자는 덜 본 자리다. 머리가 바뀐 상자를 먼저 읽는다 — 가장 먼저 읽은 상자에서 없어진 메일만 이번 판에 「사라짐」으로 서기
    때문이다(`D.compare`). 내는 것 — 덜 본 자리. 부작용 — `done` 의 상자마다 머리(total · top)와 다시 읽은 폭(`reread` — recent ·
    whole)을 적는다."""
    short: list[dict[str, str]] = []
    picture = state.get("picture")
    unsure = {D.box_key(*D.place(m)) for m in (state.get("mails") or {}).values() if m.get("missing_since")}   # 확인 중인 메일은 끝까지 읽어야 가른다
    steady = {D.box_key(b, p) for b, p in frame.boxes
              if not whole and D.box_key(b, p) not in unsure and unchanged(picture, D.box_key(b, p), frame.heads.get(D.box_key(b, p)))}
    shared, asked, read_at = None, False, ""
    for box, path in sorted(frame.boxes, key=lambda b: D.box_key(*b) in steady):
        key = D.box_key(box, path)
        if key in done:
            continue
        if key in steady and not asked:
            read_at, asked = tm.stamp(tm.now()), True
            shared = recent_mails(run, edge)
        if run.over_budget():
            short.append({"box": key, "why": "budget"})
            continue
        head = frame.heads.get(key)
        recent = key in steady
        if recent and shared is not None:
            mails = (shared.get(key) or {}).get("mails") or []
            swept = {"mails": mails, "complete": True, "unfilled": sum(1 for m in mails if box == D.FOLDER and not m.get("addr")),
                     "read_at": read_at, "paged": False}
        else:
            swept = sweep_box(run, box, path, edge if recent else None)
        if not swept["complete"]:
            short.append({"box": key, "why": swept["why"], **({"said": swept["said"]} if swept.get("said") else {})})
            continue
        mails, unfilled = swept["mails"], swept.get("unfilled", 0)
        if recent:
            kept = carried(state, box, path, {m["unid"] for m in mails}, edge)
            mails = mails + kept
            unfilled += sum(1 for m in kept if box == D.FOLDER and not m.get("addr"))
        done[key] = {"read_at": swept["read_at"], "unfilled": unfilled, "mails": mails, "paged": bool(swept.get("paged")),
                     "reread": "recent" if recent else "whole", **({"total": head["total"], "top": head["top"]} if head else {})}
    return short


def one_picture(done: dict[str, Any], boxes: list[tuple[str, str]]) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    """다 본 상자들을 메일함 한 모습으로 합친다 — 두 상자에 선 메일은 나중에 읽은 상자가 지금 자리다(읽는 사이 옮겨졌다). 내는 것 — (상자마다
    읽은 때, 메일 번호마다 메일)."""
    read_at = {key: v["read_at"] for key, v in done.items() if key in {D.box_key(b, p) for b, p in boxes}}
    seen: dict[str, dict[str, Any]] = {}
    when: dict[str, str] = {}
    for key, got_box in done.items():
        if key not in read_at:
            continue
        for mail in got_box["mails"]:   # 두 상자에 서면 나중에 읽은 상자가 지금 자리다 — 읽는 사이 옮겨졌다
            if mail["unid"] not in seen or got_box["read_at"] > when[mail["unid"]]:
                seen[mail["unid"]], when[mail["unid"]] = mail, got_box["read_at"]
    return read_at, seen


def resume(folder: pathlib.Path, at: datetime, frame: Frame, whole: bool) -> tuple[dict[str, Any], str]:
    """이어 볼 상자들 — 다 못 본 판이 남긴 다 본 상자 가운데, 남긴 뒤 머리(통 수 · 맨 위 메일)가 그대로인 것. 머리가 달라졌거나 못 견주면 그 사이
    온 메일이 빠지지 않게 다시 읽고, `whole` 이면 최근만 읽어 둔 상자도 다시 읽는다. 폴더 목록이 그 사이 바뀌었으면 다 버리고 처음부터 본다.
    내는 것 — (다 본 상자, 판 메모)."""
    pending = load_pending(folder, at)
    note = []
    if pending and pending.get("folders") != frame.folders:
        pending = None
        note.append("폴더 목록이 바뀌어 이어 보던 판을 버리고 처음부터 봤다")
    kept = {k: v for k, v in ((pending or {}).get("boxes") or {}).items()
            if unchanged(pending, k, frame.heads.get(k)) and (not whole or v.get("reread") == "whole")}
    return kept, " · ".join(note)


def compare_picture(state: dict[str, Any], picture: dict[str, Any] | None, frame: Frame, seen: dict[str, dict[str, Any]],
                    read_at: dict[str, str], done: dict[str, Any], at: datetime, journal: D.Journal) -> tuple[str, list[dict[str, Any]]]:
    """다 본 메일함을 지난 모습과 견줘 메일 · 폴더 · 규칙의 바뀜을 내고 지금 모습의 메일을 고친다 — 지난 모습이 없으면 바닥만 적는다(첫 판).
    내는 것 — (끝 낱말, 바뀜)."""
    if picture is None:
        state["mails"] = {u: {**m, "first_seen": None} for u, m in seen.items()}
        return FIRST, []
    stamp, last_look = tm.stamp(at), tm.parse(state.get("last_look"))
    since = tm.parse(picture["started"])
    events = D.compare_folders(picture.get("folders") or [], frame.folders, stamp, journal, since)
    if frame.rules_read and picture.get("rules_read", True):
        events += D.compare_rules(picture.get("rules") or [], frame.rules, stamp, journal, since)
    paged = {key for key, v in done.items() if v.get("paged")}
    state["mails"], made = D.compare(state["mails"], picture["started"], seen, read_at, paged, stamp, last_look, state["gone"], journal)
    return DONE, events + made


def new_picture(state: dict[str, Any], frame: Frame, read_at: dict[str, str], done: dict[str, Any], at: datetime) -> None:
    """다 본 판의 새 지금 모습 — 메일함의 그림(때 · 폴더 · 규칙 · 상자마다 읽은 때와 머리) · 다 본 때를 적는다. 다 본 때는
    앞 판에서 이어 받은 상자를 읽은 때까지 쳐 가장 이른 때다 — 읽는 쪽이 이 때 뒤의 틈을 손으로 잇는다."""
    looked = min(tm.stamp(at), *read_at.values())
    state["picture"] = {"started": min(read_at.values()), "ended": tm.stamp(tm.now()), "folders": frame.folders, "rules": frame.rules,
                        "rules_read": frame.rules_read,
                        "boxes": {k: {"read_at": done[k]["read_at"], "unfilled": done[k].get("unfilled", 0),
                                      **{f: done[k][f] for f in ("total", "top") if f in done[k]}} for k in read_at}}
    state.pop("cursor", None)
    state["last_full_done"] = looked
    state["last_new_done"] = looked


def run_full(run: Run, state: dict[str, Any], folder: pathlib.Path, at: datetime, whole: bool) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
    """한 판 — 폴더 · 상자 머리 · 규칙을 받고, 이어 볼 상자를 잇고, 상자를 돌고(`walk_boxes` — `whole` 이면 상자마다 끝까지), 덜 봤으면 다 본
    상자를 남기고(그 새 메일은 적는다), 다 봤으면 한 모습으로 합쳐 지난 모습과 견주고 새 지금 모습을 짓는다. 내는 것 — (결과, 바뀜, 판 값 —
    머리를 받은 초 · 상자를 돈 초 · 최근만 · 통째로 다시 읽은 상자 수도)."""
    began = time.monotonic()
    frame = mailbox_frame(run, state)
    heads_s = round(time.monotonic() - began, 1)
    picture = state.get("picture")
    done, note = resume(folder, at, frame, whole)
    began = time.monotonic()
    try:
        short = walk_boxes(run, frame, state, done, recent_edge(at), whole)
    except SessionLost:
        state["last_full_try"] = tm.stamp(at)
        save_pending(folder, frame.folders, done)   # 다 본 상자는 다음 판이 잇는다
        raise
    journal = D.Journal.load(st.home())
    info: dict[str, Any] = {"boxes": len(frame.boxes), "short": short, "note": note, "unfilled": sum(v.get("unfilled", 0) for v in done.values()),
                            "heads_s": heads_s, "boxes_s": round(time.monotonic() - began, 1),
                            "reread": {w: sum(1 for v in done.values() if v.get("reread") == w) for w in ("recent", "whole")}}
    state["last_full_try"] = tm.stamp(at)
    if short:
        save_pending(folder, frame.folders, done)
        events = add_new(state, (m for got_box in done.values() for m in got_box["mails"]), at, journal) if picture is not None else []
        return PARTIAL, events, info
    read_at, seen = one_picture(done, frame.boxes)
    outcome, events = compare_picture(state, picture, frame, seen, read_at, done, at, journal)
    new_picture(state, frame, read_at, done, at)
    drop_pending(folder)
    return outcome, events, info


# ── 판 맺기 ─────────────────────────────────────────────────────────────────────

def finish(folder: pathlib.Path, lock: st.Lock, state: dict[str, Any], at: datetime, ended: Ended, run: Run | None, notes: list[str]) -> int:
    """판을 맺는다 — 판 기록을 짓고, 잠금을 잃었으면(풀린 판이 깨어났다) 아무것도 안 쓰고, 아니면 바뀜 · 지금 모습 · 판 기록을 쓰고 판 끝
    한 줄을 낸다. 종료 값 — 0 됐다 · 1 멈췄다."""
    record = round_record(at, ended, run, notes, state)
    if not lock.owns():
        print(LOST_LOCK)
        return EXIT_STOPPED
    save_round(folder, state, record, ended.events, at)
    print(SW.summary(record))
    return EXIT_OK if record["outcome"] in (DONE, FIRST) else EXIT_STOPPED


def round_record(at: datetime, ended: Ended, run: Run | None, notes: list[str], state: dict[str, Any]) -> dict[str, Any]:
    """판 기록 한 줄 — 때 · 갈래 · 끝 · 손 부르기 · 줄 · 초 · 새 메일과 바뀜의 수 · 판 값 · 메모, 메일함 전체를 다 본 판은 받은편지함 셈."""
    record = {"started": tm.stamp(at), "ended": tm.stamp(tm.now()), "mode": ended.mode, "outcome": ended.outcome,
              "calls": run.calls if run else 0, "lines": run.lines if run else 0, "seconds": run.seconds() if run else 0,
              "new": sum(e["kind"] == D.NEW for e in ended.events), "changes": sum(e["kind"] != D.NEW for e in ended.events),
              **{k: v for k, v in ended.info.items() if v not in (None, "", [], 0)}}
    if notes:
        record["note"] = " · ".join([*notes, *([record["note"]] if record.get("note") else [])])
    if ended.mode == FULL and ended.outcome in (DONE, FIRST):
        record["inbox"] = inbox_count(state)
    return record


def save_round(folder: pathlib.Path, state: dict[str, Any], record: dict[str, Any], events: list[dict[str, Any]], at: datetime) -> None:
    """판을 쓴다 — 바뀜마다 판의 때를 달고, 지금 모습에 마지막 판을 적고, 바뀜 → 접기 → 지금 모습 → 판 기록 차례로 쓴다. 지금 모습을 못
    바꿔 끼우면 판 기록의 끝을 그것으로 바꾼다. 바뀜을 먼저 쓰는 것은 그 사이 멈춰도 바뀜을 잃지 않게 하려는 것이고, 그렇게 남은 바뀜은 다음 판이
    걷고 다시 적는다(`drop_unsettled`)."""
    for e in events:
        e["run"] = record["started"]
    state["last_run"] = {k: record[k] for k in ("started", "ended", "mode", "outcome") if k in record}
    for k in ("note", "said", "short"):
        if k in record:
            state["last_run"][k] = record[k]
    try:
        if record["outcome"] in (DONE, FIRST, PARTIAL):   # 메일을 견준 판만 — 멈춘 판은 그 바뀜을 다시 못 낸다
            drop_unsettled(folder, state)
            if state.get("generation"):
                events = [{**e, "base": state["generation"]} for e in events]
            state["generation"] = secrets.token_hex(8)
        st.append(folder / C.EVENTS_FILE, events)
        compact(folder, state, at)
        st.write_json(folder / C.STATE_FILE, state)
    except st.SwapFailed as exc:
        record["outcome"], record["note"] = SWAP, str(exc)
    st.append(folder / C.RUNS_FILE, [record])


def drop_unsettled(folder: pathlib.Path, state: dict[str, Any]) -> None:
    """바뀜은 적었는데 지금 모습을 못 바꿔 끼운 판의 바뀜을 걷는다 — 이번 판이 같은 옛 모습과 다시 견주어 그 바뀜을 또 낸다. 그런 바뀜은 견준 지금
    모습의 표(`base`)가 아직 그대로인 줄이다 — 바꿔 끼운 판은 표(`generation`)를 새로 짓는다."""
    if not state.get("generation"):
        return
    try:
        rows, _ = st.read_jsonl(folder / C.EVENTS_FILE)
    except st.Unreadable:
        return                               # 못 읽은 기록은 새로 쓰지 않는다 — 두 번 적히는 쪽이 기록을 잃는 쪽보다 가볍다
    kept = [r for r in rows if r.get("base") != state["generation"]]
    if len(kept) != len(rows):
        st.rewrite_jsonl(folder / C.EVENTS_FILE, kept)


def compact(folder: pathlib.Path, state: dict[str, Any], at: datetime) -> None:
    """오래된 새 메일 · 바뀜 · 판 기록을 접고, 지금 모습에 없는 메일의 남긴 본문을 걷고, 사라진 메일의 기억을 덜어 낸다 — 하루에 한 번. 지금 모습은 늘 한 장이다."""
    last = tm.parse(state.get("compacted"))
    if last is not None and at - last < timedelta(hours=C.COMPACT_EVERY_H):
        return
    edge = tm.stamp(at - timedelta(days=C.RETAIN_DAYS))
    for name, key in ((C.EVENTS_FILE, "at"), (C.RUNS_FILE, "started")):
        try:
            rows, bad = st.read_jsonl(folder / name)
        except st.Unreadable:
            continue                     # 못 읽은 기록은 접지 않는다 — 빈 것으로 읽어 새로 쓰면 기록이 다 사라진다
        kept = [r for r in rows if str(r.get(key) or "") >= edge]
        if len(kept) != len(rows) or bad:
            st.rewrite_jsonl(folder / name, kept)
    gone_edge = tm.stamp(at - timedelta(days=C.GONE_KEEP_DAYS))
    state["gone"] = {u: g for u, g in (state.get("gone") or {}).items() if str(g.get("at") or "") >= gone_edge}
    try:
        kept_letters.keep_only(state["mails"])
    except (sqlite3.Error, OSError):
        pass                                 # 못 걷은 본문은 다음에 접을 때 다시 걷는다 — 스캔은 그대로 맺는다
    state["compacted"] = tm.stamp(at)


def inbox_count(state: dict[str, Any]) -> list[int]:
    """받은편지함의 [통 수, 안 읽음] — 자리를 확인 중인 메일은 뺀다. 메일함 전체를 다 본 판만 싣는다(`reader.py signals` 가 읽는다)."""
    inbox = [m for m in (state.get("mails") or {}).values() if m.get("box") == D.INBOX and not m.get("missing_since")]
    return [len(inbox), sum(bool(m.get("unread")) for m in inbox)]
