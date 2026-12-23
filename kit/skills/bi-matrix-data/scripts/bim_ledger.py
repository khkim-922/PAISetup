"""원장 — 받은 보고서 표를 이 PC 의 SQLite 한 파일에 달 단위로 쌓는다. 망에 닿지 않는다.

부르는 꼴::

    db = Ledger(path)                                  # 파일이 없으면 만든다
    db.put("pl_center", "202605", columns, types, rows, (9678, "1549…"))   # 그 달을 통째로 바꿔 끼운다
    db.month("pl_center", "202605")                    # {"rows", "probe_n", "probe_h", "fetched_at"} 이나 None
    db.paced("pl_center", 6, 21.1)                     # 한 번에 여러 달을 받은 판의 달 수 · 초를 적는다
    with read_only(path) as ro:                        # 읽기만 하는 쪽 — 원장을 못 바꾼다
        months(ro, "pl_center"); columns(ro, "pl_center")   # 받아 둔 달 목록 · 받아 둔 열
    cols, rows = query(path, "SELECT … FROM pl_center WHERE …")   # 읽기 전용 연결로 SELECT 하나
    coverage(path, "SELECT … FROM pl_center WHERE _month BETWEEN '202501' AND '202612'")   # {"pl_center": (["202606", …], ["202501", …])} — 짚은 기간의 (안 받은 달, 받아 둔 달)
    gaps(path, sql, rows)                              # {"cost_mfg": Gaps(open=…, held=…, empty=…, absent=…)} — 답이 조용히 비는 자리
    month_range("202511", "202602")                   # 두 끝을 포함하는 달 목록
    runs(["202511", "202512", "202602"])              # 「2025-11 ~ 2025-12(2 달) · 2026-02」
    unsplit("SELECT SUM(값필드값) FROM pl_center", {"pl_center": {"값필드값": ["값필드그룹1"]}})   # {"pl_center": {"값필드값": [...]}} — 안 가르고 더한 값 열

원장 하나는 표 하나다(이름은 원장 정의의 이름). 표의 열은 보고서가 낸 열 그대로에 ``_month``(``YYYYMM``)를 앞에 더한다. 달마다 받은 때와
바뀌었나를 묻는 두 값(줄 수 · 해시)은 ``_months`` 표가, 원장마다 가장 나중에 여러 달을 한 번에 받은 판의 달 수 · 걸린 초는 ``_paces`` 표가 든다. 한 달을 바꿔 끼우는 일은 한 거래다 — 도중에 죽어도 반쯤 바뀐 달이 안 남는다.
한 원장을 받는 손은 한 번에 하나다 — ``Ledger(path, ledger="pl_center")`` 가 그 원장의 잠금 파일을 OS 잠금으로 쥐고, 다른 손이 쥐었으면
``Busy``. 왜 원장마다 잠그나는 설계 글이 든다.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import re
import sqlite3
import sys
import time
from datetime import date
from typing import NamedTuple

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts"   # 형제 스킬 — 데이터 뿌리의 규칙을 내준다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))
from data_root import data_home  # noqa: E402
import ledger_core  # noqa: E402
from ledger_core import BadLedger, Busy, columns, query, quoted, read_only  # noqa: E402,F401 — 부르는 쪽이 bim_ledger 에서 찾는 이름

LEDGER_ENV = "BIM_LEDGER"   # 원장 파일의 자리를 바꾸는 환경값 — 검사가 임시 자리를 세운다
LEDGER_DIR = "bi-matrix"    # 원장 폴더 이름 — 데이터 뿌리 아래 · %LOCALAPPDATA% 아래가 같다. 데이터 뿌리가 있으면 원장과 곁 자리 넷이 그 아래로 모인다
LEDGER_FILE = "ledger.sqlite"
MONTHS = "_months"
PACES = "_paces"
TABLES = "_tables"        # 원본 테이블 원장이 읽는 SAP 테이블의 구조 — 받을 때마다 서버에 다시 묻지 않는다
PACE_MONTHS = 6           # 받는 시간을 적는 판의 달 수 끝 — 이보다 적게 받은 판은 보고서를 열고 열을 묻는 몫이 커 달 수로 못 늘려 잰다
TIMELESS = "000000"       # 기간 조건이 없는 원장(기준정보 · 원가기준)의 한 칸 — 받을 때마다 같은 표라 달마다 쌓지 않고 이 칸 하나를 바꿔 끼운다
MONTH_LITERAL = re.compile(r"'(\d{6})'")   # SQL 안의 달 값 — 「'202605'」
NAME = ledger_core.NAME
LIMITED = re.compile(r"\b(?:LIMIT|HAVING)\b", re.IGNORECASE)   # 줄을 끊거나 묶은 뒤 거른 SQL — 답에 없는 달이 조건 때문인지 끊긴 것인지 못 가린다
PERIOD_CELL = re.compile(r"(\d{4})(?:\D*(\d{2}))?\D*")   # 답의 기간 칸 하나 — 「202105」 · 「2021-05」 · 「2021년 05월」 · 해만 「2021」
AGGREGATE = re.compile(r"\b(?:SUM|TOTAL|AVG)\s*\(", re.IGNORECASE)   # 값을 더하는 SQL — 줄만 고르는 SQL 은 섞여도 줄마다 제 열이 보인다


def ledger_path() -> pathlib.Path:
    """원장 파일의 자리 — ``BIM_LEDGER`` 가 이기고, 없으면 ``PAISETUP_DATA_ROOT`` 뿌리의 ``bi-matrix``, 그것도 없으면
    ``%LOCALAPPDATA%\\bi-matrix\\ledger.sqlite``. 사람이 더한 원장 정의도 이 곁에 산다."""
    if os.environ.get(LEDGER_ENV):
        return pathlib.Path(os.environ[LEDGER_ENV])
    local = pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home()) / LEDGER_DIR
    return data_home(LEDGER_DIR, local) / LEDGER_FILE


class Ledger(ledger_core.Writer):
    """원장 파일 하나를 받는 쪽 — 쓰기 연결 하나를 든다(``ledger`` 를 주면 그 원장의 잠금도 — ``ledger_core.Writer``). 읽기만 하는 쪽은 이것을
    열지 않고 ``read_only`` 로 연다."""
    DDL = (f"CREATE TABLE IF NOT EXISTS {MONTHS} (ledger TEXT, month TEXT, rows INTEGER, probe_n INTEGER, probe_h TEXT,"
           " fetched_at REAL, PRIMARY KEY (ledger, month))",
           f"CREATE TABLE IF NOT EXISTS {PACES} (ledger TEXT PRIMARY KEY, months INTEGER, seconds REAL, at REAL)",
           f"CREATE TABLE IF NOT EXISTS {TABLES} (table_name TEXT, position INTEGER, name TEXT, kind TEXT, key INTEGER, sap TEXT,"
           " about TEXT, PRIMARY KEY (table_name, position))")

    def same_columns(self, ledger: str, wanted: list[str]) -> list[str]:
        """받아 둔 열이 보고서가 내는 ``wanted`` 와 같나 — 받아 둔 열을 내고(표가 없으면 빈 목록), 있는데 다르면 ``BadLedger``(보고서가
        바뀌었다 — 부르는 쪽이 원장을 새 이름으로 다시 짓게 한다)."""
        have = columns(self.db, ledger)
        if have and have != list(wanted):
            raise BadLedger(f"원장 {ledger} 의 열이 보고서가 내는 열과 다르다 — 보고서가 바뀌었다")
        return have

    def put(self, ledger: str, month: str, columns: list[str], types: list[str], rows: list, probe: tuple,
            fetched_at: float | None = None) -> None:
        """그 달을 통째로 바꿔 끼운다 — 지우고 넣고 달 기록을 고치는 일이 한 거래다. 표가 없으면 열에 맞춰 짓고, 있는데 열이 다르면
        ``same_columns`` 의 ``BadLedger``. 받은 때는 지금이고, 파일에서 되돌린 달은 ``fetched_at`` 이 서버에서 받은 때를 든다."""
        if not self.same_columns(ledger_core.named(ledger), columns):
            cols = ", ".join(f"{quoted(c)} {'REAL' if t == 'num' else 'TEXT'}" for c, t in zip(columns, types))
            self.db.execute(f"CREATE TABLE {quoted(ledger)} (_month TEXT, {cols})")
            self.db.execute(f"CREATE INDEX {quoted(ledger + '_month')} ON {quoted(ledger)} (_month)")
        marks = ", ".join("?" * (len(columns) + 1))
        with self.db:
            self.db.execute(f"DELETE FROM {quoted(ledger)} WHERE _month = ?", (month,))
            self.db.executemany(f"INSERT INTO {quoted(ledger)} VALUES ({marks})", ([month, *r] for r in rows))
            self.db.execute(f"INSERT OR REPLACE INTO {MONTHS} VALUES (?, ?, ?, ?, ?, ?)",
                            (ledger, month, len(rows), probe[0], str(probe[1]), time.time() if fetched_at is None else fetched_at))

    def touch(self, ledger: str, month: str) -> None:
        """바뀌지 않았다고 확인한 달 — 받은 때만 지금으로 고친다(확정 판정은 받은 때로 한다)."""
        with self.db:
            self.db.execute(f"UPDATE {MONTHS} SET fetched_at = ? WHERE ledger = ? AND month = ?", (time.time(), ledger, month))

    def paced(self, ledger: str, months: int, seconds: float) -> None:
        """한 번에 받은 달 수와 걸린 초 — 그 원장의 앞 기록을 갈아 끼운다(서버 · 보고서가 바뀌면 가장 나중 판이 맞다)."""
        with self.db:
            self.db.execute(f"INSERT OR REPLACE INTO {PACES} VALUES (?, ?, ?, ?)", (ledger, months, seconds, time.time()))

    def keep_table(self, table: str, rows: list[tuple]) -> None:
        """SAP 테이블 하나의 구조를 갈아 끼운다 — 칸마다 (이름, 형, 열쇠, SAP 형, 설명)를 차례대로."""
        with self.db:
            self.db.execute(f"DELETE FROM {TABLES} WHERE table_name = ?", (table,))
            self.db.executemany(f"INSERT INTO {TABLES} VALUES (?, ?, ?, ?, ?, ?, ?)", ((table, i, *r) for i, r in enumerate(rows)))

    def table(self, table: str) -> list[tuple]:
        """둔 구조(``keep_table`` 의 꼴) — 없으면 빈 목록."""
        return table_rows(self.db, table)

    def rows_key(self, ledger: str, month: str) -> str:
        """그 달에 든 줄들의 열쇠 — 줄의 차례와 상관없이 같은 줄들이면 같은 글이다. 서버에 견줄 묻기 값이 없는 달도 다시 받은 줄과 견준다."""
        if not columns(self.db, ledger):
            return ""
        lines = sorted(repr(r) for r in self.db.execute(f"SELECT * FROM {quoted(ledger)} WHERE _month = ?", (month,)))
        return hashlib.sha256("\n".join(lines).encode()).hexdigest()

    def month(self, ledger: str, month: str) -> dict | None:
        r = self.db.execute(f"SELECT rows, probe_n, probe_h, fetched_at FROM {MONTHS} WHERE ledger = ? AND month = ?", (ledger, month)).fetchone()
        return r and {"rows": r[0], "probe_n": r[1], "probe_h": r[2], "fetched_at": r[3]}



def text_columns(conn: sqlite3.Connection) -> set[str]:
    """원장 파일의 어느 원장에서든 글(TEXT)인 열의 이름 — 다른 원장과 잇는 코드 열은 수처럼 보여도 글로 넣어야 값 꼴이 맞는다."""
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'") if r[0] not in (MONTHS, PACES, TABLES)]
    return {r[1] for n in names for r in conn.execute(f"PRAGMA table_info({quoted(n)})") if r[1] != "_month" and r[2] == "TEXT"}


def table_rows(conn: sqlite3.Connection, table: str) -> list[tuple]:
    """원장 파일에 둔 SAP 테이블 구조 — 칸마다 (이름, 형, 열쇠, SAP 형, 설명). 둔 것이 없거나 기록표가 없는 옛 파일이면 빈 목록."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (TABLES,)).fetchone():
        return []
    return list(conn.execute(f"SELECT name, kind, key, sap, about FROM {TABLES} WHERE table_name = ? ORDER BY position", (table,)))


def pace(conn: sqlite3.Connection, ledger: str) -> tuple[int, float] | None:
    """그 원장을 가장 나중에 여러 달 한 번에 받은 판의 (달 수, 초) — 잰 판이 없으면 None."""
    return conn.execute(f"SELECT months, seconds FROM {PACES} WHERE ledger = ?", (ledger,)).fetchone()


def months(conn: sqlite3.Connection, ledger: str | None = None) -> list[dict]:
    """받아 둔 달 — {ledger, month, rows, fetched_at} 를 원장 · 달 차례로. 원장을 안 주면 전부(``ledger_core.records``)."""
    return ledger_core.records(conn, MONTH, ledger)


def month_range(first: str, last: str) -> list[str]:
    """``YYYYMM`` 두 끝을 포함하는 달 목록."""
    y, m, out = int(first[:4]), int(first[4:]), []
    while f"{y:04d}{m:02d}" <= last:
        out.append(f"{y:04d}{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def shift(month: str, by: int) -> str:
    """``YYYYMM`` 에서 ``by`` 달 옮긴 ``YYYYMM``."""
    n = int(month[:4]) * 12 + int(month[4:]) - 1 + by
    return f"{n // 12:04d}{n % 12 + 1:02d}"


def first_day(month: str) -> date:
    """``YYYYMM`` 의 첫날."""
    return date(int(month[:4]), int(month[4:]), 1)


def dashed(month: str) -> str:
    """``YYYYMM`` → 사람이 읽는 ``YYYY-MM``."""
    return f"{month[:4]}-{month[4:]}"


def runs(months: list[str]) -> str:
    """``YYYYMM`` 목록 → 잇단 달끼리 묶은 사람의 말 — 「2021-01 ~ 2021-12(12 달) · 2026-02」."""
    groups: list[list[str]] = []
    for month in sorted(months):
        if groups and shift(groups[-1][-1], 1) == month:
            groups[-1].append(month)
        else:
            groups.append([month])
    return " · ".join(dashed(g[0]) if len(g) == 1 else f"{dashed(g[0])} ~ {dashed(g[-1])}({len(g)} 달)" for g in groups)


def _valid(month: str) -> bool:
    return 1 <= int(month[4:]) <= 12


def _prefix(text: str) -> tuple[str, str] | None:
    """LIKE 의 앞 글자가 덮는 (처음, 끝) 달 — 해(「2026」)나 달(「202612」)만 칸이다."""
    if len(text) == 4:
        return f"{text}01", f"{text}12"
    return (text, text) if len(text) == 6 and _valid(text) else None


MONTH = ledger_core.Period("_month", MONTH_LITERAL, _valid, shift, month_range, MONTHS, "month", _prefix)   # 원장의 기간 칸 — 달


def asked_period(sql: str) -> tuple[str | None, str | None]:
    """SQL 이 ``_month`` 를 견준 달 값이 막은 기간의 (처음, 끝) — 막지 않은 쪽은 None(``ledger_core.asked_period``)."""
    return ledger_core.asked_period(sql, MONTH)


def coverage(path: pathlib.Path, sql: str) -> dict:
    """SQL 이 짚은 원장마다 그 기간의 (안 받은 달, 받아 둔 달) — 기간 없는 원장(``TIMELESS`` 한 칸)은 안 싣는다(``ledger_core.coverage``)."""
    return ledger_core.coverage(path, sql, MONTH, frozenset({TIMELESS}))


class Gaps(NamedTuple):
    """원장 하나에서 고른 답이 조용히 비는 자리 — ``open`` SQL 이 기간의 처음이나 끝을 안 막았나 · ``held`` 그 기간에 받아 둔 달 · ``empty`` 그
    가운데 서버가 0 줄을 낸 달 · ``absent`` 원장에는 줄이 있는데 답에는 줄이 없는 기간(달 ``YYYYMM`` 이나 해 ``YYYY``)."""
    open: bool
    held: list
    empty: list
    absent: list


def gaps(path: pathlib.Path, sql: str, rows: list) -> dict[str, Gaps]:
    """SQL 이 짚은 원장마다 답(``rows``)이 비는 자리(``Gaps``) — 안 받은 달은 ``coverage`` 가 든다. 기간 없는 원장은 안 싣는다."""
    with read_only(path) as ro:
        zero = {(m["ledger"], m["month"]) for m in months(ro) if not m["rows"]}
    out = {}
    for ledger, (_, held) in coverage(path, sql).items():
        empty = [m for m in held if (ledger, m) in zero]
        full = [m for m in held if (ledger, m) not in zero]
        out[ledger] = Gaps(None in asked_period(sql), held, empty, _absent(sql, rows, full))
    return out


def _spaced(sql: str) -> bool:
    """SQL 이 기간을 잇단 한 토막으로 고르지 않았을 수 있나 — 달을 IN · substr · LIKE 따위로 띄엄띄엄 골랐거나, OR · 안쪽 SELECT · HAVING 이
    있거나, 줄 수를 끊었다. 이런 답에 없는 달은 사람이 안 고른 달일 수 있다."""
    where = re.split(r"\bWHERE\b", sql, maxsplit=1, flags=re.IGNORECASE)
    picked = re.split(r"\b(?:GROUP|ORDER)\s+BY\b", where[1], maxsplit=1, flags=re.IGNORECASE)[0] if len(where) > 1 else ""
    odd = re.search(r"\bOR\b|_month\b(?![\"`\]]?\s*(?:BETWEEN\b|[<>]=?\s*'|=\s*'))", picked, re.IGNORECASE)
    return bool(odd or LIMITED.search(sql) or len(re.findall(r"\bSELECT\b", sql, re.IGNORECASE)) > 1)


def _absent(sql: str, rows: list, full: list[str]) -> list[str]:
    """줄이 있는 달(``full``) 가운데 답의 기간 열에 안 나온 달이나 해 — 기간 열은 모든 값이 그 달들이나 그 해들인 글자 열이고, 달
    열이 있으면 해 열보다 먼저 본다. 기간 열이 없거나 못 가리는 SQL(``_spaced``)이면 빈 목록."""
    if _spaced(sql):
        return []
    found = []
    for cells in zip(*rows):
        read = {PERIOD_CELL.fullmatch(c) if isinstance(c, str) else None for c in set(cells)}
        if None in read:
            continue
        seen = {(m[1] + (m[2] or "")) for m in read}
        for size in (6, 4):
            every = list(dict.fromkeys(m[:size] for m in full))
            if seen <= set(every):
                found.append((size, [p for p in every if p not in seen]))
    return max(found, key=lambda f: f[0])[1] if found else []


def _says(sql: str, column: str) -> bool:
    """SQL 에 그 열 이름이 낱말로 나오나 — 한글 열 이름도 낱말 경계로 보고, SQLite 처럼 대소문자를 안 가린다(``\\w`` 가 한글을 든다)."""
    return re.search(rf"(?<!\w){re.escape(column)}(?!\w)", sql, re.IGNORECASE) is not None


def unsplit(sql: str, splits: dict) -> dict:
    """SQL 이 짚은 원장마다 갈라 더해야 할 값 열을 가를 열 없이 더한 것 — 원장 → {값 열: 가를 열 목록}. ``splits`` 는 원장 → {값 열: 가를 열
    목록}(원장 정의의 ``split``)이다. 값을 더하는 SQL 에 그 값 열이 나오는데 가를 열이 하나도 안 나오면 싣는다 — 어느 절(WHERE · GROUP BY ·
    CASE)에 나왔나는 안 가린다. 원장 이름도 SQLite 처럼 대소문자를 안 가린다. 망 · 파일에 닿지 않는다."""
    if not AGGREGATE.search(sql):
        return {}
    named = {name.lower(): name for name in splits}
    out = {}
    for written in dict.fromkeys(NAME.findall(sql)):
        ledger = named.get(written.lower())
        if ledger is None or ledger in out:
            continue
        mixed = {value: by for value, by in splits[ledger].items() if _says(sql, value) and not any(_says(sql, c) for c in by)}
        if mixed:
            out[ledger] = mixed
    return out
