"""방의 글에서 에이전트를 부른 말(느낌표를 빼거나 이름을 한 글자 틀려도 알아듣는다)과 에이전트가 올린 글, 모델의 답에 선 표지를 가르는 표 — 글자만 본다.

부르는 꼴::

    question = called(m.own, alias)      # 에이전트를 부른 말이면 이름 뒤의 말(없으면 ""), 아니면 None — 줄바꿈이 든 글(``m.words``)도 받는다
    by_bot(own, names)                   # 이 이름의 에이전트가 올린 글인가 — ``own`` 에는 이름을 되돌린 글(``agent_settings.with_name``)을, ``names`` 에는 앞서 쓴 이름까지 준다
    of_work(own, names)                  # 그 가운데 업무 모드가 올린 글인가
    bare(words, names)                   # 부르는 말이나 에이전트의 표를 뗀 글
    any_bot(own)                         # 누구의 에이전트든 에이전트가 올린 글인가 — 이름을 몰라도 표의 꼴로 안다
    unnamed(said) · named(own, name)     # 앞의 표에서 이름을 뗀 글 · 이름 없는 표에 이름을 되돌린 글
    nameless(own) · on_desk(own)         # 이름 없는 표가 선 글인가 · 그 표가 전용 에이전트의 것인가
    of_errand(own)                       # 맡은 일이나 전용 에이전트의 일로 올린 글인가
    typed(said, alias)                   # 느낌표를 빼거나 한 글자를 틀리게 부른 말이면 이름 뒤의 말
    alone(said, mark)                    # 답에 그 표지만 선 줄이 있나 — 꾸며 적은 것도 듣는다
    CHATTING · WORKING · CHARGED · ON_DESK · LINKING (``.format(alias=…)``)      # 에이전트의 글 앞에 서는 표 — 채팅 모드 · 업무 모드 · 위임 모드 · 전용 에이전트 · 다른 분의 에이전트에게 주소를 알리는 글
"""

from __future__ import annotations

import functools
import re
from collections.abc import Iterable

TRIM = " `*>「」"               # 표지를 꾸며 적은 것
ORIGINAL_CHARS = 4000         # 답장을 건 원글을 모델에 건네는 끝
TYPO_LEAST = 3                # 이보다 짧은 이름은 한 글자만 달라도 다른 말이다
CALL = "!"                    # 에이전트를 부르는 글의 머리 — 뒤에 이름이 붙는다
CHATTING, WORKING = "[{alias} · 채팅 모드]", "[{alias} · 업무 모드]"      # 누가 답했는지 글마다 알게 한다. 업무 모드의 글에 답장을 걸면 그 일에 하는 말이다
CHARGED = "[{alias} · 위임 모드]"      # 맡은 일을 챙기며 하는 말
ON_DESK = "[{alias} · 자동 답변]"      # 전용 에이전트의 말 — 에이전트가 무엇인지 모르는 동료도 읽으니 모드가 아니라 하는 일로 적는다
LINKING = "[{alias} · 봇 연결]"      # 다른 분의 에이전트에게 제 주소를 알리는 글 — 새 이름만 달면 옛 판을 쓰는 분의 PC 가 부탁을 조용히 놓친다. 모두 새 이름을 읽는 판이 되면 이것을 바꾼다
LINKED = "[{alias} · 에이전트 연결]"      # 그때 달 새 이름 — 지금은 읽기만 한다
PLAIN, HANDED = "[{alias}]", "[{alias} · 맡은 일]"      # 새로 달지 않지만 방에 이미 선 글에 있다 — 빠뜨리면 에이전트의 글을 사람의 말로 읽는다
EARLIER, ALL = "[앞글 필요]", "[방 전체 필요]"      # 채팅 모드의 모델이 답 대신 적는 표지 — 그 글을 붙여 다시 묻는다
NAME = "{alias} · "           # 에이전트가 제 이름과 아이콘으로 올리는 글은 표에서 이것을 뗀다 — 보낸 이가 이미 그 이름이다
BARE_HEADS = tuple(head.replace(NAME, "") for head in (CHATTING, WORKING, CHARGED, ON_DESK))
ANY_BOT, OF_ERRAND = (re.compile("|".join([*(re.escape(head).replace(re.escape("{alias}"), r"[^\]\n]+") for head in heads), *(re.escape(head.replace(NAME, "")) for head in heads if head.replace(NAME, "") in BARE_HEADS)]))
                      for heads in ((CHATTING, WORKING, CHARGED, ON_DESK, LINKING, LINKED, HANDED), (CHARGED, ON_DESK)))      # PLAIN 은 사람도 쓰는 꼴이라 뺀다
NAMED = re.compile(r"\[[^\]\n]+ · (?=(?:" + "|".join(re.escape(head[1:]) for head in BARE_HEADS) + "))")


@functools.cache
def _calls(alias: str) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """휴대폰에서 급히 적은 꼴까지 — 느낌표 뒤나 이름 안의 띄어쓰기, 「야 · 님」, 곧바로 붙은 물음표, 글 끝에 부른 이름."""
    name = r"\s*".join(map(re.escape, "".join(alias.split()))) + "(?:아|야|님|씨)?"
    return re.compile(rf"!\s*{name}(?:[,:]|[.?!~]+(?=\s|$)|(?=\s|$))[\s,:]*"), re.compile(rf"\s!{name}[.?!~]*\s*$")


def called(said: str, alias: str) -> str | None:
    head, tail = _calls(alias)
    if found := head.match(said):
        return said[found.end():]
    found = tail.search(said)
    return said[:found.start()].rstrip() if found else None


def typed(said: str, alias: str) -> str | None:
    """느낌표를 빼거나 이름의 한 글자를 틀리게 부른 글이면 이름 뒤의 말, 아니면 None — 혼자 보는 방의 글에만 댄다: 여럿이 있는 방에서는 이름을 말한 것일 수 있다."""
    first, *rest = said.lstrip("! ").split(None, 1) or [""]
    word = re.sub(r"[,:.?!~]+$", "", first)
    if word != alias and word[:-1] != alias and not (len(alias) >= TYPO_LEAST and any(_one_off(x, alias) for x in (word, word[:-1] if word[-1:] in ("아", "야", "님") else word))):
        return None
    return rest[0] if rest else ""


def _one_off(word: str, alias: str) -> bool:
    return len(word) == len(alias) and sum(a != b for a, b in zip(word, alias)) == 1


def alone(said: str, mark: str) -> bool:
    return any(line.strip(TRIM) == mark for line in said.splitlines())


def by_bot(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, CHATTING, WORKING, CHARGED, ON_DESK, LINKING, LINKED, PLAIN, HANDED)


def any_bot(own: str) -> bool:
    return bool(ANY_BOT.match(own))


def unnamed(said: str) -> str:
    return NAMED.sub("[", said, count=1) if NAMED.match(said) else said


def nameless(own: str) -> bool:
    return own.startswith(BARE_HEADS)


def on_desk(own: str) -> bool:
    return own.startswith(ON_DESK.replace(NAME, ""))


def named(own: str, name: str) -> str:
    return f"[{name} · {own[1:]}" if name and nameless(own) else own


def of_errand(own: str) -> bool:
    return bool(OF_ERRAND.match(own))


def of_work(own: str, names: Iterable[str]) -> bool:
    return _headed(own, names, WORKING, HANDED)


def bare(words: str, names: list[str]) -> str:
    said = next((x for n in names if (x := called(words, n)) is not None), None)
    return said if said is not None else words.partition("]")[2].strip() if by_bot(words, names) or nameless(words) else words


def _headed(own: str, names: Iterable[str], *heads: str) -> bool:
    return own.startswith(tuple(head.format(alias=n) for n in names for head in heads))
