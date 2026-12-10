"""원장 바탕 — 받은 표를 이 PC 의 SQLite 한 파일에 기간 칸(달 · 날) 단위로 쌓는 손들이 함께 쓰는 조각: 원장 이름의 꼴 · 원장마다의 잠금 ·
읽기 전용 연결 · SELECT 하나 · 받아 둔 열 · SQL 이 짚은 기간과 그 기간의 안 받은 칸. 망에 닿지 않는다.

부르는 꼴::

    MONTH = Period("_month", re.compile(r"'(\\d{6})'"), valid, shift, span, "_months", "month", prefix)   # 기간 칸의 꼴은 부르는 쪽이 든다
    held = hold(path.with_name(f"{path.name}.{named('pl_center')}.lock"), "pl_center")   # 다른 손이 쥐었으면 Busy
    with read_only(path) as ro:
        columns(ro, "pl_center")                       # 받아 둔 열(기간 칸 열 빼고)
    cols, rows = query(path, "SELECT … FROM pl_center WHERE _month >= '202601'")
    asked_period("SELECT … WHERE _month >= '202601'", MONTH)    # ('202601', None) — SQL 이 기간 열을 견줘 막은 (처음, 끝)
    coverage(path, sql, MONTH, until="202612")         # {"pl_center": (["202603"], ["202601", "202602"])} — 짚은 원장마다 (안 받은 칸, 받아 둔 칸)

원장 하나는 표 하나이고 첫 열이 기간 칸 열(``Period.column``)이다. 칸마다 받은 기록은 ``Period.record`` 표의 (ledger, ``Period.key``) 줄이 든다.
쓰기(바꿔 끼우기 · 기록의 꼴)는 기간 칸마다 드는 것이 달라 부르는 쪽의 ``Ledger`` 가 든다.
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import re
import sqlite3
from typing import Callable, NamedTuple

SAFE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")     # 원장 이름 — 밑줄로 시작하는 이름은 기록표(_months · _days) 자리라 안 받는다
NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
QUOTED = re.compile(r"'(?:[^']|'')*'")
OPERATOR = r"(?:[<>]=?|==?)"
COMPARE = re.compile(OPERATOR)   # 기간 견줌 하나 안의 견줌 — 없으면 BETWEEN · IN 이다


class BadLedger(Exception):
    """원장 이름이 꼴이 아니거나, 받아 둔 열과 새로 받은 열이 다르다."""


class Busy(Exception):
    """다른 손이 이 원장을 받고 있다 — 그 받기가 끝난 뒤 다시 부른다."""


class Period(NamedTuple):
    """기간 칸 하나의 꼴 — 원장 열 이름 · SQL 의 값 꼴(잡는 묶음 하나) · 값이 그 칸인가 · ``by`` 칸 옮기기 · 두 끝을 포함하는 칸 목록 ·
    받은 기록표와 그 칸 열 · LIKE 의 앞 글자(「'202612%'」 의 202612)가 덮는 (처음, 끝) 칸 — 칸이 아닌 앞 글자면 None."""
    column: str
    literal: re.Pattern
    valid: Callable[[str], bool]
    shift: Callable[[str, int], str]
    span: Callable[[str, str], list]
    record: str
    key: str
    prefix: Callable[[str], tuple[str, str] | None]


def quoted(name: str) -> str:
    """이름을 SQLite 이름 꼴로 — 겹따옴표로 감싸고 안의 겹따옴표는 둘로 쓴다."""
    return '"' + name.replace('"', '""') + '"'


def named(ledger: str) -> str:
    """원장 이름이 표 이름으로 설 꼴인가 — 그 이름을 내고, 아니면 ``BadLedger``."""
    if not SAFE.match(ledger):
        raise BadLedger(f"원장 이름 {ledger!r} 는 영문 · 숫자 · 밑줄만 쓰고 영문으로 시작한다")
    return ledger


def hold(path: pathlib.Path, ledger: str):
    """잠금 파일의 첫 바이트를 OS 잠금으로 쥔다 — 쥔 파일을 내고(닫으면 풀린다), 다른 손이 쥐었으면 ``Busy``. 손이 죽으면 OS 가 풀어
    「받는 중」이 안 남는다."""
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


@contextlib.contextmanager
def read_only(path: pathlib.Path):
    """원장 파일의 읽기 전용 연결 — 원장을 바꾸는 문은 SQLite 가 거절한다(``sqlite3.Error``). 블록을 나가면 닫는다."""
    ro = sqlite3.connect(f"file:{pathlib.Path(path).as_posix()}?mode=ro", uri=True)
    try:
        yield ro
    finally:
        ro.close()


def query(path: pathlib.Path, sql: str) -> tuple[list[str], list]:
    """원장 파일에 읽기 전용 연결로 SELECT 하나 — (열 이름, 줄 목록)."""
    with read_only(path) as ro:
        cur = ro.execute(sql)
        return [d[0] for d in cur.description or []], cur.fetchall()


def columns(conn: sqlite3.Connection, ledger: str) -> list[str]:
    """받아 둔 표의 열(첫 열인 기간 칸 열 빼고) — 표가 없으면 빈 목록. 쓰기 · 읽기 전용 어느 연결로든 읽는다."""
    return [r[1] for r in conn.execute(f"PRAGMA table_info({quoted(ledger)})")][1:]


def _terms(period: Period) -> re.Pattern:
    """SQL 이 기간 열을 견준 자리 — 같다 · 크고 작다(값이 앞이어도) · BETWEEN · IN 의 값만 기간이다(다른 열의 같은 꼴 값 · 「<>」 · NOT 은
    기간이 아니다)."""
    v, col = period.literal.pattern, rf"""(?:\w+\.)?["`\[]?\b{re.escape(period.column)}\b["`\]]?"""
    return re.compile(rf"{col}\s*(?:{OPERATOR}\s*{v}|BETWEEN\s*{v}\s*AND\s*{v}|IN\s*\(\s*{v}(?:\s*,\s*{v})*\s*\)|LIKE\s*'(\d+)%')"
                      rf"|{v}\s*{OPERATOR}\s*{col}", re.IGNORECASE)


def asked_period(sql: str, period: Period) -> tuple[str | None, str | None]:
    """SQL 이 기간 열을 견준 값이 막은 기간의 (처음, 끝) — 막지 않은 쪽은 None 이다. 같다 · BETWEEN · IN 은 두 쪽을 다 막고, 크고 작다는
    값이 앞이어도(「'202510' <= _month」) 그 방향 한쪽만 막는다 — 등호 없는 견줌은 그 칸을 빼고 한 칸 안쪽이다. LIKE 의 앞 글자는 그 글자가
    덮는 처음 ~ 끝을 막는다."""
    lows, highs = [], []
    for term in _terms(period).finditer(sql):
        text = term.group(0)
        like = re.search(r"LIKE\s*'(\d+)%'", text, re.IGNORECASE)
        if like:
            if (span := period.prefix(like.group(1))) is not None:
                lows.append(span[0])
                highs.append(span[1])
            continue
        values = [v for v in period.literal.findall(text) if period.valid(v)]
        if not values:
            continue
        op = COMPARE.search(text)
        if op is None or op.group(0).startswith("="):
            lows.append(min(values))
            highs.append(max(values))
            continue
        inward = 0 if op.group(0).endswith("=") else 1
        if (op.group(0)[0] == ">") != text.startswith("'"):
            lows.append(period.shift(values[0], inward))
        else:
            highs.append(period.shift(values[0], -inward))
    return (min(lows) if lows else None, max(highs) if highs else None)


def coverage(path: pathlib.Path, sql: str, period: Period, skip: frozenset = frozenset(), until: str | None = None) -> dict:
    """SQL 이 짚은 원장마다 그 기간의 (안 받은 칸, 받아 둔 칸) — 원장 → (안 받은 칸 목록, 받아 둔 칸 목록). 기간은 SQL 이 막은 처음 ~
    끝(``asked_period``)이고, 막지 않은 처음은 그 원장에 받아 둔 처음 칸, 막지 않은 끝은 ``until``(없으면 받아 둔 끝 칸)이다. ``until`` 뒤의
    칸은 아직 받을 수 없어 안 센다. 받은 칸이 없는 원장과 ``skip`` 칸(기간 없는 원장의 한 칸)은 안 싣는다. 안 받은 칸은 원장에 줄이 없어
    합에서 조용히 빠진다 — 부르는 쪽이 사람에게 말하거나 받게 한다."""
    low, high = asked_period(sql, period)
    got: dict[str, set] = {}
    with read_only(path) as ro:
        if ro.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (period.record,)).fetchone():
            for ledger, kept in ro.execute(f"SELECT ledger, {period.key} FROM {period.record}"):
                got.setdefault(ledger, set()).add(kept)
    out = {}
    for ledger in dict.fromkeys(NAME.findall(QUOTED.sub("''", sql))):   # 따옴표 안의 글(「ledger = 'product'」)은 원장을 짚지 않는다
        have = got.get(ledger, set()) - skip
        if have:
            end = min(high or until or max(have), until) if until else (high or max(have))
            span = period.span(low or min(have), end)
            out[ledger] = ([c for c in span if c not in have], [c for c in span if c in have])
    return out
