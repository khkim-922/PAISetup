"""명령에 준 파일을 읽는다 — 메일 글(평문 · HTML)의 기본 글꼴과 크기, 아뜰리에 지면, 붙일 파일의 경로와 크기 한도, 주소 파일. 없는 파일 · 빈 글은 메일함에 닿기 전에 막는다."""

from __future__ import annotations

import html as html_lib
import pathlib

import ep_command as EP_COMMAND
import inbox as INBOX
from draft_text import body_view, is_document
from mail_stop import EXIT_CONFIG, Stop, from_ep

BODY_STYLE = "font-family:'맑은 고딕','Malgun Gothic',sans-serif;font-size:13pt;line-height:1.8"   # 넣은 글의 기본 모양 — 회사 메일의 본문 꼴


def read_body(args, word: str) -> tuple[str, str, bool]:
    """글 파일 — (나갈 HTML, 평문, HTML 파일이었나). 평문은 줄바꿈만 살려 싸고, HTML 조각은 그대로 싣고 평문을 거기서 뽑는다. 둘 다
    기본 모양(``BODY_STYLE``)의 div 로 감싼다 — 조각 안에서 따로 정한 모양은 그대로 앞선다. 문서 꼴(``<body>`` 가 든 것 · 아뜰리에가
    지은 지면)은 제 모양이 있어 안 감싼다."""
    if not (args.html_file or args.body_file):
        raise Stop(EXIT_CONFIG, f"{word}이 없다 — --body-file(평문) 이나 --html-file(HTML) 로 준다")
    raw = floor_text(args.html_file or args.body_file, f"{word} 파일").strip()
    text = body_view(raw).text if args.html_file else raw
    if not raw or not text:
        raise Stop(EXIT_CONFIG, f"{word}이 비었다")
    if args.html_file:
        if is_document(raw):
            return raw, text, True
        return f'<div style="{BODY_STYLE}">{raw}</div>', text, True
    return plain_html(raw), raw, False


def plain_html(text: str) -> str:
    """평문을 메일 글로 — 줄바꿈을 살리고 기본 모양(``BODY_STYLE``)으로 감싼다."""
    return f'<div style="{BODY_STYLE}">' + html_lib.escape(text).replace("\n", "<br>") + "</div>"


def floor_text(name: str, lead: str) -> str:
    """모델이 쓴 글 파일 하나 — 사내 앱 명령의 한 바닥(``ep_command.text_file`` — BOM · 끝 줄바꿈을 걷고 UTF-8 이 아니면 다음 걸음을
    댄다)으로 읽어, 그 바닥의 멈춤을 이 명령의 멈춤(종료 2)으로 옮긴다."""
    try:
        return EP_COMMAND.text_file(name, lead)
    except EP_COMMAND.Stop as exc:
        raise from_ep(exc) from exc


def attach_paths(given, *, to_draft: bool = False) -> list[str]:
    """붙일 파일들(``given``)의 절대 경로 — 없는 파일이면 Stop. 웹메일이 저장할 것(``to_draft``)은 둘을 더 막는다 —
    웹메일 임시저장이 안 드는 대용량(``inbox.DRAFT_ATTACH_BIG`` 넘음)과, 이름으로만 갈려 하나가 다른 하나를 가릴 수 있는 같은 이름 두 번."""
    out: list[str] = []
    for raw in given or ():
        path = pathlib.Path(raw).expanduser().resolve()
        if not path.is_file():
            raise Stop(EXIT_CONFIG, f"첨부할 파일이 없다: {path}")
        if to_draft and path.stat().st_size > INBOX.DRAFT_ATTACH_BIG:
            raise Stop(EXIT_CONFIG, f"대용량 첨부는 웹메일 임시저장이 안 든다(하나에 {INBOX.DRAFT_ATTACH_BIG >> 20}MB 까지): {path.name} — 저장한 뒤 띄운 편집 화면에서 사람이 대용량으로 붙인다")
        if to_draft and any(pathlib.Path(a).name == path.name for a in out):
            raise Stop(EXIT_CONFIG, f"같은 이름의 첨부를 두 번 줬다: {path.name}")
        out.append(str(path))
    return out


def need_page(form: str, name: str, flag: str, forms) -> str:
    """지면 인자 한 쌍(형태 · HTML 파일)이 서나 — 형태가 ``forms`` 에 없거나 파일을 못 읽으면 Stop. 그 HTML 글을 낸다."""
    if form not in forms:
        raise Stop(EXIT_CONFIG, f"{flag} 의 형태는 {' · '.join(forms)} 가운데 하나다: {form!r}")
    return floor_text(name, "지면 파일")


def addresses(values, files) -> list[str]:
    """``--to`` 같은 칸의 주소들 — 쉼표 · 줄로 나눈 것도 받고, 파일은 한 줄에 하나(``#`` 뒤는 버린다). 같은 주소는 한 번."""
    lines = [line for f in files or () for line in EP_COMMAND.text_lines(floor_text(f, "주소 파일"))]
    return EP_COMMAND.split_addresses([*(values or ()), *lines])
