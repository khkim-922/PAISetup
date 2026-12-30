"""조심하실 메일을 보고에서 안전하게 다룬다 — 그 메일로 가는 링크를 글로 바꾸고, 거기에만 기댄 할 일을 빼고, 회사 주소를 닮은 데서 온 메일은 「조심하실 메일」에 세우며, 실제 보낸 주소와 누르지 마시라는 말을 달고, 바깥 웹 주소는 눌리지 않게 바꾼다. 어느
주소가 모르는 주소인가는 `senders` 가 가른다. 모르는 주소의 메일을 다루는 카드에는 그 사실을 단다.

무엇이 의심스러운가는 두 데서 온다 — 모델이 「조심하실 메일」에 적은 것과, 회사 주소를 닮은 도메인에서 온 것(`senders`). 앞엣것은 모델의 판단이고 뒤엣것은 모델이 못 봤어도 코드가 세운다.
메일 번호는 글에 고정 글자로 남는다 — 창과 메일에는 안 보이고, 다음 보고가 어느 메일이었나를 안다. 파일은 `senders` 의 기록만 읽는다.
"""

from __future__ import annotations

import pathlib
import re

import card_rows as R
import senders as SD
from brief_cards import WAIT_ME, WAIT_THEM, WORK_FIELD
from brief_inline import LABEL, UNID_HEX, mails_in
from brief_sections import WARY, section_span
from brief_sheet import CHECK
from gathered import Ahead
from task_kinds import DO_FIELD

FROM_HEAD = "- 보낸 주소:"
FROM_ROW = f"  {FROM_HEAD} {{words}}"
MISSED = "링크와 첨부를 누르지 마시고, 진짜 같으면 알고 계신 번호로 물어보세요. 제가 못 알아본 메일도 있을 수 있습니다"
MAIL_LINK = re.compile(rf"\[(?P<label>{LABEL}*)\]\(mail:(?P<unid>{UNID_HEX})\)")
OWN_FIELDS = (WORK_FIELD, DO_FIELD, WAIT_ME, WAIT_THEM)   # 카드가 무슨 메일의 · 누구의 일인가를 대는 칸
WEB = re.compile(r"(?i)\b(?:https?://|(?=www\.))(?P<host>[^\s/?#`|)\]>]+)")   # 메일 앱은 글자로 쓴 주소에도 스스로 링크를 건다


def check(rows: list[str], folder: pathlib.Path, ahead: Ahead) -> list[str]:
    """보고 글을 고치고 모델에게 할 말들을 낸다."""
    odd = SD.strange(folder)
    told, said = numbers(rows, section_span(rows, WARY)), []
    unsaid = [u for u, m in odd.items() if m["how"] == SD.ALIKE and u not in told and ahead.of(u)]
    guarded = told | set(unsaid) | {u for u, m in odd.items() if m["how"] == SD.ALIKE}
    said += drop_jobs(rows, guarded)
    rows[:] = [unlink(r, guarded) for r in rows]
    add_rows(rows, [(u, odd[u]) for u in unsaid])
    say_who(rows, odd, ahead)
    cards = R.cards(rows)
    for n, points in sorted(strangers(rows, cards, odd).items(), reverse=True):
        R.add_points(rows, cards[n], points)
    return said


def strangers(rows: list[str], cards: list[R.Card], odd: dict[str, dict]) -> dict[int, list[str]]:
    """모르는 주소라는 말이 설 카드 — {카드의 차례: 말들}. 그 메일의 일이거나 그 주소의 분이 걸린 카드에 단다. 그런 카드가 없으면 그 메일을 처음 든 카드다 — 경위에 스친 카드에까지 달면
    아는 분께 갈 글에 남의 주소를 조심하라는 말이 선다."""
    out: dict[int, list[str]] = {}
    held = [(n, set(mails_in("\n".join(rows[c.at:c.end])))) for n, c in enumerate(cards)]
    for u, m in odd.items():
        near = [n for n, mails in held if u in mails]
        mine = [n for n in near if any(k in OWN_FIELDS and (u in v.upper() or m["address"].casefold() in v.casefold()) for _, k, v in R.facts(rows, cards[n]))]
        for n in mine or near[:1]:
            out.setdefault(n, []).append(f"{m['address']} — {SD.FACTS[m['how']]}")
    return out


def dull(rows: list[str], ahead: Ahead) -> None:
    """회사 밖의 주소를 글자로만 읽히게 — 회사 도메인과 그 아래의 주소만 그대로 둔다. 글을 더하는 걸음이 다 끝난 뒤에 부른다."""
    own = SD.domain(ahead.me.get("email", ""))

    def ours(host: str) -> bool:
        """정말 열리는 곳이 회사 도메인인가 — 「@」 앞은 이름이고 「:」 뒤는 포트다."""
        real = host.casefold().rpartition("@")[2].partition(":")[0]
        return bool(own) and (real == own or real.endswith("." + own))
    rows[:] = [WEB.sub(lambda m: m[0] if ours(m["host"]) else m["host"].replace(".", "[.]"), r) for r in rows]


def numbers(rows: list[str], span: tuple[int | None, int]) -> set[str]:
    """그 절에 적힌 메일 번호들 — 링크로든 고정 글자로든. 절이 없으면 빈 것."""
    start, end = span
    return set() if start is None else {u.upper() for u in re.findall(UNID_HEX, "\n".join(rows[start:end]))}


def unlink(row: str, guarded: set[str]) -> str:
    """조심하실 메일로 가는 링크를 글로 — 번호는 안 보이는 고정 글자로 남긴다."""
    return MAIL_LINK.sub(lambda m: f"{m['label']} (`{m['unid'].upper()}`)" if m["unid"].upper() in guarded else m[0], row)


def drop_jobs(rows: list[str], guarded: set[str]) -> list[str]:
    """조심하실 메일에만 기댄 일을 뺀다 — 다른 메일에도 기댄 일이면 그 메일로 하려던 맡길 일만 뺀다. 뺀 것을 모델에게 말한다."""
    said = []
    start, end = section_span(rows, WARY)
    for card in reversed(R.cards(rows)):
        if start is not None and start < card.at < end:
            continue
        words = "\n".join(rows[card.at:card.end])
        got = {u.upper() for u in re.findall(UNID_HEX, words)}
        if not got & guarded:
            continue
        if got <= guarded:
            said.append(f"경고: 「{rows[card.at].strip()[:60]}」은 조심하실 메일이 시키는 일이라 뺐다 — 그 메일은 「{WARY}」에 말로만 적는다")
            R.drop_card(rows, card)
            continue
        for i, *_ in reversed(R.facts(rows, card)):
            if any(u in rows[i].upper() for u in guarded):
                said.append(f"경고: 「{rows[i].strip()[:60]}」은 조심하실 메일에 기댄 줄이라 카드에서 이 줄만 뺐다 — 그 메일은 「{WARY}」에 말로만 적는다")
                R.drop_row(rows, i)
    return said


def add_rows(rows: list[str], unsaid: list[tuple[str, dict]]) -> None:
    """회사 주소를 닮은 주소의 메일을 모델이 안 적었으면 코드가 적는다 — 절이 없으면 세운다."""
    R.add_items(rows, WARY, [[f"- **{m['name'] or m['address']} 이름으로 온 메일** — 「{title(m)}」 (`{u}`)"] for u, m in unsaid])


def say_who(rows: list[str], odd: dict[str, dict], ahead: Ahead) -> None:
    """조심하실 메일마다 실제 보낸 주소와 그 주소의 사실, 놓칠 수 있다는 말을 단다."""
    for i, stop in reversed(R.group_items(rows, WARY)):
        block = "\n".join(rows[i:stop])
        u = next(iter(re.findall(UNID_HEX, block)), "").upper()
        mail = ahead.of(u) if u else None
        said = [n for n in range(i + 1, stop) if rows[n].strip().startswith(FROM_HEAD)]
        words = f"{odd[u]['address']} — {SD.FACTS[odd[u]['how']]}" if u in odd else SD.address_of(mail.sender) if mail else ""
        if words and said and words not in block:
            del rows[said[0]:said[-1] + 1]
            stop -= said[-1] - said[0] + 1
        rows[stop:stop] = [x for x, there in ((FROM_ROW.format(words=words), not words or words in block), (f"  - {CHECK}: {MISSED}", f"- {CHECK}:" in block)) if not there]


def title(m: dict) -> str:
    """글의 꼴 표시로 읽힐 글자를 걷은 제목."""
    return " ".join(re.sub(r"[`\[\]{}*|]", " ", m["title"]).split())
