"""비서가 여쭙지 않고 해 둔 일과 그 첫 소개의 자리를 짓는다 — 머리의 한 줄(`head_lines`)과 그 줄이 여는 장(`kept_sheets`). 무엇을 해 뒀나는 보고 글의 두 절(`unattended/` 의 손이 적는다)에서만
읽는다. 비서가 넣었든 이 창에서 직접 누르셨든 일정에 든 것은 한 줄에 함께 서고 함께 센다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

from html import escape as esc

from brief_kept import Kept, items_in, kept_of
from brief_put import span_words
from brief_sections import INTRO_SECTION
from brief_text import Report
from choices import CHORES, FEATURES
from day_ties import DUE_TITLE
from frame_items import Appt, Place
from frame_made import sources_of, undo_part
from render_base import MENU_TITLE, side_sheet
from render_ink import SHOW_IN, Ink, appt, attr

KEPT_LINE, KEPT_NONE_LEFT = "일정에 넣어 둔 것 {n}건 — ", "일정에 넣어 둔 것을 다 빼셨습니다"   # 넣고 빼시면 창의 스크립트가 다시 센다
KEPT_TITLE = "일정에 넣어 둔 것"
INTRO_LINE = "다음 보고부터 날짜가 정해진 약속은 제가 일정에 넣어 두겠습니다. 무엇을 하고 안 하는지 보시고 고르실 수 있습니다"
TO_PREFS = f"「{MENU_TITLE}」에서 고르기"
PUT_SAID = "{when} · 이 창에서 눌러 넣으셨습니다."
KEPT_SEAT = ("두셔도 됩니다", f"빼시면 저절로 다시 넣지 않습니다. 저절로 넣지 않게 하시려면 「{MENU_TITLE}」에서 「{FEATURES[CHORES].name}」를 끄시면 됩니다.")
INTRO_SEAT = ("이번 보고", "아직 아무것도 저절로 넣지 않았습니다.")


def opener(sheet: str, words: str) -> str:
    """머리의 한 줄 — 누르면 그 장이 선다."""
    return f'<p class="lead"><button type="button" class="open-sheet kept-line"{attr(sheet=sheet)} aria-pressed="false">{words}</button></p>'


def name_part(name: str, key: str, new: bool) -> str:
    """머리의 한 줄에 서는 이름 하나 — 이름 사이의 쉼표는 틀이 놓는다(빠진 이름 뒤에 쉼표가 안 남는다)."""
    return f'<span class="kept-name"{appt(key, SHOW_IN)}{" hidden" if new else ""}>{esc(name.removeprefix(DUE_TITLE))}</span>'


def putting(places: list[Place]) -> list[Appt]:
    """이 창에서 눌러 넣으실 수 있는 약속들."""
    return [x for p in places for x in p.puts if x.key]


def head_lines(rep: Report, places: list[Place]) -> str:
    """머리의 한마디 아래에 설 줄 — 넣어 둔 것의 수와 이름, 또는 첫 소개. 둘 다 없으면 빈 글."""
    kept = kept_of(rep)
    names = "".join([*(name_part(k.name, k.key, False) for k in kept), *(name_part(x.words, x.key, True) for x in putting(places))])
    line = f'<span class="kept-n"{attr(some=KEPT_LINE, none=KEPT_NONE_LEFT)}>{esc(KEPT_LINE.format(n=len(kept)))}</span>{names}'
    return (opener("kept", line) if kept else "") + (opener("intro", esc(INTRO_LINE)) if items_in(rep, INTRO_SECTION) else "")


def kept_part(k: Kept, ink: Ink) -> str:
    """해 둔 일 하나 — 이름 · 무엇을 왜 · 그 메일 · 빼는 단추."""
    mails = " ".join(sources_of((k.text,), ink))
    return f"<li><b{attr(kept=k.key or None)}>{ink.inline(k.name)}</b><p>{ink.inline(k.words)} {mails}</p>{undo_part(k.key)}</li>"


def put_part(x: Appt) -> str:
    """이 창에서 눌러 넣으신 약속 하나 — 넣으신 뒤에 선다."""
    return f"<li{appt(x.key, SHOW_IN)} hidden><b>{esc(x.words)}</b><p>{esc(PUT_SAID.format(when=span_words(f'{x.start:%Y-%m-%d %H:%M}', f'{x.end:%Y-%m-%d %H:%M}')))}</p>{undo_part(x.key)}</li>"


def kept_sheets(rep: Report, places: list[Place], ink: Ink) -> str:
    """머리의 줄이 여는 장 — 일정에 넣어 둔 것 · 앞으로 이렇게 챙겨 드린다는 소개. 없으면 빈 글."""
    kept, intro = kept_of(rep), items_in(rep, INTRO_SECTION)
    seat = lambda s: f'<div class="seat"><b>{s[0]}</b><p>{s[1]}</p></div>'  # noqa: E731
    rows = "".join([*(kept_part(k, ink) for k in kept), *map(put_part, putting(places))])
    out = side_sheet("kept", KEPT_TITLE, "", f'<ul class="did">{rows}</ul>', seat(KEPT_SEAT)) if kept else ""
    if intro:
        rows = "".join(f"<li>{ink.inline(it.text)}</li>" for it in intro)
        out += side_sheet("intro", INTRO_SECTION, "", f'<ul class="points">{rows}</ul><button type="button" class="open-sheet opt"{attr(sheet="prefs")} aria-pressed="false">{TO_PREFS}</button>', seat(INTRO_SEAT))
    return out
