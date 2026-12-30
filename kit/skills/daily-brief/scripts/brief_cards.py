"""보고 글의 줄 하나를 제목 · 때와 곳 · 점 · 「이름: 값」 칸으로 가르고, 그 줄이 어느 메일의 일인가(「끝난 일」 단추가 달릴 메일)를 정한다. 꼴의 원본은 스킬 폴더의 `lane.md` 「보고 글의 꼴」이다."""

from __future__ import annotations

import re

from brief_inline import first_unid, mails_in, readable
from brief_text import Item
from report_card import FIELDS

FACT = re.compile(r"^(?P<label>[^:：`*{}\[\]]{1,10}?)\s*[:：]\s+(?P<value>\S.*)$")   # 낱낱 끝의 「이름: 값」
LEAD_BOLD = re.compile(r"^\*\*(?P<head>(?:(?!\*\*).)+)\*\*\s*(?:[—–-]+\s*)?(?P<rest>.*)$")
# 카드 · 줄이 어느 일인가 — 이 이름의 칸에 단 메일 링크가 누름 단추의 열쇠다(업무 파일이 그 일을 연 메일). 칸이 없으면 줄에 하나뿐인 메일이다
WORK_FIELD = "일"
# 사람별 — 줄 끝의 칸 가운데 이 두 이름이 사람을 댄다. 사람별은 주소로 묶는다 — 같은 분이 다른 글(직함 · 덧말)로 적혀도 한 줄이다
WAIT_ME, WAIT_THEM = "기다리는 분", "답 주실 분"
APPT_FIELD = "걸린 약속"                           # 그 일이 어느 약속에 걸렸나 — 약속의 장이 이 일로 가는 길을 단다
SETTLED_FIELD = "정해진 때"                       # 때가 정해졌다고 읽은 메일의 글 그대로 — 이 칸이 선 카드의 일정 넣기만 저절로 들어간다
NAMED_FIELDS = (WORK_FIELD, APPT_FIELD, SETTLED_FIELD, WAIT_ME, WAIT_THEM, *FIELDS)
SLOT_FIELD = "시간표"                             # 하루의 어디에 서나 — 읽기는 `day_plan` 가 든다. 카드에는 안 선다


def card_head(text: str) -> tuple[str, str]:
    """줄 머리 → (카드 제목, 그 뒤의 때와 곳). 맨 앞 `**…**` 가 없으면 줄 전체가 제목이고 뒤는 빈 글이다."""
    m = LEAD_BOLD.match(text)
    return (m.group("head"), m.group("rest")) if m else (text, "")


def card_name(it: Item) -> str:
    """카드의 이름 — 제목의 맨글자를 빈칸 하나로 이은 것."""
    return " ".join(readable(card_head(it.text)[0]).split())


def item_title(it: Item) -> str:
    """줄의 일 이름 — 카드면 굵은 머리, 줄이면 맨글자의 줄표(「 — 」) 앞. 줄표 뒤는 형편 · 때 · 근거라 일 이름이 아니다."""
    return card_name(it).split(" — ", 1)[0]


def fact_of(text: str) -> tuple[str, str] | None:
    """「이름: 값」 한 줄 → (이름, 값). 그 꼴이 아니면 None."""
    m = FACT.match(text)
    return (m["label"].strip(), m["value"].strip()) if m else None


def take_fields(subs: list[str], names: tuple[str, ...]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """낱낱 → (이 이름들의 칸 (이름, 값, 낱낱 그대로), 나머지 낱낱) — 칸은 낱낱 어디에 있어도 떼어 낸다."""
    mine, rest = [], []
    for s in subs:
        fact = fact_of(s)
        if fact and fact[0] in names:
            mine.append((*fact, s))
        else:
            rest.append(s)
    return mine, rest


def split_facts(subs: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """낱낱을 앞의 점과 끝의 칸으로 가른다 — 끝에서부터 「이름: 값」 꼴이 이어지는 데까지가 칸이다. 이름이 정해진 칸(`NAMED_FIELDS`)은 점 사이에 적혔어도 칸이다."""
    cut = len(subs)
    while cut and fact_of(subs[cut - 1]):
        cut -= 1
    early, points = take_fields(subs[:cut], NAMED_FIELDS)
    return points, [(name, value) for name, value, _ in early] + [fact for s in subs[cut:] if (fact := fact_of(s))]


def item_key(it: Item) -> str | None:
    """줄 · 카드가 어느 일인가 — 누름 단추의 열쇠 메일 번호(대문자). 「일: <메일 링크>」 칸의 메일, 없으면 줄에 하나뿐인 메일. 메일이 없거나
    그 칸 없이 여럿이면 None — 어느 것이 그 일을 연 메일인지 모른다."""
    for name, value in filter(None, map(fact_of, it.subs)):
        if name == WORK_FIELD and first_unid(value):
            return first_unid(value)
    mails = {u for s in [it.text, *it.subs] for u in mails_in(s)}
    return mails.pop() if len(mails) == 1 else None
