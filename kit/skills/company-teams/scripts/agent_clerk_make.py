"""전용 에이전트를 만들고 · 고치고 · 방에 세우고 · 쉬게 하고 · 지우는 명령 — ``teams_ai.py agent …`` 의 걸음. 에이전트의 한 장과 장부를 만지고, 방에는 말하지 않는다.

부르는 꼴::

    out = make(name, words)             # 한 장으로 새로 만들거나, 있는 에이전트면 그 한 장으로 고친다 — 새 에이전트는 쉬는 채로 선다
    out = stand(name, rooms)            # 그 방들에 세우고 깨운다 — 방을 안 주면 있던 방에서 깨운다. 지켜보는 손을 띄우는 것은 부르는 쪽이다
    out = rest(name, room)              # 쉬게 한다 — 방을 주면 그 방에서만 뺀다
    out = rename(name, new)
    out = drop(name, anyway)            # 등록까지 걷고 지운다
    clerk = the(name)                   # 그 이름의 에이전트 — 없으면 있는 에이전트를 대며 거절한다
    rows = shown()                      # 만든 에이전트들과 챙기는 건

못 하면 까닭을 든 ``Refused`` 다. 내는 것은 사람에게 전할 사실이고 ``next`` 가 다음 걸음이다.
"""

from __future__ import annotations

import time

import agent_charge_book as KB
import agent_charge_sheet as C
import agent_clerk_book as B
import agent_face as F
import agent_issue as I
import agent_settings as S
import agent_skills
import agent_wish as N
import teams_rooms as R
from agent_charge_words import labels

NO_SUCH = "「{name}」이라는 에이전트는 없다 — 있는 에이전트: {names}"
MINE = "「{name}」은 이미 쓰는 이름이다 — 비서나 다른 에이전트와 이름이 달라야 부르실 때 섞이지 않는다"
TAKEN = "「{name}」은 {who}의 에이전트가 이미 쓰는 이름이다 — 다른 이름을 여쭙는다"
LACKS = "한 장에 빠진 칸이 있다: {why} — 여쭤서 채운다"
NOT_SELF = "「나에게 채팅」은 비서가 여쭙고 알리는 방이라 에이전트를 세우지 않는다 — 혼자 시험하려면 혼자 있는 단체방을 하나 만드시게 한다"
MADE = "아직 어느 방에도 안 섰다. sheet 를 사람에게 그대로 보이고, 세울 방을 여쭙고, 이대로 할지 허락받은 뒤 stand 를 부른다"
CHANGED = "다음 말부터 이대로 한다. 바뀐 한 장을 사람에게 보인다"
STANDS = "이제 그 방에 오는 말을 부르지 않아도 듣는다. 말이 20 초쯤 멎으면 답한다"
PRACTICES = "연습 중이다: 방에는 아무것도 안 올리고, 하려던 말과 올리려던 이슈를 켠 사람과 비서의 1:1 채팅(없으면 「나에게 채팅」)에 보인다. 됐으면 거기서 「!{name} 실제로 해」라고 하시게 한다"
RESTING = "듣지도 말하지도 않는다. 쉬는 동안 온 말에는 깨운 뒤에도 답하지 않는다"
STAYS = "다 못 떼어 에이전트를 안 지웠다 — left 의 방은 사람이 Teams 의 그 방 참여자에서 에이전트를 뺀 뒤 다시 부른다. 남겨도 된다고 하시면 --anyway 를 붙인다"


def the(name: str) -> B.Clerk:
    clerk = B.named(name.lstrip("!@"))
    if not clerk:
        raise R.Refused(NO_SUCH.format(name=name, names=" · ".join(x.name for x in B.every()) or "없다"))
    return clerk


def _free(name: str, but: str = "") -> str:
    """새로 쓸 수 있는 이름인가 — 아니면 거절한다."""
    name = name.lstrip("!@")
    if not N.fits(name):
        raise R.Refused(N.NOT_ONE_WORD)
    cfg = S.config()
    held = [S.named(cfg), (cfg.get("all") or {}).get("alias"), *(x.get("alias") for x in cfg.get("rooms", {}).values()), *(n for x in B.every() if x.id != but for n in x.names)]
    if name in held:
        raise R.Refused(MINE.format(name=name))
    if who := S.namesake(name):
        raise R.Refused(TAKEN.format(name=name, who=who))
    return name


def make(name: str, words: str) -> dict:
    try:
        sheet = C.read_clerk(words)
        if sheet.repo:
            I.reachable(sheet.repo)
    except C.Lacking as e:
        raise R.Refused(LACKS.format(why=e)) from None
    except I.NoIssue as e:
        raise R.Refused(f"그 저장소에 이슈를 올릴 수 없다 — {e}") from None
    opens = agent_skills.readable()
    held = next((x for x in B.every() if x.name == name.lstrip("!@")), None)
    clerk = B.wrote(held.id, sheet=sheet._asdict()) if held else B.made(_free(name), sheet._asdict())
    closed = [x for x in sheet.skills if x not in opens]
    return {"ok": True, "name": clerk.name, "sheet": _shown(sheet), **({"closed": closed, "closed_why": "이 PC 의 에이전트가 열 수 없는 자료다 — 그 자료 없이 한다고 사람에게 말한다"} if closed else {}), "rooms": _rooms(clerk),
            "next": CHANGED if held else MADE}


def stand(name: str, rooms: list[str]) -> dict:
    clerk = the(name)
    convs = [S.looked_up(room)[0] for room in rooms]
    if R.SELF_CHAT in convs:
        raise R.Refused(NOT_SELF)
    if not (convs or clerk.rooms):
        raise R.Refused("세울 방이 없다 — 어느 방에 세울지 여쭙고 --room 으로 준다")
    clerk = B.wrote(clerk.id, rooms=list(dict.fromkeys([*clerk.rooms, *convs])), rests=False, since=int(time.time() * 1000))
    return {"ok": True, "name": clerk.name, "rooms": _rooms(clerk), "practice": clerk.sheet["practice"], "next": PRACTICES.format(name=clerk.name) if clerk.sheet["practice"] else STANDS}


def rest(name: str, room: str) -> dict:
    clerk = the(name)
    left = [c for c in clerk.rooms if room and c != R.room_key(room)]
    if room and len(left) == len(clerk.rooms):
        raise R.Refused(f"그 방에는 안 섰다 — 선 방: {' · '.join(_rooms(clerk)) or '없다'}")
    clerk = B.wrote(clerk.id, **({"rooms": left, "rests": not left or clerk.rests} if room else {"rests": True}))
    return {"ok": True, "name": clerk.name, "rooms": _rooms(clerk), "rests": clerk.rests, "next": RESTING if clerk.rests else "그 방에서만 뺐다. 다른 방에서는 그대로 듣는다"}


def rename(name: str, new: str) -> dict:
    clerk = the(name)
    new = _free(new, clerk.id)
    clerk = B.wrote(clerk.id, name=new, was=[x for x in clerk.names if x != new])
    return {"ok": True, "name": clerk.name, **({"next": "Teams 에 등록한 이름은 그대로다 — 바꾸려면 face --agent 로 걷고 다시 등록한다"} if F.shown(clerk.id) else {})}


def drop(name: str, anyway: bool) -> dict:
    clerk = the(name)
    B.wrote(clerk.id, rests=True)
    left = F.drop(clerk.id, anyway) if F.begun(clerk.id) else {}
    if left and not anyway:
        return {"ok": False, "error": STAYS, "name": clerk.name, "left": left}
    B.dropped(clerk.id)
    return {"ok": True, "dropped": clerk.name, **({"left": left} if left else {}), "next": "올린 이슈와 방의 글은 그대로 남는다"}


def _shown(sheet: C.Sheet) -> str:
    """사람에게 보일 한 장 — 자료를 스킬의 이름이 아니라 사람이 쓰는 말로 적는다."""
    return C.written(sheet._replace(skills=(labels(list(sheet.skills)),) if sheet.skills else ()))


def _rooms(clerk: B.Clerk) -> list[str]:
    return [S.called_room(c) for c in clerk.rooms]


def shown() -> list[dict]:
    charges = [x for x in KB.Book().all() if x.bot]
    return [{"name": x.name, "job": x.sheet["job"], "rests": x.rests, "practice": x.sheet["practice"], "rooms": _rooms(x), "face": F.shown(x.id), "cases": [_case(c) for c in charges if c.bot == x.id]} for x in B.every()]


def _case(charge: KB.Charge) -> str:
    state = "맺음" if charge.over else "답을 여쭙고 기다린다" if charge.asked else "이슈가 닫히기를 기다린다" if charge.state == KB.WAITING else "챙기는 중"
    issues = f" · 이슈 {' '.join(f'#{n}' for n in charge.issues)}" if charge.issues else ""
    return f"{charge.who} 님({charge.room}) — {state}{issues}{f' · {charge.report}' if charge.report else ''}"
