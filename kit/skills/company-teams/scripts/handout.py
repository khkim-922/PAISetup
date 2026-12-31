"""채팅 손의 코드에서 다른 스킬(나의 Teams 에이전트 · 일정 · 회의실 · 회의록)이 실어 쓰는 이름을 파일마다 적은 표로, 여기 적힌 이름이나 그 꼴을 바꾸면 그 스킬도 같은 판에 고쳐야 한다.

다른 스킬은 이 스킬의 코드에서 여기 적힌 이름만 싣는다 — 파일을 통째로 실어 그 안의 다른 하나를 꺼내 쓰지 않는다. 이름을 더하거나 빼거나
꼴(받는 것 · 내는 것)을 바꾸면 그 이름을 싣는 스킬을 같은 판에 고친다. 이 스킬의 명령은 이름이 아니라 명령으로 내준다 — 그 꼴은
``company_teams.py --help`` 가 든다. 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이 파일을 싣지 않는다.

받는 쪽은 넷이다 — 스킬 company-teams-agent 는 캐시를 읽고, 방에 올리고, 등록한 에이전트의 이름으로 봇 서버에 묻고, 접은 Edge 로 웹 Teams 를
여는 손을 에이전트가 제 몸으로 다시 들지 않고 여기 것을 쓴다. 스킬 company-calendar 는 Teams 회의 창을 웹 Teams 에서 보내는 손(``teams_web`` 의
``send_meeting``)과 보낸 회의를 읽고 고치고 취소하는 손(``teams_link``), 사람의
화면에 창을 띄우는 손(``teams_open``)을 쓴다. 회의를 잡는 두 스킬(company-calendar · company-meeting-room)은 잡은 자리에서 자동 기록을 켜는 걸음(``teams_record``)을 함께 쓴다. 스킬 meeting-minutes 는
방의 통화(``teams_calls``)와 채팅(``teams_rooms`` 의 ``by_people``)을 읽어 에이전트와 같은 꼴의 글로 옮기고(``teams_posts`` 의 ``told``) 전사를 받는 손(``teams_transcript`` 의 ``fetch``)을 쓴다. 거꾸로 이 스킬은 받는 쪽의 코드를 싣지 않는다.
"""

HANDED_OUT = {
    "teams_body.py": ("body_of", "called_name"),
    "teams_bot.py": ("BOOK", "app_of", "attached", "blocked", "face_name", "gone", "inside", "open_own", "own_chat", "post", "registrant"),
    "teams_bot_key.py": ("drop", "lock", "unlock"),
    "teams_cache.py": ("Cache", "CacheError", "Message", "Room"),
    "teams_calls.py": ("KST", "LATE_S", "Call", "Person", "calls_in"),
    "teams_files.py": ("Up", "fetch"),
    "teams_folder.py": ("HELD", "load", "of_bot", "save", "unlocked"),
    "teams_link.py": ("Ahead", "ahead", "clock", "fix", "room_of", "why"),
    "teams_open.py": ("open_uri",),
    "teams_posts.py": ("BOXED", "PICTURED", "PREVIEW_CHARS", "REPLIES", "cut", "row", "told"),
    "teams_record.py": ("failed", "plan", "settle", "settled", "settled_at", "skip", "turn_on"),
    "teams_graph.py": ("CALLED", "Line", "Outcome", "check", "home", "login", "login_needed", "login_why", "never_asked", "room_path", "unasked"),
    "teams_rooms.py": ("NO_ROOM", "ONE_TO_ONE", "Refused", "SELF_CHAT", "by_people", "ids_in", "kind_of", "people_in", "room_key", "shown", "spoken_in",
                       "stamp", "title_names"),
    "teams_send.py": ("Sent", "by_hand", "cargo", "lifted", "message_of", "opened", "remember", "send"),
    "teams_shared.py": ("Shared", "first", "shared"),
    "teams_shelf.py": ("cache_dir", "shelf"),
    "teams_transcript.py": ("Got", "fetch", "keep", "missing"),
    "teams_vtt.py": ("Cue", "parse"),
    "teams_web.py": ("Auto", "meeting_of", "record_auto", "run", "send_meeting"),
    "teams_web_page.js": ("finish", "openRoom", "ready", "say", "session", "sleep", "until"),
}
