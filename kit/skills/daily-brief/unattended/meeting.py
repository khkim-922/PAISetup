"""회의 한 장을 짓는 명령 — 어느 회의인지 못 정하면 고르실 것을 대고, 자료를 묶고, 다른 말로 더 찾고, 회사 밖의 쪽을 열고, 번호로 짚은 메일 · 문서를 펴고, 지은 글에 고칠 것이 없으면 HTML 한 장으로 저장해 띄운다. 저마다의 일은
`meeting_find`(회의 찾기) · `meeting_sources`(자료 모으기) · `meeting_gaps`(맞대기) · `meeting_page`(그리기)가 든다. 메일 · 일정은 읽기만 하고 아무에게도 안 보낸다. 사람이 청하거나 누를 때만 돈다. 메일
· 일정은 읽기만 하고 아무에게도 안 보낸다.

    meeting.py [--dir 폴더] keep [회의 이름의 낱말 …] [--day YYYY-MM-DD] [--at HH:MM] [--unlisted]
    meeting.py [--dir 폴더] find <묶음> <말> [<말> …] [--until YYYY-MM-DD]
    meeting.py [--dir 폴더] web <묶음> <주소 …> [--name 부를 이름 …]
    meeting.py [--dir 폴더] more <묶음> <번호> [<번호> …]
    meeting.py [--dir 폴더] page <묶음> [--draft 글.md] [--open]

`--dir` 은 사용자 폴더다 — 없으면 이 PC 의 그 자리라 일일 보고를 안 쓰시는 분도 그대로 된다. 종료 값 — 0 · 1 못 했다(회의가 하나로 안 섰다 · 고칠 것이 남았다) · 2 인자 · 3 사내 세션이 없다.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import pathlib
import re
import sys
import time
import webbrowser
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import asks
import cli
import clock as T
import edge
import meeting_bundle as B
import meeting_find as F
import meeting_sources as MS
import meeting_web as MW
import store as S
from brief_const import MADE_DIR, MEETING_TAIL
from company import ECM, EXIT_SESSION, hand, identities, mail_answer, me, title_of
from meeting_gaps import gaps, sized
from meeting_page import GONE, TRAP, Page, line_of, page, read
from secretary_base import home, utf8_out
from senders import name_of
from waited import NOW, held, mark, waited

DAYS = {"오늘": 0, "내일": 1, "모레": 2}  # 날을 부르는 말이 오늘에서 며칠 뒤인가
LOOK_S = 60.0                                   # 그날 일정을 이어 읽는 한도
EYES = ("전제.md", "곁.md")                       # 두 눈이 찾은 것을 적는 자리 — `meeting-premise.md` · `meeting-beside.md` 가 이 이름을 댄다
LINK_S = 15.0                                   # 문서함 문서의 보기 링크 하나를 기다리는 한도
WORKERS = "일꾼"                                 # 묶음 안에서 떼어 띄운 손들의 잠금과 끝말이 서는 폴더
UNSAFE = re.compile(r'[<>:"/\\|?*#%\s]+')          # 파일 이름과 창의 링크에 못 드는 글자


# ── 챙기기 ──────────────────────────────────────────────────────────────────

def candidates(rows: list[F.Meeting], day: dt.date) -> list[str]:
    """회의가 하나로 안 섰을 때 여쭐 줄들 — 그날(`day`)이 아닌 것은 날까지, 다시 부를 인자와 함께 댄다."""
    when = lambda m: B.span(m) if m.start[:10] == str(day) else f"{B.day_said(m)}(--day {m.start[:10]} --at {m.start[11:]})"  # noqa: E731
    return [f"- {when(m)} · {m.title}" + (f" · {m.place}" if m.place else "") + (f" · 모이는 분 {' · '.join(sorted(m.names()))}" if m.names() else "") for m in rows] or [f"- {day} 에는 때가 있는 일정이 없다"]


def pointed(args, now: str, until: float) -> tuple[F.Meeting, list[F.Meeting], str]:
    """짚으신 회의 · 그날의 다른 일정 · 못 본 것 — 하나로 안 서면 고르실 것을 대고 멈춘다. `--unlisted` 면 일정에 없는 회의를 이름과 때로 세운다."""
    words = " ".join(args.words)
    if args.unlisted:
        if not (words and args.at):
            raise cli.Stop("일정에 없는 회의는 이름과 --at 을 함께 준다", 2)
        return F.Meeting(F.bare(words), f"{args.day} {args.at}"), [], "회사 일정에는 이 회의가 없습니다"
    one, rows, lost = F.the_one(args.day, args.at or "", words, now, until)
    if one is None:
        later = bool(rows) and rows[0].start[:10] > str(args.day)
        said = f"{args.day} 에는 말씀하신 회의가 안 보인다 — 맨 위가 그 뒤로 가장 가까운 것이다. 그 회의인지 여쭙고, 맞으시면 곁의 인자로 다시 부른다:" if later else "어느 회의인지 하나로 안 섰다 — 짐작하지 말고 아래에서 어느 회의인지 여쭙는다(그날의 일정이 아니면 날을 바꿔 다시 부른다):"
        raise cli.Stop("\n".join([said, *candidates(rows, args.day), *([lost] if lost else [])]))
    return one, rows, lost


def keep(folder: pathlib.Path, args) -> int:
    """회의를 찾아 자료를 묶고 읽을 자리를 말한다."""
    own, now = me(), f"{T.seoul_now():%Y-%m-%d %H:%M}"
    m, day, lost = pointed(args, now, time.monotonic() + LOOK_S)
    past, alike, unseen = F.kin(m, own.get("name", ""), now)
    place = B.place_of(folder, B.id_of(m))
    sources, rooms, missed, reach = MS.gather(folder, place, m, past, own.get("name", ""))
    b = B.Bundle(B.id_of(m), m, own, [], [], rooms, now, str(reach.since), reach.said())
    seated(b, met_people([m, *past, *alike], own) | senders(sources))
    b.clash, b.lost = B.clashes(m, day), [x for x in (lost, unseen, *missed) if x]
    before, old = B.before(folder, past), B.load(folder, b.id)
    b.sources = B.carried(old.sources if old else [], [*B.event_sources(m, past, alike, day, b.call), *([before] if before else []), *sources])
    b.mailbox, _ = MS.tried("메일함의 주소를 못 봤습니다", lambda: str(mail_answer(["session"]).get("mailbox") or ""), "")     # 메일을 여는 링크를 짓는 값일 뿐이다 — 못 받으면 근거가 이름만으로 선다
    drop_eyes(place)
    path = B.save(folder, b)
    cli.say([f"챙겼다 — {m.title} · {B.day_said(m)} · 메일 {sum(1 for s in sources if s.kind == MS.MAIL and s.text)}통의 글 · {b.span}",
             f"다음: `{path.as_posix()}` 를 읽고, 지은 한 장은 `{(place / B.DRAFT).as_posix()}` 에 쓴다. 더 펼 것은 `more {b.id} <번호 …>`, 다 썼으면 `page {b.id}`"])
    return 0


def drop_eyes(place: pathlib.Path) -> None:
    """두 눈이 앞서 적은 글을 걷는다 — 이번 것으로 읽지 않게."""
    for name in EYES:
        (place / name).unlink(missing_ok=True)


def met_people(meetings: list[F.Meeting], own: dict) -> dict[str, str]:
    """모이는 분들과 사용자의 주소 → 이름."""
    return {p["email"].casefold(): p["name"] for m in meetings for p in m.people if p.get("email")} | ({own["email"].casefold(): own["name"]} if own.get("email") else {})


def senders(sources: list[MS.Source]) -> dict[str, str]:
    """글까지 읽은 메일을 보낸 분들의 주소 → 이름 — 부르신 분은 예약에 주소가 안 와 여기서 선다."""
    return {s.address: s.who for s in sources if s.address and s.who}


def seated(b: B.Bundle, people: dict[str, str]) -> None:
    """그분들(주소 → 이름)의 직책과 부서를 주소록에서 한 번에 찾아 묶음에 더한다 — 짓는 쪽이 누구인지를 짐작하지 않게. 못 찾은 분은 이름만으로 선다."""
    asked = {a: name for a, name in people.items() if name not in b.called}
    with contextlib.suppress(cli.Stop):
        got = identities(list(asked)) if asked else {}
        for a, name in asked.items():                # 모이는 분이 앞선다 — 이름이 같은 다른 분의 직책이 덮지 않는다
            if (one := got.get(a)) and name not in b.called:
                b.called[name], b.depts[name] = f"{name} {title_of(one)}".strip(), str(one.get("dept") or "")


# ── 더 펴기 ──────────────────────────────────────────────────────────────────

def more(folder: pathlib.Path, key: str, keys: list[str]) -> int:
    """번호로 짚은 자료를 편다 — 제목만 본 메일은 글과 첨부까지, 미뤄 둔 문서는 연다. 편 글을 바로 말한다. 여는 데 오래 걸리는 문서가 있어 묶음은 다 연 것을 적을 때만 쥐고, 같은 자료를 함께 펴는 손끼리는
    한쪽이 연 것을 나눠 본다."""
    place = B.place_of(folder, key)
    b = loaded(folder, key)
    if gone := [k for k in keys if b.of(k) is None]:
        raise cli.Stop(f"자료에 없는 번호다 — {' · '.join(gone)}", 2)
    seen: list[MS.Source] = []
    for k in dict.fromkeys(keys):
        with held(place / WORKERS / f"{k}.lock"):
            b = loaded(folder, key)
            opened = bool(b.of(k).text)
            new = spread(folder, place, b, b.of(k))
            if not opened:
                with bundle(folder, key) as now:
                    new = now.take(new)
                    B.save(folder, now)
        seen += new
    b = known_people(folder, key, senders(seen))
    for s in seen:
        cli.say([f"### {s.id} · {s.head or s.label}{s.came()}", *b.about(s), "", B.body(s.text, B.FILE_MOST, B.whole_at(place, s.id)) or f"못 폈다 — {s.lost}", ""])
    return 0


def known_people(folder: pathlib.Path, key: str, people: dict[str, str]) -> B.Bundle:
    """그 메일들을 보낸 분들의 직책까지 든 묶음 — 새로 찾은 것이 있을 때만 적는다."""
    b = loaded(folder, key)
    before = len(b.called)
    seated(b, people)
    if len(b.called) > before:
        with bundle(folder, key) as now:
            now.called, now.depts = {**now.called, **b.called}, {**now.depts, **b.depts}
            B.save(folder, now)
    return b


def find(folder: pathlib.Path, key: str, words: list[str], until: str) -> int:
    """말마다 메일과 문서함에서 찾아 번호를 달고 줄로 말한다 — 이미 든 것은 그 번호로 선다."""
    with ThreadPoolExecutor(MS.AT_ONCE) as pool:
        got = list(pool.map(lambda w: MS.found_by(w, until), words))
    said = []
    with bundle(folder, key) as b:
        for word, (found, lost) in zip(words, got, strict=True):
            fits = fitting(b, found)
            back, left = next_until(b, found, fits), len(found) - len(fits)
            kept = b.add(fits)
            said += [f"## 「{word}」 — {len(kept)}건" + (f"(메일 · 문서 {left}건은 안 실었다)" if left else "") + (f" — 말을 좁히거나, 더 묵은 메일이면 --until {back}" if back and (left or lost) else ""),
                     *map(found_line, kept), *(f"- 못 본 것: {x} — 더 볼 것이면 다시 부르고, 끝내 못 보면 「{GONE}」에 적는다" for x in lost), ""]
        B.save(folder, b)
    cli.say([*said, f"다음: 드는 것만 `more {key} <번호 …>` 로 편다 — 편 것만 근거로 댄다"])
    return 0


def fitting(b: B.Bundle, found: list[MS.Source]) -> list[MS.Source]:
    """찾은 것 가운데 자료에 댈 것 — 이미 든 것은 다, 새것은 메일과 문서가 저마다 `WORD_MOST` 까지다. 흔한 말의 메일이 문서를 밀어내지 않는다."""
    known = {s.key for s in b.sources}
    new = [s for s in found if s.key not in known]
    return [s for s in found if s.key in known] + [x for head in (MS.MAIL, MS.SHELVED) for x in [s for s in new if s.kind == head][:MS.WORD_MOST]]


def next_until(b: B.Bundle, found: list[MS.Source], fits: list[MS.Source]) -> str:
    """더 거슬러 찾을 때 `--until` 에 줄 날 — 새로 대는 메일을 다 못 실었으면 실은 것 가운데, 아니면 찾은 것 가운데 가장 묵은 것의 날이다. 메일이 없으면 빈 글."""
    known = {s.key for s in b.sources}
    new = [s.day for s in fits if s.day and s.key not in known]
    return min((new if len(fits) < len(found) else []) or [s.day for s in found if s.day], default="")


def found_line(s: MS.Source) -> str:
    """찾은 자료 하나의 줄 — 메일은 제목, 문서함 문서는 올린 분과 날을 댄다."""
    said = {MS.FILE: "", MS.MAIL: f" · {s.head.split(' — ')[0]}"}.get(s.kind, f" · {s.head.split(' — ')[-1]}")
    return f"- {s.id} · {s.label}{said}{' — 글까지 있다' if s.text else ''}"


def web(folder: pathlib.Path, key: str, urls: list[str], names: list[str]) -> int:
    """회사 밖의 공개된 쪽들을 함께 열어 번호를 달고 그 글을 말한다 — 하나도 못 열었으면 멈춘다. `names` 는 주소의 차례대로 댄 이름이다."""
    if len(names) > len(urls) or any("://" in n for n in names):
        raise cli.Stop("주소를 다 적은 뒤 `--name` 하나에 이름들을 주소의 차례대로 적는다", 2)
    with ThreadPoolExecutor(MS.AT_ONCE) as pool:
        got = list(pool.map(web_page, urls))
    pages = [(url, name, *page) for (page, _), url, name in zip(got, urls, [*names, *[""] * len(urls)], strict=False) if page]
    with bundle(folder, key) as b:
        kept = [b.add([MS.Source(MS.WEB, name or title or host_of(url), text, key=url, link=url, head=f"{title or host_of(url)} — 회사 밖의 쪽, {b.made[:10]} 에 봤다")])[0] for url, name, title, text in pages]
        B.save(folder, b)
    for s in kept:
        cli.say([f"### {s.id} · {s.label} — {host_of(s.link)}", "", B.body(s.text, B.FILE_MOST, B.whole_at(B.place_of(folder, key), s.id)), ""])
    shut = [f"- 못 연 것: {url} — {why}" for url, (_, why) in zip(urls, got, strict=True) if why]
    if not kept:
        raise cli.Stop("\n".join(shut))
    cli.say(shut)
    return 0


def web_page(url: str) -> tuple[tuple[str, str] | None, str]:
    """그 쪽의 ((제목, 글), 못 연 까닭) — 하나가 안 열려도 나머지는 선다."""
    try:
        return MW.opened(url), ""
    except cli.Stop as stop:
        return None, stop.line


def host_of(url: str) -> str:
    """주소의 자리 이름."""
    return MW.urlsplit(url).hostname or ""


def loaded(folder: pathlib.Path, key: str) -> B.Bundle:
    """그 이름의 묶음 — 없으면 멈춘다."""
    if (b := B.load(folder, key)) is None:
        raise cli.Stop(f"그런 묶음이 없다 — {key}", 2)
    return b


def turn_of(folder: pathlib.Path) -> pathlib.Path:
    """묶음을 고치는 차례의 잠금 — 함께 도는 손이 서로의 것을 덮지 않는다."""
    return folder / B.SHELF / "keep.lock"


@contextlib.contextmanager
def bundle(folder: pathlib.Path, key: str) -> Iterator[B.Bundle]:
    """차례를 쥐고 읽은 지금의 묶음."""
    with held(turn_of(folder)):
        yield loaded(folder, key)


def fetch(folder: pathlib.Path, place: pathlib.Path, b: B.Bundle, s: MS.Source) -> None:
    """아직 안 받은 첨부 하나 — 그것이 붙어 온 메일의 첨부를 다 받아 제 번호에 채운다. 메일을 못 읽었으면 까닭이 남고, 다시 부르면 다시 받는다."""
    got = MS.letters([b.of(s.of).key])[0]
    if isinstance(got, str):
        s.lost = got
    else:
        b.attach(s.of, MS.attachments(folder, place, [(b.of(s.of), got)]))


def spread(folder: pathlib.Path, place: pathlib.Path, b: B.Bundle, s: MS.Source) -> list[MS.Source]:
    """자료 하나를 편다 — 제목만 본 메일이면 글과 거기 붙은 첨부까지 함께 낸다."""
    if s.kind == MS.MAIL and not s.text:
        return read_mail(folder, place, b, s)
    if s.kind == MS.FILE and not (s.text or s.key or s.path):     # 이름만 대어 뒀거나 받다 못 받은 첨부
        fetch(folder, place, b, s)
    if s.shut():
        MS.open_slow(place, s)
    return [s]


def read_mail(folder: pathlib.Path, place: pathlib.Path, b: B.Bundle, s: MS.Source) -> list[MS.Source]:
    """제목만 본 메일의 글을 제 번호에 채우고 첨부를 받는다 — (그 메일, 첨부들). 못 읽었으면 까닭이 남는다."""
    got = MS.letters([s.key])[0]
    if isinstance(got, str):
        s.lost = got
        return [s]
    row = MS.Row(s.key, got.at[:10], s.who or name_of(got.sender), got.title, not got.sender, False, bool(got.files))
    vars(s).update({**vars(MS.mail_source(s.id, got, row, MS.aim_of(b.meeting, b.me.get("name", "")))), "early": s.early})
    return [s, *b.attach(s.id, MS.attachments(folder, place, [(s, got)]))]


# ── 한 장으로 ─────────────────────────────────────────────────────────────────

def made_place(b: B.Bundle, place: pathlib.Path) -> pathlib.Path:
    """읽으실 한 장의 자리 — 작업 폴더의 「맡기신 일」(보고 창이 거기 것만 연다). 작업 폴더가 없으면 묶음 곁이다."""
    work, _ = asks.work_folder()
    folder = work / MADE_DIR if work else place
    folder.mkdir(parents=True, exist_ok=True)
    m = b.meeting
    return folder / f"{int(m.start[5:7])}월 {int(m.start[8:10])}일 {m.start[11:13]}시{m.start[14:]} {UNSAFE.sub(' ', m.title).strip()[:60]}{MEETING_TAIL}.html"


def finish(folder: pathlib.Path, b: B.Bundle, draft: pathlib.Path | None, show: bool) -> int:
    """지은 글을 자료에 맞대고, 고칠 것이 없으면 읽으실 한 장으로 만든다."""
    place = B.place_of(folder, b.id)
    src = draft or place / B.DRAFT
    if not src.is_file():
        raise cli.Stop(f"지은 글이 없다 — {src.as_posix()} 에 쓴 뒤 다시 부른다")
    text = src.read_text(encoding="utf-8-sig")
    p = read(text)
    size, against, wrong = sized(p), to_compare(b, place, text, p), gaps(b, p)
    if wrong:
        cli.say([*(f"고칠 것: {x}" for x in wrong), "고쳐 쓰고 이 명령을 다시 돌린다 — 아직 한 장이 안 섰다", *([size] if size not in wrong else []), against])
        return 1
    S.replace(place / B.DRAFT, text.encode("utf-8"))
    linked(folder, b, p.refs())
    out = made_place(b, place)
    S.replace(out, page(b, p).encode("utf-8"))
    cli.say([f"한마디: {p.title.text}", *(f"{TRAP}: {x.head.text}" for x in p.parts[TRAP][:1] if not x.none()), *([shown(out)] if show else []), f"한 장: {out.as_posix()}", size, against])
    return 0


def to_compare(b: B.Bundle, place: pathlib.Path, draft: str, p: Page) -> str:
    """지은 글과 거기 댄 자료를 처음 보는 눈이 읽을 한 글로 적고 그 자리를 말한다. 번호로만 뺀 자료의 글은 안 싣는다."""
    notes = [(place / x).read_text(encoding="utf-8-sig", errors="replace") for x in EYES if (place / x).is_file()]
    refs = {*p.refs(), *(r for x in notes for r in line_of(x).refs)} - p.hidden()
    S.replace(place / B.AGAINST, B.against(b, place, draft, refs, notes).encode("utf-8"))
    return f"맞댈 글: {(place / B.AGAINST).as_posix()}"


def linked(folder: pathlib.Path, b: B.Bundle, refs: list[str]) -> None:
    """근거로 댄 문서함 문서의 보기 링크 — 못 지으면 이름만 선다. 받은 것은 묶음에 남겨 다시 지을 때 또 안 묻는다."""
    def link_of(key: str) -> str:
        with contextlib.suppress(ValueError, AttributeError, cli.Stop):
            code, out = hand(ECM, ["link", key, "--json"], LINK_S)     # 사람에게 하는 말 뒤의 끝 줄이 JSON 이다
            return "" if code else str(json.loads(cli.end_line(out)).get("link") or "")
        return ""
    asked = [s for s in b.sources if s.id in refs and s.kind == MS.SHELVED and not s.link]
    if not asked:
        return
    with ThreadPoolExecutor(len(asked)) as pool:
        for s, link in zip(asked, pool.map(link_of, [s.key for s in asked]), strict=True):
            s.link = link
    with bundle(folder, b.id) as now:
        for s in asked:
            now.of(s.id).link = s.link
        B.save(folder, now)


def shown(out: pathlib.Path) -> str:
    """지은 한 장을 띄운다 — 메일 링크가 열리는 로그인된 Edge 가 먼저다."""
    uri = out.resolve().as_uri()
    return "화면에 띄웠다" if edge.open_tab(uri) is not None or webbrowser.open(uri) else "화면에는 못 띄웠다 — 아래 자리를 열어 보시라고 말씀드린다"


# ── 입구 ────────────────────────────────────────────────────────────────────

def day_of(raw: str) -> dt.date:
    """「오늘」 · 「내일」 · YYYY-MM-DD → 날."""
    if raw in DAYS:
        return T.seoul_now().date() + dt.timedelta(days=DAYS[raw])
    try:
        return dt.date.fromisoformat(raw)
    except ValueError:
        raise argparse.ArgumentTypeError(f"날이 아니다: {raw} — 오늘 · 내일 · YYYY-MM-DD") from None


def time_of(raw: str) -> str:
    """HH:MM — 「3시」 는 부르는 쪽이 오전 · 오후를 갈라 준다."""
    if not re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", raw):
        raise argparse.ArgumentTypeError(f"시각이 아니다: {raw} — HH:MM(24시간)")
    return raw.zfill(5)


def parser() -> argparse.ArgumentParser:
    """명령의 꼴."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--dir", action=cli.Once, metavar="폴더", help="사용자 폴더")
    ap.add_argument(NOW, action="store_true", help=argparse.SUPPRESS)   # 떼어 띄운 일꾼 — `waited` 가 붙인다
    sub = ap.add_subparsers(dest="verb", required=True)
    k = sub.add_parser("keep", help="회의를 찾아 자료를 묶는다 — 아무것도 안 짚으면 오늘 남은 첫 회의", allow_abbrev=False)
    k.add_argument("words", nargs="*", help="회의 이름이나 그 낱말")
    k.add_argument("--day", type=day_of, default="오늘", help="오늘 · 내일 · YYYY-MM-DD")
    k.add_argument("--at", type=time_of, metavar="HH:MM", help="시작 시각 HH:MM(24시간)")
    k.add_argument("--unlisted", action="store_true", help="회사 일정에 없는 회의 — 이름과 때로 자료를 묶는다")
    r = sub.add_parser("more", help="번호로 짚은 메일 · 문서를 편다", allow_abbrev=False)
    r.add_argument("mat", help="묶음 이름")
    r.add_argument("keys", nargs="+", help="자료의 번호 — M15 F2 D1")
    f = sub.add_parser("find", help="다른 말로 메일 · 문서함에서 더 찾아 번호를 단다", allow_abbrev=False)
    f.add_argument("mat", help="묶음 이름")
    f.add_argument("words", nargs="+", help="찾을 말 — 말마다 따로 찾는다")
    f.add_argument("--until", type=day_of, metavar="YYYY-MM-DD", help="메일을 이 날까지로 끊는다")
    w = sub.add_parser("web", help="회사 밖의 공개된 쪽들을 함께 열어 번호를 단다", allow_abbrev=False)
    w.add_argument("mat", help="묶음 이름")
    w.add_argument("urls", nargs="+", help="쪽의 주소")
    w.add_argument("--name", nargs="+", action="extend", default=[], help="화면에 부를 이름, 주소의 차례대로 — 「기관 — 글 이름」")
    p = sub.add_parser("page", help="지은 글을 자료에 맞대고 읽으실 한 장으로 만든다", allow_abbrev=False)
    p.add_argument("mat", help="묶음 이름")
    p.add_argument("--draft", type=pathlib.Path, help="지은 글(.md) — 없으면 묶음의 자리")
    p.add_argument("--open", action="store_true", help="다 되면 화면에 띄운다")
    k.set_defaults(run=keep)
    r.set_defaults(run=lambda folder, args: more(folder, args.mat, args.keys))
    f.set_defaults(run=lambda folder, args: find(folder, args.mat, args.words, str(args.until or "")))
    w.set_defaults(run=lambda folder, args: web(folder, args.mat, args.urls, args.name))
    for one in (k, r, f, w):
        one.add_argument(NOW, action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return ap


def run(folder: pathlib.Path, args, given: list[str]) -> int:
    """명령 하나 — `page` 는 바로 짓고, 회사에 닿는 것은 떼어 띄워 기다린다. 묶음을 처음 챙기는 일은 한 번에 하나, 묶음에 더하는 일은 명령마다 제 일꾼이 돈다 — 두 눈과 짓는 쪽이 함께 찾는다."""
    if args.verb == "keep":
        lock = turn_of(folder)
    else:
        b = loaded(folder, args.mat)
        if args.verb == "page":
            return finish(folder, b, args.draft, args.open)
        lock = B.place_of(folder, b.id) / WORKERS / f"{mark(given)}.lock"
    if not args.now:
        return waited(lock, pathlib.Path(__file__).resolve(), given)
    with held(lock):
        return args.run(folder, args)


def main(argv: list[str] | None = None) -> int:
    """명령 입구."""
    utf8_out()
    given = sys.argv[1:] if argv is None else argv
    args = parser().parse_args(given)
    try:
        return run(pathlib.Path(args.dir) if args.dir else home(), args, [x for x in given if x != NOW])
    except cli.Stop as stop:
        cli.say([stop.line, *(["다음: 사내 로그인이 끊겼다 — 스킬 ep-login 으로 로그인을 살린 뒤 같은 명령을 다시 부른다"] if stop.code == EXIT_SESSION else [])])
        return stop.code


if __name__ == "__main__":
    raise SystemExit(main())
