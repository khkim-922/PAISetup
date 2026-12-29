"""스캔이 쌓은 파일이 사용자 폴더 어디에 서나를 대고, 스캔이 한 번에 한 판만 돌게 잠근다 — 앞 판이 끝나기를 기다리는 법 · 꺼짐이나 잠이 남긴 잠금을 풀고 도는 법 · 지난 모습이 깨졌으면 새로 짓고 잠깐 못 읽었으면 멈추는 가름이 여기 있다. 파일을 쓰고
읽는 몸은 `store_base` 의 것을 스캔 쪽 `st.` 로 다시 낸다.

부르는 꼴::

    import scan_store as st
    folder = st.scan_dir()                    # 사용자 폴더의 mailbox-scan — 없으면 만든다(쓰는 쪽만)
    st.write_json(folder / "state.json", d)   # 새 파일에 다 쓴 뒤 바꿔 끼운다 — 읽는 쪽은 반쯤 써진 판을 못 본다
    d = st.read_json(path)                    # 없으면 None · 읽었으면 dict · 있는데 못 읽었으면 `Unreadable` — 셋은 다른 답이다
    st.append(folder / "events.jsonl", rows)  # 덧붙이기만 — 끝 줄이 반쯤 써졌어도 읽는 쪽(read_jsonl)이 견딘다
    rows, bad = st.read_jsonl(path)           # 못 읽은 줄은 건너뛰고 그 수를 낸다
    lock = st.Lock.take(folder, now)          # 도는 판이 있으면 None — 오래된 잠금은 풀고 쥔다
    lock, held, at, waited = st.Lock.wait(folder, seconds)   # 도는 판이 있으면 그 잠금이 풀리기를 seconds 초 안에서 기다렸다 쥔다

시각은 `scan_time` 이, 쓰기 · 읽기의 몸은 `store_base` 가 든다.
"""

from __future__ import annotations

import json
import os
import pathlib
import secrets
import time
from datetime import datetime
from typing import Any

from scan_const import FORMAT, LOCK_FILE, LOCK_STALE_S, LOCK_WAIT_POLL_S, SCAN_DIR, STATE_FILE
from scan_time import now, parse, stamp
from secretary_base import home
# 바꿔 끼우는 쓰기 · 덧붙이기 · 세 답 읽기는 `store_base`(비서 넷이 함께 든다)가 든다 — 스캔 쪽이 `st.` 로 부르게 이름만 다시 낸다.
from store_base import Unreadable, append, held_since, read_json, read_jsonl, rewrite_jsonl, write_json  # noqa: F401

# ── 자리 ─────────────────────────────────────────────────────────────────────

def scan_dir(make: bool = False) -> pathlib.Path:
    """사용자 폴더 안의 스캔 자리 — `make` 면 없을 때 만든다."""
    folder = home() / SCAN_DIR
    if make:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def load_state(folder: pathlib.Path) -> tuple[dict[str, Any] | None, str]:
    """지금 모습 한 장 — (판, 깨진 까닭). 파일이 없으면 (None, ""), 글이 깨졌거나 꼴 번호가 다르면 (None, 까닭) — 메일함에서 다시 지어도 되는 판.
    있는데 못 읽었으면(다른 손이 쥐었다) `Unreadable` 이 그대로 나간다 — 그 판을 깨진 것으로 읽어 다시 지으면 메일마다 처음 본 때 · 이음점 ·
    끊긴 세션의 기다림이 사라진다."""
    path = folder / STATE_FILE
    try:
        data = read_json(path)
    except Unreadable as exc:
        if not exc.broken:
            raise
        return None, str(exc)
    if data is None:
        return None, ""
    if data.get("format") != FORMAT:
        return None, f"{STATE_FILE} 의 꼴 번호가 이 스크립트({FORMAT})와 다르다"
    return data, ""


# ── 한 판만 돈다 ────────────────────────────────────────────────────────────────

class Lock:
    """도는 판 하나의 잠금(O_EXCL) — `LOCK_STALE_S` 보다 오래된 잠금은 푼다. 풀린 판은 쓰기 전에 `owns` 로 제 열쇠를 다시 보고 물러난다.
    그 시한이 왜 맞나는 `references/DESIGN.md` 「잠금」."""

    def __init__(self, path: pathlib.Path, token: str, started: datetime):
        self.path, self.token, self.started = path, token, started

    @classmethod
    def take(cls, folder: pathlib.Path, at: datetime) -> tuple[Lock | None, dict[str, Any] | None]:
        """쥔다 — (잠금, 풀어 준 옛 잠금). 도는 판이 있으면 (None, 그 판의 잠금)."""
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / LOCK_FILE
        token = secrets.token_hex(8)
        cleared = None
        for _ in range(2):
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                held = held_since(folder / LOCK_FILE, now, stamp)
                since = parse((held or {}).get("started"))
                if since is not None and (at - since).total_seconds() < LOCK_STALE_S:
                    return None, held
                cleared = held or {}
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                except PermissionError:
                    return None, held
                continue
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"token": token, "started": stamp(at), "pid": os.getpid()}, f)
            return cls(path, token, at), cleared
        return None, held_since(folder / LOCK_FILE, now, stamp)

    @classmethod
    def wait(cls, folder: pathlib.Path, seconds: float) -> tuple[Lock | None, dict[str, Any] | None, datetime, float]:
        """도는 판이 있으면 `seconds` 초 안에서 그 잠금이 풀리기를 기다렸다 쥔다 — 사이(`LOCK_WAIT_POLL_S`)마다 잠들었다 `take` 로 다시 쥐어
        본다. 쥐어 볼 때마다 그 때로 쥐어(잠금의 시작 때가 기다린 뒤의 때다) 낡음의 규칙이 `take` 그대로다. 0 초면 한 번만 쥐어 본다.
        내는 것 — (잠금 · 못 쥐었으면 None, `take` 의 둘째 값, 마지막으로 쥐어 본 때, 기다린 초)."""
        began = time.monotonic()
        while True:
            at = now()
            lock, held = cls.take(folder, at)
            left = seconds - (time.monotonic() - began)
            if lock is not None or left <= 0:
                return lock, held, at, time.monotonic() - began
            time.sleep(min(LOCK_WAIT_POLL_S, left))

    def owns(self) -> bool:
        """이 판이 아직 잠금을 쥐었나 — 잠금 파일의 열쇠가 제 열쇠인가."""
        held = held_since(self.path, now, stamp)
        return bool(held) and held.get("token") == self.token

    def release(self) -> None:
        """제 잠금이면 푼다."""
        if self.owns():
            try:
                self.path.unlink()
            except OSError:
                pass
