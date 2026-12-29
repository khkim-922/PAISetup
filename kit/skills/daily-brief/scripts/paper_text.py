"""검토서와 회의 한 장이 쓰는 글을 HTML 로 바꾼다 — 표 · 목록 · 굵게를 세우고, 글에 섞인 주소는 눌리지 않는 작은 글로 두며, 웹에서 찾은 출처의 줄만 눌리게 하고, 두 장의 겉은 `assets/paper.html` 에 담는다. 웹에서 직접 찾은 출처가
서는 줄만 눌린다(`sourced`)."""

from __future__ import annotations

import html
import re
from urllib.parse import unquote

from render_base import ASSETS

HEAD = re.compile(r"^(#{1,4})\s+(.+)$")
ROW, RULE = re.compile(r"^\s*\|(.+)\|\s*$"), re.compile(r"^[\s|:-]+$")
POINT = re.compile(r"^\s*(?:[-*]|(\d+)[.)])\s+(.+)$")
LINK, BOLD, CODE = re.compile(r"\[([^\]]+)\]\((\S+?)\)|(https?://[^\s<>)*`]*[^\s<>)*`.,;:])"), re.compile(r"\*\*(.+?)\*\*"), re.compile(r"`([^`]+)`")
NAMED = re.compile(r"\[([^\]]+)\]\((https?://\S+?)\)")   # 이름 붙은 웹 주소

Group = tuple[str, list[str]]   # (줄의 꼴 — head · row · point · para · 빈 글, 이어진 줄들)


def words(text: str) -> str:
    """줄 안 — 이스케이프한 글에 굵게만 세우고, 링크는 이름 뒤에 주소를 작은 글로 둔다. 주소 속의 한글은 한글로 보인다."""
    out = LINK.sub(lambda m: f"{m[1] or ''} \x01{unquote(m[2] or m[3])}\x02", text)
    out = html.escape(out.strip(), quote=True).replace("\x01", "<small>").replace("\x02", "</small>")
    return CODE.sub(r"\1", BOLD.sub(r"<strong>\1</strong>", out))


def sourced(text: str) -> str:
    """웹에서 찾은 출처의 줄 안 — 이름 붙은 웹 주소는 그 이름이 눌린다."""
    out, at = [], 0
    for m in NAMED.finditer(text):
        out += [words(text[at:m.start()]), f' <a href="{html.escape(m[2], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(m[1])}</a>']
        at = m.end()
    return "".join([*out, words(text[at:])])


def table(lines: list[str]) -> str:
    """「|」 줄들 → 표. 첫 줄이 머리다."""
    rows = [[words(c) for c in ROW.match(x)[1].split("|")] for x in lines if not RULE.match(x)]
    cell = lambda tag, row: "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in row) + "</tr>"  # noqa: E731
    return f'<div class="scroll"><table>{cell("th", rows[0])}{"".join(cell("td", r) for r in rows[1:])}</table></div>'


def points(lines: list[str]) -> str:
    """목록의 줄들 → 번호 목록이나 점 목록 — 첫 줄의 꼴이 정한다."""
    found = [POINT.match(x) for x in lines]
    tag = "ol" if found[0][1] else "ul"
    return f"<{tag}>" + "".join(f"<li>{words(m[2])}</li>" for m in found) + f"</{tag}>"


def block(kind: str, lines: list[str]) -> str:
    """같은 꼴이 이어진 줄들 한 덩이 → HTML."""
    if kind == "row":
        return table(lines)
    if kind == "point":
        return points(lines)
    if kind == "head":
        level, text = HEAD.match(lines[0]).groups()
        return f"<h{len(level)}>{words(text)}</h{len(level)}>"
    return f"<p>{words(' '.join(lines))}</p>" if kind == "para" else ""


def kind_of(line: str) -> str:
    """줄 하나의 꼴 — 빈 줄은 덩이를 끊는다."""
    if not line.strip():
        return ""
    return "head" if HEAD.match(line) else "row" if ROW.match(line) else "point" if POINT.match(line) else "para"


def fold(top: str, mark: str, why: str) -> str:
    """접힌 한 칸 — 화면의 접는 자리는 다 이 꼴이다. 접을 것이 없으면 글만 선다."""
    small = f" <small>{mark}</small>" if mark else ""
    return f'<details><summary>{top}{small}</summary><div class="why">{why}</div></details>' if why else f"<p>{top}{small}</p>"


def row(name: str, inner: str, css: str = "") -> str:
    """이름 하나와 그 내용 — 화면의 한 칸. 내용이 없으면 안 선다."""
    return f'<section class="row {css}"><h2>{words(name)}</h2><div>{inner}</div></section>' if inner else ""


def framed(title: str, body: str) -> str:
    """여는 HTML 한 장 — 검토서와 회의 한 장이 함께 쓰는 틀에 탭의 이름과 내용을 채운다."""
    return (ASSETS / "paper.html").read_text(encoding="utf-8").replace("$title", html.escape(title, quote=True)).replace("$body", body)


def groups(text: str) -> list[Group]:
    """글 → 같은 꼴이 이어진 덩이들. 목록의 줄 바로 밑에 이어진 글은 그 줄에 붙인다."""
    out: list[Group] = []
    for line in text.splitlines():
        kind = kind_of(line)
        last = out[-1] if out else ("", [])
        if kind == "para" and last[0] == "point":
            last[1][-1] += " " + line.strip()
        elif kind and kind == last[0] and kind != "head":
            last[1].append(line)
        else:
            out.append((kind, [line]))
    return [g for g in out if g[0]]
