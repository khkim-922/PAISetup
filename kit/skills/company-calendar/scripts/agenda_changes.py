"""일정 한 건을 회사 앱에 넣고 고치고 지우는 요청을 보내고 다시 읽어 됐나 · 모르나를 가린다 — 참석자 칸을 비우기, 시작만 옮기면 길이 지키기, 보인 뒤 바뀐 줄 · 참석자가 든 일정을 안 건드리기가 여기 있고, 넣을 판 · 고칠 판과 사람에게 할 말은
`company_calendar` 가 짓는다. 바깥: 일정 앱(망) — 읽는 손의 세션을 쓴다."""

from __future__ import annotations

import urllib.parse
from datetime import date, datetime, timedelta

from agenda_shapes import (ADDED, ALL_DAY_RULE, AMP_TOKEN, Added, Book, CALLBACK, CALLBACK_NEW, CHANGED, CalendarError, Change,
                           ChangeRefused, Detail, DELETED, DELETE_FIXED, DELETE_PATH, EDITED, Edited, Event, FORM_NEEDS, FORM_PATH,
                           FORM_VALUE, FormChanged, GONE, GUEST_FIELDS, KEEP_ALL_DAY, KEEP_GUESTS, KEEP_NO_DOC, KST, LANG, MOVE_PATH,
                           PRIVATE, Removed, SAVE_PATH, SAVE_PREV_PATH, STAMP_FORM, Seen, SessionExpired, UNSURE, VISIBILITY, Want,
                           clean_title, event_ident, event_key, event_mark, event_ref, kst_day, same_event, whole_title)
from agenda_shapes import _aware, ep_session, log
from agenda_rows import _Form, _jsonp
from agenda_reader import Reader

# ── 바꾸는 손이 올리는 말 — 진단용이고 일정 제목 · 이름 · 사번은 안 든다. 사람에게 할 말은 명령의 표(까닭 → 말)가 든다 ──────────────
FORM_LOST = "등록 화면 대신 폼 없는 답이 왔다 — 세션이 끊긴 것으로 읽는다 · 넣지 않았다"
FORM_LACKING = "등록 화면에 잰 칸이 없다({n}칸) — 넣지 않았다"
FORM_NO_RRULE = "등록 화면에 RRULE 칸이 없다 — 하루 종일로 넣지 않았다"
FORM_NO_IMPORTANCE = "등록 화면에 Importance 칸이 없다 — 중요로 넣지 않았다"
DELETE_REFUSED = "지우지 않는 줄이다({why})"
UNFIT_BACKWARDS, UNFIT_NO_TITLE = "backwards", "no_title"   # 값이 안 서는 까닭(``values_unfit``)


def values_unfit(title: str, start: datetime, end: datetime, *, span: bool) -> tuple[str, ...]:
    """넣거나 고칠 값이 안 서는 까닭들 — 끝이 시작 뒤가 아님(``span`` 일 때만 본다 — 고치기는 시각을 옮길 때만) · 빈 제목. 명령의 넣을
    판 · 고칠 판이 이것 하나로 본다. 다 서면 빈 차례."""
    unfit = []
    if span and _aware(end) <= _aware(start):
        unfit.append(UNFIT_BACKWARDS)
    if not title:
        unfit.append(UNFIT_NO_TITLE)
    return tuple(unfit)


def already_in(rows: list[Event], want: Want) -> Event | None:
    """읽은 줄 가운데 넣을 것과 같은 일정(``same_event``) — 없으면 None. 넣기 앞에 이미 있나 · 넣기 뒤에 섰나를 이것 하나로 본다."""
    return next((e for e in rows if same_event(e, want)), None)


# ── 넣기 — 일정을 바꾸는 손 하나 ────────────────────────────────────────────────────────────────────
def _span_of(want: Want) -> tuple[date, date]:
    """넣은 일정을 다시 읽을 날 — 시작하는 날부터 끝나는 날(하루 종일이면 끝날) 다음 날까지(앱의 ``end`` 가 그날을 드는지 안 쟀다)."""
    end = datetime.combine(want.last_day, datetime.min.time(), KST) if want.all_day else want.end
    return want.day, kst_day(end) + timedelta(days=1)


def open_form(r: Reader) -> dict[str, str]:
    """등록 화면의 첫 폼의 칸 — 폼이 없으면 ``SessionExpired``, 잰 칸이 없거나 고정 값이 다르면 ``FormChanged``(둘 다 안 넣는다)."""
    page, kind = r._open(r.url + FORM_PATH)
    form = _Form()
    form.feed(ep_session.body_text(page, kind))
    if form.forms == 0:
        raise SessionExpired(FORM_LOST)
    lacking = [n for n in FORM_NEEDS if n not in form.fields]
    if lacking or form.fields.get("Form") != FORM_VALUE or not form.fields.get("Editors"):
        raise FormChanged(FORM_LACKING.format(n=len(lacking)))
    return form.fields


def form_fields(form: dict[str, str], want: Want, book: Book) -> dict[str, str]:
    """보낼 칸 — 폼의 칸을 다 기본값째 싣고 잰 칸만 바꾼다. 쓰는 사람 몫(``Editors`` · ``calEditors``)과 고정 값은 폼이 채운 그대로고,
    참석자 · 참조 칸은 비운다(남에게 알림이 안 가게). 하루 종일 · 중요에 드는 칸이 폼에 없으면 ``FormChanged``."""
    fields = {k: ("" if GUEST_FIELDS.match(k) else v) for k, v in form.items()}
    if want.all_day:     # 하루 종일 — 화면처럼 RRULE=ALLDAY 와 시각 없는 첫날 · 끝날(끝날도 든다)
        if "RRULE" not in form:
            raise FormChanged(FORM_NO_RRULE)
        start_text, end_text = want.day.isoformat(), want.last_day.isoformat()
        fields["RRULE"] = ALL_DAY_RULE
    else:
        start_text, end_text = (want.start.astimezone(KST).strftime(STAMP_FORM), want.end.astimezone(KST).strftime(STAMP_FORM))
    if want.important:
        if "Importance" not in form:
            raise FormChanged(FORM_NO_IMPORTANCE)
        fields["Importance"] = "true"
    fields.update(CalendarID=book.calendar_id, Subject=want.title, Description=want.note, StartDate=start_text, EndDate=end_text,
                  EventArea=want.place or form.get("EventArea", ""),
                  visibility=PRIVATE if want.private else (form.get("visibility") or VISIBILITY),
                  callback=CALLBACK_NEW)
    return fields


def send_form(r: Reader, fields: dict[str, str]) -> None:
    """저장 요청 하나 — 도중에 져도 올리지 않는다(서버가 받았는지 모른다 · 끝은 다시 읽어 정한다)."""
    try:
        r._open(r.url + SAVE_PATH, data=urllib.parse.urlencode(fields).encode("utf-8"))
    except CalendarError:
        pass


def added_after(r: Reader, want: Want, book: Book, before: list[Event]) -> Added:
    """넣은 뒤 다시 읽어 끝을 정한다 — 넣기 앞(``before``)에 없던 같은 일정이 섰으면 added, 안 섰거나 다시 읽기가 지면 unsure."""
    first, last = _span_of(want)
    try:
        after = r.events(first, last, book)
    except CalendarError as exc:
        log.warning("일정 넣기 — 다시 읽기가 졌다(%s) · 넣었는지 모른다", type(exc).__name__)
        return Added(UNSURE)
    known = {event_key(e) for e in before}
    made = already_in([e for e in after if event_key(e) not in known], want)
    return Added(ADDED, made) if made else Added(UNSURE)


def register(r: Reader, want: Want, before: list[Event]) -> Added:
    """⚠ 회사 일정을 바꾼다 — 내 기본 일정함에 ``want`` 한 건을 넣고 다시 읽어 ``Added`` 를 낸다. 사람이 그 한 건을 확인하고 명령의 판이 같은
    판에서 값 · 이미 있나 · 겹침을 다 가린 뒤에만 부른다 — 이 손은 폼 열기 · 보내기 · 다시 읽기만 한다. ``before`` 는 그 판이 읽은 기본
    일정함의 줄이다(다시 읽은 줄에서 새로 선 것을 가르는 열쇠). 등록 화면에 잰 칸이 없으면 ``FormChanged``(안 넣음), 등록 화면을 열기 전에
    진 것(세션 · 서버)은 아무것도 안 바꾼 채 올린다."""
    book = r.book()
    send_form(r, form_fields(open_form(r), want, book))
    return added_after(r, want, book, before)


# ── 고치기 — 일정을 바꾸는 손 하나 ──────────────────────────────────────────────────────────────────
def locate(now: list[Event], seen: Seen) -> tuple[str, Event | None]:
    """보인 줄을 그날 기본 일정함의 지금 줄(``now`` — ``Reader.between(seen.day, seen.day)``)에서 찾아 — (끝 낱말, 지금 그 줄). 끝 낱말은
    ""(그대로) · ``CHANGED``(옮겨졌거나 제목 · 시작 · 끝이 다르다) · ``GONE``(그날에 없다). 지우기와 명령의 고칠 판이 이것 하나로 본다."""
    hit = next((e for e in now if event_ref(e) == seen.ref), None)
    if hit is None:
        moved = next((e for e in now if event_ident(e) == seen.ident and e.day == seen.day), None)
        return (CHANGED, moved) if moved is not None else (GONE, None)
    return ("", hit) if event_mark(hit) == seen.mark else (CHANGED, hit)


def change_holds(hit: Event, place: str | None, change: Change) -> bool:
    """그 줄이 바꿀 값을 이미 다 들었나 — 준 칸(제목 · 시작 · 끝 · 장소)만 견준다. 장소는 한 건의 장소(``place`` — 못 읽었으면 None)와
    견준다."""
    wanted = ((change.title, clean_title(hit.title)), (change.start, hit.start), (change.end, hit.end), (change.place, place))
    return not any(want is not None and want != now for want, now in wanted)


def row_refusal(hit: Event, change: Change) -> str:
    """줄만 보고 가르는 고치지 않는 까닭 — 손수 든 단건이 아니면 그 까닭(``keep_reason``), 하루 종일 줄의 시각을 옮기면
    ``KEEP_ALL_DAY``, 아니면 빈 글자."""
    if hit.keep_reason:
        return hit.keep_reason
    if hit.all_day and change.moves:
        return KEEP_ALL_DAY
    return ""


def doc_refusal(doc: Detail | None) -> str:
    """한 건을 보고 가르는 고치지 않는 까닭 — 한 건을 못 읽었으면 ``KEEP_NO_DOC``, 참석자 · 참조자가 들면(모르면 든 것으로)
    ``KEEP_GUESTS``, 아니면 빈 글자."""
    if doc is None:
        return KEEP_NO_DOC
    return KEEP_GUESTS if doc.guests else ""


def new_times(hit: Event, change: Change) -> tuple[datetime, datetime]:
    """고친 뒤의 (시작, 끝) — 시작만 주면 길이를 지켜 옮기고(화면의 끌어 옮기기와 같다) 끝만 주면 끝만 바꾼다. 안 옮기면 그대로.
    명령의 고칠 판과 고치는 손이 이것 하나로 셈한다."""
    if not change.moves:
        return hit.start, hit.end
    start = change.start or hit.start
    return start, change.end or (start + (hit.end - hit.start))


def new_title(hit: Event, change: Change) -> str:
    """고친 뒤의 제목 — 안 바꾸면 지금 제목 원문이다. [저장]은 장소만 고쳐도 제목을 함께 보내, 자른 꼴을 보내면 긴 제목의 뒤가 사라진다.
    준 제목이 지금 제목의 다듬은 꼴과 같아도 안 바꾸는 것이다."""
    return hit.title if change.title in (None, clean_title(hit.title)) else change.title


def edit_values(hit: Event, doc: Detail, change: Change) -> tuple[str, str]:
    """고친 뒤의 (제목, 장소) — 안 바꾸는 칸은 지금 값."""
    return new_title(hit, change), doc.place if change.place is None else change.place


def _agent(r: Reader, path: str, params: list[tuple[str, str]]) -> dict:
    """바꾸는 에이전트 한 번 — GET 에 JSONP 로 답한다. 답을 못 읽으면 빈 dict(끝은 다시 읽어 정한다)."""
    data, kind = r._open(f"{r.url}{path}&{urllib.parse.urlencode([('callback', CALLBACK), *params])}")
    try:
        return _jsonp(ep_session.body_text(data, kind))
    except CalendarError:
        return {}


def send_edit(r: Reader, book: Book, hit: Event, doc: Detail, change: Change, title: str, place: str, start: datetime,
              end: datetime) -> bool:
    """고칠 요청 — 제목 · 장소가 바뀌면 미리 보기 [저장], 시각이 바뀌면 끌어 옮기기. 일정 앱이 「참석자께 알릴까」를 물었나를 낸다. 도중에
    져도 올리지 않는다(서버가 받았는지 모른다 · 끝은 다시 읽어 정한다)."""
    notice = False
    try:
        if title != hit.title or place != doc.place:
            got = _agent(r, SAVE_PREV_PATH, [
                ("calendarId", book.calendar_id), ("eventId", hit.event_id), ("subject", title.replace("&", AMP_TOKEN)),
                ("eventarea", place.replace("&", AMP_TOKEN)), ("updatetype", "current"), ("cdate", ""),
                ("attOwner", book.owner), ("owner", book.owner), ("username", book.owner), ("MailTitle", ""),
                ("attRsponseMe", ""), ("attComment", ""), ("attAadditionalGuests", "0")])
            notice = notice or str(got.get("notice", "")).lower() == "true"
        if change.moves and (start != hit.start or end != hit.end):
            got = _agent(r, MOVE_PATH, [
                ("lang", LANG), ("eventid", hit.event_id),
                ("drag_start", hit.start.astimezone(KST).strftime(STAMP_FORM)), ("drag_end", hit.end.astimezone(KST).strftime(STAMP_FORM)),
                ("event_start", start.astimezone(KST).strftime(STAMP_FORM)), ("event_end", end.astimezone(KST).strftime(STAMP_FORM)),
                ("eventowner", book.owner), ("username", book.owner)])
            notice = notice or str(got.get("notice", "")).lower() == "true"
    except CalendarError:   # 요청이 도중에 졌다 — 서버가 받았는지 모른다. 다시 읽어 가린다
        pass
    return notice


def edited_after(r: Reader, book: Book, seen: Seen, hit: Event, title: str, place: str, start: datetime, end: datetime,
                 notice: bool) -> Edited:
    """고친 뒤 다시 읽어 끝을 정한다 — 그 일정의 줄과 한 건이 바란 제목 · 장소 · 시각이면 edited, 다르거나 다시 읽기가 지면 unsure."""
    lo, hi = min(seen.day, kst_day(start)), max(seen.day, kst_day(end)) + timedelta(days=1)
    try:
        after = next((e for e in r.events(lo, hi, book) if e.event_id == hit.event_id), None)
        place_now = r.detail(after.unid).place if after is not None and after.unid else None
    except CalendarError as exc:
        log.warning("일정 고치기 — 다시 읽기가 졌다(%s) · 고쳤는지 모른다", type(exc).__name__)
        return Edited(UNSURE, None, None, notice)
    ok = (after is not None and whole_title(after.title) == whole_title(title) and place_now == place
          and after.start == start and after.end == end)
    return Edited(EDITED if ok else UNSURE, after, place_now, notice)


def edit(r: Reader, seen: Seen, hit: Event, doc: Detail, change: Change) -> Edited:
    """⚠ 회사 일정을 바꾼다 — 보인 손잡이(``seen``)의 지금 줄(``hit``)과 그 한 건(``doc``)의 제목 · 장소 · 시각을 고치고 다시 읽어
    ``Edited`` 를 낸다. 사람이 그 한 건과 바뀔 값을 확인하고 명령의 고칠 판이 같은 판에서 보인 뒤 바뀌었나 · 고치지 않는 까닭 · 값을 다
    가린 뒤에만 부른다. 제목 · 장소는 미리 보기의 [저장](``agSavePrevMe``), 시각은 끌어 옮기기(``agSetEventDate``)와 같은 요청이다 —
    답은 성공을 못 가려 다시 읽은 줄 · 한 건이 끝을 정한다."""
    book = r.book()
    start, end = new_times(hit, change)
    title, place = edit_values(hit, doc, change)
    notice = send_edit(r, book, hit, doc, change, title, place, start, end)
    return edited_after(r, book, seen, hit, title, place, start, end, notice)


# ── 지우기 — 일정을 바꾸는 손 하나 ──────────────────────────────────────────────────────────────────
def has_guests(r: Reader, hit: Event) -> bool:
    """응답 칸이 찬 내 일정에 참석자 · 참조자가 드나 — 한 건을 읽어 본다. 문서 열쇠가 없어 못 읽으면 든 것으로 둔다."""
    return not hit.unid or r.detail(hit.unid).guests


def send_delete(r: Reader, book: Book, hit: Event) -> None:
    """지우기 요청 하나 — 도중에 져도 올리지 않는다(서버가 받았는지 모른다 · 끝은 다시 읽어 정한다)."""
    q = urllib.parse.urlencode([("calendarId", book.calendar_id), ("eventId", hit.event_id), ("ownerId", book.owner),
                                ("userName", book.owner), *DELETE_FIXED])
    try:
        r._open(f"{r.url}{DELETE_PATH}&{q}")
    except CalendarError:
        pass


def removed_after(r: Reader, book: Book, seen: Seen, hit: Event) -> Removed:
    """지운 뒤 그날을 다시 읽어 끝을 정한다 — 그 줄이 사라졌으면 deleted, 남았거나 다시 읽기가 지면 unsure."""
    try:
        after = r.events(seen.day, seen.day + timedelta(days=1), book)
    except CalendarError as exc:
        log.warning("일정 지우기 — 다시 읽기가 졌다(%s) · 지웠는지 모른다", type(exc).__name__)
        return Removed(UNSURE, hit)
    return Removed(UNSURE if any(event_ref(e) == seen.ref for e in after) else DELETED, hit)


def delete(r: Reader, seen: Seen) -> Removed:
    """⚠ 회사 일정을 바꾼다 — 사람에게 보인 줄(손잡이 ``seen``)을 지운다. 사람이 그 한 건을 확인한 뒤에만 부른다.

    ``Removed`` 를 낸다 — 그 줄이 옮겨졌거나 제목 · 시작 · 끝이 보인 것(``mark``)과 다르면 ``changed``, 그날에 없으면 ``gone``(둘 다
    지우기를 안 부른다). 쓰는 사람이 손수 든 단건이 아니거나 응답 칸이 찬 내 일정에 참석자가 들면 묻기 전에 ``ChangeRefused``(``reason``
    에 까닭). 끝은 다시 읽은 줄이 정한다."""
    book = r.book()
    state, hit = locate(r.between(seen.day, seen.day, book), seen)
    if state:
        return Removed(state, hit)
    why = hit.keep_reason or (KEEP_GUESTS if hit.response and has_guests(r, hit) else "")
    if why:          # 응답 칸이 찬 내 일정에 참석자가 들었으면 지우기가 그분들께 알림이 될 수 있다
        raise ChangeRefused(DELETE_REFUSED.format(why=why), why)
    send_delete(r, book, hit)
    return removed_after(r, book, seen, hit)
