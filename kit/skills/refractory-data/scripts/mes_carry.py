"""MES 원장 하나를 파일로 내보내고 되돌린다 — 비영속 PC 에서 원장의 영속 사본을 프로젝트 저장소에 둔다. 망에 닿지 않는다.

부르는 꼴::

    export(path, "heat_count", folder)    # {날: 줄 수} — 폴더와 원장을 합쳐 <원장>.<YYYYMM>.json.gz 와 <원장>.days.json 을 쓴다
    restore(path, "heat_count", folder)   # ({되돌린 날: 줄 수}, [원장 쪽이 더 새것이라 둔 날]) — 그 파일들을 원장에 되돌린다

달 파일 하나는 그 달의 줄 객체(``_day`` 와 원장의 열 → 값)의 배열을 gzip 한 JSON 이고, 곁 파일 ``<원장>.days.json`` 은 열 · 열의 꼴(REAL · TEXT) ·
날마다의 줄 수와 서버에서 받은 때(``fetched_at``)를 든다. 같은 원장을 다시 내보내면 같은 바이트다(gzip 머리의 시각을 0 으로 둔다). 파일 이름이
원장 이름으로 시작해 여러 원장이 한 폴더에 선다.

두 쪽이 같은 날을 들면 **받은 때가 더 새것**이 이긴다 — 내보내기도 되돌리기도 같다. snapshot 원장의 지난 날은 서버에서 다시 못 받아, 어느 쪽에만
있는 날도 지우지 않는다(원장을 새로 지은 PC 에서 먼저 내보내도 저장소의 지난 날이 남는다).
"""

from __future__ import annotations

import gzip
import json
import pathlib

import day_ledger
from day_ledger import Ledger, quoted, read_only

SUFFIX = ".json.gz"
META = "{ledger}.days.json"
MONTH_FILE = "{ledger}.{month}" + SUFFIX
DAY_COLUMN = day_ledger.DAY.column
NUMERIC_TYPE = "REAL"      # 원장 표의 수 열 — ``day_ledger.Ledger.put`` 이 ``NUMERIC`` 꼴을 REAL 로 짓는다


class BadCarry(Exception):
    """되돌릴 파일이 없거나 · 꼴이 틀렸거나 · 곁 파일의 줄 수와 다르거나 · 원장의 열과 다르다."""


def _write(path: pathlib.Path, data) -> None:
    """한 파일을 다 쓴 뒤 바꿔 끼운다 — 도중에 죽어도 반쯤 쓴 파일이 안 남는다. 바이트가 같으면 안 쓴다."""
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if path.name.endswith(SUFFIX):
        body = gzip.compress(body, compresslevel=6, mtime=0)
    if path.is_file() and path.read_bytes() == body:
        return
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(body)
    tmp.replace(path)


def _from_ledger(path: pathlib.Path, ledger: str) -> dict | None:
    """원장의 그 원장 — {columns, types, days: {날: (받은 때, 줄 객체들)}}. 받은 날이 없으면 None. 한 읽기 거래로 읽어 받는 중인 손이 바꿔
    끼우는 날이 곁 파일과 어긋나지 않는다."""
    if not path.is_file():
        return None
    with read_only(path) as ro:
        ro.execute("BEGIN")
        records = day_ledger.days(ro, ledger)
        if not records:
            return None
        info = ro.execute(f"PRAGMA table_info({quoted(ledger)})").fetchall()[1:]      # 첫 열은 _day
        columns, types = [r[1] for r in info], [r[2] for r in info]
        days = {}
        for r in records:
            rows = (ro.execute(f"SELECT * FROM {quoted(ledger)} WHERE {DAY_COLUMN} = ? ORDER BY rowid", (r["day"],)).fetchall()
                    if info else [])
            days[r["day"]] = (r["fetched_at"], [dict(zip([DAY_COLUMN, *columns], row)) for row in rows])
    return {"columns": columns, "types": types, "days": days}


def _from_folder(folder: pathlib.Path, ledger: str) -> dict | None:
    """폴더의 그 원장 파일들 — ``_from_ledger`` 와 같은 꼴. 곁 파일이 없으면 None · 달 파일이 없거나 줄 수 · 열이 곁 파일과 다르면 BadCarry."""
    meta_path = folder / META.format(ledger=ledger)
    if not meta_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        columns, types, kept = meta["columns"], meta["types"], meta["days"]
        rows: dict[str, list] = {day: [] for day in kept}
        for month in sorted({day[:6] for day, rec in kept.items() if rec["rows"]}):
            with gzip.open(folder / MONTH_FILE.format(ledger=ledger, month=month), "rt", encoding="utf-8") as f:
                for row in json.load(f):
                    if list(row) != [DAY_COLUMN, *columns] or row[DAY_COLUMN] not in rows:
                        raise BadCarry(f"{MONTH_FILE.format(ledger=ledger, month=month)} 의 줄이 곁 파일의 열 · 날과 다르다")
                    rows[row[DAY_COLUMN]].append(row)
        short = [day for day, rec in kept.items() if len(rows[day]) != rec["rows"]]
        if short:
            raise BadCarry(f"{folder} 의 원장 {ledger} 줄 수가 곁 파일과 다르다(날 {', '.join(sorted(short)[:5])})")
        return {"columns": columns, "types": types, "days": {day: (rec["fetched_at"], rows[day]) for day, rec in kept.items()}}
    except (OSError, EOFError, ValueError, KeyError, TypeError) as exc:   # 없는 달 파일 · 깨진 gzip · JSON · 곁 파일의 빠진 칸
        raise BadCarry(f"{folder} 의 원장 {ledger} 파일을 못 읽었다({type(exc).__name__}: {exc}) — git 에서 그 폴더를 되돌린다") from exc


def _same_columns(ledger: str, folder: pathlib.Path, mine: list[str], theirs: list[str]) -> None:
    if mine and theirs and mine != theirs:
        raise BadCarry(f"원장 {ledger} 의 열이 {folder} 의 파일과 다르다(원장 {len(mine)} 열 · 파일 {len(theirs)} 열) — 화면 서비스가 바뀌었다. "
                       "다른 폴더에 내보낸다")


def export(path: pathlib.Path, ledger: str, folder: pathlib.Path) -> dict[str, int]:
    """원장 하나를 ``folder`` 에 내보낸다 — 폴더에 이미 든 날과 합쳐 쓴다(받은 때가 더 새것이 이긴다). 원장에 받은 날이 없으면 아무것도 안 쓰고 빈 것."""
    mine = _from_ledger(path, ledger)
    if mine is None:
        return {}
    have = _from_folder(folder, ledger)
    columns, types, days = mine["columns"], mine["types"], dict(mine["days"])
    if have:
        _same_columns(ledger, folder, columns, have["columns"])
        columns, types = columns or have["columns"], types or have["types"]
        for day, (at, rows) in have["days"].items():
            if day not in days or at > days[day][0]:
                days[day] = (at, rows)
    folder.mkdir(parents=True, exist_ok=True)
    order = sorted(days)
    for month in sorted({d[:6] for d in order if days[d][1]}):
        _write(folder / MONTH_FILE.format(ledger=ledger, month=month), [row for d in order if d[:6] == month for row in days[d][1]])
    _write(folder / META.format(ledger=ledger),
           {"columns": columns, "types": types, "days": {d: {"rows": len(days[d][1]), "fetched_at": days[d][0]} for d in order}})
    return {d: len(days[d][1]) for d in order}


def restore(path: pathlib.Path, ledger: str, folder: pathlib.Path) -> tuple[dict[str, int], list[str]]:
    """``folder`` 의 원장 하나를 원장에 되돌린다 — 날마다 통째로 바꿔 끼우고 받은 때를 파일의 것으로 둔다. 원장의 날이 받은 때가 같거나 더
    새것이면 그대로 두고, 더 새것인 날은 따로 낸다. 다른 손이 그 원장을 받고 있으면 ``day_ledger.Busy``."""
    src = _from_folder(folder, ledger)
    if src is None:
        raise BadCarry(f"{folder} 에 원장 {ledger} 의 곁 파일 {META.format(ledger=ledger)} 이 없다")
    done: dict[str, int] = {}
    newer: list[str] = []
    with Ledger(path, ledger) as db:
        have = day_ledger.columns(db.db, ledger)
        _same_columns(ledger, folder, have, src["columns"])
        columns = src["columns"] or have   # 파일이 열을 모르는 0 줄 날도 원장의 그 날 줄은 지운다
        types = ["float" if t == NUMERIC_TYPE else "string" for t in src["types"]]   # 표를 새로 지을 때만 쓴다
        mine = {r["day"]: r["fetched_at"] for r in day_ledger.days(db.db, ledger)}
        for day, (at, rows) in sorted(src["days"].items()):
            if day in mine and mine[day] >= at:
                if mine[day] > at:
                    newer.append(day)
                continue
            db.put(ledger, day, columns, types, rows)
            with db.db:
                db.db.execute(f"UPDATE {day_ledger.DAYS} SET fetched_at = ? WHERE ledger = ? AND day = ?", (at, ledger, day))
            done[day] = len(rows)
    return done, newer
