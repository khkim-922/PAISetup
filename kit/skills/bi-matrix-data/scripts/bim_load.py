"""파일 원장의 표 하나를 읽는다 — BI-Matrix 를 거치지 않은 숫자(계획 · 목표처럼 문서에 든 것)의 CSV 한 장에서 달 표기 · 콤마 든 금액 · 빈 칸을 알아보고 달마다 가른 줄로 낸다. 망 · 원장에 닿지 않는다.

부르는 꼴::

    t = read_table(path)              # CSV 에 _month 열이 있으면 그 값대로 달을 가른다
    t = read_table(path, "202701")    # _month 열이 없으면 줄 전부가 그 달이다
    t = read_table(path, text={"계정"})  # 그 이름의 열은 수처럼 보여도 글이다(같은 원장 파일에서 글인 열)
    t.columns · t.types · t.months    # 열(_month 빼고) · 열마다 "num" | "text" · 달(YYYYMM) → 줄 목록

CSV 는 UTF-8(BOM 이 있어도 된다)이고 첫 줄이 열 이름이다. 열의 값이 빈 칸(엑셀이 0 을 적는 「-」도 빈 칸이다)을 빼고 다 수(천 단위
쉼표 · 앞뒤 빈칸이 있어도)면 수 열이다 — 엑셀이 내보낸 「1,234」 가 글자로 남으면 원장의 SUM 이 쉼표 앞만 더해 조용히 작아진다. 그래서
쉼표 든 수가 있는데 수가 아닌 값이 섞인 열은 거절한다. 앞이 0 인 수(「0000410100」)가 든 열은 코드라 글이다 — 수로 넣으면 0 이 빠진다.
"""

from __future__ import annotations

import csv
import pathlib
import re
from dataclasses import dataclass, field

MONTH_COLUMN = "_month"
MONTH_VALUE = re.compile(r"\s*(\d{4})\s*(?P<sep>[-./_년]?)\s*(\d{1,2})\s*(?:월\s*(?:\d{1,2}\s*일)?|(?P=sep)(?<=[-./])\s*\d{1,2}\.?(?:[\sT].*)?|\.0?)?\s*")
# 「202701」 · 「2027-01」 · 「2027. 1.」 · 「2027년 1월」 · 「2027년 1월 31일」 · 「2027-01-31 00:00:00」. 뒤에 다른 말이 붙으면 달이 아니다 — 「2027 1분기」 ·
# 「2027.1-3」을 1 월로 읽으면 분기 · 기간의 숫자가 한 달에 앉는다
NUMBER = re.compile(r"^\s*[-+]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?\s*$")
CODE = re.compile(r"^\s*0\d")   # 앞이 0 인 수 — 코드다
EMPTY = {"", "-"}                # 빈 칸 — 엑셀은 회계 서식의 0 을 「-」 로 내보낸다


class BadTable(Exception):
    """표를 원장에 넣을 꼴이 아니다 — 말이 무엇을 고칠지 든다."""


@dataclass
class Table:
    columns: list
    types: list
    months: dict = field(default_factory=dict)   # 달(YYYYMM) → 줄(열 차례의 값 목록)


def _month(text: str, where: str) -> str:
    m = MONTH_VALUE.fullmatch(text or "")
    if not m or not 1 <= int(m.group(3)) <= 12:
        raise BadTable(f"{where} 의 {MONTH_COLUMN} 값 {text!r} 가 달이 아니다 — 한 달을 YYYYMM · YYYY-MM · 「YYYY년 M월」 꼴로 쓴다")
    return f"{m.group(1)}{int(m.group(3)):02d}"


def _kind(name: str, values: list) -> str:
    """열 하나의 꼴 — 빈 칸을 빼고 다 수면 "num", 아니면 "text". 앞이 0 인 수가 있으면 "text". 쉼표 든 수와 수 아닌 값이 섞였으면
    ``BadTable``(어느 값을 고칠지 댄다)."""
    filled = [(n, v) for n, v in values if v.strip() not in EMPTY]
    odd = [(n, v) for n, v in filled if not NUMBER.match(v)]
    if odd and any("," in v for _, v in filled if NUMBER.match(v)):
        n, v = odd[0]
        raise BadTable(f"{name} 열은 수인데 {n} 째 줄의 {v!r} 가 수가 아니다 — 빈 칸으로 두거나 수로 고친다")
    return "num" if filled and not odd and not any(CODE.match(v) for _, v in filled) else "text"


def _cell(value: str, kind: str):
    if value.strip() in EMPTY:
        return None
    return float(value.replace(",", "")) if kind == "num" else value


def read_table(path: pathlib.Path, month: str | None = None, text: set = frozenset()) -> Table:
    """CSV 한 장 → ``Table``. ``month``(YYYYMM)를 주면 줄 전부가 그 달이고, 안 주면 ``_month`` 열의 값대로 가른다. ``text`` 에 든 이름의 열은
    늘 글이다. 둘 다이거나 둘 다 아니거나, 열 이름이 비거나 겹치거나, 줄이 머리보다 길거나, 줄이 없으면 ``BadTable``."""
    with pathlib.Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if len(rows) < 2:
        raise BadTable(f"{path} 에 열 이름 줄과 값 줄이 없다")
    head, body = [h.strip() for h in rows[0]], [r for r in rows[1:] if any(c.strip() for c in r)]
    if not all(head) or len(set(head)) != len(head):
        raise BadTable(f"{path} 의 열 이름이 비었거나 겹친다 — {head}")
    has_month = MONTH_COLUMN in head
    if has_month == (month is not None):
        raise BadTable(f"달은 CSV 의 {MONTH_COLUMN} 열이나 --month 가운데 하나로만 준다")
    for n, r in enumerate(body, start=2):
        if any(c.strip() for c in r[len(head):]):
            raise BadTable(f"{n} 째 줄의 칸이 열 이름보다 많다 — 쉼표 든 수는 따옴표로 감싼다(「\"1,200,000\"」)")
    body = [r[:len(head)] + [""] * (len(head) - len(r)) for r in body]
    at = head.index(MONTH_COLUMN) if has_month else None
    keep = [i for i in range(len(head)) if i != at]
    kinds = ["text" if head[i] in text else _kind(head[i], [(n, r[i]) for n, r in enumerate(body, start=2)]) for i in keep]
    table = Table([head[i] for i in keep], kinds)
    for n, r in enumerate(body, start=2):
        m = _month(r[at], f"{n} 째 줄") if has_month else month
        table.months.setdefault(m, []).append([_cell(r[i], k) for i, k in zip(keep, kinds)])
    return table
