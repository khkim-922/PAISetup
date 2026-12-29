"""부탁받는 쪽 — 켠 사람의 허락을 방에서 여쭙고, 받으면 그 부탁을 이 PC 의 정식 대화 하나에 시켜 답을 돌려보낸다. 두 PC 를 잇는 일은 ``agent_link_reach`` 가 한다.

부르는 꼴::

    doer = Doer(book, floor, settled, scope)      # ``scope(link)`` 는 함께 하는 일에 드는 부탁이면 켠 사람이 미리 허락한 범위(대화에 넘길 글), 아니면 "" — 범위가 있으면 다시 안 여쭙는다. ``settled()`` 는 켠 사람의 말을 대화가 다 읽을 때까지 기다린다. 방의 업무 모드가 무엇을 하는 중이거나 여쭙는 중이면(``floor.busy``) 기다린다 — 물음 둘이 겹치면 「응」이 어느 것의 답인지 모른다
    doer.recover()                        # 프로그램이 다시 떴다 — 도중에 끊긴 것은 다시 하지 않고 그렇다고 알린다
    doer.tick(link)                       # 온 것을 보고, 제 차례면 허락을 여쭌다
    doer.open()                           # 켠 사람이 두고 말씀하실 수 있는 부탁들(``agent_owner_ear.Open``) — 어느 것에 하신 말인지는 귀가 가른다
    doer.quiet() · doer.close()           # 도는 대화가 없나 · 도는 것을 끊고 끝낸다

허락은 여쭌 글보다 뒤에 켠 사람이 친 말만이다. 부탁의 대화는 방의 업무 모드와 따로 서서, 방에서 하던 일과 섞이지 않는다.
그 대화가 켠 사람에게 정해 달라고 하는 것은 「나에게 채팅」에서 여쭌다 — 허락을 여쭌 방은 부탁한 분도 보신다.
"""

from __future__ import annotations

import functools
import pathlib
import time
import uuid
from collections.abc import Callable, Iterable

import agent_link_book as K
import agent_link_files as F
import agent_link_words as W
import agent_marks as M
import agent_owner_ear as H
import agent_run as B
import agent_settings as S
import agent_work_run as X
import agent_work_told as A
import agent_work_tool as U
import teams_rooms as R
from asks import work_value  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from agent_lines import Lines
from agent_link_book import Book, Link
from agent_owner_ear import Open, Order
from agent_voice import given, last_at
from agent_work_floor import Floor
from agent_work_words import short

MOST_BACKS = 5                # 두 에이전트가 되묻기만 주고받으며 한도를 쓰지 않게 — 이만큼 되물었으면 물음 그대로 답으로 보낸다


class Doer:
    def __init__(self, book: Book, floor: Floor, settled: Callable[[], None], scope: Callable[[Link], str]) -> None:
        self._settled, self._scope = settled, scope
        self._book, self._floor, self._voice = book, floor, floor.voice
        self._lines = Lines(S.note)
        self._runs: dict[str, X.Run] = {}

    def recover(self) -> None:
        for link in self._book.favors():
            if not link.asks and not link.over and link.asking:
                self._ask_owner(link, link.asking)
            elif not link.asks and link.state == K.WORKING and not link.owner_asked:
                self._failed(link, W.CUT)
            elif not link.asks and link.state == K.SUBMITTED and not link.asked:      # 여쭌 글이 방에 못 섰다
                self._book.write(link, state=K.PENDING)

    # ── 온 것 ─────────────────────────────────────────────────────────────

    def tick(self, link: Link) -> None:
        if any(x["what"] == K.CANCELED for x in link.came):
            return self._withdrawn(link)
        while item := self._book.next(link):
            if not link.over and not self._took(link, item):
                break
            self._book.done(link)
        if (link.state in (K.NEW, K.PENDING, K.SUBMITTED, K.BACK) or link.waits_owner and not link.over) and time.time() - link.since > K.KEPT_S:
            self._finish(link, K.REJECTED, W.NO_ANSWER if link.state == K.BACK else W.NO_WORD if link.waits_owner else W.NO_LEAVE)
        elif link.state in (K.PENDING, K.SUBMITTED) and not S.room_of(S.config(), link.conv):
            self._finish(link, K.REJECTED, W.TURNED_OFF)
        elif link.state == K.PENDING and (scope := self._scope(link)):
            self._begin(link, W.STARTED_JOB.format(who=link.who, words=short(link.words), alias=S.alias_of(link.conv)), scope)
        elif link.state == K.PENDING:
            self._ask_leave(link)

    def _took(self, link: Link, item: K.Item) -> bool:
        """받은 것 하나를 본다 — 아직 볼 차례가 아니면 거짓."""
        if link.state == K.NEW:
            self._book.write(link, words=item["text"], session=str(uuid.uuid4()), state=K.PENDING)
            return False                               # 함께 온 파일의 자리를 허락받을 때까지 들고 있는다
        if link.unleft:
            if (words := self._book.joined(link)) is not None:      # 켠 사람이 물으신 것의 답이다 — 덧붙여 다시 여쭙는다
                self._book.write(link, words=W.WITH_ANSWER.format(words=link.words, answer=words), state=K.PENDING, asked=0)      # 답이 붙은 것은 아직 못 보셨다
            return False
        if link.state == K.BACK:
            self._start(link, item, functools.partial(W.more, link.who, item["text"]))
        return True

    def _withdrawn(self, link: Link) -> None:
        knows, why = link.state not in (K.NEW, K.PENDING) and not link.over, next((x["text"] for x in link.came if x["what"] == K.CANCELED), "")      # 앞의 것은 켠 사람이 이 부탁을 아시나다
        self._book.write(link, came=[], state=K.CANCELED)
        if run := self._runs.get(link.id):
            run.stop(K.CANCELED)
        if knows:
            self._say(link, why or W.WITHDRAWN.format(who=link.who))

    # ── 허락 ─────────────────────────────────────────────────────────────

    def _ask_leave(self, link: Link) -> None:
        """한 방에 물음은 하나씩이다."""
        if self._floor.busy(link.conv) or any(x.state == K.SUBMITTED and x.conv == link.conv for x in self._book.all() if not x.asks):
            return
        files = link.came[0]["files"]                 # 첫 부탁은 허락받을 때까지 우편함에 있다
        self._book.put(link, K.SUBMITTED)
        self._say(link, W.ask_leave(link.who, link.words, files, S.alias_of(link.conv)), functools.partial(self._asked, link))

    # ── 켠 사람이 하시는 말 ────────────────────────────────────────────────────

    def open(self) -> list[Open]:
        return [Open(x.id, W.NAME_FAVOR.format(who=x.who, words=short(x.words)), W.WAITS_WORD if x.waits_owner else W.STATES[x.state], functools.partial(self._heard, x), x.conv,
                     x.owner_asked or (x.asked if x.unleft else 0), R.SELF_CHAT if x.owner_asked else x.conv, tuple(x.told), does=H.ALL, since=H.since(x.at, x.told))
                for x in self._book.favors() if not x.asks and not x.over and x.state != K.NEW]

    def _heard(self, link: Link, said: Order) -> None:
        if link.over:
            return
        if said.what == H.HOW or said.what == H.ASK and not link.unleft and not link.owner_asked:
            return self._tell(link, W.HOW_FAVOR.format(who=link.who, words=short(link.words), state=W.WAITING_YOU if link.waits_owner else W.SO_FAR_FAVOR[link.state]))
        if said.what == H.STOP and (run := self._runs.get(link.id)):
            return run.stop(X.STOPPED)
        if link.unleft:
            return self._leave(link, said)
        if said.what == H.STOP:
            return self._finish(link, K.REJECTED, W.SAID_STOP, W.STOPPED.format(who=link.who))
        if link.owner_asked:
            self._book.write(link, owner_asked=0)
            return self._start(link, {"files": []}, lambda _: W.OWNER_SAID.format(words=said.words))
        self._book.write(link, extra=[*link.extra, said.words])
        self._say(link, W.ADDED.format(who=link.who))

    def _leave(self, link: Link, said: Order) -> None:
        if said.what in (H.DENY, H.STOP):
            why = "" if H.exact(said.words) or said.m.conv != link.conv else W.SAID_WHY.format(words=said.words)      # 부탁한 분도 보시는 방에 적으신 까닭만 전한다
            self._finish(link, K.REJECTED, W.SAID_NO + why, W.REFUSED.format(who=link.who))
        elif said.what == H.ALLOW and link.asked and (said.m.quoted == link.asked or said.m.id > link.asked):
            self._begin(link, W.STARTED.format(who=link.who, alias=S.alias_of(link.conv)))
        elif said.what == H.ALLOW:                     # 지금 것을 보시고 하신 말이 아니다 — 지금 것을 다시 보인다
            self._book.write(link, state=K.PENDING, asked=0)
        elif said.what == H.ASK and said.m.conv != link.conv:      # 혼자 보시는 방에 적으신 말은 부탁한 분께 안 전한다
            self._voice.say(said.m.conv, W.ASK_THERE.format(who=link.who), said.m.id, of_work=False)
        elif said.what == H.ASK:                       # 부탁한 분만 아시는 것일 수 있다 — 그 에이전트에 물어 답을 붙여 다시 여쭌다
            self._book.write(link, asked=0)
            self._book.put(link, K.BACK, W.LEAVE_ASKED.format(words=said.words))
            self._tell(link, W.WILL_FIND_OUT.format(who=link.who))
        else:                                          # 고칠 것이 붙은 허락이다 — 들은 대로 할지 한 번 더 여쭌다
            self._book.write(link, extra=[*link.extra, said.words])
            self._say(link, W.ASK_AGAIN.format(who=link.who, words=short(said.words)), functools.partial(self._asked, link))

    def _asked(self, link: Link, ids: list[int], wrong: list[str]) -> None:
        self._book.write(link, told=[*link.told, *ids], asked=last_at(ids, wrong))      # 물음은 끝 글에 든다

    def _extra(self, link: Link) -> str:
        words = "\n".join(link.extra)
        self._book.write(link, extra=[])
        return words

    def _begin(self, link: Link, told: str, scope: str = "") -> None:
        item = link.came[0]
        self._book.done(link)
        self._say(link, told)
        words = self._extra(link)
        self._start(link, item, lambda files: W.favor(link.who, link.words, files, scope) + (W.OWNER_ADDED.format(words=words) if words else ""))

    # ── 하기 ─────────────────────────────────────────────────────────────

    def _start(self, link: Link, item: K.Item, told: Callable[[list[pathlib.Path]], str]) -> None:
        """``told`` 는 함께 온 파일이 놓인 자리를 받아 대화에 넘길 글을 짓는다."""
        self._book.put(link, K.WORKING)
        self._lines.put(link.id, functools.partial(self._do, link, item, told))

    def _do(self, link: Link, item: K.Item, told: Callable[[list[pathlib.Path]], str]) -> None:
        said: list[str] = []
        if link.over:
            return
        try:
            text, tool = told(F.placed(self._book, link, item)), U.tool_now()
            self._runs[link.id] = run = X.Run(tool)
            end = run.go(link.session, not link.stood, text, U.folder_of(work_value()), said.append, named=lambda session: self._book.write(link, session=session))
        except B.Failed as e:
            end = X.End(X.FAILED, str(e))
        except OSError as e:
            S.note(f"link do {link.id[:8]} {type(e).__name__}")
            end = X.End(X.FAILED, W.PC_FAILED)
        finally:
            self._runs.pop(link.id, None)
        S.note(f"link turn {link.id[:8]} {end.how}")
        if link.over:                                  # 그 사이 거두셨다
            return
        if end.how == X.DONE:
            self._book.write(link, stood=True)
            self._settled()
            if link.over:
                return
            if words := self._extra(link):
                return self._start(link, {"files": []}, lambda _: W.OWNER_CHANGED.format(words=words))
            return self._give(link, next(filter(None, reversed(said)), ""))
        if end.how == X.STOPPED:
            return self._finish(link, K.REJECTED, W.SAID_STOP, W.STOPPED.format(who=link.who))
        if end.how != X.OFF:
            self._failed(link, {X.TOO_LONG: W.TOO_LONG.format(minutes=X.CEILING_S // 60), X.NO_SESSION: W.LOST}.get(end.how) or (f"{why}." if (why := end.why.rstrip(" .\n")) else W.NO_WHY))

    def _give(self, link: Link, said: str) -> None:
        """대화의 답을 상대에게 보내고, 무엇이 나갔는지 켠 사람에게 알린다. 켠 사람이 정하실 것이면 먼저 여쭙는다."""
        back, text, paths = _answer(said)
        if not text and not paths:
            return self._failed(link, W.EMPTY)
        if M.alone(said, W.OWNER_MARK) or self._floor.waits_word(link.conv):      # 끝내 못 읽은 말씀이 있으면 이 부탁을 말리셨을 수 있다
            return self._ask_owner(link, text)
        try:
            if back and link.backs < MOST_BACKS:
                self._book.write(link, backs=link.backs + 1)
                self._book.put(link, K.BACK, text, paths)
                return self._say(link, W.ASKED_BACK.format(who=link.who, text=text))
            self._finish(link, K.COMPLETED, text, W.gave(link.who, text, [p.name for p in paths]), paths)
        except OSError as e:                           # 다른 프로그램이 파일을 쥐고 있다
            S.note(f"link give {link.id[:8]} {type(e).__name__}")
            self._failed(link, W.NO_FILE)

    def _ask_owner(self, link: Link, text: str) -> None:
        self._book.write(link, asking=text, owner_asked=0)
        self._book.put(link, K.WORKING)            # 상대 쪽도 여기서부터 다시 기다린다

        def went(ids: list[int], wrong: list[str]) -> None:
            if at := last_at(ids, wrong):
                self._book.write(link, owner_asked=at, asking="", told=[*link.told, *ids])
        self._voice.say(R.SELF_CHAT, W.ASK_OWNER.format(who=link.who, text=text), of_work=False, went=went)

    # ── 함께 쓰는 것 ─────────────────────────────────────────────────────────

    def _finish(self, link: Link, state: str, text: str, told: str = "", files: Iterable[pathlib.Path] = ()) -> None:
        self._book.put(link, state, text, files)
        if told:
            self._say(link, told)

    def _failed(self, link: Link, why: str) -> None:
        self._finish(link, K.FAILED, why, W.NOT_DONE.format(who=link.who, why=why))

    def _tell(self, link: Link, text: str) -> None:
        """이 부탁을 두고 하는 말 — 여기에 답장하셔도 이 부탁의 것으로 듣는다."""
        self._say(link, text, lambda ids, wrong: self._book.write(link, told=[*link.told, *ids]))

    def _say(self, link: Link, text: str, went: Callable[[list[int], list[str]], None] | None = None) -> None:
        self._voice.say(link.conv, text, of_work=False, went=went)

    def quiet(self) -> bool:
        return self._lines.quiet()

    def close(self) -> None:
        for run in list(self._runs.values()):
            run.stop(X.OFF)
        self._lines.close()


def _answer(said: str) -> tuple[bool, str, list[pathlib.Path]]:
    """대화의 끝 글에서 — (되묻는 것인가, 상대에게 보낼 글, 함께 보낼 파일). 그 자리에 없는 파일은 글에 그렇다고 적는다."""
    text, files = given("\n".join(x for x in A.unmarked(A.over(said)[0]).splitlines() if x.strip(M.TRIM) not in (W.BACK_MARK, W.OWNER_MARK)).strip())
    paths = [pathlib.Path(p) for p, _ in files]
    if gone := [p.name for p in paths if not p.is_file()]:
        text = f"{text}\n(건네려던 파일이 그 자리에 없습니다: {' · '.join(gone)})".strip()
    return M.alone(said, W.BACK_MARK), text, [p for p in paths if p.is_file()]
