"""조직에게 하신 허락(「노무그룹」 줄)이 이 방의 누구에게 서나를, 방의 분들이 회사 주소록에서 어느 조직에 드나로 낸다.

부르는 꼴::

    homes = homes_of(mails)              # 회사 계정 → 그분의 소속 「회사 › 본부 › … › 부서」. 못 찾은 분은 빠진다. 1 초에서, 처음 보는 분이 많거나 로그인을 다시 하면 1 분 남짓
    depts = found("노무그룹", homes)     # 그분들의 소속에 선 그 이름의 조직 — 줄의 열쇠 → 맨 위부터의 길. 열쇠를 대면 그것 하나다
    got = searched("노무그룹")           # 방에 그 조직 분이 없을 때 — 회사 주소록 전체에서(``Searched``)
    name = named(key, homes)             # 표에 설 이름 — 같은 이름의 조직이 또 있으면 길로 가른다
    depts = depts_of(sheet)              # 표에 선 조직 줄의 <누가> → 열쇠
    got = stands(sheet, homes)           # ``got.on(계정)`` · ``got.agent(이름)`` 이 그 이가 드는 줄의 <누가> 다. 못 가렸으면 "" — 안 든다는 답과 다르고, 들 수도 있는 줄은 ``got.maybe(계정)`` 이 낸다

``mails`` 는 회사 계정 → 메일 주소(``dispatch_present.Here.mails``)다. 아래 조직의 분까지 그 조직에 든다. 한 분에게 줄이 여럿이면 그분만의 줄이 이기고,
다음은 가장 좁은 조직의 줄이다. 소속과 조직은 스킬 company-directory 가 찾는다 — 그룹사 · 협력사 분까지, 조직도가 없으면 받아서.
"""

from __future__ import annotations

import pathlib
import tempfile
from collections.abc import Iterable
from typing import NamedTuple

import agent_beside  # noqa: F401
import company
from cli import Stop, person_said
from dispatch_sheet import AGENTS, ANYONE, Sheet, whose
from ep_session import squash

KEY = "조직:"               # 줄의 열쇠가 조직이라는 표 — 뒤는 그 조직의 길
STEP = " › "                # 주소록이 소속을 잇는 글자(``identity.PATH_SEP``)
SAMPLES = 10                # 조직을 찾을 때 소속을 물어보는 분의 수 — 그 조직의 한 분이면 길이 선다
HELD_MARKS = ("- ", "· ")  # 주소록 명령이 하나로 못 세운 것을 늘어놓는 줄의 머리
SEARCHES = (("--dept", "{}", "--sub"), ("--finder", "조직:{}"))      # 우리 회사 조직도, 다음은 그룹사까지 드는 사람찾기


def homes_of(mails: dict[str, str]) -> dict[str, str]:
    paths = _paths(mails.values())
    return {id: paths[mail.casefold()] for id, mail in mails.items() if mail.casefold() in paths}


def _paths(mails: Iterable[str]) -> dict[str, str]:
    """메일 주소(소문자) → 소속. 사내 로그인이 끊겨 못 찾은 분이 있으면 다시 붙어 한 번 더 묻는다."""
    asked = list(dict.fromkeys(x.casefold() for x in mails if "@" in x))
    got = _known(asked)
    if lacks := [x for x in asked if x not in got]:
        company.hand(company.IDENTITY, ["show", *lacks], company.MAIL_S)      # ``lookup`` 은 있는 로그인으로만 묻고, ``show`` 는 다시 붙어 찾은 것을 적어 둔다
        got |= _known(lacks)
    return got


def _known(mails: list[str]) -> dict[str, str]:
    try:
        return {mail: one["path"] for mail, one in company.identities(mails).items() if one.get("path")} if mails else {}
    except Stop:
        return {}


def found(who: str, homes: dict[str, str]) -> dict[str, str]:
    want, got = [squash(x) for x in who.removeprefix(KEY).split(STEP)], {}
    for path in homes.values():
        steps = path.split(STEP)
        for n in range(len(want), len(steps) + 1):
            if [*map(squash, steps[n - len(want) : n])] == want:
                at = STEP.join(steps[:n])
                got[KEY + at] = at
    return {who: got[who]} if who in got else got


class Searched(NamedTuple):
    depts: dict[str, str]
    shut: str = ""                # 사내 로그인이 없어 주소록에 못 물은 까닭
    said: str = ""                # 물었는데 한 조직으로 안 섰을 때 주소록이 댄 말 — 없다 · 이름이 비슷한 조직들 · 너무 많아 안 이었다


def searched(who: str) -> Searched:
    shut, rows = "", []
    name = who.removeprefix(KEY).split(STEP)[-1]
    with tempfile.TemporaryDirectory(prefix="agent-dept-") as tmp:
        for i, asked in enumerate(SEARCHES):
            code, said, people = company.found([x.format(name) for x in asked], pathlib.Path(tmp) / str(i))
            one = {(x["dept"], x["dept_code"]): x["email"] for x in people or [] if x.get("email")}
            if got := found(who, _paths([one[at] for at in sorted(one, key=lambda at: squash(at[0]) != squash(name))[:SAMPLES]])):
                return Searched(got)
            shut = person_said(said) if code == company.EXIT_SESSION else shut
            rows += [x for x in said.splitlines() if x.lstrip().startswith(HELD_MARKS)][:SAMPLES]
    return Searched({}, shut, "\n".join(rows))


def named(key: str, homes: dict[str, str]) -> str:
    path = key.removeprefix(KEY)
    name = path.split(STEP)[-1]
    return path if found(name, homes).keys() - {key} else name


def _keys(sheet: Sheet) -> dict[str, str]:
    """지금 표에 선 줄의 것만 — 「이번만」 뺀 줄이 돌아올 때 쓰려고 뺀 줄의 열쇠도 파견서에 남는다."""
    rows = set(map(whose, sheet.others))
    return {who: key for who, key in sheet.keys if who in rows}


def depts_of(sheet: Sheet) -> dict[str, str]:
    return {who: key for who, key in _keys(sheet).items() if key.startswith(KEY)}


class Stands(NamedTuple):
    rows: dict[str, str]          # 회사 계정(소문자) → 그분이 드는 줄의 <누가>
    loose: set[str]               # 누구의 줄인지 못 묶은 줄의 <누가>
    depts: set[str]               # 조직 줄의 <누가>
    homed: set[str] | None        # 소속을 아는 계정(소문자) — 조직 줄이 없어 견줄 일이 없으면 None
    agents: set[str]              # 제 줄이 따로 있는 에이전트의 이름

    def lost(self, id: str) -> bool:
        """조직 줄이 있는데 이 계정의 소속을 모르나."""
        return self.homed is not None and id.casefold() not in self.homed

    def on(self, id: str) -> str:
        """그분이 드는 줄. 어느 줄에도 안 드는 것이 분명하면 ``ANYONE``, 못 가렸으면 "" 다."""
        return self.rows.get(id.casefold()) or ("" if self.loose or self.lost(id) else ANYONE)

    def maybe(self, id: str = "") -> set[str]:
        """못 가린 이가 들 수도 있는 줄 — 계정에 묶인 줄은 그분의 것이 아님이 분명해 안 든다."""
        return self.loose | (self.depts if id and self.lost(id) else set())

    def agent(self, name: str) -> str:
        return name if name in self.agents else "" if self.loose else AGENTS


def stands(sheet: Sheet, homes: dict[str, str]) -> Stands:
    keys = _keys(sheet)
    depts = {who: key.removeprefix(KEY) for who, key in depts_of(sheet).items()}
    own = {key.casefold(): who for who, key in keys.items() if key != who and not key.startswith(KEY)}
    rows = {}
    for who, at in sorted(depts.items(), key=lambda x: x[1].count(STEP)):      # 좁은 조직을 나중에 덮어 적는다
        rows |= {id.casefold(): who for id, path in homes.items() if f"{path}{STEP}".startswith(f"{at}{STEP}")}
    loose = set(map(whose, sheet.others)) - {ANYONE, AGENTS} - keys.keys()
    return Stands(rows | own, loose, set(depts), set(map(str.casefold, homes)) if depts else None, {who for who, key in keys.items() if key == who})
