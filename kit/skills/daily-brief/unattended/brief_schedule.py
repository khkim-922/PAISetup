"""보고 시각표 파일 — 사용자 폴더의 `daily-brief-schedule.json` 을 읽고, 시각표를 걸고 내리고, 칸 하나(`away` · `ecm` · `picked`)를 바꿔 쓰는 유일한 자리.

    setting, problem = load(folder)              # 안 걸었으면 (None, ""), 못 읽으면 (None, 까닭). 시각표는 setting["times"]
    moved = upgrade(folder)                      # 시각 하나의 옛 꼴(꼴 1)을 지금 꼴로 한 번 옮겨 쓴다(설치의 adopt 가 부른다) — 옮겼으면 True
    save(folder, times=["07:30", "13:00"], cli=Cli(kind, path)) · clear(folder)
    cli = cli_of(setting)                        # 걸어 둔 명령줄 — 옛 꼴(`claude` 칸)도 claude 로 읽는다
    now, ok = running(folder, setting)           # 지금 띄울 명령줄을 얹은 시각표 — 걸어 둔 것은 바탕이고 쓰시는 앱이 먼저다
    put(folder, "away", {...})                   # 칸 하나만 바꿔 쓴다 — 못 읽으면 `st.Unreadable` · 안 걸려 있으면 False
    away = away_of(setting)                      # 걸어 둔 이메일 보고 — 안 켰으면 빈 것
    said, refused = apply_switch(folder, setting, "ecm", on, chosen, …)   # 메뉴의 스위치 한 칸을 켜고 끈다 — 나중의 말씀이 이긴다

칸의 뜻은 `references/DESIGN.md` 「정한 시각의 보고」가 든다.
"""

from __future__ import annotations

import pathlib
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import unattended_const as C
import unattended_store as st
import clock as tm
from app_choice import wanted
from brief_kinds import AGAIN, NEW, STALE
from brief_slots import times_given
from launch_base import Cli, pick_cli, usable


def read_brief(folder: pathlib.Path) -> dict[str, Any] | None:
    """보고 시각표 파일 그대로 — 없으면 None, 있는데 못 읽으면 `st.Unreadable`. 한 칸만 바꿔 쓰는 쪽은 이것으로 읽어 다른 칸을 옮겨 적는다."""
    return st.read_json(folder / C.SCHEDULE_FILE)


def load(folder: pathlib.Path) -> tuple[dict[str, Any] | None, str]:
    """(설정, 못 읽은 까닭). 안 걸었으면 (None, ""). 읽기만 하는 쪽의 답이다 — 쓰는
    쪽은 `read_brief` 의 `st.Unreadable` 로 「못 읽었다」를 가른다."""
    try:
        data = read_brief(folder)
    except st.Unreadable as exc:
        return None, str(exc)
    return setting_of(data)


OLD_PROGRAM = "claude"                           # 명령줄 칸의 옛 이름 — claude 만 띄우던 판의 시각표는 이 칸에 claude 의 자리만 든다


def setting_of(data: dict[str, Any] | None) -> tuple[dict[str, Any] | None, str]:
    """시각표 파일 그대로(`read_brief`) → (설정, 꼴이 아닌 까닭). 없으면 (None, "")."""
    if data is None:
        return None, ""
    if data.get("format") != C.BRIEF_FORMAT or not (data.get("program") or data.get(OLD_PROGRAM)) or data.get("cli", C.CLI_CLAUDE) not in C.CLI_NAMES:
        return None, f"{C.SCHEDULE_FILE} 의 꼴이 이 스크립트와 다르다"
    raw = data.get("times")
    times, bad = times_given([str(x) for x in raw]) if isinstance(raw, list) and all(isinstance(x, str) for x in raw) else ([], "꼴")
    if bad:
        return None, f"{C.SCHEDULE_FILE} 의 보고 시각이 꼴이 아니다"
    data["times"] = times
    data["cli"], data["program"] = data.get("cli") or C.CLI_CLAUDE, data.get("program") or data[OLD_PROGRAM]
    data.pop(OLD_PROGRAM, None)
    return data, ""


def cli_of(setting: dict[str, Any]) -> Cli:
    """걸어 둔 명령줄 — 읽은 설정(`setting_of` 가 `cli` · `program` 으로 맞춘 것)에서."""
    return Cli(setting["cli"], pathlib.Path(setting["program"]))


OLD_FORMAT, OLD_AT = 1, "at"                     # 시각 하나의 옛 꼴 — 시각이 `at` 한 칸이다. 시각을 다시 걸기 전까지 사용자 폴더에 그대로 남는다


def upgrade(folder: pathlib.Path) -> bool:
    """옛 꼴(꼴 1 · 시각 `at` 하나)의 시각표를 지금 꼴(`times`)로 한 번 옮겨 쓴다 — 다른 칸은 그대로 옮긴다. 읽는 쪽은 지금 꼴만 안다 — 옮기는
    자리는 설치의 adopt 한 곳이다. 옛 꼴이 아니거나 · 없거나 · 못 읽으면 안 쓰고 False."""
    try:
        data = read_brief(folder)
    except st.Unreadable:
        return False
    if not data or data.get("format") != OLD_FORMAT or not isinstance(data.get(OLD_AT), str):
        return False
    rest = {k: v for k, v in data.items() if k not in ("format", OLD_AT)}
    st.write_json(folder / C.SCHEDULE_FILE, {"format": C.BRIEF_FORMAT, "times": [data[OLD_AT]], **rest})
    return True


KEPT = ("away", "ecm")                           # 시각표를 다시 걸어도 그대로 실어 두는 칸 — 메뉴의 두 스위치(이메일 보고 · 문서함 읽기)


def save(folder: pathlib.Path, times: list[str], cli: Cli) -> None:
    """시각표를 건다 — 걸려 있던 두 스위치(이메일 보고 `away` · 문서함 읽기 `ecm`)는 그대로 실어 둔다(시각을 바꿔도 켜고 끄기는 안
    바뀐다). 스스로 로그인을 켜는 칸은 없다 — 시각이 걸린 것이 곧 그 시각의 로그인이다. 걸려 있던 파일을 못 읽으면 `st.Unreadable` 이고 안 쓴다 — 빈 것으로 읽어 쓰면 켜 둔 자리
    밖에서 보기가 꺼진다. 글이 깨진 파일은 새 시각표로 고친다(옮길 칸이 없다)."""
    try:
        held = read_brief(folder) or {}
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        held = {}
    st.write_json(folder / C.SCHEDULE_FILE, {"format": C.BRIEF_FORMAT, "times": list(times), "cli": cli.kind, "program": str(cli.path),
                                          "set": tm.utc_stamp(tm.utc_now()),
                                          **{k: held[k] for k in KEPT if isinstance(held.get(k), dict)}})


def put(folder: pathlib.Path, key: str, value: Any) -> bool:
    """걸린 시각표 파일의 칸 하나만 바꿔 쓴다 — 다른 칸은 그대로 옮겨 적는다. 그 사이 보고가 내려졌으면 안 쓰고 False(칸만 든 파일을
    세우지 않는다). 걸린 파일을 못 읽으면 `st.Unreadable` 이고 안 쓴다 — 빈 것 위에 쓰면 시각표가 사라진다."""
    current = read_brief(folder)
    if current is None:
        return False
    st.write_json(folder / C.SCHEDULE_FILE, {**current, key: value})
    return True


def clear(folder: pathlib.Path) -> bool:
    """보고를 내린다 — 걸려 있었으면 True."""
    try:
        (folder / C.SCHEDULE_FILE).unlink()
        return True
    except FileNotFoundError:
        return False


def running(folder: pathlib.Path, setting: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """지금 띄울 명령줄을 얹은 시각표와 그것을 띄울 수 있나 — 띄울 때마다 먼저 쓸 앱(`app_choice.wanted`)을 본다. 그 앱이 걸어 둔 것과 갈리거나
    고르신 것이면 그 앱을 찾고(`launch_base.pick_cli`), 고르신 앱을 못 찾으면 그 갈래를 얹어 못 띄운다고 낸다. 그 밖은 걸어 둔 그대로다 — 그
    파일이 사라졌으면 PATH 의 다른 것으로 바꾸지 않고 못 띄운다고 낸다."""
    want, saved = wanted(folder), cli_of(setting)
    if want.picked or want.kind not in ("", saved.kind):
        cli = pick_cli({}, saved, want)
        if cli is not None and cli.kind == want.kind:
            return {**setting, "cli": cli.kind, "program": str(cli.path)}, True
        if want.picked:
            return {**setting, "cli": want.kind, "program": C.CLI_NAMES[want.kind][0]}, False
    return setting, usable(saved.kind, saved.path)


def cell_of(setting: dict[str, Any] | None, key: str) -> dict[str, Any]:
    """걸어 둔 스위치 칸 하나(`away` · `ecm`) — {on, chosen, set, …}. 안 적었으면(칸이 사전이 아니면) 빈 것."""
    cell = (setting or {}).get(key)
    return cell if isinstance(cell, dict) else {}


def away_of(setting: dict[str, Any] | None) -> dict[str, Any]:
    """걸어 둔 이메일 보고 — {on, address, chosen, set}. 안 켰으면 빈 것."""
    return cell_of(setting, "away")


def switch_verdict(cell: dict[str, Any], chosen: datetime) -> str:
    """스위치의 고름을 따르나 — 나중의 말씀이 이긴다: 그 칸에 걸어 둔 고른 때보다 앞이면 STALE(그 사이 대화에서 바꾸셨다), 같으면 AGAIN(이미
    받은 그 누름), 아니면 NEW."""
    before = tm.parse(cell.get("chosen"))
    if before is not None and chosen < before:
        return STALE
    if before is not None and chosen == before:
        return AGAIN
    return NEW


def apply_switch(folder: pathlib.Path, setting: dict[str, Any], key: str, on: bool, chosen: datetime, *, held_on: bool, now: str,
                 done: Callable[[bool], str], head: str, extra: Callable[[], tuple[dict[str, Any], str]] = lambda: ({}, "")) -> tuple[str, bool]:
    """시각표 파일의 스위치 한 칸(`key` — 이메일 보고 · 문서함 읽기)을 켜거나 끈다(`follow_switch`). `head` 는 못 바꾼 말의 머리다. 내는 것 —
    (그 자리에 돌려 적을 말, 따르지 않았나)."""
    def write(new: dict[str, Any]) -> str:
        try:
            wrote = put(folder, key, new)
        except st.Unreadable as exc:          # 빈 것 위에 쓰면 시각표가 사라진다
            return f"{head} 않았습니다 — 보고 시각표를 그 순간 못 읽었습니다({exc}). 다시 눌러 주세요. {now}"
        return "" if wrote else "바꾸지 않았습니다 — 그 사이 사람 없는 보고가 내려졌습니다"
    return follow_switch(cell_of(setting, key), on, chosen, held_on=held_on, now=now, done=done, write=write, extra=extra)


def follow_switch(cell: dict[str, Any], on: bool, chosen: datetime, *, held_on: bool, now: str, done: Callable[[bool], str],
                  write: Callable[[dict[str, Any]], str], extra: Callable[[], tuple[dict[str, Any], str]] = lambda: ({}, "")) -> tuple[str, bool]:
    """켜고 끄는 고름 하나를 따른다 — 적힌 칸(`cell`)과 견줘 따르나를 가르고(`switch_verdict`), 새 고름이면 `extra` 가 더할 칸(못 받으면 그
    거절의 말)과 켬 · 고른 때 · 적은 때를 `write` 로 적는다(못 적으면 그 거절의 말, 적었으면 ""). 말 — 걸린 모습(`held_on` · 그 구절 `now`) ·
    켜고 끈 뒤 `done(켬)`. 내는 것 — (그 자리에 돌려 적을 말, 따르지 않았나)."""
    verdict = switch_verdict(cell, chosen)
    if verdict == STALE:
        return f"창에서 고르신 뒤에 대화에서 바꾸셔서 창에서 고르신 것은 따르지 않았습니다. {now}", True
    if verdict == AGAIN:
        return done(held_on), False
    more, refused = extra()
    if refused:
        return refused, True
    new = {"on": on, **more, "chosen": chosen.astimezone(timezone.utc).isoformat(timespec="milliseconds"), "set": tm.utc_stamp(tm.utc_now())}
    refused = write(new)
    return (refused, True) if refused else (done(on), False)
