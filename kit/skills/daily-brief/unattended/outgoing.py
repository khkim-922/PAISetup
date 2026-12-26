"""보낼 글(답장 · 전달 · 새 메일)이 누르시기 전에 사람이 알아야 할 것을 카드의 점 하나로 댄다(`check`) — 회사 밖으로 가는 분 · 답장에서 빠지는 분 · 그 일의 메일을 받은 적 없는 분 · 첨부를
드린다면서 안 붙인 것 · 못 연 첨부를 두고 쓴 답장 · 글에 적은 날이 휴가인 분. 답장에서 빠지는 분은 주소를 알면
「넣지 않은 분」 칸에 세워 사람이 한 번 눌러 넣게 한다. 전달에 따라가는 첨부는 이름을 세워 빼실 수 있게 한다. 글을 고치거나 받는 분을 바꾸지 않는다 — 고치는 것은 모델과 사람이다.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import re
from typing import Callable

import card_rows as R
import cli
import clock as T
import senders as SD
from brief_attach import File, files_in
from brief_inline import mails_in
from brief_letter import PROMISED
from brief_people import Person, people_in, people_linked
from brief_tasks import Task, task_of
from brief_text import LETTER
from gathered import Ahead, Mail
from said_when import days_in
from task_kinds import DO_FIELD, FILES_MARK, MAYBE_MARK, REPLY, REPLY_ALL

HEAD = "보내시기 전에"
TOGETHER = "원래 메일을 함께 받으셨습니다"      # 답장에서 빠지는 분 곁의 까닭 — 주소를 아는 분은 「넣지 않은 분」 칸에 서서 한 번 눌러 넣으신다
SENTENCE, AWAY_SAID = re.compile(r"(?<=[.?!])\s+|\n+"), re.compile(r"휴가|휴일|연휴|\bvacation\b|\bon leave\b|\bholiday\b", re.I)
BY_THEN = re.compile(r"\S*\d\S*(?:\s+(?:오전|오후|중|\d+시))*\s*까지")   # 기한으로 적은 날 — 그날 본인이 자리에 계실 까닭은 없다


def check(rows: list[str], ahead: Ahead, mail_of: Callable[[str], Mail | None]) -> list[str]:
    """글을 드는 줄마다 — 전달에 따라갈 첨부와 빠진 듯한 분들의 이름을 세우고, 카드에 「보내시기 전에」 한 점을 적는다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    said, linked = [], by_name(rows)
    for card in reversed(R.cards(rows)):
        all_points: list[str] = []                  # 카드를 다 훑은 뒤에 단다 — 줄이 늘면 아직 안 본 줄의 자리가 밀린다
        for i, label, value in reversed(R.facts(rows, card)):
            letter = letter_under(rows, i)
            t = task_of(label, value, letter) if label == DO_FIELD else None
            if t is None or not t.row.letter:
                continue
            if t.row.carries and not t.cells.files and (files := files_of(t.mail, mail_of)):
                rows[i] = f"{rows[i].rstrip()} | {FILES_MARK}{files}"
                t = task_of(label, f"{value} | {FILES_MARK}{files}", letter)
            points, warned = weigh(t, "\n".join(letter), "\n".join(rows[card.at:card.end]), ahead, linked)
            if (more := [p for n in left_out(t, ahead) if (p := linked.get(n))]) and not t.cells.maybe:
                rows[i] = f"{rows[i].rstrip()} | {MAYBE_MARK}{' · '.join(dataclasses.replace(p, note=TOGETHER).cell() for p in more)}"
            if points:
                all_points.append(f"{HEAD} — {'. '.join(points)}")
            said += [f"경고: 「{t.line[:40]}」 {w}" for w in warned]
        R.add_points(rows, card, all_points[::-1])
    return said


def files_of(unid: str, mail_of: Callable[[str], Mail | None]) -> str:
    """전달에 따라갈 원래 첨부의 이름들 — 「붙임」 칸의 꼴. 사람이 무엇이 가는지 보고 뺄 수 있게 한다. 그 메일을 못 읽었거나 이름이 칸의 꼴에
    안 맞으면 빈 글이다(그때는 「원래 첨부 모두」로 선다)."""
    try:
        mail = mail_of(unid.upper())
    except cli.Stop:
        return ""
    files = [File(n, mail=unid.upper()) for n in (mail.files if mail else [])]
    said = " · ".join(f.cell() for f in files)
    return said if files and files_in(said) == files and "|" not in said else ""


def letter_under(rows: list[str], i: int) -> list[str]:
    """그 줄 아래 선 메일의 글."""
    out = []
    for row in rows[i + 1:]:
        m = LETTER.match(row)
        if not m:
            break
        out.append(m.group(1))
    return out


def weigh(t: Task, letter: str, card: str, ahead: Ahead, linked: dict[str, Person]) -> tuple[list[str], list[str]]:
    """보낼 글 하나 → (사람에게 할 말들, 모델에게 할 말들)."""
    to, cc = t.row.persons(t.cells), tuple(people_in(t.cells.cc) or ()) if t.cells.cc else ()
    going = [*to, *cc]
    mail = ahead.of(t.mail) if t.mail else None
    points, warned = [], []
    if out := outside(going, ahead):
        points.append(f"회사 밖으로 갑니다: {out}")
    if t.row is REPLY and not t.cells.how:
        warned.append("답장에 「방식」이 없다 — 답장인지 전체 답장인지 정해 적는다")
    if left := [n for n in left_out(t, ahead) if n not in linked]:
        points.append(f"답장에서 빠지는 분: {' · '.join(left)}")
    if new := never_got(going, [ahead.of(u) for u in mails_in(card)]):
        points.append(f"이 일의 메일을 받은 적이 없는 분: {' · '.join(new)}")
    if PROMISED.search(letter) and not t.cells.files:
        points.append("글은 첨부를 드린다고 하는데 붙은 것이 없습니다")
        warned.append("글이 첨부를 드린다는데 「붙임」이 없다 — 붙이거나 그 말을 고친다")
    if mail and (shut := [d.name for d in mail.docs if not d.text]):
        points.append(f"받은 첨부를 열지 못하고 쓴 글입니다: {' · '.join(shut)}")
    if off := away_days(letter, going, ahead):
        points.append(f"글에 적은 날이 휴가입니다: {off}")
        warned.append(f"글에 적은 날이 휴가다({off}) — 다른 날로 고친다")
    return points, warned


def outside(people: list[Person], ahead: Ahead) -> str:
    """회사 밖 주소로 가는 분들 — 「이름(도메인)」. 내 주소의 도메인을 모르면 안 가른다."""
    mine = SD.domain(ahead.me.get("email", ""))
    return " · ".join(f"{p.untitled}({d})" for p in people if mine and "@" in p.address and (d := SD.domain(p.address)) != mine)


def by_name(rows: list[str]) -> dict[str, Person]:
    """이 보고가 링크로 단 분들의 이름 → 그분 — 한 이름이 두 분이면 뺀다."""
    out: dict[str, dict[str, Person]] = {}
    for p in people_linked("\n".join(rows)):
        out.setdefault(p.untitled, {})[p.address.casefold()] = p
    return {n: next(iter(ps.values())) for n, ps in out.items() if len(ps) == 1}


def left_out(t: Task, ahead: Ahead) -> list[str]:
    """한 분께만 답하면 빠지는 분들의 이름 — 원래 메일을 함께 받으신 분 가운데 이 답장이 안 가고 「넣지 않은 분」에도 없는 분. 전체 답장이거나 명단을 모르면 없다."""
    mail = ahead.of(t.mail) if t.mail else None
    going = [*t.row.persons(t.cells), *(p for cell in (t.cells.cc, t.cells.maybe) if cell for p in people_in(cell) or ())]
    if mail is None or not mail.people or t.cells.how in ("", REPLY_ALL):
        return []
    names = {p.untitled for p in going} | {ahead.me.get("name", ""), mail.who}
    return [n for n in mail.people if n not in names]


def never_got(going: list[Person], mails: list[Mail | None]) -> list[str]:
    """카드가 든 메일 어느 것도 받거나 보낸 적이 없는 분들. 챙기지 않은 메일(내가 보낸 것 · 오래된 것)이나 명단을 다 못 읽은 메일이 하나라도 있으면 말하지 않는다 — 그 메일로 이미 아시는 분일 수 있다."""
    if not mails or any(m is None or m.people is None for m in mails):
        return []
    known = {n for m in mails for n in (*m.people, m.who)} | {a for m in mails for a in re.findall(r"<([^<>]+)>", m.sender)} | {m.sender for m in mails}
    return [p.untitled for p in going if p.untitled not in known and p.address not in known]


def away_days(letter: str, going: list[Person], ahead: Ahead) -> str:
    """글에 적은 날에 휴가인 분과 그 날 — 본인도 본다. 글의 어디서든 「그날은 휴가라」고 말한 날은 안 대고, 본인의 휴가는 기한으로만 적은 날이면 안 댄다.
    쓸데없이 대면 모델이 경고를 피하려고 멀쩡한 날짜를 글에서 지운다."""
    out, today = [], T.seoul_now().date()
    said = {d for s in SENTENCE.split(letter) if AWAY_SAID.search(s) for d in days_in(s, today)}
    meets = days_in(BY_THEN.sub(" ", letter), today)
    for day in dict.fromkeys(d for d in days_in(letter, today) if d not in said):
        start = dt.datetime.combine(day, dt.time(0, 0))
        end = start + dt.timedelta(hours=23, minutes=59)
        out += [f"{p.untitled} 님 {why}" for p in going if (why := ahead.leave_of(p.untitled, start, end))]
        out += [f"본인 {day.month}월 {day.day}일 {mine}"] if day in meets and (mine := ahead.my_leave(start, end)) else []
    return " · ".join(dict.fromkeys(out))
