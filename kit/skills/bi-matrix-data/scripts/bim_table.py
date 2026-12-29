"""SAP 원본 테이블 원장 — 원장 정의의 ``source = "table"`` 한 벌과 서버가 내는 테이블 구조(칸 이름 · 꼴 · 설명 — ``ALL_TAB_COLUMNS`` ⋈ SAP 사전 ``DD03L``)로 받는 판을 세운다. 판의 꼴은 보고서 원장의
``bim_fetch.Plan`` 과 같아 ``bim_fetch.fetch`` 가 그대로 받는다(나눠 받기 · 이어 받기 · 바뀐 달만 다시 받기). 서버가 거절한 SELECT 를 같은 구조로 진단한다.

부르는 꼴::

    tables = structures(app, ["QALS", "MSEG"])     # 이름 → Table(칸마다 이름 · 형 · 열쇠 · SAP 형 · 설명). 서버에 없는 테이블은 칸이 빈 Table
    plan = Plan.of("qals_p100", app, db)            # 구조는 원장 파일에 두어 다시 묻지 않는다 · 정의의 칸이 테이블에 없으면 BadPlan
    diagnose(app, sql)                              # 거절된 SELECT 의 없는 테이블 · 없는 칸 — 사람에게 할 말 목록

받는 SQL 은 ``SELECT <칸> FROM CSAP.<테이블> WHERE <클라이언트 칸> = '100' AND (<where>) AND <기간 칸> BETWEEN '<첫 달>01' AND '<끝 달>31'``
이다. 클라이언트 칸은 구조의 SAP 형 ``CLNT`` 에서 고른다 — 테이블마다 이름이 달라(``MANDT`` · 품질 테이블은 ``MANDANT``) 손으로 적으면
틀리고, 서버는 없는 칸도 없는 테이블도 「조회 중 오류」 한 말로 거절해 그 틀림이 「읽기 막힘」으로 읽힌다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import bim_fetch
import bim_sap

OWNER = "CSAP"            # SAP 테이블의 주인 — 분석계에 옮겨 온 SAP 테이블이 다 이 아래 있다
SAP_CLIENT = "CLNT"       # DD03L.DATATYPE — 클라이언트 칸
SAP_DATE = "DATS"         # DD03L.DATATYPE — 날짜 칸(VARCHAR2 「YYYYMMDD」)
SAP_KEY = "X"             # DD03L.KEYFLAG — 열쇠 칸
STRUCTURE_SQL = ("SELECT C.TABLE_NAME, C.COLUMN_NAME, C.DATA_TYPE, D.KEYFLAG, D.DATATYPE, M.COMMENTS FROM ALL_TAB_COLUMNS C"
                 f" LEFT JOIN {OWNER}.DD03L D ON D.TABNAME = C.TABLE_NAME AND D.FIELDNAME = C.COLUMN_NAME AND D.AS4LOCAL = 'A'"
                 " LEFT JOIN ALL_COL_COMMENTS M ON M.OWNER = C.OWNER AND M.TABLE_NAME = C.TABLE_NAME AND M.COLUMN_NAME = C.COLUMN_NAME"
                 f" WHERE C.OWNER = '{OWNER}' AND C.TABLE_NAME IN ({{tables}}) ORDER BY C.TABLE_NAME, C.COLUMN_ID")
SQL_WORDS = frozenset("""AND OR NOT IN IS NULL LIKE BETWEEN EXISTS ESCAPE SELECT FROM WHERE JOIN ON AS USING GROUP BY ORDER HAVING
    DISTINCT CASE WHEN THEN ELSE END ASC DESC UNION ALL ANY SOME LEFT RIGHT INNER OUTER FULL CROSS ROWNUM SYSDATE DUAL WITH FETCH FIRST
    NEXT ROWS ROW ONLY OFFSET NULLS LAST INTERVAL DATE""".split())          # 칸 이름이 아닌 SQL 낱말
WORD = re.compile(r"\b(?:[A-Z_][A-Z0-9_$#]*\.)?([A-Z_][A-Z0-9_$#]*)\b(?!\s*\()")        # 칸 이름 자리 — 「K.EBELN」 은 EBELN, 함수 이름(「TRIM(」)은 뺀다
ALIAS = re.compile(r"\b(?:FROM|JOIN)\s+(?:[A-Z_][A-Z0-9_]*\.)?[A-Z_][A-Z0-9_]*\s+(?:AS\s+)?([A-Z_][A-Z0-9_]*)")   # 테이블 별칭
LABEL = re.compile(r"\bAS\s+([A-Z_][A-Z0-9_]*)")                                         # 칸 별칭
BARE_LABEL = re.compile(r"(\)|\b[A-Z_][A-Z0-9_$#]*)\s+([A-Z_][A-Z0-9_$#]*)\s*(?=,|\bFROM\b)")    # AS 없는 칸 별칭 — 「COUNT(*) N,」 · 「A B FROM」
OWNED = re.compile(rf"\b(?:FROM|JOIN)\s+{OWNER}\.([A-Z_][A-Z0-9_]*)")                    # CSAP 아래 읽는 테이블
ANY_TABLE = re.compile(r"\b(?:FROM|JOIN)\s+(?!\()")                                       # 테이블을 읽는 자리 — 괄호(안쪽 SELECT)는 뺀다


class BadTable(bim_fetch.BadPlan):
    """정의의 테이블이 서버에 없거나 칸 이름이 테이블에 없다 — 서버에 보내기 전에 멈춘다."""


@dataclass(frozen=True)
class Column:
    name: str
    kind: str       # 오라클 형(VARCHAR2 · NUMBER …)
    key: bool       # SAP 열쇠 칸인가
    sap: str        # SAP 형(CLNT · DATS · CHAR …) — 사전에 없으면 빈 글자
    about: str      # 칸 설명 — 「[PRUEFLOS][검사 로트 번호]」


@dataclass
class Table:
    name: str
    columns: list[Column] = field(default_factory=list)   # 빈 목록이면 이 서버에 없는 테이블이다

    @property
    def names(self) -> list[str]:
        return [c.name for c in self.columns]

    @property
    def client(self) -> str:
        """클라이언트 칸 — 없으면(클라이언트와 상관없는 테이블) 빈 글자."""
        return next((c.name for c in self.columns if c.sap == SAP_CLIENT), "")

    @property
    def keys(self) -> list[str]:
        return [c.name for c in self.columns if c.key]

    @property
    def dates(self) -> list[str]:
        return [c.name for c in self.columns if c.sap == SAP_DATE]

    def rows(self) -> list[tuple]:
        """원장 파일에 두는 꼴 — 칸마다 (이름, 형, 열쇠, SAP 형, 설명)."""
        return [(c.name, c.kind, int(c.key), c.sap, c.about) for c in self.columns]

    @classmethod
    def of_rows(cls, name: str, rows: list) -> "Table":
        return cls(name, [Column(n, k, bool(key), sap or "", about or "") for n, k, key, sap, about in rows])


def structures(app, names: list[str]) -> dict[str, Table]:
    """테이블마다의 구조 — 조회 하나로 묻는다. 이 서버에 없는 테이블은 칸이 빈 ``Table`` 이다(``ALL_TAB_COLUMNS`` 에 줄이 없다). 사전이 한 칸에
    여러 줄을 내면 앞의 것을 쓴다."""
    wanted = sorted({n.upper() for n in names})
    out = {n: Table(n) for n in wanted}
    if not wanted:
        return out
    listed = ", ".join(f"'{n}'" for n in wanted)
    seen = set()
    for table, name, kind, key, sap, about in app.select(bim_sap.SAP_CONN, STRUCTURE_SQL.format(tables=listed))["rows"]:
        if (table, name) not in seen:
            seen.add((table, name))
            out[table].columns.append(Column(name, kind or "", key == SAP_KEY, sap or "", about or ""))
    return out


def unknown(sql: str, tables: dict[str, Table]) -> list[str]:
    """SQL 조각에서 칸 이름 자리에 선 낱말 가운데 그 테이블들의 어느 칸도 아닌 것 — 나온 차례대로 한 번씩. SQL 낱말 · 함수 이름 · 테이블
    이름 · 별칭은 뺀다. 테이블 밖의 이름(다른 주인의 테이블 칸)을 가리지 못하니, 부르는 쪽은 읽는 테이블이 다 ``tables`` 에 들 때만 쓴다."""
    code = bim_sap._code(sql)
    known = {c for t in tables.values() for c in t.names}
    bare = {label for before, label in BARE_LABEL.findall(code) if before in (")", "END") or before not in SQL_WORDS}
    skip = SQL_WORDS | set(tables) | {OWNER} | set(ALIAS.findall(code)) | set(LABEL.findall(code)) | bare
    return list(dict.fromkeys(w for w in WORD.findall(code) if w not in known and w not in skip))


def _clients(tables: dict[str, Table]) -> str:
    return " · ".join(f"{OWNER}.{n} {t.client or '없음'}" for n, t in tables.items() if t.columns)


def diagnose(app, sql: str) -> tuple[list[str], bool]:
    """서버가 거절한 SELECT 를 구조와 견준 (말, 다 쟀나) — 말은 이 서버에 없는 테이블과, SQL 이 읽는 테이블이 다 ``CSAP`` 아래일 때 그 칸이
    아닌 이름(「없는 칸 MANDT — 클라이언트 칸: CSAP.QALS MANDANT」)이다. 다 쟀나는 읽는 테이블이 다 ``CSAP`` 아래라 테이블 · 칸을 다 견줬을
    때만 참이다 — 말이 없고 다 쟀으면 테이블 · 칸이 아니라 문법이다. 못 잰 것을 맞다로 내지 않는다."""
    code = bim_sap._code(sql)
    owned = sorted(set(OWNED.findall(code)))
    if not owned:
        return [], False
    tables = structures(app, owned)
    out = [f"이 서버에 없는 테이블 {OWNER}.{n} — ALL_TAB_COLUMNS 에 줄이 없다(읽기가 막힌 것이 아니다)" for n, t in tables.items() if not t.columns]
    present = {n: t for n, t in tables.items() if t.columns}
    whole = len(ANY_TABLE.findall(code)) == len(OWNED.findall(code))
    if present and whole:
        out += [f"없는 칸 {w} — 클라이언트 칸: {_clients(present)}" for w in unknown(sql, tables)]
    return out, whole


@dataclass
class Plan:
    """원본 테이블 원장 하나를 받는 판 — ``bim_fetch.fetch`` 가 쓰는 꼴(``name`` · ``connection`` · ``columns`` · ``month_rule`` · ``span`` ·
    ``sql_for`` · ``split_column`` · ``month_of``)을 갖췄다. 기간 칸이 없으면 기간 없는 원장(한 칸)이다."""
    name: str
    title: str
    table: Table
    columns: list
    where: str = ""
    period: str = ""
    span: int = 1
    connection: str = bim_sap.SAP_CONN

    @property
    def month_rule(self) -> dict:
        return {"period": self.period} if self.period else {}

    @property
    def split_column(self) -> str:
        return self.period

    @staticmethod
    def month_of(value) -> str | None:
        """기간 칸 값(「YYYYMMDD」) → 그 달 「YYYYMM」 — 날짜 꼴이 아니면 None."""
        text = str(value or "").strip()
        return text[:6] if len(text) >= 6 and text[:6].isdigit() else None

    def sql_for(self, month: str, last: str | None = None) -> str:
        """그 달(``last`` 를 주면 ``month`` ~ ``last``)의 SELECT — 클라이언트 칸 · 정의의 ``where`` · 기간 칸으로 거른다."""
        terms = [f"\"{self.table.client}\" = '{bim_sap.CLIENT}'"] if self.table.client else []
        if self.where:
            terms.append(f"({self.where})")
        if self.period:
            terms.append(f"\"{self.period}\" BETWEEN '{month}01' AND '{last or month}31'")
        cols = ", ".join(f'"{c}"' for c in self.columns)
        return f"SELECT {cols} FROM {OWNER}.\"{self.table.name}\"" + (" WHERE " + " AND ".join(terms) if terms else "")

    @classmethod
    def of(cls, name: str, app, db) -> "Plan":
        """원장 정의와 테이블 구조로 판을 세운다 — 구조는 원장 파일(``db``)에 둔 것을 쓰고, 없거나 정의와 안 맞으면 서버에 다시 물어 둔다.
        테이블이 서버에 없거나, 정의의 칸 · 기간 칸 · ``where`` 의 이름이 테이블에 없거나, 기간 칸이 날짜 칸이 아니면 ``BadTable`` — 서버에
        받기를 보내기 전이다."""
        spec = bim_fetch.ledgers()[name]
        table, where, period = spec["table"].upper(), spec.get("where", ""), spec.get("period", "").upper()
        named = sorted({table, *OWNED.findall(bim_sap._code(where))})
        tables = {n: Table.of_rows(n, db.table(n)) for n in named}
        if _gaps(spec, tables[table], period, where, tables):
            tables = structures(app, named)
            for n, t in tables.items():
                db.keep_table(n, t.rows())
        gaps = _gaps(spec, tables[table], period, where, tables)
        if gaps:
            raise BadTable(f"원장 {name}: {gaps}. {bim_fetch.fix_at(name, '칸 이름을 구조에 맞춘다 — 구조는 bim.py table <테이블> 이 낸다')}")
        t = tables[table]
        wanted = t.names if spec.get("columns", "*") == "*" else [c.upper() for c in spec["columns"]]
        if period and period not in wanted:
            wanted.append(period)              # 묶어 받은 줄을 이 칸으로 달에 가른다 — 정의가 빠뜨려도 받는다
        return cls(name, spec.get("title", table), t, wanted, where, period, int(spec.get("span", 1)))


def _gaps(spec: dict, table: Table, period: str, where: str, tables: dict[str, Table]) -> str:
    """정의가 구조와 어긋난 곳 한 줄 — 맞으면 빈 글자."""
    if not table.columns:
        return f"{OWNER}.{table.name} 이 이 서버에 없다(ALL_TAB_COLUMNS 에 줄이 없다)"
    absent = [n for n, t in tables.items() if not t.columns]
    if absent:
        return f"where 가 읽는 {', '.join(OWNER + '.' + n for n in absent)} 이 이 서버에 없다"
    cols = [] if spec.get("columns", "*") == "*" else [c.upper() for c in spec["columns"]]
    missing = [c for c in cols + ([period] if period else []) if c not in table.names] + unknown(where, tables)
    if missing:
        return f"없는 칸 {', '.join(dict.fromkeys(missing))} — 클라이언트 칸: {_clients(tables)}"
    if period and period not in table.dates:
        return (f"기간 칸 {period} 이 날짜(DATS) 칸이 아니다 — 날짜 칸: {', '.join(table.dates) or '없음'}. 해 칸(GJAHR)이면 period 를 걷고"
                " where 로 해를 좁혀 기간 없는 원장으로 받는다")
    return ""
