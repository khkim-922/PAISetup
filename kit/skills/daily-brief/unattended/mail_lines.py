"""메일 찾기 · 목록의 결과를 한 통씩(온 날 · 보낸 분 · 제목 · 내가 보냈나 · 임시보관함의 글인가 · 첨부) 읽고, 제목 앞의 RE · FW · 회신 · 전달을 떼어 같은 이야기로 오간 메일을 알아보게 한다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import re
from dataclasses import dataclass

SENT_BOX, DRAFT_BOX = "sent", "drafts"           # 메일이 선 자리를 메일 손이 대는 낱말 — 보낸편지함 · 임시보관함
ANSWERS = r"(?:RE|FW|FWD|회신|답장|전달)\s*:"     # 답장 · 전달이 제목 앞에 붙이는 머리
ANSWER_HEAD = re.compile(rf"^\s*{ANSWERS}\s*", re.I)

QUOTED = re.compile(r"^\s*(?:-{2,}\s*(?:원본|원문|Original|Forwarded|전달)|(?:From|보낸\s*(?:사람|분)|발신)\s*:|>|_{5,})", re.I | re.M)   # 딸려 온 앞 메일이 시작하는 줄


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


def own_words(body: str) -> str:
    """보낸 분이 이번에 쓰신 글만 — 아래에 딸려 온 앞 메일은 뗀다."""
    cut = QUOTED.search(body)
    return body[:cut.start()] if cut else body
