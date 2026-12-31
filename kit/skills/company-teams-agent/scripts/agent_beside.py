"""곁에 깔린 스킬의 코드를 싣게 하는 자리 — 이 파일을 실으면 채팅 손(company-teams) · 일일 보고(daily-brief) · 맡기기(agent-envelope) · 회의록(meeting-minutes) · 메일(company-mail) · 사내 로그인(ep-login)의 코드 폴더가 ``sys.path`` 에 선다. 따로 띄우는
프로그램(``teams_ai`` · ``dispatch_gate``)은 이것을 맨 먼저 싣는다.
"""

from __future__ import annotations

import pathlib
import sys

SKILLS = pathlib.Path(__file__).resolve().parents[2]
# 일일 보고의 둘은 이 차례다 — 두 폴더에 같은 이름의 파일이 있고, 싣는 것들이 기대는 것은 scripts 쪽이다
sys.path += [str(SKILLS / folder) for folder in ("company-teams/scripts", "daily-brief/scripts", "daily-brief/unattended", "agent-envelope/scripts", "meeting-minutes/scripts", "company-mail/scripts", "ep-login/scripts")]
