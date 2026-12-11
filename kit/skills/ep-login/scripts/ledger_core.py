"""원장 바탕 — 받은 표를 이 PC 의 SQLite 한 파일에 기간 칸(달 · 날) 단위로 쌓는 손들이 함께 쓰는 조각: 원장 이름의 꼴 · 원장마다의 잠금 ·
읽기 전용 연결 · SELECT 하나 · 받아 둔 열 · SQL 이 짚은 기간과 그 기간의 안 받은 칸 · 큰 받기를 보내기 전에 멈추는 말. 망에 닿지 않는다.

부르는 꼴::

    MONTH = Period("_month", re.compile(r"'(\\d{6})'"), valid, shift, span, "_months", "month", prefix)   # 기간 칸의 꼴은 부르는 쪽이 든다
    held = hold(path.with_name(f"{path.name}.{named('pl_center')}.lock"), "pl_center")   # 다른 손이 쥐었으면 Busy
    with read_only(path) as ro:
        columns(ro, "pl_center")                       # 받아 둔 열(기간 칸 열 빼고)
    cols, rows = query(path, "SELECT … FROM pl_center WHERE _month >= '202601'")
    asked_period("SELECT … WHERE _month >= '202601'", MONTH)    # ('202601', None) — SQL 이 기간 열을 견줘 막은 (처음, 끝)
    coverage(path, sql, MONTH, until="202612")         # {"pl_center": (["202603"], ["202601", "202602"])} — 짚은 원장마다 (안 받은 칸, 받아 둔 칸)
    too_long("12 칸", 420.0, False, long)              # 「받지 않았다 — … 사용자에게 묻고 …」 · 보낼 일이면 None — --long 이면 확인 창(big_fetch)
    big_fetch("읽기 40 번 · 60 날", long)               # 큰 받기의 문 — --long 이 없으면 물을 말, 있으면 확인 창에서 「예」일 때만 None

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


# ── 받기 앞 멈춤 ─────────────────────────────────────────────────────────
# 운영 서버는 여럿이 함께 쓴다 — 큰 받기는 보내기 전에 멈추고, 사람이 받자고 하면 같은 명령에 --long 을 붙여 배경으로 띄운다. --long 은 멈춤을
# 풀지 않는다 — 사용자의 화면에 확인 창을 띄우고, 사람이 「예」를 눌러야 보낸다(big_fetch)
LONG_SECONDS = 60          # 받기 어림이 이만큼을 넘으면 받기 전에 어림과 다음 걸음을 답한다 — 셸 기본 시한(2 분)에 잘리기 전에
ASK_SECONDS = 300          # 받기 어림이 이만큼을 넘으면 받기 전에 사용자에게 묻는다
BACKGROUND = ("같은 명령에 --long 을 붙여 배경으로 띄우고(셸 시한을 그만큼 길게 줘도 된다) 끝 알림을 기다린다 — 도중에 멎어도 받은 칸은 원장에"
              " 남아 같은 명령이 남은 칸부터 잇는다")
LONG_AGAIN = BACKGROUND + ". 큰 받기라 사용자의 화면에 확인 창이 뜨고 사용자가 「예」를 눌러야 보낸다"
ASK_PURPOSE = "받기 전에 사용자에게 그것을 말하고, 무엇을 보려는지와 그 목적에 드는 기간을 묻는다"
NARROW = "기간을 줄이자고 하면 --from · --to 를 좁혀 다시 부른다"
ABOUT = "약 {value} {unit}"
UNIT_SECONDS = {"초": 1, "분": 60}
MINUTES_FROM = 120         # 이만큼 초부터 분으로 말한다


def spoken_seconds(seconds: float) -> str:
    """걸리는 시간을 사람의 말로 — 「약 21 초」 · ``MINUTES_FROM`` 초부터는 「약 3 분」."""
    unit = "초" if seconds < MINUTES_FROM else "분"
    return ABOUT.format(value=f"{seconds / UNIT_SECONDS[unit]:.0f}", unit=unit)


def held_back(why: str, ask: bool = True, narrow: bool = True) -> str:
    """받지 않은 받기의 「다음」 — ``why`` 는 무엇이 커서 멈췄나(어림 · 읽기 수 · 날 수). ``ask`` 면 받기 전에 사용자에게 묻고, 아니면 말만 하고
    ``--long`` 으로 띄운다(셸 시한에만 걸린 받기). ``narrow`` 는 그 명령에 좁힐 기간(--from · --to)이 있나다."""
    if not ask:
        return f"받지 않았다 — {why}. 사용자에게 그것을 말하고 {BACKGROUND}"
    return f"받지 않았다 — {why}. {ASK_PURPOSE}. 그 기간을 다 받자고 하면 {LONG_AGAIN}" + (f". {NARROW}" if narrow else "")


def big_fetch(why: str, long: bool, narrow: bool = True) -> str | None:
    """큰 받기의 문 — ``--long`` 이 없으면 보내지 않고 사용자에게 물을 말(``held_back``), 있으면 사용자의 화면에 확인 창을 띄워 「예」면 None(보낸다),
    아니면 ``REFUSED``. ``why`` 는 무엇이 커서 멈췄나다 — 확인 창에도 그대로 실린다."""
    if not long:
        return held_back(why, narrow=narrow)
    return None if confirm(f"받을 것: {why}.") else REFUSED


CONFIRM_TITLE = "사내 서버 받기 확인"
CONFIRM_YES = 6            # 창이 「예」에 내는 값(MessageBoxW 와 같다)
CONFIRM_SECONDS = 600      # 확인 창이 사람의 답을 기다리는 끝 — 지나면 「아니오」다. 받기가 원장 잠금을 쥔 채 묻는다
CONFIRM_FLAGS = 0x4 | 0x20 | 0x40000 | 0x10000   # 예 · 아니오 | 물음표 | 맨 위 | 앞에 띄운다
REFUSED = ("받지 않았다 — 사용자가 확인 창에서 「아니오」를 눌렀거나, 창이 답 없이 닫혔거나, 창을 띄울 수 없었다(사람이 없는 실행). 다음: 다시 부르지 않는다. 사용자에게 무엇을"
           " 보려는지와 그 목적에 드는 기간을 묻고, 기간을 좁혀 부르거나 받아 둔 원장으로 답한다")


def confirm(what: str) -> bool:
    """사용자의 화면에 예 · 아니오 창을 띄워 큰 받기를 보낼지 묻는다 — 「예」면 참. 창을 못 띄우면(Windows 밖 · 사람이 없는 세션)이나
    ``CONFIRM_SECONDS`` 안에 답이 없으면 거짓. 창은 모델이 누를 수 없다 — 이 받기를 보낼지는 사람이 정한다."""
    try:
        import ctypes
        box = ctypes.windll.user32.MessageBoxTimeoutW     # 문서에 없지만 user32 가 오래 내준 이름 — 시한이 지나면 32000 을 낸다
    except (ImportError, AttributeError, OSError):
        return False
    text = (f"{what}\n\n운영 서버는 회사 사람들이 함께 씁니다. 이 받기가 정말 필요하고 기간이 목적에 맞을 때만 「예」를 누르세요."
            "\n「아니오」를 누르면 아무것도 보내지 않습니다.")
    return box(None, text, CONFIRM_TITLE, CONFIRM_FLAGS, 0, CONFIRM_SECONDS * 1000) == CONFIRM_YES


def too_long(amount: str, seconds: float | None, unpaced_over: bool, long: bool = False) -> str | None:
    """받기 어림(``seconds`` — 잰 판이 없으면 None)으로 가른 받기 앞 멈춤의 「다음」 — ``ASK_SECONDS`` 를 넘으면 큰 받기의 문(``big_fetch``)을
    지나고, ``LONG_SECONDS`` 를 넘으면 셸 시한을 알린다(``long`` 이면 안 알린다). 잰 판이 없으면 부르는 쪽이 센 양이 한도를 넘었을 때
    (``unpaced_over``)만 문을 지난다. 보낼 일이면 None. ``amount`` 는 받을 양의 말(「12 칸」)이다."""
    if seconds is None:
        return big_fetch(f"이 원장은 받는 시간을 잰 판이 없는데 받을 양이 {amount}에 이른다", long) if unpaced_over else None
    if seconds > ASK_SECONDS:
        return big_fetch(f"받을 {amount}의 어림이 {spoken_seconds(seconds)} 걸린다", long)
    if long:
        return None
    if seconds > LONG_SECONDS:
        return held_back(f"받을 {amount}의 어림이 {spoken_seconds(seconds)} 걸려 셸 기본 시한에 잘린다", ask=False)
    return None
