"""보고 시각표 파일을 쓰고 읽는다 — 보고 시각 · 띄울 앱 · 이메일 보고와 문서함 읽기의 켜짐이 여기 적히고, 시각을 바꾸면 걸린 시계도 그 시각에 맞추며, 보고를 내리면 두 스위치도 함께 사라진다. 파일은 사용자 폴더의
`daily-brief-schedule.json` 이고 쓰는 자리는 여기 하나다.

    setting, problem = load(folder)              # 안 걸었으면 (None, ""), 못 읽으면 (None, 까닭)
    followed = hang(folder, times, cli) · take_down(folder)   # 걸고 · 내리고, 걸린 시계도 그 시각에 맞춘다
    put(folder, "away", {...})                   # 칸 하나만 바꿔 쓴다 — 못 읽으면 `st.Unreadable` · 안 걸려 있으면 False"""

from __future__ import annotations

import pathlib
import time
from datetime import datetime
from typing import Any

import store_base as st
import unattended_const as C
import clock as tm
from brief_slots import times_given
from clock_task import follow
from launch_base import Cli


def read_brief(folder: pathlib.Path) -> dict[str, Any] | None:
    """보고 시각표 파일 그대로 — 없으면 None, 있는데 못 읽으면 `st.Unreadable`. 쓰는 쪽은 이것으로 읽어 다른 칸을 옮겨 적는다."""
    return st.read_json(folder / C.SCHEDULE_FILE)


def load(folder: pathlib.Path) -> tuple[dict[str, Any] | None, str]:
    """(설정, 못 읽은 까닭) — 읽기만 하는 쪽의 답이다. 안 걸었으면 (None, "")."""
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


def cli_of(setting: dict[str, Any] | None) -> Cli | None:
    """걸어 둔 명령줄 — 읽은 설정(`setting_of` 가 `cli` · `program` 으로 맞춘 것)에서. 안 걸었으면 None."""
    return Cli(setting["cli"], pathlib.Path(setting["program"])) if setting else None


OLD_FORMAT, OLD_AT = 1, "at"                     # 시각 하나의 옛 꼴 — 시각이 `at` 한 칸이다. 시각을 다시 걸기 전까지 사용자 폴더에 그대로 남는다


def upgrade(folder: pathlib.Path) -> bool:
    """옛 꼴(꼴 1 · 시각 `at` 하나)의 시각표를 지금 꼴로 한 번 옮겨 쓴다 — 옮겼으면 True. 사람 없는 실행은 지금 꼴만 읽고, 옮기는 자리는 설치의 adopt 한 곳이다."""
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


def chosen_of(setting: dict[str, Any]) -> datetime | None:
    """걸린 시각을 고르신 때 — 창에서 고르신 것이면 누르신 때, 대화에서 거셨으면 건 때. 그 칸(`chosen`)이 없는 시각표면 건 때다."""
    return tm.parse(setting.get("chosen") or setting.get("set"))


def save(folder: pathlib.Path, times: list[str], cli: Cli, chosen: datetime | None = None) -> None:
    """시각표를 건다. `chosen` 은 창에서 고르신 때다 — 거는 사이 또 고르신 것이 그보다 뒤면 받는다(`chosen_of`). 걸려 있던 두 스위치는 그대로 싣는다. 걸려 있던 파일을 못 읽으면 `st.Unreadable` 이고 안 쓴다 — 빈 것으로 읽어 쓰면 켜 둔 스위치가
    꺼진다. 글이 깨진 파일은 새 시각표로 고친다(옮길 칸이 없다)."""
    try:
        held = read_brief(folder) or {}
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        held = {}
    st.write_json(folder / C.SCHEDULE_FILE, {"format": C.BRIEF_FORMAT, "times": list(times), "cli": cli.kind, "program": str(cli.path),
                                          "chosen": tm.utc_stamp(chosen or tm.utc_now()), "set": tm.utc_stamp(tm.utc_now()),
                                          **{k: held[k] for k in KEPT if isinstance(held.get(k), dict)}})


def put(folder: pathlib.Path, key: str, value: Any) -> bool:
    """걸린 시각표의 칸 하나만 바꿔 쓴다. 안 걸려 있으면 안 쓰고 False(칸만 든 파일을 세우지 않는다), 못 읽으면 `st.Unreadable` — 빈 것 위에 쓰면
    시각표가 사라진다."""
    current = read_brief(folder)
    if current is None:
        return False
    st.write_json(folder / C.SCHEDULE_FILE, {**current, key: value})
    return True


def clear(folder: pathlib.Path) -> bool:
    """보고를 내린다 — 걸려 있었으면 True. 윈도에서 읽는 쪽이 그 파일을 쥐고 있으면 읽기와 같은 수만큼 기다려 다시 하고, 끝내 못 지우면 `st.Unreadable`
    이다(보고는 걸린 그대로다)."""
    path = folder / C.SCHEDULE_FILE
    for _ in range(st.REPLACE_TRIES):
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            return False
        except PermissionError:
            time.sleep(st.REPLACE_WAIT_S)
    raise st.Unreadable(path, "다른 손이 쥐고 있다", broken=False)


def hang(folder: pathlib.Path, times: list[str], cli: Cli, chosen: datetime | None = None) -> str | None:
    """시각표를 걸고(`save`) 걸린 시계를 그 시각에 깨게 맞춘다. 내는 것 — 시계를 고친 끝(`clock_task.follow` — 걸린 시계가 없으면 None)."""
    save(folder, times, cli, chosen)
    return follow(folder, times)


def take_down(folder: pathlib.Path) -> str | None:
    """보고를 내리고(`clear`) 걸린 시계가 보고 시각에 안 깨게 맞춘다. 내렸으면 시계를 고친 끝, 걸려 있지 않았으면 None."""
    if not clear(folder):
        return None
    return follow(folder, []) or ""


def away_of(setting: dict[str, Any] | None) -> dict[str, Any]:
    """걸어 둔 이메일 보고 — {on, address, chosen, set}. 안 켰으면 빈 것."""
    cell = (setting or {}).get("away")
    return cell if isinstance(cell, dict) else {}
