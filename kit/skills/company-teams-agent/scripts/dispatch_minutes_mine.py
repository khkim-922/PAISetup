"""켠 사람이 「이 회의 회의록은 내가 받겠다」고 하신 회의를 적어 두고, 끝나면 회의록을 지어 그분과의 1:1 에만 준다 — 남이 연 회의도 된다. 회의 방과 다른 참석자에게는 아무것도 안 간다.

부르는 꼴::

    ask(방 열쇠 또는 "", vtt)            # 명령 — 어느 회의인지 가려 적고, 기록이 도나와 사람이 할 일을 낸다. ``vtt`` 는 주최자께 받은 전사 파일
    ready(cache)                       # 끝나서 지을 차례가 된 회의들 [(통화의 번호, 어느 말씀에)]
    held(call)                         # 켠 사람만 받겠다고 하신 회의인가 — 내가 연 회의여도 방에 안 묻는다
    text, folder = brought(key, run)   # 지은 회의록의 글과 선 자리. 못 지으면 까닭(남이 연 회의면 주최자께 부탁할 말도)을 든 오류다. ``run()`` 은 도는 모델 하나를 연다
    done(key, since, state, folder)
    drop()                             # 껐다 — 기다리던 것을 그만둔다

적는 층은 ``dispatch_minutes_book`` 의 ``WANTS``(명령만 쓴다)와 ``GIVEN``(지켜보는 손만 쓴다)이다.
"""

from __future__ import annotations

import pathlib
import time
from collections.abc import Callable
from datetime import datetime

import dispatch_minutes_ai as A
import dispatch_minutes_book as B
import minutes as N
import teams_cache as T
import teams_calls as K
import teams_rooms as R
import teams_transcript as V
from agent_run import Failed
from dispatch_minutes_calls import going, meeting, title
from dispatch_run import Run
from teams_shelf import shelf

PRESS = ("회의 창에서 「더 보기」 → 「녹음/녹화 및 기록」 → 「대화 내용 기록 시작」을 눌러 주세요. 같은 회사 참석자도 누를 수 있고, 누르시면 모두에게 기록 중이라는 알림이 뜹니다. "
         "안 눌리면 주최자께 눌러 달라고 부탁해 주세요. 기록이 돌면, 끝난 뒤 회의록을 지어 1:1 채팅으로 드립니다")
RUNNING = "기록이 이미 돌고 있습니다. 끝나면 회의록을 지어 1:1 채팅으로 드립니다"
ENDED = "끝난 회의입니다. 회의록을 지어 1:1 채팅으로 드립니다"
NO_MEETING = "지금 하고 있는 회의가 이 PC 의 Teams 에 안 보인다 — 끝난 회의면 스킬 company-teams 의 `rooms --topic <회의 제목>` 으로 방을 찾아 그 room 을 준다"
MANY = "하고 있는 회의가 둘 이상으로 보인다 — 어느 회의인지 여쭙고 그 room 을 준다: {rooms}"
NO_CALL = "그 방에 회의가 없다"
BAD_FILE = "Teams 에서 내려받은 전사 파일(.vtt)이 아니다 — {why}"
NO_GAP = "그 회의는 기록을 안 켰거나 전사가 다 있다 — 파일을 안 놓았다"
WHICH = "전사 파일이 어느 회의의 것인지 모른다 — 끝난 그 회의의 방을 스킬 company-teams 의 `rooms --topic <회의 제목>` 으로 찾아 room 을 준다"

TOLD_GIVEN = "「{title}」 회의록입니다. 나에게만 드렸습니다. 참석하신 분들께 보내시려면 여기에 말씀해 주세요.\n\n{text}"
NOT_MADE = "「{title}」 회의록을 못 지었습니다. {why}"
BEG = ("\n\n주최자께 이렇게 부탁해 보세요.\n「{title}」 회의의 대화 기록을 받을 수 있을까요? Teams 에서 그 회의 채팅의 「요약」 탭 → 「대화 기록」에서 .vtt 로 내려받아 보내 주시면 됩니다.\n\n"
       "파일을 받으시면 여기에 올리고 「이 파일로 회의록 지어 줘」라고 적어 주세요.")


# ── 명령 ─────────────────────────────────────────────────────────────────

def ask(room: str = "", vtt: pathlib.Path | None = None) -> dict:
    cache = shelf.read()
    if vtt and not room:
        raise R.Refused(WHICH)
    call = _pointed(room, cache) if room else _now(cache)
    if vtt:
        try:
            V.keep(_gap(call, cache), vtt)
        except (OSError, ValueError) as e:
            raise R.Refused(BAD_FILE.format(why=e)) from e
    elif call.ended and not call.transcribed:
        raise R.Refused(V.fetch(call).why)
    B.put(B.WANTS, call.id, room=call.room, day=_day(call), since=time.time())
    return {"room": call.room, "title": title(call.room), "recording": call.transcribed, "next": ENDED if call.ended else RUNNING if call.transcribed else PRESS}


def _gap(call: K.Call, cache: T.Cache) -> K.Call:
    """받은 파일이 설 통화 — 전사가 빈 것부터. 하나뿐인 회의면 앞에 잘못 준 파일을 갈아 끼운다."""
    if not call.ended:
        raise R.Refused(WHICH)
    calls = [c for c in _same(call, cache) if c.transcribed]
    gaps = [c for c in calls if V.missing(c)] or (calls if len(calls) == 1 and not calls[0].mine else [])
    if not gaps:
        raise R.Refused(NO_GAP)
    return gaps[0]


def _pointed(room: str, cache: T.Cache) -> K.Call:
    calls = K.calls_in(room, cache.messages)
    if not calls:
        raise R.Refused(NO_CALL)
    return calls[-1]


def _now(cache: T.Cache) -> K.Call:
    since = (time.time() - K.LONGEST.total_seconds()) * 1000
    calls = [calls[-1] for conv in {m.conv for m in cache.messages if m.raw and m.at > since} if (calls := K.calls_in(conv, cache.messages)) and calls[-1].state == "running"]
    if len(calls) != 1:
        raise R.Refused(MANY.format(rooms=" · ".join(f"{title(c.room)} {c.room}" for c in calls)) if calls else NO_MEETING)
    return calls[0]


# ── 지켜보는 손 ─────────────────────────────────────────────────────────────

def ready(cache: T.Cache) -> list[tuple[str, float]]:
    return [(key, want["since"]) for key, want in _open().items() if not going(want["room"], cache)]


def _open() -> dict[str, dict]:
    """아직 안 끝낸 말씀 — 그 뒤에 그 방을 그만두라고 하셨으면 뺀다."""
    given, stops, fresh = B.rows(B.GIVEN), B.rows(B.STOPS), time.time() - B.KEEP_S
    return {key: want for key, want in B.rows(B.WANTS).items()
            if want["since"] > fresh and given.get(key, {}).get("asked") != want["since"] and stops.get(want["room"], {}).get("since", 0) < want["since"]}


def held(call: K.Call) -> bool:
    return any(key == call.id or (want["room"], want["day"]) == (call.room, _day(call)) for key, want in B.rows(B.WANTS).items())


def done(key: str, since: float, state: str, folder: str = "") -> None:
    B.put(B.GIVEN, key, since=time.time(), asked=since, state=state, folder=folder)


def drop() -> None:
    for key, want in _open().items():
        done(key, want["since"], B.NO)


def brought(key: str, run: Callable[[], Run]) -> tuple[str, str]:
    room, cache = B.rows(B.WANTS)[key]["room"], shelf.read()
    call = next(c for c in K.calls_in(room, cache.messages) if c.id == key)
    calls = [c for c in _same(call, cache) if c.transcribed] or [call]
    for c in calls:
        got = V.fetch(c)
        if got.state == "stopped":      # 화면이 늦었을 수 있다
            got = V.fetch(c)
        if got.state != "ready":
            raise Failed(got.why + (BEG.format(title=title(room)) if got.state in ("not_organizer", "pending") and not c.mine else ""))
    made = N.gather(room, calls=[c.id for c in calls])
    if wrong := A.written(run(), made.folder):
        raise Failed(A.WRONG.format(wrong="\n".join(f"- {x}" for x in wrong)))
    return TOLD_GIVEN.format(title=title(room), text=N.plain(made.folder)) + A.unseen(made.lost), made.folder.as_posix()


def failed(key: str, why: str) -> str:
    return NOT_MADE.format(title=title(B.rows(B.WANTS)[key]["room"]), why=why)


def listed() -> list[dict]:
    given, still = B.rows(B.GIVEN), _open()
    return [{"room": want["room"], "title": title(want["room"]), "for": "나에게만", "asked": R.stamp(int(want["since"] * 1000)),
             **({"state": B.WAITS} if key in still else {k: v for k, v in given.get(key, {"state": B.NO}).items() if k in ("state", "folder") and v})}
            for key, want in B.rows(B.WANTS).items()]


def _day(call: K.Call) -> str:
    return f"{call.ended or datetime.now(K.KST):%Y-%m-%d}"


def _same(call: K.Call, cache: T.Cache) -> list[K.Call]:
    """같은 회의의 통화들 — 끝 글이 안 온 통화는 저 하나다."""
    return [c for c in K.calls_in(call.room, cache.messages) if c.ended and meeting(c) == meeting(call)] if call.ended else [call]
