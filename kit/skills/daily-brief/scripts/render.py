"""보고 창 한 장을 HTML 로 엮는다 — 머리의 날 · 큰 한마디 · 덧말(길면 「본 것과 못 본 것」으로 보낸다) · 오른쪽 위 단추들을 그리고, 다섯 날 · 목록 · 내용 칸을 틀에 채우며, 창의 스크립트에 파이썬의 시한과 말을 넘긴다. 틀과 스크립트만 읽고
사용자 폴더 · 망에 닿지 않는다. 무엇을 지키고 왜 그런가는 `references/DESIGN-window.md` 가 든다."""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import html
import string

import clock as T
import prefs_file as P
import records as R
import render_prefs as RP
from brief_const import APPR_OPEN_S, APPR_PREFIX, APP_NAMES, ASK_BACK, ASK_KEY, ASK_OPEN_CEILING_S, ASK_TAKE_S, AWAY_KEY, CAL_PREFIX, CARD_ASKED, CARD_DOING, CARD_DONE, CARD_FAILED, CARD_UNSURE, CHOICE_PREFIX, CLI_CLAUDE, CLI_COPILOT, COPILOT_KEY, DONE_PREFIX, ECM_KEY, FIX_MAX, FIX_PREFIX, HAND_KEY, HAND_STALE_S, HHMM, MADE_DIR, MAIL_OPEN_S, MAIL_PREFIX, MARK_CLEAR, MARK_DONE, MARK_LATER, MARK_OPEN, MARK_QUIET, MEETING_TAIL, OPENED, PAPER_TAIL, PICK_PREFIX, PRESS_DONE, PRESS_NOANSWER, PRESS_NOHAND, PRESS_REFUSED, PRESS_SESSION, PRESS_STOPPED, RUN_PREFIX, RUN_TAKE_S, SEOUL_OFFSET, STATE_KEY, TASK_PREFIX, TIMES_KEY, UNDO_PREFIX, UNQUIET_PREFIX, VIA_EDGE
from brief_inline import UNID_HEX, readable
from brief_letter import FILL_OPEN
from brief_sections import is_empty_done
from brief_text import Block, Report
from choices import FEATURES, MAIL_WAY, TOLD
from day_names import date_line
from day_links import far_dues, link_up
from frame_groups import BY_ORG, BY_PERSON, by_tab, by_tie
from frame_kept import head_lines, kept_sheets
from frame_made import ANSWER_GO, KEPT_AT, MARK_DONE_SAID, MARK_LATER_SAID, REOPEN_GO, UNDO
from frame_read import Reading, read
from frame_records import SEEN_TITLE, record_sheet
from render_base import MAIL_HOLE, MENU_TITLE, TEMPLATE
from render_frame import BY_JOB, day_sheet, pane_part, side_part, week_part
from render_ink import Ink, attr
from task_kinds import MEETING, ROOM
from work_facts import CALL

SCRIPT = TEMPLATE.with_name("report.js")      # 창의 하나뿐인 스크립트. CSP 는 지을 때마다 이 글의 해시만 연다
LEAD_MAX, NOTICE_MAX = 160, 160               # 한마디 밑에 바로 서는 덧말 · 알림의 길이 — 넘으면 「덧붙인 말」로


def page_values() -> dict[str, object]:
    """창의 스크립트(`assets/report.js`)가 파이썬과 함께 쓰는 값 — `$이름` 자리마다 하나. 창에 손으로 옮긴 값은 없다.
    ⚠ 값은 창의 「"…"」 · 「/…/」 · 객체의 열쇠 자리에 걸러지지 않고 그대로 든다 — 큰따옴표 · 역슬래시 · 빗금이 들거나 열쇠로 쓰는 낱말이 이름 꼴(영문 · 밑줄)이 아니면 스크립트가 통째로 안 돈다."""
    away_head, _, away_tail = RP.AWAY_TO.partition("{address}")
    return dict(chosen_keys=" ".join(FEATURES), by_job=BY_JOB, done_prefix=DONE_PREFIX, unid_hex=UNID_HEX, seoul_offset=SEOUL_OFFSET, via_edge=VIA_EDGE, times_key=TIMES_KEY,
                unquiet_prefix=UNQUIET_PREFIX, state_key=STATE_KEY, cal_prefix=CAL_PREFIX, hand_key=HAND_KEY, away_key=AWAY_KEY,
                ask_key=ASK_KEY, ask_back=ASK_BACK, ecm_key=ECM_KEY, app_key=COPILOT_KEY, app_on=RP.APP_ON, app_off=RP.APP_OFF, app_copilot=APP_NAMES[CLI_COPILOT],
                app_claude=APP_NAMES[CLI_CLAUDE], app_cli=CLI_COPILOT, app_cli_claude=CLI_CLAUDE, run_prefix=RUN_PREFIX, pick_prefix=PICK_PREFIX,
                task_prefix=TASK_PREFIX, appr_prefix=APPR_PREFIX, mail_prefix=MAIL_PREFIX, mail_open_ms=(MAIL_OPEN_S + ASK_TAKE_S) * 1000,
                hand_stale_ms=HAND_STALE_S * 1000, ask_take_ms=ASK_TAKE_S * 1000, run_take_ms=RUN_TAKE_S * 1000,
                ask_open_ms=(ASK_OPEN_CEILING_S + ASK_TAKE_S) * 1000, appr_open_ms=(APPR_OPEN_S + ASK_TAKE_S) * 1000,
                mark_done=MARK_DONE, mark_later=MARK_LATER, mark_quiet=MARK_QUIET, mark_open=MARK_OPEN, mark_clear=MARK_CLEAR,
                put_added=R.ADDED, put_already=R.ALREADY, put_moved=R.MOVED, put_past=R.PAST, put_unsure=R.UNSURE, put_session=R.SESSION,
                card_doing=CARD_DOING, card_done=CARD_DONE, card_asked=CARD_ASKED, card_failed=CARD_FAILED, card_unsure=CARD_UNSURE,
                press_done=PRESS_DONE, press_session=PRESS_SESSION, press_stopped=PRESS_STOPPED, press_nohand=PRESS_NOHAND,
                press_noanswer=PRESS_NOANSWER, press_refused=PRESS_REFUSED, opened=OPENED, hhmm=HHMM.pattern,
                room_kind=ROOM.name, mark_done_said=MARK_DONE_SAID, mark_later_said=MARK_LATER_SAID, kept_at=KEPT_AT, reopen_go=REOPEN_GO, fill_open=FILL_OPEN, answer_go=ANSWER_GO, unquiet_go=RP.UNQUIET_GO,
                time_drop=RP.TIME_DROP, times_off=RP.TIMES_OFF, away_off=RP.AWAY_OFF, away_to_head=away_head, away_to_tail=away_tail,
                ecm_on=RP.ECM_ON, ecm_off=RP.ECM_OFF, switch_on=RP.SWITCH_ON, switch_off=RP.SWITCH_OFF, times_none_val=RP.TIMES_NONE_VAL,
                asof_tail=RP.ASOF_TAIL, unread_tail=RP.UNREAD_TAIL, mail_hole=MAIL_HOLE, fix_prefix=FIX_PREFIX, fix_max=str(FIX_MAX), choice_prefix=CHOICE_PREFIX, undo=UNDO, undo_prefix=UNDO_PREFIX, told_key=TOLD, way_key=MAIL_WAY, made_dir=MADE_DIR, paper_tail=PAPER_TAIL, meeting_tail=MEETING_TAIL, meeting_kind=MEETING.name, undone=R.UNDONE, cut_words=RP.CUT_WORDS, call_label=CALL)


def page_script() -> tuple[str, str]:
    """창에 싣는 스크립트와 그것만 여는 CSP 칸(`'sha256-…'`). 해시는 실을 글 그대로에서 낸다 — 손으로 옮긴 해시는 없다."""
    code = string.Template(SCRIPT.read_text(encoding="utf-8")).substitute(page_values())
    digest = base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode("ascii")
    return code, f"'sha256-{digest}'"


# ── 머리 ──────────────────────────────────────────────────────────────────

def head_parts(r: Reading, words: str) -> tuple[str, list[Block]]:
    """(머리의 날 · 한마디 · 덧말, 머리에 안 선 나머지 글) — 긴 문단과 목록은 머리에 안 세운다. `data-made` 는 창의 스크립트가 이보다 먼저 거둔 표시를 이 창에서 안 쓰는 기준이다."""
    ink = r.ink
    paras = [r.lead, *(" ".join(b.lines) for b in r.rest if b.kind == "para")]
    near = [x for n, x in enumerate(paras) if x and len(readable(x)) <= (NOTICE_MAX if n else LEAD_MAX)]
    ask = f'<button type="button" class="open-sheet" id="ask-open"{attr(sheet="ask")} aria-pressed="false">{RP.ASK_LABEL}</button>' if ink.ready else ""
    opens = lambda key, name: f'<button type="button" class="open-sheet"{attr(sheet=key)} aria-pressed="false">{name}</button>'  # noqa: E731
    top = (f'<p class="date"><span class="dateline"{attr(made=T.stamp(r.now.astimezone()))}>{html.escape(words)}</span>'
           f'<span class="tools">{opens("seen", SEEN_TITLE)}{ask}{opens("prefs", MENU_TITLE)}</span></p>')
    lead = f'<p class="lead">{ink.inline(r.lead)}</p>' if r.lead in near else ""
    notices = "".join(f'<p class="lead notice">{ink.inline(x)}</p>' for x in near if x != r.lead)
    title = ink.inline(r.big, links=not r.main)
    title = f'<button type="button" class="to-lead"{attr(job=r.main)}>{title}</button>' if r.main else title
    return f"{top}<h1>{title}</h1>{lead}{head_lines(r.rep, r.places)}{notices}", [Block("para", [x]) for x in paras if x and x not in near] + [b for b in r.rest if b.kind != "para"]


# ── 창 전체 ────────────────────────────────────────────────────────────────

def build(rep: Report, ink: Ink, now: dt.datetime, state: dict, prefs: P.Prefs, ready: str) -> tuple[str, int, int]:
    """(틀에 채운 HTML, 절 수, 줄 수). `state` 는 창이 보이는 지금 모습(`state.state_of`), `ready` 는 부탁을 여는 앱(`asks.opener` — 없으면 빈 글)이다."""
    ink.ready, ink.openers = ready, state.get("app_pick") or {}
    r = read(rep, ink, now)
    every, ties = r.every(), r.ties
    link_up(every, ties.timed, r.day)
    far_dues(r.places, ties.dues, r.day.date, r.days[-1].date)
    head, rest = head_parts(r, date_line(r.day, now))
    tabs = by_tab(every, ties.timed, now.date(), r.main)
    shown = list({row.place.id: row.place for groups in tabs.values() for _, rows in groups for row in rows}.values())   # 약속이 든 일은 「회의」에도 선다
    known = {p.id: p for p in every}
    pane = (pane_part(shown) + "".join(day_sheet(d, known) for d in r.days) + record_sheet(rep, rest, now, ink) + kept_sheets(rep, r.places, ink) + RP.prefs_part(state, prefs, ink)
            + RP.ask_part(ink.ready, ink.openers))
    return filled(rep.title or "", head + week_part(r.days), side_part(tabs, [by_tie(shown, way) for way in (BY_PERSON, BY_ORG)]), pane), sum(not is_empty_done(sec) for sec in rep.sections[1:]), len(r.places)


def filled(title: str, head: str, side: str, pane: str) -> str:
    """틀(`assets/report.html`)에 창의 이름 · 머리 · 왼쪽 목록 · 내용 칸 · 스크립트와 그 CSP 해시를 채운 HTML."""
    code, script_hash = page_script()
    return string.Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        page_title=html.escape(readable(title), quote=True), head=head, side=side, pane=pane, script=code, script_hash=script_hash)
