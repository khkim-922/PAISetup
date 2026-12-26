"""「지금」을 받은 모델의 다음 한 걸음 — 오늘 보고와 업무 파일이 언제까지의 메일을 아나에 따라, 답하기 전에 무엇을 더 볼지와 무엇을 권할지(`lines`).
파일 · 프로세스에 닿지 않는다.

    지어지는 중      기다렸다 그 글로 답한다
    오늘 보고가 있다   그 글로 답하고 그 뒤 메일만 본다
    업무 파일이 요즘 것  (`FRESH_DAYS` 안) 그 뒤 메일만 본다
    며칠 비었다      (`SCAN_KEEPS_DAYS` 안) 스캔으로 그 사이를 읽어 업무 파일을 잇고 답한다
    오래됐다 · 없다    요즘 메일 · 오늘 일정 · 결재로 먼저 답하고, 메일함을 읽어 두기를 한 번 권한다

묻지 않은 긴 읽기는 어디서도 시작하지 않는다 — 답을 기다리는 사람을 세워 둔다. 한 건만 물으셨으면 어느 형편에서나 그 일의 메일만 본다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
from typing import NamedTuple

SKILLS = pathlib.Path(__file__).resolve().parents[2]
FRESH_DAYS = 3                                # 이 안이면 요즘 것 — 주말을 건너도 목록 한 번으로 다 보인다
SCAN_KEEPS_DAYS = 14                          # 스캔이 바뀜의 기록을 두는 날(형제 스킬 mailbox-scan) — 이보다 오래 비면 그 사이 무엇을 하셨나를 못 잇는다
RECENT_DAYS = 7                               # 업무 파일 없이 답할 때 거슬러 보는 메일

HEAD = "## 다음 — 아래를 다 읽고 이대로 이어 답한다"
BUILD_TAKES = dt.timedelta(hours=1)           # 보고 한 판이 넘지 않는 때 — 짓는 사이 온 메일을 안 빠뜨린다
BUILDING = ("- 보고가 {at} 부터 지어지는 중이다 — 새로 짓지 않고 기다린다. `{wait}` 를 배경으로 띄우고, 끝나면 그 출력으로 답한다. 그 명령을 못 부르는 자리면 "
            "기다리지 않고 `{since}` 로 답한다. 그동안 업무 파일에 적지 않는다")
FROM_BRIEF = ("- 오늘 보고로 답하고 그 뒤 온 메일만 한 번 더 본다: `{since}`. 보고를 새로 짓는 것은 「다시 지어 줘」 하실 때만이다(스킬 daily-brief)")
FROM_WORK = "- 업무 파일이 {seen} 까지의 메일을 안다 — 그 뒤 온 메일만 한 번 보고 답한다: `{since}`"
CATCH_UP = ("- 업무 파일이 {seen} 까지의 메일만 안다 — 답하기 전에 그 사이를 잇는다: `{scan}` 을 배경으로 돌리고(대개 몇 초) 스킬 mailbox-work 의 「이어 "
            "파악」을 한다. 스캔을 못 돌리는 자리면 `{since}` 로 읽고 답한다")
STALE = "- 업무 파일이 {seen} 까지의 메일만 안다 — 지난 배경으로만 읽고 "
MISSING, UNREAD = "- 업무 파일이 없다 — ", "- 업무 파일을 못 읽었다 — "
BY_HAND = "지금 것으로 먼저 답한다: `{since}` · `{today}` · `{todo}`"
OFFER = ("- 답을 드린 끝에 한 번만 권한다 — 「메일함을 한 번 다 읽어 두면 다음부터는 굴러가는 일과 누구 차례인지를 바로 말씀드립니다. 오래 걸려 뒤에서 "
         "돌리는데, 할까요?」 네라고 하시면 스킬 mailbox-work 로 맡긴다. 여쭙기 전에 시작하지 않고, 하위 에이전트에 못 맡기는 자리면 권하지 않는다")
UNDATED = ("- 업무 파일이 언제까지의 메일을 아는지 못 읽어 냈다 — 위 「본 날 · 본 범위」에서 그 때를 보고 `{list}` 로 그 뒤를 읽어 답한다")
READ = "- 메일 본문은 `{read}` 한 번에 읽는다. 첨부 · 문서함 문서는 그것 없이 답이 안 설 때만 연다 — 문서 하나를 여는 데 한참 걸린다"
ONE_THING = "- 한 건만 물으셨으면(「그 일 누구 차례야」) 위 대신 그 일의 메일만 찾아 답한다: `{search}`"


class Known(NamedTuple):
    """지금 아는 것 — 지어지는 보고를 띄운 때 · 오늘 보고를 지은 때 · 업무 파일이 있나(못 읽었으면 None) · 업무 파일이 아는 가장 늦은 메일의 때. 없으면 None."""
    building: dt.datetime | None
    brief: dt.datetime | None
    has_work: bool | None
    seen: dt.datetime | None


def call(skill: str, script: str, *words: str) -> str:
    """형제 손을 부르는 명령줄 — 그대로 쳐서 도는 꼴."""
    return " ".join(["python -X utf8 -I", f'"{(SKILLS / skill / "scripts" / script).as_posix()}"', *words])


def listed(since: dt.datetime) -> str:
    """그 때부터 온 메일을 받은편지함 · 폴더 · 보낸편지함에 걸쳐 내는 명령줄."""
    return call("company-mail", "mail.py", "list", "--since", f'"{since:%Y-%m-%d %H:%M}"')


def week_ago(now: dt.datetime) -> dt.datetime:
    """아는 것 없이 답할 때 거슬러 보는 날의 0시."""
    return (now - dt.timedelta(days=RECENT_DAYS)).replace(hour=0, minute=0)


def by_hand(now: dt.datetime) -> str:
    """업무 파일에 안 기대고 지금 것으로 답하는 걸음."""
    return BY_HAND.format(since=listed(week_ago(now)), today=call("company-calendar", "company_calendar.py", "show", "오늘"),
                          todo=call("company-approval", "approval.py", "box", "todo"))


def after_brief(brief: dt.datetime, seen: dt.datetime | None) -> dt.datetime:
    """오늘 보고가 못 본 메일이 시작하는 때 — 보고는 짓기 시작할 때 읽은 메일까지만 안다. 업무 파일이 아는 때부터이고(보고 뒤까지 알면 지은 때부터 — 그 앞은
    함께 낸 업무 파일에 있다), 모르거나 한 주를 넘으면 짓기 시작하기 앞부터다."""
    started = brief - BUILD_TAKES
    if seen is None or seen < brief - dt.timedelta(days=RECENT_DAYS):
        return started
    return min(seen, brief)


def lines(now: dt.datetime, known: Known) -> list[str]:
    """다음 걸음의 줄들 — 형편 하나에 한 걸음."""
    seen = known.seen
    one = ONE_THING.format(search=call("company-mail", "mail.py", "search", '"<그 일의 제목에 든 말>"', *([f'--since "{seen:%Y-%m-%d %H:%M}"'] if seen else [])))
    if known.building:
        got = [BUILDING.format(at=f"{known.building:%H:%M}", wait=call("company-work", "now.py", "--wait"),
                               since=listed(max(seen or week_ago(now), week_ago(now))))]
    elif known.brief:
        got = [FROM_BRIEF.format(since=listed(after_brief(known.brief, seen)))]
    elif known.has_work is None:
        got = [UNREAD + by_hand(now)]
    elif not known.has_work:
        got = [MISSING + by_hand(now), OFFER]
    elif seen is None:
        got = [UNDATED.format(list=call("company-mail", "mail.py", "list", "--since", '"<그 때>"'))]
    elif now - seen <= dt.timedelta(days=FRESH_DAYS):
        got = [FROM_WORK.format(seen=f"{seen:%m-%d %H:%M}", since=listed(seen))]
    elif now - seen <= dt.timedelta(days=SCAN_KEEPS_DAYS):
        got = [CATCH_UP.format(seen=f"{seen:%m-%d %H:%M}", since=listed(seen), scan=call("mailbox-scan", "scan.py", "run", "--now", "--wait", "900"))]
    else:
        got = [STALE.format(seen=f"{seen:%Y-%m-%d}") + by_hand(now), OFFER]
    return [HEAD, *got, READ.format(read=call("company-mail", "mail.py", "read-many", "<번호> <번호> …")), one]
