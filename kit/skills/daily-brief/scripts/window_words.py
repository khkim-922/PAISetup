"""보고 창을 지은 뒤나 못 지었을 때 나오는 말을 든다 — 멈춘 까닭과 「다음:」 할 일, 꼴이 틀린 줄 · 빠진 절의 경고, 어디에 띄웠고 먼저 띄운 창을 몇 개 닫았나, 절 · 줄 · 맡길 일의 수를 댄 끝 줄이다."""

from __future__ import annotations

import pathlib

from brief_cards import APPT_FIELD, WAIT_ME, WORK_FIELD
from brief_tasks import TOP_MARK
from brief_text import Report
from render_ink import Ink
from task_kinds import TALK_FIELD

# ── 멈춘 까닭 ────────────────────────────────────────────────────────────
SHEET_NOT_BRIEF = "메일 한 장을 짓지 않았다 — 보고 글의 이름이 아니다: {name}"
SHEET_UNREAD = "메일 한 장을 짓지 않았다 — 보고 글을 못 읽었다({name}: {why})"
SHEET_NO_TITLE = "메일 한 장을 짓지 않았다 — 보고 글에 제목이 없다"
LATEST_NO_FOLDER = "보고 글을 못 찾았다 — 폴더가 없다: {folder}"
READ_FAIL = "보고 글을 못 읽었다({src}: {exc}). 다음: 보고 글 파일의 자리를 확인하고 다시 부른다"
NO_TITLE = "보고 창을 짓지 않았다 — 보고 글에 제목(맨 위 「# …」 한 줄)이 없다. 다음: 제목 줄을 더해 다시 부른다"
NO_FOLDER = "보고 창을 짓지 않았다 — 폴더가 없다: {folder}. 다음: 업무 파일(work.md)이 있는 사용자 폴더를 --dir 로 준다"
PREV_UNREAD = ("보고 창을 짓지 않았다 — 지난 보고 글을 못 읽었다({exc}). 그 글의 「끝났다고 하신 것」 · 「안 끝났다고 하신 것」을 잇지 못한 새 글이 그 "
               "자리를 덮으면 사용자가 정하신 것이 사라진다. 다음: 그 파일을 확인하고 다시 부른다")
PAGE_FAIL = "보고 창을 못 썼다({out}: {exc}). 다음: 그 폴더에 쓸 수 있는지 보고 다시 부른다"
KEPT_FAIL = ("보고 창은 지었지만 보고 글을 못 남겼다({kept}: {exc}) — 다음 보고는 이 보고를 모른 채 그 앞 보고에서 잇는다. "
             "다음: 그 폴더에 쓸 수 있는지 보고 다시 부른다")

# ── 띄운 곳 ─────────────────────────────────────────────────────────────
NOT_OPENED = "띄우지 않았다(--no-open)"
IN_EDGE = "띄웠다(로그인된 Edge 의 새 탭{older} · {said})"
OLDER_CLOSED = " · 오늘 먼저 띄운 창 {n}개는 닫았다"
OLDER_KEPT = " · 오늘 먼저 띄운 창 {n}개는 거기서 하시던 것이 있을 수 있어 두었다"
HAND_SAID = {True: "곁에 누름을 바로 거두는 손을 띄웠다", False: "누름을 바로 거두는 손이 이미 돈다",
             None: "누름을 바로 거두는 손을 못 띄웠다 — 「일정에 넣기」와 「보고 맞추기」는 시계가 걸려 있으면 다음에 깰 때 받고, 맡기기와 대화 열기는 보고를 다시 띄워야 된다"}
IN_BROWSER = "띄웠다(기본 브라우저 — 메일 링크가 로그인을 물을 수 있고, 이 창에서 누르신 것은 비서에게 안 돌아온다 — 사용자께 그렇다고 알린다)"
NOWHERE = "못 띄웠다 — 이 파일을 사용자께 알려 드린다"


def older_said(closed: int, kept: int) -> str:
    """먼저 띄운 창을 닫고 둔 수의 말 — 없으면 빈 글."""
    return (OLDER_CLOSED.format(n=closed) if closed else "") + (OLDER_KEPT.format(n=kept) if kept else "")


# ── 경고 · 끝 줄 ─────────────────────────────────────────────────────────
def warn_lines(rep: Report, ink: Ink, sections: int, urls: int, ends: list[str]) -> list[str]:
    """그린 글에서 짚을 것마다 한 줄 — `sections` 는 절의 수, `urls` 는 글에 쓴 주소의 수, `ends` 는 빠진 끝의 절이다. 짚을 것이 없으면 빈 목록이다."""
    rows = [
        (rep.extra_titles, f"경고: 제목(# …)이 {rep.extra_titles + 1}개라 둘째부터는 절로 세웠다"),
        (not sections, "경고: 절(## …)이 하나도 없다 — 창의 왼쪽 목록이 빈다"),
        (ink.bad_refs, f"경고: 메일 번호(32자리)가 아닌 mail: 링크 {ink.bad_refs}개는 쓴 그대로 글자로 두었다"),
        (ink.bad_approvals, f"경고: 결재 문서 id(「문서id.1.1.1」 꼴)가 아닌 approval: 링크 {ink.bad_approvals}개는 쓴 그대로 글자로 두었다 — 결재 스킬 box · read 의 id 를 그대로 옮긴다"),
        (urls, f"알림: 글에 쓴 주소 {urls}개는 링크로 짓지 않고 글자로 두었다 — 링크는 메일 번호에서만 선다"),
        *((True, f"경고: 끝에 「{end}」 절이 없다 — 다음 보고는 남은 이 글만 읽고 잇는다") for end in ends),
        (ink.bad_tasks, f"경고: 맡길 일의 칸 {len(ink.bad_tasks)}곳의 꼴이 틀려 단추를 안 달았다(lane.md 「보고 글의 꼴」) — " + " / ".join(ink.bad_tasks)),
        (ink.letter_gaps, f"경고: 메일의 글 {len(ink.letter_gaps)}곳을 메워 다시 짓는다(features/replies.md 「글」 — 수는 근거를 카드의 점에 적거나 정하실 말로 비운다) — "
                          + " / ".join(ink.letter_gaps)),
        (ink.tops > 1, f"경고: 「{TOP_MARK}」이 붙은 「{TALK_FIELD}」이 {ink.tops}곳이라 부탁 칸에 아무것도 안 올렸다 — 보고 하나에 하나만 붙인다"),
        (ink.no_day, "경고: 제목 밑에 「시간표: <날>」 줄이 없어 그 밑의 「일정:」 · 「마감:」 · 「쉬는 날:」 · 「안내:」 줄이 머리의 다섯 날에 하나도 안 서고, 첫날이 일정을 못 읽었다고 말한다"
                     "(lane.md 「보고 글의 꼴」) — 일정을 읽었으면 그 줄을 넣어 다시 짓는다"),
        (ink.bad_slots, f"경고: 「시간표:」 {len(ink.bad_slots)}곳(제목 밑의 일정 · 마감 · 쉬는 날 줄도)의 꼴이 틀려 그 때를 못 읽었다 — 카드의 칸이면 그 일이 기한 · 시각 없이 서고, 제목 밑의 줄이면 머리의 다섯 날에서 "
                        "빠진다(「시간표: <날>」 줄이면 제목 밑의 줄이 다 빠진다 · lane.md 「보고 글의 꼴」): " + " / ".join(ink.bad_slots)),
        (ink.bad_sheets, f"경고: 카드 한 장의 줄 {len(ink.bad_sheets)}곳의 꼴이 틀려 제자리에 안 세웠다(lane.md 「보고 글의 꼴」) — " + " / ".join(ink.bad_sheets)),
        (ink.bad_people, f"경고: 사람을 댄 칸 {len(ink.bad_people)}곳의 꼴이 틀려 목록의 「사람」 · 「조직」 묶음에서 그 칸의 분이 빠지거나 누구 차례인지가 안 선다 — 사람마다 「[이름 직함](person:<주소>)」 를 「 · 」로 "
                         "잇는다(lane.md 「보고 글의 꼴」): " + " / ".join(ink.bad_people)),
        (ink.no_wait, f"경고: 메일로 온 기한이 있는데 누가 기다리는지 안 적힌 카드 {len(ink.no_wait)}곳 — 그 메일을 보고 기다리는 분이 있으면 「{WAIT_ME}:」 칸에 적고, 없으면 그대로 둔다: " + " · ".join(ink.no_wait)),
        (ink.no_work, f"경고: 메일이 여럿인데 어느 메일의 일인지 안 적힌 카드 {len(ink.no_work)}곳 — 「끝난 일」 같은 단추와 그 메일의 약속 · 업무가 이 카드에 안 이어진다. "
                      f"그 일을 연 메일을 「{WORK_FIELD}:」 칸에 적는다: " + " · ".join(ink.no_work)),
        (ink.lost_ties, f"경고: 「{APPT_FIELD}」 {len(ink.lost_ties)}곳의 이름이 이 보고의 약속에 없어 그 약속의 장에서 이 일로 갈 수 없다 — 회의 카드의 제목이나, 카드가 없으면 「일정:」 줄의 이름을 그대로 적는다: " + " · ".join(ink.lost_ties)),
    ]
    return [words for on, words in rows if on]


def end_lines(out: pathlib.Path, kept: pathlib.Path, sections: int, lines: int, ink: Ink, shown: str, ends: list[str], mailbox_given: bool) -> list[str]:
    """끝 줄과 그 뒤의 「다음:」 — 지은 두 파일 · 절 · 줄 · 메일 링크 · 맡길 일의 수 · 띄운 곳, 빠진 끝의 절, 링크 없이 세운 메일."""
    puts = f" · 맡길 일 {ink.tasks}" if ink.tasks else ""
    got = [f"보고 창을 지었다: {out} · 남긴 보고 글: {kept} — 절 {sections} · 줄 {lines} · 메일 링크 {ink.links}{puts} · {shown}"]
    if ends:
        got.append(f"다음: 보고 글 끝에 {' · '.join(f'「## {e}」' for e in ends)} 절을 더해 다시 부른다 — 다음 보고가 그 글에서 어디부터 읽을지와 "
                   "다시 올리지 않을 것을 찾는다")
    if ink.unlinked:
        why = "메일함 주소가 없어" if not mailbox_given else "메일함 주소가 꼴(http(s)://<호스트>/…/<이름>.nsf)에 안 맞아"
        got.append(f"다음: {why} 메일 {ink.unlinked}곳을 링크 없이 글만 세웠다 — 회사 메일 스킬의 session 이 낸 메일함 주소를 --mailbox 로 주고 "
                   "다시 부른다")
    return got
