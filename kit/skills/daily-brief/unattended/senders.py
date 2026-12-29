"""메일을 보낸 주소가 아는 주소인가를 가린다 — 주소록에 있거나, 메일을 보내신 적이 있거나, 아는 분으로 해 두셨으면 알고, 회사 주소를 닮은 바깥 주소는 모른다고 하며, 모르는 주소의 첨부를 안 연 까닭과 카드에 설 주의의 말이 여기 있다. 이름은 안 본다 —
누구나 아무 이름으로 보낸다. 모르는 주소의 첨부는 아무도 받지 않고, 그 메일에 기댄 카드에는 회사 주소가 아니라는 사실이 코드로 선다.

    known(judge(폴더, ["이름 <주소>"])["주소"])        # 첨부를 받아도 되나 — 받는 손(`ahead` · `material` · `coded`)이 받기 바로 앞에 묻는다
    strange(폴더)                                    # 요즘 모르는 주소에서 온 메일들 — 번호 → 주소 · 이름 · 제목 · 사이

이름은 안 본다 — 누구나 아무 이름으로 보낸다. 회사 주소를 닮은 다른 도메인은 전에 보내신 적이 있어도, 누르셔도 모르는 주소다. 못 알아봤으면(세션 · 주소록) 아는 주소가 아니다.
아는 주소라고 그 메일이 안전하다는 뜻은 아니다 — 회사 안의 주소로도 낚시가 온다. 보내신 메일은 처음 한 번 한 해를 훑고(`senders.json`), 그 뒤로는 새로 보내신 것만 더한다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
import re

import clock as T
import store as S
from company import listed_people, mail_answer, me
from known import SENDERS_FILE, STRANGE, TRUSTED

RECORD = SENDERS_FILE                           # 사용자 폴더 안 — 보내신 적이 있는 주소 · 어디까지 훑었나 · 주소록에 없던 주소 · 모르는 주소의 메일 · 아는 분으로 해 두신 주소
BOOK, WROTE, VOUCHED, ALIKE, INSIDE, STRANGER, UNSURE = "주소록", "보내신 적", "아는 분으로 해 두심", "닮은 주소", "주소록에 없는 회사 주소", "모르는 주소", "못 알아봄"
LASTING = (BOOK, WROTE)                         # 창에서 도로 푸실 수 없는 사이
KNOWN = (*LASTING, VOUCHED)
FACTS = {ALIKE: "회사 주소가 아닙니다 · 회사 주소와 비슷하게 지은 주소입니다", INSIDE: "회사 주소처럼 보이지만 주소록에 없는 주소입니다",
         STRANGER: STRANGE, UNSURE: "아는 주소인지 확인하지 못했습니다"}
SHUT = {ALIKE: "회사 주소와 비슷하게 지은 바깥 주소라 첨부를 안 열었습니다", INSIDE: "주소록에 없는 주소라 첨부를 안 열었습니다",
        STRANGER: "메일을 보내신 적이 없는 바깥 주소라 첨부를 안 열었습니다", UNSURE: "아는 주소인지 확인하지 못해 첨부를 안 열었습니다"}
BACK, PAGES_MOST = dt.timedelta(days=365), 10   # 처음 훑을 때 거슬러 보는 날 · 한 번에 훑는 걸음(한 걸음이 보낸 메일 100통이다)
ASK_AGAIN, KEEP = dt.timedelta(days=30), dt.timedelta(days=30)   # 주소록에 없던 주소를 다시 묻는 때 · 모르는 주소의 메일을 적어 두는 날
ADDRESS = re.compile(r"<\s*([^<>\s]+@[^<>\s]+)\s*>\s*$|^\s*([^<>\s]+@[^<>\s]+)\s*$")
COMMON = {"co", "com", "net", "org", "or", "go", "ac", "kr", "mail", "www", "example"}   # 회사 이름이 아닌 도메인 조각


def address_of(sender: str) -> str:
    """「이름 <주소>」의 주소(소문자) — 끝의 꺾쇠 것이다. 이름 안에 든 주소는 주소가 아니다. 없으면 빈 글."""
    m = ADDRESS.search(sender)
    return (m[1] or m[2]).casefold() if m else ""


def name_of(sender: str) -> str:
    """「이름 <주소>」의 이름 — 주소만 적혔으면 그 주소다."""
    return sender.split("<")[0].strip()


def judge(folder: pathlib.Path, senders: list[str], mine: str = "") -> dict[str, str]:
    """보낸 분들의 주소 → 사이(`BOOK` … `UNSURE`). `mine` 은 내 주소(없으면 주소록에 묻는다). 주소록에 없던 주소와 그 뒤로 보내신 곳을
    기록에 더한다."""
    addresses = list(dict.fromkeys(a for a in map(address_of, senders) if a))
    if not addresses:
        return {"": UNSURE}
    kept = read(folder)
    book, unheard = listed_people(addresses, [a for a in addresses if not asked_lately(kept, a)])
    out = [a for a in addresses if a not in book | unheard]
    if out:
        kept["outside"] |= {a: f"{T.seoul_now():%Y-%m-%d}" for a in out if not asked_lately(kept, a)}
        look_sent(kept)
        S.write_json(folder / RECORD, kept)
    own = domain(mine or me().get("email", "")) if out or unheard else ""
    unsure = {a: tie(a, own, True, False) if own and a in kept["wrote"] else UNSURE for a in unheard}      # 주소록이 답을 안 줘도 회사 주소를 닮은 바깥 주소는 가린다
    return {"": UNSURE} | unsure | {a: BOOK if a in book else tie(a, own, a in kept["wrote"], a in kept[TRUSTED]) for a in addresses if a not in unheard}


def known(how: str) -> bool:
    """그 사이면 첨부를 받아도 되나."""
    return how in KNOWN


def knows(folder: pathlib.Path, sender: str) -> str:
    """보낸 분 하나의 사이."""
    return how_of(judge(folder, [sender]), sender)


def how_of(judged: dict[str, str], sender: str) -> str:
    """여럿을 한 번에 가른 답(`judge`)에서 그 보낸 분의 사이 — 내가 보낸 메일(빈 글)은 아는 것이다."""
    return judged[address_of(sender)] if sender else BOOK


def hows(folder: pathlib.Path, mails: list, mine: str = "") -> dict[str, str]:
    """메일마다(`gathered.Mail`) 보낸 분의 사이 — 챙길 때 주소록 · 보내신 적으로 선 것은 그 답이고, 나머지는 다시 묻는다(그 사이 메일을 보내셨거나, 아는 분을 누르셨거나 푸셨을 수 있다).
    첨부를 받는 문은 이것을 안 쓴다 — 받기 바로 앞에 `knows` 로 묻는다."""
    now = judge(folder, [m.sender for m in mails if m.sender and m.how not in LASTING], mine)
    return {m.unid: m.how if m.how in LASTING else how_of(now, m.sender) for m in mails}


def tie(address: str, own: str, wrote: bool, vouched: bool) -> str:
    """주소록에 없는 주소의 사이."""
    if own and domain(address) == own:
        return WROTE if wrote else INSIDE
    if own and alike(domain(address), own):
        return ALIKE
    return WROTE if wrote else VOUCHED if vouched else STRANGER


# ── 닮은 주소 ────────────────────────────────────────────────────────────────

def domain(address: str) -> str:
    """주소의 @ 뒤."""
    return address.rpartition("@")[2].casefold()


def alike(other: str, own: str) -> bool:
    """회사 도메인을 닮은 다른 도메인인가 — 회사 이름이 그 안에 들었거나, 한 조각이 회사 이름과 한두 글자만 다르다(붙임표는 없는 셈 친다)."""
    name = max((x for x in own.replace("-", "").split(".") if x not in COMMON), key=len, default="")
    if len(name) < 4:
        return False
    parts = [x for x in {*re.split(r"[.-]", other), *other.replace("-", "").split(".")} if x not in COMMON]
    return name in other.replace("-", "") or any(apart(x, name) <= (2 if len(name) > 6 else 1) for x in parts)


def apart(a: str, b: str) -> int:
    """두 낱말이 몇 글자 다른가 — 바꾸기 · 넣기 · 빼기의 수."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
    return row[-1]


# ── 보내신 적 · 적어 둔 것 ────────────────────────────────────────────────────

def read(folder: pathlib.Path) -> dict:
    """적어 둔 것 — 없거나 꼴이 아니면 빈 것(처음부터 다시 훑는다)."""
    got, _ = S.read_or_empty(folder / RECORD)
    return {"wrote": got.get("wrote") or [], "upto": got.get("upto") or "", "outside": got.get("outside") or {}, "mails": got.get("mails") or {}, TRUSTED: got.get(TRUSTED) or []}


def asked_lately(kept: dict, address: str) -> bool:
    """얼마 전에 주소록에 없던 주소인가."""
    return kept["outside"].get(address, "") > f"{T.seoul_now() - ASK_AGAIN:%Y-%m-%d}"


def look_sent(kept: dict) -> None:
    """그때 뒤로 보내신 메일의 받는 분들을 더한다 — `kept` 를 고친다. 한 번에 다 못 훑으면 새것부터 본 데까지다."""
    now, start, wrote = T.seoul_now(), 1, set(kept["wrote"])
    since = kept["upto"] or f"{now - BACK:%Y-%m-%d %H:%M}"
    for _ in range(PAGES_MOST):
        got = mail_answer(["list", "--sent", "--to", "@", "--since", since, "--start", str(start)])
        wrote |= {x.rpartition(" · ")[2].casefold() for m in got.get("mails") or [] for x in m.get("matched") or []}
        if got.get("whole") or not got.get("next_start"):
            break
        start = got["next_start"]
    kept["wrote"], kept["upto"] = sorted(a for a in wrote if "@" in a), f"{now:%Y-%m-%d %H:%M}"


def note(folder: pathlib.Path, mails: list[dict], known_now: set[str]) -> None:
    """모르는 주소에서 온 메일들을 적어 둔다 — 다음 보고의 카드에도 그 사실이 선다. 줄마다 unid · address · name · title · at · how. 못 알아봤다가
    이제 아는 주소로 선 메일(`known_now` 의 번호)은 걷는다. 닮은 주소는 전에 보내신 적이 있어도 남는다."""
    kept, old = read(folder), f"{T.seoul_now() - KEEP:%Y-%m-%d}"
    old_rows = {u: m for u, m in kept["mails"].items() if not (u in known_now and m["how"] == UNSURE)}
    rows = {**old_rows, **{m["unid"]: {k: v for k, v in m.items() if k != "unid"} for m in mails}}
    kept["mails"] = {u: m for u, m in rows.items() if m["at"] >= old and (m["how"] == ALIKE or m["address"] not in kept["wrote"])}
    S.write_json(folder / RECORD, kept)


def row_of(unid: str, sender: str, title: str, at: str, how: str) -> dict:
    """적어 둘 메일 한 통."""
    return {"unid": unid, "address": address_of(sender), "name": name_of(sender), "title": title, "at": at, "how": how}


def strange(folder: pathlib.Path) -> dict[str, dict]:
    """요즘 모르는 주소에서 온 메일들 — 번호 → address · name · title · at · how."""
    kept = read(folder)
    return {u: m for u, m in kept["mails"].items() if m["address"] not in kept[TRUSTED]}


# ── 아는 분으로 해 두신 주소 ─────────────────────────────────────────────────────

def trust(folder: pathlib.Path, address: str, on: bool) -> bool:
    """그 주소 하나를 아는 분으로 두거나(`on`) 거둔다 — 했으면 참. 요즘 메일이 온 모르는 주소만 받는다: 닮은 주소와 주소록에 없는 회사 주소는 누르셔도 안 받고, 도메인 통째로도 안 받는다."""
    kept = read(folder)
    if on and not any(m["address"] == address and m["how"] == STRANGER for m in kept["mails"].values()):
        return False
    kept[TRUSTED] = sorted({*kept[TRUSTED], address} if on else {*kept[TRUSTED]} - {address})
    S.write_json(folder / RECORD, kept)
    return True


def owed(folder: pathlib.Path) -> list[str]:
    """아는 분으로 해 두신 뒤 아직 첨부를 안 연 메일들의 번호 — 지난 보고들이 첨부를 안 열고 지은 것이다."""
    kept = read(folder)
    return [u for u, m in kept["mails"].items() if m["address"] in kept[TRUSTED]]


def paid(folder: pathlib.Path, unids: list[str]) -> None:
    """그 메일들의 첨부를 받았다 — 다시 안 챙긴다."""
    kept = read(folder)
    if [u for u in unids if kept["mails"].pop(u, None)]:
        S.write_json(folder / RECORD, kept)
