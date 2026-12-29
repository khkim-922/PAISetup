"""보고가 날마다 보는 자리 — 결재함 · 아직 안 나간 메일 · 오늘과 다음 근무일의 회의 · 이레의 일정과 쉬는 날 · 윗분의 자리 · 정리할 때가 됐나 — 를 읽어 적어 둔다. 어느 함을 어디부터 보나 · 한 자리에서 몇 건까지 여나 · 윗분을 어떻게
찾나가 여기서 정해진다. 적어 둔 것을 모델의 줄과 「이 보고가 본 데」의 줄로 바꾸는 것은 `desk_words` 다.

    look(folder, since)      한 판 — 자리마다 따로 읽어, 하나가 막혀도 나머지는 선다. `since` 는 지난 보고를 지은 때다
    seen(folder)             적어 둔 것 — 없거나 오늘 것이 아니면 빈 것

읽기만 한다. 자리마다의 꼴은 `{"why": 못 읽은 까닭, …그 자리의 칸}` 이다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
import tempfile
import time
from collections.abc import Callable
from typing import Any

import cli
import clock as T
import known
import store as S
from company import APPROVAL, CALENDAR, READ_S, ROOMS, SCAN_READER, answered, calendar_answers, events_in, found, hand, holidays_in, mail_answer, paged
from day_plan import yearly_off
from gathered import SHELF
from work_facts import BOSS

RECORD = "desk.json"                             # 챙긴 것 곁에 선다
PAPERS, UNSENT, WEEK, BOSSES, TIDY = "papers", "unsent", "week", "bosses", "tidy"
BOXES = {"todo": (), "sent": (), "sent-stopped": ("--since",), "drafts": ()}   # 함마다 지난 보고의 날을 받나
OPENED = ("todo", "sent", "sent-stopped")        # 문서를 열어 보는 함 — 임시저장은 이름이면 된다
OPEN_MOST = 15                                   # 한 함에서 여는 문서 · 하루에 여는 회의
WEEK_DAYS = dt.timedelta(days=7)
WEEK_S = 180.0                                   # 일정이 많아 나눠 받는 동안의 한도(초)
SATURDAY = 5


def look(folder: pathlib.Path, since: dt.datetime) -> None:
    """자리마다 읽어 적는다 — 막힌 자리는 까닭만 남는다."""
    today = T.seoul_now().date()
    got: dict[str, Any] = {"day": str(today), "since": f"{since:%Y-%m-%d %H:%M}", "done": False}
    S.write_json(folder / SHELF / RECORD, got)      # 같은 날 앞 보고가 적은 것을 이번 것으로 읽지 않게
    for name, read in ((WEEK, lambda: week(today, since.date())), (PAPERS, lambda: papers(since)), (UNSENT, unsent), (BOSSES, lambda: bosses(folder, today)), (TIDY, tidy)):
        got[name] = tried(read)
        S.write_json(folder / SHELF / RECORD, got)
    S.write_json(folder / SHELF / RECORD, got | {"done": True})


def tried(read: Callable[[], dict]) -> dict:
    """한 자리 — 못 읽었으면 그 까닭. 한 자리의 뜻밖의 답이 나머지 자리까지 멈추지 않는다."""
    try:
        return {"why": "", **read()}
    except cli.Stop as stop:
        return {"why": stop.line}
    except Exception as exc:
        return {"why": f"답을 못 알아들었습니다({type(exc).__name__}: {exc})"}


def seen(folder: pathlib.Path) -> dict:
    """오늘 적어 둔 것 — 없으면 빈 것."""
    got, _ = S.read_or_empty(folder / SHELF / RECORD)
    return got if got.get("day") == str(T.seoul_now().date()) else {}


# ── 결재 ───────────────────────────────────────────────────────────────────

def papers(since: dt.datetime) -> dict:
    """결재함 넷의 줄 — 결재하실 것 · 올리신 것 · 되돌아온 것은 문서까지 연다(본문 · 결재선 · 의견 · 첨부 이름)."""
    day = f"{since:%Y-%m-%d}"
    boxes = {name: paged(["box", name, *(x for flag in flags for x in (flag, day))], "rows")[0] for name, flags in BOXES.items()}
    boxes["sent-stopped"] = [r for r in boxes["sent-stopped"] if later(r.get("when"), since)]
    rows = {name: [paper(r) if name in OPENED and i < OPEN_MOST else r for i, r in enumerate(got)] for name, got in boxes.items()}
    return {"boxes": rows, "people": addresses({(p["name"], p.get("dept") or "") for got in rows.values() for r in got for p in named_in(r)})}


def later(when: str | None, since: dt.datetime) -> bool:
    """그 줄이 지난 보고 뒤의 것인가 — 날만 든 줄은 그날 것도 든다(시각을 모른다)."""
    at = str(when or "")
    return at[:16] >= f"{since:%Y-%m-%d %H:%M}"[:len(at[:16])]


def paper(row: dict) -> dict:
    """문서 하나를 연 줄 — 못 열면 그 까닭이 `unread` 에 든다."""
    if not row.get("id"):
        return row | {"unread": "문서 번호가 없습니다"}
    try:
        got = answered(APPROVAL, ["read", row["id"]])
    except cli.Stop as stop:
        return row | {"unread": stop.line}
    return row | {k: got[k] for k in ("line", "body", "attach", "warn") if got.get(k)}


def named_in(row: dict) -> list[dict]:
    """그 줄에서 이름을 댈 분들 — 올린 분과 결재선."""
    return [{"name": row["who"], "dept": row.get("dept")}, *(row.get("line") or [])] if row.get("who") else row.get("line") or []


def addresses(people: set[tuple[str, str]]) -> dict[str, str]:
    """이름과 부서가 주소록에 한 분으로 서는 분의 메일 주소 — 「이름|부서」 → 주소. 못 가린 분은 빠진다."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="brief-paper-") as tmp:
        for i, (name, dept) in enumerate(sorted(people)):
            *_, got = found(["--name", f"{name}[{dept}]" if dept else name], pathlib.Path(tmp) / str(i))
            if got and len(got) == 1 and got[0].get("email"):
                out[f"{name}|{dept}"] = got[0]["email"]
    return out


# ── 아직 안 나간 메일 · 일정 · 윗분 · 정리 ──────────────────────────────────────────

def unsent() -> dict:
    """임시보관함의 메일 — 새것부터."""
    return {"mails": mail_answer(["list", "--drafts"]).get("mails") or []}


def week(today: dt.date, since: dt.date) -> dict:
    """지난 보고 뒤부터 이레 뒤까지의 내 일정과 공휴일, 오늘과 다음 근무일의 회의마다 참석자와 곳, 그 이틀의 내 회의실 예약."""
    first, last = min(since, today), today + WEEK_DAYS
    answers, cut = calendar_answers(first, last, time.monotonic() + WEEK_S)
    (events, lost), (told, off_why) = events_in(answers, cut), holidays_in(answers)
    off = yearly_off(first, last) | told
    days = {str(today), next_open(today, off)}
    near = [e for e in events if on_days(e, days)]
    for e in near[:OPEN_MOST]:
        e["more"] = tried(lambda e=e: answered(CALENDAR, ["event", e["id"]])) if e.get("id") else {}
    rooms = tried(lambda: {"rows": answered(ROOMS, ["mine", min(days), max(days)]).get("bookings") or []})
    return {"events": events, "lost": lost, "off": off, "off_why": off_why, "days": sorted(days), "rooms": rooms}


def on_days(event: dict, days: set[str] | list[str]) -> bool:
    """그 날들 가운데 하루라도 걸치는 일정인가 — 앞서 시작해 이어지는 출장 · 교육도 든다."""
    return any(event["start"][:10] <= d <= event["end"][:10] for d in days)


def next_open(day: dt.date, off: dict[str, str]) -> str:
    """그 뒤의 첫 근무일 — 주말과 공휴일을 건너뛴다."""
    day += dt.timedelta(days=1)
    while day.weekday() >= SATURDAY or str(day) in off:
        day += dt.timedelta(days=1)
    return str(day)


def bosses(folder: pathlib.Path, today: dt.date) -> dict:
    """업무 파일이 든 윗분마다 오늘 · 내일의 일정 — 일정함을 공유받은 분만. 못 본 분은 까닭과 함께 `shut` 에 든다."""
    names = [row["value"] for row in known.read(folder)["user"] if row["label"].startswith(BOSS) and row["value"]]
    if not names:
        return {"seen": [], "shut": []}
    books = [str(b.get("name")) for b in answered(CALENDAR, ["calendars"]).get("shared") or []]
    out: dict[str, list] = {"seen": [], "shut": []}
    for said in dict.fromkeys(names):
        name = said.split()[0]
        if sum(name in b for b in books) != 1:
            out["shut"].append(f"{said} — 공유받은 일정함이 없습니다")
            continue
        got = answered(CALENDAR, ["show", str(today), str(today + dt.timedelta(days=1)), "--who", name])
        if got.get("shared_failed") or got.get("unread_rows") or got.get("more"):
            out["shut"].append(f"{said} — 일정함을 다 못 읽었습니다")
        out["seen"] += [{"who": said, "events": got["shared"]}] if got.get("shared") or not got.get("shared_failed") else []
    return out


def tidy() -> dict:
    """메일함 스캔이 센 정리의 재료 — 스캔이 없으면 빈 글."""
    code, said = hand(SCAN_READER, ["signals"], READ_S)
    return {"said": "" if code else said.strip()}
