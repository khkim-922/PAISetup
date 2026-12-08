"""스타일시트 한 장을 나무(`html_tree`)의 요소마다 매긴다 — 브라우저의 캐스케이드를 그 시트가 쓰는 꼴만큼 따라 한다: 고른 규칙을
특이성 · 쓴 차례로 겹치고, 줄의 `style` 속성을 맨 위에 얹고, 사용자 정의 값(`--이름`)을 물려 `var()` 를 푼다. 메일 한 장(`render_mail`)이
보고 창의 `<style>` 을 요소마다의 꾸밈으로 옮기는 자다. 파일 · 망에 닿지 않는다.

    sheet = parse_sheet(css)                 # 규칙들 — `@media` 덩이는 건너뛴다(메일에는 창의 폭이 없다)
    styles = cascade(root, sheet)            # {id(요소): Style}

고르는 꼴 — 이름 · `*` · `#id` · `.class` · `[속성]` · `[속성="값"]`, 잇는 꼴 — 자손 · `>` · `+` · `~`, 가상 클래스 — `:root` ·
`:first-child` · `:last-child` · `:empty` · `:not()` · `:is()`. 사람의 손이 닿아야 서는 가상 클래스(`:hover` · `:focus-visible` 따위)는 안
맞는다 — 메일에는 그 순간이 없다. 가상 요소(`::before` 따위)가 든 규칙은 버린다 — 줄의 꾸밈으로 옮길 수 없다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from html_tree import Node

PART = re.compile(r"""
    (?P<comb>\s*[>+~]\s*|\s+)
  | (?P<tag>\*|[A-Za-z][\w-]*)
  | \#(?P<id>[\w-]+)
  | \.(?P<cls>[\w-]+)
  | \[(?P<attr>[\w-]+)(?:=(?P<val>"[^"]*"|'[^']*'|[^\]]+))?\]
  | ::(?P<elem>[\w-]+)
  | :(?P<pc>[\w-]+)(?:\((?P<arg>(?:[^()]|\([^()]*\))*)\))?
""", re.X)
VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)")
FONT_PX = 16.0                                  # 뿌리의 글자 크기 — 브라우저 기본
# 물려받는 꾸밈 가운데 메일이 표 칸마다 다시 대는 것 — 아웃룩 계열은 표에서 상속이 끊긴다
INHERITED = ("font-family", "font-size", "line-height", "color", "word-break", "overflow-wrap")


@dataclass
class Compound:
    """잇는 꼴 사이의 한 덩이 — 이름 · id · class · 속성 · 가상 클래스."""
    tag: str | None = None
    ids: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    attrs: list[tuple[str, str | None]] = field(default_factory=list)
    pseudos: list[tuple[str, list[list[tuple[str, Compound]]]]] = field(default_factory=list)


@dataclass
class Rule:
    """규칙 하나의 고르는 꼴 하나 — 덩이 사슬(왼쪽부터 · 각 덩이 앞의 잇는 꼴과 함께) · 출처(브라우저 기본 0 · 쓴 시트 1 — 출처가 특이성보다
    앞선다) · 특이성 · 시트 안의 차례 · 선언."""
    chain: list[tuple[str, Compound]]
    origin: int
    spec: tuple[int, int, int]
    order: int
    decls: list[tuple[str, str]]


@dataclass
class Style:
    """요소 하나의 매긴 꾸밈 — 이긴 선언(겹친 차례 · `var()` 를 푼 값) · 물려받는 값(`INHERITED` — 글자 크기는 px 로 푼 것) · 그 자리의
    사용자 정의 값(`--이름`)."""
    decls: list[tuple[str, str]]
    inherited: dict[str, str] = field(default_factory=dict)
    custom: dict[str, str] = field(default_factory=dict)

    def get(self, prop: str, default: str = "") -> str:
        """그 속성의 이긴 값 — 같은 이름의 마지막 선언."""
        return next((v for p, v in reversed(self.decls) if p == prop), default)


def split_top(text: str, sep: str) -> list[str]:
    """괄호 · 따옴표 밖의 `sep` 로 가른다."""
    out, depth, quote, start = [], 0, "", 0
    for i, ch in enumerate(text):
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == sep and depth == 0:
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return [s.strip() for s in out if s.strip()]


def parse_decls(text: str) -> list[tuple[str, str]]:
    """선언 덩이(`a: b; c: d`) → [(이름, 값)]. 이름은 작은 글자로."""
    out = []
    for part in split_top(text, ";"):
        name, sep, value = part.partition(":")
        if sep and name.strip():
            out.append((name.strip().lower(), value.strip()))
    return out


def parse_selector(text: str) -> list[tuple[str, Compound]] | None:
    """고르는 꼴 하나 → 덩이 사슬. 가상 요소가 들었거나 읽지 못하는 꼴이면 None."""
    chain: list[tuple[str, Compound]] = []
    comb, cur, at = "", None, 0
    while at < len(text):
        m = PART.match(text, at)
        if not m:
            return None
        at = m.end()
        if m.group("comb") is not None:
            if cur is not None:
                chain.append((comb, cur))
                cur = None
            comb = m.group("comb").strip() or " "
            continue
        if m.group("elem"):
            return None
        cur = cur or Compound()
        if m.group("tag"):
            cur.tag = m.group("tag").lower()
        elif m.group("id"):
            cur.ids.append(m.group("id"))
        elif m.group("cls"):
            cur.classes.append(m.group("cls"))
        elif m.group("attr"):
            val = m.group("val")
            cur.attrs.append((m.group("attr").lower(), val.strip("\"'") if val is not None else None))
        else:
            name, arg = m.group("pc").lower(), m.group("arg")
            inner = [parse_selector(s) for s in split_top(arg, ",")] if arg is not None else []
            if any(c is None for c in inner):
                return None
            cur.pseudos.append((name, inner))
    if cur is None:
        return None
    chain.append((comb, cur))
    return chain


def specificity(chain: list[tuple[str, Compound]]) -> tuple[int, int, int]:
    """(id, class · 속성 · 가상 클래스, 이름) — `:is()` · `:not()` 은 그 안에서 가장 높은 것."""
    a = b = c = 0
    for _, cp in chain:
        a, b, c = a + len(cp.ids), b + len(cp.classes) + len(cp.attrs), c + (1 if cp.tag and cp.tag != "*" else 0)
        for name, inner in cp.pseudos:
            if name in ("is", "not") and inner:
                x = max(specificity(s) for s in inner)
                a, b, c = a + x[0], b + x[1], c + x[2]
            else:
                b += 1
    return a, b, c


def parse_sheet(css: str, origin: int = 1) -> list[Rule]:
    """스타일시트 → 규칙들(고르는 꼴마다 하나 · 출처 `origin`). 주석과 `@` 덩이(`@media` 따위)는 건너뛴다."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules: list[Rule] = []
    at, order = 0, 0
    while True:
        open_at = css.find("{", at)
        if open_at < 0:
            return rules
        head, depth, end = css[at:open_at].strip(), 1, open_at + 1
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        body = css[open_at + 1:end - 1]
        at = end
        if head.startswith("@"):
            continue
        decls = parse_decls(body)
        for sel in split_top(head, ","):
            chain = parse_selector(sel)
            if chain is not None:
                rules.append(Rule(chain, origin, specificity(chain), order, decls))
            order += 1


def siblings_before(node: Node) -> list[Node]:
    """앞선 형제 요소들(가까운 것이 끝)."""
    if node.parent is None:
        return []
    els = node.parent.elements()
    return els[:next(i for i, e in enumerate(els) if e is node)]


def is_element(node: Node | None) -> bool:
    """문서 뿌리가 아닌 요소인가."""
    return node is not None and bool(node.tag)


def compound_matches(cp: Compound, node: Node) -> bool:
    """덩이 하나가 그 요소에 맞나."""
    if cp.tag not in (None, "*") and cp.tag != node.tag:
        return False
    if any(node.attrs.get("id") != i for i in cp.ids):
        return False
    have = node.classes()
    if any(c not in have for c in cp.classes):
        return False
    if any(a not in node.attrs or (v is not None and node.attrs[a] != v) for a, v in cp.attrs):
        return False
    return all(pseudo_matches(name, inner, node) for name, inner in cp.pseudos)


def pseudo_matches(name: str, inner: list, node: Node) -> bool:
    """가상 클래스 하나 — 사람의 손이 닿아야 서는 것과 모르는 것은 안 맞는다."""
    if name == "root":
        return node.parent is not None and not node.parent.tag
    if name == "first-child":
        return is_element(node.parent) and not siblings_before(node)
    if name == "last-child":
        return is_element(node.parent) and node.parent.elements()[-1] is node
    if name == "empty":
        return all(isinstance(c, str) and not c for c in node.children)
    if name == "not":
        return not any(chain_matches(s, len(s) - 1, node) for s in inner)
    if name == "is":
        return any(chain_matches(s, len(s) - 1, node) for s in inner)
    return False


def chain_matches(chain: list[tuple[str, Compound]], i: int, node: Node) -> bool:
    """사슬의 `i` 번째 덩이부터 왼쪽으로 — 그 요소와 그 둘레가 맞나."""
    if not is_element(node) or not compound_matches(chain[i][1], node):
        return False
    if i == 0:
        return True
    comb = chain[i][0]
    if comb == ">":
        return chain_matches(chain, i - 1, node.parent)
    if comb == "+":
        before = siblings_before(node)
        return bool(before) and chain_matches(chain, i - 1, before[-1])
    if comb == "~":
        return any(chain_matches(chain, i - 1, s) for s in siblings_before(node))
    up = node.parent
    while is_element(up):
        if chain_matches(chain, i - 1, up):
            return True
        up = up.parent
    return False


def resolve_vars(value: str, custom: dict[str, str]) -> str | None:
    """값 속의 `var()` 를 푼다 — 못 풀면 None(그 선언은 무효다)."""
    for _ in range(8):
        m = VAR.search(value)
        if not m:
            return value
        got = custom.get(m.group(1), m.group(2))
        if got is None:
            return None
        value = value[:m.start()] + got.strip() + value[m.end():]
    return None


def font_px(value: str, parent_px: float) -> float:
    """글자 크기 값 → px — px · em · % 만 푼다(다른 꼴이면 부모의 크기)."""
    m = re.fullmatch(r"(-?\d*\.?\d+)(px|em|%)", value.strip())
    if not m:
        return parent_px
    n = float(m.group(1))
    return n if m.group(2) == "px" else n * parent_px if m.group(2) == "em" else n * parent_px / 100


def rule_index(rules: list[Rule]) -> dict[str, list[Rule]]:
    """규칙을 맨 오른쪽 덩이의 열쇠 하나(class · id · 이름 · 없으면 빈 글)로 나눈다 — 그 열쇠가 없는 요소에는 대 보지 않는다."""
    out: dict[str, list[Rule]] = {}
    for r in rules:
        cp = r.chain[-1][1]
        key = f".{cp.classes[0]}" if cp.classes else f"#{cp.ids[0]}" if cp.ids else cp.tag if cp.tag not in (None, "*") else ""
        out.setdefault(key, []).append(r)
    return out


def matched(index: dict[str, list[Rule]], node: Node) -> list[tuple[str, str]]:
    """그 요소에 맞는 선언 — 고른 규칙을 (출처, 특이성, 차례)로 겹친 차례대로, 끝에 `style` 속성."""
    keys = ["", node.tag, *(f".{c}" for c in node.classes())] + ([f"#{node.attrs['id']}"] if node.attrs.get("id") else [])
    got = sorted((r for k in dict.fromkeys(keys) for r in index.get(k, []) if chain_matches(r.chain, len(r.chain) - 1, node)),
                 key=lambda r: (r.origin, r.spec, r.order))
    return [d for r in got for d in r.decls] + parse_decls(node.attrs.get("style") or "")


def styled(raw: list[tuple[str, str]], custom: dict[str, str], inherited: dict[str, str], px: float) -> tuple[Style, float]:
    """겹친 선언 하나 줄 → (그 요소의 Style, 그 글자 크기 px). 사용자 정의 값은 부모 것에 제 것을 얹고, 같은 이름의 선언은 마지막 것만
    남기며(앞뒤로 겹친 줄임 꼴 · 낱 꼴은 쓴 차례가 뜻이라 그 차례를 지킨다), 못 푸는 `var()` 의 선언은 버린다."""
    own = dict(custom)
    own.update((p, v) for p, v in raw if p.startswith("--"))
    decls: dict[str, str] = {}
    for p, v in raw:
        value = None if p.startswith("--") else resolve_vars(v, own)
        if value is not None:
            decls.pop(p, None)
            decls[p] = value
    size = font_px(decls["font-size"], px) if "font-size" in decls else px
    kept = dict(inherited)
    kept.update((p, decls[p]) for p in INHERITED if p in decls)
    kept["font-size"] = f"{size:g}px"
    return Style(list(decls.items()), kept, own), size


def cascade(root: Node, rules: list[Rule]) -> dict[int, Style]:
    """요소마다의 꾸밈 — {id(요소): Style}. 위에서 아래로 맞는 선언을 모아(`matched`) 매기고(`styled`) 물린다."""
    out: dict[int, Style] = {}
    index = rule_index(rules)

    def visit(node: Node, parent: Style, px: float) -> None:
        style, size = styled(matched(index, node), parent.custom, parent.inherited, px)
        out[id(node)] = style
        for child in node.elements():
            visit(child, style, size)

    for top in root.elements():
        visit(top, Style([]), FONT_PX)
    return out
