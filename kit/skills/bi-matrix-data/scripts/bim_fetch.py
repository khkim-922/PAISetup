"""원장 하나를 채운다 — 원장 정의(스킬의 ``ledgers.toml`` 위에 이 PC 에서 더한 ``local_path``)와 서버의 보고서 정의로 달마다 조건을 짓고, 원장에 없거나 바뀌었을 수 있는 달만
바뀌었나 묻고, 바뀐 달만 받아 바꿔 끼운다.

부르는 꼴::

    plan = Plan.of("pl_center", app, months[0])          # 원장 정의 + 서버의 보고서(SQL · 조건 셀 값) + 보고서가 내는 열
    for step in fetch(plan, app, db, months, check=False):
        ...      # 달마다 한 줄 {"month", "did", "rows"} — did: got · same · changed · kept. 마감 전 달은 "closes" 에 마감 날 · "prev_rows" 에 직전 달 줄 수도

마감 — M 월은 ``CLOSE_RULE`` 이 지나야 마감이다. 마감 전 달도 받고, 그 달의 숫자가 아직 들어오는 중이라는 표시(``"closes"``)로만 선다.

확정 — M 월의 값은 그 달 뒤 ``OPEN_MONTHS`` 달이 끝날 때까지 바뀔 수 있다(마감 뒤 한 달 · 12 월 결산은 이듬해 2 월). 그 뒤에 받은 달은 확정이라 묻지도 않는다.
``check`` 이면 확정 달도 묻는다(감사로 뒤집힌 달을 찾을 때).
"""

from __future__ import annotations

import calendar
import pathlib
import re
import time
import tomllib
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import bim_book
import bim_ledger
import bim_sql
from bim_ledger import TIMELESS

HERE = pathlib.Path(__file__).resolve().parent
LEDGERS = HERE / "ledgers.toml"
LOCAL_NAME = "ledgers.local.toml"   # 사람이 더한 원장 정의 — 원장 파일 곁(홈)에 산다. 스킬 폴더는 설치가 다시 깔아 거기 더한 정의는 지워진다
OPEN_MONTHS = 2        # 그 달 뒤로 이만큼의 달이 끝날 때까지 값이 바뀔 수 있다
CLOSE_DAYS = 5         # 그 달은 이듬달 이만큼째 영업일에 마감한다
CLOSE_RULE = f"이듬달 {CLOSE_DAYS} 번째 영업일"   # 사람에게 마감을 말하는 글 — 답이 이것을 싣는다
SOLAR_HOLIDAYS = {(1, 1), (3, 1), (5, 5), (6, 6), (8, 15), (10, 3), (10, 9), (12, 25)}
# 여러 달을 한 번에 받는 판(원장 정의의 ``span``) — 기간 조건의 앞 끝은 첫 달 값, 뒤 끝은 끝 달 값을 채운다. 이름은 원장 정의에 나오는 달 조건 전부다
SPAN_START = frozenset({"VS_기준년월P_FROM", "VS_기준년월_FROM", "VS_기준일자_FROM", "VS_MINYEAR", "VS_MINMONTH", "VS_STARTMONTH"})
SPAN_END = frozenset({"VS_기준년월P_TO", "VS_기준년월_TO", "VS_기준일자_TO", "VS_MAXYEAR", "VS_MAXMONTH", "VS_ENDMONTH", "VS_현재"})
SPAN_COLUMN = "년월"     # 한 번에 받은 줄을 달마다 가르는 열 — 값은 「2026년 05월」 꼴
SPAN_MONTH = re.compile(r"^(\d{4})\D+(\d{1,2})\D*$")
KEPT, TAKE, ASK = "kept", "take", "ask"   # 달마다 할 일(``decide``)
NO_PROBE = (-1, "")    # 묻지 않고 받은 달의 묻기 값 — 서버가 내는 줄 수는 0 이상이라 어느 묻기와도 안 같아, --check 가 그 달을 다시 받는다
FILE_SOURCE = "file"   # 원장 정의의 source — 이 값이면 BI-Matrix 가 아니라 load 가 CSV 에서 넣는 원장이다
TABLE_SOURCE = "table" # 원장 정의의 source — 이 값이면 보고서가 아니라 SAP 원본 테이블 하나를 받는 원장이다(``bim_table``)
SOURCES = (FILE_SOURCE, TABLE_SOURCE)


class BadPlan(Exception):
    """원장 정의의 꼴이 틀렸거나 이름이 겹치거나, 보고서에서 그 데이터셋 · 조건을 못 찾았거나, span 으로 못 받는다."""


def _read(path: pathlib.Path) -> dict:
    """정의 파일 하나의 원장들 — 없으면 빈 것. 꼴이 틀렸으면 BadPlan."""
    if not path.is_file():
        return {}
    try:
        with path.open("rb") as f:
            return tomllib.load(f).get("ledger", {})
    except tomllib.TOMLDecodeError as exc:
        raise BadPlan(f"원장 정의 {path} 의 꼴이 틀렸다 — {exc}") from exc


def local_path() -> pathlib.Path:
    """사람이 더한 원장 정의의 자리 — 원장 파일 곁. 원장 파일의 자리(``bim_ledger.ledger_path``)를 따른다."""
    return bim_ledger.ledger_path().with_name(LOCAL_NAME)


def fix_at(name: str, change: str) -> str:
    """그 원장의 정의를 고치라는 「다음」 — ``change`` 를 어디서 하나. 스킬의 원장은 설치가 다시 까는 사본이라 원본 저장소를 대고, 이 PC
    에서만 고칠 길(``local_path`` 에 새 이름으로 한 벌)을 곁에 단다."""
    if ledgers().get(name, {}).get("local"):
        return f"다음: {local_path()} 의 [ledger.{name}] 에서 {change}"
    return (f"다음: 스킬 원본 저장소의 ledgers.toml [ledger.{name}] 에서 {change} — 설치된 사본은 고쳐도 다음 설치가 지운다."
            f" 이 PC 에서만이면 {local_path()} 에 새 이름으로 한 벌 더해 거기서 한다")


def ledgers() -> dict:
    """원장 정의 전부 — 이름 → 정의. 스킬의 정의 위에 사람이 더한 정의(``local_path``)를 얹고, 사람이 더한 원장에는 ``local`` 표시를 단다.
    사람이 더한 이름이 스킬의 이름과 같으면 BadPlan — 같은 이름이 PC 마다 다른 뜻이 된다."""
    shared, mine = _read(LEDGERS), _read(local_path())
    same = sorted(set(shared) & set(mine))
    if same:
        raise BadPlan(f"{local_path()} 의 원장 {', '.join(same)} 이 스킬의 원장 이름과 같다 — 다음: 그 파일에서 다른 이름으로 바꾼다")
    every = {**shared, **{name: {**spec, "local": True} for name, spec in mine.items()}}
    for name, spec in every.items():
        _check_split(name, spec.get("split", {}))
        if spec.get("source", FILE_SOURCE) not in SOURCES:
            raise BadPlan(f"원장 {name} 의 source 는 {' · '.join(map(repr, SOURCES))} 만 쓴다 — BI-Matrix 보고서 원장은 source 를 안 단다")
        if is_table(spec):
            _check_table(name, spec)
    return every


def _check_table(name: str, spec: dict) -> None:
    """원본 테이블 원장 정의의 꼴 — ``table`` 이 있고, ``columns`` 는 ``"*"`` 나 칸 이름 목록, 보고서 원장의 칸(report · dataset · month ·
    fixed)은 없다. 아니면 BadPlan."""
    cols = spec.get("columns", "*")
    if not isinstance(spec.get("table"), str) or not (cols == "*" or isinstance(cols, list) and cols and all(isinstance(c, str) for c in cols)):
        raise BadPlan(f"원장 {name} 은 source = \"table\" 이라 table = \"<테이블>\" 과 columns = \"*\" 나 [칸, …] 을 든다")
    odd = [k for k in ("report", "dataset", "month", "fixed") if k in spec]
    if odd:
        raise BadPlan(f"원장 {name} 은 원본 테이블 원장이라 보고서 원장의 칸 {', '.join(odd)} 을 안 든다 — 기간은 period, 고정 조건은 where")


def is_table(spec: dict) -> bool:
    """원본 테이블 원장인가 — 보고서가 아니라 SAP 테이블 하나를 구조에 맞춰 받는다(``bim_table.Plan``)."""
    return spec.get("source") == TABLE_SOURCE


def timeless(spec: dict) -> bool:
    """기간 없는 원장인가 — 보고서 원장은 달 조건(``month``), 원본 테이블 원장은 기간 칸(``period``)이 없으면 한 칸만 받는다."""
    return not (spec.get("period") if is_table(spec) else spec.get("month"))


def is_file(spec: dict) -> bool:
    """파일 원장인가 — BI-Matrix 보고서가 아니라 ``load`` 가 CSV 에서 넣는 원장(계획 · 목표처럼 문서에 든 숫자)이다. 마감 · 확정이 없다."""
    return spec.get("source") == FILE_SOURCE


def _check_split(name: str, split) -> None:
    """원장 정의의 ``split`` 꼴 — 값 열 → 가를 열 이름 목록(하나 이상)이 아니면 BadPlan."""
    if not isinstance(split, dict) or not all(isinstance(by, list) and by and all(isinstance(c, str) for c in by) for by in split.values()):
        raise BadPlan(f"원장 {name} 의 split 은 「값 열 = [가를 열, …]」 꼴이다")


@dataclass
class Plan:
    """원장 하나를 받는 판 — SQL · 연결 · 보고서가 내는 열과, 달을 빼고 다 채운 조건 값."""
    name: str
    title: str
    connection: str
    sql: str
    base: dict           # 조건 이름 → 값 — 보고서 조건 셀 값 위에 원장 정의의 fixed 를 얹었다
    month_rule: dict     # 조건 이름 → 달에서 짓는 틀
    columns: list        # 보고서가 내는 열 — 묻기 SQL 과 원장의 열을 견주는 자
    span: int = 1        # 묻지 않고 받는 확정 달을 한 번에 몇 달까지 받나 — 1 이면 달마다
    split_column = SPAN_COLUMN   # 여러 달을 한 번에 받은 줄을 달마다 가르는 열

    @staticmethod
    def month_of(value) -> str | None:
        """가르는 열의 값(「2026년 05월」) → 「YYYYMM」 — 꼴이 아니면 None."""
        m = SPAN_MONTH.match(str(value or ""))
        return m and f"{m.group(1)}{int(m.group(2)):02d}"

    @classmethod
    def of(cls, name: str, app, sample_month: str) -> "Plan":
        """원장 정의와 서버의 보고서로 판을 세운다 — ``name`` 은 부르는 쪽이 ``ledgers`` 에서 가린 이름이다. 열은 ``sample_month`` 의 SQL 을 줄
        없이 돌려 받는다(서버가 열 정의만 낸다)."""
        spec = ledgers()[name]
        raw = app.download(spec["report"])
        book = bim_book.read_book(raw)
        ds = next((d for d in book["datasets"] if d["name"] == spec["dataset"]), None)
        if ds is None:
            raise BadPlan(f"보고서 {book['name']} 에 데이터셋 {spec['dataset']!r} 이 없다 — 있는 것: {', '.join(d['name'] for d in book['datasets'])}")
        saved = bim_book.saved_values(bim_book.read_cells(raw), book["names"], bim_sql.conditions(ds["sql"]))
        plan = cls(name, spec.get("title", book["name"]), ds["connection"], ds["sql"], {**saved, **spec.get("fixed", {})},
                   spec.get("month", {}), [], int(spec.get("span", 1)))
        plan.columns = app.select(plan.connection, bim_sql.no_rows(plan.sql_for(sample_month)))["columns"]
        if plan.span > 1:
            odd = sorted(set(plan.month_rule) - SPAN_START - SPAN_END)
            if odd or SPAN_COLUMN not in plan.columns:
                raise BadPlan(f"원장 {name} 은 span 으로 못 받는다 — " + (f"앞 · 뒤 끝을 모르는 달 조건 {', '.join(odd)}" if odd
                              else f"달을 가를 열 {SPAN_COLUMN} 이 없다") + f". {fix_at(name, 'span 을 걷는다')}")
        return plan

    def values(self, month: str) -> dict:
        """그 달의 조건 값 전부 — 달 조건이 없는 원장은 달과 상관없이 같다."""
        if not self.month_rule:
            return dict(self.base)
        yyyy, mm = month[:4], month[4:]
        dd = f"{calendar.monthrange(int(yyyy), int(mm))[1]:02d}"
        return {**self.base, **{k: v.format(yyyy=yyyy, mm=mm, dd=dd, yyyymm=month) for k, v in self.month_rule.items()}}

    def sql_for(self, month: str, last: str | None = None) -> str:
        """그 달의 SQL — ``last`` 를 주면 기간 조건의 뒤 끝을 그 달로 채워 ``month`` ~ ``last`` 를 한 번에 받는다."""
        values = self.values(month)
        if last and last != month:
            end = self.values(last)
            values.update({k: end[k] for k in self.month_rule if k in SPAN_END})
        return bim_sql.bind(self.sql, values)


def settled(month: str, fetched_at: float) -> bool:
    """그 달을 받은 때가 바뀔 수 있는 때(그 달 뒤 ``OPEN_MONTHS`` 달의 끝)를 지났나. 기간 없는 원장의 칸(``TIMELESS``)은 늘 바뀔 수 있다."""
    if month == TIMELESS:
        return False
    return datetime.fromtimestamp(fetched_at).date() >= bim_ledger.first_day(bim_ledger.shift(month, OPEN_MONTHS + 1))


def closes_on(month: str) -> date:
    """그 달이 마감하는 날 — 이듬달의 ``CLOSE_DAYS`` 째 영업일(주말 · 양력 공휴일을 뺀 날)."""
    day = bim_ledger.first_day(bim_ledger.shift(month, 1))
    count = 0
    while True:
        if day.weekday() < 5 and (day.month, day.day) not in SOLAR_HOLIDAYS:
            count += 1
            if count == CLOSE_DAYS:
                return day
        day += timedelta(days=1)


def estimate(paced: tuple[int, float] | None, new: int, timeless: bool) -> float | None:
    """새로 받을 칸 ``new`` 개를 받는 어림(초) — 잰 판(``paced`` = (달 수, 초))이 없으면 None. 기간 없는 원장은 한 번의 초, 달마다인 원장은
    달마다의 초에 ``PACE_MONTHS`` 달 이상을 곱한다 — 적게 받아도 보고서를 열고 열을 묻는 몫이 한 판만큼 든다."""
    if not new:
        return 0.0
    if paced is None:
        return None
    months, seconds = paced
    return seconds if timeless else seconds / months * max(new, bim_ledger.PACE_MONTHS)


def is_closed(month: str, today: date | None = None) -> bool:
    """마감한 날이 지났나 — 마감 날 당일은 아직 열렸다고 본다."""
    return (today or date.today()) > closes_on(month)


def decide(month: str, have: dict | None, check: bool = False) -> str:
    """그 달에 할 일 하나 — 서버 · 원장에 닿지 않는다. ``have`` 는 원장에 적어 둔 그 달(``Ledger.month``)이나 None. 마감 전 달은 확정 전이라
    늘 ``ASK`` 다.

    - ``KEPT`` — 받아 둔 달이 확정이라 묻지 않는다(``check`` 면 이 갈래가 없다)
    - ``TAKE`` — 원장에 없고 지금 이미 확정이라 묻지 않고 받는다 — 묻기 값을 견줄 판이 다시 안 온다
    - ``ASK`` — 묻고, 적어 둔 묻기 값과 다르면 받는다
    """
    if have and not check and settled(month, have["fetched_at"]):
        return KEPT
    if not have and settled(month, time.time()):
        return TAKE
    return ASK


def batches(steps: list[tuple[str, str]], span: int) -> list[tuple[str, list[str]]]:
    """(달, 할 일) 차례 → (할 일, 달 묶음) 차례 — 잇단 ``TAKE`` 달은 해 안에서 ``span`` 까지 한 묶음이고, 나머지는 달 하나가 한 묶음이다.
    해를 넘으면 끊는다 — 해 · 달 조건을 따로 받는 보고서가 해를 넘는 범위를 달 범위로 읽어 줄이 빠진다."""
    out: list[tuple[str, list[str]]] = []
    for month, act in steps:
        group = out[-1][1] if out and out[-1][0] == TAKE == act else None
        if group is not None and span > 1 and len(group) < span and group[0][:4] == month[:4]:
            group.append(month)
        else:
            out.append((act, [month]))
    return out


def fetch(plan: Plan, app, db, months: list[str], check: bool = False):
    """원장 하나를 그 달들만큼 채운다 — 달마다 할 일을 가르고(``decide``) 묶은 뒤(``batches``) 차례로 한다. 달마다 한 줄
    ``{"month", "did", "rows"}`` 을 낸다(did: got 새로 받음 · same 그대로 · changed 바뀌어 다시 받음(``rows_before``) · kept 확정이라 안 물음 — 마감 전 달은 ``"closes"`` 에 마감 날과,
    원장에 직전 달이 있으면 ``"prev_rows"`` 에 그 줄 수도 — 덜 들어왔나를 모델이 견줄 거리다). 달 조건이 없는 원장은 기간과
    상관없이 ``TIMELESS`` 한 칸만 다룬다. 원장의 열이 보고서가 내는 열과 다르면 한 달도 안 건드리고 ``bim_ledger.BadLedger``."""
    db.same_columns(plan.name, plan.columns)
    if not plan.month_rule:
        months = [TIMELESS]                                  # 기간 없는 원장은 어느 기간을 불러도 한 칸 — 달마다 쌓으면 기간 없이 고른 합이 달 수만큼 부푼다
    have = {m: db.month(plan.name, m) for m in months}
    for step in _steps(plan, app, db, months, have, check):
        if step["month"] != TIMELESS and not is_closed(step["month"]):
            step["closes"] = closes_on(step["month"]).isoformat()
            before = db.month(plan.name, bim_ledger.shift(step["month"], -1))
            if before:
                step["prev_rows"] = before["rows"]
        yield step


def _steps(plan: Plan, app, db, months: list[str], have: dict, check: bool):
    """``fetch`` 의 몸통 — 묶음마다 서버 · 원장에 닿아 달마다 한 줄을 낸다."""
    for act, group in batches([(m, decide(m, have[m], check)) for m in months], plan.span):
        month = group[0]
        if act == KEPT:
            yield {"month": month, "did": "kept", "rows": have[month]["rows"]}
        elif act == TAKE and plan.span > 1:
            yield from _take(plan, app, db, group)
        elif act == TAKE:
            yield _get(plan, app, db, month, plan.sql_for(month), NO_PROBE)
        else:
            sql = plan.sql_for(month)
            probe = _probe(app, plan, sql)
            if have[month] and probe == (have[month]["probe_n"], have[month]["probe_h"]):
                db.touch(plan.name, month)
                yield {"month": month, "did": "same", "rows": have[month]["rows"]}
            else:
                yield _get(plan, app, db, month, sql, probe)


def _get(plan: Plan, app, db, month: str, sql: str, probe: tuple) -> dict:
    """그 달 하나를 받아 바꿔 끼운다 — 묻기 값 ``probe`` 를 함께 적는다. 받아 둔 달이었으면 바꿔 끼우기 앞뒤의 줄을 견줘 did 를
    ``same``(같은 줄) · ``changed``(``rows_before`` 에 앞의 줄 수)로 낸다 — 묻기 값이 없는 달(``NO_PROBE``)은 서버와 같아도 묻기가 어긋나 여기 온다. 그렇게 받아 본 ``same`` 에는 ``pulled`` 를 단다(받는 시간을 재는 몫)."""
    had = db.month(plan.name, month)
    before = had and db.rows_key(plan.name, month)
    table = app.select(plan.connection, sql)
    db.put(plan.name, month, table["columns"], table["types"], table["rows"], probe)
    if not had:
        return {"month": month, "did": "got", "rows": len(table["rows"])}
    if db.rows_key(plan.name, month) == before:
        return {"month": month, "did": "same", "rows": len(table["rows"]), "pulled": True}
    return {"month": month, "did": "changed", "rows": len(table["rows"]), "rows_before": had["rows"]}


def _take(plan: Plan, app, db, months: list[str]):
    """잇단 확정 달 묶음을 한 번에 받아 판의 가르는 열(``split_column`` · ``month_of``)로 달마다 갈라 바꿔 끼운다 — 달마다 한 줄을 낸다. 받은 줄이 그 범위 밖의 달을
    들면 한 달도 안 넣고 ``BadPlan`` — 가르는 열을 잘못 읽으면 줄이 다른 달에 조용히 앉는다."""
    table = app.select(plan.connection, plan.sql_for(months[0], months[-1]))
    at = table["columns"].index(plan.split_column)
    by: dict[str, list] = {m: [] for m in months}
    for row in table["rows"]:
        key = plan.month_of(row[at])
        if key not in by:
            raise BadPlan(f"원장 {plan.name} 을 {months[0]}~{months[-1]} 로 받았는데 {plan.split_column} 이 {row[at]!r} 인 줄이 왔다. {fix_at(plan.name, 'span 을 걷는다')}")
        by[key].append(row)
    for month in months:
        db.put(plan.name, month, table["columns"], table["types"], by[month], NO_PROBE)
        yield {"month": month, "did": "got", "rows": len(by[month])}


def _probe(app, plan: Plan, sql: str) -> tuple:
    """서버에서 그 달의 (줄 수, 해시 글자) — 원장에 적어 둔 것과 견줄 두 값."""
    n, h = app.select(plan.connection, bim_sql.fingerprint(sql, plan.columns))["rows"][0]
    return int(n or 0), str(h or "0")
