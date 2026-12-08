"""메일 한 장의 평문 짝 — 깎고 표로 낮춘 나무(`html_tree`)와 매긴 꾸밈(`css_cascade.Style`)에서 줄을 읽는다. 상자마다 그 안의 줄 안 글을 한
줄로, 목록의 줄은 「- 」, 큰 절 머리는 빈 줄 뒤 「■ 」, 표 줄은 한 줄짜리 앞 칸(번호 · 이름표)을 다음 칸의 첫 줄 앞에 붙인다. 파일 · 망에 닿지
않는다.

    text = plain_of(main, styles)
"""

from __future__ import annotations

from css_cascade import Style
from html_tree import Node

BLOCK_TAGS = frozenset("div p h1 h2 h3 ul ol li dl dt dd table tr td section header footer main nav aside details summary".split())


def plain_of(root: Node, styles: dict[int, Style]) -> str:
    """나무 → 평문 짝(끝에 줄바꿈 하나)."""
    return "\n".join(lines_of(root, styles)).strip("\n") + "\n"


def is_block(node: Node, styles: dict[int, Style]) -> bool:
    """상자로 서나 — 매긴 `display` 가 있으면 그것, 없으면 요소의 기본."""
    shown = styles[id(node)].get("display") if id(node) in styles else ""
    return shown not in ("inline", "inline-block") if shown else node.tag in BLOCK_TAGS


def lines_of(node: Node, styles: dict[int, Style]) -> list[str]:
    """그 요소 안의 줄 — 줄 안 글은 이어 한 줄로, 상자 · `<br>` 에서 끊는다."""
    out: list[str] = []
    run: list[str] = []

    def flush() -> None:
        words = " ".join("".join(run).split())
        if words:
            out.append(words)
        run.clear()

    for c in node.children:
        if isinstance(c, str):
            run.append(c)
        elif c.tag == "br":
            flush()
        elif is_block(c, styles):
            flush()
            out.extend(row_lines(c, styles) if c.tag == "tr" else block_lines(c, styles))
        else:                                      # 줄 안 상자(표지 · 종류)는 제 둘레의 여백 대신 빈칸으로 떼어 둔다
            gap = " " if id(c) in styles and styles[id(c)].get("display") == "inline-block" else ""
            run.append(gap + " ".join(lines_of(c, styles)) + gap)
    flush()
    return out


def block_lines(node: Node, styles: dict[int, Style]) -> list[str]:
    """상자 하나의 줄 — 목록의 줄과 큰 절 머리에 표를 단다."""
    lines = lines_of(node, styles)
    if node.tag == "li" and lines:
        return ["- " + lines[0]] + ["  " + ln for ln in lines[1:]]
    if node.tag == "h2" and lines:
        return ["", "■ " + " ".join(lines)]
    return lines


def row_lines(tr: Node, styles: dict[int, Style]) -> list[str]:
    """표 줄 하나 — 칸마다의 줄을 잇되 한 줄짜리 앞 칸(번호 · 이름표)은 다음 칸의 첫 줄 앞에 붙인다."""
    out: list[str] = []
    lead: list[str] = []
    cells = [lines_of(td, styles) for td in tr.elements()]
    for i, lines in enumerate(cells):
        if len(lines) == 1 and i < len(cells) - 1:
            lead.append(lines[0])
            continue
        if lines:
            lines = [" ".join(lead + [lines[0]])] + lines[1:]
            lead = []
        out += lines
    return out + ([" ".join(lead)] if lead else [])
