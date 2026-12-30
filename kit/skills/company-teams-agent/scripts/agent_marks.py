"""방의 글에서 에이전트를 부른 말(느낌표를 빼거나 이름을 한 글자 틀려도 알아듣는다)과 에이전트가 올린 글을 글자만 보고 가른다.

부르는 꼴::

    question = called(own, alias)        # 에이전트를 부른 말이면 이름 뒤의 말(없으면 ""), 아니면 None — 줄바꿈이 든 글도 받는다. ``unmarked=True`` 면 느낌표 없이 이름으로 시작한 말도
    typed(own, alias)                    # 느낌표를 빼거나 한 글자를 틀리게 부른 말이면 이름 뒤의 말
    PLAIN.format(alias=…)                # 켠 사람의 이름으로 서는 에이전트의 글(「나에게 채팅」) 앞에 다는 이름
    summons(own, alias)                  # 「!이름 소환」 인가 — 느낌표와 이름이 다 맞아야 한다
    any_bot(own)                         # 앞의 표로 보아 에이전트가 올린 글인가 — 이름을 몰라도 꼴로 안다
    by_bot(own, name)                    # 이 이름의 에이전트가 올린 글인가 — ``own`` 은 이름을 되돌린 글이다
    bare(own)                            # 앞의 표를 뗀 글
    uncalled(said, alias)                # 이 에이전트를 부른 느낌표만 뗀 글 — 이름은 남는다
    named(own, name)                     # 이름 없는 표에 이름을 되돌린 글
"""

from __future__ import annotations

import functools
import re

TYPO_LEAST = 3                # 이보다 짧은 이름은 한 글자만 달라도 다른 말이다
ONE_WORD = re.compile(r"[^\s\[\]!@,:/\\?*<>|\"]{1,20}")      # 에이전트의 이름 — 방에서 부르고 폴더의 이름도 된다
NOT_NAME = "이름은 띄어쓰기와 기호 없는 스무 글자 안의 한 낱말이어야 합니다."
CALL = "!"                    # 에이전트를 부르는 글의 머리 — 뒤에 이름이 붙는다
SUMMON = "소환"               # 아직 안 보낸 방에서 듣는 하나뿐인 말
SUMMONS = re.compile(rf"{SUMMON}(?:해(?:줘|요|라)?|할게)?(?=\W|$)")      # 「소환장」 · 「소환하지 마」 는 아니다
PLAIN = "[{alias}]"
# 새로 달지 않지만 방에 이미 선 글과 옛 판을 쓰는 분의 에이전트가 올리는 글에 있다 — 빠뜨리면 에이전트의 글을 사람의 말로 읽는다
OLD = ("[{alias} · 자동 답변]", "[{alias} · 채팅 모드]", "[{alias} · 업무 모드]", "[{alias} · 위임 모드]", "[{alias} · 봇 연결]", "[{alias} · 맡은 일]")
NAME = "{alias} · "           # 에이전트가 제 이름과 아이콘으로 올린 글의 표에는 이것이 없다
NAMELESS = tuple(head.replace(NAME, "") for head in OLD[:4])
ANY_BOT = re.compile("|".join([*(re.escape(head).replace(re.escape("{alias}"), r"[^\]\n]+") for head in OLD), *map(re.escape, NAMELESS)]))      # PLAIN 은 사람도 쓰는 꼴이라 뺀다


@functools.cache
def _calls(alias: str, unmarked: bool) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """휴대폰에서 급히 적은 꼴까지 — 느낌표 뒤나 이름 안의 띄어쓰기, 「야 · 님」, 곧바로 붙은 물음표, 글 끝에 부른 이름. Teams 의 언급(@)은 이름만 글에 남는다."""
    name = r"\s*".join(map(re.escape, "".join(alias.split()))) + "(?:아|야|님|씨)?"
    return re.compile(rf"[!@]{'?' if unmarked else ''}\s*{name}(?:[,:]|[.?!~]+(?=\s|$)|(?=\s|$))[\s,:]*"), re.compile(rf"\s!{name}[.?!~]*\s*$")


def called(said: str, alias: str, unmarked: bool = False) -> str | None:
    head, tail = _calls(alias, unmarked)
    if found := head.match(said):
        return said[found.end():]
    found = tail.search(said)
    return said[:found.start()].rstrip() if found else None


def summons(said: str, alias: str) -> bool:
    return said.startswith(CALL) and SUMMONS.match(called(said, alias) or "") is not None


def typed(said: str, alias: str) -> str | None:
    """느낌표를 빼거나 이름의 한 글자를 틀리게 부른 글이면 이름 뒤의 말, 아니면 None — 켠 사람의 글에만 댄다: 다른 분의 글에서는 비슷한 다른 말일 수 있다. 이름에 한 글자가 더 붙은 말(「!안내는」)은 느낌표가 있어야 부른 말이다: 없으면 「안내장」 같은 여느 낱말이다."""
    first, *rest = said.lstrip("! ").split(None, 1) or [""]
    word = re.sub(r"[,:.?!~]+$", "", first)
    if word != alias and not (said.startswith(CALL) and word[:-1] == alias) and not (len(alias) >= TYPO_LEAST and any(_one_off(x, alias) for x in (word, word[:-1] if word[-1:] in ("아", "야", "님") else word))):
        return None
    return rest[0] if rest else ""


def uncalled(said: str, alias: str) -> str:
    head, tail = _calls(alias, False)
    if said.startswith(CALL) and (head.match(said) or typed(said, alias) is not None):
        return said.removeprefix(CALL).lstrip()
    if found := tail.search(said):
        return said[:found.start()] + found[0].replace(CALL, "", 1)
    return said


def _one_off(word: str, alias: str) -> bool:
    return len(word) == len(alias) and sum(a != b for a, b in zip(word, alias)) == 1


def any_bot(own: str) -> bool:
    return bool(ANY_BOT.match(own))


def by_bot(own: str, name: str) -> bool:
    return own.startswith(tuple(head.format(alias=name) for head in (PLAIN, *OLD)))


def bare(own: str) -> str:
    return own.partition("]")[2].strip() if any_bot(own) else own


def named(own: str, name: str) -> str:
    return f"[{name} · {own[1:]}" if name and own.startswith(NAMELESS) else own
