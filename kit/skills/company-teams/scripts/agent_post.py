"""에이전트의 글을 방에 보내는 손 — 앞에 별명과 모드의 표를 달고, 확실히 안 간 글만 다시 보낸다. 무엇을 말하나는 부르는 쪽이, 누구의 이름으로 올리나는 ``agent_send`` 가 든다.

부르는 꼴::

    got = deliver(conv, signed(alias, body), reply_to)      # ``Sent`` — 갔는지 모르는 글은 다시 안 보낸다
    got = post_answer(m, alias, body, reply_to)     # 답에 든 문서함 표지까지 붙여 물은 방에 — 길면 여러 글로 나눠 다 올린다. 끝 글의 ``Sent`` 다
    pieces = numbered(text)                         # 방에 올릴 글들 — 여럿이면 몇째인지 단다
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence

import agent_send as W
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_marks import CHATTING, WORKING
from agent_work_book import at_work
from teams_shelf import shelf

DELIVER_S = 600             # 답을 못 보내면 이 동안 다시 해 본다
RETRY_S = 15
ANSWER_CHARS = 1500      # 맡은 일로 처음 보내는 글의 끝(글자)
PART_CHARS = 4000        # 글 하나의 끝 — 휴대폰에서 한 글로 읽을 만하고 서버가 받는 크기에 넉넉히 든다
FENCE = "```"
WENT = {"sent", "unknown"}   # 간 것으로 치는 상태 — 갔는지 모르는 글도 다시 안 보낸다
RETRY = {"busy", "offline"}  # 안 간 것이 확실하고 저절로 풀리는 상태만 다시 한다
BLOCK = re.compile(r"- |1\. |\||#{1,6} |```")     # 줄 머리에 서야 꾸밈이 되는 것


def chat_text(answer: str) -> str:
    """채팅에 보낼 글로 — 목록의 점과 빈 줄을 고른다. 꾸밈은 보내는 손(``teams_body``)이 짓는다."""
    s = answer.replace("\r", "").replace("\t", " ")
    s = re.sub(r"^( *)[*+•·] +", r"\1- ", s, flags=re.M)
    s = re.sub(r"^ *> ?", "", s, flags=re.M)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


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


def numbered(text: str) -> list[str]:
    """방에 올릴 글들 — 하나면 그대로, 여럿이면 몇째인지 단다."""
    pieces = parts(text)
    return [f"({n}/{len(pieces)})\n{piece}" for n, piece in enumerate(pieces, 1)] if len(pieces) > 1 else pieces


def signed(alias: str, body: str) -> str:
    """방에 보낼 가벼운 말 — 채팅의 꼴로 고르고 표를 단다."""
    return headed(alias, chat_text(body), CHATTING)


def headed(alias: str, text: str, head: str) -> str:
    """방에 보낼 에이전트의 글 — 앞에 표(``agent_marks`` 의 ``head``)를 단다. 표 · 목록으로 시작하는 글은 다음 줄에서 시작해야 그 꼴로 선다."""
    return f"{head.format(alias=alias)}{chr(10) if BLOCK.match(text) else ' '}{text}"


def _named_in(conv: str) -> dict[str, str]:
    """그 방 사람의 이름 → 계정 id."""
    cache = shelf.read()
    return R.ids_in(conv, cache.messages, cache.rooms)


def deliver(conv: str, text: str, reply_to: int, files: Sequence[tuple[str, str]] = (), wanted: Callable[[], bool] = lambda: True, bot: str = "", tell: bool = True) -> D.Sent:
    """글을 보낸다 — 확실히 안 갔고 저절로 풀리는 까닭이면, 아직 보낼 글인(``wanted``) 동안 다시 한다. 파일이 이미 올라갔으면 다시 안 한다(한 벌이 더 올라간다)."""
    try:
        people = _named_in(conv) if "@" in text else {}
    except T.CacheError:
        people = {}
    deadline = time.monotonic() + DELIVER_S
    while (got := W.send(conv, text, reply_to, files=list(files), people=people, bot=bot, wanted=wanted, tell=tell)).state in RETRY and not got.files \
            and time.monotonic() < deadline:
        time.sleep(RETRY_S)
        if not wanted():
            break
    return got


def _answered(conv: str, text: str, reply_to: int) -> D.Sent:
    """답 글 하나 — 답장을 걸 글이 지워졌으면 답장만 거절되니 답장 없이 다시 올린다."""
    got = deliver(conv, text, reply_to)
    return deliver(conv, text, 0) if reply_to and got.state in ("refused", "broken") else got


def post_answer(m: T.Message, alias: str, body: str, reply_to: int) -> D.Sent:
    """답을 물은 방에 보낸다. 업무 모드가 맡은 방에서 켠 사람에게 하는 답(방의 설정)이면 그 모드의 표를 단다. 긴 답은 나눠 올린다 — 답장은 첫 글에 붙는다.
    앞의 글이 거절돼도 나머지는 올린다 — 거절된 글은 보내는 손이 켠 사람에게 건넨다."""
    head = WORKING if m.mine and at_work(m.conv) else CHATTING
    for piece in numbered(chat_text(body)):
        got = _answered(m.conv, headed(alias, piece, head), reply_to)
        if got.state in RETRY:      # 끝까지 다시 해 봐도 길이 안 났다 — 나머지도 안 간다
            return got
        reply_to = 0
    return got
