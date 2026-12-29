"""보고 창 메뉴의 스위치 셋 「이메일 보고」 · 「문서함 읽기」 · 「Copilot 으로 하기」를 켜고 끄고(꺼 두면 다음 보고부터 안 한다) 그 답의 말을 짓는다 — 이메일 보고는 주소록에서 본인 주소를 못 받으면, 앱은 이 PC 에서 안 돌면 안 바꾸고 까닭을 댄다. 보고 창의 누름(창 곁의 손
· 시계 판)과 대화(`clock.py away · ecm · copilot`)가 함께 쓰는 한 자리다. 나중의 말씀이 이긴다(`follow.follow_switch`).

    said, refused = apply_away(folder, on, chosen, hand)   # 켤 때 본인 주소를 주소록에서 받는다
    said, refused = apply_ecm(folder, on, chosen)          # 읽는 자는 `state.ecm_from` 하나다
    said, refused = apply_app(folder, on, chosen)          # on — Copilot 인가. 읽는 자는 `app_choice.wanted` 하나다

내는 것은 셋이 같다 — (그 자리에 돌려 적을 말, 따르지 않았나). 앞의 둘은 시각표 파일의 칸이라 보고가 걸려 있을 때만 바뀌고, 앱은 따로 사는
파일이라 보고를 안 걸었어도 바뀐다.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile
from collections.abc import Callable
from datetime import datetime
from typing import Any

import app_choice as AC
import clock as tm
import proc_base as P
import state as V
import store_base as st
import unattended_const as C
from brief_schedule import away_of, cli_of, load, put
from day_book import next_slot
from follow import follow_switch
from launch_base import pick_cli
from secretary_base import skills_root


def turn(folder: pathlib.Path, key: str, cell: dict[str, Any], on: bool, chosen: datetime, *, held_on: bool, now: str, done: Callable[[bool], str],
         head: str, extra: Callable[[], tuple[dict[str, Any], str]] = lambda: ({}, "")) -> tuple[str, bool]:
    """시각표 파일의 스위치 한 칸(`key` — 지금 `cell`)을 켜거나 끈다. `head` 는 못 바꾼 말의 머리다 — 나머지 인자는 `follow_switch` 의 것이다."""
    def write(new: dict[str, Any]) -> str:
        try:
            wrote = put(folder, key, new)
        except st.Unreadable as exc:
            return f"{head} 않았습니다 — 보고 시각표를 그 순간 못 읽었습니다({exc}). 다시 눌러 주세요. {now}"
        return "" if wrote else "바꾸지 않았습니다 — 그 사이 사람 없는 보고가 내려졌습니다"
    return follow_switch(cell, on, chosen, held_on=held_on, now=now, done=done, write=write, extra=extra)


# ── 이메일 보고 ───────────────────────────────────────────────────────────────────

def apply_away(folder: pathlib.Path, on: bool, chosen: datetime, hand: pathlib.Path | None) -> tuple[str, bool]:
    """「이메일 보고」를 켜거나 끈다 — 켤 때는 본인 주소를 주소록 손의 「나」에서 받고, 못 받으면 안 켠다."""
    setting, problem = load(folder)
    if setting is None and problem:
        return f"{'켜지' if on else '끄지'} 않았습니다 — {problem}", True
    if setting is None:
        return ("켜지 않았습니다 — 사람 없는 보고가 걸려 있지 않습니다. 보고 시각을 먼저 거신 뒤 켜 주세요" if on
                else "메일로 보내지 않습니다 — 사람 없는 보고가 걸려 있지 않습니다"), on
    away = away_of(setting)
    now = ("지금은 켜져 있어 사람 없이 지은 보고를 본인 메일로도 보냅니다" if away.get("on") else "지금은 꺼져 있어 메일로 보내지 않습니다")

    def address() -> tuple[dict[str, Any], str]:
        if not on:
            return {}, ""
        got, why = own_address(folder, hand)
        return ({"address": got}, "") if got else ({}, f"켜지 않았습니다 — 본인 메일 주소를 주소록에서 받지 못했습니다({why}). {now}")

    def done(now_on: bool) -> str:
        if not now_on:
            return "껐습니다 — 사람 없는 보고를 메일로 보내지 않습니다"
        first = next_slot(setting, folder, tm.utc_now()) or f"내일 {setting['times'][0]}"
        return f"켰습니다 — 다음 사람 없는 보고({first})부터 메일로도 보냅니다"

    return turn(folder, "away", away, on, chosen, held_on=bool(away.get("on")), now=now, done=done, head="켜지" if on else "끄지", extra=address)


def own_address(folder: pathlib.Path, hand: pathlib.Path | None) -> tuple[str, str]:
    """본인 주소 — 형제 스킬 company-directory 의 「나」(`DIRECTORY_ME`)가 사용자 폴더의 임시 폴더에 낸 사람 파일의 주소 하나. 내는 것 —
    (주소, "") 나 ("", 까닭)."""
    script = skills_root(hand) / C.DIRECTORY_SKILL / pathlib.Path(*C.DIRECTORY_SCRIPT) if hand is not None else None
    if script is None or not script.is_file():
        return "", "주소록 손(스킬 company-directory)을 못 찾았습니다"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=C.AWAY_TEMP_PREFIX, dir=folder) as out:
        try:
            done = P.run_python(script, [*C.DIRECTORY_ME, "--out", out], C.DIRECTORY_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return "", f"주소록 손이 {C.DIRECTORY_TIMEOUT_S}초 안에 답하지 않았습니다"
        except OSError as exc:
            return "", f"주소록 손을 못 띄웠습니다({type(exc).__name__})"
        if done.returncode == C.HAND_EXIT_SESSION:
            return "", "사내 로그인이 끊겨 있습니다 — EP 로그인 뒤 다시 켜 주세요"
        if done.returncode != C.HAND_EXIT_OK:
            return "", f"주소록 손이 종료 {done.returncode} 로 끝났습니다"
        try:
            people = json.loads((pathlib.Path(out) / C.DIRECTORY_PEOPLE).read_text(encoding="utf-8")).get("people") or []
        except (OSError, ValueError, AttributeError):
            people = []
    found = {str(p["email"]).strip() for p in people if isinstance(p, dict) and isinstance(p.get("email"), str) and p["email"].count("@") == 1}
    if len(found) != 1:
        return "", "주소록이 「나」를 주소 하나로 내지 않았습니다"
    return found.pop(), ""


# ── 문서함 읽기 ───────────────────────────────────────────────────────────────────

def apply_ecm(folder: pathlib.Path, on: bool, chosen: datetime) -> tuple[str, bool]:
    """아침에 저절로 띄우는 보고가 중요한 일의 문서함 첨부를 열어도 되나를 켜거나 끈다. 대화로 부른 보고는 이 값과 상관없이 연다."""
    setting, problem = load(folder)
    if setting is None:
        why = problem or ("사람 없는 보고가 걸려 있지 않습니다(이 스위치는 아침에 저절로 띄우는 보고에만 걸립니다 — 대화로 부르신 보고는 늘 문서함 "
                          "첨부를 엽니다)")
        return f"바꾸지 않았습니다 — {why}", True
    held = V.ecm_from(setting)
    now = "지금은 켜져 있어 아침 보고가 문서함 첨부를 엽니다" if held["on"] else "지금은 꺼져 있어 아침 보고가 문서함 첨부를 열지 않습니다"

    def done(now_on: bool) -> str:
        return ("켰습니다 — 다음 아침 보고부터 중요한 일의 문서함 첨부를 열어 요지를 답니다" if now_on
                else "껐습니다 — 다음 아침 보고부터 문서함 첨부를 열지 않고, 그 일에 못 열었다고만 적습니다")
    return turn(folder, "ecm", held, on, chosen, held_on=held["on"], now=now, done=done, head="바꾸지")


# ── 쓰는 앱 ──────────────────────────────────────────────────────────────────────

def app_of(on: bool) -> str:
    """스위치의 값 → 앱의 갈래."""
    return C.CLI_COPILOT if on else C.CLI_CLAUDE


def apply_app(folder: pathlib.Path, on: bool, chosen: datetime, works: bool = False) -> tuple[str, bool]:
    """일일 보고와 Teams 에이전트가 쓸 앱을 바꾼다. 그 앱의 명령줄이 이 PC 에서 안 돌면 안 바꾼다 — 고르신 앱은 못 띄워도 다른 앱으로 안 넘겨, 바꾸면 아침 보고가
    안 선다. `works` 는 부르는 쪽이 그쪽으로 된다고 이미 잰 것이다(에이전트는 API 쪽을 Codex 로도 쓴다)."""
    held_on = AC.wanted(folder).kind == C.CLI_COPILOT
    now = f"지금은 {C.APP_BY[app_of(held_on)]} 합니다"

    def missing() -> tuple[dict[str, Any], str]:
        if works or pick_cli({}, cli_of(load(folder)[0]), AC.Want(app_of(on), True)):
            return {}, ""
        return {}, f"바꾸지 않았습니다 — 이 PC 에서 {C.APP_NAMES[app_of(on)]} 명령줄을 못 찾았거나 대답하지 않습니다. {now}"

    def write(new: dict[str, Any]) -> str:
        try:
            AC.write_choice(folder, new)
        except OSError as exc:
            return f"바꾸지 않았습니다 — 고르신 앱을 못 적었습니다({type(exc).__name__}). 다시 눌러 주세요. {now}"
        return ""

    def done(now_on: bool) -> str:
        return f"{C.APP_BY[app_of(now_on)]} 바꿨습니다 — 다음 아침 보고 · 바로 맡길 일 · 부탁하기부터고, Teams 에이전트도 함께 바뀝니다"
    return follow_switch(AC.choice(folder), on, chosen, held_on=held_on, now=now, done=done, write=write, extra=missing)
