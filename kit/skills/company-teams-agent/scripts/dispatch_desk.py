"""들은 글을 파견마다의 줄에 세우고, 때가 되면 그 파견의 차례를 열어 끝을 맺고, 멈추라면 끊는다.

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

import agent_settings as S
import dispatch_run as X
import dispatch_book as B
import dispatch_leave as E
import dispatch_note as N
import dispatch_rest as Z
import dispatch_route as Q
import dispatch_scene as V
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
from dispatch_place import NoPlace, Place, cleared, handed
from dispatch_post import Post
from dispatch_sheet import BACK, HEAVY, MINE, MINGLES, OWNER, PROGRAM, WORKING, Sheet, shown, weighed, with_cells

SPLIT_S = 5                   # 1:1 방과 맡은 일로 온 말은 이만큼만 기다린다 — 나눠 적는 다음 글을 함께 받되, 물은 분을 오래 세워 두지 않는다
LEAVE_S = 120                 # 방에서 못 나왔으면 다시 해 보는 틈
SLOW_S = 90                   # 켠 사람이 시킨 차례가 이보다 길면 하고 있다고 한 번 알린다
NO_ONE = "「{room}」에서 {who} 님이 저를 부르셨습니다: 「{words}」\n그 방에 에이전트를 보낼까요? 맡길 일을 말씀해 주시면 보내고, 두라고 하시면 가만히 있겠습니다."
ENDED = "{name} · 「{room}」의 일을 마치고 돌아왔습니다.{report}{kept}{stays}"
STAYS = "\n에이전트는 그 방에 남아 있습니다: {why}"
STUCK = "{name} · 「{room}」에서 거뒀는데 에이전트가 방에서 나왔는지 확인하지 못했습니다. {why}\n그 방에 아직 보이면 Teams 의 참여자 목록에서 제거하실 수 있습니다."
KEPT = "\n아직 안 합친 고침이 남아 있습니다: {kept}"
ILL = "{name} · 「{room}」에서 답을 못 냈습니다. {why}"
ILL_HERE = "지금은 답을 못 냈습니다. {why}"
BROKEN = "파견서를 못 읽어 그 에이전트가 멈춰 있습니다({why}): {path}"
NOT_HANDED = "(붙이려던 파일은 이 방에 열어 두지 않은 자리에 있어 안 붙였습니다)"
STOPPED = "멈췄습니다."
CALLED_HERE = "{owner} 님이 이 방에서 부르셔서 그 일을 한다"
TALKED = ". {owner} 님과 1:1 채팅에서 하던 말의 기록: {path}"
ASKED_BY = "{name} · 「{room}」에서 여쭈었다: {text}"
SAID_THERE = "\n그 방에 적힌 말:\n{words}"
LATER = "later"               # 글을 못 읽었다 — 다음 판에 다시 한다
UNWRITTEN = "{name} · 「{room}」의 앞 대화가 넘길 글을 못 적었습니다({why}). 방의 글만 가지고 새 대화로 잇습니다."
RETURNED = "{name} · 「{room}」의 대화를 새 대화로 못 바꿨습니다({why}). 하던 대화로 계속합니다."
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


class Desk:
    def __init__(self, state: dict) -> None:
        self._state, self._post, self._lines = state, Post(), Lines(S.note)
        self._held, self._doing, self._slow = threading.RLock(), {}, set()
        self._kept: set[str] = set()        # 새 판으로 못 넘겨 하던 대화로 잇는 파견 — 다시 뜨면 다시 해 본다
        self._ill: dict[str, str] = {}      # 파견 → 마지막으로 알린 까닭 — 같은 까닭을 글마다 다시 알리지 않는다
        self._leaving: dict[str, float] = {}      # 거둔 파견 → 방에서 나가 본 때
        self._broken: dict[str, str] = {}   # 못 읽는다고 알린 파견서의 자리 → 까닭
        self.tell = self._post.tell

    # ── 듣기 ──────────────────────────────────────────────────────────────

    def takes(self, m: T.Message) -> None:
        if m.cmid in self._state["done"]:
            return
        conv = R.SELF_CHAT if learned(m.conv) else m.conv
        room = V.room_at(m, conv)
        if room is None:
            return
        busy = [x for x in Q.halts(m, room) if x.id in self._doing or B.State.of(x.id).waits]
        if busy:
            for sheet in busy:
                self._halt(sheet)
        elif goes := Q.goes_to(m, room):
            for sheet, now in goes:
                self._due(sheet.id, m, now)
        elif Q.calls_no_one(m, room):
            self._uncalled(m, conv, room.alias)
        else:
            return
        S.answered(self._state, m.cmid)

    def _due(self, id: str, m: T.Message, now: bool) -> None:
        with B.edit(id) as state:
            if m.at >= state.since:
                state.due.append({"id": m.id, "now": now, "came": time.time()})

    def _halt(self, sheet: Sheet) -> None:
        with B.edit(sheet.id) as state:
            state.due, state.told, state.unsaid = [], [], []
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
        self._stop(id, X.OFF)
        B.forget(id, ended)

    def _uncalled(self, m: T.Message, conv: str, alias: str) -> None:
        """받을 파견이 없는 부름 — 켠 사람이면 그 자리에서 보내고, 다른 분이면 지휘소에 한 번 여쭌다."""
        if not m.mine:
            return self._post.call(conv, NO_ONE.format(room=S.called_room(conv), who=V.called(m), words=m.own[:200]))
        owner, hub = owner_name(), B.State.of(B.HUB)
        record = TOOLS[hub.app].record(hub.session) if hub.session else None
        role = CALLED_HERE.format(owner=owner) + (TALKED.format(owner=owner, path=record.as_posix()) if record else "")
        with B.writing():
            sheet = weighed(Sheet(B.fresh(alias), alias, S.called_room(conv), conv, role=role, listens=OWNER), HEAVY)
            B.write(sheet, MINE, "방에서 부르셔서 보냈다")
        self._due(sheet.id, m, True)

    # ── 때 ───────────────────────────────────────────────────────────────

    def tick(self) -> None:
        self._tell_broken()
        cfg, sheets = S.config(), B.every()
        self._answer_calls(sheets)
        for sheet in sheets:
            self._notes(sheet)
            if sheet.state != WORKING or not V.stands(sheet, cfg):
                self._dropped(sheet.id, sheet.state == BACK)
                if sheet.state == BACK:
                    self._leaves(sheet)
            elif not self._lines.busy(sheet.id):
                self._open(sheet.id)
        self._tell_slow()

    def _leaves(self, sheet: Sheet) -> None:
        """거둔 파견은 하던 차례가 끝나고 끝 글이 다 오른 뒤에 방에서 나간다 — 먼저 나가면 그 글을 올리러 다시 들어간다."""
        state = B.State.of(sheet.id)
        if state.leaves and not state.unsaid and not self._lines.busy(sheet.id) and time.time() - self._leaving.get(sheet.id, 0) > LEAVE_S:
            self._lines.put(sheet.id, functools.partial(self._leave, sheet))

    def _leave(self, sheet: Sheet) -> None:
        got = E.leave(sheet)
        self._leaving[sheet.id] = time.time()
        with B.edit(sheet.id) as state:
            state.leaves = state.leaves - 1 if got.state == "busy" else 0
        if got.state != "gone" and not state.leaves:
            self.tell(STUCK.format(name=sheet.name, room=sheet.room, why=got.why))

    def _open(self, id: str) -> None:
        state = B.State.of(id)
        if state.waits and _ripe(id, state) or state.renew and state.session:
            self._lines.put(id, functools.partial(self._turn, id))
        elif Z.due(state):
            self._lines.put(id, functools.partial(self._rest, id))

    def _tell_broken(self) -> None:
        now = B.broken()
        for path, why in now.items():
            if self._broken.get(path) != why:
                self.tell(BROKEN.format(path=path, why=why))
        self._broken = now

    def _answer_calls(self, sheets: list[Sheet]) -> None:
        """안 보낸 방에서 부른 말의 여쭘은 그 방에 파견이 서면 답이 된 것이다 — 누가 어떻게 보냈든."""
        there = {x.conv for x in sheets if x.id != B.HUB and x.state != BACK}
        if any(x.get("conv") in there for x in B.State.of(B.HUB).asks):
            with B.edit(B.HUB) as state:
                state.asks = [x for x in state.asks if x.get("conv") not in there]

    def _notes(self, sheet: Sheet) -> None:
        """파견서를 고친 쪽지는 파견서와 한 잠금 안에서 적혀, 여기서도 그 잠금을 쥐고 읽는다."""
        if not any((B.folder(sheet.id) / N.NOTES).glob("*.json")):
            return
        with B.writing(), N.taken(sheet.id) as notes, B.edit(sheet.id) as state:
            for note in notes:
                N.applied(state, note)
        if any(note.stop for note in notes):
            self._stop(sheet.id, X.OFF)

    def _tell_slow(self) -> None:
        with self._held:
            slow = [(id, x) for id, x in self._doing.items() if id not in self._slow and x.seconds() > SLOW_S and x.doing]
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

    def _again(self, id: str) -> bool:
        """차례 하나 — 대화를 바꿔 한 번 더 할 것이면 참."""
        with B.edit(id) as state:
            batch, state.running = _batch(state), True
        sheet, ends = B.one(id), []
        try:
            end, opened, did = self._talk(sheet, state, batch, ends)
        except (Failed, NoPlace) as e:
            end, opened, did = X.End(X.FAILED, str(e)), Opened(state.session, state.app, state.seen), False
        except BaseException:                       # 방의 글을 못 읽었다 — 까닭은 줄(``Lines``)이 적는다
            self._over(sheet, X.End(LATER), batch, Opened(state.session, state.app, state.seen))
            raise
        if state.passed and end.how in (X.FAILED, X.REFUSED) and not did:
            self._stays(id, end.why)
            return True
        self._over(sheet, end, batch, opened)
        if ends:
            self._ended(sheet, ends[-1])
        return end.how == X.NO_SESSION

    def _talk(self, sheet: Sheet, state: B.State, batch: Batch, ends: list[str]) -> tuple[X.End, Opened, bool]:
        """(끝, 그 대화, 손을 하나라도 댔나) — 답은 나오는 대로 올린다."""
        got = D.ready(sheet, state)
        scene = V.scene(sheet, state, [x["id"] for x in batch.due], got.new)
        if mingling := _mingles(sheet) and not any(x["now"] for x in batch.due):
            scene = scene._replace(reply_to=0)      # 여러 말을 모아 읽었다 — 끝 글이 답할 글이라는 법이 없다
        text = W.given(sheet.room, scene.text, [x["text"] for x in batch.told], [] if got.new else D.moved(batch.changed, sheet, got), _cut(sheet, state, got.new) if batch.cut else "",
                       H.told(sheet, state.passed) if state.passed else "", mingling)
        now, named = B.State.of(sheet.id), []

        def opens(session: str) -> None:
            named.append(session)
            with B.edit(sheet.id) as state:
                state.talk = [got.tool.NAME, session]
        if not (scene.text or batch.told) or not (now.due or now.told):      # 그 사이 지웠거나 멈추라고 했다
            return X.End(X.DONE), Opened(state.session, got.tool.NAME, scene.upto), False
        with self._running(sheet.id, got.tool, True) as doing:
            end = D.go(sheet, state, got, doing, text, scene.pictures, batch.by or scene.by, functools.partial(self._answered, sheet, got.place, scene, ends), opens)
        return end, Opened((named or [state.session])[-1], got.tool.NAME, scene.upto), bool(doing.touched or doing.answers)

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
            if end.how == LATER:
                return
            if end.how == X.NO_SESSION:
                state.session, state.passed = "", {}
                return
            old = (state.app, state.session) if state.passed else None
            _done(state, batch, opened.seen)
            if end.opened:
                state.edition = state.edition if opened.session == state.session else H.edition()
                state.session, state.app, state.model, state.effort, state.passed, state.last, state.rested = opened.session, opened.app, sheet.model, sheet.effort, {}, time.time(), ""
        if end.opened and old:
            over(TOOLS[old[0]], old[1])             # 데워 두던 앞 대화를 놓는다
        if batch.once:
            self._undo(sheet.id, batch.once)
        if end.how == X.STOPPED:
            self._post.say(sheet, STOPPED)
        elif end.how not in (X.DONE, X.OFF):
            self._failed(sheet, end)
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

    def _failed(self, sheet: Sheet, end: X.End) -> None:
        if self._ill.get(sheet.id) == end.why:
            return
        self._ill[sheet.id] = end.why
        if sheet.listens == OWNER or sheet.conv == R.SELF_CHAT:
            return self._post.say(sheet, ILL_HERE.format(why=end.why))
        self.tell(ILL.format(name=sheet.name, room=sheet.room, why=end.why))

    # ── 답 ───────────────────────────────────────────────────────────────

    def _answered(self, sheet: Sheet, place: Place, scene: V.Scene, ends: list[str], answer: str) -> None:
        said = W.parted(FILE.sub(lambda m: m[0] if handed(sheet, place, m[1].strip(" `\"")) else f"{NOT_HANDED}\n", answer))
        if said.text:
            self._post.say(sheet, said.text, scene.reply_to)
        for text in said.asks:
            self._asked(sheet, text, scene)
        if said.ended is not None and sheet.id != B.HUB:
            ends.append(said.ended)

    def _asked(self, sheet: Sheet, text: str, scene: V.Scene) -> None:
        """켠 사람이나 제작자가 그 방에서 한 말에서 나온 여쭘이면 지휘소의 대화가 바로 읽는다 — 누구의 말인지는 ``scene`` 이 계정으로 가른 것이다."""
        told = ASKED_BY.format(name=sheet.name, room=sheet.room, text=text) + (SAID_THERE.format(words=scene.words) if scene.words else "")
        with B.edit(B.HUB) as state:
            state.told.append({"text": told, "by": scene.by, "wakes": bool(scene.words)})
        self._post.ask(sheet, text)

    def _ended(self, sheet: Sheet, report: str) -> None:
        """앱이 다 끝난 뒤에 거둔다 — 도는 동안은 그 앱이 일하는 폴더를 쥐고 있다."""
        with B.writing():
            kept = cleared(sheet)
            B.back(B.one(sheet.id), sheet.name, kept, "끝나는 때가 됐다")
        with B.edit(sheet.id) as state:
            state.leaves = B.LEAVES
        why = E.stays(sheet)
        text = ENDED.format(name=sheet.name, room=sheet.room, report=f"\n{report}" if report else "", kept=KEPT.format(kept=kept) if kept else "", stays=STAYS.format(why=why) if why else "")
        if sheet.listens != OWNER:
            return self.tell(text)
        with B.edit(B.HUB) as state:                # 켠 사람이 시킨 일이다 — 시킨 대화가 결과를 읽고 말씀드린다
            state.told.append({"text": text, "by": "", "wakes": True})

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
    return Batch(list(state.due) if by in ("", B.BY_OWNER) else [], told, dict(state.changed), dict(state.once), by, state.running)


def _cut(sheet: Sheet, state: B.State, new: bool) -> str:
    """앞 차례가 끊겼다는 말 — 새 대화는 그 차례가 한 일을 모르니 기록의 자리를 함께 댄다."""
    record = TOOLS[state.talk[0]].record(state.talk[1]) if new and state.talk and not sheet.fenced else None
    return W.CUT.format(record=W.CUT_RECORD.format(path=record.as_posix()) if record else "")


def _done(state: B.State, batch: Batch, seen: int) -> None:
    state.due, state.told = [x for x in state.due if x not in batch.due], [x for x in state.told if x not in batch.told]
    state.changed, state.seen = {k: v for k, v in state.changed.items() if batch.changed.get(k) != v}, seen
