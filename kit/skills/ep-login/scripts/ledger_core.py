"""회사 숫자(SAP · MES · 품질)를 이 PC 에 쌓아 두고 다시 묻는 바탕이다 — 물은 기간에 안 받은 달 · 날을 가려내기, 같은 원장을 둘이 함께 못 받게 잠그기, 큰 받기를 보내기 전에 멈추고 묻는 시간의 문턱과 그 말이 여기 있고, 무엇을 어떻게
받나는 그 숫자의 스킬이 정한다. 망에 닿지 않는다.

부르는 꼴::

    MONTH = Period("_month", re.compile(r"'(\\d{6})'"), valid, shift, span, "_months", "month", prefix)   # 기간 칸의 꼴은 부르는 쪽이 든다
    held = hold(path, "pl_center")                     # 원장 파일 곁 <파일>.pl_center.lock 을 쥔다 — 다른 손이 쥐었으면 Busy
    class Ledger(Writer): DDL = ("CREATE TABLE IF NOT EXISTS _months (…)",)   # 쓰기 연결 · 잠금 · 기록표 — 부르는 쪽의 원장이 물려받는다
    with read_only(path) as ro:
        columns(ro, "pl_center")                       # 받아 둔 열(기간 칸 열 빼고)
        records(ro, MONTH, "pl_center")                # [{"ledger", "month", "rows", "fetched_at"}, …] — 받아 둔 칸의 기록
    cols, rows = query(path, "SELECT … FROM pl_center WHERE _month >= '202601'")
    asked_period("SELECT … WHERE _month >= '202601'", MONTH)    # ('202601', None) — SQL 이 기간 열을 견줘 막은 (처음, 끝)
    coverage(path, sql, MONTH, until="202612")         # {"pl_center": (["202603"], ["202601", "202602"])} — 짚은 원장마다 (안 받은 칸, 받아 둔 칸)
    too_long("12 칸", 420.0, "", long)                 # 「받지 않았다 — … 사용자에게 … 묻는다 …」 · 보낼 일이면 None — --long 이면 보내되 MOST_SECONDS 를 넘으면 안 보낸다
    big_fetch("읽기 40 번 · 60 날", long)               # 큰 받기의 문 — --long 이 없으면 물을 말, 있으면 None(보낸다)

원장 하나는 표 하나이고 첫 열이 기간 칸 열(``Period.column``)이다. 칸마다 받은 기록은 ``Period.record`` 표의 (ledger, ``Period.key``) 줄이 든다.
쓰기(바꿔 끼우기 · 기록의 꼴)는 기간 칸마다 드는 것이 달라 부르는 쪽의 ``Ledger``(``Writer`` 를 물려받는다)가 든다.
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import re
import sqlite3
import urllib.parse
from typing import Callable, NamedTuple

SAFE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")     # 원장 이름 — 밑줄로 시작하는 이름은 기록표(_months · _days) 자리라 안 받는다
NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
QUOTED = re.compile(r"'(?:[^']|'')*'")
OPERATOR = r"(?:[<>]=?|==?)"
SELECT = re.compile(r"\bSELECT\b", re.IGNORECASE)
PLAIN = re.compile(r"\bFROM\s+([^,()]+?)\s+WHERE\s+(.*)$", re.IGNORECASE | re.DOTALL)   # 표 하나와 WHERE — 이은 표 · 부질의는 안 맞는다
UNSAFE = re.compile(r"--|/\*|\b(?:JOIN|CASE|UNION|INTERSECT|EXCEPT)\b", re.IGNORECASE)   # 주석 · 이은 표 · 갈래가 든 SQL 은 WHERE 의 짜임을 글로 안 가른다
AFTER_WHERE = re.compile(r"\b(?:GROUP|ORDER|HAVING|LIMIT|WINDOW)\b|;", re.IGNORECASE)
MARKED = re.compile(r"\x00(\d+)\x00")   # 견준 자리를 갈아 둔 표 — 몇째 자리인가
COMPARE = re.compile(OPERATOR)   # 기간 견줌 하나 안의 견줌 — 없으면 BETWEEN · IN 이다
LOCK_SUFFIX = ".lock"     # 원장 파일 곁의 원장마다의 잠금 — ``<파일>.<원장>.lock``
BUSY_WAIT = 600           # 쓰기 연결이 다른 원장의 받기가 한 칸을 바꿔 끼우는 동안 기다리는 초 — 큰 칸 하나를 넣는 거래보다 넉넉히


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
    """원장 파일(``path``) 곁 그 원장의 잠금 파일(``<파일>.<원장>.lock``)의 첫 바이트를 OS 잠금으로 쥔다 — 쥔 파일을 내고(닫으면 풀린다),
    다른 손이 쥐었으면 ``Busy`` · 원장 이름이 꼴이 아니면 ``BadLedger``. 손이 죽으면 OS 가 풀어 「받는 중」이 안 남는다."""
    f = open(path.with_name(f"{path.name}.{named(ledger)}{LOCK_SUFFIX}"), "a+b")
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


class Writer:
    """원장 파일 하나를 받는 쪽의 바탕 — 쓰기 연결 하나(``db``)와, ``ledger`` 를 주면 그 원장의 잠금(``hold``)을 든다. 폴더 · 파일이 없으면
    짓고 물려받는 쪽의 기록표 문(``DDL``)을 돌린다. 읽기만 하는 쪽은 이것을 열지 않고 ``read_only`` 로 연다."""
    DDL: tuple[str, ...] = ()

    def __init__(self, path: pathlib.Path, ledger: str | None = None):
        self.path = pathlib.Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.held = hold(self.path, ledger) if ledger is not None else None
        self.db = sqlite3.connect(self.path, timeout=BUSY_WAIT)
        for statement in self.DDL:
            self.db.execute(statement)
        self.db.commit()

    def close(self) -> None:
        self.db.close()
        if self.held:
            self.held.close()      # 닫으면 OS 가 잠금을 푼다
            self.held = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@contextlib.contextmanager
def read_only(path: pathlib.Path):
    """원장 파일의 읽기 전용 연결 — 원장을 바꾸는 문과 다른 파일을 짓는 문(``VACUUM INTO`` · ``ATTACH``)은 SQLite 가 거절한다(``sqlite3.Error``). 블록을 나가면 닫는다. 연결의 주소는 URI 라 폴더
    이름의 「#」 · 「%」 · 「?」 를 싸서 준다."""
    ro = sqlite3.connect(f"file:{urllib.parse.quote(pathlib.Path(path).as_posix(), safe='/:')}?mode=ro", uri=True)
    ro.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)      # ``mode=ro`` 는 이 파일만 지킨다 — 붙이는 문은 새 파일을 짓는다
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


def records(conn: sqlite3.Connection, period: Period, ledger: str | None = None) -> list[dict]:
    """받아 둔 칸의 기록 — {ledger, ``period.key``, rows, fetched_at} 를 원장 · 칸 차례로. 원장을 안 주면 전부. 원장 파일에 기록표
    (``period.record``)가 아직 없으면 빈 목록."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (period.record,)).fetchone():
        return []
    sql = f"SELECT ledger, {period.key}, rows, fetched_at FROM {period.record}" + (" WHERE ledger = ?" if ledger else "") + f" ORDER BY ledger, {period.key}"
    return [{"ledger": a, period.key: b, "rows": c, "fetched_at": d} for a, b, c, d in conn.execute(sql, (ledger,) if ledger else ())]


def _terms(period: Period) -> re.Pattern:
    """SQL 이 기간 열을 견준 자리 — 같다 · 크고 작다(값이 앞이어도) · BETWEEN · IN 의 값만 기간이다(다른 열의 같은 꼴 값 · 「<>」 · NOT 은
    기간이 아니다)."""
    v, col = period.literal.pattern, rf"""(?:\w+\.)?["`\[]?\b{re.escape(period.column)}\b["`\]]?"""
    return re.compile(rf"{col}\s*(?:{OPERATOR}\s*{v}|BETWEEN\s*{v}\s*AND\s*{v}|IN\s*\(\s*{v}(?:\s*,\s*{v})*\s*\)|LIKE\s*'(\d+)%')"
                      rf"|{v}\s*{OPERATOR}\s*{col}", re.IGNORECASE)


def _asked(sql: str, period: Period) -> list[tuple[str | None, str | None, list[str] | None]]:
    """SQL 이 기간 열을 견준 자리마다 막은 (처음, 끝, 짚은 칸들) — 막지 않은 쪽은 None 이다. 같다 · BETWEEN · IN 은 두 쪽을 다 막고, 크고 작다는
    값이 앞이어도(「'202510' <= _month」) 그 방향 한쪽만 막는다 — 등호 없는 견줌은 그 칸을 빼고 한 칸 안쪽이다. LIKE 의 앞 글자는 그 글자가
    덮는 처음 ~ 끝을 막는다. 짚은 칸들은 같다 · IN 에만 있다."""
    out: list[tuple[str | None, str | None, list[str] | None]] = []
    for term in _terms(period).finditer(sql):
        text = term.group(0)
        like = re.search(r"LIKE\s*'(\d+)%'", text, re.IGNORECASE)
        if like:
            if (span := period.prefix(like.group(1))) is not None:
                out.append((*span, None))
            continue
        values = [v for v in period.literal.findall(text) if period.valid(v)]
        if not values:
            continue
        op = COMPARE.search(text)
        if op is None or op.group(0).startswith("="):
            between = op is None and re.search(r"\bBETWEEN\b", text, re.IGNORECASE)
            out.append((min(values), max(values), None if between else values))
            continue
        inward = 0 if op.group(0).endswith("=") else 1
        if (op.group(0)[0] == ">") != text.startswith("'"):
            out.append((period.shift(values[0], inward), None, None))
        else:
            out.append((None, period.shift(values[0], -inward), None))
    return out


def asked_period(sql: str, period: Period) -> tuple[str | None, str | None]:
    """SQL 이 기간 열을 견준 값이 막은 기간의 (처음, 끝) — 막지 않은 쪽은 None 이다(견준 자리마다의 막음은 ``_asked``)."""
    asked = _asked(sql, period)
    return min((a for a, _, _ in asked if a is not None), default=None), max((b for _, b, _ in asked if b is not None), default=None)


def _split(text: str, word: str) -> list[str]:
    """괄호 밖의 ``word``(AND · OR)로 가른 조각."""
    parts, depth, start = [], 0, 0
    for m in re.finditer(rf"[()]|\b{word}\b", text, re.IGNORECASE):
        if m.group(0) in "()":
            depth += 1 if m.group(0) == "(" else -1
        elif depth == 0:
            parts.append(text[start:m.start()])
            start = m.end()
    return [*parts, text[start:]]


def _bound(text: str, cells: list[set | None]) -> set | None:
    """WHERE 의 조건 하나가 줄을 가두는 칸 — 못 가두면 None. OR 은 두 쪽을 다 가둘 때만 그 칸을 모은 것이고, AND 는 가두는 쪽들이 함께 드는
    칸이다. 견준 자리 하나만 든 조각이 바탕이라, NOT 이 붙었거나 다른 셈에 든 견줌은 가두지 않는 것으로 읽는다."""
    if len(any_of := _split(text, "OR")) > 1:
        got = [_bound(part, cells) for part in any_of]
        return None if None in got else set().union(*got)
    if len(all_of := _split(text, "AND")) > 1:
        got = [b for part in all_of if (b := _bound(part, cells)) is not None]
        return set.intersection(*got) if got else None
    text = text.strip()
    if text.startswith("(") and text.endswith(")"):
        return _bound(text[1:-1], cells)
    one = MARKED.fullmatch(text)
    return cells[int(one.group(1))] if one else None


def _picked(sql: str, period: Period) -> list[str] | None:
    """SQL 이 짚은 칸 — 표 하나를 읽는 SELECT 하나의 WHERE 가 줄을 두 쪽 다 막은 견줌(같다 · IN · BETWEEN · LIKE)의 칸 안에 가두면 그 칸들이라,
    띄엄띄엄 고른 사이의 칸은 안 든다. 가두는지 글로 못 가르면(크고 작다만 있다 · NOT · 다른 조건과의 OR · CASE · 부질의 · 이은 표) None —
    처음 ~ 끝(``asked_period``)으로 센다. 넓게 세면 안 받은 칸을 한 번 더 말할 뿐이지만 좁게 세면 덜 찬 합을 찬 것으로 낸다."""
    cells: list[set | None] = []

    def mark(term: re.Match) -> str:
        asked = _asked(term.group(0), period)
        a, b, picks = asked[0] if asked else (None, None, None)
        cells.append(None if a is None or b is None else set(period.span(a, b) if picks is None else picks))
        return f"\x00{len(cells) - 1}\x00"

    text = re.sub(r'"[^"]*"', '""', QUOTED.sub("''", _terms(period).sub(mark, sql)))
    plain = PLAIN.search(text)
    if not plain or UNSAFE.search(text) or len(SELECT.findall(text)) != 1:
        return None
    got = _bound(AFTER_WHERE.split(plain.group(2))[0], cells)
    return None if got is None else sorted(got)


def coverage(path: pathlib.Path, sql: str, period: Period, skip: frozenset = frozenset(), until: str | None = None) -> dict:
    """SQL 이 짚은 원장마다 그 기간의 (안 받은 칸, 받아 둔 칸) — 원장 → (안 받은 칸 목록, 받아 둔 칸 목록). 기간은 SQL 이 막은 처음 ~
    끝(``asked_period`` — WHERE 가 줄을 짚은 칸 안에 가두면 그 칸만 · ``_picked``)이고, 막지 않은 처음은 그 원장에 받아 둔 처음 칸, 막지 않은 끝은 ``until``(없으면 받아 둔 끝 칸)이다. ``until`` 뒤의
    칸은 아직 받을 수 없어 안 센다. 받은 칸이 없는 원장과 ``skip`` 칸(기간 없는 원장의 한 칸)은 안 싣는다. 안 받은 칸은 원장에 줄이 없어
    합에서 조용히 빠진다 — 부르는 쪽이 사람에게 말하거나 받게 한다. 원장 이름은 SQLite 처럼 대소문자를 안 가리고, 답의 열쇠는 받아 둔 이름이다."""
    low, high = asked_period(sql, period)
    picked = _picked(sql, period)
    got: dict[str, set] = {}
    with read_only(path) as ro:
        for r in records(ro, period):
            got.setdefault(r["ledger"], set()).add(r[period.key])
    out = {}
    known = {ledger.lower(): ledger for ledger in got}
    for name in dict.fromkeys(n.lower() for n in NAME.findall(QUOTED.sub("''", sql))):   # 따옴표 안의 글(「ledger = 'product'」)은 원장을 짚지 않는다
        ledger = known.get(name, name)
        have = got.get(ledger, set()) - skip
        if have:
            end = min(high or until or max(have), until) if until else (high or max(have))
            span = period.span(low or min(have), end) if picked is None else [c for c in picked if until is None or c <= until]
            out[ledger] = ([c for c in span if c not in have], [c for c in span if c in have])
    return out


# ── 받기 앞 멈춤 ─────────────────────────────────────────────────────────
# 분석계(BI-Matrix — 운영이 아닌 읽기 사본이지만 여럿이 함께 쓴다)의 받기는 기간이 아니라 걸리는 시간의 어림으로 가른다 — 원장마다 한 달의
# 무게가 수십 배 달라, 기간으로 막으면 가벼운 원장까지 막힌다. 묻는 때는 받기 앞 한 번뿐이라, 사람이 답하고 자리를 비워도 --long 받기는 끝까지
# 돈다. 운영 서버(MES · 품질관리)의 받기는 제 끝(request_limit.Turn)이 막아 이 문을 안 지난다
LONG_SECONDS = 60          # 받기 어림이 이만큼을 넘으면 받기 전에 어림과 다음 걸음을 답한다 — 셸 기본 시한(2 분)에 잘리기 전에
ASK_SECONDS = 300          # 받기 어림이 이만큼을 넘으면 받기 전에 사용자에게 묻는다
MOST_SECONDS = 1200        # 받기 어림이 이만큼을 넘으면 한 번에 안 보낸다 — --long 으로도 넘지 못한다
BACKGROUND = ("같은 명령에 --long 을 붙여 배경으로 띄우고(셸 시한을 그만큼 길게 줘도 된다) 끝 알림을 기다린다 — 도중에 멎어도 받은 칸은 원장에"
              " 남아 같은 명령이 남은 칸부터 잇는다")
ASK_PURPOSE = ("받기 전에 사용자에게 걸리는 시간을 말하고 받을지 한 번 묻는다 — 기간을 물음에 댔어도(「5 년치 받아 줘」) 이 시간은 모르고 한 말이다."
               " 이 시간을 듣고 받자고 했으면 다시 묻지 않는다. 기간을 안 댔으면 무엇을 보려는지와 그 목적에 드는 기간도 묻는다")
NARROW = "기간을 줄이자고 하면 --from · --to 를 좁혀 다시 부른다"
ABOUT = "약 {value} {unit}"
UNIT_SECONDS = {"초": 1, "분": 60}
MINUTES_FROM = 120         # 이만큼 초부터 분으로 말한다


def spoken_seconds(seconds: float) -> str:
    """걸리는 시간을 사람의 말로 — 「약 21 초」 · ``MINUTES_FROM`` 초부터는 「약 3 분」."""
    unit = "초" if seconds < MINUTES_FROM else "분"
    return ABOUT.format(value=f"{seconds / UNIT_SECONDS[unit]:.0f}", unit=unit)


BEYOND = ("받지 않았다 — {why}. 여럿이 함께 쓰는 서버라 한 번에 {most}을 넘는 받기는 --long 으로도 안 보낸다. 다음: {lighter}없으면 사용자에게 걸리는 시간을 말하고 기간을 얼마로 줄일지 묻는다. 기간을 쪼개 스스로 잇달아 받지"
          " 않는다 — 앞 받기가 끝난 뒤 나머지를 받을지는 사용자가 정한다")
UNPACED = ("받지 않았다 — 이 원장은 받는 시간을 잰 판이 없는데 받을 양이 {amount}에 이른다. 어림이 없는 큰 받기는 --long 으로도 안 보낸다. 다음:"
           " 자료가 있는 요즘 몇 달(`{first}`)만 먼저 배경으로 받는다 — 걸린 시간이 원장에 적혀, 그 뒤 전체 기간을 부르면 그 어림으로 가른다")
LIGHTER = "같은 물음을 드는 더 가벼운 원장이 있나부터 본다. "
COVERS_NOTE = ("SQL 이 기간의 처음이나 끝을 안 막아 이 답은 covers 의 기간만 센 것이다 — 사용자가 물은 기간이 그보다 넓으면 빠진 기간을 받거나,"
               " 그 기간이 빠진 답이라고 말한다")


def partial(total: int, shown: int, rest: str) -> str:
    """고른 줄을 일부만 실은 답의 말 — ``rest`` 는 나머지를 보는 길이다."""
    return f"{total} 줄 가운데 {shown} 줄째까지만 실었다 — 실린 줄만으로 그래프 · 합계를 내지 않는다. {rest}"


def held_back(why: str, ask: bool = True, narrow: bool = True) -> str:
    """받지 않은 받기의 「다음」 — ``why`` 는 무엇이 커서 멈췄나(어림 · 읽기 수 · 날 수). ``ask`` 면 받기 전에 사용자에게 묻고, 아니면 말만 하고
    ``--long`` 으로 띄운다(셸 시한에만 걸린 받기). ``narrow`` 는 그 명령에 좁힐 기간(--from · --to)이 있나다."""
    if not ask:
        return f"받지 않았다 — {why}. 사용자에게 그것을 말하고 {BACKGROUND}"
    return f"받지 않았다 — {why}. {ASK_PURPOSE}. 그 기간을 다 받자고 하면 {BACKGROUND}" + (f". {NARROW}" if narrow else "")


def big_fetch(why: str, long: bool, narrow: bool = True) -> str | None:
    """큰 받기의 문 — ``--long`` 이 없으면 보내지 않고 사용자에게 물을 말(``held_back``), 있으면 None(보낸다). ``why`` 는 무엇이 커서 멈췄나다."""
    return None if long else held_back(why, narrow=narrow)


def too_long(amount: str, seconds: float | None, pace_first: str, long: bool = False, *, whole: bool = False,
             lighter: str = LIGHTER) -> str | None:
    """받기 어림(``seconds`` — 잰 판이 없으면 None)으로 가른 받기 앞 멈춤의 「다음」 — ``MOST_SECONDS`` 를 넘으면 ``long`` 이어도 안 보내고
    (더 줄일 수 없는 받기 ``whole`` 은 묻기만 한다 — 막으면 그 원장은 영영 못 받는다 · ``lighter`` 는 가벼운 원장을 대는 말),
    ``ASK_SECONDS`` 를 넘으면 큰 받기의 문(``big_fetch``)을 지나고, ``LONG_SECONDS`` 를 넘으면 셸 시한을 알린다(``long`` 이면 안 알린다). 잰 판이
    없는 받기는 부르는 쪽이 센 양이 한도를 넘었을 때만 멈춘다 — 그때 먼저 받아 시간을 잴 명령(``pace_first``)을 주고, 아니면 빈 글을
    준다. 보낼 일이면 None. ``amount`` 는 받을 양의 말(「12 칸」)이다."""
    if seconds is None:
        return UNPACED.format(amount=amount, first=pace_first) if pace_first else None
    if seconds > MOST_SECONDS and not whole:
        return BEYOND.format(lighter=lighter, why=f"받을 {amount}의 어림이 {spoken_seconds(seconds)} 걸린다", most=spoken_seconds(MOST_SECONDS))
    if seconds > ASK_SECONDS:
        return big_fetch(f"받을 {amount}의 어림이 {spoken_seconds(seconds)} 걸린다", long)
    if long:
        return None
    if seconds > LONG_SECONDS:
        return held_back(f"받을 {amount}의 어림이 {spoken_seconds(seconds)} 걸려 셸 기본 시한에 잘린다", ask=False)
    return None
