"""올라온 보고에서 짚은 「안 맞음」 하나가 정말 안 맞나 셈한다 — 식을 다시 셈해 맞거나 단위가 섞였으면 버리고, 반올림으로만 맞을 수 있으면 남기되 그렇다고 모델에게 말하고, 두 글을 맞댄 것이면 둘 다 자료에 있고 서로 달라야 남기며, 카드의 줄을 고치는 것은 `digging` 이 한다. 멀쩡한 보고의 흠을
지어내 사람이 보고한 분께 헛물음을 하는 일을 막는다. 글 두 덩이만 받고 파일 · 망에 닿지 않는다.

    row, why = checked("2절 표 합계 | 1,178 + 386 + 356 = 1,950 | 요약의 달성률도 함께 틀린다", 자료 글)
    # row — 사람이 읽는 한 줄 · 못 남기면 None 이고 why 가 까닭

적는 꼴은 둘이다(모델이 읽는 글은 `features/digging.md`):
- 셈 — 「<자리> | <식 = 적힌 값> | <말>」. 식의 숫자가 다 자료에 있고, 셈한 값이 적힌 값과 안 맞아야 남는다. 반올림된 수들이면 맞을 수도 있을 때는 남기고 까닭도 낸다
- 맞댐 — 「<자리> | 「<적힌 글>」 ↔ 「<다른 곳의 글>」(<어디>) | <말>」. 두 글이 다 자료에 있어야 남는다
"""

from __future__ import annotations

import ast
import re
from decimal import Decimal, DivisionByZero, InvalidOperation

import report_card as W

SPLIT = " | "
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SUM = re.compile(r"^(?P<left>[^=]+)=(?P<right>[^=]+)$")
PAIR = re.compile(r"^「(?P<a>[^」]+)」\s*↔\s*「(?P<b>[^」]+)」\s*(?:\((?P<where>.+)\))?$")
LEFT_CHARS = re.compile(r"^[\d\s.()+\-*/%]+$")   # 식에 드는 글자 — 쉼표 · 단위를 걷고 본다
UNITS = re.compile(r"(?<=\d)\s*(?:억\s*원|조\s*원|만\s*원|천\s*원|백만\s*원|억|만|원|t|톤|개|명|건|배)")
UNIT = re.compile(r"(?<=\d)\s*([^\s\d.,()+\-*/%=](?:[^\d.,()+\-*/%=]*[^\s\d.,()+\-*/%=])?)")   # 숫자 바로 뒤의 말 — 표에 없는 단위(kg · ℃)까지
MADE_UP = {Decimal(10) ** n for n in range(1, 9)} | {Decimal(12), Decimal(4)}   # 자료에 없어도 되는 수 — 단위를 맞추는 수와 달 · 분기의 수
HEADED = re.compile(r"^(?:1행:|## 시트)")

SCALES = {"조": 10 ** 12, "억": 10 ** 8, "천만": 10 ** 7, "백만": 10 ** 6, "만": 10 ** 4, "천": 10 ** 3}   # 크기를 바꾸는 말 — 긴 말이 앞이라 「천만」이 「천」으로 안 끊긴다
SCALE_WORDS = "|".join(SCALES)
SCALED = re.compile(rf"(?<=\d)\s*({SCALE_WORDS})\s*원?")     # 크기가 다른 단위 — 걷고 더하면 셈이 틀어진다
ROUNDED = "식의 수가 반올림된 값이면 {shown} 도 나올 수 있다"
MIXED = "단위가 섞였다 — 한 단위로 맞춰 적는다"
BAD_SHAPE, BAD_SUM = "「<자리> | <식> = <값> | <말>」의 칸 셋이 아니다", "식으로 못 읽었다 — 숫자와 + - × ÷ 로, 단위는 한 가지로 적는다"
NO_NUMBER, FITS, NO_QUOTE, SAME = ("자료에 없는 숫자다({x})", "셈하면 맞는다", "자료에 없는 글이다(「{x}」)", "두 글이 같다")


def checked(value: str, text: str) -> tuple[str | None, str]:
    """「안 맞음」 칸의 값 하나와 자료의 글 → (카드에 설 말, 까닭). 자료에 대어 정말 안 맞을 때만 말이 선다. 말과 까닭이 함께 서면 반올림 탓일 수도 있는 것이다."""
    parts = [p.strip() for p in value.split(SPLIT)]
    if len(parts) < 3 or not all(parts):
        return None, BAD_SHAPE
    spot, claim, said = parts[0], SPLIT.join(parts[1:-1]), parts[-1]
    pair = PAIR.match(claim)
    words, why = pair_words(pair, text) if pair else sum_words(claim, text)
    return (f"{spot} — {words} · {said}", why) if words else (None, why)


def plain(value: str) -> str:
    """자료에 안 대 본 「안 맞음」 칸의 값 → 사람이 읽는 한 줄 — 칸을 가르는 금과 화살표를 걷는다."""
    spot, *middle = [p.strip() for p in value.split(SPLIT)]
    pair = PAIR.match(middle[0]) if middle else None
    return " — ".join([spot, *([W.pair_words(pair["a"], pair["b"], pair["where"] or "다른 곳"), *middle[1:]] if pair else middle)])


# ── 셈 ────────────────────────────────────────────────────────────────────

Range = tuple[Decimal, Decimal]                  # 반올림된 수 하나가 될 수 있는 값의 아래 · 위


def sum_words(claim: str, text: str) -> tuple[str, str]:
    """「식 = 적힌 값」 → (셈한 값을 댄 말, 까닭). 셈한 값이 적힌 값의 자리에서 맞으면 말이 없고, 식의 수들이 반올림된 값일 때만 맞으면 말과 까닭을 함께 낸다 — 사람 수처럼 딱 떨어지는 수인지는 모델이 안다."""
    if len({scale for scale in SCALED.findall(claim)}) > 1 and not re.search(r"[*/×÷]", claim):
        return "", MIXED
    if (got := reckoned(claim)) is None:
        return "", BAD_SUM
    m, left, right = got
    known = numbers_in(text)
    missing = next((x for x in NUMBER.findall(m["left"] + " " + m["right"]) if (v := number(x)) not in known and v not in MADE_UP), None)
    if missing:
        return "", NO_NUMBER.format(x=missing)
    value, shown = span(m["left"], exact=True)[0], m["right"].strip()
    if right[0] <= value <= right[1] or like(value, shown) == like(span(m["right"], exact=True)[0], shown):
        return "", FITS
    return W.sum_words(shown, like(value, shown), m["left"].strip()), ROUNDED.format(shown=shown) if meet(left, right) else ""


def reckoned(claim: str) -> tuple[re.Match, Range, Range] | None:
    """「식 = 값」 → (고르게 한 글의 두 쪽 `left` · `right`, 식의 범위, 값의 범위) — 식으로 못 읽으면 None. 그 숫자가 자료에 있나는 부르는 쪽이 본다."""
    m = SUM.match(tidy(claim))
    if not m or not all(LEFT_CHARS.match(m[side].replace(",", "")) for side in ("left", "right")):
        return None
    try:
        return m, span(m["left"]), span(m["right"])
    except (ValueError, SyntaxError, InvalidOperation, DivisionByZero, ZeroDivisionError):
        return None


def meet(a: Range, b: Range) -> bool:
    """두 범위가 겹치나 — 겹치면 반올림 안에서 같은 값이다."""
    return a[0] <= b[1] and b[0] <= a[1]


def tidy(claim: str) -> str:
    """식의 글자를 고르게 — 곱하기 · 빼기 기호를 하나로, 숫자 뒤의 단위는 걷는다. 표에 없는 단위는 식에 한 가지만 섰을 때 걷는다 — 「t」와 「kg」를 걷고 더하면 셈이 틀어진다.
    크기를 바꾸는 말(「3천」)은 단위가 아니라 안 걷는다."""
    for a, b in (("×", "*"), ("÷", "/"), ("−", "-"), ("–", "-"), ("△", "-"), ("▲", "-"), ("≠", "=")):
        claim = claim.replace(a, b)
    known = UNITS.sub("", claim)
    units = {"".join(x.split()) for x in UNIT.findall(claim)}
    return UNIT.sub("", known) if len(units) == 1 and not units.pop().startswith(tuple(SCALES)) else known


def number(raw: str) -> Decimal:
    """「1,950.0」 → 수."""
    return Decimal(raw.replace(",", ""))


def numbers_in(text: str) -> set[Decimal]:
    """글에 든 숫자 전부 — 부호는 뗀다."""
    return {number(x) for x in NUMBER.findall(text)}


def span(expr: str, exact: bool = False) -> Range:
    """식의 값이 될 수 있는 범위 — 숫자마다 끝자리의 반만큼 흔들린다. `exact` 면 적힌 수 그대로 셈한 값이 두 끝이다. 덧셈 · 뺄셈 · 곱셈 · 나눗셈 · 괄호만 읽는다."""
    literals: list[Range] = []

    def hold(m: re.Match) -> str:
        value = number(m.group(1))
        half = Decimal(5).scaleb(value.as_tuple().exponent - 1)
        scale = Decimal(100) if m.group(2) else Decimal(1)
        fixed = exact or value in MADE_UP and not m.group(2)
        literals.append((value / scale, value / scale) if fixed else ((value - half) / scale, (value + half) / scale))
        return f"x{len(literals) - 1}"
    named = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(%?)", hold, expr)
    return walk(ast.parse(named.strip(), mode="eval").body, literals)


def walk(node: ast.AST, literals: list[Range]) -> Range:
    """식의 나무 한 마디의 범위."""
    if isinstance(node, ast.Name):
        return literals[int(node.id[1:])]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        low, high = walk(node.operand, literals)
        return (-high, -low) if isinstance(node.op, ast.USub) else (low, high)
    if isinstance(node, ast.BinOp):
        a, b = walk(node.left, literals), walk(node.right, literals)
        if isinstance(node.op, ast.Add):
            return a[0] + b[0], a[1] + b[1]
        if isinstance(node.op, ast.Sub):
            return a[0] - b[1], a[1] - b[0]
        if isinstance(node.op, ast.Mult):
            ends = [x * y for x in a for y in b]
            return min(ends), max(ends)
        if isinstance(node.op, ast.Div) and not b[0] <= 0 <= b[1]:
            ends = [x / y for x in a for y in b]
            return min(ends), max(ends)
    raise ValueError("모르는 식")


def like(value: Decimal, shown: str) -> str:
    """셈한 값을 적힌 값의 꼴로 — 소수 자리 · 백분율을 맞춘다."""
    m = NUMBER.search(shown)
    places = len(m.group().partition(".")[2]) if m else 0
    percent = "%" in shown
    return f"{value * 100 if percent else value:,.{places}f}" + ("%" if percent else "")


# ── 맞댐 ───────────────────────────────────────────────────────────────────

def pair_words(m: re.Match, text: str) -> tuple[str, str]:
    """두 글을 맞댄 말 — 둘 다 자료에 있고 서로 다를 때만."""
    a, b = m["a"].strip(), m["b"].strip()
    if tokens(a) == tokens(b):
        return "", SAME
    rows = lines_of(text)
    missing = next((x for x in (a, b) if not found(x, rows)), None)
    if missing:
        return "", NO_QUOTE.format(x=missing)
    return W.pair_words(a, b, (m["where"] or "다른 곳").strip()), ""


def tokens(quote: str) -> list[str]:
    """글을 맞댈 토막으로 — 빈칸 · 표의 금 · 문장 부호를 가르는 자리로 보고, 숫자의 쉼표는 걷는다."""
    return [t for raw in re.split(r"[\s|「」()·,:;—\"']+", re.sub(r"(?<=\d),(?=\d)", "", quote.replace("−", "-"))) if (t := raw.strip("."))]


def lines_of(text: str) -> list[str]:
    """맞댈 줄들 — 표의 줄은 그 표의 머리 행을 곁에 붙인다(사람은 「합계 매출 1,950」처럼 머리와 함께 부른다)."""
    out, head = [], ""
    for line in text.splitlines():
        head = line if HEADED.match(line) else head if line.strip() else ""
        out.append(" ".join(tokens(line + " " + (head if "|" in line else ""))))
    return out


def found(quote: str, rows: list[str]) -> bool:
    """그 글의 토막이 다 한 줄(표면 머리 행까지)에 있나 — 숫자 토막은 앞뒤에 다른 숫자가 안 붙은 것이라야 한다."""
    want = tokens(quote)
    return bool(want) and any(all(has(t, row) for t in want) for row in rows)


def has(token: str, row: str) -> bool:
    """그 줄에 그 토막이 있나."""
    if not re.search(r"\d", token):
        return token in row
    return re.search(rf"(?<![\d.]){re.escape(token)}(?!\.?\d)", row) is not None
