"""이메일 보고의 생김새를 정한다 — 글자 크기 · 빛깔 · 카드의 폭 · 가는 줄 · 하루의 막대 · 접어 둔 묶음 · 조심하실 것의 면이고, 빛깔과 글꼴은 보고 창의 틀(`assets/report.html`)에서 읽어 창을 바꾸면 함께 바뀐다. 메일 프로그램마다
되는 꼴로만 짓는다 — 꾸밈은 요소마다의 `style`, 칸은 표다."""

from __future__ import annotations

import html
import re

from render_base import TEMPLATE
from render_ink import WindowSkin

WINDOW = TEMPLATE.read_text(encoding="utf-8")
TONES = dict(re.findall(r"--([\w-]+):\s*(#(?:[0-9a-fA-F]{3}){1,2})\b", WINDOW))   # 보고 창의 빛깔 — 이름마다 값
INK, SOFT, LINE, BG, CARD = (TONES[x] for x in ("ink", "soft", "line", "bg", "card"))                    # 글 · 덧말 · 가는 줄 · 바깥 면 · 카드의 면
HEAD, HEAD_INK, HEAD_SOFT = (TONES[x] for x in ("head", "head-ink", "head-soft"))                         # 머리의 면과 그 위의 글
MAIN, PICK, HOT, HOT_BG = (TONES[x] for x in ("main", "pick", "hot-head", "hot-bg"))                      # 머리와 정하실 것 · 그 면 · 급하거나 조심하실 것 · 그 면
FONT = "font-family:" + ",".join(x.strip() for x in re.search(r"\bbody\s*\{[^}]*?font:[^\"]*([^;]+);", WINDOW)[1].replace('"', "").split(",")[-3:])   # 창의 글꼴 가운데 윈도우가 드는 끝의 셋 — 칸마다 다시 적혀 메일의 크기가 되니 따옴표를 뺀다
CARD_WIDTH, INNER = 840, "92%"                    # 카드의 폭 · 그 안에서 글이 차지하는 몫 — 좁은 화면에서는 둘레가 함께 준다
OUTER_PAD = "20px 0 28px"  # 메일 카드 바깥의 빈자리(위 · 좌우 · 아래)
TABLE = 'cellpadding="0" cellspacing="0" border="0" role="presentation"'
HIDDEN = f"display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;color:{HEAD}"
# 글의 꼴 — 이름마다 (요소, 꾸밈)
LOOKS = {
    "date": ("p", f"font-size:14px;line-height:1.5;color:{HEAD_SOFT}"),
    "big": ("h1", f"font-size:25px;line-height:1.35;font-weight:700;color:{HEAD_INK}"),
    "lead": ("p", f"font-size:15px;line-height:1.6;color:{HEAD_SOFT}"),
    "small-part": ("h2", f"font-size:15px;line-height:1.5;font-weight:700;color:{MAIN}"),
    "fold": ("span", f"font-size:15px;line-height:1.5;font-weight:700;color:{MAIN}"),
    "line": ("p", "font-size:15px;line-height:1.6"),
    "plan": ("span", "font-size:15px;line-height:1.6"),                    # 나란한 칸의 글은 span 이다 — 평문 짝에서 한 줄로 이어 선다
    "day": ("span", "font-size:14px;font-weight:700"),
    "day-line": ("p", "font-size:14px;line-height:1.6"),
    "day-soft": ("p", f"font-size:14px;line-height:1.6;color:{SOFT}"),
    "day-hot": ("p", f"font-size:14px;line-height:1.6;color:{HOT}"),
    "count": ("span", f"font-size:13px;color:{MAIN}"),
    "note": ("p", f"font-size:14px;line-height:1.6;color:{SOFT}"),
}


class MailSkin(WindowSkin):
    """메일의 줄 안 겉 — 사람 · 회의실은 이름만, 고정 글자는 그냥 글, 표지는 빛깔만 든 굵은 글이다. 메일로 가는 길은 줄 끝의 「원래 메일」 하나다(`mail_link`)."""

    def code(self, words: str) -> str:
        """고정 글자 — 그냥 글."""
        return html.escape(words, quote=True)

    def person(self, inner: str, addr: str) -> str:
        """사람 — 이름만."""
        return inner

    def room(self, inner: str, rid: str) -> str:
        """회의실 — 이름만."""
        return inner

    def pill(self, words: str, over: bool) -> str:
        """표지 — 굵은 글, 넘친 것이면 붉게."""
        return hot(html.escape(words, quote=True)) if over else f"<b>{html.escape(words, quote=True)}</b>"

    def bold(self, inner: str) -> str:
        """굵게."""
        return f"<b>{inner}</b>"


def hot(words: str) -> str:
    """급하거나 살피실 것을 이르는 몇 글자."""
    return f'<b style="color:{HOT}">{words}</b>'


def tag(words: str) -> str:
    """이름 뒤에 작게 붙는 표 — 정하실 것."""
    return f'<b style="font-size:12px;font-weight:700;color:{MAIN};background:{PICK};white-space:nowrap">&nbsp;{words}&nbsp;</b>'


def soft(words: str) -> str:
    """곁에 두는 몇 글자."""
    return f'<span style="font-size:14px;font-weight:400;color:{SOFT}">{words}</span>'


def mail_link(words: str, url: str) -> str:
    """원래 메일을 웹메일에서 여는 길 — 주소를 모르면 글만."""
    return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" style="color:{MAIN}">{words}</a>' if url else words


def text(look: str, words: str, top: int = 0) -> str:
    """글 한 덩이 — 이름 붙은 꼴(`LOOKS`)로. 글이 비면 빈 글이다."""
    tag, css = LOOKS[look]
    return f'<{tag} style="margin:{f"{top}px 0 0" if top else "0"};{css}">{words}</{tag}>' if words else ""


def cell(inner: str, css: str = "", attrs: str = "") -> str:
    """표의 칸 하나 — 글자는 칸마다 다시 댄다(표에서 물려받기가 끊기는 메일 프로그램이 있다)."""
    return f'<td{attrs} style="{FONT};color:{INK}{";" + css if css else ""}">{inner}</td>'


def row(inner: str, top: int = 0, css: str = "") -> str:
    """본문의 한 줄 — 위의 빈자리와 함께."""
    return f"<tr>{cell(inner, f'padding:{top}px 0 0{';' + css if css else ''}')}</tr>" if inner else ""


def fold(name: str, inner: str) -> str:
    """접어 둔 묶음 — 이름을 누르시면 펴진다. 접기를 모르는 메일 프로그램에서는 이름 밑에 펴진 채 선다(이름의 꼴은 안의 span 이 들어, 겉이 걷혀도 남는다)."""
    return f'<details style="padding:9px 0;border-bottom:1px solid {LINE}"><summary style="cursor:pointer;color:{MAIN}">{text("fold", html.escape(name))}</summary>{inner}</details>' if inner else ""


def pair_row(left: str, right: str, wide: int = 0) -> str:
    """두 칸이 나란한 줄 — 밑에 가는 줄. `wide` 는 왼쪽 칸의 폭(없으면 글만큼)이고, 그때 오른쪽이 글이다."""
    under = f"padding:8px 0;border-bottom:1px solid {LINE}"
    if wide:
        return f'<tr>{cell(left, f"{under};padding-right:10px;font-size:14px;line-height:1.6", f" width={wide} valign=top")}{cell(right, under, " valign=top")}</tr>'
    return f'<tr>{cell(left, under, " valign=top")}{cell(right, f"{under};padding-left:10px;white-space:nowrap", " align=right valign=top")}</tr>'


def rows_table(rows: str) -> str:
    """줄들을 담는 표."""
    return f'<table width="100%" {TABLE}>{rows}</table>' if rows else ""


def bullet(words: str, top: int = 5) -> str:
    """목록의 한 줄 — 둘째 줄부터는 점 뒤에 맞춰 선다. 메일의 목록은 다 이 꼴이다."""
    return f'<p style="margin:{top}px 0 0 12px;text-indent:-12px;{LOOKS["line"][1]}">· {words}</p>'


def bullets(lines: list[str]) -> str:
    """목록."""
    return "".join(map(bullet, lines))


def hours_bar(hours: list[int], tones: list[str]) -> str:
    """하루의 막대 — 위에 시각의 숫자, 밑에 한 시간을 고르게 가른 칸의 빛깔(`tones`). 때는 밑의 줄들이 글로 다시 말하니 화면을 읽어 주는 손과 평문 짝은 건너뛴다(`aria-hidden`)."""
    each = len(tones) // len(hours)
    heads = "".join(f'<td colspan="{each}" style="{FONT};font-size:12px;line-height:1.4;color:{SOFT};padding:0 0 3px;border-left:1px solid {LINE}">&nbsp;{h}</td>' for h in hours)
    slots = "".join(f'<td width="{100 / len(tones):.2f}%" height="12" bgcolor="{x}" style="background:{x};font-size:0;line-height:0;height:12px">&nbsp;</td>' for x in tones)
    return f'<table width="100%" aria-hidden="true" {TABLE} style="margin:10px 0 4px;table-layout:fixed"><tr>{heads}</tr><tr>{slots}</tr></table>'


def callout(inner: str) -> str:
    """조심하실 것 — 면이 다르다. 이 면은 조심하실 것에만 선다."""
    return f'<table width="100%" {TABLE}><tr>{cell(inner, f"padding:14px 16px;background:{HOT_BG}", f" bgcolor={HOT_BG}")}</tr></table>'


def sheet(subject: str, preview: str, head: str, body: str) -> str:
    """메일 한 장의 뼈대 — 바깥 면 위의 카드 하나, 그 안에 머리의 면(`head`)과 본문의 줄들(`body` — `row` 를 이은 것). `preview` 는 메일 목록의 미리보기에만 선다."""
    inner = lambda rows: f'<table width="{INNER}" align="center" {TABLE}>{rows}</table>'  # noqa: E731
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(subject)}</title></head><body style="margin:0;padding:0;background:{BG}">'
            f'<div style="{HIDDEN}">{html.escape(preview)}</div>'
            f'<table width="100%" {TABLE} bgcolor="{BG}" style="background:{BG}"><tr><td align="center" style="padding:{OUTER_PAD}">'
            f'<table width="{CARD_WIDTH}" {TABLE} bgcolor="{CARD}" style="width:100%;max-width:{CARD_WIDTH}px;background:{CARD};word-break:keep-all;overflow-wrap:break-word">'
            f'<tr><td bgcolor="{HEAD}" style="background:{HEAD};padding:20px 0 18px">{inner(head)}</td></tr>'
            f'<tr><td style="padding:0 0 32px">{inner(body)}</td></tr></table></td></tr></table></body></html>')
