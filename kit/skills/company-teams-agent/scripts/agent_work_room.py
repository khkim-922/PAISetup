"""일감 대화를 쥔 방 하나의 지금 — 어느 대화를 어느 앱으로 하나, 무엇이 줄에 섰고 무엇이 도나. 대화를 갈아 끼우는 것과 장부의 줄(``agent_work_book``)로 오가는 것도 여기가 한다. 방에 말하지 않고
아무것도 안 띄운다.

부르는 꼴::

    work = Work(conv, since=…) · Work.stood(conv, row)      # 새로 · 앞 판이 적어 둔 줄에서
    row = work.row()                     # 장부에 적을 줄
    work.take(row)                       # 이 방의 대화를 적어 둔 줄의 것으로 바꾼다
    work.move(seat)                      # 이제부터 그것으로 한다 — 앱이 바뀌면 지금 대화는 두고 그 앱의 대화로 간다
    work.copy(session, tool, source, folder, model)      # 이 방의 대화를 ``source`` 의 복제로 바꾼다
    work.rest() · what = work.answered()      # 차례가 끝났다 · 여쭌 것에 답이 왔다
    work.release()                       # 방이 놓은 대화라고 그 도구에 알린다
    name = work.called                   # 하고 있는(또는 마지막으로 시킨) 일을 부를 이름

고치는 쪽이 ``agent_work_floor`` 의 잠금을 쥔다.
"""

from __future__ import annotations

import contextlib
import functools
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import NamedTuple

import agent_marks as M
import agent_run as B
import agent_settings as S
import agent_window_record as WR
import agent_work_orders as O
import agent_work_run as X
import agent_work_tool as K
import teams_cache as T
import teams_rooms as R
from agent_work_book import EMPTY, KEPT, Row
from agent_work_seats import Seat
from agent_work_sense import Heard

MODE, ONE, WHICH = "mode", "one", "which"      # 여쭌 것 — 업무 모드를 이대로 시작할까 · 들고 있는 일을 이것으로 할까 · 든 말의 맨 앞 것이 모델을 두고 한 말인가 일을 두고 한 말인가
ASKED, SQUEEZED = "asked", "squeezed"      # 쉬는 대화를 요약하라고 시켰다(못 했어도 다음 차례까지 다시 안 한다) · 요약돼 있다
HELD, READY = "held", "ready"      # 줄에 선 말 — 여쭌 것의 답을 기다린다 · 무엇으로 할지 정해졌다
WORDS_KEPT = 6                # 창의 대화를 복제해 이을 때 함께 넘기는, 이 방에서 앞서 적으신 말
TALK_KEPT = 40                # 앱을 옮길 때 함께 싣는, 이 일로 오간 글의 수
# 장부에 그대로 적는 칸 — 대화를 따라다니는 것(앞서 하던 대화로 돌아가면 함께 온다)과 방에 붙은 것
OF_TALK = ("tool", "session", "folder", "model", "at_desk", "source", "first", "trail", "away", "done", "moved", "unposted", "errand", "squeezed")
OF_ROOM = ("last", "since", "earlier", "handed", "asking", "asked", "wish")


class Said(NamedTuple):
    """줄에 선 말 하나."""
    m: T.Message
    late: bool                           # 앞의 답을 보기 전에 적었나
    bare: bool = False                   # 부르지 않고 적었나 — 맡은 일의 방에서는 메모이거나 남에게 한 말일 수 있다
    calls: bool = False                  # 업무 모드를 다시 부르며 적었나 — 여쭌 것의 답이 아니다
    state: str = ""                      # ``HELD`` · ``READY`` — 아직 안 읽었으면 ""
    heard: Heard | None = None           # 앞의 일이 도는 동안 이미 읽었으면 그 뜻
    spared: bool = False                 # 앞의 일을 멈추며 대신 시키신 말이거나 고르기만 하신 말 — 멈출 때 안 버린다
    typed: float = 0.0                   # 켠 사람이 적은 말이면 들은 때(초) — 0 이면 프로그램이 넘긴 일이다
    notes: tuple[str, ...] = ()          # 이 말만으로는 안 보이는, 앞에 붙일 사실(``agent_work_told``)


def named(m: T.Message | None, job: T.Message | None) -> str:
    """하는 말을 부를 이름 — 「이어서 해 줘」면 그 앞의 일이다."""
    return "앞서 맡기신 일" if m is None else job.words if job and O.BACK.fullmatch(m.own) else m.words


@dataclass
class Work:
    conv: str
    # ── 대화 ──
    tool: str = ""
    session: str = ""
    opened: bool = False                 # 그 번호의 대화가 섰나 — 아직이면 새로 연다
    folder: str = ""                     # 창에서 복제한 대화면 그 창의 작업 폴더 — 비면 자리에서 쓰는 폴더
    model: str = ""                      # 고르셨거나, 창에서 하던 대화면 그 창이 쓰던 모델 — 비면 모델 표의 것
    source: str = ""                     # 복제할 원래 대화 — 첫 말이 들어가면 다 쓴 것이다
    at_desk: bool = False                # 자리에서 이 대화를 열었다 — 방에서 다시 이을 때 복제한다
    first: Seat | None = None            # 이 대화를 시작한 것 — 「원래대로」는 늘 이것이다
    trail: list[Seat] = field(default_factory=list)         # 지금 것을 고르시기 앞에 두었던 것들, 끝이 바로 앞 — 지금 것이 안 되면 그리로 되돌아간다. 한 차례를 마치면 비운다
    away: dict[str, Row] = field(default_factory=dict)      # 다른 앱으로 옮기며 두고 온 대화 — 도구의 이름마다
    moved: list | None = None            # 앱을 옮기고 아직 안 전했으면 [앞의 도구, 그 대화의 번호, 지금 대화가 이미 아는 글의 id 들]
    done: list[int] = field(default_factory=list)           # 이 일로 오간 글(맡기신 말 · 올린 답)의 id
    talk: deque[tuple[list[int], str, str]] = field(default_factory=functools.partial(deque, maxlen=TALK_KEPT))      # 이 판에서 오간 그 글 — (방에 선 id 들, 누가, 글). 올리는 중이면 id 가 비었다
    just: str = ""                       # 막 고르시고 아직 일하지 않았으면 「소넷에서 하이쿠로」 — 이때의 「원래 거로」 · 「그럼 뭐가 돼」는 누가 할지를 두고 한 말이다
    rejoined: bool = False               # 앞서 하던 이 대화로 막 돌아왔다 — 다음 말과 함께 대화에 알린다
    replied: str = ""                    # 대화의 마지막 답 — 되물은 말에 하신 답인지 가를 때 본다
    halted: str = ""                     # 도중에 멈춘 일이나 하지 않은 말이 있으면 그 까닭(``agent_work_told.WHY`` 의 열쇠) — 사람이 하라고 하기 전에는 안 잇는다
    missed: list[str] = field(default_factory=list)         # 꺼져 있던 동안 온, 하지 않은 말
    words: deque[str] = field(default_factory=functools.partial(deque, maxlen=WORDS_KEPT))
    warned: tuple[str, float] = ("", 0.0)      # 하는 중이라 안 이었다고 알린 창의 열쇠와 그때(초)
    chatted: list = field(default_factory=list)             # 이번 차례에 대화에 넘긴 채팅(``agent_chatted``)
    refused: str = ""                    # 고르신 PC 의 대화를 프로그램이 안 이은 까닭 — 다음 말과 함께 대화에 댄다
    unposted: list[str] = field(default_factory=list)       # 앞 답 뒤에 방에서 있었던 일 — 제대로 못 선 것(``agent_voice`` 의 갈래)이나 프로그램이 이어 적은 말. 대화는 모르니 다음 말과 함께 댄다
    errand: str = ""                     # 챙기는 에이전트가 넘긴 일이 있으면 그 일의 열쇠(``agent_charge_book``) — 대화가 전하는 결과가 어느 일의 것인지 이것이 가른다
    squeezed: str = ""                   # 마지막 차례 뒤에 요약했나(``ASKED`` · ``SQUEEZED``) — 다음 말이 대화에 닿으면 비운다
    board: tuple[str, str] = ("", "")    # (대화의 번호, 거기에 마지막으로 알린 맡겨 둔 일의 쪽지 — ``agent_work_board``)
    rows: list[str] = field(default_factory=list)           # 그 쪽지의 줄마다 그 일의 열쇠
    # ── 방 ──
    since: float = 0.0                   # 이 뒤의 글만 이 방의 말이다(밀리초)
    last: float = field(default_factory=time.time)
    handed: bool = False                 # 업무 모드를 켜지 않고, 채팅하다 넘어온 일인가
    earlier: list[Row] = field(default_factory=list)        # 이 방에서 앞서 하던 대화들, 새것부터 — 「이어서」라고 하시면 그리로 간다
    fresh: bool = True                   # 아직 맡기신 말이 없나
    asking: str = ""                     # 무엇으로 할지 여쭌 참이면 무엇을 여쭸나(``MODE`` · ``ONE`` · ``WHICH``)
    asked: int = 0                       # 그 물음이 방에 선 글의 id — 아직이거나 섰는지 모르면 0
    wish: Seat | None = None             # 고르셨는데 오늘 안 되던 것이라, 그래도 해 볼지 여쭌 참이면 그것
    ending: bool = False
    # ── 줄과 차례 ──
    waiting: deque[Said] = field(default_factory=deque)
    now: T.Message | None = None
    said: Said | None = None             # 지금 하는 것을 줄에 섰던 그대로
    job: T.Message | None = None         # 마지막으로 시킨 일 — 「이어서 해 줘」로 하는 일은 이 이름으로 댄다
    run: X.Run | None = None
    squeezing: X.Run | None = None       # 지금 대화를 요약하는 중이면 그 실행 — 차례가 아니라 방에는 일하는 것으로 안 보인다
    looks: bool = False                  # 이번 차례가 보기만 하는가
    told: float = 0.0                    # 이번 차례에서 마지막으로 하는 중이라 말한 때(초) — 0 이면 아직
    greeted: bool = False                # 막 넘겼다고 말했나 — 받았다는 말을 겹쳐 하지 않는다
    arrived: list[T.Message] = field(default_factory=list)       # 꺼져 있던 동안의 말 가운데 뒤늦게 와 아직 안 알린 것
    arrived_at: float = 0.0

    @classmethod
    def stood(cls, conv: str, row: Row) -> Work:
        """적어 둔 줄에서 그 방을 다시 세운다."""
        work = cls(conv, fresh=False, **{k: row[k] for k in OF_ROOM if k != "last"})
        work.wish = Seat(*work.wish) if work.wish else None
        work.take(row)
        return work

    def row(self) -> Row:
        """장부에 적을 줄 — 글은 id 만 든다. 복제할 원래 대화는 복제가 서기 전까지만 뜻이 있다."""
        kept = {k: getattr(self, k) for k in (*OF_TALK, *OF_ROOM, "opened", "halted")}
        return {**kept, "source": "" if self.opened else self.source, "now": self.now.id if self.now else 0, "job": self.job.id if self.job else 0,
                "waiting": [x.m.id for x in self.waiting]}

    @property
    def seat(self) -> Seat:
        return Seat(self.tool, self.model)

    @property
    def alone(self) -> bool:
        """켠 사람 혼자 보는 방 — 그냥 적어도 듣는다."""
        return self.conv == R.SELF_CHAT

    @property
    def call(self) -> str:
        """이 일에 말할 때 앞에 붙일 부르는 말 — 그냥 적어도 듣는 방이면 ""."""
        return f"{M.CALL}{S.alias_of(self.conv)} " if self.handed and not self.alone else ""

    @property
    def called(self) -> str:
        return named(self.now, self.job)

    # ── 줄 ──────────────────────────────────────────────────────────────

    def put(self, said: Said, **how: object) -> Said:
        """줄에 선 그 말을 고쳐 세운다."""
        self.waiting[self.waiting.index(said)] = now = said._replace(**how)
        return now

    def rest(self) -> None:
        """차례가 끝났다."""
        self.run, self.now, self.last = None, None, time.time()

    def answered(self) -> str:
        """여쭌 것에 답이 왔다 — 무엇을 여쭸었나."""
        what, self.asking, self.asked, self.wish = self.asking, "", 0, None
        return what

    def drop(self, spare: bool = False) -> list[str]:
        """줄의 말을 버리고 그 글들을 낸다 — ``spare`` 면 ``spared`` 인 말은 남긴다."""
        thrown = [x.m.words for x in self.waiting if not (spare and x.spared)]
        self.waiting = deque(x for x in self.waiting if spare and x.spared)
        return thrown

    # ── 대화를 갈아 끼우기 ─────────────────────────────────────────────────

    def take(self, row: Row) -> None:
        """하던 차례가 있었으면 그 도중에 대화가 섰다고 본다 — 안 섰으면 이을 때 그렇다는 말이 온다."""
        row = {**EMPTY, **row}                     # 앞 판이 적은 줄에는 없는 칸이 있을 수 있다
        for key in OF_TALK:
            setattr(self, key, row[key])
        self.opened, self.halted = bool(row["opened"] or row["now"]), row["halted"] or (X.OFF if row["now"] else "")
        self.first, self.trail = Seat(*row["first"] or self.seat), [Seat(*x) for x in row["trail"]]
        self.away, self.done, self.unposted = dict(row["away"]), list(row["done"]), list(row["unposted"])

    def back_to(self, row: Row) -> None:
        """이 방에서 앞서 하던 대화로 돌아간다 — 지금 대화에서도 한 일이 있으면 그것이 가장 가까운 앞 대화가 된다."""
        others = [x for x in self.earlier if x is not row]
        if self.done:
            others = [{**EMPTY, **self.row(), "last": time.time(), "earlier": [], "waiting": [], "now": 0}, *others][:KEPT]
        self.release()
        self.earlier, self.fresh, self.rejoined = others, False, True
        self.take(row)

    def move(self, to: Seat) -> None:
        """``trail`` 에 있던 것으로 가면 거기까지 되돌아간 것이다."""
        now = self.seat
        if to == now:
            return
        if (self.opened or self.source) and now.model == WR.AS_WAS and (real := K.TOOLS[now.tool].model_of(self.session)):
            self.first = self.first if self.first != now else now._replace(model=real)
            now = now._replace(model=real)
        if to.tool != self.tool:
            self._leave_tool(to.tool)
        self.tool, self.model = to
        self.trail = self.trail[:self.trail.index(to)] if to in self.trail else [*self.trail, now]
        S.note(f"work seat {to.tool} {to.model or '-'}")

    def _leave_tool(self, tool: str) -> None:
        """지금 앱의 대화를 두고 ``tool`` 의 대화로 간다 — 전에 두고 온 것이 있으면 그것으로. 그 대화가 모르는 말은 다음 말과 함께 싣는다(``moved``)."""
        came = [self.tool, self.session] if self.opened else (self.moved or [self.tool, ""])[:2]
        if self.opened:
            self.away[self.tool] = {"session": self.session, "folder": self.folder, "at_desk": self.at_desk, "knows": list(self.done), "squeezed": self.squeezed}
            self.release()
        kept = self.away.pop(tool, None)
        knows = kept["knows"] if kept else []
        self.session, self.opened, self.source = kept["session"] if kept else str(uuid.uuid4()), bool(kept), ""
        self.folder, self.at_desk = (kept["folder"], kept["at_desk"]) if kept else (self.folder, False)
        self.squeezed = kept.get("squeezed", "") if kept else ""
        self.moved = [*came, knows] if came[0] != tool and set(self.done) - set(knows) else None

    def copy(self, session: str, tool: str, source: str, folder: str, model: str) -> None:
        """``session`` 은 그 도구가 복제에 줄 번호. 복제는 첫 말과 함께 선다 — 원래 기록에는 아무것도 안 적는다. 다른 창의 대화로 바꿨으면 「원래대로」는 이제 그 창이 쓰던 것이다."""
        was = self.session
        self.tool, self.session, self.source, self.folder, self.model, self.opened, self.at_desk = tool, session, source, folder, model, False, False
        self.squeezed = ""
        if source not in ("", was):
            self.first, self.trail, self.moved, self.unposted = self.seat, [], None, []

    def renumber(self) -> None:
        """말 한마디 못 나눈 대화를 새 번호로 다시 열게 한다 — 쓴 번호는 다시 못 쓴다. 복제로 열 대화면 다시 복제하고, 못 하면 쓰던 번호로 둔다."""
        with contextlib.suppress(B.Failed):
            self.session = K.TOOLS[self.tool].copied(self.source) if self.source else str(uuid.uuid4())
        self.opened = False

    def forget(self) -> None:
        """도구가 못 찾는 대화다 — 새 대화로 시작하게 한다."""
        self.session, self.opened, self.halted, self.source, self.folder, self.squeezed = str(uuid.uuid4()), False, "", "", "", ""
        self.model = "" if self.model == WR.AS_WAS else self.model

    def release(self) -> None:
        """자리에서 여신 대화는 그 창이 쓰고 있어 둔다."""
        if self.tool and self.opened and not self.at_desk:
            K.over(K.TOOLS[self.tool], self.session)
