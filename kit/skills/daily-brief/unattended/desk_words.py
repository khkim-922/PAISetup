"""날마다 보는 자리(`desk`)에서 읽은 것을 두 가지 글로 바꾼다 — 보고를 짓는 모델이 받는 줄(자리마다 무엇을 가르나 한 줄과 그날 있는 것)과, 「이 보고가 본 데」에 설 어디까지 봤나의 줄. 결재 본문을 몇 글자까지 보이나 · 쉬는 날에 걸린 기한의 진짜 마지막
날이 언제인가가 여기서 정해진다. 있는 것이 없는 자리의 말은 안 선다.

    lines(folder, got, leaves, running)   모델이 받는 줄 — `leaves` 는 결재에 선 내 휴가다
    sights(got)                           「이 보고가 본 데」의 줄 — (갈래, 말, 다 봤나)
"""

from __future__ import annotations

import datetime as dt
import pathlib
import re

import desk as D
from secretary_base import WORK_FILE

BODY_MOST, SAID_MOST, DRAFTS_MOST = 500, 120, 15  # 결재 본문 · 의견과 설명의 글자 · 이름을 대는 임시메일
TEXTS = pathlib.Path(__file__).resolve().parent.parent / "features"
TIDY_FILE = "mailbox-tidy.md"                     # 정리한 뒤의 셈과 마다하신 기록 — 스킬 mailbox-tidy 가 사용자 폴더에 쓴다
RESPONSES = {"accepted": "참석", "declined": "불참", "tentative": "미정", "needsAction": "답 전"}
LEFT_SEATS = 6                                    # 이보다 많으면 참석자를 수로만 댄다
TITLES = {D.PAPERS: "결재", D.UNSENT: "임시보관함", D.WEEK: "일정 · 회의실", D.BOSSES: "윗분 일정"}
NOT_YET, HALTED = "아직 다 읽지 못했습니다", "읽다가 멈췄습니다"
DEAD_ROOMS = ("취소됨", "거절됨")                    # 회의실 손이 함께 내는, 서지 않는 예약
PAPERS_HEAD = {"todo": "결재하실 것 — 한 건이 「하실 것」의 카드 하나다. 무엇을 정하는 결재인지와 눈여겨보실 자리를 쓴다. 참조할 차례면 그렇다고 쓰고 짧게 둔다:",
               "sent": "올리신 결재 · 진행 중 — 줄에 댄 분이 답 주실 분이다. 내가 채우거나 고쳐야 풀리는 것만 「하실 것」이다:",
               "sent-stopped": "올리신 결재 · 지난 보고 뒤 되돌아온 것 — 「하실 것」이다. 머리에 {!반려}(취소면 {취소})를 단다:",
               "drafts": "임시저장한 결재 — 이 보고의 일에 닿으면 그 카드에 「써 두셨는데 아직 안 올리셨습니다」, 안 닿으면 「새로」 붙은 것만 「하실 것」에 한 번. 그 밖은 말하지 않는다:"}
UNSENT_HEAD = "임시보관함의 메일 — 가르는 법은 임시저장한 결재와 같다. 말은 「답장을 써 두셨는데 아직 안 보내셨습니다」다:"
ENDED_HEAD = "지난 보고 뒤 끝난 회의 — 뒤따를 것이 있는 것만 `{meetings}` 대로 세운다:"
NEAR_HEAD = "오늘과 다음 근무일의 회의 — 카드를 쓰기 전에 `{meetings}` 를 읽는다:"
WEEK_HEAD = "그 뒤 이레의 일정 — 취소됐거나 거절하신 것만 빼고 제목 밑에 그대로 옮긴다(들여 쓴 줄은 너만 읽는다):"
OFF_HEAD = "쉬는 날 — 제목 밑에 그대로 옮긴다(들여 쓴 줄은 너만 읽는다). 걸린 기한은 그 근무일로 적고 까닭을 카드에 단다. 내 휴가 날의 회의와 남이 기다리는 일은 그 카드에 휴가라고 단다:"
BOSS_HEAD = "윗분의 자리 — 자리를 비우시는 때(종일 · 여러 날 · 휴가 · 출장 · 바깥 일정)만 쓴다. 그 때가 결재나 드리기로 한 일에 걸리면 그 카드에, 안 걸리면 제목 밑의 「안내:」 줄로. 비공개는 「바쁘심」까지다:"
TIDY_HEAD = "메일함 정리의 재료 — 권할지는 lane.md 「정리를 권한다」로 가른다. 견줄 것: {tidy}"


def lines(folder: pathlib.Path, got: dict, leaves: list[dict], running: bool) -> list[str]:
    """모델이 받는 줄 — 자리마다 한 무리. 못 읽은 자리는 그렇다고만 댄다. `running` 은 아직 챙기는 중인가다."""
    waits = [title for name, title in TITLES.items() if name not in got]
    going = [f"아직 읽는 중이다 — {' · '.join(waits)}. 카드를 쓰기 전에 이 명령을 다시 부른다"] if waits and running else []
    why = {name: (got.get(name) or {"why": "" if running else HALTED}).get("why") for name in TITLES}
    lost = [f"{TITLES[name]} — 못 읽었다: {x}. 없다고 말하지 않는다" for name, x in why.items() if x]
    since = str(got.get("since"))
    return [*papers(got.get(D.PAPERS) or {}, since), *unsent(got.get(D.UNSENT) or {}, since), *week(got.get(D.WEEK) or {}, leaves, since),
            *bosses(got.get(D.BOSSES) or {}), *tidy(folder, got.get(D.TIDY) or {}), *lost, *going]


def group(head: str, rows: list[str]) -> list[str]:
    """머리와 줄 — 줄이 없으면 무리째 없다."""
    return [head, *rows] if rows else []


# ── 결재 · 임시메일 ────────────────────────────────────────────────────────────

def papers(got: dict, since: str) -> list[str]:
    """결재함마다의 무리."""
    books, out = got.get("people") or {}, []
    for box, rows in (got.get("boxes") or {}).items():
        out += group(PAPERS_HEAD[box], [x for r in rows for x in paper(box, r, books, since)])
    return out


def paper(box: str, row: dict, books: dict, since: str) -> list[str]:
    """결재 하나 — 링크 · 누구 차례인가, 여셔야 할 것이면 본문의 앞과 첨부의 이름까지."""
    head = f"- [{plain(row.get('subject'))}](approval:{row.get('id')}) · {row.get('when')}"
    if box == "drafts":
        return [head + fresh(str(row.get("when") or ""), since)]
    line = row.get("line") or []
    if box == "todo":
        head += f" · 올린 분 {person(row.get('who'), row.get('dept'), '', books)}" + (f" · {row['as']}" if row.get("as") else "")
    elif box == "sent":
        turn = next((p for p in line[1:] if not p.get("when")), None)
        head += f" · 아직 결재 전 {person(turn['name'], turn.get('dept'), turn.get('title'), books)}" if turn else ""
    if row.get("unread"):
        return [f"{head} · 문서를 못 봤다: {row['unread']}"]
    said = [f"    {p['name']} {p.get('title') or ''} 의견({p.get('state') or '결재'}): {cut(p['opinion'], SAID_MOST)}" for p in line if p.get("opinion")]
    files = [str(f.get("name") if isinstance(f, dict) else f) for f in row.get("attach") or []]
    body = [f"    본문: {cut(row['body'], BODY_MOST)}"] if box == "todo" and row.get("body") else []
    return [head, *said, *body, *([f"    첨부(여기서 못 연다): {' · '.join(files)}"] if files and box == "todo" else [])]


def person(name: str | None, dept: str | None, title: str | None, books: dict) -> str:
    """사람 링크 — 주소록에서 한 분으로 안 섰으면 이름과 부서뿐이다."""
    address, said = books.get(f"{name}|{dept or ''}"), " ".join(filter(None, (name, title)))
    return f"[{said}](person:{address})({dept})" if address else f"{said}({dept or '부서 모름'})"


def unsent(got: dict, since: str) -> list[str]:
    """임시보관함의 메일 — `DRAFTS_MOST` 통까지 대고, 남은 것은 몇 통인지 댄다."""
    mails = got.get("mails") or []
    more = [f"- 그 앞의 {len(mails) - DRAFTS_MOST}통{'과 더 옛 것' if len(mails) >= D.DRAFTS_SEEN else ''}은 여기 안 댔다"] if len(mails) > DRAFTS_MOST else []
    return group(UNSENT_HEAD, [f"- [임시보관함 「{plain(m.get('subject'))}」](mail:{m.get('unid')}) · {str(m.get('date'))[:16]}{fresh(str(m.get('date') or ''), since)}" for m in mails[:DRAFTS_MOST]] + more)


def fresh(when: str, since: str) -> str:
    """지난 보고 뒤에 선 것이면 그 표."""
    return " · 새로" if when[:16] >= since[:len(when[:16])] else ""


def cut(text: str, most: int) -> str:
    """한 줄로 줄인 글."""
    flat = " ".join(str(text).split())
    return flat if len(flat) <= most else flat[:most] + "…"


# ── 일정 ───────────────────────────────────────────────────────────────────

def week(got: dict, leaves: list[dict], since: str) -> list[str]:
    """끝난 회의 · 오늘과 다음 근무일의 회의 · 그 뒤 이레의 줄 · 쉬는 날."""
    if not got or got.get("why"):
        return []
    days, now, meetings = got["days"], f"{D.T.seoul_now():%Y-%m-%d %H:%M}", (TEXTS / "meetings.md").as_posix()
    events = got["events"]
    ended = [e for e in events if since < e["end"] <= now and not e["all_day"]]
    near = [e for e in events if D.on_days(e, days) and e["end"] > now]
    after = [e for e in events if e["day"] > days[0] and not D.on_days(e, days)]
    lost = [f"일정을 다 못 읽었다: {x} — 없는 때를 비었다고 말하지 않는다" for x in (got["lost"], got["off_why"]) if x]
    return [*group(ENDED_HEAD.format(meetings=meetings), [f"- {e['start']} · {e['title']}" for e in ended]),
            *group(NEAR_HEAD.format(meetings=meetings), [x for e in near for x in meeting(e, got["rooms"])]),
            *group(WEEK_HEAD, [x for e in after for x in (f"일정: {e['start']} | {e['end']} | {plain(e['title'])}" + (" (참석 답 전)" if e.get("pending") else ""),)]),
            *group(OFF_HEAD, [*half_days(leaves), *days_off(leave_days(leaves) | got["off"], days[0])]), *lost]


def meeting(e: dict, rooms: dict) -> list[str]:
    """회의 하나 — 때 · 곳 · 내 답 · 참석자의 답 · 내 회의실 예약이 있나."""
    more = e.get("more") or {}
    who = more.get("attendees") or []
    said = [f"곳 {more['place']}"] if more.get("place") else []
    said += ["참석 답 전"] if e.get("pending") else []
    said += [f"주관 {more['organizer']}"] if more.get("organizer") else []
    said += [f"참석 {len(who)}분 — " + (seats(who) if len(who) <= LEFT_SEATS else tally(who))] if who else []
    said += ["Teams 링크 있음"] if more.get("meeting_url") else []
    said += [room_of(e, rooms)] if e.get("meeting") else []
    head = f"- {e['start']} | {e['end']} | {plain(e['title'])}" + (" · 종일" if e.get("all_day") else "")
    note = [f"    설명: {cut(more['note'], SAID_MOST)}"] if more.get("note") else []
    return [" · ".join([head, *said]), *note, *([f"    참석자를 못 읽었다: {more['why']}"] if more.get("why") else [])]


def seats(who: list[dict]) -> str:
    """참석자마다 사람 링크와 답."""
    return " · ".join(f"[{p.get('name')}](person:{p.get('email')})({RESPONSES.get(str(p.get('response')), '답을 모름')})" for p in who)


def tally(who: list[dict]) -> str:
    """참석자가 많을 때 — 답마다의 수."""
    answers = [RESPONSES.get(str(p.get("response")), "답을 모름") for p in who]
    return " · ".join(f"{a} {answers.count(a)}" for a in dict.fromkeys(answers))


def room_of(e: dict, rooms: dict) -> str:
    """그 시각의 내 회의실 예약 — 못 읽었으면 그렇다고."""
    if rooms.get("why"):
        return "회의실 예약을 못 읽었다"
    held = [r + (f"({b['status']})" if b.get("status") != "확정" else "") for b in rooms.get("rows") or []
            if b.get("status") not in DEAD_ROOMS and b["start"] < e["end"] and b["end"] > e["start"] for r in b.get("rooms") or []]
    return f"내 회의실 예약 {' · '.join(held)}" if held else "내 회의실 예약 없음"


def plain(title: str | None) -> str:
    """링크와 줄의 칸을 깨는 글자를 걷은 이름."""
    return " ".join(re.sub(r"[\[\]|{}`*]", " ", str(title or "")).split())


def leave_days(leaves: list[dict]) -> dict[str, str]:
    """종일 휴가의 날마다 — 그날과 쉬는 까닭."""
    spans = [(dt.date.fromisoformat(str(x["from"])), dt.date.fromisoformat(str(x["to"]))) for x in leaves if x.get("part") == "종일"]
    return {str(first + dt.timedelta(days=n)): "내 휴가" for first, last in spans for n in range((last - first).days + 1)}


def half_days(leaves: list[dict]) -> list[str]:
    """반나절 휴가 — 그 시간을 비우는 일정의 줄."""
    return [f"일정: {x['from']} {h[0]} | {x['from']} {h[1]} | {x['part']} 휴가" for x in leaves
            if x.get("part") != "종일" and len(h := str(x.get("hours") or "").split("~")) == 2]


def days_off(off: dict[str, str], today: str) -> list[str]:
    """쉬는 날(`off` — 날과 까닭)마다 한 줄과 거기 걸린 기한의 실제 끝 — 토 · 일은 안 든다."""
    return [row for text in sorted(d for d in off if d >= today and dt.date.fromisoformat(d).weekday() < D.SATURDAY)
            for row in (f"쉬는 날: {text} | {off[text]}", f"    여기 걸린 기한은 실제로는 {last_open(text, off)}까지다")]


def last_open(day: str, off: dict[str, str]) -> dt.date:
    """그날 앞의 마지막 근무일 — 이어진 쉬는 날을 건너뛴다."""
    before = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    while before.weekday() >= D.SATURDAY or str(before) in off:
        before -= dt.timedelta(days=1)
    return before


# ── 윗분 · 정리 ────────────────────────────────────────────────

def bosses(got: dict) -> list[str]:
    """윗분마다 오늘 · 내일의 일정 — 못 본 분은 그렇다고."""
    rows = [f"- {b['who']} · {e['start']} – {e['end']} · {'비공개' if e.get('private') else e.get('title')}{' · 종일' if e.get('all_day') else ''}" for b in got.get("seen") or [] for e in b["events"]]
    return group(BOSS_HEAD, rows) + group("윗분의 자리를 못 본 분 — 비었다고 말하지 않는다:", [f"- {x}" for x in got.get("shut") or []])


def tidy(folder: pathlib.Path, got: dict) -> list[str]:
    """정리의 재료 — 스캔이 센 것 그대로."""
    kept = folder / TIDY_FILE
    beside = f"`{kept.as_posix()}` · " if kept.is_file() else "정리한 적이 없다 · "
    return group(TIDY_HEAD.format(tidy=f"{beside}지난 보고의 권유 줄 · {WORK_FILE} 「메일 무리」"), [f"    {x}" for x in str(got.get("said") or "").splitlines() if x.strip()])


# ── 「이 보고가 본 데」 ──────────────────────────────────────────────────────────

def sights(got: dict) -> list[tuple[str, str, bool]]:
    """자리마다 어디까지 봤나 — (갈래, 말, 다 봤나)."""
    drafts = (got.get(D.UNSENT) or {"why": NOT_YET}).get("why")
    return [(TITLES[D.PAPERS], *seen_papers(got.get(D.PAPERS))), *([(TITLES[D.UNSENT], f"못 봄 — {drafts}", False)] if drafts else []), (TITLES[D.WEEK], *seen_week(got.get(D.WEEK))), *seen_bosses(got.get(D.BOSSES))]


def seen_papers(got: dict | None) -> tuple[str, bool]:
    """결재함을 어디까지 봤나."""
    if got is None or got.get("why"):
        return f"못 봄 — {(got or {}).get('why') or NOT_YET}", False
    n = {box: len(rows) for box, rows in got["boxes"].items()}
    unread = sum(bool(r.get("unread")) for rows in got["boxes"].values() for r in rows)
    return f"결재하실 것 {n['todo']} · 올리신 것 {n['sent']} · 되돌아온 것 {n['sent-stopped']} · 임시저장 {n['drafts']}" + (f" — {unread}건은 문서를 못 봤습니다" if unread else ""), not unread


def seen_week(got: dict | None) -> tuple[str, bool]:
    """내 일정과 회의실 예약을 어디까지 봤나."""
    if got is None or got.get("why"):
        return f"못 봄 — {(got or {}).get('why') or NOT_YET}", False
    first, last = (D.T.day_words(dt.date.fromisoformat(x)) for x in (got["days"][0], str(dt.date.fromisoformat(got["days"][0]) + D.WEEK_DAYS)))
    blind = sum((e.get("more") or {}).get("why") not in (None, "", D.NO_KEY) for e in got["events"])
    lost = " · ".join(filter(None, (got["lost"], blind and f"회의 {blind}건은 참석자와 곳을 못 봤습니다", got["off_why"] and "공휴일을 못 읽었습니다", got["rooms"].get("why") and "회의실 예약을 못 읽었습니다")))
    return f"{first}–{last} 일정과 회의실 예약" + (f" — {lost}" if lost else ""), not lost


def seen_bosses(got: dict | None) -> list[tuple[str, str, bool]]:
    """윗분의 일정을 봤나 — 업무 파일에 윗분이 없으면 말하지 않는다."""
    if got is None or got.get("why"):
        return [(TITLES[D.BOSSES], f"못 봄 — {(got or {}).get('why') or NOT_YET}", False)]
    said = [*(f"{b['who']} 봄" for b in got["seen"] if not any(x.startswith(b["who"]) for x in got["shut"])), *got["shut"]]
    return [(TITLES[D.BOSSES], " · ".join(said), not got["shut"])] if said else []
