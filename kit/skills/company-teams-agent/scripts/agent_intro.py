"""에이전트가 처음 하는 말 — 방에서 처음 말할 때 누구의 에이전트인지 밝히는 한 줄과, 켠 사람과의 1:1 방에 서는 첫 인사.

부르는 꼴::

    text = introduced(bot, conv, text)   # 그 방에서 처음이면 앞에 소개를 단 글, 아니면 그대로
    met(bot, conv)                       # 소개가 그 방에 섰다고 적는다
    spoke(bot, conv)                     # 이 방에서 소개한 적이 있나
    text = hello()                       # 켠 사람과의 1:1 방에 처음 하는 인사 — 부르는 법을 든다. 이미 했거나 켠 사람의 이름을 아직 모르면 ""
    name = owner_name()                  # 두 말에 들어가는 켠 사람의 이름 — 모르면 ""
"""

from __future__ import annotations

import contextlib

import agent_home as H
import agent_settings as S
import teams_bot as C
import teams_cache as T
import teams_rooms as R
from teams_body import called_name
from teams_folder import of_bot
from teams_shelf import shelf

MET = "met.json"      # 소개한 방 → 그때의 앱 번호 — 다시 등록하면 다시 소개한다
LINE = "안녕하세요. {owner} 님의 Teams 에이전트 {name}입니다."
HELLO = LINE + """

- **여기서는** 그냥 적으시면 됩니다. 이 PC 의 AI 에게 시키신 것처럼 찾고, 만들고, 보냅니다.
- **다른 방에 보내기:** 「노무 문의 방에 안내 에이전트 보내서 사규 폴더 보고 답하게 해 줘」. 조건을 바꾸거나 거두는 것도 여기서 말로 하시면 됩니다.
- **그 방에서 바로 부르기:** 아무 방에나 「!{name} 소환」이라고 적으시면 들어가서 무엇을 할지 여쭙니다.
- 그 밖에 제가 듣는 것은 이 채팅과 보내신 방뿐입니다. 보내신 방에서는 「!{name} 이 얘기 정리해 줘」처럼 부르시면 됩니다.
- 보낸 에이전트가 막히면 여기서 여쭙니다. 하던 것을 끊으시려면 그 방에 「멈춰」라고 적어 주세요."""


def owner_name() -> str:
    with contextlib.suppress(T.CacheError):
        if name := next((called_name(m.sender) for m in reversed(shelf.read().messages) if m.mine and m.sender), ""):
            return name
    return called_name(C.registrant("").get("name", ""))      # 이 PC 에 제 글이 아직 없어도 인사는 한다


def spoke(bot: str, conv: str) -> bool:
    return S.load(of_bot(bot, MET), {}).get(conv) == C.app_of(bot)


def introduced(bot: str, conv: str, text: str) -> str:
    if spoke(bot, conv) or not (owner := owner_name()):
        return text
    return f"{LINE.format(owner=owner, name=C.face_name(bot))}\n{text}"


def hello() -> str:
    if (conv := H.home()) == R.SELF_CHAT or spoke("", conv) or not (owner := owner_name()):
        return ""
    return HELLO.format(owner=owner, name=S.alias_of(conv))


def met(bot: str, conv: str) -> None:
    with S.HELD:
        S.save(of_bot(bot, MET), {**S.load(of_bot(bot, MET), {}), conv: C.app_of(bot)})
