"""원장 하나를 파일로 내보내고 되돌린다 — 비영속 PC 에서 원장의 영속 사본을 프로젝트 저장소에 둔다. 망에 닿지 않는다.

부르는 꼴::

    export(path, "mseg_p100", folder)          # {달: 줄 수} — 달마다 <YYYYMM>.json.gz, 기간 없는 원장은 <원장>.json.gz, 곁에 <원장>.months.json
    restore(path, "mseg_p100", spec, src, at)  # {달: 줄 수} — 그 파일들을 원장에 되돌린다

파일 하나는 줄 객체(칸 → 값)의 배열을 gzip 한 JSON 이다 — 칸 차례는 원장의 열 차례, 값은 원장에 든 그대로(빈칸 ``' '`` 도). 같은 원장을
다시 내보내면 같은 바이트다(gzip 머리의 시각을 0 으로 둔다) — 저장소에 커밋해도 바뀐 달만 diff 에 선다. 곁 파일 ``<원장>.months.json`` 은 달마다
서버에서 받은 때와 묻기 값을 들어, 되돌린 원장이 확정 달을 다시 묻지 않고 바뀐 달만 다시 받게 한다.
"""

from __future__ import annotations

import gzip
import json
import pathlib
import re

import bim_ledger
from bim_fetch import NO_PROBE, TIMELESS, is_table, timeless

SUFFIX = ".json.gz"
META = "{ledger}.months.json"
MONTH_FILE = re.compile(r"^(\d{6})\.json\.gz$")
NUMBER = (int, float)


class BadCarry(Exception):
    """되돌릴 파일의 꼴이 틀렸다 — 없거나 · 줄 객체 배열이 아니거나 · 칸이 줄마다 다르거나 · 달을 못 가른다."""


def _write(path: pathlib.Path, data) -> None:
    """한 파일을 다 쓴 뒤 바꿔 끼운다 — 도중에 죽어도 반쯤 쓴 파일이 안 남는다."""
    tmp = path.with_name(path.name + ".tmp")
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if path.name.endswith(SUFFIX):
        body = gzip.compress(body, compresslevel=6, mtime=0)
    tmp.write_bytes(body)
    tmp.replace(path)


def _monthly(meta_path: pathlib.Path) -> bool:
    """곁 파일이 달마다인 원장의 것인가 — 달 이름 파일(``<YYYYMM>.json.gz``)을 쓰는 원장이다."""
    return any(m != TIMELESS for m in json.loads(meta_path.read_text(encoding="utf-8")))


def export(path: pathlib.Path, ledger: str, folder: pathlib.Path) -> dict[str, int]:
    """원장 하나를 ``folder`` 에 내보낸다 — 달마다 한 파일과 곁 파일. 원장에 그 원장이 없으면 빈 것. 달마다인 원장을 다른 달마다인 원장의
    곁 파일이 있는 폴더에 내면 ``BadCarry`` — 달 이름 파일이 겹쳐 남의 줄을 조용히 덮는다."""
    with bim_ledger.read_only(path) as ro:
        mine = [m for (m,) in ro.execute(f"SELECT month FROM {bim_ledger.MONTHS} WHERE ledger = ?", (ledger,))]
    if folder.is_dir() and any(m != TIMELESS for m in mine):
        other = [p.name for p in folder.glob(META.format(ledger="*")) if p.name != META.format(ledger=ledger) and _monthly(p)]
        if other:
            raise BadCarry(f"{folder} 에 다른 원장의 달 파일이 있다({', '.join(other)}) — 달마다인 원장은 원장마다 제 폴더에 낸다")
    folder.mkdir(parents=True, exist_ok=True)
    out, meta = {}, {}
    with bim_ledger.read_only(path) as ro:
        cols = bim_ledger.columns(ro, ledger)
        records = ro.execute(f"SELECT month, rows, probe_n, probe_h, fetched_at FROM {bim_ledger.MONTHS} WHERE ledger = ? ORDER BY month", (ledger,))
        for month, n, probe_n, probe_h, fetched_at in list(records):
            rows = ro.execute(f"SELECT * FROM {bim_ledger.quoted(ledger)} WHERE _month = ? ORDER BY rowid", (month,))
            _write(folder / (f"{ledger}{SUFFIX}" if month == TIMELESS else f"{month}{SUFFIX}"), [dict(zip(cols, r[1:])) for r in rows])
            out[month], meta[month] = n, {"rows": n, "probe_n": probe_n, "probe_h": probe_h, "fetched_at": fetched_at}
    if meta:
        _write(folder / META.format(ledger=ledger), meta)
    return out


def _files(ledger: str, spec: dict, src: pathlib.Path) -> list[pathlib.Path]:
    """되돌릴 파일들 — 파일을 주면 그것, 폴더면 기간 없는 원장은 ``<원장>.json.gz``, 아니면 ``<YYYYMM>.json.gz`` 전부."""
    if src.is_file():
        return [src]
    if not src.is_dir():
        raise BadCarry(f"{src} 이 없다")
    files = [src / f"{ledger}{SUFFIX}"] if timeless(spec) else sorted(p for p in src.iterdir() if MONTH_FILE.match(p.name))
    files = [p for p in files if p.is_file()]
    if not files:
        raise BadCarry(f"{src} 에 원장 {ledger} 의 파일이 없다 — " + (f"{ledger}{SUFFIX}" if timeless(spec) else f"<YYYYMM>{SUFFIX}"))
    return files


def _rows(path: pathlib.Path) -> tuple[list[str], list[dict]]:
    """파일 하나의 (칸, 줄 객체들) — 줄 객체 배열이 아니거나 칸이 줄마다 다르면 BadCarry."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise BadCarry(f"{path.name} 은 줄 객체(칸 → 값)의 배열이 아니다")
    cols = list(data[0]) if data else []
    if any(list(r) != cols for r in data):
        raise BadCarry(f"{path.name} 의 칸이 줄마다 다르다")
    return cols, data


def _months(ledger: str, spec: dict, path: pathlib.Path, cols: list[str], rows: list[dict]) -> dict[str, list[dict]]:
    """파일 하나의 줄 → 달마다의 줄. 이름이 「YYYYMM」 이면 그 달, 기간 없는 원장이면 한 칸, 기간 칸이 있는 원본 테이블 원장이면 그 칸의 달로
    가른다. 못 가르면 BadCarry."""
    m = MONTH_FILE.match(path.name)
    if m:
        return {m.group(1): rows}
    if timeless(spec):
        return {TIMELESS: rows}
    period = spec.get("period", "").upper() if is_table(spec) else ""
    if not period or (rows and period not in cols):
        raise BadCarry(f"{path.name} 은 달 이름(<YYYYMM>{SUFFIX})이 아닌데 원장 {ledger} 은 달마다다 — 줄을 달로 가를 기간 칸이 없다")
    out: dict[str, list[dict]] = {}
    for r in rows:
        text = str(r[period] or "").strip()
        if len(text) < 6 or not text[:6].isdigit():
            raise BadCarry(f"{path.name} 에 기간 칸 {period} 이 {r[period]!r} 인 줄이 있다 — 달로 못 가른다")
        out.setdefault(text[:6], []).append(r)
    return out


def _types(files: list[pathlib.Path]) -> tuple[list[str], dict[str, str]]:
    """(칸, 칸마다 형) — 칸은 줄이 든 첫 파일의 차례다(줄이 없는 달의 파일은 ``[]`` 라 칸을 못 든다). 형은 모든 파일에서 값이 든 줄이 다 수인
    칸은 ``num``, 아니면 ``text`` — 한 파일에서 다 비었던 칸도 다른 파일의 값으로 가른다. 첫 파일만 보고 글 열로 지으면 뒤의 수가 글로 앉는다."""
    seen: dict[str, bool] = {}
    head: list[str] = []
    for p in files:
        cols, rows = _rows(p)
        head = head or cols
        for c in cols:
            values = [r[c] for r in rows if r[c] is not None]
            if values:
                seen[c] = seen.get(c, True) and all(isinstance(v, NUMBER) and not isinstance(v, bool) for v in values)
    return head, {c: "num" if ok else "text" for c, ok in seen.items()}


def restore(path: pathlib.Path, ledger: str, spec: dict, src: pathlib.Path, fetched_at: float | None) -> dict[str, int]:
    """파일들을 원장 ``ledger`` 에 되돌린다 — 든 달마다 그 달을 통째로 바꿔 끼운다(파일에 없는 달은 그대로). 받은 때 · 묻기 값은 곁 파일이
    있으면 그것, 없으면 ``fetched_at``(서버에서 받은 때), 그것도 없으면 0 이라 다음 ``fetch`` 가 그 달들을 다시 묻는다. 다른 손이 그 원장을 쥐었으면
    ``bim_ledger.Busy``, 열이 원장과 다르면 ``bim_ledger.BadLedger``."""
    files = _files(ledger, spec, src)
    folder = files[0].parent
    meta_path = folder / META.format(ledger=ledger)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    head, types = _types(files)
    if not head:
        raise BadCarry(f"{src} 의 파일에 줄이 하나도 없다 — 칸을 몰라 원장을 못 짓는다")
    out: dict[str, int] = {}
    db = bim_ledger.Ledger(path, ledger=ledger)
    try:
        for p in files:
            cols, rows = _rows(p)
            cols = cols or head                      # 줄이 없는 달 — 칸은 다른 달에서
            for month, part in sorted(_months(ledger, spec, p, cols, rows).items()):
                kept = meta.get(month, {})
                probe = (kept["probe_n"], kept["probe_h"]) if kept else NO_PROBE
                at = kept.get("fetched_at", fetched_at if fetched_at is not None else 0.0)
                db.put(ledger, month, cols, [types.get(c, "text") for c in cols], [[r[c] for c in cols] for r in part], probe, at)
                out[month] = len(part)
    finally:
        db.close()
    return out
