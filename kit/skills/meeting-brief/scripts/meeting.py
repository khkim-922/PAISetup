"""회의 한 장을 짓는 명령 — 어느 회의인지 못 정하면 고르실 것을 대고, 자료를 묶고, 다른 말로 더 찾고, 회사 밖의 쪽을 열고, 번호로 짚은 메일 · 문서를 펴고, 지은 글에 고칠 것이 없으면 한 장으로 앉힐 글을 내주고, 앉힌 한 장을 저장해 띄운다. 여기는 그 차례와 할 말만 들고, 저마다의
일은 곁의 `meeting_*` 가 하나씩 든다(지도는 곁의 `README.md`). 메일 · 일정은 읽기만 하고 아무에게도 안 보낸다.

    meeting.py [--dir 폴더] keep [회의 이름의 낱말 …] [--day YYYY-MM-DD] [--at HH:MM] [--unlisted]
    meeting.py [--dir 폴더] find <묶음> [<말> …] [--from 이름|주소] [--since YYYY-MM-DD] [--until YYYY-MM-DD]
    meeting.py [--dir 폴더] web <묶음> <주소 …> [--name 부를 이름 …]
    meeting.py [--dir 폴더] more <묶음> <번호> [<번호> …]
    meeting.py [--dir 폴더] page <묶음> [--draft 글.md] [--laid 앉힌.pdf | --ours] [--open]

`--dir` 은 사용자 폴더다 — 없으면 이 PC 의 그 자리라 일일 보고를 안 쓰시는 분도 그대로 된다. 종료 값 — 0 · 1 못 했다(회의가 하나로 안 섰다 · 고칠 것이 남았다) · 2 인자 · 3 사내 세션이 없다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
BRIEF = HERE.parents[1] / "daily-brief"          # 메일 · 첨부 · 일정을 읽는 법과 한 장의 겉을 내주는 스킬 — 싣는 이름은 그 `scripts/handout.py` 가 든다
sys.path[:0] = [str(BRIEF / "scripts"), str(BRIEF / "unattended"), str(HERE)]   # 이 차례다 — 두 폴더에 같은 이름의 파일이 있고 `scripts` 의 것을 싣는다
import asks
import cli
import clock as T
import meeting_bundle as B
import meeting_find as F
import meeting_people as P
import meeting_sheet as ST
import meeting_shelf as SH
import meeting_sources as MS
import meeting_web as MW
import store as S
from brief_const import MADE_DIR, MEETING_TAIL
from company import addresses, mail_answer, me
from meeting_draft import GONE, TRAP, Page, line_of, read
from meeting_gaps import gaps, sized
from meeting_page import KIND, page, to_lay
from meeting_spread import spread
from secretary_base import home
from show_page import FORMS
from show_page import keep as put_down
from show_page import show as put_up
from waited import NOW, held, mark, waited

DAYS = {"오늘": 0, "내일": 1, "모레": 2}  # 날을 부르는 말이 오늘에서 며칠 뒤인가
LOOK_S = 60.0                                   # 그날 일정을 이어 읽는 한도
GUIDES = HERE.parent / "assets"                  # 눈들이 읽는 글
SAID_MOST = 9000                                 # `more` 가 바로 말하는 글자 — 대화 도구는 긴 출력의 앞만 싣는다. 넘치는 자료는 묶음의 글에서 읽는다
EYES = {"전제.md": "premise.md", "곁.md": "beside.md"}   # 찾는 두 눈이 적는 자리와 저마다 읽는 글
ONE_PAGE = HERE.parents[1] / "atelier-report" / "assets" / "one-page.md"   # 다 쓴 글을 한 장으로 앉히는 차례
MATCH = "match.md"                               # 지은 글을 맞대는 눈이 읽는 글
WORKERS = "일꾼"                                 # 묶음 안에서 떼어 띄운 손들의 잠금과 끝말이 서는 폴더
UNSAFE = re.compile(r'[<>:"/\\|?*#%\s]+')          # 파일 이름과 창의 링크에 못 드는 글자


# ── 챙기기 ──────────────────────────────────────────────────────────────────

def candidates(rows: list[F.Meeting], day: dt.date) -> list[str]:
    """회의가 하나로 안 섰을 때 여쭐 줄들 — 그날(`day`)이 아닌 것은 날까지, 다시 부를 인자와 함께 댄다."""
    when = lambda m: F.span(m) if m.start[:10] == str(day) else f"{F.day_said(m)}(--day {m.start[:10]} --at {m.start[11:]})"  # noqa: E731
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
        said = f"{args.day} 에는 말씀하신 회의가 안 보인다 — 맨 위가 그 뒤로 가장 가까운 것이다. 그 회의인지 여쭙고, 맞으시면 곁의 인자로 다시 부른다:" if later else "어느 회의인지 하나로 안 섰다 — 말씀하신 것이 아래의 하나로 갈리면 그 시각을 --at 으로 주어 다시 부르고, 둘 넘게 맞으면 짐작하지 말고 여쭙는다(그날의 일정이 아니면 날을 바꿔 다시 부른다):"
        raise cli.Stop("\n".join([said, *candidates(rows, args.day), *([lost] if lost else [])]))
    return one, rows, lost


def keep(folder: pathlib.Path, args) -> int:
    """회의를 찾아 자료를 묶고 읽을 자리를 말한다."""
    own, now = me(), f"{T.seoul_now():%Y-%m-%d %H:%M}"
    m, day, lost = pointed(args, now, time.monotonic() + LOOK_S)
    past, alike, unseen = F.kin(m, own.get("name", ""), now)
    place = SH.place_of(folder, SH.id_of(m))
    since = dt.date.fromisoformat(past[0].start[:10]) if past else dt.date.fromisoformat(m.start[:10]) - F.LOOK_BACK
    sources, rooms, missed, seen = MS.gather(m, since)
    b = B.Bundle(SH.id_of(m), m, own, [], [], rooms, now, seen)
    b.clash, b.lost = MS.clashes(m, day), [x for x in (lost, unseen, *missed) if x]
    before, old = SH.before(folder, past), SH.load(folder, b.id)
    kept = old.sources if old else []
    P.seated(b, P.senders([*kept, *sources]) | P.met_people([m, *past, *alike], own))      # 메일에는 이름 대신 주소만 적힌 분이 있어, 일정에 적힌 이름이 앞선다
    b.sources = B.carried(kept, [*MS.event_sources(m, past, alike, day, b.call), *([before] if before else []), *SH.minuted(folder, past), *sources])
    b.mailbox, _ = MS.tried("메일함의 주소를 못 봤습니다", lambda: str(mail_answer(["session"]).get("mailbox") or ""), "")     # 메일을 여는 링크를 짓는 값일 뿐이다 — 못 받으면 근거가 이름만으로 선다
    drop_eyes(place)
    path = SH.save(folder, b)
    cli.say([f"챙겼다 — {m.title} · {F.day_said(m)} · 제목에 회의 이름이 든 메일 {sum(1 for s in sources if s.kind == MS.MAIL)}통",
             f"다음: `{path.as_posix()}` 를 통째로 읽고, 이 회의에 드는 메일을 골라 `more {b.id} <번호 …>` 로 한 번에 편다. 제목에 이름이 없는 것은 `find {b.id} <말 …> [--from 이름] [--since 날] [--until 날]`(말마다 따로 찾는다 — 빈칸이 든 말은 따옴표로 묶는다)로 더 찾는다. 편 글은 그 자료에 선다",
             *(f"눈에게 줄 것(메일을 편 뒤에 세운다): `{(GUIDES / guide).as_posix()}` 를 읽고 그대로 한다 · 묶음 {b.id} · 자료 `{path.as_posix()}` · 적을 자리 `{(place / name).as_posix()}`" for name, guide in EYES.items()),
             f"다 지은 글은 `{(place / SH.DRAFT).as_posix()}` 에 쓰고 `page {b.id}`"])
    return 0


def drop_eyes(place: pathlib.Path) -> None:
    """두 눈이 앞서 적은 글을 걷는다 — 이번 것으로 읽지 않게."""
    for name in EYES:
        (place / name).unlink(missing_ok=True)


# ── 더 펴기 ──────────────────────────────────────────────────────────────────

def more(folder: pathlib.Path, key: str, keys: list[str]) -> int:
    """번호로 짚은 자료를 편다 — 제목만 본 메일은 글과 첨부까지, 미뤄 둔 문서는 연다. 편 글을 바로 말한다. 여는 데 오래 걸리는 문서가 있어 묶음은 다 연 것을 적을 때만 쥐고, 같은 자료를 함께 펴는 손끼리는
    한쪽이 연 것을 나눠 본다."""
    place = SH.place_of(folder, key)
    b = SH.loaded(folder, key)
    if gone := [k for k in keys if b.of(k) is None]:
        raise cli.Stop(f"자료에 없는 번호다 — {' · '.join(gone)}", 2)

    def one(k: str) -> list[MS.Source]:
        with held(place / WORKERS / f"{k}.lock"):
            b = SH.loaded(folder, key)
            if b.of(k).text:
                return [b.of(k)]
            new = spread(folder, place, b, b.of(k))
            with SH.changing(folder, key) as now:
                return now.take(new)
    with ThreadPoolExecutor(MS.AT_ONCE) as pool:
        seen = [s for new in pool.map(one, dict.fromkeys(keys)) for s in new]
    b, room, left = known_people(folder, key, P.senders(seen)), SAID_MOST, []
    for s in seen:
        said = "\n".join([f"### {s.id} · {s.head or s.label}{s.came()}", *b.about(s), "", ST.body(s.text, ST.FILE_MOST, ST.whole_at(place, s.id)) or f"못 폈다 — {s.lost}", ""])
        if len(said) > room and room < SAID_MOST:
            left.append(s.id)
            continue
        room -= len(said)
        cli.say([said])
    cli.say([f"다음: {' · '.join(left)} 도 폈다 — 길어서 여기 안 실었다. `{(place / SH.SHEET).as_posix()}` 에서 읽는다"] if left else [])
    return 0


def known_people(folder: pathlib.Path, key: str, people: dict[str, str]) -> B.Bundle:
    """그 메일들을 보낸 분들의 직책까지 든 묶음 — 새로 찾은 것이 있을 때만 적는다."""
    b = SH.loaded(folder, key)
    before = len(b.called)
    P.seated(b, people)
    if len(b.called) > before:
        with SH.changing(folder, key) as now:
            now.called, now.depts = {**now.called, **b.called}, {**now.depts, **b.depts}
    return b


def find(folder: pathlib.Path, key: str, words: list[str], who: str, since: str, until: str) -> int:
    """말마다 메일과 문서함에서(말 없이 `who` 만 주면 그분의 메일에서) 찾아 번호를 달고 줄로 말한다 — 이미 든 것은 그 번호로 선다."""
    if not (words or who):
        raise cli.Stop("찾을 말이나 --from 을 준다", 2)
    words = words or [""]
    ways = who if not who or "@" in who else "|".join([who, *addresses({(who, "")}).values()])     # 메일의 사람 칸에는 주소만 든 것도 있다
    with ThreadPoolExecutor(MS.AT_ONCE) as pool:
        got = list(pool.map(lambda w: MS.found_by(w, ways, since, until), words))
    said = []
    with SH.changing(folder, key) as b:
        for word, (found, lost, where) in zip(words, got, strict=True):
            known = {s.key for s in b.sources}
            fits = MS.fitting(known, found)
            back, left = MS.next_until(known, found, fits), len(found) - len(fits)
            kept = b.add(fits)
            said += [f"## 「{word or who}」 — {len(kept)}건" + (f"(메일 · 문서 {left}건은 안 실었다)" if left else "") + (f" · 문서는 {where}에서 찾았다" if where else "") + (f" — 말을 좁히거나, 더 묵은 메일이면 --until {back}" if back and (left or lost) else ""),
                     *map(found_line, kept), *(f"- 못 본 것: {x} — 더 볼 것이면 말을 좁혀 다시 부르고, 끝내 못 보면 「{GONE}」에 적는다" for x in lost), ""]
    cli.say([*said, *(["- 이분께 보내신 메일은 제목과 맨 앞의 받는 분으로만 찾았다 — 더 있을 것 같으면 --from 을 빼고 말로 찾는다", ""] if who else []), f"다음: 드는 것만 `more {key} <번호 …>` 로 편다 — 편 것만 근거로 댄다"])
    return 0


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
    with SH.changing(folder, key) as b:
        kept = [b.add([MS.Source(MS.WEB, name or title or host_of(url), text, key=url, link=url, head=f"{title or host_of(url)} — 회사 밖의 쪽, {b.made[:10]} 에 봤다")])[0] for url, name, title, text in pages]
    for s in kept:
        cli.say([f"### {s.id} · {s.label} — {host_of(s.link)}", "", ST.body(s.text, ST.FILE_MOST, ST.whole_at(SH.place_of(folder, key), s.id)), ""])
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


# ── 한 장으로 ─────────────────────────────────────────────────────────────────

def made_place(b: B.Bundle, place: pathlib.Path) -> pathlib.Path:
    """읽으실 한 장의 자리 — 작업 폴더의 「맡기신 일」(보고 창이 거기 것만 연다). 작업 폴더가 없으면 묶음 곁이다."""
    work, _ = asks.work_folder()
    folder = work / MADE_DIR if work else place
    folder.mkdir(parents=True, exist_ok=True)
    m = b.meeting
    return folder / f"{int(m.start[5:7])}월 {int(m.start[8:10])}일 {m.start[11:13]}시{m.start[14:]} {UNSAFE.sub(' ', m.title).strip()[:60]}{MEETING_TAIL}.html"


def finish(folder: pathlib.Path, b: B.Bundle, args) -> int:
    """지은 글을 자료에 맞대고, 고칠 것이 없으면 아뜰리에가 앉힐 글을 내준다. 앉힌 판(`--laid`)이나 우리 양식(`--ours`)이면 읽으실 한 장으로 둔다."""
    place, draft, laid = SH.place_of(folder, b.id), args.draft, args.laid
    if laid is not None and not (laid.is_file() and laid.suffix == FORMS[1]):
        raise cli.Stop(f"앉힌 PDF 가 없다 — {laid.as_posix()}", 2)
    src = draft or place / SH.DRAFT
    if not src.is_file():
        raise cli.Stop(f"지은 글이 없다 — {src.as_posix()} 에 쓴 뒤 다시 부른다")
    text = src.read_text(encoding="utf-8-sig")
    p = read(text)
    size, against, wrong = sized(p), to_compare(b, place, text, p), gaps(b, p)
    if wrong:
        cli.say([*(f"고칠 것: {x}" for x in wrong), "고쳐 쓰고 이 명령을 다시 돌린다 — 아직 한 장이 안 섰다", *([size] if size not in wrong else []), against])
        return 1
    S.replace(place / SH.DRAFT, text.encode("utf-8"))
    if laid is None and not args.ours:
        lay = to_lay(b, p, text)
        S.replace(place / SH.TO_LAY, lay.encode("utf-8"))
        cli.say([size, against, f"앉힐 글: {(place / SH.TO_LAY).as_posix()} — 빈칸 빼고 {len(''.join(lay.split()))}자",
                 f"다음: 맞대는 눈까지 지났으면 `{ONE_PAGE.as_posix()}` 를 읽고 그대로 한 장으로 앉힌다"])
        return 0
    if args.ours:
        linked(folder, b, p.refs())
    out = put_down(made_place(b, place), *((page(b, p).encode("utf-8"), FORMS[0]) if args.ours else (laid.read_bytes(), laid.suffix)))
    cli.say([f"한마디: {p.title.text}", *(f"{TRAP}: {x.head.text}" for x in p.parts[TRAP][:1] if not x.none()), put_up(out) if args.open else f"{KIND}: {out.as_posix()}"])
    return 0


def to_compare(b: B.Bundle, place: pathlib.Path, draft: str, p: Page) -> str:
    """지은 글과 거기 댄 자료를 처음 보는 눈이 읽을 한 글로 적고 그 자리를 말한다. 번호로만 뺀 자료의 글은 안 싣는다."""
    notes = [(place / x).read_text(encoding="utf-8-sig", errors="replace") for x in EYES if (place / x).is_file()]
    refs = {*p.refs(), *(r for x in notes for r in line_of(x).refs)} - p.hidden()
    S.replace(place / SH.AGAINST, ST.against(b, place, draft, refs, notes).encode("utf-8"))
    return f"맞대는 눈에게 줄 것(아직 안 세웠을 때만): `{(GUIDES / MATCH).as_posix()}` 를 읽고 그대로 한다 · 맞댈 글 `{(place / SH.AGAINST).as_posix()}`"


def linked(folder: pathlib.Path, b: B.Bundle, refs: list[str]) -> None:
    """근거로 댄 문서함 문서의 보기 링크 — 못 지으면 이름만 선다. 받은 것은 묶음에 남겨 다시 지을 때 또 안 묻는다."""
    if fresh := MS.link_shelved([s for s in b.sources if s.id in refs]):
        with SH.changing(folder, b.id) as now:
            for s in fresh:
                now.of(s.id).link = s.link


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
    f = sub.add_parser("find", help="다른 말이나 보낸 분으로 메일 · 문서함에서 더 찾아 번호를 단다", allow_abbrev=False)
    f.add_argument("mat", help="묶음 이름")
    f.add_argument("words", nargs="*", help="찾을 말 — 말마다 따로 찾는다")
    f.add_argument("--from", dest="who", default="", metavar="이름|주소", help="이분이 보낸 메일과 이분께 보낸 메일에서만 — 말 없이도 된다. 문서함은 안 본다")
    f.add_argument("--since", type=day_of, metavar="YYYY-MM-DD", help="메일을 이 날부터로 끊는다")
    f.add_argument("--until", type=day_of, metavar="YYYY-MM-DD", help="메일을 이 날까지로 끊는다")
    w = sub.add_parser("web", help="회사 밖의 공개된 쪽들을 함께 열어 번호를 단다", allow_abbrev=False)
    w.add_argument("mat", help="묶음 이름")
    w.add_argument("urls", nargs="+", help="쪽의 주소")
    w.add_argument("--name", nargs="+", action="extend", default=[], help="화면에 부를 이름, 주소의 차례대로 — 「기관 — 글 이름」")
    p = sub.add_parser("page", help="지은 글을 자료에 맞대고, 앉힐 글을 내주거나 앉힌 한 장을 둔다", allow_abbrev=False)
    p.add_argument("mat", help="묶음 이름")
    p.add_argument("--draft", type=pathlib.Path, help="지은 글(.md) — 없으면 묶음의 자리")
    form = p.add_mutually_exclusive_group()
    form.add_argument("--laid", type=pathlib.Path, metavar="PDF", help="아뜰리에가 앉힌 판을 회의 한 장으로 둔다")
    form.add_argument("--ours", action="store_true", help="아뜰리에가 못 지었을 때 — 우리 양식으로 그린다")
    p.add_argument("--open", action="store_true", help="둔 한 장을 화면에 띄운다")
    k.set_defaults(run=keep)
    r.set_defaults(run=lambda folder, args: more(folder, args.mat, args.keys))
    f.set_defaults(run=lambda folder, args: find(folder, args.mat, args.words, args.who, str(args.since or ""), str(args.until or "")))
    w.set_defaults(run=lambda folder, args: web(folder, args.mat, args.urls, args.name))
    for one in (k, r, f, w):
        one.add_argument(NOW, action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return ap


def run(folder: pathlib.Path, args, given: list[str]) -> int:
    """명령 하나 — `page` 는 바로 짓고, 회사에 닿는 것은 떼어 띄워 기다린다. 묶음을 처음 챙기는 일은 한 번에 하나, 묶음에 더하는 일은 명령마다 제 일꾼이 돈다 — 두 눈과 짓는 쪽이 함께 찾는다."""
    if args.verb == "keep":
        lock = SH.turn_of(folder)
    else:
        b = SH.loaded(folder, args.mat)
        if args.verb == "page":
            return finish(folder, b, args)
        lock = SH.place_of(folder, b.id) / WORKERS / f"{mark(given)}.lock"
    if not args.now:
        return waited(lock, pathlib.Path(__file__).resolve(), given)
    with held(lock):
        return args.run(folder, args)


def main(argv: list[str] | None = None) -> int:
    """명령 입구."""
    sys.stdout.reconfigure(encoding="utf-8")
    given = sys.argv[1:] if argv is None else argv
    args = parser().parse_args(given)
    try:
        return run(pathlib.Path(args.dir) if args.dir else home(), args, [x for x in given if x != NOW])
    except cli.Stop as stop:
        cli.say([stop.line, *(["다음: 사내 로그인이 끊겼다 — 스킬 ep-login 으로 로그인을 살린 뒤 같은 명령을 다시 부른다"] if stop.code == MS.NO_SESSION else [])])
        return stop.code


if __name__ == "__main__":
    raise SystemExit(main())
