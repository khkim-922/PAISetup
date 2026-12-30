"""다른 스킬이 이 스킬의 어느 코드 이름과 어느 글을 가져다 쓰나를 적어 둔 표다 — 맡기는 동작은 아무것도 정하지 않고, 이름을 지우거나 꼴을 바꾸기 전에 함께 고칠 스킬이 있나를 여기서 본다.

다른 스킬은 이 스킬의 코드에서 여기 적힌 이름만 싣고, 이 스킬의 글은 ``GUIDES`` 에 적힌 것만 가리킨다 — 파일을 통째로 실어 그 안의 다른
하나를 꺼내 쓰지 않는다. 이름을 더하거나 빼거나 꼴(받는 것 · 내는 것)을 바꾸면, 또는 안내 글을 옮기거나 그 절을 바꾸면 그것을 쓰는
스킬을 같은 판에 고친다. ``HANDED_OUT`` 의 자리는 이 폴더(``scripts/``)이고 ``GUIDES`` 의 자리는 스킬 뿌리다. 이 파일은 표만 든다 — 아무
코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.
"""

HANDED_OUT = {
    "launch_options.py": ("ALL", "CLAUDE_TOOLS", "Conditions", "MCP", "NONE", "Options", "SLASH_OFF", "Skills", "but", "git_rules", "only", "options", "picks"),
    "model_table.py": ("BadTable", "model_for"),   # 일일 보고의 사람 없는 실행은 싣지 않고 명령으로 부른다
    "runner_common.py": ("AGY_AGENTS", "ATTACH_LEAD", "BASE_URL_ENV", "CARD_SPILL_BYTES", "CLAUDE_MISSING", "CLAUDE_STREAM_ARGS", "CODEX_WEB_OFF", "CODEX_WEB_SEARCH_ENV", "COMFY_URL", "CREATE_NO_WINDOW",
                         "DEFAULT_TIMEOUT_SEC", "ERR_EXT", "GB", "HANDOFF_MARK", "Halt", "HARNESS_TREES", "LANE_COMPACT_TOKENS", "LANE_ENV", "LLAMA_COMPARE_URL", "LOCAL_DETACH", "LOCAL_HOME", "LOCAL_IDLE_FLAG", "LOCAL_IDLE_SEC", "LOCAL_PROFILE_FILE", "LOCAL_SETTINGS", "LOCAL_SETTINGS_SHAPE", "LOCAL_TOKEN", "LOCAL_URL",
                         "NOT_LAUNCHED",
                         "Refused", "SITE_ENV", "SITE_INSIDE", "STDERR_TAIL_CHARS", "UPDATE_CACHE", "UPDATE_CACHE_SEC",
                         "attached_text", "base_parser", "caller_lane", "card_memory", "card_spilled", "check_claude_model", "claude_conversation_path", "claude_env", "claude_failure", "claude_head", "claude_result",
                         "comfy_jobs", "config_dir", "counted", "ensure_local_server", "exit_table", "footer_help", "footer_line", "git_env",
                         "local_lane_hold", "local_port_taken", "local_settings", "local_start_lock", "local_update", "long_path", "loopback_proxy", "main", "mode_cell",
                         "notify_waiting", "npm_head", "pid_alive", "prompt_help", "read_jsonl", "remove", "resume_cell", "running_profile", "serve_settings", "shared_cells", "shared_field", "skills_asked", "skills_option", "tokens_text", "tools_asked", "tools_menu",
                         "trail", "utf8_stdout", "waiting_notice", "watch", "wrap_up", "write_answer", "yield_local_server"),
    "skill_kinds.py": ("DROP", "UNKNOWN", "chosen", "menu", "table", "told"),
}

GUIDES = (
    "models.conf",    # 맡기기 모델 표 — 자리 · 도구 · 무게마다의 모델
)
