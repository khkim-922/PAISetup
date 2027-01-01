"""아뜰리에 화면이 사람에게 내미는 기능의 이름과 설명을 화면 글에서 통째로 읽어, 이 스킬이 명령으로 하는 것과 화면에서만 하는 것으로 가른다 — 기능의 뜻은 여기 적지 않는다.

바깥에 닿지 않는다 — `door` 가 받은 화면 HTML(``/``)과 화면 스크립트(``/app.js``)의 글자를 받는다. 이 스킬이 드는 것은 「화면의 어느 칸을 어느 명령으로
하나」(`HANDS`) 하나라, 아뜰리에가 기능을 더하면 `features` 가 「화면에서」로 내고, 칸을 걷으면 `gone` 이 그 열쇠를 낸다.
"""

from __future__ import annotations

from html.parser import HTMLParser
import html
import json
import re
from typing import NamedTuple

OPENERS = ("button", "label", "a")       # 기능 하나를 감싸는 태그 — 그 안의 <b> 가 이름, 바로 뒤의 <small> 이 설명이다
KEY_SEP = "/"                            # 메뉴 속 칸의 열쇠를 잇는 글자 — 「<메뉴 id>/<칸 값>」
FILLED_LATER = "…"                       # 화면이 나중에 채우는 빈 칸의 자리
VOID_TAGS = frozenset(("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"))

# 화면의 칸 → 이 스킬의 명령. 여기 없는 칸은 화면에서 하는 일이다
HANDS = {
    "modes/mail": "make --mode mail(안 주면 이것)", "modes/web": "make --mode web", "modes/deck": "make --mode deck",
    "pages/still": "make --mode deck", "pages/tall": "make --mode deck-tall",
    "sees/all": "make(안 주면 이것) · 지은 뒤에는 share <문서> all", "sees/me": "make --share me · 지은 뒤에는 share <문서> me",
    "motion": "켜져 있다 · 끄려면 make --no-motion", "emoji": "문서형태에만 켜진다 · 끄려면 make --no-emoji", "safemode": "꺼져 있다 · 켜려면 make --safe-mode(문서형태만)",
    "selfcheck": "make 의 끝에 늘 돈다", "designer": "저절로는 안 돈다 · make 뒤에 autofix <문서>", "autofix": "autofix <문서>",
    "redressgo": "make --source-file <그 .html>", "redressswap": "make --from-doc <문서> --design <slug>",
    "likego": "make --like <문서> --design <그 문서의 디자인>", "back": "make --source-file <글>",
    "docbtn": "docs · docs <문서>", "rhtml": "fetch <문서>", "rpdf": "fetch <문서>(장표면 PDF 도 함께 받는다)", "rdel": "discard <문서>",
    "kindgo": "남기기는 keep <문서> \"<그 말>\" · 고치고 지우기는 화면",
}
# 짓기 전에 고르는 칸 — `about` 이 내는 묶음과 차례
BEFORE_MAKING = (("형태", ("modes/mail", "modes/web", "modes/deck", "pages/still", "pages/tall")),
                 ("공개", ("sees/all", "sees/me")),
                 ("세부", ("motion", "emoji", "safemode")),
                 ("지은 뒤 다듬기", ("selfcheck", "designer")))

# 원문구조(변형 다이얼) — 이름(`#diallabel`)과 그 뒤의 설명, 단마다의 곁말을 든 화면 스크립트의 `DIALTIP` 표
DIAL_LABEL_RE = re.compile(r'<span id="diallabel"[^>]*>\s*(?P<name>[^<]+?)\s*</span>[\s—]*(?P<tip>[^<]*?)\s*<')
DIAL_TIPS_RE = re.compile(r'const DIALTIP = \{(?P<body>.*?)\};', re.S)
# 화면 스크립트의 글 상수 — 큰따옴표 글을 「+」 로 이어 붙인 꼴까지
SCRIPT_TEXT = r'const {name}\s*=\s*(?P<body>"(?:[^"\\]|\\.)*"(?:\s*\+\s*"(?:[^"\\]|\\.)*")*)\s*;'
DELEGATE, RETRY_HEAD = "PLAN_DELEGATE", "RECHECK_RETRY_HEAD"   # 설계서가 물은 것을 모델에게 맡기는 말 · 안 보인다는 줄을 대신 보낼 때의 머리
SCRIPT_PIECE = re.compile(r'"(?:[^"\\]|\\.)*"')
DIAL_TIP_RE = re.compile(r'(?P<key>[a-z]+):\s*"(?P<tip>[^"]*)"')


class Feature(NamedTuple):
    """화면의 기능 하나 — 칸의 열쇠 · 이름 · 설명(화면이 안 달았으면 빈 글자)."""
    key: str
    name: str
    tip: str


def features(page: str) -> list[Feature]:
    """화면 HTML 에 선 기능 전부를 선 차례대로."""
    reader = _Reader()
    reader.feed(page)
    reader.close()
    return reader.found


def gone(found: list[Feature]) -> list[str]:
    """`HANDS` 가 들었는데 화면에 없는 칸 — 아뜰리에가 걷었거나 이름을 바꿨다."""
    have = {f.key for f in found}
    return [key for key in HANDS if key not in have]


def dial_label(page: str) -> tuple[str, str] | None:
    """원문구조의 (이름, 설명) — 못 찾으면 None."""
    m = DIAL_LABEL_RE.search(page)
    return (html.unescape(m["name"]), html.unescape(m["tip"])) if m else None


def dial_tips(script: str) -> dict[str, str]:
    """화면 스크립트에서 원문구조의 단마다 단 곁말(열쇠 → 글) — 표를 못 찾으면 빈 dict."""
    table = DIAL_TIPS_RE.search(script)
    return {m["key"]: m["tip"] for m in DIAL_TIP_RE.finditer(table["body"])} if table else {}


def script_text(script: str, name: str) -> str:
    """화면 스크립트가 모델에게 대신 하는 말 하나(글 상수 ``name``) — 못 찾으면 빈 글자."""
    m = re.search(SCRIPT_TEXT.replace("{name}", re.escape(name)), script)
    return "".join(json.loads(piece) for piece in SCRIPT_PIECE.findall(m["body"])) if m else ""


class _Reader(HTMLParser):
    """`OPENERS` 안에서 ``<b>이름</b>`` 과 바로 뒤의 ``<small>설명</small>`` 을 모은다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found: list[Feature] = []
        self.open: list[tuple[str, dict, str]] = []   # 열린 태그 — (이름, 속성, 지금까지 든 글)
        self.key = self.name = ""

    def handle_starttag(self, tag, attrs):
        """여는 태그 — 기능을 감싸는 태그면 열쇠를 새로 세운다."""
        given = dict(attrs)
        if tag in OPENERS:
            self.key, self.name = given.get("id") or self._menu_key(given), ""
        elif tag == "input" and given.get("id") and any(t == "label" for t, _, _ in self.open):
            self.key = given["id"]
        if tag not in VOID_TAGS:
            self.open.append((tag, given, ""))

    def handle_data(self, data):
        """글자 — 지금 열린 태그에 쌓는다."""
        if self.open:
            tag, given, said = self.open[-1]
            self.open[-1] = (tag, given, said + data)

    def handle_endtag(self, tag):
        """닫는 태그 — 이름과 설명이 다 찬 자리에서 기능 하나를 더한다. 안 닫고 지나간 속 태그도 함께 닫는다."""
        if not any(t == tag for t, _, _ in self.open):
            return
        while self.open:
            last, _, said = self.open.pop()
            self._closed(last, " ".join(said.split()))
            if last == tag:
                return

    def _closed(self, tag: str, said: str) -> None:
        """닫힌 태그 하나의 글을 제자리에 — 이름이면 들고, 설명이면 기능으로 더하고, 설명 속 태그면 설명에 잇는다."""
        if tag == "b":
            self.name = said
        elif tag == "small":
            if self.key and self.name:
                self.found.append(Feature(self.key, self.name, said))
            self.name = ""
        elif tag in OPENERS:
            self.key = self.name = ""
        elif self.open and self.open[-1][0] == "small":
            self.handle_data(said or FILLED_LATER)

    def _menu_key(self, given: dict) -> str:
        """id 없는 메뉴 칸의 열쇠 — 가장 가까운 메뉴의 id 와 그 칸의 ``data-*`` 값."""
        value = next((v for k, v in given.items() if k.startswith("data-") and v), "")
        menu = next((a["id"] for _, a, _ in reversed(self.open) if a.get("id")), "")
        return f"{menu}{KEY_SEP}{value}" if menu and value else ""
