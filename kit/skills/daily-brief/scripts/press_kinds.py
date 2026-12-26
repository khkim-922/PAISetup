"""누름 종류마다 재는 반 — 창의 저장소 열쇠 · 거둘 때인가(`due`) · 그 창에 돌려 적을 칸(`back`). 창 곁의 손(`presses.KINDS` — 할 일 · 거두는
걸음을 더한다)과 시계 판(`clock_round.window_choices`)이 이 한 표로 재고 같은 칸을 적는다. 할 일을 부르지 않고 창 · 파일에 닿지 않는다.
다만 거둘 때인 누름을 꺼내는 것(`waiting`)과 그 끝을 돌려 적는 것(`hand_back`)은 부르는 쪽이 준 창의 탭으로 한다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

import brief_const as C
import clock as T
import edge as E
from records import SESSION

AT = re.compile(r"^\S{1,40}$")                 # 누른 때(`at`)의 꼴
SESSION_RETRY_S = 300                          # 사내 로그인이 끊겨 못 넣은 누름을 창 곁의 손이 다시 해 보는 사이 — 매 걸음 세션 손을 두드리지 않게.
                                               # 시계 판은 이 사이를 안 기다린다 — 판이 드물어(보고 시각 · 로그온마다) 살아난 세션을 곧 받는다


def due(press: dict, eager: bool = False) -> bool:
    """거둘 누름인가 — 아직 안 맺었고, 사내 로그인이 끊겨 못 넣은 것은 `SESSION_RETRY_S` 가 지난 것만(`eager` — 시계 판 — 면 늘)."""
    if press.get("done"):
        return False
    if eager:
        return True
    tried = E.pressed_at({"at": press.get("tried")}) if press.get("tried") else None
    return tried is None or (T.seoul_now() - tried).total_seconds() >= SESSION_RETRY_S


def put_due(press: dict, eager: bool = False) -> dict | None:
    """「일정에 넣기」 누름 하나가 거둘 때인가 — 그 누름(할 일 `settle` 이 받는다) · 아니면 None(`due`)."""
    return press if due(press, eager) else None


def put_back(press: dict, state: str, said: str) -> dict:
    """그 창에 돌려 적을 「일정에 넣기」 칸 — 끝과 말, 맺었으면 맺은 때 · 사내 로그인이 끊겨 못 넣었으면 해 본 때(그 누름은 남아 다시 해 본다)."""
    row = {**press, "state": state, "said": said}
    if state == SESSION:
        row["tried"] = T.seoul_stamp()
    else:
        row["done"] = T.seoul_stamp()
    return row


def switch_due(row: dict | None, eager: bool = False) -> tuple[bool, str] | None:
    """메뉴의 스위치(이메일 보고 · 문서함 읽기) 고름이 거둘 때인가 — (켬인가, 고른 때) · 아니면 None. 안 받은 고름만 — 못 부른 고름은 `SESSION_RETRY_S` 뒤에
    다시 해 본다(`eager` — 시계 판 — 면 늘)."""
    got = choice_due(row, eager)
    return got if got and isinstance(got[0], bool) else None


def choice_due(row: dict | None, eager: bool = False) -> tuple[bool | str, str] | None:
    """「비서가 할 몫」의 고름이 거둘 때인가 — (켬인가, 여럿 가운데 하나를 고르시는 칸이면 그 이름, 고른 때) · 아니면 None. 재는 자는 `switch_due` 와 같다."""
    if not row or row.get("done") or not isinstance(row.get("on"), (bool, str)) or not AT.match(str(row.get("at") or "")) or not due(row, eager):
        return None
    return row["on"], str(row["at"])


def times_due(row: dict | None, eager: bool = False) -> tuple[list[str], list[str], str] | None:
    """「보고 시각」 고름이 거둘 때인가 — (고르신 시각, 그때 보던 시각, 고른 때) · 아니면 None. 시각은 「HH:MM」 꼴만 · 겹침 없이 차례로. 안 받은
    고름만(`switch_due` 와 같은 다시 해 보기). 고르신 시각이 없으면 보던 것을 다 빼신 것이다. 보던 시각이 없으면 처음 거시는 것(「이 시각에 받기」)이라
    누른 지 `in_take` 안에 아직 안 맡은 것만 — 창이 「못 걸었다」로 맺은 뒤나 며칠 뒤 다른 창에서 저절로 걸리지 않게."""
    picked = row.get("times") if row else None
    if not row or row.get("done") or not (isinstance(picked, list) and all(isinstance(t, str) and C.HHMM.match(t) for t in picked)) \
            or not AT.match(str(row.get("at") or "")) or not due(row, eager):
        return None
    base = [t for t in row.get("base") or [] if isinstance(t, str) and C.HHMM.match(t)] if isinstance(row.get("base"), list) else []
    if not base and (not picked or row.get("taken") or not in_take(row)):
        return None
    return sorted(set(picked)), sorted(set(base)), str(row["at"])


def said_back(row: dict, said: str, refused: bool) -> dict:
    """시계의 명령이 고름을 받았나를 그 창에 돌려 적을 칸 — 받은 때 · 그 끝 줄(한 줄로 · `brief_const.SAID_MAX` 에서 자른다) · 안 따랐나."""
    return {**row, "done": T.seoul_stamp(), "said": " ".join(said.split())[:C.SAID_MAX], "refused": refused}


def in_take(press: dict) -> bool:
    """누른 지 `brief_const.ASK_TAKE_S` 안인가 — 그보다 늦은 부탁 · 결재 창 누름은 안 연다: 창이 이미 「못 열었다」로 맺었거나 맺는다(창의 스크립트는
    같은 값을 `TAKE_MS` 로 받는다 · 자리를 뜬 뒤에 창이 뜨면 놀란다)."""
    at = E.pressed_at(press)
    return at is not None and (T.seoul_now() - at).total_seconds() < C.ASK_TAKE_S


def ask_due(row: dict | None, eager: bool = False) -> tuple[str, str, str] | None:
    """창 머리의 부탁이 거둘 때인가 — (친 말, 누른 창의 이름, 들고 온 세션) · 아니면 None. 안 맡은 부탁이 `in_take` 일 때만. 친 말은 읽어
    가르지 않는다. 시계 판은 부탁을 안 거둔다 — `eager` 를 안 본다."""
    if not row or row.get("done") or row.get("taken") or not AT.match(str(row.get("at") or "")):
        return None
    words = row.get("words")
    if not (isinstance(words, str) and words.strip()) or not in_take(row):
        return None
    return words.strip(), str(row.get("brief") or ""), str(row.get("session") or "")


def open_due(press: dict, eager: bool = False) -> dict | None:
    """창을 여는 누름(결재 창 열기 · 메일 열기) 하나가 거둘 때인가 — 그 누름 · 아니면 None. 안 맺은 누름이 `in_take` 일 때만. 시계 판은 안 거둔다 — `eager` 를 안 본다."""
    if not isinstance(press, dict) or press.get("done") or not in_take(press):
        return None
    return press


def open_back(press: dict, state: str, said: str) -> dict:
    """그 창에 돌려 적을 여는 누름(결재 창 열기 · 메일 열기)의 칸 — 맺은 때 · 끝(opened · failed · session) · 말."""
    return {**press, "done": T.seoul_stamp(), "state": state, "said": " ".join(said.split())[:C.SAID_MAX]}


def ask_back(taken: dict, state: str, said: str) -> dict:
    """그 창에 돌려 적을 부탁의 칸 — 맡은 칸에 맺은 때 · 끝 · 말."""
    return {**taken, "done": T.seoul_stamp(), "state": state, "said": said}


def fix_due(row: dict | None, eager: bool = False) -> str | None:
    """「보고 맞추기」에서 고치신 값이 거둘 때인가 — 그 값(빈 글은 거두신 것) · 아니면 None."""
    value = row.get("value") if row else None
    if not isinstance(value, str) or len(value) > C.FIX_MAX or not AT.match(str(row.get("at") or "")) or not due(row, eager):
        return None
    return " ".join(value.split())


def fix_back(row: dict, state: str, said: str, picks: list[dict]) -> dict:
    """그 창에 돌려 적을 고치신 값의 칸 — `put_back` 의 칸에 고르실 분들(`picks`)을 더한 것."""
    return {**put_back(row, state, said), "picks": picks}


@dataclass(frozen=True)
class Measure:
    """누름 종류 하나의 재는 반 — `key` 창의 저장소 열쇠(끝이 「:」 면 머리 — 누름마다 그 뒤가 열쇠) · `due(누름, 시계 판인가)` 거둘 때면 할 일이
    받을 값, 아니면 None · `back(누름, 끝…)` 그 창에 돌려 적을 칸."""
    name: str
    key: str
    due: Callable[..., Any]
    back: Callable[..., dict]


ASK = Measure("부탁", C.ASK_KEY, ask_due, ask_back)
PUT = Measure("일정에 넣기", C.CAL_PREFIX, put_due, put_back)
AWAY = Measure("이메일 보고", C.AWAY_KEY, switch_due, said_back)
ECM = Measure("문서함 읽기", C.ECM_KEY, switch_due, said_back)
APP = Measure("쓰는 앱", C.COPILOT_KEY, switch_due, said_back)
CHOICE = Measure("비서가 할 몫", C.CHOICE_PREFIX, choice_due, said_back)
FIX = Measure("고치신 값", C.FIX_PREFIX, fix_due, fix_back)
UNDO = Measure("저절로 넣은 일정 빼기", C.UNDO_PREFIX, put_due, put_back)
TIMES = Measure("보고 시각", C.TIMES_KEY, times_due, said_back)
APPR = Measure("결재 창 열기", C.APPR_PREFIX, open_due, open_back)
MAIL = Measure("메일 열기", C.MAIL_PREFIX, open_due, open_back)    # 결재 창 열기와 같은 자
# 거두는 손 · 넣는 손이 창에서 읽는 칸 — 표시 · 「다시 넣기」와 이 표의 누름 종류마다의 열쇠
HAND_KEYS = [C.DONE_PREFIX, C.UNQUIET_PREFIX, *(m.key for m in (ASK, PUT, UNDO, FIX, AWAY, ECM, APP, CHOICE, TIMES, APPR, MAIL))]


@dataclass(frozen=True)
class Kind(Measure):
    """누름 종류 한 줄 — 재는 반(`Measure`)에 할 일과 창 곁의 손이 거두는 걸음을 더한 것. 새 누름은 이 표의 줄 하나와 할 일 함수 하나다."""
    job: Callable[..., Any]
    collect: Callable[..., str]


def waiting(kind: Kind, tab: E.Tab, eager: bool = False) -> list[tuple[str, dict, Any]]:
    """창에 남은 그 종류의 누름 가운데 거둘 때인 것 — (열쇠, 누름, 할 일이 받을 값). 남긴 때의 차례다."""
    return [(key, press, got) for key, press in E.stored(tab.seen(HAND_KEYS), kind.key) if (got := kind.due(press, eager)) is not None]


def hand_back(kind: Kind, tab: E.Tab, key: str, press: dict, row: dict) -> bool:
    """거둔 누름의 칸에 `row` 를 돌려 적는다 — 적었으면 참. 일을 하는 사이 그 칸을 새로 누르셨으면 안 적는다: 새 누름은 다음 걸음이 맡는다. 거두신(지워진) 칸에는
    맺은 끝(`done`)만 적는다 — 이미 한 일은 말하고, 못 한 누름을 되살리지는 않는다. 창이 제 손으로 맺은 같은 누름은 정말 난 끝으로 바꾼다."""
    cell = kind.key + key
    raw = dict(tab.read([cell])).get(cell)
    _, now = E.cells([[cell, raw]], cell).get("", ("", {}))
    pressed_again = raw is not None and now.get("at") != press.get("at")
    taken_back = raw is None and not row.get("done")
    if pressed_again or taken_back:
        return False
    return tab.swap(cell, raw, E.packed(row))


def summed(kind: Kind, ended: list[str]) -> str:
    """거둔 것을 기록에 남길 한 구절 — 거둔 것이 없으면 빈 글."""
    return f"{kind.name} — {' · '.join(ended)}" if ended else ""
