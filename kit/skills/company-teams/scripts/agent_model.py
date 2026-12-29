"""채팅 모드가 답할 때 쓰는 모델과 업무 모드가 기본으로 쓰는 모델의 이름 — 맡기기 모델 표(agent-envelope 의 ``models.conf``) 한 곳에서 읽는다. 이름도 단계도 여기 안 적는다.

    name = light()     # 가벼운 답 — 회사 Codex 의 심부름 줄. Copilot 으로 물어도 이 이름이다. 못 읽으면 방에 말할 까닭을 든 ``Failed``
    name = deep()      # 다른 분께 하는 말처럼 더 헤아려 짓는 답 — 같은 표의 깊은 줄. 못 읽으면 ""
    name = table(tool, weight)      # 업무 모드가 쓰는 줄 — 이 자리(사내 · 사외)의 그 도구 · 그 무게(deep · errand). 줄이 없거나 못 읽으면 ""
"""

from __future__ import annotations

import sys

import agent_run as B
from agent_skills import SKILLS
from app_choice import SITE_COMPANY, site  # 일일 보고의 자리는 agent_skills 가 sys.path 에 넣었다

sys.path.append(str(SKILLS / "agent-envelope" / "scripts"))
from model_table import BadTable, model_for  # noqa: E402


def light() -> str:
    try:
        return model_for("codex", "errand", SITE_COMPANY)
    except BadTable as e:
        raise B.Failed("맡길 모델을 적은 표에서 쓸 모델을 못 찾았습니다", str(e)) from None


def deep() -> str:
    try:
        return model_for("codex", "deep", SITE_COMPANY)
    except BadTable:
        return ""


def table(tool: str, weight: str) -> str:
    try:
        return model_for(tool, weight, site())
    except BadTable:
        return ""
