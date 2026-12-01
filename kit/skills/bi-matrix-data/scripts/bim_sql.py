"""보고서 SQL 을 클라이언트가 하듯 채운다 — 주석 걷기 · 조건 이름 찾기 · 값 채우기 · 바뀌었나를 묻는 감싸기. 서버에 닿지 않는다.

부르는 꼴::

    names = conditions(sql)                    # 그 SQL 이 받는 조건 이름(:VS_…) — 주석 안의 것은 안 센다
    text = bind(sql, {"VS_단위": "원", "VS_공장_내": "P1100;DUMMY"})   # 채운 SQL — 안 채운 조건이 남으면 Unbound
    probe = fingerprint(text, columns)         # 같은 행들이면 늘 같은 (줄 수, 해시) 두 칸을 내는 SELECT

채우는 규칙은 BI-Matrix 클라이언트(`SQLParsor.getExecuteSQL` · `bindQueryParam`)와 같다 — 주석을 걷고, `:VS_` 는 글자라
홑따옴표로 감싸고 안의 홑따옴표는 둘로 쓴다. 여러 값 조건은 보고서 조건 셀의 수식이 ``;`` 로 이은 글자로 짓고, 그 글자를 ``'a','b'``
꼴의 ``IN`` 목록으로 펴서 넣는다.
"""

from __future__ import annotations

import re

NAME = re.compile(r":(VS_\w+)")          # 이름 글자는 유니코드 낱말 글자 전부다 — 보고서가 한자(陽)도 쓴다
NAME_END = r"(?!\w)"                     # 이름 글자가 더 이어지면 다른 조건이다


class Unbound(Exception):
    """채우지 않은 조건이 SQL 에 남았다 — ``names`` 가 그 이름들이다."""

    def __init__(self, names: list[str]):
        super().__init__("안 채운 조건: " + ", ".join(names))
        self.names = names


def strip_comments(sql: str) -> str:
    """``--`` 줄 주석과 ``/* */`` 덩어리 주석을 걷는다 — 홑따옴표 글자 · 겹따옴표 이름 안과 ``/*+`` 힌트는 둔다. 덩어리 주석은 빈칸과 그
    안의 줄바꿈으로 바꾼다 — 오라클은 주석을 빈칸으로 읽어, 그냥 걷으면 앞뒤 낱말이 붙는다."""
    out, i, n = [], 0, len(sql)
    quote = ""
    while i < n:
        c = sql[i]
        if quote:
            out.append(c)
            quote = "" if c == quote else quote
            i += 1
        elif c in "'\"":
            out.append(c)
            quote = c
            i += 1
        elif sql.startswith("--", i):
            end = sql.find("\n", i)
            i = n if end < 0 else end
        elif sql.startswith("/*", i) and not sql.startswith("/*+", i):
            end = sql.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(" " + "\n" * sql.count("\n", i, end))
            i = end
        else:
            out.append(c)
            i += 1
    return "".join(out).strip()


def conditions(sql: str) -> list[str]:
    """SQL 이 받는 조건 이름 — 주석을 걷은 뒤 ``:VS_…`` 를 나온 차례대로 한 번씩."""
    return list(dict.fromkeys(NAME.findall(strip_comments(sql))))


def literal(value: str) -> str:
    """값 하나의 SQL 글자 — ``;`` 로 이었으면 ``'a','b'`` 목록, 아니면 ``'a'``."""
    parts = value.split(";") if ";" in value else [value]
    return ",".join("'" + p.strip().replace("'", "''") + "'" for p in parts)


def bind(sql: str, values: dict) -> str:
    """주석을 걷고 조건마다 값을 채운 SQL — 이름은 ``VS_…`` 로 받는다(앞의 쌍점 없이). 이름 뒤에 이름 글자가 이어지면 그 자리가 아니라서
    ``VS_공장`` 이 ``VS_공장_내`` 의 머리를 먹지 않는다. 채우지 않은 조건이 남으면 ``Unbound``."""
    text = strip_comments(sql)
    for name, value in values.items():
        text = re.sub(":" + re.escape(name) + NAME_END, lambda _m, v=literal(str(value)): v, text)
    left = list(dict.fromkeys(NAME.findall(text)))
    if left:
        raise Unbound(left)
    return text


def _ident(column: str) -> str:
    return '"' + column.replace('"', '""') + '"'


def fingerprint(sql: str, columns: list[str]) -> str:
    """채운 SQL 을 감싸 ``N``(줄 수) · ``H``(행 해시의 합을 글자로)를 내는 SELECT — 행의 차례와 상관없이 같은 행들이면 같은 값이다. 행
    해시는 열마다의 해시를 이은 글의 해시다 — 열 값을 그대로 이으면 넓은 보고서에서 한 줄 글자 한도(4000)를 넘는다. 빈 값은 ``~`` 로 갈라
    빈 글자와 다르게 센다. 합은 글자로 내 큰 수의 자리를 안 잃는다. 열 이름은 보고서가 낸 그대로 겹따옴표로 감싼다(한글 별칭)."""
    parts = " || ',' || ".join(f"NVL(TO_CHAR(ORA_HASH({_ident(c)})), '~')" for c in columns)
    return f"SELECT COUNT(*) AS N, TO_CHAR(SUM(ORA_HASH({parts}))) AS H FROM ({sql})"


def no_rows(sql: str) -> str:
    """채운 SQL 의 열만 받는 SELECT — 서버가 열 정의를 내고 줄은 안 낸다."""
    return f"SELECT * FROM ({sql}) WHERE 1 = 0"
