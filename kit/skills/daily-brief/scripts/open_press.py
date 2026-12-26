"""창을 여는 누름 둘(결재 창 열기 · 메일 열기)을 거두는 손 — 누름을 맡아 회사 손을 띄워 두고, 끝난 것의 끝을 그 창에 적는다(`collect_spawned`). 기다리지 않아 여는 동안 다른
누름을 제때 맡는다. 결재는 누른 창의 보고 글에 링크로 선 문서만, 메일은 이 스킬이 지은 창에서 누른 것이면 연다.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import brief_const as C
import cli
import clock as T
import edge as E
import press_kinds as M
import proc_base as P
import store as S
from brief_files import is_window
from brief_inline import APPROVAL as APPROVAL_ID, UNID, approvals_in
from call_hand import SESSION_ERROR, Borrow, answer_of, piped
from render_base import mailbox_in
from secretary_base import decode, skills_root

SKILLS = skills_root(pathlib.Path(__file__).resolve())
APPROVAL = SKILLS / "company-approval" / "scripts" / "approval.py"
MAIL = SKILLS / "company-mail" / "scripts" / "mail.py"


# ── 띄워 두고 거둔다 ─────────────────────────────────────────────────────────

@dataclass
class Spawned:
    """띄워 둔 누름 하나 — 창에 적어 둔 맡은 값(`taken`) · 띄운 프로세스나 바로 맺을 끝(`got`) · 빌림 · 띄운 때."""
    taken: str
    got: subprocess.Popen | tuple[str, str]
    borrow: Borrow | None
    started: float = field(default_factory=time.monotonic)


def collect_spawned(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: Any, done: Callable[..., Any],
                    borrow: Callable[[], Borrow] | None = None, again: Callable[..., bool] | None = None) -> str:
    """띄워 두고 거두는 누름 한 종류의 걸음 — 거둘 때인 누름을 맡아 곁의 손을 띄워 두고(`spawn_due`), 끝난 것의 끝을 창에 적는다(`reap`). 기다리지
    않아 여는 동안 다른 누름을 제때 맡는다."""
    held = hand.spawned.setdefault(kind.key, {})
    spawn_due(kind, tab, folder, held, borrow)
    return M.summed(kind, reap(kind, tab, held, done, again))


def spawn_due(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, held: dict[str, Spawned], borrow: Callable[[], Borrow] | None) -> None:
    """거둘 때인 누름마다 맡고(창의 값이 그대로일 때만 — 한 누름은 한 번 띄운다) 곁의 손을 띄워 `held` 에 둔다. `kind.job(폴더, 칸, 누름)` 은
    프로세스, 또는 바로 맺을 (끝, 말)을 낸다. `borrow` 면 띄우는 동안 세션을 쓴다고 적는다."""
    for cell, (raw, press) in E.cells(tab.seen(M.HAND_KEYS), kind.key).items():
        if kind.due(press) is None or press.get("taken") or cell in held:
            continue
        taken = E.packed({**press, "taken": T.seoul_stamp()})
        if not tab.swap(kind.key + cell, raw, taken):
            continue
        got = kind.job(folder, cell, press)
        lent = borrow() if borrow else None
        if lent and not isinstance(got, tuple):
            lent.hold_on()
        held[cell] = Spawned(taken, got, lent)


def reap(kind: M.Kind, tab: E.Tab, held: dict[str, Spawned], done: Callable[..., Any], again: Callable[..., bool] | None) -> list[str]:
    """띄워 둔 것 가운데 끝난 것(`done(프로세스, 띄운 때)`)의 끝을 맡은 값 그대로일 때만 그 창에 적고 `held` 에서 뺀다 — 끝을 적기 전
    `again(칸, 띄워 둔 것, 끝)` 이 참이면(다시 띄웠다) 아직 안 맺는다. 내는 것 — 맺은 끝의 낱말들."""
    said = []
    for cell, one in list(held.items()):
        end = one.got if isinstance(one.got, tuple) else done(one.got, one.started)
        if end is None or (again and again(cell, one, end)):
            continue
        tab.swap(kind.key + cell, one.taken, E.packed(kind.back(json.loads(one.taken), *end)))
        del held[cell]
        said.append(end[0])
    return said


def spawn_answer(proc, started: float, limit: float, failed: Callable[[str], tuple[str, str]]) -> dict | tuple[str, str] | None:
    """띄운 곁의 손이 끝났으면 그 JSON 답, 아직이면 None. 시한(`limit` 초)을 넘기면 끊고 못 띄움의 끝(`failed(까닭)`)."""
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
    APPR_OPENED: "결재 창을 띄웠습니다 — 결재 · 반려는 그 창에서 누르시면 됩니다. 안 보이시면 작업 표시줄의 Edge 를 눌러 주세요",
    APPR_SESSION: "사내 로그인이 끊겨 결재 창을 못 띄웠습니다 — 대화에서 「EP 로그인 해 줘」 하신 뒤 다시 누르시면 됩니다",
    APPR_FAILED: "결재 창을 못 띄웠습니다 — {why}. 대화에서 「그 결재 창 띄워 줘」 하시면 띄웁니다",
}


def appr_failed(why: str) -> tuple[str, str]:
    """결재 창을 못 띄운 끝."""
    return APPR_FAILED, APPR_WORDS[APPR_FAILED].format(why=why)


def start_approval(doc: str) -> subprocess.Popen | tuple[str, str]:
    """결재 손 open 한 번을 띄우고 기다리지 않는다 — 그 프로세스, 못 띄웠으면 그 끝."""
    if not APPROVAL.is_file():
        return appr_failed("결재 스킬이 곁에 없습니다")
    try:
        return subprocess.Popen(P.python_argv(APPROVAL, "open", doc), **piped())
    except OSError as exc:
        return appr_failed(f"결재 손을 못 띄웠습니다({type(exc).__name__})")


def approval_done(proc: subprocess.Popen, started: float) -> tuple[str, str] | None:
    """띄운 open 이 끝났으면 (끝, 말), 아직이면 None. `C.APPR_OPEN_S` 를 넘기면 끊고 못 띄움으로 맺는다."""
    got = spawn_answer(proc, started, C.APPR_OPEN_S, appr_failed)
    if not isinstance(got, dict):
        return got
    if proc.returncode == 0 and got.get("state") == "opened":
        return APPR_OPENED, APPR_WORDS[APPR_OPENED]
    if got.get("error") == SESSION_ERROR:
        return APPR_SESSION, APPR_WORDS[APPR_SESSION]
    return appr_failed(cli.person_said(str(got.get("message") or "결재 손이 답하지 않았습니다")))


def open_approval(folder: pathlib.Path, doc: str, press: dict) -> subprocess.Popen | tuple[str, str]:
    """누른 결재 문서 하나의 창을 띄우기 시작한다 — 누른 창의 보고 글에 링크로 선 문서만."""
    got = S.page_brief(folder, str(press.get("brief") or ""))
    if not APPROVAL_ID.match(doc) or got is None or doc not in approvals_in(got[1]):
        return appr_failed("누르신 결재를 그 보고 글에서 찾지 못했습니다")
    return start_approval(doc)


def retry_or_release(doc: str, one: Spawned, end: tuple[str, str]) -> bool:
    """결재 창 열기의 끝을 적기 전 빌림의 갈림 — 세션 없음이면 돌려준 로그인을 잠깐 빌려 다시 띄우고 참(아직 안 맺는다), 아니면 빌린 세션을
    놓고 거짓(띄운 결재 창은 사람이 그 세션에서 누르니 돌려주기를 그만큼 미룬다)."""
    borrow = one.borrow
    if end[0] == APPR_SESSION and borrow.tried and borrow.lent:   # 빌린 로그인 위에서도 세션 없음 — `hold_on` 만 한 판의 `lent` 는 빌림이 아니다
        borrow.futile = True
    if end[0] == APPR_SESSION and borrow.take():
        one.got, one.started = start_approval(doc), time.monotonic()
        return True
    borrow.give(hold=end[0] == APPR_OPENED)
    return False


def collect_approvals(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: Any) -> str:
    """「결재 창 열기」 누름을 거둔다 — 세션 없음이면 돌려준 로그인을 빌려 한 번 더 띄운다."""
    return collect_spawned(kind, tab, folder, hand, approval_done, lambda: Borrow(folder, "appr", C.APPR_OPEN_S + C.LEND_CALL_S), retry_or_release)


# ── 메일 열기 ──────────────────────────────────────────────────────────────

# 보고 창은 비서 쪽 Edge 에 뜨고, 그 창이 로그인한 판은 보고가 끝나면 로그인이 사람의 평소 Edge 로 돌아가 비서 쪽 메일 세션이 끊긴다. 그래서 손이 있으면 창은 링크를
# 바로 열지 않고 누름을 남기고, 손이 메일 손의 open 으로 세션이 사는 Edge 에 연다. 손이 없거나 늦으면 창이 누를 때 쥔 탭을 링크로 보낸다(report.js)
MAIL_OPENED, MAIL_FAILED = C.OPENED, "failed"
MAIL_WORDS = {MAIL_OPENED: "메일을 열었습니다 — {where}", MAIL_FAILED: "메일을 못 열었습니다 — {why}"}


def mail_failed(why: str) -> tuple[str, str]:
    """메일을 못 연 끝."""
    return MAIL_FAILED, MAIL_WORDS[MAIL_FAILED].format(why=why)


def open_mail(folder: pathlib.Path, cell: str, press: dict) -> subprocess.Popen | tuple[str, str]:
    """누른 메일 한 통을 메일 손의 open 으로 띄우기 시작한다 — 누른 창이 지은 메일함 주소로. 창은 보고 글에 없는 메일(찾아 드린 것 ·
    빼고 미룬 것)도 링크로 세우니 번호는 꼴만 본다."""
    unid, name = cell.upper(), str(press.get("brief") or "")
    if not UNID.match(unid):
        return mail_failed("메일 번호의 꼴이 아닙니다")
    box = window_mailbox(folder, name)
    if box is None or not MAIL.is_file():
        return mail_failed("메일함 주소나 메일 손이 없습니다")
    try:
        return subprocess.Popen(P.python_argv(MAIL, "--url", box, "open", unid, "--json"), **piped())
    except OSError as exc:
        return mail_failed(f"메일 손을 못 띄웠습니다({type(exc).__name__})")


def mail_done(proc: subprocess.Popen, started: float) -> tuple[str, str] | None:
    """띄운 open 이 끝났으면 (끝, 말), 아직이면 None. `C.MAIL_OPEN_S` 를 넘기면 끊고 못 엶으로 맺는다(창이 쥔 탭을 링크로 보낸다)."""
    got = spawn_answer(proc, started, C.MAIL_OPEN_S, mail_failed)
    if not isinstance(got, dict):
        return got
    if proc.returncode == 0 and got.get("where"):
        return MAIL_OPENED, MAIL_WORDS[MAIL_OPENED].format(where=str(got.get("said") or "").strip().split(" — ")[0])
    return mail_failed(cli.person_said(str(got.get("said") or "메일 손이 답하지 않았습니다")))


def window_mailbox(folder: pathlib.Path, name: str) -> str | None:
    """그 창 HTML 이 남긴 메일함 주소 — 창이 링크를 지은 그 주소다. 이름이 보고 창의 꼴이 아니거나 없거나 못 읽으면 None."""
    if not is_window(name):
        return None
    try:
        raw = S.read_bytes(folder / name)
    except S.Unreadable:
        return None
    return mailbox_in(decode(raw)) if raw else None


def collect_mails(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: Any) -> str:
    """메일 링크 누름을 거둔다."""
    return collect_spawned(kind, tab, folder, hand, mail_done)
