"""봇의 글을 방에 보내는 손 — 앞에 별명 표를 달고(업무 모드이거나 맡은 일의 글이면 그렇다고 함께), 확실히 안 간 글만 다시 보낸다. 무엇을 말하나는 부르는 쪽이, 보내는 길은 ``teams_send`` 가 든다.

부르는 꼴::

    got = deliver(conv, signed(conv, alias, body), reply_to)      # ``Sent`` — 갔는지 모르는 글은 다시 안 보낸다
    got = post_answer(m, alias, body, reply_to)     # 답에 든 문서함 표지까지 붙여 물은 방에
"""

from __future__ import annotations

import re
import time

import bot_paper as P
import bot_skills as K
import teams_cache as T
import teams_graph as G
import teams_rooms as R
import teams_send as D
from bot_marks import HANDED, HEAD, WORKING
from bot_settings import note
from bot_work_book import rows
from teams_shelf import shelf

DELIVER_S = 600             # 답을 못 보내면 이 동안 다시 해 본다
RETRY_S = 15
ANSWER_CHARS = 1500
WENT = {"sent", "unknown"}   # 간 것으로 치는 상태 — 갔는지 모르는 글도 다시 안 보낸다
RETRY = {"busy", "offline"}  # 안 간 것이 확실하고 저절로 풀리는 상태만 다시 한다
BLOCK = re.compile(r"- |1\. |\||#{1,6} |```")     # 줄 머리에 서야 꾸밈이 되는 것
NO_FILE = "파일로는 못 붙여 링크로 올립니다."


def chat_text(answer: str) -> str:
    """채팅에 보낼 글로 — 목록의 점과 빈 줄을 고르고, 길면 줄 사이에서 자른다. 꾸밈은 보내는 손(``teams_body``)이 짓는다."""
    s = answer.replace("\r", "").replace("\t", " ")
    s = re.sub(r"^( *)[*+•·] +", r"\1- ", s, flags=re.M)
    s = re.sub(r"^ *> ?", "", s, flags=re.M)
    s = re.sub(r"\n\s*\n+", "\n", s).strip()
    if len(s) <= ANSWER_CHARS:
        return s
    kept = s[:ANSWER_CHARS].rpartition("\n")[0]
    return (kept if len(kept) > ANSWER_CHARS // 2 else s[:ANSWER_CHARS]) + "\n…(줄임)"


def signed(conv: str, alias: str, body: str) -> str:
    """방에 보낼 가벼운 답 — 채팅의 꼴로 고르고 표를 단다."""
    return headed(conv, alias, chat_text(body))


def headed(conv: str, alias: str, text: str, of_work: bool = False) -> str:
    """방에 보낼 봇의 글 — 앞에 표를 단다. ``of_work`` 면 일감 대화의 글이다: 켜지 않고 맡긴 일이면 놓아둔 뒤에 가도 그 표를 달아, 거기에 건 답장을 알아듣는다. 표 · 목록으로
    시작하는 글은 다음 줄에서 시작해야 그 꼴로 선다."""
    row = rows().get(conv, {})
    head = HANDED if of_work and row.get("handed") else WORKING if row.get("on") and not row.get("handed") else HEAD
    return f"{head.format(alias=alias)}{chr(10) if BLOCK.match(text) else ' '}{text}"


def _named_in(conv: str) -> dict[str, str]:
    """그 방 사람의 이름 → 계정 id."""
    cache = shelf.read()
    return R.ids_in(conv, cache.messages, cache.rooms)


def deliver(conv: str, text: str, reply_to: int, papers: P.Brought = P.Brought([], [], [])) -> D.Sent:
    """글을 보낸다 — 확실히 안 갔고 저절로 풀리는 까닭이면 다시 한다. 파일이 이미 올라갔으면 다시 안 한다(한 벌이 더 올라간다)."""
    try:
        people = _named_in(conv) if "@" in text else {}
    except T.CacheError:
        people = {}
    deadline = time.monotonic() + DELIVER_S
    while (got := D.send(conv, text, reply_to, files=papers.files, links=papers.links, people=people)).state in RETRY and not got.files \
            and time.monotonic() < deadline:
        time.sleep(RETRY_S)
    return got


def post_answer(m: T.Message, alias: str, body: str, reply_to: int) -> D.Sent:
    """답을 물은 방에 보낸다 — 문서함 문서를 붙이라는 표지는 켠 사람의 물음에서만 듣는다. 파일이 막히면 링크로 바꿔 보낸다."""
    body, papers = P.taken(body)
    if papers and K.PAPERS not in K.readable(shared=not m.mine):
        papers = []
    with_papers = P.brought(papers)
    try:
        got = deliver(m.conv, signed(m.conv, alias, "\n".join((body, *with_papers.said))), reply_to, with_papers)
    except R.Refused as e:                # 비었거나 너무 큰 문서
        got = D.Sent(G.Outcome("refused", str(e)), m.conv)
    if with_papers.files and got.state not in WENT:
        note(f"{m.cmid} file {got.state} {got.got.why}")
        with_links = P.links_of(papers)
        got = deliver(m.conv, signed(m.conv, alias, "\n".join((body, NO_FILE, *with_links.said))), reply_to, with_links)
    return got
