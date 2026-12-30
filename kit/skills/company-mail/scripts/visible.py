"""메일 · 게시글 · 사규 · 결재 본문의 HTML 을 AI 가 읽을 글자로 푼다 — 사람 눈에 안 보이는 글(숨긴 요소 · 아주 작은 글자 · 바탕과 같은 색)을 무엇으로 알아보고 걷나, 표의 행과 합친 칸 · 그림 자리 · 줄바꿈을 어떤 글자로 적나가 여기서
정해진다. 모델에게 글을 내기 전에 지나는 자리라, 숨긴 지시가 대화로 넘어가지 않는다. 이 스킬의 명령 · 형제 스킬 company-board · company-regulation · company-approval · 이 손을 싣는 앱이 함께 쓰는 한 벌이다.

부르는 꼴::

    v = visible.parse(html)                # Visible(text, hidden, comments, images, links) — HTML 에서 그려지는 글만
    v = visible.parse(html, quotes=True)   # 인용(`blockquote`) 안의 줄 머리에 `> ` — 인용을 경계로 읽을 때
    v = visible.parse(html, tables=True)   # 표 꼴 — 표의 한 행이 한 줄이고 칸을 `TABLE_SEP` 로 가른다(게시글 · 사규 본문)
    v = visible.parse(html, tables=True, numbered=False)   # 그림을 번호 없는 「[그림]」 으로 — 받을 길이 없는 조각(사규의 바뀐 자리)
    v = visible.body(html)                 # 표 꼴로 풀고 글에서 보이지 않는 문자까지 걷은 것 — JSON 으로 답하는 명령의 본문
    visible.link_note(v.links) · visible.link_rows(v.links)   # 「본문 링크 3개(어느 곳들)」 한 마디 · 링크마다 「글 — 주소」 한 줄
    text, n = visible.invisible(text)      # 폭 없는 문자 · 방향 뒤집기 · 태그 문자 · 제어 문자를 걷고 그 수

`parse` 는 안 그리는 태그 · 주석 · 숨긴 요소 · 아주 작은 글자 · 바탕과 같은 색의 글을 걷는다. 그려진 화면이 아니라 마크업 · 스타일(요소의
`style` 과 `<style>` 의 단순 선택자 규칙 — 태그 · 클래스 · id 와 그 겹침)로 가르고, 못 닫은 숨긴 요소는 브라우저처럼 문서 끝까지 숨긴다.
글자 크기 · 색 · `visibility` 는 안쪽 요소가 다시 정하면 거기서 보인다. `@media` 는 메일을 읽는 큰 화면에 걸리는 것만 본다 — 휴대폰 폭 · 인쇄 ·
어두운 화면의 규칙은 버리고, 모르는 조건은 걸리는 것으로 본다. 무엇을 걷나는 어느 꼴로 부르든 같다. ⚠ 자손 선택자(`.a .b`)로 숨긴 글과
`!important` 의 앞뒤는 못 가린다.

보이되 그대로 읽으면 틀리는 글은 표지로 감싼다 — 취소선이 그인 글은 「[지움: …]」, 색을 모르는 그림 위에 흰 바탕이면 안 보일 색으로 적은 글과
그라디언트의 색 가운데 하나에 묻히는 글은 「[바탕 그림 위: …]」 다. 체크 상자 · 고름 단추는 켜졌으면 ☑, 꺼졌으면 ☐ 다.

`Visible` — `text` 는 그려진 꼴의 줄이고, 그림은 그 자리에 「[그림 N]」 으로 서며 주소는 `images` 의 N 번째다. `hidden` 은 걷은 숨긴 덩이의
수, `comments` 는 걷은 주석의 글이다 — 주석을 숨긴 덩이로 셀지는 부르는 쪽이 가른다. `links` 는 보이는 링크의 (글, 주소)다 — 글에는 안 적으니
부르는 쪽이 있다는 것과 주소를 댄다(`link_note` · `link_rows`). 폭 없는 문자는 `parse` 가 안 걷는다 — HTML 아닌
글(제목 · 이름 · 평문)에도 들어 `invisible` 이 따로 걷는다.

표 꼴(`tables=True`) — 표의 한 행이 한 줄이고 칸을 `TABLE_SEP` 로 가른다. 합친 칸은 차지한 자리마다 같은 글자를 되풀이하고 빈 칸 · 숨긴 칸은
글자만 빠져, 줄마다 칸 수가 같다. 칸 안에 든 표는 행을 `ROW_SEP` 로 잇는다. 글이 든 칸이 하나뿐이고(그림만 든 칸은 안 센다) 그 글이 여러 줄인 행은
자료가 아니라 화면의 틀이라(뉴스레터 · 게시판 · 결재가 본문을 통째로 표 한 칸에 담는다) 그 칸의 줄을 그대로 낸다. 다만 그 칸이 행을 다 안 덮고, 다른 행이 여러
칸을 채운 표면 자료다 — 빈 칸이 자리를 말한다. 줄을 가르는 태그가 하나도 없는 글은 원문의 줄바꿈을 지킨다. `quotes` 는 표 꼴에 안 건다. 표준 라이브러리만 쓴다.
"""

from __future__ import annotations

import colorsys
import contextlib
import functools
import re
import unicodedata
import urllib.parse
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import NamedTuple

# CSS 색 이름 전부 — 모르는 이름의 바탕은 흰 바탕으로 쳐, 그 위의 흰 글씨를 숨긴 글로 걷게 된다
_COLOR_NAMES = (
    "aliceblue f0f8ff antiquewhite faebd7 aqua 00ffff aquamarine 7fffd4 azure f0ffff beige f5f5dc bisque ffe4c4 black 000000 "
    "blanchedalmond ffebcd blue 0000ff blueviolet 8a2be2 brown a52a2a burlywood deb887 cadetblue 5f9ea0 chartreuse 7fff00 "
    "chocolate d2691e coral ff7f50 cornflowerblue 6495ed cornsilk fff8dc crimson dc143c cyan 00ffff darkblue 00008b darkcyan "
    "008b8b darkgoldenrod b8860b darkgray a9a9a9 darkgreen 006400 darkgrey a9a9a9 darkkhaki bdb76b darkmagenta 8b008b "
    "darkolivegreen 556b2f darkorange ff8c00 darkorchid 9932cc darkred 8b0000 darksalmon e9967a darkseagreen 8fbc8f darkslateblue "
    "483d8b darkslategray 2f4f4f darkslategrey 2f4f4f darkturquoise 00ced1 darkviolet 9400d3 deeppink ff1493 deepskyblue 00bfff "
    "dimgray 696969 dimgrey 696969 dodgerblue 1e90ff firebrick b22222 floralwhite fffaf0 forestgreen 228b22 fuchsia ff00ff "
    "gainsboro dcdcdc ghostwhite f8f8ff gold ffd700 goldenrod daa520 gray 808080 green 008000 greenyellow adff2f grey 808080 "
    "honeydew f0fff0 hotpink ff69b4 indianred cd5c5c indigo 4b0082 ivory fffff0 khaki f0e68c lavender e6e6fa lavenderblush fff0f5 "
    "lawngreen 7cfc00 lemonchiffon fffacd lightblue add8e6 lightcoral f08080 lightcyan e0ffff lightgoldenrodyellow fafad2 "
    "lightgray d3d3d3 lightgreen 90ee90 lightgrey d3d3d3 lightpink ffb6c1 lightsalmon ffa07a lightseagreen 20b2aa lightskyblue "
    "87cefa lightslategray 778899 lightslategrey 778899 lightsteelblue b0c4de lightyellow ffffe0 lime 00ff00 limegreen 32cd32 "
    "linen faf0e6 magenta ff00ff maroon 800000 mediumaquamarine 66cdaa mediumblue 0000cd mediumorchid ba55d3 mediumpurple 9370db "
    "mediumseagreen 3cb371 mediumslateblue 7b68ee mediumspringgreen 00fa9a mediumturquoise 48d1cc mediumvioletred c71585 "
    "midnightblue 191970 mintcream f5fffa mistyrose ffe4e1 moccasin ffe4b5 navajowhite ffdead navy 000080 oldlace fdf5e6 olive "
    "808000 olivedrab 6b8e23 orange ffa500 orangered ff4500 orchid da70d6 palegoldenrod eee8aa palegreen 98fb98 paleturquoise "
    "afeeee palevioletred db7093 papayawhip ffefd5 peachpuff ffdab9 peru cd853f pink ffc0cb plum dda0dd powderblue b0e0e6 purple "
    "800080 rebeccapurple 663399 red ff0000 rosybrown bc8f8f royalblue 4169e1 saddlebrown 8b4513 salmon fa8072 sandybrown f4a460 "
    "seagreen 2e8b57 seashell fff5ee sienna a0522d silver c0c0c0 skyblue 87ceeb slateblue 6a5acd slategray 708090 slategrey "
    "708090 snow fffafa springgreen 00ff7f steelblue 4682b4 tan d2b48c teal 008080 thistle d8bfd8 tomato ff6347 turquoise 40e0d0 "
    "violet ee82ee wheat f5deb3 white ffffff whitesmoke f5f5f5 yellow ffff00 yellowgreen 9acd32 "
).split()
_NAMED_COLORS = {name: tuple(bytes.fromhex(code)) for name, code in zip(_COLOR_NAMES[::2], _COLOR_NAMES[1::2])}
_TRANSPARENT = "transparent"
_IMPORTANT = re.compile(r"!\s*important\s*$", re.IGNORECASE)
_WIDE_WORDS = frozenset({"inherit", "initial", "unset", "revert", "revert-layer"})   # 어느 속성에나 서는 값
# 색을 새로 안 대는 값 — 글자색은 바깥의 것을 물려받고 바탕은 투명이다. 버리면 앞 규칙의 색이 남아 보이는 글을 걷거나 숨긴 글을 살린다
_COLOR_WORDS = _WIDE_WORDS | {"currentcolor", "windowtext", "canvastext", "window", "canvas", "buttontext", "buttonface", "linktext", "graytext",
                              "highlight", "highlighttext", "field", "fieldtext"}
_PAGE_BG = (255, 255, 255)     # 메일 프로그램의 기본 바탕 — 흰 글씨는 바탕을 안 정했으면 흰 바탕 위에 선다
_COLOR_NEAR = 24               # 글자색과 바탕이 채널(0~255)마다 이만큼 안이면 안 보인다고 본다
_SEE_THROUGH = 0.05            # 불투명도가 이만큼 이하인 색 · 요소는 안 보인다고 본다
_TINY_PX = 2                   # 이 크기(px) 이하의 글자는 안 보인다고 본다
_PANE = (800, 1920)            # 메일을 읽는 칸의 폭(px) 어림 — 이보다 좁거나 넓은 화면에만 걸리는 `@media` 는 안 건다. 비율 길이는 좁은 쪽에 댄다
_FONT_WORDS = {"xx-small": 9, "x-small": 10, "small": 13, "medium": 16, "large": 18, "x-large": 24, "xx-large": 32, "xxx-large": 48,
               "initial": 16}   # 글자 크기의 이름 → px
# 줄임 꼴 `background` 에서 색 · 그림이 아닌 낱말 — 이것만 적은 값(`0 0` · `no-repeat`)도 뜻이 서서 앞의 색 · 그림을 지운다
_BG_WORDS = frozenset({"none", "repeat", "no-repeat", "repeat-x", "repeat-y", "round", "space", "scroll", "fixed", "local", "left", "right",
                       "top", "bottom", "center", "auto", "cover", "contain", "border-box", "padding-box", "content-box", "text"})
_BACKDROPS = 16                # 한 자리에서 견주는 바탕색 수 — 겹친 그라디언트가 끝없이 늘리지 않게
_SKIP_TAGS = frozenset({"script", "style", "head", "title", "noscript", "template", "svg", "object",
                        "iframe", "xml", "meta", "link", "embed", "applet", "audio", "video", "canvas"})
_RUNS = frozenset({"script", "noscript", "template", "iframe", "object"})   # 걷으면 숨긴 덩이로 세는 안 그리는 태그
_SELF_CLOSED = frozenset({"svg"})   # 안 그리는 태그 가운데 `<svg/>` 꼴로 제 자리에서 닫히는 것 — 안 닫으면 그 뒤의 글이 문서 끝까지 걷힌다
_VOID_TAGS = frozenset({"br", "img", "hr", "meta", "link", "input", "wbr", "col", "area", "base",
                        "source", "track", "embed", "param", "keygen"})
_BLOCK_TAGS = frozenset({"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol",
                         "blockquote", "hr", "section", "article", "header", "footer", "pre", "dl", "dt", "dd",
                         "center", "form", "fieldset", "address", "body", "html"})
_CLOSES_P = _BLOCK_TAGS - {"br", "body", "html"}
IMAGE_WORD = "그림"             # 글 안에서 그려지는 그림의 자리 — 「[그림 N]」, N 은 ``Visible.images`` 의 차례
QUOTE_MARK = "> "              # 인용 안의 줄 머리 — 인용을 경계로 읽는 쪽이 이 꼴(`>`)을 읽는다
TABLE_SEP = " | "              # 표 꼴에서 한 행의 칸을 가르는 자리 — 표의 행인가를 이 글자로 가리는 쪽도 이 이름을 읽는다
ROW_SEP = " / "                # 표 꼴에서 칸 안에 든 표의 행을 잇는 자리
_IMAGE_ONLY = re.compile(rf"(?:\s*\[{IMAGE_WORD}(?: \d+)?\])*\s*")   # 그림만 든 칸 — 로고 · 여백이라 글이 든 칸으로 안 센다
_LINE_TAGS = re.compile(r"<(?:br|hr|p|div|li|tr|table|h[1-6]|pre)\b", re.I)   # 줄을 가르는 태그 — 하나도 없으면 원문의 줄바꿈이 줄을 가른다
_ROW_END = "\ufdd4"            # 칸 안에 든 표의 행 사이 — 바깥 행이 자료면 ``ROW_SEP``, 틀이면 줄바꿈이 된다(글에 못 드는 문자다)
# 보이되 그대로 읽으면 틀리는 글의 표지 — 「[지움: …]」 꼴로 감싼다. 적을 때는 글에 못 드는 문자로 감싸 두었다가 끝에 바꾼다(``_spell``)
_STRUCK, _ON_PICTURE = ("\ufdd0", "\ufdd1", "지움"), ("\ufdd2", "\ufdd3", "바탕 그림 위")
_STRIKE_TAGS = frozenset({"s", "strike", "del"})
CHECKED, UNCHECKED = "☑", "☐"  # 체크 상자 · 고름 단추의 켜짐 · 꺼짐
_HOST = re.compile(r"(?:https?:[/\\]*|(?:[a-z][\w+.-]*:)?//)(?:[^/\\?#]*@)?([^/\\:?#]+)", re.I)   # 주소가 정말 여는 곳 — 「@」 앞은 이름이고, 브라우저는 「\」 를 「/」 로 읽는다
HOSTS_NAMED = 3                # 링크의 한 마디가 이름을 대는 곳의 수
_SPAN_MAX = 200                # colspan · rowspan 으로 받는 가장 큰 수 — 깨진 값이 한 줄을 끝없이 늘리지 않게
# 표 꼴에서 앞뒤로 줄을 가르는 블록 — 줄만 긋는 것(br · hr)과 표의 뼈대(tr · table)는 그 꼴이 따로 다룬다
_PARA_TAGS = _BLOCK_TAGS - {"br", "hr", "tr", "table"}


class Link(NamedTuple):
    """보이는 링크 하나 — 걸린 글(그림이면 그 자리의 「[그림 N]」)과 주소."""
    words: str
    url: str


@dataclass(frozen=True)
class Visible:
    """본문 HTML 을 푼 결과 — 보이는 글 · 걷은 숨긴 덩이 수 · 주석 글 · 그림 주소(꼴은 머리말)."""
    text: str
    hidden: int = 0                       # 걷은 숨긴 덩이
    comments: tuple[str, ...] = ()        # 걷은 주석의 글(빈 주석 빼고)
    images: tuple[str, ...] = ()          # 그려지는 그림의 주소 — 본문 차례 · 글의 「[그림 N]」 의 N 번째(1 부터)
    links: tuple[Link, ...] = ()          # 보이는 링크 — 본문 차례. 글에는 안 적는다


def _color(value: str) -> tuple[float, ...] | None:
    """CSS 색 값 → (R, G, B, 불투명도), 모르는 꼴이면 None — 이름 · #hex(3 · 4 · 6 · 8 자리) · rgb()/rgba() · hsl()/hsla() 를 읽는다."""
    v = _IMPORTANT.sub("", value or "").strip().lower()
    if v == _TRANSPARENT:
        return (0, 0, 0, 0.0)
    if v in _NAMED_COLORS:
        return (*_NAMED_COLORS[v], 1.0)
    m = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", v)
    if m:
        h = m.group(1) if len(m.group(1)) > 4 else "".join(c * 2 for c in m.group(1))
        r, g, b, a = bytes.fromhex(h.ljust(8, "f"))
        return (r, g, b, a / 255)
    m = re.fullmatch(r"(rgb|hsl)a?\(([^()]*)\)", v)
    parts = re.findall(r"(-?(?:\d+\.?\d*|\.\d+))(%|deg)?", m.group(2)) if m else []
    if len(parts) not in (3, 4):
        return None
    nums = [float(n) for n, _ in parts]
    alpha = 1.0 if len(parts) == 3 else min(1.0, nums[3] / (100 if parts[3][1] == "%" else 1))
    if m.group(1) == "rgb":
        rgb = [n * 2.55 if unit == "%" else n for n, (_, unit) in zip(nums, parts[:3])]
    else:
        rgb = [c * 255 for c in colorsys.hls_to_rgb(nums[0] % 360 / 360, *(min(100, max(0, n)) / 100 for n in (nums[2], nums[1])))]
    return (*(min(255, max(0, c)) for c in rgb), alpha)


def _attr_color(value: str) -> str:
    """색 속성(`bgcolor` · `<font color>`)의 값 → CSS 색 값 — 속성은 `#` 없는 여섯 자리도 색으로 읽힌다(스타일은 아니다)."""
    v = value.strip()
    return f"#{v}" if re.fullmatch(r"[0-9a-fA-F]{6}", v) else v


def _over(color: tuple[float, ...], under: tuple[float, ...]) -> tuple[float, ...]:
    """바탕 위에 얹은 색이 실제로 보이는 색 — 반투명이면 바탕과 섞인다."""
    return tuple(c * color[3] + u * (1 - color[3]) for c, u in zip(color[:3], under))


_CSS_FUNCTION = re.compile(r"(?<![\w-])([\w-]+)\(((?:[^()]|\([^()]*\))*)\)")
_CSS_COLOR = re.compile(r"#[0-9a-f]+|(?:rgb|hsl)a?\([^()]*\)|[a-z]+")
# 스타일 글에서 덩이째 읽는 것 — 주석 · 따옴표 글 · 따옴표 없는 `url(…)` · `\` 로 푼 글자. 못 닫은 것도 받아 어느 글이든 한 번에 훑는다
_CSS_ATOM = re.compile(r"""/\*.*?(?:\*/|\Z)|"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?|(?<![\w-])url\(\s*(?!["'\s])(?:[^)\\]|\\.)*\)?|\\.""", re.S | re.I)


def _plain(css: str) -> str:
    """스타일 글에서 주석을 걷고, 따옴표 글 · `url(…)` · 푼 글자 속의 괄호 · `;` · 쉼표 · 따옴표를 `_` 로 바꾼 것 — 남은 것은 다 스타일의
    뼈대다. 안 바꾸면 `url("a(1).png")` · `content:"\\""` 뒤의 숨김 규칙을 잃는다."""
    def flat(m: re.Match) -> str:
        one = m.group(0)
        if one.startswith("/*"):
            return ""
        head, tail = (one[0], one[0]) if one[0] in "\"'" else (one[:4], ")") if one[0] != "\\" else ("\\", "")
        inside = one[len(head):]
        if tail and inside.endswith(tail):
            inside = inside[:-1]
        return head + re.sub(r"""[{}();,'"\\\n]""", "_", inside) + tail
    return _CSS_ATOM.sub(flat, css)


def _spread(value: str) -> dict[str, str]:
    """줄임 꼴 `background` 의 값 → {`background-color`, `background-image`, 그림이 놓이는 꼴들}. 색은 어느 자리에도 선다(`url(…) #000`) — 첫 낱말만
    보면 어두운 바탕의 흰 글씨를 숨긴 글로 걷는다. 모르는 낱말뿐이면 뜻 없는 값이라 비어 온다(브라우저도 버린다)."""
    pictures: list[str] = []

    def take(m: re.Match) -> str:
        if m.group(1) != "url" and not m.group(1).endswith("gradient"):
            return m.group(0)
        pictures.append(m.group(0))
        return " "
    rest = _CSS_FUNCTION.sub(take, value)
    color = next((w for w in _CSS_COLOR.findall(rest) if _color(w)), "")
    words = re.split(r"[\s/,]+", rest.strip())
    if not (pictures or color or "(" in rest or all(w in _BG_WORDS or w in _COLOR_WORDS or _length(w) is not None for w in words)):
        return {}
    return {"background-color": color or _TRANSPARENT, "background-image": ", ".join(pictures) or "none", "background-repeat": rest,
            "background-size": " ".join(x for one in re.findall(r"/\s*([^\s,/]+)(?:\s+([^\s,/]+))?", rest) for x in one), "background-position": "",
            "background-clip": rest}


@functools.lru_cache(maxsize=512)     # 표의 칸마다 같은 글이 되풀이된다 — 받은 쪽은 이 사전을 고치지 않는다
def _decls(style: str) -> dict[str, str]:
    """선언 글 → {속성: 값}. 값의 `!important` 는 뗀다 — 남기면 `visibility:hidden !important` 같은 값이 숨김 판정에 안 걸린다. 줄임 꼴
    `background` · `font` 은 색 · 그림 · 글자 크기로 풀어 앞의 것을 덮는다. 뜻 없는 색 · 크기는 브라우저처럼 버려 앞의 값이 남고, 뜻은 있는데 못 읽는
    것(``_COLOR_WORDS`` · `var()` 따위 함수)은 앞의 값을 지워 안 정한 것과 같아진다."""
    out: dict[str, str] = {}
    style, parts, at, depth = _plain(style or ""), [], 0, 0
    for m in re.finditer(r"[();]", style):                # 괄호 안의 `;` 는 선언의 끝이 아니다
        if m.group(0) != ";":
            depth = max(0, depth + (1 if m.group(0) == "(" else -1))
        elif not depth:
            parts.append(style[at:m.start()])
            at = m.end()
    for part in (*parts, style[at:]):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        k, v = k.strip().lower(), _IMPORTANT.sub("", v).strip().lower()
        if k == "background":
            out.update(_spread(v))
        elif k == "font":
            words = re.findall(r"(?:[^\s()/]|\([^()]*\))+", v)
            # 100 ~ 900 은 굵기이고, 끝이 글꼴 이름이 아니면 뜻 없는 값이다
            size = next((w for w in words[:-1] if not re.fullmatch(r"[1-9]\d*", w) and _font_px(w, 16) is not None and _length(words[-1]) is None), None)
            if size or v in _WIDE_WORDS:
                out["font-size"] = size or v
        elif k in ("color", "background-color") and _color(v) is None:
            if v in _COLOR_WORDS or "(" in v:
                out[k] = v if k == "color" else _TRANSPARENT
        elif k != "font-size" or _font_px(v, 16) is not None or "(" in v:
            out[k] = v
    return out


_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?"
_TERM = re.compile(rf"\s*([-+*/])\s*({_NUMBER})([a-z]+|%)?")       # 셈의 한 걸음 — 셈표와 수
_UNITS = {"": 1, "px": 1, "pt": 4 / 3, "em": 16, "rem": 16, "ex": 8, "ch": 8, "pc": 16, "in": 96, "cm": 37.8, "mm": 3.78, "q": 0.945,
          "lh": 19, "rlh": 19, "cap": 11, "ic": 16, "%": _PANE[0] / 100}   # 길이의 단위 → px 어림
_UNITS |= {f"{one}{side}": px / 100 for one in ("v", "dv", "sv", "lv", "cq") for side, px in
           (("w", _PANE[0]), ("i", _PANE[0]), ("max", _PANE[0]), ("h", 800), ("b", 800), ("min", 800))}
_FONT_SHARES = {"em": 1, "%": 0.01, "ex": 0.5, "ch": 0.5, "lh": 1.2, "cap": 0.7, "ic": 1}   # 부모의 글자 크기에 대는 단위


def _length(v: str) -> float | None:
    """CSS 길이를 px 로 어림 — 모르는 단위는 None. 0 은 단위와 상관없이 0 이다."""
    m = re.match(rf"\s*({_NUMBER})\s*([a-z]+|%)?", v or "")
    return _sized(float(m.group(1)), m.group(2) or "") if m else None


def _sized(n: float, unit: str, parent: float | None = None) -> float | None:
    """수와 단위 → px. ``parent`` 를 주면 글자 크기다 — ``_FONT_SHARES`` 의 단위를 부모의 크기에 댄다."""
    if not n:
        return 0.0
    if parent is not None and unit in _FONT_SHARES:
        return n * parent * _FONT_SHARES[unit]
    return n * _UNITS[unit] if unit in _UNITS else None


def _font_px(v: str, parent: float) -> float | None:
    """CSS 글자 크기 → px. 비율(`em` · `%`)은 부모의 크기에 댄다 — 부모가 0 이면 `1em` 도 0 이다. 못 읽거나 음수면 None(브라우저도 버린다)."""
    if v in _WIDE_WORDS and v != "initial":
        return parent
    if v in ("smaller", "larger"):
        return parent / 1.2 if v == "smaller" else parent * 1.2
    if v in _FONT_WORDS:
        return _FONT_WORDS[v]
    if "(" in v:
        return _calc(v, parent)
    m = re.fullmatch(rf"({_NUMBER})([a-z]+|%)?", v)
    size = _sized(float(m.group(1)), m.group(2) or "", parent) if m else None
    if size and not m.group(2):
        size = min(size, parent)                          # 단위 없는 수는 문서의 꼴에 따라 버려지기도 한다 — 작은 쪽으로 본다
    return None if size is None or size < 0 else size


def _calc(v: str, parent: float) -> float | None:
    """`calc()` · `min()` · `max()` · `clamp()` 로 적은 글자 크기 → px, 못 셈하면 None — 가장 안쪽 괄호부터 수로 바꾼다."""
    def reduce(m: re.Match) -> str:
        nums = [_sum(one, parent) for one in m.group(2).split(",")]
        if None in nums:
            return "?"
        if m.group(1) == "clamp" and len(nums) == 3:
            return repr(max(nums[0], min(nums[1], nums[2])))
        if m.group(1) in ("min", "max"):
            return repr((min if m.group(1) == "min" else max)(nums))
        return repr(nums[0]) if m.group(1) in ("", "calc") and len(nums) == 1 else "?"
    for _ in range(8):                                    # 겹친 깊이의 끝 — 깨진 값이 끝없이 돌지 않게
        if "(" not in v:
            break
        v = re.sub(r"(?<![a-z-])([a-z][a-z-]*|)\(([^()]*)\)", reduce, v)
    size = _sum(v, parent)
    return None if size is None else max(0.0, size)


def _sum(text: str, parent: float) -> float | None:
    """괄호 없는 셈 하나(`1em + 2px * 3`) → px, 셈이 아니면 None."""
    text = "+" + text.strip()
    total, term, at = 0.0, 0.0, 0
    while at < len(text):
        m = _TERM.match(text, at)
        n = _sized(float(m.group(2)), m.group(3) or "", parent) if m else None
        if n is None or m.group(1) == "/" and not n:
            return None
        if m.group(1) in ("*", "/"):
            term = term * n if m.group(1) == "*" else term / n
        else:
            total, term = total + term, -n if m.group(1) == "-" else n
        at = m.end()
    return total + term


def _applies(query: str) -> bool:
    """`@media` 의 조건이 메일을 읽는 화면(``_PANE`` 폭)에 걸리나 — 휴대폰 폭 · 인쇄 · 어두운 화면에만 걸리는 것은 거짓이다. 모르는 조건은 걸리는
    것으로 본다 — 숨기는 규칙을 버리면 숨긴 글이 샌다. 괄호가 겹친 조건도 모르는 것이다."""
    return not query.strip() or re.search(r"\([^()]*\(", query) is not None or any(_one_applies(q) for q in re.split(r",|\bor\b", query.lower()))


def _one_applies(query: str) -> bool:
    q = re.sub(r"^\s*only\b", "", query).strip()
    no, q = q.startswith("not"), re.sub(r"^not\b", "", q).strip()
    kind = re.match(r"[a-z]+", q)
    said = [] if kind is None else [kind.group(0) in ("all", "screen")]
    for feature in re.findall(r"\(([^()]*)\)", q):
        name, _, value = (x.strip() for x in feature.partition(":"))
        width = re.fullmatch(r"width\s*([<>])=?\s*(.+)", name)
        if width:
            name, value = "max-width" if width.group(1) == "<" else "min-width", width.group(2)
        n = _length(value)
        if name in ("max-width", "max-device-width") and n is not None:
            said.append(n >= _PANE[0])
        elif name in ("min-width", "min-device-width") and n is not None:
            said.append(n <= _PANE[1])
        elif name.startswith("prefers-"):
            said.append(value in ("light", "no-preference"))
        elif no:
            return True
    return all(said) != no


def _rules_in(css: str) -> Iterator[tuple[str, str]]:
    """스타일 글 → (선택자, 선언 글)들. 읽는 화면에 안 걸리는 `@media` 덩이는 뺀다 — 안 빼면 휴대폰에서만 숨기는 큰 화면용 본문을 숨긴 글로 본다.
    못 닫은 덩이는 브라우저처럼 글 끝에서 닫힌다."""
    pieces = re.split(r"([{}])", re.sub(r"<!--|-->", " ", _plain(css)))   # `<!-- -->` 는 옛 브라우저용 껍데기다
    head, out = "", 0                                     # 연 덩이의 머리 · 건너뛰는 덩이의 깊이
    for text, mark in zip(pieces[::2], (*pieces[1::2], "}")):
        if out:
            out += 1 if mark == "{" else -1
        elif mark == "{":
            lines = text.split(";")
            first = next((i for i, x in enumerate(lines) if not x.lstrip().startswith("@")), len(lines) - 1)
            head = ";".join(lines[first:]).strip()        # 앞의 덩이 없는 `@import` 따위는 뺀다 — 남기면 바로 뒤 규칙을 잃는다
            media = re.match(r"@media\b(.*)", head, re.S | re.I)
            if media and not _applies(media.group(1)):
                head, out = "", 1
        elif head:
            yield head, text
            head = ""


def _spell(text: str) -> str:
    """글을 적을 때 쓴 표지 문자를 「[지움: …]」 꼴로 바꾼다 — 서식 경계(굵게 · 링크)로 나뉜 같은 표지는 하나로 잇는다."""
    for head, tail, word in (_STRUCK, _ON_PICTURE):
        text = re.sub(f"{tail}( *){head}", r"\1", text).replace(head, f"[{word}: ").replace(tail, "]")
    return text


def _hard_hidden(d: Mapping[str, str], attrs: Mapping[str, str]) -> bool:
    """그 요소와 아래가 통째로 안 보이나 — 스타일 · 속성으로 가른다. 잣대는 메일을 여는 웹메일(브라우저)이라, Outlook 만 안 그리는
    `mso-hide:all` · 넘침을 안 자른 0 높이는 숨긴 글이 아니다. 안쪽이 되돌릴 수 있는 숨김(`visibility` · 글자 크기 · 색)은 ``_Box`` 가 든다."""
    if "hidden" in attrs:
        return True
    if d.get("display", "").startswith("none"):
        return True
    opacity = d.get("opacity", "").split()[:1]
    try:
        if opacity and float(opacity[0].rstrip("%")) / (100 if opacity[0].endswith("%") else 1) <= _SEE_THROUGH:   # `0%` 꼴도 투명이다
            return True
    except ValueError:
        pass
    clipped = "hidden" in d.get("overflow", "") or "hidden" in d.get("overflow-y", "")
    for k in ("height", "max-height", "width", "max-width"):
        n = _length(d.get(k, ""))
        if n is not None and n <= 1 and clipped:
            return True
    n = _length(d.get("text-indent", ""))
    if n is not None and n <= -500:
        return True
    if d.get("position", "") in ("absolute", "fixed"):
        for k in ("left", "top"):
            n = _length(d.get(k, ""))
            if k == "top" and d.get(k, "").endswith("%"):
                continue                                  # 위로 민 비율은 그 상자의 높이에 걸려 얼마나 미는지 모른다
            if n is not None and n <= -500:
                return True
    return False


def _span(raw) -> int:
    """colspan · rowspan 값 — 수가 아니거나 1 보다 작으면 1."""
    try:
        return max(1, min(int(raw), _SPAN_MAX))
    except (TypeError, ValueError):
        return 1


def _one_line(cell: str) -> str:
    """칸 하나의 글을 한 줄로 — 줄바꿈은 빈칸, 안에 든 표의 행 사이는 ``ROW_SEP``."""
    return ROW_SEP.join(line for part in cell.split(_ROW_END) if (line := " ".join(part.split())))


class _Table:
    """표 하나 — 행을 칸 목록으로 모아 한 줄씩 낸다. 합친 칸은 차지한 자리마다 같은 글자를 채운다(줄마다 열이 맞게)."""

    def __init__(self):
        self.rows: list[tuple[str, list[str], bool]] = []   # 닫은 행 — (칸을 이은 한 줄, 틀이면 낼 줄들, 한 칸이 행을 다 덮나)
        self.wide = False                             # 글이 든 칸이 둘이 넘는 행이 있나 — 자료의 표다
        self.row: list[str] | None = None
        self.own: list[str] = []                      # 지금 행의 칸들이 든 글(줄 그대로) — 빈 칸과, 합쳐서 되풀이하는 자리는 뺀다
        self.in_cell = False
        self.carry: dict[int, tuple[int, str]] = {}   # 열 → (아래로 더 채울 행 수, 글자) — 세로로 합친 칸

    def _fill(self) -> None:
        """지금 행의 다음 자리가 위에서 세로로 합친 칸이면 그 글자로 채워 나간다."""
        while len(self.row) in self.carry:
            left, text = self.carry.pop(len(self.row))
            if left > 1:
                self.carry[len(self.row)] = (left - 1, text)
            self.row.append(text)

    def cell(self, text: str, colspan: int, rowspan: int) -> None:
        """칸 하나를 지금 행에 넣는다 — 가로로 합친 수만큼 되풀이하고, 세로로 합쳤으면 아래 행에 채울 글자로 남긴다."""
        if self.row is None:
            self.row = []
        line = _one_line(text)
        self.own += [text] if line else []
        for _ in range(colspan):
            self._fill()
            if rowspan > 1:
                self.carry[len(self.row)] = (rowspan - 1, line)
            self.row.append(line)

    def close_row(self) -> None:
        """지금 행을 닫아 둔다 — 빈 행은 버리고, 이 행이 안 닿은 세로 합친 칸도 한 행을 센다."""
        if self.row is None:
            return
        self._fill()
        for col in [c for c in self.carry if c >= len(self.row)]:   # 이 행이 안 닿은 자리의 합친 칸 — 행 수만 센다
            left, text = self.carry.pop(col)
            if left > 1:
                self.carry[col] = (left - 1, text)
        if any(self.row):
            self.rows.append((TABLE_SEP.join(self.row), self.framed(), len({*self.row}) == 1))
            self.wide |= sum(not _IMAGE_ONLY.fullmatch(text) for text in self.own) > 1
        self.row, self.own = None, []

    def framed(self) -> list[str]:
        """지금 행이 화면의 틀일 수 있으면 그 안의 줄들 — 글이 든 칸이 하나뿐이고 그 글이 여러 줄이다. 아니면 빈 목록."""
        if len({text for text in self.row if not _IMAGE_ONLY.fullmatch(text)}) != 1 or sum(not _IMAGE_ONLY.fullmatch(text) for text in self.own) != 1:
            return []
        lines = [line for text in self.own for line in text.replace(_ROW_END, "\n").strip().split("\n")]
        return lines if len(lines) > len(self.own) else []

    def lines(self) -> list[str]:
        """표를 닫은 뒤의 줄들 — 자료의 행은 한 줄, 틀인 행은 그 칸의 줄들이다."""
        return [line for row, inside, whole in self.rows for line in (inside if inside and (whole or not self.wide) else [row])]


class _Box(NamedTuple):
    """열린 요소 하나가 안쪽에 물려주는 것. ``gone`` 은 안쪽이 못 되돌리는 숨김이고, ``unseen``(`visibility`) · ``size``(글자 크기) · 색은 안쪽 요소가 다시
    정하면 거기서 보인다."""
    tag: str = ""
    gone: bool = False
    unseen: bool = False
    size: float = 16
    col: tuple[float, ...] | None = None
    bg: tuple[tuple[float, ...], ...] = (_PAGE_BG,)       # 이 자리에 설 수 있는 바탕색들 — 그라디언트면 그 색마다
    picture: bool = False                                  # 색을 모르는 그림이 바탕이다
    struck: bool = False
    keeps: bool = False                                    # 마크업 안의 줄바꿈을 그리나
    veiled: bool = False                                   # 여기 적은 글이 안 보인다(``_veiled``)
    by: int = 0                                            # 그 숨김을 시작한 요소의 번호 — 한 덩이를 한 번 센다


def _lays(d: Mapping[str, str]) -> str:
    """그라디언트가 바탕을 덮나 — 다 덮으면 「all」, 일부만 덮을 수 있으면 「some」(되풀이 없이 크기 · 자리를 댄 것), 안 덮으면 빈 글(크기 0 · 글자
    안에만 칠한 것)."""
    size, repeat = d.get("background-size", ""), d.get("background-repeat", "")
    clip = d.get("background-clip", "") + " " + d.get("-webkit-background-clip", "")
    if "text" in clip.split() or any((n := _length(w)) is not None and n < 0.5 for w in re.split(r"[\s,]+", size)):
        return ""
    spots = re.split(r"[\s,/]+", f"{repeat} {size} {d.get('background-position', '')}")
    limited = any(_length(w) and w not in ("50%", "100%") for w in spots)
    return "some" if limited and re.search(r"no-repeat|repeat-[xy]", repeat) else "all"


def _blends(box: _Box, some=all) -> bool:
    """글자색이 설 수 있는 바탕색 모두(``some`` 이 `any` 면 어느 하나)와 같아 보이나 — 색을 안 정한 글은 아니다."""
    return box.col is not None and some(all(abs(a - b) <= _COLOR_NEAR for a, b in zip(_over(box.col, bg), bg)) for bg in box.bg)


def _veiled(box: _Box) -> bool:
    """이 요소에 바로 적은 글이 안 보이나 — 안 보이게 두었거나 · 너무 작거나 · 바탕과 같은 색이다. 색을 모르는 그림 위의 글은 색만으로 못 가려 안
    걷고 ``_ON_PICTURE`` 표지를 단다 — 글자가 투명하면 무엇 위든 안 보인다."""
    return box.unseen or box.size <= _TINY_PX or _blends(box) and (not box.picture or box.col[3] <= _SEE_THROUGH)


class _Parser(HTMLParser):
    """HTML → 보이는 글. 요소마다 ``_Box`` 를 쌓아 내려 보낸다. 무엇이 보이나는 이 클래스가 가르고, 보이는 것을 어떤 줄로
    적나는 갈고리 넷(`_open` · `_close` · `_image` · `_text`)과 `text` 가 든다 — 여기 것은 그려진 꼴의 줄이다."""

    def __init__(self, quotes: bool, numbered: bool = True) -> None:
        super().__init__(convert_charrefs=True)
        self.quotes = quotes
        self.numbered = numbered
        self.parts: list[str] = []
        self.stack: list[_Box] = []
        self.lined = False                                   # 원문의 줄바꿈이 줄을 가르나 — 줄을 가르는 태그가 없는 글이다
        self.opened = 0     # 연 요소의 수 — ``_Box.by`` 의 번호
        self.skip = 0
        self.head = 0       # 안 닫힌 `<head>` 의 수 — `</head>` 는 빼도 되는 태그라, `<body>` 가 오면 브라우저처럼 거기서 닫는다
        self.hidden = 0
        self.comments: list[str] = []
        self.rules: dict[str, dict[str, str]] = {}           # 단순 선택자 → 선언
        self.compounds: list[tuple[str, frozenset[str], dict[str, str]]] = []   # 겹친 선택자(`p.a.b`) — (태그, 클래스 · id 들, 선언)
        self._style_buf: list[str] | None = None
        self._style_media = ""
        self._counted: set[int] = set()
        self.pre = 0
        self.images: list[str] = []
        self.links: list[tuple[list[str], str]] = []         # (걸린 글의 조각들, 주소)
        self.anchor: list[str] | None = None                 # 지금 글이 걸린 링크의 조각들 — 링크 밖이면 None

    def _break(self) -> None:
        """블록 경계 — 글 없이 잇단 경계는 한 줄바꿈이다. 빈 블록(`<p>&nbsp;</p>`)만 빈 줄을 낸다 — 빈 줄이 문단을 가른다."""
        here = self._here()
        j = len(here) - 1
        while j >= 0 and here[j] != "\n" and not here[j].strip(" \t\r\n"):
            j -= 1          # 마크업 사이의 줄바꿈 · 빈칸은 글이 아니다 — `&nbsp;` 는 글이다
        if j >= 0 and here[j] != "\n":
            here.append("\n")

    def _here(self) -> list[str]:
        """지금 글을 적는 통."""
        return self.parts

    def _line_open(self) -> bool:
        """지금 쓰는 자리가 줄 머리인가 — 앞에 글 없이 줄바꿈(또는 문서 머리)만 있다."""
        for p in reversed(self.parts):
            if p.endswith("\n"):
                return True
            if p.strip(" \t\r\n"):
                return False
        return True

    # 줄 — 그려진 꼴
    def _open(self, tag: str, attrs: Mapping[str, str]) -> None:
        """여는 태그가 긋는 줄 경계."""
        if tag == "br":
            self.parts.append("\n")
        elif tag in _BLOCK_TAGS:
            self._break()
        if tag in ("td", "th"):
            self.parts.append(" ")

    def _close(self, tag: str) -> None:
        """닫는 태그가 긋는 줄 경계."""
        if tag in _BLOCK_TAGS and tag != "br":
            self._break()

    def _image(self, mark: str) -> None:
        """그려지는 그림의 자리 표지를 적는다."""
        self.parts.append(mark)

    def _text(self, data: str) -> None:
        """보이는 글 한 조각을 적는다."""
        data = self._flowed(data)
        if self.quotes and data.strip() and any(box.tag == "blockquote" for box in self.stack):
            if self._line_open():
                self.parts.append(QUOTE_MARK)
            data = data.replace("\n", "\n" + QUOTE_MARK)
        self.parts.append(data)

    def _flowed(self, data: str) -> str:
        """마크업 안의 줄바꿈을 그려지는 대로 — `<pre>` 밖이면 빈칸이다(줄을 가르는 태그가 없는 글은 그대로다). 안 그러면 문장이 원문의 줄 너비에서 끊긴다."""
        return data if self.pre or self.lined or self._top().keeps else data.replace("\n", " ")

    def text(self) -> str:
        """다 읽은 뒤의 글 — 줄마다 겹친 빈칸을 하나로, 잇단 빈 줄을 하나로."""
        lines = [" ".join(x.split()) for x in "".join(self.parts).split("\n")]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

    # 상태
    def _top(self) -> _Box:
        """지금 요소 — 쌓인 것이 없으면 안 숨김 · 색 없음 · 흰 바탕."""
        return self.stack[-1] if self.stack else _Box()

    def _rules_for(self, tag: str, attrs: Mapping[str, str]) -> dict[str, str]:
        """`<style>` 에서 모은 단순 선택자 규칙 가운데 이 요소(태그 · 클래스 · id)에 걸리는 선언을 합친다."""
        d: dict[str, str] = {}
        classes = (attrs.get("class") or "").split()
        keys = [tag] + [f".{c}" for c in classes] + [f"{tag}.{c}" for c in classes]
        ids = [f"#{attrs['id']}", f"{tag}#{attrs['id']}"] if attrs.get("id") else []
        own = {f".{c.lower()}" for c in classes} | {x.lower() for x in ids[:1]}
        # 겹친 선택자는 브라우저처럼 센 것이 나중이다 — `#` 이 없으면 아무리 겹쳐도 `#id` 를 못 이긴다
        met = sorted((c for c in self.compounds if c[0] in ("", tag) and c[1] <= own),
                     key=lambda c: (sum(x[0] == "#" for x in c[1]), len(c[1]), bool(c[0])))
        plain = [rule for _, parts, rule in met if not any(x[0] == "#" for x in parts)]
        for rule in (*(self.rules.get(k.lower(), {}) for k in keys), *plain, *(self.rules.get(k.lower(), {}) for k in ids),
                     *(rule for _, _, rule in met[len(plain):])):
            d.update(rule)
        return d

    def _backdrop(self, d: Mapping[str, str], attrs: Mapping[str, str], up: _Box) -> tuple[tuple, bool]:
        """이 요소의 (설 수 있는 바탕색들, 색을 모르는 그림이 바탕인가) — 제 색 위에 그라디언트의 색을 얹는다. 색과 그림을 함께 정했으면 그
        색을 믿는다(그림이 안 뜰 때 설 색으로 적은 것이고, 그림이 어디를 덮는지는 모른다). 못 읽는 바탕 값은 안 정한 것과 같다."""
        own = _color(d["background-color"] if "background-color" in d else _attr_color(attrs.get("bgcolor", "")))   # 스타일이 속성을 이긴다
        bg = up.bg if own is None else tuple(dict.fromkeys(_over(own, u) for u in up.bg))
        solid = own is not None and own[3] > _SEE_THROUGH
        picture = up.picture and not (solid and own[3] >= 0.95)
        lay = _lays(d)
        for kind, inside in _CSS_FUNCTION.findall(d.get("background-image", "")):
            if kind == "url":
                picture = picture or (not solid and bool(inside.strip(" \"'")))
            elif lay and not solid and (stops := [c for c in map(_color, _CSS_COLOR.findall(inside)) if c]):
                over = tuple(_over(c, u) for c in stops for u in bg)
                bg = tuple(dict.fromkeys(over if lay == "all" else bg + over))[:_BACKDROPS]
        return bg, picture or not solid and "background-image" not in d and bool(attrs.get("background", "").strip())

    def _box(self, tag: str, attrs: Mapping[str, str], d: Mapping[str, str], gone: bool, up: _Box) -> _Box:
        """이 요소가 안쪽에 물려줄 것 — 부모의 것(``up``)에서 선언 ``d`` 와 속성이 바꾼 칸을 갈아 끼운다."""
        self.opened += 1
        size = _font_px(d.get("font-size") or ("medium" if tag == "font" and re.fullmatch(r"\s*\d+\s*", attrs.get("size", "")) else "inherit"), up.size)
        col = _color(d.get("color", "")) or (_color(_attr_color(attrs.get("color", ""))) if tag == "font" else None)
        bg, picture = self._backdrop(d, attrs, up)
        seen = d.get("visibility", "")
        line = d.get("text-decoration", "") + d.get("text-decoration-line", "")
        # `white-space: pre · pre-wrap · pre-line · break-spaces` 는 마크업 안의 줄바꿈을 그린다 — 브라우저처럼 물려받고, 다른 값이 끊는다
        ws = d.get("white-space", "").strip().lower()
        box = _Box(tag, gone, seen in ("hidden", "collapse") or up.unseen and seen != "visible", up.size if size is None else size,
                   col or up.col, bg, picture, up.struck or "line-through" in line or tag in _STRIKE_TAGS and not line,
                   (ws.startswith("pre") or ws == "break-spaces") if ws else up.keeps)
        veiled = _veiled(box)
        return box._replace(veiled=veiled, by=up.by if veiled and up.veiled else self.opened)

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        """여는 태그 하나 — 안 그리는 태그는 건너뛸 깊이로 세고, 그 밖은 줄 경계와 그림 자리를 적은 뒤 규칙 · 스타일로 가린 (숨김 · 글자색 · 바탕) 을 쌓는다."""
        tag = tag.lower()
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        if tag == "style":
            self._style_buf, self._style_media = [], attrs.get("media", "")
        if tag == "head":
            self.head += 1
        elif tag == "body" and self.head:
            self.skip, self.head = max(0, self.skip - self.head), 0
        if tag in _SKIP_TAGS:
            if tag not in _VOID_TAGS:
                self.skip += 1
            self.hidden += tag in _RUNS
            return
        if tag in _CLOSES_P and any(box.tag == "p" for box in self.stack):
            while self.stack and self.stack[-1].tag != "p":
                self.stack.pop()
            if self.stack:
                self.stack.pop()
        self._open(tag, attrs)
        self.pre += tag == "pre"
        # 그림의 숨김도 `<style>` 규칙과 제 `style` 을 함께 본다 — 제 `style` 만 보면 클래스로 숨긴 그림이 글에 서고 파일로 받아진다
        d = {**self._rules_for(tag, attrs), **_decls(attrs.get("style", ""))}
        up = self._top()
        hid = up.gone
        now_hidden = hid or _hard_hidden(d, attrs)
        box = self._box(tag, attrs, d, now_hidden, up)
        if tag == "a":
            self.anchor = None                            # 안 닫힌 앞 링크는 여기서 닫힌다
        if tag in ("img", "input", "a") and not self.skip and not now_hidden and not box.unseen:
            self._drawn(tag, attrs)
        if tag in _VOID_TAGS:
            return
        if now_hidden and not hid:
            self.hidden += 1
        self.stack.append(box)

    def _drawn(self, tag: str, attrs: Mapping[str, str]) -> None:
        """보이는 그림 · 체크 상자 · 링크 하나 — 그림과 상자는 그 자리에 표지를 적고, 링크는 따로 모은다(문서 안 자리 · 스크립트 링크는 빼고)."""
        if tag == "img":
            src = attrs.get("src", "").strip()
            if src:
                self.images.append(src)
                self._image(mark := f"[{IMAGE_WORD} {len(self.images)}]" if self.numbered else f"[{IMAGE_WORD}]")
                if self.anchor is not None:
                    self.anchor.append(mark)
        elif tag == "input":
            if attrs.get("type", "").strip().lower() in ("checkbox", "radio"):
                self._image(CHECKED if "checked" in attrs else UNCHECKED)
        elif (href := attrs.get("href", "").strip()) and not href.lower().startswith(("#", "javascript:")):
            self.anchor = []
            self.links.append((self.anchor, href))

    def handle_startendtag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        """`<tag/>` 꼴 — 여는 태그로 받고, 브라우저가 그 자리에서 닫는 요소만 곧바로 닫는다."""
        self.handle_starttag(tag, attrs_list)
        tag = tag.lower()
        # HTML 요소의 `/>` 는 브라우저가 닫음으로 안 받는다(`<script/>` 는 열린 채다) — 바깥 요소(`_SELF_CLOSED`)만 그 자리에서 닫힌다
        if tag not in _VOID_TAGS and (tag not in _SKIP_TAGS or tag in _SELF_CLOSED):
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        """닫는 태그 하나 — 안 그리는 태그면 건너뛸 깊이를 풀고(`<style>` 이면 모은 규칙을 싣고), 그 밖은 줄 경계를 긋고 그 요소까지 쌓인 것을 걷는다."""
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            if tag == "head":
                if not self.head:
                    return      # `<body>` 가 이미 닫은 머리 — 다시 빼면 본문의 다른 숨김이 풀린다
                self.head -= 1
            if tag == "style" and self._style_buf is not None:
                if _applies(self._style_media):
                    self._load_rules("".join(self._style_buf))
                self._style_buf = None
            self.skip = max(0, self.skip - 1)
            return
        self._close(tag)
        self.anchor = None if tag == "a" else self.anchor
        self.pre = max(0, self.pre - (tag == "pre"))
        if any(box.tag == tag for box in self.stack):
            while self.stack:
                if self.stack.pop().tag == tag:
                    break

    def handle_data(self, data: str) -> None:
        """글 조각 하나 — 안 그리는 태그 · 숨긴 요소 안이면 버리고, 안 보이는 글(``_veiled``)이면 걷어 그 덩이를 한 번 세고, 보이면 적는다. 취소선이 그인
        글과 바탕 그림에 묻힐 수 있는 글은 표지로 감싸 적는다."""
        if self._style_buf is not None:
            self._style_buf.append(data)
        if self.skip:
            return
        box = self._top()
        if box.gone:
            return
        if box.veiled:
            if data.strip():
                if box.by not in self._counted:
                    self._counted.add(box.by)
                    self.hidden += 1
            elif data and not data.strip(" \t\r\n"):
                self._text(" ")                           # 태그 사이의 빈칸 — 보이는 두 글 사이면 낱말을 가른다
            return
        if self.anchor is not None:
            self.anchor.append(data)
        for on, (head, tail, _) in ((_blends(box, any) and (box.picture or len(box.bg) > 1), _ON_PICTURE), (box.struck, _STRUCK)):
            if on:
                data = re.sub(r"\S(?:[^\n]*\S)?", lambda m, head=head, tail=tail: head + m.group(0) + tail, data)
        self._text(data)

    def handle_comment(self, data: str) -> None:
        """빈 주석이 아니면 그 글을 `comments` 에 모으고 본문에는 안 적는다."""
        # 주석은 메일 프로그램도 안 그리고 LLM 에도 안 간다 — 글만 넘기고, 숨긴 글로 셀지는 부르는 쪽이 가른다
        if data.strip():
            self.comments.append(data)

    def _load_rules(self, css: str) -> None:
        """`<style>` 글에서 자리를 안 보는 선택자(태그 · .클래스 · #id 와 그것들을 겹친 것)의 규칙만 골라 `rules` · `compounds` 에 더한다."""
        for sel, body in _rules_in(css):
            d = _decls(body)
            for one in sel.split(","):
                one = one.strip().lower()
                if re.fullmatch(r"[a-z0-9]*(?:[.#][\w-]+)?", one) and one:
                    self.rules.setdefault(one, {}).update(d)
                elif re.fullmatch(r"[a-z0-9]*(?:[.#][\w-]+)+", one):
                    name, *_ = re.split(r"[.#]", one, maxsplit=1)
                    self.compounds.append((name, frozenset(re.findall(r"[.#][\w-]+", one)), d))


class _TableParser(_Parser):
    """HTML → 표 꼴의 줄. 무엇이 보이나는 `_Parser` 그대로고 줄을 적는 갈고리만 다르다 — 숨긴 요소 안에서도 표의 뼈대는 따라가
    열이 안 밀리게 한다. 안 그리는 태그(`skip`) 안의 뼈대는 안 본다."""

    def __init__(self, numbered: bool) -> None:
        super().__init__(False, numbered)
        self.tables: list[_Table] = []                   # 열린 표 — 겹치면 여럿
        self.cells: list[tuple[list, int, int]] = []     # 열린 칸 — (글자 통, colspan, rowspan)

    def _here(self) -> list[str]:
        """지금 글을 적는 통 — 열린 칸이 있으면 그 칸, 없으면 본문."""
        return self.cells[-1][0] if self.cells else self.parts

    def _close_cell(self, table: _Table) -> None:
        """열린 칸이 있으면 모은 글자를 표에 넣고 닫는다."""
        if table.in_cell:
            buf, colspan, rowspan = self.cells.pop()
            table.cell("".join(buf), colspan, rowspan)
            table.in_cell = False

    def _close_table(self) -> None:
        """맨 안쪽 표를 닫아 그 줄들을 내놓는다 — 칸 안에 든 표면 그 칸에, 아니면 본문에 줄로 적는다."""
        table = self.tables[-1]
        self._close_cell(table)
        table.close_row()
        self.tables.pop()
        self._break()
        self._here().append((_ROW_END if self.cells else "\n").join(table.lines()))
        self._break()

    def _open(self, tag: str, attrs: Mapping[str, str]) -> None:
        """여는 태그가 표의 뼈대(표 · 행 · 칸)를 열거나 줄을 가른다 — 안 그리는 태그 안에서는 안 본다."""
        if self.skip:
            return
        table = self.tables[-1] if self.tables else None
        if tag == "table":
            self.tables.append(_Table())
        elif tag == "tr" and table:
            self._close_cell(table)
            table.close_row()
            table.row = []
        elif tag in ("td", "th") and table:
            self._close_cell(table)
            self.cells.append(([], _span(attrs.get("colspan")), _span(attrs.get("rowspan"))))
            table.in_cell = True
        elif tag in ("br", "hr"):
            self._here().append("\n")
        elif tag in _PARA_TAGS or tag in ("tr", "td", "th"):
            self._break()

    def _close(self, tag: str) -> None:
        """닫는 태그가 칸 · 행 · 표를 닫거나 줄을 가른다 — 안 그리는 태그 안에서는 안 본다."""
        if self.skip:
            return
        table = self.tables[-1] if self.tables else None
        if tag in ("td", "th") and table:
            self._close_cell(table)
        elif tag == "tr" and table:
            self._close_cell(table)
            table.close_row()
        elif tag == "table" and table:
            self._close_table()
        elif tag in _PARA_TAGS:
            self._break()

    def _image(self, mark: str) -> None:
        """그림 자리 표지를 앞뒤 빈칸과 함께 지금 칸이나 본문에 적는다."""
        self._here().append(f" {mark} ")

    def _text(self, data: str) -> None:
        """보이는 글 한 조각을 적는다 — 표 안 · 칸 밖의 글자(표 제목)는 표의 한 줄로 따로 세운다."""
        data = self._flowed(data)
        table = self.tables[-1] if self.tables else None
        if table and not table.in_cell:                  # 표 안 · 칸 밖 — 태그 사이의 줄바꿈은 버리고 글자(표 제목)는 한 줄로
            word = re.sub(r"\s+", " ", data).strip()
            if word:
                table.rows.append((word, [], True))
            return
        self._here().append(data)

    def text(self) -> str:
        """다 읽은 뒤의 표 꼴 글 — 안 닫힌 표를 모은 데까지 닫고, 줄마다 겹친 빈칸을 하나로, 잇단 빈 줄을 하나로."""
        while self.tables:                               # 안 닫힌 표 — 모은 데까지 낸다
            self._close_table()
        lines = [re.sub(r"[ \xa0\t\r\f\v]+", " ", line).strip() for line in "".join(self.parts).split("\n")]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def parse(html: str, *, quotes: bool = False, tables: bool = False, numbered: bool = True) -> Visible:
    """HTML 한 편 → `Visible`(꼴은 머리말). `numbered` 가 거짓이면 그림 자리가 번호 없는 「[그림]」 이고 주소는 그대로 `images` 에 든다.
    예외를 안 올린다 — `html.parser` 가 넘어지면 받은 데까지 쓴다."""
    p = _TableParser(numbered) if tables else _Parser(quotes, numbered)
    p.lined = not _LINE_TAGS.search(html or "")
    try:
        p.feed(html or "")
        p.close()
    except Exception:   # noqa: BLE001 — html.parser 는 거의 안 넘어지지만 넘어지면 받은 데까지 쓴다
        pass
    links = tuple(Link(" ".join("".join(words).split()), url) for words, url in p.links)
    return Visible(_spell(p.text()), p.hidden, tuple(p.comments), tuple(p.images), links)


def body(html: str | None, *, numbered: bool = True) -> Visible:
    """본문 HTML 한 편 → JSON 으로 답하는 명령이 실을 `Visible` — 표 꼴로 풀고 보이지 않는 문자까지 걷은 글이다. 이어 읽기의 자리 ·
    글자 수는 이 글로 센다 — 그래야 답에 실린 글과 맞는다."""
    v = parse(html or "", tables=True, numbered=numbered)
    return Visible(invisible(v.text)[0], v.hidden, v.comments, v.images, v.links)


def _linked(links: Iterable[Link], base: str) -> dict[str, str]:
    """링크들 → {주소: 걸린 글} — 같은 주소는 한 번이고(글이 있는 쪽을 쓴다) 메일 · 전화 링크는 뺀다. 보이지 않는 문자는 걷는다."""
    kept: dict[str, str] = {}
    for words, url in links:
        if url.lower().startswith(("mailto:", "tel:")):
            continue
        with contextlib.suppress(ValueError):             # 깨진 주소는 적힌 그대로 댄다
            url = urllib.parse.urljoin(base, url) if base else url
        url = invisible(re.sub(r"[\r\n\t]", "", url))[0]
        kept[url] = kept.get(url) or invisible(words)[0]
    return kept


def link_rows(links: Iterable[Link], base: str = "") -> list[str]:
    """링크마다 「글 — 주소」 한 줄 — 호스트 없는 주소는 ``base`` 에 댄다."""
    return [f"{words} — {url}" if words and words != url else url for url, words in _linked(links, base).items()]


def link_note(links: Iterable[Link], base: str = "") -> str:
    """글에 링크가 있다는 한 마디 — 「본문 링크 3개(survey.example.com) — …」. 없으면 빈 글. 이 손을 부르는 읽기 명령은 다 ``--links`` 로 주소를 낸다."""
    urls = _linked(links, base)
    hosts = [*dict.fromkeys(m[1].lower() for u in urls if (m := _HOST.match(u)))]
    more = f" 밖에 {len(hosts) - HOSTS_NAMED}곳" if len(hosts) > HOSTS_NAMED else ""
    where = f"({' · '.join(hosts[:HOSTS_NAMED])}{more})" if hosts else ""
    return f"본문 링크 {len(urls)}개{where} — 글에는 주소를 안 적었다. 주소는 같은 명령에 --links" if urls else ""


def invisible(text: str) -> tuple[str, int]:
    """(걷은 글, 걷은 수). 서식 문자(폭 없는 문자 · 방향 뒤집기 · 태그 문자)와 줄바꿈 · 탭 밖의 제어 문자를 걷는다. 글자를 바꾸지는
    않는다 — 호환 글자 고르기는 부르는 쪽 몫이다."""
    out, gone = [], 0
    for ch in (text or "").replace("\r\n", "\n").replace("\r", "\n"):
        cat = unicodedata.category(ch)
        if cat == "Cf" or (cat == "Cc" and ch not in "\n\t"):
            gone += 1
            continue
        out.append(ch)
    return "".join(out), gone
