"""맡기신 일 한 판의 기록을 적고 읽는다 — 언제 맡겼고 지금 도나 끝났나 멈췄나를 가리고, 끝을 못 적고 죽은 판을 알아보며, 끝난 판과 그 파일을 며칠 뒤에 걷나가 여기서 정해진다. 파일은 사용자 폴더의 `daily-brief-handed/<판>/` 이다. 칸의
뜻은 `references/DESIGN-unattended.md` 「맡긴 일의 파일과 기록」 표가 든다.

    run_id = open_run(home, handed, place, cells) · rec = update_run(home, run_id, {"end": …})   # 쓰는 것은 start 와 그 판의 지킴이뿐이다
    rec = record(home, run_id) · recs = alive_runs(home)                                            # 내보일 기록 — 아무것도 안 쓴다
"""

from __future__ import annotations

import pathlib
import re
import secrets
import shutil
from datetime import datetime, timedelta
from typing import Any

from brief_const import RUN_DIED as DIED
import clock as tm
from proc_life import process_alive
from run_stream import STREAM_FILE, parse_stream, stamp, task_states
import store_base as st
import unattended_const as C
from talk_line import CEILING_S

FORMAT = 1                                   # 기록의 꼴 번호 — 칸의 뜻을 바꾸면 올린다(읽는 창이 모르는 판을 안 그린다)
FILES_DIR = "handed"                         # 작업 폴더 안 — 판마다 그 실행이 쓰는 파일(메일 본문 따위)의 자리
RUN_FILE, TASKS_FILE = "run.json", "tasks.json"
ERR_FILE = "claude-stderr.log"               # 띄운 명령줄의 오류 출력
# 끝이 안 적힌 판이 이보다 오래됐으면 지킴이 번호를 남이 받았어도 죽은 것으로 본다 — 지킴이의 가장 긴 판: 로그인 빌리기, 띄우기 전 ·
# 잇기 전 · 맺기 전의 세션 보기 셋과 모델의 천장, 출력 거두기
STALE_S = CEILING_S + C.LEND_CALL_S + 3 * C.HAND_TIMEOUT_S + 120  # 끝이 안 적힌 판을 죽은 것으로 보는 시간(초)
START_GRACE_S = 120                          # 지킴이가 제 번호를 적기 전의 틈 — 이 안에는 번호가 없어도 도는 판이다
KEEP_DAYS = 30                               # 끝난 판을 두는 날 — Claude Code 가 세션을 두는 기본(cleanupPeriodDays)과 같다. 넘으면 이어 갈 대화가 없다
TAIL_CHARS = 400                             # 죽은 판의 출력에서 옮겨 두는 끝 글자 수
STREAMED = "_streamed"                       # `run_state` 가 죽은 판의 흐름을 읽었으면 그 (맡긴 일, 흐름) 을 드는 칸 — 기록 파일 · 내보이는 기록에는 안 선다
RUN_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")   # 맡긴 때(서울) · 겹치지 않게 붙인 여섯 글자


def run_dirs(home: pathlib.Path) -> list[pathlib.Path]:
    """판 폴더 전부 — 판 이름 꼴(`RUN_ID`)인 것만. 자리가 아직 없으면 빈 것."""
    root = home / C.HANDED_DIR
    return [d for d in root.iterdir() if d.is_dir() and RUN_ID.match(d.name)] if root.is_dir() else []


def run_dir(home: pathlib.Path, run_id: str) -> pathlib.Path:
    """그 판의 폴더."""
    return home / C.HANDED_DIR / run_id


def read_run(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 기록 — 없거나 글이 깨졌거나 꼴이 아니면 None(기다려도 안 바뀐다), 그 순간 못 읽으면 `st.Unreadable`."""
    if not RUN_ID.match(run_id or ""):
        return None
    try:
        data = st.read_json(run_dir(home, run_id) / RUN_FILE)
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        return None
    return data if data and data.get("format") == FORMAT else None


def read_tasks_of(here: pathlib.Path) -> dict[str, Any]:
    """그 판의 맡긴 일 — 없으면 빈 목록, 못 읽으면 `st.Unreadable`(빈 목록으로 읽으면 일 없는 실행을 띄우거나 다 했다로 맺는다)."""
    return st.read_json(here / TASKS_FILE) or {"tasks": []}


def update_run(home: pathlib.Path, run_id: str, change: dict[str, Any]) -> dict[str, Any]:
    """기록을 다시 읽고 `change` 를 얹어 바꿔 끼운다 — 쓰는 것은 start 와 그 판의 지킴이뿐이라 잠금이 없다. 기록이 없으면 OSError, 못 읽으면
    `st.Unreadable` — 빈 것에 얹으면 칸이 빠진 기록이 서서 그 판이 「없는 판」이 된다."""
    data = read_run(home, run_id)
    if data is None:
        raise OSError(f"맡긴 판의 기록이 없다: {run_id}")
    data.update(change)
    st.write_json(run_dir(home, run_id) / RUN_FILE, data)
    return data


def new_id() -> str:
    """새 판의 번호 — 서울 시각(초까지)과 무작위 16 진 여섯 글자."""
    return f"{tm.seoul(tm.utc_now(), '%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"


def open_run(home: pathlib.Path, handed: dict[str, Any], work: pathlib.Path, cells: dict[str, Any]) -> str:
    """새 판의 폴더와 기록을 짓고 그 번호를 낸다 — `handed` 는 맡긴 일, `cells` 는 start 가 아는 칸(명령줄 · 회사 메일 손)이다."""
    run_id = new_id()
    here = run_dir(home, run_id)
    here.mkdir(parents=True)
    st.write_json(here / TASKS_FILE, handed)
    st.write_json(here / RUN_FILE, {"format": FORMAT, "id": run_id, "brief": handed["brief"], "started": stamp(), "work": str(work),
                                    "files": str(work / FILES_DIR / run_id), **cells, "pid": None, "claude_pid": None, "job": None, "end": None,
                                    "ended": None, "said": "", "exit": None})
    return run_id


def prune(home: pathlib.Path) -> None:
    """끝난 지 `KEEP_DAYS` 가 지난 판을 걷는다 — 기록 폴더와 그 판이 작업 폴더에 쓴 파일 자리. 도는 판은 안 건드린다."""
    edge = tm.utc_now() - timedelta(days=KEEP_DAYS)
    for d in run_dirs(home):
        try:
            rec = run_state(home, d.name)
        except st.Unreadable:
            continue                                # 있는데 못 읽는 판 — 끝났는지 모르니 안 걷는다
        if rec is None:                             # 못 읽는 판 — 막 짓는 중일 수 있어 폴더의 때로만 잰다
            last = datetime.fromtimestamp(d.stat().st_mtime, tm.utc_now().tzinfo)
        else:
            last = tm.parse(str(rec.get("ended") or rec.get("started") or ""))
        if (rec is not None and rec["alive"]) or last is None or last > edge:
            continue
        files = pathlib.Path(str((rec or {}).get("files") or ""))
        if rec is not None and files.name == d.name and files.parent.name == FILES_DIR:
            shutil.rmtree(files, ignore_errors=True)
        shutil.rmtree(d, ignore_errors=True)


def watcher_alive(rec: dict[str, Any]) -> bool:
    """지킴이가 아직 도나. 번호를 적기 전이면 맡긴 지 `START_GRACE_S` 안일 때만, 맡긴 지 `STALE_S` 가 지났으면 번호를 남이 받았어도 죽은 것이다."""
    started = tm.parse(str(rec.get("started") or ""))
    age = (tm.utc_now() - started).total_seconds() if started else STALE_S
    if age >= STALE_S:
        return False
    if not isinstance(rec.get("pid"), int):
        return age < START_GRACE_S
    return process_alive(rec["pid"]) is not False


def run_state(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 기록과 살았나(`alive`) — 끝이 안 적혔는데 지킴이가 없으면 죽은 판으로 낸다. 흐름 파일은 그 죽은 판에만 연다 — 걷기 · 도는 판 목록이
    판마다 흐름을 접지 않게. 읽은 것은 `STREAMED` 칸에 들려 보낸다."""
    rec = read_run(home, run_id)
    if rec is None:
        return None
    if rec.get("end") is None and not watcher_alive(rec):
        rec = read_run(home, run_id) or rec              # 지킴이가 끝을 적고 막 나갔을 수 있다 — 다시 읽는다
        if rec.get("end") is None:
            here = run_dir(home, run_id)
            handed, seen = streamed(here)
            left = tail(here, seen)
            rec = {**rec, "end": DIED, "ended": seen["last"] or rec.get("started"),
                   "said": "지킴이가 끝을 적지 못하고 멈췄다" + (f" — {left}" if left else ""), STREAMED: (handed, seen)}
    return {**rec, "alive": rec.get("end") is None}


def streamed(here: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """판 폴더 → (맡긴 일, 흐름을 읽은 것). 맡긴 일의 글이 깨졌으면 일 없이 낸다 — 보이기만 하는 자리다."""
    try:
        handed = read_tasks_of(here)
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        handed = {"tasks": []}
    return handed, parse_stream(here / STREAM_FILE, len(handed["tasks"]))


def tail(here: pathlib.Path, seen: dict[str, Any]) -> str:
    """죽은 판이 남긴 말 — 오류 출력, 없으면 맺음 글의 끝."""
    try:
        err = (here / ERR_FILE).read_bytes().decode("utf-8", "replace").strip()
    except OSError:
        err = ""
    return (err or str((seen["result"] or {}).get("result") or "").strip())[-TAIL_CHARS:]


def described(home: pathlib.Path, rec: dict[str, Any]) -> dict[str, Any]:
    """판의 기록(`run_state`) → 내보일 기록. `session` 은 보고 창의 「대화로 이어 가기」가 이어 갈 대화고, `cli` 는 그 세션을 낸 앱이다 — 앱을 안 적은 옛
    기록은 claude 다."""
    handed, seen = rec.get(STREAMED) or streamed(run_dir(home, rec["id"]))
    result = seen["result"] or {}
    return {"format": FORMAT, "id": rec["id"], "brief": rec.get("brief") or "", "started": rec.get("started"), "ended": rec.get("ended"),
            "alive": rec["alive"], "end": rec.get("end"), "said": rec.get("said") or "", "session": seen["session"],
            "cli": rec.get("cli") or C.CLI_CLAUDE, "work": rec.get("work"),
            "files": rec.get("files"), "model": seen["model"] or rec.get("model"), "cost": seen["cost"], "turns": seen["turns"], "resumed": rec.get("resumed") or 0,
            "end_text": result.get("result") if isinstance(result.get("result"), str) else "",
            "tasks": task_states(handed["tasks"], seen, not rec["alive"], rec.get("ended"))}


def record(home: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    """그 판의 지금 기록 — 없으면 None. 아무것도 안 쓴다."""
    rec = run_state(home, run_id)
    return None if rec is None else described(home, rec)


def alive_runs(home: pathlib.Path) -> list[dict[str, Any]]:
    """사용자 폴더의 아직 도는 판의 기록 — 새 판부터. 그 순간 못 읽은 판은 이번 목록에서만 빠진다."""
    names = sorted((d.name for d in run_dirs(home)), reverse=True)
    out = []
    for n in names:
        try:
            rec = run_state(home, n)
            if rec is not None and rec["alive"]:
                out.append(described(home, rec))
        except st.Unreadable:
            continue                                # 그 순간 못 읽은 판은 이번 목록에서만 빠진다 — 다음에 물으면 읽는다
    return out
