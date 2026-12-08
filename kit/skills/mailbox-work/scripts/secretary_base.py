"""메일 비서 바탕 — 메일 비서 스킬 넷(메일함 정리 · 메일함 스캔 · 업무 파악 · 일일 보고)이 함께 기대는, 바뀔 수 있는 사실: 사용자 폴더 ·
받은 글 풀기 · 표준 출력의 UTF-8 · 형제 스킬의 자리.

이 파일의 원본은 스킬 mailbox-tidy 의 `scripts/secretary_base.py` 다 — 같은 몸이 필요한 스킬은 이 파일을 바이트째 베껴 들고(스킬끼리 코드를
싣지 않는다), 원본 스킬은 누가 베끼는지 모른다. 원본만 고치고 베낀다.

    folder = home()                  # 사용자 폴더 — `MAIL_SECRETARY_HOME`, 없으면 `PAISETUP_DATA_ROOT` 뿌리, 그것도 없으면 %LOCALAPPDATA%\\mail-secretary
    text = decode(raw)               # 받은 바이트 → 글(BOM 이 대는 꼴 · UTF-8 · cp949)
    utf8_out()                       # 입구에서 한 번 — 표준 출력을 UTF-8 로
    root = skills_root(path)         # 그 파일의 스킬과 형제 스킬이 나란히 선 스킬 뿌리
"""

from __future__ import annotations

import os
import pathlib
import sys

HOME_ENV = "MAIL_SECRETARY_HOME"         # 개발 · 검사가 사용자 폴더를 바꿀 때만 준다
DATA_ROOT_ENV = "PAISETUP_DATA_ROOT"     # 설치기가 심는 사용자 데이터 뿌리 — 있으면 사용자 폴더가 그 아래로 간다
HOME_NAME = "mail-secretary"             # 사용자 폴더 이름 — %LOCALAPPDATA% 아래 · 데이터 뿌리 아래


def home() -> pathlib.Path:
    """사용자 폴더 — `MAIL_SECRETARY_HOME` 이 있으면 그 자리, 없으면 `PAISETUP_DATA_ROOT` 뿌리의 `mail-secretary`,
    그것도 없으면 `%LOCALAPPDATA%\\mail-secretary`."""
    override = os.environ.get(HOME_ENV, "").strip()
    if override:
        return pathlib.Path(override)
    root = os.environ.get(DATA_ROOT_ENV, "").strip()
    if root:
        return pathlib.Path(root) / HOME_NAME
    local = os.environ.get("LOCALAPPDATA", "").strip()
    return (pathlib.Path(local) if local else pathlib.Path.home() / "AppData" / "Local") / HOME_NAME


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


def utf8_out() -> None:
    """표준 출력을 UTF-8 로 다시 잡는다 — 한글 Windows 의 cp949 콘솔이 리디렉션 · 파이프에서 한글을 깨지 않게. 창 없는 파이썬(pythonw)은
    표준 출력이 없어 그대로 둔다."""
    if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def skills_root(script: pathlib.Path) -> pathlib.Path:
    """그 파일(`<뿌리>/<스킬>/<폴더>/<파일>`)의 스킬과 형제 스킬이 나란히 선 스킬 뿌리 — 설치가 스킬을 한 부모 폴더에 나란히 깐다. 준 경로
    그대로 센다(실제 자리가 필요하면 부르는 쪽이 resolve 한 경로를 준다)."""
    return script.parents[2]
