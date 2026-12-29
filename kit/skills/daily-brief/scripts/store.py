"""사용자 폴더의 파일을 없다 · 읽었다 · 못 읽었다로 갈라 읽고, 쓸 때는 다 쓴 뒤 바꿔 끼워 쓰다 만 파일이 안 남게 하며, 남이 쥔 순간이면 잠깐씩 기다려 다시 해 본다.

    data = read_bytes(path)            # 없으면 None · 못 읽으면 Unreadable
    data = read_json(path)             # 없으면 None · 못 읽거나 JSON 사전이 아니면 Unreadable
    data, missed = read_or_empty(path) # 보이기만 하는 쪽 — 없거나 못 읽으면 빈 것, `missed` 는 있는데 못 읽었나
    got = page_brief(folder, page)     # 누른 창의 보고 글 (그 .md 의 자리, 글) — 창 이름의 꼴이 아니거나 못 읽으면 None
    replace(path, data) · write_json(path, value)   # 다 쓴 뒤 바꿔 끼운다 — 못 쓰면 OSError

윈도에서는 쓰는 쪽이 새 파일로 바꿔 끼우는 그 순간 읽기가 PermissionError 로 진다(없음으로는 안 진다) — 잠깐 기다려 다시 읽고, 그래도 지면 못
읽음이다. 못 읽은 파일을 빈 것으로 읽고 그 위에 쓰면 거기 든 것을 잃는다 — 쓰는 손은 못 읽음에서 멈춘다.
"""

from __future__ import annotations

import json
import os
import pathlib
import secrets
import time

from brief_files import TEXT_SUFFIX, is_window

REPLACE_TRIES = 5                  # 바꿔 끼우는 순간의 PermissionError 를 다시 해 보는 수
REPLACE_WAIT_S = 0.05              # 다시 해 보기 전에 기다리는 초 — 바꿔 끼우기는 몇 밀리초라 넉넉하다


class Unreadable(Exception):
    """파일이 있는데 못 읽었다 — 다시 해 봐도 진 OSError · 글이 꼴이 아니다. `why` 는 짧은 까닭(그 예외의 이름 · 꼴의 말), `broken` 이 참이면 글이
    꼴이 아니다(기다려도 안 바뀐다) — 거짓이면 다른 손이 쥐었거나 막혀 다시 읽으면 될 수 있다."""

    def __init__(self, said: str, why: str = "", broken: bool = False):
        super().__init__(said)
        self.why, self.broken = why or said, broken


def read_bytes(path: pathlib.Path) -> bytes | None:
    """파일의 바이트 — 없으면 None, 있는데 못 읽으면 `Unreadable`."""
    for attempt in range(REPLACE_TRIES):
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None
        except PermissionError as exc:
            if attempt == REPLACE_TRIES - 1:
                raise Unreadable(f"{type(exc).__name__}: {exc}", type(exc).__name__) from exc
            time.sleep(REPLACE_WAIT_S)
        except OSError as exc:
            raise Unreadable(f"{type(exc).__name__}: {exc}", type(exc).__name__) from exc


def read_json(path: pathlib.Path) -> dict | None:
    """JSON 사전 하나 — 없으면 None, 못 읽거나 꼴이 아니면 `Unreadable`."""
    raw = read_bytes(path)
    if raw is None:
        return None
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise Unreadable(type(exc).__name__, broken=True) from exc
    if not isinstance(data, dict):
        raise Unreadable("JSON 사전이 아니다", broken=True)
    return data


def read_or_empty(path: pathlib.Path | None) -> tuple[dict, bool]:
    """JSON 사전 하나와 있는데 못 읽었나 — 자리가 없거나(`None`) 파일이 없거나 못 읽으면 빈 것이다. 그 위에 쓰지 않는다."""
    try:
        return (read_json(path) if path else None) or {}, False
    except Unreadable:
        return {}, True


def page_brief(folder: pathlib.Path, page: str) -> tuple[pathlib.Path, str] | None:
    """누른 창(`page` — 그 창의 파일 이름)의 보고 글 — (같은 이름의 .md 의 자리, 글). 이름이 보고 창의 꼴이 아니거나 글이 없거나 못 읽으면 None."""
    if not is_window(page):
        return None
    md = (folder / page).with_suffix(TEXT_SUFFIX)
    try:
        raw = read_bytes(md)
        return (md, raw.decode("utf-8")) if raw is not None else None
    except (Unreadable, UnicodeDecodeError):
        return None


def replace(path: pathlib.Path, data: bytes) -> None:
    """제 임시 파일에 다 쓴 뒤 바꿔 끼운다. 바꿔 끼우는 순간 남이 읽고 있으면(PermissionError) 잠깐 기다려 다시 해 본다. 못 쓰면 임시 파일을
    걷고 OSError 를 올린다. 임시 파일의 이름은 손마다 다르다 — 두 손이 한 이름을 쓰면 서로의 것을 옮겨 한쪽이 넘어진다."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}-{secrets.token_hex(3)}.tmp")
    try:
        tmp.write_bytes(data)
        for attempt in range(REPLACE_TRIES):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == REPLACE_TRIES - 1:
                    raise
                time.sleep(REPLACE_WAIT_S)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def write_json(path: pathlib.Path, value: dict) -> None:
    """JSON 사전 하나를 바꿔 끼운다 — 못 쓰면 OSError."""
    replace(path, json.dumps(value, ensure_ascii=False, indent=1).encode("utf-8"))
