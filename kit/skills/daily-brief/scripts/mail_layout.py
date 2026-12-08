"""칸을 나란히 세우는 꾸밈(grid · flex)을 표로 낮춘다 — 메일 프로그램(Gmail · 아웃룩)은 grid 를 못 그리고 flex 를 반쯤만 그린다. 매긴
꾸밈(`css_cascade.Style`)을 읽어 칸 목록(`grid-template-columns`) · 틈(`gap`) · 줄 맞춤(`align-items`)을 표 칸의 폭 · 여백 · 맞춤으로 옮기고,
세로로만 쌓는 것(flex 세로 · 한 칸짜리 grid)은 틈을 위 여백으로 바꿔 그냥 쌓는다. 어느 상자를 낮출지는 상자의 이름이 아니라 그 꾸밈이
정한다 — 창에 새 칸 짜임이 생겨도 메일에서 같은 길로 표가 된다. 파일 · 망에 닿지 않는다.

    lower(main, styles)          # 나무를 고친다 — 새 표 · 줄 · 칸의 꾸밈도 `styles` 에 든다
"""

from __future__ import annotations

import re

from css_cascade import Style, split_top
from html_tree import Node

GRID, FLEX = ("grid", "inline-grid"), ("flex", "inline-flex")
TABLE_ATTRS = {"width": "100%", "cellpadding": "0", "cellspacing": "0", "border": "0", "role": "presentation"}
INLINE_TAGS = frozenset("a span strong b em i code q small".split())   # 꾸밈 없이는 줄 안에 서는 요소 — 칸의 아이가 되면 상자로 선다
LIST_TAGS, ITEM_TAGS = frozenset(("ul", "ol", "dl")), frozenset(("li", "dt", "dd"))   # 표로 낮춘 목록과 그 줄 — 표를 품으면 div 로 쓴다
FIXED = re.compile(r"-?\d*\.?\d+(px|em|rem)")
FR = re.compile(r"\d*\.?\d*fr")
ALIGN = {"center": "middle", "flex-end": "bottom", "end": "bottom"}   # 줄 맞춤 → 칸의 세로 맞춤(나머지는 위)


class Track:
    """칸 하나의 폭 — 고정 폭(`width`) · 남는 폭을 나눠 갖나(`grow`) · 글을 한 줄로 두나(`nowrap` — max-content) · 가장 좁은 폭(`least` —
    minmax 의 아래 값)."""

    def __init__(self, width: str = "", grow: bool = False, nowrap: bool = False, least: str = ""):
        self.width, self.grow, self.nowrap, self.least = width, grow, nowrap, least


def tracks_of(value: str) -> list[Track]:
    """`grid-template-columns` 값 → 칸들. `repeat(N, …)` 은 펼친다. 읽지 못하는 꼴은 남는 폭을 나눠 갖는 칸이다."""
    words: list[str] = []
    for w in split_top(value, " "):
        m = re.fullmatch(r"repeat\(\s*(\d+)\s*,(.*)\)", w)
        words += split_top(m.group(2), " ") * int(m.group(1)) if m else [w]
    out = []
    for w in words:
        m = re.fullmatch(r"minmax\((.*)\)", w)
        lo, hi = (split_top(m.group(1), ",") + ["", ""])[:2] if m else (w, w)
        if FR.fullmatch(hi):
            out.append(Track(grow=True))
        elif hi == "max-content":
            out.append(Track(nowrap=True, least=lo if FIXED.fullmatch(lo) else ""))
        elif FIXED.fullmatch(hi):
            out.append(Track(width=hi))
        else:
            out.append(Track(grow=True))
    return out


def gaps_of(st: Style) -> tuple[str, str]:
    """(줄 틈, 칸 틈) — `gap` 의 한 값 · 두 값과 `row-gap` · `column-gap`."""
    parts = st.get("gap").split()
    row, col = (parts + parts)[:2] if parts else ("", "")
    return st.get("row-gap", row), st.get("column-gap", col)


def fit_item(node: Node, track: Track, styles: dict[int, Style]) -> None:
    """칸의 아이가 된 요소를 칸에 맞춘다 — 줄 안 요소는 상자로 세우고(grid · flex 의 아이는 상자로 선다 — 그래야 폭 · 높이가 먹는다), 목록의
    줄(`ITEM_TAGS`)은 div 로 쓴다(표 칸 안의 li · dt · dd 는 목록 밖에 선다). 고정 폭 칸이면 아이도 그 폭이다 — 자라는 칸이 100% 를 가지면 표는
    고정 폭 칸을 그 안 글의 가장 좁은 폭까지 줄인다. 가장 좁은 폭이 있는 칸이면 아이가 그 폭 아래로 안 준다."""
    st = styles[id(node)]
    if node.tag in INLINE_TAGS and st.get("display") in ("", "inline", "inline-block"):
        st.decls.append(("display", "block"))
    if node.tag in ITEM_TAGS:
        node.tag = "div"
    if track.width and not st.get("width"):
        st.decls.append(("width", track.width))
    if track.least and not st.get("min-width"):
        st.decls.append(("min-width", track.least))


def cell(parent_style: Style, width: str, nowrap: bool, valign: str, pad: list[tuple[str, str]], styles: dict[int, Style]) -> Node:
    """표 칸 하나 — 세로 맞춤 · 폭 · 틈의 여백, 그리고 물려받는 글꼴을 다시 댄다(아웃룩 계열은 표에서 상속이 끊긴다)."""
    td = Node("td")
    decls = [("vertical-align", valign)] + ([("width", width)] if width else []) + ([("white-space", "nowrap")] if nowrap else []) + pad
    styles[id(td)] = Style(decls + list(parent_style.inherited.items()))
    return td


def table_of(rows: list[list[Node]], tracks: list[Track], st: Style, styles: dict[int, Style]) -> Node:
    """칸들을 줄마다 표로 — 고정 폭 칸은 그 폭, 남는 폭을 나눠 갖는 칸은 그 몫의 %(고정 폭이 하나라도 있으면 100% 를 그 칸들이 나눈다)."""
    row_gap, col_gap = gaps_of(st)
    valign = ALIGN.get(st.get("align-items"), "top")
    growers = [t for t in tracks if t.grow]
    share = f"{100 / len(growers):g}%" if growers else ""
    table = Node("table", TABLE_ATTRS)
    styles[id(table)] = Style([])
    for r, items in enumerate(rows):
        tr = table.append(Node("tr"))
        styles[id(tr)] = Style([])
        for c, item in enumerate(items):
            t = tracks[c]
            pad = ([("padding-left", col_gap)] if c and col_gap else []) + ([("padding-top", row_gap)] if r and row_gap else [])
            td = tr.append(cell(st, t.width or (share if t.grow else ""), t.nowrap, valign, pad, styles))
            item.remove()
            td.append(item)
            fit_item(item, t, styles)
    return table


def stack(items: list[Node], gap: str, styles: dict[int, Style]) -> None:
    """세로로만 쌓는 상자 — 아이 사이 틈을 뒤 아이의 위 여백으로."""
    for item in items[1:] if gap else []:
        styles[id(item)].decls.append(("margin-top", gap))


def flex_tracks(items: list[Node], styles: dict[int, Style]) -> list[Track]:
    """flex 가로의 아이마다 칸 — 자라는 아이(`flex: 1` 따위)는 남는 폭을, 고정 폭 아이는 그 폭을."""
    out = []
    for it in items:
        st = styles[id(it)]
        flex = st.get("flex") or st.get("flex-grow")
        grow = bool(flex) and flex.split()[0] not in ("none", "0", "auto", "initial")
        width = st.get("width")
        out.append(Track(width=width if FIXED.fullmatch(width or "") and not grow else "", grow=grow))
    return out


def as_table(node: Node, rows: list[list[Node]], tracks: list[Track], st: Style, styles: dict[int, Style]) -> None:
    """상자의 아이들을 표 하나로 갈아 넣는다 — 목록(`LIST_TAGS`)이었으면 div 로 쓴다(표를 품은 목록은 목록이 아니다)."""
    node.children = [c for c in node.children if not isinstance(c, Node)]
    node.append(table_of(rows, tracks, st, styles))
    if node.tag in LIST_TAGS:
        node.tag = "div"


def settle_display(node: Node, st: Style, display: str) -> None:
    """낮춘 상자의 `display` — 줄 안 꼴이었으면 줄 안 상자, 아니면 상자. 목록의 줄(li)은 제 기본에 둔다."""
    st.decls = [(p, v) for p, v in st.decls if p != "display"]
    if node.tag != "li":
        st.decls.append(("display", "inline-block" if display.startswith("inline") else "block"))


def lower(root: Node, styles: dict[int, Style]) -> None:
    """나무 안의 grid · flex 상자를 다 낮춘다 — 가로로 둘 넘게 서는 것은 표로(`as_table`), 세로로만 쌓는 것은 틈을 여백으로(`stack`). 글이 바로
    든 상자와 아이가 하나뿐인 상자는 짜임 없이 그대로 선다. 낮춘 상자의 `display` 는 `settle_display` 가 고친다."""
    for node in list(root.walk()):
        st = styles.get(id(node))
        display = st.get("display") if st else ""
        if display not in GRID + FLEX:
            continue
        items = node.elements()
        loose_text = any(isinstance(c, str) and c.strip() for c in node.children)
        column = display in FLEX and st.get("flex-direction").startswith("column")
        tracks = tracks_of(st.get("grid-template-columns")) if display in GRID else flex_tracks(items, styles)
        if column or (display in GRID and len(tracks) <= 1):
            stack(items, gaps_of(st)[0], styles)
        elif len(items) > 1 and not loose_text:
            as_table(node, [items[i:i + len(tracks)] for i in range(0, len(items), len(tracks))], tracks, st, styles)
        settle_display(node, st, display)
