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
    month_range("202511", "202602")                   # 두 끝을 포함하는 달 목록
    unsplit("SELECT SUM(값필드값) FROM pl_center", {"pl_center": {"값필드값": ["값필드그룹1"]}})   # {"pl_center": {"값필드값": [...]}} — 안 가르고 더한 값 열

원장 하나는 표 하나다(이름은 원장 정의의 이름). 표의 열은 보고서가 낸 열 그대로에 ``_month``(``YYYYMM``)를 앞에 더한다. 달마다 받은 때와
바뀌었나를 묻는 두 값(줄 수 · 해시)은 ``_months`` 표가, 원장마다 가장 나중에 여러 달을 한 번에 받은 판의 달 수 · 걸린 초는 ``_paces`` 표가 든다. 한 달을 바꿔 끼우는 일은 한 거래다 — 도중에 죽어도 반쯤 바뀐 달이 안 남는다.
한 원장을 받는 손은 한 번에 하나다 — ``Ledger(path, ledger="pl_center")`` 가 그 원장의 잠금 파일을 OS 잠금으로 쥐고, 다른 손이 쥐었으면
``Busy``. 왜 원장마다 잠그나는 설계 글이 든다.
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import re
import sqlite3
import sys
import time
from datetime import date

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts"   # 형제 스킬 — 데이터 뿌리의 규칙을 내준다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))
from data_root import data_home  # noqa: E402

LEDGER_ENV = "BIM_LEDGER"   # 원장 파일의 자리를 바꾸는 환경값 — 검사가 임시 자리를 세운다
LEDGER_DIR = "bi-matrix"    # 원장 폴더 이름 — 데이터 뿌리 아래 · %LOCALAPPDATA% 아래가 같다. 데이터 뿌리가 있으면 원장과 곁 자리 넷이 그 아래로 모인다
LEDGER_FILE = "ledger.sqlite"
MONTHS = "_months"
PACES = "_paces"
PACE_MONTHS = 6           # 받는 시간을 적는 판의 달 수 끝 — 이보다 적게 받은 판은 보고서를 열고 열을 묻는 몫이 커 달 수로 못 늘려 잰다
LOCK_SUFFIX = ".lock"     # 원장 파일 곁의 원장마다의 잠금(``ledger.sqlite.<원장>.lock``) — 첫 바이트를 OS 잠금으로 쥔다. 손이 죽으면 OS 가 풀어 「받는 중」이 안 남는다
BUSY_WAIT = 600           # 다른 원장의 받기가 한 달을 바꿔 끼우는 동안 기다리는 초 — 큰 달 하나를 넣는 거래보다 넉넉히
SAFE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
TIMELESS = "000000"       # 기간 조건이 없는 원장(기준정보 · 원가기준)의 한 칸 — 받을 때마다 같은 표라 달마다 쌓지 않고 이 칸 하나를 바꿔 끼운다
MONTH_LITERAL = re.compile(r"'(\d{4})(\d{2})'")   # SQL 안의 달 값 — 「'202605'」
# SQL 이 _month 를 견준 자리 — 같다 · 크고 작다(값이 앞이어도) · BETWEEN · IN 의 달 값만 기간이다(다른 열의 6 자리 값 · 「<>」 · NOT 은
# 기간이 아니다). 달 값의 꼴은 MONTH_LITERAL 한 곳이다
_M, _OP, _COL = MONTH_LITERAL.pattern, r"(?:[<>]=?|==?)", r"""(?:\w+\.)?["`\[]?\b_month\b["`\]]?"""
MONTH_TERM = re.compile(rf"{_COL}\s*(?:{_OP}\s*{_M}|BETWEEN\s*{_M}\s*AND\s*{_M}|IN\s*\(\s*{_M}(?:\s*,\s*{_M})*\s*\))|{_M}\s*{_OP}\s*{_COL}",
                        re.IGNORECASE)
COMPARE = re.compile(_OP)   # MONTH_TERM 하나 안의 견줌 — 없으면 BETWEEN · IN 이다
NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
AGGREGATE = re.compile(r"\b(?:SUM|TOTAL|AVG)\s*\(", re.IGNORECASE)   # 값을 더하는 SQL — 줄만 고르는 SQL 은 섞여도 줄마다 제 열이 보인다


def ledger_path() -> pathlib.Path:
    """원장 파일의 자리 — ``BIM_LEDGER`` 가 이기고, 없으면 ``PAISETUP_DATA_ROOT`` 뿌리의 ``bi-matrix``, 그것도 없으면
    ``%LOCALAPPDATA%\\bi-matrix\\ledger.sqlite``. 사람이 더한 원장 정의도 이 곁에 산다."""
    if os.environ.get(LEDGER_ENV):
        return pathlib.Path(os.environ[LEDGER_ENV])
    local = pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home()) / LEDGER_DIR
    return data_home(LEDGER_DIR, local) / LEDGER_FILE


class BadLedger(Exception):
    """원장 이름이 꼴이 아니거나, 받아 둔 열과 새로 받은 열이 다르다."""


def quoted(name: str) -> str:
    """이름을 SQLite 이름 꼴로 — 겹따옴표로 감싸고 안의 겹따옴표는 둘로 쓴다."""
    return '"' + name.replace('"', '""') + '"'


def _named(ledger: str) -> str:
    """원장 이름이 표 이름으로 설 꼴인가 — 그 이름을 내고, 아니면 ``BadLedger``."""
    if not SAFE.match(ledger):
        raise BadLedger(f"원장 이름 {ledger!r} 는 영문 · 숫자 · 밑줄만 쓴다")
    return ledger


class Busy(Exception):
    """다른 손이 이 원장을 받고 있다 — 그 받기가 끝난 뒤 다시 부른다."""


def _lock(path: pathlib.Path, ledger: str):
    """잠금 파일의 첫 바이트를 쥔다 — 쥔 파일을 내고, 다른 손이 쥐었으면 ``Busy``."""
    f = open(path, "a+b")
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        f.close()
        raise Busy(f"다른 받기가 원장 {ledger} 을 받고 있다") from exc
    return f


class Ledger:
    """원장 파일 하나를 받는 쪽 — 쓰기 연결 하나를 든다. 읽기만 하는 쪽은 이것을 열지 않고 ``read_only`` 로 연다."""

    def __init__(self, path: pathlib.Path, ledger: str | None = None):
        self.path = pathlib.Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.held = _lock(self.path.with_name(f"{self.path.name}.{_named(ledger)}{LOCK_SUFFIX}"), ledger) if ledger is not None else None
        self.db = sqlite3.connect(self.path, timeout=BUSY_WAIT)
        self.db.execute(f"CREATE TABLE IF NOT EXISTS {MONTHS} (ledger TEXT, month TEXT, rows INTEGER, probe_n INTEGER, probe_h TEXT,"
                        " fetched_at REAL, PRIMARY KEY (ledger, month))")
        self.db.execute(f"CREATE TABLE IF NOT EXISTS {PACES} (ledger TEXT PRIMARY KEY, months INTEGER, seconds REAL, at REAL)")
        self.db.commit()

    def close(self) -> None:
        self.db.close()
        if self.held:
            self.held.close()      # 닫으면 OS 가 잠금을 푼다
            self.held = None

    def same_columns(self, ledger: str, wanted: list[str]) -> list[str]:
        """받아 둔 열이 보고서가 내는 ``wanted`` 와 같나 — 받아 둔 열을 내고(표가 없으면 빈 목록), 있는데 다르면 ``BadLedger``(보고서가
        바뀌었다 — 부르는 쪽이 원장을 새 이름으로 다시 짓게 한다)."""
        have = columns(self.db, ledger)
        if have and have != list(wanted):
            raise BadLedger(f"원장 {ledger} 의 열이 보고서가 내는 열과 다르다 — 보고서가 바뀌었다")
        return have

    def put(self, ledger: str, month: str, columns: list[str], types: list[str], rows: list, probe: tuple) -> None:
        """그 달을 통째로 바꿔 끼운다 — 지우고 넣고 달 기록을 고치는 일이 한 거래다. 표가 없으면 열에 맞춰 짓고, 있는데 열이 다르면
        ``same_columns`` 의 ``BadLedger``."""
        if not self.same_columns(_named(ledger), columns):
            cols = ", ".join(f"{quoted(c)} {'REAL' if t == 'num' else 'TEXT'}" for c, t in zip(columns, types))
            self.db.execute(f"CREATE TABLE {quoted(ledger)} (_month TEXT, {cols})")
            self.db.execute(f"CREATE INDEX {quoted(ledger + '_month')} ON {quoted(ledger)} (_month)")
        marks = ", ".join("?" * (len(columns) + 1))
        with self.db:
            self.db.execute(f"DELETE FROM {quoted(ledger)} WHERE _month = ?", (month,))
            self.db.executemany(f"INSERT INTO {quoted(ledger)} VALUES ({marks})", ([month, *r] for r in rows))
            self.db.execute(f"INSERT OR REPLACE INTO {MONTHS} VALUES (?, ?, ?, ?, ?, ?)",
                            (ledger, month, len(rows), probe[0], str(probe[1]), time.time()))

    def touch(self, ledger: str, month: str) -> None:
        """바뀌지 않았다고 확인한 달 — 받은 때만 지금으로 고친다(확정 판정은 받은 때로 한다)."""
        with self.db:
            self.db.execute(f"UPDATE {MONTHS} SET fetched_at = ? WHERE ledger = ? AND month = ?", (time.time(), ledger, month))

    def paced(self, ledger: str, months: int, seconds: float) -> None:
        """한 번에 받은 달 수와 걸린 초 — 그 원장의 앞 기록을 갈아 끼운다(서버 · 보고서가 바뀌면 가장 나중 판이 맞다)."""
        with self.db:
            self.db.execute(f"INSERT OR REPLACE INTO {PACES} VALUES (?, ?, ?, ?)", (ledger, months, seconds, time.time()))

    def month(self, ledger: str, month: str) -> dict | None:
        r = self.db.execute(f"SELECT rows, probe_n, probe_h, fetched_at FROM {MONTHS} WHERE ledger = ? AND month = ?", (ledger, month)).fetchone()
        return r and {"rows": r[0], "probe_n": r[1], "probe_h": r[2], "fetched_at": r[3]}



def columns(conn: sqlite3.Connection, ledger: str) -> list[str]:
    """받아 둔 표의 열(``_month`` 빼고) — 표가 없으면 빈 목록. 쓰기 · 읽기 전용 어느 연결로든 읽는다."""
    return [r[1] for r in conn.execute(f"PRAGMA table_info({quoted(ledger)})")][1:]


def text_columns(conn: sqlite3.Connection) -> set[str]:
    """원장 파일의 어느 원장에서든 글(TEXT)인 열의 이름 — 다른 원장과 잇는 코드 열은 수처럼 보여도 글로 넣어야 값 꼴이 맞는다."""
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'") if r[0] not in (MONTHS, PACES)]
    return {r[1] for n in names for r in conn.execute(f"PRAGMA table_info({quoted(n)})") if r[1] != "_month" and r[2] == "TEXT"}


def pace(conn: sqlite3.Connection, ledger: str) -> tuple[int, float] | None:
    """그 원장을 가장 나중에 여러 달 한 번에 받은 판의 (달 수, 초) — 잰 판이 없으면 None."""
    return conn.execute(f"SELECT months, seconds FROM {PACES} WHERE ledger = ?", (ledger,)).fetchone()


def months(conn: sqlite3.Connection, ledger: str | None = None) -> list[dict]:
    """받아 둔 달 — 원장 · 달 차례로. 원장을 안 주면 전부."""
    sql = f"SELECT ledger, month, rows, fetched_at FROM {MONTHS}" + (" WHERE ledger = ?" if ledger else "") + " ORDER BY ledger, month"
    return [{"ledger": a, "month": b, "rows": c, "fetched_at": d} for a, b, c, d in conn.execute(sql, (ledger,) if ledger else ())]


@contextlib.contextmanager
def read_only(path: pathlib.Path):
    """원장 파일의 읽기 전용 연결 — 원장을 바꾸는 문은 SQLite 가 거절한다(``sqlite3.Error``). 블록을 나가면 닫는다."""
    ro = sqlite3.connect(f"file:{pathlib.Path(path).as_posix()}?mode=ro", uri=True)
    try:
        yield ro
    finally:
        ro.close()


def query(path: pathlib.Path, sql: str) -> tuple[list[str], list]:
    """원장 파일에 읽기 전용 연결로 SELECT 하나."""
    with read_only(path) as ro:
        cur = ro.execute(sql)
        return [d[0] for d in cur.description or []], cur.fetchall()


def month_range(first: str, last: str) -> list[str]:
    """``YYYYMM`` 두 끝을 포함하는 달 목록."""
    y, m, out = int(first[:4]), int(first[4:]), []
    while f"{y:04d}{m:02d}" <= last:
        out.append(f"{y:04d}{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def asked_period(sql: str) -> tuple[str | None, str | None]:
    """SQL 이 ``_month`` 를 견준 달 값(``MONTH_TERM``)이 막은 기간의 (처음, 끝) — 막지 않은 쪽은 None 이다. 같다 · BETWEEN · IN 은 두 쪽을
    다 막고, 크고 작다는 값이 앞이어도(「'202510' <= _month」) 그 방향 한쪽만 막는다 — 등호 없는 견줌은 그 달을 빼고 한 달 안쪽이다."""
    lows, highs = [], []
    for term in MONTH_TERM.finditer(sql):
        text = term.group(0)
        months = [f"{y}{m}" for y, m in MONTH_LITERAL.findall(text) if 1 <= int(m) <= 12]
        if not months:
            continue
        op = COMPARE.search(text)
        if op is None or op.group(0).startswith("="):
            lows.append(min(months))
            highs.append(max(months))
            continue
        inward = 0 if op.group(0).endswith("=") else 1
        if (op.group(0)[0] == ">") != text.startswith("'"):
            lows.append(shift(months[0], inward))
        else:
            highs.append(shift(months[0], -inward))
    return (min(lows) if lows else None, max(highs) if highs else None)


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


def _spans(path: pathlib.Path, sql: str) -> dict[str, tuple[list[str], set]]:
    """SQL 이 짚은 원장마다 (그 기간의 달 차례, 받아 둔 달) — 기간은 SQL 이 막은 처음 ~ 끝(``asked_period``)이고, 막지 않은 쪽은 그 원장에 받아 둔
    처음 · 끝 달이다. 기간 없는 원장(``TIMELESS`` 한 칸)과 받은 달이 없는 원장은 안 싣는다."""
    low, high = asked_period(sql)
    got: dict[str, set] = {}
    with read_only(path) as ro:
        for ledger, month in ro.execute(f"SELECT ledger, month FROM {MONTHS}"):
            got.setdefault(ledger, set()).add(month)
    out = {}
    for ledger in dict.fromkeys(NAME.findall(sql)):
        have = got.get(ledger, set()) - {TIMELESS}
        if have:
            out[ledger] = (month_range(low or min(have), high or max(have)), have)
    return out


def coverage(path: pathlib.Path, sql: str) -> dict:
    """SQL 이 짚은 원장마다 그 기간의 (안 받은 달, 받아 둔 달) — 원장 → (안 받은 달 목록, 받아 둔 달 목록). 기간은 ``_spans`` 가 든다.
    안 받은 달은 원장에 줄이 없어 합에서 조용히 빠진다 — 부르는 쪽이 사람에게 말하거나 받게 한다."""
    return {ledger: ([m for m in months if m not in have], [m for m in months if m in have])
            for ledger, (months, have) in _spans(path, sql).items()}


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
