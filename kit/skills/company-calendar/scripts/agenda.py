"""일정 앱을 읽고 바꾸는 곁의 파일 넷에서 명령 `company_calendar` 와 검사가 쓰는 이름만 모아 다시 내보낸다 — 여기서 정해지는 동작은 없고, 곁의 파일에 새로 지은 이름을 명령에서 쓰려면 여기에도 더한다. 막는 까닭과 바꾸는 손의 경계는
``references/DESIGN.md``, 일정 앱의 주소와 꼴은 ``references/SOURCES.md`` 가 든다."""

from __future__ import annotations

from agenda_shapes import (  # noqa: F401
    APP_URL, CHANGED, DEFAULT_APP_URL, DELETED, FORM_NEEDS, GONE, KEEP_ALL_DAY, KEEP_GUESTS, KEEP_INVITE, KEEP_LOCKED, KEEP_MEETING,
    KEEP_REPEAT, KEEP_SHARED, KST, PRIVATE, RESPONSE_PENDING, UNSURE, VISIBILITY, CalendarConfigError, CalendarError, Change,
    ChangeRefused, Detail, Event, FormChanged, Seen, SessionExpired, SessionMissing, Want, clean_title, clock_span, cut_fields, event_key,
    kst, kst_day, same_event, whole_days,
)
from agenda_rows import _Form  # noqa: F401
from agenda_reader import Reader, read_each  # noqa: F401
from agenda_changes import (  # noqa: F401
    already_in, change_holds, delete, doc_refusal, edit, locate, new_times, new_title, register, row_refusal, values_unfit,
)
