"""거둔 파견의 앱이 그 방에서 나갈지 남을지 가르고, 나갈 것을 내보낸다. 떼는 일은 ``agent_stand`` 가 한다.

부르는 꼴::

    text = said(sheet)       # 거둔 답에 붙일 말 — 나간다 · 까닭이 있어 남는다. 거뒀다고 적은 뒤에 부른다
    why = stays(sheet)       # 남을 까닭 — 나가도 되거나 거기 없으면 ""
    got = leave(sheet)       # 지금 내보낸다. 웹 Teams 를 여느라 1 ~ 2 분 든다. ``Outcome`` 의 state 는 gone(없다 · 남을 까닭이 있어 두었다) · busy(잠깐 뒤면 될 수 있다) · shut(못 나갔다 · 까닭은 why)

앱은 파견이 아니라 방에 하나다 — 같은 앱으로 말하는 다른 파견이 그 방에 있으면 함께 끊기므로 남긴다.
"""

from __future__ import annotations

import agent_settings as S
import agent_stand as J
import dispatch_book as B
import teams_graph as G
from dispatch_sheet import BACK, SEP, Sheet

DONE = "그 방에서는 이제 답하지 않는다"
GOES = f"{DONE}. 에이전트의 앱은 몇 분 안에 그 방에서 나간다(방에 알림이 설 수 있다). 못 나가면 켠 사람과의 1:1 채팅에 까닭이 선다. 켠 사람이 거기서 「!{{alias}}」 으로 부르시면 다시 들어와 답한다"
STAYS = "에이전트의 앱은 그 방에 남는다 — {why}"
OTHERS = "{others} 도 거기서 같은 앱으로 일한다. 방에서도 빼시려면 그것까지 거둔다"
TURNED_ON = "에이전트를 켜 둔 방으로 적혀 있다. 방에서도 빼시려면 Teams 의 그 방 참여자에서 에이전트를 제거하신다"


def stays(sheet: Sheet) -> str:
    if not J.there(sheet.bot, sheet.conv):
        return ""
    others = [x for x in B.every() if x.id != sheet.id and (x.bot, x.conv) == (sheet.bot, sheet.conv) and x.state != BACK]
    if others:
        return OTHERS.format(others=SEP.join(f"「{x.name}」({x.id})" for x in others))
    return TURNED_ON if not sheet.bot and S.turned_on(sheet.conv) else ""


def said(sheet: Sheet) -> str:
    if not J.there(sheet.bot, sheet.conv):
        return DONE
    return STAYS.format(why=why) if (why := stays(sheet)) else GOES.format(alias=S.alias_of(sheet.conv))


def leave(sheet: Sheet) -> G.Outcome:
    return J.GONE if stays(sheet) else J.away(sheet.bot, sheet.conv)
