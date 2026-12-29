"""보고 창이 열려 있는 동안 곁에 떠서 부탁 · 열기 · 일정 넣기와 빼기 · 고치신 값 · 비서의 몫 · 보고 시각 · 스위치의 누름을 차례로 거둬 시키고, 받았나와 그 끝을 창에 적으며, 창이 다 닫히면 스스로 끝난다. 부르는 꼴은 거두는 손 `ticks.py`
의 `--watch`(창 곁의 손) · `--presses`(시계 판의 뒷받침)이고, 두 길은 표의 같은 줄로 재고 같은 칸을 적는다.

- **부탁 · 창 열기 · 맡길 일은 창 곁의 손만 거둔다** — 자리를 뜬 뒤에 창이 뜨면 놀란다. 못 부른 고름은 남아 시계 판이 받는다
- **오래 걸리는 부름 사이에도** 숨 표를 적고 맡긴 일을 돌본다(`Hand.tend`)

`--watch` 는 아무것도 안 찍고 열린 보고 창이 없어지거나 로그인 Edge 에 못 닿으면 끝난다. 무엇을 지키고 왜 그런가는 `references/DESIGN-window.md` 「일정에
넣기」가 든다.
"""

from __future__ import annotations

import functools
import json
import os
import pathlib
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import asks as A
import brief_const as C
import choices as H
import cli
import clock as T
import edge as E
import hand_edition as HE
import open_press as O
import press_kinds as M
import proc_base as P
import put_press as U
import runs as R
import state as V
import unattended_link as L
from call_hand import EXIT_SESSION, WAIT_STEP_S, run_unattended, tell_news, ticker
from detach import start_detached
from oslock import OsLock
from put_press import put_presses
from records import ADDED, ALREADY, FAILED, MOVED, PAST, SESSION, UNSURE

TICKS = pathlib.Path(__file__).resolve().parent / "ticks.py"
HAND_LOCK = "daily-brief-hand.lock"            # 창 곁의 손 하나 — 쥔 동안 산다. 둘째 손은 못 쥐고 바로 끝난다
HAND_LOG = "daily-brief-hand.log"              # 그 손이 언제 떴고 왜 끝났나 — 마지막 판만(뜰 때마다 새로 쓴다)
KNOWN_FIX = "known_fix.py"                      # 고치신 호칭 · 윗분 · 갈래를 업무 파일에 적는 손 — `unattended/` 에 산다
FIX_TIMEOUT_S = 150                             # 고치신 호칭 · 윗분 · 갈래 하나를 업무 파일에 적는 시한(초) — 윗분이면 주소록을 두 번까지 묻는다
FIX_LOST = "바뀌었는지 확인하지 못했습니다 — 다시 눌러 주세요"
STEP_S = 1.0                                   # 창 곁의 손이 누름을 보는 사이 — 이 PC 의 디버깅 포트만 부른다
ERRORS_MOST = 5                                # 창 곁의 손이 Edge 와 연달아 이만큼 못 주고받으면 끝난다(Edge 가 닫혔다)
NO_TAB_GRACE_S = 10                            # 열린 보고 창이 이만큼 내리 안 보여야 창 곁의 손이 끝난다 — 막 연 탭은 잠깐 file: 주소가 아니다


# ── 비서가 할 몫 ─────────────────────────────────────────────────────────────

def take_choice(folder: pathlib.Path, key: str, on: bool | str, at: str) -> tuple[str, bool]:
    """기능 하나의 고름(이메일 보고의 차례면 그 이름)을 적는다 — (사람에게 할 말, 따르지 않았나). 「잔일」을 고르셨거나 그 소개가 선 창을 보셨으면
    소개를 받으신 것이다."""
    if key in (H.TOLD, H.CHORES):
        H.tell(folder)
    if key == H.TOLD:
        return "소개를 보셨습니다", False
    if key == H.MAIL_WAY and on in H.WAYS:
        return H.follow_way(folder, on, T.parse(at))
    if key not in H.FEATURES or not isinstance(on, bool):
        return "모르는 기능입니다", True
    said, refused = H.follow(folder, key, on, T.parse(at))
    return (f"{said}. {tell_news(folder)}" if key == H.NEWS and not refused else said), refused


def collect_choices(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand | None", eager: bool = False) -> str:
    """창에서 고르신 기능의 켬 · 끔을 그 자리에서 적고 받았나를 돌려 적는다."""
    taken = []
    for key, row, got in M.waiting(kind, tab, eager):
        end = kind.job(folder, key, *got)
        M.hand_back(kind, tab, key, row, kind.back(row, *end))
        tab.write([V.row(folder)])
        taken.append(key)
    return M.summed(kind, taken)


# ── 고치신 호칭 · 윗분 · 갈래 ──────────────────────────────────────────────────────

def fix_known(folder: pathlib.Path, key: str, value: str) -> tuple[str, str, list[dict]]:
    """고치신 값 하나를 적는다(`unattended/known_fix.py`) — (끝, 창에 적을 말, 고르실 분들). `key` 는 「user:<칸>」 · 「area:<갈래>」."""
    kind, _, name = key.partition(":")
    code, out = run_unattended(folder, [KNOWN_FIX, kind, f"--name={name}", f"--value={value}"], FIX_TIMEOUT_S)
    try:
        end = json.loads(cli.end_line(out))
        return (SESSION if code == EXIT_SESSION else FAILED if end["refused"] else ADDED), str(end["said"]), list(end["picks"])
    except (ValueError, KeyError, TypeError):
        return FAILED, FIX_LOST, []


def collect_fixes(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand | None", eager: bool = False) -> str:
    """고치신 값마다 적고 끝과 지금 모습을 돌려 적는다. 주소록을 못 본 값은 남아 다음에 다시 한다."""
    ended = []
    for key, row, value in M.waiting(kind, tab, eager):
        got = kind.job(folder, key, value)
        M.hand_back(kind, tab, key, row, kind.back(row, *got))
        tab.write([V.row(folder)])
        ended.append(got[0])
    return M.summed(kind, ended)


# ── 이메일 보고 · 문서함 읽기 · 쓰는 앱 · 보고 시각 ────────────────────────────────────

def tell_clock(args_of: Callable[..., list[str]], folder: pathlib.Path, *got: Any) -> tuple[bool | None, str]:
    """창에서 고르신 것 하나를 시계의 명령으로 건다 — `unattended_link.clock_said` 의 답. 시계 판이 창의 고름을 받을 때와 같은 자로 재고 건다: 그 뒤
    대화에서 바꾸셨으면 안 건다."""
    return L.clock_said(functools.partial(run_unattended, folder), args_of(*got))


def eul(word: str) -> str:
    """조사 「을/를」 — 끝 글자에 받침이 있으면 「을」."""
    last = word[-1:]
    return "을" if "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 else "를"


def collect_said(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창의 고름 하나를 거둔다 — 시계의 명령으로 걸고 받았나 · 까닭을 그 창에 적는다. 못 부른 고름은 「해 본 때」를 적어 두었다가 다시 해 보고, 그 사이
    시계 판이 받는다."""
    for key, row, got in M.waiting(kind, tab):
        refused, said = kind.job(folder, *got)
        if refused is None:
            M.hand_back(kind, tab, key, row, {**row, "tried": T.seoul_stamp()})
            return f"{kind.name}{eul(kind.name)} 못 걸었다({said}) — 시계 판이 받는다"
        M.hand_back(kind, tab, key, row, kind.back(row, said, refused))
        tab.write([V.row(folder)])
        return f"{kind.name} — {said}"
    return ""


FIRST_UNSURE = ("걸렸는지 확인하지 못했습니다 — 위에 「안 걸림」이라고 서 있으면 다시 눌러 주세요. 또 안 되면 대화에서 「보고 시각 걸어 줘」 하고 "
                "말씀해 주세요")   # 처음 거는 명령이 제때 안 끝났거나 못 불렸다


def collect_times(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """보고 시각 고름을 거둔다 — 걸린 시각에서 바꾸신 것은 다른 고름과 같다. 처음 거시는 것(보던 시각이 없다)은 받아 줄 시계 판이 아직 없어 이 손이 끝까지
    맺는다: 맡았다고 먼저 적고(둘째 손이 또 걸지 않는다), 끝을 못 받았으면 그렇다고 적는다."""
    raw, row = E.cells(tab.seen(M.HAND_KEYS), kind.key).get("", ("", None))
    got = kind.due(row)
    if got is None or got[1]:
        return collect_said(kind, tab, folder, hand)
    row = {**row, "taken": T.seoul_stamp()}
    if not tab.swap(kind.key, raw, E.packed(row)):
        return ""                                   # 그 사이 창이 「못 걸었다」로 맺었다
    refused, said = kind.job(folder, *got)
    M.hand_back(kind, tab, "", row, kind.back(row, FIRST_UNSURE if refused is None else said, refused is not False))
    tab.write([V.row(folder)])
    return f"{kind.name} — {said}"


# ── 비서에게 부탁하기 ────────────────────────────────────────────────────────

def open_ask(folder: pathlib.Path, words: str, page: str, session: str, tick, cli: str = "") -> tuple[str, str]:
    """부탁 하나를 연다(`asks.take`) — (끝, 그 창에 적을 말). `tick` 은 기다리는 동안 거듭 부를 것, `cli` 는 그 세션을 낸 명령줄."""
    try:
        return A.take(folder, words, page, f"{T.seoul_now():%H:%M}", tick, session, cli)
    except Exception as exc:  # noqa: BLE001 — 맡은 부탁은 끝을 꼭 적는다: 손이 넘어지면 창이 「여는 중」에 묶이고 다른 누름도 멈춘다
        return A.FAILED, A.WORDS[A.FAILED].format(why=type(exc).__name__)


def collect_ask(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창 머리의 부탁을 거둔다 — 맡고(창의 값이 그대로일 때만) 대화를 연 뒤 끝을 그 창에 적는다. 들고 온 세션(「대화로 이어 가기」)은 이 손이 넘긴 판의
    것일 때만 잇는다 — 아니면 말만 채워 연다."""
    raw, row = E.cells(tab.seen(M.HAND_KEYS), kind.key).get("", ("", None))
    got = kind.due(row)
    if got is None:
        return ""
    words, page, session = got
    taken = {**row, "taken": T.seoul_stamp()}
    if not tab.swap(kind.key, raw, E.packed(taken)):
        return ""
    cli = hand.runs.sessions().get(session, "")
    state, said = kind.job(folder, words, page, session if cli else "", ticker[0], cli)
    M.hand_back(kind, tab, "", taken, kind.back(taken, state, said))
    tab.write([])
    return f"{kind.name} — {state}"


# ── 일정에 넣기 ────────────────────────────────────────────────────────────

def collect_puts(kind: M.Kind, tab: E.Tab, folder: pathlib.Path, hand: "Hand") -> str:
    """창 곁의 손이 「일정에 넣기」 누름을 거두는 걸음."""
    counts = put_presses(kind, tab, folder)
    return "거뒀다 — " + count_said(counts) if counts else ""


# ── 누름 종류 표 ────────────────────────────────────────────────────────────

def kind(measure: M.Measure, job: Callable[..., Any], collect: Callable[..., str]) -> M.Kind:
    """재는 반 → 누름 종류 한 줄."""
    return M.Kind(**vars(measure), job=job, collect=collect)


ASK = kind(M.ASK, open_ask, collect_ask)
MAIL_LINK = kind(M.MAIL, O.open_mail, O.collect_mails)
APPR = kind(M.APPR, O.open_approval, O.collect_approvals)
CHOICE = kind(M.CHOICE, take_choice, collect_choices)
UNDO = kind(M.UNDO, U.undo_entry, U.collect_undos)
FIX = kind(M.FIX, fix_known, collect_fixes)
PUT = kind(M.PUT, U.settle, collect_puts)
AWAY = kind(M.AWAY, functools.partial(tell_clock, functools.partial(L.switch_args, "away")), collect_said)
ECM = kind(M.ECM, functools.partial(tell_clock, functools.partial(L.switch_args, "ecm")), collect_said)
APP = kind(M.APP, functools.partial(tell_clock, functools.partial(L.switch_args, "copilot")), collect_said)
TIMES = kind(M.TIMES, functools.partial(tell_clock, L.times_args), collect_times)
# 창 곁의 손이 걸음마다 거두는 차례 — 사람이 창이 뜨기를 기다리는 셋이 맨 앞이다. 맡길 일의 누름은 이 표에 없다 — 누른 지 `brief_const.RUN_TAKE_S` 안에
# 맡아야 해서, 표의 줄이 오래 걸리는 동안에도 `Hand.tend` 가 맡는다(곁의 `runs.py`)
KINDS = (ASK, MAIL_LINK, APPR, CHOICE, UNDO, FIX, PUT, AWAY, ECM, APP, TIMES)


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
    """시계 판 한 번 — 열린 보고 창에 붙어 「일정에 넣기」 · 「빼기」 누름과 비서가 할 몫의 고름을 거둬 맺고, 지금 모습을 그 창에 적고, 창 곁의 손이 없으면 띄운 뒤 끝 줄을
    낸다. 열린 보고 창이 없으면 아무것도 안 연다. 종료 값 — 0 · 3 로그인 Edge 에 못 닿았다."""
    try:
        with E.connected() as cdp:
            tabs = E.brief_tabs(cdp)
            tab = filed_tab(cdp, tabs)
            counts = put_presses(PUT, tab, folder, time.monotonic() + within if within > 0 else None, eager=True)
            for kind in (CHOICE, UNDO, FIX):
                kind.collect(kind, tab, folder, None, eager=True)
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
    """열린 보고 창이 있으면 창 곁의 손을 띄운다(이미 돌면 안 띄운다 — `start_hand`) — 그 답, 열린 창이 없으면 None."""
    return start_hand(folder) if tabs else None


def round_words(counts: dict[str, int], started: bool | None) -> str:
    """시계 판의 끝 줄 — 「일정에 넣기」의 끝마다의 수(없으면 「거둘 누름 없음」), 창 곁의 손을 다시 띄웠으면 그 말."""
    said = count_said(counts)
    return (C.ROUND_HEAD + said if said else ROUND_NONE) + (ROUND_REHANDED if started else "")


def count_said(counts: dict[str, int]) -> str:
    """「일정에 넣기」 끝마다의 수 — 「넣음 2 · 세션 없음 1」."""
    return " · ".join(f"{COUNT_WORDS.get(k, k)} {n}" for k, n in counts.items())


# ── 창 곁의 손 ──────────────────────────────────────────────────────────────

def start_hand(folder: pathlib.Path) -> bool | None:
    """창 곁의 손을 띄운다 — True 띄웠다 · False 이미 돈다(그 손이 잠금을 쥐고 있다) · None 못 띄웠다. 업데이트 앞의 코드로 도는 손은 끝내고 새로 띄운다."""
    probe = OsLock(folder / HAND_LOCK)
    if not probe.take() and not (HE.retire(folder / HAND_LOG) and probe.take()):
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
            f.write(f"{T.seoul_stamp()} {line}\n")
    except OSError:
        pass


def beat_row() -> list[str]:
    """창 곁의 손이 살아 있다는 숨 표 한 줄 — 창은 `brief_const.HAND_STALE_S` 넘게 이것이 없으면 손이 없다고 본다."""
    return [C.HAND_KEY, json.dumps({"beat": T.seoul_stamp(), "pid": os.getpid()})]


class Hand:
    """창 곁의 손의 한 판 — 붙은 창 · 숨 표를 적은 때 · 맡긴 일 · 띄워 둔 누름을 든다. `tend` 는 걸음마다, 그리고 오래 걸리는 부름의 사이에도 불린다."""

    def __init__(self, folder: pathlib.Path):
        self.folder, self.tab, self.beat, self.inside, self.stepped = folder, None, 0.0, False, 0.0
        self.spawned: dict[str, dict[str, O.Spawned]] = {}   # 종류의 열쇠 → 칸 → 띄워 둔 누름
        self.runs = R.Runs(folder, functools.partial(run_unattended, folder))

    def tend(self) -> None:
        """숨 표를 적을 때면 적고, 새로 맡긴 누름을 맡고, 도는 판의 끝을 창에 적는다. 그 안에서 다시 불리면 새 누름만 맡는다 — 다른 프로그램을 안 불러,
        넘기는 부름이 기다리는 동안 또 넘기지 않는다."""
        try:
            if self.tab is not None and time.monotonic() - self.beat >= C.HAND_BEAT_S:
                self.tab.write([beat_row()], quiet=True)
                self.beat = time.monotonic()
            if time.monotonic() - self.stepped < WAIT_STEP_S:
                return                              # 기다리는 손이 잦게 불러도 저장소는 이 사이보다 잦게 안 읽는다
            self.stepped = time.monotonic()
            if self.inside:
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

    def collect(self) -> None:
        """붙은 창의 누름을 종류 표의 차례대로 거둔다 — 맨 앞은 돌봄이다(맡기신 일은 누른 지 몇 초 안에 맡아야 한다)."""
        self.tend()
        for one in KINDS:
            if self.tab is None:
                return                              # 앞 종류의 부름을 기다리는 사이 창이 닫혔다 — 다음 걸음이 다시 붙는다
            if said := one.collect(one, self.tab, self.folder, self):
                log(self.folder, said)


@dataclass
class WatchState:
    """창 곁의 손이 걸음 사이에 이어 드는 것 — 로그인 Edge 와의 이음(None 이면 다음 걸음이 다시 붙는다) · 연달아 못 주고받은 수 · 열린 보고 창을 마지막으로
    본 때."""
    cdp: E.Cdp | None = None
    errors: int = 0
    seen: float = field(default_factory=time.monotonic)


def watch(folder: pathlib.Path) -> int:
    """창 곁의 손 — `STEP_S` 마다 한 걸음(`step`)을 걷고, 걸음이 끝을 내면 그 까닭을 기록에 남기고 끝난다. 둘째 손은 잠금을 못 쥐고 바로 끝난다."""
    hand = OsLock(folder / HAND_LOCK)
    if not hand.take():
        return C.EXIT_OK
    log(folder, HE.first_line(os.getpid(), HE.edition()), fresh=True)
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
    """창 곁의 손의 걸음 하나 — 로그인 Edge 에 (다시) 붙어 열린 보고 창에 붙고, 다 선 창이면 돌봄 뒤 누름 종류 표의 차례대로 거둔다. 내는 것 — 계속이면
    None, 끝이면 (종료 값, 기록에 남길 까닭): 열린 보고 창이 `NO_TAB_GRACE_S` 내리 안 보였다(0) · Edge 와 연달아 `ERRORS_MOST` 번 못 주고받았다(3).
    맡긴 판이 도는 동안은 둘 다 기다린다 — 그 판의 끝을 기록에 받아 두고, 창이 다시 열리면 바로 적는다."""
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
            me.collect()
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
