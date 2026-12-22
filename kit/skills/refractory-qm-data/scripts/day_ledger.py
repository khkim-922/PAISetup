"""날 원장 — 화면 서비스로 받은 표를 이 PC 의 SQLite 한 파일에 날 단위로 쌓는다. 품질관리(``qm.sqlite``)와 MES(``mes.sqlite`` — 형제 스킬 refractory-mes-data)가 같은
꼴로 쓴다. 망에 닿지 않는다.

부르는 꼴::

    path = ledger_path("qm.sqlite", "QM_LEDGER")       # 데이터 뿌리(D) 아래, 없으면 %LOCALAPPDATA%(C) 아래 — 환경값이 이긴다
    db = Ledger(path, "firing")                        # 파일이 없으면 만든다 · 그 원장의 잠금을 쥔다
    db.put("firing", "20261203", columns, types, rows) # 그 날을 통째로 바꿔 끼운다(줄이 없는 날도 「받았다」로 남는다)
    db.put_span("firing", "20261201", "20261203", columns, types, rows)   # 묶음의 줄을 _day 로 갈라 날마다 put
    why, row = db.claim("품질관리 원장 소성", "firing", 3, 31)   # 받기 앞 끝 — 넘으면 (까닭, None), 아니면 (None, 창 기록의 줄)
    db.settle(row, 2, 20)                              # 그 줄을 실제로 보낸 요청 · 받은 날로 고친다(도중에 멈춘 판)
    span({"FROM": "20261101", "TO": "20261130"})       # 조건 값이 덮는 날 수 — 30(전체 기간 · 여러 달도 센다)
    plan = runs(to_fetch(first, last, today, have, again=7), chunk=31)   # 받을 날(안 받은 날 · 다시 받을 날)을 묶음으로
    rows, stray = seat(rows, day, first, last)        # 날 열의 규칙(day_as · check_chunk · seat) — 두 손이 같은 규칙으로 줄을 날에 앉힌다
    db.view("lot_trace", {"firing": "SELECT … FROM firing", …})   # 받아 둔 원장의 갈래만 이은 뷰
    with read_only(path) as ro:
        days(ro, "firing"); columns(ro, "firing")      # 받아 둔 날 목록 · 받아 둔 열
    cols, rows = query(path, "SELECT … FROM firing WHERE _day BETWEEN '20261201' AND '20261209'")   # 표가 아직 없는 원장(unseen)은 빈 표로
    missing, filling = marks(path, sql, {"firing": 7}, "20261210")   # 짚은 기간의 안 받은 날 · 받았지만 그 뒤 붙은 검사를 아직 안 받은 날

원장 하나는 표 하나다(이름은 원장 정의의 이름). 표의 열은 서버가 낸 열 그대로에 ``_day``(``YYYYMMDD``)를 앞에 더한다. 날마다 받은 때와
줄 수는 ``_days`` 표가, 받기마다 서버로 보낸 요청 수 · 받은 날 수는 ``_requests`` 표가 든다(창의 끝을 센다 — 원장 파일 하나가 운영
서버 하나다). 한 날을 바꿔 끼우는 일은 한 거래다 — 도중에 죽어도 반쯤 바뀐 날이 안 남는다. 한 원장을 받는 손은 한 번에
하나다 — 같은 날을 둘이 바꿔 끼우면 뒤엣것이 앞엣것을 지운다. 잠금 · 쓰기 · 읽기 전용 연결 · 기간 판정은 원장 바탕(ep-login 의 ``ledger_core``)이 든다.
"""

from __future__ import annotations

import os
import pathlib
import re
import sqlite3
import sys
import time
import tomllib
from datetime import date, timedelta

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts"   # 형제 스킬 — 데이터 뿌리의 규칙을 내준다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))
from data_root import data_home  # noqa: E402
import ledger_core  # noqa: E402
from ledger_core import BadLedger, Busy, columns, named, quoted, read_only  # noqa: E402,F401 — 부르는 쪽이 day_ledger 에서 찾는 이름

DATA_DIR = "refractory-mes"       # 데이터 뿌리 아래 두 손(품질관리 · MES)의 폴더 — 원장(``home``)과 MES 손의 보낸 쓰기 열쇠(``mes.sent_path``)가 쓴다. 이미 깔린 원장이 사는 이름이라 품질관리도 이 이름이다. 뿌리가 없을 때의 자리는 둘이 다르다

DAYS = "_days"
SENT = "_requests"
# 받기의 끝 — 운영 서버(MES · 품질관리)는 공장 사람들이 함께 쓰고, 사람이 화면에서 못 하는 연속 조회는 서버를 막는다. 한 판은 하루씩 받는 원장의
# 한 달치까지이고 넘는 길은 없다. 한 원장을 잇달아 나눠 받는 길은 창(WINDOW)의 날 끝이, 서버에 몰아 보내는 길은 창의 요청 끝이 막는다. 그보다
# 긴 기간은 사람이 화면에서 직접 받거나 전산실에 요청한다
MAX_READS = 31            # 받기 한 판이 서버로 보내는 요청 수의 끝
MAX_DAYS = 31             # 받기 한 판이 받는 날 수의 끝 — 한 요청의 날 수(chunk)도 이 안이다
WINDOW = 900              # 창 — 지난 15 분
WINDOW_READS = 40         # 창 안에 한 서버로 보내는 요청 수의 끝(원장을 가리지 않는다) — 한 판(MAX_READS)에 기준 · 현황 조회 몇 개가 더 든다
WINDOW_DAYS = 40          # 창 안에 한 원장(call 이면 한 서비스)에서 받는 날 수의 끝 — 한 원장은 창마다 한 달치다(snapshot 은 하루)
GUIDE = ("이 손은 운영 서버에 한 판의 끝을 넘겨 보내지 않고, 나눠 잇달아 받지도 않는다. 다음: 사용자에게 그것을 말하고 무엇을 보려는지 묻는다 — 끝 "
         "안의 기간으로 되면 --from · --to 를 좁혀 다시 부르고, 그보다 긴 기간이 꼭 필요하면 그 화면에서 직접 내려받거나 전산실에 자료를 요청하라고 안내한다")
BEYOND = "받지 않았다 — {what}: 요청 {reads} 번 · {days}로 한 판의 끝(요청 {most_reads} 번 · {most_days} 날)을 넘는다. " + GUIDE
WINDOW_FULL = ("받지 않았다 — 지난 15 분에 이 서버로 요청 {spent} 번 · 이 원장에서 {spent_days} 날을 받아, 이번 {reads} 번 · {days} 날을 더하면 "
               "15 분의 끝(서버에 요청 {most} 번 · 원장마다 {most_days} 날)을 넘는다. 다음: 사용자에게 그것을 말한다 — 약 {wait} 분 뒤에야 보낼 수 있다. "
               "기다렸다가 스스로 이어 받지 않는다(사용자가 그때 다시 시키면 받는다)")
SPAN_DAY = re.compile(r"((?:19|20)\d{2})[-./]?(\d{2})[-./]?(\d{2})(?:[ T]?\d{2}:?\d{2}(?::?\d{2})?(?:\.?\d{3})?)?")   # 조건 값 가운데 날 — 「20261201」 · 「2026/12/01」 · 뒤에 시각이 붙은 꼴
SPAN_MONTH = re.compile(r"((?:19|20)\d{2})[-./]?(0[1-9]|1[0-2])")   # 조건 값 가운데 달 — 「202612」 · 「2026-12」
MONTH_NAME = re.compile(r"ym|month|date|dt(?:_|$)|from|_d?to(?:_|$)", re.I)   # 달을 싣는 조건의 이름(P_YYYYMM · v_dFrom · v_dTo) — 여섯 자리 값은 자재 · 사람 번호일 수도 있어 이름으로 가린다
SPAN_OPEN = re.compile(r"0{8}|9{8}|(?:0001|[89]999)[-./]?\d{2}[-./]?\d{2}")   # 화면이 「처음부터」 · 「끝까지」로 넣는 값 — 「00000000」 · 「00010101」 · 「89991231」 · 「99991231」
RANGE_END = re.compile(r"_(?:from|fr|fm|to|star|end)\w*(?:day|date|ymd|ym|dt|abgi)|(?:day|date|ymd|ym|dt)_(?:from|to|s|e)$|_d?(?:from|to)$", re.I)   # 시작일 · 종료일 조건의 이름(P_FROM_DT · P_WK_DT_S · P_FRNABGI · v_dTo) — 규격 범위(P_SELUNITWGTFROM)는 아니다
WHOLE = (date.max - date.min).days + 1   # 전체 기간으로 묻는 요청의 날 수(span)
WHOLE_WORDS = "전체 기간(시작일 · 종료일이 비었거나 「처음부터」 · 「끝까지」인 값이다 — 두 칸에 한 달 안의 날을 넣는다)"
DAY_LITERAL = re.compile(r"'((?:19|20)\d{6})'")   # SQL 의 날 값 — 해를 19 · 20 으로 열어 의뢰번호 같은 8 자리 수를 날로 안 읽는다
DAY_FORMAT = "%Y%m%d"
NUMERIC = ("int", "float", "bigdecimal", "decimal")   # XPlatform 열 꼴 가운데 수 — 원장 표의 REAL 열 · 품질관리의 값 열. 나머지(string · date · datetime · blob)는 글로 넣는다


def home() -> pathlib.Path:
    """원장의 PC 자리(품질관리 · MES 가 함께 쓴다) — 데이터 뿌리(``PAISETUP_DATA_ROOT`` — 사내 PC 는 D 드라이브)의 ``refractory-mes``, 뿌리가 없으면
    ``%LOCALAPPDATA%\\refractory-mes``."""
    return data_home(DATA_DIR, pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home()) / DATA_DIR)


def read_definitions(path: pathlib.Path, part: str) -> dict:
    """원장 정의 파일(TOML)의 한 갈래 — 못 읽으면 ``BadLedger``."""
    try:
        with pathlib.Path(path).open("rb") as f:
            return tomllib.load(f).get(part, {})
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:   # UTF-8 아닌 저장(메모장의 ANSI)도 정의가 틀린 것이다
        raise BadLedger(f"원장 정의 {pathlib.Path(path).name} 를 못 읽었다: {exc}") from exc


def ledger_path(file: str, env: str) -> pathlib.Path:
    """원장 파일의 자리 — 환경값 ``env``(검사가 임시 자리를 세운다)가 이기고, 없으면 ``home()`` 아래 ``file``. 곁에 원장마다의 잠금 파일이 선다."""
    if os.environ.get(env):
        return pathlib.Path(os.environ[env])
    return home() / file


def day_range(first: str, last: str) -> list[str]:
    """``YYYYMMDD`` 두 끝을 포함하는 날 목록."""
    d, end, out = parse_day(first), parse_day(last), []
    while d <= end:
        out.append(d.strftime(DAY_FORMAT))
        d += timedelta(days=1)
    return out


def parse_day(day: str) -> date:
    """``YYYYMMDD`` 나 ``YYYY-MM-DD`` → date — 꼴이 아니면 ValueError."""
    return date(int(day[:4]), int(day[4:6]), int(day[6:8])) if re.fullmatch(r"\d{8}", day) else date.fromisoformat(day)


def to_fetch(first: str, last: str, today: str, have: set, again: int) -> list[str]:
    """기간 안에서 받을 날 — 안 받은 날과, 오늘부터 거슬러 ``again`` 날 안의 날(뒤늦게 붙는 줄을 다시 받는다). 오늘 뒤의 날은 뺀다."""
    since = (parse_day(today) - timedelta(days=again)).strftime(DAY_FORMAT)
    return [d for d in day_range(first, min(last, today)) if d not in have or d > since]


def runs(days: list[str], chunk: int) -> list[tuple[str, str]]:
    """받을 날을 이어진 날끼리 ``chunk`` 날까지 묶은 (처음, 끝) 목록 — 이미 받은 날을 사이에 두고 건너뛴다."""
    out: list[list[str]] = []
    for d in days:
        last = out[-1] if out else None
        nxt = last and (parse_day(last[-1]) + timedelta(days=1)).strftime(DAY_FORMAT)
        if last and d == nxt and len(last) < chunk:
            last.append(d)
        else:
            out.append([d])
    return [(r[0], r[-1]) for r in out]


# ── 날 열의 규칙 — MES · 품질관리가 같은 규칙으로 날을 보내고 줄을 날에 앉힌다 ──
DAY_VALUE = re.compile(r"^\s*(?:((?:19|20)\d{2})[-./]?(\d{2})[-./]?(\d{2})|(\d{2})[-./]?(\d{2})[-./]?(\d{2})(?!\d))")
# 「2026-12-03 09:46」 · 「20261203」 · 「20261201165735000」(datetime 열 — 시각이 바로 붙는다) · 「26-12-01」(선별) · 「2026.12.03」.
# 네 자리 해는 19 · 20 으로 열고, 두 자리 해는 뒤에 숫자가 이으면 날이 아니다(「261201077」은 의뢰번호)


def day_of(value: str) -> str:
    """날 열의 값 → ``YYYYMMDD`` — 두 자리 해는 2000 년대다. 날로 안 읽히면 빈 글자."""
    m = DAY_VALUE.match(value or "")
    if not m:
        return ""
    if m.group(1):
        return m.group(1) + m.group(2) + m.group(3)
    return "20" + m.group(4) + m.group(5) + m.group(6)


DAY_FORMATS = {"yyyymmdd": "%Y%m%d", "yyyy-mm-dd": "%Y-%m-%d"}   # 화면이 날짜 칸에 넣는 꼴 — 원장 정의의 dates.format


def day_as(day: str, spec: dict) -> str:
    """``YYYYMMDD`` → 화면이 날짜 칸에 넣는 꼴(원장 정의의 ``dates.format`` — 없으면 ``yyyymmdd``)."""
    return parse_day(day).strftime(DAY_FORMATS[spec.get("dates", {}).get("format", "yyyymmdd")])


def check_chunk(name: str, spec: dict) -> None:
    """원장 정의의 ``chunk``(한 요청의 날 수)는 1 ~ ``MAX_DAYS`` 날이고, 날 열(``dates.column``)이 없으면 줄을 날로 못 갈라 하루씩(1)이다 —
    틀리면 ``BadLedger``."""
    if not spec.get("dates", {}).get("column") and spec.get("chunk", 1) != 1:
        raise BadLedger(f"원장 {name} 은 날 열이 없어 chunk = 1 이어야 한다")
    if type(chunk := spec.get("chunk", 1)) is not int or not 1 <= chunk <= MAX_DAYS:
        raise BadLedger(f"원장 {name} 의 chunk 는 1 ~ {MAX_DAYS} 날이다")


def seat(rows, day, first: str, last: str) -> tuple[list[dict], list[dict]]:
    """줄을 날에 앉힌다 — ``day(줄)``(날 열의 값 · 근무일 · 요청한 날)이 ``first`` ~ ``last`` 안이면 ``_day`` 를 달아 앉히고, 기간 밖이거나
    날로 안 읽힌(빈 글자) 줄은 stray 로 따로 낸다 — 원장에 안 넣는다(다음 판에 같은 날이 지워지지 않는다). (앉힌 줄, stray)."""
    seated, stray = [], []
    for row in rows:
        d = day(row)
        if d and first <= d <= last:
            seated.append({**row, "_day": d})
        else:
            stray.append(row)
    return seated, stray


# ── 원장 파일 — 날을 통째로 바꿔 끼우고, 받은 날을 읽고, 고른 기간의 빈 날 · 덜 찬 날을 센다 ──
class Ledger(ledger_core.Writer):
    """원장 파일 하나를 받는 쪽 — 쓰기 연결 하나와 그 원장의 잠금을 든다(``Ledger(path, 원장)`` — ``ledger_core.Writer``). 읽기만 하는 쪽은
    이것을 열지 않고 ``read_only`` 로 연다."""
    DDL = (f"CREATE TABLE IF NOT EXISTS {DAYS} (ledger TEXT, day TEXT, rows INTEGER, fetched_at REAL, PRIMARY KEY (ledger, day))",
           f"CREATE TABLE IF NOT EXISTS {SENT} (at REAL, key TEXT, reads INTEGER, days INTEGER)")

    def put(self, ledger: str, day: str, cols: list[str], types: list[str], rows: list[dict]) -> None:
        """그 날을 통째로 바꿔 끼운다 — 지우고 넣고 날 기록을 고치는 일이 한 거래다. 표가 없으면 열에 맞춰 짓고(수 꼴 열은 REAL), 받아 둔 열과
        다르면 ``BadLedger``(서버가 열을 바꿨다 — 부르는 쪽이 사람에게 말하고 원장을 다시 짓게 한다). 줄은 {열: 값} 이고 없는 열은 NULL 이다.
        열도 줄도 없으면(읽기를 하나도 안 보낸 날 — 열쇠가 없는 날) 「받았다 · 0 줄」만 남긴다."""
        if not cols and not rows:
            with self.db:
                self.db.execute(f"INSERT OR REPLACE INTO {DAYS} VALUES (?, ?, 0, ?)", (named(ledger), day, time.time()))
            return
        have = columns(self.db, named(ledger))
        if have and have != list(cols):
            raise BadLedger(f"원장 {ledger} 의 열이 서버가 낸 열과 다르다 — 화면 서비스가 바뀌었다(받아 둔 {len(have)} 열 · 받은 {len(cols)} 열)")
        if not have:
            spec = ", ".join(f"{quoted(c)} {'REAL' if t.lower() in NUMERIC else 'TEXT'}" for c, t in zip(cols, types))
            self.db.execute(f"CREATE TABLE {quoted(ledger)} (_day TEXT, {spec})")
            self.db.execute(f"CREATE INDEX {quoted(ledger + '_day')} ON {quoted(ledger)} (_day)")
        marks = ", ".join("?" * (len(cols) + 1))
        with self.db:
            self.db.execute(f"DELETE FROM {quoted(ledger)} WHERE _day = ?", (day,))
            self.db.executemany(f"INSERT INTO {quoted(ledger)} VALUES ({marks})", ([day, *(r.get(c) for c in cols)] for r in rows))
            self.db.execute(f"INSERT OR REPLACE INTO {DAYS} VALUES (?, ?, ?, ?)", (ledger, day, len(rows), time.time()))

    def put_span(self, ledger: str, first: str, last: str, cols: list[str], types: list[str], rows: list[dict]) -> None:
        """한 묶음(``first`` ~ ``last``)의 줄을 줄의 ``_day`` 로 갈라 날마다 ``put`` 한다 — 줄이 없는 날도 「받았다 · 0 줄」로 바꿔 끼운다."""
        by_day: dict[str, list] = {d: [] for d in day_range(first, last)}
        for row in rows:
            by_day[row["_day"]].append(row)
        for day, got in by_day.items():
            self.put(ledger, day, cols, types, got)

    def claim(self, what: str, key: str, reads: int, days: int) -> tuple[str | None, int | None]:
        """받기 앞 끝 — 이 판이 보낼 요청 ``reads`` 번 · 받을 날 ``days`` 가 한 판의 끝(``MAX_READS`` · ``MAX_DAYS``)을 넘거나, 창(``WINDOW``)
        안에 이 서버로 보낸 요청에 더해 ``WINDOW_READS`` 를, 같은 ``key``(원장 이름 · call 이면 서비스)에서 받은 날에 더해 ``WINDOW_DAYS`` 를 넘으면
        (보내지 않을 까닭 — 사람에게 전할 다음 말, None) 이다. 아니면 그 수를 창 기록(``_requests``)에 먼저 남기고 (None, 그 줄)이다 — 판이
        끝나거나 멈추면 부르는 쪽이 그 줄을 실제 수로 고친다(``settle``). 보낼 것이 없으면 (None, None). 둘이 함께 불러도 한쪽만 끝을 지나게
        기록과 판정이 한 거래다. ``what`` 은 사람에게 댈 원장 · 요청의 이름이다."""
        if reads > MAX_READS or days > MAX_DAYS:
            return BEYOND.format(what=what, reads=reads, days=f"{days} 날" if days < WHOLE else WHOLE_WORDS, most_reads=MAX_READS, most_days=MAX_DAYS), None
        if reads <= 0:
            return None, None
        self.db.execute("BEGIN IMMEDIATE")
        try:
            now = time.time()
            recent = self.db.execute(f"SELECT at, reads, CASE WHEN key = ? THEN days ELSE 0 END FROM {SENT} WHERE at > ? ORDER BY at",
                                     (key, now - WINDOW)).fetchall()
            spent, spent_days = sum(r[1] for r in recent), sum(r[2] for r in recent)
            why, row = None, None
            if spent + reads > WINDOW_READS or spent_days + days > WINDOW_DAYS:
                why = WINDOW_FULL.format(spent=spent, spent_days=spent_days, reads=reads, days=days, most=WINDOW_READS, most_days=WINDOW_DAYS,
                                         wait=_minutes_until(recent, spent + reads - WINDOW_READS, spent_days + days - WINDOW_DAYS, now))
            else:
                row = self.db.execute(f"INSERT INTO {SENT} VALUES (?, ?, ?, ?)", (now, key, reads, days)).lastrowid
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return why, row

    def settle(self, row: int | None, reads: int, days: int) -> None:
        """``claim`` 이 남긴 창 기록의 줄을 실제로 보낸 요청 · 받은 날로 고친다 — 도중에 멈춘 판이 안 보낸 몫으로 창을 막지 않게, 열쇠마다
        읽는 원장이 미리 못 센 본 읽기까지 들게. ``row`` 가 None 이면(보낼 것이 없던 판) 아무것도 안 한다."""
        if row is not None:
            with self.db:
                self.db.execute(f"UPDATE {SENT} SET reads = ?, days = ? WHERE rowid = ?", (reads, days, row))

    def view(self, name: str, selects: dict[str, str]) -> None:
        """뷰 ``name`` 을 ``view_sql`` 로 다시 짓는다 — 받아 둔 원장이 하나도 없으면 뷰를 지우기만 한다."""
        sql = view_sql(self.db, name, selects)
        with self.db:
            self.db.execute(f"DROP VIEW IF EXISTS {quoted(named(name))}")
            if sql:
                self.db.execute(sql)


def _minutes_until(recent: list, over: int, over_days: int, now: float) -> int:
    """창 기록(``recent`` — 오래된 차례의 (때, 요청 수, 이 원장의 날 수))에서 넘친 ``over`` 번 · ``over_days`` 날이 창 밖으로 빠지기까지의 분 —
    올림."""
    gone = gone_days = 0
    for at, n, d in recent:
        gone, gone_days = gone + n, gone_days + d
        if gone >= over and gone_days >= over_days:
            return max(1, -(-int(at + WINDOW - now) // 60))
    return WINDOW // 60


def span(params: dict) -> int:
    """요청 조건 값이 덮는 날 수 — 날(``SPAN_DAY``)은 처음 ~ 끝을 포함하고, 달(``SPAN_MONTH`` — 이름이 ``MONTH_NAME`` 인 조건만)은 첫 달의 1 일 ~ 끝
    달의 말일이며, 둘 가운데 큰 쪽이다. 열린 끝(``SPAN_OPEN``)이 다른 날 · 열린 끝과 함께 들거나 시작일 ·
    종료일(``RANGE_END``)이 비었으면 전체 기간(``WHOLE``)이다. 날도 달도 없으면 하루다(그 요청이
    지금 모습 하나를 낸다). 아예 안 실은 날 조건은 못 센다 — 그 화면이 받는 조건을 여기서는 모른다."""
    values = {str(v).strip() for v in params.values()}
    days = {d for v in values if (m := SPAN_DAY.fullmatch(v)) and (d := _date(*m.groups()))}
    months = {(int(m[1]), int(m[2])) for k, v in params.items() if MONTH_NAME.search(k) and (m := SPAN_MONTH.fullmatch(str(v).strip()))}
    opened = {v for v in values if SPAN_OPEN.fullmatch(v)}
    blank = any(RANGE_END.search(k) and not str(v).strip(" %") for k, v in params.items())
    if blank or (opened and len(opened) + len(days) > 1):
        return WHOLE
    most = (max(days) - min(days)).days + 1 if days else 1
    if months:
        (y, m), (y2, m2) = min(months), max(months)
        most = max(most, (date(y2 + m2 // 12, m2 % 12 + 1, 1) - date(y, m, 1)).days)
    return most


def view_sql(conn: sqlite3.Connection, name: str, selects: dict[str, str]) -> str:
    """뷰 ``name`` 을 짓는 글 — 받아 둔 원장의 ``selects``(원장 → 그 원장 하나를 읽는 SELECT)를 UNION ALL 로 잇는다. 표가 없는 원장의
    갈래는 뺀다(없는 표를 짚은 뷰는 고를 때 깨진다) · 하나도 없으면 빈 글. 파일에 선 뷰가 이 글과 다르면 낡았다(``sqlite_master`` 가 든 글)."""
    have = [ledger for ledger in selects if columns(conn, ledger)]
    return f"CREATE VIEW {quoted(name)} AS " + "\nUNION ALL ".join(selects[ledger] for ledger in have) if have else ""


def query(path: pathlib.Path, sql: str) -> tuple[list[str], list]:
    """원장 파일에 읽기 전용 연결로 SELECT 하나 — (열 이름, 줄 목록). 표가 아직 없는 원장(``unseen``)은 ``_day`` 하나만 든 빈 표로 본다 —
    그 원장을 고르면 「표가 없다」 대신 0 줄이다."""
    with read_only(path) as ro:
        for ledger in unseen(ro):
            ro.execute(f"CREATE TEMP TABLE {quoted(ledger)} (_day TEXT)")   # 이 연결에만 서는 빈 표 — 원장 파일은 안 바뀐다
        cur = ro.execute(sql)
        return [d[0] for d in cur.description or []], cur.fetchall()


def unseen(conn: sqlite3.Connection, sql: str | None = None) -> list[str]:
    """받은 날은 있는데 표가 아직 없는 원장 — 받은 날이 다 0 줄이다(``put`` 이 열도 줄도 없는 날은 「받았다 · 0 줄」로만 남긴다). ``sql`` 을
    주면 그 SQL 이 짚은 원장만이다(따옴표 안의 글은 안 짚는다 — ``ledger_core.coverage`` 와 같은 규칙)."""
    tables = {name for (name,) in conn.execute("SELECT name FROM sqlite_master")}
    picked = set(ledger_core.NAME.findall(ledger_core.QUOTED.sub("''", sql))) if sql is not None else None
    return [ledger for ledger in dict.fromkeys(r["ledger"] for r in days(conn)) if ledger not in tables and (picked is None or ledger in picked)]


def days(conn: sqlite3.Connection, ledger: str | None = None) -> list[dict]:
    """받아 둔 날 — {ledger, day, rows, fetched_at} 를 원장 · 날 차례로. 원장을 안 주면 전부(``ledger_core.records``)."""
    return ledger_core.records(conn, DAY, ledger)


def _date(year: str, month: str, day: str) -> date | None:
    """해 · 달 · 날 글자 → date — 없는 날이면 None."""
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def _is_day(text: str) -> bool:
    try:
        parse_day(text)
        return True
    except ValueError:
        return False


def _shift(day: str, by: int) -> str:
    return (parse_day(day) + timedelta(days=by)).strftime(DAY_FORMAT)


def _prefix(text: str) -> tuple[str, str] | None:
    """LIKE 의 앞 글자가 덮는 (처음, 끝) 날 — 해(「2026」) · 달(「202612」) · 날(「20261203」)만 칸이다."""
    try:
        if len(text) == 4:
            return f"{text}0101", f"{text}1231"
        if len(text) == 6:
            first = parse_day(f"{text}01")
            return first.strftime(DAY_FORMAT), _shift((first + timedelta(days=32)).replace(day=1).strftime(DAY_FORMAT), -1)
        return (text, text) if len(text) == 8 and _is_day(text) else None
    except ValueError:
        return None


DAY = ledger_core.Period("_day", DAY_LITERAL, _is_day, _shift, day_range, DAYS, "day", _prefix)   # 원장의 기간 칸 — 날


def marks(path: pathlib.Path, sql: str, again: dict[str, int], today: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """SQL 이 짚은 원장마다 그 기간의 (안 받은 날, 덜 찬 날) — 둘 다 원장 → 날 목록이고 빈 원장은 안 싣는다. 기간은 SQL 이 ``_day`` 를 견줘
    막은 처음 ~ 끝이고 막지 않은 끝은 오늘이다 — 오늘 뒤의 날은 받을 수 없어 안 센다(``ledger_core.coverage``). 덜 찬 날은 받아 둔 날 가운데
    받은 때가 그 날부터 ``again[원장]`` 날이 차기 전인 날이다 — 그 뒤에 붙은 검사를 아직 안 받았다. 안 받은 날은 셈에서 조용히 빠지고 덜 찬
    날은 셈이 아직 는다 — 부르는 쪽이 사람에게 말하거나 받게 한다."""
    covered = ledger_core.coverage(path, sql, DAY, until=today)
    missing = {ledger: gone for ledger, (gone, _) in covered.items() if gone}
    filling: dict[str, list[str]] = {}
    with read_only(path) as ro:
        fetched = {(r["ledger"], r["day"]): r["fetched_at"] for r in days(ro)}
    for ledger, (_, kept) in covered.items():
        late = again.get(ledger, 0)
        open_ = [d for d in kept if late and fetched[(ledger, d)] < _closes(d, late)]
        if open_:
            filling[ledger] = open_
    return missing, filling


def _closes(day: str, late: int) -> float:
    """그 날의 검사가 다 붙는 때(초) — 그 날부터 ``late`` 날 뒤의 0 시(이 PC 의 시각)."""
    return time.mktime((parse_day(day) + timedelta(days=late)).timetuple())
