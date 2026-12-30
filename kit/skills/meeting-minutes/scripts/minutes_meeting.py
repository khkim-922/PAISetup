"""회의 방 하나에서 회의록의 재료를 열쇠로 이어 모은다 — 방 열쇠로 통화를, 통화로 전사와 들어온 분과 그동안의 채팅을, 이름과 부서로 주소를 얻는다. 일정에 같은 이름의 회의가 그날 하나 서 있으면 부르신 분과 못 들어온 분까지 든다. 회사에서 읽기만 한다."""

from __future__ import annotations

import pathlib
import tempfile
import time
from datetime import datetime

import clock as T
import meeting_find as F
import meeting_shelf as SH
import meeting_sources as MS
import minutes_speech as V
import teams_calls as K
import teams_rooms as R
import teams_transcript as TR
from cli import Stop
from company import found, identities, me, title_of
from minutes_board import Line
from secretary_base import home
from teams_body import called_name
from teams_cache import Cache

LOOK_S = 60.0                                    # 그날 일정을 이어 읽는 한도(초)


def began(call: K.Call) -> datetime:
    """전사의 0 초 — 기록이 돌기 시작한 때다."""
    return call.recorded or call.started


def calls_of(cache: Cache, room: str, ids: list[str]) -> list[K.Call]:
    """그 방의 통화 가운데 짚은 것 — 안 짚었으면 마지막 회의 날에 전사를 켠 것 전부다: 나갔다 다시 열면 한 회의가 여러 통화로 선다."""
    every = K.calls_in(room, cache.messages)
    if not every:
        raise Stop("이 PC 의 Teams 에 그 방의 회의가 없다 — 회의 방의 열쇠인지 company-teams 의 `rooms --topic` 으로 다시 본다")
    last = every[-1]
    return [c for c in every if c.id in ids] if ids else [c for c in every if c.transcribed and began(c).date() == began(last).date()] or [last]


def said_in(cache: Cache, calls: list[K.Call]) -> list[Line]:
    """그 통화들에서 말로 한 것과, 그동안 그 방에 쓴 채팅."""
    got = [TR.fetch(c) for c in calls]
    if why := next((g.why for g in got if g.state != "ready"), ""):
        raise Stop(why)
    if not all(c.ended for c in calls):      # 들어온 분의 이름도 그 글에만 있다
        raise Stop("이 PC 의 Teams 에 그 회의가 끝났다는 글이 아직 없다 — Teams 에서 그 회의 채팅방을 한 번 연 뒤 다시 한다")
    chat = [(at, m.sender, m.own) for m in R.shown(cache.messages) if m.conv == calls[0].room and not m.raw
            for at in [datetime.fromtimestamp(m.at / 1000, K.KST)] if any((c.started or began(c)) <= at <= c.ended for c in calls)]
    return V.lined([(began(c), g.cues) for c, g in zip(calls, got, strict=True)], chat)


def meeting_of(title: str, calls: list[K.Call]) -> tuple[F.Meeting, str]:
    """그 회의와 못 본 것의 말 — 모이는 분은 일정에 선 분들과 통화에 들어온 분들이다."""
    first, came = calls[0].started or began(calls[0]), {called_name(p.name): p.name for c in calls for p in c.people}
    rows, lost = F.stands(first.date(), first.date(), time.monotonic() + LOOK_S)
    same = [m for m in rows if F.flat(m.title) == F.flat(title)]
    m = F.detailed(same[0]) if len(same) == 1 else F.Meeting(F.bare(title), f"{first:%Y-%m-%d %H:%M}", f"{calls[-1].ended:%Y-%m-%d %H:%M}")
    known = {p["name"] for p in m.people}
    m.people += [{"name": name, "email": ""} for name in [*came, m.organizer] if name and name not in known]
    addresses = addressed({p["name"]: came.get(p["name"], "") for p in m.people if not p["email"]})
    m.people = [{**p, "email": p["email"] or addresses.get(p["name"], "")} for p in m.people]
    return m, lost


def addressed(shown: dict[str, str]) -> dict[str, str]:
    """이름 → 주소. `shown` 은 이름 → Teams 표시 이름 「홍길동(HONG)_차장_○○본부 ○○그룹」이고, 거기 적힌 부서로 이름이 같은 분들을 가른다. 한 분으로 안 서면 빠진다."""
    depts = {name: whole.split("_")[2].split() if whole.count("_") > 1 else [] for name, whole in shown.items()}
    asked = [f"{name}[{dept[-1]}]" if dept else name for name, dept in depts.items()]
    with tempfile.TemporaryDirectory(prefix="minutes-people-") as out:
        *_, people = found([x for one in asked for x in ("--name", one)], pathlib.Path(out)) if asked else (None,)
    return {p["name"]: p["email"] for p in people or []}


def shelf(m: F.Meeting) -> pathlib.Path:
    """그 회의의 회의록이 서는 자리 — 스킬 meeting-brief 가 그 회의의 자료를 두는 폴더 아래다."""
    return SH.place_of(home(), SH.id_of(m)) / SH.MINUTES


def sources_of(m: F.Meeting) -> tuple[list[dict], list[str]]:
    """그 회의의 메일 · 첨부 · 문서({name, text})와 못 본 것의 말 — 제목만 본 것은 이름만 선다. 회의 방의 채팅은 말의 줄에 이미 들었다."""
    own = me().get("name", "")
    past, _, unseen = F.kin(m, own, f"{T.seoul_now():%Y-%m-%d %H:%M}")
    got, _, lost, _ = MS.gather(home(), SH.place_of(home(), SH.id_of(m)), m, past, own)
    return [{"name": s.head or s.label, "text": "" if s.by_eye() else s.text} for s in got if s.kind != MS.TALK], [x for x in (unseen, *lost) if x]


def record(m: F.Meeting) -> dict:
    """회의록이 드는 회의의 칸 — 직책은 주소록의 것이다."""
    known = identities([p["email"] for p in m.people if p["email"]])
    return {"title": m.title, "start": m.start, "end": m.end, "organizer": m.organizer,
            "people": [{"name": p["name"], "email": p["email"], "title": title_of(known.get(p["email"].casefold(), {}))} for p in m.people]}
