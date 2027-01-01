"""임시메일에 넣은 글을 다룬다 — 다시 고칠 때 찾을 표지로 감싸기, 본문에 박힌 그림을 알아보고 걷기, HTML 에서 사람이 볼 글자만 뽑기, 저장한 판에서 넣은 글과 그 뒤에 붙은 서명을 가르기."""

from __future__ import annotations

import dataclasses
import os
import re

import visible as VISIBLE
from screen_hand import TEXT_MARK

BODY_OPEN = re.compile(r"<body\b[^>]*>", re.IGNORECASE)   # 문서 꼴의 몸 여는 태그 — 표지는 그 안쪽을 감싼다
BODY_CLOSE = re.compile(r"</body\s*>", re.IGNORECASE)
# body 의 자식 선택자 — 그런 문서의 body 안을 감싸면 그 규칙이 어긋난다. 태그(`<body>` · `</body>`)의 body 는 안 센다
BODY_CHILD_RULE = re.compile(r"(?<![</\w-])body\s*>", re.IGNORECASE)
# 본문에 박힌 ``data:`` 그림 — 편집 화면만 본문 조각으로 떼어 저장한다
DATA_IMAGE = re.compile(r"""<img\b[^>]*?\ssrc\s*=\s*(["']?)data:[^>]*>""", re.IGNORECASE)
MISSING_SHOWN = 40           # 저장한 판에 안 든 글을 알릴 때 그 글의 앞 글자 수 — 어느 조각인지 알아볼 만큼
SIGNATURE_TAIL = 400         # 저장한 판에서 보일 서명 몫의 글자 수 — 서명 한 덩이(이름 · 부서 · 연락처)가 든다


def body_view(markup: str):
    """메일 HTML → ``visible.Visible`` 통째 — 글(``visible.invisible`` 을 지난 것) · 숨긴 덩이 수 · 그림 주소. 그려지는 그림은 글에
    「[그림 N]」 으로 선다. 받는 사람 눈에 안 보이는 글(숨긴 요소 · 바탕색 글 · 스크립트 · 주석)은 곁의 ``visible`` 이 걷는다."""
    v = VISIBLE.parse(markup or "")
    return dataclasses.replace(v, text=VISIBLE.invisible(v.text or "")[0])


def is_document(html: str) -> bool:
    """제 모양을 가진 문서 꼴(``<body>`` 가 든 HTML)인가 — 감싸지 않는 쪽이다."""
    return bool(re.search(r"<body[\s>]", html, re.IGNORECASE))


def has_data_image(html: str) -> bool:
    """본문에 박힌 그림(``data:``)이 있나."""
    return bool(DATA_IMAGE.search(html))


def without_data_images(html: str) -> str:
    """박힌 그림을 걷은 본문 — 글 · 모양은 그대로다."""
    return DATA_IMAGE.sub("", html)


def show_body(plan: dict, word: str) -> None:
    """지을 메일의 글을 ``word`` 머리 아래 찍는다 — HTML 이면 그대로 나간다는 말과 거기서 뽑은 글자를 낸다."""
    print(f"--- {word}" + (" — HTML 그대로 나간다 · 아래는 거기서 뽑은 글자다. 모양은 그 파일을 브라우저로 열어 본다"
                          if plan["is_html"] else "") + " ---")
    print(plan["body"])


def marked_text(html: str) -> str:
    """나갈 HTML 을 표지 달린 div 로 감싼다 — 임시메일을 다시 고칠 때 그 자리만 갈아 끼우게. 문서 꼴(``<body>`` 가 든 것 · 아뜰리에가
    지은 지면)은 body 안쪽을 감싼다 — 서명은 ``</body>`` 앞에 붙어 표지 밖에 서고, 편집기는 body 안쪽만 열어 조각과 같은 짜임이 된다.
    body 의 자식 선택자(``BODY_CHILD_RULE``)를 쓰는 문서는 감싸면 그 규칙이 어긋나 그대로 둔다 — 그런 메일은 글을 통째로 못 간다."""
    box = f'<div id="{TEXT_MARK}{os.urandom(6).hex()}">'
    if not is_document(html):
        return f"{box}{html}</div>"
    if BODY_CHILD_RULE.search(html):
        return html
    start = BODY_OPEN.search(html).end()
    ends = [m.start() for m in BODY_CLOSE.finditer(html, start)]
    end = ends[-1] if ends else len(html)
    return f"{html[:start]}{box}{html[start:end]}</div>{html[end:]}"


# 저장한 본문 끝에 서버가 첨부마다 지어 붙이는 표 — 첨부 아이콘으로 알아본다. 서명이 아니다
ATTACH_ICON = "/icons/medoc.gif"
ATTACH_TABLE = re.compile(rf"<table\b(?:(?!</?table\b).)*?{re.escape(ATTACH_ICON)}(?:(?!</?table\b).)*</table\s*>", re.IGNORECASE | re.DOTALL)


def after_text(markup: str, body: str) -> str | None:
    """저장한 판(``markup``)에서 넣은 글(``body``) 뒤에 붙은 글자 — 첨부 표는 걷는다. 빈칸은 안 가리고 글 처음부터 맞춘다 — 끝줄만 찾으면 서명에도
    든 줄(이름)을 글의 끝으로 읽는다. 처음부터 안 맞으면 끝줄로 찾고, 그것도 없거나 첨부 표를 못 걷었으면 None(못 가렸다)이다."""
    markup = ATTACH_TABLE.sub("", markup)
    if ATTACH_ICON in markup.lower():
        return None
    text = body_view(markup).text
    want, matched = "".join(VISIBLE.invisible(body)[0].split()), 0
    if not want:
        return None
    for at, letter in enumerate(text):
        if matched == len(want):
            return text[at:].strip()
        if letter.isspace():
            continue
        if letter != want[matched]:
            break
        matched += 1
    if matched == len(want):
        return ""
    last = next((x.strip() for x in reversed(body.strip().splitlines()) if x.strip()), "")
    at = text.rfind(last) if last else -1
    return text[at + len(last):].strip() if at >= 0 else None


def not_landed(markup: str, wants: list[str]) -> list[str]:
    """넣은 글(``wants`` — HTML 조각들) 가운데 저장한 판(``markup``)에 그대로 안 든 것의 앞머리 — 빠졌거나 글자가 깨진 것이다. 다 들었으면 빈 목록."""
    have = landed_text(markup)
    return [body_view(w).text.strip()[:MISSING_SHOWN] for w in wants if landed_text(w) not in have]


def landed_text(markup: str) -> str:
    """저장한 판과 고친 글을 견줄 글자 — 보이는 글에서 빈칸을 다 걷고, 그림은 번호 없이(조각 안의 그림 번호는 본문 안의 번호와 다르다)."""
    return re.sub(r"\s+", "", VISIBLE.invisible(VISIBLE.parse(markup or "", numbered=False).text or "")[0])
