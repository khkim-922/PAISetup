"""준 주소를 웹메일의 받는 사람으로 잇는다 — 사람은 주소록의 꼭 한 분, 부서 주소는 조직 하나, 배포그룹은 그룹째로 싣고, 하나라도 못 이으면 저장하지 않고 멈춘다."""

from __future__ import annotations

import re

import mail_kept
import mail_people
from mail_args import company_of
from mail_stop import EXIT_CONFIG, Stop
from people_words import DIRECTORY_FIND

GROUPS_NEXT = f" — 갈래마다의 목록은 {DIRECTORY_FIND} --groups"   # 없는 배포그룹에 이 명령이 붙이는 걸음 — 목록은 주소록이 보인다
DEPT_MAIL = re.compile(r"^dept_[^@\s]+@", re.IGNORECASE)   # 조직도의 부서 주소 꼴(dept_<회사>_<부서 코드>@) — 이 꼴만 부서로 잇는다


def dept_book(company: str, open_box) -> dict:
    """부서 주소 → 그 부서(``inbox.Dept``) — 받아 둔 조직도로, 없으면 ``open_box()`` 의 메일함으로 조직도를 받아 둔 뒤. 조직 하나를 받는
    사람으로 넣는 자리다(부서원을 풀지 않는다 — 보내는 순간의 구성원에게 간다)."""
    chart, _ = mail_kept.load_org(company, False, open_box)
    return {d.email.casefold(): d for d in chart.depts.values() if d.email}


def draft_people(box, inbox, mails: list[str], company: str, book: dict) -> tuple[list, list[str]]:
    """주소 → 웹메일 받는 사람(``inbox.DraftPerson``). 그 주소의 사람이 꼭 하나일 때만 든다(``address_people``) — 둘째 값이 못 든 주소다."""
    found = mail_people.address_people(box, mails, company, book)
    got = [inbox.DraftPerson(notes=p.notes, email=p.email, name=p.name) for a in mails if (p := found[a]) is not None]
    return got, [a for a in mails if found[a] is None]


def book_people(box, inbox, args, fields: dict[str, list[str]], outside: str) -> tuple[dict, str]:
    """칸(``to`` · ``cc`` · ``bcc``)마다의 주소를 웹메일 받는 사람으로 잇는다 — (칸 → 사람들, 받아 둔 조직도 판의 날짜). 주소는 사람
    찾기와 한 자(``draft_people`` — 받아 둔 조직도부터)로 잇고, 사람으로 안 선 주소 가운데 부서 주소 꼴(``DEPT_MAIL``)은 조직도의 부서로
    잇는다(``dept_people`` — 조직도는 처음 걸린 칸에서 한 번 받는다). 칸 안의 차례는 준 주소의 차례다(``in_given_order``). 그래도 안 선
    주소가 있으면 멈춘다(``refuse_unbooked`` — ``outside`` 는 사외 주소를 어떻게 하나의 말이다)."""
    company = company_of(args)
    book, chart = mail_people.kept_book(company)
    people, missing, depts = {}, [], None
    for field, mails in fields.items():
        found, gone = draft_people(box, inbox, mails, company, book)
        if any(DEPT_MAIL.match(a) for a in gone):
            depts = dept_book(company, lambda: box) if depts is None else depts   # 이 판의 메일함 하나로 받는다 — 또 열지 않는다
            more, gone = dept_people(inbox, gone, depts)
            found = in_given_order(found + more, mails)
        people[field] = found
        missing += gone
    refuse_unbooked(missing, outside)
    return people, chart


def dept_people(inbox, gone: list[str], depts: dict) -> tuple[list, list[str]]:
    """사람으로 안 선 주소(``gone``) 가운데 조직도의 부서 주소(``depts`` — ``dept_book``)를 조직 하나의 받는 사람으로 — (그 받는 사람들,
    그래도 안 선 주소들). 부서원을 풀지 않는다 — 보내는 순간의 구성원에게 간다."""
    found = [depts[a.casefold()] for a in gone if a.casefold() in depts]
    return ([inbox.DraftPerson(notes=d.code, email=d.email, name=d.name, dept=True) for d in found],
            [a for a in gone if a.casefold() not in depts])


def in_given_order(people: list, mails: list[str]) -> list:
    """받는 사람들을 준 주소(``mails``)의 차례로 — 준 주소에 없는 사람은 뒤에 둔다."""
    order = {a.casefold(): i for i, a in enumerate(mails)}
    return sorted(people, key=lambda p: order.get(p.email.casefold(), len(order)))


def refuse_unbooked(missing: list[str], outside: str) -> None:
    """받는 사람으로 안 선 주소가 하나라도 있으면 그 주소를 대고 Stop(2) — 말없이 빼고 저장하면 사람이 모르는 채 그 사람 없이 나간다.
    ``outside`` 는 사외 주소를 어떻게 하나의 말이다."""
    if missing:
        raise Stop(EXIT_CONFIG, f"사내 주소록에서 한 사람으로 안 선 주소가 있다: {', '.join(missing)} — 임시보관함 길은 "
                                f"주소록의 사람과 조직도의 부서 주소만 싣는다. 주소를 확인하고, 사외 주소는 {outside}")


def group_people(args, box, inbox) -> dict:
    """--to-group · --cc-group · --bcc-group → 칸마다 배포그룹(``inbox.DraftPerson`` · group). 그룹은 갈래마다의 목록에서 이름이
    꼭 하나로 서야 든다 — 안 서면 Stop. 구성원을 풀지 않는다(보내는 순간의 구성원에게 간다)."""
    wants = [(field, *mail_people.split_kind(v)) for field in mail_people.FIELD_WORDS for v in getattr(args, f"{field}_group", None) or ()]
    if not wants:
        return {}
    lists = mail_people.group_lists(box, company_of(args), wants)
    out: dict = {}
    for field, ks, name in wants:
        hit = mail_people.one_group(lists, ks, name, missing_next=GROUPS_NEXT)
        if isinstance(hit, str):
            raise Stop(EXIT_CONFIG, hit)
        _, key, title = hit
        rows = out.setdefault(field, [])
        if key not in {g.notes for g in rows}:
            rows.append(inbox.DraftPerson(notes=key, email="", name=title, group=True))
    return out
