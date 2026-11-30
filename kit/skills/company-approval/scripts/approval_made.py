"""전자결재 스킬이 이 PC 에 남기는 임시저장 기록 — 확인 열쇠(save 의 ``--confirm``) 하나가 무엇을 했나. 같은 열쇠로 다시 불린 save 가 앱에
두 번 저장하지 않게 하고, discard 가 이 스킬이 세운 임시저장만 지우게 한다.

부르는 꼴 — 쓰기 손(approval_write)만 싣는다::

    entry = approval_made.entry(key)                 # 그 열쇠의 앞 save — 없으면 None
    approval_made.settle(key, ids, made=True)        # 그 열쇠의 save 가 맺은 임시저장
    approval_made.made_here(doc_key)                 # 이 스킬이 세운 임시저장인가

기록의 꼴 — ``{"format", "saves": {열쇠: {"stamp", "ids", "made"}}}``. ``ids`` 는 그 열쇠의 save 가 맺은 임시저장이고, ``made`` 는 그것이
이 스킬이 처음 세운 문서인가다(임시저장 고치기가 같은 문서에 저장했으면 사람의 문서라 거짓).

자리 — 임시 폴더 아래 ``iams.WORK_DIR/made.json``(사람마다 따로다). 줄은 ``DAYS`` 날이 지나면 다음 쓰기가 걷고, 파일은 그 날 동안 안
쓰이면 낡은 것으로 읽어 버린다 — 임시 폴더를 비우는 OS 의 청소도 걷는다.
"""

from __future__ import annotations

import pathlib
import tempfile
import time

import ep_command
import iams

RECORD = pathlib.Path(tempfile.gettempdir()) / iams.WORK_DIR / "made.json"
FORMAT = 1
DAYS = 7                           # 한 일을 맡긴 대화가 이어지는 동안 — 그보다 오래된 save 는 다시 불린 것이 아니다


def _read() -> dict:
    """기록 전체 — 없거나 낡았거나 깨졌으면 빈 기록. ``DAYS`` 날이 지난 줄은 뺀다."""
    got = ep_command.kept(RECORD, FORMAT, DAYS, by_mtime=True)
    saves = (got[0].get("saves") if got else None) or {}
    fresh = time.time() - DAYS * ep_command.DAY_SECONDS
    return {k: v for k, v in saves.items() if isinstance(v, dict) and float(v.get("stamp") or 0) > fresh}


def entry(key: str) -> dict | None:
    """그 확인 열쇠의 앞 save — 없으면 None."""
    return _read().get(key)


def settle(key: str, ids, *, made: bool) -> str:
    """그 열쇠의 save 가 맺은 임시저장(``ids``)을 남긴다 — ``made`` 는 이 스킬이 처음 세운 문서인가. 못 남긴 까닭(남겼으면 빈 글자)."""
    saves = _read()
    saves[key] = {"stamp": time.time(), "ids": list(ids), "made": made}
    return ep_command.keep(RECORD, {"format": FORMAT, "saves": saves})


def doc_id(key: str) -> str:
    """문서 열쇠의 문서 id — 판(OVN · AVN · APVN)은 저장마다 바뀔 수 있어 같은 문서를 가릴 때는 이것만 본다."""
    return key.split(iams.KEY_SEP, 1)[0]


def made_here(key: str) -> bool:
    """이 스킬이 이 PC 에서 ``DAYS`` 날 안에 처음 세운 임시저장인가."""
    want = doc_id(key)
    return any(v.get("made") and want in map(doc_id, v.get("ids") or ()) for v in _read().values())
