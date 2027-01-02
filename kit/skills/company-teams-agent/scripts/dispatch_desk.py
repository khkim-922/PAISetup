"""들은 글을 파견마다의 줄에 세우고, 때가 되면 그 파견의 차례를 열어 끝을 맺고, 멈추라면 끊는다. 차례가 낸 답 · 여쭘 · 끝을 누구에게 보내나는 ``dispatch_deliver`` 가 든다.

부르는 꼴::

    desk = Desk(state)          # 밀린 말은 첫 ``tick`` 이 잇는다
    desk.takes(m)               # 새 글 하나 — 곧 돌아온다
    desk.tick()                 # 지켜보는 판마다 — 쪽지를 받고, 때가 된 파견의 차례를 연다
    desk.tell(text, went)       # 지휘소에 하는 프로그램의 말
    desk.quiet() · desk.close(again)      # 하는 일이 없나 · 멈춘다. ``again`` 이면 새 판이 곧 잇는다(조용할 때만 부른다). 아니면 끈 것이라 하던 것을 버린다
"""

from __future__ import annotations

import contextlib
import functools
import threading
import time
from collections.abc import Iterator
from typing import Any, NamedTuple

import agent_doorway as EN
import agent_settings as S
import agent_side as ASIDE
import dispatch_app as DA
import agent_stand as J
import dispatch_run as X
import dispatch_book as B
import dispatch_deliver as Y
import dispatch_helpers as L
import dispatch_idle as I
import dispatch_leave as E
import dispatch_note as N
import dispatch_rest as Z
import dispatch_roster as A
import dispatch_route as Q
import dispatch_scene as V
import dispatch_shared as K
import dispatch_shift as H
import dispatch_tempo as P
import dispatch_turn as D
import dispatch_words as W
import teams_cache as T
import teams_rooms as R
from agent_home import learned
from agent_intro import owner_name
from agent_lines import Lines
from agent_run import Failed
from agent_voice import FILE
from dispatch_app import TOOLS, over
from dispatch_carries import carries
from dispatch_place import NoPlace, caught_up, recalled
from dispatch_post import Post
from dispatch_sheet import BACK, MINE, MINGLES, OFFERED, OWNER, PROGRAM, WORKING, Sheet, shown, with_cells
from talk_line import CEILING_S  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

SPLIT_S = 5                   # 1:1 방과 맡은 일로 온 말은 이만큼만 기다린다 — 나눠 적는 다음 글을 함께 받되, 물은 분을 오래 세워 두지 않는다
WOKE_S = 10 * 60              # 켠 뒤 이만큼은 답이 없는 파견을 안 거둔다 — 꺼져 있던 사이의 말이 아직 이 PC 에 안 닿았을 수 있다
LEAVE_S = 120                 # 방에서 못 나왔으면 다시 해 보는 틈
SLOW_S = 90                   # 켠 사람이 시킨 차례가 이보다 길면 하고 있다고 한 번 알린다
PARTS = "저는 이만 이 방의 일을 마치고 물러나겠습니다. 감사했습니다."
IDLED = "하루 동안 할 일이 없어 저는 이만 물러나겠습니다. 감사했습니다."
STUCK = "{name} · 「{room}」에서 거뒀는데 에이전트가 방에서 나왔는지 확인하지 못했습니다. {why}\n그 방에 아직 보이면 Teams 의 참여자 목록에서 제거하실 수 있습니다."
ILL = "{name} · 「{room}」에서 답을 못 냈습니다. {why}"
ILL_HERE = "지금은 답을 못 냈습니다. {why}"
BROKEN = "파견서를 못 읽어 그 에이전트가 멈춰 있습니다({why}): {path}"
STOPPED = "멈췄습니다."
UNWRITTEN = "{name} · 「{room}」의 앞 대화가 넘길 글을 못 적었습니다({why}). 방의 글만 가지고 새 대화로 잇습니다."
RETURNED = "{name} · 「{room}」의 대화를 새 대화로 못 바꿨습니다({why}). 하던 대화로 계속합니다."
HALTED = "{owner} 님이 「{names}」의 일을 멈추라고 하셨다. 그 말은 채팅에 섰다. 자리가 나기를 기다리던 일이 있으면 맡기고, 없으면 [조용히] 만 적는다."
HALTED_JOB = "「{name}」에 맡긴 일을 멈추라고 하셔서 멈췄다. 방에는 이미 알렸다."
CUT_OFF = f"한 번에 {CEILING_S // 60}분을 넘겨 끊었습니다"
WHO_IS_IN = "명단"                     # 방에 누가 있나 묻는 일의 줄 — 차례와 따로 돈다
UNDONE = ("이번만 고친 칸", "되돌렸다")


class Batch(NamedTuple):
    """한 차례에 건넬 것 — 그 차례가 끝나면 이만큼만 장부에서 뺀다. 도는 동안 온 것은 다음 차례의 것이다."""
    due: list[dict[str, Any]]
    told: list[dict[str, Any]]
    changed: dict[str, str]
    once: dict[str, list[str]]
    by: str                   # 전하는 말이 연 차례면 누구의 허락인가
    cut: bool                 # 앞 차례가 도중에 끊겼다


class Opened(NamedTuple):
    """차례가 끝난 뒤 장부에 남길 대화."""
    session: str
    app: str
    seen: int
    asks: bool = False        # 열려 있던 여쭘을 답할 수 있는 분의 말과 함께 건넸다


class Desk:
    def __init__(self, state: dict) -> None:
        self._state, self._post, self._lines = state, Post(), Lines(S.note)
        self._held, self._doing, self._slow = threading.RLock(), {}, set()
        self._woke = time.monotonic()
        self._kept: set[str] = set()        # 새 판으로 못 넘겨 하던 대화로 잇는 파견 — 다시 뜨면 다시 해 본다
        self._ill: dict[str, str] = {}      # 파견 → 지휘소에 마지막으로 알린 까닭 — 남의 방에서 온 글마다 같은 까닭을 다시 알리지 않는다
        self._leaving: dict[str, float] = {}      # 거둔 파견 → 방에서 나가 본 때
        self._broken: dict[str, str] = {}   # 못 읽는다고 알린 파견서의 자리 → 까닭
        self.tell = self._post.tell

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message) -> None:
        if m.cmid in self._state["done"]:
            return
        conv = R.SELF_CHAT if learned(m.conv) else m.conv
        if self._to_room(m, conv) or self._summoned(m, conv):
            S.answered(self._state, m.cmid)

    def _to_room(self, m: T.Message, conv: str) -> bool:
        room = V.room_at(m, conv)
        if room is None:
            return False
        halts = Q.halts(m, room)
        busy = [x for x in halts if x.id in self._doing or B.State.of(x.id).waits]
        for sheet in busy:
            self._halt(sheet)
        for sheet in busy:
            if sheet.boss:
                B.told_to(sheet.boss, HALTED_JOB.format(name=sheet.name), "", False)
        if busy and room.command and room.command not in {x.id for x in halts}:      # 다 멈추라고 하신 것이 아니다 — 빈 자리에 미뤄 둔 일이 있을 수 있다
            self._to_hub(HALTED, names=" · ".join(x.name for x in busy))
        if not busy and (side := Q.ai_switch(m, room)):
            self._ai_switch(side)
            return True
        if not busy and self._to_offer(m, room):
            return True
        goes = [] if busy else [x for x in Q.goes_to(m, room) if x.sheet.state == WORKING]
        for sheet, now in goes:
            self._due(sheet.id, m, now)
        return bool(busy or goes)

    def _to_offer(self, m: T.Message, room: Q.Room) -> bool:
        """승인을 기다리는 파견에 켠 사람이 한 말 — 허락인지 고치라는 말인지는 지휘소의 대화가 읽는다."""
        sheet = Q.approver_of(m, room)
        if sheet is None or sheet.state != OFFERED:
            return False
        self._to_hub(W.OFFER_ANSWERED, room=sheet.room, words=m.own, id=sheet.id)
        return True

    def _ai_switch(self, target: str) -> None:
        """1:1 채팅의 좁은 낱말로 전역 AI를 바꾼다 — 모델 차례 없이 코드만으로. 지금 쪽과 같으면 전환하지 않고 지켜보는 손을 새로 띄운다(``step_aside``와 같은 길이라 옛 손은 조용할 때 비킨다)."""
        import agent_watch as AW      # ``Desk``를 거느리는 쪽이라 함수 안에서만 싣는다
        import dispatch_command as DC
        try:
            was = DA.tool_now().NAME
        except Failed as e:
            self._post.say(B.one(B.HUB), f"지금 쓰는 AI를 확인하지 못해 바꾸지 않았습니다. {e}")
            return
        current = "copilot" if was == "Copilot" else "api" if was == "Claude" else ""
        if target == current:
            try:
                AW.step_aside()
            except (Failed, OSError) as e:
                self._post.say(B.one(B.HUB), f"지켜보는 손을 새로 띄우지 못했습니다. {e}")
                return
            self._post.say(B.one(B.HUB), f"지켜보는 손을 새로 띄웁니다. AI는 {was}로 그대로 둡니다.")
            return
        try:
            here = ASIDE.sides()
        except Failed as e:
            self._post.say(B.one(B.HUB), f"{target}으로 바꾸지 않았습니다. {e}")
            return
        if not here[ASIDE.SIDES[target]].works:
            self._post.say(B.one(B.HUB), f"{target}으로 바꾸지 않았습니다. {here[ASIDE.SIDES[target]].why}")
            return
        try:
            ASIDE.change(ASIDE.SIDES[target], here)
        except Failed as e:
            self._post.say(B.one(B.HUB), f"{target}으로 바꾸지 않았습니다. {e}")
            return
        try:
            changed = DA.tool_now().NAME != was
        except Failed:
            changed = True
        if changed:
            with contextlib.suppress(Failed):
                DC.follow_app()
        self._post.say(B.one(B.HUB), f"{was}에서 {target}으로 바꿨습니다. 다음 말부터 새 쪽으로 답합니다.")

    def _summoned(self, m: T.Message, conv: str) -> bool:
        """조건을 정하는 동안 방에 먼저 들어가 둔다 — 처음 들어가는 데 몇 분이 든다. 켠 사람이 정해 둔 첫마디와 그림이 있으면 들어가자마자 올린다."""
        if not (whom := V.summoned(m, conv)):
            return False
        name, bot = whom
        self._to_hub(W.SUMMONED, room=S.called_room(conv), words=m.own, at=R.stamp(m.at), name=name, conv=conv)
        self._lines.put(conv, functools.partial(J.stand, bot, conv))
        if text := EN.said(EN.of(name, bot, conv, EN.COMES)):
            self._post.enters(conv, bot, text)
        return True

    def _to_hub(self, text: str, **facts: str) -> None:
        """켠 사람이 다른 방에서 한 말을 지휘소의 대화에 건넨다."""
        B.told_hub(text.format(owner=owner_name() or MINE, **facts), B.BY_OWNER)

    def _due(self, id: str, m: T.Message, now: bool) -> None:
        with B.edit(id) as state:
            if m.at >= state.since:
                state.due.append({"id": m.id, "now": now, "came": time.time()})

    def _halt(self, sheet: Sheet) -> None:
        with B.edit(sheet.id) as state:
            state.due, state.told, state.unsaid = [], _unread(state.told), []
        if not self._stop(sheet.id, X.STOPPED):
            self._post.say(sheet, STOPPED)

    def _stop(self, id: str, how: str) -> bool:
        with self._held:
            doing = self._doing.get(id)
        if doing:
            doing.stop(how)
        return bool(doing)

    def _dropped(self, id: str, ended: bool = False) -> None:
        """더 듣지 않는 파견 — 하던 것도, 기다리던 말도, 못 올린 글도 버린다. 다시 켜거나 깨운 뒤에 그때의 말이 나가지 않는다. 일을 마친 파견(``ended``)의 끝 글은 마저 올린다."""
        if not self._stop(id, X.OFF):               # 도는 차례는 앱이 정말 꺼진 다음 판에 버린다 — 거두는 쪽이 그것을 보고 폴더를 걷는다
            B.forget(id, ended)

    # ── 때 ───────────────────────────────────────────────────────────────

    def tick(self) -> None:
        sheets, broken = B.every_and_broken()
        self._tell_broken(broken)
        cfg = S.config()
        for sheet in sheets:
            self._notes(sheet)
            if sheet.state == OFFERED and not sheet.boss and V.stands(sheet, cfg):
                self._offers(sheet)
            elif sheet.state != WORKING or not V.stands(sheet, cfg):
                self._dropped(sheet.id, sheet.state == BACK)
                if sheet.state == BACK:
                    self._leaves(sheet)
            else:
                self._enters(sheet)
                self._looks(sheet)
                if not self._lines.busy(sheet.id):
                    self._open(sheet)
        self._write_steps()
        self._tell_slow()

    def _enters(self, sheet: Sheet) -> None:
        """새로 보낸 파견의 첫마디와 그림 — 첫 차례의 글보다 먼저 줄에 선다."""
        if not B.State.of(sheet.id).enters:
            return
        with B.edit(sheet.id) as state:
            state.enters = False
        if text := EN.said(EN.of(sheet.name, sheet.bot, sheet.conv, EN.COMES)):
            self._post.enters(sheet.conv, sheet.bot, text, sheet)

    def _offers(self, sheet: Sheet) -> None:
        """일하던 파견이면 멈추고 여쭌다. 앞 조건으로 받은 말과 못 올린 글은 버린다."""
        if B.State.of(sheet.id).offered:
            return
        self._stop(sheet.id, X.OFF)
        with B.edit(sheet.id) as state:
            state.offered, state.due, state.unsaid = True, [], []
        self._post.say(sheet, W.offer(sheet, owner_name() or MINE, *carries(sheet), A.present(sheet, state.people, state.first, state.unseen, state.homes)))

    def _leaves(self, sheet: Sheet) -> None:
        """거둔 파견은 하던 차례가 끝나고 인사와 끝 글이 다 오른 뒤에 방에서 나간다 — 먼저 나가면 그 글을 올리러 다시 들어간다."""
        if sheet.boss:                              # 방의 앱은 맡긴 파견의 것이다
            return
        state = B.State.of(sheet.id)
        if state.parting:
            return self._parts(sheet)
        if state.leaves and not state.unsaid and not self._lines.busy(sheet.id) and time.time() - self._leaving.get(sheet.id, 0) > LEAVE_S:
            self._lines.put(sheet.id, functools.partial(self._leave, sheet))

    def _parts(self, sheet: Sheet) -> None:
        """방에서 말한 적이 있는 파견만 인사한다. 할 일이 없어 저절로 물러나면 말한 적이 없어도 까닭을 남긴다 — 시킨 사람 없이 나가는 것이라 방에서는 왜
        나갔는지 알 길이 없다. 앱이 이미 빠진 방에 올리면 다시 들어간다."""
        with B.edit(sheet.id) as state:
            state.parting = False
        if (state.posts or state.idled) and not (sheet.boss or sheet.rehearsal) and J.there(sheet.bot, sheet.conv):
            if text := _farewell(sheet, state):
                self._post.leaves(sheet, text)

    def _leave(self, sheet: Sheet) -> None:
        got = E.leave(sheet)
        self._leaving[sheet.id] = time.time()
        with B.edit(sheet.id) as state:
            state.leaves = state.leaves - 1 if got.state == "busy" else 0
        if got.state != "gone" and not state.leaves:
            self.tell(STUCK.format(name=sheet.name, room=sheet.room, why=got.why))

    def _looks(self, sheet: Sheet) -> None:
        """말이 온 방에 누가 드나들었나 본다. 차례를 기다리게 하지 않는다 — 새로 온 이는 이미 기본 줄로 대한다."""
        line, state = f"{sheet.id} {WHO_IS_IN}", B.State.of(sheet.id)
        if not self._lines.busy(line) and A.due(sheet, state) and _ripe(sheet.id, state):      # 듣고만 넘기는 이야기로는 안 묻는다
            self._lines.put(line, functools.partial(self._look, sheet.id))

    def _look(self, id: str) -> None:
        if news := A.refreshed(id):
            self.tell(news)

    def _open(self, sheet: Sheet) -> None:
        id, state = sheet.id, B.State.of(sheet.id)
        if state.waits and _ripe(id, state) or state.renew and state.session:
            self._lines.put(id, functools.partial(self._turn, id))
        elif Z.due(state):
            self._lines.put(id, functools.partial(self._rest, id))
        elif time.monotonic() - self._woke > WOKE_S and I.due(sheet, state):
            self._lines.put(id, functools.partial(self._retire, sheet))

    def _tell_broken(self, now: dict[str, str]) -> None:
        for path, why in now.items():
            if self._broken.get(path) != why:
                self.tell(BROKEN.format(path=path, why=why))
        self._broken = now

    def _notes(self, sheet: Sheet) -> None:
        """파견서를 고친 쪽지는 파견서와 한 잠금 안에서 적혀, 여기서도 그 잠금을 쥐고 읽는다."""
        if not any((B.folder(sheet.id) / N.NOTES).glob("*.json")):
            return
        with B.writing(), N.taken(sheet.id) as notes, B.edit(sheet.id) as state:
            for note in notes:
                N.applied(state, note)
        if any(note.stop for note in notes):
            self._stop(sheet.id, X.OFF)

    def _write_steps(self) -> None:
        """도는 차례마다 지금 하는 일을 장부에 적는다 — 현황을 보는 명령은 다른 프로그램이라 이 기억을 못 본다."""
        with self._held:
            steps = {id: {"what": x.doing, "since": x.since} for id, x in self._doing.items() if x.doing}
        for id, step in steps.items():
            state = B.State.of(id)
            if state.running and state.step != step:
                with B.edit(id) as state:
                    state.step = step if state.running else {}

    def _tell_slow(self) -> None:
        with self._held:
            slow = [(id, x) for id, x in self._doing.items() if id not in self._slow and x.seconds() > SLOW_S and x.busy]
        for id, doing in slow:
            self._slow.add(id)
            sheet = B.one(id)
            if sheet.listens == OWNER and not sheet.rehearsal:
                self._post.busy_with(sheet, doing.doing)

    # ── 차례 ─────────────────────────────────────────────────────────────

    def _turn(self, id: str) -> None:
        """차례 앞뒤로 넘길 때인가를 본다 — 도는 동안 바꾸셨으면 끝난 바로 뒤라야 앞의 캐시가 식기 전이다."""
        if not self._pass_on(id):
            return
        for _ in range(3):                          # 새 대화를 못 열면 하던 대화로, 앱이 그 대화를 잃었으면 새 대화로 한 번씩 더 한다
            state = B.State.of(id)
            if not state.waits or not _ripe(id, state) or not self._again(id):
                break
        self._pass_on(id)

    @contextlib.contextmanager
    def _running(self, id: str, tool: Any, told: bool) -> Iterator[X.Run]:
        """도는 동안 멈추고 끊을 수 있게 들고 있다 — ``told`` 면 오래 걸릴 때 방에 알린다."""
        doing = X.Run(tool)
        with self._held:
            self._doing[id] = doing
            (self._slow.discard if told else self._slow.add)(id)
        try:
            yield doing
        finally:
            with self._held:
                self._doing.pop(id, None)

    def _pass_on(self, id: str) -> bool:
        """넘길 때가 됐으면 이어받을 글을 받아 넘긴다 — 그 사이 멈추라고 하셨으면 거짓이다."""
        sheet, state = B.one(id), B.State.of(id)
        must = H.due(sheet, state)
        if not must and (id in self._kept or not H.outdated(state)):
            return True
        with self._running(id, TOOLS[state.app], False) as doing:
            passed = H.wrote(sheet, state, doing)
        if doing.stopping:
            if doing.stopping == X.STOPPED:
                self._post.say(sheet, STOPPED)
            return False
        if passed["why"] and not must:
            self._kept.add(id)
            S.note(f"dispatch {id} keep {passed['why']}")
            return True
        with B.edit(id) as state:
            state.passed, state.renew = passed, False
        S.note(f"dispatch {id} pass {passed['why'] or 'done'}")
        if passed["why"]:
            self.tell(UNWRITTEN.format(name=sheet.name, room=sheet.room, why=passed["why"]))
        return True

    def _rest(self, id: str) -> None:
        sheet, state = B.one(id), B.State.of(id)
        with self._running(id, TOOLS[state.app], False) as doing:
            done = Z.squeezed(H.was(sheet, state), state, doing)
        with B.edit(id) as state:
            state.rested = B.RESTED if done else B.TRIED

    def _retire(self, sheet: Sheet) -> None:
        if I.due(sheet, B.State.of(sheet.id)):      # 줄에 서는 사이에 말이 왔을 수 있다
            Y.retired(self._post, sheet, _put_away(sheet, PROGRAM, "하루 동안 할 일이 없었다", idled=True))

    def _again(self, id: str) -> bool:
        """차례 하나 — 대화를 바꿔 한 번 더 할 것이면 참."""
        with B.edit(id) as state:
            batch, state.running, state.began, state.step = _batch(state), True, time.time(), {}
        sheet, ends = B.one(id), []
        try:
            end, opened, did = self._talk(sheet, state, batch, ends)
        except (Failed, NoPlace) as e:
            end, opened, did = X.End(X.FAILED, str(e)), Opened(state.session, state.app, state.seen), False
        except BaseException:                       # 방의 글을 못 읽었다 — 다음 판에 다시 한다. 까닭은 줄(``Lines``)이 적는다
            with B.edit(id) as state:
                state.running = False
            raise
        if state.passed and end.how in (X.FAILED, X.REFUSED) and not did:
            self._stays(id, end.why)
            return True
        self._over(sheet, end, batch, opened)
        if B.helps(sheet):
            if did or end.how != X.DONE:           # 멈추라고 하셔서 열지도 않은 차례는 마친 것이 아니다
                Y.reported(sheet, end.how, _why(end), batch.by, ends)
        elif ends:
            Y.ended(self._post, sheet, ends[-1], _put_away(sheet, sheet.name, "끝나는 때가 됐다"))
        return end.how == X.NO_SESSION

    def _talk(self, sheet: Sheet, state: B.State, batch: Batch, ends: list[str]) -> tuple[X.End, Opened, bool]:
        """(끝, 그 대화, 손을 하나라도 댔나) — 답은 나오는 대로 올린다."""
        if handed_on := B.helps(sheet) and bool(batch.by or sheet.boss):
            caught_up(sheet)
        got = D.ready(sheet, state)
        scene = V.scene(sheet, state, [x["id"] for x in batch.due], got.new)
        if mingling := _mingles(sheet) and bool(batch.due) and not any(x["now"] for x in batch.due):
            scene = scene._replace(reply_to=0)      # 여러 말을 모아 읽었다 — 끝 글이 답할 글이라는 법이 없다
        asks = [x["text"] for x in state.asks] if batch.by or scene.by else []      # 다른 분의 말로 도는 차례에는 안 보인다 — 답할 수 있는 분이 아니다
        text = W.given(sheet.room, scene.text, [x["text"] for x in batch.told], [] if got.new else D.moved(batch.changed, sheet, got), asks, _cut(sheet, state, got.new) if batch.cut else "",
                       H.told(sheet, state.passed) if state.passed else "", mingling, L.standing(sheet.id), D.rows_of(sheet, scene.rows))
        gives, by = None, batch.by or scene.by
        if not B.helps(sheet) and sheet.id != B.HUB:
            gives = functools.partial(L.handed, sheet.id, batch.once, by)
            K.listed(sheet)
        now, named = B.State.of(sheet.id), []

        def opens(session: str) -> None:
            named.append(session)
            with B.edit(sheet.id) as state:
                state.talk = [got.tool.NAME, session]
        if not (scene.text or batch.told) or not now.waits:      # 그 사이 지웠거나 멈추라고 했다
            return X.End(X.DONE), Opened(state.session, got.tool.NAME, scene.upto), False
        with self._running(sheet.id, got.tool, not sheet.boss) as doing:
            end = D.go(sheet, state, got, doing, text, scene.pictures, by, functools.partial(Y.answered, self._post, sheet, got.place, scene, ends, handed_on, gives, by), opens,
                       functools.partial(self._midway, sheet, doing))
        return end, Opened((named or [state.session])[-1], got.tool.NAME, scene.upto, bool(asks)), bool(doing.touched or doing.answers)

    def _stays(self, id: str, why: str) -> None:
        """새 대화가 안 열렸다 — 앞 대화가 그대로 있으니 파견서를 하던 앱과 모델로 되돌린다."""
        with B.writing():
            sheet, state = B.one(id), B.State.of(id)
            old = H.was(sheet, state)
            if (old.app, old.model) != (sheet.app, sheet.model):
                B.write(old, PROGRAM, f"새 대화를 못 열어 하던 앱과 모델로 되돌렸다: {why}")
        with B.edit(id) as state:
            state.passed, state.running = {}, False
        self._kept.add(id)
        self.tell(RETURNED.format(name=sheet.name, room=sheet.room, why=why))

    def _over(self, sheet: Sheet, end: X.End, batch: Batch, opened: Opened) -> None:
        S.note(f"dispatch {sheet.id} {end.how} {end.why}".rstrip())
        with B.edit(sheet.id) as state:
            state.running = False
            if end.how == X.NO_SESSION:
                state.session, state.passed = "", {}
                return
            old = (state.app, state.session) if state.passed else None
            _done(state, batch, opened.seen, end.how == X.DONE)
            if opened.asks and end.how == X.DONE:
                state.asks = [x for x in state.asks if x.get("at", 0) >= state.began]      # 건넨 말로 풀렸는지는 그 대화가 갈랐다 — 안 풀린 것은 이 차례에 다시 적었다
            if end.opened:
                state.edition = state.edition if opened.session == state.session else H.edition()
                state.session, state.app, state.model, state.effort, state.passed, state.last, state.rested = opened.session, opened.app, sheet.model, sheet.effort, {}, time.time(), ""
            open_asks = bool(state.asks)
        if end.opened and old:
            over(TOOLS[old[0]], old[1])             # 데워 두던 앞 대화를 놓는다
        if batch.once and (end.how == X.STOPPED or not open_asks):      # 여쭌 것이 열려 있으면 허락을 받아 이어 할 일이 남았다 — 그것이 닫히는 차례가 되돌린다
            self._undo(sheet.id, batch.once)
        if end.how == X.STOPPED:
            self._post.say(sheet, STOPPED)
        elif end.how not in (X.DONE, X.OFF):
            self._failed(sheet, _why(end))
        else:
            self._ill.pop(sheet.id, None)

    def _undo(self, id: str, once: dict[str, list[str]]) -> None:
        with B.writing():
            sheet = B.one(id)
            now = shown(sheet)
            back = {cell: old for cell, (old, new) in once.items() if now[cell] == new}
            if back:
                B.write(with_cells(sheet, [f"{cell}={old}" for cell, old in back.items()])[0], PROGRAM, f"{' '.join(UNDONE)}: {' · '.join(back)}")
        with B.edit(id) as state:
            state.once = {k: v for k, v in state.once.items() if once.get(k) != v}
            state.changed |= dict([UNDONE]) | back if back else {}

    def _failed(self, sheet: Sheet, why: str) -> None:
        """켠 사람이 물은 자리면 물을 때마다 거기서 답한다 — 말이 없으면 못 들은 줄 안다. 방의 대화가 맡긴 일이면 그 대화가 알린다."""
        if sheet.boss:
            return None
        if sheet.listens == OWNER or sheet.conv == R.SELF_CHAT:
            return self._post.say(sheet, ILL_HERE.format(why=why))
        if self._ill.get(sheet.id) == why:
            return
        self._ill[sheet.id] = why
        self.tell(ILL.format(name=sheet.name, room=sheet.room, why=why))

    # ── 도중의 말 ───────────────────────────────────────────────────────────────

    def _midway(self, sheet: Sheet, doing: X.Run, text: str) -> None:
        """일을 시작하며 하는 한마디와 긴 일의 큰 마디 — 언제 적을지는 그 대화가 표지로 정한다. 이것이 섰으면 하고 있다는 알림은 필요 없다. 다른 방에는
        파일을 안 붙인다 — 연 폴더의 것인지는 끝 글에서만 가른다."""
        lines = W.milestones(text)
        for line in lines if sheet.conv == R.SELF_CHAT else filter(None, (FILE.sub("", x) for x in lines)):
            with self._held:
                self._slow.add(sheet.id)
            self._post.midway(sheet, line, lambda: self._doing.get(sheet.id) is doing and not doing.stopping)

    # ── 나가기 ────────────────────────────────────────────────────────────

    def quiet(self) -> bool:
        return self._lines.quiet() and self._post.quiet()

    def close(self, again: bool = False) -> None:
        ids = [] if again else [x.id for x in B.every()]
        for id in ids:
            self._dropped(id)
        self._lines.close()
        for id in ids:                              # 멈추는 사이에 선 것까지
            self._dropped(id)
        self._post.close()


def _farewell(sheet: Sheet, state: B.State) -> str:
    """나가며 방에 올릴 글 — 저절로 물러나는 까닭, 그리고 켠 사람이 정해 둔 퇴장 대사와 그림. 정해 둔 대사가 없고 그 대화가 인사를 안 했으면 짧은 인사다."""
    cue = EN.Cue() if state.plain else EN.of(sheet.name, sheet.bot, sheet.conv, EN.GOES)
    own = IDLED if state.idled else "" if state.bade or cue.line else PARTS
    return "\n".join(filter(None, (own, EN.said(cue))))


def _put_away(sheet: Sheet, by: str, why: str, idled: bool = False) -> str:
    """일이 끝난 파견을 거두고 안 합친 채 남긴 고침의 자리를 낸다 — 앱이 다 끝난 뒤에 부른다: 도는 동안은 그 앱이 일하는 폴더를 쥐고 있다."""
    L.dismissed(sheet.id)
    kept = recalled(sheet, by, why)
    with B.edit(sheet.id) as state:
        state.goes_out(idled)
    return kept


def _why(end: X.End) -> str:
    return CUT_OFF if end.how == X.TOO_LONG else end.why


def _mingles(sheet: Sheet) -> bool:
    """이야기의 속도에 맞춰 끼는 방인가 — 맡은 일이 있는 파견과 1:1 방은 온 말마다 답할 자리라 아니다."""
    return sheet.listens == MINGLES and V.crowd(sheet.conv)


def _ripe(id: str, state: B.State) -> bool:
    if any(x["wakes"] for x in state.told) or any(x["now"] for x in state.due):
        return True
    sheet, silent = B.one(id), time.time() - max(x["came"] for x in state.due)
    if _mingles(sheet):
        return P.due(V.said(sheet.conv), min(x["id"] for x in state.due) / 1000, silent)
    return silent >= SPLIT_S


def _batch(state: B.State) -> Batch:
    """허락한 사람이 다른 말은 한 차례에 섞지 않는다: 차례의 권한이 하나다. 아무도 안 연 말은 어느 차례에나 곁들인다."""
    first = B.BY_OWNER if state.due else next((x["by"] for x in state.told if x["wakes"]), "")
    told = [x for x in state.told if x["by"] in ("", first)]
    by = next((x["by"] for x in told if x["wakes"]), "")
    return Batch(list(state.due), told, dict(state.changed), dict(state.once), by, state.running)


def _cut(sheet: Sheet, state: B.State, new: bool) -> str:
    """앞 차례가 끊겼다는 말 — 새 대화는 그 차례가 한 일을 모르니 기록의 자리를 함께 댄다."""
    record = TOOLS[state.talk[0]].record(state.talk[1]) if new and state.talk and not sheet.fenced else None
    return W.CUT.format(record=W.CUT_RECORD.format(path=record.as_posix()) if record else "")


def _unread(told: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """맡긴 일의 결과와 앞의 사정은 여기에만 있다 — 멈추거나 답을 못 낸 차례의 것도 버리지 않고, 다음에 여는 차례가 읽게 둔다."""
    return [{**x, "wakes": False} for x in told if x.get("report") or x.get("stays")]


def _done(state: B.State, batch: Batch, seen: int, read: bool) -> None:
    left = [x for x in state.told if x not in batch.told]
    state.due, state.told = [x for x in state.due if x not in batch.due], [*(x for x in ([] if read else _unread(batch.told)) if x not in left), *left]
    state.changed, state.seen = {k: v for k, v in state.changed.items() if batch.changed.get(k) != v}, seen
