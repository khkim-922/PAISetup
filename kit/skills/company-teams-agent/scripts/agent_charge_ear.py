"""맡은 일과 전용 에이전트를 귀(``agent_owner_ear``)가 볼 꼴로 내고, 켠 사람이 물으신 「어떻게 됐어」에 장부와 방의 글로 답을 짓는다. 아무것도 바꾸지 않는다.

부르는 꼴::

    of_charge(charge, hear) · of_clerk(clerk, hear)      # 걸려 있는 일 하나(``agent_owner_ear.Open``)
    progress(charge)                      # 어디까지 됐나 — AI 에 묻지 않는다
    spoke(charge)                         # 챙기기 시작한 뒤 상대가 방에 마지막으로 쓴 글 — 없으면 None
    calls(m, charges)                     # 상대가 이 에이전트를 부른 글인가 — 챙기는 쪽이 답하니 가벼운 답은 안 한다
"""

from __future__ import annotations

from collections.abc import Callable

import agent_charge_book as K
import agent_charge_room as L
import agent_charge_words as W
import agent_marks as M
import agent_settings as S
import teams_cache as T
from agent_charge_book import Charge
from agent_charge_speaker import whom
from agent_clerk_book import Clerk
from agent_owner_ear import Open, Order, since
from agent_work_floor import posted_in
from agent_work_words import short, when


def of_charge(charge: Charge, hear: Callable[[Order], None]) -> Open:
    quiet = charge.over or bool(charge.bot) and not charge.asked      # 전용 에이전트의 건은 여쭌 것이 있을 때만 켠 사람의 일이다
    return Open(charge.id, W.NAME.format(who=whom(charge), job=charge.sheet["job"]), _state(charge), hear, charge.conv, charge.asked, told=tuple(charge.told), over=quiet, rests=_rests(charge), reads=charge.live and bool(charge.began) and not charge.bot, here_only=True, bot=charge.bot, since=since(charge.at, charge.told))


def of_clerk(clerk: Clerk, hear: Callable[[Order], None]) -> Open:
    return Open(clerk.id, W.NAME_CLERK.format(alias=clerk.name, job=clerk.sheet["job"]), W.AT_REST if clerk.rests else W.IN_PRACTICE if clerk.sheet["practice"] else W.AT_DESK, hear, here_only=True, names=tuple(clerk.names))


def _state(charge: Charge) -> str:
    if charge.over:
        return W.IS_DONE
    if not charge.live:
        return W.WAITS_LEAVE
    if not charge.began:
        return W.WAITS_SEND.format(at=f"{W.at(charge.sheet['send'])}에" if charge.sheet["send"] else "곧")
    last = spoke(charge)
    went = W.IN_PRACTICE + ". " if charge.sheet["practice"] else W.WENT.format(at=when(charge.began / 1000), last=W.SPOKE.format(at=when(last.at / 1000)) if last else W.NOT_SPOKE)
    return went + (W.WAITS_WORD if charge.asked else W.AT_WORK if charge.doing else W.IS_CLOSING if _rests(charge) else W.IS_TALKING)


def _rests(charge: Charge) -> bool:
    return charge.state in (K.CLOSING, K.WAITING) and not (charge.asked or charge.bot)


def spoke(charge: Charge) -> T.Message | None:
    said = [m for m in posted_in(charge.conv).values() if not m.mine and m.at >= charge.began and L.is_theirs(m, charge) and not M.any_bot(m.own)]
    return max(said, key=lambda m: m.at, default=None)


def progress(charge: Charge) -> str:
    if charge.over:
        return W.IS_OVER
    if not charge.live:
        return W.NOT_SENT_YET.format(who=charge.who)
    if not charge.began:
        return W.GOES_AT.format(who=charge.who, at=W.at(charge.sheet["send"])) if charge.sheet["send"] else W.GOES_SOON.format(who=charge.who)
    last = spoke(charge)
    return " ".join([W.IN_PRACTICE_SO if charge.sheet["practice"] else W.SENT_AT.format(who=whom(charge), at=when(charge.began / 1000), how=W.BY_BOT if charge.link else ""),
                     W.LAST_WORD.format(at=when(last.at / 1000), words=short(last.words)) if last else W.NO_WORD, *([W.I_WAIT] if charge.asked else []), *([W.DESK_WORKS] if charge.doing else []), *([W.IS_DONE_SO] if _rests(charge) else [])])


def calls(m: T.Message, charges: list[Charge]) -> bool:
    names = S.names_of(m.conv, S.alias_of(m.conv))
    return any(x.live and not x.bot and x.conv == m.conv and not x.sheet["practice"] and L.calls(m, x, names) for x in charges)
