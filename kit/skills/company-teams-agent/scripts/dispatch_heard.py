"""앱의 손가락들(``dispatch_claude`` · ``dispatch_copilot`` · ``dispatch_codex``)이 함께 쓰는 것 — 사건 하나에서 읽은 것의 꼴과, 부른 도구를 밖에서 휴대폰으로 읽는 분이 알아들을
「지금 하는 일」 한마디로 바꾸는 표.

부르는 꼴::

    Heard(answer="…")               # 방에 놓을 답 · Heard(said="…") 대화가 한 말(끝 글인지는 아직 모른다) · Heard(doing="…") 지금 하는 일 · Heard(failed="…") 못 마친 까닭 · Heard(session="…") 도구가 지은 대화의 번호
    stage(name, given)              # 부른 도구의 이름과 받은 값 → 「회사 메일을 다루는 중」
    SPENT                           # 회사 API 의 이번 달 예산이 다 찼다 — 그것을 알아보는 꼴과 방에 할 말

도구가 적어 온 설명은 안 쓴다 — 영어이거나 프로그램 이름이라 읽는 분께 뜻이 없다.
"""

from __future__ import annotations

import json
import re
from typing import Any, NamedTuple

import gateway_ask as GA

SPENT = (re.compile(GA.SPENT), "회사 API 의 이번 달 예산이 다 차서 지금은 답할 수 없습니다. Copilot 을 쓰시면 PC 의 대화창에서 「Teams 에이전트 Copilot 으로 바꿔 줘」라고 하시면 됩니다")
SKILL = re.compile(r"skills[\\/]+([a-z0-9-]+)")
# 회사 손 — 스킬의 폴더 이름 → 그 일. 표에 없는 스킬은 도구의 갈래(``KINDS``)로 말한다
HANDS = {"company-mail": "회사 메일을 다루는 중", "mailbox-scan": "메일함을 살피는 중", "mailbox-work": "메일로 업무를 파악하는 중", "company-calendar": "일정을 다루는 중",
         "company-approval": "결재를 보는 중", "company-ecm": "문서함을 찾는 중", "drm-office-read": "문서를 열어 읽는 중", "company-directory": "주소록을 찾는 중",
         "company-meeting-room": "회의실을 보는 중", "company-teams": "Teams 채팅을 다루는 중", "company-teams-agent": "Teams 채팅을 다루는 중", "company-regulation": "사규를 찾는 중", "company-board": "사내 게시판을 보는 중",
         "company-voucher": "전표를 보는 중", "ep-login": "회사 시스템에 로그인하는 중", "daily-brief": "보고를 짓는 중", "meeting-brief": "회의 자료를 만드는 중", "report-review": "보고를 검토하는 중", "report-plan": "보고의 틀을 세우는 중",
         "deck-build": "발표 자료를 만드는 중", "data-analysis": "숫자를 분석하는 중", "refractory-data": "현장 · 품질 자료를 뽑는 중"}
READING, LOOKING, WRITING, WEB, ASIDE = "자료를 읽는 중", "자료를 찾는 중", "결과를 적는 중", "웹에서 찾는 중", "따로 나누어 살피는 중"
# 도구의 이름(명령줄들의 것을 함께) → 갈래. 없는 이름은 ``WORKING`` 이다
KINDS = {**dict.fromkeys(("read", "view", "notebookread"), READING), **dict.fromkeys(("glob", "grep", "rg"), LOOKING),
         **dict.fromkeys(("write", "edit", "multiedit", "notebookedit", "create", "apply_patch", "str_replace_editor"), WRITING),
         **dict.fromkeys(("websearch", "webfetch", "web_search", "web_fetch"), WEB), **dict.fromkeys(("task", "agent"), ASIDE)}
# 받은 값에 든 파일의 갈래 — 이름은 안 댄다: 방에는 다른 분이 있을 수 있다
PAPERS = ((re.compile(r"\.(?:docx?|hwpx?)\b", re.I), "문서"), (re.compile(r"\.(?:pptx?|potx)\b", re.I), "발표 자료"), (re.compile(r"\.(?:xlsx?|xlsm|csv)\b", re.I), "엑셀 자료"),
          (re.compile(r"\.pdf\b", re.I), "PDF 문서"))
WITH_PAPER = "{paper}를 다루는 중"
WORKING = "필요한 작업을 하나씩 하는 중"


class Heard(NamedTuple):
    doing: str = ""
    answer: str | None = None
    failed: str = ""
    session: str = ""
    said: str = ""


def stage(name: str, given: Any) -> str:
    """회사 스킬의 자리나 이름이 받은 값에 들었으면 그 일, 아니면 도구의 갈래."""
    said = given if isinstance(given, str) else json.dumps(given or {}, ensure_ascii=False)
    skill = (given or {}).get("skill") if isinstance(given, dict) else None
    for found in filter(None, (skill, *SKILL.findall(said))):
        if found in HANDS:
            return HANDS[found]
    paper = next((called for seen, called in PAPERS if seen.search(said)), "")
    return KINDS.get(name.lower()) or (WITH_PAPER.format(paper=paper) if paper else WORKING)
