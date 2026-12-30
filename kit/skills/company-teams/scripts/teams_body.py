"""보낼 글 하나를 Teams 가 받는 본문으로 짓는다 — 사람의 글 · 답장 · Teams 에이전트의 답이 다 이 한 자리를 지난다. 파일도 망도 안 연다.

부르는 꼴 — ``made = body_of(글, {이름: 회사 계정 id})``. 내는 것은 ``Body(html, mentions, unnamed)`` 다: ``mentions`` 는 진짜 언급이 된
사람들, ``unnamed`` 는 id 를 몰라 글자로만 간 「@이름」이다. ``short_name(온 이름)`` 은 사람이 부르는 짧은 이름이다.

알아보는 마크다운은 굵게 · 목록(「- 」 와 「1.」) · 표 · 제목 · 인용(「> 」) · 구분선(「---」) · [제목](주소) · 코드다. 나머지 글자는 친 그대로 보인다.
⚠ 마크다운처럼 생긴 보통 글자(가린 이름 김** · 별표 각주 · #513 · 나 홀로 선 1. · 경로)는 안 건드린다 — 하나라도 어긋나면 그 자리는 글자로 둔다
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from typing import NamedTuple

URL = re.compile(r"https?://[^\s<>\"\[\]*]+")
# 굵게의 여는 별표는 낱말 · 별표 · 경로 뒤에 안 서고, 닫는 별표 뒤에는 영문 · 숫자가 안 온다 — 가린 이름 · 전화번호 · ** 경로를 거른다
BOLD = r"(?<![\w*/\\])\*\*(?P<bold>(?=[^\s/*])(?=[^\n]*?\w)[^\n]*?[^\s/*])\*\*(?![A-Za-z0-9*/])"
CODE = r"(?<!`)`(?P<code>[^`\n]+)`(?!`)"
LINK = r"\[(?P<title>(?:[^\[\]\n]|\[[^\[\]\n]*\])+)\]\((?P<to>https?://(?:[^\s()<>]|\([^\s()<>]*\))+)\)"
AT = r"(?<![\w.@/])@(?P<at>[^\W\d_][^\s@]*)"
INLINE = re.compile("|".join((CODE, LINK, f"(?P<url>{URL.pattern})", BOLD, AT)))
HEADING = re.compile(r"#{1,6} +(\S.*?)(?: +#+)?\s*")
FENCE = re.compile(r"\s*```[\w+-]*\s*")
RULE = re.compile(r"\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*")     # 표의 머리 밑 줄 — 이 줄이 있어야 표다
QUOTE = re.compile(r"> +([^\s\d].*)")          # 숫자 앞의 「> 30」 은 크다는 뜻이다
DIVIDER = re.compile(r"-{3,}\s*")
CELL = re.compile(r"(?<!\\)\|")
ITEM = re.compile(r"( *)(?:(-)|(\d{1,3})\.) +(\S.*)")
LETTER = re.compile(r"[^\W\d_]")
INDENT = 2                       # 이만큼 들여 쓴 줄은 앞 항목에 딸린다


class Body(NamedTuple):
    html: str
    mentions: list[dict]
    unnamed: list[str]


class Item(NamedTuple):
    indent: int
    number: int                  # 0 이면 점 목록
    lines: list[str]


def body_of(text: str, people: dict[str, str] | None = None) -> Body:
    said = _Said(people or {})
    return Body(said.blocks(text.split("\n")), said.mentions, list(dict.fromkeys(said.unnamed)))


def link_html(title: str, url: str) -> str:
    return f'<a href="{html.escape(url)}">{html.escape(title, quote=False)}</a>'


def _escaped(text: str) -> str:
    return html.escape(text, quote=False).replace("\n", "<br>").replace("  ", " &nbsp;")


def _trimmed(url: str) -> str:
    """글 속의 맨 주소에서 문장의 부호를 뗀다 — 한글이 붙어 어디서 끝나는지 모르면 빈 글자다."""
    url = url.rstrip(".,;:!?'")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url if url.isascii() else ""


class _Said:
    """글 하나를 옮기는 한 판 — 옮기며 만난 언급을 모은다."""

    def __init__(self, people: dict[str, str]):
        self.people = _callable(people)
        self.mentions: list[dict] = []
        self.unnamed: list[str] = []

    # ── 줄 묶음 ──

    def blocks(self, lines: list[str]) -> str:
        """줄들을 앞에서부터 — 표 · 목록 · 제목 · 코드 덩이를 떼고 그 사이의 줄은 이어 글로 옮긴다. 덩이에 붙은 빈 줄은 덩이가 띄운다."""
        out: list[str] = []
        plain: list[str] = []
        at = 0
        while at < len(lines):
            taken, made = self._block(lines, at)
            if not taken:
                plain.append(lines[at])
                at += 1
                continue
            out += [self._plain(plain, bool(out), True), made]
            plain, at = [], at + taken
        return "".join(out) + self._plain(plain, bool(out), False)

    def _plain(self, lines: list[str], after: bool, before: bool) -> str:
        while after and lines and not lines[0].strip():
            lines = lines[1:]
        while before and lines and not lines[-1].strip():
            lines = lines[:-1]
        return self.inline("\n".join(lines))

    def _block(self, lines: list[str], at: int) -> tuple[int, str]:
        """``at`` 줄에서 서는 덩이 하나 — (먹은 줄 수, HTML). 덩이가 아니면 (0, "")."""
        for block in (self._code, self._heading, self._table, self._list, self._quote, self._divider):
            taken, made = block(lines, at)
            if taken:
                return taken, made
        return 0, ""

    def _code(self, lines: list[str], at: int) -> tuple[int, str]:
        if not FENCE.fullmatch(lines[at]):
            return 0, ""
        end = next((i for i in range(at + 1, len(lines)) if lines[i].strip() == "```"), 0)
        if not end:
            return 0, ""
        code = html.escape("\n".join(lines[at + 1:end]), quote=False)
        return end + 1 - at, f'<codeblock class="plaintext"><code>{code}</code></codeblock>'.replace("\n", "<br>")

    def _heading(self, lines: list[str], at: int) -> tuple[int, str]:
        m = HEADING.fullmatch(lines[at])
        return (1, f"<h3>{self.inline(m[1])}</h3>") if m else (0, "")

    def _quote(self, lines: list[str], at: int) -> tuple[int, str]:
        said = []
        while at + len(said) < len(lines) and (m := QUOTE.fullmatch(lines[at + len(said)])):
            said.append(m[1])
        return (len(said), f"<blockquote>{self.inline(chr(10).join(said))}</blockquote>") if said else (0, "")

    def _divider(self, lines: list[str], at: int) -> tuple[int, str]:
        return (1, "<hr>") if DIVIDER.fullmatch(lines[at]) else (0, "")

    def _table(self, lines: list[str], at: int) -> tuple[int, str]:
        if at + 1 >= len(lines) or "|" not in lines[at] or "|" not in lines[at + 1] or not RULE.fullmatch(lines[at + 1]):
            return 0, ""
        head = _cells(lines[at])
        if len(head) != len(_cells(lines[at + 1])):
            return 0, ""
        end = at + 2
        while end < len(lines) and "|" in lines[end]:
            end += 1
        last = len(head) - 1                         # 칸이 머리보다 많은 줄은 남는 글을 마지막 칸에 잇는다
        rows = [[*cells[:last], " | ".join(cells[last:])] for cells in map(_cells, lines[at + 2:end])]
        made = [[f"<strong>{self.inline(c)}</strong>" if c else "" for c in head],
                *([self.inline(c) for c in row] + [""] * (len(head) - len(row)) for row in rows)]
        body = "".join("<tr>" + "".join(f"<td>{c or '&nbsp;'}</td>" for c in row) + "</tr>" for row in made)
        return end - at, f"<table><tbody>{body}</tbody></table>"

    def _list(self, lines: list[str], at: int) -> tuple[int, str]:
        items, end = _items(lines, at)
        return (end - at, self._items_html(items)) if _is_list(items) else (0, "")

    def _items_html(self, items: list[Item]) -> str:
        out = []
        for head, under in _split(items):
            out.append(f"<li>{self.inline(chr(10).join(head.lines))}{self._items_html(under) if under else ''}</li>")
        tag = "ol" if items[0].number else "ul"
        return f"<{tag}>{''.join(out)}</{tag}>"

    # ── 줄 안 ──

    def inline(self, text: str) -> str:
        out, at = [], 0
        for start, end, made in self._pieces(text):
            out += [_escaped(text[at:start]), made]
            at = end
        return "".join(out) + _escaped(text[at:])

    def _pieces(self, text: str) -> Iterator[tuple[int, int, str]]:
        """글자가 아니게 옮길 자리마다 (처음, 끝, HTML)."""
        at = 0
        while m := INLINE.search(text, at):
            start, at = m.span()
            if m["code"]:
                yield start, at, f"<code>{html.escape(m['code'], quote=False)}</code>"
            elif m["to"]:
                yield start, at, link_html(m["title"], m["to"])
            elif m["bold"]:
                yield start, at, f"<strong>{self.inline(m['bold'])}</strong>"
            elif m["url"]:
                url = _trimmed(m["url"])
                if url:
                    at = start + len(url)
                    yield start, at, link_html(url, url)
            else:
                name = next((n for n in self.people if re.match(re.escape(n) + r"(?=님|씨|\W|$)", m["at"])), "")   # 「김민」 이 「김민수」 를 부르지 않게
                if name:
                    at = start + 1 + len(name)
                    yield start, at, self._mention(name, *self.people[name])
                else:
                    self.unnamed.append("@" + m["at"].rstrip(".,;:!?)"))
                    at = start + 1

    def _mention(self, call: str, name: str, who: str) -> str:
        """언급은 부른 이름(``call``)으로 보인다 — 온 이름은 「이름(영문)_직급_부서」 라 뒤의 「님」 · 직급과 겹친다."""
        number = len(self.mentions)
        user = {"displayName": name, "id": who, "userIdentityType": "aadUser"}
        self.mentions.append({"id": number, "mentionText": call, "mentioned": {"user": user}})
        return f'<at id="{number}">{html.escape(call, quote=False)}</at>'


def short_name(name: str) -> str:
    """앱의 온 이름 「홍길동(HONG)_과장_부서」 → 사람이 부르는 「홍길동」."""
    return re.split(r"[\s(_/\[]", name, maxsplit=1)[0]


def called_name(name: str) -> str:
    """사람이나 모델이 적은 「@홍길동 과장님」이든 앱의 온 이름이든 → 「홍길동」."""
    return short_name(name.strip().lstrip("@")).removesuffix("님")


def _callable(people: dict[str, str]) -> dict[str, tuple[str, str]]:
    """사람이 부를 이름 → (온 이름, id), 긴 이름부터. 「홍길동(HONG)_과장」 은 홍길동으로도 부른다 — 둘에 걸리는 부름은 뺀다."""
    calls: dict[str, set[tuple[str, str]]] = {}
    for name, who in people.items():
        for call in {name, short_name(name)} - {""}:
            calls.setdefault(call, set()).add((name, who))
    return {call: next(iter(found)) for call, found in sorted(calls.items(), key=lambda x: -len(x[0])) if len({w for _, w in found}) == 1}


def _cells(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in CELL.split(line.strip().removeprefix("|").removesuffix("|"))]


# ── 목록 ──────────────────────────────────────────────────────────────────

def _items(lines: list[str], at: int) -> tuple[list[Item], int]:
    """``at`` 줄부터 이어지는 항목들과 그 끝 — 들여 쓴 줄은 앞 항목의 글이고, 항목 사이의 빈 줄은 건넌다."""
    items: list[Item] = []
    end = at
    while at < len(lines):
        line = lines[at]
        m = ITEM.fullmatch(line)
        if m and (not items or len(m[1]) >= items[0].indent) and (not items or len(m[1]) > items[0].indent or bool(m[3]) == bool(items[0].number)):
            items.append(Item(len(m[1]), int(m[3] or 0), [m[4]]))
        elif items and line.strip() and line.startswith(" " * (items[0].indent + INDENT)):
            items[-1].lines.append(line.strip())
        elif not items or line.strip():
            break
        at += 1
        if line.strip():
            end = at
    return items, end


def _split(items: list[Item]) -> list[tuple[Item, list[Item]]]:
    """맨 위 항목마다 그 아래 딸린 항목들."""
    out: list[tuple[Item, list[Item]]] = []
    for item in items:
        if out and item.indent > items[0].indent:
            out[-1][1].append(item)
        else:
            out.append((item, []))
    return out


def _is_list(items: list[Item], under: bool = False) -> bool:
    """둘 넘게 이어지고, 번호는 1 부터 하나씩 오르고, 점 항목에는 글자가 들었나 — 아니면 「- 3,000」 · 나 홀로 선 「1.」 같은 보통 글이다."""
    tops = _split(items)
    if not items or (len(items) < 2 and not under):
        return False
    numbers = [top.number for top, _ in tops]
    if numbers[0]:
        right = numbers == list(range(1, len(numbers) + 1))
    else:
        right = not any(numbers) and all(LETTER.search(top.lines[0]) for top, _ in tops)
    return right and all(_is_list(sub, under=True) for _, sub in tops if sub)
