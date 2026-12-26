"""보고의 일에 걸린 분들을 사실로 채운다(`check`) — 모델이 기다리는 분을 안 적은 일에는 그 일을 연 메일을 보낸 분을 세우고, 이름 뒤의 직책을 주소록의 것 하나로 맞추고, 사용자 폴더에 저마다의 이름 · 직책 · 조직과
메일마다의 보낸 분을 적는다 — 창이 이 기록으로 사람과 조직을 묶는다(`folk`). 주소로만 묻는다 — 이름만 적힌 분은 누구인지 단정하지 않는다. 주소록을 못 봤으면 말없이 앞에 적어 둔 것을 쓴다.
"""

from __future__ import annotations

import pathlib
import re
from collections.abc import Callable

import card_rows as R
import cli
import company
import folk as K
import senders as SD
from brief_cards import WAIT_ME, WAIT_THEM
from brief_inline import LABEL, PERSON_REF, mails_in
from brief_sections import RECORD_SECTIONS, names_section
from brief_text import HEADING
from gathered import MACHINE, Ahead, Mail

LINKED = re.compile(rf"\[(?P<label>{LABEL}+)\]\(person:(?P<address>{PERSON_REF})\)")   # 사람 링크
OWN = "나의 회사"                                 # 신원의 `branch` — 이때는 부서가, 다른 회사 분은 회사가 그분의 조직이다
DUE = re.compile(r"\|\s*기한\s")                   # 「시간표: 할 일 | 약 30분 | 기한 …」 — 답을 기다리는 날이 있다
WAIT_ROW = "{pad}- {field}: [{name}](person:{address})({day}부터)"
PAIRS = (("가", "이"), ("는", "은"), ("를", "을"), ("와", "과"))   # 받침이 없을 때와 있을 때의 조사
PARTICLE = "([" + "".join(x for p in PAIRS for x in p) + r"](?![가-힣]))?"
READ_MOST = 12                                    # 챙겨 둔 것 밖에서 누가 보냈나 보려고 새로 읽을 메일의 수
POLITE = "님"                                     # 이름 뒤의 이 말은 직책이 아니다 — 문장에서는 그대로 둔다

MailOf = Callable[[str], Mail | None]


def check(rows: list[str], folder: pathlib.Path, ahead: Ahead, mail_of: MailOf) -> None:
    """보고 글을 고치고, 링크로 선 분들 · 메일을 보낸 분들 · 나를 물어 적는다."""
    me = ahead.me.get("email", "").casefold()
    mail_of = few(ahead, mail_of)
    wait(rows, me, mail_of)
    wrote = writers(rows, me, mail_of)
    asked = sorted({m["address"].strip().casefold() for r in rows for m in LINKED.finditer(r)} | {a for a, _ in wrote.values()} | ({me} if me else set()))
    if not asked:
        return
    before = K.read(folder)
    try:
        got = company.identities(asked)
    except cli.Stop:
        got = {}
    people = {a: p for a in asked for p in [folk_of(got[a]) if a in got else before.of(a)] if p}
    now = K.Known(people, me or before.me, wrote)
    if now != before:
        K.write(folder, now)
    call_same(rows, people)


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


def wait(rows: list[str], me: str, mail_of: MailOf) -> None:
    """누가 기다리는지 안 적힌 일 가운데 기한이 있고 메일이 나 앞으로 온 것이면, 그 메일을 보낸 분이 기다린다 — 처음 보는 주소라도 기다리는 분이다."""
    for card in reversed(R.cards(rows)):
        cells = R.facts(rows, card)
        slot = next(((i, v) for i, k, v in cells if k == R.SLOT_FIELD and R.STANDS.match(v) and DUE.search(v)), None)
        if slot is None or any(k in (WAIT_ME, WAIT_THEM) for _, k, _ in cells):
            continue
        mails = [m for u in mails_in("\n".join(rows[card.at:card.end])) if (m := mail_of(u)) and m.mine and human(m, me)]
        if mails:
            last = max(mails, key=lambda m: m.at)
            row = rows[slot[0]]
            rows.insert(slot[0], WAIT_ROW.format(pad=row[:len(row) - len(row.lstrip())], field=WAIT_ME, name=plain(last.who), address=human(last, me), day=f"{int(last.at[5:7])}/{int(last.at[8:10])}"))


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


def call_same(rows: list[str], people: dict[str, K.Folk]) -> None:
    """한 분의 직책이 보고 안에서 갈리지 않게 — 링크의 이름을 주소록의 「이름 직책」으로 쓰고, 문장에 적힌 다른 직책도 그것으로 고친다."""
    wrong = {}
    for m in (m for r in rows for m in LINKED.finditer(r)):
        p = people.get(m["address"].strip().casefold())
        name, _, title = m["label"].strip().partition(" ")
        if p and p.title and name == p.name and title and " " not in title and title not in (p.title, POLITE):
            wrong[f"{name} {title}"] = f"{p.name} {p.title}"

    def book(m: re.Match) -> str:
        p = people.get(m["address"].strip().casefold())
        return f"[{p.name} {p.title}](person:{m['address']})" if p and p.title and m["label"].strip().split(" ")[0] == p.name else m[0]

    for i, r in enumerate(rows):
        r = LINKED.sub(book, r)
        for old, new in wrong.items():
            r = re.sub(re.escape(old) + PARTICLE, lambda m, a=old, b=new: b + fitted(m[1] or "", a, b), r)
        rows[i] = r


def fitted(particle: str, old: str, new: str) -> str:
    """앞말이 `old` 에서 `new` 로 바뀐 뒤의 조사 — 「상무가」의 「가」는 「실장」 뒤에서 「이」다. 받침이 같으면 그대로다."""
    ends = [(ord(x[-1]) - ord("가")) % 28 > 0 if "가" <= x[-1] <= "힣" else False for x in (old, new)]
    return particle if ends[0] == ends[1] else next((p[ends[1]] for p in PAIRS if p[ends[0]] == particle), particle)


def folk_of(one: dict) -> K.Folk:
    """신원 한 줄 → 이름 · 직책(없으면 직급) · 조직."""
    word = lambda *keys: next((str(one[k]) for k in keys if one.get(k)), "")  # noqa: E731
    return K.Folk(word("name"), company.title_of(one), word("dept", "company") if one.get("branch") == OWN else word("company"))
