"""일정 보기 · 찾기 · 넣기 · 고치기 · 지우기의 인자와 답을 짓는다 — 다 비는 때의 셈(근무 구간 · 주말 · 공휴일 · 하루 종일), 기한 알림의 길이와 자리, 겹침과 확인 열쇠, 찾는 기간, 막거나 끝난 뒤의 말, 아직 안 되는 것(반복 넣기 · 참석 답 · 알림)과 반복 · 초대를 안 지우는 까닭의 말, Teams 회의 예약 창에 채울 것과 Teams 회의 보내기의 판과 열쇠가
여기서 정해지고, 앱에 묻고 보내는 것은 `agenda_reader` · `agenda_changes` · company-teams 의 `teams_web` 이, 보낸 Teams 회의를 다시 읽고 고치고 취소하는 판은 `teams_change` 가, 자동 기록을 켜는 것은 company-teams 의 `teams_record` 가 한다.

부르는 꼴 — 하위 명령 · 인자 · 종료 값의 지도는 ``python -X utf8 -I company_calendar.py --help`` 가 아래 표(STARTS · CHANGES · ENDS ·
READS)에서 낸다. ``--url`` 이 없으면 ``CALENDAR_URL`` → 남긴 주소 → 잰 기본(``agenda.DEFAULT_APP_URL``)이고, 어느 주소로 서든 일정함 목록이 대는
내 일정 앱으로 옮겨 읽는다(``HOMES``). 시각은 다 서울 벽시계 ``YYYY-MM-DD HH:MM`` 이고, 답의 ``start`` · ``end`` 도 그 꼴이라 그대로 다음 명령(이 스킬 · 회의실 예약)에 준다.

한 번 부름이 일정 한 건을 한 번 다룬다 — 출발 하나(새 일정 · show 가 보인 내 일정 한 건)에 바꿀 것을 아무 조합으로 주고 끝 하나로 맺는다.
없는 손가락을 주면 그 일을 어디서 하는지 대며 종료 2 로 멈춘다. ⚠ 넣기 · 고치기 · 지우기는 사람이 그 한 건을 확인한 뒤에만 부른다 — 열쇠가
그 확인을 손 안에서 지킨다: ``add`` · ``edit`` 는 preview 를 다시 지어 그 ``key``(보인 값 · 겹침 · 이미 있나 · 그 줄)가 다르면 안 바꾸고,
``delete`` 의 ``handle`` 은 보인 줄의 지문이라 그 줄이 바뀌었으면 안 지운다.

세션 — 형제 스킬 ep-login 의 세션 앞 거름 뒤 한 판(``ep_command.guarded_session`` → ``ep_session.session_first``)이 쥔다: 보기는 있는 세션
파일로 먼저 돌고, 넣기 · 고치기 · 지우기(``MUTATING``)는 늘 쓰는 사람의 Edge 에서 받는다(까닭은 그 함수의 머리말). 판단(무엇을 넣을까 ·
지워도 되나)은 여기 없다.

내는 것 — 표준 출력에 JSON 하나. 종료 값과 그 뜻은 맨 위 ``--help`` 의 범례(``EXITS`` — ``ep_command.exit_legend``)가 낸다. 일정 줄 — ``day`` · ``weekday`` · ``when`` · ``start`` · ``end`` · ``handle``(지우기의 열쇠 ·
사람에게 안 보인다) · ``pending``(참석 답을 안 한 받은 초대) · ``keep`` 이 차면 지우지 않는 줄이고 ``keep_word`` 가 사람에게 할 말이다 ·
기본 밖 내 일정함 · 공유 줄은 ``calendar``(어느 일정함) · 공유 줄은 ``private``(일정함을 가진 사람이 비공개로 든 것). 시각을 못 읽어
뺀 줄이 있으면 show · preview · find 가 ``unread_rows``(일정함 · 줄 수)를 단다. ``word`` 는 이 답에 실제로 선 칸의 뜻과 못 읽은 것만 말한다(``read_word``). ``--free`` 를 주면 show 가 ``free`` 를 더 낸다 — 읽은 일정함 전부가
그 분 이상 함께 비는 때(``slots``)와 시각을 짐작해 센 줄(``assumed``) · 일정함을 못 본 사람(``unseen``) · 사람에게 할 말(``word``).
어느 줄을 어떻게 세나는 ``free_of``. ``--people-file`` 을 주면 show 가 ``people``(그 일정함으로 본 사람 ``seen`` · 공유받지 않아 못 본
사람 ``unseen`` · 할 말)을 더 낸다 — 사람을 일정함에 잇는 법은 ``people_books``. preview 는 ``state``(ready · already) · ``key`` 와 상한에서 잘린 칸의 말 ``cut`` 을, 넣기 · 지우기는 ``state`` 와 사람에게 할 말 · 다음 걸음이 든
``state_word`` 를 낸다. teams-meeting 은 ``--window`` 면 창만 띄우고 세션 없이 돈다(일정 앱에 안 닿는다) — ``state``(opened) · 연 주소(``link``) · 채운 칸(``form``) ·
어디에 열었나(``where``) · ``state_word`` 를 낸다. 깃발이 없거나 ``--send`` 면 손이 그 창을 웹 Teams 에서 보낸다(형제 스킬 company-teams 의 ``teams_web.send_meeting``) —
``state``(ready · sent · sent_unseen · already · moved · unsure) · 보낼 판(``form``) · 자동 기록을 켜나(``record_plan``) · ``key``(ready · moved)를 낸다. 회의가
잡힌 답(sent · sent_unseen · already)은 Teams 가 든 칸(``teams`` — ``teams_change.read``)과 자동 기록의 끝(``record`` 의 state · say)을 싣는다. 보낼 때만 내 일정함을 읽어 세션을 쓴다.
``--look`` · ``--change`` · ``--cancel`` 은 보낸 회의 한 건을 웹 Teams 의 일정 화면에서 다시 읽고 · 고치고 · 취소한다(``teams_link.fix``) — 일정 앱의 세션은 안 쓴다. 내는 것은
``teams_change`` 의 머리말이 든다.
"""

from __future__ import annotations

import argparse
import collections
import functools
import html
import importlib
import json
import os
import pathlib
import re
import sys
import time as timer
import urllib.parse
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))   # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
import ep_command
from ep_command import (DAY_HELP, EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_STALE, EXIT_TOOL, EXIT_URL, OUT_BYTES, STAMP_HELP, WEEKDAYS, Change, MapHelp, NotYet,
                        STALE, Start, Stop, day_of, gaps_of, given, stamp, start_usage)
from ep_session import squash  # noqa: E402 — 이름을 견주기 꼴로 누른다

SAVED_URL = "~/.company-calendar.json"   # 남긴 일정 앱 주소 — 저장소 밖 · 비밀이 없다(사번 · 쿠키가 안 든다)
INDENT = 1                               # 답(JSON)을 찍는 들여쓰기 — 답의 크기도 이 꼴로 센다
# 사람이 회사 일정 화면을 여는 길 — 화면 주소는 사람마다 서버 · 번호가 달라 길로 댄다(references/SOURCES.md 「사내 일정 앱에서 잰 것」)
MENU = "Edge 에서 메일을 열고 위의 일정 메뉴"
SCREEN = f"회사 일정 화면({MENU}로 연다)"
NEXT_URL = f"다음: 사람에게 「{MENU}를 눌러, 열린 일정 화면의 주소창 주소를 그대로 붙여 주세요」 하고, 받은 주소로 remember 를 부른다"
UNMEASURED = "회사에서 안 쟀다"
# 모두 비는 때(show --free) — 회사의 근무 시간은 안 쟀다. 사람이 때를 말했으면(「오후에」 · 「3시에 되나」) --hours 로 그 구간을 준다
WORK_HOURS = "09:00-18:00"  # 다 비는 때와 기한 알림 자리를 찾는 평일의 근무 구간(짐작 · 점심을 안 뺀다)
HOURS_FORM = re.compile(r"^\s*(\d{1,2}:\d{2})\s*[-~–]\s*(\d{1,2}:\d{2})\s*$")
SLOT_STEP_MINUTES = 10                    # 오늘의 비는 때를 지금 뒤 몇 분 눈금에서 시작하나(분) — 잘린 분 · 초 때문에 회의실 손이 「지난 시각」으로 막지 않게
MY_BOOK = "내 기본 일정함"                 # 기본 일정함을 부르는 이름 — 일정함 목록에 그 줄의 이름이 안 온다
ROOM_BOOKING = "[회의실 예약]"            # 회의실 예약 앱이 Teams 일정함에 저절로 넣는 줄의 제목 머리(references/SOURCES.md)
# 기한 알림(preview --due) — 시각이 있는 기한은 그 시각에 끝나는 알림, 시각이 없는 기한은 그날 근무 구간(WORK_HOURS)의 첫 빈 자리
REMINDER_MINUTES = 15  # 기한 알림 한 건의 길이(분)
ALONG_SPLIT = "|"                         # --alongside 「시작|끝|제목」 — preview 답의 alongside 가 이 꼴 그대로다
# Teams 회의 예약 창(teams-meeting) — Microsoft 가 문서로 든 딥 링크 하나를 지어 연다. 꼴 · 한도의 원본은 references/SOURCES.md
# 「Teams 회의 예약 창」이다
TEAMS_ORIGIN = "https://teams.microsoft.com"
TEAMS_NEW_MEETING = TEAMS_ORIGIN + "/l/meeting/new"
# 그 주소를 받은 teams.microsoft.com 은 제 시작 화면 주소로 넘기며 받은 주소를 한 번 더 인코딩해 싣는다 — 길이 한도는 그 넘긴 주소에 걸린다
TEAMS_RELAY_HEAD = TEAMS_ORIGIN + "/dl/launcher/launcher.html?url="
TEAMS_RELAY_PATH = "/_#"
TEAMS_RELAY_TAIL = "&type=meeting&deeplinkId=" + "0" * 36 + "&directDl=true&msLaunch=true&enableMobilePage=true"
TEAMS_URL_MOST = 8188                     # Teams 회의 창 주소의 글자 수 한도(넘으면 창을 안 연다)
ADDRESS = re.compile(r"[^@\s,;<>\"'()]+@[^@\s,;<>\"'()]+\.[^@\s,;<>\"'().]+")   # 참석자 주소의 꼴(fullmatch) — 앞 · @ · 점 든 도메인


# ── 손가락의 표 — 출발 × 바꿀 것 × 끝. 손가락을 더하거나 빼는 일은 이 표의 줄과 그 일을 하는 손 하나다(칸의 꼴은 ep_command) ──────
@dataclass(frozen=True)
class End:
    """끝 하나 — 누르는 단추. 다 회사 일정을 바꾼다."""
    word: str
    starts: tuple
    key: str                 # 무엇이 사람의 확인을 지키나 — --help 의 지도
    confirm: bool            # --confirm 으로 preview 의 key 를 받나(아니면 출발의 인자가 곧 열쇠다)


STARTS = {
    "new": Start("새 일정", "빠른 등록 화면 — 내 기본 일정함에 한 건. 참석자 · 참조 칸은 늘 비워 누구에게도 알림이 안 간다"),
    "event": Start("내 일정 한 건", "show 가 보인 일정 줄 — 그 줄의 handle", "--handle"),
}
ON_SCREEN = f"사람에게 {SCREEN}에서 하시라 권한다"
EDIT_ON_SCREEN = f"한 건 고치기는 제목 · 장소 · 시각만 받는다(일정 화면의 미리 보기 [저장] · 끌어 옮기기와 같은 크기). {ON_SCREEN}(그 일정의 [상세보기])"
NEW_ONLY = f"넣을 때만 고른다 — 넣은 일정의 이 칸은 {SCREEN}의 [상세보기]에서 고친다"
CHANGES = {
    "title": Change((("--title", {}),), ("new", "event"), "제목 — 60 자에서 자르고 줄바꿈 · 안 보이는 글자를 걷는다", "", ("new",)),
    "start": Change((("--start", {}),), ("new", "event"), "시작", "", ("new",)),
    "end": Change((("--end", {}),), ("new", "event"), "끝 — 한 건 고치기에서 끝을 안 말했으면 안 준다(길이를 지켜 옮긴다)", "", ("new",)),
    "place": Change((("--place", {}),), ("new", "event"), "장소 — 60 자에서 자른다. 회의실 예약은 아니다(스킬 company-meeting-room)", ""),
    "note": Change((("--note", {}),), ("new",), "설명 — 80 자에서 자른다", EDIT_ON_SCREEN),
    "private": Change((("--private", {"action": "store_const", "const": True}),), ("new",),
                      "비공개 — 다른 분께 제목이 안 보이고 바쁜 때로만 선다", NEW_ONLY),
    "all_day": Change((("--all-day", {"action": "store_const", "const": True}),), ("new",),
                      "하루 종일 — --start · --end 를 날짜(YYYY-MM-DD · 끝날도 든다)로 준다", NEW_ONLY),
    "important": Change((("--important", {"action": "store_const", "const": True}),), ("new",), "중요 표시", NEW_ONLY),
    "due": Change((("--due", {"metavar": "날[ HH:MM]"}),), ("new",),
                  f"기한 알림 — 날[ HH:MM] 을 --start · --end 대신. 시각이 있으면 그 시각에 끝나는 {REMINDER_MINUTES}분, 없으면 그날 {WORK_HOURS} 의 첫 빈 "
                  f"{REMINDER_MINUTES}분(빈 곳이 없으면 첫 자리 · 겹침은 clash)을 손이 찾는다. preview 만 받는다 — add 는 답의 start · end 로",
                  "기한 알림은 새로 넣을 때만 — 있던 일정은 --start · --end 로 옮긴다"),
    "alongside": Change((("--alongside", {"action": "append", "metavar": "시작|끝|제목"}),), ("new",),
                        "함께 넣는 일정 — 같은 확인에서 사람이 함께 고른 다른 건의 preview 답 alongside 를 그대로(여럿이면 거듭). 그 건을 겹침에 "
                        "「planned」 로 보이고 기한 알림이 그 자리를 피한다 — 그 건을 먼저 넣어도 이 건의 key 가 그대로다. preview · add 에 같게 준다",
                        "함께 넣는 일정은 새로 넣을 때만 받는다"),
}
# 아직 없는 손가락 — 회사에서 그 화면 동작을 재 오면 이 줄을 걷고 CHANGES 한 줄과 손의 그 칸을 더한다. 안 짓는 것은 까닭을 든다
NOT_YET = {
    "repeat": NotYet("반복 일정 넣기 · 회차 지우기", f"반복은 상세 화면에만 있고 회사에서 아직 안 쟀다. {ON_SCREEN} — 한 번만 넣을 것이면 --repeat 없이 부른다",
                     (("--repeat", {"metavar": "주기"}),)),
    "remind": NotYet("알림(메일 · 팝업) 걸기", f"알림은 상세 화면에만 있고 회사에서 아직 안 쟀다(울리는 것은 그 시각이 와야 잰다). {ON_SCREEN}",
                     (("--remind", {"metavar": "분"}),)),
    "invite": NotYet("참석자 · 참조자 부르기 · 메일 알림", "이 손은 참석자 칸을 늘 비워 누구에게도 알림이 안 간다. 사람들과 만나는 회의는 스킬 company-meeting-room 으로 "
                     "회의실과 함께 잡는다(참석자에게 안내가 간다). 회의실 없이 영상 회의로 부를 것이면 teams-meeting 으로 "
                     "손이 초대를 보낸다",
                     (("--to", {"nargs": "*", "metavar": "메일"}),)),
    "shared": NotYet("공유받은 일정함에 넣기 · 지우기", f"공유받은 일정함은 읽기만 한다. {ON_SCREEN}", (("--who", {"action": "append", "metavar": "이름"}),)),
    "reply": NotYet("참석 답(수락 · 거절)", f"답하면 초대한 분께 알림이 가 회사에서 아직 안 쟀다. 초대 메일이나 {SCREEN}에서 사람이 한다"),
    "copy": NotYet("일정 복사 · 여러 건 한꺼번에 지우기 · 지난 일정 한꺼번에 지우기",
                   f"한 번 부름은 일정 한 건이다 — 복사는 새로 넣기(preview → add)로, 지우기는 건마다 delete 로 한다. 한꺼번에는 {ON_SCREEN}"),
    "settings": NotYet("일정함 색 · 보임 · 공유 일정함 더하기 · 환경설정", f"일정 내용이 아니라 화면 설정이다. {ON_SCREEN}"),
}
ENDS = {
    "add": End("넣기", ("new",), "--confirm <preview 의 key> — 보인 판(값 · 겹침 · 이미 있나)이 달라졌으면 안 넣는다", True),
    "edit": End("고치기", ("event",), "--confirm <preview --handle 의 key> — 보인 뒤 그 줄이나 겹침이 바뀌었으면 안 고친다", True),
    "delete": End("지우기", ("event",), "--handle 이 곧 열쇠 — 보인 뒤 그 줄이 바뀌었으면 안 지운다", False),
}
READS = {
    "show": "일정 — [첫날 [끝날]](기본 오늘 · 내일). 내 일정함은 늘 들고, 공유받은 일정함은 --who <이름> · --shared(전부) · "
            "--people-file <people.json>(그 사람들) 로 곁에. 읽은 일정함이 다 비는 때는 --free <분> [--hours HH:MM-HH:MM](평일 · 기본 "
            f"{WORK_HOURS} — 사람이 고른 한 때가 되나도 그 구간을 주어 본다)",
    "calendars": "공유받은 일정함 목록 — 누가 있나는 사람마다 달라 --who 의 이름을 여기서 본다",
    "event": "일정 한 건 — <show · find 의 줄의 id> 로 장소 · 설명 · 참석자와 응답 · 참조자 · Teams 링크(내 일정함 · Teams 의 줄만)",
    "find": "찾기 — --text <낱말>(제목 · 설명 · 장소 어디든 · 홀로) 이나 --title · --place · --note · --attendee(함께 건다 · "
            "--from <첫날> --to <끝날>, 기본 앞뒤 1 년)",
    "remember": "<주소> — 일정 앱 주소를 재 보고 남긴다. 손이 주소를 청하며 멈췄을 때만",
}
MUTATING = tuple(ENDS)                   # 회사 일정을 바꾼다 — 세션 손부터 받아 한 번만 돈다
# 이 명령이 내는 종료 값 — 뜻은 ep_command 의 한 표가 든다. 「보인 판과 다르다」는 4 와 답의 state(STALE)를 함께 낸다
# (종료 값만으로는 「달라졌다」와 「이미 됐다」를 못 가른다 — 답의 낱말이 가른다)
EXITS = ep_command.exit_legend((EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION, EXIT_STALE, EXIT_URL))

# 고치지도 지우지도 않는 줄 — 사람에게 할 말(고치기와 지우기가 같은 말을 쓴다). 까닭은 agenda.Event.keep_reason 이 가른다
KEEP_WORDS = {
    "invite": "받은 회의 초대입니다 — 지우면 곧 참석 답이 되고 제목 · 시각은 여신 분의 것이라 여기서는 고치거나 지우지 않습니다. 참석 답은 초대 메일이나 회사 일정 화면에서 해 주세요",
    "meeting": "회의로 든 일정입니다 — 고치거나 지우면 참석하실 분께 알림이 갈 수 있어 여기서는 하지 않습니다. 회사 일정 화면에서 해 주세요",
    "repeat": "반복 일정입니다 — 고치기 · 지우기가 그날 하나에만 드는지 아직 확인하지 않아 여기서는 하지 않습니다. 회사 일정 화면에서 해 주세요",
    "all_day": "하루 종일 일정입니다 — 시각을 옮기거나 시각 있는 일정으로 바꾸는 것은 여기서 하지 않습니다(제목 · 장소 고치기 · 지우기는 합니다). 회사 일정 화면에서 해 주세요",
    "locked": "고칠 수 있는 일정으로 읽히지 않았습니다 — 일정 앱이 막은 것인지 그 표시를 못 알아본 것인지 가리지 못해 여기서는 고치거나 지우지 않습니다. 회사 일정 화면에서 해 주세요",
    "shared": "다른 일정함(공유받은 것 · Teams)의 일정입니다 — 이 줄로는 읽기만 합니다. 직접 여신 Teams 영상 회의면 고치거나 취소해 드릴 수 있습니다",
    "no_doc": "일정 줄에 문서 열쇠가 없어 그 일정을 열어 보지 못했습니다 — 참석자가 있는지 몰라 여기서는 고치지 않습니다. 회사 일정 화면에서 고쳐 주세요",
    "guests": "참석자 · 참조자가 든 일정입니다 — 고치거나 지우면 그분들께 알림이 갈 수 있어 여기서는 하지 않습니다. 회사 일정 화면에서 해 주세요",
}
# 넣기 · 고치기 · 지우기의 끝 — 낱말 하나가 뜻 하나다
STATE_WORDS = {
    "added": "넣었습니다(다시 읽어 확인했습니다). 다음: 이 줄의 handle 을 들고 있다가 「방금 것 지워 줘」 에 delete --handle 로 쓴다",
    "already": "바라신 대로 이미 되어 있어 하지 않았습니다 — 넣기면 같은 일정(제목 · 시작 · 끝)이, 고치기면 바꿀 값이 이미 든 그 일정이 "
               "있습니다(답의 event 가 지금 그 일정이다 — 그 handle 이 지금 손잡이다)",
    STALE: "보여 드린 뒤 달라진 것이 있어 하지 않았습니다. 다음: 답의 preview · event(지금 판)를 보이고 다시 묻는다 — 답에 없으면 "
             "preview · show 로 다시 읽어 보인다",
    "deleted": "지웠습니다(다시 읽어 사라진 것을 확인했습니다)",
    "edited": "고쳤습니다(다시 읽어 바뀐 값을 확인했습니다). 다음: 답의 event 의 handle 이 새 손잡이다 — 옛 handle 은 안 맞는다",
    "gone": "그날 일정에 없습니다 — 이미 지워졌거나 다른 날로 옮겨졌습니다",
    "refused": "여기서는 하지 않습니다 — 답의 reason 에 맞는 말을 그대로 전한다",
    "unsure": "됐는지 확인하지 못했습니다. 다음: 다시 부르지 말고 show 로 그날을 읽어 보인다",
}
word_answer = functools.partial(ep_command.word_answer, STATE_WORDS)   # 끝 낱말과 그 말의 답
# 손(agenda)의 끝 낱말 → 이 명령의 낱말 — 손의 changed(보인 뒤 바뀐 줄)는 「보인 판과 다르다」다. 넣는 손의 낱말(added · unsure)은 그대로다
REMOVED_STATE = {"deleted": "deleted", "gone": "gone", "changed": STALE, "unsure": "unsure"}
EDITED_STATE = {"edited": "edited", "gone": "gone", "changed": STALE, "unsure": "unsure"}



# ── 표에서 짓는 것 — 지도 · 인자 거르기 ────────────────────────────────────────────────────────────
def day_help() -> str:
    """--help 의 머리 — 오늘과 받는 날 · 시각 꼴, 날짜 표. 요일로 말한 날을 모델이 고르는 자리다."""
    return "\n".join([f"회사 일정 — 보기 · 넣기 · 고치기 · 지우기. {ep_command.today_word()}", ep_command.when_help("day · weekday 로"),
                      f"  {ep_command.weekday_help()}"])


def change_map() -> str:
    """한 건을 바꾸는 지도 — 출발 × 바꿀 것 × 끝. 받지 않는 자리에서 그 일을 어디서 하나는 멈추는 답(``refuse_foreign``)만 든다."""
    marked = {k: replace(c, elsewhere="") for k, c in CHANGES.items()}
    lines = [ep_command.map_head("일정"), "", "출발"]
    lines += [f"  {k:<7} {s.takes + ' <…>' if s.takes else '(출발 인자 안 줌)':<14} {s.word} — {s.screen}" for k, s in STARTS.items()]
    lines += ["", ep_command.changes_head()] + ep_command.change_lines(marked, list(STARTS), 12)
    lines += ["", "끝 (⚠ 회사 일정을 바꾼다 — 사람이 그 한 건을 보고 「네」 한 뒤에만)", "  preview 미리 보기와 key — 안 바꾼다"]
    lines += [f"  {k:<7} 출발 {' · '.join(e.starts):<6} {e.word} — 열쇠: {e.key}" for k, e in ENDS.items()]
    return "\n".join(lines)


def finger_map() -> str:
    """맨 위 --help 의 지도 — 표에서 짓는다. 인자가 있는 아직 없는 손가락은 이름만 든다(어디서 하나는 멈추는 답이 댄다)."""
    asked = " · ".join(f"{n.flags[0][0]}({n.word})" for n in NOT_YET.values() if n.flags)
    lines = [change_map(), "", "읽기"] + [f"  {k:<10} {w}" for k, w in READS.items()]
    lines += ["", "Teams 영상 회의 (⚠ 참석자께 초대가 간다 — 사람이 그 판을 보고 「네」 한 뒤에만)", f"  teams-meeting {TEAMS_SEND_HELP}. 보낸 것은 "
              "--change 로 고치고 --cancel 로 취소한다 — 인자는 teams-meeting --help"]
    lines += ["", "아직 없는 손가락", f"  주면 어디서 하나를 대며 멈춘다 — {asked}"]
    lines += [f"  {n.word} — {n.where}" for n in NOT_YET.values() if not n.flags]
    return "\n".join(lines)


# 표에 대 본 부름을 멈추는 말 — 까닭과 다음 걸음. 표(STARTS · CHANGES · ENDS)의 낱말은 멈추는 손가락이 채운다
DUE_PREVIEW_ONLY = "--due 는 preview 만 받는다. 다음: {command} 에는 preview 답의 start · end 를 --start · --end 로 준다"
DUE_ALONE = ("--due 는 --start · --end · --all-day 와 함께 주지 않는다 — 손이 알림 자리를 찾는다. 다음: 셋을 빼고 "
             "--due 만 주거나, 시각을 정했으면 --due 없이 --start · --end 로 준다")
NO_PREVIEW = "「{word}」의 끝({ends})은 미리 보기가 없다 — {keys}. 다음: 사람에게 그 줄을 보이고 그 끝으로 부른다"
END_TAKES_NONE = "{end}({end_word})는 바꿀 것({changing})을 안 받는다. 다음: 바꾸려면 preview --handle … 로 고칠 판을 보이고 edit 로 부른다"
EDIT_NEEDS_ONE = "「{word}」을 고치려면 바꿀 것이 하나는 든다. 다음: --title · --place · --start · --end 가운데 바꿀 것을 더해 다시 부른다"


def fingers(args) -> str:
    """부른 명령의 출발을 고르고 표에 대 본다 — 아직 없는 손가락 · 출발에 없는 손가락 · 설 수 없는 기한 알림 · 출발에 없는 끝 · 빠진 값 ·
    끝에 안 맞는 바꿀 것의 수를 차례로 거른다(저마다 그 일을 어디서 하는지 대며 Stop(인자)). 출발을 낸다."""
    ep_command.refuse_not_yet(args, NOT_YET, CHANGES)
    start = ep_command.pick_start(args, STARTS)
    # 손가락을 끝보다 먼저 본다 — 「내 일정 한 건」을 고치려는 부름(preview --handle --start)이 「미리 보기가 없다 · 그 끝(지우기)으로」가
    # 아니라 고치기를 어디서 하나를 받게
    ep_command.refuse_foreign(args, CHANGES, start, STARTS[start].word)
    refuse_due(args)
    end = end_of(args, start)
    ep_command.refuse_missing(args, CHANGES, start, STARTS[start].word, due_fills(args))
    refuse_change_count(args, start, end)
    return start


def refuse_due(args) -> None:
    """기한 알림(``--due``)이 설 수 없는 부름이면 Stop(인자) — preview 가 아니거나, 손이 찾을 시각(--start · --end · --all-day)을 함께 주었다."""
    if getattr(args, "due", None) is None:
        return
    if args.command != "preview":
        raise Stop(EXIT_ARGS, "args", DUE_PREVIEW_ONLY.format(command=args.command))
    if args.start is not None or args.end is not None or args.all_day:
        raise Stop(EXIT_ARGS, "args", DUE_ALONE)


def end_of(args, start: str) -> str:
    """부른 명령이 맺는 끝 — preview 는 그 출발의 끝 가운데 확인(``--confirm``)을 받는 것이다. 그 출발에 미리 보기가 없거나 그 끝이 그
    출발에 없으면 Stop(인자)."""
    word = STARTS[start].word
    ends = [k for k, e in ENDS.items() if start in e.starts]
    end = args.command
    if end == "preview":
        end = next((k for k in ends if ENDS[k].confirm), "")
        if not end:
            raise Stop(EXIT_ARGS, "args", NO_PREVIEW.format(word=word, ends=" · ".join(ends), keys=" · ".join(ENDS[k].key for k in ends)))
    ep_command.refuse_end(STARTS, ENDS, start, end)
    return end


def due_fills(args):
    """빠진 값을 거를 때 기한 알림이 채운 손가락을 가리는 물음(줄 → 참 · 거짓) — ``--due`` 를 받았으면 시작 · 끝은 손이 찾아 빠진 값이 아니다."""
    timed = (CHANGES["start"], CHANGES["end"])
    return lambda c: c in timed and getattr(args, "due", None) is not None


def refuse_change_count(args, start: str, end: str) -> None:
    """바꿀 것의 수가 그 끝에 안 맞으면 Stop(인자) — 바꿀 것을 안 받는 끝(지우기)에 주었거나, 있던 일정을 고치는데 하나도 안 주었다."""
    changing = [c.flags[0][0] for c in CHANGES.values() if given(args, c)]
    if not ENDS[end].confirm and changing:
        raise Stop(EXIT_ARGS, "args", END_TAKES_NONE.format(end=end, end_word=ENDS[end].word, changing=" · ".join(changing)))
    if start != "new" and ENDS[end].confirm and not changing:
        raise Stop(EXIT_ARGS, "args", EDIT_NEEDS_ONE.format(word=STARTS[start].word))


def shown_changed(view: dict, confirm: str) -> bool:
    """사람이 본 판과 지금 판이 다른가 — 다시 지은 판의 열쇠(``key``)가 받은 ``--confirm`` 과 다르면 참. 넣기 · 고치기가 이것 하나로 본다."""
    return view["key"] != confirm


def keyed(view: dict) -> dict:
    """보인 판에 열쇠를 단다 — 판 전체(보인 값과 그 둘레)의 해시(``ep_command.fingerprint``). 넣을 판 · 고칠 판이 이것 하나로 단다."""
    view["key"] = ep_command.fingerprint(view)
    return view


# ── 일정 앱 주소 ────────────────────────────────────────────────────────────────────────────────
SAVED_KEY = "calendar_url"               # 남긴 주소 파일의 칸


def saved_place() -> pathlib.Path:
    """남긴 일정 앱 주소 파일의 자리 — 읽기와 쓰기가 이것 하나로 찾는다."""
    return pathlib.Path(SAVED_URL).expanduser()


def saved_url() -> str:
    """남긴 일정 앱 주소 — 파일이 없거나 꼴이 아니면 빈 글자."""
    try:
        data = json.loads(saved_place().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(data.get(SAVED_KEY) or "") if isinstance(data, dict) else ""


def save_url(url: str) -> pathlib.Path:
    """일정 앱 주소를 남긴다 — 남긴 자리를 낸다."""
    place = saved_place()
    place.write_text(json.dumps({SAVED_KEY: url}, ensure_ascii=False), encoding="utf-8")
    return place


URL_GIVEN, URL_SAVED, URL_DEFAULT = "given", "saved", "default"   # 일정 앱 주소가 온 데 — 안 읽힐 때 갈 길이 갈린다(``HOMES``)


def resolve(args, default: str) -> tuple[str, str]:
    """일정 앱 주소와 그것이 온 데 — ``--url`` → ``CALENDAR_URL``(둘은 ``URL_GIVEN``) → 남긴 주소 → 잰 기본(``agenda.DEFAULT_APP_URL``)."""
    found = (((args.url or os.environ.get("CALENDAR_URL", "")).strip(), URL_GIVEN), (saved_url().strip(), URL_SAVED), (default, URL_DEFAULT))
    return next((url, origin) for url, origin in found if url)


# ── 답의 꼴 ────────────────────────────────────────────────────────────────────────────────────
def weekday_of(day: date) -> str:
    """날 하나의 요일 한 글자(「월」 … 「일」)."""
    return WEEKDAYS[day.weekday()]


def room_booking(e) -> bool:
    """회의실 예약 앱이 저절로 넣은 줄인가 — 제목이 ``ROOM_BOOKING`` 머리로 선다."""
    return e.title.strip().startswith(ROOM_BOOKING)


def time_cells(agenda, start: datetime, end: datetime, when: str = "") -> dict:
    """답의 줄이 다음 명령(이 스킬 · 회의실 손)에 건네는 때 칸 — 시작의 서울 날 · 요일 · 때 말 · 시작 · 끝(``stamp`` 꼴). 때 말을 안 주면
    ``agenda.clock_span`` 이다(하루 종일 줄은 제 말을 준다)."""
    day = agenda.kst_day(start)
    return {"day": day.isoformat(), "weekday": weekday_of(day), "when": when or agenda.clock_span(start, end), "start": stamp(start),
            "end": stamp(end)}


def row(agenda, e) -> dict:
    """사람에게 보일 일정 한 줄 — 날 · 요일 · 때 · 제목 · 지우기 손잡이 · 지우지 않는 까닭, 그 일정이 든 칸만 더한다."""
    out = {**time_cells(agenda, e.start, e.end, e.when()), "title": e.title, "handle": agenda.Seen.of(e).handle, "keep": e.keep_reason,
           "pending": e.pending, "meeting": e.meeting, "repeat": e.repeat, "all_day": e.all_day}
    if e.important:                      # 「중요」 표시 — 켠 줄에만 싣는다(답의 꼴을 늘리지 않게)
        out["important"] = True
    if e.unid:                           # 한 건 읽기(event <id>)의 열쇠 — 내 일정함(기본 · Teams)의 줄
        out["id"] = e.unid
    if e.keep_reason:
        out["keep_word"] = KEEP_WORDS.get(e.keep_reason, e.keep_reason)
    if e.calendar:                       # 기본 밖 내 일정함 · 공유받은 일정함의 줄 — 어느 일정함인가. 지우는 손잡이는 없다
        out["calendar"] = e.calendar
        del out["handle"]
        if room_booking(e):
            out["room_booking"] = True   # 회의실 예약이 저절로 든 줄 — 회의실 · 참석자 · 취소는 스킬 company-meeting-room 의 mine
    return out


def shared_row(agenda, e) -> dict:
    """공유받은 일정함의 일정 한 줄 — 내 줄의 꼴에서 비공개를 더하고 참석 답 · 한 건 읽기 열쇠를 뺀다."""
    out = row(agenda, e)
    out["private"] = e.private           # 일정함을 가진 사람이 비공개로 든 것
    del out["pending"]                   # 참석 답은 그 일정함을 가진 사람의 것이라 내 초대로 읽히지 않게 뺀다
    out.pop("id", None)                  # 남의 서버 · DB 의 문서라 한 건 읽기가 안 묻는다
    return out


DAY_LISTS = ("events", "shared", "found")     # 답에서 날로 갈리는 줄 목록 — 보기의 내 · 공유 일정, 찾기의 줄


def fit_days(out: dict, more) -> None:
    """답이 OUT_BYTES 를 넘으면 뒤 날짜의 줄(``DAY_LISTS``)부터 덜어 낸다 — 하루를 가운데서 끊지 않는다(그날이 비어 보이면 그날에 일정을
    겹쳐 잡는다). 덜었으면 ``more(덜어 낸 첫날)`` 의 말(이어 볼 길)을 ``more`` 칸에 단다. 하루치만으로 넘치면 그 하루는 그대로 낸다 — 셈은
    바탕의 무리째 덜기(``ep_command.fit_groups``)다."""
    ep_command.fit_groups(out, [k for k in DAY_LISTS if k in out], "day", more, OUT_BYTES, INDENT, order=sorted)


def show_more(last: date, args):
    """덜어 낸 보기를 이어 볼 말 — 덜어 낸 첫날부터 끝날까지 같은 인자로."""
    return lambda cut: f"다음: {cut} 부터는 안 실었다 — show {cut} {last.isoformat()}{again_args(args)} 로 이어 본다"


def shared_books(reader, who: list | None) -> list:
    """공유받은 일정함 — ``who`` 를 주면 이름에 그 글자 가운데 하나가 든 것만. 하나도 안 걸리는 글자가 있으면 인자가 틀린 것이다."""
    books = reader.shared_books()
    if not who:
        return books
    names = [w.strip() for w in who if w.strip()]
    lost = [w for w in names if not any(w in b.name for b in books)]
    if lost:
        have = ", ".join(b.name for b in books) or "없음"
        raise Stop(EXIT_ARGS, "args", f"공유받은 일정함에 「{', '.join(lost)}」가 없다 — 있는 것: {have}. 다음: 있는 이름의 일부로 다시 준다 — "
                                      f"공유받지 않은 분이면 주소록의 사람 파일을 {ep_command.PEOPLE_FLAG} 로 주어 못 본 분으로 이름을 댄다")
    return [b for b in books if any(w in b.name for w in names)]


# 줄의 칸 → 그 칸이 찬 줄이 답에 있을 때만 붙이는 말 — 칸의 뜻을 짐작하거나 다시 묻지 않게 한다
ROW_WORDS = (
    (lambda r: "private" in r, "shared 의 줄은 누구 일정함(calendar)인지 함께 말한다"),
    (lambda r: r.get("private"), "private 이 참인 줄에는 「비공개」를 붙인다"),
    (lambda r: r.get("pending"), "pending 이 참인 줄에는 「참석 답 전」을 붙인다 — 참석 답은 여기서 하지 않는다"),
    (lambda r: r.get("pending", False) is None, "pending 이 null 인 줄은 참석 답을 읽지 못한 회의다 — 답 전이라고도 답했다고도 말하지 않는다"),
    (lambda r: r.get("meeting"), "meeting 은 참석자를 부른 일정이라는 뜻일 뿐 회의실과 무관하다"),
    (lambda r: r.get("room_booking"), "room_booking 줄은 회의실 예약이 저절로 세운 것이다 — 회의실 · 참석자 · Teams 링크는 스킬 company-meeting-room 의 mine"),
    (lambda r: r.get("keep"), "keep 이 찬 줄은 고치거나 지우지 않는다 — keep_word 를 전한다"),
)
# 답의 칸 → 그 칸이 차면 붙이는 말 — 덜 읽은 것을 사람에게 알린다
GAP_WORDS = (("shared_failed", "shared_failed 의 일정함은 못 읽었다고 말한다"),
             ("unread_rows", "unread_rows 의 일정함에는 시각을 못 읽어 여기 안 선 일정이 있다고 말한다"),
             ("holidays_failed", "공휴일을 못 읽었다고 말한다"))


def read_word(rows: list, out: dict) -> str:
    """답의 줄(``rows``)과 칸(``out``)에 실제로 선 것의 말만 잇는다 — 없는 칸은 설명하지 않는다."""
    said = [w for test, w in ROW_WORDS if any(test(r) for r in rows)] + [w for k, w in GAP_WORDS if out.get(k)]
    return ". ".join(said)


def note_word(view: dict, rows: list) -> dict:
    """미리 보기의 판 밖 덧말 ``word`` — 겹치는 줄과 못 읽은 것의 말(key 에 안 든다). 할 말이 없으면 안 단다."""
    said = read_word(rows, view)
    if said:
        view["word"] = said
    return view


NOT_SHARED = "일정함을 공유받지 않았다"
NO_NOTES = "주소록에 Notes 이름이 없어 일정함을 못 맞췄다 — 이름으로 맞추면 동명이인을 엉뚱한 일정함에 잇는다. --who 로 일정함을 고른다"
UNSEEN_WORD = ("일정함을 못 본 분({who})은 셈에 없다 — 그분이 그때 비는지는 모른다고 사람에게 말하고 그분께 직접 여쭙게 한다(공유하지 않은 "
               "일정함의 빈 때를 보는 길은 회사에서 안 쟀다).")
NOT_COUNTED = ("사람 파일 · --who 에 안 든 분(사람이 뺀 분 · 주소록이 못 찾은 분)은 셈에 없다 — 그분도 일정을 안 본 분으로 함께 댄다.")


def unseen_word(unseen: list) -> str:
    """일정함을 못 본 사람들을 사람에게 할 말 하나로 — 동명이인이 갈리게 부서를 붙인다."""
    return UNSEEN_WORD.format(who=", ".join(" · ".join(filter(None, (u.get("name"), u.get("dept")))) for u in unseen))


def people_books(reader, people) -> tuple[list, list, list]:
    """사람 파일의 사람마다 그 사람의 일정함 — (곁에 읽을 공유 일정함, 본 사람, 못 본 사람). 사람은 Notes 이름으로만 일정함에 잇는다 —
    공유 일정함 줄의 일정함을 가진 사람(``Book.owner``)이 그것이고, 이름은 동명이인이 갈라지지 않는다. 쓰는 사람 자신은 내 일정함이다.
    공유받지 않은 사람 · Notes 이름이 빈 사람은 못 본 사람으로 까닭과 함께 낸다 — 셈에서 말없이 「빈다」로 넘어가지 않게."""
    mine = ep_command.notes_key(reader.book().owner)
    by_owner: dict[str, list] = {}
    for b in reader.shared_books():                  # 한 사람이 일정함을 둘 이상 공유했으면 다 읽는다
        by_owner.setdefault(ep_command.notes_key(b.owner), []).append(b)
    books, seen, unseen = [], [], []
    for p in people:
        key = ep_command.notes_key(p.notes)
        who = {k: v for k, v in (("name", p.name), ("dept", p.dept), ("grade", p.grade)) if v}
        if key and key == mine:
            seen.append({**who, "calendar": MY_BOOK})
        elif key in by_owner:
            for b in by_owner[key]:
                seen.append({**who, "calendar": b.name})
                if b not in books:
                    books.append(b)
        else:
            unseen.append({**who, "why": NO_NOTES if not key else NOT_SHARED})
    return books, seen, unseen


def want_of(args, agenda, times: tuple[str, str] | None = None):
    """넣을 일정 한 건을 인자에서 짓는다 — 하루 종일이면 날을 그 날들의 구간으로, 회사 일정에 남는 꼴로 다듬고 못 넣는 값이면 Stop(인자).
    ``times`` 는 손이 고른 (시작, 끝) 글자다(기한 알림) — 없으면 인자의 ``--start`` · ``--end``."""
    texts = times or (args.start, args.end)
    if args.all_day:
        today = datetime.now(ep_command.SEOUL).date()
        start, end = (day_of(t, today, "하루 종일은 --start · --end 를 날로 준다") for t in texts)
        start, end = agenda.whole_days(start, end)
    else:
        start, end = (agenda.kst(t) for t in texts)
    w = agenda.Want(args.title, start, end, args.note or "", place=args.place or "", private=bool(args.private),
                    all_day=bool(args.all_day), important=bool(args.important)).cleaned()
    unfit_stop(agenda.values_unfit(w.title, w.start, w.end, span=True), w.start, w.end, WANT_UNFIT)
    return w


@dataclass(frozen=True)
class Along:
    """같은 확인에서 사람이 함께 고른 다른 한 건(``--alongside``) — 겹침에 「planned」 로 서고, 그 건이 먼저 들어 일정에 서도 이 건의
    판은 같다."""
    title: str
    start: datetime
    end: datetime

    def word(self) -> str:
        """함께 고른 건을 ``--alongside`` 로 다시 줄 글 한 줄(시작 · 끝 · 제목)."""
        return ALONG_SPLIT.join((stamp(self.start), stamp(self.end), self.title))


def alongs_of(args, agenda) -> list:
    """``--alongside`` 들 — 「시작|끝|제목」(preview 답의 alongside 그대로). 꼴이 아니면 Stop(인자) — 세션 전에 가린다."""
    out = []
    for text in getattr(args, "alongside", None) or ():
        parts = (text or "").split(ALONG_SPLIT, 2)
        if len(parts) != 3:
            raise Stop(EXIT_ARGS, "args", f"--alongside 는 「시작{ALONG_SPLIT}끝{ALONG_SPLIT}제목」 꼴이다: {text!r}. 다음: 함께 넣는 건의 preview 답 "
                                          "alongside 를 손대지 않고 준다")
        a, b = (ep_command.stamp_of(p) for p in parts[:2])
        title = agenda.clean_title(parts[2])
        if not title or b <= a:
            raise Stop(EXIT_ARGS, "args", f"--alongside 의 제목이 비었거나 끝이 시작보다 앞이다: {text!r}. 다음: preview 답 alongside 를 그대로 준다")
        out.append(Along(title, a, b))
    return out


def along_row(agenda, a: Along) -> dict:
    """겹침에 서는 함께 넣는 건 — 일정 줄과 같은 칸에 「planned」."""
    return {**time_cells(agenda, a.start, a.end), "title": a.title, "planned": True}


def landed_of(agenda, own: list, alongs: list) -> list:
    """함께 넣는 건 가운데 이미 기본 일정함(``own``)에 선 줄 — 제목 · 시작 · 끝이 같은 것만(``agenda.same_event``). 시각만 겹치는 줄을 여기
    넣으면 사람이 못 본 일정이 겹침에서 말없이 빠져 그 위에 넣는다."""
    return [e for e in own if any(agenda.same_event(e, agenda.Want(a.title, a.start, a.end)) for a in alongs)]


def plan_new(agenda, reader, w, alongs: tuple, read: tuple | None = None) -> tuple[dict, list]:
    """넣을 것 ``w`` 한 건의 판 — (보일 판 · 그 판이 읽은 기본 일정함의 줄). 바꾸지 않는다. preview 와 add 가 같은 판을 짓고, 판 전체의
    해시가 key 다 — 값이든 겹침이든 이미 있나든 보인 뒤 달라졌으면 key 가 달라진다(넣는 손은 이 판을 다시 가리지 않는다). 함께 넣는
    건(``alongs`` — ``--alongside``)은 일정에 섰든 안 섰든 겹침에 「planned」 한 줄로 서서, 그 건을 먼저 넣어도 이 판이 그대로다 — 그 건과
    겹친다는 것은 확인 때 이미 보였다. ``read`` 는 부른 쪽이 이미 읽은, ``w`` 가 드는 하루의 내 일정함 전부(``mine_between`` 의 답)다 —
    주면 다시 묻지 않는다."""
    mine, side_failed = read or reader.mine_between(w.day, w.last_day)   # 겹침은 내 일정함 전부(기본 · Teams)에서 본다
    own = [e for e in mine if not e.calendar]                     # 넣을 자리(기본 일정함)의 줄
    same, landed, clash, planned = new_state(agenda, w, alongs, mine, own)
    view = new_view(agenda, w, same, clash, planned, side_failed)
    keyed(view)
    if not w.all_day:                    # 판 밖의 덧말 — 같은 확인에서 함께 넣을 다음 건의 --alongside 에 그대로 준다
        view["alongside"] = along_word(w)
    note_unread(view, reader)
    return view, own


def new_state(agenda, w, alongs: list, mine: list, own: list) -> tuple[object, list, list, list]:
    """새 일정의 판 셈 — (이미 있는 같은 일정이나 None, 이미 선 함께 넣는 건, 겹침의 일정 줄, 겹치는 함께 넣는 건). 겹침은 내 일정함
    전부(``mine``)에서, 이미 있나 · 이미 선 함께 넣는 건은 넣을 자리(기본 일정함 ``own``)에서만 본다."""
    same = agenda.already_in(own, w)
    landed = landed_of(agenda, own, alongs)
    clash = [e for e in mine if e.overlaps(w.start, w.end) and e is not same and e not in landed]
    planned = [a for a in alongs if a.start < w.end and w.start < a.end]
    return same, landed, clash, planned


def new_view(agenda, w, same, clash: list, planned: list, side_failed: list) -> dict:
    """새 일정의 보일 판 — 넣을 값 · 이미 있나 · 겹침 · 못 읽은 곁 일정함. 열쇠는 아직 없다."""
    when = (f"하루 종일({w.day.isoformat()}" + (f" ~ {w.last_day.isoformat()})" if w.last_day != w.day else ")") if w.all_day
            else agenda.clock_span(w.start, w.end))
    view = {"state": "already" if same else "ready", "title": w.title, "note": w.note, "day": w.day.isoformat(),
            "weekday": weekday_of(w.day), "when": when,
            "start": w.day.isoformat() if w.all_day else stamp(w.start),
            "end": w.last_day.isoformat() if w.all_day else stamp(w.end),
            "visibility": agenda.PRIVATE if w.private else agenda.VISIBILITY,
            "already": row(agenda, same) if same else None,
            "clash": [row(agenda, e) for e in clash] + [along_row(agenda, a) for a in planned]}
    for k, v in (("place", w.place), ("all_day", w.all_day), ("important", w.important)):
        if v:
            view[k] = v
    if w.all_day:
        view["last_day"], view["last_weekday"] = w.last_day.isoformat(), weekday_of(w.last_day)
    if side_failed:
        view["shared_failed"] = failed_rows(side_failed)
    return view


def along_word(w) -> str:
    """넣을 일정을 다음 건의 ``--alongside`` 꼴 「시작|끝|제목」 으로."""
    return Along(w.title, w.start.astimezone(ep_command.SEOUL), w.end.astimezone(ep_command.SEOUL)).word()


def note_unread(view: dict, reader) -> None:
    """시각을 못 읽어 뺀 줄이 있으면 판 밖의 덧말 ``unread_rows`` 로 단다(key 에 안 든다) — 그 일정은 겹침에 안 보인다. 고칠 판은 같은
    일정함을 두 번 읽기도 해 같은 줄은 한 번만 댄다."""
    if reader.unread:
        view["unread_rows"] = unread_rows(list(dict.fromkeys(reader.unread)))


def failed_rows(failed: list) -> list:
    """못 읽은 곁 일정함 (이름, 까닭) 들을 답의 ``shared_failed`` 줄로."""
    return [{"calendar": n, "message": m} for n, m in failed]


def change_of(args, agenda):
    """고칠 칸(제목 · 장소 · 시작 · 끝)을 인자에서 짓는다 — 회사 일정에 남는 꼴로 다듬는다."""
    return agenda.Change(title=args.title, place=args.place, start=agenda.kst(args.start) if args.start else None,
                         end=agenda.kst(args.end) if args.end else None).cleaned()


def plan_edit(args, agenda, reader, asked: "Asked") -> tuple[dict, tuple | None]:
    """내 일정 한 건을 고칠 판 — (보일 판, 고칠 것). 판은 지금 값 · 바뀔 값 · 새 시각의 겹침 · 고칠 수 있나다. 바꾸지 않는다. preview 와
    edit 가 같은 판을 짓고 그 해시가 key 다 — 보인 뒤 그 줄 · 장소 · 겹침이 바뀌었으면 key 가 달라진다(고치는 손은 이 판을 다시 가리지
    않는다). 보인 줄이 그대로인데 바꿀 값을 이미 다 들었으면 already 다 — 장소만 고친 뒤 같은 부름을 다시 받은 판이다. 고칠 것은
    ``agenda.edit`` 에 넘길 (손잡이, 지금 줄, 한 건, 바꿀 칸)이고, 열쇠 없는 판(바뀜 · 없음 · already)이면 None 이다."""
    day = asked.seen.day
    own = reader.between(day, day)       # 보인 줄의 그날 기본 일정함 — 같은 날로 옮기면 겹침도 이 줄로 본다
    state, hit = agenda.locate(own, asked.seen)
    if state:
        return lost_view(agenda, state, hit), None
    c = asked.change
    doc = row_doc(reader, hit)
    start, end = agenda.new_times(hit, c)
    unfit_stop(agenda.values_unfit(agenda.new_title(hit, c), start, end, span=c.moves), start, end, EDIT_UNFIT)
    refuse = agenda.row_refusal(hit, c) or agenda.doc_refusal(doc)
    if not refuse and agenda.change_holds(hit, doc.place if doc else None, c):   # 장소만 고친 뒤 다시 받은 부름도 줄의 지문은 그대로다
        return {"state": "already", "event": row(agenda, hit)}, None
    clash, side_failed = edit_clashes(agenda, reader, hit, start, end, (day, own)) if not refuse and c.moves else ([], [])
    view = keyed(edit_view(agenda, hit, doc, c, start, end, refuse, clash, side_failed))
    note_unread(view, reader)
    return view, (asked.seen, hit, doc, c)


def lost_view(agenda, state: str, hit) -> dict:
    """보인 줄이 바뀌었거나 그날에 없을 때의 판 — 이 명령의 끝 낱말(moved · gone)과 지금 그 줄(없으면 None). 열쇠는 없다."""
    return {"state": EDITED_STATE[state], "event": row(agenda, hit) if hit else None}


def row_doc(reader, hit):
    """이 줄의 한 건 문서 — 줄에 문서 열쇠가 없으면 None(그 줄은 ``agenda.doc_refusal`` 이 고치지 않는 까닭으로 가른다)."""
    return reader.detail(hit.unid) if hit.unid else None


def edit_clashes(agenda, reader, hit, start: datetime, end: datetime, read: tuple) -> tuple[list, list]:
    """고친 시각에 겹치는 일정 줄(그 일정 자신은 빼고)과 못 읽은 곁 일정함의 (이름, 까닭) — 겹침은 내 일정함 전부에서 본다. ``read`` 는
    이미 읽은 (날, 그날 기본 일정함의 줄)이다 — 고친 시각이 그 하루 안이면 기본 일정함을 다시 안 묻는다."""
    first, last = agenda.kst_day(start), agenda.kst_day(end - timedelta(microseconds=1))
    day, own = read
    mine, side_failed = reader.mine_between(first, last, own if first == last == day else None)
    return [e for e in mine if e.overlaps(start, end) and e.event_id != hit.event_id], side_failed


# 값이 안 서는 까닭(agenda.values_unfit)마다 멈춤 말 — 넣을 판은 제목부터, 고칠 판은 시각부터 댄다(차례가 말의 차례다)
WANT_UNFIT = {"no_title": "제목이 비었다(보이지 않는 글자만 들었다). 다음: 사람에게 보일 제목을 --title 로 준다",
              "backwards": "끝({end})이 시작({start})보다 앞이거나 같다. 다음: 끝을 시작 뒤로 준다"}
EDIT_UNFIT = {"backwards": "옮길 끝({end})이 시작({start})보다 앞이거나 같다. 다음: 시작만 주면 길이를 지켜 옮긴다 — 끝을 주려면 시작 뒤로 준다",
              "no_title": "제목을 비울 수는 없다. 다음: 바꿀 제목을 --title 로 준다 — 제목을 안 바꾸면 --title 을 뺀다"}


def unfit_stop(unfit: tuple, start: datetime, end: datetime, words: dict) -> None:
    """값이 안 서는 까닭이 있으면 ``words`` 의 차례로 첫 까닭의 말을 Stop(인자)으로 — 다 서면 지나간다. 말이 없는 까닭이면(손의 까닭
    이름이 바뀌었다) 그 이름을 대며 멈춘다 — 말없이 지나가면 미리 보기가 안 서는 값을 받는다."""
    if not unfit:
        return
    first = next((k for k in words if k in unfit), None)
    if first is None:
        raise Stop(EXIT_TOOL, "tool", f"값이 안 서는 까닭({', '.join(unfit)})의 말이 없다 — 일정 손과 명령의 판이 어긋났다. 다음: 설치를 다시 돌린다")
    raise Stop(EXIT_ARGS, "args", words[first].format(start=stamp(start), end=stamp(end)))


def edit_view(agenda, hit, doc, c, start: datetime, end: datetime, refuse: str, clash: list, side_failed: list) -> dict:
    """고칠 판 — 지금 값(``was``) · 바뀔 값(``becomes``) · 새 시각의 겹침 · 거절이면 까닭과 그 말 · 못 읽은 곁 일정함. 열쇠는 아직 없다."""
    was = {"title": hit.title, "place": doc.place if doc else "", **time_cells(agenda, hit.start, hit.end, hit.when())}
    becomes = {"title": agenda.new_title(hit, c), "place": c.place if c.place is not None else was["place"],
               **time_cells(agenda, start, end, hit.when() if hit.all_day else "")}
    view = {"state": "refused" if refuse else "ready", "was": was, "becomes": becomes, "clash": [row(agenda, e) for e in clash]}
    if refuse:
        view.update(refused_answer(refuse))
    if side_failed:
        view["shared_failed"] = failed_rows(side_failed)
    return view


# 응답 칸의 낱말 → 사람에게 할 말. 빈 칸은 못 맞춘 것이다 — 답했다고도 답 전이라고도 안 센다
RESPONSE_WORDS = {"accepted": "참석", "declined": "불참", "tentative": "미정", "needsAction": "답 전", "": "응답을 못 읽은 분"}


def detail_of(agenda, reader, unid: str) -> dict:
    """일정 한 건의 답 — 줄에 안 오는 칸. 사람 칸은 이름 · 메일 · 응답 · 한마디."""
    d = reader.detail(unid)
    people = lambda xs: [{k: v for k, v in {"name": x.name, "email": x.email, "response": x.response,   # noqa: E731
                                            "comment": x.comment}.items() if v} for x in xs]
    out = {"id": d.unid, "title": d.title, "place": d.place, "note": d.note, "attendees": people(d.attendees),
           "references": people(d.references), "meeting_url": d.meeting_url, "organizer": d.organizer,
           "private": d.visibility == agenda.PRIVATE}
    got = collections.Counter(x.response for x in d.attendees)
    said = [f"{RESPONSE_WORDS.get(r, r)} {n}" + (f"({r})" if r else "") for r, n in got.items()]
    out["word"] = (f"참석자 {len(d.attendees)} 명({' · '.join(said)})" if d.attendees else "참석자 없음") + \
        (f" · 참조 {len(d.references)} 명" if d.references else "") + (" · Teams 링크가 있다" if d.meeting_url else "") + \
        ". 참석 답 · 참석자 바꾸기는 여기서 하지 않는다"
    return out


FIND_SPAN_DAYS = 366                      # 기간을 안 준 찾기가 오늘 앞뒤로 보는 날 수 — 오늘 앞뒤로 이만큼(화면 상세검색은 올해 하나다)


def find_around(day: date) -> tuple[date, date]:
    """그 날 앞뒤 ``FIND_SPAN_DAYS`` 의 (첫날, 끝날) — 오늘이면 찾기의 기본 기간이다."""
    return day - timedelta(days=FIND_SPAN_DAYS), day + timedelta(days=FIND_SPAN_DAYS)


def find_span(args, today: date) -> tuple[date, date] | None:
    """찾기의 인자 — 본문 낱말(--text)이면 None, 칸 조건이면 (첫날, 끝날). 안 준 쪽은 기본 기간의 끝이고, 준 날이 그 밖이면 준 날에서
    ``FIND_SPAN_DAYS`` 만큼이다. 세션 없이 가린다 — 섞인 조건 · 빈 조건 · 틀린 날 · 거꾸로 선 기간은 Stop(인자)."""
    if args.text:
        if any((args.title, args.place, args.note, args.attendee, args.since, args.until)):
            raise Stop(EXIT_ARGS, "args", "--text 는 홀로 준다(칸 조건 · 기간과 섞지 않는다). 다음: 낱말로 찾으면 --text 만, 칸 · 기간으로 찾으면 "
                                          "--title · --place · --note · --attendee · --from · --to 만 준다")
        return None
    if not any((args.title, args.place, args.note, args.attendee)):
        raise Stop(EXIT_ARGS, "args", "찾을 것이 없다. 다음: --text 낱말 · --title · --place · --note · --attendee 가운데 하나는 준다")
    since = day_of(args.since, today, "찾기의 기간") if args.since else None
    until = day_of(args.until, today, "찾기의 기간") if args.until else None
    around = find_around(today)
    first = since or (min(around[0], find_around(until)[0]) if until else around[0])
    last = until or (max(around[1], find_around(since)[1]) if since else around[1])
    if last < first:
        raise Stop(EXIT_ARGS, "args", f"--to({last})가 --from({first})보다 앞이다. 다음: 둘을 맞바꿔 --from <첫날> --to <끝날> 차례로 준다")
    return first, last


TEAMS_SKIPPED = ("Teams 일정함(회의실 예약이 드는 곳)은 줄에 장소 · 설명 · 참석자 칸이 안 와 이 조건으로는 안 봤다 — 회의실 예약은 스킬 "
                 "company-meeting-room 의 mine 이 회의실 · 참석자와 함께 낸다. ")
# 찾기의 말 — 어떻게 찾았나(find_main 의 낱말)마다 기본 일정함의 말과, Teams 일정함을 읽었을 때 그 기간의 말
FOUND_HOW = {"text": "본문 낱말로 찾았다 — 지난 해 일정도 든다. ",
             "fields": "칸 조건으로 찾았다 — 기본 일정함의 줄은 끝 시각이 안 온다(시각은 event 나 show 그날로 본다). "}
TEAMS_READ = {how: f"Teams 일정함(회의실 예약이 드는 곳)은 제목으로 {span} 안에서 찾았다 — 그 줄은 calendar 가 붙는다. "
              for how, span in (("text", "오늘 앞뒤 1 년"), ("fields", "같은 기간"))}
# 찾기가 곁 일정함(Teams)을 어떻게 했나 — 읽었다 · 조건 때문에 안 읽었다 · 곁 일정함이 없다. 찾기의 말이 이 낱말로만 가른다
SIDE_READ, SIDE_SKIPPED, SIDE_NONE = "read", "skipped", "none"
FIND_NEXT = ". 다음: 장소 · 참석자는 event <id>, 고치기 · 지우기는 show <그날> 의 handle 로"
FIND_NONE = (". 0 건은 글자가 맞는 일정이 없다는 뜻이다 — 다른 말로 적혔을 수 있다(「워크숍」 · 「워크샵」). 다음: 더 짧은 말 · 다른 말로 다시 찾고, 그래도 없으면 "
             "show <첫날> <끝날> 로 그 무렵 일정을 받아 제목을 읽고 뜻으로 고른다")


def side_found(args, agenda, reader, span, today: date) -> tuple[list, list, str]:
    """찾기의 Teams 일정함 쪽 — 찾기 화면은 그 일정함을 안 찾아(회사에서 잼 · 0 건), show · preview 가 겹침을 볼 때 읽는 일정 목록을
    기간째 읽고 제목으로 거른다. 줄에 장소 · 설명 · 참석자가 안 와 그 조건이 들면 안 읽는다. (걸린 줄, 못 읽은 일정함의 (이름, 까닭),
    어떻게 했나 — ``SIDE_READ`` · ``SIDE_SKIPPED`` · ``SIDE_NONE``). 곁 일정함은 여기서 한 번만 받는다."""
    books = reader.side_books()
    word = squash(agenda.clean_title(args.text or args.title or ""))
    if not books:
        return [], [], SIDE_NONE
    if any((args.place, args.note, args.attendee)) or not word:
        return [], [], SIDE_SKIPPED
    first, last = span or find_around(today)
    # 한 일정함이 안 읽혀도 기본 일정함의 찾기는 낸다 — 못 읽은 것은 이름으로 알린다
    rows, lost = agenda.read_each(books, lambda b: reader.between(first, last, b))
    return [e for e in rows if word in squash(agenda.clean_title(e.title))], [(b.name, str(exc)) for b, exc in lost], SIDE_READ


def find_of(args, agenda, reader, today: date, span: tuple[date, date] | None) -> dict:
    """찾기 — 본문 낱말(--text) 이나 칸 조건(--title · --place · --note · --attendee · 기간 ``span`` — 세션 앞 거름 ``find_span`` 의 답). 내
    기본 일정함과, 제목으로는 Teams 일정함(``side_found``)도."""
    got, how = find_main(args, reader, span)
    side, failed, side_state = side_found(args, agenda, reader, span, today)
    rows = found_rows(agenda, got, side, how)
    out = found_answer(rows, find_word(how, side_state) + (FIND_NEXT if rows else FIND_NONE), failed)
    note_unread(out, reader)
    out["word"] = ". ".join(filter(None, (out["word"], read_word(rows, out))))
    fit_days(out, find_more(args, span, out))
    return out


def find_more(args, span, out: dict):
    """덜어 낸 찾기를 이어 볼 말 — 칸 조건이면 같은 조건으로 덜어 낸 첫날부터, 본문 낱말은 기간을 못 받아 좁혀 찾는 길을 댄다."""
    def word(cut: str) -> str:
        head = f"다음: {cut} 부터는 안 실었다(찾은 {out['count']} 건 가운데 {len(out['found'])} 건) — "
        if span is None:
            return head + f'제목에 든 낱말이면 find --title "{args.text}" --from {cut} 로 이어 보고, 아니면 낱말을 좁혀 다시 찾는다'
        fields = "".join(f' --{k} "{getattr(args, k)}"' for k in ("title", "place", "note", "attendee") if getattr(args, k))
        return head + f"find{fields} --from {cut} --to {span[1].isoformat()} 로 이어 본다"
    return word


def found_answer(rows: list, word: str, failed: list) -> dict:
    """찾기의 답 — 찾은 줄 · 찾은 줄 수(``count`` — 답 크기에 맞춰 줄을 덜어도 찾은 수다) · 말, 못 읽은 일정함이 있으면 그 줄."""
    out = {"found": rows, "count": len(rows), "word": word}
    if failed:
        out["shared_failed"] = failed_rows(failed)
    return out


def find_main(args, reader, span) -> tuple[list, str]:
    """기본 일정함 찾기 — (걸린 줄, 어떻게 찾았나 ``text`` · ``fields``). 본문 낱말은 기간 없이, 칸 조건은 그 기간에서."""
    if span is None:
        return reader.search_text(args.text), "text"
    return reader.search(title=args.title or "", place=args.place or "", note=args.note or "", attendee=args.attendee or "",
                         first=span[0], last=span[1]), "fields"


def found_rows(agenda, got: list, side: list, how: str) -> list:
    """찾은 줄 — 기본 일정함의 줄에 Teams 쪽의 새 줄을 더해 시작 차례로. 끝 시각은 그 줄에 끝이 올 때만 싣는다."""
    have = {agenda.event_key(e) for e in got}
    rows = []
    for e in sorted(got + [e for e in side if agenda.event_key(e) not in have], key=lambda e: (e.start, e.title)):
        r = {"day": e.day.isoformat(), "weekday": weekday_of(e.day), "start": stamp(e.start), "title": e.title,
             "id": e.unid, "meeting": e.meeting, "repeat": e.repeat, "all_day": e.all_day,
             "pending": e.pending}
        if (how == "text" or e.calendar) and e.end > e.start:   # Teams 일정함의 줄은 일정 목록에서 와 끝 시각이 든다
            r["end"] = stamp(e.end)
        if e.calendar:
            r["calendar"] = e.calendar
        rows.append(r)
    return rows


def find_word(how: str, side: str) -> str:
    """찾기의 말 — 어떻게 찾았나(``text`` · ``fields``) · Teams 일정함을 어떻게 했나(``side_found`` 의 낱말 — 읽었으면 그 기간, 조건 때문에
    안 읽었으면 그 까닭, 곁 일정함이 없으면 말이 없다)."""
    return (FOUND_HOW[how] + {SIDE_READ: TEAMS_READ[how], SIDE_SKIPPED: TEAMS_SKIPPED, SIDE_NONE: ""}[side]).rstrip(". ")


def holidays_of(reader, agenda, first: date, last: date) -> tuple[dict, str]:
    """공휴일 {날: 이름} 과 못 읽은 까닭 — 못 읽어도 보기는 선다. 끊긴 세션 꼴(공용 DB 가 다른 곳으로 보냄)도 못 읽은 것으로 낸다 —
    일정은 이미 읽혔으니 보기를 막지 않는다."""
    try:
        return reader.holidays(first, last), ""
    except agenda.CalendarError as exc:
        return {}, str(exc)


def show_days(args, today: date) -> tuple[date, date]:
    """show 의 첫날 · 끝날 — 첫날을 안 주면 오늘 · 내일, 첫날만 주면 그 하루. 꼴이 아니거나 끝날이 첫날보다 앞이면 Stop(인자)."""
    first = day_of(args.first or "오늘", today, "show 의 날")
    last = day_of(args.last, today, "show 의 날") if args.last else (first + timedelta(days=1) if not args.first else first)
    if last < first:
        raise Stop(EXIT_ARGS, "args", f"끝날({last})이 첫날({first})보다 앞이다. 다음: show <첫날> <끝날> 차례로 준다")
    return first, last


# ── 모두 비는 때 ────────────────────────────────────────────────────────────────────────────────
def hours_of(text: str) -> tuple[time, time] | None:
    """「HH:MM-HH:MM」 → (처음, 끝) 시각 — 꼴이 아니거나 없는 시각이면 None. 앞뒤 차례는 안 본다."""
    found = HOURS_FORM.match(text)
    try:
        return tuple(datetime.strptime(t, "%H:%M").time() for t in found.groups()) if found else None
    except ValueError:
        return None


WORK_SPAN = hours_of(WORK_HOURS)          # 근무 구간 — 모두 비는 때의 기본 · 곁의 비는 때 · 기한 알림 자리가 다 이것을 쓴다


def free_window(args) -> tuple[time, time] | None:
    """show 의 --free · --hours — (하루의 처음, 끝) 이나 --free 가 없으면 None. 틀렸으면 Stop(인자)."""
    if args.free is None:
        if args.hours:
            raise Stop(EXIT_ARGS, "args", "--hours 는 --free 와 함께 준다 — 다음: show … --free <분> --hours HH:MM-HH:MM")
        return None
    if args.free <= 0:
        raise Stop(EXIT_ARGS, "args", "--free 는 1 분 이상으로 준다. 다음: 함께 비어야 할 길이(분 — 회의 한 시간이면 60)를 준다")
    span = hours_of(args.hours) if args.hours else WORK_SPAN
    if span is None or span[1] <= span[0]:
        raise Stop(EXIT_ARGS, "args", f"--hours 는 「HH:MM-HH:MM」(서울 · 앞이 뒤보다 이르게)으로 준다: {args.hours!r}. 다음: 오후면 13:00-18:00 처럼 준다")
    return span


def busy_of(agenda, e) -> tuple[tuple[datetime, datetime] | None, str]:
    """일정 줄 하나를 모두 비는 때의 셈에 어떻게 넣나 — (바쁜 구간이나 None, 시각을 짐작했으면 그 까닭). 줄이 실제로 드는 것만
    쓴다(``references/SOURCES.md``): 시각이 온 줄은 그 시각대로 — 참석 답 전 초대 · Teams · 비공개로 든 남의 일정(제목 · 시각이 그대로
    온다)도 바쁘다. 하루 종일 · 여러 날 줄의 꼴은 안 쟀다 — 그날(들) · 시작부터 끝까지 내내 바쁜 것으로 세고 까닭을 단다. 끝이 시작과
    같은 줄은 길이를 몰라 안 세고 까닭을 단다 — 셈에서 말없이 빠지지 않게."""
    if e.all_day:
        first, last = agenda.kst_day(e.start), agenda.kst_day(e.end)
        if e.end > e.start and e.end.astimezone(agenda.KST).time() == time(0):
            last -= timedelta(days=1)                      # 다음 날 0 시에 끝나는 꼴 — 그 날은 안 든다
        last = max(first, last)
        span = (datetime.combine(first, time(0), agenda.KST), datetime.combine(last + timedelta(days=1), time(0), agenda.KST))
        if first == last:                                  # 하루짜리는 그날 00:00:30 ~ 23:59:59 로 온다(회사에서 잼) — 그날 내내 바쁘다
            return span, ""
        return span, f"여러 날 하루 종일 일정이다 — 줄의 꼴을 {UNMEASURED}. 그날들 내내 바쁜 것으로 셌다"
    if e.end <= e.start:
        return None, "끝이 시작과 같은 줄이다 — 길이를 몰라 바쁜 때로 안 셌다"
    if agenda.kst_day(e.start) != agenda.kst_day(e.end - timedelta(microseconds=1)):
        return (e.start, e.end), f"여러 날에 걸친 일정이다 — 줄의 꼴을 {UNMEASURED}. 시작부터 끝까지 내내 바쁜 것으로 셌다"
    return (e.start, e.end), ""


def next_step(t: datetime) -> datetime:
    """``t`` 뒤(같으면 그대로)의 첫 ``SLOT_STEP_MINUTES`` 눈금 — 초가 남으면 다음 분부터 센다."""
    whole = t.replace(second=0, microsecond=0)
    if whole < t:
        whole += timedelta(minutes=1)
    return whole + timedelta(minutes=-whole.minute % SLOT_STEP_MINUTES)


def free_of(agenda, events: list, first: date, last: date, minutes: int, hours: tuple[time, time], now: datetime,
            counted: list, failed: list, unread: list, holidays: dict | None = None, holidays_failed: str = "",
            unseen: list | None = None) -> dict:
    """읽은 일정함 전부가 ``minutes`` 분 이상 함께 비는 때 — 평일마다 ``hours`` 안에서, 지난 시각은 빼고. 바쁜 구간은 ``busy_of`` 가
    정하고 틈은 ``ep_command.gaps_of`` 가 센다. 시각을 짐작한 줄 · 못 읽은 일정함 · 시각을 못 읽어 뺀 줄 · 일정함을 못 본 사람(``unseen`` —
    ``people_books``)은 답에 달고 ``word`` 가 사람에게 그렇다고 말하라 이른다 — 셈에서 말없이 「빈다」로 넘어가지 않게."""
    spans, doubt = busy_spans(agenda, events)
    weekend, off, open_days = split_days(first, last, holidays or {})
    windows = windows_of(agenda, open_days, hours, now)
    need = timedelta(minutes=minutes)
    slots = slots_in(spans, windows, need)
    out = {"minutes": minutes, "hours": hours_label(hours), "counted": counted, "slots": slot_rows(agenda, slots)}
    # 고른 구간에 없으면 같은 날(들)의 근무 구간 안 다른 비는 때 — 사람이 「없다」 뒤에 바로 다른 때를 고르게. 짓는 것은 없다: 같은 셈을 넓은 구간에
    nearby = []
    if not slots and narrower_than_work(hours):
        nearby = slots_in(spans, windows_of(agenda, open_days, WORK_SPAN, now), need)
        out["nearby"] = slot_rows(agenda, nearby)
    assumed = assumed_rows(agenda, doubt, windows)
    if assumed:
        out["assumed"] = assumed
    if weekend:
        out["weekend"] = weekend
    if off:
        out["holidays"] = off
    if unseen:
        out["unseen"] = unseen
    unlooked = "" if windows else "그 구간이 이미 지나" if open_days else "물은 날이 다 주말 · 공휴일이라"
    out["word"] = free_word(counted, out["hours"], minutes, len(slots), len(nearby), off, bool(holidays_failed), failed, unseen,
                            bool(unread), bool(assumed), unlooked)
    return out


def slots_in(spans: list, windows: list, need: timedelta) -> list:
    """구간들 안에서 바쁜 구간(``spans``)을 피해 ``need`` 이상 비는 (시작, 끝) — 틈은 ``ep_command.gaps_of`` 가 센다."""
    return [g for lo, hi in windows for g in gaps_of(spans, lo, hi, need)]


def hours_label(hours: tuple[time, time]) -> str:
    """하루의 구간 「HH:MM–HH:MM」."""
    return f"{hours[0]:%H:%M}–{hours[1]:%H:%M}"


def narrower_than_work(hours: tuple[time, time]) -> bool:
    """고른 구간이 근무 구간(``WORK_SPAN``)보다 좁은가 — 좁으면 곁의 비는 때를 더 볼 자리가 있다."""
    return WORK_SPAN[0] < hours[0] or hours[1] < WORK_SPAN[1]


def busy_spans(agenda, events: list) -> tuple[list, list]:
    """줄마다의 바쁜 구간(``busy_of``)과 시각을 짐작한 줄 (줄, 구간, 까닭) — 셈에 넣을 것과 사람에게 달 것."""
    spans, doubt = [], []
    for e in events:
        span, why = busy_of(agenda, e)
        if span:
            spans.append(span)
        if why:
            doubt.append((e, span, why))
    return spans, doubt


def split_days(first: date, last: date, holidays: dict) -> tuple[list, list, list]:
    """구간의 날을 가른다 — (주말 날 글자, 공휴일 줄, 비는 때를 찾을 평일)."""
    weekend, off, open_days = [], [], []
    day = first
    while day <= last:
        if day.weekday() in ep_command.WEEKEND:
            weekend.append(day.isoformat())
        elif day in holidays:
            off.append(holiday_row(day, holidays[day]))
        else:
            open_days.append(day)
        day += timedelta(days=1)
    return weekend, off, open_days


def windows_of(agenda, open_days: list, span: tuple[time, time], now: datetime) -> list:
    """평일마다 하루의 구간 ``span`` — 지난 시각은 지금 뒤 첫 눈금(``next_step``)부터. 남는 구간이 없는 날은 뺀다."""
    out = []
    for d in open_days:
        lo = max(datetime.combine(d, span[0], agenda.KST), next_step(now.astimezone(agenda.KST)))
        hi = datetime.combine(d, span[1], agenda.KST)
        if lo < hi:
            out.append((lo, hi))
    return out


def slot_rows(agenda, found: list) -> list:
    """비는 때 (시작, 끝) 들을 답의 줄로."""
    return [{**time_cells(agenda, a, b), "minutes": int((b - a).total_seconds() // 60)} for a, b in found]


def assumed_rows(agenda, doubt: list, windows: list) -> list:
    """시각을 짐작한 줄 가운데 찾은 구간에 닿는 것만 — 답의 줄과 까닭."""
    def touches(e, span) -> bool:
        a, b = span or (e.start, e.start)
        return any((a < hi and lo < b) if span else lo <= a < hi for lo, hi in windows)
    return [{**{k: v for k, v in row(agenda, e).items() if k in ("day", "when", "title", "calendar")}, "why": why}
            for e, span, why in doubt if touches(e, span)]


def free_word(counted: list, hours: str, minutes: int, slots: int, nearby: int, off: list, holidays_failed: bool, failed: list,
              unseen: list | None, unread: bool, assumed: bool, unlooked: str) -> str:
    """모두 비는 때의 말 — 셈의 칸마다 한 문장(비는 때 · 곁 · 공휴일 · 공휴일 못 읽음 · 못 읽은 일정함 · 못 본 분 · 못 읽은 줄 ·
    짐작한 줄)과 다음 걸음. ``unlooked`` 는 찾을 구간이 하나도 없던 까닭이다 — 차면 「없다」가 아니라 「안 봤다」고 한다. 셈하지 않는다."""
    if unlooked:
        said = [f"{unlooked} 비는 때를 안 봤다 — 모두 비는 때가 없다는 뜻이 아니다(평일 {hours} 안에서 지금 뒤만 본다).", NOT_COUNTED]
    else:
        left_out = "주말 · 지난 시각" if holidays_failed else "주말 · 공휴일 · 지난 시각"
        said = [f"{', '.join(counted)} 의 일정을 견줘 평일 {hours} 안에서 {minutes} 분 이상 함께 비는 때 {slots} 곳"
                + ("" if slots else " — 그 구간에 모두 비는 때가 없다") + f"({left_out}은 뺐다).",
                NOT_COUNTED]
    if nearby:
        said.append(f"같은 날 근무 구간({WORK_HOURS}) 안의 다른 비는 때 {nearby} 곳이 nearby 에 있다 — {'「안 봤다」' if unlooked else '「없다」'} 와 함께 사람에게 보이고 고르게 한다.")
    elif unlooked:
        said.append("다음: 평일이 들게 날을 넓혀(show <첫날> <끝날> … --free) 다시 본다 — 꼭 그날이어야 하면 그날의 일정 줄을 보이고 사람이 고르게 한다.")
    elif not slots:
        said.append("다음: 날을 넓혀(show <첫날> <끝날> … --free) 다시 보거나, 길이(--free 분)를 줄여도 되는지 사람에게 여쭌다 — 비는 때를 짓지 않는다.")
    if off:
        said.append(f"공휴일({', '.join(h['day'] + ' ' + h['name'] for h in off)})은 뺐다 — 사람에게 그렇다고 말한다.")
    if holidays_failed:
        said.append("공휴일 목록을 못 읽어 공휴일을 안 뺐다 — 고른 날이 공휴일인지 사람에게 확인받는다.")
    if failed:
        said.append(f"못 읽은 일정함({', '.join(f['calendar'] for f in failed)})은 셈에 없다 — 그분의 일정은 안 견줬다고 말한다.")
    if unseen:
        said.append(unseen_word(unseen))
    if unread:
        said.append("시각을 못 읽어 뺀 줄이 있다(unread_rows) — 그 일정함에 셈에 없는 일정이 있을 수 있다고 말한다.")
    if assumed:
        said.append("assumed 의 줄은 시각을 짐작해 셌다 — 그 줄과 까닭을 함께 말하고 사람이 바로잡게 한다.")
    if slots or nearby:
        said.append("다음: 사람에게 고르게 하고, 고른 때의 start · end 로 회의실을 찾는다(스킬 company-meeting-room 의 free --start --end).")
    return " ".join(said)


def due_of(text: str, today: date) -> tuple[date, datetime | None]:
    """--due 의 (날, 마감 시각이나 None) — 「<날> HH:MM」 이면 시각이 있는 기한, 날만이면 없는 기한. 꼴이 아니면 Stop(인자) — 세션 전에 가린다."""
    try:
        at = ep_command.stamp_of(text)
        return at.date(), at
    except Stop:
        pass
    return day_of(text, today, "--due 는 날이나 「<날> HH:MM」 으로 준다"), None


def due_span(agenda, reader, now: datetime, due: tuple, alongs: tuple) -> tuple[datetime, datetime, str, tuple | None]:
    """기한 알림의 (시작, 끝, 어떻게 골랐나, 자리를 고르며 읽은 그날 내 일정함 전부 — 안 읽었으면 None). 시각이 있는 기한은 그 시각에
    끝나는 ``REMINDER_MINUTES`` 분이고 아무것도 안 읽는다(이미 지난 시각이면 Stop(인자)). 시각이 없는 기한은 그날
    ``WORK_HOURS`` 안(오늘이면 지금 뒤 첫 눈금부터)에서 내 일정함 전부와 함께 넣는 건(``--alongside``)이 비운 첫 ``REMINDER_MINUTES`` 분이고,
    빈 곳이 없으면 그 구간의 첫 자리다 — 겹침은 판의 clash 가 보인다. 하루 종일 알림으로 넣지 않는다 — 하루 종일 줄은 다 비는 때의 셈에서
    그날을 통째로 막는다(``busy_of``)."""
    day, at = due
    length = timedelta(minutes=REMINDER_MINUTES)
    if at is not None:
        if at <= now:
            raise Stop(EXIT_ARGS, "args", DUE_AT_PAST.format(at=stamp(at), weekday=weekday_of(day)))
        return at - length, at, DUE_HOW["at"], None
    window = due_window(agenda, day, now, length)
    read = reader.mine_between(day, day)
    spans = busy_spans(agenda, read[0])[0] + [(a.start, a.end) for a in alongs]
    gaps = slots_in(spans, [window], length)
    if gaps:
        return gaps[0][0], gaps[0][0] + length, DUE_HOW["gap"], read
    return window[0], window[0] + length, DUE_HOW["first"], read


# 기한 알림 자리를 어떻게 골랐나 — preview 답의 due.how
DUE_HOW = {"at": f"마감 시각에 끝나는 {REMINDER_MINUTES}분 알림",
           "gap": f"마감 시각이 없어 그날 {WORK_HOURS} 의 첫 빈 {REMINDER_MINUTES}분",
           "first": f"마감 시각이 없고 그날 {WORK_HOURS} 에 빈 {REMINDER_MINUTES}분이 없어 첫 자리 — 겹치는 일정은 clash 를 보인다"}
DUE_ASK = "이미 지났다 — 알림 자리가 없다. 다음: 사람에게 알림을 언제 둘지 여쭙고 --start · --end 로 준다"
DUE_PAST = "{day}({weekday})의 근무 구간(" + WORK_HOURS + ")이 " + DUE_ASK
DUE_AT_PAST = "마감 시각({at} · {weekday})이 " + DUE_ASK


def due_window(agenda, day: date, now: datetime, length: timedelta) -> tuple[datetime, datetime]:
    """기한 날의 알림을 찾을 근무 구간 — 지난 시각은 지금 뒤 첫 눈금부터(``windows_of``). 남은 구간이 알림 길이보다 짧거나 지난 날이면
    Stop(인자)."""
    windows = windows_of(agenda, [day], WORK_SPAN, now)
    if not windows or windows[0][0] + length > windows[0][1]:
        raise Stop(EXIT_ARGS, "args", DUE_PAST.format(day=day.isoformat(), weekday=weekday_of(day)))
    return windows[0]


# ── Teams 회의 예약 창 ─────────────────────────────────────────────────────────────────────────────
TEAMS_WINDOW_HELP = "보내지 않고 채운 창만 띄운다 — 사람이 Teams 에서 직접 고쳐 보내겠다고 할 때만. [보내기]는 사람이 누른다"
TEAMS_SEND_HELP = ("손이 Teams 회의를 잡고 초대를 보낸다 — --confirm 없이는 보낼 판과 key 만 내고, 사람이 그 판에 「네」 한 뒤 같은 값과 "
                   "--confirm <key> 로 보낸다(제목 · 시작 · 끝 · 참석자가 든다)")
# 창에 채울 칸 — (답의 칸, 링크의 칸, 사람 말) 을 문서의 차례로. 참석자는 링크에 제 꼴로 따로 이어 링크의 칸이 비었다
TEAMS_FIELDS = (("title", "subject", "제목"), ("start", "startTime", "시작"), ("end", "endTime", "끝"), ("note", "content", "설명"),
                ("attendees", "", "참석자"))
TEAMS_WORD = ("그 창에는 form 의 칸이 채워져 있다. 사람이 Teams 에서 [보내기]를 누르기 전에는 회의가 잡히지 않고 누구에게도 초대가 안 간다 — "
              "사람에게 창을 보고 보내시라고 말한다. 보내면 Teams 일정에 들고 회사 일정 화면에도 보이니 일정에 따로 "
              "넣지 않는다(넣으면 같은 회의가 두 건이 된다). 장소는 이 창에 채울 수 없다 — 회의실이 드는 회의면 이 창을 보내지 말고 스킬 "
              "company-meeting-room 으로 잡는다(그 예약이 Teams 링크까지 만든다 — 둘 다 하면 회의가 둘이 된다)")
TEAMS_TOO_LONG = ("Teams 회의 창의 주소가 너무 길다 — teams.microsoft.com 이 넘겨받는 주소가 {n} 자다(한도 {most} 자 · 넘으면 Teams 가 창 대신 "
                  "404 를 낸다). 한글 한 자가 넘긴 주소에서 15 자를 먹어 긴 설명이 먼저 넘친다. 다음: 설명(--note)을 줄이거나 빼고 다시 부른다 — "
                  "설명은 사람이 창에 붙여 넣을 수 있다. 참석자만으로 넘치면 몇 분을 빼고 열고, 뺀 분은 창에서 더하시라고 사람에게 말한다")


def teams_attendees(args) -> list[str]:
    """참석자 메일 주소 — --to(빈칸 · 쉼표로 여럿)와 사람 파일(사람마다 그 email)을 준 차례대로, 같은 주소는 한 번
    (``ep_command.split_addresses``). 주소 꼴이 아닌 것과 주소가 없는 사람 파일의 사람은 Stop(인자) — 빼고 열면 사람이 모르는 채 그분이 빠진다."""
    emails, no_mail = ep_command.people_mails(args.people_file)
    if no_mail:
        raise Stop(EXIT_ARGS, "args", f"사람 파일에 메일 주소가 없는 분이 있어 참석자로 못 넣는다: {', '.join(no_mail)}. 다음: 주소록으로 그분을 다시 "
                                      "찾거나 사람에게 주소를 받아 --to 로 준다")
    attendees = ep_command.split_addresses([*(args.to or ()), *emails])
    bad = [a for a in attendees if not ADDRESS.fullmatch(a)]
    if bad:
        raise Stop(EXIT_ARGS, "args", f"메일 주소의 꼴이 아니다: {', '.join(bad)}. 다음: 그분의 메일 주소(아이디@도메인)를 주거나 주소록의 사람 파일을 "
                                      f"{ep_command.PEOPLE_FLAG} 로 준다 — Teams 는 참석자를 메일 주소로만 받는다")
    return attendees


def teams_link(args, agenda) -> tuple[str, dict]:
    """Teams 회의 예약 창의 주소와 채운 칸(답의 ``form``) — 받은 칸만 싣고 무엇도 고르지 않는다. 링크로 안 서는 것은 세션 전에 Stop(인자)
    — 시작 없는 끝 · 시작보다 앞이거나 같은 끝(``teams_times``) · 참석자 주소(``teams_attendees``) · Teams 가 넘겨받지 못하는
    길이(``teams_relayed``). 바꾸지 않는다."""
    start, end = teams_times(args)
    attendees = teams_attendees(args)
    form = teams_form(args, agenda, start, end, attendees)
    link = teams_query(form, start, end, attendees)
    relayed = teams_relayed(link)
    if relayed > TEAMS_URL_MOST:
        raise Stop(EXIT_ARGS, "args", TEAMS_TOO_LONG.format(n=relayed, most=TEAMS_URL_MOST))
    return link, form


def teams_times(args) -> tuple[datetime | None, datetime | None]:
    """창에 채울 (시작, 끝) — 서울 벽시계(``stamp_of``). 끝만 있거나 끝이 시작보다 앞이거나 같으면 Stop(인자)."""
    start = ep_command.stamp_of(args.start) if args.start else None
    end = ep_command.stamp_of(args.end) if args.end else None
    if end is not None and start is None:
        raise Stop(EXIT_ARGS, "args", "--end 만 주고 --start 가 없다 — 끝이 시작 뒤인지 못 본다. 다음: --start 를 함께 준다")
    if start is not None and end is not None and end <= start:
        raise Stop(EXIT_ARGS, "args", f"끝({stamp(end)})이 시작({stamp(start)})보다 앞이거나 같다. 다음: 끝을 시작 뒤로 준다")
    return start, end


def teams_form(args, agenda, start, end, attendees: list) -> dict:
    """답의 ``form`` — 채운 칸만(제목은 한 줄로 · 날과 요일 · 시각 말 · 설명 · 참석자)."""
    form: dict = {}
    if args.title is not None and " ".join(args.title.split()):
        form["title"] = " ".join(args.title.split())     # 제목은 한 줄이다 — 줄바꿈 · 겹친 빈칸을 하나로
    if start is not None:
        form.update({"start": stamp(start), "day": start.date().isoformat(), "weekday": weekday_of(start.date())})
    if end is not None:
        form["end"] = stamp(end)
        form["when"] = agenda.clock_span(start, end) if end.date() == start.date() else f"{stamp(start)} – {stamp(end)}"
    note = (args.note or "").replace("\r\n", "\n").strip()
    if note:
        form["note"] = note
    if attendees:
        form["attendees"] = attendees
    return form


def teams_query(form: dict, start, end, attendees: list) -> str:
    """Teams 딥 링크 — 값은 퍼센트 인코딩한다(빈칸은 ``%20`` — Teams 는 ``+`` 를 빈칸으로 안 받고, 시각의 ``+09:00`` 은 ``%2B`` 여야
    산다). 시각은 서울 벽시계를 시간대가 붙은 ISO 8601 로 옮긴다. 설명은 Teams 가 HTML 로 읽어 ``<`` · ``&`` 를 글자로 남기고 줄바꿈을 ``<br>`` 로 싣는다."""
    note = html.escape(form["note"], quote=False).replace("\n", "<br>") if form.get("note") else None
    values = {"title": form.get("title"), "note": note,
              "start": start.isoformat(timespec="seconds") if start else None, "end": end.isoformat(timespec="seconds") if end else None}
    query = [f"{name}={urllib.parse.quote(values[key], safe='')}" for key, name, _ in TEAMS_FIELDS if name and values[key]]
    if attendees:   # 문서의 꼴 그대로 @ 와 이음표 쉼표는 날로 둔다 — 주소 안의 + 따위만 인코딩한다
        query.append("attendees=" + ",".join(urllib.parse.quote(a, safe="@") for a in attendees))
    return TEAMS_NEW_MEETING + ("?" + "&".join(query) if query else "")


def teams_relayed(link: str) -> int:
    """teams.microsoft.com 이 이 링크를 받아 넘기는 주소의 길이 — 그쪽이 경로부터의 글을 한 번 더 인코딩해 시작 화면 주소에 싣는다."""
    return len(TEAMS_RELAY_HEAD) + len(urllib.parse.quote(TEAMS_RELAY_PATH + link[len(TEAMS_ORIGIN):], safe="")) + len(TEAMS_RELAY_TAIL)


TEAMS_OPENED = "사람의 기본 브라우저로 열었다(Teams 가 제 앱이나 웹에 예약 창을 띄운다)"   # 연 길의 말 — 시험장 대역도 같은 말을 낸다


def open_teams(link: str) -> str:
    """링크를 연다(``teams_open.open_uri``) — 등록된 https 처리기(기본 브라우저)가 받고, Teams 가 제 앱이나 웹에 예약 창을 띄운다. 어디에 열었나의 말을
    낸다. 못 열면 Stop(도구) — 링크를 말에 싣는다."""
    try:
        teams_hand("teams_open").open_uri(link)
    except (AttributeError, OSError, ValueError) as exc:
        raise Stop(EXIT_TOOL, "tool", f"Teams 회의 창을 못 열었다({type(exc).__name__}: {exc}). 다음: 사람에게 이 주소를 Edge 주소창에 붙여 여시라고 "
                                      f"전한다 — {link}") from exc
    return TEAMS_OPENED


def teams_meeting(args, agenda) -> dict:
    """teams-meeting --window 의 답 — 링크를 짓고 연다. 세션 · 일정 앱에 안 닿는다."""
    link, form = teams_link(args, agenda)
    where = open_teams(link)
    return {"state": "opened", "link": link, "form": form, "where": where, "state_word": teams_word(where, form)}


def teams_word(where: str, form: dict) -> str:
    """Teams 창을 연 말 — 어디에 열었나 · 보내기는 사람 · 안 채운 칸."""
    empty = [w for k, _, w in TEAMS_FIELDS if k not in form]
    return f"Teams 회의 예약 창 — {where}. " + TEAMS_WORD + (f". 안 채운 칸({' · '.join(empty)})은 Teams 가 정한 값이거나 빈칸이다 — 사람이 창에서 채운다" if empty else "")


# ── Teams 회의 보내기(teams-meeting) — 회의 주소로 연 웹 Teams 의 「새 모임」 창을 손이 보낸다 ─────────────────
TEAMS_SCRIPTS = HERE.parents[1] / "company-teams" / "scripts"   # 형제 스킬 — 웹 Teams 의 창을 보내는 손(teams_web.send_meeting)을 내준다
TEAMS_NEEDS = (("title", "--title"), ("start", "--start"), ("end", "--end"), ("attendees", "--to 나 --people-file(참석자)"))
TEAMS_LANDED = ("sent", "sent_unseen", "already")     # 회의가 잡힌 끝 — 참가 링크를 읽고 자동 기록을 켠다
TEAMS_SEND_WORDS = {
    "ready": "아직 안 보냈다. 사람에게 form 을 그대로 보인다 — 제목 · 날과 요일 · 시각 · 설명 · 참석자. 「자동 기록: <record_plan>」. 함께 말한다: 「보내면 참석자께 Teams 회의 초대가 "
             "바로 가고 되돌리려면 취소 알림이 또 갑니다」. 보이기 전에 show <날> --people-file … --free 로 나와 그분들의 겹치는 일정을 보고 "
             "함께 보인다(이 답은 일정을 안 읽었다). 「네」 뒤에 같은 값과 --confirm <key> 로 다시 부른다(도구 시한 10 분). 회의실이 드는 회의면 보내지 말고 "
             "스킬 company-meeting-room 으로 잡는다",
    "sent": "웹 Teams 로 회의를 잡고 초대를 보냈고, 내 Teams 일정에서 그 회의를 다시 찾았다. 사람에게 답의 meeting 을 보인다 — 날과 요일 · 때 · 제목 · "
            "참석자(teams.attendees) · 참가 링크(teams.meeting_url — 비었으면 link_why) · record.say. 일정에 따로 넣지 않는다(넣으면 같은 회의가 두 건이 된다)",
    "sent_unseen": "보내기를 눌렀고 창이 닫혀 초대는 갔다. 그런데 내 Teams 일정에서 그 회의를 다시 못 찾았다(답의 why). 다음: 사람에게 그대로 "
                   "말하고, 잠시 뒤 show <날> 로 다시 찾아 보인다 — 같은 --confirm 으로 다시 부르지 않는다. record.say 도 전한다",
    "already": "내 Teams 일정에 같은 제목 · 같은 시각의 회의가 이미 있어 보내지 않았다 — 앞서 보낸 것이거나 남이 보낸 초대다. 다음: teams 의 참석자가 form 과 같은지 보고, 다르면 그분들께는 "
               "초대가 안 갔다고 말한다. record.say 를 전한다",
    "looked": "사람에게 teams 의 참석자와 참가 링크를 보인다 — 비었으면 link_why. near(그날의 회의)가 있으면 사람이 뜻한 회의를 거기서 골라 그 제목 · 시각으로 다시 부른다",
    STALE: "보여 드린 뒤 값이 달라져 보내지 않았다. 다음: 답의 form(지금 판)을 사람에게 다시 보이고 「네」 뒤에 답의 key 로 부른다",
    "unsure": "보내기를 눌렀는데 창이 닫히는 것을 못 봐 회의가 잡혔는지 모른다. 다음: 사람에게 Teams 일정에서 그 시각을 보시라고 하고, 없다고 하시면 "
              "같은 값과 같은 --confirm 으로 한 번만 다시 부른다 — 손이 먼저 Teams 일정을 보고 이미 있으면 안 보낸다. --no-record 로 보낸 회의가 있다고 하셔도 그렇게 한 번 부른다 — 기록을 뺀 것이 그때 적힌다",
}
TEAMS_NOT_SENT = ("{why}. 다음: 조금 뒤 같은 값과 같은 --confirm 으로 한 번 다시 부르고, 그래도 안 되면 --window 로 불러 채운 창을 띄우고 "
                  "[보내기]는 사람이 누르시게 한다")
TEAMS_UNSEEN = "내 Teams 일정을 못 읽어({books}) 앞서 보낸 같은 회의가 있나 못 봤다 — 안 보냈다"
TEAMS_NO_BOOK = "내 일정함 목록에 Teams 일정함이 없어 앞서 보낸 같은 회의가 있나 볼 데가 없다 — 안 보냈다"


def teams_fix(args, agenda) -> dict:
    """teams-meeting --look · --change · --cancel 의 답 — 인자를 거르고 답은 ``teams_change`` 가 짓는다. 회의실 예약이 만든 회의의 고치기 · 취소는 화면을 열기
    전에 거절한다. 틀린 인자는 Stop(인자)."""
    title, (start, end) = " ".join((args.title or "").split()), teams_times(args)
    missing = [flag for value, flag in ((title, "--title"), (start, "--start"), (end, "--end")) if not value]
    if missing:
        raise Stop(EXIT_ARGS, "args", f"어느 회의인지 가리키려면 {' · '.join(missing)} 이 든다 — 지금 서 있는 제목 · 시작 · 끝 그대로다. 다음: show <날> 의 줄에서 옮긴다")
    teams_change = teams_changer()
    if args.look:
        return ep_command.word_answer(TEAMS_SEND_WORDS, "looked", teams=teams_change.read((title, start, end)))
    if args.to or args.people_file:
        raise Stop(EXIT_ARGS, "args", "보낸 회의의 참석자를 더하거나 빼는 일은 아직 못 한다. 다음: --to · --people-file 을 빼고, 참석자는 사람이 Teams 일정의 그 회의에서 "
                                      "고치시게 한다")
    want = teams_change.Want(title, start, end, **(cancel_asked(args) if args.cancel else change_asked(args, start, end)))
    if title.startswith(ROOM_BOOKING):
        return teams_change.refused("room")
    return teams_change.answer(want, args.confirm, functools.partial(time_cells, agenda))


def teams_changer():
    """보낸 회의를 다루는 손 — 형제 스킬의 손 위에 선다. 그 갈래에서만 싣는다."""
    teams_hand("teams_link")
    return importlib.import_module("teams_change")


def cancel_asked(args) -> dict:
    """--cancel 이 받는 것 — ``--note`` 는 취소 알림에 싣는 말이다."""
    return {"cancel": True, "comment": (args.note or "").strip()}


def change_asked(args, start: datetime, end: datetime) -> dict:
    """--change 가 받는 것 — 시작만 옮기면 길이를 지킨다."""
    if args.note is not None:
        raise Stop(EXIT_ARGS, "args", "설명은 여기서 안 고친다 — 그 칸에 참가 링크가 함께 들어 있다. 다음: --note 를 빼고, 설명은 사람이 Teams 에서 고치시게 한다")
    new_title = " ".join(args.new_title.split()) if args.new_title is not None else None
    if new_title == "":
        raise Stop(EXIT_ARGS, "args", "--new-title 이 비었다. 다음: 새 제목을 준다")
    new_start = ep_command.stamp_of(args.new_start) if args.new_start else start
    new_end = ep_command.stamp_of(args.new_end) if args.new_end else new_start + (end - start)
    if new_end <= new_start:
        raise Stop(EXIT_ARGS, "args", f"옮길 끝({stamp(new_end)})이 시작({stamp(new_start)})보다 앞이거나 같다. 다음: 끝을 시작 뒤로 준다")
    out = {"new_title": new_title, "new_times": (new_start, new_end) if args.new_start or args.new_end else None}
    if not any(out.values()):
        raise Stop(EXIT_ARGS, "args", "바꿀 것이 없다. 다음: --new-start · --new-end · --new-title 가운데 하나는 준다")
    return out


def teams_send(args, agenda) -> dict:
    """teams-meeting(깃발 없음 · --send)의 답 — ``--confirm`` 이 없으면 보낼 판(``form``)과 열쇠만 낸다(아무 데도 안 닿는다). 있으면 판을 다시 지어 열쇠가
    맞을 때만 세션 한 판(``teams_sent``)을 돌고, 회의가 잡혔으면 Teams 에서 그 회의를 읽어 자동 기록을 켠다 — 세션 판은 다시 돌 수 있어 그 밖에서 한다. 빠진 칸은 Stop(인자)."""
    link, form = teams_link(args, agenda)
    start, end = teams_times(args)
    missing = [flag for k, flag in TEAMS_NEEDS if k not in form]
    if missing:
        raise Stop(EXIT_ARGS, "args", f"보내려면 {' · '.join(missing)} 이 든다. 다음: 빠진 값을 사람에게 받아 주거나, 사람이 직접 고쳐 보내겠다고 했으면 --window 로 부른다")
    shown = {"form": form, "record_plan": teams_hand("teams_record").plan(args.no_record)}
    key = ep_command.fingerprint({"send": {**form, "record": not args.no_record}})
    if args.confirm != key:
        return ep_command.word_answer(TEAMS_SEND_WORDS, "ready" if args.confirm is None else STALE, **shown, key=key)
    out = ep_command.guarded_session(args, {}, lambda a, f: teams_sent(a, f, agenda, form, link, start, end),
                                     (agenda.SessionExpired, agenda.SessionMissing), ())
    if out["state"] not in TEAMS_LANDED:
        return out
    teams, record = teams_changer().read((form["title"], start, end)), teams_hand("teams_record")
    if args.no_record:
        end = record.skip([teams["room"]] if teams["room"] else [])
    else:
        end = record.turn_on([teams["room"]]) if teams["room"] else record.failed(teams["link_why"])
    return {**out, "teams": teams, "record": end}


def teams_hand(name: str):
    """웹 Teams 를 다루는 형제 스킬의 손 하나(``teams_web`` · ``teams_link`` · ``teams_open`` · ``teams_record``) — 부를 때만 싣는다."""
    if str(TEAMS_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(TEAMS_SCRIPTS))
    return importlib.import_module(name)


def teams_sent(args, session: pathlib.Path, agenda, form: dict, link: str, start: datetime, end: datetime) -> dict:
    """본 판을 보낸다 — 그날의 내 일정함을 다 읽어 앞서 보낸 같은 회의(``teams_twin``)가 있으면 안 보내고, 없을 때만 웹 Teams 의 창을 보낸다
    (``teams_web.send_meeting``). 읽기가 보내기 앞에만 있어 세션을 다시 받아 이 판이 한 번 더 돌아도 두 번 보내지 않는다. 보낸 회의가 서는 기본 밖
    일정함이 없거나 못 읽었거나, 창이 본 판과 달라 안 눌렀으면 Stop(도구)."""
    url, origin = app_url(args, agenda)
    reader = HOMES[origin](agenda, agenda.Reader(url, session), session)
    if not reader.side_books():
        raise Stop(EXIT_TOOL, "tool", TEAMS_NOT_SENT.format(why=TEAMS_NO_BOOK))
    mine, failed = reader.mine_between(start.date(), end.date())
    if failed:
        raise Stop(EXIT_TOOL, "tool", TEAMS_NOT_SENT.format(why=TEAMS_UNSEEN.format(books=" · ".join(n for n, _ in failed))))
    if teams_twin(mine, form["title"], start, end):
        return ep_command.word_answer(TEAMS_SEND_WORDS, "already", form=form)
    got = teams_hand("teams_web").send_meeting(link, teams_expect(form, start, end))
    if got.deleted is None:
        return ep_command.word_answer(TEAMS_SEND_WORDS, "unsure", form=form, why=got.why)
    if not got.deleted:
        raise Stop(EXIT_TOOL, "tool", TEAMS_NOT_SENT.format(why=got.why))
    return teams_landed(agenda, reader, form, start, end)


TEAMS_LAND_SECONDS = 30   # 보낸 회의가 내 Teams 일정함에 서기를 기다리는 위 — 잰 것: 보낸 뒤 다시 부른 판이 곧바로 그 회의를 찾았다(already)
TEAMS_LAND_EVERY = 3      # 다시 읽는 사이


def teams_landed(agenda, reader, form: dict, start: datetime, end: datetime) -> dict:
    """보낸 뒤 그 회의를 내 Teams 일정함에서 다시 찾아 사람에게 보일 줄(``row``)을 싣는다 — 참석자와 링크는 이 줄에 없다(``teams_change.read``).
    초대는 이미 갔으니 읽기가 실패해도 멈추지 않고 ``sent_unseen`` 으로 답한다 — 멈추면 안 보낸 것으로 읽혀 다시 불린다."""
    deadline = timer.monotonic() + TEAMS_LAND_SECONDS
    try:
        while not (hit := teams_twin(reader.mine_between(start.date(), end.date())[0], form["title"], start, end)) and timer.monotonic() < deadline:
            timer.sleep(TEAMS_LAND_EVERY)
        if not hit:
            return ep_command.word_answer(TEAMS_SEND_WORDS, "sent_unseen", form=form, why=f"{TEAMS_LAND_SECONDS} 초 기다려도 안 섰다")
    except Exception as e:  # noqa: BLE001
        return ep_command.word_answer(TEAMS_SEND_WORDS, "sent_unseen", form=form, why=f"일정을 다시 못 읽었다 — {e}")
    return ep_command.word_answer(TEAMS_SEND_WORDS, "sent", form=form, meeting=row(agenda, hit))


def teams_twin(events, title: str, start: datetime, end: datetime):
    """그날 내 일정함의 줄 가운데 이 판으로 앞서 보낸 회의 — 기본 밖 일정함(Teams 일정)에 든 제목 · 시작 · 끝이 같은 줄. 기본 일정함의 줄 ·
    제목만 같거나 시각이 다른 회의는 아니다(그것을 보고 안 보내면 참석자께 초대가 안 간다). 남이 같은 제목 · 같은 시각으로 보낸 초대도 이것으로
    걸린다 — 일정 줄이 보낸 사람을 안 대 가를 수 없다."""
    return next((e for e in events if e.calendar and " ".join(e.title.split()) == title and e.start == start and e.end == end), None)


def teams_expect(form: dict, start: datetime, end: datetime) -> dict:
    """창이 본 판으로 섰나를 견줄 값 — ``teams_web_meeting.js`` 머리말의 꼴."""
    clock = teams_hand("teams_link").clock
    return {"title": form["title"], "times": clock(start) + clock(end), "people": len(form["attendees"]), "note": form.get("note", "")}

# ── 판 — 일정 앱 주소를 고르고 명령마다의 손에 넘긴다 ─────────────────────────────────────────────────
BAD_URL = f"일정 앱 주소(…/calperson<NN>.nsf)가 든 주소가 아니다. {NEXT_URL}"
SAVED_UNREAD = ("남긴 일정 앱 주소({url})로 일정함 목록이 안 읽히고({why}) 기본 주소로도 내 일정함을 못 찾았다. " + NEXT_URL +
                ". 까닭이 「못 닿았다」면 주소보다 망이 먼저다 — 회사 망에 이어졌나부터 보게 한다")
MOVED_HOME = "주신 주소는 내 일정함이 든 일정 앱이 아니라, 일정함 목록이 댄 내 주소로 남겼다"
SAVE_UNREAD = "이 주소로 내 일정함을 못 읽었다({why}). " + NEXT_URL
DEFAULT_UNREAD = "기본 일정 앱 주소({url})로 내 일정함이 안 읽힌다({why}) — 일정 DB 가 다른 서버에 있는 사람이다. " + NEXT_URL
# 주소는 목록이 댄 것이라 사람에게 다시 받아도 같은 자리에서 멈춘다 — 주소를 청하지 않는다
HOME_UNREAD = (f"일정함 목록이 댄 내 일정 앱 주소({{url}})로 내 일정함이 안 읽힌다({{why}}). 다음: 조금 뒤 같은 명령을 한 번 다시 부르고, 그래도 안 되면 "
               f"사람에게 {SCREEN}에서 보도록 권한다 — 주소는 다시 받지 않는다")


def app_url(args, agenda) -> tuple[str, str]:
    """이 판의 일정 앱 주소(``…/<이름>.nsf`` 까지)와 그것이 온 데(``resolve``) — remember 는 받은 주소다. 꼴이 아니면 Stop(주소)."""
    url, origin = resolve(args, agenda.DEFAULT_APP_URL)
    if args.command == "remember":
        url = (args.address or "").strip()
    found = agenda.APP_URL.match(url)
    if not found:
        raise Stop(EXIT_URL, "url", BAD_URL)
    return found.group(1) + found.group(2), origin


def book_unread(agenda, reader):
    """이 주소로 내 일정함이 안 읽히는 까닭(일정 앱 손의 예외) — 읽히면 None. 끊긴 세션은 올린다."""
    try:
        reader.book()
    except agenda.SessionExpired:
        raise
    except agenda.CalendarError as exc:
        return exc
    return None


def remember(agenda, reader, session) -> dict:
    """remember 의 답 — 이 주소로 내 일정함이 읽혀야 남긴다. 안 읽히면 Stop(주소). 목록은 어느 DB 로 물어도 세션 주인의 것이라, 읽힌다고 그
    주소가 내 것은 아니다 — 목록이 대는 내 주소로 남기고, 받은 주소와 다르면 그렇다고 말한다."""
    why = book_unread(agenda, reader)
    if why is not None:
        raise Stop(EXIT_URL, "url", SAVE_UNREAD.format(why=why)) from why
    mine = own_home(agenda, reader, session)
    return {"saved": str(save_url(mine.url)), "url": mine.url, **({"word": MOVED_HOME} if mine is not reader else {})}


def moved_to(agenda, reader, home: str, session):
    """내 주소 ``home`` 의 읽는 손 — 지금 손이 이미 그 주소면 그대로, 다르면 옮긴다. 그 주소로 내 일정함이 안 읽히면 Stop(주소)."""
    if home == reader.url:
        return reader
    moved = agenda.Reader(home, session)
    why = book_unread(agenda, moved)
    if why is not None:
        raise Stop(EXIT_URL, "url", HOME_UNREAD.format(url=home, why=why)) from why
    return moved


def own_home(agenda, reader, session):
    """받은 주소 · 남긴 주소로 선 손을 목록이 대는 내 주소로 옮긴다 — 남의 일정 DB 로 읽으면 그 일정이 내 것으로 보인다. 목록이 안 읽히면 그
    까닭(끊긴 세션도)을 올린다. 내 줄이 서버 · DB 를 안 대면 견줄 것이 없어 그 손 그대로다."""
    reader.calendars()
    try:
        home = reader.home_url()
    except agenda.CalendarError:
        return reader
    return moved_to(agenda, reader, home, session)


def default_home(agenda, reader, session):
    """잰 기본 주소로 선 판의 읽는 손 — 기본 주소로 일정함 목록을 물어 내 줄이 대는 제 주소(``Reader.home_url``)로 옮긴다(``moved_to``).
    옮겼으면 remember 와 같은 파일에 남긴다(다음 판은 남긴 주소로 바로 간다). 목록이 안 읽히거나 내 줄이 서버 · DB 를 안 대거나 그 주소로
    안 읽히면 Stop(주소) — 사람에게 주소를 받는다. 끊긴 세션은 올린다(``book_unread`` 와 같은 갈래)."""
    try:
        home = reader.home_url()
    except agenda.SessionExpired:
        raise
    except agenda.CalendarError as exc:
        raise Stop(EXIT_URL, "url", DEFAULT_UNREAD.format(url=reader.url, why=exc)) from exc
    mine = moved_to(agenda, reader, home, session)
    if mine is not reader:
        save_url(mine.url)
    return mine


def saved_home(agenda, reader, session):
    """남긴 주소로 선 판의 읽는 손 — 목록이 대는 내 주소로 옮긴다(``own_home``). 목록이 안 읽히면 기본 주소 길(``default_home``)로 한 번 더
    찾고, 그래도 안 되면 Stop(주소) — 까닭과 주소 받는 길을 함께 댄다. 찾은 주소가 남긴 것과 다르면 새로 남긴다. 끊긴 세션은 올린다."""
    try:
        reader.calendars()
    except agenda.SessionExpired:
        raise
    except agenda.CalendarError as exc:
        try:
            mine = default_home(agenda, agenda.Reader(agenda.DEFAULT_APP_URL, session), session)
        except Stop as stop:
            raise Stop(EXIT_URL, "url", SAVED_UNREAD.format(url=reader.url, why=exc)) from stop
    else:
        mine = own_home(agenda, reader, session)
    if mine.url != reader.url:
        save_url(mine.url)
    return mine


HOMES = {URL_GIVEN: own_home, URL_SAVED: saved_home, URL_DEFAULT: default_home}   # 주소가 온 데 → 내 일정 앱으로 옮기는 손


def run(args, session: pathlib.Path, agenda, *held) -> dict:
    """명령 하나의 판 — 일정 앱 주소를 고르고 그 명령의 손에 넘긴다. 세션과 일정 손은 부른 쪽이 쥐어 준다. ``held`` 는 그 명령의 세션 앞
    거름(``GUARDS``)이 지은 답 하나다(거름이 없는 명령은 비었다) — 손은 인자를 다시 풀지 않고 이것을 쓴다."""
    url, origin = app_url(args, agenda)
    today = datetime.now(agenda.KST).date()
    reader = agenda.Reader(url, session)
    if args.command == "remember":
        return remember(agenda, reader, session)
    reader = HOMES[origin](agenda, reader, session)
    if args.command in READ_HANDS:
        return READ_HANDS[args.command](args, agenda, reader, today, *held)
    asked, = held
    if asked.start == "new":
        return add_hand(args, agenda, reader, asked)
    if args.command in ("preview", "edit"):
        return edit_hand(args, agenda, reader, asked)
    return delete_hand(args, agenda, reader, asked)


def calendars_of(args, agenda, reader, today: date) -> dict:
    """calendars 의 답 — 공유받은 일정함 목록."""
    return {"shared": [{"name": b.name, "kind": b.kind} for b in reader.shared_books()]}


# ── 보기 손 ──────────────────────────────────────────────────────────────────────────────────────
def show_of(args, agenda, reader, today: date, shown: tuple) -> dict:
    """show 의 답 — 날 → 내 일정함 → 곁에 읽을 공유 일정함 → 공유 일정함 읽기 → 본 분 맺기 → 공휴일 → 비는 때 → 답 → 답 크기. 날 · 비는 때의
    구간 · 사람 파일의 사람(``shown``)은 세션 앞 거름 ``guard_show`` 가 지었다."""
    first, last, hours, people = shown
    mine, side_failed = reader.mine_between(first, last)
    picked, seen, unseen = picked_books(args, reader, people)
    shared, read_names, lost = read_shared(agenda, reader, picked, first, last)
    failed = failed_rows(side_failed + lost)
    counted = counted_books(reader.side_books(), side_failed, read_names)
    seen, unseen = settle_people(seen, unseen, failed)
    holidays, holidays_failed = holidays_of(reader, agenda, first, last)
    free = free_of(agenda, mine + shared, first, last, args.free, hours, datetime.now(agenda.KST), counted, failed,
                   reader.unread, holidays, holidays_failed, unseen) if hours else None
    out = show_answer(agenda, today, first, last, mine, shared if shared_asked(args, picked) else None,
                      people_answer(seen, unseen, told=bool(free)) if args.people_file else None, failed, reader.unread, holidays, holidays_failed, free)
    fit_days(out, show_more(last, args))
    return out


def counted_books(side: list, side_failed: list, read_names: list) -> list:
    """셈에 든 일정함의 이름 — 내 기본 일정함 · 읽힌 곁 일정함(못 읽은 것은 뺀다) · 읽힌 공유 일정함."""
    lost = {n for n, _ in side_failed}
    return [MY_BOOK] + [b.name for b in side if b.name not in lost] + read_names


def shared_asked(args, picked: list) -> bool:
    """곁에 공유 일정함을 청했나 — 이름(``--who``) · 전부(``--shared``)로 청했거나 사람 파일이 고른 일정함이 있다. 청했으면 읽힌 줄이
    없어도 답에 ``shared`` 가 선다."""
    return bool(picked or args.shared or args.who)


def people_answer(seen: list, unseen: list, *, told: bool) -> dict:
    """답의 ``people`` — 그 일정함으로 본 분 · 못 본 분 · 사람에게 할 말. ``told`` 면 못 본 분의 말은 비는 때의 말(``free.word``)이 이미 했다 —
    한 답에 같은 문장이 두 번 서면 받는 쪽이 사람에게 두 번 전한다."""
    return {"seen": seen, "unseen": unseen, "word": people_word([] if told else unseen)}


def unread_rows(unread: list) -> list:
    """시각을 못 읽어 뺀 줄 (일정함 이름, 줄 수) 들을 답의 ``unread_rows`` 줄로 — 이름이 빈 것은 내 기본 일정함이다."""
    return [{"calendar": n or MY_BOOK, "rows": k} for n, k in unread]


def holiday_row(day: date, name: str) -> dict:
    """공휴일 하루를 답의 줄로 — 날 · 요일 · 이름. 보기의 공휴일과 모두 비는 때가 뺀 공휴일이 같은 꼴이다."""
    return {"day": day.isoformat(), "weekday": weekday_of(day), "name": name}


def show_answer(agenda, today: date, first: date, last: date, mine: list, shared: list | None, people: dict | None, failed: list,
                unread: list, holidays: dict, holidays_failed: str, free: dict | None) -> dict:
    """show 의 답 — 칸의 차례대로: 오늘과 구간 · 내 일정 줄 · 줄의 말, 곁에 청했으면 공유 일정 줄(``shared`` 가 None 이 아니면 비어도
    싣는다) · 사람 파일을 주었으면 본 분, 그리고 있는 것만 못 읽은 일정함 · 못 읽은 줄 · 공휴일 · 공휴일을 못 읽은 까닭 · 비는 때."""
    out = {"today": today.isoformat(), "today_weekday": weekday_of(today), "first": first.isoformat(), "last": last.isoformat(),
           "events": [row(agenda, e) for e in mine]}
    if shared is not None:
        out["shared"] = [shared_row(agenda, e) for e in shared]
    if people is not None:
        out["people"] = people
    filled = (("shared_failed", failed), ("unread_rows", unread_rows(unread)),
              ("holidays", [holiday_row(d, n) for d, n in sorted(holidays.items())]), ("holidays_failed", holidays_failed), ("free", free))
    out.update((k, v) for k, v in filled if v)
    # 비는 때를 냈으면 덜 읽은 것의 말은 ``free.word`` 가 이미 했다 — 줄의 말만 잇는다
    said = read_word(out["events"] + out.get("shared", []), {} if free else out)
    if said:
        out["word"] = said
    return out


def picked_books(args, reader, people: list) -> tuple[list, list, list]:
    """곁에 읽을 공유 일정함 — 이름(``--who``) · 전부(``--shared``) · 사람 파일의 사람(``people`` — ``people_books``). (일정함, 본 사람, 못 본
    사람)."""
    picked = shared_books(reader, args.who) if args.shared or args.who else []
    seen, unseen = [], []
    if args.people_file:
        books, seen, unseen = people_books(reader, ep_command.distinct(people))
        picked += [b for b in books if b not in picked]
    return picked, seen, unseen


def read_shared(agenda, reader, picked: list, first: date, last: date) -> tuple[list, list, list]:
    """공유 일정함마다 읽는다 — (시작 차례의 줄, 읽은 일정함 이름, 못 읽은 일정함의 (이름, 까닭)). 한 일정함이 안 읽혀도 나머지는 보인다.
    그 서버의 「끊긴 세션」 꼴도 못 읽은 것으로 든다 — 방금 같은 세션으로 목록을 읽었으니 공유가 풀렸거나 그 서버가 안 받는 것이다.
    ep-login 으로 보내면 같은 끝을 되풀이한다(그래서 곁 일정함 고리 ``read_each`` 와 규칙이 다르다)."""
    shared, names, lost = [], [], []
    for b in picked:
        try:
            shared += reader.between(first, last, b)
            names.append(b.name)
        except agenda.CalendarError as exc:
            lost.append((b.name, str(exc)))
    shared.sort(key=lambda e: (e.start, e.end, e.calendar))
    return shared, names, lost


def settle_people(seen: list, unseen: list, failed: list) -> tuple[list, list]:
    """사람 파일의 본 분 · 못 본 분을 맺는다 — 일정함을 골랐어도 그 일정함을 못 읽은 분은 본 분이 아니다."""
    lost = {f["calendar"] for f in failed}
    unseen = unseen + [{**{k: v for k, v in s.items() if k != "calendar"}, "why": f"일정함({s['calendar']})을 못 읽었다 — shared_failed"}
                       for s in seen if s["calendar"] in lost]
    return [s for s in seen if s["calendar"] not in lost], unseen


def people_word(unseen: list) -> str:
    """사람 파일로 본 분들의 말 — 못 본 분이 있으면 그 말을 앞에."""
    return (unseen_word(unseen) + " " if unseen else "") + "본 분의 일정은 그 일정함(seen 의 calendar)으로 읽었다"


def again_args(args) -> str:
    """덜어 낸 보기를 이어 볼 때 다시 줄 인자 — 공유 · 이름 · 사람 파일."""
    return ((" --shared" if args.shared else "") + "".join(f' --who "{w}"' for w in args.who or ())
            + "".join(f' {ep_command.PEOPLE_FLAG} "{f}"' for f in args.people_file or ()))


READ_HANDS = {   # 읽는 명령 → 그 손. 손은 (인자, 일정 손, 읽는 손, 오늘)과, 거름이 있는 명령이면 그 답을 받는다
    "calendars": calendars_of,
    "event": lambda args, agenda, reader, today: detail_of(agenda, reader, args.id),
    "find": find_of,
    "show": show_of,
}


# ── 바꾸는 손 셋 ──────────────────────────────────────────────────────────────────────────────────
DUE_THEN = "넣을 때는 이 답의 title · start · end 를 add 의 --title · --start · --end 로 준다(add 는 --due 를 안 받는다)"
NOTICE_ASKED = "일정 앱이 「참석자께 알릴까」를 물었다 — 알림은 안 보냈다"


def add_hand(args, agenda, reader, asked: "Asked") -> dict:
    """새 일정 — 기한이면 알림 자리를 고르고, 판을 짓고, preview 면 판을 내고, 이미 있으면 그 일정을, 보인 판과 같으면 넣는다."""
    w, how, read = due_want(args, agenda, reader, asked) if asked.due is not None else (asked.want, "", None)
    view, own = plan_new(agenda, reader, w, asked.alongs, read)
    if args.command == "preview":
        if how:                          # 판 밖의 덧말이라 key 에 안 든다
            view["due"] = {"how": how, "then": DUE_THEN}
        note_cut(view, agenda, args.title, args.place, args.note)
        return note_word(view, view["clash"])
    if view["already"]:                  # 열쇠보다 먼저 — 넣기가 선 뒤 다시 받은 부름은 판이 달라졌어도 이미 든 그 일정이다
        return word_answer("already", event=view["already"])
    if shown_changed(view, args.confirm):
        return word_answer(STALE, preview=note_word(view, view["clash"]))
    got = agenda.register(reader, w, own)
    return ended_answer(agenda, got.state, got.event)


def note_cut(view: dict, agenda, title: str | None, place: str | None, note: str | None) -> None:
    """상한에서 잘린 칸이 있으면 미리 보기에 덧말 ``cut`` 을 단다(key 에 안 든다) — 사람이 뒤가 사라진 줄 모르고 「네」 하지 않게."""
    cut = agenda.cut_fields(title, place, note)
    if cut:
        view["cut"] = f"{' · '.join(f'{name} {most} 자' for name, most in cut)}에서 잘랐다 — 뒤가 빠진 이 꼴로 들어간다고 사람에게 말한다"


def due_want(args, agenda, reader, asked: "Asked") -> tuple[object, str, tuple | None]:
    """기한 알림의 (넣을 것, 어떻게 골랐나, 자리를 고르며 읽은 그날 내 일정함 전부나 None) — 넣을 것은 손이 고른 자리를 답의 ``start`` ·
    ``end`` 글자(``stamp``)로 옮겨 짓는다. add 가 그 글자를 ``--start`` · ``--end`` 로 받아 같은 판을 짓는다."""
    a, b, how, read = due_span(agenda, reader, datetime.now(agenda.KST), asked.due, asked.alongs)
    return want_of(args, agenda, (stamp(a), stamp(b))), how, read


def edit_hand(args, agenda, reader, asked: "Asked") -> dict:
    """내 일정 한 건 고치기 — 판을 짓고, preview 거나 이미 고쳐졌거나 줄이 바뀌었거나 없으면 판을 내고, 보인 판과 같고 거절이 아니면 고친다."""
    view, target = plan_edit(args, agenda, reader, asked)
    if args.command == "preview" and view["state"] == "ready":
        note_cut(view, agenda, args.title if view["becomes"]["title"] == asked.change.title else None, args.place, None)
    note_word(view, view.get("clash") or [])       # 판을 다시 보이는 갈래(바뀜)도 미리 보기와 같은 덧말을 든다
    if args.command == "preview":
        return view
    if view["state"] in ("already", STALE, "gone"):
        return {**view, **word_answer(view["state"])}
    if shown_changed(view, args.confirm):
        return word_answer(STALE, preview=view)
    if view["state"] == "refused":
        return refused_answer(view["reason"])
    got = agenda.edit(reader, *target)
    out = ended_answer(agenda, EDITED_STATE[got.state], got.event)
    if got.place is not None:
        out["place"] = got.place
    if got.notice:
        out["notice"] = NOTICE_ASKED
    return out


def delete_hand(args, agenda, reader, asked: "Asked") -> dict:
    """내 일정 한 건 지우기 — 손잡이가 곧 열쇠다(보인 줄이 바뀌었으면 손이 안 지운다)."""
    try:
        got = agenda.delete(reader, asked.seen)
    except agenda.ChangeRefused as exc:
        return refused_answer(exc.reason, str(exc))
    return ended_answer(agenda, REMOVED_STATE[got.state], got.event)


def ended_answer(agenda, state: str, event) -> dict:
    """바꾸는 손의 끝 답 — 낱말 · 그 말 · 지금 그 줄."""
    return word_answer(state, event=row(agenda, event) if event else None)


def refused_answer(reason: str, said: str = "") -> dict:
    """거절한 답 — 까닭과 사람에게 할 말(``KEEP_WORDS`` — 표에 없는 까닭이면 손이 올린 말 ``said``). 고칠 판의 거절과 지우는 손의 거절이
    이것 하나로 답한다."""
    return {"state": "refused", "reason": reason, "state_word": KEEP_WORDS.get(reason) or said or reason}


def parser() -> argparse.ArgumentParser:
    """명령의 인자 표 — 하위 명령과 인자를 표 넷(``STARTS`` · ``CHANGES`` · ``ENDS`` · ``READS``)에서 세우고, 머리 · 지도 · 종료 값 범례를 --help 에 단다."""
    p = argparse.ArgumentParser(description=day_help(), epilog=f"{finger_map()}\n\n{EXITS}", formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", help="일정 앱 주소(…/calperson<NN>.nsf) — 없으면 CALENDAR_URL · 남긴 주소 · 잰 기본")
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>", help="아래 지도의 명령 하나")
    r = sub.add_parser("remember")
    r.add_argument("address")
    s = sub.add_parser("show")
    s.add_argument("first", nargs="?", metavar="첫날", help=f"{DAY_HELP}(안 주면 오늘 · 내일)")
    s.add_argument("last", nargs="?", metavar="끝날", help="첫날과 같은 꼴 — 주면 첫날부터 그날까지(둘 다 든다), 안 주면 첫날 하루")
    s.add_argument("--shared", action="store_true", help="공유받은 일정함 전부를 곁에")
    s.add_argument("--who", action="append", help="공유받은 일정함 가운데 이름에 이 글자가 든 것을 곁에(여럿이면 거듭 준다)")
    ep_command.add_people_file(s, "사람마다 그 사람의 공유 일정함을 곁에. 공유받지 않은 사람은 답의 people.unseen 에 이름으로 선다")
    s.add_argument("--free", type=int, metavar="분", help="읽은 일정함 전부가 이 분 이상 함께 비는 때를 낸다(주말 · 지난 시각은 뺀다)")
    s.add_argument("--hours", metavar="HH:MM-HH:MM", help=f"--free 가 찾는 하루의 구간(기본 {WORK_HOURS})")
    sub.add_parser("calendars")
    e = sub.add_parser("event")
    e.add_argument("id", help="show · find 의 줄의 id")
    f = sub.add_parser("find")
    f.add_argument("--text", help="본문 낱말 — 제목 · 설명 · 장소 어디든(다른 조건과 섞지 않는다)")
    f.add_argument("--title", help="제목에 든 글자")
    f.add_argument("--place", help="장소에 든 글자")
    f.add_argument("--note", help="설명에 든 글자")
    f.add_argument("--attendee", help="참석자 이름에 든 글자")
    f.add_argument("--from", dest="since", metavar="첫날", help=f"기간의 첫날({DAY_HELP} · 기본 1 년 전 — 끝날이 더 앞이면 끝날의 1 년 전)")
    f.add_argument("--to", dest="until", metavar="끝날", help="기간의 끝날(기본 1 년 뒤 — 첫날이 더 뒤면 첫날의 1 년 뒤)")
    t = sub.add_parser("teams-meeting", description=f"⚠ {TEAMS_SEND_HELP}")
    t.add_argument("--title", help="회의 제목 — 한 줄로 싣는다")
    t.add_argument("--start", help=f"시작 — {STAMP_HELP} 나 「<날 말> HH:MM」")
    t.add_argument("--end", help="끝 — 시작과 같은 꼴")
    t.add_argument("--note", help="설명(회의 내용 칸) — 줄바꿈도 그대로. 길면 주소 한도에 걸린다")
    t.add_argument("--to", nargs="*", default=None, metavar="메일", help="참석자 메일 주소(빈칸 · 쉼표로 여럿)")
    ep_command.add_people_file(t, "사람마다 그 메일 주소로 참석자에 넣는다(주소가 없는 분이 있으면 안 연다)")
    act = t.add_mutually_exclusive_group()
    act.add_argument("--send", action="store_true", help="깃발이 없을 때와 같다 — 보낸다")
    act.add_argument("--window", action="store_true", help=TEAMS_WINDOW_HELP)
    act.add_argument("--change", action="store_true", help="⚠ 보낸 회의의 시각 · 제목을 고친다(참석자께 변경 알림) — --title · --start · --end 는 지금 그 회의의 "
                                                           "값이고 바꿀 것은 --new-… 다. 참석자는 못 고친다. 숨긴 Edge 로 1 ~ 2 분 든다")
    act.add_argument("--cancel", action="store_true", help="⚠ 보낸 회의를 취소한다(참석자께 취소 알림 · 못 되돌린다) — --title · --start · --end 로 가리킨다. "
                                                           "--note 는 알림에 싣는 말. 숨긴 Edge 로 1 ~ 2 분 든다")
    act.add_argument("--look", action="store_true", help="내가 연 회의의 참석자 · 참가 링크를 읽는다 — --title · --start · --end 로 가리킨다")
    t.add_argument("--no-record", action="store_true", help="보낸 뒤 자동 기록(전사)을 안 켠다")
    for flag, more in (("--new-title", "새 제목"), ("--new-start", "새 시작 — 이것만 주면 길이를 지킨다"), ("--new-end", "새 끝")):
        t.add_argument(flag, help=f"--change 의 {more}")
    t.add_argument("--confirm", help="보내기 · --change · --cancel 의 key — 사람이 본 판. 이것이 있어야 보내고 · 고치고 · 취소한다")
    for name in ("preview", *ENDS):
        starts = [STARTS[k] for k in (ENDS[name].starts if name in ENDS else STARTS)]
        a = sub.add_parser(name, usage=f"%(prog)s {start_usage(starts, '<…>')}<바꿀 것의 인자> …{' --confirm <key>' if name in ENDS and ENDS[name].confirm else ''}",
                           description=day_help(), epilog=change_map(), formatter_class=MapHelp)
        ep_command.add_table_args(a, STARTS, CHANGES, NOT_YET)
        if name in ENDS and ENDS[name].confirm:
            a.add_argument("--confirm", required=True, help="preview 의 key — 사람이 본 판")
    return p


@dataclass(frozen=True)
class Asked:
    """세션 앞 거름이 인자에서 지은 한 건의 바꿈 — 출발과 그 출발의 값. 바꾸는 손은 인자를 다시 풀지 않고 이것을 쓴다. 빈 칸(None)은 그
    출발에 없는 값이다 — 기한의 넣을 것은 손이 알림 자리를 고른 뒤에 짓는다."""
    start: str
    want: object = None          # new — 넣을 일정(기한이 아니면)
    due: tuple | None = None     # new — 기한의 (날, 마감 시각이나 None)
    alongs: tuple = ()           # 함께 넣는 건
    seen: object = None          # 내 일정 한 건의 손잡이
    change: object = None        # 고칠 칸


def guard_change(args, agenda) -> Asked:
    """넣기 · 고치기 · 지우기의 세션 앞 거름 — 표에 없는 손가락 · 빠진 값(``fingers``)과 날 · 시각 · 손잡이 · 함께 넣는 건의 꼴. 넣기 ·
    고치기는 손부터 받는 길이라 세션을 받기 전에 멈춘다. 틀리면 Stop(인자). 지은 값을 ``Asked`` 로 낸다."""
    start = fingers(args)
    try:
        if start == "new" and getattr(args, "due", None) is not None:
            asked = Asked(start, due=due_of(args.due, datetime.now(agenda.KST).date()))
        elif start == "new":
            asked = Asked(start, want=want_of(args, agenda))
        else:
            asked = Asked(start, seen=agenda.Seen.parse(args.handle), change=change_of(args, agenda))
        return replace(asked, alongs=tuple(alongs_of(args, agenda)))
    except agenda.CalendarConfigError as exc:
        raise Stop(EXIT_ARGS, "args", str(exc)) from exc


def guard_show(args, agenda) -> tuple:
    """show 의 세션 앞 거름 — 날 · ``--free`` · ``--hours`` · 사람 파일. 틀리면 Stop(인자). (첫날, 끝날, 비는 때의 구간이나 None, 사람들)을
    낸다."""
    first, last = show_days(args, datetime.now(agenda.KST).date())
    return first, last, free_window(args), ep_command.people_of(args.people_file)


GUARDS = {   # 명령 → 세션 앞 거름. find 는 섞인 조건 · 틀린 날(로그인을 청할 일이 아니다)
    "show": guard_show,
    "find": lambda args, agenda: find_span(args, datetime.now(agenda.KST).date()),
    **{name: guard_change for name in ("preview", *ENDS)},
}


def work(args, agenda) -> dict:
    """명령 하나 — teams-meeting 은 세션 없이 창을 띄우거나 웹 Teams 로 보내거나(보낼 때만 제 세션 판을 돈다 — ``teams_send``) 보낸 것을 다시 읽고 고치고 취소하고(``teams_fix``), 나머지는 세션 앞 거름 뒤 세션 한 판(``ep_command.guarded_session``)을 돈다."""
    if args.command == "teams-meeting":
        if args.confirm is not None and (args.window or args.look):
            raise Stop(EXIT_ARGS, "args", "--confirm 은 보내기 · --change · --cancel 의 것이다. 다음: 보낼 것이면 --window · --look 을 빼고, 아니면 --confirm 을 뺀다")
        if not args.change and (args.new_title is not None or args.new_start or args.new_end):
            raise Stop(EXIT_ARGS, "args", "--new-title · --new-start · --new-end 는 --change 와 함께만 받는다. 다음: 보낸 회의를 고칠 것이면 --change 를 더한다")
        if args.look or args.change or args.cancel:
            return teams_fix(args, agenda)
        return teams_meeting(args, agenda) if args.window else teams_send(args, agenda)   # 창은 일정 앱 · 세션에 안 닿는다
    return ep_command.guarded_session(args, GUARDS, lambda a, f, *held: run(a, f, agenda, *held), (agenda.SessionExpired, agenda.SessionMissing),
                                      MUTATING, agenda)


def main() -> int:
    """명령 입구 — 인자를 읽고 일정 손을 실어 ``work`` 의 답을 JSON 하나로 찍는다(``ep_command.finish`` — 답의 끝 낱말 moved 는 종료 4)."""
    ep_command.utf8_out()
    args = parser().parse_args()
    return ep_command.finish(lambda agenda: work(args, agenda), "agenda", HERE, indent=INDENT, app_error="CalendarError",
                             args_errors=("CalendarConfigError",), stale=STALE)   # 설정 · 인자가 틀린 것은 2


if __name__ == "__main__":
    sys.exit(main())
