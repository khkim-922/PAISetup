"""메일 비서 바탕 — 메일 비서 스킬 넷(메일함 정리 · 메일함 스캔 · 업무 파악 · 일일 보고)이 함께 기대는, 바뀔 수 있는 사실: 사용자 폴더 ·
사용자 폴더 안에서 둘 넘는 스킬이 함께 읽는 파일의 이름과 그 줄의 낱말 · 받은 글 풀기 · 표준 출력의 UTF-8 · 형제 스킬의 자리.

이 파일의 원본은 스킬 mailbox-tidy 의 `scripts/secretary_base.py` 다 — 같은 몸이 필요한 스킬은 이 파일을 바이트째 베껴 들고(스킬끼리 코드를
싣지 않는다), 원본 스킬은 누가 베끼는지 모른다. 원본만 고치고 베낀다.

    folder = home()                  # 사용자 폴더 — `MAIL_SECRETARY_HOME`, 없으면 `PAISETUP_DATA_ROOT` 뿌리, 그것도 없으면 %LOCALAPPDATA%\\mail-secretary
    text = decode(raw)               # 받은 바이트 → 글(BOM 이 대는 꼴 · UTF-8 · cp949)
    text = read_given(path)          # `--in` 의 파일이나(None 이면) 표준 입력을 바이트로 받아 `decode`
    utf8_out()                       # 입구에서 한 번 — 표준 출력을 UTF-8 로
    root = skills_root(path)         # 그 파일의 스킬과 형제 스킬이 나란히 선 스킬 뿌리
"""

from __future__ import annotations

import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 data_root.py — `-I` 로 돌아도 싣는다
from data_root import data_home  # noqa: E402 — 데이터 뿌리의 규칙(원본은 스킬 ep-login · 곁에 베낀 판)

HOME_ENV = "MAIL_SECRETARY_HOME"         # 개발 · 검사가 사용자 폴더를 바꿀 때만 준다
HOME_NAME = "mail-secretary"             # 사용자 폴더 이름 — %LOCALAPPDATA% 아래 · 데이터 뿌리 아래

# 사용자 폴더 안에서 쓰는 스킬과 읽는 스킬이 갈리는 파일 — 이름을 바꾸면 읽는 쪽이 말 없이 「없다」로 읽는다
WORK_FILE = "work.md"                    # 업무 파일 — 업무 파악이 쓰고 일일 보고 · 메일함 정리 · 회사 일이 읽는다
TIDY_LOG_FILE = "mailbox-tidy-log.jsonl" # 정리 기록 — 메일함 정리가 쓰고 메일함 스캔이 「비서가 한 일」을 가르려고 읽는다
TIDY_HELD_FILE = "mailbox-tidy-held.json"   # 정리가 잡아 둔 바꿈 — 같은 둘
# 정리 기록 줄의 종류(`kind`)와 맺은 결과(`outcome`)의 낱말 — 같은 둘
TIDY_MOVE, TIDY_TRASH, TIDY_RESTORE = "move", "trash", "restore"
TIDY_FOLDER_CREATE, TIDY_FOLDER_DELETE = "folder-create", "folder-delete"
TIDY_RULE_ADD, TIDY_RULE_EDIT, TIDY_RULE_DELETE = "rule-add", "rule-edit", "rule-delete"
TIDY_DONE = "done"


def home() -> pathlib.Path:
    """사용자 폴더 — `MAIL_SECRETARY_HOME` 이 있으면 그 자리, 없으면 `PAISETUP_DATA_ROOT` 뿌리의 `mail-secretary`,
    그것도 없으면 `%LOCALAPPDATA%\\mail-secretary`."""
    override = os.environ.get(HOME_ENV, "").strip()
    if override:
        return pathlib.Path(override)
    local = os.environ.get("LOCALAPPDATA", "").strip()
    return data_home(HOME_NAME, (pathlib.Path(local) if local else pathlib.Path.home() / "AppData" / "Local") / HOME_NAME)


def decode(raw: bytes) -> str:
    """받은 바이트 → 글. BOM 이 있으면 그 꼴(UTF-8 · UTF-16 — Windows PowerShell 의 `>` 가 쓰는 꼴), 없으면 UTF-8, 안 되면 cp949."""
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp949", errors="replace")


def read_given(path: str | None) -> str:
    """`--in` 의 파일이나(`path` 가 None 이면) 표준 입력 — 바이트로 받아 `decode` 한다. 못 읽으면 `OSError`."""
    return decode(pathlib.Path(path).read_bytes() if path else sys.stdin.buffer.read())


def utf8_out() -> None:
    """표준 출력을 UTF-8 로 다시 잡는다 — 한글 Windows 의 cp949 콘솔이 리디렉션 · 파이프에서 한글을 깨지 않게. 창 없는 파이썬(pythonw)은
    표준 출력이 없어 그대로 둔다."""
    if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def skills_root(script: pathlib.Path) -> pathlib.Path:
    """그 파일(`<뿌리>/<스킬>/<폴더>/<파일>`)의 스킬과 형제 스킬이 나란히 선 스킬 뿌리 — 설치가 스킬을 한 부모 폴더에 나란히 깐다. 준 경로
    그대로 센다(실제 자리가 필요하면 부르는 쪽이 resolve 한 경로를 준다)."""
    return script.parents[2]
