"""전에 쓰던 방 설정 · 만든 에이전트 · 맡긴 일을 파견서로 한 번 옮긴다.

부르는 꼴::

    carried()     # 지휘소를 세운(``dispatch_hub``) 뒤에 부른다 — 이미 옮겼으면 아무것도 안 한다

옛 장부는 읽기만 한다. 옮긴 표시(``DONE``)가 서면 다시 안 읽는다 — 거둔 파견이 되살아나지 않는다.
"""

from __future__ import annotations

import time
from dataclasses import replace

import agent_settings as S
import dispatch_app as W
import dispatch_book as B
import teams_rooms as R
from dispatch_sheet import APPS, CALLED, DESK, EVERYONE, HEAVY, ISSUES, LIGHT, MINGLES, NONE, OWNER, PROGRAM, RESTS, WEB, WORKING, Sheet, weighed
from launch_options import only
from skill_kinds import table

DONE = f"{B.HOME}/carried.json"
WHY, TWIN = "쓰던 설정에서 옮겼다", " — 같은 방에 같은 이름의 맡긴 일이 있어 쉰다"
ANSWERS, CALLED_IN = "방 사람의 물음에 답한다", "켠 사람이 이 방에서 시키는 일을 한다"
NO_ROOM = "아직 없음"
OPEN_TO_ALL = ("규정", "사람 찾기")      # 다른 분의 말을 듣던 방에 넣는 일의 성격 — 회사 사람이면 누구나 보는 것
TALKED = "전에 켠 사람과 이 일로 오간 말:\n{notes}"
Moved = tuple[Sheet, dict]      # 새 파견서와, 그 장부(``dispatch_book.State``)에 옮겨 적을 칸
CLERKS, CHARGES, WORK = "clerks.json", "charges.json", "work.json"      # 만든 에이전트 · 맡긴 일 · 방에서 하던 대화
AS_WAS = "-"                                                             # 그 대화가 고른 모델 그대로라는 옛 표
LIVE, OVER = {"on", "closing", "waiting"}, {"done", "refused", "stopped", "expired"}      # 맡긴 일이 도는 중 · 끝남
APP_OF = {tool.NAME: label for label, kind in APPS.items() for tool in W.TOOLS.values() if tool.KIND == kind}


def carried() -> None:
    with B.writing():
        if S.load(DONE, {}):
            return
        _hub()
        since = B.heard_from()
        stands: set[tuple[str, str]] = set()
        for sheet, given in (*_clerks(), *_charges(), *_rooms()):
            twin = (sheet.name, sheet.conv) in stands      # 한 방에 같은 이름이 둘이면 부를 때 함께 답한다 — 맡긴 일이 서고, 켠 사람이 그 방에서 하던 대화는 쉰다
            made = B.write(replace(sheet, id=B.fresh(sheet.name), state=RESTS if twin else sheet.state), PROGRAM, f"{WHY}{TWIN if twin else ''}")
            stands |= {(sheet.name, sheet.conv)} if made.state == WORKING else set()
            _kept(made.id, {"since": since, **given})
        S.save(DONE, {"at": time.time()})


def _hub() -> None:
    """켠 사람과의 1:1 채팅에서 하던 대화를 지휘소가 잇는다."""
    row = S.load(WORK, {}).get(R.SELF_CHAT)
    if held := _session(row):
        sheet = B.write(_as_worked(B.one(B.HUB), row), PROGRAM, WHY)
        _kept(B.HUB, {**held, "model": sheet.model, "effort": sheet.effort})


def _kept(id: str, given: dict) -> None:
    with B.edit(id) as state:
        for name, value in given.items():
            setattr(state, name, value)


def _session(row: dict | None) -> dict[str, str]:
    """이을 대화의 번호와 앱 — 끝냈거나 아직 안 연 대화면 빈 것."""
    return {"session": row["session"], "app": row["tool"]} if row and row.get("opened") and not row.get("over") and row.get("tool") in APP_OF else {}


def _as_worked(sheet: Sheet, row: dict) -> Sheet:
    """하던 대화를 그 앱 · 모델 · 폴더로 잇는다."""
    if not _session(row):
        return sheet
    return replace(sheet, app=APP_OF[row["tool"]], model="" if row.get("model") == AS_WAS else row.get("model", ""), effort=row.get("effort", ""),
                   place=row.get("folder", "").replace("\\", "/") or DESK)


def _ruled(role: str, rule: str) -> str:
    return "\n".join(filter(None, (role, f"이 방에서 늘 지킬 것: {rule}" if rule else "")))


def _rooms() -> list[Moved]:
    """따로 맞춘 것도 하던 대화도 없는 방은 안 세운다 — 켠 사람이 1:1 채팅에서 보내라고 하면 그때 선다."""
    cfg, work, got = S.config(), S.load(WORK, {}), []
    rules = cfg.get("rules", {})
    for conv in dict.fromkeys([*cfg.get("rooms", {}), *rules, *work]):
        room, row = S.room_of(cfg, conv), work.get(conv)
        if room is None or conv == R.SELF_CHAT:
            continue
        sheet = Sheet("", room["alias"].replace(" ", ""), S.called_room(conv), conv)
        if room.get("everyone") or room.get("free"):      # 다른 분의 말을 듣는 방에는 켠 사람의 자료를 열지 않는다
            got.append((replace(weighed(sheet, LIGHT), role=_ruled(ANSWERS, rules.get(conv, "")), skills=only(*OPEN_TO_ALL), listens=MINGLES if room.get("free") else CALLED), {}))
        elif rules.get(conv) or _session(row):
            sheet = replace(weighed(sheet, HEAVY), role=_ruled(CALLED_IN, rules.get(conv, "")), listens=OWNER)
            got.append((_as_worked(sheet, row) if row else sheet, _session(row)))
    return got


def _role(given: dict) -> str:
    rows = (("", "job"), ("나설 때: ", "when"), ("스스로 정해도 되는 것: ", "free"), ("아는 것: ", "facts"))
    return "\n".join(head + given[key] for head, key in rows if given.get(key))


def _until(given: dict) -> str:
    return " · ".join(filter(None, (given.get("goal", ""), given.get("until", ""))))


def _lent(name: str, given: dict, **more: object) -> Sheet:
    """옛 한 장의 칸(``given``)을 파견서의 칸으로 — 방 사람의 말을 듣는 일이라 켠 사람의 것은 안 연다."""
    return replace(weighed(Sheet("", name), LIGHT), role=_role(given), asks=given.get("ask", ""), skills=only(*names) if (names := [x for x in given.get("skills") or () if x in table()]) else NONE, listens=EVERYONE,
                   tools=(WEB, *([f"{ISSUES} {given['repo']}"] if given.get("repo") else ())), rehearsal=bool(given.get("practice")), **more)


def _clerks() -> list[Moved]:
    got = []
    for x in S.load(CLERKS, {}).values():
        rooms = x.get("rooms") or []
        sheet = _lent(x["name"], x["sheet"], until=x["sheet"].get("goal", ""), state=RESTS if x.get("rests", True) or not rooms else WORKING, bot=x["id"])
        got += [(replace(sheet, room=S.called_room(conv), conv=conv), {}) for conv in rooms] or [(replace(sheet, room=NO_ROOM), {})]
    return got


def _charges() -> list[Moved]:
    """허락을 아직 못 받은 일은 쉬는 채로 선다 — 켠 사람이 지휘소에서 깨운다."""
    name, got = S.alias_of(R.SELF_CHAT).replace(" ", ""), []
    for x in S.load(CHARGES, {}).values():
        if x["state"] in OVER or x.get("bot"):
            continue
        given, notes = x["sheet"], "\n".join(f"{who}: {words}" for who, words in x.get("notes") or [])
        sheet = _lent(name, given, room=x["room"], conv=x["conv"], until=_until(given), state=WORKING if x["state"] in LIVE else RESTS)
        got.append((replace(sheet, role=f"{x['who']} 님과: {sheet.role}"), {"told": [{"text": TALKED.format(notes=notes), "by": "", "wakes": False}] if notes else []}))
    return got
