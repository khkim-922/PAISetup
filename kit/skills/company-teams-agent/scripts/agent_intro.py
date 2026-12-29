"""에이전트가 처음 하는 말 — 방에서 처음 말할 때 누구의 에이전트인지 밝히는 한 줄과, 켠 사람과의 1:1 방에 서는 첫 인사.

부르는 꼴::

    text = introduced(bot, conv, text)   # 그 방에서 처음이면 앞의 표 뒤에 소개를 넣은 글, 아니면 그대로
    met(bot, conv)                       # 소개가 그 방에 섰다고 적는다
    spoke(bot, conv)                     # 이 방에서 소개한 적이 있나
    text = hello()                       # 켠 사람과의 1:1 방에 처음 하는 인사 — 부르는 법을 든다. 이미 했거나 켠 사람의 이름을 아직 모르면 ""
    name = owner_name()                  # 두 말에 들어가는 켠 사람의 이름 — 모르면 ""
"""

from __future__ import annotations

import agent_home as H
import agent_marks as M
import agent_settings as S
import teams_bot as C
import teams_cache as T
import teams_rooms as R
from teams_body import called_name
from teams_folder import of_bot
from teams_shelf import shelf

MET = "met.json"      # 소개한 방 → 그때의 앱 번호(등록 전이면 이름). 등록하거나 이름이 바뀌면 다시 소개한다
LINE = "안녕하세요. {owner} 님의 Teams 에이전트 {name}입니다."
HELLO = LINE + """

- **여기서는** 그냥 적으시면 됩니다. 이 PC 의 AI 에게 시키신 것처럼 찾고, 만들고, 보냅니다.
- **다른 방에 보내기:** 「노무 문의 방에 안내 에이전트 보내서 사규 폴더 보고 답하게 해 줘」. 조건을 바꾸거나 거두는 것도 여기서 말로 하시면 됩니다.
- **다른 방에서 부르기:** 「!{name} 이 얘기 정리해 줘」
- 보낸 에이전트가 막히면 여기서 여쭙니다. 하던 것을 끊으시려면 그 방에 「멈춰」라고 적어 주세요."""


def _name(bot: str, conv: str) -> str:
    return C.face_name(bot) or S.alias_of(conv)


def _as(bot: str, conv: str) -> str:
    return C.app_of(bot) or _name(bot, conv)


def owner_name() -> str:
    try:
        return next((called_name(m.sender) for m in reversed(shelf.read().messages) if m.mine and m.sender), "")
    except T.CacheError:
        return ""


def spoke(bot: str, conv: str) -> bool:
    return S.load(of_bot(bot, MET), {}).get(conv) == _as(bot, conv)


def introduced(bot: str, conv: str, text: str) -> str:
    if spoke(bot, conv) or not (owner := owner_name()):
        return text
    head, mark, said = text.partition("]") if M.any_bot(text) else ("", "", text)
    return f"{head}{mark} {LINE.format(owner=owner, name=_name(bot, conv))}\n{said.lstrip()}".lstrip()


def hello() -> str:
    if (conv := H.home()) == R.SELF_CHAT or spoke("", conv) or not (owner := owner_name()):
        return ""
    return HELLO.format(owner=owner, name=S.alias_of(conv))


def met(bot: str, conv: str) -> None:
    with S.HELD:
        S.save(of_bot(bot, MET), {**S.load(of_bot(bot, MET), {}), conv: _as(bot, conv)})
