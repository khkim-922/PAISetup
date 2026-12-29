"""일마다 걸린 분들과 누구 차례인가(「내 차례」 · 「그분 차례」 · 「함께하시는 회의」 · 「이 일에 든 분」)를 정한다 — 목록을 사람이나 조직으로 묶을 때 그 일이 어느 분 밑에 서나가 여기서 나오고, 묶고 줄 세우기는 `frame_groups` 가 한다.
파일 · 망에 닿지 않는다."""

from __future__ import annotations

from dataclasses import dataclass

from brief_cards import WAIT_ME, WAIT_THEM
from brief_inline import mails_in, readable
from brief_people import Person, people_in, people_linked
from folk import org_of
from frame_card import MEETS, Card
from render_ink import Ink

# 걸린 분과의 사이 — 차례가 곧 사람으로 묶을 때의 차례다
WAITS_ME, I_WAIT, TOGETHER, NAMED = HOWS = "내 차례", "그분 차례", "함께하시는 회의", "이 일에 든 분"
LABEL_MIN = 3                                     # 링크 없이 적힌 이름을 같은 보고에서 링크로 선 분과 잇는 가장 짧은 이름


@dataclass(frozen=True)
class Tie:
    """이 일에 걸린 분 하나 — 주소 · 이름 · 누구 차례인가(`HOWS`) · 직책 · 조직. 직책과 조직은 주소록의 것이다(`folk`)."""
    address: str
    name: str
    how: str
    title: str = ""
    org: str = ""


def linked_people(texts: list[str]) -> list[Person]:
    """글에 단 사람 링크들 — 주소마다 하나, 쓴 차례로."""
    return list({p.address.casefold(): p for text in texts for p in people_linked(text)}.values())


def tie_of(p: Person, how: str, ink: Ink) -> Tie:
    """사람 링크 하나 → 걸린 분 — 이름 · 직책 · 조직은 주소록의 것이 먼저고, 주소록에 없는 분은 보고가 적은 이름 그대로다."""
    known = ink.folk.of(p.address)
    return Tie(p.address, known.name if known else p.name, how, known.title if known else "", org_of(p.address, known, p.note))


def named_people(cards: list[Card], ink: Ink) -> dict[str, Person]:
    """이 보고가 링크로 단 분들의 이름 → 그분 — 링크 없이 이름만 적힌 줄(내 일정의 제목 따위)을 잇는다. 한 이름이 두 분이면 잇지 않는다."""
    out: dict[str, dict[str, Person]] = {}
    for c in cards:
        for p in linked_people(c.texts()):
            known = ink.folk.of(p.address)
            for name in {p.name, *([known.name, f"{known.name} {known.title}".strip()] if known else [])}:
                if len(name) >= LABEL_MIN:
                    out.setdefault(name, {})[p.address.casefold()] = p
    return {name: next(iter(found.values())) for name, found in out.items() if len(found) == 1}


def told_in(text: str, ink: Ink) -> list[Person]:
    """글에 이름만 적힌 분들 — 이 보고의 다른 줄이 링크로 단 분일 때만(`named_people`)."""
    return list({p.address.casefold(): p for name, p in ink.named.items() if name in text}.values())


def ties_of(c: Card, ink: Ink) -> tuple[Tie, ...]:
    """이 일에 걸린 분들(사용자 자신은 뺀다) — 기다리는 사이를 적은 칸이 먼저고, 회의면 그 회의의 분들도 든다. 둘 다 없으면 줄의 글에 이름이 든 분, 그도 없으면 맡길 일이 가는 첫 분, 그 메일을 보낸 분이다."""
    waits = [(p, how) for k, how in ((WAIT_ME, WAITS_ME), (WAIT_THEM, I_WAIT)) for label, v in c.facts if label == k for p in people_in(v) or []]
    if c.tab == MEETS:
        found = [*waits, *((p, TOGETHER) for p in [*linked_people(c.texts()), *told_in(readable(c.words()), ink)])]
    else:
        written = {t.written for t in c.tasks}
        said = linked_people([x for x in c.texts() if not any(w and w in x for w in written)]) or linked_people([t.written for t in c.tasks])[:1] or told_in(readable(c.item.text), ink)
        wrote = [Person(*reversed(ink.folk.wrote[u])) for u in mails_in(c.words()) if u in ink.folk.wrote]
        found = waits or [(p, NAMED) for p in said or wrote[:1]]
    first = {}
    for p, how in found:
        first.setdefault(p.address.casefold(), (p, how))
    return tuple(tie_of(p, how, ink) for key, (p, how) in first.items() if key != ink.folk.me.casefold())
