"""보고에 선 사람의 이름을 회사 주소록에 맞춘다 — 사람 링크의 직책을 하나로 고치고, 문장에 다르게 적힌 직책은 모델에게 알리고, 창이 사람 · 조직으로 묶을 기록을 남긴다. 주소로만 묻고, 주소록을 못 봤으면 말없이 앞에 적어
둔 것을 쓴다."""

from __future__ import annotations

import pathlib
import re
from collections.abc import Callable

import cli
import company
import folk as K
import senders as SD
from brief_inline import LABEL, PERSON_REF, mails_in
from brief_sections import RECORD_SECTIONS, names_section
from brief_text import HEADING
from gathered import MACHINE, Ahead, Mail

LINKED = re.compile(rf"\[(?P<label>{LABEL}+)\]\(person:(?P<address>{PERSON_REF})\)")   # 사람 링크
OWN = "나의 회사"                                 # 신원의 `branch` — 이때는 부서가, 다른 회사 분은 회사가 그분의 조직이다
READ_MOST = 12                                    # 챙겨 둔 것 밖에서 누가 보냈나 보려고 새로 읽을 메일의 수
POLITE = "님"                                     # 이름 뒤의 이 말은 직책이 아니다 — 문장에서는 그대로 둔다

MailOf = Callable[[str], Mail | None]


def check(rows: list[str], folder: pathlib.Path, ahead: Ahead, mail_of: MailOf) -> list[str]:
    """링크로 선 분들 · 메일을 보낸 분들 · 나를 주소록에 물어 적고, 사람 링크의 이름을 맞춘다. 내는 것은 모델에게 할 말."""
    me = ahead.me.get("email", "").casefold()
    mail_of = few(ahead, mail_of)
    wrote = writers(rows, me, mail_of)
    asked = sorted({m["address"].strip().casefold() for r in rows for m in LINKED.finditer(r)} | {a for a, _ in wrote.values()} | ({me} if me else set()))
    if not asked:
        return []
    before = K.read(folder)
    try:
        got = company.identities(asked)
    except cli.Stop:
        got = {}
    people = {a: p for a in asked for p in [folk_of(got[a]) if a in got else before.of(a)] if p}
    now = K.Known(people, me or before.me, wrote)
    if now != before:
        K.write(folder, now)
    return call_same(rows, people)


def few(ahead: Ahead, mail_of: MailOf) -> MailOf:
    """메일을 찾는 손 — 챙겨 둔 것 밖의 메일은 `READ_MOST` 통까지만 읽고, 못 읽은 메일은 없는 것으로 친다. 뒤에 일정을 넣는 걸음이 같은 시한을 나눠 쓴다."""
    seen: dict[str, Mail | None] = {}

    def one(unid: str) -> Mail | None:
        """그 번호의 메일."""
        if known := ahead.of(unid):
            return known
        if unid not in seen and len(seen) < READ_MOST:
            try:
                seen[unid] = mail_of(unid)
            except cli.Stop:
                seen[unid] = None
        return seen.get(unid)

    return one


def human(mail: Mail | None, me: str) -> str:
    """사람이 보낸 메일이면 그 주소 — 내가 보냈거나 기계가 보낸 것, 못 읽은 것이면 빈 글."""
    at = SD.address_of(mail.sender) if mail and mail.sender else ""
    return "" if not at or at == me or MACHINE.search(mail.sender) else at


def plain(name: str) -> str:
    """링크의 글로 써도 되는 이름 — 글의 꼴로 읽힐 글자를 뺀다."""
    return " ".join(re.sub(r"[\[\]()|*`{}<>\"]", " ", name).split())


def blocks(rows: list[str]) -> list[list[str]]:
    """들여 쓰지 않은 줄마다 그 아래 줄까지 한 덩이 — 다음 보고의 기록인 절은 뺀다."""
    out, record = [], False
    for r in rows:
        if m := HEADING.match(r):
            record = names_section(m.group(2), RECORD_SECTIONS) if len(m.group(1)) == 2 else record
        elif r.strip() and not record:
            if r[0] in " \t" and out:
                out[-1].append(r)
            else:
                out.append([r])
    return out


def writers(rows: list[str], me: str, mail_of: MailOf) -> dict[str, tuple[str, str]]:
    """사람을 하나도 안 댄 일의 메일마다 보낸 분 — 번호 → (주소, 이름)."""
    out = {}
    for block in map("\n".join, blocks(rows)):
        for u in mails_in(block) if not LINKED.search(block) else []:
            mail = mail_of(u)
            if at := human(mail, me):
                out[u.upper()] = (at, plain(mail.who))
    return out


def call_same(rows: list[str], people: dict[str, K.Folk]) -> list[str]:
    """사람 링크의 이름을 그 주소로 물은 주소록의 「이름 직책」으로 쓰고, 문장에 다른 직책으로 남은 이름을 댄다. 문장의 이름은 주소가 없어 같은 이름의
    다른 분일 수 있으니 고치지 않는다."""
    other = {}

    def book(m: re.Match) -> str:
        """링크 하나 — 주소록에 직책이 선 분이면 주소록의 이름으로."""
        p = people.get(m["address"].strip().casefold())
        name, _, title = m["label"].strip().partition(" ")
        if not p or not p.title or name != p.name:
            return m[0]
        title = title.removesuffix(POLITE).strip()
        if title and " " not in title and title != p.title:
            other[f"{name} {title}"] = f"{p.name} {p.title}"
        return f"[{p.name} {p.title}](person:{m['address']})"

    rows[:] = [LINKED.sub(book, r) for r in rows]
    prose = LINKED.sub("", "\n".join(rows))
    left = [f"「{old}」(주소록에는 「{new}」)" for old, new in other.items() if old in (prose.replace(new, "") if old in new else prose)]
    return [f"알림: 사람 링크는 주소록의 직책으로 고쳤고, 문장에 다른 직책으로 남은 이름이 있다 — {' · '.join(left)}. 같은 분이면 그 문장도 고친다"] if left else []


def folk_of(one: dict) -> K.Folk:
    """신원 한 줄 → 이름 · 직책(없으면 직급) · 조직."""
    word = lambda *keys: next((str(one[k]) for k in keys if one.get(k)), "")  # noqa: E731
    return K.Folk(word("name"), company.title_of(one), word("dept", "company") if one.get("branch") == OWN else word("company"))
