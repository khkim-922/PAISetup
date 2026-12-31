"""읽는 메일을 누가 받았나를 말한다 — 보낸 메일은 받는 사람 · 참조 · 숨은참조 칸마다, 받은 메일은 쓰는 사람이 어느 칸으로 받았나와 함께 받은 사람. 못 읽은 명단은 「없다」가 아니라 「못 읽었다」로 낸다."""

from __future__ import annotations

from typing import NamedTuple

import mail_people
from mail_find import folder_row
from mail_recipients import BCC_UNKNOWN, EMPTY, field_of, name_word, person_word, received_together, together_why
from people_words import LAST_FIND

# 받는 꼴 열(xrtype) → 쓰는 사람이 그 메일을 받은 칸 — 칸의 사람 말은 받는 사람 칸 표의 것이다
ROLE_WORDS = {"T": mail_people.FIELD_WORDS["to"], "C": mail_people.FIELD_WORDS["cc"], "G": "그룹 · 배포 목록(받는 사람 목록 밖)"}


def sent_people_by_field(people) -> dict[str, list]:
    """받는 사람을 칸(``to`` · ``cc`` · ``bcc``)별로 — 칸을 모르는 사람은 받는 사람으로 둔다."""
    out = {f: [] for f in mail_people.FIELD_WORDS}
    for r in people:
        out[field_of(r)].append(r)
    return out


class FieldView(NamedTuple):
    """받는 사람 한 칸을 보일 꼴 — 칸 · 사람 수 · 조직 수 · 보일 줄((차례 번호, 한 줄)들) · 사람을 앞 ``mail_people.SHOWN`` 명까지만 보였나."""
    field: str
    people: int
    depts: int
    shown: tuple
    cut: bool


class SentPeople(NamedTuple):
    """보낸 메일 한 통의 받는 사람 칸들을 보일 꼴 — 칸마다의 ``FieldView`` 와 못 읽은 까닭(읽었으면 빈 글자)."""
    views: tuple
    why: str


def field_views(fields: dict, inbox) -> tuple:
    """칸 → 명단을 칸마다 보일 꼴(``FieldView``)로 센다 — 조직은 뒤에 있어도 보인다(누구에게 가나를 가르는 줄이다)."""
    views = []
    for field, rows in fields.items():
        depts = sum(r.kind == inbox.DEPT_TYPE for r in rows)
        shown = tuple((i, person_word(r)) for i, r in enumerate(rows, 1) if i <= mail_people.SHOWN or r.kind == inbox.DEPT_TYPE)
        views.append(FieldView(field, len(rows) - depts, depts, shown, len(rows) > mail_people.SHOWN))
    return tuple(views)


def sent_people_of(box, inbox, unid: str) -> SentPeople:
    """보낸 메일 한 통의 받는 사람 · 참조 · 숨은참조를 읽어 칸마다 보일 꼴로 낸다. 그 메일에 받는 사람 칸이 없으면(웹메일 편집 화면으로
    쓰지 않은 메일) 빈 꼴과 그 까닭이다. 끊긴 세션은 명령 전체가 다시 세운다 — 「못 읽었다」로 낮추지 않는다."""
    try:
        people = box.sent_people(unid)
    except inbox.SessionExpired:
        raise
    except inbox.MailboxError as exc:
        return SentPeople((), str(exc))
    return SentPeople(field_views(sent_people_by_field(people), inbox), "")


def show_sent_people(got: SentPeople, unid: str, fallback: str) -> None:
    """보낸 메일 한 통의 받는 사람 칸들을 말한다 — 못 읽었으면 목록의 받는 분(``fallback``)과 그 까닭. 숨은참조가 비면 있었는지 모른다고."""
    if got.why:
        print(f"받는 분: {fallback} — 받는 사람 모두는 못 읽었다({got.why})")
        return
    for view in got.views:
        empty = not (view.people or view.depts)
        if view.field == "bcc" and empty:
            print(BCC_UNKNOWN)
            continue
        if view.field != "to" and empty:
            continue
        print(f"{mail_people.FIELD_WORDS[view.field]} {view.people} 명" + (f" · 조직 {view.depts}" if view.depts else "") + ":")
        for i, line in view.shown:
            print(f"  {i}. {line}")
        if view.cut:
            print(f"  … 사람은 앞 {mail_people.SHOWN} 명까지만 보였다 — 모두는 {LAST_FIND.format(unid=unid)} --out <폴더> 의 주소 파일에 든다")


def role_word(e) -> str:
    """쓰는 사람이 받은 메일 한 통을 어느 칸으로 받았나 — 받는 꼴 열(``Entry.role`` · 폴더 줄은 ``AllMail`` 이 채운다). 모르면 모른다고
    그 까닭과 함께 말한다 — 짐작한 칸을 안 낸다."""
    if e.role in ROLE_WORDS:
        return ROLE_WORDS[e.role]
    if e.role:
        return f"모름 — 받는 꼴 칸의 값이 {e.role!r} 다"
    if folder_row(e):
        return "모름 — 폴더 보기에는 받는 꼴 칸이 없고 모든편지함에서도 그 값을 못 받았다"
    return "모름 — 그 메일의 받는 꼴 칸이 비었다"


def together_of(box, inbox, unid: str) -> tuple:
    """받은 메일 한 통의 함께 받은 사람 — (``mail_recipients.Together`` · 못 받았으면 None, 못 받은 까닭 · 받았으면 빈 글자). 끊긴 세션은
    명령 전체가 다시 세운다 — 「못 읽었다」로 낮추지 않는다."""
    try:
        return received_together(box, unid), ""
    except inbox.SessionExpired:
        raise
    except inbox.MailboxError as exc:
        return None, str(exc)


def show_received_people(got, why: str, unid: str) -> list[str] | None:
    """받은 메일 한 통의 함께 받은 사람을 말하고 그 이름들을 낸다 — 명단을 못 읽었으면 그 까닭을 말한다. 빈 명단을 「아무도 없다」로 내지 않는다.
    못 읽었거나 앞의 몇만 보였으면 None 이다."""
    if why:
        print(f"함께 받은 사람: 못 읽었다({why})")
        return None
    if got.state:
        print(f"함께 받은 사람: 못 읽었다 — {together_why(got)}" + ("(웹메일 화면에서 본다)" if got.state == EMPTY else ""))
        return None
    people = got.rows
    print(f"받는 사람 · 참조 {len(people)} 명(두 칸을 합친 명단이다):")
    for i, r in enumerate(people[:mail_people.SHOWN], 1):
        print(f"  {i}. {person_word(r)}")
    if len(people) > mail_people.SHOWN:
        print(f"  … 앞 {mail_people.SHOWN} 명까지만 보였다 — 모두 {len(people)} 명이다. 나머지까지 보려면 {LAST_FIND.format(unid=unid)} --out <폴더> — 사내 사람은 "
              "그 사람 파일에, 주소록에 없는 분은 그 출력에 든다")
        return None
    return [name_word(r) for r in people]
