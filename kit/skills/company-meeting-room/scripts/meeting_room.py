"""비는 회의실 · 그날 현황 · 내 예약 · 즐겨찾기와 참석자 그룹을 보이고, 예약을 넣고 고치고 취소하는 판을 짓는다 — 한 번에 싣는 회의실 수, 막는 까닭(지난 시각 · 겹침 · 남의 예약 …)과 알릴 것, 참석자 더하고 빼기, 업무일 반복의 회차 수, 끝난
뒤 하는 말이 여기서 정해지고, 앱에 묻고 보내는 것은 `mrs` 가, Teams 자동 기록을 켜는 것은 company-teams 의 `teams_record` 가 한다.

부르는 꼴::

    python -X utf8 -I meeting_room.py --help     # 지도 — 출발 × 바꿀 것 × 끝 · 읽기. 아래 표(STARTS · CHANGES · ENDS · READS)에서 짓는다

    시각은 다 서울 벽시계 ``YYYY-MM-DD HH:MM`` 이고, 답의 ``start`` · ``end`` 도 그 꼴이라 그대로 다음 명령(이 스킬 · 회사 일정)에 준다.
    참석자는 메일 주소로 준다 — 사람은 스킬 company-directory 의 find 로 정하고, 그 --out 이 쓴 주소 파일(한 줄에 하나 · ``#`` 뒤는 버린다)을
    ``--to-file`` 로, 주소록이 쓴 사람 파일(people.json)은 ``--people-file`` 로 그대로 준다.

한 번 부름이 예약 한 건을 한 번 다룬다 — 출발 하나(새 예약 · 내 예약 한 건 · 본뜰 예약)에 바꿀 것을 아무 조합으로 주고 끝 하나로
맺는다. 넣기 · 고치기 · 취소는 참석자에게 회사 메일로 안내가 가 되돌릴 수 없어, 한 건을 여러 번에 나눠 바꾸지 않는다(부를 때마다
안내가 간다). 없는 손가락을 주면 그 일을 어디서 하는지 대며 종료 2 로 멈춘다.

하는 일 — 사내 세션(형제 스킬 ep-login)으로 회의실 예약 앱의 출입증을 받아 부른다. 판단(무엇을 넣을까 · 사람이 확인했나)은 여기 없다 —
바꾸는 명령은 사람이 그 한 건을 확인한 뒤에만 부르고, 열쇠가 그 확인을 손 안에서 지킨다(``references/DESIGN.md`` 「열쇠」).

내는 것 — 표준 출력에 JSON 하나. 종료 값과 그 뜻은 맨 위 ``--help`` 의 범례(``EXITS`` — ``ep_command.exit_legend``)가 낸다.
preview 는 ``state``(ready · blocked) · ``blocks``(못 하는 까닭) · ``notes``(할 수는 있으나 사람이 알아야 할 것) ·
``key`` 와, 넣을 회의에 Teams 링크가 붙으면 자동 기록을 켜나(``record_plan``)를, 바꾸는 명령은 ``state`` 와 사람에게 할 말 · 다음 걸음이 든 ``state_word`` 를,
켰으면 그 끝(``record`` 의 state · say)을 낸다. 예약 줄의 ``attendees`` 는 이름과 메일
주소, ``teams`` 는 Teams 링크 · 회의 ID · 암호(현황 ``day`` 의 남의 줄은 붙었다는 것만)다. 취소 ``key`` 는 내가 주관한 줄(mine ·
day · preview 의 was · 넣기 · 고치기의 답)에만 선다.
"""

from __future__ import annotations

import argparse
import functools
import importlib
import pathlib
import sys
import time
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))   # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
TEAMS_SCRIPTS = HERE.parents[1] / "company-teams" / "scripts"   # 형제 스킬 — 자동 기록을 켜는 손
import ep_command
from ep_command import (DAY_HELP, EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_STALE, EXIT_TOOL, OUT_BYTES, SEOUL as KST, STAMP_HELP, WEEKDAYS, Change, MapHelp, NotYet,
                        STALE, Start, Stop, day_of, gaps_of, given, stamp, stamp_of, start_usage)
from ep_session import squash  # noqa: E402 — 이름을 견주기 꼴로 누른다

MINE_DAYS = 14                            # 내 예약을 기본으로 보이는 날 수 — 오늘까지 쳐서 두 주
MOST_PAST = 31                            # mine 한 번이 받는 지난 날 수 — 지난 것은 회사 전체 예약에서 골라내 하루에도 수백 줄이다
PAST_STEP = 7                             # 그 회사 전체 예약을 한 번에 받는 날 수
MOST_ROOMS = 60                           # rooms 답에 싣는 회의실 수 — count 는 다 센 수다
SLOT = timedelta(minutes=30)              # 회의실 앱의 칸 — 예약은 :00 · :30 에 서고 끝난다
MOST_FREE = 40                            # free 답에 싣는 빈 회의실 수
ROOM_GAPS_ONLY = ("gaps 는 방이 비는 때뿐이다 — 사용자 본인과 참석자의 일정은 이 손이 안 본다. 때를 고르려면 스킬 company-calendar 의 "
                  "show <날> --people-file <주소록이 쓴 people.json> --free <분> --hours <구간>(본인 일정도 함께 센다)의 비는 때와 견줘 둘 다 비는 때를 고른다")
MOST_GRID = 30                            # day 답에 싣는 회의실 수 — 한 회의실의 그날 예약이 한 묶음이다
MOST_PLACES = 80                          # 걸린 회의실이 없을 때 보이는 자리(지역 · 건물 · 층) 수
MOST_CANDIDATES = 15                      # 회의실이 여럿 걸릴 때 message 에 보이는 후보 수
LIVE = ("confirmed", "pending_approval")  # 회의실을 쥔 예약의 상태 — cancelled · rejected 는 비운 것이다
STATUS_WORDS = {"confirmed": "확정", "pending_approval": "승인 대기", "cancelled": "취소됨", "rejected": "거절됨"}
INDENT = 1
TEAMS_FIELDS = {"link": "join_url", "meeting_id": "meeting_id", "passcode": "meeting_password"}   # 답의 이름 → 예약 줄 teams_meeting 의 칸
SERIES_ID = "recurring_id"                # 반복의 회차를 묶는 칸
MOST_OCCURRENCES = 120                    # 반복 예약 하나가 가질 수 있는 회차 수의 끝 — 넘으면 막고 끝 날을 당기라 한다
UNKNOWN_NEXT = ("회의 참석자는 사람 한 명씩이다 — 부서 주소(dept_…)면 스킬 company-directory 의 find --dept <부서> --out <폴더> 로 부서원 주소 파일을 받아 "
                "--to-file · --add-to-file 로 주고, 사외 주소는 여기서 넣지 않는다")
SCREEN = "https://mrs.posco.net/scheduler"   # 사람이 쓰는 회의실 예약 화면 — 아직 없는 손가락을 거기서 하시라 권한다
UNMEASURED = "회사에서 안 쟀다"             # 지은 손가락 가운데 회사에서 그 판을 아직 안 잰 자리의 표시 — --help 와 preview 의 notes 가 같은 말을 쓴다


# ── 손가락의 표 — 출발 × 바꿀 것 × 끝. 손가락을 더하거나 빼는 일은 이 표의 줄과 그 일을 하는 손 하나다(칸의 꼴은 ep_command) ──────
@dataclass(frozen=True)
class End:
    """끝 하나 — 누르는 단추. 다 참석자에게 안내가 가고 되돌릴 수 없다."""
    word: str
    starts: tuple
    key: str                 # 무엇이 사람의 확인을 지키나 — --help 의 지도
    changes: bool = True     # 바꿀 것을 받나 — 안 받는 끝에 주면 멈춘다


STARTS = {
    "new": Start("새 예약", "예약 창을 빈 칸에서 연다"),
    "booking": Start("내 예약 한 건", "예약 고치기 창 — 내가 주관한 예약(반복 예약은 빼고). mine 의 id", "--id"),
    "copy": Start("예약 본뜨기", "예약 창을 그 예약의 회의실 · 제목 · 설명 · 참석자로 채워 새로 연다 — 원래 예약은 그대로다. mine 의 id",
                  "--copy"),
    "series": Start("반복 예약 전체", "반복의 모든 회차를 한 번에 — 내가 주관한 반복의 회차 id 하나(mine 의 줄의 series)로 고른다. "
                    f"첫 회차가 지난 반복은 안 다룬다(그 판은 {UNMEASURED})", "--series"),
}
ALL = tuple(STARTS)
ONE = ("new", "booking", "copy")          # 예약 한 건의 창 — 반복 전체는 시각 · 회의실을 안 바꾼다
HELD = ("booking", "copy", "series")      # 있던 예약에서 출발한다 — 참석자를 더하고 뺄 것이 있다
IN_PLACE = ("booking", "series")          # 있던 예약을 그 자리에서 다룬다(고치기 · 취소의 출발) — 새 예약이 서지 않는다
SERIES_FIXED = "반복 전체의 시각 · 회의실 바꾸기는 아직 안 쟀다 — 사람에게 회의실 예약 화면에서 하시라 권한다"
NEW_EMPTY = "새 예약은 참석자가 비어 있다 — --to · --to-file 로 준다"
CHANGES = {
    "room": Change((("--room", {"action": ep_command.Again}),), ONE, "회의실 — id 나 회사 · 이름 · 지역 · 건물 · 층의 일부(한 곳만 걸려야 한다)", SERIES_FIXED,
                   need=("new",), unmeasured=("booking",)),
    "title": Change((("--title", {}),), ALL, "제목", need=("new",)),
    "start": Change((("--start", {}),), ONE, "시작 — 있던 예약 · 본뜨기에 시작만 주면 길이를 그대로 둔다", SERIES_FIXED,
                    need=("new", "copy")),
    "end": Change((("--end", {}),), ONE, "끝 — 있던 예약 · 본뜨기에서 끝을 안 말했으면 안 준다(길이가 그대로다)", SERIES_FIXED, need=("new",)),
    "until": Change((("--until", {"metavar": "YYYY-MM-DD"}),), ("new", "copy"),
                    "반복 — 이 날까지 업무일(주말 · 공휴일 빼고)마다 같은 시각에 한 회차씩. 공휴일은 앱이 뺀다",
                    "반복은 새로 넣을 때만 정한다 — 있던 예약을 반복으로 바꾸지 않는다. 반복 전체는 --series 로 고친다"),
    "note": Change((("--note", {}),), ALL, "설명"),
    "to": Change((("--to", {"nargs": "*"}), ("--to-file", {"nargs": "*"}),
                  (ep_command.PEOPLE_FLAG, {"action": "append", "metavar": "파일",
                                            "help": f"{ep_command.PEOPLE_HELP} — 사람마다 그 메일 주소로 참석자에 넣는다(주관자인 나는 뺀다)"})), ALL,
                 "참석자 — 메일 주소(빈칸 · 쉼표로 여럿, 파일은 한 줄에 하나) · 주소록의 사람 파일. 있던 예약 · 본뜨기의 참석자를 이 사람들로 "
                 "통째로 간다"),
    "add_to": Change((("--add-to", {"nargs": "*"}), ("--add-to-file", {"nargs": "*"})), HELD,
                     "참석자 더하기 — 있던 참석자는 그대로 두고 더한다", NEW_EMPTY),
    "drop_to": Change((("--drop-to", {"nargs": "*"}),), HELD, "참석자 빼기 — 지금 참석자의 메일 주소(mine · preview 의 attendees)", NEW_EMPTY),
    "group": Change((("--group", {}),), ALL, "참석자 그룹 더하기 — 내 참석자 그룹(prefs 의 groups) 이름. 있던 참석자는 그대로 두고 그 사람들을 더한다"),
}
# 아직 없는 손가락 — 회사에서 그 화면 동작을 재 오면 이 줄을 걷고 CHANGES 한 줄과 그 일을 하는 손 하나를 더한다
ON_SCREEN = f"사람에게 회의실 예약 화면({SCREEN})에서 하시라 권한다"
NOT_YET = {
    "repeat": NotYet("주기를 고른 반복(매주 · 격주 · 매달)", "회의실 예약 앱의 반복은 업무일마다 하나뿐이다 — 날마다면 --until 로 넣는다. "
                     f"주기가 있으면 한 회차씩 잡을지 회의실 예약 화면({SCREEN})에서 하실지 사람에게 여쭌다", (("--repeat", {"metavar": "주기"}),)),
    "rooms": NotYet("여러 회의실 묶어 잡기", f"--room 은 한 곳만 받는다. {ON_SCREEN} — 한 곳씩 따로 잡으면 참석자에게 안내가 따로 간다",
                    again="room"),
    "approve": NotYet("승인하기 · 승인 요청 보기", ON_SCREEN),
    "reply": NotYet("참석 답(수락 · 거절)", "회의 안내 메일이나 회의실 예약 화면에서 사람이 한다"),
}
ENDS = {
    "book": End("넣기", ("new", "copy"), "--confirm <preview 의 key>"),
    "change": End("고치기", IN_PLACE, "--confirm <preview --id · --series 의 key>"),
    "cancel": End("취소", IN_PLACE, "--confirm <그 줄의 key>(mine 의 줄 · preview --id 의 was) — 반복 전체는 preview --series 의 was 의 key", changes=False),
}
READS = {
    "rooms": "회의실 찾기 — [낱말 …](회사 · 이름 · 지역 · 건물 · 층의 일부, 다 든 곳) [--favorites]",
    "free": "그 시각에 빈 회의실 — --start · --end 내내 빈 곳과 다음 예약까지 비는 길이(free_for). --minutes <분> 이면 그 구간 안에서 그만큼 비는 곳과 때 · "
            "[--where <건물 · 층>] [--people <주관자 든 인원>] [--favorites]",
    "day": "예약 현황 — [낱말 …] [--date <날>] 에 걸린 회의실들의 그날 예약. 내가 주관한 줄에 참석자 · 취소 key",
    "mine": f"내 예약 — [첫날 [끝날]](기본 오늘부터 두 주 · 지난 날은 한 번에 {MOST_PAST} 날까지) 내가 주관한 것과 나를 부른 것. 줄마다 Teams 링크 · 회의 ID · 암호, "
            "내가 주관한 줄에 취소 key — 지난 줄에는 key 가 없고 링크가 없을 수 있다",
    "prefs": "내 설정 — 즐겨찾는 회의실과 참석자 그룹(그룹마다 사람 이름 · 메일)",
}
# 내 설정 바꾸기 — 하나씩. 남에게 알림이 안 가지만 남이 든 그룹을 짓는 일이라 예약과 같은 열쇠로 지킨다
PREF_ACTIONS = {
    "favorite": ("--favorite", "즐겨찾는 회의실에 넣기 — 회의실 id 나 회사 · 이름 · 지역 · 건물 · 층의 일부"),
    "unfavorite": ("--unfavorite", "즐겨찾는 회의실에서 빼기 — 같은 꼴"),
    "save_group": ("--save-group", "참석자 그룹 짓기 · 갈기 — 그룹 이름. 사람은 --to · --to-file(메일 주소). 같은 이름이 있으면 그 사람들로 통째로 간다"),
    "drop_group": ("--drop-group", "참석자 그룹 지우기 — 그룹 이름"),
}
PREF_HELP = (f"⚠ 내 설정 하나 바꾸기 — {' · '.join(flag for flag, _ in PREF_ACTIONS.values())}. --confirm 없이 부르면 미리 보기 · key, 그 key 로 다시 "
             "부르면 바꾼다(인자는 pref --help)")
MUTATING = (*ENDS, "pref")
# 이 명령이 내는 종료 값 — 뜻은 ep_command 의 한 표가 든다. 「보인 판과 다르다」는 4 와 답의 state(STALE)를 함께 낸다
# (종료 값만으로는 「달라졌다」와 「이미 됐다」를 못 가른다 — 답의 낱말이 가른다)
EXITS = ep_command.exit_legend((EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION, EXIT_STALE))

# 바꾸는 명령의 끝 — 낱말 하나가 뜻 하나다
HOLD_BOOKING = "다음: 이 줄의 id · key 를 들고 있다가 「방금 것 취소 · 시간 바꿔 줘」에 쓴다"   # 넣은 예약이 선 답의 다음 걸음
SAY_RECORD = ". record 가 있으면 그 say 를 전한다"
LINK_READS, LINK_EVERY = 3, 3        # 넣은 예약에 Teams 링크가 붙었나 읽는 횟수와 사이(초)
STATE_WORDS = {
    "already": "이미 넣은 예약입니다 — 앞 부름이 넣었습니다(내 예약에서 같은 회의실 · 시각 · 제목을 읽었습니다). 다시 넣지 않았습니다. "
               + HOLD_BOOKING + ". 자동 기록은 이 부름이 안 켰다 — 앞 답을 못 봤고 켤 회의면 스킬 company-teams 의 record-auto 에 teams.link 를 준다",
    "booked": "예약했습니다(내 예약에서 다시 읽어 확인했습니다). 참석자께는 회의 안내가 회사 메일로 갑니다 — 조금 걸릴 수 있습니다. "
              "회사 일정의 Teams 일정함에도 「[회의실 예약] 제목」 줄이 저절로 든다 — 일정 손으로 따로 넣거나 확인하지 않는다. "
              + HOLD_BOOKING + SAY_RECORD,
    "pending": "넣었지만 이 회의실은 승인이 필요해 「승인 대기」입니다 — 승인되면 확정됩니다" + SAY_RECORD,
    "updated": "고쳤습니다(다시 읽어 확인했습니다). 참석자께는 바뀐 안내가 갑니다" + SAY_RECORD,
    "unchanged": "고치기가 들어가지 않았습니다 — 앱의 답이 오기 전에 끊겼고, 내 예약에서 다시 읽으니 고치기 앞 그대로입니다. 다음: 조금 뒤 mine 으로 한 번 더 "
                 "읽고, 그대로면 사람에게 이르고 preview 부터 다시 한다",
    "cancelled": "취소했습니다(내 예약에서 사라진 것을 확인했습니다). 참석자께는 취소 안내가 갑니다. 회사 일정의 Teams 일정함의 "
                 "「[회의실 예약]」 줄도 함께 사라진다 — 일정 손으로 따로 지우거나 확인하지 않는다",
    "gone": "내 예약에 그 예약이 없습니다 — 이미 취소됐거나 id 가 틀렸습니다. 다음: mine 으로 내 예약을 읽어 보인다",
    "refused": "여기서는 하지 않습니다 — 답의 reason 에 맞는 말을 그대로 전한다",
    STALE: "보여 드린 뒤 그 사이에 바뀐 것이 있어 하지 않았습니다. 다음: 답의 preview · booking(지금 판)을 보이고 다시 묻는다",
    "blocked": "할 수 없습니다 — 답의 blocks 를 그대로 전한다",
    "unsure": "됐는지 확인하지 못했습니다. 다음: 다시 부르지 말고 mine 으로 읽어 보인다",
    "saved": "내 설정을 바꿨습니다(앱이 낸 설정에서 확인했습니다). 남에게 가는 알림은 없습니다",
}
word_answer = functools.partial(ep_command.word_answer, STATE_WORDS)   # 끝 낱말과 그 말의 답
REFUSE_WORDS = {
    "not_mine": "내가 주관한 예약이 아니라 고치거나 취소하지 않습니다 — 주관하신 분께 부탁하거나 회의실 예약 화면에서 해 주세요. "
                "같은 사람들로 새로 잡으려면 --copy 로 본뜬다",
    "series": "반복 예약의 회차입니다 — 회차 하나만 고치거나 취소하는 길은 아직 안 쟀습니다. 반복 전체는 --series <이 id> 로 하고, "
              "회차 하나만은 회의실 예약 화면에서 해 주세요",
    "single": "반복 예약이 아닙니다 — 한 건은 --id 로 고치고 취소한다",
}



# ── 표에서 짓는 것 — 지도 · 인자 거르기 ────────────────────────────────────────────────────────────
def day_help() -> str:
    """--help 의 머리 — 오늘과 받는 날 · 시각 꼴, 날짜 표. 요일로 말한 날을 모델이 고르는 자리다."""
    return "\n".join([f"회의실 예약 — 보기 · 넣기 · 고치기 · 본떠 넣기 · 취소. {ep_command.today_word()}", ep_command.when_help("when 으로"),
                      f"  {ep_command.weekday_help()}"])


def change_map() -> str:
    """한 건을 바꾸는 지도 — 출발 × 바꿀 것 × 끝. 받지 않는 자리에서 그 일을 어디서 하나는 멈추는 답(``refuse_foreign``)만 든다."""
    marked = {k: replace(c, elsewhere="") for k, c in CHANGES.items()}
    lines = [ep_command.map_head("예약"), "", "출발"]
    lines += [f"  {k:<8} {s.takes + ' <id>' if s.takes else '(출발 인자 안 줌)':<12} {s.word} — {s.screen}" for k, s in STARTS.items()]
    lines += ["", ep_command.changes_head(UNMEASURED)]
    lines += ep_command.change_lines(marked, list(STARTS), 28, "preview 의 notes 로 사람에게 알린다")
    lines += ["", "끝 (⚠ 참석자에게 회사 메일로 안내가 가고 되돌릴 수 없다 — 사람이 그 한 건을 보고 「네」 한 뒤에만)", "  preview 미리 보기와 key — 안 바꾼다"]
    lines += [f"  {k:<7} 출발 {' · '.join(e.starts):<12} {e.word} — 열쇠: {e.key}" + ("" if e.changes else " · 바꿀 것은 안 받는다")
              for k, e in ENDS.items()]
    return "\n".join(lines)


def finger_map() -> str:
    """맨 위 --help 의 지도 — 표에서 짓는다. 인자가 있는 아직 없는 손가락은 이름만 든다(어디서 하나는 멈추는 답이 댄다)."""
    asked = [(n.flags[0][0] if n.flags else f"{CHANGES[n.again].flags[0][0]} 거듭", n.word) for n in NOT_YET.values() if n.flags or n.again]
    lines = [change_map(), "", "읽기"] + [f"  {k:<6} {w}" for k, w in READS.items()]
    lines += [f"  {'pref':<6} {PREF_HELP}"]
    lines += ["", "아직 없는 손가락", f"  주면 어디서 하나를 대며 멈춘다 — {' · '.join(f'{flag}({word})' for flag, word in asked)}"]
    lines += [f"  {n.word} — {n.where}" for n in NOT_YET.values() if not (n.flags or n.again)]
    return "\n".join(lines)


# 표에 대 본 부름을 멈추는 말 — 까닭과 다음 걸음. 표(STARTS · ENDS)의 낱말은 멈추는 손가락이 채운다
END_TAKES_NONE = "{end}({end_word})는 바꿀 것을 안 받는다. 다음: 고치려면 change 로 부른다"


def fingers(args) -> str:
    """부른 명령의 출발을 고르고 표에 대 본다 — 아직 없는 손가락 · 출발에 없는 끝 · 출발에 없는 손가락 · 바꿀 것을 안 받는 끝 · 빠진
    값을 차례로 거른다(저마다 그 일을 어디서 하는지 대며 Stop(인자)). 출발을 낸다."""
    ep_command.refuse_not_yet(args, NOT_YET, CHANGES)
    start = ep_command.pick_start(args, STARTS)
    end = end_of(args, start)
    ep_command.refuse_foreign(args, CHANGES, start, STARTS[start].word)
    refuse_changes(args, end)
    ep_command.refuse_missing(args, CHANGES, start, STARTS[start].word)
    return start


def end_of(args, start: str) -> str:
    """부른 명령이 맺는 끝 — preview 는 그 출발의 끝 가운데 바꿀 것을 받는 것이다. 그 끝이 그 출발에 없으면 Stop(인자)."""
    ends = [k for k, e in ENDS.items() if start in e.starts]
    end = args.command if args.command != "preview" else next(k for k in ends if ENDS[k].changes)
    ep_command.refuse_end(STARTS, ENDS, start, end)
    return end


def refuse_changes(args, end: str) -> None:
    """바꿀 것을 안 받는 끝(취소)에 바꿀 것을 주었으면 Stop(인자)."""
    if not ENDS[end].changes and any(given(args, c) for c in CHANGES.values()):
        raise Stop(EXIT_ARGS, "args", END_TAKES_NONE.format(end=end, end_word=ENDS[end].word))


# ── 시각 ────────────────────────────────────────────────────────────────
def iso(t: datetime) -> str:
    """시각을 서울 시간대가 붙은 ISO 글자로 쓴다."""
    return t.astimezone(KST).isoformat(timespec="seconds")


def utc(t: datetime) -> str:
    """서울 시각을 앱이 받는 UTC 글자로 쓴다."""
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def parse_app(text: str) -> datetime:
    """앱이 쓰는 UTC 글자를 서울 시각으로 읽는다."""
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(KST)


def gone(t: datetime, now: datetime) -> bool:
    """지난 시각인가 — 칸(``SLOT``) 단위로 가른다. 지금이 든 칸은 아직 쓰는 칸이라 지난 것이 아니다 — 15:09 에 「지금」 잡는 방은 15:00 칸부터다."""
    return t < slot_of(now)


def slot_of(t: datetime) -> datetime:
    """``t`` 가 든 칸의 처음."""
    return t.replace(minute=t.minute - t.minute % (SLOT.seconds // 60), second=0, microsecond=0)


def slot_end(t: datetime) -> datetime:
    """``t`` 를 닫는 칸의 끝 — 칸의 처음이면 그대로다."""
    s = slot_of(t)
    return s if s == t else s + SLOT


def lasting(a: datetime, b: datetime) -> str:
    """비는 길이의 한 마디 — 「1시간 30분」."""
    m = int((b - a).total_seconds() // 60)
    return " ".join(filter(None, (f"{m // 60}시간" if m >= 60 else "", f"{m % 60}분" if m % 60 else "")))


def day_bounds(first: date, last: date) -> tuple[datetime, datetime]:
    """서울 하루(들)의 처음(첫날 0 시)과 끝(끝날 다음 날 0 시) — 그 날들에 걸친 예약을 가리는 구간이다."""
    return datetime.combine(first, datetime.min.time(), KST), datetime.combine(last + timedelta(days=1), datetime.min.time(), KST)


def day_span(first: date, last: date) -> tuple[str, str]:
    """서울 하루(들)의 처음과 끝을 앱이 받는 UTC 로 — 앱은 날짜만 주면 UTC 하루로 읽는다."""
    a, b = day_bounds(first, last)
    return utc(a), (b - timedelta(milliseconds=1)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.999Z")


def when(start: datetime, end: datetime) -> str:
    """사람에게 보일 때 한 마디 — 「11월 13일(금) 15:00–16:00」, 날을 넘으면 끝 날까지."""
    s, e = start.astimezone(KST), end.astimezone(KST)
    head = f"{s:%m월 %d일}({WEEKDAYS[s.weekday()]}) {s:%H:%M}"
    return f"{head}–{e:%H:%M}" if s.date() == e.date() else f"{head} – {e:%m월 %d일}({WEEKDAYS[e.weekday()]}) {e:%H:%M}"


# ── 회의실 ──────────────────────────────────────────────────────────────
class Places:
    """층 id → 「지역 건물 층」 · 회사 id · 회사 이름. ``rooms`` 의 회의실에는 층 · 건물 · 회사의 이름이 없어 나무에서 받는다 — 회사가 달라도
    「포항 본사」 처럼 지역 · 건물 이름이 같은 곳이 있어, 회사 이름 없이는 어느 회사의 방인지 안 갈린다."""

    def __init__(self, hierarchy: list):
        self.where, self.company, self.company_name = {}, {}, {}
        for co in hierarchy:
            for loc in co.get("locations", []):
                for b in loc.get("buildings", []):
                    for f in b.get("floors", []):
                        self.where[f["id"]] = f"{loc.get('name', '')} {b.get('name', '')} {f.get('name', '')}".strip()
                        self.company[f["id"]] = co.get("id", "")
                        self.company_name[f["id"]] = co.get("name", "")

    def of(self, room: dict) -> str:
        """회의실 하나의 「지역 건물 층」 — 나무에 없는 층이면 빈 글자."""
        return self.where.get(room.get("floor_id"), "")

    def owner(self, room: dict) -> str:
        """회의실 하나의 회사 이름 — 나무에 없는 층이면 빈 글자."""
        return self.company_name.get(room.get("floor_id"), "")


def room_row(room: dict, places: Places) -> dict:
    """사람에게 보일 회의실 한 줄 — id · 이름 · 회사 · 자리 · 정원 · 승인 대기 · 예약할 수 있나 · Teams 링크가 붙나."""
    perm = (room.get("policy") or {}).get("reservation_permission") or {}
    teams = (room.get("policy") or {}).get("teams_integration") or {}
    return {"id": room["id"], "name": room["name"], "company": places.owner(room), "where": places.of(room), "capacity": room.get("capacity"),
            "type": room.get("room_type"), "approval": bool(perm.get("require_approval")),
            "bookable": bool(perm.get("user_can_reserve", True)) and bool(room.get("is_active", True)),
            "teams_link": bool(teams.get("meeting_link"))}


def find_rooms(rooms: list, places: Places, word) -> list:
    """회사 · 이름 · 지역 · 건물 · 층에 낱말이 다 든 회의실 — 낱말은 문자열이나 그 목록이고, 띄어쓰기는 안 가린다."""
    keys = [squash(k) for k in (" ".join(word) if isinstance(word, (list, tuple)) else (word or "")).split()]
    if not keys:
        return rooms
    return [r for r in rooms if all(k in squash(f"{places.owner(r)} {places.of(r)} {r['name']}") for k in keys)]


def no_match(rooms: list, places: Places, word) -> str:
    """낱말에 걸린 회의실이 없다는 말 — 다 찼다는 말과 갈리게, 있는 자리들을 함께 대어 부르는 쪽이 뜻으로 고르게 한다."""
    where = list(dict.fromkeys(filter(None, map(places.of, rooms))))
    rest = f" · 그 밖 {len(where) - MOST_PLACES} 곳" if len(where) > MOST_PLACES else ""
    return NO_MATCH.format(word=" ".join(word) if isinstance(word, (list, tuple)) else word, places=" · ".join(where[:MOST_PLACES]) + rest)


def one_room(rooms: list, places: Places, word: str) -> dict:
    """낱말 하나로 회의실 하나를 고른다 — id · 낱말이 다 든 곳 · 이름이 꼭 같은 곳 차례로, 없거나 여럿이면 Stop(인자)."""
    exact = [r for r in rooms if r["id"] == word]
    got = exact or find_rooms(rooms, places, word)
    if len(got) == 1:
        return got[0]
    if not got:
        raise Stop(EXIT_ARGS, "args", f"「{word}」에 걸리는 회의실이 없다. 다음: rooms 에 더 짧은 말을 주어 찾거나, rooms 만 불러 있는 이름 가운데 뜻이 맞는 곳을 고른다")
    named = [r for r in got if r["name"] == word]
    if len(named) == 1:
        return named[0]
    listed = "; ".join(f"{places.of(r)} {r['name']} ({r['id']})" for r in got[:MOST_CANDIDATES])
    raise Stop(EXIT_ARGS, "args", f"「{word}」에 회의실이 {len(got)} 곳 걸린다 — {listed}. 다음: 사람에게 고르게 하고 그 id 로 다시 부른다")


def cross_company(room: dict, places: Places, me: dict) -> bool:
    """남의 회사 회의실인데 그 회사가 타사 예약을 안 받는다 — 앱의 미리 검사도 같은 까닭으로 막는다."""
    owner = places.company.get(room.get("floor_id"))
    allow = ((room.get("policy") or {}).get("reservation_restrictions") or {}).get("allow_cross_tenant_reservation")
    return bool(owner) and owner != me.get("company_id") and not allow


# ── 예약 ────────────────────────────────────────────────────────────────
def live(r: dict) -> bool:
    """살아 있는 예약인가 — 상태가 ``LIVE`` 에 든다."""
    return r.get("status") in LIVE


def overlaps(r: dict, start: datetime, end: datetime) -> bool:
    """예약 줄이 ``start`` ~ ``end`` 에 겹치나."""
    return parse_app(r["start_time"]) < end and start < parse_app(r["end_time"])


def person(p) -> str:
    """앱의 사람 칸(사람 dict 나 글자)에서 보일 이름 — 이름이 없으면 메일 주소."""
    if isinstance(p, dict):
        return p.get("display_name") or p.get("name") or p.get("email") or ""
    return str(p or "")


def mine_to_change(r: dict, me_id: str) -> bool:
    """내가 주관한 예약인가 — 앱의 ``isOrganizer`` 가 있으면 그것, 없으면 주관자 id 를 견준다. 모르면 거짓이다."""
    if "isOrganizer" in r:
        return r["isOrganizer"] is True
    org = r.get("organizer_id")
    return bool(me_id) and (org.get("id") if isinstance(org, dict) else org) == me_id


def is_series(r: dict) -> bool:
    """반복 예약의 회차인가 — 회차는 ``recurring_id`` 하나로 묶인다. 회차 줄의 ``is_recurring`` · ``recurring_end_date`` 는 비어
    온다(넣을 때만 보내는 칸)."""
    return bool(r.get(SERIES_ID))


def refusal(r: dict, me_id: str, start: str = "booking") -> str:
    """고치기 · 취소를 안 하는 까닭(``REFUSE_WORDS`` 의 열쇠) — 빈 글자면 한다. 한 건(``booking``)은 회차를, 반복 전체(``series``)는
    회차가 아닌 예약을 거절한다."""
    if not mine_to_change(r, me_id):
        return "not_mine"
    if start == "booking" and is_series(r):
        return "series"
    if start == "series" and not r.get(SERIES_ID):
        return "single"
    return ""


def start_id(args, start: str, among: tuple = ALL) -> str | None:
    """이 출발이 가리키는 예약의 id(그 출발의 인자 값) — 인자가 없는 출발(새 예약)이거나 ``among`` 밖의 출발이면 None. 출발 예약 읽기 ·
    취소 · 보내기 · 겹침에서 저 자신 빼기가 다 이것으로 받는다."""
    return getattr(args, STARTS[start].dest, None) if STARTS[start].takes and start in among else None


def series_rows(mine: list, r: dict) -> list:
    """그 회차와 같은 반복의 살아 있는 회차 — 내 예약 목록(``app.mine()`` 의 답 — 부르는 쪽이 받아 넘긴다)에서 시작 차례로."""
    sid = r.get(SERIES_ID)
    return sorted((x for x in mine if x.get(SERIES_ID) == sid and live(x)), key=lambda x: x["start_time"])


def series_key(rows: list) -> str:
    """반복 전체의 열쇠 — 회차마다의 줄 열쇠를 묶는다. 보인 뒤 회차 하나라도 바뀌거나 늘고 줄면 달라진다."""
    return ep_command.fingerprint([[row_key(x) for x in rows]])


def workdays(first: date, last: date) -> list:
    """첫 날부터 끝 날까지의 업무일(월 ~ 금) — 앱은 여기서 공휴일을 더 뺀다."""
    out, d = [], first
    while d <= last:
        if d.weekday() not in ep_command.WEEKEND:
            out.append(d)
        d += timedelta(days=1)
    return out


def series_took(mine: list, rid: str, body: dict) -> bool:
    """반복 전체 고치기가 회차마다 섰나 — 살아 있는 회차 모두의 제목 · 설명 · 참석자가 보낸 몸통과 같다. 앱이 센 수가 아니라 다시
    읽은 내 예약 목록(``mine``)의 줄로 가린다."""
    base = mine_row(mine, rid)
    if base is None:
        return False
    want = ((body["title"] or "").strip(), body["user_description"] or "", sorted(a["email"].casefold() for a in body["attendees"]))
    return all(((x.get("title") or "").strip(), x.get("user_description") or "",
                sorted(a["email"].casefold() for a in kept_attendees(x))) == want for x in series_rows(mine, base))


def kept_attendees(r: dict) -> list:
    """예약 줄의 참석자를 앱의 꼴 그대로 메일 · 이름 · 사번으로 옮긴다 — 더하기 · 빼기가 있던 참석자를 이 꼴로 둔다."""
    out = []
    for a in r.get("attendees") or []:
        emp = a.get("employee_id")
        row = {"email": a.get("email") or "", "name": person(emp) or a.get("email") or ""}
        if isinstance(emp, dict) and emp.get("id"):
            row["employee_id"] = emp["id"]
        elif isinstance(emp, str) and emp:
            row["employee_id"] = emp
        out.append(row)
    return out


def row_key(r: dict) -> str:
    """예약 줄의 열쇠 — 그 줄이 보인 것(제목 · 시각 · 회의실 · 참석자 · 상태 · 설명)의 해시. 취소가 지금의 줄과 견준다. 앱이 저절로
    고치는 칸(Teams 링크 · 고친 시각)은 안 싣는다 — 넣은 직후 링크가 붙어도 열쇠가 그대로다."""
    return ep_command.fingerprint([r.get("id"), r.get("title"), r.get("start_time"), r.get("end_time"), sorted(r.get("room_ids") or []),
                                   sorted(a["email"].casefold() for a in kept_attendees(r)), r.get("status"), r.get("user_description")])


def teams_of(r: dict) -> dict:
    """예약 줄의 Teams 회의 — 들어가는 링크 · 회의 ID · 암호. 링크가 없으면 빈 dict."""
    t = r.get("teams_meeting") or {}
    if not t.get("join_url"):
        return {}
    return {k: t[src] for k, src in TEAMS_FIELDS.items() if t.get(src)}


def booking_row(r: dict, me_id: str = "", names: dict | None = None, *, people: bool = True, keyed: bool = True) -> dict:
    """사람에게 보일 예약 한 줄. ``people`` 이면 참석자(이름 · 메일)와 Teams 링크 · 회의 ID · 암호를, 아니면 Teams 가 붙었다는 것만
    싣는다 — 남의 회의까지 보이는 현황에 남의 회의 링크를 내지 않는다. ``keyed`` 면 내가 주관한 줄에 취소 key 를 싣는다 — 예약
    조회의 줄과 내 예약의 줄은 key 가 싣는 칸이 같아, 어느 줄에서 지어도 취소가 다시 읽은 줄과 맞는다."""
    s, e = parse_app(r["start_time"]), parse_app(r["end_time"])
    out = {"id": r["id"], "title": r.get("title", ""), "day": s.date().isoformat(), "when": when(s, e), "start": stamp(s), "end": stamp(e),
           "rooms": r.get("room_names") or [x.get("name") for x in r.get("rooms", [])] or [(names or {}).get(i, i) for i in r.get("room_ids", [])],
           "status": STATUS_WORDS.get(r.get("status"), r.get("status")), "organizer": person(r.get("organizer_id")),
           "mine": mine_to_change(r, me_id)}
    if people and r.get("attendees"):
        out["attendees"] = [{"name": a["name"], "email": a["email"]} for a in kept_attendees(r)]
    teams = teams_of(r)
    if teams:
        out["teams"] = teams if people else True
    if is_series(r):
        out["series"] = True              # 반복의 회차 — 전체를 다루려면 이 id 를 --series 로 준다
    if keyed and out["mine"]:
        out["key"] = row_key(r)
    return out


def mine_row(mine: list, rid: str):
    """내 예약 목록에서 그 id 의 살아 있는 예약 — 취소 · 거절된 줄은 없는 것으로 본다."""
    return next((r for r in mine if r["id"] == rid and live(r)), None)


def addresses(values, files) -> list[str]:
    """``--to`` 같은 칸의 주소들 — 칸의 값 뒤에 주소 파일의 줄을 이어 나눈다."""
    return ep_command.split_addresses([*(values or ()), *address_lines(files)])


ADDRESS_FILE_NEXT = "다음: 스킬 company-directory 의 find --out 이 끝 줄에 댄 파일 경로를 그대로 준다"   # 주소 파일이 없을 때 그 말 뒤의 걸음


def address_lines(files) -> list[str]:
    """주소 파일들의 줄 — 파일 차례대로, 글 파일의 줄 꼴(``ep_command.text_lines``)로. 없는 파일 · UTF-8 이 아닌 파일 · 못 읽는 파일은
    Stop(인자) — 읽기는 바탕의 글 파일 읽기(``ep_command.text_file``)다."""
    lines = []
    for f in files or ():
        lines += ep_command.text_lines(ep_command.text_file(f, "주소 파일", missing_next=ADDRESS_FILE_NEXT))
    return lines


class Directory:
    """앱의 사람 목록 — 한 부름에서 한 번만 받는다(전사 목록이라 크다)."""

    def __init__(self, app):
        self.app, self.by_mail = app, None

    def resolve(self, emails: list[str]) -> tuple[list, list]:
        """메일 → 앱의 참석자 꼴과 못 찾은 주소. 같은 주소(대소문자 무시)의 한 사람만 잇는다."""
        if not emails:
            return [], []
        if self.by_mail is None:
            self.by_mail = {}
            for u in self.app.directory():
                self.by_mail.setdefault(str(u.get("email", "")).casefold(), u)
        got, missing = [], []
        for m in emails:
            u = self.by_mail.get(m.casefold())
            if u:
                got.append({"employee_id": u["id"], "email": u["email"], "name": person(u)})
            else:
                missing.append(m)
        return got, missing


def find_group(prefs: dict, name: str) -> dict:
    """내 참석자 그룹 하나 — 이름이 같은 것, 없으면 이름에 그 말이 든 것이 하나일 때. 없거나 여럿이면 Stop(인자)."""
    groups = prefs.get("attendee_groups") or []
    got = [g for g in groups if g.get("name") == name] or [g for g in groups if name.casefold() in str(g.get("name", "")).casefold()]
    if len(got) == 1:
        return got[0]
    have = " · ".join(str(g.get("name")) for g in groups) or "없다"
    many = "없다" if not got else f"{len(got)} 개 걸린다"
    raise Stop(EXIT_ARGS, "args", f"참석자 그룹 「{name}」이 {many} — 내 그룹: {have}. 다음: prefs 로 보인다")


def member_emails(g: dict) -> list[str]:
    """그룹 한 벌의 사람 메일 — 멤버 차례대로, 메일이 없는 멤버는 빈 글자."""
    return [m.get("email") or "" for m in g.get("members") or []]


def member_names(groups: list, book: Directory) -> dict:
    """그룹들의 사람 메일(소문자) → 앱의 사람 목록의 이름. 앱의 사람 목록에 없는 주소는 안 든다."""
    got, _ = book.resolve([e for g in groups for e in member_emails(g) if e])
    return {a["email"].casefold(): a["name"] for a in got}


def group_row(g: dict, names: dict) -> dict:
    """사람에게 보일 그룹 — 사람마다 이름과 메일. 이름을 모르는 주소는 이름 없이 둔다."""
    return {"name": g.get("name", ""), "members": [{"name": names.get(e.casefold(), ""), "email": e} for e in member_emails(g)]}


NO_MAIL_BLOCK = "사람 파일에 메일 주소가 없는 분이 있어 참석자로 못 넣는다: {who} — 주소록으로 그분을 다시 찾거나 사람에게 주소를 받아 --to 로 준다"
ABSENT_BLOCK = "지금 참석자에 없는 주소라 뺄 수 없다: {who} — mine · preview 의 attendees 주소를 준다"
UNKNOWN_BLOCK = "회의실 예약 앱의 사람 목록에 없는 주소: {who} — " + UNKNOWN_NEXT
COPY_ORGANIZER = "원래 주관자({who})는 참석자에 안 든다 — 함께 부르려면 --add-to 로 그분 주소를 준다"
ME_DROPPED = "사람 파일에 든 나(주관자)는 참석자로 안 넣었다 — 주관자는 참석자로 안 넣어도 회의에 든다"


def attendees_plan(app, args, start: str, base: dict | None, me: dict, file_people: list) -> tuple[list, list, list]:
    """참석자 — (새 참석자, 막는 까닭, 알릴 것). 있던 예약 · 본뜨기의 참석자에서 출발해 --to 로 갈고, --add-to · 그룹으로 더하고,
    --drop-to 로 뺀 뒤, 앱의 사람 목록에 없는 주소를 막는다."""
    book = Directory(app)
    current, notes = start_attendees(start, base, me)
    no_mail, replace_lost = [], []
    if given(args, CHANGES["to"]):
        current, no_mail, me_notes, replace_lost = replaced_attendees(args, me, book, file_people)
        notes += me_notes
    current, add_lost = with_added(current, added_addresses(app, args, me), book)
    current, absent = without_dropped(current, dropped_addresses(args))
    return current, attendee_blocks(no_mail, absent, list(dict.fromkeys([*replace_lost, *add_lost]))), notes


def attendee_blocks(no_mail: list, absent: list, unknown: list) -> list:
    """참석자를 막는 말 — 메일 주소가 없는 사람 파일의 사람 · 지금 참석자에 없어 못 뺀 주소 · 앱의 사람 목록에 없는 주소, 그 차례로 있는 것만."""
    return [said.format(who=", ".join(who)) for said, who in ((NO_MAIL_BLOCK, no_mail), (ABSENT_BLOCK, absent), (UNKNOWN_BLOCK, unknown)) if who]


def start_attendees(start: str, base: dict | None, me: dict) -> tuple[list, list]:
    """출발 예약의 참석자와 알릴 것 — 본뜨기는 나를 빼고(새 예약의 주관자다), 남이 주관한 예약을 본뜨면 원래 주관자가 안 든다고 알린다."""
    current = kept_attendees(base) if base else []
    notes = []
    if start == "copy":
        current = [a for a in current if a.get("employee_id") != me.get("id")]
        if not mine_to_change(base, me.get("id", "")):
            notes.append(COPY_ORGANIZER.format(who=person(base.get("organizer_id"))))
    return current, notes


def replaced_attendees(args, me: dict, book: Directory, file_people: list) -> tuple[list, list, list, list]:
    """--to · --to-file · 사람 파일로 통째로 갈 참석자 — (참석자, 메일 주소가 없는 사람 파일의 사람, 알릴 것, 앱에 없는 주소)."""
    wanted, no_mail, typed = to_line_addresses(args, file_people)
    current, lost = book.resolve(wanted)
    current, notes = without_me(current, me, typed)
    return current, no_mail, notes, lost


def to_line_addresses(args, file_people: list) -> tuple[list[str], list[str], list[str]]:
    """--to 줄(``--to`` · 사람 파일 · ``--to-file``)의 사람 — (그 차례로 나눠 같은 주소는 한 번인 주소, 메일 주소가 없는 사람 파일의 사람,
    주소로 직접 준 것 ``--to`` · ``--to-file``). 사람 파일의 사람(``file_people``)은 세션 앞 거름이 읽은 것이고, 주소 파일은 한 번 읽는다. 주소의 차례가 보낼 몸통과 열쇠에 든다. 참석자 갈기와 그룹 짓기가
    함께 쓰고, 막을지 · 알릴지는 부르는 쪽이 가른다."""
    from_people, no_mail = ep_command.people_mails(people=file_people)
    lines = address_lines(args.to_file)
    typed = ep_command.split_addresses([*(args.to or ()), *lines])
    return ep_command.split_addresses([*(args.to or ()), *from_people, *lines]), no_mail, typed


def without_me(current: list, me: dict, typed: list[str]) -> tuple[list, list]:
    """사람 파일에서 든 나(주관자)를 뺀 참석자와 알릴 것 — 「나와 ○○ 님」으로 찾은 파일이 흔하다. 나는 앱의 사람 열쇠로 가리고(주관자 칸의
    값), 주소로 직접 준 나는 둔다."""
    listed = {a.casefold() for a in typed}
    mine = [a for a in current if a.get("employee_id") == me.get("id") and a["email"].casefold() not in listed]
    if not mine:
        return current, []
    return [a for a in current if a not in mine], [ME_DROPPED]


def added_addresses(app, args, me: dict) -> list[str]:
    """더할 주소 — --add-to · --add-to-file 과 참석자 그룹의 사람(주관자인 나는 빼고). 따로 준 주소와 그룹이 같은 사람을 들면 한 번만."""
    adds = addresses(getattr(args, "add_to", None), getattr(args, "add_to_file", None))
    group = group_addresses(app, args.group, me) if getattr(args, "group", None) else []
    return ep_command.split_addresses([*adds, *group])


def group_addresses(app, name: str, me: dict) -> list[str]:
    """내 참석자 그룹 하나(앱의 설정)의 사람 메일 — 주관자인 나는 뺀다. 그룹이 없거나 여럿 걸리면 Stop(인자)."""
    mine = str(me.get("email", "")).casefold()
    return [e for e in member_emails(find_group(app.prefs(), name)) if e and e.casefold() != mine]


def dropped_addresses(args) -> dict:
    """뺄 주소 — ``--drop-to`` 의 주소, 소문자 → 준 철자."""
    return {d.casefold(): d for d in addresses(getattr(args, "drop_to", None), None)}


def with_added(current: list, adds: list[str], book: Directory) -> tuple[list, list]:
    """있던 참석자는 그대로 두고 더한 주소의 사람을 뒤에 — (참석자, 앱에 없는 주소). 더할 주소가 없으면 그대로."""
    if not adds:
        return current, []
    got, lost = book.resolve(adds)
    have = {a["email"].casefold() for a in current}
    return current + [a for a in got if a["email"].casefold() not in have], lost


def without_dropped(current: list, drops: dict) -> tuple[list, list]:
    """준 주소의 사람만 뺀다 — (참석자, 지금 참석자에 없어 못 뺀 주소). 뺄 주소가 없으면 그대로."""
    if not drops:
        return current, []
    have = {a["email"].casefold() for a in current}
    absent = [d for k, d in drops.items() if k not in have]
    return [a for a in current if a["email"].casefold() not in drops], absent


def times(asked: "Asked", base: dict | None) -> tuple[datetime, datetime]:
    """시작 · 끝 — 준 시각(``asked``)에서, 있던 예약 · 본뜨기에 시작만 주면 길이를 그대로 두고, 끝만 주면 시작을 그대로 둔다."""
    s, e = asked.start_at, asked.end_at
    if base is not None:
        bs, be = parse_app(base["start_time"]), parse_app(base["end_time"])
        if s is None and e is None:
            s, e = bs, be
        elif e is None:
            e = s + (be - bs)
        elif s is None:
            s = bs
    return s, e


def body_of(me: dict, room_ids: list, title: str, note: str, start: datetime, end: datetime, attendees: list, *,
            company: str = "", status: str = "confirmed", teams: str = "private") -> dict:
    """앱의 화면이 넣기 · 고치기에 보내는 꼴 그대로. 참석자는 ``employee_id`` · ``email`` 만 싣는다."""
    return {"company_id": company or me["company_id"], "organizer_id": me["id"], "title": title,
            "user_description": note, "start_time": iso(start), "end_time": iso(end),
            "attendees": [{k: a[k] for k in ("employee_id", "email") if a.get(k)} for a in attendees],
            "room_ids": room_ids, "status": status, "teams_link_visibility": teams}


# ── 판 — 미리 보기와 넣기 · 고치기가 같은 판을 다시 짓는다 ─────────────────────
NO_TITLE = "제목이 비었다 — --title 로 준다"
BACKWARDS = "끝({end})이 시작({start})보다 앞이거나 같다 — 끝을 시작 뒤로 준다(있던 예약 · 본뜨기에 시작만 주면 길이를 둔다)"
PAST_TIME = "지난 시각이다 — 회의실 예약 앱은 지난 시각도 받지만 여기서는 넣지 않는다"
PAST_SERIES_CHANGE = "지난 회차가 든 반복이다 — 지난 회차까지 함께 바뀌는지 안 쟀다. 사람에게 회의실 예약 화면에서 하시라 권한다"
PAST_SERIES_CANCEL = "지난 회차가 든 반복이다 — 지난 회차까지 함께 지워지는지 안 쟀다. 사람에게 회의실 예약 화면에서 하시라 권한다"
SERIES_WEEKEND = "반복의 첫 날이 주말이다 — 앱은 업무일에만 회차를 세운다. 첫 업무일로 --start 를 준다"
UNTIL_LEAD = "--until 은 반복의 끝 날이다"   # 반복의 끝 날이 틀렸을 때 멈추는 말의 머리(``day_of`` 의 lead)
SERIES_SHORT = "--until 이 첫 날보다 뒤여야 반복이다 — 한 번만이면 --until 없이 부른다"
SERIES_LONG = "회차가 {n} 개다 — {most} 개를 넘으면 여기서 안 넣는다. --until 을 당기거나 화면에서 한다"
SERIES_NOTE = "반복 — {n} 회차(업무일). 공휴일에 걸린 회차는 앱이 빼서 실제로는 더 적을 수 있다"
NOTHING_CHANGED = "바뀐 것이 없다 — 고치면 참석자께 바뀐 안내만 간다"
ROOM_MISSING = "회의실 {rid} 가 목록에 없다"
ROOM_CLOSED = "{name}: 일반 사용자가 예약할 수 없는 회의실이다"
ROOM_FOREIGN = "{name}: 다른 회사 회의실이라 예약할 수 없다"
ROOM_APPROVAL = "{name}: 승인이 필요한 회의실 — 넣으면 「승인 대기」로 들어간다"
ROOM_FULL = "{name}: 정원 {capacity} 명인데 참석자가 주관자 포함 {n} 명이다"
ROOM_TEAMS = "{name}: 이 회의실 정책으로 Teams 회의 링크가 저절로 붙는다"
CLASH = "그 시각에 이미 예약이 있다 — {when} 「{title}」({who})"
CLASH_MINE = " — 내가 주관한 예약이다. 시한 뒤 같은 넣기를 다시 부른 판이면 앞 부름이 이미 넣었다 — 다시 넣지 말고 mine 으로 읽어 보인다"
PARTLY = ("반복 {n} 회차 가운데 {made} 회차는 이미 내 예약에 있고 {missing} 은 없어 넣지 않았습니다. 앞 부름이 넣은 반복에서 앱이 공휴일이라 뺀 날인지 "
          "빠진 회차인지는 이 손이 모릅니다. 다음: 답의 preview 와 없는 날을 사람에게 보인다 — 공휴일이면 이미 다 든 것이고, 아니면 그 날만 따로 잡을지 여쭌다")
APPROVAL_ANY = "승인이 필요한 회의실이 들었다 — 넣으면 「승인 대기」로 들어간다"
NO_ATTENDEES = "참석자가 없다 — 회의실만 잡히고 누구에게도 안내가 안 간다"
UNMEASURED_CHANGE = "{what} 바꾸기는 " + UNMEASURED + " — 고친 뒤 다시 읽어 그대로 섰는지 보고, 아니면 「확인 못 했다」로 낸다"


def plan(app, args, me: dict, now: datetime, asked: "Asked") -> dict:
    """출발 하나에 바꿀 것을 넣은 한 건의 꼴과 막는 까닭 · 알릴 것 · 열쇠. 바꾸지 않는다. 시각 · 반복 끝 날은 세션 앞 거름의 답(``asked``)이다."""
    start = asked.start
    rooms, places = room_book(app)
    base, rows, stop = plan_start(app, args, me, start)
    if stop:
        return stop
    room_ids, s, e, title, note = plan_values(args, asked, base, rooms, places)
    attendees, blocks, notes = attendees_plan(app, args, start, base, me, asked.file_people)
    blocks += value_blocks(title, s, e, now, start, rows)
    days, more_blocks, more_notes = series_days(asked.until, s)
    blocks += more_blocks
    notes += more_notes
    if start in IN_PLACE and nothing_changed(base, title, note, s, e, room_ids, attendees):
        blocks.append(NOTHING_CHANGED)
    by_id = {r["id"]: r for r in rooms}
    more_blocks, more_notes, approval_noted = room_policy(room_ids, by_id, places, me, len(attendees))
    blocks += more_blocks
    notes += more_notes
    editing = start_id(args, start, ("booking",))   # 고치는 그 한 건 — 겹침과 앱의 미리 검사가 저 자신을 뺀다
    clash = []
    already, missing = [], []
    if e > s and start != "series":   # 반복 전체는 시각 · 회의실을 안 바꿔 새 겹침이 없다
        clash = clashes(app, room_ids, s, e, days, editing, {x["id"] for x in rows})
        if start not in IN_PLACE:
            already, missing = already_booked(clash, me["id"], title, spans_of(s, e, days), room_ids, room_names(rooms))
        blocks += clash_blocks(clash, me["id"])
        if not blocks:
            more_blocks, more_notes = app_check(app, room_ids, s, e, editing, approval_noted)
            blocks += more_blocks
            notes += more_notes
    notes += late_notes(args, start, attendees)
    body = plan_body(me, start, base, rows, days, room_ids, title, note, s, e, attendees)
    view = plan_view(me, start, base, rows, days, places, by_id, room_ids, title, note, s, e, attendees, blocks, notes, body)
    view["already"], view["missing"] = already, missing
    if gains_teams(start, base, room_ids, by_id, places):
        view["record_plan"] = teams_hand("teams_record").plan(args.no_record)
    view["before"] = rows or ([base] if base else [])
    view["key"] = ep_command.fingerprint([start, body, sorted(x["id"] + x.get("updated_at", "") for x in clash),
                                          (base or {}).get("updated_at"), [x["id"] + x.get("updated_at", "") for x in rows], view.get("record_plan")])
    return view


def gains_teams(start: str, base: dict | None, room_ids: list, by_id: dict, places: Places) -> bool:
    """이 판으로 없던 Teams 회의가 서나 — 새 예약이나, 링크 없는 예약을 옮기는 고치기에서 회의실이 Teams 링크를 붙이는 곳일 때. 있던 회의의 자동 기록은 안 건드린다."""
    if start in IN_PLACE and (start == "series" or teams_of(base)):
        return False
    return any(room_row(by_id[r], places)["teams_link"] for r in room_ids if r in by_id)


def teams_hand(name: str):
    """형제 스킬 company-teams 의 손 — Teams 회의가 서는 판에서만 싣는다."""
    if str(TEAMS_SCRIPTS) not in sys.path:
        sys.path.append(str(TEAMS_SCRIPTS))
    return importlib.import_module(name)


def room_book(app) -> tuple[list, Places]:
    """앱의 회의실 목록과 자리 나무 — 한 부름에 회의실이 드는 손이 다 이것으로 받는다."""
    places = Places(app.hierarchy())
    return app.rooms(), places


def plan_start(app, args, me: dict, start: str) -> tuple[dict | None, list, dict | None]:
    """출발 예약 — (출발 예약, 반복 전체면 그 회차들, 멈출 답). 내 예약에서 다시 읽어 없으면 gone, 고치지 않는 까닭이 있으면 refused 를
    멈출 답으로 낸다. 반복 전체는 첫 회차의 꼴로 짓는다 — 앱의 화면도 그 회차에서 연다."""
    base, mine = None, []
    rid = start_id(args, start)
    if rid:
        mine = app.mine()
        base = mine_row(mine, rid)
        if base is None:
            return None, [], {"state": "gone"}
        why = refusal(base, me["id"], start) if start in IN_PLACE else ""
        if why:
            return None, [], {"state": "refused", "reason": why}
    rows = series_rows(mine, base) if start == "series" else []
    return (rows[0] if rows else base), rows, None


def plan_values(args, asked: "Asked", base: dict | None, rooms: list, places: Places) -> tuple[list, datetime, datetime, str, str]:
    """넣을 회의실 · 시각 · 제목 · 설명 — 안 준 것은 출발 예약의 값이다."""
    room = one_room(rooms, places, args.room) if args.room else None
    room_ids = [room["id"]] if room else list(base.get("room_ids") or [])
    s, e = times(asked, base)
    title = (args.title if args.title is not None else (base or {}).get("title", "")).strip()
    note = args.note if args.note is not None else (base or {}).get("user_description", "")
    return room_ids, s, e, title, note


def has_past(rows: list, now: datetime) -> bool:
    """반복의 회차 가운데 지난 것이 있나 — 고칠 판과 반복 전체 취소가 이것 하나로 본다."""
    return any(gone(parse_app(x["start_time"]), now) for x in rows)


def value_blocks(title: str, s: datetime, e: datetime, now: datetime, start: str, rows: list) -> list:
    """값이 막는 까닭 — 빈 제목 · 거꾸로 선 시각 · 지난 시각(한 건) · 지난 회차가 든 반복."""
    blocks = []
    if not title:
        blocks.append(NO_TITLE)
    if e <= s:
        blocks.append(BACKWARDS.format(end=stamp(e), start=stamp(s)))
    if gone(s, now) and start != "series":
        blocks.append(PAST_TIME)
    if start == "series" and has_past(rows, now):
        blocks.append(PAST_SERIES_CHANGE)
    return blocks


def series_days(last: date | None, s: datetime) -> tuple[list, list, list]:
    """반복으로 넣을 회차의 날 — (날들, 막는 까닭, 알릴 것). 끝 날(``--until``)이 없으면 한 건이라 날이 빈다."""
    if last is None:
        return [], [], []
    days = workdays(s.date(), last)
    blocks, notes = [], []
    if s.date().weekday() in ep_command.WEEKEND:
        blocks.append(SERIES_WEEKEND)
    if last <= s.date():
        blocks.append(SERIES_SHORT)
    elif len(days) > MOST_OCCURRENCES:
        blocks.append(SERIES_LONG.format(n=len(days), most=MOST_OCCURRENCES))
    else:
        notes.append(SERIES_NOTE.format(n=len(days)))
    return days, blocks, notes


def nothing_changed(base: dict, title: str, note: str, s: datetime, e: datetime, room_ids: list, attendees: list) -> bool:
    """고칠 값이 출발 예약과 다 같은가 — 제목 · 설명 · 시각 · 회의실 · 참석자 주소."""
    return (title, note, s, e, room_ids, sorted(a["email"].casefold() for a in attendees)) == (
        base.get("title", "").strip(), base.get("user_description", ""), parse_app(base["start_time"]), parse_app(base["end_time"]),
        list(base.get("room_ids") or []), sorted(a["email"].casefold() for a in kept_attendees(base)))


def room_policy(room_ids: list, by_id: dict, places: Places, me: dict, guests: int) -> tuple[list, list, bool]:
    """회의실 정책 — (막을 것: 목록에 없음 · 예약 못 함 · 남의 회사, 알릴 것: 승인 · 정원 · Teams, 승인이 드는 회의실을 알렸나)."""
    blocks, notes, approval = [], [], False
    for room_id in room_ids:
        r = by_id.get(room_id)
        if r is None:
            blocks.append(ROOM_MISSING.format(rid=room_id))
            continue
        row = room_row(r, places)
        if not row["bookable"]:
            blocks.append(ROOM_CLOSED.format(name=row["name"]))
        if cross_company(r, places, me):
            blocks.append(ROOM_FOREIGN.format(name=row["name"]))
        if row["approval"]:
            notes.append(ROOM_APPROVAL.format(name=row["name"]))
            approval = True
        if row["capacity"] and guests + 1 > row["capacity"]:
            notes.append(ROOM_FULL.format(name=row["name"], capacity=row["capacity"], n=guests + 1))
        if row["teams_link"]:
            notes.append(ROOM_TEAMS.format(name=row["name"]))
    return blocks, notes, approval


def spans_of(s: datetime, e: datetime, days: list) -> list:
    """넣을 때의 (시작, 끝)들 — 반복이면 회차 날마다 같은 시각, 아니면 한 건."""
    return [(datetime.combine(d, s.timetz()), datetime.combine(d, s.timetz()) + (e - s)) for d in days] or [(s, e)]


def clashes(app, room_ids: list, s: datetime, e: datetime, days: list, editing: str | None, own: set) -> list:
    """그 회의실 · 시각(반복이면 회차마다)에 이미 선 살아 있는 예약 — 고치는 그 예약과 반복 전체의 제 회차는 겹침이 아니다."""
    spans = spans_of(s, e, days)
    return [x for x in app.between(utc(spans[0][0]), utc(spans[-1][1])) if live(x) and x["id"] != editing and x["id"] not in own
            and set(x.get("room_ids", [])) & set(room_ids) and any(overlaps(x, a, b) for a, b in spans)]


def room_names(rooms: list) -> dict:
    """회의실 id → 이름 — 예약 조회의 줄에는 회의실 이름이 없어 목록에서 잇는다."""
    return {r["id"]: r["name"] for r in rooms}


def already_booked(clash: list, me_id: str, title: str, spans: list, room_ids: list, names: dict) -> tuple[list, list]:
    """넣을 것이 이미 섰나 — (이미 선 예약 줄들, 일부만 섰을 때 없는 회차의 날들). 회차(``spans``)마다 내가 주관한 겹친 예약이 같은 회의실 · 시작 · 끝 ·
    제목으로 있으면 그 줄들(``booking_row`` · 회차 차례)이고, 하나라도 없으면 줄은 비고 없는 날을 댄다(하나도 없으면 둘 다 빈다). 시한에 걸린 넣기를 같은 확인으로 다시 부른 판이다 — 앞 부름이 넣은 예약이 겹침에 들어 판(열쇠)이 달라진다."""
    def same(x, a, b) -> bool:
        return (mine_to_change(x, me_id) and (x.get("title") or "").strip() == title and sorted(x.get("room_ids") or []) == sorted(room_ids)
                and parse_app(x["start_time"]) == a and parse_app(x["end_time"]) == b)
    got = [next((x for x in clash if same(x, a, b)), None) for a, b in spans]
    if all(got):
        return [booking_row(x, me_id, names) for x in got], []
    return [], [f"{a:%m월 %d일}({WEEKDAYS[a.weekday()]})" for x, (a, _) in zip(got, spans) if x is None] if any(got) else []


def clash_blocks(clash: list, me_id: str) -> list:
    """겹친 예약마다 막는 까닭 한 줄 — 그 예약의 때 · 제목 · 주관자, 내가 주관한 것이면 그 말(``CLASH_MINE`` — 시한 뒤 다시 부른 넣기가
    제가 넣은 예약을 남의 것처럼 보이지 않게)."""
    return [CLASH.format(when=when(parse_app(x["start_time"]), parse_app(x["end_time"])), title=x.get("title", ""),
                         who=person(x.get("organizer_id"))) + (CLASH_MINE if mine_to_change(x, me_id) else "") for x in clash]


def app_check(app, room_ids: list, s: datetime, e: datetime, editing: str | None, approval_noted: bool) -> tuple[list, list]:
    """앱의 미리 검사 — (막을 것: 앱이 낸 오류, 알릴 것: 승인이 드는데 회의실 정책에서 아직 안 알렸으면)."""
    v = app.validate(room_ids, iso(s), iso(e), editing)
    more = [APPROVAL_ANY] if v.get("approvalRequiredRoomIds") and not approval_noted else []
    return [err.get("message", str(err)) for err in v.get("errors", [])], more


def late_notes(args, start: str, attendees: list) -> list:
    """판 끝의 알릴 것 — 참석자 없음 · 회사에서 안 잰 바꾸기."""
    notes = [] if attendees else [NO_ATTENDEES]
    return notes + [UNMEASURED_CHANGE.format(what=c.name) for c in CHANGES.values() if start in c.unmeasured and given(args, c)]


def plan_body(me: dict, start: str, base: dict | None, rows: list, days: list, room_ids: list, title: str, note: str, s: datetime,
              e: datetime, attendees: list) -> dict:
    """앱에 보낼 몸통 — 화면이 보내는 꼴(``body_of``)에 반복 칸. 반복 전체 고치기는 앱의 화면처럼 반복 칸을 첫 회차 ~ 끝 회차로 다시 싣는다."""
    held = base or {}
    body = body_of(me, room_ids, title, note, s, e, attendees, company=held.get("company_id", ""),
                   status=held.get("status", "confirmed") if start in IN_PLACE else "confirmed",
                   teams=held.get("teams_link_visibility") or "private")
    if days:
        body.update(is_recurring=True, recurring_end_date=days[-1].isoformat())
    if rows:
        body.update(is_recurring=True, recurring_end_date=parse_app(rows[-1]["start_time"]).date().isoformat())
    return body


def plan_view(me: dict, start: str, base: dict | None, rows: list, days: list, places: Places, by_id: dict, room_ids: list, title: str,
              note: str, s: datetime, e: datetime, attendees: list, blocks: list, notes: list, body: dict) -> dict:
    """사람에게 보일 판 — 값 · 막는 까닭 · 알릴 것 · 몸통, 반복의 회차, 있던 예약이면 지금 꼴 · 새로 안내가 갈 분 · 취소 안내가 갈 분,
    본뜨기면 본뜬 예약. 열쇠는 아직 없다. ``attendees`` 는 맨 위에 선다 — 주소록의 ``--from-file`` 이 가장 얕은 그 칸을 읽는다."""
    names = [f"{places.of(by_id[r])} {by_id[r]['name']}".strip() for r in room_ids if r in by_id]
    shown_ = [{"name": a["name"], "email": a["email"]} for a in attendees]
    view = {"state": "ready" if not blocks else "blocked", "ok": not blocks, "from": start, "title": title, "note": note,
            "day": s.date().isoformat(), "when": when(s, e), "start": stamp(s), "end": stamp(e), "rooms": names,
            "attendees": shown_, "blocks": blocks, "notes": notes, "body": body}
    if days:
        view["occurrences"] = [f"{d:%m월 %d일}({WEEKDAYS[d.weekday()]})" for d in days]
    if rows:
        view["series"] = {"count": len(rows), "days": [booking_row(x, me["id"], keyed=False)["when"] for x in rows]}
    if start in IN_PLACE:
        before = [{"name": a["name"], "email": a["email"]} for a in kept_attendees(base)]
        had, keeps = {a["email"].casefold() for a in before}, {a["email"].casefold() for a in shown_}
        view["was"] = booking_row(base, me["id"])
        if rows:
            view["was"]["key"] = series_key(rows)   # 반복 전체 취소의 열쇠
        view["joining"] = [a for a in shown_ if a["email"].casefold() not in had]       # 새로 회의 안내가 가는 분
        view["leaving"] = [a for a in before if a["email"].casefold() not in keeps]    # 취소 안내가 가는 분
    if start == "copy":
        view["template"] = booking_row(base, me["id"], keyed=False)
    return view


def shown(p: dict) -> dict:
    """사람에게 보일 판 — 앱에 보낼 몸통(``body``)과 손 안에서만 쓰는 칸(고치기 앞의 줄 ``before`` · 이미 선 반복에서 없는 날 ``missing``)은 뺀다."""
    return {k: v for k, v in p.items() if k not in ("body", "before", "missing") and v not in (None, [], "")}


def fit(out: dict, key: str, group: str, more: str, **said) -> dict:
    """답이 OUT_BYTES 를 넘으면 ``out[key]`` 의 뒤 무리부터 덜어 낸다 — 줄의 ``group`` 칸이 같은 것이 한 무리이고 무리를 가운데서 안
    끊는다. 덜었으면 ``more``(이어 볼 길의 말 — ``{cut}`` 에 덜어 낸 첫 무리, 나머지 칸은 ``said``)를 단다. 무리 하나만으로 넘치면 그
    무리는 그대로 낸다. 그 답을 낸다 — 셈은 바탕의 무리째 덜기(``ep_command.fit_groups``)다."""
    return ep_command.fit_groups(out, (key,), group, lambda cut: more.format(cut=cut, **said), OUT_BYTES, INDENT, cut=True)


def free_span(args) -> tuple[datetime, datetime]:
    """free 의 --start · --end — 꼴이 아니거나 끝이 시작보다 앞이면 Stop(인자). 세션 없이 가린다."""
    start, end = stamp_of(args.start), stamp_of(args.end)
    if end <= start:
        raise Stop(EXIT_ARGS, "args", f"--end({stamp(end)})가 --start({stamp(start)})보다 앞이거나 같다. 다음: 끝을 시작 뒤로 준다")
    return start, end


def mine_days(args, today: date) -> tuple[date, date]:
    """mine 의 첫날 · 끝날 — 첫날을 안 주면 오늘, 끝날을 안 주면 첫날부터 ``MINE_DAYS`` 날. 끝날이 첫날보다 앞이거나
    지난 날이 ``MOST_PAST`` 를 넘으면 Stop(인자)."""
    first = day_of(args.first, today)
    last = day_of(args.last, today) if args.last else first + timedelta(days=MINE_DAYS - 1)
    if last < first:
        raise Stop(EXIT_ARGS, "args", f"끝날({last})이 첫날({first})보다 앞이다. 다음: mine <첫날> <끝날> 차례로 준다")
    if (min(last, today - timedelta(days=1)) - first).days >= MOST_PAST:
        raise Stop(EXIT_ARGS, "args", f"지난 날은 한 번에 {MOST_PAST} 날까지 읽는다. 다음: mine {first} {first + timedelta(days=MOST_PAST - 1)} 처럼 나눠 부른다")
    return first, last


NO_FAVORITES = "즐겨찾는 회의실이 없어 모든 회의실에서 찾았다 — 즐겨찾기는 사람이 바라면 pref --favorite <회의실> 로 넣는다"


def favorites_only(app, args, rooms: list) -> tuple[list, str]:
    """``--favorites`` 면 즐겨찾는 회의실만 — (회의실들, 사람에게 할 말). 즐겨찾기가 비었으면 모든 회의실에서 찾고 그렇다고 말한다 —
    「늘 쓰던 회의실」 은 즐겨찾기가 없는 사람에게도 나오는 말이라, 멈추면 같은 찾기를 한 번 더 부르게 된다."""
    if not getattr(args, "favorites", False):
        return rooms, ""
    fav = set(app.prefs().get("favorite_rooms") or [])
    if not fav:
        return rooms, NO_FAVORITES
    return [r for r in rooms if r["id"] in fav], ""


# ── 보인 판 지킴 · 바꾼 뒤 다시 읽기 — 바꾸는 끝이 다 이것을 쓴다 ─────────────────────────────────────
def shown_changed(key: str, confirm: str | None) -> bool:
    """사람이 본 판과 지금 판이 다른가 — 지금 지은 열쇠가 받은 ``--confirm`` 과 다르면 참. 넣기 · 고치기 · 취소 · 내 설정이 이것 하나로 본다."""
    return key != confirm


CUT = object()                            # 바꾸는 요청의 답이 오기 전에 끊겼다 — 들어갔을 수 있다


def sent(mrs, request):
    """바꾸는 요청 하나 — 앱의 답. 답 전에 끊겼으면 ``CUT``(들어갔을 수 있어 다시 보내지 않는다 — 부른 쪽이 다시 읽어 맺는다). 앱이 답으로
    거절했으면 안 바뀌었으니 그대로 올린다."""
    try:
        return request()
    except mrs.AppError as exc:
        if exc.status is not None:
            raise
        return CUT


def after_write(read, failed):
    """바꾼 뒤 다시 읽는다 — ``read()`` 의 값, 지면 무엇으로 지든 ``failed``. 앱이 받은 뒤라 세션 · 도구 오류로 올리면 다시 부르라는 말이
    되어 두 번 든다."""
    try:
        return read()
    except Exception:  # noqa: BLE001 — 바꾼 뒤라 어떤 실패도 다시 부를 까닭이 아니다
        return failed


def refused_answer(why: str) -> dict:
    """고치거나 취소하지 않는 답 — 까닭과 사람에게 할 말."""
    return {"state": "refused", "reason": why, "state_word": REFUSE_WORDS[why]}


def already_answer(rows: list) -> dict:
    """넣을 것이 이미 선 답(``already_booked`` 의 줄들) — 그 예약 줄, 반복이면 회차 수."""
    return word_answer("already", booking=rows[0], **({"series": {"count": len(rows)}} if len(rows) > 1 else {}))


def stopped_answer(stop: dict) -> dict:
    """출발 예약에서 멈춘 판(``plan_start`` 의 멈출 답)의 답 — 내 예약에 없으면 gone, 고치거나 취소하지 않는 까닭이 있으면 그 까닭."""
    return word_answer("gone") if stop["state"] == "gone" else refused_answer(stop["reason"])


# ── 내 설정 바꾸기 ────────────────────────────────────────────────────────
PREF_ONE = f"pref 는 하나씩 한다. 다음: {' · '.join(f for f, _ in PREF_ACTIONS.values())} 가운데 하나만 주어 부르고, 다음 것은 따로 부른다"
FAVORITE_ALREADY = "{name} 은 이미 즐겨찾기에 {where}"
GROUP_NO_MAIL = "사람 파일에 메일 주소가 없는 분이 있다: {who}. 다음: 주소록으로 그분을 다시 찾거나 사람에게 주소를 받아 --to 로 준다"
GROUP_UNKNOWN = "회의실 예약 앱의 사람 목록에 없는 주소: {who}. 다음: " + UNKNOWN_NEXT
GROUP_EMPTY = f"그룹에 넣을 사람이 없다. 다음: --to · --to-file · {ep_command.PEOPLE_FLAG} 로 준다"


@dataclass(frozen=True)
class PrefPlan:
    """내 설정 하나의 판 — 보일 판 · 열쇠에 드는 몸통 · 바꾸기(앱 → 앱의 답) · 섰나(앱의 답 → 참 · 거짓) · 막는 까닭(있으면 안 바꾼다)."""
    view: dict
    body: object
    apply: object
    took: object
    blocks: list = field(default_factory=list)


def pref(app, mrs, args, file_people: list) -> dict:
    """내 설정 하나를 미리 보이거나(``--confirm`` 없음) 그 열쇠로 바꾼다. 보인 뒤 설정이 바뀌었으면 ``moved`` 로 안 바꾼다. 바꾼 뒤는
    앱이 낸 설정 전체에서 섰나를 가린다. ``file_people`` 은 세션 앞 거름이 읽은 사람 파일의 사람이다."""
    action, value = pref_action(args)
    prefs = app.prefs()
    p = PREF_PLANS[action](app, args, prefs, Directory(app), action, value, file_people)
    if p.blocks:
        return word_answer("blocked", blocks=p.blocks)
    key = pref_key(action, p, prefs)
    if args.confirm is None:
        return {"state": "ready", "ok": True, **keyed_view(p, key)}
    if shown_changed(key, args.confirm):
        return word_answer(STALE, preview=keyed_view(p, key))
    back = settled_prefs(app, sent(mrs, lambda: p.apply(app)))
    return word_answer(pref_state(p, back), **p.view)


def pref_key(action: str, p: PrefPlan, prefs: dict) -> str:
    """내 설정 판의 열쇠 — 할 일 · 보낼 몸통 · 지금 설정의 고친 시각의 해시."""
    return ep_command.fingerprint([action, p.body, prefs.get("updated_at")])


def keyed_view(p: PrefPlan, key: str) -> dict:
    """열쇠를 단 보일 판."""
    return {**p.view, "key": key}


def settled_prefs(app, back):
    """바꾼 뒤의 설정 — 앱의 답, 답 전에 끊겼으면(``CUT``) 다시 보내지 않고 지금 설정을 읽는다(그 읽기가 지면 ``None``)."""
    return after_write(app.prefs, None) if back is CUT else back


def pref_state(p: PrefPlan, back) -> str:
    """바꾼 뒤의 끝 낱말 — 앱이 낸 설정에 바란 대로 섰으면 saved, 아니거나 못 읽었으면 unsure."""
    return "saved" if isinstance(back, dict) and p.took(back) else "unsure"


def pref_action(args) -> tuple[str, str]:
    """고른 내 설정 하나 — (할 일, 값). 하나가 아니면 Stop(인자)."""
    picked = [k for k in PREF_ACTIONS if getattr(args, k, None) is not None]
    if len(picked) != 1:
        raise Stop(EXIT_ARGS, "args", PREF_ONE)
    return picked[0], getattr(args, picked[0])


def favorite_plan(app, args, prefs: dict, book: Directory, action: str, value: str, file_people: list) -> PrefPlan:
    """즐겨찾기 넣기 · 빼기의 판 — 이미 그렇게 서 있으면 막는 까닭만 든 판."""
    rooms, places = room_book(app)
    room = one_room(rooms, places, value)
    on = action == "favorite"
    if (room["id"] in (prefs.get("favorite_rooms") or [])) == on:
        return PrefPlan({}, None, None, None, [FAVORITE_ALREADY.format(name=room["name"], where="있다" if on else "없다")])
    return PrefPlan({"do": PREF_ACTIONS[action][1].split(" — ")[0], "room": room_row(room, places)}, room["id"],
                    lambda a: a.favorite(room["id"], on), functools.partial(favorite_took, room_id=room["id"], on=on))


def favorite_took(back: dict, *, room_id: str, on: bool) -> bool:
    """즐겨찾기가 섰나 — 앱이 낸 설정에 그 회의실이 바란 대로 있나."""
    return (room_id in (back.get("favorite_rooms") or [])) == on


def group_save_plan(app, args, prefs: dict, book: Directory, action: str, value: str, file_people: list) -> PrefPlan:
    """참석자 그룹 짓기 · 갈기의 판 — 사람은 --to · --to-file · 사람 파일. 주소 없는 사람 · 앱에 없는 주소 · 빈 그룹은 Stop(인자)."""
    got = group_members(args, book, file_people)
    old = next((g for g in prefs.get("attendee_groups") or [] if g.get("name") == value), None)
    body = {"name": value, "members": [{"employee_id": a["employee_id"], "email": a["email"]} for a in got]}
    view = {"do": "참석자 그룹 고치기" if old else "참석자 그룹 짓기",
            "group": {"name": value, "members": [{"name": a["name"], "email": a["email"]} for a in got]}}
    if old:
        view["was"] = group_row(old, member_names([old], book))
    return PrefPlan(view, body, functools.partial(group_save_apply, old=old, body=body),
                    functools.partial(group_save_took, name=value, want=sorted(a["email"].casefold() for a in got)))


def group_members(args, book: Directory, file_people: list) -> list:
    """그룹에 넣을 사람 — --to · --to-file · 사람 파일의 주소를 앱의 사람에 잇는다. 주소 없는 사람 · 앱에 없는 주소 · 빈 그룹은
    Stop(인자)."""
    wanted, no_mail, _ = to_line_addresses(args, file_people)
    if no_mail:
        raise Stop(EXIT_ARGS, "args", GROUP_NO_MAIL.format(who=", ".join(no_mail)))
    got, lost = book.resolve(wanted)
    if lost:
        raise Stop(EXIT_ARGS, "args", GROUP_UNKNOWN.format(who=", ".join(lost)))
    if not got:
        raise Stop(EXIT_ARGS, "args", GROUP_EMPTY)
    return got


def group_save_apply(app, *, old: dict | None, body: dict):
    """그룹을 짓거나 간다 — 앱의 답."""
    return app.put_group(old["id"], body) if old else app.add_group(body)


def group_save_took(back: dict, *, name: str, want: list) -> bool:
    """그룹이 섰나 — 앱이 낸 설정에 그 이름의 그룹이 바란 사람들로 있나."""
    return any(g.get("name") == name and sorted(m.get("email", "").casefold() for m in g.get("members") or []) == want
               for g in back.get("attendee_groups") or [])


def group_drop_plan(app, args, prefs: dict, book: Directory, action: str, value: str, file_people: list) -> PrefPlan:
    """참석자 그룹 지우기의 판."""
    g = find_group(prefs, value)
    return PrefPlan({"do": "참석자 그룹 지우기", "group": group_row(g, member_names([g], book))}, g.get("id"),
                    lambda a: a.drop_group(g["id"]), functools.partial(group_drop_took, group=g))   # 그룹 열쇠는 바꿀 때 읽는다(미리 보기는 열쇠 없는 그룹도 보인다)


def group_drop_took(back: dict, *, group: dict) -> bool:
    """그룹이 사라졌나."""
    return all(x.get("id") != group["id"] for x in back.get("attendee_groups") or [])


PREF_PLANS = {"favorite": favorite_plan, "unfavorite": favorite_plan, "save_group": group_save_plan, "drop_group": group_drop_plan}


# ── 읽기 ────────────────────────────────────────────────────────────────
NOT_IN_LIST = "(목록에 없는 회의실)"
NO_MATCH = ("「{word}」 에 글자가 맞는 회의실이 없다 — 비었나는 아직 안 봤다. 다음: 있는 자리 가운데 뜻이 맞는 말로 다시 부른다(「3층」 이 「3F」 로 "
            "적혔을 수 있다). 부서 · 사업 이름처럼 자리에 없는 말이면 묻는 이의 근무지(스킬 company-directory 의 사람 줄 · 나는 --me)와 "
            "지난 내 예약(mine)의 건물에서 고른다 — 건물 이름이 아니라 회의실 이름에 동 · 부서가 든 곳도 있다: {places}")
NO_FAVORITE_HERE = "걸린 회의실 {n} 곳 가운데 즐겨찾는 곳이 없다. 다음: --favorites 를 빼고 다시 부른다"
NONE_FITS = "걸린 회의실 {n} 곳 가운데 내가 예약할 수 있고 {people} 명이 드는 곳이 없다(정원이 가장 큰 곳 {top} 명). 다음: --people 을 줄이거나 --where 를 넓힌다"
NONE_MINE = "걸린 회의실 {n} 곳 가운데 내가 예약할 수 있는 곳이 없다. 다음: --where 를 넓혀 다시 본다"
ROOMS_CUT = "다음: 뒤의 회의실은 안 실었다 — 낱말을 좁혀(지역 · 건물 · 층 · 이름) 다시 부른다"
FREE_ROOMS_CUT = "다음: 뒤의 회의실은 안 실었다 — --where 낱말을 좁혀 다시 부른다"
FREE_PAST = "끝 시각이 지나 잡을 수 있는 회의실이 없다. 다음: --start · --end 를 지금 뒤로 주어 다시 본다"
FREE_TODAY = "오늘 남은 예약 없음"
FREE_FROM_NOW = "시작 칸이 지나 지금이 든 칸({slot})부터 봤다 — 예약도 그 칸부터 잡는다"
DAY_ROOMS_CUT = "다음: 뒤의 회의실은 안 실었다 — 낱말을 좁혀(지역 · 건물 · 층 · 이름) 다시 부른다"
DAY_NONE = "(날은 낱말이 아니라 --date 로 준다)"
MINE_CUT = "다음: {cut} 부터는 안 실었다 — mine {cut} {last} 로 이어 본다"


def live_within(app, first: str, last: str, lo: datetime, hi: datetime) -> list:
    """앱의 예약 조회(``first`` ~ ``last`` — 앱이 받는 UTC 글자)에서 살아 있고 ``lo`` ~ ``hi`` 에 겹치는 예약 — 빈 방 · 현황이 이것으로 받는다."""
    return [x for x in app.between(first, last) if live(x) and overlaps(x, lo, hi)]


def prefs_of(app, args, now: datetime) -> dict:
    """prefs 의 답 — 즐겨찾는 회의실과 참석자 그룹."""
    prefs = app.prefs()
    rooms, places = room_book(app)
    by_id = {r["id"]: r for r in rooms}
    favorites = [room_row(by_id[i], places) if i in by_id else {"id": i, "name": NOT_IN_LIST} for i in prefs.get("favorite_rooms") or []]
    groups = prefs.get("attendee_groups") or []
    names = member_names(groups, Directory(app))
    return {"favorites": favorites, "groups": [group_row(g, names) for g in groups]}


def rooms_of(app, args, now: datetime) -> dict:
    """rooms 의 답 — 낱말이 다 든 회의실(즐겨찾기만도)."""
    rooms, places = room_book(app)
    named = find_rooms(rooms, places, args.word)
    picked, note = favorites_only(app, args, named)
    out = first_rooms([room_row(r, places) for r in picked], MOST_ROOMS, ROOMS_CUT)
    if note:
        out["note"] = note
    if not picked:
        out["word"] = NO_FAVORITE_HERE.format(n=len(named)) if named else no_match(rooms, places, args.word)
    return out


def first_rooms(rows: list, most: int, more: str) -> dict:
    """회의실 줄의 답 — 다 센 수와 앞의 ``most`` 줄. 뒤를 덜었으면 이어 볼 길(``more``)을 단다."""
    return {"count": len(rows), "rooms": rows[:most], "cut": len(rows) > most, **({"more": more} if len(rows) > most else {})}


def free_rooms(app, args, now: datetime, span: tuple[datetime, datetime]) -> dict:
    """free 의 답 — 후보 회의실 → 그 시각의 예약 → 빈 방(구간 내내) 또는 방의 비는 때(--minutes) → 덧말 → 답 크기. 구간(``span``)은 세션 앞
    거름 ``free_span`` 이 가렸다."""
    me = app.me()
    start, end = span
    rooms, places = room_book(app)
    named = find_rooms(rooms, places, args.where)
    picked, note = favorites_only(app, args, named)
    cand = candidate_rooms(picked, places, me, args.people)
    why = "" if cand else no_match(rooms, places, args.where) if not named else no_candidate(named, picked, args.people)
    start, end = slot_of(start), slot_end(end)      # 예약은 칸으로만 서니 묻는 구간을 그 칸들로 넓힌다
    past = end <= now
    if gone(start, now) and not past:     # 지난 칸은 못 잡으니 지금이 든 칸부터 끝까지를 본다
        start = slot_of(now)
        note = " · ".join(filter(None, (note, FREE_FROM_NOW.format(slot=f"{start:%H:%M}"))))
    horizon = datetime.combine(start.date() + timedelta(days=1), datetime.min.time(), KST)     # 비는 끝을 셀 때 내다보는 끝 — 그날 밤 0 시
    later = live_within(app, utc(start), utc(max(horizon, end)), start, max(horizon, end))
    booked = [x for x in later if overlaps(x, start, end)]
    out = room_gaps(args, cand, booked, places, start, end) if args.minutes else whole_free([] if past else cand, booked, later, places, start, end, horizon)
    return fit(free_said(out, note, args.minutes, past, why), "rooms", "id", FREE_ROOMS_CUT)


def candidate_rooms(picked: list, places: Places, me: dict, people: int | None) -> list:
    """빈 방을 찾을 후보 — 고른 회의실 가운데 내가 예약할 수 있고(예약 가능 · 남의 회사가 막지 않음) 정원이 인원(주었으면)보다 작지 않은
    곳. 정원을 모르는 곳은 둔다 — 그 줄의 ``capacity`` 가 비어 있다."""
    return [r for r in picked if room_row(r, places)["bookable"] and not cross_company(r, places, me)
            and (not people or not r.get("capacity") or r["capacity"] >= people)]


def no_candidate(named: list, picked: list, people: int | None) -> str:
    """낱말에 걸린 회의실은 있는데 빈 방을 볼 후보가 없는 까닭 — 즐겨찾기 밖 · 인원이 안 든다 · 내가 못 잡는다."""
    if not picked:
        return NO_FAVORITE_HERE.format(n=len(named))
    if people and (known := [r["capacity"] for r in picked if r.get("capacity")]):
        return NONE_FITS.format(n=len(picked), people=people, top=max(known))
    return NONE_MINE.format(n=len(picked))


def free_said(out: dict, note: str, minutes: int | None, past: bool, why: str) -> dict:
    """빈 방의 답에 덧말을 단다 — 즐겨찾기가 비어 전부에서 찾았으면 그 말(``note``), 하나도 없으면 후보가 없던 까닭(``why``) · 지난 시각이라는 말 · 넓힐 길(없다로 끝내지 않는다 —
    비는 곳을 짓지 않는다)."""
    if note:
        out["note"] = note
    if not out["count"]:
        out["word"] = why or FREE_PAST if why or past else free_none_word(minutes)
    return out


def whole_free(cand: list, booked: list, later: list, places: Places, start: datetime, end: datetime, horizon: datetime) -> dict:
    """구간 내내 빈 회의실의 답 — 줄마다 그 방이 ``start`` 부터 다음 예약까지(없으면 ``horizon`` 까지) 비는 끝(``free_until``)과 그 길이(``free_for``).
    오래 비는 방이 앞이다. ``later`` 는 ``start`` ~ ``horizon`` 에 걸친 예약이다."""
    busy = {rid for x in booked for rid in x.get("room_ids", [])}
    rows = []
    for r in cand:
        if r["id"] in busy:
            continue
        until = min((parse_app(x["start_time"]) for x in later if r["id"] in x.get("room_ids", []) and parse_app(x["start_time"]) >= start), default=horizon)
        rows.append({**room_row(r, places), "free_until": stamp(until), "free_for": FREE_TODAY if until == horizon else lasting(start, until)})
    rows.sort(key=lambda x: x["free_until"], reverse=True)
    return {"when": when(start, end), **first_rooms(rows, MOST_FREE, FREE_ROOMS_CUT)}


def room_gaps(args, cand: list, booked: list, places: Places, start: datetime, end: datetime) -> dict:
    """구간 안에서 ``--minutes`` 분 넘게 비는 회의실과 그 비는 때의 답. 구간은 부른 쪽이 칸에 맞추고 지난 칸을 걷어 준다 — 지금 시각(초까지)에서
    세면 「지금부터 60 분」 구간이 늘 60 분에 모자라 빈다."""
    lo = start
    rows = []
    for r in cand:
        held = [(parse_app(x["start_time"]), parse_app(x["end_time"])) for x in booked if r["id"] in x.get("room_ids", [])]
        gaps = gaps_of(held, lo, end, timedelta(minutes=args.minutes)) if lo < end else []
        if gaps:
            rows.append({**room_row(r, places), "gaps": [{"start": stamp(a), "end": stamp(b), "when": when(a, b)} for a, b in gaps]})
    rows.sort(key=lambda x: (x["gaps"][0]["start"], x["name"]))
    return {"within": when(start, end), "minutes": args.minutes, **first_rooms(rows, MOST_FREE, FREE_ROOMS_CUT), "word": ROOM_GAPS_ONLY}


def free_none_word(minutes: int | None) -> str:
    """빈 방이 없을 때의 말 — 넓힐 길을 댄다."""
    return (f"그 구간 안에 {minutes} 분 넘게 비는 회의실이 없다. 다음: 구간을 넓히거나 --where 를 넓혀 다시 본다" if minutes else
            "그 시각 내내 빈 회의실이 없다. 다음: --minutes <분> 을 더해 그 구간 안에서 비는 때를 보거나 --where 를 넓혀 다시 본다")


def day_grid(app, args, now: datetime, d: date) -> dict:
    """day 의 답 — 낱말에 걸린 회의실들 → 그날(``d`` — 세션 앞 거름이 가린 날)의 예약 → 회의실마다 한 묶음 → 답 크기."""
    me = app.me()
    rooms, places = room_book(app)
    hit = day_rooms(rooms, places, args.words)
    return fit(day_answer(d, hit, day_bookings(app, d), places, me, room_names(rooms)), "rooms", "id", DAY_ROOMS_CUT)


def day_rooms(rooms: list, places: Places, words: list) -> list:
    """현황을 볼 회의실 — 낱말이 다 든 곳. 하나도 안 걸리면 Stop(인자)."""
    hit = find_rooms(rooms, places, words)
    if not hit:
        raise Stop(EXIT_ARGS, "args", no_match(rooms, places, words) + DAY_NONE)
    return hit


def day_bookings(app, d: date) -> list:
    """그날(서울)에 걸친 살아 있는 예약 — 시작 차례로."""
    return sorted(live_within(app, *day_span(d, d), *day_bounds(d, d)), key=lambda x: x["start_time"])


# 줄의 teams 칸이 비거나 참뿐일 때의 말 — 그런 줄이 답에 있을 때만 싣는다
OTHERS_TEAMS = "teams 가 참뿐인 줄은 남의 예약이라 링크를 안 낸다 — 부름받은 회의면 mine 에 링크가 있다"
NO_TEAMS = "teams 가 없는 줄은 Teams 링크가 안 붙은 회의다"
PAST_ROWS = ("past 줄은 회사 전체 예약에서 찾은, 이미 시작했거나 지난 예약이다 — 앱이 Teams 링크를 안 줄 수 있어 teams 가 없어도 영상 회의였을 수 있다. "
             "그 id 로는 고치기 · 취소 · --copy 가 안 된다 — 같은 회의를 또 잡으려면 그 줄의 회의실 · 제목 · 참석자로 새로 잡는다")


def day_answer(d: date, hit: list, booked: list, places: Places, me: dict, names: dict) -> dict:
    """현황의 답 — 그날 · 걸린 회의실 수 · 회의실마다 그 방의 예약 묶음(앞의 ``MOST_GRID`` 곳만 싣는다)."""
    grid = [{**room_row(r, places), "bookings": [day_cell(x, names, me) for x in booked if r["id"] in x.get("room_ids", [])]}
            for r in hit[:MOST_GRID]]
    others = any(b.get("teams") is True for r in grid for b in r["bookings"])
    return {"day": d.isoformat(), "weekday": WEEKDAYS[d.weekday()], "count": len(hit), "rooms": grid, **({"word": OTHERS_TEAMS} if others else {}),
            "cut": len(hit) > MOST_GRID,
            **({"more": DAY_ROOMS_CUT} if len(hit) > MOST_GRID else {})}


def day_cell(x: dict, names: dict, me: dict) -> dict:
    """현황의 예약 한 칸 — 내가 주관한 줄만 참석자 · 취소 key 를 싣는다(취소 확인에 참석자를 보인다)."""
    own = mine_to_change(x, me["id"])
    return booking_row(x, me["id"], names, people=own, keyed=own)


def mine_of(app, args, now: datetime, days: tuple[date, date]) -> dict:
    """mine 의 답 — 구간(``days`` — 세션 앞 거름 ``mine_days`` 가 가린 첫날 · 끝날) → 그 구간의 내 예약 → 답(내가 주관한 줄에 취소 key) → 답 크기."""
    me = app.me()
    first, last = days
    coming, past = mine_within(app, first, last), []
    if first <= now.date():
        seen = {x["id"] for x in coming}
        past = [x for x in past_mine(app, first, min(last, now.date()), me) if x["id"] not in seen and parse_app(x["start_time"]) <= now]
    out = mine_answer(now.date(), first, last, mine_rows(coming, past, me["id"], room_names(app.rooms()) if past else {}))
    return fit(out, "bookings", "day", MINE_CUT, last=last.isoformat())


def mine_within(app, first: date, last: date) -> list:
    """앱의 내 예약 가운데 첫날 ~ 끝날(서울)에 걸친 것. 취소 · 거절된 줄도 든다(상태로 보인다). ⚠ 이 목록에는 지난 예약이 안 든다."""
    lo, hi = day_bounds(first, last)
    return [x for x in app.mine() if overlaps(x, lo, hi)]


def past_mine(app, first: date, last: date, me: dict) -> list:
    """첫날 ~ 끝날의 회사 전체 예약에서 내가 주관했거나 불린 것 — ``PAST_STEP`` 날씩 받는다. 두 토막에 걸친 예약은 한 번만 낸다."""
    lo, hi = day_bounds(first, last)
    found, a = {}, first
    while a <= last:
        b = min(a + timedelta(days=PAST_STEP - 1), last)
        found.update((x["id"], x) for x in app.between(*day_span(a, b)) if overlaps(x, lo, hi) and (mine_to_change(x, me["id"]) or invited(x, me)))
        a = b + timedelta(days=1)
    return list(found.values())


def invited(r: dict, me: dict) -> bool:
    """내가 그 예약의 참석자인가 — 앱의 사람 id 나 메일로 견준다."""
    mail = (me.get("email") or "").casefold()
    return any(a.get("employee_id") == me["id"] or (mail and a["email"].casefold() == mail) for a in kept_attendees(r))


def mine_rows(coming: list, past: list, me_id: str, names: dict) -> list:
    """내 예약의 줄들 — 시작 차례로. 지난 예약(``past``)은 고치고 취소할 것이 아니라 key 없이 ``past`` 를 달고, 회의실 이름을 ``names`` 에서 잇는다."""
    rows = [booking_row(x, me_id) for x in coming] + [{**booking_row(x, me_id, names, keyed=False), "past": True} for x in past]
    return sorted(rows, key=lambda b: b["start"])


def mine_answer(today: date, first: date, last: date, bookings: list) -> dict:
    """내 예약의 답 — 오늘 · 구간 · 예약 줄 · 링크가 없는 줄과 지난 줄의 뜻."""
    words = [w for w, on in ((NO_TEAMS, any("teams" not in b and "past" not in b for b in bookings)), (PAST_ROWS, any("past" in b for b in bookings))) if on]
    return {"today": today.isoformat(), "today_weekday": WEEKDAYS[today.weekday()], "first": first.isoformat(), "last": last.isoformat(),
            "bookings": bookings, **({"word": ". ".join(words)} if words else {})}


READ_HANDS = {"prefs": prefs_of, "rooms": rooms_of, "free": free_rooms, "day": day_grid, "mine": mine_of}   # 읽는 명령 → 그 손


# ── 바꾸기 ──────────────────────────────────────────────────────────────
FAILED = object()                         # 바꾼 뒤 다시 읽기가 진 것 — 「없다」(None)와 가른다


def cancel(app, mrs, args, me: dict, start: str) -> dict:
    """한 건 취소 — 출발 예약을 다시 읽어(``plan_start`` — 없음 · 거절이면 그 답), 반복 전체면 넘기고, 보인 판과 같을 때만 지우고, 다시
    읽어 맺는다."""
    base, rows, stop = plan_start(app, args, me, start)
    if stop:
        return stopped_answer(stop)
    rid = start_id(args, start)
    if start == "series":
        return cancel_series(app, mrs, args, me, rid, rows)
    if shown_changed(row_key(base), args.confirm):
        return word_answer(STALE, booking=booking_row(base, me["id"]))
    sent(mrs, lambda: app.delete(rid))   # 답 전에 끊겨도 다시 보내지 않는다 — 아래 다시 읽기가 맺는다
    back = after_write(lambda: mine_row(app.mine(), rid), FAILED)
    return word_answer("cancelled" if back is None else "unsure", booking=booking_row(base, me["id"], keyed=False))


def cancel_series(app, mrs, args, me: dict, rid: str, rows: list) -> dict:
    """반복 전체 취소 — 보인 판(회차 ``rows`` 모두의 열쇠)과 같을 때만 고른 회차 ``rid`` 의 반복을 지우고, 그 반복의 회차가 내 예약에서
    다 사라졌나 다시 읽어 가린다."""
    head = booking_row(rows[0], me["id"], keyed=False)
    now_key = series_key(rows)
    if shown_changed(now_key, args.confirm):
        return word_answer(STALE, booking={**head, "key": now_key}, series={"count": len(rows)})
    if has_past(rows, datetime.now(KST)):
        return word_answer("blocked", blocks=[PAST_SERIES_CANCEL])
    got = sent(mrs, lambda: app.delete_series(rid))
    got = {} if got is CUT else got or {}   # 답 전에 끊겼으면 지운 수를 모른다 — 아래 다시 읽기가 맺는다
    left = after_write(lambda: series_rows(app.mine(), rows[0]), None)
    return word_answer("cancelled" if left == [] else "unsure", booking=head,
                       series={"count": len(rows), "deleted": got.get("deletedCount"), "left": None if left is None else len(left)})


def reread(app, rid: str | None) -> list | None:
    """바꾼 뒤 다시 읽은 내 예약 목록 — 무엇을 바꿨는지 모르면(``rid`` 없음) 안 읽는다. 안 읽었거나 읽기가 무엇으로 지든 None 이다
    (``after_write``)."""
    return after_write(app.mine, None) if rid else None


def settle(mine: list | None, start: str, me: dict, rid: str | None, rooms: list | None = None) -> dict:
    """바꾼 뒤의 끝 — 다시 읽은 내 예약 목록(``reread`` — 못 읽었으면 None)에서 끝 낱말 하나(모름 · 고침 · 승인 대기 · 넣음)를 낸다.
    고치기는 보낸 회의실(``rooms``)이 다시 읽은 줄에 섰는지도 본다 — 고치기에서 회의실을 바꾸는 판은 회사에서 안 쟀다."""
    back = mine_row(mine, rid) if mine is not None else None
    if back is None:
        return word_answer("unsure")
    if start == "booking" and rooms is not None and sorted(back.get("room_ids") or []) != sorted(rooms):
        return word_answer("unsure", booking=booking_row(back, me["id"]))
    state = "updated" if start in IN_PLACE else ("pending" if back.get("status") == "pending_approval" else "booked")
    return word_answer(state, booking=booking_row(back, me["id"]))


def run(args, session: pathlib.Path, mrs, *held) -> dict:
    """명령 하나의 판 — 앱 손을 세우고 그 명령의 손에 넘긴다. 세션과 앱 손 모듈은 부른 쪽이 쥐어 준다. ``held`` 는 그 명령의 세션 앞
    거름(``GUARDS``)이 지은 답 하나다(거름이 없는 명령은 비었다) — 손은 인자를 다시 풀지 않고 이것을 쓴다."""
    app = mrs.App(session)
    now = datetime.now(KST)
    if args.command in READS:
        return READ_HANDS[args.command](app, args, now, *held)
    if args.command == "pref":
        return pref(app, mrs, args, *held)
    asked, = held
    me = app.me()
    if args.command == "cancel":
        return cancel(app, mrs, args, me, asked.start)
    return write(app, mrs, args, me, now, asked)


def write(app, mrs, args, me: dict, now: datetime, asked: "Asked") -> dict:
    """넣기 · 고치기 · 반복 고치기와 그 미리 보기 — 판을 짓고, 없음 · 거절 · 미리 보기 · 바뀜 · 막힘을 가르고, 보내고, 맺는다."""
    start = asked.start
    p = plan(app, args, me, now, asked)
    if p["state"] in ("gone", "refused"):
        return stopped_answer(p)
    if args.command == "preview":
        return shown(p)
    if p["already"]:                     # 열쇠보다 먼저 — 앞 부름이 넣은 그 예약이 겹침에 들어 판이 달라졌어도 이미 든 그 예약이다
        return already_answer(p["already"])
    if shown_changed(p["key"], args.confirm):
        answer = word_answer(STALE, preview=shown(p))
        if p["missing"]:                 # 공휴일과 빠진 회차를 못 가른다 — 멈추되 무엇이 있고 없나를 말한다
            n = len(p["occurrences"])
            answer.update(state_word=PARTLY.format(n=n, made=n - len(p["missing"]), missing=" · ".join(p["missing"])), missing=p["missing"])
        return answer
    if not p["ok"]:
        return word_answer("blocked", blocks=p["blocks"])
    held = start_id(args, start, IN_PLACE)
    got = sent(mrs, lambda: send(app, start, held, p["body"]))
    if got is CUT:
        return cut_answer(reread(app, held), start, me, held, p) if held else settle(None, start, me, None)
    out, (_, first, made) = sent_answer(app, start, me, held, p, got), unwrapped(got)
    return with_record(app, args, p, out, [x["id"] for x in made] if made else [first.get("id") or held])


def with_record(app, args, p: dict, out: dict, ids: list) -> dict:
    """Teams 회의가 새로 선 판이면 자동 기록을 켠(빼 달라 하셨으면 뺀) 끝을 단다. 링크는 넣은 직후에 늦게 붙을 수 있어 몇 번 다시 읽는다. ``ids`` 는 넣은 예약(반복이면 회차마다)이고, 회차들이
    회의 하나를 함께 쓰면 한 번만 켠다."""
    if "record_plan" not in p or out["state"] not in ("booked", "pending", "updated"):
        return out
    record = teams_hand("teams_record")
    for again in range(LINK_READS):
        time.sleep(LINK_EVERY if again else 0)
        links = [link for r in after_write(app.mine, None) or () if r["id"] in ids and (link := teams_of(r).get("link"))]
        if len(links) == len(ids):
            links = list(dict.fromkeys(links))
            return {**out, "record": record.skip(links) if args.no_record else record.turn_on(links)}
    return {**out, "record": record.skip([]) if args.no_record else record.failed("예약에 Teams 링크가 아직 안 붙었습니다")}


def cut_answer(mine: list | None, start: str, me: dict, held: str, p: dict) -> dict:
    """답 전에 끊긴 고치기의 답 — 다시 읽은 내 예약(``mine`` — 못 읽었으면 None)이 바란 대로면 고침, 고치기 앞 그대로면 안 들어감, 그 밖은 모름."""
    state = after_write(lambda: cut_state(mine, start, p["before"], p["body"]), "unsure")
    back = mine_row(mine, held) if mine is not None else None
    more = {"booking": booking_row(back, me["id"])} if back else {}
    return word_answer(state, **more, **({"series": {"count": len(p["before"])}} if start == "series" else {}))


def cut_state(mine: list | None, start: str, before: list, body: dict) -> str:
    """고치기 앞의 줄들(``before`` — 한 건이면 하나 · 반복 전체면 회차 모두)과 다시 읽은 줄들을 견준 끝 낱말. 한 건은 회의실 · 시각까지 보낸 몸통과,
    반복 전체는 회차마다 제 회의실 · 시각에 보낸 제목 · 설명 · 참석자가 섰나를 본다."""
    if mine is None:
        return "unsure"
    now = series_rows(mine, before[0]) if start == "series" else [x for x in [mine_row(mine, before[0]["id"])] if x]
    if [row_key(x) for x in now] == [row_key(x) for x in before]:
        return "unchanged"
    said = (body["title"].strip(), body["user_description"] or "", sorted(a["email"].casefold() for a in body["attendees"]))
    sent_at = (parse_app(body["start_time"]), parse_app(body["end_time"]), sorted(body["room_ids"]))
    want = [(x["id"], *(held_at(x) if start == "series" else sent_at), *said) for x in before]
    have = [(x["id"], *held_at(x), (x.get("title") or "").strip(), x.get("user_description") or "",
             sorted(a["email"].casefold() for a in kept_attendees(x))) for x in now]
    return "updated" if have == want else "unsure"


def held_at(r: dict) -> tuple:
    """예약 줄의 시작 · 끝 · 회의실."""
    return parse_app(r["start_time"]), parse_app(r["end_time"]), sorted(r.get("room_ids") or [])


def send(app, start: str, held: str | None, body: dict):
    """판의 몸통을 보낸다 — 반복 전체 고치기 · 한 건 고치기 · 새로 넣기(본뜨기 · 반복 넣기도). 앱의 답."""
    if start == "series":
        return app.update_series(held, body)
    return app.update(held, body) if start == "booking" else app.create(body)


def sent_answer(app, start: str, me: dict, held: str | None, p: dict, got) -> dict:
    """보낸 뒤의 답 — 다시 읽어 맺고(``settle``), 반복 넣기면 청한 · 선 회차 수, 반복 고치기면 고친 수와 회차마다 섰나를 단다."""
    got, first, made = unwrapped(got)
    rid = first.get("id") or held
    mine = reread(app, rid)
    out = settle(mine, start, me, rid, p["body"]["room_ids"])
    if made is not None:
        out["series"] = {"asked": len(p.get("occurrences") or []), "made": len(made)}
    if start == "series":
        out["series"] = {"count": p["series"]["count"], "updated": got.get("updatedCount")}
        if out["state"] == "updated":
            out = series_checked(mine, held, p["body"], out)
    return out


def unwrapped(got) -> tuple[dict, dict, list | None]:
    """앱이 보낸 뒤 낸 답 — (답, 첫 예약, 반복 넣기면 선 회차들 · 아니면 None). 반복 넣기의 답은 회차들을 감싸고 한 건은 예약 그대로다."""
    got = got if isinstance(got, dict) else {}
    made = got.get("reservations")
    first = made[0] if made else got
    return got, first, made


def series_checked(mine: list, held: str, body: dict, out: dict) -> dict:
    """반복 고치기가 회차마다 섰나 — 다시 읽은 내 예약 목록에서 가려(``after_write`` — 꼴이 어긋나 지면 섰다고 안 본다) 다 섰으면 그 답
    그대로, 아니면 「확인 못 했다」."""
    took = after_write(lambda: series_took(mine, held, body), False)
    if took:
        return out
    return {**out, **word_answer("unsure")}


def parser() -> argparse.ArgumentParser:
    """명령의 인자 표 — 하위 명령과 인자를 표 넷(``STARTS`` · ``CHANGES`` · ``ENDS`` · ``READS``)에서 세우고, 머리 · 지도 · 종료 값 범례를 --help 에 단다."""
    p = argparse.ArgumentParser(description=day_help(), epilog=f"{finger_map()}\n\n{EXITS}", formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>", help="아래 지도의 명령 하나")
    r = sub.add_parser("rooms")
    r.add_argument("word", nargs="*", help="회사 · 이름 · 지역 · 건물 · 층의 일부(빈칸으로 여럿)")
    r.add_argument("--favorites", action="store_true", help="즐겨찾는 회의실만(즐겨찾기가 없으면 전부에서 찾고 note 로 말한다)")
    f = sub.add_parser("free")
    f.add_argument("--start", required=True, help=STAMP_HELP)
    f.add_argument("--end", required=True, help=STAMP_HELP)
    f.add_argument("--minutes", type=int, help="이만큼 넘게 비는 때를 그 구간 안에서 찾는다")
    f.add_argument("--where", nargs="*", help="회사 · 지역 · 건물 · 층 · 이름의 일부")
    f.add_argument("--people", type=int, help="주관자 포함 인원 — 정원이 이보다 작은 곳은 뺀다(정원을 모르는 곳은 capacity 가 빈 채로 둔다)")
    f.add_argument("--favorites", action="store_true", help="즐겨찾는 회의실만(즐겨찾기가 없으면 전부에서 찾고 note 로 말한다)")
    d = sub.add_parser("day")
    d.add_argument("words", nargs="*", help="지역 · 건물 · 층 · 이름의 일부(다 든 회의실들)")
    d.add_argument("--date", help=f"{DAY_HELP}(기본 오늘)")
    m = sub.add_parser("mine")
    m.add_argument("first", nargs="?", metavar="첫날", help=f"{DAY_HELP}(기본 오늘)")
    m.add_argument("last", nargs="?", metavar="끝날", help=f"첫날과 같은 꼴 — 주면 첫날부터 그날까지(둘 다 든다), 안 주면 첫날부터 {MINE_DAYS} 날")
    sub.add_parser("prefs")
    pr = sub.add_parser("pref")
    for k, (flag, word) in PREF_ACTIONS.items():
        pr.add_argument(flag, dest=k, default=None, help=word)
    pr.add_argument("--to", nargs="*", default=None, help="그룹의 사람 — 메일 주소(빈칸 · 쉼표로 여럿)")
    pr.add_argument("--to-file", nargs="*", default=None, help="그룹의 사람 — 주소 파일(한 줄에 하나)")
    ep_command.add_people_file(pr, "그룹의 사람 — 사람마다 그 메일 주소")
    pr.add_argument("--confirm", default=None, help="미리 본 key — 주면 바꾼다")
    for name in ("preview", *ENDS):
        changing = name == "preview" or ENDS[name].changes
        starts = [STARTS[k] for k in (STARTS if name == "preview" else ENDS[name].starts)]
        mapped = {"usage": f"%(prog)s {start_usage(starts, '<id>')}<바꿀 것의 인자> …{'' if name == 'preview' else ' --confirm <key>'}", "description": day_help(),
                  "epilog": change_map(), "formatter_class": MapHelp} if changing else {}
        a = sub.add_parser(name, **mapped)
        ep_command.add_table_args(a, STARTS, CHANGES if changing else None, NOT_YET if changing else None)
        if name != "preview":
            a.add_argument("--confirm", required=True, help=ENDS[name].key)
        if changing:
            a.add_argument("--no-record", action="store_true", help="새로 서는 Teams 회의의 자동 기록(전사)을 안 켠다")
    return p


@dataclass(frozen=True)
class Asked:
    """세션 앞 거름이 인자에서 지은 한 건의 바꿈 — 출발과 준 시각 · 반복 끝 날(안 줬으면 None) · 사람 파일의 사람. 판은 인자를 다시 풀지 않고 이것을 쓴다."""
    start: str
    start_at: datetime | None = None
    end_at: datetime | None = None
    until: date | None = None
    file_people: list = field(default_factory=list)   # 사람 파일의 사람 — 거름이 한 번 읽고 판은 파일을 다시 안 읽는다


def guard_change(args, today: date) -> Asked:
    """미리 보기 · 넣기 · 고치기 · 취소의 세션 앞 거름 — 표에 없는 손가락 · 빠진 값(``fingers``), 시각의 꼴(차례는 있던 예약의 시각을 읽어야
    가려 판의 blocks 가 든다), 반복 끝 날, 사람 파일. 틀리면 Stop(인자). 고른 출발과 지은 값을 ``Asked`` 로 낸다."""
    start = fingers(args)
    at = (stamp_of(t) if t else None for t in (getattr(args, "start", None), getattr(args, "end", None)))
    until = day_of(args.until, today, UNTIL_LEAD) if getattr(args, "until", None) else None
    return Asked(start, *at, until, ep_command.people_of(getattr(args, "people_file", None)))


GUARDS = {   # 명령 → 세션 앞 거름. 날 · 시각의 꼴과 사람 파일이 틀렸으면 세션을 받기 전에 Stop(인자) — 로그인을 청할 일이 아니다
    "mine": lambda args, today: mine_days(args, today),
    "day": lambda args, today: day_of(args.date, today),
    "free": lambda args, today: free_span(args),
    "pref": lambda args, today: ep_command.people_of(getattr(args, "people_file", None)),
    **{name: guard_change for name in ("preview", *ENDS)},
}


def main() -> int:
    """명령 입구 — 인자를 읽고 앱 손을 실어 세션 앞 거름 뒤 세션 한 판(``ep_command.guarded_session``)의 답을 JSON 하나로 찍는다
    (``ep_command.finish`` — 답의 끝 낱말 moved 는 종료 4)."""
    ep_command.utf8_out()
    args = parser().parse_args()
    return ep_command.finish(lambda mrs: work(args, mrs), "mrs", HERE, indent=INDENT, stale=STALE)


def work(args, mrs) -> dict:
    """명령 하나 — 세션 앞 거름 뒤 그 답을 받는 세션 한 판(``ep_command.guarded_session``). 앱 손 모듈은 부른 쪽이 쥐어 준다."""
    return ep_command.guarded_session(args, GUARDS, lambda a, f, *held: run(a, f, mrs, *held), (mrs.SessionExpired, mrs.SessionMissing),
                                      MUTATING, datetime.now(KST).date())


if __name__ == "__main__":
    sys.exit(main())
