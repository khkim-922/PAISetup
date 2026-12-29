"""사람 없는 보고와 맡긴 일이 쓰는 값을 모아 둔다 — 기본 보고 시각, 사내 세션을 몇 분까지 기다리나, 보고 시각끼리 띄울 틈, 멈춘 보고로 보는 시간, 메일 · 스캔 · 로그인의 시한, 보고에 여는 명령과 막는 명령, Copilot 모델의 단계와 파일 이름이
여기 있다. 다른 자리가 원본인 값(회사 메일 손의 사실 `hand_facts` · 창과 함께 쓰는 값 `brief_const`)은 거기서 싣는다."""

from __future__ import annotations

import pathlib

from brief_const import (APP_BY, APP_NAMES, APPR_HOLD_MIN, CLI_CLAUDE, CLI_COPILOT, CLOCK_AT, CLOCK_ENTRY, COPILOT_DROP_ENV, COPILOT_NAMES,  # noqa: F401
                         CUT_SCREENS, DAY_FILE, FOR_MEETING, FOR_REPORT, FOR_REVIEW, FOR_TASKS, GIVE_BACK_TIMEOUT_S, HANDED_ENTRY, LEND_CALL_S, LOGIN_TIMEOUT_S,
                         SCHEDULE_FILE)
from hand_facts import (HAND_EXIT_OK, HAND_EXIT_SESSION, HAND_EXIT_STALE, HAND_SCRIPT, HAND_SKILL, HAND_TIMEOUT_S, NEXT_LOGIN,  # noqa: F401
                        SESSION_LIVE, SESSION_LOST, SESSION_SKILL)
from secretary_base import skills_root
from proc_base import SCAN_RUN_BUDGET_S as SCAN_WAIT_S  # noqa: F401 — 청한 스캔이 앞 판의 잠금을 기다리는 시한은 스캔 한 판의 상한이다

HERE = pathlib.Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
SKILLS_ROOT = skills_root(pathlib.Path(__file__).resolve())   # 형제 스킬이 나란히 선 뿌리
EXIT_OK, EXIT_STOPPED = 0, 1                  # 시계 명령의 종료 값 — 됐다 · 못 했다(까닭은 끝 줄)

# ── 사용자 폴더의 파일 — 이름과 뜻의 원본이다 ──────────────────────────────────────
CLOCK_LOCK_FILE = "daily-brief-clock.lock"
CLOCK_XML_FILE = "daily-brief-clock.xml"      # 작업 스케줄러에 건 시계 정의의 사본
LAUNCH_FILE = "daily-brief-launch.json"       # 띄운 보고 하나 — 끝났나는 `brief_reports.run_end` 가 가른다
LAUNCH_SETTINGS_FILE = "daily-brief-launch-settings.json"   # 띄울 때마다 짓는 권한(열린 · 막은 명령)
LAUNCH_PROMPT_FILE = "daily-brief-launch-prompt.txt"        # 부탁 글 — 표준 입력으로 준다(명령줄에 한글 · 따옴표를 안 싣는다)
LAUNCH_LOG_FILE = "daily-brief-launch.log"                  # 마지막으로 띄운 보고의 출력
LOGIN_LOG_FILE = "daily-brief-login.log"                    # 그날 부른 로그인 입구의 말 전부 — 날이 바뀌면 새로 쓴다
LOAN_FILE = "daily-brief-loan.json"                         # 단추가 잠깐 다시 세운 로그인 한 장 — `loan.py` 만 쓴다
LOAN_LOCK_FILE = "daily-brief-loan.lock"                    # 빌리고 돌려주는 손 하나 — 시계 · 창 곁의 손 · 지킴이가 함께 불러도 입구를 한 번 부른다
GIVE_BACK_TASK_XML = "daily-brief-give-back.xml"            # 돌려줄 때에 한 번 깨는 작업의 정의
AWAY_SENDING_FILE = "daily-brief-away-sending.json"         # 중계를 부르기 전에 굳히는 「보내는 중」 표지
AWAY_TEMP_PREFIX = "daily-brief-away-me-"                   # 주소록 손이 「나」를 쓰는 임시 폴더의 머리
HANDED_DIR = "daily-brief-handed"             # 맡긴 판의 폴더 — 판마다 하나
HAND_GATE_DIR = "daily-brief-hand"            # 입구의 이름표를 두는 폴더 — PATH 맨 앞에 선다. 권한 파일은 이 폴더의 부모에서 읽는다: 모델이 바꿀
                                              # 환경값을 거치지 않게
HAND_POLICY_FILE = "daily-brief-hand-policy.json"           # 맡긴 판의 입구가 읽는 권한

# ── 검사가 바깥에 안 닿게 할 때만 주는 환경값 ────────────────────────────────────────────────────────
BRIEF_UNTIL_ENV = "MAILBOX_SCAN_BRIEF_UNTIL"  # 기다림의 끝(서울 시각 하나) — 하루 어느 때에 돌아도 같은 판을 잰다
LOGIN_ENTRANCE_ENV = "EP_LOGIN_ENTRANCE"      # 로그인 입구의 대역
WAKE_OFF_ENV = "DAILY_BRIEF_NO_WAKE"          # 돌려줄 때 깨는 작업을 안 건다
WATCH_OFF_ENV = "DAILY_BRIEF_NO_WATCH"        # 띄운 보고의 지킴이를 안 띄운다

# ── 정한 시각의 보고 ────────────────────────────────────────────────────────────────────────────
BRIEF_FORMAT = 2                         # 시각표 파일의 꼴 번호
BRIEF_AT_DEFAULT = "07:30"  # 시각을 안 고르셨을 때의 보고 시각
BRIEF_WAIT_MIN = 270                     # 시각 하나가 사내 세션을 기다리는 상한(분) — 07:30 이 12:00 까지다: 아침 보고가 오후에 안 서고 사내 인증을 온종일
                                         # 안 두드린다
BRIEF_ROOM_MIN = 30                      # 보고 시각마다 있어야 할 틈(분) — 짧으면 로그인하고 메일함을 읽는 사이에 다음 칸이 열려 그 보고가 조용히 안 선다
BRIEF_TRY_GAP_MIN = 5                    # 사내 세션을 다시 묻는 사이(분) — 판이 잇달아 깨도 SSO 를 촘촘히 안 두드린다
BRIEF_LOCK_STALE_S = 60 * 60             # 띄운 보고가 이보다 오래 안 끝나면 멈춘 것으로 본다
SESSION_ERROR = "error"                  # 사내 세션을 살펴본 손이 답을 못 냈다
WINDOW_SCRIPT = SKILL_DIR / "scripts" / "window.py"
TICKS_SCRIPT = SKILL_DIR / "scripts" / "ticks.py"
EDGE_PROBE_S = 0.5                       # 로그인 Edge 의 포트가 받나 보는 시한
BRIEF_PICKS_SHARE_S = 20                 # 창에서 고르신 것을 받는 데 잡는 몫 — 명령 하나가 멎으면 판의 시한 끝의 여유가 받고 나머지는 다음 판에 둔다
BRIEF_PRESSES_WITHIN_S = 360             # 「일정에 넣기」 누름을 거두는 데 쓰는 시간 — 이 안에 못 끝낼 넣기는 다음 판에 둔다
BRIEF_PRESSES_TIMEOUT_S = BRIEF_PRESSES_WITHIN_S + 60   # 「일정에 넣기」 누름을 거두는 손을 끊는 시한(초) — 넣기 도중에 끊으면 들었는지 모른다

# 스스로 로그인 · 돌려주기 — 언제 부르고 언제 안 부르나는 references/DESIGN-unattended.md 「정한 시각의 보고」 · 「사람의 로그인을 돌려준다」
LOGIN_ENTRANCE = ("scripts", "ep_login.js")
LOGIN_ARGS = ("domino", "--unattended")   # 메일 · 일정의 세션만 · 사람이 쳐야 하는 자리에서는 입구가 기다리지 않고 진다
LOGIN_NODE = "node"
SESSION_PORT_KEY = "edgePort"             # 세션 파일의 포트 칸 — ep-login 의 session_file.js PORT_KEY 의 거울(함께 고친다). 없으면 평소 Edge 로 선 세션
LOGIN_SAID_CHARS = 200                    # status 가 옮겨 보이는 입구의 끝말 글자 수
GIVE_BACK_ARGS = ("--give-back", "--unattended")
WAKE_SLACK_S = 30                         # 돌려줄 때보다 이만큼 늦게 깨운다 — 작업 스케줄러가 몇 초 일찍 깨도 그 판이 이르다고 안 넘긴다

# 이메일 보고 — 보내는 것은 판의 코드다: 띄운 모델에는 보내는 명령이 없다
AWAY_SENDER = "away_sender.py"
AWAY_SHEET_TIMEOUT_S = 60                # 보고 글 한 장을 메일 한 장으로 짓는 시한
AWAY_SEND_TIMEOUT_S = 300                # 이메일 보고 한 통을 보내는 시한(초) — 중계의 걸음마다 메일 손의 응답 시한(mailer.py 60초)을 쓴다
AWAY_LATEST_S = 7 * 60                   # 판이 시작한 뒤 이만큼 지나면 메일 한 통 · 주소록 한 번을 새로 시작하지 않는다
AWAY_SENT, AWAY_RETRY, AWAY_UNSURE = "sent", "retry", "unsure"   # 칸의 메일 기록(`slots.<시각>.mail.state`)
SEND_EXIT_SENT, SEND_EXIT_ARGS, SEND_EXIT_BEFORE, SEND_EXIT_UNSURE = 0, 2, 4, 5   # 보냈다 · 인자가 틀렸다 · 넘기기 전에 졌다 · 넘기는 도중이나 뒤에 졌다

# ── 형제 스킬 — 명령으로만 부른다(코드를 싣지 않는다: 그 스킬이 바뀌어도 이 손이 안 깨진다) ───────────────────────────
SCAN_SKILL, SCAN_SCRIPT, SCAN_READER = "mailbox-scan", ("scripts", "scan.py"), ("scripts", "reader.py")
SCAN_STATUS_FORMATS = (1,)               # 읽을 줄 아는 `status --json` 의 꼴 번호(원본은 그 스킬 `scan_const.STATUS_FORMAT`)
SCAN_CALL_TIMEOUT_S = 2400               # 청한 스캔의 시한 — 기다림 + 가장 긴 한 판(그 스킬의 `LOCK_STALE_S`)보다 길다
SCAN_STATUS_TIMEOUT_S = 60  # 스캔의 지금 상태를 묻는 시한(초)
HAND_EXIT_ARGS = 2                       # 회사 메일 손의 종료 값 — 인자가 틀렸다: 아무것도 안 바꿨다
WORK_SKILL, WORK_WRITER = "mailbox-work", ("scripts", "work.py")   # 업무 파악과 그 업무 파일을 쓰는 손
LANE_FILE = "lane.md"                    # 두 스킬의 걸음 글 — 사람 없는 보고는 맡길 곳이 없어 그 글대로 한다
DIRECTORY_SKILL, DIRECTORY_SCRIPT, IDENTITY_SCRIPT = "company-directory", ("scripts", "directory.py"), ("scripts", "identity.py")
DIRECTORY_ME = ("find", "--me")          # 본인 — 이 세션의 메일함을 쓰는 사람
DIRECTORY_PEOPLE = "people.json"         # 그 손이 `--out` 폴더에 쓰는 사람 파일(원본은 그 손의 PEOPLE_JSON)
DIRECTORY_TIMEOUT_S = HAND_TIMEOUT_S     # 그 손도 세션을 받아 메일 서버에 묻는다
CALENDAR_SKILL, CALENDAR_SCRIPT = "company-calendar", ("scripts", "company_calendar.py")
APPROVAL_SKILL, APPROVAL_SCRIPT = "company-approval", ("scripts", "approval.py")
MEETING_SKILL, MEETING_SCRIPT = "company-meeting-room", ("scripts", "meeting_room.py")
REGULATION_SKILL, REGULATION_SCRIPT = "company-regulation", ("scripts", "regulation.py")   # 맡긴 일에만 연다 — 보고가 볼 규정은 `rules` 가 미리 챙긴다
ECM_SKILL, ECM_SCRIPT = "company-ecm", ("scripts", "company_ecm.py")
DRM_SKILL, DRM_SCRIPT = "drm-office-read", ("scripts", "read-drm.ps1")
DRM_VALUES = ("scripts", "handler.json")   # 그 스킬이 내준 값 파일 — 열쇠 `call` 이 그 손을 부르는 머리다

# ── 띄울 앱 — 어느 갈래인가는 `launch_base.pick_cli` 가 고른다 ─────────────────────────────────────────────
CLAUDE_NAMES = ("claude.exe", "claude")   # 네이티브 판이 먼저, 없으면 npm 판의 claude.cmd(PATHEXT 가 붙인다)
CLI_NAMES = {CLI_CLAUDE: CLAUDE_NAMES, CLI_COPILOT: COPILOT_NAMES}
# 실행마다의 무게 — 정한 시각의 보고 · 맡기신 일 · 올라온 보고의 검토 · 회의 한 장. 무게마다의 모델은 맡기기 모델 표(agent-envelope 의 `models.conf`)가 든다
WEIGHTS = {FOR_REPORT: "errand", FOR_TASKS: "errand", FOR_REVIEW: "deep", FOR_MEETING: "deep"}
FUSION_TIERS = ("max", "high", "standard")      # Copilot 의 모델 자리에 서는 Copilot Fusion 의 단계 — 거절되면 한 단계씩 내려간다
REPORT_TIER = "high"      # Copilot 으로 짓는 보고만 표의 심부름 단계보다 높다 — 밖을 안 바꿔, 높은 단계가 초안을 버리고 다시 지어도 남는 일이 없다
CLAUDE_TOOLS = "Bash,Read,Glob,Grep"      # 쓰기 도구를 안 준다 — 업무 파일은 그 손으로만 쓴다: 파일 도구로 쓰면 그 손의 절 지킴을 건너뛴다
COPILOT_QUIET = ("--no-ask-user", "--no-custom-instructions", "--disable-builtin-mcps")
COPILOT_TOOLS = ("view", "glob", "rg", "powershell", "read_powershell", "write_powershell", "stop_powershell", "list_powershell",
                 "bash", "read_bash", "write_bash", "stop_bash", "list_bash")
COPILOT_EDIT_TOOLS = ("apply_patch", "create", "edit", "str_replace_editor")   # 맡긴 일에만 더한다 — 쓰기는 그 판의 파일 자리 안만이다
# Copilot 의 셸 규칙은 명령 이름 단위라 「이 스크립트 · 이 인자만」을 못 건다 — 입구 한 이름만 열고, 입구가 받은 명령을 권한 파일에 댄다
HAND_GATE, HAND_GATE_SCRIPT = "brief-hand", "brief_hand.py"
COPILOT_GATE_RULE = f"shell({HAND_GATE}:*)"
NESTED_ENV = ("CLAUDECODE",)              # 띄울 때 걷는 변수 — 있으면 claude 가 겹친 세션이라며 안 뜬다
# 요청이 루프백 프록시를 지날 때만 싣는 머리 — 프록시가 사람의 대화와 갈라 답하고 끝난 보고를 더 안 데운다. 머리 이름은 프록시(posco/pgpt-proxy/
# opus5_proxy.py)의 `RUNNER_HEADER` 와 같아야 한다(손으로 따라간다). 값은 안 가린다
CUSTOM_HEADERS_ENV, BASE_URL_ENV = "ANTHROPIC_CUSTOM_HEADERS", "ANTHROPIC_BASE_URL"
# 설치기가 사용자 환경값에 심는 회사 연결 — 띄울 때 레지스트리에서 다시 읽는다. 설치 전에 뜬 손(Teams 에이전트 따위)은 옛 환경을 들고 있어 키 없이 띄운다
GATEWAY_ENV = (BASE_URL_ENV, "ANTHROPIC_AUTH_TOKEN")
RUNNER_HEADER, RUNNER_HEADER_VALUE = "x-agent-runner", "daily-brief"
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")

# ── 띄운 보고에 여는 읽기 — 권한 규칙의 꼴이다: 끝의 「 *」는 그 뒤에 무엇이 와도 된다. 이은 명령(「;」 · 「&&」 · 「|」)은 따로 대어 막힌다 ────
MAIL_READS = ("session *", "folders *", "rules *", "list *", "read *", "read-many *", "summary *", "search *")
MAIL_ATTACHMENT = "*mail.py* attachment *"      # 모델에게는 어느 판에서나 막는다 — 보낸 주소를 가려 본 손(`ahead` · `material`)만 첨부를 받는다
DIRECTORY_READS = ("find *",)
IDENTITY_READS = ("lookup *",)                  # 로그인 손을 안 띄운다(그 손 머리말) — show · pull 은 대화의 문이다
APPROVAL_READS = ("box *", "read *", "leaves *")
CALENDAR_READS = ("show *", "calendars *", "event *", "preview *")   # preview 는 카드의 값과 열쇠만 낸다 — 넣기는 사람이 누른 뒤 창 곁의 손이 한다
ECM_READS = ("read *", "search *")
MEETING_READS = ("mine *", "free *", "rooms *")

# ── 막는 명령 — 사용자 설정의 allow 가 함께 실려도 막는다(deny 가 앞선다): 바꾸는 · 내보내는 · 파일을 쓰는 · 사람의 화면에 창을 띄우는 명령,
# Teams 와 그 에이전트(채팅은 사람이 시킬 때만 읽는다), EP 로그인, 밖으로 나가거나 무엇이든 돌리는 프로그램, MCP ─────────────────────────────
# 문서함 손에서 `read` · `search` 밖의 바꾸는 것 — 원본은 그 손 ecm.py 의 FINGERS · PASSES 이고, 다 막히나는 check_clock.py 「띄운 것」이 거기서 뽑아 견준다
ECM_BLOCKED = ("mail-attach", "open", "edit", "change", "preview-checkin", "checkin", "cancel-edit", "preview-register", "register",
               "preview-access", "apply-access", "preview-props", "apply-props")
ECM_DENY_ALL = "Bash(*company_ecm.py*)"         # 문서함 읽기를 꺼 두셨을 때 더한다
# ⚠ 열린 읽기의 깃발이 파일을 쓰면(`read --images` · `find --out`) 열린 꼴에 맞으므로 따로 막는다. 읽는 손의 `-Plain` 은 클립보드를 거쳐 사람이 복사해 둔
#   것을 지운다
# ⚠ 일정 손의 바꾸는 명령은 스크립트 이름 바로 뒤로만 막는다 — 열린 `preview` 는 메일의 제목 · 곳을 인자로 받아, 글자만 보면 「credit · address」가 든
#   미리 보기가 막혀 그 약속의 카드가 말없이 안 선다
# ⚠ PowerShell 은 통째로 막지 않는다 — 막는 줄이 앞서 열린 감긴 문서 읽기(read-drm.ps1)까지 막힌다. 아무 글이나 돌리는 꼴만 막는다
BRIEF_DENY = ("Bash(*mail.py* draft *)", "Bash(*mail.py*send-draft*)", "Bash(*mail.py* to-me *)", "Bash(*mail.py*apply-*)",
              "Bash(*mail.py*preview-*)", f"Bash({MAIL_ATTACHMENT})", "Bash(*mail.py*--images*)",
              "Bash(*directory.py*--out*)",
              *(f"Bash(*company_calendar.py{q} {c}*)" for c in ("add", "delete", "edit", "remember", "teams-meeting") for q in ('"', "")),
              "Bash(*meeting_room.py*book*)", "Bash(*meeting_room.py*change*)", "Bash(*meeting_room.py*cancel*)",
              "Bash(*meeting_room.py*preview*)", "Bash(*meeting_room.py*pref*)",
              *(f"Bash(*approval.py{q} {c}*)" for c in ("open", "save", "discard", "preview", "form", "forms") for q in ('"', "")),
              *(f"Bash(*identity.py{q} {c}*)" for c in ("show", "pull") for q in ('"', "")),
              *(f"Bash(*company_ecm.py{q} {c}*)" for c in ECM_BLOCKED for q in ('"', "")),
              "Bash(*company_ecm.py*--ai-ok*)", "Bash(*company_ecm.py*--allow-picker*)",
              "Bash(*company-ecm/scripts/ecm*)", "Bash(*company-ecm/scripts/*.ps1*)", "Bash(*company-ecm/scripts/default_app*)",
              "Bash(*read-drm.ps1*-OutDir*)", "Bash(*read-drm.ps1*-Plain*)", "Bash(*drm-office-read/scripts/change_doc.ps1*)",
              "Bash(*ep-login/scripts*)", "Bash(*edge_session.js*)", "Bash(*ep_login.js*)",
              "Bash(*company-teams/scripts*)", "Bash(*company-teams-agent/scripts*)", "Bash(*company_teams.py*)", "Bash(*teams_cache*)", "Bash(*teams_ai.py*)",
              "Bash(gh *)", "Bash(git *)", "Bash(curl *)", "Bash(wget *)", "Bash(node *)", "Bash(npx *)",
              "Bash(powershell*-c *)", "Bash(powershell*-Command*)", "Bash(powershell*-EncodedCommand*)", "Bash(powershell*-enc *)",
              "Bash(powershell*-ec *)", "Bash(pwsh*)", "Bash(cmd*)", "Bash(claude*)", "Bash(schtasks*)", "mcp__*")

# 작업 스케줄러가 시계 판 하나를 끊는 시한(분) — 판의 가장 긴 길을 다 더하고 5분을 얹는다: 제 일을 맺기 전에 안 끊긴다
CLOCK_TIME_LIMIT_MIN = -(-(AWAY_LATEST_S + AWAY_SHEET_TIMEOUT_S + AWAY_SEND_TIMEOUT_S + LOGIN_TIMEOUT_S + BRIEF_PICKS_SHARE_S  # 작업 스케줄러가 시계 판 하나를 끊는 시한(분)
                           + SCAN_STATUS_TIMEOUT_S * 2 + SCAN_CALL_TIMEOUT_S + BRIEF_PRESSES_TIMEOUT_S
                           + LEND_CALL_S + GIVE_BACK_TIMEOUT_S * 2) // 60) + 5
