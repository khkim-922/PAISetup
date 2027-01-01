"""지면에서 바꿀 글자(옛 글 → 새 글)를 그 판의 글 블록에 대어, 아뜰리에의 「지면에서 글자 직접 고치기」가 받는 고친 자리 목록으로 만든다 — 옛 글이 없거나 여러 곳이면 무엇을 더 주면 되는지 들어 멈춘다.

바깥에 닿지 않는다 — 고침 틀(`/api/fix/page` 의 답)과 짝을 받는다. 서버가 읽는 뜻은 저쪽 `docs/reference/http-api.md` 의 「결과 판 직접 고치기」가
든다: 빈 새 글자는 그 블록을 지우고(표 칸은 비우고), 빈 줄은 거기서 문단을 나누고, 홑 줄바꿈은 문단 안 줄바꿈이다.
"""

from __future__ import annotations

from html.parser import HTMLParser
import re
from typing import NamedTuple

from stop import EXIT_CONFIG, Stop

UNSEEN = frozenset(("script", "style"))   # 속 글자가 지면에 안 보이는 태그
AS_IS = frozenset(("pre",))               # 빈칸과 줄바꿈을 글자 그대로 두는 블록 — atelier `config.EDIT_VERBATIM_TAGS`
CELLS = frozenset(("td", "th"))           # 글자를 비워도 남는 블록 — atelier `config.EDIT_CELL_TAGS`
SHOWN = 20                                # 여러 곳에 있는 옛 글을 댈 때 둘레로 보일 글자 수


class Pair(NamedTuple):
    """바꿀 글 하나 — 옛 글 · 새 글(빼는 것이면 빈 글자) · 옛 글이 여러 곳이면 그 가운데 몇째(0 이면 꼭 한 곳이어야 한다)."""
    old: str
    new: str
    nth: int = 0


def edits(pairs: list[Pair], page: dict) -> list[dict]:
    """짝들 → 서버의 ``edits`` — 고친 블록마다 {blk, old, new} 하나. 자리는 모두 고치기 전의 판에서 세어 짝의 차례를 안 탄다. 자리를 못 정하거나 두 짝이
    같은 글자를 짚으면 `Stop`(설정)."""
    blocks = {int(b["id"]): b for b in page.get("blocks") or []}
    texts = _texts(page, blocks)
    spots: dict[int, list[tuple[int, int, str]]] = {}
    for pair in pairs:
        at, found = _spot(pair, texts)
        spots.setdefault(at, []).append((found.start(), found.end(), pair.new.replace("\r\n", "\n")))
    return [{"blk": at, "old": blocks[at]["text"], "new": _swapped(texts[at], sorted(spots[at]), blocks[at]["tag"])} for at in blocks if at in spots]


def told(edit_list: list[dict], page: dict) -> list[str]:
    """고친 자리마다 한 줄 — 화면의 `fpLoad` 가 고친 뒤 확인에 물을 때와 같은 말이다."""
    tags = {int(b["id"]): b["tag"] for b in page["blocks"]}
    return [f"지면에서 고침: 「{e['old']}」 → 「{e['new']}」" if e["new"] else
            f"지면에서 글자만 비움(칸 · 그림은 둔다): 「{e['old']}」" if tags[e["blk"]] in CELLS else
            f"지면에서 지움: 「{e['old']}」" for e in edit_list]


def _spot(pair: Pair, texts: dict[int, str]) -> tuple[int, re.Match]:
    """옛 글이 선 (블록 번호, 그 자리) — 빈칸과 줄바꿈은 같은 것으로 친다."""
    want = re.compile(r"\s+".join(map(re.escape, pair.old.split())))
    spots = [(at, m) for at, text in texts.items() for m in want.finditer(text)]
    if not spots:
        raise Stop(EXIT_CONFIG, f"바꿀 글 「{pair.old}」 가 이 판에 없다",
                   "옛 글은 지면에 보이는 그대로, 한 문단 · 한 칸 안의 글자로 준다 — 여러 문단이면 문단마다 짝 하나씩이다")
    if pair.nth in range(1, len(spots) + 1):
        return spots[pair.nth - 1]
    if len(spots) == 1 and not pair.nth:
        return spots[0]
    raise Stop(EXIT_CONFIG, f"바꿀 글 「{pair.old}」 가 이 판에 {len(spots)} 곳 있다\n" + "\n".join(f"  {n}번째 {_around(at, m, texts)}" for n, (at, m) in enumerate(spots, 1)),
               "앞뒤 글자를 붙여 한 곳만 짚거나, 맨 뒤에 몇 번째인지 수로 준다. 여러 곳이면 곳마다 짝 하나씩이다")


def _around(at: int, m: re.Match, texts: dict[int, str]) -> str:
    """어느 자리인지 사람이 알아볼 둘레 글 — 그 블록의 앞뒤 글자와, 바로 앞 블록(표면 왼쪽 칸)의 글."""
    order = list(texts)
    ahead = texts[order[order.index(at) - 1]] if at != order[0] else ""
    near = texts[at][max(m.start() - SHOWN, 0):m.end() + SHOWN]
    return " ".join(f"「{near}」(바로 앞 「{ahead[-SHOWN:]}」)".split())


def _swapped(text: str, cuts: list[tuple[int, int, str]], tag: str) -> str:
    """자리마다 새 글자를 끼운 블록의 글 — 뺀 자리에 남은 겹친 빈칸은 하나로, 글이 안 남으면 빈 글자."""
    out, last = [], 0
    for start, end, new in cuts:
        if start < last:
            raise Stop(EXIT_CONFIG, f"「{text[start:end]}」 를 두 짝이 함께 짚었다", "겹치는 두 짝을 하나로 합쳐 준다")
        out += [text[last:start], new]
        last = end
    done = "".join([*out, text[last:]])
    if tag in AS_IS:
        return done if done.strip() else ""
    return re.sub(r" *\n *", "\n", re.sub(r"[ \t]{2,}", " ", done)).strip()


def _texts(page: dict, blocks: dict[int, dict]) -> dict[int, str]:
    """블록마다 지면에 보이는 글자 — 문단 안 줄바꿈까지. 서버의 글자(``blocks[].text``)에는 줄바꿈이 없어 판에서 읽고, 둘의 글자가 다르면 서버 것을 쓴다."""
    reader = _Reader(page["attr"])
    reader.feed(page["html"])
    reader.close()
    bare = lambda text: "".join(text.split())
    out = {}
    for at, block in blocks.items():
        raw = "".join(reader.found.get(at, ()))
        seen = raw.strip("\n") if block["tag"] in AS_IS else "\n".join(filter(None, (" ".join(line.split()) for line in raw.split("\n"))))
        out[at] = seen if bare(seen) == bare(block["text"]) else block["text"]
    return out


class _Reader(HTMLParser):
    """번호 표(``attr``)가 박힌 블록마다 속 글자를 모은다 — 블록 속에는 번호 붙은 블록이 없다."""

    def __init__(self, attr: str):
        super().__init__(convert_charrefs=True)
        self.attr, self.found = attr, {}
        self.at, self.tag, self.depth, self.unseen = None, "", 0, False

    def handle_starttag(self, tag, attrs):
        number = dict(attrs).get(self.attr)
        if number is not None:
            self.at, self.tag, self.depth = int(number), tag, 1
            self.found[self.at] = []
        elif self.at is not None:
            self.depth += tag == self.tag
            if tag == "br":
                self.found[self.at].append("\n")
        self.unseen = tag in UNSEEN

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.unseen = False
        if self.at is not None and tag == self.tag:
            self.depth -= 1
            if not self.depth:
                self.at = None

    def handle_data(self, data):
        if self.at is not None and not self.unseen:
            self.found[self.at].append(data if self.tag in AS_IS else re.sub(r"\s+", " ", data))
