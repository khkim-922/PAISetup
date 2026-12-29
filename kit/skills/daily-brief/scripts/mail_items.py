"""이메일 보고에서 일 하나를 부르는 말을 짓는다 — 누르면 웹메일에서 그 메일이 열리는 이름(조심하실 메일은 링크 없이 붉은 글), 「오늘 17:00」 · 「12/28(월)」 같은 짧은 기한, 비서의 한 문장이다. 일마다의 내용은 붙여 드리는 보고 창이 든다. 파일
· 망에 닿지 않는다."""

from __future__ import annotations

from brief_cards import item_key
from clock import day_words
from frame_card import unsourced
from frame_items import Place
from frame_made import sentence
from job_words import TODAY, short_day
from mail_look import hot, mail_link
from mail_read import Morning, wary
from render_base import mail_url

DECIDE, UNTIL = "정하실 것", "까지"


def due_words(p: Place, m: Morning) -> str:
    """기한의 짧은 말 — 「오늘 17:00」 · 「12/28(월) 13:00」, 시각이 없으면 날. 날과 다른 말을 적었거나(「오전 중」) 날이 없으면 적힌 말이다."""
    if p.due_at:
        return f"{TODAY if m.day.today and p.due_at.date() == m.day.date else short_day(p.due_at.date())} {p.due_at:%H:%M}"
    written = p.due_day and p.due and p.due not in (TODAY, day_words(p.due_day), day_words(p.due_day) + UNTIL)
    return p.due if written or not p.due_day else short_day(p.due_day)


def mail_name(p: Place, m: Morning, words: str = "") -> str:
    """그 일의 이름(`words` 가 있으면 그 글, HTML) — 누르시면 그 일을 연 메일이 웹메일에서 열린다. 메일이 없거나 메일함 주소를 모르면 글만이고, 조심하실 메일은 붉은 글만이다."""
    if wary(p):
        return hot(words or p.title)
    key = item_key(p.card.item) if p.card and m.ink.mailbox else None
    return mail_link(words or p.title, mail_url(m.ink.mailbox, key) if key else "")


def say_words(p: Place, m: Morning) -> str:
    """비서의 한 문장(HTML)."""
    return sentence(m.ink.inline(unsourced(p.card.say))) if p.card else ""
