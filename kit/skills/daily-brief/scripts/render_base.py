"""창과 메일 한 장이 함께 쓰는 그림 바탕 — 줄 안의 꼴을 읽는 한 걸음(`inline_walk`), 메일 한 통을 여는 주소(`mail_url`)와 그 짝(`mailbox_in`), 시각 없는 모임의 말, 일이 아닌 장의 겉(`side_sheet`). 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import html
import pathlib
import re

from brief_inline import APPROVAL, INLINE, UNID

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
TEMPLATE = ASSETS / "report.html"   # 보고 창의 틀 — 빛깔은 메일 한 장도 여기서 읽는다(`mail_look`)
MAIL_URL = "{mailbox}/XML_Inbox/{unid}?OpenDocument"   # 웹메일에서 그 메일을 여는 주소 — 폴더에만 든 메일에도 먹는다
MAIL_HOLE = "UNID"                                     # 창이 남기는 주소 틀의 메일 번호 자리 — 창의 스크립트(`report.js`)도 이 글로 갈아 끼운다
MAIL_HREF_ATTR = "data-mail-href"                      # 창이 「보고 맞추기」에 남기는 주소 틀의 속성 — 메일 한 장이 같은 보고의 창에서 메일함 주소를 되읽는다
MAIL_HREF = re.compile(rf'{MAIL_HREF_ATTR}="([^"]*)"')
PUT_NOKEY = "이 창에서는 넣지 않습니다 — 까닭은 위 카드에 적었습니다"   # 열쇠를 못 받은 「일정 넣기」의 줄에 서는 말
NO_TIME_SAID = "메일에 시각이 없어 넣지 못합니다 — 시각을 정해 대화에서 「그 약속 ○시로 넣어 줘」 하시면 넣습니다."
MENU_TITLE, QUIET_TITLE, HOME_GO = "보고 맞추기", "빼고 미룬 것", "보던 일로 돌아가기"


def mail_url(mailbox: str, unid: str) -> str:
    """웹메일에서 그 메일을 여는 주소 — 메일 번호는 큰 글자로."""
    return MAIL_URL.format(mailbox=mailbox, unid=unid.upper())


def mailbox_in(page: str) -> str | None:
    """창 HTML 이 남긴 주소 틀(`MAIL_HREF_ATTR`)에서 메일함 주소 — 틀이 없거나 비었거나 `MAIL_URL` 의 꼴이 아니면 None. 주소의 꼴은 부르는 쪽이
    다시 잰다."""
    got = MAIL_HREF.search(page)
    href = html.unescape(got.group(1)) if got else ""
    head, sep, tail = MAIL_URL.partition("{unid}")
    lead = head.removeprefix("{mailbox}")
    if not (sep and href.endswith(MAIL_HOLE + tail) and lead in href):
        return None
    return href.removesuffix(lead + MAIL_HOLE + tail) or None


def inline_walk(text: str, skin) -> str:
    """줄 안의 꼴을 왼쪽부터 읽어 겉(`skin` — `render_ink.WindowSkin` · `mail_look.MailSkin`)으로 짓는다. 꼴 밖의 글과 꼴이 아닌 표시(번호가 아닌 mail: · 빈 표지)는 이스케이프해 쓴
    그대로 두고, 메일과 결재 문서는 글만 선다. 링크 글 속은 겉의 `inside()` 로 한 번 더 읽는다."""
    out, at = [], 0
    for m in INLINE.finditer(text):
        out.append(html.escape(text[at:m.start()], quote=True))
        at = m.end()
        if m.group("code") is not None:
            out.append(skin.code(m.group("code")))
        elif m.group("ref") is not None:
            ref, label = m.group("ref"), m.group("label")
            if not UNID.match(ref):
                out.append(html.escape(m.group(0), quote=True))
                continue
            inner = inline_walk(label, skin.inside()) if label.strip() else html.escape(ref.upper(), quote=True)
            out.append(inner)
        elif m.group("pref") is not None:
            out.append(skin.person(inline_walk(m.group("plabel"), skin.inside()), m.group("pref").strip()))
        elif m.group("rref") is not None:
            out.append(skin.room(inline_walk(m.group("rlabel"), skin.inside()), m.group("rref")))
        elif m.group("aref") is not None:              # 결재 문서 — id 의 꼴이 아니면 쓴 그대로 글자로 둔다
            if not APPROVAL.match(m.group("aref")):
                out.append(html.escape(m.group(0), quote=True))
                continue
            out.append(inline_walk(m.group("alabel"), skin.inside()))
        elif m.group("sref") is not None:              # 절의 종류 표지 — 사람에게는 이름만 선다
            out.append(inline_walk(m.group("slabel"), skin))
        elif m.group("pill") is not None:
            words = m.group("pill").strip()
            out.append(skin.pill(words, bool(m.group("over"))) if words else html.escape(m.group(0), quote=True))
        else:
            out.append(skin.bold(inline_walk(m.group("bold"), skin)))
    out.append(html.escape(text[at:], quote=True))
    return "".join(out)


def side_sheet(key: str, title: str, data: str, body: str, seat: str) -> str:
    """일이 아닌 장 하나의 겉 — 이름 · 몸 · 아래의 한 줄과 보던 일로 돌아가는 단추."""
    return (f'<article class="item extra" id="{key}"{data} aria-labelledby="h-{key}"><div class="body"><h3 id="h-{key}">{title}</h3>{body}</div>'
            f'<div class="foot">{seat}<div class="acts"><button type="button" class="quiet home">{HOME_GO}</button></div></div></article>')
