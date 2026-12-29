"""보고 창에서 더하고 빼신 보고 시각을 지금 걸린 시각표에 얹는다 — 틈이 모자란 시각은 빼고 까닭을 대며, 다 빼셨으면 보고를 내리고, 그 사이 대화에서 바꾸셨으면 안 걸며, 처음 걸었을 때와 걸지 못했을 때 창에 적는 말이 여기 있다. 안 걸린 PC 에서 처음
거는 몸은 대화와 함께 쓰는 `clock_setup.lay` 이고, 그 끝을 창에 할 말(`first_reply` · `FIRST_REFUSED`)만 여기 있다.

    said, refused = take_window_times(folder, setting, picked, seen, at_text)   # 그 창에 적을 말 · 걸지 않은 것이 있나"""

from __future__ import annotations

import pathlib
from datetime import datetime
from typing import Any

import store_base as st
import clock as tm
from brief_schedule import chosen_of, cli_of, hang, load, put, take_down
from clock_task import FOLLOW_REFUSED
from brief_slots import on_day, squeezed, times_given
from brief_kinds import AGAIN, APPLY, BAD, STALE, UNREAD
from brief_words import in_force, window_refusal, window_reply

# 처음 걸다 멈춘 갈래(`clock_setup.Refusal.kind`) — `BAD` · `UNREAD` 는 고름을 받는 가름과 같은 이름이다
NO_HAND, TIGHT, APP_GONE, NO_APP, TASK_REFUSED = "no-hand", "tight", "app-gone", "no-app", "task-refused"
IN_TALK = "대화에서 「보고 시각 걸어 줘」 하시면 까닭을 찾아 겁니다"
FIRST_REFUSED = {                                # 갈래마다 창에 할 말 — 무엇이 막았고 이제 무엇을 하시면 되나
    BAD: "걸지 못했습니다 — 고르신 시각을 읽지 못했습니다. 시각을 다시 고르고 눌러 주세요",
    UNREAD: "걸지 못했습니다 — 보고 시각을 적는 파일을 그 순간 읽지 못했습니다. 다시 눌러 주세요",
    TIGHT: "걸지 않았습니다 — {part}",
    NO_HAND: f"걸지 못했습니다 — 회사 메일을 읽는 기능(company-mail)이 이 PC 에 없어 보고를 지을 수 없습니다. {IN_TALK}",
    APP_GONE: "걸지 못했습니다 — 보고를 맡기기로 고르신 {part} 이 이 PC 에 없거나 대답하지 않습니다. 대화에서 다른 앱으로 바꿔 달라고 하신 뒤 다시 눌러 주세요",
    NO_APP: f"걸지 못했습니다 — 보고를 지을 앱(Claude Code 나 Copilot CLI)을 이 PC 에서 찾지 못했습니다. {IN_TALK}",
    TASK_REFUSED: f"걸지 못했습니다 — 이 PC 의 작업 스케줄러가 예약을 받지 않았습니다. {IN_TALK}",
}
FIRST_SET = "걸었습니다 — {day} {t} 부터 날마다 그 시각에 보고를 지어 띄워 둡니다. 이메일 보고와 문서함 읽기도 이제 켜실 수 있습니다"
FIRST_APP, FIRST_PICK = ". AI 는 {name} 이고 드는 것은 {pays}입니다", " — 다른 쪽으로는 「Copilot 으로 하기」에서 바꾸십니다"
FIRST_NO_LOGIN = ". 다만 이 PC 에서 비서가 스스로 로그인할 길을 찾지 못해, 사내 로그인이 끊긴 날에는 보고가 그 로그인을 기다립니다"
FIRST_BLOCKED = ". 다만 지금은 {name} 쪽에서 답이 오지 않아 풀릴 때까지 보고가 서지 않습니다 — {why}"
DOWN = "내렸습니다 — 이제 보고가 저절로 오지 않습니다. 이메일 보고와 문서함 읽기도 함께 꺼졌습니다. 다시 받으시려면 시각을 고르고 「이 시각에 받기」를 눌러 주세요"
HELD_UNREAD = "바꾸지 못했습니다 — 보고 시각을 적는 파일을 읽지 못했습니다. 다시 눌러 주시고, 또 그러면 대화에서 말씀해 주세요"
ALREADY_DOWN = "이미 내려져 있습니다 — 보고가 저절로 오지 않습니다"
LOWERED = "걸지 않았습니다 — 그 사이 대화에서 보고를 내리셨습니다. 다시 받으시려면 시각을 고르고 「이 시각에 받기」를 눌러 주세요"


def first_reply(times: list[str], now: datetime, app: str, pays: str, both: bool, login: bool) -> str:
    """처음 건 뒤 창에 할 말 — 첫 보고가 언제 오나(오늘 그 시각이 지났으면 내일이다 — 시계는 지난 시각을 그날 되짚지 않는다), 어느 AI 가
    짓고 누구의 사용량인가(다른 쪽도 되면(`both`) 바꾸는 자리까지), 스스로 로그인할 입구가 없으면 그것."""
    ahead = [t for t in times if on_day(t, now) > now]
    first = FIRST_SET.format(day="오늘" if ahead else "내일", t=(ahead or times)[0])
    return first + FIRST_APP.format(name=app, pays=pays) + (FIRST_PICK if both else "") + ("" if login else FIRST_NO_LOGIN)


def window_verdict(setting: dict[str, Any], picked: list[str], seen: list[str], at_text: str) -> tuple[Any, ...]:
    """보고 창의 고름을 어떻게 받나 — (AGAIN, 그때의 말, 안 걸었나) · (STALE,) 고른 뒤에 대화에서 시각을 걸었다 · (BAD, 까닭) · (APPLY, 더하신 것, 빼신
    것) 창이 보이던 시각(`seen` · 비면 창은 안 걸린 줄 알았으니 빼신 것이 없다)에서. `picked` 가 비면 보이던 것을 다 빼셨다."""
    before = setting.get("picked")
    if isinstance(before, dict) and before.get("at") == at_text:
        return AGAIN, str(before.get("said") or in_force(setting)), bool(before.get("refused"))
    chosen_at, held_at = tm.parse_chosen(at_text), chosen_of(setting)
    times, bad = times_given(picked) if picked else ([], "")
    base = times_given(seen)[0] if seen else []
    if chosen_at is None or (held_at is not None and chosen_at <= held_at):
        return (STALE,)
    if bad:
        return BAD, bad
    return APPLY, sorted(set(times) - set(base)), sorted(set(base) - set(times))


def take_window_times(folder: pathlib.Path, setting: dict[str, Any], picked: list[str], seen: list[str], at_text: str) -> tuple[str, bool]:
    """보고 창에서 고르신 보고 시각을 받는다 — 두 길이 같은 고름을 함께 받으면 둘째는 첫 끝을 다시 낸다. 내는 것 — (그 창에 적을 말, 걸지 않은 것이
    있나)."""
    verdict = window_verdict(setting, picked, seen, at_text)
    if verdict[0] == AGAIN:
        return verdict[1], verdict[2]
    if verdict[0] == STALE:
        said, refused = window_refusal(STALE, setting), True
    elif verdict[0] == BAD:
        said, refused = window_refusal(BAD, setting, verdict[1]), True
    else:
        try:
            said, refused = apply_window(folder, setting, verdict[1], verdict[2], tm.parse_chosen(at_text))
        except st.Unreadable as exc:
            return window_refusal(UNREAD, setting, str(exc)), True
        mark_taken(folder, at_text, said, refused)
    return said, refused


def mark_taken(folder: pathlib.Path, at_text: str, said: str, refused: bool) -> None:
    """받은 고름의 표지를 시각표에 남긴다 — 보고를 내렸으면 안 남는다. 못 읽은 파일 위에는 안 쓴다: 같은 고름을 함께 받은 다른 길이 「대화에서
    바꾸셨다」로 거절할 수 있지만, 빈 것 위에 써 걸린 시각표를 지우는 것보다 낫다."""
    try:
        put(folder, "picked", {"at": at_text, "said": said, "refused": refused})
    except st.Unreadable:
        pass


def fit_window(old: list[str], added: list[str], removed: list[str]) -> tuple[list[str], list[tuple[str, str | None, int]]]:
    """창에서 더하고 빼신 것을 얹은 시각표 — 창이 보여 드리지 않은 시각은 안 뺀다. 틈을 모자라게 하는 더하신 시각은 하나씩 빼 보고(붙은 둘이 다 새것이면
    늦은 쪽), 다른 데가 모자라면 걸린 것 그대로 둔다. 내는 것 — (걸 시각표, [(뺀 시각, 붙은 다른 시각 · 그날 끝이면 None, 틈 분)])."""
    new = sorted((set(old) - set(removed)) | set(added))
    fresh, dropped = set(added) - set(old), []
    while True:
        tight = squeezed(new)
        if not tight:
            break
        t, near, room = tight[0]
        cut = (near if near in fresh else t if t in fresh else None) if near else (t if t in fresh else None)
        if cut is None:                      # 더하신 것 말고 다른 데가 틈이 모자라다 — 그대로 둔다
            new = old
            break
        dropped.append((cut, (t if cut == near else near) if near else None, room))
        new = [x for x in new if x != cut]
        fresh.discard(cut)
    return new, dropped


def apply_window(folder: pathlib.Path, setting: dict[str, Any], added: list[str], removed: list[str], chosen: datetime | None) -> tuple[str, bool]:
    """창에서 더하고 빼신 것을 지금 걸린 시각표 위에 건다. 다 빼셨으면 보고를 내린다 — 새로 고르신 시각이 틈이 모자라 남는 것이 없으면 내리지 않고 걸린
    그대로 둔다. 내는 것 — (창에 적을 말, 걸지 않은 것이 있나)."""
    old = setting["times"]
    new, dropped = fit_window(old, added, removed)
    if not new and dropped:
        new = old
    if not new:
        take_down(folder)
        return DOWN, False
    clock_refused = False
    if new != old:
        clock_refused = hang(folder, new, cli_of(setting), chosen) == FOLLOW_REFUSED
    now, _ = load(folder)
    times = (now or {}).get("times", [])
    taken, gone = [t for t in added if t in times], [t for t in removed if t not in times]
    return window_reply(taken, gone, dropped, new == old and bool(added or removed), clock_refused, now), bool(dropped)
