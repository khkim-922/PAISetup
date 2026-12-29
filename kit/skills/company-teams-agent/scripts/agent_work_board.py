"""맡겨 둔 일들을 그 방의 대화에 알리는 쪽지를 짓고, 대화가 답에 적은 표지를 읽는다. 일을 따로 챙기는 에이전트들이 있는 줄 대화는 모르므로, 켠 사람의 말이 그 일을 두고 한 말이면 대화가 표지로 전한다. 아무것도 바꾸지 않는다.

부르는 꼴::

    text = board(items)           # ``items`` 는 그 방에서 보이는 일들(``agent_owner_ear.Open``) — 없으면 ""
    text = beside(text, now)      # 그 쪽지(``now``)를 켠 사람의 말 앞에 붙인 글
    said, marks = marks_in(said)  # 표지를 뺀 답과 표지들(``Mark``) — 번호는 마지막 쪽지의 줄이다

- 동료가 방에서 한 말은 싣지 않고 언제 오갔나만 댄다 — 도구를 다 쥔 대화가 남의 글을 켠 사람의 뜻으로 읽지 않게. 동료가 부탁한 일이면 무슨 부탁인지만 첫머리를 댄다
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from agent_owner_ear import Open

SEND, TELL, QUIT = "보내기", "전하기", "그만"
HEAD, END = "[맡겨 둔 일 — 에이전트가 동료와 따로 하고 있다]", "[맡겨 둔 일 끝]"
BOARD = f"""{HEAD}
{{rows}}
사용자의 말이 이 일을 두고 한 것이면 답 끝에 표지로 전한다. 같은 상대여도 다른 부탁이거나 같은 부탁이어도 다른 분이면 이 일이 아니라 새로 맡기는 일이다. 미루거나 묻는 말이면 표지 없이 답한다.
- [{SEND} 1] 허락을 기다리는 글을 적힌 그대로 보내라고 했다
- [{TELL} 1] <고칠 것 · 물은 것의 답 · 더 할 말. 이 줄만 읽고도 알게 풀어 적는다. 이제 안 해도 된다고 알리는 것도 여기다>
- [{QUIT} 1] 상대에게 더 말하지 않고 그만둔다. 아직 아무것도 안 보낸 일을 물리는 것도 여기다
{END}"""
NOTHING = "(앞서 알린 맡겨 둔 일은 이제 하나도 없다.)"
MARK = re.compile(rf"[ \t*`-]*\[({SEND}|{TELL}|{QUIT}) (\d+)\][ \t*`:]*")      # 이름을 단 「[전하기 <이름>]」은 다른 표지다(``agent_charge_sheet``)
ANY_MARK = re.compile(r"^[ \t>*`-]*\[[^\]\n]+\]")


class Mark(NamedTuple):
    what: str      # ``SEND`` · ``TELL`` · ``QUIT``
    n: int
    words: str


def board(items: Sequence[Open]) -> str:
    return BOARD.format(rows="\n".join(f"{n}. {x.name}. {x.state}" for n, x in enumerate(items, 1))) if items else ""


def beside(text: str, now: str) -> str:
    """``now`` 는 ``board`` 의 글."""
    return f"{now or NOTHING}\n\n{text}"


def marks_in(said: str) -> tuple[str, list[Mark]]:
    """표지의 말은 다음 표지나 빈 줄 앞까지다."""
    left, marks, words = [], [], None
    for line in said.splitlines():
        if found := MARK.match(line):
            while found:                           # 한 줄에 잇달아 적은 표지도 저마다 하나다
                line, words = line[found.end():], []
                marks.append((found[1], int(found[2]), words))
                found = MARK.match(line)
            words.append(line)
        elif words is not None and line.strip() and not ANY_MARK.match(line):
            words.append(line)
        else:
            words = None
            left.append(line)
    return ("\n".join(left).strip() if marks else said), [Mark(what, n, "\n".join(words).strip(" \t*`<>\n")) for what, n, words in marks]
