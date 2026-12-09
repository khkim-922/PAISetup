"""기록 손의 이름 붙은 값 — 기록 파일 이름 · 종류 · 자리 · 결과 · 종료 값 · 회사 메일 손의 종료 값 · 셈과 말이 주고받는 상태의 이름 · 멈춘 까닭의 이름과 그것을 드는 예외 둘. 곁의 사실 파일(`secretary_base` · `hand_facts` · `mail_facts`)만 싣는다."""

from __future__ import annotations

# 기록 파일 넷 — 기록 · 잡아 둔 바꿈의 이름은 메일함 스캔도 「비서가 한 일」을 가르려고 읽어 곁의 `secretary_base`(원본)가 든다
from secretary_base import TIDY_HELD_FILE as HELD_FILE, TIDY_LOG_FILE as LOG_FILE  # noqa: E402,F401
SHOWN_FILE = "mailbox-tidy-shown.json"
PLANS_FILE = "mailbox-tidy-plans.jsonl"
STAMP_MINUTE = 16                        # 적은 때(초까지의 ISO)의 앞 열여섯 자 — 사람에게 분까지 보인다
STAMP_T, STAMP_SPACE = "T", " "          # ISO 의 날 · 시각 가름 — 보일 때는 빈칸으로
FIRST_PIECE = 1                          # 이 번호의 조각을 적으면 새 안이다 — 앞서 적은 조각을 걷는다
PLANS_MOST = 5                           # plans 가 기본으로 보일 안의 수 — 안 바꾼 조각이 남은 안만 센다
LOG_MOST = 20                            # log 가 기본으로 보일 기록의 수

EXIT_OK, EXIT_FAILED = 0, 1                 # 틀린 인자는 argparse 가 2 로 나간다

# 이 스킬의 명령 — 스크립트 이름 · 하위 명령 아홉 · 되돌리는 기록 번호의 인자. 입구(`journal.py` 의 `parser` · `main`)와 다음 걸음의
# 명령 줄(`hand_line.py`)이 이 이름을 함께 쓴다
JOURNAL_SCRIPT = "journal.py"
CMD_SHOW, CMD_SHOWN, CMD_PLANS, CMD_HOLD, CMD_DONE = "show", "shown", "plans", "hold", "done"
CMD_DROP, CMD_LOG, CMD_MAILS, CMD_UNDO = "drop", "log", "mails", "undo"
UNDOES_FLAG = "--undoes"

# 종류 · 결과 — 메일함 스캔도 「비서가 한 일」을 가르려고 읽어 곁의 `secretary_base`(원본)가 든다
from secretary_base import (TIDY_DONE as DONE, TIDY_FOLDER_CREATE as FOLDER_CREATE, TIDY_FOLDER_DELETE as FOLDER_DELETE,  # noqa: E402,F401
                            TIDY_MOVE as MOVE, TIDY_RESTORE as RESTORE, TIDY_RULE_ADD as RULE_ADD, TIDY_RULE_DELETE as RULE_DELETE,
                            TIDY_RULE_EDIT as RULE_EDIT, TIDY_TRASH as TRASH)
KINDS = (MOVE, TRASH, RESTORE, FOLDER_CREATE, FOLDER_DELETE, RULE_ADD, RULE_EDIT, RULE_DELETE)
MAIL_KINDS = (MOVE, TRASH, RESTORE)
FOLDER_KINDS = (FOLDER_CREATE, FOLDER_DELETE)
UNKNOWN = "unknown"
HELD_KEY = "held"                        # 기록 보기에 덧붙인 잡아 둔 바꿈의 표지 — 파일에는 안 적힌다

# 자리 — 메일이 선 곳(회사 메일 손의 답이 대는 낱말 — 곁의 `mail_facts` 가 든다)과 사람에게 그 자리를 말하는 낱말
from mail_facts import PLACE_DRAFTS as DRAFTS, PLACE_FOLDER as FOLDER, PLACE_INBOX as INBOX, PLACE_SENT as SENT  # noqa: E402,F401
PLACE_NAMES = {INBOX: "받은편지함", SENT: "보낸편지함", DRAFTS: "임시보관함"}

# 회사 메일 손 — 자리 · 실행의 답이 대는 종료 값(됐다 · 판이 바뀌어 안 바꿨다). 메일함 스캔 · 일일 보고와
# 같은 사실이라 곁의 `hand_facts`(원본)가 든다
from hand_facts import HAND_EXIT_OK, HAND_EXIT_STALE, HAND_SCRIPT, HAND_SKILL  # noqa: E402,F401


# ── 거절 · 어긋남의 까닭 — 읽는 쪽(`hand_answer.py` · `journal_view.py`)이 이름과 값으로 올리고 말(`journal_words.py`)이 그 이름의 문장을 고른다 ──
# 미리 보기 · 받은 인자를 못 받는 까닭(`Refused`)
WHY_IS_ANSWER, WHY_IS_KIND, WHY_IS_KEY, WHY_IS_TARGET_MISSING, WHY_IS_PIECE_NEXT = "answer", "kind", "key", "target-missing", "piece-next"
# 실행의 답이 잡아 둔 바꿈과 다른 까닭(`Mismatch`)
WHY_IS_APPLIED_KEY = "applied-key"


class Why(Exception):
    """까닭의 이름(`reason` — 위 WHY_IS_*)과 그 값(`values`)을 드는 멈춤 — 문장은 들지 않는다."""

    def __init__(self, reason: str, **values: object) -> None:
        super().__init__(reason)
        self.reason = reason
        self.values = values


class Refused(Why):
    """미리 보기의 꼴이나 받은 인자가 이 손이 아는 꼴이 아니다 — 잡지도 적지도 않는다."""


class Mismatch(Why):
    """실행의 답이 잡아 둔 바꿈과 다르다 — 적지 않고 잡아 둔 것을 그대로 둔다."""


# ── 셈(`journal_view.py`)이 내고 말(`journal_words.py`)이 받는 상태의 이름 ──
# 잡아 둔 바꿈이 새 미리 보기 앞에 선 꼴 — 없다 · 실행 안 된 같은 미리 보기 · 실행했는지 모른다
PRIOR_NONE, PRIOR_TWIN, PRIOR_UNKNOWN = "none", "twin", "unknown"
# 보인 조각과 다시 받은 미리 보기가 다른 점
DIFF_IS_KIND, DIFF_IS_TARGET, DIFF_IS_ADDED, DIFF_IS_GONE = "kind", "target", "added", "gone"
DIFF_IS_MOVED, DIFF_IS_PATH, DIFF_IS_RULE = "moved", "path", "rule"
# 되돌리는 차례의 걸음
STEP_IS_MOVE_BACK, STEP_IS_NO_HAND, STEP_IS_RESTORE, STEP_IS_AFTER_RESTORE = "move-back", "no-hand", "restore", "after-restore"
STEP_IS_RESTORE_UNKNOWN, STEP_IS_RETRASH = "restore-unknown", "retrash"
STEP_IS_FOLDER_DROP, STEP_IS_FOLDER_MAKE = "folder-drop", "folder-make"
STEP_IS_RULE_DROP, STEP_IS_RULE_DROP_NOKEY, STEP_IS_RULE_BACK, STEP_IS_RULE_BACK_NOKEY = "rule-drop", "rule-drop-nokey", "rule-back", "rule-back-nokey"
STEP_IS_RULE_READD = "rule-readd"
# 되돌림 사슬의 고리 — 되돌림 · 다시 함
LINK_IS_UNDO, LINK_IS_REDO = "undo", "redo"
# 기록 한 줄이 맺은 꼴 — 됐다 · 결과 모름 · 잡아 둔 채(기록 보기에 덧붙인 잡아 둔 바꿈). `journal_view.ending` 하나가 가른다
ENDED_DONE, ENDED_UNKNOWN, ENDED_HELD = "done", "unknown", "held"
