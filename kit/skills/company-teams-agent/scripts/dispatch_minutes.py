"""내가 연 회의가 끝나면 그 방에 회의록을 지을지 한 번 묻고, 참석자가 「네」 하면 지어 참석자 모두에게 메일로 보낸다. 짓는 일은 스킬 meeting-minutes, 메일은 스킬 company-mail 이 한다.

부르는 꼴::

    minutes = Minutes()          # 앞 판이 하던 것은 적어 둔 층(``dispatch_minutes_book``)에서 잇는다
    minutes.tick()               # 지켜보는 판마다 — 곧 돌아온다. 모델과 회사에 닿는 일은 제 줄에서 하나씩 돈다
    minutes.quiet()
    minutes.close(again)         # ``again`` 이 거짓이면(껐다) 답을 기다리거나 짓던 것을 그만둔다
    listed()                     # 요즘 물은 회의마다 어디까지 갔나

되돌릴 수 없는 것 둘(방에 묻기 · 메일 보내기)은 하기 전에 적는다. 거기서 꺼졌으면 다시 하지 않는다.
"""

from __future__ import annotations

import functools
import threading
import time

import agent_settings as S
import dispatch_app as W
import dispatch_minutes_ai as A
import dispatch_minutes_book as B
import dispatch_minutes_mail as L
import dispatch_minutes_mine as I
import minutes as N
import teams_cache as T
import teams_calls as K
import teams_rooms as R
import teams_transcript as V
from agent_intro import owner_name
from agent_lines import Lines
from agent_run import Failed
from agent_voice import Voice, last_at
from dispatch_minutes_calls import going, meeting, title
from dispatch_route import from_agent
from dispatch_run import OFF, Run
from teams_shelf import shelf

WITHIN_S = 2 * 3600           # 끝난 지 이보다 오랜 회의는 묻지 않는다
ANSWER_S = 2 * 3600           # 답을 기다리는 끝
LOOK_S = 10
LEAST = 2                     # 사람이 이만큼은 들어온 통화라야 회의다
LINE = "minutes"
NOT_WANTED = "[회의록 없음]"      # 제목에 이것이 든 회의는 묻지 않는다

ASK = ("회의 수고하셨습니다. 이 회의에서 오간 말을 정리한 회의록을 지어 참석하신 분들께 메일로 보내 드릴까요? 이 글에 「네」 또는 「아니요」로 답해 주세요. "
       "{hours}시간 안에 답이 없으면 짓지 않습니다. — {owner}의 Teams 에이전트")
BUILDS = "회의록을 짓고 있습니다."
SENT = "회의록을 참석자 {n} 분께 메일로 보냈습니다."
NOT_BUILT = "회의록을 못 지었습니다. {owner} 님께 알렸습니다."
# 켠 사람에게만
TOLD_SENT = "「{title}」 회의록을 참석자 {n} 분께 메일로 보냈습니다. 메일 제목: {subject}"
TOLD_LOST = "「{title}」 회의가 끝났지만 회의록을 지을 수 없어 방에 여쭙지 않았습니다. {why}"
TOLD_UNSENT = "「{title}」 회의록을 보내지 못했습니다. {why}"
TOLD_UNSURE = "「{title}」 회의록 메일이 나갔는지 확실하지 않습니다. 두 번 가지 않게 다시 보내지 않으니 보낸편지함을 봐 주세요. {why}"
MADE = "\n지은 것: {folder}"
UNREACHED = "메일 주소를 모르는 분이 있어 아무께도 안 보냈습니다: {names}"
CUT = "보내는 도중에 에이전트가 꺼졌습니다."
STOPPED = "그만두라고 하셔서 멈췄습니다."


class Minutes:
    def __init__(self) -> None:
        self._voice, self._lines, self._over = Voice(), Lines(S.note), threading.Event()
        self._held, self._run = threading.Lock(), None      # 도는 모델
        self._next, self._read = 0.0, {}                    # 다시 볼 때 · 물음마다 모델이 읽은 마지막 글
        for key, mail in B.rows(B.MAILS).items():
            if mail["state"] == B.SENDING:
                self._unsent(key, CUT)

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
        mails = B.rows(B.MAILS)
        for key, ask in B.rows(B.ASKS).items():
            if ask["state"] == B.ASKED:
                self._waits(key, ask, cache)
            elif ask["state"] == B.YES and mails.get(key, {}).get("state", B.BUILDING) == B.BUILDING and not going(ask["room"], cache):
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
        posts = [m for m in R.shown(cache.messages) if m.conv == ask["room"] and ask["at"] < m.id <= until and not m.raw]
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
            said, _ = A.answered(self._talk(), _question(), posts, theirs)
        except Exception as e:  # noqa: BLE001 — 못 읽은 글을 판마다 다시 읽히지 않는다. 켠 사람이 안다
            if not self._over.is_set():
                B.put(B.ASKS, key, state=B.UNREAD)
                self._unsent(key, str(e))
            return
        self._read[key] = max(theirs)
        if said:
            B.put(B.ASKS, key, state=B.YES if said == A.YES else B.NO)
        if said == A.YES:
            self._voice.say(ask["room"], BUILDS, alone=True)

    # ── 짓고 보내기 ─────────────────────────────────────────────────────────

    def _makes(self, key: str) -> None:
        ask = B.rows(B.ASKS)[key]
        try:
            made = self._builds(key, ask)
        except Exception as e:  # noqa: BLE001 — 무엇이 나든 기다리는 방과 켠 사람이 안다
            if not self._over.is_set():
                self._unsent(key, str(e))
                self._voice.say(ask["room"], NOT_BUILT.format(owner=owner_name()), alone=True)
            return
        try:
            self._sends(key, ask, made)
        except Exception as e:  # noqa: BLE001 — 켠 사람이 안다
            if not self._over.is_set():
                self._unsent(key, str(e))

    def _builds(self, key: str, ask: dict) -> N.Made:
        calls = [call.id for call in _calls(ask, shelf.read()) if call.state == "ready"]
        made = N.gather(ask["room"], calls=calls)
        B.put(B.MAILS, key, state=B.BUILDING, calls=calls, folder=made.folder.as_posix())
        if wrong := A.written(self._talk(), made.folder):
            raise Failed(A.WRONG.format(wrong="\n".join(f"- {x}" for x in wrong)))
        return made

    def _sends(self, key: str, ask: dict, made: N.Made) -> None:
        mail = N.render(made.folder)
        if mail.unreached:
            raise Failed(UNREACHED.format(names=" · ".join(mail.unreached)))
        unid = L.drafted(mail)
        confirm = L.matched(unid, mail)
        if not any(_due(call, late=True) for call in _calls(ask, shelf.read())):
            raise Failed(STOPPED)
        B.put(B.MAILS, key, state=B.SENDING)
        L.send(unid, confirm)
        B.put(B.MAILS, key, state=B.SENT)
        self._voice.say(ask["room"], SENT.format(n=len(mail.to)), alone=True)
        self._tells(TOLD_SENT.format(title=title(ask["room"]), n=len(mail.to), subject=mail.subject) + A.unseen(made.lost))

    def _brings(self, key: str, since: float) -> None:
        """켠 사람만 받겠다고 하신 회의 — 1:1 에만 드린다."""
        try:
            (said, folder), state = I.brought(key, self._talk), B.GAVE
        except Exception as e:  # noqa: BLE001 — 무엇이 나든 기다리는 사람이 안다
            said, folder, state = I.failed(key, str(e)), "", B.NOT_GIVEN
        if not self._over.is_set():
            I.done(key, since, state, folder)
            self._tells(said)

    def _unsent(self, key: str, why: str) -> None:
        mail = B.rows(B.MAILS).get(key, {})
        B.put(B.MAILS, key, state=B.UNSENT)
        told = TOLD_UNSURE if mail.get("state") == B.SENDING else TOLD_UNSENT
        self._tells(told.format(title=title(B.rows(B.ASKS)[key]["room"]), why=why) + (MADE.format(folder=mail["folder"]) if mail else ""))

    def _tells(self, text: str) -> None:
        self._voice.say(R.SELF_CHAT, text)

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
        mails = B.rows(B.MAILS)
        for key, ask in B.rows(B.ASKS).items():
            if not again and ask["state"] in (B.ASKED, B.YES) and mails.get(key, {}).get("state", B.BUILDING) == B.BUILDING:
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
    """이 회의에 물음이 섰나 — 회의록을 보낸 뒤에 다시 연 통화만 새로 묻는다."""
    same = [key for key, ask in B.rows(B.ASKS).items() if key == call.id or ask["meeting"] == meeting(call) and ask["state"] not in (B.LOST, B.UNASKED)]
    mail = B.rows(B.MAILS).get(same[-1], {}) if same else {}
    return bool(same) and (mail.get("state") != B.SENT or call.id in mail["calls"])


def _calls(ask: dict, cache: T.Cache) -> list[K.Call]:
    return [call for call in K.calls_in(ask["room"], cache.messages) if call.ended and call.mine and meeting(call) == ask["meeting"] and call.transcribed]


def listed() -> list[dict]:
    asks, mails = B.rows(B.ASKS), B.rows(B.MAILS)
    return [{"room": ask["room"], "title": title(ask["room"]), "asked": R.stamp(ask["at"]), "state": ask["state"], **{k: v for k, v in mails.get(key, {}).items() if k in ("state", "folder")}}
            for key, ask in asks.items()] + I.listed()
