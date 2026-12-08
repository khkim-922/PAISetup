"""매긴 꾸밈(`css_cascade.Style`)을 요소마다의 style 속성으로 박는다 — 메일 프로그램은 `<style>` 을 거르고 줄의 style 과 HTML 속성은 남긴다.
메일에서 뜻 없는 꾸밈과 메일 프로그램이 못 푸는 값은 빼고, 길이(px)는 한 비(`MAIL_SCALE`)로 줄이며, 속성은 메일에 실을 것만 남긴다. 파일 · 망에
닿지 않는다.

    write(main, styles)          # 나무를 고친다
    style_attr(decls)            # 선언들 → 줄의 style 값
"""

from __future__ import annotations

import re

from css_cascade import Style
from html_tree import Node

MAIL_SCALE = 0.9                               # 창의 꾸밈 길이(px)를 메일에서 줄이는 비 — 1px 선은 그대로 둔다
ROUND_PX = 999                                 # 이만큼 넘는 px 는 길이가 아니라 「끝까지 둥글게」(9999px)의 뜻이라 안 줄인다
PX = re.compile(r"(-?\d*\.?\d+)px")
SEMANTIC = frozenset("section header footer main nav aside details summary article".split())   # 메일 프로그램이 모를 수 있어 div 로 쓴다
# 메일에서 뜻이 없거나 메일 프로그램이 안 받는 꾸밈 — 움직임 · 손이 닿는 순간 · 띄워 놓기 · 짜임(표가 대신 든다)
DROP_PROPS = frozenset(("transition", "cursor", "scroll-margin-top", "scroll-behavior", "outline", "outline-offset", "resize", "field-sizing",
                        "accent-color", "position", "top", "left", "right", "bottom", "z-index", "-webkit-text-size-adjust", "grid-template-columns",
                        "gap", "row-gap", "column-gap", "align-items", "justify-content", "flex-direction", "flex-wrap", "flex", "flex-basis",
                        "flex-grow", "flex-shrink", "align-self", "order"))
SIZED = ("width", "height", "min-width", "max-width", "min-height", "max-height")   # 이것이 있을 때만 box-sizing 이 그림을 바꾼다
SHORTHANDS = frozenset(("margin", "padding", "background", "list-style"))   # 제 낱 꼴(`margin-top` 따위)을 다 덮는 줄임 꼴
TABLE_KEEP = ("width", "cellpadding", "cellspacing", "border", "role", "colspan")   # 표 · 칸에서 남기는 속성 — 표의 짜임
LINK_KEEP = ("href", "target", "rel")          # 창의 메일 링크(`data-mail`)에서 남기는 속성


def scaled(value: str) -> str:
    """값 속의 px 길이를 `MAIL_SCALE` 로 — 1px 이하(가는 선)와 「끝까지 둥글게」의 큰 값(`ROUND_PX` 이상)은 그대로."""
    def one(m: re.Match) -> str:
        n = float(m.group(1))
        return m.group(0) if abs(n) <= 1 or abs(n) >= ROUND_PX else f"{round(n * MAIL_SCALE, 1):g}px"
    return PX.sub(one, value)


def style_attr(decls: list[tuple[str, str]]) -> str:
    """선언들 → 줄의 style 값 — 메일에서 뜻 없는 꾸밈(`DROP_PROPS`)과 메일 프로그램이 못 푸는 값(`calc()` · `var()`)은 빼고 길이를 줄인다."""
    sized = any(p in SIZED for p, _ in decls)
    keep = [(p, v) for p, v in decls if p not in DROP_PROPS and "calc(" not in v and "var(" not in v and (p != "box-sizing" or sized)]
    # 뒤에 선 줄임 꼴(margin 따위)이 덮는 앞의 낱 꼴(margin-top 따위)은 뺀다 — 그림은 같고 글만 준다
    keep = [(p, v) for i, (p, v) in enumerate(keep) if not any(q in SHORTHANDS and p.startswith(q + "-") for q, _ in keep[i + 1:])]
    return "".join(f"{p}:{scaled(v)};" for p, v in keep)


def kept_attrs(n: Node) -> dict[str, str | None]:
    """메일에 남길 속성 — 창의 메일 링크는 주소 · 여는 자리, 표 · 칸은 짜임, 나머지는 없다. 사람 주소 · 회의실 · 결재 문서의 id(title) ·
    data-* · id · class · aria-* 는 남지 않는다."""
    if n.tag == "a" and "data-mail" in n.attrs:
        return {k: n.attrs[k] for k in LINK_KEEP if k in n.attrs}
    return {k: v for k, v in n.attrs.items() if k in TABLE_KEEP} if n.tag in ("table", "td") else {}


def cell_width(n: Node, style: str) -> dict[str, str]:
    """표 칸의 폭 속성 — 줄인 style 의 px 폭을 그대로(아웃룩 계열은 style 의 폭보다 이 속성을 따른다). 칸이 아니거나 px 폭이 없으면 없다."""
    got = re.search(r"(?:^|;)width:(\d+(?:\.\d+)?)px;", style) if n.tag == "td" else None
    return {"width": f"{round(float(got.group(1))):d}"} if got else {}


def mail_tag(n: Node, link: bool) -> str:
    """메일에 쓸 요소 이름 — 창의 메일 링크(`link`)가 아닌 링크(창 안의 닻)는 글(span)로, HTML5 의 묶음 요소는 div 로, 나머지는 그대로."""
    if n.tag == "a":
        return "a" if link else "span"
    return "div" if n.tag in SEMANTIC else n.tag


def write(root: Node, styles: dict[int, Style]) -> None:
    """나무에 메일의 꼴을 박는다 — 요소마다 이름(`mail_tag`) · 남길 속성(`kept_attrs` · `cell_width`) · 매긴 꾸밈의 style(`style_attr`)."""
    for n in list(root.walk()):
        keep = kept_attrs(n)
        style = style_attr(styles[id(n)].decls) if id(n) in styles else ""
        n.tag = mail_tag(n, bool(keep))
        n.attrs = keep | cell_width(n, style) | ({"style": style} if style else {})
