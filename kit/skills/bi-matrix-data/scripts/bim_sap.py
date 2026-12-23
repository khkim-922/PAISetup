"""원장 숫자에서 전표로 내려간다 — 계정 · 코스트센터 · 달로 SAP 계정별 전표 줄(BSIS · BSAS)을 골라, 금액 큰 차례의 줄과 다 더한 합을 낸다.

부르는 꼴::

    import bim_sap
    want = bim_sap.Want(accounts=["52216105"], centers=["AA0200"], first="202606", last="202606")
    bim_sap.check(want)                          # 서버에 가기 전에 — 틀렸으면 BadWant
    out = bim_sap.lines(app, want, most=30)      # {"total", "count", "rows": [...]} — 합은 줄 수 끝과 상관없이 다 더한 것

원장의 열(「52216105 : 판관비_…」 · 「AA0200 : 법무그룹」)에서 앞의 코드만 받는다. 금액은 원장과 같은 원 단위다 — SAP 는 원화를 두 자리
옮겨 적어 보고서 SQL 이 100 을 곱하는 것처럼 이 손도 곱한다. 차변은 +, 대변은 − 다. 줄마다 그 전표의 머리(BKPF)에서 입력자를 읽어,
전자전표가 넘긴 전표(``EACC_USER``)면 ``eacc`` 를 단다 — 그 번호로 전자전표의 결재 흐름 · 첨부를 본다.

서버에는 이 파일이 짓는 SELECT 하나만 간다 — 위 줄과 합 · 줄 수를 창 함수로 함께 받는다. 코드는 ``check`` 가 꼴(``CODE``)을 재고 글자는 ``bim_sql.literal`` 로 싼다 — 달은 부르는
쪽이 ``YYYYMM`` 으로 잰 값을 받는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import bim_sql

SAP_CONN = "DB37EC0D38FCEB48F582A712C5D38748C2"   # SAP 테이블(CSAP)이 읽히는 분석계 연결 — 원가 보고서들이 쓰는 「MES분석시스템」
CLIENT = "100"                                    # SAP 클라이언트(MANDT) — 운영 값
COMPANY = "1000"                                  # 회사 코드(BUKRS) — 포스코퓨처엠
EACC_USER = "RFCEACC"                             # 전자전표가 넘긴 전표의 입력자(BKPF.USNAM)
WON_SHIFT = 100                                   # SAP 원화 금액 × 이 값 = 원 — 보고서 SQL 과 같은 셈
CODE = re.compile(r"^[A-Za-z0-9]{1,18}$")         # 계정 · 코스트센터 코드의 꼴
GL_WIDTH = 10                                     # SAP 계정 번호의 자리 수 — 원장이 앞 0 을 떼고 적는다
TABLES = ("BSIS", "BSAS")                         # 계정별 전표 줄 — 미반제 · 반제. 둘을 합쳐야 한 계정의 줄이 다 선다
BIG_TABLES = ("BKPF", *TABLES, "FAGLFLEXA", "MSEG", "COEP", "CE11000")   # 해마다 수백만 줄이 쌓이는 전표 테이블(회계 · 재고 이동 · 원가 · 손익 분석) — 기간 조건 없이 sql 로 보내지 않는다
PERIOD_COLUMNS = ("BUDAT", "BLDAT", "CPUDT", "GJAHR", "MONAT", "RYEAR", "POPER", "BUDAT_MKPF", "CPUDT_MKPF", "MJAHR", "PERIO", "PERDE")   # 그 테이블들의 기간 열 — 하나라도 견줘야 보낸다
NUMBER_COLUMNS = ("BELNR", "MBLNR", "MATNR", "EBELN", "AUFNR", "OBJNR", "ARTNR")   # 그 테이블들에서 몇 줄만 짚는 번호 — 전표 · 자재 전표 · 자재 · 구매오더 · 오더 · 원가 오브젝트 · 손익 분석의 자재
SQL_WORD = re.compile(r"[A-Z_][A-Z0-9_]*")
SQL_NOISE = re.compile(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", re.S)    # 글자 값 · 주석 — 테이블 · 열 이름이 아니다
SQL_TABLE = re.compile(r"\b(?:FROM|JOIN)\s+(?:[A-Z_][A-Z0-9_]*\.)?([A-Z_][A-Z0-9_]*)")       # FROM · JOIN 뒤의 테이블 이름
VALUE = r"\s*(?:\(\s*)?(?:[A-Z_]+\s*\(\s*)*(?:['\d]|(?:SELECT|SYSDATE|DATE)\b)"   # 값의 첫머리 — 글자 · 숫자 · 오늘(함수로 싼 것도) · 안쪽 SELECT. 테이블을 잇는 「A.MATNR = B.MATNR」 은 값이 아니다
SQL_BOUND = re.compile(r"\b(?:[A-Z_][A-Z0-9_]*\.)?(" + "|".join(PERIOD_COLUMNS) + r")\s*(?:[<>]=?|=|\bBETWEEN\b|\bIN\b|\bLIKE\b)" + VALUE)   # 값과 견준 기간 열
SQL_PICKED = re.compile(r"\b(?:[A-Z_][A-Z0-9_]*\.)?(?:" + "|".join(NUMBER_COLUMNS) + r")\s*(?:=|\bIN\b)" + VALUE)   # 번호를 값으로 짚었다
SQL_CAP = re.compile(r"\bROWNUM\s*(?:<=?|=)|\bFETCH\s+(?:FIRST|NEXT)\b")             # 줄 수 끝을 SQL 이 둔다
SQL_WHOLE = re.compile(r"\b(?:COUNT|SUM|AVG|MIN|MAX)\s*\(|\bGROUP\s+BY\b|\bORDER\s+BY\b|\bDISTINCT\b")   # 끝까지 다 읽어야 답이 서는 꼴
COLUMNS = ("BELNR", "GJAHR", "BUZEI", "BUDAT", "BLART", "HKONT", "KOSTL", "SHKZG", "DMBTR", "SGTXT", "ZUONR", "MWSKZ")
ORDER = "ABS(AMOUNT) DESC, BELNR, GJAHR, BUZEI"     # 금액 큰 차례 — 같은 금액은 전표 · 해 · 줄 차례라 판마다 안 흔들린다
ROW = (   # 답의 칸 — (답의 이름, SELECT 의 칸)
    ("bill", "BELNR"), ("year", "GJAHR"), ("line", "BUZEI"), ("posted", "BUDAT"), ("doc_type", "BLART"), ("account", "HKONT"),
    ("center", "KOSTL"), ("amount", "AMOUNT"), ("text", "SGTXT"), ("assignment", "ZUONR"), ("tax", "MWSKZ"), ("header_text", "BKTXT"),
)


class BadWant(Exception):
    """고르는 값의 꼴이 틀렸다 — 서버에 가기 전에 멈춘다."""


@dataclass
class Want:
    """무엇을 고르나 — 계정 · 코스트센터는 하나 이상 가운데 적어도 한 갈래, 달은 같은 해 안의 처음 · 끝."""
    accounts: list = field(default_factory=list)
    centers: list = field(default_factory=list)
    first: str = ""
    last: str = ""
    text: str = ""


def code_of(word: str) -> str:
    """원장 열의 값(「52216105 : 이름」)이나 코드 → 코드. 꼴이 아니면 BadWant."""
    code = word.split(":")[0].strip()
    if not CODE.fullmatch(code):
        raise BadWant(f"코드의 꼴이 아니다: {word!r}")
    return code


def check(want: Want) -> None:
    """서버에 가기 전에 고르는 값을 잰다 — 계정이나 코스트센터가 하나는 있고 · 코드가 꼴이고 · 달이 같은 해 안이다. 틀리면 BadWant."""
    if not (want.accounts or want.centers):
        raise BadWant("계정이나 코스트센터를 하나는 준다 — 회사 한 달의 전표 줄은 수십만 줄이다")
    for word in want.accounts + want.centers:
        code_of(word)
    if want.first[:4] != want.last[:4]:
        raise BadWant(f"달은 같은 해 안이다: {want.first} ~ {want.last} — 해가 다르면 해마다 부른다")


def where(want: Want, table: str) -> str:
    """한 표의 WHERE — 클라이언트 · 회사 · 해 · 달 · 계정 · 코스트센터 · 적요. ``want`` 는 ``check`` 를 지난 것이다."""
    terms = [f"{table}.MANDT = '{CLIENT}'", f"{table}.BUKRS = '{COMPANY}'", f"{table}.GJAHR = '{want.first[:4]}'",
             f"{table}.MONAT BETWEEN '{want.first[4:]}' AND '{want.last[4:]}'"]
    if want.accounts:
        terms.append(f"{table}.HKONT IN ({', '.join(bim_sql.literal(code_of(a).zfill(GL_WIDTH)) for a in want.accounts)})")
    if want.centers:
        terms.append(f"{table}.KOSTL IN ({', '.join(bim_sql.literal(code_of(c)) for c in want.centers)})")
    if want.text:
        terms.append(f"{table}.SGTXT LIKE {bim_sql.literal('%' + want.text + '%')}")
    return " AND ".join(terms)


def lines_sql(want: Want) -> str:
    """고른 줄 전부 — 두 표를 잇고, 금액을 원으로 · 차대로 부호를 단다. 머리(BKPF)의 입력자 · 적요를 곁에."""
    parts = [f"SELECT {', '.join(f'{t}.{c}' for c in COLUMNS)} FROM CSAP.{t} {t} WHERE {where(want, t)}" for t in TABLES]
    return (f"SELECT L.*, DECODE(L.SHKZG, 'S', 1, -1) * L.DMBTR * {WON_SHIFT} AS AMOUNT, H.USNAM, H.BKTXT"
            f" FROM ({' UNION ALL '.join(parts)}) L"
            f" LEFT JOIN CSAP.BKPF H ON H.MANDT = '{CLIENT}' AND H.BUKRS = '{COMPANY}' AND H.BELNR = L.BELNR AND H.GJAHR = L.GJAHR")


def lines(app, want: Want, most: int) -> dict:
    """금액(절댓값) 큰 차례(``ORDER``)의 줄 ``most`` 개와 다 더한 합 · 줄 수 — ``want`` 는 ``check`` 를 지난 것이다. 합 · 줄 수는 창 함수
    (``T`` · ``N``)가 ROWNUM 앞에서 모든 줄을 세어 줄마다 단다 — 줄이 없으면 0 이다. ``most`` 가 0 이어도 합을 읽게 한 줄은 받는다. 정렬은
    몸통을 ``x`` 로 싼 뒤에 단다 — BKPF 를 이은 몸통 바로 뒤의 ``BELNR`` 은 서버가 모호한 열로 거절한다."""
    top = app.select(SAP_CONN, f"SELECT * FROM (SELECT x.*, SUM(AMOUNT) OVER () T, COUNT(*) OVER () N FROM ({lines_sql(want)}) x"
                               f" ORDER BY {ORDER}) WHERE ROWNUM <= {max(1, int(most))}")
    names = top["columns"]
    first = dict(zip(names, top["rows"][0])) if top["rows"] else {}
    rows = []
    for raw in top["rows"][:max(0, int(most))]:
        got = dict(zip(names, raw))
        row = {k: (" ".join(got[c].split()) if isinstance(got[c], str) else got[c]) for k, c in ROW if got.get(c) not in (None, "", " ")}
        row["account"] = row.get("account", "").lstrip("0")
        if got.get("USNAM") == EACC_USER:
            row["eacc"] = True
        rows.append(row)
    return {"total": first.get("T") or 0, "count": int(first.get("N") or 0), "rows": rows}


def _code(sql: str) -> str:
    """글자 값의 속과 주석을 뺀 대문자 SQL — 이름은 이것에서 읽는다(「TABLE_NAME='BKPF'」 는 BKPF 를 읽는 SQL 이 아니다). 글자 값은 빈 따옴표로
    남아 값과 견줬나를 읽는다 — 빈칸뿐인 값(「EBELN = ' '」 — 번호가 없는 줄 전부)은 짚은 값이 아니라 안 남긴다."""
    return SQL_NOISE.sub(lambda m: "''" if m.group(0).startswith("'") and m.group(0).strip("' ") else " ", sql).upper()


def big_tables(sql: str) -> list[str]:
    """SQL 이 FROM · JOIN 으로 읽는 큰 전표 테이블(``BIG_TABLES``)."""
    read = set(SQL_TABLE.findall(_code(sql)))
    return [t for t in BIG_TABLES if t in read]


def unbounded(sql: str, capped: bool = False) -> list[str]:
    """좁히지 않고 통째로 훑는 큰 전표 테이블 — 아래 셋이 다 없을 때만 낸다(통째로 훑는 SELECT 만 막고, 짚은 조회는 기간이 없어도 보낸다).

    - 기간 열(``PERIOD_COLUMNS``)을 값과 견줬다(=, 부등호, BETWEEN, IN, LIKE) — GROUP BY 에만 서거나 ``IS NOT NULL`` 은 아니다
    - 번호(``NUMBER_COLUMNS``)를 값으로 짚었다
    - 줄 수 끝이 있고(SQL 의 ROWNUM · FETCH FIRST, 또는 손이 붙이는 끝 — ``capped``) 끝까지 다 읽어야 서는 꼴(집계 · GROUP BY · ORDER BY ·
      DISTINCT)이 아니다 — 서버가 그 줄 수를 채우면 멈춘다. 건수 · 합계는 끝이 있어도 다 읽는다

    견준 자리가 WHERE 밖(ON)이어도 지나간다 — 그 틈은 서버의 줄 · 시한이 받친다."""
    code = _code(sql)
    if SQL_BOUND.search(code) or SQL_PICKED.search(code):
        return []
    if (capped or SQL_CAP.search(code)) and not SQL_WHOLE.search(code):
        return []
    return big_tables(sql)
