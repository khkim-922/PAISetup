"""사내 일정 앱(HCL Domino 웹 일정)의 일정 손 들머리 — 곁의 모듈 넷(``agenda_shapes`` 바탕 · ``agenda_rows`` 글 꼴 풀기 ·
``agenda_reader`` 읽는 손 · ``agenda_changes`` 바꾸는 손 셋)에서 명령(``company_calendar.py``)과 그 검사가 싣는 이름만 다시 낸다 —
부르는 쪽은 ``import agenda`` 하나로 싣는다. 막는 까닭과 바꾸는 손의 경계는 ``references/DESIGN.md``, 일정 앱의 주소와 꼴은
``references/SOURCES.md`` 가 든다.
"""

from __future__ import annotations

from agenda_shapes import (  # noqa: F401
    APP_URL, CHANGED, DEFAULT_APP_URL, DELETED, FORM_NEEDS, GONE, KEEP_ALL_DAY, KEEP_GUESTS, KEEP_INVITE, KEEP_LOCKED, KEEP_MEETING,
    KEEP_REPEAT, KEEP_SHARED, KST, PRIVATE, RESPONSE_PENDING, UNSURE, VISIBILITY, CalendarConfigError, CalendarError, Change,
    ChangeRefused, Detail, Event, FormChanged, Seen, SessionExpired, SessionMissing, Want, clean_title, clock_span, event_key, kst,
    kst_day, same_event, whole_days,
)
from agenda_rows import _Form  # noqa: F401
from agenda_reader import Reader, read_each  # noqa: F401
from agenda_changes import (  # noqa: F401
    already_in, change_holds, delete, doc_refusal, edit, locate, new_times, new_title, register, row_refusal, values_unfit,
)
