"""부탁받는 쪽 — 켠 사람의 허락을 방에서 여쭙고, 받으면 그 부탁을 이 PC 의 정식 대화 하나에 시켜 답을 돌려보낸다. 두 PC 를 잇는 일은 ``bot_link_reach`` 가 한다.

부르는 꼴::

    doer = Doer(book, floor)              # 방의 업무 모드가 무엇을 하는 중이거나 여쭙는 중이면(``floor.busy``) 기다린다 — 물음 둘이 겹치면 「응」이 어느 것의 답인지 모른다
    doer.recover()                        # 프로그램이 다시 떴다 — 도중에 끊긴 것은 다시 하지 않고 그렇다고 알린다
    doer.tick(link)                       # 온 것을 보고, 제 차례면 허락을 여쭌다
    doer.answered(m)                      # 켠 사람의 「응」 · 「아니」 · 「멈춰」면 따르고 참
    doer.quiet() · doer.close()           # 도는 대화가 없나 · 도는 것을 끊고 끝낸다

허락은 여쭌 글보다 뒤에 켠 사람이 친 말만이다. 그 방에 일감 대화가 서 있으면 여쭌 글에 건 답장만 듣는다 — 부른 「응」은 그 대화의 물음에 한 답일 수 있다. 부탁의 대화는 방의 업무 모드와 따로 서서, 방에서 하던 일과 섞이지 않는다.
"""

from __future__ import annotations

import functools
import pathlib
import re
import time
import uuid
from collections.abc import Callable, Iterable

import bot_link_book as K
import bot_link_files as F
import bot_link_words as W
import bot_marks as M
import bot_run as B
import bot_settings as S
import bot_work_orders as O
import bot_work_pick as I
import bot_work_run as X
import bot_work_told as A
import bot_work_tool as U
import teams_cache as T
import teams_send as D
from asks import work_value  # 일일 보고의 자리는 bot_skills 가 sys.path 에 넣었다
from bot_lines import Lines
from bot_link_book import Book, Link
from bot_voice import MAYBE, given
from bot_work_floor import Floor

KEEP = re.compile(r"보내지\s*(?:마|말)\S*(?:\s*(?:줘|주세요))?|안\s*(?:돼|됩니다|보내)\S*")      # 「보내 드릴까요」에 그 말로 하신 답
SEND = re.compile(r"(?:찾아\s*)?보내\s*(?:줘|주세요|주시면\s*됩니다|드려|드리세요|도\s*(?:돼|됩니다|좋습니다|좋아))요?")
MOST_BACKS = 5                # 두 봇이 되묻기만 주고받으며 한도를 쓰지 않게 — 이만큼 되물었으면 물음 그대로 답으로 보낸다


class Doer:
    def __init__(self, book: Book, floor: Floor) -> None:
        self._book, self._floor, self._voice = book, floor, floor.voice
        self._lines = Lines(S.note)
        self._runs: dict[str, X.Run] = {}

    def recover(self) -> None:
        for link in self._book.all():
            if not link.asks and link.state == K.WORKING:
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
        if link.state in (K.NEW, K.PENDING, K.SUBMITTED, K.BACK) and time.time() - link.at > K.KEPT_S:
            self._finish(link, K.REJECTED, W.NO_ANSWER if link.state == K.BACK else W.NO_LEAVE)
        elif link.state in (K.PENDING, K.SUBMITTED) and not S.room_of(S.config(), link.conv):
            self._finish(link, K.REJECTED, W.TURNED_OFF)
        elif link.state == K.PENDING:
            self._ask_leave(link)

    def _took(self, link: Link, item: K.Item) -> bool:
        """받은 것 하나를 본다 — 아직 볼 차례가 아니면 거짓."""
        if link.state == K.NEW:
            self._book.write(link, words=item["text"], session=str(uuid.uuid4()), state=K.PENDING)
            return False                               # 함께 온 파일의 자리를 허락받을 때까지 들고 있는다
        if link.state == K.BACK:
            self._start(link, item, functools.partial(W.more, link.who, item["text"]))
        return link.state not in (K.PENDING, K.SUBMITTED)

    def _withdrawn(self, link: Link) -> None:
        knows = link.state not in (K.NEW, K.PENDING) and not link.over      # 켠 사람이 이 부탁을 아시나
        self._book.write(link, came=[], state=K.CANCELED)
        if run := self._runs.get(link.id):
            run.stop(K.CANCELED)
        if knows:
            self._say(link, W.WITHDRAWN.format(who=link.who))

    # ── 허락 ─────────────────────────────────────────────────────────────

    def _ask_leave(self, link: Link) -> None:
        """한 방에 물음은 하나씩이다."""
        if self._floor.busy(link.conv) or any(x.state == K.SUBMITTED and x.conv == link.conv for x in self._book.all() if not x.asks):
            return
        files = link.came[0]["files"]                 # 첫 부탁은 허락받을 때까지 우편함에 있다
        self._book.put(link, K.SUBMITTED)

        def went(ids: list[int], wrong: list[str]) -> None:
            self._book.write(link, asked=ids[-1] if ids else int(time.time() * 1000) if MAYBE in wrong else 0)      # 물음은 끝 글에 든다
        alias = "" if link.conv in self._floor.rooms else S.alias_of(link.conv)      # 일감 대화가 서 있으면 부른 「응」은 그리로 간다
        self._say(link, W.ask_leave(link.who, link.words, files, alias), went)

    def answered(self, m: T.Message) -> bool:
        here = [x for x in self._book.all() if not x.asks and not x.over and x.conv == m.conv]
        room = S.room_of(S.config(), m.conv) if here and m.mine and not m.deleted else None
        if not room or D.by_hand(m.id) or M.by_bot(m.own, S.names_of(m.conv, room["alias"])):
            return False
        called = M.called(m.words, room["alias"])
        if called is not None and O.order_of(called).kind == O.STOP:
            running = [run for x in here if (run := self._runs.get(x.id))]
            for run in running:
                run.stop(X.STOPPED)
            return bool(running) and not self._floor.busy(m.conv)      # 그 방에서 하던 일도 함께 멈추신다
        link = next((x for x in here if x.state == K.SUBMITTED and x.asked and m.at > x.asked), None)
        if link is None or not (m.quoted == link.asked if m.quoted else called is not None and m.conv not in self._floor.rooms):
            return False
        said = SEND.sub("해 줘", KEEP.sub("하지 마", m.words if called is None else called))
        if I.declines(said):
            self._finish(link, K.REJECTED, W.SAID_NO, W.REFUSED.format(who=link.who))
        elif I.agrees(said):
            self._allowed(link, room["alias"])
        elif m.quoted:
            self._say(link, W.UNCLEAR.format(who=link.who))
        else:
            return False
        return True

    def _allowed(self, link: Link, alias: str) -> None:
        item = link.came[0]
        self._book.done(link)
        self._say(link, W.STARTED.format(who=link.who, alias=alias))
        self._start(link, item, functools.partial(W.favor, link.who, link.words))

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
            end = run.go(link.session, not link.backs, text, U.folder_of(work_value()), said.append, named=lambda session: self._book.write(link, session=session))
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
            return self._give(link, next(filter(None, reversed(said)), ""))
        if end.how == X.STOPPED:
            return self._finish(link, K.REJECTED, W.SAID_STOP, W.STOPPED.format(who=link.who))
        if end.how != X.OFF:
            self._failed(link, {X.TOO_LONG: W.TOO_LONG.format(minutes=X.CEILING_S // 60), X.NO_SESSION: W.LOST}.get(end.how) or (f"{why}." if (why := end.why.rstrip(" .\n")) else W.NO_WHY))

    def _give(self, link: Link, said: str) -> None:
        """대화의 답을 상대에게 보내고, 무엇이 나갔는지 켠 사람에게 알린다."""
        back, text, paths = _answer(said)
        if not text and not paths:
            return self._failed(link, W.EMPTY)
        try:
            if back and link.backs < MOST_BACKS:
                self._book.write(link, backs=link.backs + 1)
                self._book.put(link, K.BACK, text, paths)
                return self._say(link, W.ASKED_BACK.format(who=link.who, text=text))
            self._finish(link, K.COMPLETED, text, W.gave(link.who, text, [p.name for p in paths]), paths)
        except OSError as e:                           # 다른 프로그램이 파일을 쥐고 있다
            S.note(f"link give {link.id[:8]} {type(e).__name__}")
            self._failed(link, W.NO_FILE)

    # ── 함께 쓰는 것 ─────────────────────────────────────────────────────────

    def _finish(self, link: Link, state: str, text: str, told: str = "", files: Iterable[pathlib.Path] = ()) -> None:
        self._book.put(link, state, text, files)
        if told:
            self._say(link, told)

    def _failed(self, link: Link, why: str) -> None:
        self._finish(link, K.FAILED, why, W.NOT_DONE.format(who=link.who, why=why))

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
    text, files = given("\n".join(x for x in A.unmarked(A.over(said)[0]).splitlines() if x.strip(M.TRIM) != W.BACK_MARK).strip())
    paths = [pathlib.Path(p) for p, _ in files]
    if gone := [p.name for p in paths if not p.is_file()]:
        text = f"{text}\n(건네려던 파일이 그 자리에 없습니다: {' · '.join(gone)})".strip()
    return M.alone(said, W.BACK_MARK), text, [p for p in paths if p.is_file()]
