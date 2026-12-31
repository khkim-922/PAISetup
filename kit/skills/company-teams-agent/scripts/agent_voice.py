"""대화의 답을 방에 차례로 올린다 — 대화의 답은 고쳐 쓰지 않고, 길면 문단 사이에서 여러 글로 나누고, 답이 댄 파일을 붙인다. 못 올린 글은 길이 날 때까지
들고 기다리고, 갔는지 모르는 글은 다시 안 올리고 그렇다고 한마디만 한다.

부르는 꼴::

    voice = Voice()
    voice.say(conv, text, reply_to)       # 그 방의 말 줄 끝에 세우고 바로 돌아온다. ``bot`` 은 따로 등록한 에이전트의 id — 그 이름과 아이콘으로 올린다.
                                          # ``went(ids, wrong)`` 를 주면 올린 뒤에 그 글들의 id 와 제대로 못 선 것의 갈래(``FILES`` · ``POST`` · ``MAYBE``)를 넘긴다 — 갔는지 모르는 글의 id 는 없다
                                          # ``wanted()`` 가 거짓이 되면 아직 못 올린 글을 버린다 — 멈추라거나 끈 뒤에 가는 글이 없게
                                          # ``alone`` 이면 못 올렸거나 갔는지 모를 때도 그 방에 그렇다는 말을 더하지 않는다 — 대화의 답이 아니라 다시 말해 달라고 할 것이 없는 글
                                          # ``trims`` 면 붙인 파일은 꾸밈이다 — 못 붙이면 파일 없이 글만 올리고 그렇다는 말을 안 한다
    voice.say_if_idle(conv, text)         # 앞의 말이 밀려 있으면 안 하는 말(하는 중이라는 알림)
    voice.quiet()                         # 아직 못 올린 말이 없나
    voice.closing()                       # 나가는 중이라 못 올린 말을 두고 가나
    voice.close()                         # 남은 말을 한 번씩 올려 보고 끝낸다
"""

from __future__ import annotations

import functools
import pathlib
import re
import threading
import time
from collections.abc import Callable, Sequence
from typing import Any

import agent_send as W
import agent_settings as S
import teams_graph as G
import teams_send as D
from agent_lines import Lines
from agent_pieces import numbered
from agent_send import WENT
from teams_rooms import Refused

FILE = re.compile(r"^[ \t>*-]*\[파일 ([^\n]+)\][ \t*]*$\n?", re.M)     # 답이 파일을 건네는 줄 — 꼴은 대화에 싣는 자리 글이 알린다(``dispatch_words``)
File = tuple[str, str]                    # 자리 · 보일 이름
RETRY_S = 15
WAITS = {"busy", "offline", "login"}      # 안 간 것이 확실하고, 저절로 풀리거나 로그인을 이으면 풀리는 상태
NOT_WENT = {"refused", "broken"}          # 안 간 것이 확실하고 다시 해도 안 풀리는 상태
FILES, POST, MAYBE = "files", "post", "maybe"      # 파일이 안 붙었다 · 글이 안 섰다 · 섰는지 모른다
Landed = Callable[[list[int], list[str]], None]
NO_FILES = "파일을 붙이지 못했습니다({why}). 이 PC 의 여기에 있습니다: {paths}"
UNSURE = "방금 올린 글이 갔는지 확인하지 못했습니다. 안 보이시면 다시 올려 달라고 적어 주세요."
UNPOSTED = "답 하나를 이 방에 올리지 못했습니다. 답은 대화에 있으니 다시 말해 달라고 적어 주세요."
SERVER_REFUSED = "회사 서버가 받지 않았습니다"


def last_at(ids: list[int], wrong: list[str]) -> int:
    """``went`` 이 받은 것에서, 답을 기다릴 끝 글의 id — 섰는지 모르면 지금(그 뒤의 말부터 답이다), 못 섰으면 0."""
    return ids[-1] if ids else int(time.time() * 1000) if MAYBE in wrong else 0


def _given(text: str) -> tuple[str, list[File]]:
    """(파일 줄을 걷은 글, 붙일 파일의 (자리, 보일 이름))."""
    paths = [m.strip().strip('"`') for m in FILE.findall(text)]
    return FILE.sub("", text).strip(), [(p, pathlib.PurePath(p).name) for p in dict.fromkeys(paths)]


class Voice:
    def __init__(self) -> None:
        self._lines, self._closing = Lines(S.note), threading.Event()

    def say(self, conv: str, text: str, reply_to: int = 0, *, went: Landed | None = None, bot: str = "", wanted: Callable[[], bool] = lambda: True, alone: bool = False,
            trims: bool = False) -> None:
        self._lines.put(conv, functools.partial(self._post, conv, text, reply_to, went, bot, wanted, alone, trims))

    def say_if_idle(self, conv: str, text: str, **how: Any) -> None:
        if not self._lines.busy(conv):
            self.say(conv, text, **how)

    def quiet(self) -> bool:
        return self._lines.quiet()

    def closing(self) -> bool:
        return self._closing.is_set()

    def close(self) -> None:
        self._closing.set()
        self._lines.finish()

    def _post(self, conv: str, text: str, reply_to: int, went: Landed | None, bot: str, wanted: Callable[[], bool], alone: bool, trims: bool) -> None:
        """답장은 첫 글에, 파일은 끝 글에 붙는다."""
        ids: list[int] = []
        text, files = _given(text)
        wrong = []
        if why := _unsendable(files):
            text, files, wrong = text if trims else _with_paths(text, why, files), [], [FILES]
        if trims and not (text or files):
            return
        *before, last = numbered(text)
        states = {self._send(conv, piece, 0 if n else reply_to, ids, bot, wanted) for n, piece in enumerate(before)}
        reply_to = 0 if before else reply_to
        states.add(self._send_files(conv, last, reply_to, files, ids, wrong, bot, wanted, trims) if files else self._send(conv, last, reply_to, ids, bot, wanted))
        wrong += [what for what, seen in ((POST, NOT_WENT | WAITS | {W.SHUT}), (MAYBE, {"unknown"})) if states & seen]
        if went:
            went(ids, wrong)
        for seen, said in ((NOT_WENT, UNPOSTED), ({"unknown"}, UNSURE)):
            if states & seen and not alone:
                self._send(conv, said, 0, [], bot, lambda: True)

    def _send(self, conv: str, text: str, reply_to: int, ids: list[int], bot: str, wanted: Callable[[], bool]) -> str:
        """글 하나를 보내고 그 상태를 낸다(간 글의 id 는 ``ids`` 에 더한다) — ``WAITS`` 이면 갈 때까지 기다린다. 답은 여기에만 있다."""
        while (state := W.DROPPED if not wanted() else _sent(conv, text, reply_to, ids, (), bot, wanted)) in WAITS:
            if self._closing.wait(RETRY_S):
                S.note(f"post left {state}")
                return state
        S.note(f"post {state}")
        return self._send(conv, text, 0, ids, bot, wanted) if state in NOT_WENT and reply_to else state      # 답장을 걸 글이 지워졌으면 답장만 거절된다

    def _send_files(self, conv: str, text: str, reply_to: int, files: list[File], ids: list[int], wrong: list[str], bot: str,
                    wanted: Callable[[], bool], trims: bool) -> str:
        """파일을 든 글은 한 번만 해 본다 — 다시 하면 같은 파일이 또 올라간다. 안 되면 글만 보내고 파일의 자리를 대고(``trims`` 면 안 댄다), 안 붙었다고 ``wrong`` 에 적는다."""
        while wanted() and W.entering(conv, bot):
            if self._closing.wait(RETRY_S):
                S.note("file left busy")
                return "busy"
        state = _sent(conv, text, reply_to, ids, files, bot, wanted) if wanted() else W.DROPPED
        S.note(f"file {state}")
        if state in WENT | {W.DROPPED}:
            return state
        wrong.append(FILES)
        text = text if trims else _with_paths(text, G.sign_in(state) or SERVER_REFUSED, files)
        return self._send(conv, text, reply_to, ids, bot, wanted) if text else W.DROPPED


def _sent(conv: str, text: str, reply_to: int, ids: list[int], files: Sequence[File], bot: str, wanted: Callable[[], bool]) -> str:
    try:
        got = W.send(conv, text, reply_to, files=files, bot=bot, wanted=wanted)
        ids += [int(got.id)] if got.state == "sent" and got.id.isdigit() else []
        return got.state
    except (Refused, OSError) as e:                # 가려 본 뒤에 사라졌거나 잠긴 파일 · 보내는 프로그램을 못 띄웠다
        S.note(f"post {type(e).__name__}")
        return "broken"


def _with_paths(text: str, why: str, files: list[File]) -> str:
    return "\n\n".join(filter(None, (text, NO_FILES.format(why=why, paths=" · ".join(path for path, _ in files)))))


def _unsendable(files: list[File]) -> str:
    """파일을 못 붙일 까닭 — 붙일 수 있거나 파일이 없으면 ""."""
    try:
        D.cargo(files)
        return ""
    except (Refused, OSError) as e:
        return str(e).split(":")[0]
