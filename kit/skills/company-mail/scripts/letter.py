"""아뜰리에 지면을 내 메일로 보낼 때 무엇이 본문이고 무엇이 첨부인가를 정한다 — 문서는 지면이 곧 본문, 웹페이지와 장표는 파일로 붙고 본문에는 제목 · 여는 법 한 줄 · 첫 그림이 서며, 붙는 파일의 이름도 여기서 짓고, 보내는 것은 `mailer` 가 한다.
아뜰리에 앱의 [내 메일로](사내 중계)와 `to-me`(웹메일)가 함께 쓴다. 보내지도 찍지도 않는다.

부르는 꼴::

    import letter, mailer
    mailer.send(**letter.pack("web", title, html, picture=png), to=me, sender=me)       # 사내 중계로 한 통
    letter.picture_block("web", title, html, "data:image/png;base64,…")                             # 사람이 쓴 글 아래에 놓을 그림 한 덩이

형태(``FORMS``) — 문서(``mail``)는 지면이 곧 본문이다. 웹페이지(``web``)와 장표(``deck``)는 파일로 붙고 본문에는 그 첫 그림이 선다 — 사내
메일은 ``<style>`` 을 버려 그 지면을 본문에 못 싣는다. 아뜰리에 앱과 이 스킬의 명령이 같은 조각으로 꾸려, 어디서 보내도 같은 메일이다.
"""

from __future__ import annotations

import re
from html import escape

import first_picture

FORMS = ("mail", "web", "deck")
PICTURE_NAME = "first.png"
# 붙은 파일의 확장자 → 그것을 여는 법 한 줄
OPENING = {".pdf": "붙인 PDF 파일을 열어 보세요.", ".html": "붙인 HTML 파일을 PC 에서 내려받아 열면 브라우저에 보입니다. 모바일 기기에서는 꾸밈이 빠져 보일 수 있습니다."}
_NAME_BAD = re.compile(r'[\\/:*?"<>|]+')
_NAME_MAX = 100  # 붙이는 파일 이름의 글자 수 끝


def pack(form: str, title: str, html: str, *, pdf: bytes | None = None, with_file: bool = False, picture: bytes | None = None) -> dict:
    """지면 한 장 → ``mailer.send`` 에 넘길 인자(``subject`` · ``html`` · ``text`` · ``attachments`` · ``pictures`` 가운데 든 것). ``pdf`` 는
    장표의 PDF 바이트로, 있으면 HTML 대신 그것이 붙는다. ``with_file`` 은 본문으로 가는 문서에 파일도 붙이고, ``picture`` 는 첫 그림의
    PNG(``first_picture.shoot``)다 — 없으면 글만 선다."""
    title = " ".join(title.split()) or "무제"
    name, page = _file_name(title), html.encode("utf-8")
    if form == "mail":
        return {"subject": title, "html": html, "attachments": [(f"{name}.html", page)] if with_file else []}
    ending, data = (".pdf", pdf) if pdf else (".html", page)
    say = OPENING[ending]
    packed = {"subject": title, "text": f"{title}\n\n{say}", "attachments": [(name + ending, data)]}
    if picture:
        packed |= {"html": f"<p>{escape(title)}</p><p>{escape(say)}</p>" + picture_block(form, title, html, f"cid:{PICTURE_NAME}"),
                   "pictures": [(PICTURE_NAME, picture)]}
    return packed


def picture_block(form: str, title: str, page: str, src: str) -> str:
    """첫 그림 한 덩이의 HTML — 화면에서 보던 폭 그대로 서고, 메일 창이 더 좁으면 창에 맞는다. ``page`` 는 그 그림을 찍은 지면의 HTML, ``src`` 는 그림의 주소(``cid:`` · ``data:``)다.
    사내 메일이 ``<style>`` 을 버려 꾸밈은 태그에 적는다."""
    return (f'<p><img src="{src}" width="{first_picture.view_of(form, page).width}" alt="{escape(title)}" '
            'style="max-width:100%;height:auto;border:1px solid #d0d0d0"></p>')


def _file_name(title: str) -> str:
    """붙이는 파일의 이름감 — 제목에서 파일 이름에 못 쓰는 글자를 걷는다."""
    return " ".join(_NAME_BAD.sub(" ", title).split())[:_NAME_MAX].strip(" .") or "문서"
