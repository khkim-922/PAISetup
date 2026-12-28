"""함께 하는 일의 한 장 — 대화가 적은 글에서 읽는다. 글자만 다룬다.

부르는 꼴::

    left, shares = shares_in(said)      # 대화의 답에서 「[함께 <일 이름>]」 토막을 뗀다 — ``Share(이름, 적은 글, 끝내는 말인가)``
    sheet = read(share.words)           # ``Sheet`` — 빠진 칸이나 못 읽은 날이 있으면 까닭을 든 ``Lacking``
    people, lead = named(share.words)   # 함께 하실 분들의 이름, 리더의 이름(안 적었거나 켠 사람이면 "")
    passed(until)                       # 그날이 지났나
    same_name(a, b)                     # 띄어쓰기와 대소문자만 다른 이름인가
"""

from __future__ import annotations

import datetime
import re
from typing import NamedTuple

from bot_charge_sheet import DATE, FENCE, MOST_DAYS, NONE, Lacking
from teams_body import called_name

WHO, WHAT, GIVES, UNTIL, LEADER = "누구와", "할 일", "서로 주는 것", "기한", "리더"
MARK = re.compile(r"^[ \t>*`]*\[함께( 끝내기)? ([^\]\n]+)\][ \t*`]*$")
FIELD = re.compile(rf"^[ \t>*`-]*({'|'.join((WHO, WHAT, GIVES, UNTIL, LEADER))})[ \t*`]*[:：][ \t*`]*(.*)$")
OTHER_MARK = re.compile(r"^[ \t>*`]*\[")
MYSELF = re.compile(r"(?:나|저|본인|사용자|\[내 이름\])?")


class Share(NamedTuple):
    name: str
    words: str
    ends: bool = False


class Sheet(NamedTuple):
    what: str
    gives: str                              # 묻지 않고 서로 주는 것 — 허락의 범위다
    until: str                              # 「2027-01-28」 — 이날까지 함께 한다


def shares_in(said: str) -> tuple[str, list[Share]]:
    """토막은 칸의 줄이 이어지는 데까지다 — 칸 뒤에 빈 줄을 두고 적은 글은 방에 놓을 답이다."""
    said = FENCE.sub("", said) if any(map(MARK.match, said.splitlines())) else said
    left: list[str] = []
    found: list[tuple[str, list[str], bool]] = []
    block: list[str] | None = None
    for line in said.splitlines():
        if mark := MARK.match(line):
            found.append((mark[2].strip(), [], bool(mark[1])))
            block = None if mark[1] else found[-1][1]
        elif block is None or OTHER_MARK.match(line) or block and not block[-1].strip() and line.strip() and not FIELD.match(line):
            block = None
            left.append(line)
        else:
            block.append(line)
    return "\n".join(left).strip() if found else said, [Share(name, "\n".join(words).strip(), ends) for name, words, ends in found]


def _fields(words: str) -> dict[str, str]:
    got: dict[str, list[str]] = {}
    now = ""
    for line in words.splitlines():
        if found := FIELD.match(line):
            now, line = found[1], found[2]
        if now:
            got.setdefault(now, []).append(line)
    return {name: "" if NONE.fullmatch(text := "\n".join(lines).strip()) else text for name, lines in got.items()}


def read(words: str) -> Sheet:
    got = _fields(words)
    if lacks := [name for name in (WHAT, GIVES) if not got.get(name)]:
        raise Lacking(" · ".join(lacks))
    return Sheet(got[WHAT], got[GIVES], _until(got.get(UNTIL, "")))


def named(words: str) -> tuple[list[str], str]:
    got = _fields(words)
    who = [called_name(x) for x in re.split(r"[,·、/\n]| 및 ", got.get(WHO, "")) if x.strip()]
    lead = called_name(got.get(LEADER, ""))
    return list(dict.fromkeys(filter(None, who))), "" if MYSELF.fullmatch(lead) else lead


def _until(said: str) -> str:
    """안 적었으면 한 달 뒤이고, 그보다 멀면 그날로 당긴다 — 잊고 둔 일이 폴더를 계속 열어 두지 않게."""
    today = datetime.date.today()
    last = today + datetime.timedelta(days=MOST_DAYS)
    if not said:
        return last.isoformat()
    try:
        return min(max(datetime.date(*map(int, DATE.search(said).groups())), today), last).isoformat()
    except (AttributeError, ValueError):
        raise Lacking(f"{UNTIL}(「{said[:20]}」을 날짜로 못 읽었습니다)") from None


def passed(until: str) -> bool:
    return datetime.date.today().isoformat() > until


def same_name(a: str, b: str) -> bool:
    return "".join(a.split()).casefold() == "".join(b.split()).casefold()
