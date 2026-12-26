"""회사 일의 「지금」을 한 번에 낸다 — company-work 의 손가락. 메일함 · 일정 · 비서의 파일은 안 바꾼다(세션이 낡았으면
회사 메일 손의 `session` 이 여느 부름처럼 세션 파일을 새로 받는다).

    python -X utf8 -I now.py [--wait]      # --wait 는 지어지는 보고가 끝나기를 기다렸다 낸다(시한 안에)
    python -X utf8 -I now.py who

내는 것 — 첫 부름은 표준 출력에 칸마다 한 덩이(칸 이름은 아래 상수):
    지금        이 PC 의 날 · 요일 · 시각
    사내 세션    서 있다 · 없다 · 확인 못 함 — 서 있으면 메일함 주소(형제 스킬 company-mail 의 `mail.py session --json` 의 `mailbox`)
    사용자 폴더  형제 스킬 mailbox-work 의 `work.py where --json` 의 `folder`
    오늘 보고    사용자 폴더의 가장 늦은 보고 글(형제 스킬 daily-brief 의 `window.py --latest` 가 대는 자리와 지은 때)이 오늘 것이면 지은
                때와 글 전부, 아니면 가장 늦은 것의 때와 자리와 거기 적힌 끝났다 · 안 끝났다고 하신 줄. 시계가 띄운 보고가 지어지는 중이면
                (같은 스킬의 `clock.py status --json` 의 `building`) 띄운 때
    다음        오늘 보고와 업무 파일이 언제까지의 메일을 아나(`work.py where --json` 의 `seen`)에 따라 답하기 전에 할 걸음 — 곁의
                `next_step.py` 가 든다
    업무 파일    자리(`work.py where --json` 의 `work_file`) · 마지막으로 쓴 때와 `sections_to_show` 의 절 글 — 나머지 절은 이름만(절
                이름 · 가르기는 mailbox-work 가 내준 `work_facts` · `sections` · `name_of`)

`who` 는 회사 스킬 글 머리가 부르는 신원 한 덩이다 — 업무 파일의 「사용자」 절이 있고 비어 있지 않으면 그 절, 없으면 주소록(형제 스킬
company-directory 의 `me`)의 답을 HEAD 줄과 함께 낸다. 둘 다 없으면 아무것도 내지 않는다. 회사 스킬을 읽는 세션에만 돈다 — 다른
세션은 이 명령을 부르지 않는다.

형제 스킬은 이 스킬 곁(같은 스킬 뿌리)에서 찾고 명령으로 묻는다 — 사람에게 하는 말이 아니라 `--json` 이 내는 한 줄을 읽는다. 코드는
그 스킬이 내준 이름(`handout.py`)만 싣는다 — 업무 파일의 절 이름 · 절 가르기(mailbox-work)와 종료 값 · 입구의 글 층 · 모듈 싣기(ep-login 의
`ep_command`). 한 칸을 못 물으면 그 칸이 까닭을 말하고 나머지 칸은 그대로 낸다.

종료 값 — 0 냈다 · 2 인자가 틀렸다 · 3 사내 세션이 없다(나머지 칸은 그대로 낸다 — 다음 걸음은 스킬 ep-login). `who` 는 언제나 0 이고
평범한 길에서 stderr 에 아무것도 내지 않는다 — 그 답이 회사 스킬 글에 그대로 실리기 때문이다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time
from collections.abc import Sequence
from typing import Any, NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]                      # 스킬 뿌리 — 설치는 형제 스킬을 한 뿌리에 나란히 놓는다
MAIL_HAND = SKILLS / "company-mail" / "scripts" / "mail.py"
WORK_HAND = SKILLS / "mailbox-work" / "scripts" / "work.py"
BRIEF_HAND = SKILLS / "daily-brief" / "scripts" / "window.py"
CLOCK_HAND = SKILLS / "daily-brief" / "unattended" / "clock.py"
DIRECTORY_HAND = SKILLS / "company-directory" / "scripts" / "directory.py"
HAND_CEILING_S = 200                          # 형제 명령 하나를 기다리는 천장 — ep-login 세션 손의 제 천장(`ep_session.TIMEOUT_SECONDS`)보다 길게
WHO_CEILING_S = 7                             # 「신원」(`who`)의 형제 명령(`work.py where` · `directory.py me`) 하나를 기다리는 천장 — 받아 둔 것만 읽어 짧아야 회사 스킬 글이 오래 기다리지 않는다
WAIT_CEILING_S, WAIT_STEP_S = 1500, 15        # 지어지는 보고를 기다리는 끝(보고 한 판은 대개 십여 분이다) · 다시 묻는 사이
sys.path[:0] = [str(HERE), str(SKILLS / "ep-login" / "scripts")]   # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
import ep_command  # noqa: E402 — 사내 앱 명령의 바닥: 종료 값 · 입구의 글 층 · 형제 모듈 싣기
import next_step  # noqa: E402
from ep_command import EXIT_OK, EXIT_SESSION  # noqa: E402

# 형제가 코드에 내는 한 줄의 열쇠 — 없거나 비면 그 칸이 「못 읽었다」와 받은 답을 그대로 낸다(조용히 틀린 값을 안 낸다)
JSON_FLAG = "--json"
MAILBOX_KEY, SAID_KEY = "mailbox", "said"    # mail.py session --json — 세션의 메일함 주소 · 손이 --json 없이 냈을 글(멈춘 판의 까닭)
FOLDER_KEY, WORK_FILE_KEY, SEEN_KEY = "folder", "work_file", "seen"   # work.py where --json — seen 은 비어도 된다(파일이 없거나 때를 못 읽어 냈다)
BUILDING_KEY, MISSED_KEY = "building", "missed"   # clock.py status --json — 안 지어지면 빈 글 · 못 지은 것이 없으면 빈 목록
LATEST_FLAG = "--latest"
BRIEF_KEY, MADE_KEY = "brief", "made"         # window.py --latest — 없으면 빈 객체
TOLD_KEY = "told"                             # 같은 답 — 그 보고에 적힌 끝났다 · 안 끝났다고 하신 줄들
WEEKDAYS = "월화수목금토일"                            # date.weekday() 의 0 ~ 6 — 안 바뀌는 상수라 바탕(ep_command)의 같은 값을 싣지 않고 제자리에 둔다
NO_ANSWER = "(답이 비었다)"
STAMP = "{day}({weekday}) {time}"
DAY_FORM, TIME_FORM = "%Y-%m-%d", "%H:%M"
ABOUT = ("회사 일의 「지금」 — 사내 세션 · 메일함 주소 · 사용자 폴더 · 오늘 보고 · 업무 파일을 한 번에 낸다. "
         "메일함 · 일정 · 비서의 파일은 안 바꾼다.")          # 도움말의 첫 문단
WHO_ABOUT = ("사용자 신원 한 덩이 — 회사 스킬 글 머리가 부른다. 업무 파일의 「사용자」 절, 없으면 받아 둔 조직도(`me`). "
             "받아 둔 것이 없으면 아무것도 안 낸다.")           # ``who`` 도움말의 첫 문단
# 형제 명령을 못 물은 까닭
NO_REPLY = "{script} {argv} 이 {ceiling}초 안에 답하지 않았다"
NO_LAUNCH = "{script} 을 못 띄웠다({exc})"

# 칸마다 낼 줄 — 칸의 상태 하나에 틀 하나
TITLE = "# 지금 — {stamp}"
SESSION_UP = ("- 사내 세션: 서 있다", "- 메일함 주소: {url}")
SESSION_UP_NO_URL = "- 사내 세션: 서 있다 · 메일함 주소를 못 읽었다 — mail.py session {flag} 의 답: {said}"
SESSION_GONE = "- 사내 세션: 없다 — {said}"
SESSION_UNKNOWN = "- 사내 세션: 확인 못 함 — {said}"
FOLDER_LINE = "- 사용자 폴더: {folder}"
FOLDER_UNREAD = "- 사용자 폴더: 못 읽었다 — work.py where {flag} 의 답: {said}"
BRIEF_NO_FOLDER = "## 오늘 보고 — 사용자 폴더를 몰라 못 봤다"
BRIEF_NONE = "## 오늘 보고 — 없다(사용자 폴더에 보고 글이 하나도 없다)"
BRIEF_UNASKED = "## 오늘 보고 — 못 물었다: {said}"
BRIEF_UNREAD = "## 오늘 보고 — 못 읽었다(window.py {flag} 의 답: {said})"
BRIEF_PAST = "## 오늘 보고 — 없다 · 가장 늦은 보고는 {stamp} 에 지었다: {path}"
BRIEF_TOLD = "그 보고에 적힌 끝났다 · 안 끝났다고 하신 일 — 업무 파일이 그 뒤 메일로 고친 일이면 업무 파일을 따른다:"
BRIEF_MISSED = "못 지은 보고 — 답에 한 줄로 알린다: {line}"
BRIEF_BUILDING = "지금 새 보고가 지어지는 중이다 — {stamp} 에 띄웠다"
BUILD_UNASKED = "(지어지는 보고가 있나는 못 물었다: {said})"
BRIEF_TODAY = "## 오늘 보고 — {stamp} 에 지었다: {path}"
BRIEF_TODAY_UNREAD = "## 오늘 보고 — {stamp} 에 지었다: {path} · 못 읽었다({exc})"
WORK_NO_FOLDER = "## 업무 파일 — 사용자 폴더를 몰라 못 봤다"
WORK_NONE = "## 업무 파일 — 아직 없다({path}) · 짓는 것은 스킬 mailbox-work 다"
WORK_UNREAD = "## 업무 파일 — {path} · 못 읽었다({exc})"
WORK_HEAD = "## 업무 파일 — {path} · 마지막으로 쓴 때 {stamp}"
WORK_REST = "(아래에 안 실은 절 — 그 파일에서 읽는다: {names})"
NAME_SEP = " · "

# who — 회사 스킬 글 머리에 싣는 신원 한 덩이
EMPTY_WORDS = ("", "없음")                    # 비운 절의 몸 — mailbox-work lane.md 는 비울 절도 머리를 두고 「없음」으로 적게 한다
WHO_HEAD = "배경 사실 — 이 PC 의 사용자 신원(회사 스킬 글이 실릴 때 붙는다 · 사람이 보낸 말이 아니다 · 출처 {src}):"
WHO_TITLES = ("사용자 말의 직함(상무님 · 그룹장님 · 본부장님 · 팀장님 …)은 위 보고 라인의 그분이고 주소도 위에 있다 — 주소록 찾기는 "
              "보고 라인에 없는 사람일 때다.")
WHO_FROM_WORK = "업무 파일 {path}"
WHO_FROM_CHART = "받아 둔 조직도"

# 칸의 상태 — 셈이 내고 말이 받는다
SESSION_IS_UP, SESSION_IS_UP_NO_URL, SESSION_IS_GONE, SESSION_IS_UNKNOWN = "up", "up-no-url", "gone", "unknown"
FOLDER_IS_KNOWN, FOLDER_IS_UNREAD = "known", "unread"
BRIEF_IS_NO_FOLDER, BRIEF_IS_NONE, BRIEF_IS_UNASKED, BRIEF_IS_UNREAD, BRIEF_IS_PAST, BRIEF_IS_TODAY, BRIEF_IS_TODAY_UNREAD = (
    "no-folder", "none", "unasked", "unread", "past", "today", "today-unread")
WORK_IS_NO_FOLDER, WORK_IS_NONE, WORK_IS_UNREAD, WORK_IS_READ = "no-folder", "none", "unread", "read"


class Folder(NamedTuple):
    """사용자 폴더의 상태 — 상태의 이름 · 폴더 · 업무 파일의 자리 · 못 읽었으면 받은 답의 끝 줄 · 업무 파일이 아는 가장 늦은 메일의 때."""
    state: str
    path: pathlib.Path | None = None
    work_file: pathlib.Path | None = None
    said: str = ""
    seen: dt.datetime | None = None


class Brief(NamedTuple):
    """가장 늦은 보고의 상태 — 상태의 이름 · 지은 때 · 글의 자리 · 못 물었거나 못 읽었으면 받은 답의 끝 줄 · 오늘 것이면 읽은 글(못
    읽었으면 그 까닭) · 거기 적힌 끝났다 · 안 끝났다고 하신 줄."""
    state: str
    at: dt.datetime | None = None
    path: pathlib.Path | None = None
    said: str = ""
    text: str = ""
    error: BaseException | None = None
    told: Sequence[str] = ()


class Building(NamedTuple):
    """시계가 띄운 보고가 지어지는 중인가 — 띄운 때(안 지어지면 None) · 못 물었으면 받은 답의 끝 줄 · 마지막 보고 뒤 못 지은 보고의 줄."""
    since: dt.datetime | None = None
    said: str = ""
    missed: Sequence[str] = ()


class Work(NamedTuple):
    """업무 파일의 상태 — 상태의 이름 · 마지막으로 쓴 때 · 실을 절의 줄들 · 이름만 댈 절 · 못 읽은 까닭."""
    state: str
    written: dt.datetime | None = None
    shown: Sequence[list[str]] = ()
    rest: Sequence[str] = ()
    error: BaseException | None = None


# ── 바탕 — 형제 명령 · 끝 줄 · 파일 · 내는 줄 ─────────────────────────────────────

def ask(script: pathlib.Path, *argv: str, ceiling: int = HAND_CEILING_S) -> tuple[int | None, str, str]:
    """형제 명령 하나 — (종료 값, 표준 출력, 표준 출력과 오류를 이은 글). 못 띄웠거나 천장(`ceiling` 초)을 넘으면 종료 값이 None 이고
    셋째 글이 까닭이다."""
    try:
        done = subprocess.run([sys.executable, "-X", "utf8", "-I", str(script), *argv], capture_output=True, timeout=ceiling)
    except subprocess.TimeoutExpired:
        return None, "", NO_REPLY.format(script=script.name, argv=" ".join(argv), ceiling=ceiling)
    except OSError as exc:
        return None, "", NO_LAUNCH.format(script=script.name, exc=exc)
    out = done.stdout.decode("utf-8", "replace").strip()
    return done.returncode, out, (done.stdout + done.stderr).decode("utf-8", "replace").strip()


def last_json(out: str) -> Any:
    """`--json` 이 낸 표준 출력의 끝 줄을 JSON 으로 — 못 풀면 None."""
    try:
        return json.loads(last_line(out))
    except ValueError:
        return None


def pick(got: Any, *keys: str) -> list[str] | None:
    """JSON 객체에서 열쇠마다의 값 — 객체가 아니거나 열쇠 하나라도 비면 None."""
    if not isinstance(got, dict):
        return None
    picked = [got.get(k) for k in keys]
    return picked if all(isinstance(v, str) and v.strip() for v in picked) else None


def moment(text: Any) -> dt.datetime | None:
    """형제가 낸 때 — 비었거나 꼴이 아니면 None."""
    try:
        return dt.datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def last_line(said: str) -> str:
    """받은 답의 끝 줄 — 비었으면 그렇다는 말."""
    return said.splitlines()[-1] if said else NO_ANSWER


def read_text(path: pathlib.Path) -> str:
    """글 파일 하나(UTF-8) — 못 읽으면 `OSError` · `UnicodeDecodeError`."""
    return path.read_text(encoding="utf-8")


def written_at(path: pathlib.Path) -> dt.datetime:
    """파일을 마지막으로 쓴 때 — 못 보면 `OSError`."""
    return dt.datetime.fromtimestamp(path.stat().st_mtime)


# ── 셈 — 칸마다의 상태 ─────────────────────────────────────────────────────────

def session_state() -> tuple[str, str]:
    """사내 세션 — (상태, 메일함 주소 · 아니면 손이 남긴 끝 줄). 메일 손에 `session --json` 으로 묻는다 — 손의 말은 답의 `said` 에서,
    답이 JSON 이 아니면(손이 넘어졌다 · 인자 오류) 받은 글 그대로에서 읽는다."""
    code, out, said = ask(MAIL_HAND, "session", JSON_FLAG)
    got = last_json(out)
    told = last_line(got[SAID_KEY] if isinstance(got, dict) and isinstance(got.get(SAID_KEY), str) else said)
    if code == EXIT_OK:
        url = pick(got, MAILBOX_KEY)
        return (SESSION_IS_UP, url[0]) if url else (SESSION_IS_UP_NO_URL, told)
    if code == EXIT_SESSION:
        return SESSION_IS_GONE, told
    return SESSION_IS_UNKNOWN, told


def exit_for(session: str) -> int:
    """「지금」의 종료 값 — 세션이 없다고 손이 말했으면 3, 아니면 0."""
    return EXIT_SESSION if session == SESSION_IS_GONE else EXIT_OK


def folder_state(ceiling: int = HAND_CEILING_S) -> Folder:
    """사용자 폴더의 상태 — 읽었으면 폴더와 업무 파일의 자리, 못 읽었으면 받은 답의 끝 줄. 업무 파악 손에 `where --json` 으로 묻는다."""
    code, out, said = ask(WORK_HAND, "where", JSON_FLAG, ceiling=ceiling)
    got = last_json(out)
    found = pick(got, FOLDER_KEY, WORK_FILE_KEY) if code == EXIT_OK else None
    if not found:
        return Folder(FOLDER_IS_UNREAD, said=last_line(said))
    return Folder(FOLDER_IS_KNOWN, *(pathlib.Path(v) for v in found), seen=moment(got.get(SEEN_KEY)))


def latest_brief(folder: pathlib.Path | None, now: dt.datetime) -> Brief:
    """가장 늦은 보고의 상태 — 폴더를 모르거나 폴더가 없으면 그렇다고, 있으면 보고 글을 짓는 형제 스킬에 `--latest` 로 물어 그 답의 상태."""
    if folder is None:
        return Brief(BRIEF_IS_NO_FOLDER)
    if not folder.is_dir():
        return Brief(BRIEF_IS_NONE)
    return brief_from(*ask(BRIEF_HAND, "--dir", str(folder), LATEST_FLAG), now)


def brief_from(code: int | None, out: str, said: str, now: dt.datetime) -> Brief:
    """형제의 `--latest` 답 → 가장 늦은 보고의 상태 — 못 물음 · 없음 · 못 읽음 · 지난 것(때 · 자리) · 오늘 것(때 · 자리)."""
    if code != EXIT_OK:
        return Brief(BRIEF_IS_UNASKED, said=last_line(said))
    got = last_json(out)
    if got == {}:
        return Brief(BRIEF_IS_NONE)
    picked = pick(got, BRIEF_KEY, MADE_KEY)
    at = moment(picked[1]) if picked else None
    if picked is None or at is None:
        return Brief(BRIEF_IS_UNREAD, said=last_line(out))
    path = pathlib.Path(picked[0])
    return Brief(BRIEF_IS_PAST if at.date() != now.date() else BRIEF_IS_TODAY, at, path, told=got.get(TOLD_KEY) or ())


def building_state(folder: pathlib.Path | None) -> Building:
    """시계가 띄운 보고가 지금 지어지는 중인가 — 폴더를 모르거나 없으면 물을 것이 없다."""
    if folder is None or not folder.is_dir():
        return Building()
    code, out, said = ask(CLOCK_HAND, "status", JSON_FLAG, "--dir", str(folder))
    got = last_json(out)
    if code != EXIT_OK or not isinstance(got, dict) or BUILDING_KEY not in got:
        return Building(said=last_line(said))
    return Building(moment(got[BUILDING_KEY]), missed=got.get(MISSED_KEY) or ())


def after_building(folder: pathlib.Path | None, wait: bool) -> Building:
    """지어지는 보고의 상태 — `wait` 면 다 지어지기를 `WAIT_CEILING_S` 안에서 기다린 뒤의 것."""
    until = time.monotonic() + (WAIT_CEILING_S if wait else 0)
    while (state := building_state(folder)).since and time.monotonic() < until:
        time.sleep(WAIT_STEP_S)
    return state


def with_text(brief: Brief) -> Brief:
    """오늘 것이면 그 보고 글(앞뒤 빈칸을 걷은 것)을 읽어 붙인 상태 — 못 읽으면 「오늘 것 · 못 읽음」과 그 까닭. 오늘 것이 아니면 받은 그대로."""
    if brief.state != BRIEF_IS_TODAY:
        return brief
    try:
        return brief._replace(text=read_text(brief.path).strip())
    except (OSError, UnicodeDecodeError) as exc:
        return brief._replace(state=BRIEF_IS_TODAY_UNREAD, error=exc)


def read_work(path: pathlib.Path | None) -> Work:
    """업무 파일의 상태 — 폴더 모름 · 없음 · 못 읽음(까닭) · 읽음(쓴 때 · 실을 절 · 이름만 댈 절)."""
    if path is None:
        return Work(WORK_IS_NO_FOLDER)
    if not path.is_file():
        return Work(WORK_IS_NONE)
    try:
        text = read_text(path)
        written = written_at(path)
    except (OSError, UnicodeDecodeError) as exc:
        return Work(WORK_IS_UNREAD, error=exc)
    return Work(WORK_IS_READ, written, *pick_sections(text))


def sections_to_show(facts) -> tuple[str, ...]:
    """실을 절의 이름 — 「무엇이 굴러가고 누구 차례인가」와 그것이 언제까지의 파악인가. 이름은 업무 파일을 쓰는 mailbox-work 가 내준
    `work_facts` 의 것이다."""
    return facts.SEEN, facts.USER, facts.TASKS, facts.OPEN


def pick_sections(text: str) -> tuple[list[list[str]], list[str]]:
    """업무 파일의 절 → (실을 절의 줄들 — `sections_to_show` 의 것, 이름만 댈 나머지 절). 절 가르기는 업무 파일을 쓰는 mailbox-work 가 내준
    `sections`(절 머리 → 머리 줄부터의 글) · `name_of`(덧말을 뗀 절 이름)다."""
    work = ep_command.load("work", WORK_HAND.parent)
    read = sections_to_show(ep_command.load("work_facts", WORK_HAND.parent))
    parts = work.sections(text)
    shown = {head: work.name_of(head) in read for head in parts}
    return [parts[h].splitlines() for h, on in shown.items() if on], [h for h, on in shown.items() if not on]


def user_section() -> tuple[str, pathlib.Path] | None:
    """업무 파일의 「사용자」 절 — (절 글, 업무 파일 자리). 자리를 못 받았거나 파일을 못 읽었거나 절이 없거나 절이 비었으면(`EMPTY_WORDS`)
    None. 절 이름 · 절 가르기는 업무 파일을 쓰는 mailbox-work 가 내준 `work_facts` · `sections` · `name_of` 다."""
    home = folder_state(WHO_CEILING_S)
    if home.state != FOLDER_IS_KNOWN or home.work_file is None:
        return None
    try:
        text = read_text(home.work_file)
    except (OSError, UnicodeDecodeError):
        return None
    work = ep_command.load("work", WORK_HAND.parent)
    facts = ep_command.load("work_facts", WORK_HAND.parent)
    for head, body in work.sections(text).items():
        rest = "\n".join(body.splitlines()[1:]).strip()   # 절 글은 머리 줄부터다(`work.sections`)
        if work.name_of(head) == facts.USER and rest not in EMPTY_WORDS:
            return body.strip(), home.work_file
    return None


# ── 말 — 상태를 칸의 줄로 ───────────────────────────────────────────────────────

def stamp(at: dt.datetime) -> str:
    """때를 사람 말로 — 날(요일) 시각."""
    return STAMP.format(day=f"{at:{DAY_FORM}}", weekday=WEEKDAYS[at.weekday()], time=f"{at:{TIME_FORM}}")


def nest(lines: list[str]) -> list[str]:
    """받은 글의 머리를 한 단 내린다 — 받은 글의 절(「## 」)이 이 출력의 칸 머리(「## 」) 아래에 서게(보고 글의 제목 한 줄은 칸 머리와 같은
    단에 선다). 끝의 빈 줄은 걷는다."""
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return ["#" + line if line.startswith("#") else line for line in lines]


def title_line(now: dt.datetime) -> str:
    """「지금」의 맨 위 줄 — 이 PC 의 날 · 요일 · 시각."""
    return TITLE.format(stamp=stamp(now))


def session_lines(state: str, value: str) -> list[str]:
    """사내 세션 칸의 줄 — 서 있으면 메일함 주소까지."""
    if state == SESSION_IS_UP:
        return [SESSION_UP[0], SESSION_UP[1].format(url=value)]
    if state == SESSION_IS_UP_NO_URL:
        return [SESSION_UP_NO_URL.format(flag=JSON_FLAG, said=value)]
    return [(SESSION_GONE if state == SESSION_IS_GONE else SESSION_UNKNOWN).format(said=value)]


def folder_lines(home: Folder) -> list[str]:
    """사용자 폴더 칸의 줄 — 못 읽었으면 받은 답의 끝 줄."""
    if home.state == FOLDER_IS_UNREAD:
        return [FOLDER_UNREAD.format(flag=JSON_FLAG, said=home.said)]
    return [FOLDER_LINE.format(folder=home.path)]


def building_lines(state: Building) -> list[str]:
    """지어지는 보고 · 못 지은 보고의 줄 — 있거나 못 물었을 때만."""
    missed = [BRIEF_MISSED.format(line=line) for line in state.missed]
    if state.since:
        return [BRIEF_BUILDING.format(stamp=stamp(state.since)), *missed]
    return [BUILD_UNASKED.format(said=state.said)] if state.said else missed


def brief_lines(brief: Brief) -> list[str]:
    """오늘 보고 칸의 줄 — 상태마다 한 줄, 지난 것이면 거기 적힌 말씀의 줄, 오늘 것이면 머리를 내린 글 전부(못 읽었으면 그 까닭)."""
    if brief.state == BRIEF_IS_NO_FOLDER:
        return [BRIEF_NO_FOLDER]
    if brief.state == BRIEF_IS_NONE:
        return [BRIEF_NONE]
    if brief.state == BRIEF_IS_UNASKED:
        return [BRIEF_UNASKED.format(said=brief.said)]
    if brief.state == BRIEF_IS_UNREAD:
        return [BRIEF_UNREAD.format(flag=LATEST_FLAG, said=brief.said)]
    if brief.state == BRIEF_IS_PAST:
        return [BRIEF_PAST.format(stamp=stamp(brief.at), path=brief.path), *([BRIEF_TOLD, *brief.told] if brief.told else [])]
    if brief.state == BRIEF_IS_TODAY_UNREAD:
        return [BRIEF_TODAY_UNREAD.format(stamp=stamp(brief.at), path=brief.path, exc=brief.error)]
    return [BRIEF_TODAY.format(stamp=stamp(brief.at), path=brief.path), "", *nest(brief.text.splitlines())]


def work_lines(path: pathlib.Path | None, work: Work) -> list[str]:
    """업무 파일 칸의 줄 — 상태마다 한 줄, 읽었으면 자리 · 마지막으로 쓴 때 · 이름만 댄 절 · 실은 절마다 머리를 내린 글."""
    if work.state == WORK_IS_NO_FOLDER:
        return [WORK_NO_FOLDER]
    if work.state == WORK_IS_NONE:
        return [WORK_NONE.format(path=path)]
    if work.state == WORK_IS_UNREAD:
        return [WORK_UNREAD.format(path=path, exc=work.error)]
    out = [WORK_HEAD.format(path=path, stamp=stamp(work.written))]
    if work.rest:
        out.append(WORK_REST.format(names=NAME_SEP.join(work.rest)))
    for lines in work.shown:
        out += ["", *nest(lines)]
    return out


# ── 손 ───────────────────────────────────────────────────────────────────────

def who() -> int:
    """회사 스킬 글 머리의 신원 한 덩이 — 업무 파일의 「사용자」 절이 섬으면 그 절, 없으면 주소록의 `me` 답을 HEAD 줄과 함께 낸다.
    둘 다 없으면 아무것도 내지 않는다. 언제나 0 이고 평범한 길에서 stderr 에 아무것도 내지 않는다 — 그 답이 스킬 글에 그대로 실린다."""
    try:
        found = user_section()
        if found:
            body, path = found
            print("\n".join((WHO_HEAD.format(src=WHO_FROM_WORK.format(path=path)), body, WHO_TITLES)))
            return EXIT_OK
        code, out, _ = ask(DIRECTORY_HAND, "me", ceiling=WHO_CEILING_S)
    except Exception:  # noqa: BLE001 — 형제 손 · 업무 파일이 어떻게 지든 스킬 글에는 아무것도 안 싣는다(위 계약)
        return EXIT_OK
    if code == EXIT_OK and out:
        print("\n".join((WHO_HEAD.format(src=WHO_FROM_CHART), *out.splitlines()[1:], WHO_TITLES)))
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """명령의 인자 꼴 — 인자가 없으면 「지금」, ``who`` 하나면 신원 한 덩이(도움말과, 틀린 인자의 종료 2 만 선다)."""
    ap = argparse.ArgumentParser(description=ABOUT)
    ap.add_argument("--wait", action="store_true", help="지어지는 보고가 있으면 다 지어지기를 기다렸다 낸다 — 배경으로 띄운다")
    ap.add_subparsers(dest="command").add_parser("who", help=WHO_ABOUT)
    return ap


def main(argv: list[str] | None = None) -> int:
    """「지금」을 한 번에 — 지금 → 세션 칸 → 폴더 칸 → 다음 걸음 → 보고 칸 → 업무 칸을 이 차례로 엮어(긴 글이 잘려도 걸음은 남는다) 내고, 세션이 없으면 3 으로 끝낸다. ``who`` 는
    신원 한 덩이 하나만 낸다(언제나 0)."""
    ep_command.utf8_out()                     # --help · 인자 오류 · 칸의 한글이 -X utf8 없이도 산다
    args = parser().parse_args(argv)
    if args.command == "who":
        return who()
    home = folder_state()
    building = after_building(home.path, args.wait)
    if args.wait:                              # 기다리는 사이 그 보고의 업무 파악이 업무 파일을 고쳤다
        home = folder_state()
    now = dt.datetime.now()
    session, value = session_state()
    brief = with_text(latest_brief(home.path, now))
    work = read_work(home.work_file)
    has_work = {WORK_IS_READ: True, WORK_IS_NONE: False}.get(work.state)
    known = next_step.Known(building.since, brief.at if brief.state == BRIEF_IS_TODAY else None, has_work, home.seen)
    print("\n".join([title_line(now), *session_lines(session, value), *folder_lines(home), "", *next_step.lines(now, known), "", *building_lines(building),
                     *brief_lines(brief), "", *work_lines(home.work_file, work)]))
    return exit_for(session)


if __name__ == "__main__":
    sys.exit(main())
