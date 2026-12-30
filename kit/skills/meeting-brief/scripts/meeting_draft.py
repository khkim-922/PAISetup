"""지은 회의 한 장의 글을 절 · 짚은 것 · 줄과 근거의 번호로 풀어 읽는다 — 절의 이름과 화면에 서는 차례(지나온 길 · 아직 문제인 것 · 놓치기 쉬운 것 …), 줄 앞에 다는 이름(해석 · 풀리려면 · 자세히), 근거를 대는 꼴(`{M3 F1}` · `{F1 셈 식}`)이 여기서
정해진다. 쓰는 약속은 `SKILL.md` 「한 장의 꼴」이 든다. 파일에도 회사에도 닿지 않는다."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from paper_text import HEAD, POINT, ROW, kind_of

WAY, STUCK, TRAP, QUIET, MORE, THINK, GONE, LEFT = ("지나온 길", "아직 문제인 것", "놓치기 쉬운 것", "소식 없는 일", "더 볼 자료", "생각할 물음", "못 찾은 것", "싣지 않은 것")
SHOWN = (WAY, STUCK, TRAP, QUIET, MORE, THINK, GONE)   # 화면에 서는 차례 — 글이 어떤 차례로 왔든 이 차례다
READING, SETTLES, DEEPER, NONE = "해석", "풀리려면", "자세히", "없음"   # 비서가 맞대어 읽은 줄 · 무엇이 있으면 갈리나 · 접히는 줄 · 놓치기 쉬운 것이 없다는 줄. 그 밖의 이름은 그렇게 말한 쪽이다
REF = r"[MFCDEPWR]\d+"
REFS = re.compile(rf"\s*\{{(?P<refs>{REF}(?:[\s,·]+{REF})*)?\s*(?:셈\s+(?P<sum>[^{{}}]+))?\}}")
LABEL = re.compile(r"^\**(?P<name>[^:：*]{1,24}?)\**\s*(?:(?<!\d)[:：]|[:：](?!\d))\**\s*(?P<said>.+)$")   # 「14:30」 의 쌍점은 이름을 안 연다
NEXT_SUM = re.compile(r"[\s,·;]*셈\s+")          # 괄호 하나에 식이 여럿이면 식마다 앞에 선다


@dataclass
class Line:
    """글 한 줄 — 화면에 설 글 · 근거의 번호들 · 근거의 수에서 셈한 식."""
    text: str
    refs: list[str] = field(default_factory=list)
    sums: list[str] = field(default_factory=list)

    def named(self) -> tuple[str, Line]:
        """「이름: 글」 이면 (이름, 글) — 이름이 없으면 빈 이름과 이 줄이다."""
        m = LABEL.match(self.text)
        return (m["name"].strip(), Line(m["said"], self.refs, self.sums)) if m else ("", self)

    def bare(self) -> bool:
        """번호만 선 줄인가 — 번호 사이의 부호는 글이 아니다."""
        return not re.search(r"\w", self.text)


@dataclass
class Item:
    """짚은 것 하나 — 머리 줄 · 그 아래 글 · 이름 붙은 줄들(이름, 줄) · 표."""
    head: Line
    said: list[Line] = field(default_factory=list)
    subs: list[tuple[str, Line]] = field(default_factory=list)
    rows: list[str] = field(default_factory=list)

    def lines(self) -> list[Line]:
        """이 덩이의 글 전부."""
        return [self.head, *self.said, *(x for _, x in self.subs), *(line_of(x) for x in self.rows)]

    def cells(self) -> list[tuple[str, Line, list[str], list[str]]]:
        """표의 칸마다 (가로줄 · 세로줄의 이름, 칸의 글, 기대는 근거, 기대는 식) — 제 근거가 없는 칸은 그 세로줄의 머리, 가로줄, 이 덩이의 근거에 차례로 기대고 그 가로줄의 식을 함께 쓴다."""
        drawn = [[line_of(c) for c in ROW.match(x)[1].split("|")] for x in self.rows]
        tops = dict(enumerate(drawn[0])) if drawn else {}
        name = lambda cells, n: " · ".join(dict.fromkeys(x.text for x in (cells[0], tops.get(n)) if x and x.text))  # noqa: E731
        return [(name(cells, n), c, c.refs or (n in tops and tops[n].refs) or line_of(raw).refs or self.refs(), c.sums if c.refs else line_of(raw).sums) for raw, cells in zip(self.rows, drawn, strict=True) for n, c in enumerate(cells)]

    def refs(self) -> list[str]:
        """이 덩이가 댄 근거 전부."""
        return list(dict.fromkeys(r for x in self.lines() for r in x.refs))

    def of(self, name: str) -> list[Line]:
        """그 이름의 줄들."""
        return [x for k, x in self.subs if k == name]

    def none(self) -> bool:
        """「없음: …」 — 짚을 것이 없다는 줄인가."""
        return self.head.named()[0] == NONE


@dataclass
class Page:
    """회의 한 장 — 결론 · 그 아래 글 · 절마다의 짚은 것(적힌 차례)."""
    title: Line
    top: list[Line]
    parts: dict[str, list[Item]]

    def refs(self) -> list[str]:
        """한 장이 댄 근거 전부."""
        return list(dict.fromkeys([r for x in (self.title, *self.top) for r in x.refs] + [r for items in self.parts.values() for x in items for r in x.refs()]))

    def hidden(self) -> set[str]:
        """「싣지 않은 것」에 번호로만 선 자료 — 남에게 보이면 안 되는 것이라 이름도 안 댄다."""
        return {r for x in self.parts.get(LEFT, []) if x.head.bare() for r in x.head.refs}


def line_of(text: str) -> Line:
    """줄 하나에서 근거의 번호와 셈을 떼어 읽는다."""
    refs, sums = [], []
    for m in REFS.finditer(text):
        refs += re.findall(REF, m["refs"] or "")
        sums += [x for x in map(str.strip, NEXT_SUM.split(m["sum"] or "")) if x]
    return Line(REFS.sub("", text).strip(), refs, sums)


def read(text: str) -> Page:
    """회의 한 장의 글 → `Page`. 「###」 이나 맨 앞의 「-」 가 짚은 것 하나를 열고, 「###」 아래의 「-」 와 들여 쓴 「-」 는 그 짚은 것의 줄이다."""
    got, name, item, titled = Page(Line(""), [], {}), "", None, False
    for raw in text.splitlines():
        kind = kind_of(raw)
        level, said = HEAD.match(raw).groups() if kind == "head" else ("", "")
        if level == "#":
            got.title = got.title if got.title.text else line_of(said)
        elif level == "##":
            name, item, titled = said.strip(), None, False
            got.parts.setdefault(name, [])
        elif level:
            item, titled = Item(line_of(said)), True
            got.parts.setdefault(name, []).append(item)
        elif kind and not name:
            got.top.append(line_of(raw))
        elif kind and (item is None or (kind == "point" and not titled and not raw[:1].isspace())):
            item = begun(kind, raw)
            got.parts[name].append(item)
        elif kind:
            put(item, kind, raw)
    return got


def begun(kind: str, raw: str) -> Item:
    """그 줄이 여는 짚은 것 — 표로 열리면 머리가 비었다."""
    return Item(Line(""), rows=[raw]) if kind == "row" else Item(line_of(POINT.match(raw)[2] if kind == "point" else raw))


def put(item: Item, kind: str, raw: str) -> None:
    """짚은 것에 딸린 줄 하나를 제 갈래에 더한다."""
    if kind == "point":
        item.subs.append(line_of(POINT.match(raw)[2]).named())
    elif kind == "row":
        item.rows.append(raw)
    else:
        item.said.append(line_of(raw))
