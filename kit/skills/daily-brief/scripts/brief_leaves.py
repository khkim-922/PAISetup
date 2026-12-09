"""승인한 휴가의 절을 짓는다 — 보고를 맺는 손(`finish.py`)이 부른다. 결재 손의 `leaves --passed`(내가 거쳐 결재가 끝난 팀원 휴가)를 이번 주 ·
다음 주 평일 열흘로 받아, 보고 글에 「## [승인한 휴가 — 이번 주 · 다음 주](section:leaves)」 절 하나를 넣는다. 모델은 이 절을 쓰지 않는다 —
칸으로 온 휴가를 옮겨 적으면 판마다 빠지거나 틀린다. 창은 이 절을 사람 × 날의 표로 그린다(`render.py`).

절의 꼴 — 첫 줄은 날(평일 열흘의 YYYY-MM-DD), 그 아래 줄은 사람마다 그날의 칸(종일 · 오전 · 오후 · 시간 휴가면 그 시간을 짧게(「10~12」) · 쉬지 않으면 `·`):

    ## [승인한 휴가 — 이번 주 · 다음 주](section:leaves)
    - 날 | 2026-12-07 | 2026-12-08 | …
    - 홍길동 | · | 종일 | …

- 내가 거친 휴가가 기간에 하나도 없으면 절을 안 넣는다 — 직책자가 아닌 분의 보고에는 아무것도 안 선다
- 결재 스킬이 곁에 없으면 절을 안 넣는다. 결재 손이 멈췄거나 시한을 넘겼으면 표 대신 못 읽었다는 말 한 줄의 절이 선다
- 근태 결재를 못 푼 것(`unread`)이 있으면 표 아래에 그 수를 댄다 — 그 휴가는 표에 없다
- 넣는 자리는 회의 한 장의 절 바로 뒤, 그 절이 없으면 「이 보고가 본 데」 앞, 그것도 없으면 글 끝이다. 이미 이 절이 든 글은 안 고친다
"""

from __future__ import annotations

import datetime as dt
import pathlib
import sys
from typing import Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
from brief_sections import END_SECTIONS, LEAVES, is_meetings, names_section, section_kind  # noqa: E402
from brief_text import HEADING  # noqa: E402
import unattended_link as L  # noqa: E402
from cli import person_said  # noqa: E402

TITLE = f"## [승인한 휴가 — 이번 주 · 다음 주](section:{LEAVES})"
DAYS_HEAD = "날"                 # 첫 줄의 머리 칸 — 그 줄의 나머지 칸이 날이다
CELL_SEP = " | "
OFF = "·"                        # 그날 쉬지 않는다
WEEKS = 2                        # 이번 주와 다음 주
MORE_MOST = 20                   # 이어 읽기를 몇 번까지 — 두 주의 휴가는 한 번에 들지만, 답이 끝없이 이어지면 거기서 멈춘다
FAILED = "결재함을 못 읽어 이번 보고에는 승인한 휴가가 없습니다 — {why}"
UNREAD = "근태 결재 {n}건을 못 풀어 그 휴가는 표에 없습니다"

Run = Callable[[str, str, int], tuple]   # `presses.run_leaves` 꼴 — (since, until, start) → (종료 값 · 답)


def days_of(today: dt.date) -> list[dt.date]:
    """이번 주 월요일부터 다음 주 금요일까지의 평일 — 표의 칸이다."""
    monday = today - dt.timedelta(days=today.weekday())
    return [monday + dt.timedelta(days=w * 7 + d) for w in range(WEEKS) for d in range(5)]


def read(days: list[dt.date], run: Run) -> tuple[list[dict] | None, str, int]:
    """그 날들에 걸린 승인한 휴가 — (휴가 줄 · 못 읽은 까닭 · 못 푼 결재 수). 결재 스킬이 곁에 없으면 (None, "", 0)."""
    rows: list[dict] = []
    unread, start = 0, 0
    for _ in range(MORE_MOST):
        code, answer = run(days[0].isoformat(), days[-1].isoformat(), start)
        if code is None and not answer:
            return None, "", 0
        if code != 0:
            why = ("시한을 넘겼습니다" if code == L.TIMED_OUT else
                   person_said(str(answer.get("message") or answer.get("why") or f"결재 손이 종료 {code} 로 멈췄습니다")))
            return [], why, 0
        got = answer.get("leaves") or []
        rows += got
        unread += len(answer.get("unread") or []) if not start else 0
        if not answer.get("more") or not got:
            break
        start += len(got)
    return rows, "", unread


def cell_of(leave: dict) -> str:
    """한 휴가가 하루에 서는 칸 — 시간 휴가면 그 시간(정각은 분을 뗀다 — 「10:00~12:00」 → 「10~12」), 아니면 종일 · 오전 · 오후."""
    hours = str(leave.get("hours") or "")
    if not hours:
        return str(leave.get("part") or "종일")
    return "~".join(short_time(t) for t in hours.split("~"))


def short_time(t: str) -> str:
    """때 하나를 짧게 — 「08:00」 · 「0800」 → 「8」, 「10:30」 → 「10:30」. 꼴이 아니면 받은 그대로."""
    digits = t.strip().replace(":", "")
    if len(digits) != 4 or not digits.isdigit():
        return t.strip()
    hour, minute = int(digits[:2]), digits[2:]
    return str(hour) if minute == "00" else f"{hour}:{minute}"


def table(rows: list[dict], days: list[dt.date]) -> list[list[str]]:
    """사람마다 날의 칸 — [이름, 칸 …]. 사람은 사번(없으면 이름)으로 가르고, 처음 쉬는 날 · 이름 차례로 선다. 기간 밖 · 주말은 안 든다."""
    index = {d: i for i, d in enumerate(days)}
    people: dict[str, tuple[str, list[list[str]]]] = {}
    for leave in rows:
        try:
            lo, hi = dt.date.fromisoformat(str(leave["from"])), dt.date.fromisoformat(str(leave["to"]))
        except (KeyError, ValueError):
            continue
        key = str(leave.get("empno") or leave.get("who") or "")
        name, cells = people.setdefault(key, (str(leave.get("who") or key), [[] for _ in days]))
        day = lo
        while day <= hi:
            if day in index and cell_of(leave) not in cells[index[day]]:
                cells[index[day]].append(cell_of(leave))
            day += dt.timedelta(days=1)
    out = [[name, *(" · ".join(c) or OFF for c in cells)] for name, cells in people.values() if any(cells)]
    return sorted(out, key=lambda r: (next(i for i, c in enumerate(r[1:]) if c != OFF), r[0]))


def section(rows: list[dict] | None, why: str, unread: int, days: list[dt.date]) -> list[str]:
    """넣을 절의 줄 — 안 넣으면 빈 목록."""
    if rows is None:
        return []
    if why:
        return [TITLE, FAILED.format(why=why)]
    lines = table(rows, days)
    if not lines and not unread:
        return []
    out = [TITLE]
    if lines:
        out += [f"- {CELL_SEP.join([DAYS_HEAD, *(d.isoformat() for d in days)])}", *(f"- {CELL_SEP.join(r)}" for r in lines)]
    return out + (["", UNREAD.format(n=unread)] if unread else [])


def put_leaves(text: str, today: dt.date, run: Run) -> str:
    """보고 글에 승인한 휴가의 절을 넣는다 — 넣을 것이 없거나 이미 든 글이면 그대로."""
    rows = text.split("\n")
    if any(section_kind(m.group(2)) == LEAVES for m in map(HEADING.match, rows) if m):
        return text
    days = days_of(today)
    lines = section(*read(days, run), days)
    if not lines:
        return text
    head = cut = place(rows)
    while cut > 0 and not rows[cut - 1].strip():
        cut -= 1
    return "\n".join(rows[:cut] + ["", *lines, ""] + rows[head:])


def place(rows: list[str]) -> int:
    """절을 넣을 줄 — 회의 한 장의 절이 끝나는 줄, 없으면 「이 보고가 본 데」 머리 줄, 그것도 없으면 글 끝."""
    heads = [(i, m) for i, m in ((i, HEADING.match(r)) for i, r in enumerate(rows)) if m and len(m.group(1)) == 2]
    for n, (_, m) in enumerate(heads):
        if is_meetings(m.group(2)):
            return heads[n + 1][0] if n + 1 < len(heads) else len(rows)
    return next((i for i, m in heads if names_section(m.group(2), END_SECTIONS[0])), len(rows))
