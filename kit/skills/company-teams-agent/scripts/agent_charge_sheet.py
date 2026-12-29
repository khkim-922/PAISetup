"""맡은 일의 허락 한 장 — 대화가 적은 글에서 읽고, 켠 사람에게 보일 꼴과 AI 에 되돌려 줄 꼴로 적는다. 글자만 다룬다.

부르는 꼴::

    left, wishes = wishes_in(said)          # 대화의 답에서 「[맡기기 <이름>]」과 「[전하기 <이름>]」 토막을 뗀다 — ``Wish(이름, 적은 글, 전하는 것인가)``
    sheet = read(wish.words)                # ``Sheet`` — 빠진 칸이나 못 읽은 날이 있으면 까닭을 든 ``Lacking``
    text = written(sheet)                   # 읽은 그 꼴로 다시 적은 글
    sheet = amended(sheet, words)           # 챙기는 중에 켠 사람이 바꾸신 칸만 고친 한 장
    passed(sheet.until)                     # 그날이 지났나
    waits(sheet)                            # 처음 글을 보낼 때가 아직 안 됐나 — 연습은 보낼 것이 없어 안 기다린다
    sheet = read_clerk(words)               # 전용 에이전트의 한 장 — 상대 한 분과 끝나는 날이 없고, 칸의 이름이 ``CLERK`` 이다

한 장은 상대가 사람이든 에이전트든 같은 꼴이다.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Iterable
from typing import NamedTuple

REPORT = "전하기"                           # 맡은 일이 시킨 일의 결과 — 대화가 이 표지로 돌려준다
MARK = re.compile(rf"^[ \t>*`]*\[(맡기기|{REPORT}) ([^\]\n]+)\][ \t*`]*$", re.M)
OTHER_MARK = re.compile(r"^[ \t>*`]*(?:\[한 장 끝\][ \t*`]*$\n?|(?=\[부탁(?: 거두기)? [^\]\n]+\][ \t*`]*$))", re.M)      # 한 장이 여기서 끝난다 — 프로그램이 읽는 다른 표지는 상대에게 보낼 글이 아니다
FIRST = "첫 글"                              # 끝 칸 — 그 뒤는 다 상대에게 보낼 글이다
NAMES = {"job": "일", "goal": "끝", "until": "기한", "free": "알아서", "ask": "여쭐 것", "facts": "아는 것", "skills": "자료", "room": "방", "mail": "회사 메일", "send": "보낼 때", "practice": "연습", "human": "사람에게"}
AMENDS = ("job", "goal", "until", "free", "ask", "facts", "skills")      # 챙기는 중에 켠 사람의 말로 고칠 수 있는 칸
CLERK = {"job": "하는 일", "when": "나설 때", "goal": "다 되면", "ask": "여쭐 것", "facts": "아는 것", "skills": "자료", "repo": "이슈", "practice": "연습"}
FIELD = r"^[ \t>*`-]*({names})[ \t*`]*[:：][ \t*`]*(.*)$"
FENCE = re.compile(r"^[ \t]*```\w*[ \t]*$\n?", re.M)
OWNER_NAME = "[내 이름]"      # 대화가 켠 사람의 이름을 모르니 이 자리를 비워 적는다 — 받는 쪽이 채운다
NONE = re.compile(r"(?:없음|없다|아니오|아니|-|x)?[.\s]*", re.I)
ALONE = "1:1"
ONE_TO_ONE = re.compile(r"1\s*:\s*1(?:\s*(?:채팅|대화|방))?")
DATE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
TIME = re.compile(r"(\d{1,2}):(\d{2})")
MORNING = datetime.time(9)                  # 날만 적었으면 이때 보낸다
REPO = re.compile(r"[\w.-]+/[\w.-]+")
NO_END = "9999-12-31"                       # 전용 에이전트의 일은 끝나는 날이 없다
ANSWERED = "물은 것에 다 답한다"
REPLIED = "상대의 답을 받는다"                # 끝을 안 적은 맡은 일의 끝
USUAL_DAYS = 7                              # 기한을 안 적은 맡은 일의 기한
MOST_DAYS = 31                              # 이보다 먼 기한은 이날로 당긴다 — 잊고 둔 일이 방을 계속 듣지 않게


SKILLS = {"company-approval": "결재", "company-calendar": "일정", "company-directory": "주소록", "company-mail": "메일", "company-meeting-room": "회의실", "company-regulation": "사규",
          "company-work": "오늘 보고 · 업무 파일", "company-ecm": "문서함"}      # 사람에게 보이는 이름 — 없는 것은 스킬 이름 그대로 보인다


class Lacking(Exception):
    """한 장이 덜 찼다 — 무엇이 빠졌는지 든다."""


class Wish(NamedTuple):
    who: str
    words: str
    report: bool = False


class Sheet(NamedTuple):
    job: str
    goal: str
    until: str                              # 「2027-01-05」 — 이날까지 챙긴다
    first: str                              # 상대에게 처음 보낼 글
    free: str = ""
    ask: str = ""
    facts: str = ""
    skills: tuple[str, ...] = ()            # 열어 봐도 되는 스킬의 이름 — 모르는 것은 적힌 그대로다
    room: str = ""                          # 여럿이 있는 방에서 챙길 때 그 방의 이름 — 상대와의 1:1 이면 ""
    mail: str = ""                          # 상대의 회사 메일 — 1:1 방이 아직 없으면 이것으로 연다
    send: str = ""                          # 처음 글을 보낼 때 「2027-01-05 13:00」 — 허락하시면 바로면 ""
    practice: bool = False                  # 방에는 안 올리고 켠 사람에게만 보인다
    human: bool = False                     # 그분도 에이전트를 켜 두셨어도 에이전트끼리 하지 않고 그분께 바로 말한다
    when: str = ""                          # (전용 에이전트) 어떤 말에 나서고 어떤 말에 가만히 있나
    repo: str = ""                          # (전용 에이전트) 이슈를 올려도 되는 GitHub 저장소 「주인/저장소」


def wishes_in(said: str) -> tuple[str, list[Wish]]:
    if MARK.search(said):
        said = FENCE.sub("", said)         # 한 장을 코드 울타리로 감싸 적기도 한다
    marks = list(MARK.finditer(said))
    left, wishes = [said[:marks[0].start()] if marks else said], []
    for m, end in zip(marks, [*(m.start() for m in marks[1:]), len(said)]):
        words = said[m.end():end]
        if other := OTHER_MARK.search(words):
            left.append(words[other.end():])
            words = words[:other.start()]
        wishes.append(Wish(m[2].strip(), words.strip(), m[1] == REPORT))
    return "\n\n".join(filter(None, map(str.strip, left))), wishes


def field_of(names: Iterable[str]) -> re.Pattern[str]:
    """「<칸의 이름>: 글」 한 줄 — ``names`` 는 그 한 장의 칸들."""
    return re.compile(FIELD.format(names="|".join(map(re.escape, names))))


def fields_in(words: str, names: Iterable[str]) -> dict[str, str]:
    """적힌 칸의 이름 → 그 글."""
    field = field_of(names)
    got: dict[str, list[str]] = {}
    now = ""
    for line in words.splitlines():
        found = None if now == FIRST else field.match(line)
        if found:
            now, line = found[1], found[2]
        if now:
            got.setdefault(now, []).append(line)
    return {name: "\n".join(lines).strip() for name, lines in got.items()}


def _rows(words: str, names: dict[str, str]) -> tuple[dict[str, str], str]:
    """(칸마다의 글 — 없다고 적었으면 "", 처음 보낼 글)."""
    got = fields_in(words, (*names.values(), FIRST))
    row = {key: unless_none(got.get(name, "")) for key, name in names.items()}
    return {**row, "skills": _skills(row["skills"]), "practice": bool(row["practice"])}, unless_none(got.get(FIRST, ""))


def unless_none(text: str) -> str:
    return "" if NONE.fullmatch(text) else text


def _skills(said: str) -> tuple[str, ...]:
    """「메일, company-ecm」 → 스킬의 이름들."""
    named = {label: skill for skill, labels in SKILLS.items() for label in labels.split(" · ")}
    words = filter(None, (x.strip(" .-*`") for x in re.split(r"[,·、\n]", said)))
    return tuple(dict.fromkeys(found[0] if (found := re.search(r"[a-z]+(?:-[a-z0-9]+)+", x)) else next((skill for label, skill in named.items() if x.startswith(label)), x) for x in words))


def read(words: str) -> Sheet:
    row, first = _rows(words, NAMES)
    row["room"] = "" if ONE_TO_ONE.fullmatch(row["room"]) else row["room"]
    if lacks := [name for name, value in ((NAMES["job"], row["job"]), (FIRST, first)) if not value]:
        raise Lacking(" · ".join(lacks))
    until, send = until_of(row["until"], USUAL_DAYS), _send(row["send"])
    if send[:10] > until:
        raise Lacking(f"{NAMES['send']}({send}이 {NAMES['until']} {until} 보다 뒤입니다)")
    return Sheet(**{**row, "goal": row["goal"] or REPLIED, "first": first, "until": until, "send": send, "human": bool(row["human"])})


def amended(sheet: Sheet, words: str) -> Sheet:
    said = {name: text for name, text in fields_in(words, (*NAMES.values(), FIRST)).items() if name in {NAMES[key] for key in AMENDS}}
    return read("\n".join(f"{name}: {text}" for name, text in {**fields_in(written(sheet), (*NAMES.values(), FIRST)), **said}.items()))


def read_clerk(words: str) -> Sheet:
    row, _ = _rows(FENCE.sub("", words), CLERK)
    if lacks := [CLERK[key] for key in ("job", "when") if not row[key]]:
        raise Lacking(" · ".join(lacks))
    repo = REPO.search(row["repo"].removeprefix("https://github.com/"))
    if row["repo"] and not repo:
        raise Lacking(f"{CLERK['repo']}(「{row['repo'][:40]}」을 「주인/저장소」로 못 읽었습니다)")
    return Sheet(**{**row, "goal": row["goal"] or ANSWERED, "repo": repo[0] if repo else "", "until": NO_END, "first": ""})


def until_of(said: str, days: int) -> str:
    """기한의 날 — 안 적었으면 ``days`` 뒤다."""
    today = datetime.date.today()
    if not said:
        return (today + datetime.timedelta(days=days)).isoformat()
    try:
        day = datetime.date(*map(int, DATE.search(said).groups()))
    except (AttributeError, ValueError):
        raise Lacking(f"{NAMES['until']}(「{said[:20]}」을 날짜로 못 읽었습니다)") from None
    return min(max(day, today), today + datetime.timedelta(days=MOST_DAYS)).isoformat()


def _send(said: str) -> str:
    """처음 글을 보낼 때 — 안 적었거나 이미 지났으면 "" 다: 허락하시면 바로 보낸다."""
    if not said:
        return ""
    day, at, now = DATE.search(said), TIME.search(said), datetime.datetime.now()
    try:
        when = datetime.datetime.combine(datetime.date(*map(int, day.groups())) if day else now.date(), datetime.time(*map(int, at.groups())) if at else MORNING)
    except ValueError:
        day = at = None
    if not (day or at):
        raise Lacking(f"{NAMES['send']}(「{said[:20]}」을 때로 못 읽었습니다)")
    return when.strftime("%Y-%m-%d %H:%M") if when > now else ""


def waits(sheet: Sheet) -> bool:
    return not sheet.practice and datetime.datetime.now().strftime("%Y-%m-%d %H:%M") < sheet.send


def written(sheet: Sheet) -> str:
    """빈 칸은 안 적는다 — 「알아서: 없음」이면 아무것도 스스로 못 하는 일로 읽힌다."""
    clerk = sheet.until == NO_END
    row = {**sheet._asdict(), "skills": ", ".join(sheet.skills), "room": sheet.room or ALONE, "practice": "예" if sheet.practice else "", "human": "예" if sheet.human else ""}
    return "\n".join([*(f"{name}: {row[key]}" for key, name in (CLERK if clerk else NAMES).items() if row[key]), *([] if clerk else [f"{FIRST}:\n{sheet.first}"])])


def passed(until: str) -> bool:
    return datetime.date.today().isoformat() > until
