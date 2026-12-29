"""사용자 폴더의 파일을 반쯤 써진 판이 안 보이게 바꿔 끼워 쓰고, 읽을 때 없다 · 읽었다 · 못 읽었다를 갈라 답한다 — 다른 프로그램이 파일을 쥐고 있으면 몇 번 · 얼마 만에 다시 해 보나가 여기서 정해진다. 다른 비서 코드에 안 기댄다(표준 라이브러리만).

원본은 스킬 `mailbox-scan` 의 이 파일이고, 나머지는 게이트(`regen`)가 바이트째 베낀 사본이다 — 원본만 고친다. 파일 이름 · 자리 · 시각은
각 스킬이 든다. 이 한 벌은 그 파일을 어떻게 쓰고 읽나만 든다.

    write_text(path, text, newline=None)    # 새 파일에 다 쓰고 디스크에 내린 뒤 바꿔 끼운다 — 읽는 쪽은 반쯤 써진 판을 못 본다
    write_json(path, data)                  # 같은 몸으로 JSON 한 장
    data = read_json(path)                  # 없으면 None · 읽었으면 dict · 있는데 못 읽었으면 `Unreadable` — 셋은 다른 답이다
    append(path, rows)                      # 덧붙이기만 — 끝 줄이 반쯤 써졌어도 `read_jsonl` 이 견딘다
    rows, bad = read_jsonl(path)            # 못 읽은 줄은 건너뛰고 그 수를 낸다
    rewrite_jsonl(path, rows)               # 기록을 새로 쓴다(오래된 줄을 접을 때)
    held = held_since(path, now, stamp)     # 「언제부터 쥐었나」를 적은 파일 한 장 — 못 읽으면 그 파일의 고친 때를 그 때로
"""

from __future__ import annotations

import json
import os
import pathlib
import secrets
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Any

REPLACE_TRIES = 25       # 바꿔 끼울 때 읽는 쪽이 파일을 쥐고 있으면(윈도) 다시 해 보는 수 — 읽기도 같은 수만큼 기다린다
REPLACE_WAIT_S = 0.2  # 다시 해 보기까지 쉬는 시간(초)


class SwapFailed(OSError):
    """새 판을 다 썼는데 바꿔 끼우지 못했다 — 읽는 쪽이 오래 쥐고 있다. 옛 판은 그대로다."""


class Unreadable(OSError):
    """파일은 있는데 못 읽었다 — 「없다」가 아니다. 이것을 빈 것으로 읽어 그 위에 쓰면 그 파일의 다른 칸이 사라진다.
    `broken` 이 참이면 글이 JSON 한 장(객체)이 아니다(기다려도 안 바뀐다), 거짓이면 다른 손이 쥐었거나 막혀 기다려 다시 읽어도 안 됐다."""

    def __init__(self, path: pathlib.Path, why: str, broken: bool):
        super().__init__(f"{path.name} 를 못 읽었다({why})")
        self.path, self.why, self.broken = path, why, broken


def _swap(temp: pathlib.Path, path: pathlib.Path) -> None:
    """다 쓴 새 파일을 제자리에 바꿔 끼운다. 윈도에서 읽는 쪽이 그 파일을 쥐고 있으면 잠깐 기다려 다시 한다 — 끝내 못 하면 새 파일을 걷고
    `SwapFailed`(옛 판이 그대로다)."""
    for attempt in range(REPLACE_TRIES):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == REPLACE_TRIES - 1:
                temp.unlink(missing_ok=True)
                raise SwapFailed(f"{path.name} 를 바꿔 끼우지 못했다 — 다른 손이 쥐고 있다") from None
            time.sleep(REPLACE_WAIT_S)


def _temp_of(path: pathlib.Path) -> pathlib.Path:
    """쓰는 쪽마다 따로인 새 파일 — 두 프로세스가 같은 파일을 함께 쓰면 한 이름의 새 파일을 서로 비우고 옮겨, 반쯤 써진
    판이 제자리에 서거나 한쪽이 FileNotFoundError 로 진다."""
    return path.with_name(f"{path.name}.{os.getpid()}-{secrets.token_hex(4)}.new")


def write_text(path: pathlib.Path, text: str, newline: str | None = None) -> None:
    """새 파일에 다 쓰고 디스크에 내린 뒤 한 번에 바꿔 끼운다(`_swap`) — 반쯤 써진 판은 어디에도 안 선다. 쓰다 못 하면 새 파일을 걷고 OSError.
    `newline` 은 파일을 여는 `open` 의 그 인자다(None 이면 윈도에서 줄바꿈이 CRLF)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = _temp_of(path)
    try:
        with temp.open("w", encoding="utf-8", newline=newline) as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
    except OSError:
        temp.unlink(missing_ok=True)
        raise
    _swap(temp, path)


def write_json(path: pathlib.Path, data: Any) -> None:
    """JSON 한 장을 `write_text` 로 쓴다."""
    write_text(path, json.dumps(data, ensure_ascii=False))


def _read_bytes(path: pathlib.Path) -> bytes:
    """파일 그대로 — 없으면 FileNotFoundError, 있는데 못 읽으면 `Unreadable`. ⚠ 윈도에서는 다른 프로세스가 그 파일을 새 판으로 바꿔 끼우는
    그 순간 읽기가 PermissionError 로 진다 — 쓰는 쪽(`_swap`)이 기다리는 것과 같은 수만큼 기다려 다시 읽는다."""
    for attempt in range(REPLACE_TRIES):
        try:
            return path.read_bytes()
        except FileNotFoundError:
            raise
        except PermissionError as exc:
            if attempt == REPLACE_TRIES - 1:
                raise Unreadable(path, type(exc).__name__, broken=False) from None
            time.sleep(REPLACE_WAIT_S)
        except OSError as exc:
            raise Unreadable(path, type(exc).__name__, broken=False) from None
    raise AssertionError("닿지 않는다")


def read_json(path: pathlib.Path) -> dict[str, Any] | None:
    """JSON 파일 한 장 — 답은 셋이다: 없으면 None · 읽었으면 그 dict · 있는데 못 읽었으면 `Unreadable`. 꼴 번호는 부르는 쪽이 본다. 한 칸만
    바꿔 쓰는 쪽은 이것으로 읽고, `Unreadable` 이면 쓰지 않는다. 사람이 메모장으로 고친 파일의 BOM 은 건너뛴다."""
    try:
        raw = _read_bytes(path)
    except FileNotFoundError:
        return None
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except ValueError as exc:                 # UnicodeDecodeError 도 ValueError 다
        raise Unreadable(path, type(exc).__name__, broken=True) from None
    if not isinstance(data, dict):
        raise Unreadable(path, "JSON 객체가 아니다", broken=True)
    return data


def held_since(path: pathlib.Path, now: Callable[[], datetime], stamp: Callable[[datetime], str]) -> dict[str, Any] | None:
    """「언제부터 쥐었나」를 적은 파일 한 장(잠금 · 띄운 기록 — `{started, …}`) — 없으면 None. 있는데 못 읽으면 `{"started": 그 파일의 고친 때,
    "unread": True}` 로 낸다(부르는 쪽은 그 때로 낡음을 잰다). 고친 때도 못 보면 지금(`now()`)으로 낸다 — 그 파일을 쥔 쪽이 아직 도는 것으로
    둔다. 시계(`now`)와 때의 글자 꼴(`stamp`)은 부르는 스킬이 든다."""
    try:
        return read_json(path)
    except Unreadable:
        try:
            at = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        except FileNotFoundError:
            return None
        except OSError:
            at = now()
        return {"started": stamp(at), "unread": True}


def append(path: pathlib.Path, rows: Iterable[dict[str, Any]]) -> int:
    """줄을 덧붙인다 — 있는 줄은 안 고친다. 한 번에 써 내리고 디스크에 내린다. 덧붙인 수를 낸다."""
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if not text:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    return text.count("\n")


def read_jsonl(path: pathlib.Path) -> tuple[list[dict[str, Any]], int]:
    """덧붙인 기록 전부(옛것부터)와 못 읽은 줄의 수 — 반쯤 써진 끝 줄 · 깨진 줄은 건너뛴다. 파일이 없으면 빈 것, 있는데 못 읽으면 `Unreadable`."""
    try:
        raw = _read_bytes(path).decode("utf-8", errors="replace")
    except FileNotFoundError:
        return [], 0
    rows, bad = [], 0
    for line in raw.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(row, dict):
            rows.append(row)
        else:
            bad += 1
    return rows, bad


def rewrite_jsonl(path: pathlib.Path, rows: Iterable[dict[str, Any]]) -> None:
    """기록을 새로 쓴다(오래된 줄을 접을 때) — 새 파일에 다 쓴 뒤 바꿔 끼운다."""
    write_text(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
