"""회사 메일 손의 찾기 · 목록이 낸 메일들(`rows_of` → `Row`)과 답장 · 전달의 머리를 뗀 제목(`bare`). 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SENT_BOX, DRAFT_BOX = "sent", "drafts"           # 메일이 선 자리를 메일 손이 대는 낱말 — 보낸편지함 · 임시보관함
ANSWERS = r"(?:RE|FW|FWD|회신|답장|전달)\s*:"     # 답장 · 전달이 제목 앞에 붙이는 머리
ANSWER_HEAD = re.compile(rf"^\s*{ANSWERS}\s*", re.I)


@dataclass(frozen=True)
class Row:
    """찾기 · 목록의 메일 한 통 — 번호 · 온 날(YYYY-MM-DD · 손이 시각을 못 읽었으면 빈 글) · 보낸 분(내가 보낸 메일이면 받는 분) · 제목 · 내가 보낸 메일인가 · 아직 안 보낸 글인가 · 첨부가 있나."""
    unid: str
    day: str
    who: str
    title: str
    sent: bool
    draft: bool
    attached: bool


def rows_of(answer: dict) -> list[Row]:
    """찾기 · 목록의 답이 든 메일들 — 낸 차례(새것부터) 그대로."""
    return [Row(m["unid"].upper(), m["date"][:10], (m.get("to") if m["place"] == SENT_BOX else m["name"] or m["addr"]) or "", m["subject"], m["place"] == SENT_BOX, m["place"] == DRAFT_BOX,
                bool(m.get("attached", m["files"]))) for m in answer.get("mails") or []]


def bare(title: str) -> str:
    """답장 · 전달의 머리를 다 뗀 제목 — 빈칸도 하나로 줄인다."""
    while (cut := ANSWER_HEAD.sub("", title)) != title:
        title = cut
    return " ".join(title.split())
