"""메일 한 장(이메일 보고)을 보고 창에서 끌어낸다(`mail_sheet`) — 같은 보고 글로 창을 그대로 짓고(`render.build`), 그 HTML 을 나무로 읽어
메일에만 서는 몇 줄을 끼우고, 창의 `<style>` 을 요소마다 매겨(`css_cascade`) 창이 안 보이는 것과 브라우저에서만 되는 것(단추 · 칸 · 스크립트
· 왼쪽 목록 · 메뉴)을 깎고, 칸을 나란히 세우는 짜임을 표로 낮추고(`mail_layout`), 평문 짝을 읽고(`mail_plain`), 꾸밈을 줄마다의 style 로 박아
조금 줄인(`mail_inline`) 글을 바깥 면 · 840 카드 뼈대에 담는다. 꾸밈 값은 이 파일에 없다 — 창에 더한 것은 손대지 않아도 메일에 선다.
파일을 쓰거나 사용자 폴더를 읽지 않고 망에 닿지 않는다 — 짓는 글만 낸다.

    mail_sheet(text, made, slot, slot_day, mailbox, ready) → {subject, html, text}
"""

from __future__ import annotations

import datetime as dt
import html
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
import prefs_file as P  # noqa: E402
from brief_const import WEEKDAYS  # noqa: E402
from day_plan import take_day  # noqa: E402
from brief_inline import UNID_HEX, plain  # noqa: E402
from brief_text import parse  # noqa: E402
from css_cascade import Rule, Style, cascade, parse_sheet  # noqa: E402
from html_tree import Node, parse as parse_html, serialize  # noqa: E402
from mail_inline import style_attr, write  # noqa: E402
from mail_layout import lower  # noqa: E402
from mail_plain import plain_of  # noqa: E402
from render import Ink, build  # noqa: E402
from render_base import DATELINE  # noqa: E402
from state import state_of  # noqa: E402

MAIL_TAG = "[메일 비서]"
SUBJECT_MAX = 140                              # 제목의 글자 수 — 메일 목록에서 잘리는 만큼보다 넉넉히, 한 줄을 넘는 머리말은 자른다
# 맡길 일이 든 절의 머리에 서는 한 줄 — 메일에서는 누를 수 없어 어디서 맡기나를 댄다
MAIL_TASK_INTRO = "맡기시려면 PC 의 보고 창에서 누르세요 — 메일에서는 맡기실 수 없습니다."
MAIL_META = "{slot} 사람 없이 지은 보고 · PC 의 보고 창에 같은 보고가 떠 있습니다"
MAIL_FOOT = ("「이메일 보고」를 켜 두셔서 보내 드렸습니다 — 이 메일은 본인에게만 갑니다. 그만 받으시려면 PC 의 보고 창 왼쪽 아래 「보고 맞추기」에서 "
             "끄시거나, 대화에서 「보고 메일 그만 보내」 하세요.")
CARD_WIDTH = 840                               # 카드 폭 — 아뜰리에 메일 모드의 상수(PC 웹메일이 주다). 좁은 화면은 max-width 가 줄인다
CARD_PAD = "36px 40px 40px"                    # 카드 안 여백 — 창의 본문 칸(1200 폭 창에서 848)을 `mail_inline.MAIL_SCALE` 로 줄인 폭에 가깝다
OUTER_PAD = "24px 12px"                        # 바깥 면의 여백 — 카드가 면 위에 떠 보인다
CARD_RADIUS = "12px"                           # 카드의 둥근 모 — 창의 상자(카드 · 요약 · 주의 상자)와 같은 값
# 메일 번호 하나 — 괄호에 싸인 고정 글자 꼴이면 괄호째 걷는다(「… 메일(`번호`)까지 봤습니다」 → 「… 메일까지 봤습니다」)
BARE_UNID = re.compile(rf"\s*(?:\(\s*`{UNID_HEX}`\s*\)|`{UNID_HEX}`)")
NUMBER_LINK = re.compile(rf"\[\s*({UNID_HEX})?\s*\]\(mail:({UNID_HEX})\)")   # 글 없이 번호만 든 메일 링크
UNID_ONLY_LINK = "메일"                         # 그 링크가 메일 한 장에서 서는 글
# 창이 아는 브라우저 기본 꾸밈 가운데 창이 기대는 것 — 메일 프로그램은 제 기본값을 넣는다(받는 편집기는 margin 없는 문단에 0 을 넣는다)
UA_CSS = """[hidden] { display: none; } p { margin: 1em 0; } ul, ol { margin: 1em 0; padding-left: 40px; } dl { margin: 1em 0; }
dd { margin-left: 40px; } h1 { font-size: 2em; margin: 0.67em 0; font-weight: bold; } h2 { font-size: 1.5em; margin: 0.83em 0; font-weight: bold; }
h3 { font-size: 1.17em; margin: 1em 0; font-weight: bold; } strong, b { font-weight: bold; } code { font-family: monospace; }"""
FORM_TAGS = frozenset("script style button input textarea select label template noscript".split())   # 메일에서는 못 누르고 못 도는 것
# 창이 보이지만 창에서만 뜻이 서는 것 — 스크립트가 없는 창의 한 줄 · 부탁 칸 대신 선 한 줄 · 빼고 미룬 것 · 맨 위로 · 맨 메일 번호 · 창 머리의
# 부탁 칸을 가리키는 추천 표
WINDOW_ONLY = frozenset(("tick-off", "ask-off", "prefs", "to-top", "unid", "top-tag", "answer-link", "letter-note"))
LEAD_CLASSES = frozenset(("intro", "para"))    # 절 머리 바로 뒤의 문단 — 메일의 「어디서 맡기나」 줄은 이 뒤에 선다


def mail_text(text: str) -> str:
    """메일에 실을 보고 글 — 맨 메일 번호를 걷고 글 없이 번호만 든 메일 링크에 「메일」을 단다. 창은 이 둘을 번호로 보인다."""
    def label(m: re.Match) -> str:
        own = m.group(1)
        return f"[{UNID_ONLY_LINK}](mail:{m.group(2)})" if own is None or own.upper() == m.group(2).upper() else m.group(0)
    return "\n".join(NUMBER_LINK.sub(label, BARE_UNID.sub("", line)) for line in text.split("\n"))


def window_page(text: str, made: dt.datetime, mailbox: str | None, ready: str) -> str:
    """같은 보고 글의 보고 창 HTML — 창과 같은 손(`render.build`)이 짓는다. 메뉴 · 빼고 미룬 것은 깎을 것이라 빈 모습으로 짓는다."""
    page, _, _ = build(parse(text), Ink(mailbox), made, state_of(None), P.Prefs(), ready)
    return page


def piece(tag: str, cls: str, *children: Node | str) -> Node:
    """메일에만 서는 요소 하나 — 창의 class 를 입어 창의 꾸밈으로 선다."""
    node = Node(tag, {"class": cls})
    for c in children:
        node.append(c)
    return node


def add_pieces(main: Node, slot: str, made: dt.datetime) -> None:
    """메일에만 서는 줄 — 지은 때 자리에 「사람 없이 지은 보고」 한 줄, 맡길 일이 든 절의 머리말 뒤에 어디서 맡기나, 끝에 끄는 자리와 지은 때."""
    for node in main.walk():
        if "dateline" in node.classes():
            node.children = []
            node.append(MAIL_META.format(slot=slot))
            break
    for sec in [n for n in main.walk() if n.tag == "section"]:
        if any("todo" in n.classes() for n in sec.walk()):
            after_lead(sec, piece("p", "intro", MAIL_TASK_INTRO))
    foot = main.find("footer")
    if foot is not None:
        foot.children = []
        foot.append(piece("p", "dateline", MAIL_FOOT, Node("br"), DATELINE.format(made, WEEKDAYS[made.weekday()], made)))


def after_lead(sec: Node, line: Node) -> None:
    """절의 머리(`h2` — 접힌 절이면 그 머리를 싼 `summary`)와 바로 뒤의 문단(머리말 · 문단)들 다음에 한 줄을 끼운다."""
    head = next((n for n in sec.walk() if n.tag == "h2"), None)
    holder = head.parent if head is not None and head.parent.tag == "summary" else head
    box = holder.parent if holder is not None else sec
    kids = box.elements()
    at = kids.index(holder) + 1 if holder is not None else 0
    while at < len(kids) and LEAD_CLASSES.intersection(kids[at].classes()):
        at += 1
    box.insert(box.children.index(kids[at]) if at < len(kids) else len(box.children), line)


def prune(main: Node, styles: dict[int, Style]) -> None:
    """창에서만 서는 것을 깎는다 — 창이 안 보이는 것(`display: none` · 숨김), 누르고 치는 것(`FORM_TAGS`), 창에서만 뜻이 서는 것(`WINDOW_ONLY`)."""
    for pick in [n for n in main.walk() if "pick" in n.classes()]:      # 정하실 말 — 고르는 칸 대신 그 말들을 나란히
        words = [o.text() for o in pick.walk() if o.tag == "option" and o.attrs.get("value")]
        pick.children = []
        pick.append(f"[{' / '.join(words)}]")
    for node in list(main.walk()):
        if node is main:
            continue
        if node.tag in FORM_TAGS or WINDOW_ONLY.intersection(node.classes()) or styles[id(node)].get("display") == "none":
            node.remove()


def subject_of(text: str, made: dt.datetime, slot: str, slot_day: dt.date | None) -> str:
    """제목 — 「[메일 비서] 칸의 날 M/D(요일) 칸의 시각 보고 — 머리말(없으면 보고 제목)」. 칸의 날(`slot_day`)이 없으면 지은 날이다."""
    rep = parse(mail_text(text))
    take_day(rep)                                  # 「시간표:」 줄은 머리말이 아니다
    head = rep.sections[0].blocks
    lede = " ".join(head[0].lines) if head and head[0].kind == "para" else ""
    on = slot_day or made.date()
    day = f"{on.month}/{on.day}({WEEKDAYS[on.weekday()]})"
    words = " ".join(plain(f"{MAIL_TAG} {day} {slot} 보고 — {lede or rep.title or ''}").split())
    return words if len(words) <= SUBJECT_MAX else words[:SUBJECT_MAX - 1] + "…"


def sheet_rules(root: Node) -> list[Rule]:
    """매길 규칙 — 창이 기대는 브라우저 기본(`UA_CSS` · 출처 0) 위에 창의 `<style>`(출처 1)."""
    style = root.find("style")
    return parse_sheet(UA_CSS, origin=0) + parse_sheet(style.text() if style else "")


def skeleton(subject: str, root: Node, main: Node, styles: dict[int, Style]) -> str:
    """메일 한 장의 뼈대 — 바깥 면 표 안에 카드 표 하나, 그 칸에 창의 본문(`main` — 꼴을 박은 뒤라 이름이 바뀌었을 수 있어 받는다)의 아이들. 면 · 카드의 색은 창의 값(`html` 자리의 사용자 정의
    값)이고, 카드 칸에는 창의 `body` 꾸밈(글꼴 · 글자 크기 · 줄 간격 · 색 · 줄바꿈)을 다시 댄다 — 아웃룩 계열은 표에서 상속이 끊긴다."""
    custom = styles[id(root.find("html"))].custom
    inner = "".join(serialize(c) for c in main.children)
    table = 'cellpadding="0" cellspacing="0" border="0" role="presentation"'
    text_look = style_attr([(p, v) for p, v in styles[id(root.find("body"))].decls if p not in ("margin", "background")])
    line = f"1px solid {custom.get('--border', '')}"
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(subject)}</title></head><body style="margin:0;padding:0;">'
            f'<table width="100%" {table} style="background-color:{custom.get("--raised", "")};padding:{OUTER_PAD};"><tr><td align="center">'
            f'<table width="{CARD_WIDTH}" {table} style="width:{CARD_WIDTH}px;max-width:100%;background-color:{custom.get("--bg", "")};'
            f'border:{line};border-radius:{CARD_RADIUS};{text_look}"><tr><td style="padding:{CARD_PAD};{text_look}">{inner}</td></tr></table>'
            "</td></tr></table></body></html>")


def mail_sheet(text: str, made: dt.datetime, slot: str, slot_day: dt.date | None = None, mailbox: str | None = None,
               ready: str = "") -> dict:
    """보고 글 한 장 → 메일 한 장 {subject, html, text} — 창 짓기(`window_page`) → 나무 → 메일의 줄 끼우기(`add_pieces`) → 꾸밈 매기기(`cascade`)
    → 깎기(`prune`) → 표로 낮추기(`lower`) → 평문 짝(`plain_of`) → 꾸밈 박기(`write`) → 뼈대(`skeleton`). `mailbox` 가 있으면 근거 메일이 웹메일
    링크로 선다. `ready` 는 창과 같은 값(부탁을 여는 앱 — `asks.opener`)이다 — 창과 같은 줄이 선다. 끝의 「… 지음」은 늘 지은
    때(`made`)다 — 저녁 칸의 보고가 자정 뒤에 지어지면 제목은 그 칸의 날, 지음은 다음 날이다."""
    root = parse_html(window_page(mail_text(text), made, mailbox, ready))
    main = root.find("main")
    add_pieces(main, slot, made)
    styles = cascade(root, sheet_rules(root))
    prune(main, styles)
    lower(main, styles)
    plain_text = plain_of(main, styles)
    write(main, styles)
    subject = subject_of(text, made, slot, slot_day)
    return {"subject": subject, "html": skeleton(subject, root, main, styles), "text": plain_text}
