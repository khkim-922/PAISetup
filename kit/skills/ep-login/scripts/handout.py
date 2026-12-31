"""다른 스킬이 이 폴더에서 가져다 써도 되는 이름을 파일마다 적은 표다 — 여기 적힌 이름을 바꾸거나 빼면 메일 · 일정 · 결재 · 문서함을 비롯한 회사 스킬 거의 모두가 깨지니 함께 고친다.

다른 스킬은 이 폴더의 코드 · 값 파일에서 여기 적힌 이름만 싣고 읽는다 — 파일을 통째로 실어 그 안의 다른 하나를 꺼내 쓰지 않는다.
이름을 더하거나 빼거나 꼴(받는 것 · 내는 것)을 바꾸면 그 이름을 싣는 스킬을 같은 판에 고친다. 명령(입구 ``ep_login.js`` 와 그 껍데기
``login.sh`` · 받는 손 ``edge_session.js`` · 포트 창에 평소 로그인을 빌려 주는 손 ``port_window.js``)은 이름이 아니라 명령으로 내준다 — 부르는 꼴 · 종료 값 · 끝 줄은 그 파일의 머리말이 든다.
값 파일 ``places.json`` 의 열쇠는 그 파일을 곁에서 바로 읽는 스킬에 내주는 이름이다 — 파이썬 손은 ``ep_session`` 이 낸 이름으로 받는다.

``Person.label`` 은 ``ep_command.people_of`` · ``distinct`` 가 낸 사람에서 부르는 메서드다. ``Person`` 의 칸(사람 파일의 칸 그대로와
``where``), ``run_hand`` 가 내는 ``Ran`` 의 칸(``code`` · ``answer`` · ``said``), ``attach`` 가 내고 ``NoSession.got`` 이 드는 ``Attached`` 의 칸(``code`` ·
``file`` · ``said`` · ``usable`` · ``fell``), ``ordinary_fronts`` 가 내는 ``Fronts`` 의 칸(``browsers`` · ``windows`` · ``addressed`` · ``holding``), ``Redirected.location`` · ``Stop`` 의 ``code`` · ``kind`` 는 내준 이름이 내는 답의 꼴이라 그 칸이 약속이다 — 다른 스킬이 지어
넘기는 ``Start`` · ``Change`` · ``NotYet`` 의 칸도 같다. ``AppSession`` 은 물려받는 꼴이라 그 클래스 값 · 칸(``jar`` · ``user``) · 메서드와 앱 손이
짓는 ``enter`` · ``alive`` 의 꼴이 약속이다. 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.
"""

HANDED_OUT = {
    "ep_command.py": ("Again", "Change", "DATE_FORM", "DAY_HELP", "DAY_SECONDS", "EXIT_ARGS", "EXIT_CLASSIFIED", "EXIT_DEFAULT_APP", "EXIT_OK",
                      "EXIT_SESSION", "EXIT_STALE", "EXIT_TOOL", "EXIT_URL", "LINE_COMMENT", "MapHelp", "MARK_NEED", "MARK_NONE", "MARK_TAKES", "MARK_UNMEASURED", "NEXT_TOOL", "NotYet", "OUT_BYTES", "PEOPLE_FIELDS", "PEOPLE_FLAG",
                      "PEOPLE_FORMAT", "PEOPLE_HELP", "PEOPLE_KEYS", "SEOUL", "STALE", "STAMP_FORM", "STAMP_HELP", "Start", "Stop", "TABLE_KINDS", "WholeFlags", "WEEKDAYS", "WEEKEND",
                      "NOT_YET_HEAD", "add_command", "add_people_file", "add_table_args", "change_lines", "changes_head", "date_of", "day_of", "distinct", "doc_target", "exit_legend", "fingerprint", "finish", "fit_end",
                      "fit_groups", "fit_rows", "fit_text", "flag_dest", "gaps_of", "given", "guarded_session", "keep", "kept", "load", "map_head", "next_ep_login", "no_session", "not_yet_lines", "notes_key", "numbered_lines", "ep_session",
                      "people_mails", "people_of", "pick_start", "print_answer", "refuse_end", "refuse_foreign", "refuse_missing", "refuse_not_yet", "refuse_table_kind", "size",
                      "split_addresses", "stamp", "stamp_of", "start_usage", "table_file", "text_file", "text_lines", "today_word", "utf8_out", "weekday_help", "when_help",
                      "unique_columns", "word_answer", "write_doc", "refuse_shrinking", "Person.label"),
    "ep_session.py": ("AppError", "AppSession", "Pace", "DOMINO_SERVER", "ECM_MAIN_PAGE", "ECM_URL", "FORM_TYPE", "LinkWindow", "NoNode",
                      "NoSession", "NotOpened", "NotSeen", "OPENED_IN_ORDINARY", "OPENED_IN_SESSION", "ORDINARY_MISSING", "ORDINARY_STOOD", "OUT_BYTES", "PLAIN_UA", "Redirected", "Refusals", "SCREEN_ECM", "SCREEN_PORTAL", "SSO_FIELDS", "SSO_HANDOVER", "SSO_PAGES", "SessionExpired",
                      "ServerBusy", "SessionMissing", "TimedOut", "URI_COMPONENT_SAFE", "app_answer", "attach", "charset_of", "known_file", "last_fell", "load_jar", "open_for_person", "opener", "ordinary_fronts", "ordinary_login", "run_hand", "session_first", "session_path", "body_text", "slow", "squash", "sso_fields", "timed_out"),
    "data_root.py": ("data_home",),
    "ledger_core.py": ("ABOUT", "ASK_SECONDS", "BadLedger", "Busy", "COVERS_NOTE", "LIGHTER", "LONG_SECONDS", "MOST_SECONDS", "NAME", "Period", "QUOTED", "Writer", "asked_period", "big_fetch", "columns", "coverage", "held_back", "hold", "named", "partial", "query", "quoted", "read_only", "records", "spoken_seconds", "too_long", "UNIT_SECONDS"),
    "edge_cdp.js": ("edgeLine", "framesOf", "sleep", "waitFor"),
    "edge_process.js": ("findEdge", "startEdge", "version", "waitPort"),
    "places.json": ("edge_port", "session_file"),
}
