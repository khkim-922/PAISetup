"""앱의 손가락들(``dispatch_claude`` · ``dispatch_copilot`` · ``dispatch_codex``)이 함께 쓰는 것 — 사건 하나에서 읽은 것의 꼴과, 대화가 제 말로 적은 「지금 하는 일」을 뽑는 법.

부르는 꼴::

    Heard(answer="…")               # 방에 놓을 답 · Heard(said="…") 대화가 한 말(끝 글인지는 아직 모른다) · Heard(used=True, doing="…") 도구를 썼고 그 도구에 적은 말 · Heard(failed="…") 못 마친 까닭 · Heard(session="…") 도구가 지은 대화의 번호
    noted(given)                    # 부른 도구가 받은 값 → 대화가 그 도구의 설명 칸에 적은 말. 없으면 ""
    phrase(text)                    # 대화가 한 말 → 방에 세울 한 줄. 세울 것이 없으면 ""
    SPENT                           # 회사 API 의 이번 달 예산이 다 찼다 — 그것을 알아보는 꼴과 방에 할 말

무엇을 하는지는 그 대화만 안다. 부른 스킬의 이름으로 짐작하면 무엇을 시켜도 같은 말이 선다. 읽는 분이 아실 말로 적으라는 말은 자리 글(``dispatch_words.SPOKEN``)이 든다.
"""

from __future__ import annotations

import re
from typing import Any, NamedTuple

import gateway_ask as GA

SPENT = (re.compile(GA.SPENT), "회사 API 의 이번 달 예산이 다 차서 지금은 답할 수 없습니다. Copilot 을 쓰시면 PC 의 대화창에서 「Teams 에이전트 Copilot 으로 바꿔 줘」라고 하시면 됩니다")
KOREAN = re.compile(r"[가-힣]")
MARKED = re.compile(r"^[ \t>*`#-]*(?:\[[^\]\n]*\])?[*`:]*[ \t]*")      # 줄 머리의 꾸밈과 표지
PHRASE_CHARS = 80


class Heard(NamedTuple):
    used: bool = False
    doing: str = ""
    answer: str | None = None
    failed: str = ""
    session: str = ""
    said: str = ""


def noted(given: Any) -> str:
    return phrase(str(given.get("description") or "")) if isinstance(given, dict) else ""


def phrase(text: str) -> str:
    """첫 한국어 줄 — 영어로만 적은 말은 읽는 분께 뜻이 없어 안 세운다."""
    line = next((x for x in (MARKED.sub("", row).strip() for row in text.splitlines()) if KOREAN.search(x)), "").rstrip(" .:…")
    return line if len(line) <= PHRASE_CHARS else line[:PHRASE_CHARS].rstrip() + "…"
