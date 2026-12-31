"""문서함 문서의 보기 링크와 파일을 스킬 company-ecm 의 명령에서 받는다 — 문서는 열쇠로만 가리킨다.

부르는 꼴::

    title, url = link_of(key)              # 권한이 있는 사람에게만 열리는 링크 — 늘 지금 판이다
    key = key_in(url)                      # 보기 링크면 그 문서의 열쇠, 아니면 "" — 문서함에 안 묻는다
    rows = readers_of(key)                 # 그 문서의 권한 명단 — 문서함 손이 낸 줄 그대로
    path, name = file_of(key, ai_ok=True)  # 받은 파일의 자리와 문서 이름. ``ai_ok`` 는 등급 문이 멈춘 뒤 사람이 된다고 한 문서에만 준다

그 손이 멈추면(로그인 · 없는 열쇠 · 등급 문) ``Stop`` 으로 올린다 — 글은 그 손의 말, ``code`` 는 그 손의 종료 값이다.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import urllib.parse

from teams_graph import EP_LOGIN_SCRIPTS  # noqa: F401 — 형제 ep-login 의 자리를 sys.path 에 넣는다
from ep_command import Stop  # 이 손이 올리는 멈춤 — 부르는 쪽도 여기서 받는다

HAND = pathlib.Path(__file__).resolve().parents[2] / "company-ecm" / "scripts" / "company_ecm.py"   # 형제 스킬
VIEWS, DOC_KEY = "viewlink", re.compile(r"[0-9a-f]{16}", re.I)      # 보기 링크의 ACTID · 문서 열쇠의 꼴 — 짓는 것은 스킬 company-ecm 의 ``view_link`` 다
HAND_S = 600               # 큰 문서를 받아 여는 데 몇 분이 든다


def _said(*args: str) -> str:
    """그 손의 표준 출력."""
    try:
        done = subprocess.run([sys.executable, "-X", "utf8", "-I", str(HAND), *args], capture_output=True, encoding="utf-8", errors="replace",
                              timeout=HAND_S, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise Stop(1, "ecm", f"문서함이 {HAND_S} 초 안에 답하지 않았다") from None
    if done.returncode:
        raise Stop(done.returncode, "ecm", f"문서함에서 못 받았다 — {(done.stderr or done.stdout).strip()}")
    return done.stdout


def _asked(*args: str) -> dict:
    """그 손의 끝 줄 JSON."""
    return json.loads(_said(*args, "--json").splitlines()[-1])


def link_of(key: str) -> tuple[str, str]:
    got = _asked("link", key)
    return got["name"] or "문서함 문서", got["link"]


def key_in(url: str) -> str:
    """주소의 서버는 안 본다 — 사내 프록시가 서버 이름을 바꿔 준다."""
    try:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        if query.get("ACTID") != VIEWS:
            return ""
        key = bytes.fromhex(query.get("OBJECTID", "")).decode("ascii")
    except ValueError:
        return ""
    return key if DOC_KEY.fullmatch(key) else ""


def readers_of(key: str) -> list[str]:
    return [line.strip() for line in _said("access", key).splitlines() if line.strip()]


def file_of(key: str, ai_ok: bool) -> tuple[str, str]:
    got = _asked("read", key, "--as-file", *(["--ai-ok"] if ai_ok else []))
    return got["path"], got["name"] or pathlib.Path(got["path"]).name
