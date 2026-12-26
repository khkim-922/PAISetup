"""일일 보고 스킬이 다른 스킬에 내주는 이름의 한 자리 — 이 스킬의 파일(이 폴더와 ``unattended/``) → 다른 스킬이 그 파일에서 실어 쓰는 이름.

다른 스킬은 이 스킬의 코드에서 여기 적힌 이름만 싣는다 — 파일을 통째로 실어 그 안의 다른 하나를 꺼내 쓰지 않는다. 이름을 더하거나 빼거나
꼴(받는 것 · 내는 것)을 바꾸면 그 이름을 싣는 스킬을 같은 판에 고친다. 이 스킬의 명령은 이름이 아니라 명령으로 내준다 — 그 꼴은 그 파일의
머리말이 든다. 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.

받는 쪽은 Teams 답하는 봇(company-teams 의 `bot_*`)이다 — 쓸 앱 · 회사 키를 읽는 법 · 사람 없는 실행에 여는 읽는 명령과 그것을 거르는 자를 봇이 제 몸으로
다시 들지 않고 여기 것을 쓴다.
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
    "task_base.py": ("LOGON_DELAY_MIN", "ask", "delete_command", "query_command", "register_command", "user_id", "windowless_python", "write_xml"),
    "unattended_const.py": ("BRIEF_DENY", "ECM_DENY_ALL", "HAND_SCRIPT", "HAND_SKILL", "HAND_TIMEOUT_S", "SCHEDULE_FILE"),
}
