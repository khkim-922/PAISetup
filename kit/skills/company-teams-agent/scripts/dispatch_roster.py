"""보낸 방에 누가 있나를 서버에 물어, 표(「다른 분이 시키면」)의 줄을 그 이의 계정이나 회사 조직에 묶고, 나간 이의 줄을 뺀다.

부르는 꼴::

    sheet, loose, here = tied(sheet, held.others, here)      # 새로 적은 줄을 명단의 계정이나 조직에 묶은 파견서 · 명단을 못 봐 못 묶은 줄의 첫 칸 · 소속까지 찾은 명단. 여럿에 걸리거나 아무 데도 없는 이름이면 ``Bad``
    due(sheet, state)          # 다시 물을 때인가 — 지난번에 물은 뒤 답할 말이 왔다
    news = refreshed(id)       # 묻고 맞춘 뒤 켠 사람에게 할 말 — 바뀐 것이 없으면 "". 몇 초 걸린다
    there = present(sheet, state.people, state.first, state.unseen, state.homes)      # 표에 설 꼴(``dispatch_words.There``)
    seen(state, here)          # 물은 답(``dispatch_present.Here``)을 장부에 적는다 — 못 본 쪽은 앞의 것을 둔다

들어온 이는 저절로 따로 줄이 없는 이의 줄에 든다. 한 이에게만 하신 허락은 그 이가 나가면 끝난다 — 다시 들어오면 새로 정하신다.
사람의 열쇠는 회사 계정, 에이전트의 열쇠는 방에 선 이름, 조직의 열쇠는 회사부터의 길이다. 조직의 줄은 누가 나가도 그대로 서고, 누가 드는지는 ``dispatch_groups`` 가 그분들의 소속으로 정한다.
"""

from __future__ import annotations

import re
from dataclasses import replace

import dispatch_book as B
import dispatch_groups as G
import dispatch_helpers as L
from dispatch_present import OUTSIDE, Here, look
from dispatch_rooms import named
from dispatch_scene import crowd
from dispatch_sheet import AGENTS, ANYONE, BAR, HEARS_ALL, NOTHING, OTHERS, PROGRAM, SEP, WORKING, Bad, Sheet, whose
from dispatch_terms import alone
from dispatch_words import There
from teams_body import called_name

NEWS = "{name} · 「{room}」에 있는 분이 바뀌었습니다.\n{rows}\n달리 하시려면 여기에 말씀해 주십시오."
CAME, CAME_AGENT = "- 들어온 분: {{names}} — 「{row}」 줄대로 대합니다", f"- 들어온 에이전트: {{names}} — 「{AGENTS}」 줄대로 대합니다"
BOTH = "- 지금은 부르지 않은 말에도 답하게 되어 있어 그 에이전트와 같은 말에 함께 답할 수 있습니다. 「부를 때만 답하게」 하시면 바꿉니다"
GUESTS = "- 이 방에 지금 {names}이 있습니다"
LEFT, DROPPED = "- 나간 이: {names}", "- 따로 허락하신 줄을 뺐습니다: {names}"
WORDS = re.compile(r"[^\W_]+")
SAME_NAME = "「{name}」 이 여럿이다. 어느 쪽인지 여쭙고, <누가> 에 그 줄의 열쇠를 그대로 댄다.\n{rows}"
MOST = 20                  # 여럿일 때 대는 줄의 수
NOT_HERE = f"「{{name}}」 은 지금 그 방에 있는 이가 아니고, 회사 주소록에서 그 이름의 조직 하나로도 못 가렸다. 한 분이면 방에 있는 이름으로({{people}}), 조직이면 주소록에 선 이름만 적는다. 방에 있는 분들의 소속 — {{homes}}. 그 밖의 묶음이면 한 분씩 적거나 「{ANYONE}」 줄로 정한다{{said}}"
BOOK_SAID = ".\n주소록의 답:\n{said}"
NO_BOOK = "「{name}」 은 지금 그 방에 있는 이가 아니다. 한 분이면 방에 있는 이름으로 적는다({people}). 조직 이름인지는 회사 주소록에 못 물어 못 가렸다({why}) — 스킬 ep-login 으로 사내 로그인을 세운 뒤 다시 한다"


def tied(sheet: Sheet, held: tuple[str, ...], here: Here) -> tuple[Sheet, list[str], Here]:
    there = {**{k: x for k, x in (here.people or {}).items() if k != OUTSIDE}, **{x: x for x in here.names}}
    calls = [called_name(x) for x in there.values()]
    keys, rows, loose = dict(sheet.keys), [], []
    here = here._replace(homes=G.homes_of(here.mails)) if G.depts_of(sheet) or _strange(sheet, held, there) else here
    for row in sheet.others:
        who, (_, bar, does) = whose(row), row.partition(BAR)
        if row in held or not bar or who in (ANYONE, AGENTS):
            rows.append(row)
            continue
        asked = G.Searched(_one(there, who) or G.found(who, here.homes) or _held(keys, who))
        if not (got := asked.depts):
            got = (asked := G.searched(who)).depts
        if len(got) > 1:
            raise Bad(SAME_NAME.format(name=who, rows="\n".join([*(f"- {full}: `{key}`" for key, full in list(got.items())[:MOST]), *([f"- 그 밖에 {len(got) - MOST}"] if len(got) > MOST else [])])))
        keys.pop(who, None)
        if not got:
            if here.people is not None and not here.unseen:
                raise Bad((NO_BOOK if asked.shut else NOT_HERE).format(name=who, people=SEP.join(calls), why=asked.shut, said=BOOK_SAID.format(said=asked.said) if asked.said else "", homes=SEP.join(list(dict.fromkeys(here.homes.values()))[:MOST]) or NOTHING))
            loose.append(who)
            rows.append(row)
            continue
        (key, full), = got.items()
        name = G.named(key, here.homes) if key.startswith(G.KEY) else full if key == full or calls.count(called_name(full)) > 1 else called_name(full)
        if key.startswith(G.KEY) and (G.STEP in who or keys.get(name, key) != key):      # 같은 이름의 조직 가운데 고르셨거나, 다른 하나가 표에 이미 섰다
            name = full
        keys[name] = key
        rows.append(f"{name} {BAR}{does}")
    last = {keys.get(whose(x), whose(x)): x for x in reversed(rows)}      # 한 이를 달리 부른 두 줄이면 새로 적은 앞의 것이 선다
    return replace(sheet, others=tuple(reversed(last.values())), keys=tuple(keys.items())), loose, here


def _strange(sheet: Sheet, held: tuple[str, ...], there: dict[str, str]) -> bool:
    """새로 적은 줄 가운데 방에 있는 이의 이름이 아닌 것 — 조직일 수 있는 줄 — 이 있나."""
    return any(BAR in x and whose(x) not in (ANYONE, AGENTS) and not _one(there, whose(x)) for x in sheet.others if x not in held)


def _one(there: dict[str, str], who: str) -> dict[str, str]:
    return named(there, who) or _titled(there, who)


def _held(keys: dict[str, str], who: str) -> dict[str, str]:
    """표에 이미 선 조직 줄 — 그 조직 분이 다 나간 뒤에도 고칠 수 있다."""
    key = keys.get(who, "")
    return {key: key.removeprefix(G.KEY)} if key.startswith(G.KEY) else {}


def _titled(there: dict[str, str], who: str) -> dict[str, str]:
    """「김민수 과장」 — 이름에 붙인 직급 · 부서가 온 이름에 그대로 있는 이."""
    name, *more = WORDS.findall(who) or [""]
    return {key: full for key, full in there.items() if more and called_name(full) == name and {*more} <= {*WORDS.findall(full)}}


def due(sheet: Sheet, state: B.State) -> bool:
    if sheet.boss or not crowd(sheet.conv) or alone(sheet) or OTHERS in state.once:      # 켠 사람의 말만 들으면 표가 없고, 「이번만」 고친 표는 되돌린 뒤에 맞춘다
        return False
    return any(x["came"] > state.looked for x in state.due)


def present(sheet: Sheet, people: dict[str, str], agents: list[str], unseen: bool, homes: dict[str, str]) -> There:
    got, calls = G.stands(sheet, homes), {key: name if key == OUTSIDE else called_name(name) for key, name in people.items()}
    on = {key: got.rows.get(key.casefold(), "") if got else "" for key in calls}
    lost = not people or any(got.lost(key) for key in calls if got and key != OUTSIDE)      # 비어 보여도 아무도 없다고는 못 한다
    groups = {who: [calls[key] for key in calls if on[key] == who] or (None if lost else []) for who in G.depts_of(sheet)}
    return There([name for key, name in calls.items() if not on[key]], agents, unseen, groups)


def seen(state: B.State, here: Here) -> None:
    state.looked = here.asked
    state.unseen = bool(here.unseen)
    if here.people is not None:
        state.people = here.people
        state.homes = {id: home for id in here.people if (home := here.homes.get(id) or state.homes.get(id))}
    state.first = state.first if here.unseen else here.names


def refreshed(id: str) -> str:
    sheet = B.one(id)
    here = look(sheet, asks=False)
    if G.depts_of(sheet):
        here = here._replace(homes=G.homes_of(here.mails))
    with B.writing():
        sheet = B.one(id)
        with B.edit(id) as state:
            was = (state.people, state.first)
            known = (bool(state.people), bool(state.looked) and not state.unseen)
            seen(state, here)
            now = (state.people, state.first)
            gone = _gone(sheet, here)
            if sheet.state != WORKING or was == now and not gone:
                return ""
            state.changed |= {OTHERS: str(state.looked)}      # 글은 차례를 열 때 지금 표로 짓는다. 값이 매번 달라야 도는 차례가 맺으며 새 바뀜까지 지우지 않는다
        if gone:
            sheet = B.write(replace(sheet, others=tuple(x for x in sheet.others if whose(x) not in gone), keys=tuple(x for x in sheet.keys if x[0] not in gone)), PROGRAM, f"방에서 나간 이의 줄을 뺐다: {SEP.join(gone)}")
            L.follow(sheet)
    rows = _rows(sheet, state.homes, tuple(a if k else b for a, b, k in zip(was, now, known)), now, gone)      # 처음 본 명단은 바뀐 것이 아니다
    return NEWS.format(name=sheet.name, room=sheet.room, rows="\n".join(rows)) if rows else ""


def _gone(sheet: Sheet, here: Here) -> list[str]:
    """지금 방에 없는 이의 줄 — 사람이든 에이전트든 명단을 못 본 쪽은 없다고 치지 않는다."""
    keys, agents, people = dict(sheet.keys), here.names, here.people
    return [who for who in map(whose, sheet.others) if (key := keys.get(who)) and not key.startswith(G.KEY) and (key not in agents and not here.unseen if key == who else people is not None and key not in people)]


def _rows(sheet: Sheet, homes: dict[str, str], was: tuple[dict[str, str], list[str]], now: tuple[dict[str, str], list[str]], gone: list[str]) -> list[str]:
    mine = {x.name for x in B.every()}                                   # 켠 사람이 보내고 거둔 것은 이미 아신다
    came, left = ({key: called_name(name) for key, name in a.items() if key not in b and key != OUTSIDE} for a, b in ((now[0], was[0]), (was[0], now[0])))
    got = G.stands(sheet, homes)
    on = {key: got and got.on(key) or ANYONE for key in came}
    new = [(CAME.format(row=row), [name for key, name in came.items() if on[key] == row]) for row in dict.fromkeys(on.values())]
    agents, quit_ = ([x for x in a if x not in b and x not in mine] for a, b in ((now[1], was[1]), (was[1], now[1])))
    guests = now[0].get(OUTSIDE, "")
    told = (*new, (GUESTS, [guests] if guests and guests != was[0].get(OUTSIDE) else []), (CAME_AGENT, agents), (BOTH, agents if sheet.listens in HEARS_ALL else []), (LEFT, [*left.values(), *quit_]), (DROPPED, gone))
    return [text.format(names=SEP.join(names)) for text, names in told if names]
