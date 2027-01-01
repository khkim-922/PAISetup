"""일일 보고의 코드에서 다른 스킬(회의 한 장 · 회의록 · 보고 검토 · Teams 답하는 에이전트 · 사내 웹 보고 · 회사 일)이 실어 쓰는 이름을 파일마다 적은 표로, 여기 적힌 이름이나 그 꼴을 바꾸면 그 스킬도 같은 판에 고쳐야 한다.

다른 스킬은 이 스킬의 코드에서 여기 적힌 이름만 싣는다 — 파일을 통째로 실어 그 안의 다른 하나를 꺼내 쓰지 않는다. 이름을 더하거나 빼거나
꼴(받는 것 · 내는 것)을 바꾸면 그 이름을 싣는 스킬을 같은 판에 고친다. 이 스킬의 명령은 이름이 아니라 명령으로 내준다 — 그 꼴은 그 파일의
머리말이 든다. 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.

받는 쪽과 그쪽에 내주는 일
    company-work          처음 셋팅의 대화를 VS Code · Copilot 앱에 열기(`asks.py`)
    company-teams-agent   쓸 앱 · 회사 키를 읽는 법 · 파견에 연 명령인지 가르는 자 · 오늘의 내 일정
    meeting-brief         메일함 스캔을 지금 한 판 청하기(`scan_door.py`) · 메일 읽기 · 첨부를 글까지 열기(`letter_files.py`) · 문서함에서 찾기 · 일정과 사람 · 오래 걸리는 명령 기다리기(`waited.py`) · 글 속의 수와 식(`doubts.py`)
    meeting-brief · report-review   글을 여는 한 장으로 바꾸고 · 두고 · 띄우기(`paper_text.py` · `show_page.py`)와 그 자리와 이름
    meeting-minutes       명령의 끝내기(`cli.py`) · 오래 걸리는 명령 기다리기(`waited.py`) · 내 메일과 사람 · 띄우기(`show_page.py`)와 두는 자리
    report-review         올라온 보고 하나의 자료 묶기 — 이름이 아니라 명령(`unattended/material.py keep`)으로 쓴다
    atelier-report        작업 스케줄러의 바탕(`task_base.py`)
"""

HANDED_OUT = {
    "app_choice.py": ("Want", "scheduled", "site", "user_env"),
    "app_sides.py": ("ASK", "CHOSEN", "COPILOT_PAYS", "NONE", "OTHER", "Settled", "Side", "api_name", "copilot_account", "copilot_config", "note", "question", "said", "settle", "sides"),
    "asks.py": ("claude_ready", "console", "copilot_app", "has_extension", "link", "open_url", "shed_marks", "token_free", "vscode_exe", "work_folder", "work_value"),
    "brief_const.py": ("APP_NAMES", "CLI_CLAUDE", "CLI_COPILOT", "COPILOT_APP", "FOR_TASKS", "MADE_DIR", "MEETING_TAIL", "PAPER_TAIL"),
    "brief_schedule.py": ("cli_of", "load"),
    "clock.py": ("seoul_now", "utc_now"),
    "detach.py": ("start_detached",),
    "secretary_base.py": ("home",),
    "store.py": ("Unreadable", "read_json", "replace", "write_json"),
    "brief_hand.py": ("allowed",),
    "clock_task.py": ("CLOCK_DEFINITION", "LOGON_TRIGGER"),
    "gateway_ask.py": ("SPENT",),
    "launch_base.py": ("Cli", "Line", "SESSION_REFUSED", "TIER_OFF", "pick_cli", "step_down"),
    "menu_switches.py": ("apply_app",),
    "proc_base.py": ("quiet",),
    "talk_line.py": ("BASE", "CEILING_S", "Job", "base_args", "choose", "resumed_args", "talk_env", "tries_of"),
    "task_base.py": ("DEFINITION", "LOGON_DELAY_MIN", "SCHTASKS", "ask", "delete_command", "is_enabled", "query_command", "read_definition", "register_command", "user_id", "windowless_python", "write_xml"),
    "unattended_const.py": ("BASE_URL_ENV", "CUSTOM_HEADERS_ENV", "RUNNER_HEADER"),
    "cli.py": ("Once", "Stop", "say"),
    "company.py": ("Letter", "SCAN_READER", "addresses", "answered", "identities", "letter_of", "mail_answer", "me", "my_events", "shelf_found", "shelf_link", "title_of"),
    "doubts.py": ("MADE_UP", "NUMBER", "SCALES", "SCALE_WORDS", "found", "lines_of", "meet", "number", "numbers_in", "reckoned"),
    "letter_files.py": ("File", "for_reader", "opened", "refused", "taken", "text_of"),
    "mail_lines.py": ("Row", "bare", "rows_of"),
    "paper_text.py": ("BOLD", "Group", "HEAD", "NAMED", "POINT", "ROW", "block", "fold", "framed", "groups", "kind_of", "row", "sourced", "table", "words"),
    "render_base.py": ("mail_url",),
    "scan_door.py": ("HAND", "run_within"),
    "senders.py": ("address_of", "name_of"),
    "show_page.py": ("FORMS", "keep", "show"),
    "waited.py": ("NOW", "held", "mark", "waited"),
}
