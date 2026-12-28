"""업무 모드와 맡은 일의 말을 방에 차례로 올린다 — 대화의 답은 고쳐 쓰지 않고, 길면 문단 사이에서 여러 글로 나누고, 답이 댄 파일을 붙인다. 못 올린 글은 길이 날 때까지
들고 기다리고, 갔는지 모르는 글은 다시 안 올리고 그렇다고 한마디만 한다.

부르는 꼴::

    voice = Voice()
    voice.say(conv, text, reply_to)       # 그 방의 말 줄 끝에 세우고 바로 돌아온다. ``of_work=False`` 면 채팅 모드의 표를 단다 — 방이 업무 모드를 나온 뒤에 하는 말이다. ``head`` 를 주면 그 표를 단다.
                                          # ``went(ids, wrong)`` 를 주면 올린 뒤에 그 글들의 id 와 제대로 못 선 것의 갈래(``FILES`` · ``POST`` · ``MAYBE``)를 넘긴다 — 갔는지 모르는 글의 id 는 없다
    voice.say_if_idle(conv, text)         # 앞의 말이 밀려 있으면 안 하는 말(하는 중이라는 알림)
    voice.busy(conv)                      # 그 방에 아직 못 올린 말이 있나
    voice.quiet()                         # 아직 못 올린 말이 없나
    unsendable(files)                     # 파일을 못 붙일 까닭 — 붙일 수 있으면 ""
    voice.close()                         # 남은 말을 한 번씩 올려 보고 끝낸다
"""

from __future__ import annotations

import functools
import pathlib
import re
import threading
import time
from collections.abc import Callable

import bot_marks as M
import bot_send as W
import bot_settings as S
import teams_graph as G
import teams_send as D
from bot_lines import Lines
from bot_post import RETRY, RETRY_S, WENT, headed
from teams_rooms import Refused

PART_CHARS = 4000                         # 글 하나의 끝 — 휴대폰에서 한 글로 읽을 만하고 서버가 받는 크기에 넉넉히 든다
FILE = re.compile(r"^[ \t>*-]*\[파일 ([^\n]+)\][ \t*]*$\n?", re.M)     # 답이 파일을 건네는 줄(``work-seat.md``)
FENCE = "```"
File = tuple[str, str]                    # 자리 · 보일 이름
WAITS = {*RETRY, "login"}                 # 안 간 것이 확실하고, 저절로 풀리거나 로그인을 이으면 풀리는 상태
NOT_WENT = {"refused", "broken"}          # 안 간 것이 확실하고 다시 해도 안 풀리는 상태
FILES, POST, MAYBE = "files", "post", "maybe"      # 파일이 안 붙었다 · 글이 안 섰다 · 섰는지 모른다
Landed = Callable[[list[int], list[str]], None]
NO_FILES = "파일을 붙이지 못했습니다({why}). 이 PC 의 여기에 있습니다: {paths}"
UNSURE = "방금 올린 글이 갔는지 확인하지 못했습니다. 안 보이시면 다시 올려 달라고 적어 주세요."
UNPOSTED = "답 하나를 이 방에 올리지 못했습니다. 답은 대화에 있으니 다시 말해 달라고 적어 주세요."
SERVER_REFUSED = "회사 서버가 받지 않았습니다"
UNASKED = "PC 에서 회사 계정의 파일 허락을 한 번 받아야 합니다"


def last_at(ids: list[int], wrong: list[str]) -> int:
    """``went`` 이 받은 것에서, 답을 기다릴 끝 글의 id — 섰는지 모르면 지금(그 뒤의 말부터 답이다), 못 섰으면 0."""
    return ids[-1] if ids else int(time.time() * 1000) if MAYBE in wrong else 0


def parts(text: str, most: int = PART_CHARS) -> list[str]:
    """글을 ``most`` 자 안쪽의 조각으로 — 빈 줄, 줄, 글자의 차례로 끊을 자리를 찾고, 코드 블록 안에서 끊으면 블록을 닫고 다시 연다."""
    got = []
    while len(text) > most:
        head = text[:most]
        cut = next((at for at in (head.rfind("\n\n"), head.rfind("\n")) if at > most // 2), most)
        piece, text = text[:cut].rstrip(), text[cut:].lstrip("\n")
        if piece.count(FENCE) % 2:
            piece, text = f"{piece}\n{FENCE}", f"{FENCE}\n{text}"
        got.append(piece)
    return [*got, text]


def given(text: str) -> tuple[str, list[File]]:
    """(파일 줄을 걷은 글, 붙일 파일의 (자리, 보일 이름))."""
    paths = [m.strip().strip('"`') for m in FILE.findall(text)]
    return FILE.sub("", text).strip(), [(p, pathlib.PurePath(p).name) for p in dict.fromkeys(paths)]


class Voice:
    def __init__(self) -> None:
        self._lines, self._closing = Lines(S.note), threading.Event()

    def say(self, conv: str, text: str, reply_to: int = 0, *, of_work: bool = True, head: str = "", went: Landed | None = None) -> None:
        self._lines.put(conv, functools.partial(self._post, conv, text, reply_to, head or (M.WORKING if of_work else M.CHATTING), went))

    def say_if_idle(self, conv: str, text: str) -> None:
        if not self.busy(conv):
            self.say(conv, text)

    def busy(self, conv: str) -> bool:
        return self._lines.busy(conv)

    def quiet(self) -> bool:
        return self._lines.quiet()

    def close(self) -> None:
        self._closing.set()
        self._lines.finish()

    def _post(self, conv: str, text: str, reply_to: int, head: str, went: Landed | None) -> None:
        """답장은 첫 글에, 파일은 끝 글에 붙는다."""
        alias, ids = S.alias_of(conv), []
        text, files = given(text)
        wrong = []
        if why := unsendable(files):
            text, files, wrong = _with_paths(text, why, files), [], [FILES]
        *before, last = _numbered(alias, text, head)
        states = {self._send(conv, piece, 0 if n else reply_to, ids) for n, piece in enumerate(before)}
        reply_to = 0 if before else reply_to
        states.add(self._send_files(conv, last, reply_to, files, ids, wrong) if files else self._send(conv, last, reply_to, ids))
        wrong += [what for what, seen in ((POST, NOT_WENT | WAITS), (MAYBE, {"unknown"})) if states & seen]
        if went:
            went(ids, wrong)
        for seen, said in ((NOT_WENT, UNPOSTED), ({"unknown"}, UNSURE)):
            if states & seen:
                self._send(conv, headed(alias, said, head), 0, [])

    def _send(self, conv: str, text: str, reply_to: int, ids: list[int]) -> str:
        """글 하나를 보내고 그 상태를 낸다(간 글의 id 는 ``ids`` 에 더한다) — ``WAITS`` 이면 갈 때까지 기다린다. 답은 여기에만 있다."""
        while (state := "login" if W.needs_login(conv) else _sent(conv, text, reply_to, ids)) in WAITS:
            if self._closing.wait(RETRY_S):
                S.note(f"work post left {state}")
                return state
        S.note(f"work post {state}")
        return self._send(conv, text, 0, ids) if state in NOT_WENT and reply_to else state      # 답장을 걸 글이 지워졌으면 답장만 거절된다

    def _send_files(self, conv: str, text: str, reply_to: int, files: list[File], ids: list[int], wrong: list[str]) -> str:
        """파일을 든 글은 한 번만 해 본다 — 다시 하면 같은 파일이 또 올라간다. 안 되면 글만 보내고 파일의 자리를 대고, 안 붙었다고 ``wrong`` 에 적는다."""
        while G.login_needed():
            if self._closing.wait(RETRY_S):
                S.note("work file left login")
                return "login"
        state = _sent(conv, text, reply_to, ids, files)
        S.note(f"work file {state}")
        if state in WENT:
            return state
        wrong.append(FILES)
        return self._send(conv, _with_paths(text, UNASKED if state == "consent" else SERVER_REFUSED, files), reply_to, ids)


def _sent(conv: str, text: str, reply_to: int, ids: list[int], files: list[File] = ()) -> str:
    try:
        got = W.send(conv, text, reply_to, files=files)
        ids += [int(got.id)] if got.state == "sent" and got.id.isdigit() else []
        return got.state
    except (Refused, OSError) as e:                # 가려 본 뒤에 사라졌거나 잠긴 파일 · 보내는 프로그램을 못 띄웠다
        S.note(f"work post {type(e).__name__}")
        return "broken"


def _numbered(alias: str, text: str, head: str) -> list[str]:
    """방에 올릴 글들 — 하나면 그대로, 여럿이면 몇째인지 단다."""
    pieces = parts(text)
    return [headed(alias, f"({n}/{len(pieces)})\n{piece}" if len(pieces) > 1 else piece, head) for n, piece in enumerate(pieces, 1)]


def _with_paths(text: str, why: str, files: list[File]) -> str:
    return "\n\n".join(filter(None, (text, NO_FILES.format(why=why, paths=" · ".join(path for path, _ in files)))))


def unsendable(files: list[File]) -> str:
    """파일을 못 붙일 까닭 — 붙일 수 있거나 파일이 없으면 ""."""
    try:
        return UNASKED if files and D.cargo(files).files and G.unasked("files") else ""
    except (Refused, OSError) as e:
        return str(e).split(":")[0]
