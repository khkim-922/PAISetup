"""창과 메일 한 장이 함께 쓰는 그림 바탕 — 줄 안의 꼴을 읽는 한 걸음(`inline_walk` — 겉을 받아 끼운다), 웹메일에서 메일 한 통을 여는 주소
(`mail_url` — 창이 제 HTML 에 남긴 주소 틀에서 메일함 주소를 되읽는 `mailbox_in` 과 짝), 지은 때의 꼴, 시각 없는 모임의 말.
창의 틀 자리(`TEMPLATE` — 창이 그 틀을 채우고, 메일 한 장은 그 틀로 지은 창에서 끌어낸다). 여기서는 파일을 읽지 않고 망에 닿지 않는다.
"""

from __future__ import annotations

import html
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 brief_inline.py — `-I` 로 돌아도 싣는다
from brief_inline import APPROVAL, INLINE, UNID  # noqa: E402

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "assets" / "report.html"   # 보고 창의 틀 — 창과 메일 한 장의 꾸밈(`<style>`)의 원본
MAIL_URL = "{mailbox}/XML_Inbox/{unid}?OpenDocument"   # 웹메일에서 그 메일을 여는 주소 — 폴더에만 든 메일에도 먹는다
MAIL_HOLE = "UNID"                                     # 창이 남기는 주소 틀의 메일 번호 자리 — 창의 스크립트(`report.js`)도 이 글로 갈아 끼운다
MAIL_HREF_ATTR = "data-mail-href"                      # 창이 「보고 맞추기」에 남기는 주소 틀의 속성 — 메일 한 장이 같은 보고의 창에서 메일함 주소를 되읽는다
MAIL_HREF = re.compile(rf'{MAIL_HREF_ATTR}="([^"]*)"')
DATELINE = "{:%Y-%m-%d}({}) {:%H:%M} 지음"
NO_TIME_SAID = "메일에 시각이 없어 넣지 못합니다 — 시각을 정해 대화에서 「그 약속 ○시로 넣어 줘」 하시면 넣습니다."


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
    """줄 안의 꼴을 왼쪽부터 읽어 겉(`skin` — 창의 `render.WindowSkin`)으로 짓는다: 고정 글자 · 메일 링크 · 사람 · 회의실 · 결재 문서 · 표지 · 굵게. 꼴 밖의 글과 꼴이
    아닌 표시(번호가 아닌 mail: · 빈 표지)는 이스케이프해 쓴 그대로 둔다. 링크 글 속은 겉의 `inside()` 로 한 번 더 읽는다."""
    out, at = [], 0
    for m in INLINE.finditer(text):
        out.append(html.escape(text[at:m.start()], quote=True))
        at = m.end()
        if m.group("code") is not None:
            out.append(skin.code(m.group("code")))
        elif m.group("ref") is not None:
            ref, label = m.group("ref"), m.group("label")
            if not UNID.match(ref):
                skin.bad_ref()
                out.append(html.escape(m.group(0), quote=True))
                continue
            inner = inline_walk(label, skin.inside()) if label.strip() else html.escape(ref.upper(), quote=True)
            out.append(skin.mail(inner, ref))
        elif m.group("pref") is not None:
            out.append(skin.person(inline_walk(m.group("plabel"), skin.inside()), m.group("pref").strip()))
        elif m.group("rref") is not None:
            out.append(skin.room(inline_walk(m.group("rlabel"), skin.inside()), m.group("rref")))
        elif m.group("aref") is not None:              # 결재 문서 — id 의 꼴이 아니면 쓴 그대로 글자로 두고 센다
            if not APPROVAL.match(m.group("aref")):
                skin.bad_approval()
                out.append(html.escape(m.group(0), quote=True))
                continue
            out.append(skin.approval(inline_walk(m.group("alabel"), skin.inside()), m.group("aref")))
        elif m.group("sref") is not None:              # 절의 종류 표지 — 사람에게는 이름만 선다
            out.append(inline_walk(m.group("slabel"), skin))
        elif m.group("pill") is not None:
            words = m.group("pill").strip()
            out.append(skin.pill(words, bool(m.group("over"))) if words else html.escape(m.group(0), quote=True))
        else:
            out.append(skin.bold(inline_walk(m.group("bold"), skin)))
    out.append(html.escape(text[at:], quote=True))
    return "".join(out)
