"""그 방에 지금 있는 사람과 에이전트를 댄다 — 내 파견은 파견서로, 사람과 남의 에이전트는 Microsoft Graph 의 참가자와 「방에 깔린 앱」으로 안다.

부르는 꼴::

    here = look(sheet)              # Here — 서버에 한 번 묻는다(몇 초). 아직 안 받은 허락이면 창을 띄운다. ``asks=False`` 면 받은 허락으로만 본다
    here.rows · here.names          # 지휘소의 대화가 읽을 줄 · 켠 사람에게 여쭙는 글에 설 이름
    here.clash                      # 부르지 않은 말에도 답할 만한 이가 있나 — 내 파견은 「듣는 말」 로, 남의 것은 사람이 직접 올린 앱인가로 가른다
    here.unseen                     # 남의 것을 못 봤으면 그 까닭과 푸는 법 — 봤으면 ""
    here.asked                      # 묻기 시작한 때(초) — 그 뒤에 드나든 이는 이 답에 없을 수 있다
    here.people                     # 켠 사람을 뺀 사람 — 회사 계정 → 온 이름. 못 봤으면 None
    here.mails                      # 그분들의 회사 계정 → 메일 주소 — 회사 주소록과 잇는 열쇠다
    here.homes                      # 그분들의 회사 계정 → 소속. 조직 줄이 있을 때만 ``dispatch_roster`` 가 채운다

봇이 든 앱만 센다. 등록한 내 에이전트는 이 방의 파견서가 말하므로 앱 목록에서는 뺀다.
"""

from __future__ import annotations

import time
from typing import NamedTuple

import dispatch_book as B
import teams_files as F
import teams_graph as G
from dispatch_sheet import BACK, HEARS_ALL, LISTENS, Sheet, shown
from teams_bot import BOOK
from teams_folder import load

DOES = "하는 일"
OURS = "- 내 파견 「{name}」({state}) — {does} · {listens_label}: {listens}"
THEIRS = "- 방의 앱 「{name}」({way}) — {does}"
OWN_MADE = "sideloaded"                 # 동료의 에이전트도 이렇게 들어온다
WAYS = {OWN_MADE: "사람이 직접 올린 앱", "organization": "회사 앱", "store": "스토어 앱"}
ROOM_APPS, ROOM_PEOPLE = "room-apps", "files"      # 쓸 권한의 묶음(``teams_graph.ABILITIES``)
OUTSIDE, GUESTS = "outside", "회사 밖 분 {n}명"      # 회사 밖 분은 계정을 못 봐 수만 센다
APPS = "installedApps?$expand=teamsApp,teamsAppDefinition($expand=bot)"
NOT_SEEN = {"broken": "묻기 전에 멈췄다", "unknown": "답을 못 받았다"}


class Here(NamedTuple):
    rows: list[str]
    names: list[str]
    clash: bool
    unseen: str
    people: dict[str, str] | None = None
    asked: float = 0.0
    mails: dict[str, str] = {}
    homes: dict[str, str] = {}


def look(sheet: Sheet, asks: bool = True) -> Here:
    ours = [x for x in B.every() if x.conv == sheet.conv and x.id != sheet.id and x.state != BACK and not x.boss]
    asked = time.time()
    apps, unseen, who = _there(sheet.conv, asks) if sheet.conv else ([], "", None)
    people, mails = who or (None, {})
    rows = [OURS.format(name=x.name, state=x.state, does=shown(x)[DOES], listens_label=LISTENS, listens=shown(x)[LISTENS]) for x in ours]
    rows += [THEIRS.format(name=_name(x), way=WAYS.get(_way(x), _way(x)), does=x["teamsAppDefinition"].get("shortdescription") or "설명 없음") for x in apps]
    clash = any(x.listens in HEARS_ALL for x in ours) or any(_way(x) == OWN_MADE for x in apps)
    return Here(rows, list(dict.fromkeys([*(x.name for x in ours), *map(_name, apps)])), clash, unseen, people, asked, mails)


def _there(conv: str, asks: bool) -> tuple[list[dict], str, tuple[dict[str, str], dict[str, str]] | None]:
    """(그 방에 깔린 남의 봇, 그것을 못 봤으면 까닭, 사람의 이름과 메일). 한쪽 허락을 못 받아도 다른 쪽은 본다."""
    for x in (ROOM_APPS, ROOM_PEOPLE) if asks else ():      # 한 창에 함께 청하면 하나가 막힐 때 다른 것도 막힌 것으로 적힌다
        if G.unasked(x):
            G.login(x, asked=False)
    lacks = {x: got for x in (ROOM_APPS, ROOM_PEOPLE) if (got := G.unasked(x))}
    if len(lacks) == 2:
        return [], lacks[ROOM_APPS].say(NOT_SEEN), None
    with G.Line("send", *(x for x in (ROOM_APPS, ROOM_PEOPLE) if x not in lacks)) as line:
        return *(([], lacks[ROOM_APPS].say(NOT_SEEN)) if ROOM_APPS in lacks else _apps(line, conv)), None if ROOM_PEOPLE in lacks else _people(line, conv)


def _people(line: G.Line, conv: str) -> tuple[dict[str, str], dict[str, str]] | None:
    got, who = F.members(line, conv)
    if got.state != "sent":
        return None
    return {**({OUTSIDE: GUESTS.format(n=who.outside)} if who.outside else {}), **dict(zip(who.ids, who.names))}, dict(zip(who.ids, who.mails))      # 줄여 보이는 표에서 회사 밖 분이 먼저 선다


def _apps(line: G.Line, conv: str) -> tuple[list[dict], str]:
    """(그 방에 깔린 남의 봇, 못 봤으면 까닭)."""
    got = line.ask("GET", f"{G.room_path(conv)}/{APPS}")
    if got.state != "sent":
        return [], got.say(NOT_SEEN)
    mine = _my_apps()
    return [x for x in got.body.get("value", []) if (bot := (x.get("teamsAppDefinition") or {}).get("bot")) and mine.isdisjoint({bot.get("id"), _app(x).get("id"), _app(x).get("externalId")})], ""


def _my_apps() -> set[str]:
    """등록한 내 에이전트들의 앱 번호와 봇 번호."""
    books = [load(at.relative_to(G.home()).as_posix(), {}) for at in (G.home() / BOOK, *G.home().glob(f"clerks/*/{BOOK}"))]
    return {book[key] for book in books for key in ("clientId", "teamsAppId") if book.get(key)}


def _app(x: dict) -> dict:
    return x.get("teamsApp") or {}


def _name(x: dict) -> str:
    return x["teamsAppDefinition"].get("displayName") or _app(x).get("displayName") or "이름 모름"


def _way(x: dict) -> str:
    return _app(x).get("distributionMethod") or "들인 길 모름"
