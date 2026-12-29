"""일일 보고의 코드에서 다른 스킬(Teams 답하는 에이전트 · 사내 웹 보고)이 실어 쓰는 이름을 파일마다 적은 표로, 여기 적힌 이름이나 그 꼴을 바꾸면 그 스킬도 같은 판에 고쳐야 한다.

다른 스킬은 이 스킬의 코드에서 여기 적힌 이름만 싣는다 — 파일을 통째로 실어 그 안의 다른 하나를 꺼내 쓰지 않는다. 이름을 더하거나 빼거나
꼴(받는 것 · 내는 것)을 바꾸면 그 이름을 싣는 스킬을 같은 판에 고친다. 이 스킬의 명령은 이름이 아니라 명령으로 내준다 — 그 꼴은 그 파일의
머리말이 든다. 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.

받는 쪽은 Teams 답하는 에이전트(스킬 company-teams-agent)이다 — 쓸 앱 · 회사 키를 읽는 법 · 사람 없는 실행에 여는 읽는 명령과 그것을 거르는 자를 에이전트가 제 몸으로
다시 들지 않고 여기 것을 쓴다. 작업 스케줄러의 바탕(`task_base.py`)은 사내 웹 보고(atelier-report 의 `pc_reader.py`)도 쓴다.
"""

HANDED_OUT = {
    "app_choice.py": ("SITE_COMPANY", "Want", "scheduled", "site", "user_env", "wanted"),
    "app_sides.py": ("ASK", "CHOSEN", "COPILOT_PAYS", "NONE", "OTHER", "Settled", "Side", "api_name", "company_refusal", "copilot_account", "gateway", "note", "question", "said", "settle"),
    "asks.py": ("bring_forward", "claude_ready", "console", "folder_front", "link", "shed_marks", "token_free", "vscode_exe", "work_value"),
    "brief_const.py": ("APP_NAMES", "CLI_CLAUDE", "CLI_COPILOT", "FOR_TASKS"),
    "brief_schedule.py": ("cli_of", "load"),
    "clock.py": ("utc_now",),
    "detach.py": ("start_detached",),
    "secretary_base.py": ("home",),
    "state.py": ("ecm_from",),
    "store.py": ("Unreadable", "read_json"),
    "brief_hand.py": ("allowed", "rules"),
    "claude_launch.py": ("commands", "places", "run", "shown_head"),
    "clock_task.py": ("CLOCK_DEFINITION", "LOGON_TRIGGER"),
    "gateway_ask.py": ("SPENT",),
    "launch_base.py": ("Cli", "Line", "SESSION_REFUSED", "TIER_OFF", "pick_cli", "step_down", "tier_refused"),
    "menu_switches.py": ("apply_app",),
    "talk_line.py": ("BASE", "CEILING_S", "Job", "base_args", "choose", "resumed_args", "talk_env", "tries_of"),
    "task_base.py": ("DEFINITION", "LOGON_DELAY_MIN", "SCHTASKS", "ask", "delete_command", "is_enabled", "query_command", "read_definition", "register_command", "user_id", "windowless_python", "write_xml"),
    "unattended_const.py": ("BASE_URL_ENV", "BRIEF_DENY", "CUSTOM_HEADERS_ENV", "ECM_DENY_ALL", "HAND_SCRIPT", "HAND_SKILL", "HAND_TIMEOUT_S", "RUNNER_HEADER", "SCHEDULE_FILE"),
}
