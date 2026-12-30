"""Teams 채팅 목록의 「즐겨찾기」 구역(없으면 「내 에이전트」 구역) — 에이전트와 켠 사람의 1:1 방을 거기 넣고 뺀다. Microsoft Graph 의 구역 API(beta)만 부른다.

부르는 꼴::

    put(bot)                  # 등록한 끝에 — ``{"pinned": 구역 이름 | "", "next": 사람에게 할 말}``. 한 번 넣은 방은 그 뒤 사람이 옮기거나 뺀 대로 두고 {} 를 낸다. 허락 창은 안 띄운다
    put(bot, asked=True)      # 사람이 시켰을 때 — 허락이 없으면 그 창을 띄우고, 뺐던 방도 다시 넣는다
    out(app)                  # 등록을 걷을 때 — 그 앱 번호의 에이전트와의 방을 빼고, 지은 구역에 그 방뿐이었으면 구역도 지운다(즐겨찾기는 안 지운다). 못 빼도 걷기를 막지 않는다
"""

from __future__ import annotations

import agent_home as H
import agent_settings as S
import teams_bot as C
import teams_graph as G
from teams_rooms import ONE_TO_ONE

FAVORITES = "Favorites"       # Teams 의 「즐겨찾기」 — 사람이 만든 구역(userDefined)으로 서고 id 가 「~Favorites」로 끝난다
NAME = "내 에이전트"           # 즐겨찾기가 없을 때만 짓는 구역
BOOK = "section.json"         # id(즐겨찾기가 없어 만든 구역 — 사람이 이름을 바꿔도 그 구역에 넣는다) · rooms(넣은 적이 있는 방)
NOT_PUT = {"unknown": "답을 못 받아 됐는지 모른다", "broken": "넣기 전에 멈췄다"}
BAR = "맨 왼쪽 앱 막대에도 두시려면 그 막대의 「…」(앱 더 보기)에서 에이전트를 우클릭해 「고정」을 누르시면 된다고 알린다"
BY_HAND = "Teams 채팅 목록에서 에이전트와의 채팅을 우클릭해 고정하실 수 있다고 알린다"


def _none(next_step: str) -> dict:
    return {"pinned": "", "next": f"{next_step}. {BAR}"}


def _at(owner: str) -> str:
    return f"beta/users/{owner}/teamwork/sections"


def _sections(line: G.Line, owner: str) -> tuple[G.Outcome, list[dict]]:
    """사람이 만든 구역들 — Teams 가 든 구역은 담긴 방을 내지 않고 고칠 수도 없다."""
    got = line.ask("GET", f"{_at(owner)}?$expand=items")
    return got, [s for s in got.body.get("value", []) if s.get("sectionType") == "userDefined"]


def _with(sections: list[dict], conv: str) -> dict:
    return next((s for s in sections if any(x["id"] == conv for x in s.get("items", []))), {})


def _placed(line: G.Line, owner: str, conv: str, book: dict) -> tuple[G.Outcome, dict]:
    """(마지막 답, 그 방이 든 구역) — 사람이 이미 제 구역에 넣어 두었으면 그대로 둔다."""
    got, sections = _sections(line, owner)
    if got.state != "sent":
        return got, {}
    if there := _with(sections, conv):
        return got, there
    ours = (next((s for s in sections if s["id"].endswith("~" + FAVORITES) or s["displayName"] == FAVORITES), None)
            or next((s for s in sections if s["id"] == book.get("id")), None) or next((s for s in sections if s["displayName"] == NAME), None))
    if not ours:
        got = line.ask("POST", _at(owner), {"displayName": NAME})
        if got.state != "sent":
            return got, {}
        ours = got.body
    if ours["displayName"] != FAVORITES:
        S.save(BOOK, {**book, "id": ours["id"]})
    return line.ask("POST", f"{_at(owner)}/{ours['id']}/items", {"id": conv}), ours


def put(bot: str, asked: bool = False) -> dict:
    got = H.chat(bot)
    if got.state != "there":
        return _none(f"에이전트와의 1:1 채팅이 아직 안 열려 채팅 목록의 구역에 못 넣었다고 까닭과 함께 전한다: {got.why or got.state}. 답의 link 를 눌러 Teams 에서 에이전트를 여시고 한마디 적으시면 "
                     "채팅이 열린다. 그 뒤 face --pin 을 부른다")
    conv = got.body["id"]
    owner = next(x for x in ONE_TO_ONE.fullmatch(conv).groups() if x != C.app_of(bot).lower())
    book = S.load(BOOK, {})
    if conv in book.get("rooms", []) and not asked:
        return {}
    stop = G.unasked("sections")
    if stop and asked:
        got = G.login("sections")
        stop = got if got.state != "ok" else None
    elif stop and not stop.why:
        return _none("에이전트와의 채팅을 채팅 목록의 구역에 넣으려면 회사 계정의 허락이 한 번 든다 — 창이 뜬다고 알리고 바로 face --pin 을 부른다")
    if not stop:
        with G.Line("send", "sections") as line:
            got, section = _placed(line, owner, conv, book)
        if got.state == "sent":
            book = S.load(BOOK, {})
            S.save(BOOK, {**book, "rooms": list(dict.fromkeys([*book.get("rooms", []), conv]))})
            shown = "즐겨찾기" if section["displayName"] == FAVORITES else section["displayName"]
            return {"pinned": shown, "next": f"에이전트와의 채팅이 Teams 채팅 목록의 「{shown}」 구역에 있다고 알린다 — 화면에는 조금 뒤에 선다. {BAR}"}
        stop = got
    S.note(f"section {stop.state} {stop.why}")
    return _none(f"채팅 목록의 구역에 못 넣은 까닭을 전한다: {stop.say(NOT_PUT)}. {BY_HAND}")


def out(app: str) -> None:
    book = S.load(BOOK, {})
    conv = next((c for c in book.get("rooms", []) if app and app in ONE_TO_ONE.fullmatch(c).groups()), "")
    if not conv or G.unasked("sections"):
        return
    owner = next(x for x in ONE_TO_ONE.fullmatch(conv).groups() if x != app)
    with G.Line("send", "sections") as line:
        got, sections = _sections(line, owner)
        if there := _with(sections, conv):
            alone = there["id"] == book.get("id") and there["displayName"] != FAVORITES and len(there["items"]) == 1
            got = line.ask("DELETE", f"{_at(owner)}/{there['id']}" + ("" if alone else f"/items/{conv}"))
    S.note(f"section out {got.state} {got.why}")
    S.save(BOOK, {**book, "rooms": [c for c in book["rooms"] if c != conv]})
