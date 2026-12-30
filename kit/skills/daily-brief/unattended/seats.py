"""회의를 잡는 줄의 참석자가 그때 되시나 본다 — 그때 일정이나 휴가가 있는 분과 그것이 무엇인가 · 비어 있는 분 · 일정이 공유되지 않았거나 주소록에서 못 가려 못 본 분을 카드에 이름으로 적는다. 일정은 읽기만 한다."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

import card_rows as R
import cli
from brief_put import put_moment
from brief_tasks import Task, task_of
from day_names import same_name
from gathered import Ahead
from task_kinds import DO_FIELD

Calendars = Callable[[dict[str, str], str], tuple[list[dict], list[str], list[str], list[str]]]   # (주소 → 이름, 날) → (일정들, 본 분, 공유 안 된 분, 못 가린 분)


def check(rows: list[str], ahead: Ahead, calendars: Calendars) -> list[str]:
    """회의를 잡는 줄마다 — 카드에 본 데와 걸린 것을 적는다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    said = []
    for card in reversed(R.cards(rows)):
        points: list[str] = []                      # 카드를 다 훑은 뒤에 단다 — 줄이 늘면 아직 안 본 줄의 자리가 밀린다
        for _, label, value in reversed(R.facts(rows, card)):
            t = task_of(label, value) if label == DO_FIELD else None
            if t is None or not t.cells.attend or not t.start:
                continue
            point, warns = check_one(t, ahead, calendars)
            points.append(point)
            said += warns
        R.add_points(rows, card, points[::-1])
    return said


def check_one(t: Task, ahead: Ahead, calendars: Calendars) -> tuple[str, list[str]]:
    """회의 하나 — (카드에 달 말, 모델에게 할 말들). 그때 걸린 것은 일정에 적힌 그대로 이름을 댄다 — 못 오시게 하는 것인가는 모델과 사람이 읽고 정한다."""
    asked = {p.address: p.untitled for p in t.row.persons(t.cells)}
    start, end = put_moment(t.cells.start), put_moment(t.cells.end)
    try:
        events, seen, unseen, lost = calendars(asked, f"{start:%Y-%m-%d}")
        stopped = ""
    except cli.Stop as stop:
        events, seen, unseen, lost, stopped = [], [], [], [], stop.line
    during = [e for e in events if overlaps(e, start, end)]
    here = [e for e in during if (e.get("start"), e.get("end")) == (t.cells.start, t.cells.end) and same_name(str(e.get("title") or ""), t.cells.title)]
    leaves = {n: why for n in asked.values() if (why := ahead.leave_of(n, start, end))}
    held = {n: [*filter(None, [leaves.get(n)]), *(f"{e['when']} {e.get('title') or '비공개 일정'}" for e in during if e.get("calendar") == n and e not in here)] for n in asked.values()}
    busy = [f"본인({mine} 휴가)"] if (mine := ahead.my_leave(start, end)) else []
    busy += [f"{n} 님({' · '.join(what)})" for n, what in held.items() if what]
    stood = [n for n in asked.values() if any(e.get("calendar") == n for e in here)]
    out = [f"그때 일정이나 휴가가 있는 분 — {' · '.join(busy)}"] if busy else []
    out += [f"{' · '.join(stood)} 님의 일정에는 이 회의가 이미 서 있습니다"] if stood else []
    out += [f"참석하실 분들의 일정은 못 봤습니다({stopped})"] if stopped else looked([n for n in seen if not held[n] and n not in stood], unseen, lost)
    out += ["결재에 선 휴가는 읽지 못했습니다"] if ahead.away_why else [] if leaves else ["내가 승인한 휴가에는 걸리는 분이 없습니다"]
    warn = (f"경고: 회의 「{t.cells.title}」 — 그때 일정이나 휴가가 있는 분이 있다({' · '.join(busy)}). 못 오시게 하는 것이면 모두 되는 때를 찾아 그 줄을 고친 글로 이 명령을 한 번 더 부른다. "
            "그런 때가 없거나 자리를 안 막는 표시면 그대로 둔다")
    return ". ".join(out), [warn] if busy else []


def looked(free: list[str], unseen: list[str], lost: list[str]) -> list[str]:
    """일정함에서 본 것 — 그때 아무것도 없는 분 · 못 본 분."""
    out = [f"{' · '.join(free)} 님은 그때 비어 있습니다"] if free else []
    out += [f"{' · '.join(unseen)} 님은 일정이 공유되지 않아 못 봤습니다"] if unseen else []
    return out + ([f"{' · '.join(lost)} 님은 회사 주소록에서 한 분으로 못 가려 일정을 못 봤습니다"] if lost else [])


def overlaps(e: dict, start: dt.datetime, end: dt.datetime) -> bool:
    """일정 하나가 그때와 겹치나 — 하루 종일 일정은 그날 내내 겹친다."""
    return str(e.get("start") or "") < f"{end:%Y-%m-%d %H:%M}" and str(e.get("end") or "") > f"{start:%Y-%m-%d %H:%M}"
