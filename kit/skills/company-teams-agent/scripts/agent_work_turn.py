"""줄에 선 말 하나를 하는 손 — 읽어서 고르는 말이면 고르고(``agent_work_asking``), 아니면 대화에 넘겨 끝까지 보고 온 답을 방에 올리고, 「멈춰」로 끊기면 하던 것을 알리며 맺는다(문구는 ``agent_work_words``). 말 하나가 차례 하나다.

부르는 꼴::

    turns = Turns(floor, asking, pass_on, ask_bot, take, shared, ear)      # 줄이 부를 손으로 저를 건다(``floor.turn``). ``pass_on(m)`` 은 방의 설정을 두고 한 말을 가벼운 답에, ``ask_bot`` 은
                                      # 대화가 적은 부탁과 함께 하는 일을 다른 분의 에이전트에 넘기는 손(``agent_link.Links.ask``), ``shared()`` 는 지금 함께 하는 일들의 글,
                                      # ``ear`` 는 맡겨 둔 일들을 대고 대화가 그 일에 전하는 표지를 따르는 귀(``agent_owner_ear``)
    turns.take(work)                  # 기다리는 말 하나

- 도중에 멈춘 일이 있는 방(``halted``)의 다음 말은 보기만 하는 차례로 넘긴다 — 어디까지 됐는지 묻는 말에 멈춘 일이 이어지면, 되돌릴 수 없는 일을 사람이 막은 뒤에 하게 된다.
  일을 시키는 말이라고 대화가 답할 때만 같은 말을 도구와 함께 다시 준다
- PC 의 창에서 하던 대화를 이을 때는 늘 복제한 것에 넘긴다 — 한 대화에 두 자리가 적으면 엉킨다. 창이 아직 그 일을 하는 중이면 그렇다고 알리고, 사용자가 그래도
  이으라고 다시 말한 뒤에만 복제한다
- 넘기기 전에 받은 말로 적는다. 프로그램이 죽었다 살아나도 넘긴 말은 다시 넘기지 않는다(``agent_work_back``)
- 대화가 답 대신 돌려준 표지는 방에 놓지 않고 따른다 — 누가 할지를 두고 한 말이라면 다시 읽어 줄의 맨 앞에 세우고, 방의 다른 글을 짚은 말이라면 그 글들과 함께 다시 주고, 에이전트의 이름이나 끄기 같은 방의 설정이라면 그것을 바꾸는 가벼운 답에 넘긴다
- 채팅하다 넘어온 뒤의 첫 말에는 그동안 에이전트와 오간 말을 함께 싣는다 — 사용자에게는 한 대화다
- 앞 답의 파일이나 글이 방에 못 섰으면 다음 말과 함께 대화에 댄다 — 대화는 올렸다고 알고 있다
- 쉬는 동안 요약해 둔 대화(``agent_work_squeeze``)의 첫 말에는 방에 올린 마지막 답을 그대로 싣는다 — 「응 보내」가 요약이 흘린 것을 두고 한 승낙이 되지 않게
- 앱을 옮긴 뒤의 첫 말에는 그동안 방에서 오간 말을 함께 싣는다. 넘길 글의 꼴은 ``agent_work_told`` 가 든다
"""

from __future__ import annotations

import functools
import math
import pathlib
import time
from collections import deque
from collections.abc import Callable

import agent_chatted as CH
import agent_link_words as LW
import agent_marks as M
import agent_pictures as I
import agent_run as B
import agent_settings as S
import agent_sheet as H
import agent_window_record as WR
import agent_windows as P
import agent_work_board as BD
import agent_work_orders as O
import agent_work_run as X
import agent_work_seats as Q
import agent_work_sense as C
import agent_work_told as A
import agent_work_tool as K
import agent_work_words as W
import teams_cache as T
import teams_send as D
from agent_charge_sheet import Wish, wishes_in
from agent_job_sheet import Share, shares_in
from agent_link_ask import Favor, favors_in, has_bot, like
from agent_posts import cut
from agent_owner_ear import Ear
from agent_voice import Landed, given
from agent_work_asking import Asking, menu
from agent_work_floor import Floor, posted_in, told_earlier
from agent_work_room import HELD, READY, SQUEEZED, TALK_KEPT, WORDS_KEPT, Said, Work
from agent_work_sense import Heard
from agent_work_tool import TOOLS
from asks import work_value  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

WARNED_S = 30 * 60            # 하는 중인 창이라고 알린 말이 서는 동안 — 그 뒤에는 창이 다른 일을 하고 있을 수 있어 다시 알린다
ASKER, ANSWER, BOT = "사용자", "답", "이 에이전트가 다른 모드로 올린 글"
POSTS = 30                    # 방의 다른 글을 짚으셨을 때 함께 싣는 글의 수 — 가장 새것부터 센다
LATELY, LATELY_DAYS = 15, 7      # 말마다 함께 싣는, 그 대화가 아직 못 본 방의 글 — 수와 날
TALK_CHARS = 1500             # 앱을 옮기거나 채팅하다 넘어올 때 함께 싣는 글 하나의 끝


class Turns:
    def __init__(self, floor: Floor, asking: Asking, pass_on: Callable[[T.Message], None], ask_bot: Callable[[str, str, T.Message, Favor | Share], str],
                 take: Callable[[str, Wish, str], str], shared: Callable[[], str], ear: Ear) -> None:
        self._floor, self._asking, self._pass_on, self._ask_bot, self._take, self._shared, self._ear = floor, asking, pass_on, ask_bot, take, shared, ear
        self._shown: dict[str, I.Shown] = {}          # 방마다 지금 차례의 그림
        floor.turn = self.take

    # ── 말 하나 ─────────────────────────────────────────────────────────────

    def _read(self, work: Work) -> tuple[Said, Heard] | None:
        """줄의 맨 앞 말과 그 뜻 — 읽는 사이 고치셨으면 고친 말로 다시 읽는다. 할 말이 없으면 None."""
        while True:
            with self._floor.held:
                said = next((x for x in work.waiting if x.state != HELD), None)
                if said is None or not work.tool:
                    return None
                if D.by_hand(said.m.id):           # 받을 때는 아직 적히기 전이었다
                    work.waiting.remove(said)
                    return self._floor.save(work)
                scene, seat = self._floor.scene(work), work.seat
            heard = Heard(job=True) if said.state == READY else said.heard if said.heard and not work.asking else C.read(Q.ears(seat), said.m, scene)
            with self._floor.held:
                if said in work.waiting:
                    return said, heard

    def take(self, work: Work) -> None:
        got = self._read(work)
        if got is None:
            return
        said, heard = got
        if work.asking:
            said = self._asking.replied(work, said, heard)
        elif heard.unsure:
            return self._asking.which(work, said)
        elif heard.chooses:
            said = self._asking.repick(work, said, heard)
        if said:
            self._run(work, said)

    def _run(self, work: Work, said: Said) -> None:
        m = said.m
        with self._floor.held:
            if said not in work.waiting:
                return
            work.waiting.remove(said)
            work.now, work.said, work.told, work.greeted, work.run, work.looks = m, said, float(work.greeted), False, X.Run(TOOLS[work.tool]), bool(work.halted)
            work.just, work.chatted, opened = "", [], work.opened
            self._floor.save(work)
        try:
            if work.at_desk:
                self._copy_from_desk(work)
                self._floor.say(work, W.copied(work.tool, "", 0))
            with I.held(by_path=True) as self._shown[work.conv]:
                text = self._text(work, said)
                end = self._look(work, said, text) if work.halted else self._do(work, said, text)
        except (B.Failed, OSError) as e:
            end = X.End(X.FAILED, str(e))
        S.note(f"work turn {work.tool} {end.how} {work.run.seconds():.0f}초 답 {work.run.answers}")
        _learn(work.seat, end, bool(work.run.answers))
        uncopied = work.at_desk and end.how == X.FAILED      # 자리에서 여신 대화를 못 복제해 시작도 안 했다
        if work.trail and end.how in (X.REFUSED, X.FAILED) and not work.run.answers and not uncopied:
            return self._asking.fall_back(work, said, end, opened)
        self._close(work, X.End(X.FAILED, f"{W.REFUSED}({Q.name(work.seat)})") if end.how == X.REFUSED else end, uncopied)

    def _close(self, work: Work, end: X.End, uncopied: bool) -> None:
        """차례를 맺는다 — 못 마쳤으면 기다리던 말도 버리고 그것을 댄다: 앞의 일이 됐다고 치고 적은 말이다."""
        with self._floor.held:
            work.opened = work.opened or end.opened
            if end.how == X.DONE:
                work.trail = []
            elif end.how == X.NO_SESSION:
                work.forget()
            elif work.opened and not work.at_desk:
                work.halted = work.halted or end.how
            if work.said.typed and end.how == X.DONE:
                self._floor.read(work.conv, work.said.m.id)
            elif work.said.typed and end.how != X.OFF:
                self._floor.missed(work.conv)
            thrown = [] if end.how == X.DONE else self._floor.throw(work, spare=end.how == X.STOPPED)
            told = W.uncopied(end.why, work.call, thrown) if uncopied else W.ended(end, work.tool, work.called, work.run.doing, bool(work.run.answers), thrown, work.call)
            work.rest()
            self._floor.save(work)
        if told:
            self._floor.say(work, told)

    # ── 넘길 글 ─────────────────────────────────────────────────────────────

    def _told(self, work: Work, said: Said) -> str:
        text = self._lately(work, said, A.told(said.m, said.late, self._shown[work.conv]))
        if work.alone and not work.opened:
            text = A.noted(text, (A.ALONE,))
        if work.rejoined:
            text = A.noted(A.beside(text, told_earlier(work.conv, work.earlier)) if work.earlier else text, (A.REJOINED,))
        return A.bare(text, work.alone) if work.handed and said.bare else text

    def _text(self, work: Work, said: Said) -> str:
        """친 말 그대로에, 그 말만으로는 안 보이는 사실만 붙인다."""
        text = A.noted(self._told(work, said), said.notes)
        if not work.opened and not work.source and work.earlier:
            text = A.beside(text, told_earlier(work.conv, work.earlier))
        if work.refused:
            text = A.refused(text, work.refused)
        if work.moved:
            text = self._moved(work, text)
        return text

    def _moved(self, work: Work, text: str) -> str:
        """그 대화가 모르는 글들을 함께 싣는다. 방금 낸 답은 아직 방에 안 섰을 수 있어 들고 있는 것에서, 앞 판의 것은 앱의 캐시에서 찾는다."""
        was, session, knows = work.moved
        with self._floor.held:
            talk = [(ids[0] if ids else math.inf, who, words) for ids, who, words in work.talk if not set(ids) & set(knows)]
            held = {*knows, *(i for ids, *_ in work.talk for i in ids)}
        posted, names = posted_in(work.conv), S.names_of(work.conv, S.alias_of(work.conv))
        talk += [(i, ANSWER if M.by_bot(S.with_name(posted[i]), names) else ASKER, posted[i].words) for i in work.done if i not in held and i in posted]
        lines = _lines(sorted(talk, key=lambda x: x[0]))
        record = TOOLS[was].record(session) if session else None
        return A.moved(text, was, lines, record.as_posix() if record else "")

    def _last_answer(self, work: Work) -> str:
        """방에 서 있는 이 일의 마지막 답 — 프로그램이 다시 뜨면 들고 있던 답이 없다."""
        posted, names = posted_in(work.conv), S.names_of(work.conv, S.alias_of(work.conv))
        return next((M.bare(posted[i].words, names) for i in sorted(work.done, reverse=True) if i in posted and M.by_bot(S.with_name(posted[i]), names)), "")

    def _chat(self, conv: str) -> tuple[list[CH.Pair], list[tuple[int, str, str]]]:
        """채팅 모드에서 오간, 대화가 아직 모르는 말 — 장부의 짝과 (글의 id, 누가, 글)."""
        pairs, posted, names = CH.untold(conv), posted_in(conv), S.names_of(conv, S.alias_of(conv))
        return pairs, [(i, who, M.bare(posted[i].words, names)) for asked, answered, _ in pairs for i, who in ((asked, ASKER), (answered, ANSWER)) if i in posted]

    # ── 넘기고 받기 ───────────────────────────────────────────────────────────

    def _go(self, work: Work, text: str, answered: Callable[[str], None], look: bool = False) -> X.End:
        """대화에 글 하나를 넘긴다 — 막 복제한 대화의 첫 글이면 그렇다는 것과 이 방에서 앞서 적으신 말을 함께 싣는다."""
        source, voice = "" if work.opened else work.source, self._floor.voice
        pairs, chat = self._chat(work.conv)
        with self._floor.held:
            wrong = list(work.unposted)
            last = next(((ids, words) for ids, who, words in reversed(work.talk) if who == ANSWER), ([], ""))
        if going := [A.GOING] if not last[0] and given(last[1])[1] and voice.busy(work.conv) else []:
            S.note("work told file still going")
        text, board = self._with_board(work, text)
        text = A.unposted(text, [*wrong, *going]) if wrong or going else text
        text = A.chatted(text, _lines(chat)) if chat else text
        text = A.noted(text, (shared,)) if (shared := self._shared()) else text
        if work.squeezed == SQUEEZED:      # 자리를 알리는 글을 첫 말에 실은 대화는 요약이 그 글을 흘렸을 수 있다
            text = TOOLS[work.tool].opening(True) + A.squeezed(text, work.replied or self._last_answer(work))
        pictures = [p for p in self._shown[work.conv].paths if str(p) in text]      # 답을 고쳐 달라는 말처럼 그림을 안 든 글에는 다시 안 붙인다
        end = work.run.go(work.session, not work.opened, A.copied(text, list(work.words)) if source else text, folder_for(work.folder), answered, look, source, work.model,
                          functools.partial(self._named_by_tool, work), pictures)
        work.opened = work.opened or end.opened
        if work.opened and end.how not in (X.REFUSED, X.NO_SESSION):      # 안 열렸으면 다음 말과 함께 다시 싣는다
            work.moved, work.rejoined, work.refused, work.squeezed, work.unposted, work.board = None, False, "", "", work.unposted[len(wrong):], (work.session, board)
            if chat:
                CH.told(work.conv, pairs)
                with self._floor.held:
                    known = {i for ids, *_ in work.talk for i in ids}
                    work.chatted = [*work.chatted, *pairs]
                    work.talk.extend(([i], who, words) for i, who, words in chat if i not in known)
        return end

    def _with_board(self, work: Work, text: str) -> tuple[str, str]:
        """(맡겨 둔 일의 쪽지를 붙인 글, 이제 대화가 아는 쪽지) — 이 대화가 이미 아는 것과 같으면 안 붙인다. 켠 사람이 적은 말에만 붙인다: 프로그램이 넘긴 일에 낸 답의 표지는 안 듣는다."""
        session, knows = work.board
        knows = knows if work.opened and session == work.session and not work.moved and work.squeezed != SQUEEZED else ""
        if not work.said.typed:
            return text, knows
        items = self._ear.seen(work.conv)
        work.rows = [x.key for x in items]
        if (now := BD.board(items)) == knows:
            return text, knows
        return BD.beside(text, now), now

    def _named_by_tool(self, work: Work, session: str) -> None:
        """도구가 지은 번호 — 도는 도중에 프로그램이 죽어도 그 대화를 찾게 곧바로 적는다."""
        with self._floor.held:
            if session != work.session:
                work.session = session
                self._floor.save(work)

    def _look(self, work: Work, said: Said, text: str) -> X.End:
        """멈춘 일이 있는 방의 말 — 보기만 하는 차례로 묻고, 일을 시키는 말이라고 하면 같은 말을 도구와 함께 다시 준다."""
        got: list[str] = []
        run = work.run
        end = self._go(work, A.looking(text, work.halted, work.missed), got.append, look=True)
        if end.how == X.DONE and any(M.alone(x, A.CHOOSES) for x in got):
            return self._to_choice(work, said, end)
        if end.how == X.DONE and any(M.alone(x, A.SETS) for x in got):
            return self._to_settings(work, said, end)
        if end.how == X.DONE and any(M.alone(x, A.POINTS) for x in got):
            text, got = self._with_room(work, said), []
            end = self._go(work, A.looking(text, work.halted, work.missed), got.append, look=True)
        if end.how != X.DONE or not any(M.alone(x, A.GO) or A.carries(x) for x in got):
            for x in got if not (work.handed and any(M.alone(a, A.ASIDE) for a in got)) else []:
                self._answered(work, said.m, x)
            return end
        with self._floor.held:
            if run.stopping:
                return X.End(run.stopping, opened=end.opened)
            work.halted, work.missed, work.run = "", [], X.Run(TOOLS[work.tool], run.began)
            self._floor.save(work)
        return self._do(work, said, A.noted(text, (A.GOING_ON,)))

    def _do(self, work: Work, said: Said, text: str, moved: str = "", shown: bool = False) -> X.End:
        """할 일을 시킨다 — 휴대폰에서 숫자가 안 보일 파일을 건넨 답은 방에 놓지 않고 고치는 차례로 넘긴다. ``moved`` 는 이 차례에 이미 바꾼 대화의 열쇠, ``shown`` 은 방의 글을 이미 보였나."""
        m, kept, carried, asides, marks = said.m, [], [], [], []
        with self._floor.held:
            before, work.looks = work.job, False
            if not (work.job and O.BACK.fullmatch(m.own)):
                work.job = m
            self._floor.save(work)

        def answered(answer: str) -> None:
            if key := A.carries(answer):
                carried.append(key)
            elif work.handed and M.alone(answer, A.ASIDE):
                asides.append(answer)
            elif A.marks(answer) and not (work.run.touched and A.unmarked(answer)):      # 일을 하고 낸 답이면 표지만 뺀다 — 같은 일을 다시 시키지 않는다
                marks.append(answer)
            else:
                kept.append(answer) if _blank(answer) or not work.halted and _botless(m.conv, answer) else self._answered(work, m, answer)
        end = self._go(work, text, answered)
        if carried and end.how == X.DONE:
            work.job = before                      # 다른 대화로 갈 말이다 — 이 대화의 마지막 일은 그대로다
            return self._carry(work, said, carried[-1], moved)
        if marks and end.how == X.DONE:
            work.job = before
            if M.alone(marks[-1], A.CHOOSES):
                return self._to_choice(work, said, end)
            if M.alone(marks[-1], A.SETS):
                return self._to_settings(work, said, end)
            if not shown:
                return self._do(work, said, self._with_room(work, said), moved, shown=True)
            self._answered(work, m, marks[-1])
        if asides:
            work.job = before                      # 다른 대화로 갈 말이다 — 이 대화의 마지막 일은 그대로다
        elif end.how not in (X.REFUSED, X.FAILED) or work.run.touched:      # 손도 못 댄 말은 오간 말이 아니다 — 다시 시킬 말이다
            work.words.append(m.words)
            self._keep(work, work.tool, ASKER, m.words)([m.id], [])
        return self._mend(work, m, kept, end) if kept else end

    def _to_choice(self, work: Work, said: Said, end: X.End) -> X.End:
        """대화가 누가 할지를 두고 한 말이라고 돌려줬다 — 다시 읽어 줄의 맨 앞에 세운다. 일로 읽히거나 이미 따른 말이면 그렇다고 알려 대화에 한 번 더 주고, 그래도 돌아오면 고르실 수 있는 것과 하지 않은 말을 댄다."""
        with self._floor.held:
            scene = self._floor.scene(work)._replace(when=C.WORKING, doing="", just=work.just)
        if A.NOT_CHOICE in said.notes:
            self._floor.say(work, W.choices(*menu(work.seat), asking=False) + W.dropped([said.m.words]))
            return end
        heard = Heard(job=True) if A.PICKED in said.notes else C.read(Q.ears(work.seat), said.m, scene, sure=True)
        if not (heard.chooses or heard.unsure):
            heard, said = Heard(job=True), said._replace(notes=(*said.notes, A.NOT_CHOICE))
        with self._floor.held:
            if work.run.stopping:
                return X.End(work.run.stopping, opened=end.opened)
            work.waiting.appendleft(said._replace(state="", heard=heard))
            self._floor.save(work)
        self._floor.next(work)
        if work.ending:
            self._floor.later(work, self._floor.end)
        return end

    def _to_settings(self, work: Work, said: Said, end: X.End) -> X.End:
        """방의 설정을 두고 한 말이라고 돌려줬다 — 그것을 바꾸는 가벼운 답에 넘긴다. 거기서 설정이 아니라고 되돌아온 말이면 무엇을 바꿀지 여쭌다."""
        if A.NOT_SETTING in said.notes:
            self._floor.say(work, W.WHICH_SETTING)
        else:
            self._pass_on(said.m)
        return end

    def _with_room(self, work: Work, said: Said) -> str:
        """같은 말에 이 방에 최근 선 글을 함께 싣는다 — 업무 모드로 올린 글은 대화가 이미 안다."""
        posts, who = self._posts(said.m)
        return A.room(A.told(said.m, said.late, self._shown[work.conv]), posts[-POSTS:], who)

    def _lately(self, work: Work, said: Said, text: str) -> str:
        """이 대화에 지난번에 넘긴 말 뒤로 방에 선 글을 붙인다 — 못 본 글이 있는 줄을 대화는 모른다. 새 대화에는 마지막 글들이다. 채팅 모드에서 오간 말은 따로 싣는다(``_go``)."""
        posts, who = self._posts(said.m)
        given = 0 if not work.opened or work.moved else max((m.id for m in posts if m.id in work.done and m.id < said.m.id), default=0)
        since, apart = max(given, said.m.id - LATELY_DAYS * 86400 * 1000), {i for asked, answered, _ in CH.untold(work.conv) for i in (asked, answered)}
        posts = [m for m in posts if since < m.id < said.m.id and m.id not in apart][-LATELY:]
        return A.room(text, posts, who, asked=False) if posts else text

    def _posts(self, now: T.Message) -> tuple[list[T.Message], Callable[[T.Message], str]]:
        """(이 방에 선 다른 글 — 업무 모드로 올린 것은 뺀다, 그 글이 누구의 것인가)."""
        names = S.names_of(now.conv, S.alias_of(now.conv))
        return ([m for i, m in sorted(posted_in(now.conv).items()) if i != now.id and not M.of_work(S.with_name(m), names)],
                lambda m: BOT if M.by_bot(S.with_name(m), names) else ASKER if m.mine else m.sender)

    def _mend(self, work: Work, m: T.Message, kept: list[str], end: X.End) -> X.End:
        """붙들어 둔 답(``kept``)을 대화에 한 번 돌려주어 고친 답을 놓는다 — 고치다 멈췄거나 못 고쳤으면 붙들어 둔 답을 그렇다는 말과 함께 놓는다. 못 고친 것은 일을 못 마친 것이
        아니다."""
        again: list[str] = []
        if end.how == X.DONE:
            files, botless = (list(dict.fromkeys(x for said in kept for x in of(said))) for of in (_blank, functools.partial(_botless, m.conv)))
            mended = self._go(work, "\n\n".join([*([H.FIX.format(files="\n".join(files))] if files else []), *([A.no_bot(botless)] if botless else [])]), again.append)
            end = end if mended.how in (X.FAILED, X.NO_SESSION) else mended
        for said in [x for x in again if x] or kept:
            self._answered(work, m, H.warned(said, _blank(said)))
        return end

    def _answered(self, work: Work, m: T.Message, said: str) -> None:
        said, over = A.over(A.unmarked(said))
        said, marks = BD.marks_in(said)
        said, shares = shares_in(said)
        said, wishes = wishes_in(said)
        said, favors = favors_in(said)
        favors = [*shares, *favors]
        stopped = work.halted and (favors or any(not w.report for w in wishes))      # 결과를 전하는 것은 멈춘 일을 잇는 것이 아니다
        told = [*self._ear.obey(marks, work.rows, work.said), *([LW.HALTED] if stopped else (x for f in favors if (x := self._ask_bot(work.conv, work.session, m, f)))),
                *(x for w in wishes if (w.report or not stopped) and (x := self._take(work.conv, w, work.errand)))]
        work.replied = said = "\n\n".join(filter(None, (said, *told))) or (W.PASSED if marks else "")
        with self._floor.held:
            work.unposted += [A.SAID_AFTER.format(text=x) for x in told]
            among = bool(work.waiting)
            if over and not among and not work.ending:
                work.ending = True
                self._floor.later(work, self._floor.end)
        if said or not (over or favors or wishes):
            self._floor.ask(work, said or W.NO_ANSWER.format(asked=W.short(m.words)), m.id if among else 0, went=self._keep(work, work.tool, ANSWER, said))

    def _keep(self, work: Work, tool: str, who: str, words: str) -> Landed:
        """이 일로 오간 글이다 — 다른 앱으로 옮기실 때 싣는다. 방에 선 id 는 낸 것을 불러 적는다: 그 사이 앱을 옮기셨어도 두고 온 대화가 이미 아는 글이다."""
        told: list[int] = []
        with self._floor.held:
            work.talk.append((told, who, words))

        def went(ids: list[int], wrong: list[str]) -> None:
            with self._floor.held:
                work.unposted += wrong
                told.extend(ids)
                work.done = sorted({*work.done, *ids})[-TALK_KEPT:]
                if tool in work.away:
                    work.away[tool]["knows"] += ids
                self._floor.save(work)
        return went

    # ── 다른 대화로 바꾸어 잇기 ──────────────────────────────────────────────────

    def _carry(self, work: Work, said: Said, key: str, moved: str) -> X.End:
        """대화가 고른 PC 의 대화(``key``)로 바꾸어 같은 말을 넘긴다. 창의 대화로 바꾼 뒤에는 또 안 바꾼다. 창이 아직 하는 중이면 알리고 만다 — 같은 창을 사용자가 다시 짚은 뒤에만 잇는다."""
        m, nth = said.m, A.in_room(key)
        if nth and not moved and nth <= len(work.earlier):
            row = work.earlier[nth - 1]
            return self._carried(work, said, row["tool"], functools.partial(self._go_back, work, row), key)
        window = None if nth or moved and not A.in_room(moved) else P.find(key)
        if window is None:
            work.refused = A.NO_WINDOW
            self._floor.say(work, W.NO_WINDOW)
            return X.End(X.DONE)
        told, told_at = work.warned
        if window.state in WR.LIVE and (told != window.key or time.time() - told_at > WARNED_S):
            work.warned, work.refused, work.words = (window.key, time.time()), window.state, deque([*work.words, m.words], WORDS_KEPT)
            self._floor.say(work, W.still_there(window.title if work.alone else "", window.waits if window.state == WR.WAITS else "", work.call))
            return X.End(X.DONE)

        def switch() -> None:
            self._copy(work, window.tool, window.session, window.folder, window.model)
            work.warned, work.told = ("", 0.0), work.told or work.run.seconds()      # 잇는다고 말했으니 받았다는 말은 따로 안 한다
            self._floor.say(work, W.copied(window.tool, window.where, window.size))
        return self._carried(work, said, window.tool, switch, key)

    def _carried(self, work: Work, said: Said, tool: str, switch: Callable[[], None], key: str) -> X.End:
        """대화를 바꾸고 같은 차례를 잇는다 — 그 사이 멈추라고 하셨으면 그만둔다."""
        try:
            TOOLS[tool].ready()
            switch()
            CH.put_back(work.conv, work.chatted)
            work.chatted = []
        except B.Failed as e:
            S.note(f"work cannot copy {e.detail}")
            work.refused = A.CANNOT_COPY
            self._floor.say(work, W.CANNOT_COPY.format(why=str(e).rstrip(".")))
            return X.End(X.DONE)
        with self._floor.held:
            if work.run.stopping:
                return X.End(work.run.stopping, opened=work.opened)
            work.run = X.Run(TOOLS[tool], work.run.began)
        text = self._told(work, said._replace(late=False, bare=False))
        return self._look(work, said, text) if work.halted else self._do(work, said, text, moved=key)

    def _go_back(self, work: Work, row: dict) -> None:
        with self._floor.held:
            self._floor.back_to(work, row)
        if not work.handed:
            self._floor.say(work, self._floor.gone_back(work, row))
        if work.at_desk:
            self._copy_from_desk(work)

    def _copy(self, work: Work, tool: str, source: str, folder: str, model: str) -> None:
        session = TOOLS[tool].copied(source)
        with self._floor.held:
            work.copy(session, tool, source, folder, model)
            self._floor.save(work)

    def _copy_from_desk(self, work: Work) -> None:
        """이 방의 대화를 자리에서 여셨던 것 — 거기서 모델을 바꾸셨을 수 있어 그 창의 기록에서 읽는다. 그 뒤에 방에서 고르셨으면 고르신 대로다."""
        window = None if work.trail else P.find(work.session)
        self._copy(work, work.tool, work.session, work.folder, window.model if window else work.model)



def _lines(talk: list[tuple]) -> list[str]:
    """오간 말을 대화에 실을 꼴로 — (언제, 누가, 글)마다 한 줄."""
    return [f"- {who}: {cut(words, TALK_CHARS)}" for _, who, words in talk]


def _learn(seat: Q.Seat, end: X.End, answered: bool) -> None:
    """이것으로 되나를 적어 둔다 — 아는 까닭(한도 · 로그인 · 연결)으로 못 했으면 그 앱이 통째로 안 되는 것이다."""
    if answered:
        Q.worked(seat)
    elif end.how == X.REFUSED:
        Q.refused(seat, W.REFUSED)
    elif end.how == X.FAILED and end.why in (why for _, why in TOOLS[seat.tool].REASONS):
        Q.app_down(seat.tool, end.why)


def _blank(said: str) -> list[str]:
    """답이 건네는 파일 가운데 휴대폰에서 숫자가 비어 보일 것."""
    return H.blank_in(given(said)[1])


def _botless(conv: str, said: str) -> list[str]:
    """답이 에이전트에게 부탁하라는 분 가운데 에이전트가 안 보이는 분."""
    return [f.who + (f"({' · '.join(near)})" if (near := like(conv, f.who)) else "") for f in favors_in(wishes_in(said)[0])[1] if not (f.withdraws or f.job or has_bot(conv, f.who))]


def folder_for(given: str = "") -> pathlib.Path:
    """일하는 자리 — 창에서 복제한 대화면 그 창의 폴더(``given``), 아니거나 없어졌으면 자리에서 쓰는 작업 폴더, 그것도 없으면 사용자의 홈."""
    return pathlib.Path(given) if given and pathlib.Path(given).is_dir() else K.folder_of(work_value())
