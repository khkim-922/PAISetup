"""HTML 한 장을 고칠 수 있는 나무로 읽고 다시 글로 쓴다 — 표준 라이브러리의 HTML 읽개(`html.parser`) 위에 선다. 메일 한 장(`render_mail`)이
보고 창의 HTML 을 이 나무로 읽어 깎고 꾸밈을 줄마다 박은 뒤 다시 쓴다. 파일 · 망에 닿지 않는다.

    root = parse(page)             # 문서 뿌리(`tag` 가 빈 글인 Node)
    out = serialize(root)          # 글과 속성 값은 다 이스케이프해 쓴다
"""

from __future__ import annotations

import html
import html.parser

VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())   # 닫는 꼬리가 없는 요소
RAW = frozenset(("script", "style"))                                                          # 속의 글을 이스케이프 없이 쓰는 요소


class Node:
    """요소 하나 — 이름(`tag` · 뿌리는 빈 글) · 속성(쓴 차례) · 아이(요소 또는 글) · 부모."""

    def __init__(self, tag: str, attrs: dict[str, str | None] | None = None, parent: Node | None = None):
        self.tag, self.attrs, self.parent = tag, dict(attrs or {}), parent
        self.children: list[Node | str] = []

    def classes(self) -> list[str]:
        """class 속성의 낱말들."""
        return (self.attrs.get("class") or "").split()

    def elements(self) -> list[Node]:
        """아이 가운데 요소만."""
        return [c for c in self.children if isinstance(c, Node)]

    def walk(self):
        """이 요소와 그 밑의 요소를 문서 차례대로(앞 차례 — 부모가 아이보다 먼저)."""
        yield self
        for c in self.elements():
            yield from c.walk()

    def text(self) -> str:
        """밑의 글을 다 이은 것 — 사이에 빈칸을 안 넣는다(브라우저의 textContent 와 같다)."""
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def find(self, tag: str) -> Node | None:
        """밑에서 그 이름의 첫 요소 — 없으면 None."""
        return next((n for n in self.walk() if n.tag == tag and n is not self), None)

    def append(self, child: Node | str) -> Node | str:
        """아이를 끝에 단다 — 요소면 부모를 이 요소로 고친다."""
        if isinstance(child, Node):
            child.parent = self
        self.children.append(child)
        return child

    def insert(self, at: int, child: Node | str) -> None:
        """아이를 그 자리에 끼운다."""
        if isinstance(child, Node):
            child.parent = self
        self.children.insert(at, child)

    def remove(self) -> None:
        """이 요소를 부모에게서 뗀다."""
        if self.parent is not None:
            self.parent.children = [c for c in self.parent.children if c is not self]
            self.parent = None


class _Reader(html.parser.HTMLParser):
    """읽개 — 열고 닫는 꼬리로 나무를 세운다. 닫는 꼬리가 없는 요소(`VOID`)는 연 자리에서 닫는다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("")
        self.at = self.root

    def handle_starttag(self, tag, attrs):
        node = self.at.append(Node(tag, dict(attrs)))
        if tag not in VOID:
            self.at = node

    def handle_startendtag(self, tag, attrs):
        self.at.append(Node(tag, dict(attrs)))

    def handle_endtag(self, tag):
        up = self.at
        while up is not self.root and up.tag != tag:
            up = up.parent
        if up is not self.root:
            self.at = up.parent

    def handle_data(self, data):
        self.at.append(data)


def parse(page: str) -> Node:
    """HTML 한 장 → 문서 뿌리. 주석 · 문서 꼴 선언은 버린다."""
    reader = _Reader()
    reader.feed(page)
    reader.close()
    return reader.root


def attr_escaped(value: str) -> str:
    """큰따옴표로 싼 속성 값 — `&` · `"` · 꺾쇠만 바꾼다(작은따옴표는 그대로 — 글꼴 이름마다 붙어 메일 한 장을 부풀린다)."""
    return html.escape(value, quote=False).replace('"', "&quot;")


def serialize(node: Node | str) -> str:
    """나무 → HTML 글. 글과 속성 값은 이스케이프하고(`script` · `style` 속은 그대로), 값이 None 인 속성은 이름만 쓴다."""
    if isinstance(node, str):
        return html.escape(node, quote=False)
    inner = "".join(c if node.tag in RAW and isinstance(c, str) else serialize(c) for c in node.children)
    if not node.tag:
        return inner
    attrs = "".join(f" {k}" if v is None else f' {k}="{attr_escaped(v)}"' for k, v in node.attrs.items())
    return f"<{node.tag}{attrs}>" if node.tag in VOID else f"<{node.tag}{attrs}>{inner}</{node.tag}>"
