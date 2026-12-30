"""등록한 에이전트를 웹 Teams 에서 방에 붙이고, 떼고, 깐 앱을 지운다 — 방을 고르는 창의 낱말을 캐시의 방에서 짓고 ``agent_face_web.js`` 를 한 판 돌린다.

부르는 꼴::

    got = attach(zip, name, convs)   # Done(done=[된 방], failed={방: 안 누른 까닭}, unsure={방: 까닭}, unopened) — 누른 방은 다 unsure 다. 됐나는 부르는 쪽이 서버에 묻는다.
                                     # unopened 는 웹 Teams 화면이 안 열려 아무것도 안 누른 판이다(Edge 가 안 답했거나 방 목록이 안 섰거나 다른 판이 쥐고 있었다) — 다시 해도 겹치지 않는다
    got = detach(name, convs)        # 같은 꼴
    why = shut(conv)                 # 붙일 수 없는 방이면 그 까닭 — 붙일 만하거나 캐시에 아직 없는 방이면 ""
    got = uninstall(name)            # 같은 꼴 — 방 자리에 앱 이름이 들고, 지운 것을 화면에서 봤으면 done 이다

붙일 수 없는 방(나에게 채팅 · 사람을 모르는 방 · 캐시에 없는 방)은 Edge 를 띄우기 전에 failed 에 든다.
"""

from __future__ import annotations

import pathlib
from typing import NamedTuple

import agent_settings as S
import teams_cache as T
import teams_rooms as R
import teams_web as W
from teams_shelf import shelf

SCRIPT = pathlib.Path(__file__).resolve().parent / "agent_face_web.js"
START_S, ROOM_S, CLOSE_S = 90, 240, 30          # 화면이 서기까지 · 방 하나(다시 싣기와 올리기) · Edge 를 닫는 틈
NOT_OPENED = "웹 Teams 화면을 열지 못했다"
NO_NODE = "이 PC 에 Node 가 없다"
CUT = "웹 Teams 를 다루다 멈췄다 — Teams 에서 그 방의 참여자를 본다"
NOT_HERE = {
    "untitled": "방에 이름이 없고 누가 있는지도 이 PC 의 Teams 가 몰라 가려낼 수 없다 — Teams 에서 방 이름을 지어 주시면 붙입니다",
    "self": "나에게 채팅에는 에이전트를 붙일 수 없다",
}


class Done(NamedTuple):
    done: list[str]
    failed: dict[str, str]
    unsure: dict[str, str]
    unopened: bool = False


def _picked(room: T.Room) -> dict | str:
    """방을 고르는 창의 검색말 · 고를 줄의 글 — 못 고르는 방이면 그 까닭."""
    kind = R.kind_of(room.conv, "")
    if kind == "1:1":
        whole = " ".join(room.members[0].split()) if room.members else ""
        return {"search": whole.split("(")[0].strip(), "row": whole, "person": True} if whole else NOT_HERE["untitled"]
    topic = " ".join(room.topic.split())
    if topic:
        return {"search": topic, "row": topic}
    me = {m.sender for m in shelf.read().messages if m.mine}
    crowd = [" ".join(name.split()) for name in room.members if name and name not in me]
    return {"search": crowd[0].split("(")[0].strip(), "row": " · ".join(crowd), "crowd": crowd} if len(crowd) > 1 else NOT_HERE["untitled"]


def shut(conv: str) -> str:
    room = shelf.read().rooms.get(conv)
    got = NOT_HERE["self"] if conv == R.SELF_CHAT else _picked(room) if room else ""
    return got if isinstance(got, str) else ""


def _rooms(convs: list[str], how) -> tuple[list[dict], dict[str, str]]:
    """일에 실을 방들과 실을 수 없는 방의 까닭."""
    if not convs:
        return [], {}
    rooms = shelf.read().rooms
    jobs, failed = [], {}
    for conv in convs:
        room = rooms.get(conv)
        got = NOT_HERE["self"] if conv == R.SELF_CHAT else how(room) if room else R.NO_ROOM.format(room=conv)
        if isinstance(got, str):
            failed[conv] = got
        else:
            jobs.append({"conv": conv, **got})
    return jobs, failed


def _ran(job: dict, rows: int, key: str, failed: dict[str, str], asked: list[str]) -> Done:
    work = START_S + ROOM_S * max(1, rows)
    got = W.run(SCRIPT, {**job, "seconds": work}, work + CLOSE_S)
    if got is None:
        return Done([], {**failed, **dict.fromkeys(asked, NO_NODE)}, {})
    said, left = got
    done, unsure = [], {}
    for row in (x for x in said if key in x):
        if row.get("marks"):
            S.note(f"face web {row['marks']}")
        if row["done"] is True:
            done.append(row[key])
        elif row["done"] is False:
            failed[row[key]] = row["why"] + left
        else:
            unsure[row[key]] = row["why"] + left
    end = next((x["why"] for x in said if x.get("end")), None)
    unopened = not any("open" in x for x in said) or any(x.get("unopened") for x in said)
    silent = failed if unopened else unsure      # 화면이 열린 뒤에 낸 줄이 없는 방은 누르다 끊겼을 수 있다
    for k in asked:
        if k not in done and k not in failed and k not in unsure:
            silent[k] = (end or (NOT_OPENED if unopened else CUT)) + left
    return Done(done, failed, unsure, unopened)


def attach(zip_path: pathlib.Path, name: str, convs: list[str]) -> Done:
    jobs, failed = _rooms(convs, _picked)
    if not jobs:
        return Done([], failed, {})
    return _ran({"do": "attach", "zip": str(zip_path), "name": name, "rooms": jobs}, len(jobs), "room", failed, [j["conv"] for j in jobs])


def detach(name: str, convs: list[str]) -> Done:
    jobs, failed = _rooms(convs, lambda room: {"names": sorted(R.title_names(room))} if R.title_names(room) else NOT_HERE["untitled"])
    if not jobs:
        return Done([], failed, {})
    return _ran({"do": "detach", "name": name, "rooms": jobs}, len(jobs), "room", failed, [j["conv"] for j in jobs])


def uninstall(name: str) -> Done:
    return _ran({"do": "uninstall", "name": name}, 1, "app", {}, [name])
