"""올라온 보고의 카드에서 비서가 짚은 것을 읽어 HTML 로 세운다(`doubts_part` · `reads_part`). 대 본 말을 짓는 손(`unattended/doubts.py`)이 이 파일의 꼴(`sum_words` · `pair_words`)로 적고, 그 꼴이
아닌 줄은 적힌 글 그대로 선다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import html
import re

DOUBT_FIELD, SINCE_FIELD, AGAINST_FIELD, ASK_FIELD = "안 맞음", "달라진 것", "반대로 보면", "물으실 것"
READ_FIELDS = (SINCE_FIELD, AGAINST_FIELD, ASK_FIELD)   # 표 밑에 이어 서는 차례
FIELDS = (DOUBT_FIELD, *READ_FIELDS)
DOUBTS_HEAD = ("안 맞는 자리", "적힌 것", "대 보면", "왜 보셔야 하나")
SIGNS = {"-": "−", "*": "×", "/": "÷"}
SUM = re.compile(r"^(?P<spot>.+?) — 적힌 값 (?P<said>.+?) · 셈하면 (?P<found>[^(]+)\((?P<how>.+?)\) · (?P<why>.+)$")
PAIR = re.compile(r"^(?P<spot>.+?) — 「(?P<said>[^」]+)」인데 (?P<how>.+?)에는 「(?P<found>[^」]+)」 · (?P<why>.+)$")


def sum_words(said: str, found: str, how: str) -> str:
    """셈이 안 맞는 줄의 말 — 적힌 값 · 셈한 값 · 그 식."""
    return f"적힌 값 {said} · 셈하면 {found}({by_hand(how)})"


def by_hand(how: str) -> str:
    """식을 사람이 쓰는 꼴로 — 곱하기 · 나누기 · 빼기의 기호와 천 단위 쉼표."""
    how = re.sub(r"(?<![\d.,])\d{4,}(?![\d,])", lambda m: f"{int(m[0]):,}", how)
    how = re.sub(r"(?<=[\d)%])\s*([-+*/])\s*(?=[\d(-])", lambda m: f" {SIGNS.get(m[1], m[1])} ", how)
    return re.sub(r"(?<!\S)\(?-(?=\d)", lambda m: m[0].replace("-", "−"), how)


def pair_words(said: str, found: str, where: str) -> str:
    """두 글이 안 맞는 줄의 말 — 적힌 글 · 다른 곳의 글 · 그곳."""
    return f"「{said}」인데 {where}에는 「{found}」"


def doubt_row(value: str) -> str:
    """「안 맞음」 한 줄 → 표의 한 줄. 꼴이 다르면 적힌 글이 한 칸으로 선다."""
    e = html.escape
    if m := SUM.match(value) or PAIR.match(value):
        return (f'<tr><td>{e(m["spot"])}</td><td>{e(m["said"])}</td><td><b>{e(m["found"].strip())}</b> <small>{e(m["how"])}</small></td>'
                f'<td>{e(m["why"])}</td></tr>')
    return f'<tr><td colspan="{len(DOUBTS_HEAD)}">{e(value)}</td></tr>'


def doubts_part(facts: list[tuple[str, str]]) -> str:
    """「안 맞음」들의 표 — 없으면 빈 글."""
    rows = "".join(doubt_row(v) for k, v in facts if k == DOUBT_FIELD)
    head = "".join(f"<th>{x}</th>" for x in DOUBTS_HEAD)
    return f'<div class="scroll"><table class="doubts"><tr>{head}</tr>{rows}</table></div>' if rows else ""


def reads_part(facts: list[tuple[str, str]], ink) -> str:
    """나머지 짚은 것 — 이름마다 한 줄, 물으실 것이 여럿이면 그 아래로 잇는다. 없으면 빈 글."""
    rows = [(name, [ink.inline(v) for k, v in facts if k == name]) for name in READ_FIELDS]
    said = "".join(f"<dt>{name}</dt><dd>{''.join(f'<p>{x}</p>' for x in words)}</dd>" for name, words in rows if words)
    return f'<dl class="reads">{said}</dl>' if said else ""
