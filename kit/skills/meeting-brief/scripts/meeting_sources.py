"""회의 한 장의 자료를 일정 · 메일 · 채팅방 · 문서함에서 회의 이름으로 찾아 온다 — 메일은 메일함 스캔이 쌓아 둔 목록에서 제목에 그 이름이 든 것을 고르기만 하고 글은 안 편다. 무엇을 펴고 무슨 말로 누구의 메일을 더 찾고 어디까지
거슬러 갈지는 읽는 모델이 정한다. 회사 메일 손에 묻는 것은 스캔에 없는 본문을 찾을 때뿐이다. 다 읽기만 한다. 자료마다 번호가 붙고, 지은 한 장은 그 번호로 근거를 댄다. 편 메일에는 이 회의의 것인지를 가를 사실(`why`)을 함께 적는다."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import partial

import cli
import letter_files as LF
from clock import seoul_now
from company import SCAN_READER, Letter, answered, letter_of, mail_answer, shelf_found, shelf_link
from mail_lines import Row, bare as bare_subject, rows_of
from meeting_find import ANSWERS, Meeting, aside, asked, bare, day_said, flat, holds, overlap, recurs, span
from scan_door import HAND, run_within
from senders import address_of, name_of

CHAT = pathlib.Path(__file__).resolve().parents[2] / "company-teams" / "scripts" / "company_teams.py"
CHAT_S, NO_SESSION = 240, 3                      # 채팅 손 한 번의 시한(초) · 사내 로그인이 없을 때 회사 손이 내는 종료 값
MAIL, FILE, TALK, SHELVED, EVENT, BEFORE, WEB, MET = "M", "F", "C", "D", "E", "P", "W", "R"   # 번호의 머리 — 메일 · 첨부 · 채팅 · 문서함 · 일정 · 지난번에 지은 한 장 · 회사 밖의 쪽 · 지난 회의의 회의록
AT_ONCE = 4                                     # 한 자리에서 회사 손을 함께 부르는 수
BY_EYE = "(그림 · PDF — 이 파일을 열어 읽는다: "     # 글이 없어 코드가 맞대지 못하는 자료의 머리
SCAN_S = 60.0                                    # 메일함 스캔 한 판을 기다리는 끝(초) — 회의 앞이라 더 걸리면 쌓인 목록으로 간다
LIST_MOST = 200                                  # 회의 이름이 제목에 든 메일을 목록에 싣는 수 — 넘으면 몇 통 가운데인지 말한다
EVERY = 10 ** 6                                  # 목록을 안 자르고 다 받는 수
FOUND_MOST = 100                                 # 말 하나로 더 찾을 때 한 쪽에 받는 메일의 수
PAGES_MOST = 4                                   # 본문에서 묵은 메일이나 한 분의 메일을 찾아 넘기는 쪽의 수
WORD_MOST = 30                                   # `find` 의 말 하나가 새로 대는 메일 · 문서의 수
OLD = dt.timedelta(days=300)                     # 이보다 묵은 메일은 해까지 부른다
SENT = "보내신 메일"
BESIDE = "그날의 다른 일정"
WAITS = "아직 안 열었다"                          # 오래 걸리는 문서 — 드는 것만 골라 연다


@dataclass
class Source:
    """자료 하나 — 번호(아직 안 달았으면 그 머리뿐이다) · 사람이 부르는 이름 · 읽은 글(안 폈으면 빈 글) · 못 폈으면 까닭 · 메일 번호나 문서함 열쇠 · 파일의 자리 · 이 회의의 것인지를 가를 사실 · 머리에 댈 말."""
    id: str
    label: str
    text: str = ""
    lost: str = ""
    key: str = ""
    path: str = ""
    why: list[str] = field(default_factory=list)
    head: str = ""
    of: str = ""                                 # 첨부면 그것이 붙어 온 메일의 번호
    who: str = ""                                # 메일이면 보낸 분(내가 보낸 메일이면 받는 분)
    address: str = ""                            # 글까지 읽은 메일이면 보낸 분의 주소
    link: str = ""                               # 문서함 문서의 보기 링크 · 회사 밖 쪽의 주소
    day: str = ""                                # 메일이면 온 날, 채팅방이면 읽은 첫날(YYYY-MM-DD)

    @property
    def kind(self) -> str:
        """갈래 — 번호의 머리."""
        return self.id[:1]

    @property
    def waits(self) -> bool:
        """오래 걸려 아직 안 연 문서인가 — 못 연 것이 아니다."""
        return self.lost == WAITS

    def came(self) -> str:
        """첨부면 어디에 붙어 왔나를 대는 말."""
        return f" — {self.of} 에 붙어 왔다" if self.of else ""

    def whose(self) -> list[str]:
        """이 회의의 것인지를 가를 사실의 줄 — 없으면 빈 목록이다."""
        return [f"- 이 회의의 것인가: {' · '.join(self.why)}"] if self.why else []

    def by_eye(self) -> bool:
        """그림 · PDF 인가 — 읽는 쪽이 눈으로 읽어, 적은 수와 따온 글을 코드가 못 맞댄다."""
        return self.text.startswith(BY_EYE)

    def shut(self) -> bool:
        """아직 못 연 문서인가 — 여는 길이 있으면 다시 열어 본다."""
        return self.kind in (FILE, SHELVED) and not self.text and bool(self.key or self.path)


@dataclass(frozen=True)
class Aim:
    """메일이 이 회의의 것인지를 견줄 것 — 회의와, 사용자 말고 모이는 분."""
    meeting: Meeting
    people: set[str]


def day_word(day: dt.date) -> str:
    """「12월 18일」 — 올해가 아니면 해까지 부른다."""
    return ("" if day.year == dt.date.today().year else f"{day.year}년 ") + f"{day.month}월 {day.day}일"


def aim_of(m: Meeting, own: str) -> Aim:
    """그 회의로 견줄 것 — `own` 은 사용자의 이름이다."""
    return Aim(m, m.names() - {own})


# ── 한 걸음 ─────────────────────────────────────────────────────────────────

def tried(failed: str, step: Callable, empty: object) -> tuple[object, str]:
    """한 걸음 — 못 했으면 빈 것과 까닭을 단 `failed`. 자료 하나를 못 봤다고 한 장이 멈추지 않는다. 메일의 로그인이 끊긴 것은 넘기지 않는다 — 「0건」이라 하면 없는 것으로 읽는다."""
    try:
        return step(), ""
    except cli.Stop as stop:
        if stop.code == NO_SESSION:
            raise
        return empty, f"{failed}{aside(stop.line)}"


# ── 메일 ───────────────────────────────────────────────────────────────────

def named_mails(m: Meeting) -> tuple[list[Row], str, list[str]]:
    """제목에 회의 이름이 든 메일(새것부터) · 메일함을 언제까지 봤나 · 못 본 것의 말 — 메일함 스캔을 지금 한 판 돌리고 쌓인 목록에서 고른다. 그 판이 못 돌았거나 `SCAN_S` 를 넘기면 앞서 쌓인 것으로 낸다."""
    began = f"{seoul_now():%Y-%m-%d %H:%M}"
    run_within(HAND, SCAN_S)
    got, _, seen = listed(["--subject", asked(m.title)], EVERY)
    rows = [r for r in got if holds(m.title, r.title)]
    lost = [f"메일은 {seen} 까지 온 것만 봤습니다 — 메일함을 지금까지 다시 읽지 못했습니다"] if seen < began else []
    if len(rows) > LIST_MOST:
        lost.append(f"제목에 회의 이름이 든 메일이 {len(rows)}통이라 새것 {LIST_MOST}통만 목록에 실었습니다")
    return rows[:LIST_MOST], seen, lost


def listed(asking: list[str], most: int) -> tuple[list[Row], int, str]:
    """메일함 스캔이 쌓은 목록에서 고른 메일(새것부터 `most` 통) · 고른 것이 다 몇 통인가 · 언제까지 온 메일이 쌓였나."""
    got = answered(SCAN_READER, ["mails", *asking, "--most", str(most), "--json"])
    return rows_of(got), got["count"], got["seen"]


def bodies(asking: list[str], pages: int) -> tuple[list[Row], str]:
    """본문에 그 말이 든 메일 — 스캔에는 본문이 없어 회사 메일 손에 묻는다. 손은 새것부터 한 쪽을 받아 날과 사람으로 거르므로, 그렇게 좁힌 물음이면 쪽을 넘긴다(`pages`). 다 못 봤으면 그 말도 낸다."""
    rows: list[Row] = []
    short = True
    for page in range(1, pages + 1):
        got = mail_answer(["search", *asking, "--field", "body", "--count", str(FOUND_MOST), "--page", str(page)])
        rows += rows_of(got)
        if f"--page {page + 1}" not in got["said"]:
            short = got["capped"]
            break
    return rows, f"본문에 「{asking[0]}」 이 든 메일이 많아 다 못 봤습니다" if short else ""


# ── 메일의 글 ─────────────────────────────────────────────────────────────────

def signals(got: Letter, r: Row, aim: Aim) -> list[str]:
    """이 메일이 이 회의의 것인지를 가를 사실들 — 받은 분을 다 못 봤으면 모이는 분이 「없다」고 하지 않는다."""
    day, sender = dt.date.fromisoformat(aim.meeting.start[:10]), name_of(got.sender)
    among = [p for p in aim.people if p in got.sender or p in (got.people or ()) or p in got.to or (r.sent and p in r.who)]
    seen = got.all_to if r.sent else got.people is not None
    out = ["제목에 회의 이름이 있다" if holds(aim.meeting.title, got.title) else "제목에는 회의 이름이 없다"]
    out.append("모이는 분을 몰라 못 견준다" if not aim.people else f"모이는 분 가운데 {' · '.join(sorted(among))}" if among else "모이는 분이 하나도 안 들었다" if seen else "받은 분을 다 못 봐, 모이는 분이 들었는지 모른다")
    if sender and aim.people and not any(p in sender for p in aim.people):
        out.append(f"보낸 {sender} 님은 모이는 분이 아니다")
    if re.search(rf"(?<!\d)(?:{day.month}월\s*{day.day}일|{day.month}/{day.day}(?!\d))", got.text):
        out.append("이 회의의 날이 적혔다")
    return out


def letters(unids: list[str]) -> list[Letter | str]:
    """메일의 글을 준 차례로 — 못 읽은 것은 까닭."""
    def one(unid: str) -> Letter | str:
        try:
            return letter_of(unid)
        except cli.Stop as stop:
            return stop.line
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(one, unids))


def mail_label(who: str, day: str) -> str:
    """메일을 부르는 말 — 「노은채 12/24」. 보낸 메일이면 「보내신 메일 12/21」이다. 온 날을 손이 못 읽었으면 이름만이다."""
    if not day:
        return who.split("@")[0]
    year = f"{day[:4]}/" if dt.date.today() - dt.date.fromisoformat(day[:10]) > OLD else ""
    return f"{who.split('@')[0]} {year}{int(day[5:7])}/{int(day[8:10])}"


def met_with(got: Letter, r: Row) -> str:
    """그 메일을 받는 분들 — 다 못 봤으면 그렇다고 한다."""
    if not r.sent:
        return "함께 받은 분은 못 봤다" if got.people is None else f"함께 받은 분 {' · '.join(got.people)}" if got.people else "혼자 받으셨다"
    names = " · ".join(got.to) or names_of(r.who)
    return f"받는 분 {'' if got.all_to else '가운데 '}{names}" if names else "받는 분은 못 봤다"


def mail_source(n: str, got: Letter | str, r: Row, aim: Aim) -> Source:
    """읽은 메일 하나를 자료로."""
    if isinstance(got, str):
        return Source(n, mail_label(r.who, r.day), lost=got, key=r.unid, who=r.who, head=r.title, day=r.day)
    who = SENT if r.sent or not got.sender else name_of(got.sender)
    return Source(n, mail_label(who, got.at), got.text, key=r.unid, who=r.who, day=got.at[:10], address=address_of(got.sender), why=signals(got, r, aim),
                  head=f"{got.title} — {got.sender or '사용자가 보낸 메일'} · {got.at} · 사용자는 {got.role or '보낸 분'} · {met_with(got, r)}")


# ── 첨부 ───────────────────────────────────────────────────────────────────

def attachments(folder: pathlib.Path, place: pathlib.Path, mails: list[tuple[Source, Letter]]) -> list[Source]:
    """메일들의 첨부 — 보낸 분들을 한 번에 가르고, 받기는 메일마다 함께 한다."""
    held = [(s, got) for s, got in mails if got.files]
    whys = LF.refused(folder, [got.sender for _, got in held])
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return [f for files in pool.map(lambda x, why: attached(folder, place, *x, why), held, whys) for f in files]


def attached(folder: pathlib.Path, place: pathlib.Path, mail: Source, got: Letter, why: str) -> list[Source]:
    """메일 하나의 첨부 — 바로 열리는 것은 글까지, 오래 걸리는 것은 열쇠나 받은 자리만 둔다. 안 여는 까닭(`why`)이 있으면 안 받는다."""
    one = partial(Source, FILE, of=mail.id)
    here = place / "첨부" / mail.key[:8].lower()
    try:
        files = [] if why else LF.taken(folder, here, mail.key, later=True)
    except cli.Stop as stop:
        why = f"첨부를 못 받았습니다 — {stop.line}"
    if why:
        return [one(n, lost=why) for n in got.files]
    return [one(f.name, kept_text(here, f), WAITS if f.waits else f.why, f.key, str(here / (f.original or f.text)) if f.original or f.text else "") for f in files]


def kept_text(place: pathlib.Path, f: LF.File) -> str:
    """연 첨부의 글 — 눈으로 읽을 것이면 그 자리를 대고, 안 열렸으면 빈 글이다."""
    if not f.text:
        return ""
    return f"{BY_EYE}{(place / f.text).as_posix()})" if (text := LF.text_of(place, f)) is None else text


def open_slow(place: pathlib.Path, s: Source) -> None:
    """미뤄 둔 문서 하나를 연다 — 문서함 문서는 열쇠로, 감긴 파일은 받아 둔 자리에서. 못 열면 까닭이 남는다."""
    here = pathlib.Path(s.path).parent.parent if s.path else place / "첨부" / (s.key or "문서함")
    got = LF.opened(here, s.label, s.key)
    s.text, s.lost = kept_text(here, got), got.why


# ── 채팅 · 문서함 ─────────────────────────────────────────────────────────────

def chats(m: Meeting, since: dt.date) -> tuple[list[Source], list[str], list[str]]:
    """그 회의의 채팅방 글과, 이름이 비슷한 다른 방의 이름, 못 본 것의 말 — 방 이름이 회의 이름과 같은 방만 `since` 부터 읽는다."""
    got = answered(CHAT, ["rooms", "--topic", asked(m.title)], CHAT_S)
    rooms = got.get("rooms") or []
    unseen = [f"이름이 비슷한 채팅방 {got['count'] - len(rooms)}곳은 이름도 못 봤습니다"] if got["count"] > len(rooms) else []
    read = [room_said(r, since) for r in rooms if recurs(r["topic"], m.title)]
    unseen += [] if read else ["회의 이름과 같은 이름의 채팅방을 못 찾았습니다 — 다른 이름의 방에서 나눈 말은 여기 없습니다"]
    return [s for s, _ in read], [bare(r["topic"]) for r in rooms if holds(m.title, r["topic"]) and not recurs(r["topic"], m.title)], [*unseen, *(x for _, lost in read for x in lost)]


def room_said(r: dict, since: dt.date) -> tuple[Source, list[str]]:
    """채팅방 하나에서 `since` 부터 오간 글과 못 본 것의 말."""
    got = answered(CHAT, ["read", r["room"], "--from", str(since)], CHAT_S)
    lines = got.get("lines") or []
    lost = [f"회의 채팅방의 앞 글 {got['count'] - len(lines)}줄은 못 봤습니다"] if got["count"] > len(lines) else []
    lost += ["회의 채팅방에 글자로 못 읽은 글이 있습니다 — 그림이나 파일일 수 있어 Teams 에서만 보입니다"] if got.get("no_text") else []
    text = "\n".join(f"{x['at']} {x['who'].split('(')[0]}: {whole(x)}" for x in lines)
    one = partial(Source, TALK, "회의 채팅방", key=r["room"], day=str(since))
    return one(text, head=f"{r['topic']} — {len(lines)}줄", why=["방 이름이 회의 이름과 같다"]) if text else one(lost=f"{day_word(since)} 뒤로 오간 글을 못 찾았습니다"), lost


def whole(x: dict) -> str:
    """채팅 손이 낸 글 하나와, 그 글이 무엇에 답장했고 무엇과 함께 왔나."""
    answers = f"「{x['reply_to']['text']}」에 답장: " if x.get("reply_to", {}).get("text") else ""
    return answers + " ".join(filter(None, [x["text"], *(f"[파일 {f['name']}]" for f in x.get("files") or []), "[그림 — Teams 에서만 보인다]" if x.get("pictured") else ""]))


def papers(args: list[str]) -> tuple[list[Source], str, str]:
    """문서함 찾기 한 번이 낸 문서들 · 못 본 것의 말 · 어디를 찾았나 — 안 연다."""
    rows, count, where = shelf_found([*args, "--per-page", str(WORD_MOST)])
    unseen = f"{where}에서 걸린 문서가 {count}건이라 앞의 {len(rows)}건만 봤습니다" if count > len(rows) else ""
    return [Source(SHELVED, x["name"], lost=WAITS, key=x["key"], head=f"{x['name']} — 올린 분 {x['who']}{' · 고친 날 ' + x['day'] if x['day'] else ''}") for x in rows], unseen, where


# ── 일정에 선 것 ─────────────────────────────────────────────────────────────

def met_text(m: Meeting, call: Callable[..., str]) -> str:
    """일정에 선 회의 하나의 글 — 때 · 곳 · 부르신 분 · 모이는 분과 그 답 · 적힌 글."""
    people = [call(p["name"], p.get("email", "")) + (f"({ANSWERS[p['response']]})" if p.get("response") in ANSWERS else "") for p in m.people]
    rows = [("때", day_said(m)), ("곳", m.place), ("부르신 분", call(m.organizer) if m.organizer else ""), ("모이는 분", " · ".join(people)), ("적힌 글", m.note)]
    return "\n".join([m.title, *(f"- {k}: {v}" for k, v in rows if v)])


def event_sources(m: Meeting, past: list[Meeting], alike: list[Meeting], day: list[Meeting], call: Callable[..., str]) -> list[Source]:
    """일정에 선 것들 — 이 회의가 E1 이고, 지난번 같은 회의, 이름이 비슷한 다른 회의, 그날의 다른 일정(`day` — 한 자료다)의 차례다."""
    rows = [(m, "이 회의"), *((x, "지난번 같은 회의") for x in past), *((x, "이름이 비슷한 다른 회의") for x in alike)]
    out = [Source(f"{EVENT}{n}", date_label(x), met_text(x, call), head=said, key=f"{x.start} {flat(x.title)}") for n, (x, said) in enumerate(rows, 1)]
    beside = "\n".join(f"- {span(x)} · {x.title}" + (f" · {x.place}" if x.place else "") + (f" — 이 회의와 {n}분 겹친다" if (n := overlap(m, x)) else "") for x in day)
    return out + ([Source(f"{EVENT}{len(out) + 1}", date_label(m), beside, head=BESIDE, key=f"{m.start[:10]} {BESIDE}")] if day else [])


def date_label(m: Meeting) -> str:
    """일정을 부르는 말 — 「회사 일정 12/28」."""
    return f"회사 일정 {int(m.start[5:7])}/{int(m.start[8:10])}"


def clashes(m: Meeting, day: list[Meeting]) -> list[str]:
    """그날의 다른 일정 가운데 이 회의와 겹치는 것의 말 — 때만 댄다. 한 장은 남도 보는 자리에 놓이고, 겹친 것이 사사로운 일정일 수 있다."""
    return [f"{span(x)} 일정과 {n}분 겹칩니다" for x in day if (n := overlap(m, x))]


# ── 다른 말로 더 찾기 ────────────────────────────────────────────────────────

def found_by(word: str, who: str, since: str, until: str) -> tuple[list[Source], list[str], str]:
    """그 말이 제목이나 본문에 든 메일과 문서함 문서 — (번호를 아직 안 단 자료들, 못 본 것의 말, 문서함은 어디를 찾았나 — 안 찾았거나 못 찾았으면 빈 글). `who` 는 메일을 주고받은 분의 이름이나 주소(둘 다 알면 `|` 로 잇는다 — 앞의 것으로 본문을 찾는다), `since` · `until` 은 메일의 첫날과 끝날이고 빈 글이면 안 끊는다. 말 없이 분만 대면 그분의 메일이다."""
    after = str(dt.date.fromisoformat(until) + dt.timedelta(days=1)) if until else ""
    given = lambda *pairs: [x for flag, value in pairs if value for x in (flag, value)]  # noqa: E731

    def titles() -> tuple[list[Source], str, str]:
        rows, count, _ = listed(given(("--subject", word), ("--from", who), ("--since", since), ("--before", after)), FOUND_MOST)
        return heads(rows), f"고른 메일이 {count}통이라 새것 {FOUND_MOST}통까지만 봤습니다" if count > FOUND_MOST else "", ""

    def inside() -> tuple[list[Source], str, str]:
        rows, unseen = bodies([word, *given(("--from", who.split("|")[0]), ("--since", since), ("--until", until))], PAGES_MOST if who or until else 1)
        return heads(rows), unseen, ""
    steps = [("메일의 제목을 못 봤습니다", titles)]
    steps += [("메일의 본문을 못 봤습니다", inside)] if word else []
    steps += [("문서함의 제목을 못 봤습니다", lambda: papers([word])), ("문서함의 글을 못 봤습니다", lambda: papers(["--text", word]))] if word and not who else []
    with ThreadPoolExecutor(AT_ONCE) as pool:
        got = list(pool.map(lambda x: tried(*x, ([], "", "")), steps))
    found = {s.key: s for (rows, _, _), _ in got for s in rows}
    return sorted(found.values(), key=lambda s: s.day, reverse=True), list(dict.fromkeys(x for (_, unseen, _), why in got for x in (unseen, why) if x)), next((where for (_, _, where), _ in got if where), "")


def heads(rows: list[Row]) -> list[Source]:
    """보내신 적 없는 글(임시보관함)을 뺀 메일들의 제목 자료 — 준 차례 그대로다."""
    return [head_source(MAIL, r) for r in rows if not r.draft]


def head_source(n: str, r: Row) -> Source:
    """제목만 본 메일 하나를 자료로."""
    to = "" if not r.sent else f" · 받는 분 가운데 {names_of(r.who)}" if r.who else " · 받는 분은 펴야 보인다"     # 보낸편지함의 줄은 첫 분만 든다
    return Source(n, mail_label(SENT if r.sent else r.who, r.day), key=r.unid, who=r.who, day=r.day, head=bare_subject(r.title) + to + (" · 첨부" if r.attached else ""))


def fitting(known: set[str], found: list[Source]) -> list[Source]:
    """찾은 것 가운데 자료에 댈 것 — 이미 든 것(`known` 의 열쇠)은 다, 새것은 메일과 문서가 저마다 `WORD_MOST` 까지다. 흔한 말의 메일이 문서를 밀어내지 않는다."""
    new = [s for s in found if s.key not in known]
    return [s for s in found if s.key in known] + [x for head in (MAIL, SHELVED) for x in [s for s in new if s.kind == head][:WORD_MOST]]


def next_until(known: set[str], found: list[Source], fits: list[Source]) -> str:
    """더 거슬러 찾을 때 `--until` 에 줄 날 — 새로 대는 메일을 다 못 실었으면 실은 것 가운데, 아니면 찾은 것 가운데 가장 묵은 것의 날이다. 메일이 없으면 빈 글."""
    new = [s.day for s in fits if s.day and s.key not in known]
    return min((new if len(fits) < len(found) else []) or [s.day for s in found if s.day], default="")


def link_shelved(sources: list[Source]) -> list[Source]:
    """문서함 문서의 보기 링크를 받아 채운다 — 새로 물은 것들을 낸다. 못 지으면 링크가 빈 채다."""
    asked_ = [s for s in sources if s.kind == SHELVED and not s.link]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for s, link in zip(asked_, pool.map(shelf_link, [s.key for s in asked_]), strict=True):
            s.link = link
    return asked_


# ── 다 모으기 ─────────────────────────────────────────────────────────────────

def gather(m: Meeting, since: dt.date) -> tuple[list[Source], list[str], list[str], str]:
    """회의 이름으로 찾은 것 — (메일의 목록(오래된 것부터) · 채팅방의 글 · 문서의 이름, 이름이 비슷한 다른 채팅방, 못 본 것의 말, 메일함을 언제까지 봤나). 채팅은 `since` 부터 읽는다."""
    with ThreadPoolExecutor(AT_ONCE) as pool:
        mails = pool.submit(tried, "메일을 못 봤습니다", lambda: named_mails(m), ([], "", []))
        talks = pool.submit(tried, "이 회의의 채팅방을 못 봤습니다", lambda: chats(m, since), ([], [], []))
        docs = pool.submit(tried, "문서함을 못 봤습니다", lambda: papers([asked(m.title)]), ([], "", ""))
        ((rows, seen, stale), no_mail), ((said, rooms, unsaid), no_chat), ((shelf, cut, _), no_ecm) = mails.result(), talks.result(), docs.result()
    return [*numbered(heads(rows[::-1])), *numbered(said), *numbered(shelf)], rooms, [x for x in (*stale, *unsaid, cut, no_mail, no_chat, no_ecm) if x], seen


def names_of(who: str) -> str:
    """보낸편지함 줄의 받는 분 — 사내 주소 꼴이면 이름만."""
    return " · ".join(re.findall(r"CN=([^/,]+)", who)) or who


def numbered(sources: list[Source]) -> list[Source]:
    """저마다의 갈래에서 1 부터 번호를 단다."""
    for n, s in enumerate(sources, 1):
        s.id = f"{s.kind}{n}"
    return sources
