"""바뀐 사규와 회사 소식지를 보고에 한 번만 알린다 — 규정을 하루 한 번 며칠 거슬러 보나, 안 고른 규정을 한 줄에 몇 개까지 이름 대나가 여기서 정해지고, 처음 본 날에는 아무것도 안 알린다. 소식지에서 고른 읽을거리도
같은 기록으로 한 번만 선다.

    look(folder)                그날의 첫 보고가 챙길 때 한 번 — 받아 둔 목록에서 시행일이 최근인 것과 폐지된 것, 아직 안 알린 것마다의 바뀐 자리(글 파일)
    lines(folder)               모델이 읽을 줄 — 아직 안 알린 것. 모델에게 보인 것만 알린 것이 될 수 있다
    settle(rows, folder)        보고 글의 「규정」 — 보인 것이 아닌 줄은 빼고, 안 적힌 것은 한 줄에 모으고, 알린 날을 적는다
    letters(rows, folder, a)    보고 글의 「읽어 둘 만한 것」 — 회사가 보낸 소식지이고 처음 알리는 것만

처음 본 날에는 그때까지의 것을 다 아는 것으로 치고 아무것도 안 알린다. 못 본 날에는 아무것도 알린 것이 되지 않는다. 같은 날 보고를 다시 지으면 그날 알린 것이 그대로 다시 선다.
"""

from __future__ import annotations

import datetime as dt
import functools
import pathlib
from collections.abc import Callable, Collection

import card_rows as R
import cli
import clock as T
import senders as SD
import store as S
from brief_inline import first_unid, mails_in, readable
from brief_sections import READS, RULES
from company import regulation_answer
from gathered import SHELF

LOOK, TEXTS, TOLD = "rules.json", "rules", "daily-brief-told.json"   # 본 것(모델에게 보인 것은 `shown` 칸) · 바뀐 자리의 글(이상 챙겨 두는 자리) · 알린 것(사용자 폴더)
BACK_DAYS = 30                                   # 지난번 본 날보다 이만큼 더 거슬러 본다 — 시행일이 지나서 오른 것을 놓치지 않게
PAGES_MOST, OPEN_MOST, NAMES_MOST = 20, 30, 8    # 목록을 넘기는 걸음 · 바뀐 자리를 열어 보는 규정 · 한 줄에 이름을 대는 규정
FIRST_DAY = "처음"                               # 이 기능이 처음 본 날에 벌써 있던 것의 표지
NO_TABLE = "이 문서에는 전후대비표가 없다 — 무엇이 바뀌었는지는 개정 내용의 말까지만 안다"
REST = "- **그 밖에 바뀐 규정 {n}건** — {names}"


# ── 하루 한 번 본다 ──────────────────────────────────────────────────────────

def look(folder: pathlib.Path) -> None:
    """오늘 아직 안 봤으면 본다 — 못 보면 까닭을 남기고, 다음 판이 다시 본다."""
    if (before := seen(folder)) and not before["why"]:
        return
    told, got = told_of(folder), {"day": today(), "why": "", "rows": []}
    try:
        got["rows"] = changed(told)
        for row in [r for r in got["rows"] if told["looked"] and r["key"] not in told["rules"]][:OPEN_MOST]:
            row["text"] = opened(folder, row)
    except cli.Stop as stop:
        got["why"] = stop.line
    S.write_json(folder / SHELF / LOOK, got)


def seen(folder: pathlib.Path) -> dict:
    """오늘 본 것 — 아직 안 봤으면 빈 것, 봤는데 못 읽었으면 `why` 에 까닭이 든다."""
    got, _ = S.read_or_empty(folder / SHELF / LOOK)
    return got if got.get("day") == today() else {}


def changed(told: dict) -> list[dict]:
    """시행일이 최근인 문서와 폐지된 문서 — 줄마다 열쇠(번호와 판) · 번호 · 이름 · 판 · 시행일 · 자리 · 맡은 부서."""
    since = dt.date.fromisoformat(told["looked"]) if told["looked"] else T.seoul_now().date()
    days, out = BACK_DAYS + (T.seoul_now().date() - since).days, {}
    for gone in ([], ["--abolished"]):
        start = 0
        for _ in range(PAGES_MOST):
            got = regulation_answer(["recent", "--days", str(days), "--from", str(start), *gone])
            for r in got.get("rows") or []:
                key = f"{r['processIdx']}@{r.get('version')}"
                out[key] = {"key": key, "idx": r["processIdx"], "name": r.get("processName") or "", "rev": str(r.get("version") or ""),
                            "at": r.get("enforcementDate") or "", "path": r.get("path") or "", "dept": r.get("deptnm") or "", "gone": bool(gone), "text": ""}
            start += len(got.get("rows") or [])
            if not got.get("rows") or start >= got.get("count", 0):
                break
    return list(out.values())


def opened(folder: pathlib.Path, row: dict) -> str:
    """규정 하나의 바뀐 자리를 글로 적은 파일 — 신규인가 · 이번 판의 개정 내용 · 바뀌기 전과 뒤. 못 열면 빈 글이고 목록의 사실만 남는다."""
    if row["gone"]:
        return ""
    try:
        past = regulation_answer(["read", str(row["idx"]), "--history"]).get("history") or []
        got = regulation_answer(["read", str(row["idx"]), "--changes"])
    except cli.Stop:
        return ""
    said = [f"{row['name']} — {'신규 제정(첫 판)' if len(past) == 1 else '개정'} · {row['rev']}판 · {row['at']} 시행 · {row['path']} · {row['dept']}"]
    said += [f"개정 내용: {past[0]['summary']}"] if past and past[0].get("summary") else []
    for c in got.get("changes") or []:
        said += ["", f"[{c.get('kind') or '바뀐 자리'}] {c.get('why') or ''}".rstrip(), f"전: {c.get('before') or '(없음)'}", f"뒤: {c.get('after') or '(없음)'}"]
    said += [got["changes_more"]] if got.get("changes_more") else []
    said += [] if got.get("changes") or len(past) == 1 else [NO_TABLE]
    path = folder / SHELF / TEXTS / f"{row['idx']}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    S.replace(path, "\n".join(said).encode("utf-8"))
    return path.as_posix()


# ── 모델에게 보인다 ───────────────────────────────────────────────────────────

def lines(folder: pathlib.Path, going: bool) -> list[str]:
    """아직 안 알린 규정의 줄 — 처음 본 날 · 못 본 날 · 아직 보는 중이면 그렇다고 한다. 보인 것을 적어 둔다."""
    got, told = seen(folder), told_of(folder)
    if not got:
        return ["바뀐 규정은 아직 보는 중이다 — 기다리지 않는다. 다음 보고에 선다"] if going else []
    if got["why"]:
        return [f"바뀐 규정을 못 봤다({got['why']}) — 「규정」을 쓰지 않는다. 다음 보고에 선다"]
    if not told["looked"]:
        S.write_json(folder / SHELF / LOOK, {**got, "shown": [r["key"] for r in got["rows"]]})
        return ["바뀐 규정은 오늘부터 살핀다 — 이번 보고에는 「규정」을 쓰지 않는다"]
    new = [r for r in got["rows"] if r["key"] not in told["rules"]]
    S.write_json(folder / SHELF / LOOK, {**got, "shown": [r["key"] for r in new]})
    again = sum(day == today() for day in told["rules"].values())
    out = [f"오늘 앞 보고에 적은 규정 {again}건은 저절로 다시 선다 — 쓰지 않는다"] if again else []
    if not new:
        return [*out, "새로 바뀐 규정은 없다"]
    return [*out, f"새로 바뀐 규정 {len(new)}건 — 하시는 일에 닿는 것만 「규정」에 이름 그대로 적는다. 나머지는 창을 짓는 스크립트가 한 줄에 모은다:",
            *(f"- {r['name']} · {'폐지' if r['gone'] else r['rev'] + '판'} · {r['at']} · {r['path']} · {r['dept']}" + (f" · `{r['text']}`" if r["text"] else "") for r in new)]


def sight(folder: pathlib.Path) -> str:
    """규정을 어디까지 봤나 — 「본 것과 못 본 것」에 설 한 줄. 다 봤으면 빈 글이다."""
    got, told = seen(folder), told_of(folder)
    if not got:
        return "바뀐 규정은 아직 다 못 봤습니다. 다음 보고에 적습니다"
    if got["why"]:
        return "바뀐 규정은 오늘 못 봤습니다. 바뀐 것이 있으면 다음 보고에 적습니다"
    first_day = told["looked"] == today() and set(told["rules"].values()) == {FIRST_DAY}
    return "바뀐 규정은 오늘부터 살핍니다. 바뀌는 것이 있으면 그다음 보고에 한 번 적습니다" if first_day else ""


# ── 보고 글에 한 번만 세운다 ───────────────────────────────────────────────────

def settle(rows: list[str], folder: pathlib.Path) -> list[str]:
    """「규정」을 오늘 알릴 것으로 맞추고 알린 날을 적는다. `rows` 를 고친다. 모델에게 할 말을 낸다."""
    got, told = seen(folder), told_of(folder)
    ready = "shown" in got
    if ready and not told["looked"]:
        told["rules"] = dict.fromkeys(got["shown"], FIRST_DAY)
    fresh = {r["key"]: r for r in got["rows"] if r["key"] in got["shown"] and r["key"] not in told["rules"]} if ready else {}
    kept = kept_today(told)
    offered = {r["name"]: r["key"] for r in [*fresh.values(), *kept.get("offered", [])]}
    named = functools.partial(names_in, list(offered))
    said = drop(rows, RULES, lambda words: not named(words), f"새로 바뀐 규정의 이름이 그대로 안 들어 있어({some(list(offered)) or '새로 바뀐 것이 없다'})")
    put_back(rows, RULES, kept.get(RULES, []), named)
    there = named(written(rows, RULES))
    rest = [n for n in offered if n not in there]
    if offered:
        told["rules"] |= dict.fromkeys(fresh, today())
        keep_today(told, RULES, [rows[a:b] for a, b in R.group_items(rows, RULES)])
        told["today"]["offered"] = [{"name": n, "key": k} for n, k in offered.items()]
    if ready:
        told["looked"] = today()
        S.write_json(folder / TOLD, told)
    if rest:
        R.add_items(rows, RULES, [[REST.format(n=len(rest), names=some(rest))]])
    return said


def names_in(names: list[str], words: str) -> set[str]:
    """그 글에 이름 그대로 선 규정들 — 긴 이름부터 짚어, 「○○규정 시행세칙」만 적은 줄을 「○○규정」도 적은 것으로 안 센다."""
    left, out = squash(words), set()
    for n in sorted(names, key=len, reverse=True):
        if n and squash(n) in left:
            out.add(n)
            left = left.replace(squash(n), "\n")
    return out


def some(names: list[str]) -> str:
    """이름들 — `NAMES_MOST` 까지 대고 나머지는 수로."""
    return " · ".join(names[:NAMES_MOST]) + (f" 밖에 {len(names) - NAMES_MOST}건" if len(names) > NAMES_MOST else "")


def letters(rows: list[str], folder: pathlib.Path, ahead) -> list[str]:
    """「읽어 둘 만한 것」에 회사가 보낸 소식지만, 처음 알리는 것만 남긴다 — 몇을 고르나는 모델이 정한다. `rows` 를 고친다. `ahead` 는 챙겨 둔 메일들(`gathered.Ahead`)이다."""
    told = told_of(folder)
    linked = {u for a, b in R.group_items(rows, READS) if (u := first_unid("\n".join(rows[a:b])))}
    good = {u for u in linked if told["letters"].get(u) == today()}
    good |= from_company(folder, [m for m in map(ahead.of, linked - set(told["letters"])) if m], ahead.me.get("email", ""))
    said = drop(rows, READS, lambda words: first_unid(words) not in good, "회사가 보낸 새 소식지의 메일이 아니라")
    put_back(rows, READS, kept_today(told).get(READS, []), mails_in)
    items = [rows[a:b] for a, b in R.group_items(rows, READS)]
    if not items:
        return said
    told["letters"] |= {first_unid("\n".join(x)): today() for x in items}
    keep_today(told, READS, items)
    S.write_json(folder / TOLD, told)
    return said


def from_company(folder: pathlib.Path, mails: list, mine: str) -> set[str]:
    """그 가운데 회사의 아는 주소에서 온 메일의 번호 — 주소록에 있거나, 내 주소와 같은 도메인이고 메일을 보내신 적이 있는 주소."""
    hows = SD.hows(folder, [m for m in mails if m.sender], mine)
    own = {m.unid for m in mails if SD.domain(SD.address_of(m.sender)) == SD.domain(mine)}
    return {u for u, how in hows.items() if how == SD.BOOK or (u in own and SD.known(how))}


def drop(rows: list[str], group: str, wrong, why: str) -> list[str]:
    """그 묶음에서 `wrong` 인 줄을 뺀다 — 다 빠지면 머리도 걷는다. 뺀 것마다 모델에게 할 말을 낸다."""
    said = []
    for a, b in reversed(R.group_items(rows, group)):
        if wrong("\n".join(rows[a:b])):
            said.append(f"경고: 「{readable(rows[a].lstrip('- '))}」는 {why} 「{group}」에서 뺐다")
            del rows[a:b]
    if said and not R.group_items(rows, group):
        R.drop_group(rows, group)
    return said


def put_back(rows: list[str], group: str, items: list[list[str]], marks: Callable[[str], Collection[str]]) -> None:
    """오늘 앞 보고에 세운 줄 가운데 이번 글에 없는 것을 되돌린다 — `marks`(글이 든 규정의 이름 · 메일의 번호)가 하나라도 이미 섰으면 말이 달라도 있는 것이다."""
    now = set(marks(written(rows, group)))
    R.add_items(rows, group, [x for x in items if now.isdisjoint(marks("\n".join(x)))])


def written(rows: list[str], group: str) -> str:
    """그 묶음에 지금 선 글."""
    return "\n".join("\n".join(rows[a:b]) for a, b in R.group_items(rows, group))


# ── 기록 ────────────────────────────────────────────────────────────────────

def kept_today(told: dict) -> dict:
    """오늘 앞 보고가 세운 줄들 — 날이 바뀌었으면 빈 것."""
    return told["today"] if told["today"].get("day") == today() else {}


def keep_today(told: dict, group: str, items: list[list[str]]) -> None:
    """오늘 세운 줄들을 적는다."""
    told["today"] = {**kept_today(told), "day": today(), group: items}


def today() -> str:
    """오늘 — 서울 벽시계의 날."""
    return f"{T.seoul_now():%Y-%m-%d}"


def squash(words: str) -> str:
    """이름을 견주는 꼴 — 빈칸을 걷는다."""
    return "".join(words.split())


def told_of(folder: pathlib.Path) -> dict:
    """알린 것 — 마지막으로 제대로 본 날(빈 글이면 본 적이 없다) · 규정의 열쇠와 소식지의 번호마다 알린 날 · 오늘 세운 줄들."""
    return {"looked": "", "rules": {}, "letters": {}, "today": {}, **S.read_or_empty(folder / TOLD)[0]}
