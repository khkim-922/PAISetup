"""자유대화 — 켠 사람이 끼어들라고 한 방에서, 부르지 않은 이야기도 듣다가 때가 되면(``agent_tempo``) 읽고 할 말이 있을 때만 한마디 한다. 낄지 · 무슨 말을 · 어떻게 할지는 이야기를 읽은 모델이 정한다.

부르는 꼴::

    mingle = Mingle(lines)      # ``lines`` 는 방마다의 줄 — 부르신 말의 답과 겹쳐 말하지 않는다
    mingle.hears(messages)      # 새로 선 글들
    mingle.tick(cfg)            # 지켜보는 판마다 — 읽을 때가 된 방을 그 방의 줄에 세운다

방 사람 모두에게 하는 말이라 켠 사람의 것은 안 연다. 에이전트의 글(남의 에이전트도)은 읽기만 하고 말로 안 센다 — 에이전트끼리 말이 말을 부르지 않게.
"""

from __future__ import annotations

import functools
import time
from dataclasses import replace

import agent_charge_book as CB
import agent_light as L
import agent_marks as M
import agent_posts as P
import agent_send
import agent_settings as S
import agent_tempo
import teams_cache as T
import teams_rooms as R
from agent_lines import Lines
from agent_post import deliver, signed
from agent_surprise import QUIET
from agent_work_book import at_work
from teams_shelf import shelf

KEPT = 100                    # 방마다 들고 있는 글
BEFORE = 30                   # 대화를 새로 열 때 함께 건네는 글
LINE_CHARS, MOST_CHARS = 500, 8000      # 글 하나의 끝 · 다 합친 끝
MOST_REDO = 1                 # 말을 짓는 사이 새 글이 서면 다시 짓는 수 — 말이 안 멎는 방에서도 할 말은 나간다
ASK = """이번에는 너를 부른 질문이 아니다. 아래는 이 방의 회사 동료들이 방금까지 주고받은 글이고, 너도 그 가운데 한 동료다. 눈치 있는 동료라면 지금 입을 열지 먼저 생각한다. 서로 잘 주고받고 있는 이야기는 듣고만 있는다. 그때는 {quiet} 만 적는다. 열 만하면 이 방 사람들이 적는 꼴과 길이로 한마디 한다.

[오간 글]
{lines}
[글 끝]"""
YOU = "너"
AGAIN = "앞의 말은 아직 안 올렸다. 그 사이 글이 더 섰다.\n\n"


class Mingle:
    def __init__(self, lines: Lines) -> None:
        self._lines = lines
        self._heard: dict[str, dict[str, T.Message]] = {}      # 끼어드는 방 → 글(``cmid`` 로 — 고치거나 지운 글이 앞의 것을 대신한다)
        self._read: dict[str, float] = {}                      # 방마다 어디까지 읽었나

    def hears(self, messages: list[T.Message]) -> None:
        for m in messages:
            if m.conv in self._heard:
                self._heard[m.conv][m.cmid] = m
        for conv, held in self._heard.items():
            if len(held) > 2 * KEPT:
                self._heard[conv] = {m.cmid: m for m in self._posts(conv)[-KEPT:]}

    def tick(self, cfg: dict) -> None:
        free = {conv for conv, room in cfg.get("rooms", {}).items() if room.get("free") and not room.get("off")}
        for conv in self._heard.keys() - free:
            del self._heard[conv], self._read[conv]
        for conv in free:
            if conv not in self._heard:
                self._heard[conv] = {m.cmid: m for m in sorted((x for x in shelf.read().messages if x.conv == conv), key=lambda x: x.at)[-KEPT:]}
                self._read[conv] = self._last(conv)
            elif at_work(conv):
                self._read[conv] = self._last(conv)
            elif not self._lines.busy(conv) and self._due(conv, cfg["rooms"][conv]):
                self._lines.put(conv, functools.partial(self._join, conv))

    def _posts(self, conv: str) -> list[T.Message]:
        """들고 있는 글 — 선 차례로. 방의 줄에서도 부른다."""
        return sorted(list(self._heard.get(conv, {}).values()), key=lambda m: m.at)

    def _last(self, conv: str) -> float:
        return max((m.at for m in self._posts(conv)), default=0)

    def _due(self, conv: str, room: dict) -> bool:
        posts, read, names = R.posted(self._posts(conv)), self._read[conv], S.names_of(conv, room["alias"])
        said = [m for m in posts if not M.any_bot(m.own) and not _answered(m, room)]
        mine = max((m.at for m in posts if _own(m, names)), default=0)
        fresh = [m for m in said if m.at > max(read, mine)]
        if fresh and 0 < mine >= read:      # 에이전트가 한 말에 이어진 첫 말이다 — 대꾸일 수 있어 멎기를 안 기다린다
            return True
        return agent_tempo.due(_marks(said), _marks(fresh), time.time() * 1000)

    def _join(self, conv: str) -> None:
        room = S.room_of(S.config(), conv)
        if not room or not room.get("free") or agent_send.needs_login(conv) or _charged(conv):
            self._read[conv] = self._last(conv)      # 말할 수 없던 동안의 이야기에는 뒤늦게 안 낀다
            return
        body, again, names = "", "", S.names_of(conv, room["alias"])
        for _ in range(1 + MOST_REDO):
            posts, read = R.posted(self._posts(conv)), self._read.get(conv, 0)
            if not posts or posts[-1].at <= read:
                break
            self._read[conv] = posts[-1].at
            body, again = L.unasked(conv, room["alias"], "mingle", again + _asked([m for m in posts if m.at > read], names), shared=True, fresh=_asked(posts[-BEFORE:], names)), AGAIN
            if not body:
                break
        if body:
            S.note(f"mingle {deliver(conv, signed(room['alias'], body), 0, tell=False).state}")


def _marks(posts: list[T.Message]) -> agent_tempo.Said:
    return [(m.at, m.by or m.sender) for m in posts]


def _own(m: T.Message, names: list[str]) -> bool:
    return M.by_bot(S.with_name(m), names)


def _asked(posts: list[T.Message], names: list[str]) -> str:
    """제가 올린 글은 앞의 표를 떼고 건넨다 — 붙여 두면 할 말에도 따라 적는다."""
    shown = [replace(m, sender=YOU, words=M.bare(m.words, names)) if _own(m, names) else m for m in posts]
    return ASK.format(quiet=QUIET, lines=P.rows(shown, LINE_CHARS, MOST_CHARS)[0])


def _answered(m: T.Message, room: dict) -> bool:
    """이 에이전트를 부른 말이라 답이 따로 간다."""
    return (m.mine or bool(room.get("everyone"))) and M.called(m.own, room["alias"]) is not None


def _charged(conv: str) -> bool:
    """맡은 일을 챙기는 방인가 — 그 일의 말과 섞이지 않게 그동안은 듣기만 한다."""
    return any(x.live and x.conv == conv for x in CB.Book().all())
