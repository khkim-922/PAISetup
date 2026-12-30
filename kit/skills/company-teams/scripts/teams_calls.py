"""회의 방의 통화 글을 통화 하나씩으로 묶어 언제 시작하고 끝났나 · 누가 얼마나 있었나 · 전사가 섰나를 낸다. 파일도 망도 안 연다 — 전사 본문은 ``teams_transcript`` 가 받는다.

부르는 꼴::

    calls = calls_in(conv, shelf.read().messages)    # 그 방의 Call 들, 먼저 연 통화부터 — 통화 글이 없으면 빈 목록
    call.state                                       # ready 전사를 받을 수 있다 · running 아직 회의 중 · off 전사를 켰다는 글이 캐시에 없다 · pending 아직 안 섰다

원천은 앱이 방에 남기는 글 셋이다 — ``Event/Call``(시작 · 끝) · ``RichText/Media_CallTranscript``(전사를 켰다) · ``RichText/Media_CallRecording``(기록이 돈다 · 섰다).
꼴은 references/SOURCES.md 「회의 — 옵션 화면과 통화 글」 이 든다.

- 통화 하나의 열쇠는 ``callId`` 다 — 한 방에서 회의를 다시 열면 새 열쇠로 또 선다
- 글 안의 시각은 UTC 고 내는 시각은 한국 시각이다. 끝은 끝 글이 선 때다
- 끝 글은 이 PC 에 안 올 수 있다(앱이 못 받았거나 사람이 많아 밖으로 싸 뒀다) — 그래서 시작한 지 하루가 지난 통화는 끝난 것으로 본다
- 기록 글 안의 ``SessionEndReason`` 은 끝난 뒤에도 「도는 중」으로 서서 안 읽는다
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

import teams_cache as T

KST = timezone(timedelta(hours=9))
CALL, TRANSCRIPT, RECORDING = "Event/Call", "RichText/Media_CallTranscript", "RichText/Media_CallRecording"
BOT = "28:"                       # 참석자 줄에 이름 없이 함께 서는 기록 봇의 머리
DONE = "Success"                  # 기록 글의 끝 상태 — 이 글이 전사의 주소를 든다
SOURCE = "amsTranscript"          # 받을 전사의 주소가 든 item — 말한 사람이 붙은 판은 이것 하나다
LONGEST = timedelta(days=1)       # 한 통화가 이보다 길지 않다
LATE_S = 15 * 60                  # 회의가 끝나고 이만큼 지나도 전사가 안 서면 기다릴 일이 아니다

PART = re.compile(r"""<part\b[^>]*\bidentity=["']([^"']+)["'][^>]*>(.*?)</part>""", re.S | re.I)
ITEM = re.compile(rf"""<item\b(?=[^>]*\btype=["']{SOURCE}["'])[^>]*\buri=["']([^"']+)["']""", re.I)
RECORDED_CALL = re.compile(r"""<Id\b(?=[^>]*\btype=["']callId["'])[^>]*\bvalue=["']([^"']+)["']""", re.I)


class Person(NamedTuple):
    id: str               # 회사 계정 id — 회사 밖에서 든 사람은 빈 글자
    name: str             # Teams 표시 이름 — 겹친 빈칸은 하나로
    seconds: int          # 머문 초


@dataclass
class Call:
    id: str
    room: str
    started: datetime | None = None
    ended: datetime | None = None          # None 이면 끝 글이 아직 없다
    organizer: str = ""                    # 주최자의 회사 계정 이름(UPN)
    mine: bool | None = None               # 이 PC 의 사용자가 주최했나 — 전사 글이 없으면 None(모른다)
    people: tuple[Person, ...] = ()        # 끝난 통화의 참석자 — 봇은 뺀다
    transcribed: bool = False              # 전사를 켰다
    recorded: datetime | None = None       # 기록이 돌기 시작한 때 — 전사의 0 초는 회의의 시작이 아니라 여기에 가깝다
    source: str = ""                       # 전사의 주소
    auto: bool = False                     # 기록이 사람이 안 눌러도 저절로 돌았다

    @property
    def late(self) -> bool:
        """끝난 지 한참이라 더 설 것이 없나."""
        began = self.started or self.recorded
        end = self.ended or (began and began + LONGEST)
        return bool(end) and (datetime.now(KST) - end).total_seconds() > LATE_S

    @property
    def state(self) -> str:
        if self.source:
            return "ready"
        if not self.ended and not self.late:
            return "running"
        return "pending" if self.transcribed else "off"


def _inside(raw: str, tag: str) -> str:
    m = re.search(rf"<{tag}>([^<]*)</{tag}>", raw, re.I)
    return html.unescape(m[1]).strip() if m else ""


def _attribute(raw: str, tag: str, name: str) -> str:
    m = re.search(rf"""<{tag}\b[^>]*\b{name}=["']([^"']*)["']""", raw, re.I)
    return m[1] if m else ""


def _utc(text: str) -> datetime | None:
    try:
        return datetime.strptime(text, "%m/%d/%Y %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(KST)
    except ValueError:
        return None


def _arrived(m: T.Message) -> datetime:
    return datetime.fromtimestamp(m.at / 1000, KST)


def _people(raw: str) -> tuple[Person, ...]:
    found = []
    for identity, inside in PART.findall(raw):
        if not identity.startswith(BOT):
            seconds, account = _inside(inside, "duration"), T.PERSON.fullmatch(identity)
            found.append(Person(account[1].lower() if account else "", " ".join(_inside(inside, "displayName").split()), int(seconds) if seconds.isdigit() else 0))
    return tuple(found)


def _hear_call(call: Call, m: T.Message) -> None:
    raw = m.raw
    call.organizer = call.organizer or _inside(raw, "organizerUpn")
    call.started = call.started or _utc(_inside(raw, "conversationStartTime"))
    if _inside(raw, "callEventType") == "callEnded":
        call.ended, call.people = _arrived(m), _people(raw)
    elif not call.started:
        call.started = _arrived(m)


def _hear_recording(call: Call, m: T.Message) -> None:
    call.recorded = call.recorded or _arrived(m)
    call.auto = call.auto or _attribute(m.raw, "RecordingInitiatorId", "isAutoRecording").lower() == "true"
    call.transcribed = call.transcribed or "Transcript" in _attribute(m.raw, "RecordingContent", "contentTypes")
    if _attribute(m.raw, "RecordingStatus", "status") == DONE and (item := ITEM.search(m.raw)):
        call.source = html.unescape(item[1])


def _begun(m: T.Message) -> dict:
    """전사를 켠 글의 칸들 — 본문은 JSON 을 한 번 더 글자열로 적은 속이라 따옴표마다 ``\\`` 가 붙어 있다."""
    return json.loads(json.loads(f'"{m.raw}"'))


def _hear_transcript(call: Call, m: T.Message, me: set[str]) -> None:
    call.transcribed = True
    if me:
        call.mine = _begun(m)["meetingOrganizerId"].rpartition(":")[2].lower() in me


def _call_id(m: T.Message) -> str:
    if m.kind == CALL:
        return _inside(m.raw, "callId").lower()
    if m.kind == TRANSCRIPT:
        return _begun(m)["callId"].lower()
    found = RECORDED_CALL.search(m.raw) if m.kind == RECORDING else None
    return found[1].lower() if found else ""


def calls_in(conv: str, ms: list[T.Message]) -> list[Call]:
    """그 방의 통화들, 먼저 연 것부터. ``ms`` 는 받은 시각 차례의 캐시 글 전부다 — 내 계정 id 를 다른 방의 내 글에서도 읽는다."""
    me = {m.by for m in ms if m.mine and m.by}
    calls: dict[str, Call] = {}
    for m in ms:
        if m.conv != conv or not (key := _call_id(m)):
            continue
        call = calls.setdefault(key, Call(key, conv))
        if m.kind == CALL:
            _hear_call(call, m)
        elif m.kind == RECORDING:
            _hear_recording(call, m)
        else:
            _hear_transcript(call, m, me)
    return list(calls.values())
