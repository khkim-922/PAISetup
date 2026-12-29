"""회의를 잡는 줄의 참석자가 그때 되시나 본다 — 휴가인 분이 있으면 단추를 떼고 때를 다시 찾는 줄로 바꾸며, 다른 일정과 겹치는 분 · 비어 있는 분 · 일정이 공유되지 않았거나 주소록에서 못 가려 못 본 분을 카드에 이름으로 적는다. 일정은 읽기만 한다."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

import card_rows as R
import cli
from brief_put import put_moment
from brief_tasks import Task, task_of
from gathered import Ahead
from mail_lines import bare
from task_kinds import DO_FIELD, TALK_FIELD

Calendars = Callable[[dict[str, str], str], tuple[list[dict], list[str], list[str], list[str]]]   # (주소 → 이름, 날) → (일정들, 본 분, 공유 안 된 분, 못 가린 분)


def check(rows: list[str], ahead: Ahead, calendars: Calendars) -> list[str]:
    """회의를 잡는 줄마다 — 카드에 본 데와 걸린 것을 적는다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    said = []
    for card in reversed(R.cards(rows)):
        points: list[str] = []                      # 카드를 다 훑은 뒤에 단다 — 줄이 늘면 아직 안 본 줄의 자리가 밀린다
        for i, label, value in reversed(R.facts(rows, card)):
            t = task_of(label, value) if label == DO_FIELD else None
            if t is None or not t.cells.attend or not t.start:
                continue
            said += check_one(rows, i, t, ahead, calendars, points)
        R.add_points(rows, card, points[::-1])
    return said


def check_one(rows: list[str], i: int, t: Task, ahead: Ahead, calendars: Calendars, points: list[str]) -> list[str]:
    """회의 하나 — 휴가면 단추를 떼고, 겹치면 적고, 어디를 봤고 누구를 못 봤는지 카드에 달 말로 `points` 에 더한다."""
    asked = {p.address: p.untitled for p in t.row.persons(t.cells)}
    people = list(asked.values())
    start, end = put_moment(t.cells.start), put_moment(t.cells.end)
    off = [f"{n} 님({why})" for n in people if (why := ahead.leave_of(n, start, end))]
    if mine := ahead.my_leave(start, end):
        off.insert(0, f"본인({mine} 휴가)")
    if off:
        rows[i] = rows[i][:rows[i].index("-")] + f"- {TALK_FIELD}: {t.cells.title} — {' · '.join(off)}을 피해 모두 되는 때를 다시 찾아 잡아 줘"
        points.append(f"{when(start)}에는 잡지 않았습니다 — 그때 휴가인 분이 있습니다: {' · '.join(off)}")
        return [f"경고: 회의 「{t.cells.title}」 — 휴가인 분이 있는 때에 섰다({' · '.join(off)}) — 단추를 뗐다. 모두 되는 때를 다시 찾아 그 줄을 고친 글로 이 명령을 한 번 더 부른다"]
    try:
        events, seen, unseen, lost = calendars(asked, f"{start:%Y-%m-%d}")
    except cli.Stop as stop:
        points.append(f"참석하실 분들의 일정은 못 봤습니다({stop.line}) — 결재에 선 휴가만 봤습니다" if not ahead.away_why else "참석하실 분들의 일정과 휴가를 못 봤습니다 — 되시는지 먼저 물어보세요")
        return []
    busy = [f"{e['calendar']} 님({clock(e)} {e.get('title') or '비공개 일정'})" for e in events
            if e.get("calendar") in people and overlaps(e, start, end) and bare(str(e.get("title") or "")) != bare(t.cells.title)]
    points.append(looked(seen, unseen, lost, busy, ahead))
    return [f"경고: 회의 「{t.cells.title}」 — 그때 다른 일정이 있는 분이 있다({' · '.join(busy)}). 모두 되는 때가 있으면 그 줄을 고친 글로 이 명령을 한 번 더 부르고, 없으면 그대로 둔다"] if busy else []


def looked(seen: list[str], unseen: list[str], lost: list[str], busy: list[str], ahead: Ahead) -> str:
    """참석자의 때를 어디서 봤나 — 겹친 분 · 본 데 · 못 본 분을 한 점으로."""
    out = [f"그때 다른 일정이 있는 분 — {' · '.join(busy)}"] if busy else [f"{' · '.join(seen)} 님은 그때 비어 있습니다"] if seen else []
    out += [f"{' · '.join(unseen)} 님은 일정이 공유되지 않아 못 봤습니다"] if unseen else []
    out += [f"{' · '.join(lost)} 님은 회사 주소록에서 한 분으로 못 가려 일정을 못 봤습니다"] if lost else []
    out += ["결재에 선 휴가는 읽지 못했습니다" if ahead.away_why else "내가 승인한 휴가에는 걸리는 분이 없습니다"]
    return ". ".join(out)


def overlaps(e: dict, start: dt.datetime, end: dt.datetime) -> bool:
    """일정 하나가 그때와 겹치나 — 종일 일정은 겹친 것으로 안 본다(생일 · 기념일이 많다. 휴가는 결재에서 본다)."""
    a, b = str(e.get("start") or ""), str(e.get("end") or "")
    return not e.get("all_day") and a < f"{end:%Y-%m-%d %H:%M}" and b > f"{start:%Y-%m-%d %H:%M}"


def clock(e: dict) -> str:
    """일정의 시각 — 「14:00–15:00」."""
    return f"{str(e.get('start'))[11:16]}–{str(e.get('end'))[11:16]}"


def when(at: dt.datetime) -> str:
    """「12월 28일 14:00」."""
    return f"{at.month}월 {at.day}일 {at:%H:%M}"
