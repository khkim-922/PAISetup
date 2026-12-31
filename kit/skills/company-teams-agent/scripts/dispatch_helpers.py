"""방에 보낸 대화가 긴 일을 뒤에 맡기게 한다 — 맡을 대화를 세우거나 하던 대화에 잇고, 지금 무엇을 하나를 대고, 그 방의 파견과 함께 거둔다.

부르는 꼴::

    handed(boss, once, by, name, job)        # ``boss`` 는 맡기는 파견의 id, ``once`` 는 그 차례에 「이번만」 열린 칸, ``by`` 는 누구의 말로 맡기나. 못 맡겼으면 맡긴 쪽에 까닭을 건넨다
    stopped(boss, name)                      # 맡긴 일 하나를 멈추고 거둔다
    text = standing(boss)                    # 맡긴 일마다 무엇을 맡겼고 지금 무엇을 하나 — 없으면 ""
    follow(sheet)                            # 그 방의 파견서를 고친 뒤 — 맡은 대화들도 같은 조건으로. 파견서를 쥔(``B.writing``) 채 부른다
    dismissed(boss)                          # 맡은 대화를 다 거두고 멈추기를 기다린다
    now(sheet, state) · facts(sheet)         # 그 파견이 지금 무엇을 언제부터 하나 · 맡긴 일까지

맡은 대화의 파견서는 맡긴 파견서의 사본이다(``like``) — 권한이 방에 연 것보다 넓어지는 길이 없다. 일하는 폴더도 함께 쓴다(``dispatch_place``).
"""

from __future__ import annotations

import re
import time
from dataclasses import replace

import dispatch_book as B
import dispatch_note as N
import teams_rooms as R
from dispatch_sheet import BACK, PROGRAM, SEP, UNSEEN, WORKING, Sheet, differs, shown

MOST = 2                      # 한 방이 한꺼번에 돌리는 일의 끝 — 다 켠 사람의 사용량으로 나간다
STOP_S = 20                   # 도는 차례가 끊기기를 기다리는 끝
UNNAMED = "일"
FULL = "「{name}」은 못 맡겼다 — 맡긴 일이 이미 {n}개 돌고 있다. 방에는 하나가 끝나면 시작한다고 알리고, 끝났다는 말이 오면 다시 맡긴다. 못 맡긴 일: {job}"
WORKS, STARTS, ASKED, IDLE = "일하는 중 — {began}부터{step}", "받은 일을 곧 시작한다", "여쭌 것의 답을 기다린다", "일 없음 — {last}"
STEP, SINCE, NEVER = ". 지금은 {what}({since}부터)", "{at}부터", "아직 한 일이 없다"


def most(boss: Sheet) -> int:
    """제 워크트리에서 일하는 방은 하나다 — 한 폴더를 둘이 고치면 서로의 고침을 덮는다."""
    return 1 if boss.tree else MOST


def like(boss: Sheet, id: str, name: str) -> Sheet:
    return replace(boss, id=id, name=name, boss=boss.id, log=())


def _named(boss: Sheet, name: str) -> str:
    """폴더의 이름이 될 한 낱말 — 맡긴 파견과 같으면 방에서 누구의 글인지 안 갈린다."""
    name = re.sub(r"\W", "", name)[:18] or UNNAMED
    return name if name != boss.name else f"{name}{UNNAMED}"


def _busy(sheet: Sheet) -> bool:
    state = B.State.of(sheet.id)
    return state.running or state.waits


def handed(boss: str, once: dict[str, list[str]], by: str, name: str, job: str) -> None:
    with B.writing():
        over = B.one(boss)
        if over.state != WORKING:                # 그 사이 거뒀거나 쉬게 하셨다
            return
        name, mine = _named(over, name), B.helpers_of(boss)
        one = next((x for x in mine if x.name == name), None)
        busy = [x for x in mine if _busy(x)]
        if one not in busy and len(busy) >= most(over):
            return B.told_to(boss, FULL.format(name=name, n=len(busy), job=job), by)
        if one is None:
            idle = sorted((x for x in mine if x not in busy), key=lambda x: B.State.of(x.id).last)
            for x in idle[:max(0, len(mine) - most(over) + 1)]:
                B.write(replace(x, state=BACK), PROGRAM, "새 일에 자리를 냈다")
        sheet = like(over, one.id if one else B.fresh(name), name)
        with B.edit(sheet.id) as state:
            state.since = state.since or int(time.time() * 1000)
            state.told.append({"text": job, "by": by, "wakes": True})
            state.jobs = [*state.jobs, N.brief(job)][-N.JOBS_KEPT:]
            state.once = dict(once)              # 「이번만」 연 것은 이 일을 마치면 여기서도 거둔다
            state.changed |= _moved(one, sheet) if one else {}
        B.write(replace(sheet, log=one.log if one else ()), PROGRAM, f"「{over.name}」이 맡겼다: {N.brief(job)}")


def _moved(was: Sheet, now: Sheet) -> dict[str, str]:
    cells = shown(now)
    return {cell: cells[cell] for cell in differs(was, now) if cell not in UNSEEN}


def stopped(boss: str, name: str) -> None:
    with B.writing():
        for x in B.helpers_of(boss):
            if x.name == _named(B.one(boss), name):
                B.write(replace(x, state=BACK), PROGRAM, "멈추라고 했다")


def follow(sheet: Sheet) -> None:
    for x in B.helpers_of(sheet.id):
        now = replace(like(sheet, x.id, x.name), log=x.log)
        if now != x:
            N.hand(x.id, changed=_moved(x, now))
            B.write(now, PROGRAM, f"「{sheet.name}」을 따라 고쳤다")


def dismissed(boss: str) -> None:
    """거뒀다고 적으면 지켜보는 손이 도는 차례를 끊는다 — 함께 쓰던 폴더를 걷기 전에 끊기기를 기다린다."""
    with B.writing():
        mine = B.helpers_of(boss)
        for x in mine:
            B.write(replace(x, state=BACK), PROGRAM, "그 방의 파견과 함께 거뒀다")
    end = time.monotonic() + STOP_S
    while any(B.State.of(x.id).running for x in mine) and time.monotonic() < end:
        time.sleep(0.2)


def standing(boss: str) -> str:
    return "\n".join(f"- 「{x.name}」 " + SEP.join(f"{k}: {v}" for k, v in facts(x).items()) for x in B.helpers_of(boss))


def now(sheet: Sheet, state: B.State) -> str:
    if sheet.state != WORKING:
        return sheet.state
    if state.running:
        step = STEP.format(what=state.step["what"], since=_at(state.step["since"])) if state.step else ""
        return WORKS.format(began=_at(state.began), step=step)
    if state.waits or N.waiting(sheet.id):
        return STARTS
    return ASKED if state.asks else IDLE.format(last=SINCE.format(at=_at(state.last)) if state.last else NEVER)


def _at(seconds: float) -> str:
    return R.stamp(seconds * 1000)


def facts(sheet: Sheet) -> dict[str, str]:
    state = B.State.of(sheet.id)
    jobs = [*state.jobs, *map(N.brief, N.waiting(sheet.id))]
    return {**({"맡긴 일": " / ".join(jobs)} if jobs else {}), "지금": now(sheet, state)}
