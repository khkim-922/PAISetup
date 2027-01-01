"""내가 연 회의가 끝나면 그 방에 회의록을 지을지 한 번 묻고, 참석자가 「네」 하면 지어 켠 사람의 1:1 채팅에 보인다. 짓는 일은 스킬 meeting-minutes 가 하고, 메일은 켠 사람이 보고 보내라고 하면 1:1 채팅의 대화가 보낸다.

부르는 꼴::

    minutes = Minutes()          # 앞 판이 하던 것은 적어 둔 층(``dispatch_minutes_book``)에서 잇는다
    minutes.tick()               # 지켜보는 판마다 — 곧 돌아온다. 모델과 회사에 닿는 일은 제 줄에서 하나씩 돈다
    minutes.quiet()
    minutes.close(again)         # ``again`` 이 거짓이면(껐다) 답을 기다리거나 짓던 것을 그만둔다
    listed()                     # 요즘 물은 회의마다 어디까지 갔나

되돌릴 수 없는 것(방에 묻기)은 하기 전에 적는다. 거기서 꺼졌으면 다시 하지 않는다.
"""

from __future__ import annotations

import functools
import threading
import time
from collections.abc import Callable

import agent_settings as S
import dispatch_app as W
import dispatch_minutes_ai as A
import dispatch_minutes_book as B
import dispatch_minutes_mine as I
import minutes as N
import teams_cache as T
import teams_calls as K
import teams_rooms as R
import teams_transcript as V
from agent_intro import owner_name
from agent_lines import Lines
from agent_voice import Voice, last_at
from dispatch_minutes_calls import NOT_WANTED, going, meeting, title
from dispatch_route import from_agent
from dispatch_run import OFF, Run
from teams_shelf import shelf

WITHIN_S = 2 * 3600           # 끝난 지 이보다 오랜 회의는 묻지 않는다
ANSWER_S = 2 * 3600           # 답을 기다리는 끝
LOOK_S = 10
LEAST = 2                     # 사람이 이만큼은 들어온 통화라야 회의다
LINE = "minutes"

ASK = ("회의 수고하셨습니다. 이 회의에서 오간 말로 회의록을 지을까요? 이 글에 「네」 또는 「아니요」로 답해 주세요. "
       "지으면 {owner} 님이 확인한 뒤 참석하신 분들께 메일로 보냅니다. "
       "{hours}시간 안에 답이 없으면 짓지 않습니다. — {owner}의 Teams 에이전트")
BUILDS = "회의록을 짓고 있습니다. {owner} 님이 확인한 뒤 메일로 보내 드립니다."
NOT_BUILT = "회의록을 못 지었습니다. {owner} 님께 알렸습니다."
# 켠 사람에게만
# 여쭙는 말이 앞에 선다 — 1:1 채팅의 대화는 긴 글의 앞부분만 받는다
TOLD_READY = "「{title}」 회의록입니다. 아직 아무께도 안 보냈습니다. 이대로 참석자 {n} 분께 메일로 보낼까요? 고칠 곳이 있으면 말씀해 주세요.{left}{lost}\n\n{text}"
TOLD_LOST = "「{title}」 회의가 끝났지만 회의록을 지을 수 없어 방에 여쭙지 않았습니다. {why}"
MADE = "\n지은 것: {folder}"
LEFT_OUT = "\n메일 주소를 못 찾아 빠지는 분: {names}"


class Minutes:
    def __init__(self) -> None:
        self._voice, self._lines, self._over = Voice(), Lines(S.note), threading.Event()
        self._held, self._run = threading.Lock(), None      # 도는 모델
        self._next, self._read = 0.0, {}                    # 다시 볼 때 · 물음마다 모델이 읽은 마지막 글

    def tick(self) -> None:
        now = time.time()
        if now < self._next:
            return
        self._next, cache = now + LOOK_S, shelf.read()
        for conv in {m.conv for m in cache.messages if m.raw and m.at / 1000 > now - WITHIN_S}:
            for call in K.calls_in(conv, cache.messages):
                if _due(call) and not _asked(call):
                    self._ends(call, cache)
        if self._lines.busy(LINE) or not self._voice.quiet():      # 묻는 글이 아직 안 섰으면 그 앞의 말을 답으로 읽는다
            return
        for key, since in I.ready(cache):
            self._lines.put(LINE, functools.partial(self._brings, key, since))
        made = B.rows(B.MADE)
        for key, ask in B.rows(B.ASKS).items():
            if ask["state"] == B.ASKED:
                self._waits(key, ask, cache)
            elif ask["state"] == B.YES and made.get(key, {}).get("state", B.BUILDING) == B.BUILDING and not going(ask["room"], cache):
                self._lines.put(LINE, functools.partial(self._makes, key))

    # ── 묻기 ──────────────────────────────────────────────────────────────

    def _ends(self, call: K.Call, cache: T.Cache) -> None:
        if going(call.room, cache):
            return
        ask = {"meeting": meeting(call), "room": call.room, "at": int(time.time() * 1000)}
        if call.state != "ready":
            B.put(B.ASKS, call.id, **ask, state=B.LOST)
            return self._tells(TOLD_LOST.format(title=title(call.room), why=V.fetch(call).why))
        B.put(B.ASKS, call.id, **ask, state=B.ASKED)
        self._voice.say(call.room, _question(), went=functools.partial(self._stood, call.id), alone=True, wanted=lambda: _due(call))

    def _stood(self, key: str, ids: list[int], wrong: list[str]) -> None:
        at = last_at(ids, wrong)
        B.put(B.ASKS, key, **({"at": at} if at else {"state": B.UNASKED}))

    # ── 답 ───────────────────────────────────────────────────────────────

    def _waits(self, key: str, ask: dict, cache: T.Cache) -> None:
        """새로 선 사람의 글이 있으면 모델이 읽고, 없이 때가 지났으면 끝낸다."""
        until = ask["at"] + ANSWER_S * 1000
        posts = [m for m in R.shown(cache.messages) if m.conv == ask["room"] and ask["at"] < m.id <= until]
        calls = _calls(ask, cache)
        came = {p.id for call in calls for p in call.people if p.id}
        theirs = {m.id for m in posts if not from_agent(m) and (m.mine or m.by in came)}
        if not any(_due(call, late=True) for call in calls):
            B.put(B.ASKS, key, state=B.NO)
        elif theirs and max(theirs) != self._read.get(key):
            self._lines.put(LINE, functools.partial(self._reads, key, ask, posts, theirs))
        elif time.time() * 1000 > until:
            B.put(B.ASKS, key, state=B.QUIET)

    def _reads(self, key: str, ask: dict, posts: list[T.Message], theirs: set[int]) -> None:
        try:
            said = A.answered(self._talk(), _question(), posts, theirs)
        except Exception as e:  # noqa: BLE001 — 못 읽은 글을 판마다 다시 읽히지 않는다. 켠 사람이 안다
            if not self._over.is_set():
                B.put(B.ASKS, key, state=B.UNREAD)
                self._fails(key, str(e))
            return
        self._read[key] = max(theirs)
        if said:
            B.put(B.ASKS, key, state=B.YES if said == A.YES else B.NO)
        if said == A.YES:
            self._voice.say(ask["room"], BUILDS.format(owner=owner_name()), alone=True)

    # ── 짓고 보이기 ─────────────────────────────────────────────────────────

    def _makes(self, key: str) -> None:
        ask = B.rows(B.ASKS)[key]
        try:
            made = self._builds(key, ask)
            mail, text = N.render(made.folder), (made.folder / N.TEXT).read_text(encoding="utf-8")
        except Exception as e:  # noqa: BLE001 — 무엇이 나든 기다리는 방과 켠 사람이 안다
            if not self._over.is_set():
                self._fails(key, str(e))
                self._voice.say(ask["room"], NOT_BUILT.format(owner=owner_name()), alone=True)
            return
        left = LEFT_OUT.format(names=" · ".join(mail.unreached)) if mail.unreached else ""
        self._tells(TOLD_READY.format(title=title(ask["room"]), n=len(mail.to), left=left, lost=A.unseen(made.lost), text=text), lambda: B.put(B.MADE, key, state=B.GAVE))

    def _builds(self, key: str, ask: dict) -> N.Made:
        calls = [call.id for call in _calls(ask, shelf.read()) if call.state == "ready"]
        made = N.gather(ask["room"], calls=calls)
        B.put(B.MADE, key, state=B.BUILDING, calls=calls, folder=made.folder.as_posix())
        A.written(self._talk(), made.folder)
        return made

    def _brings(self, key: str, since: float) -> None:
        """켠 사람만 받겠다고 하신 회의 — 1:1 에만 드린다."""
        try:
            (said, folder), state = I.brought(key, self._talk), B.GAVE
        except Exception as e:  # noqa: BLE001 — 무엇이 나든 기다리는 사람이 안다
            said, folder, state = I.failed(key, str(e)), "", B.NOT_GIVEN
        if not self._over.is_set():
            self._tells(said, lambda: I.done(key, since, state, folder))

    def _fails(self, key: str, why: str) -> None:
        folder = B.rows(B.MADE).get(key, {}).get("folder", "")
        B.put(B.MADE, key, state=B.NOT_GIVEN)
        self._tells(I.NOT_MADE.format(title=title(B.rows(B.ASKS)[key]["room"]), why=why) + (MADE.format(folder=folder) if folder else ""))

    def _tells(self, text: str, told: Callable[[], None] = lambda: None) -> None:
        """켠 사람에게 말하고, 올린 뒤에 끝났다고 적는다(``told``) — 로그인이 끊겨 들고 기다리다 꺼지면 다시 뜬 손이 지어 드린다."""
        self._voice.say(R.SELF_CHAT, text, went=lambda ids, wrong: told() if last_at(ids, wrong) or not self._voice.closing() else None)

    # ── 멈추기 ─────────────────────────────────────────────────────────────

    def _talk(self) -> Run:
        with self._held:
            self._run = Run(W.tool_now())
            if self._over.is_set():
                self._run.stop(OFF)
            return self._run

    def quiet(self) -> bool:
        return self._lines.quiet() and self._voice.quiet()

    def close(self, again: bool) -> None:
        self._over.set()
        with self._held:
            if self._run:
                self._run.stop(OFF)
        self._lines.close()
        self._voice.close()
        if not again:
            I.drop()
        made = B.rows(B.MADE)
        for key, ask in B.rows(B.ASKS).items():
            if not again and ask["state"] in (B.ASKED, B.YES) and made.get(key, {}).get("state", B.BUILDING) == B.BUILDING:
                B.put(B.ASKS, key, state=B.NO)


# ── 물을 회의인가 ─────────────────────────────────────────────────────────

def _question() -> str:
    return ASK.format(hours=ANSWER_S // 3600, owner=owner_name())


def _due(call: K.Call, late: bool = False) -> bool:
    """내가 열고 전사를 켠, 여럿이 든 회의가 방금 끝났고 켠 사람이 그만두라거나 혼자 받겠다고 하지 않았나. ``late`` 면 끝난 지 얼마나 됐나는 안 본다."""
    cfg = S.config()
    return bool(call.ended and call.mine and call.transcribed and len(call.people) >= LEAST and (late or time.time() - call.ended.timestamp() < WITHIN_S)
                and NOT_WANTED not in title(call.room) and S.minutes_on(cfg) and S.room_of(cfg, call.room) and not I.held(call)
                and B.rows(B.STOPS).get(call.room, {}).get("since", 0) < call.ended.timestamp())


def _asked(call: K.Call) -> bool:
    """이 회의에 물음이 섰나 — 회의록을 드린 뒤에 다시 연 통화만 새로 묻는다."""
    same = [key for key, ask in B.rows(B.ASKS).items() if key == call.id or ask["meeting"] == meeting(call) and ask["state"] not in (B.LOST, B.UNASKED)]
    made = B.rows(B.MADE).get(same[-1], {}) if same else {}
    return bool(same) and (made.get("state") != B.GAVE or call.id in made["calls"])


def _calls(ask: dict, cache: T.Cache) -> list[K.Call]:
    return [call for call in K.calls_in(ask["room"], cache.messages) if call.ended and call.mine and meeting(call) == ask["meeting"] and call.transcribed]


def listed() -> list[dict]:
    asks, made = B.rows(B.ASKS), B.rows(B.MADE)
    return [{"room": ask["room"], "title": title(ask["room"]), "asked": R.stamp(ask["at"]), "state": ask["state"], **{k: v for k, v in made.get(key, {}).items() if k in ("state", "folder")}}
            for key, ask in asks.items()] + I.listed()
