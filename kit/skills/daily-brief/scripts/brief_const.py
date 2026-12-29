"""보고 창과 창 곁에서 누름을 거두는 프로그램이 함께 쓰는 값이 여기서 정해진다 — 누름을 기다리다 「못 열었다」 · 「못 맡김」으로 맺는 시한, 로그인을 기다리는 시한, 파일 이름, 부탁을 못 열 때와 보고 시각이 너무 붙을 때의 말, 창 저장소의 열쇠다.

값만 든다 — 셈 · 읽기는 그 값을 쓰는 조각이 든다. 한 조각만 쓰는 값은 그 조각 곁에 둔다.
"""

import datetime as dt
import re

FILE_NAME = "brief-{:%Y-%m-%d-%H%M}.html"
LATEST_BRIEF, LATEST_MADE, LATEST_TOLD = "brief", "made", "told"     # `window.py --latest` 가 내는 JSON 의 열쇠 — 형제 스킬(company-work 의 now.py)이 읽는 계약
WEEKDAYS = "월화수목금토일"
SEOUL = dt.timezone(dt.timedelta(hours=9))     # 카드의 시각은 서울 벽시계다(일정 손의 꼴) — 서울은 일광 절약이 없다
SEOUL_OFFSET = dt.datetime(2000, 1, 1, tzinfo=SEOUL).isoformat()[-6:]   # 「+09:00」 — 창의 스크립트가 카드의 시각에 붙여 읽는다
EDGE_HOST = "127.0.0.1"                        # 사용자의 로그인 Edge 는 이 PC 의 디버깅 포트에만 있다 — 다른 호스트는 부르지 않는다
VIA_EDGE = "via=edge"                          # 로그인 Edge 로 연 창의 주소 꼬리 — 표시가 거둬지는 창만 단추를 보인다

# ── 창의 저장(localStorage) 열쇠 — 창이 누름을 남기고 창 곁의 손(presses.py)이 거둬 끝을 돌려 적는다. 손이 없을 때 시계 판이 받는 것은 그 줄에 적는다

DONE_PREFIX = "brief-done:"                    # 일마다 누르신 표시 — 메일 번호마다. 값의 `mark` 가 아래 다섯 가운데 하나다(ticks.py 가 거둔다)
MARK_DONE, MARK_LATER, MARK_QUIET, MARK_OPEN, MARK_CLEAR = "done", "later", "quiet", "open", "clear"   # 끝난 일 · 내일 다시 · 이런 건 빼기 · 다시 엶 · 되돌림
STATE_KEY = "brief-state"                      # 창이 보이는 지금 모습(`state.state_of`) — 그것을 바꾸는 명령과 시계 판 · 거두는 손이 열린 창에 바로 적는다
UNQUIET_PREFIX = "brief-unquiet:"              # 「보고에서 빼는 것」의 「다시 넣기」 — 맞춤 파일 줄의 열쇠(`prefs_file.key`)마다
CAL_PREFIX = "brief-cal:"                      # 「일정에 넣기」 — 카드의 열쇠(일정 손 preview 의 key)마다
UNDO_PREFIX = "brief-undo:"                    # 「알아서 해 둔 것」의 「빼기」 — 넣은 기록의 열쇠마다. chores.py 가 그 일정 하나를 지운다
TIMES_KEY = "brief-times"                      # 「보고 맞추기」의 보고 시각 — 손이 없으면 시계 판이 받는다(처음 거는 고름은 손만 받는다)
TIMES_ALL_OUT = "off"                          # 시각을 다 빼신 고름을 시계의 `window-times` 에 주는 낱말 — 보고를 내린다
AWAY_KEY = "brief-away"                        # 「이메일 보고」 켜고 끄기 — 손이 없으면 시계 판이 받는다
ECM_KEY = "brief-ecm"                          # 「문서함 읽기」 — 받는 길은 「이메일 보고」와 같다
COPILOT_KEY = "brief-copilot"                  # 「Copilot 으로 하기」 — 받는 길은 「이메일 보고」와 같다
CHOICE_PREFIX = "brief-choice:"                # 켜고 끄는 기능(`choices.FEATURES`)과 이메일 보고의 차례(`choices.MAIL_WAY`) — 손이나 시계 판이 그 자리에서 적는다
FIX_PREFIX = "brief-fix:"                      # 고치신 값 — 「user:<칸>」 · 「area:<갈래>」마다. known_fix.py 가 업무 파일에 적는다
FIX_MAX = 80                                   # 「보고 맞추기」에서 고치신 호칭 · 갈래 값 하나의 글자 수
RUN_PREFIX = "brief-run:"                      # 맡길 일의 누름 하나 — <창 이름>~<누른 때(ms)>. 누름과 결과의 칸은 DESIGN-window 「맡길 일」의 표가 원본이다
TASK_PREFIX = "brief-task:"                    # 일 하나의 결과 — <창 이름>/<일의 번호>
PICK_PREFIX = "brief-pick:"                    # 창에서 고르신 말 — <창 이름>/<일의 번호> · ask-<일의 닻> · sent-<일의 닻>. 창만 쓰고 읽는다(누름이 싣고 간다)
ASK_KEY = "brief-ask"                          # 창 머리의 「비서에게 부탁하기」(asks.py) — 한 번에 하나다. 손만 거둔다: 자리를 뜬 뒤에 앱이 뜨면 놀란다
APPR_PREFIX = "brief-appr:"                    # 「결재 창 열기」 — 문서 id 마다. 부탁처럼 손만, 누른 지 ASK_TAKE_S 안의 것만 거둔다
MAIL_PREFIX = "brief-mail:"                    # 메일 링크 — 메일 번호마다. 손이 세션이 사는 Edge 에 연다. 손이 없으면 창이 링크를 그대로 연다
HAND_KEY = "brief-hand"                        # 창 곁의 손이 살아 있다는 숨 표 — 창이 누름 직후의 말을 고르는 데 쓴다

# ── 창과 손이 서로 기다리는 시한

HAND_BEAT_S = 5                                # 창 곁의 손이 살아 있다고 적는 사이(초)
HAND_STALE_S = 3 * HAND_BEAT_S                 # 숨 표가 이만큼 넘게 없으면 창은 손이 없다고 본다
ASK_TAKE_S = 3 * HAND_BEAT_S                   # 누른 뒤 이 안에 손이 안 거두면 창이 「못 열었다」로 맺고, 손도 그보다 늦은 것은 안 연다
RUN_TAKE_S = ASK_TAKE_S                        # 맡기기를 누른 뒤 이 안에 손이 안 거두면 「못 맡김」으로 맺는다(초)
APPR_OPEN_S = 120                              # 결재 창 하나가 열리기를 기다리는 시한(초) — 세션을 받고 결재함 둘을 훑은 뒤 탭을 연다. 창은 이만큼에 ASK_TAKE_S 를 더해 기다린다
MAIL_OPEN_S = 60                               # 메일 한 통이 열리기를 기다리는 시한(초) — 세션 묻기(30초)와 Edge 띄우기(20초)를 덮는다. 창이 기다리는 셈은 결재와 같다
ASK_OPEN_CEILING_S = 30                        # 부탁을 열 작업 폴더 창이 서기를 기다리는 가장 긴 시간(초) — 정한 시간으로 기다리지 않고 그 상태를 본다

# ── 창에 돌려 적는 말과 꼴

OPENED = "opened"                              # 부탁 · 결재 창 열기의 끝 — 열었다
PRESS_REFUSED = "refused"                      # 누름의 끝 — 손이 아무것도 넘기지 못했다(까닭은 일마다). 창은 「못 맡김」으로 세운다
ASK_NO_VSCODE = "이 PC 에는 VS Code 의 Claude Code 도 Copilot 도 없어 여기서는 부탁하실 수 없습니다 — 쓰시는 대화 창에서 말씀해 주세요."
ASK_BACK = "— 비서가 볼 근거 —"               # 창이 보낸 말에서 사람이 하는 말과 비서만 볼 것을 가르는 줄
TASK_BAD = "적힌 꼴이 틀려 이 창에서는 맡기실 수 없습니다 — 대화에서 말씀해 주세요"
HHMM = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")   # 고르신 보고 시각의 꼴
SAID_MAX = 240                                 # 돌려 적는 말의 길이
# 카드마다의 상태(`brief-task:` 의 `state`)와 누름의 끝(`brief-run:` 의 `end` — 아무도 안 맡은 누름은 창이 nohand · noanswer 로 맺는다)
CARD_DOING, CARD_DONE, CARD_ASKED, CARD_FAILED, CARD_UNSURE = "doing", "done", "asked", "failed", "unsure"
PRESS_DONE, PRESS_SESSION, PRESS_STOPPED, PRESS_NOHAND, PRESS_NOANSWER = "done", "session", "stopped", "nohand", "noanswer"
# 보고 시각끼리의 틈이 모자란 거절의 말 — 시계(`unattended/brief_words.room_words`)가 채운다. 앞의 둘은 그 까닭의 구절이다
GAP_CLOSE, GAP_END = "{other} 보고와 {gap}분밖에 안 떨어져 있습니다", "그날이 끝나기까지 {gap}분뿐입니다"
ROOM_CLOSE = "{who} 보고는 " + GAP_CLOSE + " — 보고 시각끼리는 {room}분 넘게 띄어 주세요"
ROOM_END = "{who} 보고는 " + GAP_END + " — 보고 시각은 {latest} 전에 두어 주세요"
ROUND_HEAD = "보고 창의 「일정에 넣기」 — "    # `ticks.py --presses` 가 거둔 수를 댄 끝 줄의 머리 — 시계 판이 이 머리로 그 줄을 골라 판 끝에 싣는다

# ── 앱과 모델

CLI_CLAUDE, CLI_COPILOT = "claude", "copilot"  # 띄울 명령줄의 갈래 — 사람 없는 실행과 창 머리의 부탁이 같은 이름을 쓴다
COPILOT_APP = "copilot-app"                    # 창 머리의 부탁만 여는 셋째 — Copilot 데스크톱 앱
APP_NAMES = {CLI_CLAUDE: "Claude", CLI_COPILOT: "Copilot"}   # 사람에게 대는 이름
APP_BY = {CLI_CLAUDE: "Claude 로", CLI_COPILOT: "Copilot 으로"}   # 그 앱으로 한다고 할 때
APP_FILE = "daily-brief-app.json"              # 사용자 폴더 — 사람이 고르신 앱(`app_choice` 하나가 쓴다)
COPILOT_NAMES = ("copilot.exe", "copilot")     # 이 차례로 PATH 에서 찾는다
COPILOT_DROP_ENV = ("GH_TOKEN", "GITHUB_TOKEN")   # Copilot 을 띄울 때 걷는 값 — 저장된 로그인(회사 계정)보다 앞서 다른 계정으로 돈다. COPILOT_GITHUB_TOKEN 은 사람이 일부러 준 것이라 둔다
COPILOT_ANSWER_TIMEOUT_S = 30                  # 찾은 copilot 이 `--version` 에 대답하길 기다리는 시한 — npm 판은 node 를 띄워 첫 판이 느리다
ECM_ENV = "DAILY_BRIEF_ECM"                    # 사람 없는 보고에서 문서함 읽기가 꺼졌다는 표지 — `claude_launch` 가 환경에 싣고 `state.ecm_shut` 이 읽는다
ECM_SHUT = "off"

# ── 맡긴 일

# 실행(`unattended/handed.py`)이 기록에 쓰는 낱말 — 일의 상태(`tasks[].state`) · 판의 끝(`end`). 창 곁의 손(`runs.py`)이 읽는다
TASK_WAITING, TASK_DOING, TASK_DONE, TASK_ASKED, TASK_FAILED, TASK_UNKNOWN = "waiting", "doing", "done", "asked", "failed", "unknown"
RUN_FINISHED, RUN_LOGIN, RUN_DIED, RUN_CUT = "finished", "login", "died", "cut"
# 모델 없이 끝내는 일의 손(`task_kinds.Kind.deed` 의 `hand`) — 하는 쪽은 `unattended/coded.py` 다
DEED_ROOM, DEED_TEAMS, DEED_REPLY, DEED_REPLY_ALL, DEED_FORWARD, DEED_MAIL = "room", "teams", "reply", "reply-all", "forward", "mail"
# 모델이 드는 실행 — 정한 시각의 보고 · 맡기신 일 · 올라온 보고의 검토 · 회의 직전의 한 장. 실행마다의 무게는 `unattended_const.WEIGHTS` 가 든다
FOR_REPORT, FOR_TASKS, FOR_REVIEW, FOR_MEETING = "report", "tasks", "review", "meeting"
# 지어 드린 것의 자리(작업 폴더 안)와, 검토서 · 회의 한 장의 이름의 끝 — 창은 이 자리에 있고 이 끝에 맞는 것만 「검토서 읽기」 · 「회의 한 장 읽기」로 연다
MADE_DIR, PAPER_TAIL, MEETING_TAIL = "맡기신 일", "-검토서", "-회의 한 장"
# 올라온 보고의 자료 묶음 — 사용자 폴더 안의 자리 · 여는 한 장 · 묶음 이름의 꼴(메일 날짜와 번호 앞)
MAT_SHELF, MAT_SHEET, MAT_ID = "reports", "자료.md", r"\d{8}-[0-9a-f]{8}"

# ── 사람 없는 실행 — 그 폴더(`unattended/`)가 이 값들을 여기서 싣는다(`unattended_const`)

UNATTENDED_DIR, CLOCK_ENTRY, HANDED_ENTRY = "unattended", "clock.py", "handed.py"   # 입구 둘의 이름은 작업 스케줄러의 작업 · 설치가 기대는 약속이다
SCHEDULE_FILE, DAY_FILE, CLOCK_AT = "daily-brief-schedule.json", "daily-brief-day.json", "clock_at"   # 보고 시각표 · 그날 장부 · 그 안의 마지막 판 때
# 사람의 로그인 돌려주기(DESIGN-unattended 「사람의 로그인을 돌려준다」)
APPR_HOLD_MIN = 10         # 보고 창이 띄운 결재 창이 그 세션을 더 쥐는 때(분) — 사람이 그 창에서 누른다
# 사내 로그인 한 번을 기다리는 시한(초) — 사람 없는 입구의 가장 긴 길보다 넉넉히(걸음마다 평소 Edge 의 쿠키를 다시 떠내는 틈이 든다): 답 없는 서버를 다시 받기
# 120 · 평소 Edge 걸음 45 · 그 쿠키를 기다리다 또 답이 없는 받기 155 · 포트 창 로그인과 끝 받기 115 · 뒤치레 20. 넘기면 끝말 없이 끊겨 까닭을 못 댄다
LOGIN_TIMEOUT_S = 480
GIVE_BACK_TIMEOUT_S = 180  # 사람의 로그인을 돌려주기 한 번을 기다리는 시한(초) — 평소 Edge 에 로그인을 열고(30초) 탭을 닫는 틈보다 넉넉히
LEND_CALL_S = GIVE_BACK_TIMEOUT_S + LOGIN_TIMEOUT_S + 60   # 로그인을 빌리고 돌려주는 명령 한 번을 기다리는 시한(초) — 잠금 기다림(돌려주는 문 한 번)과 입구 한 번
CUT_SCREENS = "평소 Edge 에 띄워 두신 메일 · 일정 화면과 EP 포털"   # 비서의 로그인이 사람 쪽에서 끊는 화면 — 뒤에 「이 끊겨」를 잇는다. 비서 쪽 세션이 끊기는 것과 다르다

# 손 명령(window.py · ticks.py · prefs.py)의 종료 값 — 틀린 인자는 argparse 의 2. 3(Edge 에 못 닿았다)은 사람 없는 실행과 lane.md 가 읽는다
EXIT_OK, EXIT_FAIL, EXIT_NO_EDGE = 0, 1, 3
