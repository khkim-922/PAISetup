"""켠 사람이 Teams · 아웃룩에서 손으로 잡은 앞둔 회의에 자동 기록을 켠다 — 뜰 때와 그 뒤 하루마다, 오늘의 회사 일정에 새 회의가 섰을 때(``dispatch_today``), 회의를 잡는 스킬이 새 회의를 잡은 뒤에 앞 7일을 보고, 일정 · 방 열쇠를 못 읽었거나 켜다 만 회의가 있으면 한 시간 뒤 다시 본다. 일정과 방 열쇠를 읽는 일은 스킬 company-teams 의 ``teams_link``, 켜는 일은 ``teams_web`` 이 한다.

부르는 꼴::

    recorder = Recorder()
    recorder.tick()              # 지켜보는 판마다 — 곧 돌아온다. 웹 Teams 를 여는 일은 제 줄에서 돈다
    recorder.meetings            # 마지막으로 읽은, 내가 연, 하고 있거나 앞둔 회의들(``teams_link.Ahead``) — 제목에 ``NOT_WANTED`` 가 든 것은 빠진다
    room_known(meeting)          # 그 회의의 방 열쇠 — 아직 못 읽었으면 ""
    recorder.quiet()
    recorder.close()             # 열던 화면은 기다리지 않는다 — 그 화면은 제 손으로 닫히고, 못 적은 회의는 다음에 다시 본다

회의마다 어디까지 갔나는 ``dispatch_minutes_book`` 의 ``RECORDS`` 가 든다.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime

import agent_settings as S
import dispatch_minutes_book as B
import teams_link as L
import teams_record
import teams_rooms as R
import teams_web as W
from agent_intro import owner_name
from agent_lines import Lines
from agent_voice import Voice, last_at
from dispatch_minutes import NOT_WANTED
from dispatch_today import Today
from teams_body import called_name

EACH_S, AGAIN_S = 86400, 3600      # 일정 · 방 열쇠를 못 읽었거나 켜다 말았으면 하루를 안 기다린다 — 웹 Teams 화면이 한 번 느린 것일 수 있다
BOOKED_S = 300                     # 잡는 스킬이 회차마다 기록을 켜는 동안에는 웹 Teams 를 안 뺏는다 — 한 회차가 4 분까지 든다
DAYS = 7
LINE = "record"
ON = "on"
FINAL = (ON, "was_on", "not_organizer", "no_option")       # 다시 열어도 같은 끝 — 그 밖은 다음 날 다시 해 본다
BEFORE, NO_ROOM = "before", "no_room"      # 전에 손댄 방 · 두 번 열어도 방 열쇠가 없는 일정

TOLD = ("앞두신 Teams 회의에 자동 기록을 켰습니다. 회의가 시작되면 대화 내용 기록이 저절로 돌고, 참석자에게 기록 중이라는 알림이 뜹니다. "
        "원하지 않으시면 Teams 에서 그 회의의 「회의 옵션」을 열어 꺼 주세요.\n{meetings}")


class Recorder:
    def __init__(self) -> None:
        self._voice, self._lines, self._over, self._next = Voice(), Lines(S.note), threading.Event(), 0.0
        self._looked, self._today, self.meetings = 0.0, Today(), []

    def tick(self) -> None:
        if not self._lines.busy(LINE) and (self._today.due() or self._due()) and S.minutes_on(S.config()):
            self._lines.put(LINE, self._turn)

    def _due(self) -> bool:
        """하루가 지났거나, 마지막으로 본 뒤에 스킬이 회의를 잡았나."""
        now = time.time()
        return now >= self._next or self._looked < teams_record.settled_at() < now - BOOKED_S

    def _turn(self) -> None:
        fresh = self._today.due() and self._today.fresh()      # 먼저 읽는다 — 웹 Teams 를 보는 사이에 잡힌 회의는 다음에 새것으로 선다
        if fresh or self._due():
            self._looks()

    def quiet(self) -> bool:
        return self._lines.quiet() and self._voice.quiet()

    def close(self) -> None:
        self._over.set()
        self._voice.close()

    def _looks(self) -> None:
        self._looked = time.time()      # 읽는 사이에 잡힌 회의도 다음에 본다
        self._next = self._looked + EACH_S
        meetings, why = L.ahead(DAYS)
        mine = [m for m in meetings if called_name(m.organizer) == owner_name() and NOT_WANTED not in m.title]
        if why:
            S.note(f"record look {why[:200]}")
        else:
            self.meetings = mine
        left = bool(why)
        try:
            for m in mine:
                if self._over.is_set() or not S.minutes_on(S.config()):
                    break
                left = _turns_on(m) or left
        finally:
            if left:
                self._next = time.time() + AGAIN_S
            if not self._over.is_set():
                self._tells()

    def _tells(self) -> None:
        """켜고 아직 안 알린 회의 — 켜던 중에 꺼진 앞 판의 것도 여기서 알린다."""
        turned = [key for key, row in B.rows(B.RECORDS).items() if row.get("state") == ON and not row.get("told")]
        if turned:
            self._voice.say(R.SELF_CHAT, TOLD.format(meetings="\n".join(f"- {key}" for key in turned)), went=lambda ids, wrong: _told(turned) if last_at(ids, wrong) else None)


def _told(keys: list[str]) -> None:
    for key in keys:
        B.put(B.RECORDS, key, told=True)


def _key(m: L.Ahead) -> str:
    return f"{m.title} ({m.start:%Y-%m-%d %H:%M})"


def room_known(m: L.Ahead) -> str:
    return B.rows(B.RECORDS).get(_key(m), {}).get("room", "")


def _turns_on(m: L.Ahead) -> bool:
    """그 회의를 다시 봐야 하나 — 방 열쇠를 못 읽었거나 켜다 만 것이다."""
    key = _key(m)
    row = B.rows(B.RECORDS).get(key, {})
    if "state" in row:
        return False
    if not (room := row.get("room") or _room(key, m, row)):
        return "state" not in B.rows(B.RECORDS).get(key, {})
    if m.start <= datetime.now():      # 이미 시작했다 — 방만 알면 들어가고, 기록은 그 자리에서 사람이 누른다
        return False
    if not S.room_of(S.config(), room):
        return False
    if room in teams_record.settled():      # 반복 회의는 회차가 달라도 방이 하나다
        B.put(B.RECORDS, key, state=BEFORE)
        return False
    B.put(B.RECORDS, key, unsure=True)      # 켜는 도중에 꺼지면 다음 판이 켜진 것을 보고 알린다
    got = W.record_auto(room)
    if got.state not in FINAL:
        S.note(f"record {got.state} {got.why[:200]}")
        B.put(B.RECORDS, key, unsure=row.get("unsure") or got.state == "unsure")
        return True
    if got.ok:
        teams_record.settle([room])
    B.put(B.RECORDS, key, state=ON if got.ok and row.get("unsure") else got.state)      # 켜졌는지 모르고 끝난 판이 켠 것이다
    return False


def _room(key: str, m: L.Ahead, row: dict) -> str:
    got = L.fix((m.title, m.start, m.end), "look")
    if got["state"] not in ("seen", "not_mine"):
        S.note(f"record room {L.why(got)[:200]}")
        return ""
    if got["state"] == "seen" and (room := got["meeting"]["room"]):
        B.put(B.RECORDS, key, room=room)
        return room
    B.put(B.RECORDS, key, **({"state": NO_ROOM} if row.get("opened") else {"opened": True}))      # 화면이 느려 못 읽은 것일 수 있어 한 번 더 연다
    return ""
