"""일일 보고의 창 · 창 곁의 손 · 형제 스킬과의 이음이 함께 쓰는 이름 붙은 값 — 저장 열쇠 · 시한 · 파일 이름 꼴 · Edge 이름.

값만 든다 — 셈 · 읽기는 그 값을 쓰는 조각이 든다. 한 조각만 쓰는 값은 그 조각 곁에 둔다.
"""

import datetime as dt
import pathlib
import re

FILE_NAME = "brief-{:%Y-%m-%d-%H%M}.html"
LATEST_BRIEF, LATEST_MADE = "brief", "made"     # `window.py --latest` 가 내는 JSON 의 열쇠 — 형제 스킬(company-work 의 now.py)이 읽는 계약
WEEKDAYS = "월화수목금토일"                    # 요일 이름 — 안 바뀌는 달력의 사실이라 이 손이 제자리에 든다(홀로 서야 해 형제 스킬을 안 싣는다)
SEOUL = dt.timezone(dt.timedelta(hours=9))     # 카드의 시각은 서울 벽시계다(일정 손의 꼴) — 서울은 일광 절약이 없다
SEOUL_OFFSET = dt.datetime(2000, 1, 1, tzinfo=SEOUL).isoformat()[-6:]   # 「+09:00」 — 창의 스크립트가 카드의 시각에 붙여 읽는다(지을 때 넣는다)
EDGE_HOST = "127.0.0.1"                        # 사용자의 로그인 Edge 는 이 PC 의 디버깅 포트에만 있다 — 다른 호스트는 부르지 않는다
EP_PLACES = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts" / "places.json"   # 형제 스킬 ep-login 이 내준 값 파일 — 읽기만 한다
EP_PORT_WINDOW = EP_PLACES.with_name("port_window.js")   # 형제 스킬 ep-login 의 손 — 로그인 Edge 에 사람의 평소 Edge 로그인을 빌려 준다(edge.lend)
EDGE_PORT_KEY = "edge_port"                    # 스킬 ep-login 이 여는 포트 — 그 값 파일(EP_PLACES)의 열쇠(환경변수 EDGE_DEBUG_PORT 가 이긴다 · 쉼표로 여럿이면 첫 것)
# 누르신 표시 — 창은 메일 번호마다 localStorage 의 이 열쇠에 남기고(값의 `mark` 가 무엇을 누르셨나다), 곁의 ticks.py 가 같은 이름으로 거둔다
DONE_PREFIX = "brief-done:"
# 표시의 값(`mark`) — 줄의 단추 셋(끝났음 · 내일 다시 · 이런 건 빼기)과, 거둔 뒤 되돌리신 것(다시 엶 · 되돌림). 창이 적고 ticks.py 가 읽는다
MARK_DONE, MARK_LATER, MARK_QUIET, MARK_OPEN, MARK_CLEAR = "done", "later", "quiet", "open", "clear"
TIMES_KEY = "brief-times"                      # 「보고 맞추기」에서 고르신 보고 시각 — 창 곁의 손이(없으면 시계 판이 창의 문 window_door 로) 받아 건다
STATE_KEY = "brief-state"                      # 창이 보이는 지금 모습(`state_of` — 시각표 · 규칙의 수 · 보고에서 빼는 것 · 내일 다시 볼 것) — 그것을 바꾸는
                                               # 명령(대화의 clock.py · prefs.py)과 시계 판 · 거두는 손이 열린 창에 바로 적는다
UNQUIET_PREFIX = "brief-unquiet:"              # 「보고에서 빼는 것」의 「다시 넣기」 — 맞춤 파일 줄의 열쇠(`prefs_file.key`)마다
CAL_PREFIX = "brief-cal:"                      # 「일정에 넣기」의 누름 — 카드의 열쇠(일정 손 preview 의 key)마다. 곁의 presses.py 가 거둬 넣고 끝을 돌려 적는다
HAND_KEY = "brief-hand"                        # 창 곁의 거두는 손이 살아 있다는 숨 표 — 창이 누름 직후의 말을 고르는 데 쓴다
AWAY_KEY = "brief-away"                        # 「보고 맞추기」의 「이메일 보고」 켜고 끄기 — 창 곁의 손이(없으면 시계 판이) 받아 건다
ECM_KEY = "brief-ecm"                          # 「보고 맞추기」의 「문서함 읽기」 켜고 끄기 — 받는 길은 「이메일 보고」와 같다
COPILOT_KEY = "brief-copilot"                  # 「보고 맞추기」의 「Copilot 으로 하기」 켜고 끄기 — 받는 길은 「이메일 보고」와 같다
HAND_BEAT_S = 5                                # 그 손이 숨 표를 적는 사이(초)
HAND_STALE_S = 3 * HAND_BEAT_S                 # 창은 숨 표가 이만큼 넘게 없으면 손이 없다고 본다
# 띄울 명령줄의 갈래 — 사람 없는 실행(unattended)과 창 머리의 부탁이 같은 이름을 쓴다. Copilot CLI 는 이 이름들 차례로 PATH 에서 찾는다
CLI_CLAUDE, CLI_COPILOT = "claude", "copilot"
COPILOT_NAMES = ("copilot.exe", "copilot")
COPILOT_DROP_ENV = ("GH_TOKEN", "GITHUB_TOKEN")   # Copilot 을 띄울 때 걷는 값 — 있으면 저장된 로그인(회사 계정)보다 앞서 다른 계정으로 돈다. Copilot 전용 값(COPILOT_GITHUB_TOKEN)은 사람이 일부러 준 것이라 둔다
COPILOT_APP = "copilot-app"                    # 부탁을 여는 앱의 셋째 — Copilot 데스크톱 앱(창 머리의 부탁만 쓴다 · 사람 없는 실행은 CLI 다)
APP_NAMES = {CLI_CLAUDE: "Claude", CLI_COPILOT: "Copilot"}   # 사람에게 대는 이름
APP_FILE = "daily-brief-app.json"              # 사용자 폴더 — 사람이 고르신 앱(`app_choice` 하나가 쓴다)
COPILOT_ANSWER_TIMEOUT_S = 30                  # 찾은 copilot 이 `--version` 에 대답하길 기다리는 시한 — npm 판은 node 를 띄워 첫 판이 느리다
# 창 머리의 「비서에게 부탁하기」 — 친 말을 채운 대화를 쓰시는 앱에 연다(곁의 asks.py — VS Code 의 Claude Code · Copilot). 부탁은 한 번에 하나다 —
# 여는 동안 단추가 잠긴다. 거두는 것은 창 곁의 손뿐이고 스캔 판은 안 거둔다 — 자리를 뜬 뒤에 VS Code 가 뜨면 놀란다
ASK_KEY = "brief-ask"
ASK_TAKE_S = 3 * HAND_BEAT_S                   # 누른 뒤 이 안에 손이 안 거두면 창이 「못 열었다」로 맺고, 손도 그보다 늦은 부탁은 안 연다
RUN_TAKE_S = ASK_TAKE_S                        # 맡길 일의 누름도 같다 — 이 안에 손이 안 맡으면 창이 「못 맡김」으로 맺고, 손도 그보다 늦은 누름은 안 맡는다
# 결재 문서 곁의 「결재 창 열기」 — 창은 문서 id 마다 누름을 남기고 창 곁의 손만 거둬 형제 스킬 company-approval 의 open 으로 그 창을 사람의
# 평소 Edge 에 띄운다. 부탁처럼 누른 지 ASK_TAKE_S 안의 누름만 — 자리를 뜬 뒤에 창이 뜨면 놀란다
APPR_PREFIX = "brief-appr:"
APPR_OPEN_S = 120                              # 결재 손 open 한 번의 시한 — 세션을 받고 결재함 둘을 훑은 뒤 Edge 에 탭을 연다. 창은 맡은 누름을 이만큼에
                                               # ASK_TAKE_S 를 더한 때까지 기다린 뒤에야 「확인하지 못했다」고 말한다
# 메일 링크 — 창 곁의 손이 살아 있으면 창은 링크를 바로 열지 않고 메일 번호마다 누름을 남기고, 손이 사내 세션이 사는 Edge 에 연다: 비서 쪽
# 세션이 살았으면 그 Edge, 끊겼으면(로그인을 돌려줬다) 평소 Edge. 손이 없으면 창이 링크를 그대로 연다
MAIL_PREFIX = "brief-mail:"
MAIL_OPEN_S = 60                               # 손이 메일 한 통을 여는 한 판의 시한 — 메일 손의 세션 묻기(메일함 손의 시한 30초)와 Edge 띄우기(20초)의 합을 덮는다.
                                               # 창은 손이 맡은 뒤 이만큼에 ASK_TAKE_S 를 더해 기다린 뒤 쥔 탭을 링크로 보낸다
ASK_OPEN_CEILING_S = 30                       # 손이 작업 폴더 창이 서기를 기다리는 천장 — 정한 시간으로 기다리지 않고 그 상태를 본다
OPENED = "opened"                              # 부탁 · 결재 창 열기의 끝 — 열었다(창이 그 칸을 「됐다」로 세운다)
ASK_NO_VSCODE = "이 PC 에는 VS Code 의 Claude Code 도 Copilot 도 없어 여기서는 부탁하실 수 없습니다 — 쓰시는 대화 창에서 말씀해 주세요."
ASK_DIR = ".brief-asks"                             # 작업 폴더 안 — Copilot 에 보낸 부탁 글 한 장씩(그 Copilot 이 읽는다)
TASK_BAD = "적힌 꼴이 틀려 이 창에서는 맡기실 수 없습니다 — 대화에서 말씀해 주세요"
# 창이 남기는 누름 · 창 곁의 손이 적는 결과 — 열쇠의 꼴과 칸은 `references/DESIGN.md` 「맡길 일」의 표가 원본이다
RUN_PREFIX = "brief-run:"                      # 누름 하나 — <창 이름>~<누른 때(ms)>
PICK_PREFIX = "brief-pick:"                    # 메일의 글에서 고르신 말들 — <창 이름>/<일의 번호>. 창만 쓰고 읽는다(누름이 그 말을 싣고 간다)
PRESS_REFUSED = "refused"                      # 누름의 끝 — 창 곁의 손이 아무것도 넘기지 못했다(까닭은 일마다). 창은 「못 맡김」으로 세운다
TASK_PREFIX = "brief-task:"                    # 일 하나의 결과 — <창 이름>/<일의 번호>
# 창에 적는 맡긴 일의 끝 — 카드마다의 상태(`brief-task:` 의 `state` — 창은 줄의 상태로 그대로 쓴다)와 누름의 끝(`brief-run:` 의 `end` — 아무도 안
# 맡은 누름은 창이 nohand · noanswer 로 맺는다 · 못 맡김은 PRESS_REFUSED). 창 곁의 손(`runs.py`)과 창이 함께 쓰고 읽는다
CARD_DOING, CARD_DONE, CARD_ASKED, CARD_FAILED, CARD_UNSURE = "doing", "done", "asked", "failed", "unsure"
PRESS_DONE, PRESS_SESSION, PRESS_STOPPED, PRESS_NOHAND, PRESS_NOANSWER = "done", "session", "stopped", "nohand", "noanswer"
# 맡긴 일의 실행(`unattended/handed.py`)이 기록에 쓰는 낱말 — 일의 상태(`tasks[].state`) · 판의 끝(`end`). 쓰는 쪽과 읽는 창 곁의 손(`runs.py`)이 함께 싣는다
TASK_WAITING, TASK_DOING, TASK_DONE, TASK_ASKED, TASK_FAILED, TASK_UNKNOWN = "waiting", "doing", "done", "asked", "failed", "unknown"
RUN_FINISHED, RUN_LOGIN, RUN_DIED, RUN_CUT = "finished", "login", "died", "cut"
VIA_EDGE = "via=edge"                          # 로그인 Edge 로 연 창의 주소 꼬리 — 표시가 거둬지는 창만 단추를 보인다
# 사람 없는 실행 — 같은 스킬의 `unattended/` 폴더와 그 입구 둘(시계 · 맡긴 일). 창 곁의 손은 이 이름으로 부르고(`unattended_link`), 그 폴더는 이
# 이름을 여기서 싣는다(`unattended_const`) — 입구의 이름은 작업 스케줄러의 작업 · 설치가 기대는 약속이다
UNATTENDED_DIR, CLOCK_ENTRY, HANDED_ENTRY = "unattended", "clock.py", "handed.py"
# 사람의 로그인 돌려주기 — 보고 창의 말 · 창 곁의 손 · 시계의 셈이 함께 읽는 값의 자리(뜻 · 언제 부르나는 `unattended_const` 의 돌려주기 묶음 ·
# `references/DESIGN.md` 「사람의 로그인을 돌려준다」)
APPR_HOLD_MIN = 10         # 보고 창이 띄운 결재 창이 그 세션을 더 쥐는 때(분) — 결재 창은 그 세션이 사는 Edge 에 떠 사람이 거기서 누른다
LOGIN_TIMEOUT_S = 240      # 로그인 입구 한 번의 시한 — 입구가 사람 없는 부름의 두 걸음(평소 Edge · ep-login 창)에 저마다 쓰는 시한(1분씩)과
                           # 창 · 포트가 서는 틈보다 넉넉히. 넘기면 입구가 끝말 없이 끊겨 status 가 까닭을 못 댄다
GIVE_BACK_TIMEOUT_S = 180  # 돌려주는 문 한 번의 시한 — 평소 Edge 에 로그인을 열고 확인 창을 누르는 틈(그 스킬의 `SESSION_ORDINARY_SECONDS` 30초)과 탭을 닫는 틈보다 넉넉히
# 비서의 로그인이 사람 쪽에서 끊는 것 — 사람이 평소 Edge 에 띄워 둔 화면이다(창은 안 닫히고 떠 있는 채로 안 듣는다). 비서 쪽 세션이 끊기는 것과
# 다른 층이라 섞지 않는다. 보고 창 · 거는 줄 · 무인 판의 말이 이 이름 뒤에 「이 끊겨」 · 「이 끊겼습니다」를 잇는다
CUT_SCREENS = "평소 Edge 에 띄워 두신 메일 · 일정 화면과 EP 포털"
LEND_CALL_S = GIVE_BACK_TIMEOUT_S + LOGIN_TIMEOUT_S + 60   # 빌리기 · 놓기(`clock.py lend · release`) 한 번의 시한 — 잠금을 기다림(돌려주는 문 한 번) ·
                                                           # 입구 한 번(놓기는 돌려주는 문 한 번) · 프로세스가 뜨고 기록을 쓰는 틈
# 사용자 폴더에서 창이 읽기만 하는 사람 없는 실행의 파일 — 보고 시각표와 그날 장부(그 안의 `clock_at` 이 시계의 마지막 판 때). 원본은 여기다 —
# 쓰는 쪽(`unattended_const`)이 이 값을 싣는다
SCHEDULE_FILE, DAY_FILE, CLOCK_AT = "daily-brief-schedule.json", "daily-brief-day.json", "clock_at"
# 손 명령(window.py · ticks.py · prefs.py)의 종료 값 — 틀린 인자는 argparse 가 2 로 나간다. 3 은 사람 없는 실행과 lane.md 가 「Edge 에 못 닿았다」로 읽는다
EXIT_OK, EXIT_FAIL, EXIT_NO_EDGE = 0, 1, 3
# 창이 남긴 칸의 꼴 — 누른 때(`at`)와 고르신 보고 시각(HH:MM). 창에 돌려 적는 말은 이 길이에서 자른다
AT = re.compile(r"^\S{1,40}$")
HHMM = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
SAID_MAX = 240
# 보고 시각끼리의 틈이 모자란 거절의 말 — 시계(`unattended/brief_words.room_words`)가 이 틀을 채운다. 앞의 둘은 그 까닭의 구절이다(보고 창에서
# 고르신 시각을 받은 말도 쓴다)
GAP_CLOSE, GAP_END = "{other} 보고와 {gap}분밖에 안 떨어져 있습니다", "그날이 끝나기까지 {gap}분뿐입니다"
ROOM_CLOSE = "{who} 보고는 " + GAP_CLOSE + " — 보고 시각끼리는 {room}분 넘게 띄어 주세요"
ROOM_END = "{who} 보고는 " + GAP_END + " — 보고 시각은 {latest} 전에 두어 주세요"
# 넣는 손(`ticks.py --presses`)이 거둔 수를 댄 끝 줄의 머리 — 시계 판(`unattended/window_link.py`)이 이 머리로 그 줄을 골라 판 끝에 싣는다
ROUND_HEAD = "보고 창의 「일정에 넣기」 — "
