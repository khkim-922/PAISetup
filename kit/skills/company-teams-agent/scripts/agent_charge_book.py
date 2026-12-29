"""맡은 일의 장부(``charges.json``) — 켠 사람이 맡긴 일마다 허락받은 한 장과 지금 상태를 든다. 프로그램이 다시 떠도 잇고, 같은 글에 두 번 답하지 않는다. 방에도 AI 에도 안 닿는다.

부르는 꼴::

    book = Book()
    charge = book.add(Charge(…))      # 나머지는 ``agent_rows`` 의 장부다
    book.noted(charge, who, words)    # 켠 사람과 이 일로 오간 말을 적는다

방에서 오간 글은 안 적는다 — 이 PC 의 Teams 가 들고 있고, 차례마다 거기서 다시 읽는다. 여기 드는 말은 맡긴 일의 내용과 켠 사람이 그 일에 한 말뿐이다.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from agent_rows import Rows

KEPT_S = 3 * 24 * 60 * 60      # 끝난 일을 들고 있는 끝(초) — 그 일의 글에 답장하시면 끝났다고 알린다
NEW, ASKED = "new", "asked"                      # 허락을 여쭐 차례를 기다린다 · 여쭙고 「응」을 기다린다
ON, CLOSING = "on", "closing"                    # 챙기는 중이다 · 다 풀려 인사까지 했고, 더 하실 말씀이 있나 잠깐 듣고 켠 사람에게 알린다
WAITING = "waiting"                              # 더 할 말은 없지만 기다린다 — 마쳤다고 알린 뒤에 오는 말을. 전용 에이전트는 올린 이슈가 닫히기를
DONE, REFUSED, STOPPED, EXPIRED = "done", "refused", "stopped", "expired"
OVER = {DONE, REFUSED, STOPPED, EXPIRED}


@dataclass
class Charge:
    id: str
    conv: str                               # 일을 챙길 방
    room: str                               # 그 방을 사람이 부르는 이름
    who: str                                # 상대의 이름
    sheet: dict                             # 허락 한 장(``agent_charge_sheet.Sheet`` 의 칸들)
    state: str = NEW
    at: float = field(default_factory=time.time)
    ended: float = 0.0
    asked: int = 0                          # 답을 기다리는, 마지막으로 여쭌 글의 id — 답을 받으면 0
    asking: str = ""                        # 여쭙는 말 가운데 아직 안 선 것 — 이대로 다시 뜨면 다시 여쭙는다
    told: list[int] = field(default_factory=list)       # 이 일로 켠 사람에게 올린 글들의 id
    notes: list[list[str]] = field(default_factory=list)      # 켠 사람과 이 일로 오간 말 — (누가, 글)
    unread: int = 0                         # 그 끝에서부터, 아직 챙기는 쪽이 안 읽은 켠 사람의 말의 수
    todo: str = ""                          # 켠 사람이 하라고 하셔서 업무 대화에 넘길 일 — 넘겼으면 ""
    doing: bool = False                     # 업무 대화에 넘긴 일의 결과가 아직 안 왔다
    began: int = 0                          # 챙기기 시작한 때(밀리초) — 허락은 받았고 처음 글이 아직 안 나갔으면 0
    handled: list[int] = field(default_factory=list)      # 이미 보고 가른 방의 글
    last: float = 0.0                       # 그 방에 마지막으로 말이 선 때(초)
    nudged: float = 0.0                     # 말이 없어 한 번 챙긴 때 — 그 뒤 말이 서면 다시 센다
    said: int = 0                           # 이 일로 방에 올린 글의 수
    most: int = 0                           # 여쭙지 않고 올릴 수 있는 끝
    report: str = ""                        # 다 풀렸을 때 켠 사람에게 할 보고
    link: str = ""                          # 그분의 에이전트와 주고받는 부탁(``agent_link_book``)의 id — 방에서 하는 일이면 ""
    by_bots: bool = False                   # 한 장에 에이전트끼리 한다고 보였나 — 허락하신 그 길로만 간다
    bot: str = ""                           # 전용 에이전트(``agent_clerk_book``)의 id — 비서가 맡은 일이면 ""
    by: str = ""                            # (전용 에이전트) 상대의 계정 id — 이름이 같은 분이 있을 수 있다
    issues: list[int] = field(default_factory=list)      # (전용 에이전트) 이 건으로 올렸거나 덧붙인, 아직 열린 이슈
    sending: bool = False                   # 방에 올리는 참이다 — 이대로 다시 뜨면 갔는지 모른다

    @property
    def over(self) -> bool:
        return self.state in OVER

    @property
    def live(self) -> bool:
        return self.state in (ON, CLOSING, WAITING)


class Book(Rows[Charge]):
    file, row = "charges.json", Charge

    def noted(self, charge: Charge, who: str, words: str, unread: bool = False) -> None:
        with self._held:
            self.write(charge, notes=[*charge.notes, [who, words]], unread=charge.unread + 1 if unread or charge.unread else 0)
