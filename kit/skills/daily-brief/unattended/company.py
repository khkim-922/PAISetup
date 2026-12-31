"""보고가 회사의 메일 · 문서함 · 감긴 문서 · 결재의 휴가 · 내 일정 · 주소록 · 사규 · 다른 분의 일정을 읽을 때 부르는 길 — 저마다 몇 초까지 기다리나, 문서를 못 열었을 때 어떤 까닭(로그인 · 여는 앱이 없음 · 시한)으로 말하나가 여기서 정해진다. 다
읽기만 한다. 손을 못 띄웠거나 세션이 없으면 까닭을 든 `cli.Stop` 이다."""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import pathlib
import re
import subprocess
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass

import cli
import office_text as O
import proc_base as P
from oslock import OsLock
from secretary_base import decode, skills_root

SKILLS = skills_root(pathlib.Path(__file__).resolve())
MAIL = SKILLS / "company-mail" / "scripts" / "mail.py"
ECM = SKILLS / "company-ecm" / "scripts" / "company_ecm.py"
APPROVAL = SKILLS / "company-approval" / "scripts" / "approval.py"
REGULATION = SKILLS / "company-regulation" / "scripts" / "regulation.py"
DIRECTORY = SKILLS / "company-directory" / "scripts" / "directory.py"
IDENTITY = DIRECTORY.with_name("identity.py")
CALENDAR = SKILLS / "company-calendar" / "scripts" / "company_calendar.py"
ROOMS = SKILLS / "company-meeting-room" / "scripts" / "meeting_room.py"
SCAN_READER = SKILLS / "mailbox-scan" / "scripts" / "reader.py"
DRM = SKILLS / "drm-office-read" / "scripts" / "read-drm.ps1"
DRM_VALUES = "handler.json"                    # 감긴 문서 손이 내준 값 — 받는 확장자(`handler`)
# ⚠ 그 파일의 `call` 로 띄우지 않는다 — 사람 · 모델이 칠 머리라 스크립트 실행을 막아 둔 PC 에서 진다. 안에서 띄우는 손은 그 프로세스에서만 푼다
DRM_CALL = ("powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File")
MAIL_S, ECM_S, DRM_S, READ_S, RULES_S = 120, 240, 240, 60, 300   # 회사 손 한 번의 시한(초): 메일 · 문서함 · 감긴 문서 · 일정과 주소록과 결재 · 사규 — 문서함은 회사에서 한 장에 40–50초 든다
LOST_NAMED = 3                                 # 못 읽은 휴가 결재 가운데 제목을 대는 수
NO_TIME = "시간이 모자랐습니다"
NO_BODY = "(본문 없음)"
PAGES_MOST = 20                                # 긴 메일을 나눠 받는 걸음의 한도
NO_LOGIN = "사내 로그인이 없어 문서함에서 못 열었다"   # 로그인이 서면 다시 열 까닭의 머리
EXIT_SESSION = 3  # 사내 세션이 없을 때 회사 손의 종료 값
TURN_LOCK, TURN_S = "daily-brief-office.lock", 300   # 오피스로 여는 차례의 잠금 · 차례를 기다리는 한도(초)
PEOPLE_FILE = "people.json"                    # 주소록 손이 `--out` 폴더에 쓰는 사람 파일
WHO_KEYS = ("name", "dept", "grade")            # 일정 손의 답에 선 분을 주소록의 분에 잇는 칸
NO_JOB = "일반"                                 # 직책을 안 맡은 분의 직책 칸
STANDS = "섰다"                                 # 주소 하나가 한 분으로 선 신원의 상태
NEEDS_APP = re.compile(r"(?P<ext>\.\w+) 파일 하나를 오른쪽 단추로 눌러.*?에서 (?:(?P<name>.+?) 을\(를\)|앱을) 고르고")   # 문서함 손이 기본 앱을 못 정했을 때 대는 길
APP_SAID = ("이 PC 에 {ext} 파일을 여는 앱이 정해져 있지 않아 못 열었습니다 — {ext} 파일 하나를 오른쪽 단추로 눌러 「연결 프로그램 → 다른 앱 선택」에서 {name} 고르고 "
            "「항상 이 앱 사용」을 누르시면 다음 보고부터 엽니다")
MAIL_BODY = "--- 본문 시작"                     # 메일 손이 읽은 메일의 머리와 본문을 가르는 줄의 앞
SENT_TO = re.compile(r"^(?:받는 사람|참조|숨은참조) \d+ 명.*:\n(?P<rows>(?: +\d+\. .*\n)+)(?P<cut> +… )?", re.M)   # 보낸 메일의 받는 칸 하나 — 앞의 분들만 보였으면 `cut`
ONE_PERSON = re.compile(r"^(?!.*\(조직\) · ).+ · \S+@\S+$")   # 받는 이 한 줄이 사람 하나인가 — 조직은 표지가 붙고, 배포그룹처럼 여럿인 것은 주소가 없다
ECM_FILE = re.compile(r"파일에 있다: (?P<path>.+?) — 머리")
SHELF_LINE = re.compile(r"^\s*\d+\.\s+(?P<name>.+?) · 올린 이 (?P<who>.+?) · (?:.*\b고침 (?P<day>\S+).*?)?.*\bid (?P<key>[0-9a-f]{16})\b", re.M)
SHELF_HEAD = re.compile(r"^(?P<where>\S.*?)에서 (?P<count>\d+) 건 — 쪽 ", re.M)
LINK_S = 15                                    # 문서함 문서의 보기 링크 하나를 기다리는 한도(초)


class NoSession(O.CannotRead):
    """사내 세션이 없어 문서를 못 열었다 — 로그인이 서면 그 문서는 열린다."""


@dataclass(frozen=True)
class Letter:
    """메일 한 통 — 번호 · 제목 · 보낸 분(「이름 <주소>」 · 내가 보낸 메일이면 빈 글) · 온 때 · 받으신 칸 · 함께 받은 분들의 이름(못 읽었으면 None) · 첨부의 이름 · 본문 · 내가 보낸 메일이면 받는 분들의 이름과 그분들이 다인가."""
    unid: str
    title: str
    sender: str
    at: str
    role: str
    people: tuple[str, ...] | None
    files: tuple[str, ...]
    text: str
    to: tuple[str, ...] = ()
    all_to: bool = False


def hand(script: pathlib.Path, args: list[str], timeout: float, given: str | None = None) -> tuple[int, str]:
    """형제 파이썬 손 한 번 — (종료 값, 낸 말). `given` 은 표준 입력으로 준다. 없거나 못 띄웠거나 시한을 넘겼으면 (1, 까닭)."""
    if not script.is_file():
        return 1, f"{script.parts[-3]} 스킬이 곁에 없다"
    try:
        done = P.run_python(script, args, timeout, None if given is None else given.encode("utf-8"))
    except subprocess.TimeoutExpired:
        return 1, f"{timeout:.0f}초 안에 안 끝났다"
    except OSError as exc:
        return 1, f"못 띄웠다({type(exc).__name__})"
    return done.returncode, decode(done.stdout) or decode(done.stderr)


# ── 메일 ───────────────────────────────────────────────────────────────────

def mail_answer(args: list[str]) -> dict:
    """메일 손 한 번의 답 — 낸 글은 `said`, 나머지는 그 명령의 칸이다. 못 하면 그 까닭으로 멈춘다(세션이 없으면 종료 3)."""
    code, out = hand(MAIL, [*args, "--json"], MAIL_S)
    try:
        answer = json.loads(cli.end_line(out))
    except ValueError:
        answer = {}
    if code or answer.get("code"):
        raise cli.Stop(cli.person_said(str(answer.get("said") or out)) or "메일 손이 까닭 없이 멈췄다",
                       EXIT_SESSION if EXIT_SESSION in (code, answer.get("code")) else 1)
    return answer


def letter_of(unid: str) -> Letter:
    """메일 한 통 — 본문이 길면 나눠 끝까지 받는다. 제목의 HTML 글자(`&amp;`)는 푼다 — 읽기는 그대로 내고 찾기는 풀어 내서, 안 풀면 「R&D」가 든 제목이 찾은 줄의
    제 제목과 어긋난다."""
    first = page = mail_answer(["read", unid])
    text = page["body"]
    for _ in range(PAGES_MOST - 1):
        if page["next"] is None:
            break
        page = mail_answer(["read", unid, "--start", str(page["next"])])
        text += page["body"]
    return Letter(unid, first["subject"].strip(), first["from"], first["date"][:16], first["role"],
                  None if first["together"] is None else tuple(first["together"]), tuple(first["files"]), text.strip() or NO_BODY, *(() if first["from"] else sent_to(first["said"])))


def sent_to(said: str) -> tuple[tuple[str, ...], bool]:
    """보낸 메일을 받는 분들의 이름과, 그분들이 다인가. 메일 손은 이것을 칸으로 안 주고 사람에게 하는 말로만 댄다 — 그 꼴이 아니거나, 앞의 분들만 보였거나, 조직이나 주소 없는 줄(배포그룹)이 들었으면 다가 아니다: 모르는 것이지 없는 것이 아니다."""
    fields = list(SENT_TO.finditer(said.split(MAIL_BODY)[0]))
    rows = [x for m in fields for x in re.findall(r"^ +\d+\. (.*)$", m["rows"], re.M)]
    return tuple(x.split(" · ")[0].strip() for x in rows), bool(rows) and not any(m["cut"] for m in fields) and all(map(ONE_PERSON.match, rows))


# ── 문서 ───────────────────────────────────────────────────────────────────

def drm_values() -> dict:
    """감긴 문서 손이 내준 값 — 못 읽으면 빈 것(그러면 안 부른다)."""
    try:
        return json.loads((DRM.parent / DRM_VALUES).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def drm_text(path: pathlib.Path, out: pathlib.Path) -> str:
    """감긴 문서를 이 PC 의 오피스로 푼 글 — 못 풀면 그 손이 댄 까닭을 든 `CannotRead`."""
    if path.suffix.lower() not in (drm_values().get("handler") or {}) or not DRM.is_file():
        raise O.CannotRead(f"{path.suffix or '확장자 없는'} 문서를 풀 손이 없다")
    out.mkdir(parents=True, exist_ok=True)
    try:
        with one_at_a_time():
            done = subprocess.run([*DRM_CALL, str(DRM), str(path), "-OutDir", str(out)], capture_output=True, timeout=DRM_S,
                                  stdin=subprocess.DEVNULL, **P.quiet())
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise O.CannotRead(f"감긴 문서를 못 풀었다({type(exc).__name__})") from exc
    got = sorted(out.glob("*.md"))
    if not got:
        said = (decode(done.stdout) + "\n" + decode(done.stderr)).splitlines()       # 파일마다의 줄은 「[」로 선다 — 없으면 PowerShell 의 말 첫 줄이다
        why = next((x for x in said if x.startswith("[")), next((x for x in said if x.strip()), f"종료 {done.returncode}"))
        raise O.CannotRead(f"감긴 문서를 이 PC 의 오피스로 못 풀었다 — {cli.person_said(reason_in(why))[:200]}")
    return got[0].read_text(encoding="utf-8-sig", errors="replace")


def reason_in(out: str) -> str:
    """손이 멈춘 까닭의 줄 — 모델에게 가는 다음 걸음은 뺀다."""
    line = next((x.strip() for x in reversed(out.splitlines()) if x.strip() and not x.strip().startswith("다음:")), "")
    return re.split(r"\.? 다음:| — 받은 파일:", line)[0]


@contextlib.contextmanager
def one_at_a_time() -> Iterator[None]:
    """오피스로 여는 문서를 한 번에 하나로 — 나란히 열면 감긴 문서의 창이 겹쳐 서로를 막는다. 먼저 챙기는 손과 자료를 묶는 손이 함께 돌아도 차례로 연다.
    기다리다 `TURN_S` 를 넘기면 그냥 연다(멈춘 손이 남을 영영 막지 않게)."""
    lock = OsLock(pathlib.Path(tempfile.gettempdir()) / TURN_LOCK)
    held = lock.take_by(time.monotonic() + TURN_S)
    try:
        yield
    finally:
        if held:
            lock.release()


def ecm_text(key: str) -> str:
    """문서함 문서의 글 — 등급이 막거나 못 열면 `CannotRead` 에 그 손의 말을 든다."""
    with one_at_a_time():
        code, out = hand(ECM, ["read", key, "--as-file"], ECM_S)
    kept = ECM_FILE.search(out)
    if code or not kept:
        no, head = (NoSession, NO_LOGIN) if code == EXIT_SESSION else (O.CannotRead, "문서함에서 못 열었다")
        why = cli.person_said(reason_in(out))
        if app := NEEDS_APP.search(why):
            raise O.CannotRead(APP_SAID.format(ext=app["ext"], name=f"{app['name']} 을(를)" if app["name"] else "앱을"))
        raise no(f"{head} — " + (why or f"종료 {code}")[:200])
    return pathlib.Path(kept["path"]).read_text(encoding="utf-8-sig", errors="replace")


def shelf_found(args: list[str]) -> tuple[list[dict], int, str]:
    """문서함 찾기 한 번이 낸 문서들(name · who 올린 분 · day 고친 날 · key 열쇠) · 걸린 것이 다 몇 건인가 · 어디를 찾았나 — 안 연다. 못 찾아보았으면 그 까닭으로 멈춘다."""
    code, out = hand(ECM, ["search", *args], ECM_S)
    if code:
        raise cli.Stop(cli.person_said(cli.end_line(out)) or f"종료 {code}")
    if (head := SHELF_HEAD.search(out)) is None:
        raise cli.Stop("문서함 찾기의 답을 못 읽었습니다")
    return [m.groupdict() for m in SHELF_LINE.finditer(out)], int(head["count"]), head["where"]


def shelf_link(key: str) -> str:
    """문서함 문서의 보기 링크 — 못 지으면 빈 글이다."""
    code, out = hand(ECM, ["link", key, "--json"], LINK_S)     # 사람에게 하는 말 뒤의 끝 줄이 JSON 이다
    with contextlib.suppress(ValueError, AttributeError):
        return "" if code else str(json.loads(cli.end_line(out)).get("link") or "")
    return ""


# ── 사람의 때 ────────────────────────────────────────────────────────────────

def answered(script: pathlib.Path, args: list[str], timeout: float = READ_S) -> dict:
    """JSON 으로 답하는 손 한 번 — 못 하면 그 까닭으로 멈춘다."""
    code, out = hand(script, args, timeout)
    try:
        got = json.loads(out)
    except ValueError:
        got = {}
    if code or not isinstance(got, dict) or got.get("error"):
        raise cli.Stop(cli.person_said(str(got.get("message") or out)) or f"종료 {code}", EXIT_SESSION if got.get("error") == "session" else 1)
    return got


def regulation_answer(args: list[str]) -> dict:
    """사규 손 한 번의 답 — 읽기만 한다."""
    return answered(REGULATION, args, RULES_S)


def paged(asked: list[str], key: str) -> tuple[list[dict], dict]:
    """결재 손이 나눠 낸 줄(`key`)을 끝까지 — (줄 전부, 마지막 답)."""
    rows: list[dict] = []
    while True:
        got = answered(APPROVAL, [*asked, *(["--from", str(len(rows))] if rows else [])])
        rows += (page := got.get(key) or [])
        if not (page and got.get("more")):
            return rows, got


def leaves(since: str, mine: bool) -> tuple[list[dict], str]:
    """결재가 끝난 휴가 — (내 것이거나(`mine`) 내가 승인한 남의 것, 못 읽은 결재가 있으면 그 말). 줄마다 who · from · to · part(종일 · 오전 · 오후) · hours."""
    rows, got = paged(["leaves", *([] if mine else ["--passed"]), "--since", since], "leaves")
    lost = [f"「{x.get('subject') or '제목 없음'}」" for x in got.get("unread") or []]
    return rows, f"{'내 것' if mine else '승인하신 것'} {len(lost)}건 {' · '.join(lost[:LOST_NAMED])}{' 따위' if len(lost) > LOST_NAMED else ''}" if lost else ""


def calendar_answers(first: dt.date, last: dt.date, until: float) -> tuple[list[dict], str]:
    """그 사이 일정 손의 답들 — 답이 커서 뒤 날이 잘렸으면(`more`) 실린 마지막 날의 다음 날부터 `until` 까지 이어 받는다. 이어 받다 멈추면 받은 데까지와 그 까닭."""
    got: list[dict] = []
    while True:
        try:
            got.append(answered(CALENDAR, ["show", str(first), str(last)]))
        except cli.Stop as stop:
            if not got:
                raise
            return got, stop.line
        if not got[-1].get("more"):
            return got, ""
        upto = max((dt.date.fromisoformat(e["day"]) for e in got[-1].get("events") or []), default=dt.date.min)
        if upto < first or time.monotonic() >= until:
            return got, "하루의 일정이 많습니다" if upto < first else NO_TIME
        first = upto + dt.timedelta(days=1)


def my_events(first: dt.date, last: dt.date, until: float) -> tuple[list[dict], str]:
    """그 사이 내 일정함 전부의 일정 — (일정들, 못 읽은 것이 있으면 그 말)."""
    return events_in(*calendar_answers(first, last, until))


def events_in(answers: list[dict], cut: str) -> tuple[list[dict], str]:
    """일정 손의 답들에 든 일정과 못 읽은 것의 말 — `cut` 은 다 못 받은 까닭."""
    events: list[dict] = []
    for got in answers:
        events += [e for e in got.get("events") or [] if e not in events]      # 여러 날에 걸친 일정은 이어 받은 답에도 또 온다
    lost = [*(f"「{x['calendar']}」 일정함을 못 읽었습니다" for got in answers for x in got.get("shared_failed") or []),
            *(f"「{x['calendar']}」 일정함에 시각을 못 읽은 일정이 있습니다" for got in answers for x in got.get("unread_rows") or [])]
    return events, " · ".join(filter(None, (*dict.fromkeys(lost), cut)))


def holidays_in(answers: list[dict]) -> tuple[dict[str, str], str]:
    """일정 손의 답들에 든 공휴일(날 → 이름)과 못 읽은 까닭."""
    return {h["day"]: h["name"] for got in answers for h in got.get("holidays") or []}, next((got["holidays_failed"] for got in answers if got.get("holidays_failed")), "")


def found(asked: list[str], out: pathlib.Path) -> tuple[int, str, list[dict] | None]:
    """주소록 손의 찾기 한 번 — (종료 값, 낸 말, 선 분들). 손이 사람 파일을 `out` 에 안 남겼거나 꼴이 아니면 분들이 None 이다."""
    code, said = hand(DIRECTORY, ["find", *asked, "--out", str(out)], READ_S)
    try:
        return code, said, json.loads((out / PEOPLE_FILE).read_text(encoding="utf-8")).get("people") or []
    except (OSError, ValueError):
        return code, said, None


def addresses(people: set[tuple[str, str]]) -> dict[str, str]:
    """이름과 부서가 한 분으로 서는 분의 메일 주소 — 「이름|부서」 → 주소. 우리 회사 주소록에 없으면 그룹사까지 드는 사람찾기에서 찾는다. 못 가린 분은 빠진다.
    주소록 손은 한 분이라도 못 가리면 아무도 안 내, 한 분씩 묻는다."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="brief-people-") as tmp:
        for i, (name, dept) in enumerate(sorted(people)):
            place = pathlib.Path(tmp) / str(i)
            *_, got = found(["--name", f"{name}[{dept}]" if dept else name], place / "book")
            if not got and dept:                     # 부서를 모르면 이름만 같은 다른 회사 분을 못 가른다
                *_, wide = found(["--finder", f"이름:{name}"], place / "finder")
                got = [p for p in wide or [] if p["name"] == name and p["dept"].split()[-1:] == dept.split()[-1:]]
            if got and len(got) == 1 and got[0].get("email"):
                out[f"{name}|{dept}"] = got[0]["email"]
    return out


def me() -> dict:
    """나 — 주소록의 이름 · 메일 주소 · 부서. 못 찾으면 빈 것."""
    with tempfile.TemporaryDirectory(prefix="brief-me-") as out:
        *_, people = found(["--me"], pathlib.Path(out))
    return {k: str(people[0].get(k) or "") for k in ("name", "email", "dept")} if people and len(people) == 1 else {}


def listed_people(addresses: list[str], elsewhere: list[str]) -> tuple[set[str], set[str]]:
    """(그 주소들 가운데 회사 주소록에 한 분으로 서는 것, 답을 못 들어 모르는 것) — 소문자. 주소록에 없는 것은 그룹사까지 드는 사람찾기에도 묻는다
    (`elsewhere` 에 든 것만). 사람찾기만 막혔으면 주소록에 선 분들은 그대로 서고, 거기 물은 주소만 모르는 것이다."""
    with tempfile.TemporaryDirectory(prefix="brief-book-") as tmp:
        out = pathlib.Path(tmp)
        (out / "주소.txt").write_text("\n".join(addresses) + "\n", encoding="utf-8")
        book = emails_found(["--from-file", str(out / "주소.txt")], out / "book")
        if book is None:
            return set(), set(addresses)
        more = [a for a in elsewhere if a not in book]
        others = emails_found([x for a in more for x in ("--finder", f"메일:{a}")], out / "finder") if more else set()
    return (book | (others or set())) & set(addresses), set(more) if others is None else set()


def emails_found(asked: list[str], out: pathlib.Path) -> set[str] | None:
    """찾기 한 번이 세운 분들의 주소(소문자) — 손이 멈췄으면 None."""
    code, _, people = found(asked, out)
    return None if code or people is None else {str(p.get("email") or "").casefold() for p in people}


def title_of(one: dict) -> str:
    """주소록의 한 분을 부를 직책 — 직책이 없는 분(「일반」)은 직급이다."""
    job = str(one.get("job_title") or "")
    return job if job and job != NO_JOB else str(one.get("grade") or "")


def identities(addresses: list[str]) -> dict[str, dict]:
    """그 주소들 가운데 주소록에 한 분으로 선 것의 신원 — 주소(소문자) → 이름 · 직책 · 부서 · 회사. 못 가린 주소는 빠진다. 손이 답을 못 냈으면 그 까닭으로 멈춘다."""
    _, out = hand(IDENTITY, ["lookup"], READ_S, "\n".join(addresses) + "\n")
    try:
        people = json.loads(cli.end_line(out)).get("people") or {}
    except (ValueError, AttributeError) as exc:
        raise cli.Stop(cli.person_said(out) or "주소록 손이 답을 안 냈습니다") from exc
    return {a.casefold(): one for a, one in people.items() if isinstance(one, dict) and one.get("state") == STANDS}


def calendars(asked: dict[str, str], day: str, until: float) -> tuple[list[dict], list[str], list[str], list[str]]:
    """그날 그분들의 일정 — (공유받은 일정들, 일정을 본 분들, 공유받지 않아 못 본 분들, 주소록에서 한 분으로 안 서 못 본 분들). `asked` 는 카드가 든 주소 → 그분을 부르는
    이름이고, 내는 이름과 일정의 `calendar` 도 그 이름이다. 이름이 아니라 주소로 묻는다 — 이름은 한 분만 안 서도 주소록 손이 아무도 안 내지만, 주소는 선 분만 낸다. 시각을 못 읽은
    일정이 있는 분은 못 본 분이다. 답이 커서 잘렸으면(`more`) 그날이 통째로 빠졌을 수 있어 분들을 반씩 나눠 `until` 까지 다시 본다."""
    if time.monotonic() >= until:
        raise cli.Stop(NO_TIME)
    name_of = {a.casefold(): n for a, n in asked.items()}
    with tempfile.TemporaryDirectory(prefix="brief-seats-") as tmp:
        out = pathlib.Path(tmp)
        (out / "주소.txt").write_text("\n".join(name_of) + "\n", encoding="utf-8")
        code, said, people = found(["--from-file", str(out / "주소.txt")], out / "book")
        if code == EXIT_SESSION:
            raise cli.Stop(cli.person_said(said), EXIT_SESSION)
        stood = {str(p.get("email") or "").casefold() for p in people or []} & set(name_of)
        lost = [n for a, n in name_of.items() if a not in stood]
        if not stood:
            answered(CALENDAR, ["show", day, day])      # 회사에 닿지 못한 것이면 그 까닭으로 멈춘다 — 안 그러면 「못 가렸다」가 거짓으로 선다
            return [], [], [], lost
        got = answered(CALENDAR, ["show", day, day, "--people-file", str(out / "book" / PEOPLE_FILE)])
    if got.get("more"):
        if len(stood) == 1:
            raise cli.Stop(f"{name_of[next(iter(stood))]} 님의 일정이 많아 다 읽지 못했습니다")
        rows = [(a, n) for a, n in name_of.items() if a in stood]
        half = len(rows) // 2
        events, seen, unseen, more_lost = (a + b for a, b in zip(calendars(dict(rows[:half]), day, until), calendars(dict(rows[half:]), day, until), strict=True))
        return events, seen, unseen, lost + more_lost
    shown = (got.get("people") or {}).get("seen") or []
    unread = {r["calendar"] for r in got.get("unread_rows") or []}
    who = {tuple(str(p.get(k) or "") for k in WHO_KEYS): str(p.get("email") or "").casefold() for p in people or []}      # 일정 손의 답에는 주소가 없다
    book_of = {p.get("calendar"): who.get(tuple(str(p.get(k) or "") for k in WHO_KEYS), "") for p in shown}
    unsure = {a for book, a in book_of.items() if book in unread}      # 한 분이 일정함을 둘 공유하기도 한다
    seen = [a for a in name_of if a in book_of.values() and a not in unsure]
    events = [{**e, "calendar": name_of.get(book_of.get(e.get("calendar"), ""), e.get("calendar"))} for e in got.get("shared") or []]
    return events, [name_of[a] for a in seen], [n for a, n in name_of.items() if a in stood and a not in seen], lost
