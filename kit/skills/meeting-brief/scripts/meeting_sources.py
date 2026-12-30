"""회의 한 장의 자료를 일정 · 메일 · 첨부 · 회의 채팅방 · 문서함에서 모은다 — 지난번 회의부터 보다가 이 회의의 메일이 적으면 어디까지 더 거슬러 가나, 메일을 몇 통까지 글로 읽고 몇 통은 제목만 대나, 어느 메일을 이 회의의 것으로 보나가 여기서 정해진다. 다
읽기만 한다. 지난번 회의부터 보고, 이 회의의 메일이 적을 때만 더 거슬러 간다(`reach_of`). 자료마다 번호가 붙고, 지은 한 장은 그 번호로 근거를 댄다. 이름만 겹치는 다른 회의의 메일이 섞이므로 메일마다 왜 걸렸나(`why`)를 함께 적어, 어느 것이
이 회의의 것인지는 읽는 쪽이 가른다."""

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
from company import Letter, answered, letter_of, mail_answer, shelf_found, shelf_link
from mail_lines import Row, bare as bare_subject, rows_of
from meeting_find import ANSWERS, Meeting, aside, asked, bare, day_said, flat, key_words, overlap, recurs, shares, span
from senders import address_of, name_of

CHAT = pathlib.Path(__file__).resolve().parents[2] / "company-teams" / "scripts" / "company_teams.py"
CHAT_S, NO_SESSION = 240, 3                      # 채팅 손 한 번의 시한(초) · 사내 로그인이 없을 때 회사 손이 내는 종료 값
MAIL, FILE, TALK, SHELVED, EVENT, BEFORE, WEB, MET = "M", "F", "C", "D", "E", "P", "W", "R"   # 번호의 머리 — 메일 · 첨부 · 채팅 · 문서함 · 일정 · 지난번에 지은 한 장 · 회사 밖의 쪽 · 지난 회의의 회의록
AT_ONCE = 4                                     # 한 자리에서 회사 손을 함께 부르는 수
READ_MOST, HEADS_MOST, TITLES_MOST = 18, 90, 4   # 글까지 펴는 메일의 수 · 제목만 대는 메일의 수 · 메일함에서 찾는 말의 수
LIST_MOST = 300                                  # 지난번 뒤로 오간 메일에서 훑는 줄의 수
OPEN_MOST = 6                                    # 첨부까지 받는 메일의 수 — 나머지는 이름만 대고 `more` 가 받는다
BY_EYE = "(그림 · PDF — 이 파일을 열어 읽는다: "     # 글이 없어 코드가 맞대지 못하는 자료의 머리
NEAR = dt.timedelta(days=14)                      # 지난번 회의를 모를 때 온 메일을 다 훑는 폭
STEPS = tuple(dt.timedelta(days=n) for n in (91, 182, 365))   # 거슬러 가는 걸음 — 지난번 회의를 모르면 첫 걸음부터 본다
ENOUGH = 4                                       # 더 안 거슬러 가도 되는, 제목까지 이 회의의 것인 메일의 수 — 지난번의 결과와 그 뒤에 오간 것이 서는 수
FOUND_MOST = 100                                 # 낱말 하나로 찾는 메일의 수 — 메일 손이 칸(제목 · 본문)마다 받는 한 쪽이라, 이보다 적게 오면 그 폭의 것은 다 온 것이다
PAGES_MOST = 4                                   # 흔한 말의 묵은 메일을 찾아 넘기는 쪽의 수
WORD_MOST = 12                                   # `find` 의 말 하나가 새로 대는 메일 · 문서의 수
OLD = dt.timedelta(days=300)                     # 이보다 묵은 메일은 해까지 부른다
SENT = "보내신 메일"
BESIDE = "그날의 다른 일정"
WAITS = "아직 안 열었다"                          # 오래 걸리는 문서 — 드는 것만 골라 연다


@dataclass
class Source:
    """자료 하나 — 번호(아직 안 달았으면 그 머리뿐이다) · 사람이 부르는 이름 · 읽은 글(안 폈으면 빈 글) · 못 폈으면 까닭 · 메일 번호나 문서함 열쇠 · 파일의 자리 · 왜 걸렸나 · 머리에 댈 말 · 회의 이름이 제목에 걸렸나."""
    id: str
    label: str
    text: str = ""
    lost: str = ""
    key: str = ""
    path: str = ""
    why: list[str] = field(default_factory=list)
    head: str = ""
    named: bool = False
    of: str = ""                                 # 첨부면 그것이 붙어 온 메일의 번호
    who: str = ""                                # 메일이면 보낸 분(내가 보낸 메일이면 받는 분)
    address: str = ""                            # 글까지 읽은 메일이면 보낸 분의 주소
    link: str = ""                               # 문서함 문서의 보기 링크 · 회사 밖 쪽의 주소
    day: str = ""                                # 메일이면 온 날(YYYY-MM-DD)
    early: bool = False                          # 본 폭의 앞에 온 이 회의의 메일이라 제목만 댄 것인가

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
    """찾는 것 — 회의, 그 이름의 가르는 낱말, 사용자 말고 모이는 분."""
    meeting: Meeting
    words: list[str]
    people: set[str]


@dataclass(frozen=True)
class Reach:
    """메일과 채팅을 어디부터 봤나 — 처음 연 날(지난번 회의의 날이거나 첫 걸음), 거슬러 간 날(안 거슬렀으면 연 날), 지난번 회의에서 열었나."""
    opened: dt.date
    since: dt.date
    met: bool

    def said(self) -> str:
        """어디부터 왜 거기까지 봤나 — 읽는 분께 하는 말."""
        opened = f"지난번 회의가 열린 {day_word(self.opened)}부터 온" if self.met else f"지난번 회의를 찾지 못해 최근 {STEPS[0].days // 30}개월({day_word(self.opened)}부터)의"
        return f"{opened} 메일을 봤습니다" + (f" — 이 회의의 메일이 적어 {day_word(self.since)}까지 거슬러 찾았습니다" if self.since < self.opened else "")


def day_word(day: dt.date) -> str:
    """「12월 18일」 — 올해가 아니면 해까지 부른다."""
    return ("" if day.year == dt.date.today().year else f"{day.year}년 ") + f"{day.month}월 {day.day}일"


def aim_of(m: Meeting, own: str) -> Aim:
    """그 회의로 찾을 것 — `own` 은 사용자의 이름이다."""
    return Aim(m, key_words(m.title), m.names() - {own})


# ── 한 걸음 ─────────────────────────────────────────────────────────────────

def tried(failed: str, step: Callable, empty: object) -> tuple[object, str]:
    """한 걸음 — 못 했으면 빈 것과 까닭을 단 `failed`. 자료 하나를 못 봤다고 한 장이 멈추지 않는다. 메일의 로그인이 끊긴 것은 넘기지 않는다 — 「0건」이라 하면 없는 것으로 읽는다."""
    try:
        return step(), ""
    except cli.Stop as stop:
        if stop.code == NO_SESSION:
            raise
        return empty, f"{failed}{aside(stop.line)}"


def together(steps: list[tuple[str, Callable[[], tuple[list, str]]]]) -> tuple[list[list], list[str]]:
    """걸음들(못 했을 때의 말, 걸음)을 함께 — (걸음마다 얻은 것, 못 본 것의 말)."""
    with ThreadPoolExecutor(AT_ONCE) as pool:
        got = list(pool.map(lambda x: tried(*x, ([], "")), steps))
    return [found for (found, _), _ in got], list(dict.fromkeys(x for (_, unseen), why in got for x in (unseen, why) if x))


# ── 메일 ───────────────────────────────────────────────────────────────────

def searches(words: list[str], title: str) -> list[str]:
    """메일함에서 찾을 말 — 회의 이름의 가르는 낱말을 이은 것과 그 낱말들. 가르는 낱말이 없는 이름(「주간 회의」)이면 이름 그대로 하나다."""
    whole = " ".join(words) if words else title
    return list(dict.fromkeys([whole, *words]))[:TITLES_MOST]


def listed(since: dt.date) -> tuple[list[Row], str]:
    """그날부터 오간 메일의 줄들과, 다 못 훑었으면 그 말."""
    rows, start = [], 1
    while start and len(rows) < LIST_MOST:
        got = mail_answer(["list", "--since", f"{since} 00:00", "--start", str(start)])
        rows += rows_of(got)
        start = got["next_start"]
    unseen = [f"요즘 오간 메일 가운데 오래된 {got['shown'] - start + 1}통은 제목도 못 봤습니다"] if start else []
    unseen += [f"{x['folder'] or x['place']}은 새것 {x['seen']}통까지만 봤습니다 — 그 앞의 메일은 못 봤습니다" for x in got.get("stuck") or []]
    return rows, " · ".join(unseen)


def hits(word: str, *span: str) -> tuple[list[Row], str]:
    """그 말이 제목이나 글에 든 메일과, 수가 차서 다 못 받았으면 그 말. `span` 은 날의 폭을 대는 인자다."""
    rows = rows_of(mail_answer(["search", word, *span, "--count", str(FOUND_MOST)]))
    return rows, f"「{word}」 이 든 메일이 많아 {FOUND_MOST}통까지만 봤습니다" if len(rows) >= FOUND_MOST else ""


def hits_before(word: str, until: str) -> tuple[list[Row], str]:
    """그 말이 든 `until` 까지의 메일과, 다 못 거슬렀으면 그 말. 메일 손은 칸마다 새것부터 한 쪽을 받아 날로 거르므로, 흔한 말이면 앞쪽이 비어 와 쪽을 넘긴다 — 제목과 본문이
    닿는 날이 달라, 몇 통 찾았다고 멈추지 않는다."""
    rows: list[Row] = []
    for page in range(1, PAGES_MOST + 1):
        got = mail_answer(["search", word, "--until", until, "--count", str(FOUND_MOST), "--page", str(page)])
        rows += rows_of(got)
        if f"--page {page + 1}" not in got["said"]:
            return rows, ""
    return rows, f"「{word}」 이 든 메일이 많아 {until} 앞의 것을 다 못 봤습니다"


def found_rows(m: Meeting, since: dt.date, recent: dt.date) -> tuple[list[tuple[Row, bool]], list[str]]:
    """걸린 메일(줄, 낱말로 찾은 것인가)과 못 본 것의 말. 낱말로 찾은 것에, `recent` 부터 오간 메일 전부의 줄을 더한다 — 이름을 안 적고 온 것이 여기 있다.
    찾기 한 번의 값은 `since` 가 멀어도 같아, 어디까지 볼지는 받은 뒤에 가른다(`reach_of`)."""
    steps = [partial(hits, w, "--since", str(since)) for w in searches(key_words(m.title), m.title)] + [partial(listed, recent)]
    got, lost = together([("메일을 다 못 찾았습니다", x) for x in steps])
    searched = {r.unid for rows in got[:-1] for r in rows}
    return [(r, r.unid in searched) for r in {r.unid: r for rows in got for r in rows if not r.draft}.values()], lost


# ── 어디까지 거슬러 가나 ─────────────────────────────────────────────────────────

def titled(r: Row, aim: Aim) -> bool:
    """제목에 회의 이름이 다 걸렸나 — 가르는 낱말이 없는 이름(「주간 회의」)이면 이름 그대로 들었나."""
    return len(shares(r.title, aim.words)) == len(aim.words) if aim.words else aim.meeting.title in r.title


def ties(r: Row, hit: bool, aim: Aim) -> bool:
    """묵은 메일도 이 회의의 것으로 볼 만한가 — 회의 이름의 말이 들었고 모이는 분과 오간 것. 모이는 분을 모르거나, 보낸 메일이라 찾기가 받는 분을 안 주면 제목에 회의 이름이 다 걸린 것이다. 이름만 같은 지난해의 다른
    회의가 여기서 떨어진다."""
    return hit and (any(p in r.who for p in aim.people) if aim.people and r.who else titled(r, aim))


def reach_of(rows: list[tuple[Row, bool]], aim: Aim, past: list[Meeting], today: dt.date) -> Reach:
    """지난번 회의(모르면 첫 걸음)에서 열어, 제목까지 이 회의의 것인 메일이 `ENOUGH` 통 설 때까지 거슬러 간다 — 그 앞의 회의들과 `STEPS` 가 디딤돌이다. 매주 여는 회의는 한 주씩, 석 달마다 여는 회의는 석 달씩 넓어진다."""
    met = [dt.date.fromisoformat(x.start[:10]) for x in past]
    opened = met[0] if met else today - STEPS[0]
    own = [r.day for r, hit in rows if ties(r, hit, aim) and (not aim.words or shares(r.title, aim.words))]
    stops = sorted({d for d in (*met, *(today - s for s in STEPS)) if d <= opened}, reverse=True)
    return Reach(opened, next((d for d in stops if sum(day >= str(d) for day in own) >= ENOUGH), stops[-1]), bool(met))


def within(rows: list[tuple[Row, bool]], aim: Aim, reach: Reach) -> tuple[list[tuple[Row, bool]], list[Row]]:
    """(본 폭에 드는 것, 그 앞에 선 이 회의의 메일 — 오래된 것부터). 처음 연 날 뒤는 걸린 것 다, 거슬러 간 만큼은 이 회의의 것만이다. 온 날을 모르는 메일은 폭에 든다."""
    near = [(r, hit) for r, hit in rows if not r.day or r.day >= str(reach.opened)]
    old = [(r, hit) for r, hit in rows if r.day and r.day < str(reach.opened) and ties(r, hit, aim)]
    far = sorted((r for r, _ in old if r.day < str(reach.since)), key=lambda r: r.day)
    return near + [x for x in old if x[0].day >= str(reach.since)], far


# ── 메일의 글 ─────────────────────────────────────────────────────────────────


def closeness(r: Row, hit: bool, aim: Aim) -> int:
    """이 회의에 얼마나 가까운가 — 제목에 회의 이름이 걸린 것, 본문에 걸린 것, 모이는 분과 오간 것."""
    title = shares(r.title, aim.words)
    return (4 if aim.words and len(title) == len(aim.words) else 2 * bool(title)) + hit + 2 * any(p in r.who for p in aim.people)


def signals(got: Letter, r: Row, aim: Aim) -> list[str]:
    """이 메일이 이 회의의 것인지를 가를 사실들 — 받은 분을 다 못 봤으면 모이는 분이 「없다」고 하지 않는다."""
    day, title, sender = dt.date.fromisoformat(aim.meeting.start[:10]), shares(got.title, aim.words), name_of(got.sender)
    among = [p for p in aim.people if p in got.sender or p in (got.people or ()) or p in got.to or (r.sent and p in r.who)]
    seen = got.all_to if r.sent else got.people is not None
    out = [f"제목에 「{' · '.join(title)}」" if title else "제목에는 회의 이름이 없다"]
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
        return Source(n, mail_label(r.who, r.day), lost=got, key=r.unid, who=r.who, head=r.title, day=r.day, named=bool(shares(r.title, aim.words)))
    who = SENT if r.sent or not got.sender else name_of(got.sender)
    return Source(n, mail_label(who, got.at), got.text, key=r.unid, who=r.who, day=got.at[:10], address=address_of(got.sender), why=signals(got, r, aim), named=bool(shares(got.title, aim.words)),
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
    """그 회의의 채팅방 글과, 이름이 비슷한 다른 방의 이름, 못 본 것의 말 — 방 이름이 회의 이름과 같은 방만, 메일을 본 폭(`since`)만큼 읽는다."""
    got = answered(CHAT, ["rooms", "--topic", asked(m.title)], CHAT_S)
    rooms = got.get("rooms") or []
    unseen = [f"이름이 비슷한 채팅방 {got['count'] - len(rooms)}곳은 이름도 못 봤습니다"] if got["count"] > len(rooms) else []
    read = [room_said(r, since) for r in rooms if recurs(r["topic"], m.title)]
    unseen += [] if read else ["회의 이름과 같은 이름의 채팅방을 못 찾았습니다 — 다른 이름의 방에서 나눈 말은 여기 없습니다"]
    return [s for s, _ in read], [bare(r["topic"]) for r in rooms if not recurs(r["topic"], m.title)], [*unseen, *(x for _, lost in read for x in lost)]


def room_said(r: dict, since: dt.date) -> tuple[Source, list[str]]:
    """채팅방 하나에서 `since` 부터 오간 글과 못 본 것의 말."""
    got = answered(CHAT, ["read", r["room"], "--from", str(since)], CHAT_S)
    lines = got.get("lines") or []
    lost = [f"회의 채팅방의 앞 글 {got['count'] - len(lines)}줄은 못 봤습니다"] if got["count"] > len(lines) else []
    lost += ["회의 채팅방에 글자로 못 읽은 글이 있습니다 — 그림이나 파일일 수 있어 Teams 에서만 보입니다"] if got.get("no_text") else []
    text = "\n".join(f"{x['at']} {x['who'].split('(')[0]}: {x['text']}{''.join(' [파일 ' + f['name'] + ']' for f in x.get('files') or [])}" for x in lines)
    one = partial(Source, TALK, "회의 채팅방", key=r["room"])
    return one(text, head=f"{r['topic']} — {len(lines)}줄", why=["방 이름이 회의 이름과 같다"]) if text else one(lost=f"{day_word(since)} 뒤로 오간 글을 못 찾았습니다"), lost


def shelved(m: Meeting) -> list[Source]:
    """문서함에서 제목에 회의 이름의 낱말이 다 걸린 문서 — 안 연다."""
    words = key_words(m.title)[:2]
    return papers(words) if words else []


def papers(args: list[str]) -> list[Source]:
    """문서함 찾기 한 번이 낸 문서들 — 안 연다."""
    return [Source(SHELVED, x["name"], lost=WAITS, key=x["key"], head=f"{x['name']} — 올린 분 {x['who']}{' · 고친 날 ' + x['day'] if x['day'] else ''}") for x in shelf_found(args)]


# ── 일정에 선 것 ─────────────────────────────────────────────────────────────

def met_text(m: Meeting, call: Callable[[str], str]) -> str:
    """일정에 선 회의 하나의 글 — 때 · 곳 · 부르신 분 · 모이는 분과 그 답 · 적힌 글."""
    people = [call(p["name"]) + (f"({ANSWERS[p['response']]})" if p.get("response") in ANSWERS else "") for p in m.people]
    rows = [("때", day_said(m)), ("곳", m.place), ("부르신 분", call(m.organizer) if m.organizer else ""), ("모이는 분", " · ".join(people)), ("적힌 글", m.note)]
    return "\n".join([m.title, *(f"- {k}: {v}" for k, v in rows if v)])


def event_sources(m: Meeting, past: list[Meeting], alike: list[Meeting], day: list[Meeting], call: Callable[[str], str]) -> list[Source]:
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

def found_by(word: str, until: str) -> tuple[list[Source], list[str]]:
    """그 말이 제목이나 글에 든 메일과 문서함 문서 — (번호를 아직 안 단 자료들, 못 본 것의 말). `until` 은 메일을 여기까지로 끊는다(빈 글이면 지금까지)."""
    def mails() -> tuple[list[Source], str]:
        rows, unseen = hits_before(word, until) if until else hits(word)
        return [head_source(MAIL, r) for r in sorted(rows, key=lambda r: r.day, reverse=True) if not r.draft], unseen
    got, lost = together([("메일을 못 봤습니다", mails), ("문서함의 제목을 못 봤습니다", lambda: (papers([word]), "")), ("문서함의 글을 못 봤습니다", lambda: (papers(["--text", word]), ""))])
    return [s for found in got for s in found], lost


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

def gather(folder: pathlib.Path, place: pathlib.Path, m: Meeting, past: list[Meeting], own: str) -> tuple[list[Source], list[str], list[str], Reach]:
    """그 회의의 자료 — (자료들, 이름이 비슷한 다른 채팅방, 못 본 것의 말, 어디부터 봤나). `own` 은 사용자의 이름이다 — 모이는 분에서 뺀다."""
    aim, today = aim_of(m, own), min(dt.date.fromisoformat(m.start[:10]), dt.date.today())
    last = dt.date.fromisoformat(past[0].start[:10]) if past else today - NEAR
    with ThreadPoolExecutor(AT_ONCE) as pool:
        docs = pool.submit(tried, "문서함을 못 봤습니다", lambda: shelved(m), [])
        found, lost = found_rows(m, min(last, today - STEPS[-1]), max(last, today - 2 * NEAR))
        reach = reach_of(found, aim, past, today)
        rows, far = within(found, aim, reach)
        first, rest = picked(rows, aim, reach.opened)
        talks = pool.submit(tried, "이 회의의 채팅방을 못 봤습니다", lambda: chats(m, reach.since), ([], [], []))
        read = read_mails(first, aim)
        files = with_files(folder, place, read)
        ((said, rooms, unsaid), no_chat), (on_shelf, no_ecm) = talks.result(), docs.result()
    heads = [head_source(f"{MAIL}{n}", r) for n, r in enumerate([*far, *rest], len(read) + 1)]
    for s in heads[:len(far)]:
        s.early = True
    if others := sum(1 for r, hit in found if r.day and r.day < str(reach.opened) and titled(r, aim) and not ties(r, hit, aim)):
        lost.append(f"제목에 회의 이름이 있어도 지금 모이는 분과 오간 것이 아니라 뺀 묵은 메일이 {others}통 있습니다")
    if over := len(rows) - len(first) - len(rest):
        lost.append(f"그사이 오간 메일 가운데 이 회의와 멀어 보이는 {over}통은 자료에 안 실었습니다")
    known = {f.label for f in files}
    return [*(s for s, _ in read), *heads, *numbered(files), *numbered(said), *numbered([p for p in on_shelf if p.label not in known])], rooms, [*lost, *unsaid, *filter(None, (no_chat, no_ecm))], reach


def picked(rows: list[tuple[Row, bool]], aim: Aim, opened: dt.date) -> tuple[list[Row], list[Row]]:
    """걸린 메일을 가까운 것부터 골라 (글까지 읽을 것, 제목만 댈 것 — 오래된 것부터). 처음 연 날(`opened`) 뒤의 것이 먼저다."""
    ranked = sorted(rows, key=lambda x: (closeness(*x, aim) + (x[0].day >= str(opened)), x[0].day), reverse=True)
    least = 1 if aim.words or aim.people else 0        # 모르는 분의 글에 낱말 하나가 스친 것은 제목만 댄다 — 이름도 모이는 분도 가를 것이 없으면 걸린 것이 다다
    first = [r for r, hit in ranked if closeness(r, hit, aim) > least][:READ_MOST]
    chosen = {r.unid for r in first}
    return first, sorted((r for r, _ in ranked[:HEADS_MOST + len(first)] if r.unid not in chosen), key=lambda r: r.day)


def read_mails(rows: list[Row], aim: Aim) -> list[tuple[Source, Letter | str]]:
    """그 메일들의 글을 읽어 오래된 것부터 번호를 단 자료 — 저마다 읽은 것(못 읽었으면 까닭)을 곁에 둔다."""
    read = sorted(zip(rows, letters([r.unid for r in rows]), strict=True), key=lambda x: x[1].at if isinstance(x[1], Letter) else x[0].day)
    return [(mail_source(f"{MAIL}{n}", got, r, aim), got) for n, (r, got) in enumerate(read, 1)]


def with_files(folder: pathlib.Path, place: pathlib.Path, read: list[tuple[Source, Letter | str]]) -> list[Source]:
    """읽은 메일들의 첨부 — 회의 이름이 걸린 메일부터 `OPEN_MOST` 통은 받고, 나머지는 이름만 댄다."""
    held = sorted(((s, got) for s, got in read if isinstance(got, Letter) and got.files), key=lambda x: not x[0].named)
    return attachments(folder, place, held[:OPEN_MOST]) + [Source(FILE, n, lost=WAITS, of=s.id) for s, got in held[OPEN_MOST:] for n in got.files]


def names_of(who: str) -> str:
    """보낸편지함 줄의 받는 분 — 사내 주소 꼴이면 이름만."""
    return " · ".join(re.findall(r"CN=([^/,]+)", who)) or who


def numbered(sources: list[Source]) -> list[Source]:
    """저마다의 갈래에서 1 부터 번호를 단다."""
    for n, s in enumerate(sources, 1):
        s.id = f"{s.kind}{n}"
    return sources
