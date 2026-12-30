"""보내실 답장 · 전달 · 새 메일에 「보내시기 전에」 알릴 것을 카드에 적는다 — 회사 밖으로 가는 분, 답장에서 빠지는 분, 이 일의 메일을 받은 적 없는 분, 못 연 첨부다. 휴가와 빈 「붙임」은 모델에게 대어 글과 맞대 보게 한다. 글이나 받는 분은 안
바꾼다. 전달에 따라가는 첨부는 이름을 세워 빼실 수 있게 한다. 글을 고치거나 받는 분을 바꾸지 않는다 — 고치는 것은 모델과 사람이다."""

from __future__ import annotations

import dataclasses
import re
from typing import Callable

import card_rows as R
import cli
import senders as SD
from brief_attach import File, files_in
from brief_inline import mails_in
from brief_people import Person, people_in, people_linked
from brief_tasks import Task, task_of
from brief_text import LETTER
from gathered import Ahead, Mail, span
from task_kinds import DO_FIELD, FILES_MARK, MAYBE_MARK, REPLY, REPLY_ALL

HEAD = "보내시기 전에"
ATTACHES = re.compile("첨부|붙임|붙여|붙입")          # 글이 문서를 말하는 자리 — 정말 붙인다는 말인지는 모델이 읽는다
TOGETHER = "원래 메일을 함께 받으셨습니다"      # 답장에서 빠지는 분 곁의 까닭 — 주소를 아는 분은 「넣지 않은 분」 칸에 서서 한 번 눌러 넣으신다


def check(rows: list[str], ahead: Ahead, mail_of: Callable[[str], Mail | None]) -> list[str]:
    """글을 드는 줄마다 — 전달에 따라갈 첨부와 빠진 듯한 분들의 이름을 세우고, 카드에 「보내시기 전에」 한 점을 적는다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    said, known, letters, linked = [], [], 0, by_name(rows)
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
            letters += 1
            points, warned, facts = weigh(t, "\n".join(rows[card.at:card.end]), ahead, linked)
            if not t.cells.files and ATTACHES.search("\n".join(letter)):
                facts.append("글에 붙인다는 말이 있는데 「붙임」이 비었다")
            if (more := [p for n in left_out(t, ahead) if (p := linked.get(n))]) and not t.cells.maybe:
                rows[i] = f"{rows[i].rstrip()} | {MAYBE_MARK}{' · '.join(dataclasses.replace(p, note=TOGETHER).cell() for p in more)}"
            if points:
                all_points.append(f"{HEAD} — {'. '.join(points)}")
            said += [f"경고: 「{t.line[:40]}」 {w}" for w in warned]
            known += [f"「{t.line[:40]}」 {' · '.join(facts)}"] if facts else []
        R.add_points(rows, card, all_points[::-1])
    if letters and ahead.mine_away:
        known.append(f"본인 휴가 — {' · '.join(map(span, ahead.mine_away))}. 이날 뵙자고 쓴 글이 있나 본다")
    return said + ([f"알림: 써 둔 글과 맞대 볼 사실 — {' / '.join(known)}"] if known else [])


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


def weigh(t: Task, card: str, ahead: Ahead, linked: dict[str, Person]) -> tuple[list[str], list[str], list[str]]:
    """보낼 글 하나 → (사람에게 할 말들, 모델에게 고치라고 할 말들, 모델이 글과 맞대 볼 사실들)."""
    to, cc = t.row.persons(t.cells), tuple(people_in(t.cells.cc) or ()) if t.cells.cc else ()
    going = [*to, *cc]
    mail = ahead.of(t.mail) if t.mail else None
    points, warned, facts = [], [], []
    if out := outside(going, ahead):
        points.append(f"회사 밖으로 갑니다: {out}")
    if t.row is REPLY and not t.cells.how:
        warned.append("답장에 「방식」이 없다 — 답장인지 전체 답장인지 정해 적는다")
    if left := [n for n in left_out(t, ahead) if n not in linked]:
        points.append(f"답장에서 빠지는 분: {' · '.join(left)}")
    if new := never_got(going, [ahead.of(u) for u in mails_in(card)]):
        points.append(f"이 일의 메일을 받은 적이 없는 분: {' · '.join(new)}")
    if mail and (shut := [d.name for d in mail.docs if not d.text]):
        points.append(f"받은 첨부를 열지 못하고 쓴 글입니다: {' · '.join(shut)}")
    if off := leaves_of(going, ahead):
        facts.append(f"받는 분의 휴가 — {off}. 글에 적은 날과 겹치나 본다")
    return points, warned, facts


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


def leaves_of(going: list[Person], ahead: Ahead) -> str:
    """이 글이 가는 분들의 결재에 선 휴가 — 없으면 빈 글."""
    names = {p.untitled for p in going}
    return " · ".join(dict.fromkeys(f"{x['who']} 님 {span(x)}" for x in ahead.others_away if x.get("who") in names))
