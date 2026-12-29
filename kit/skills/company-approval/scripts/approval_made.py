"""저장할 때마다 어느 확인 열쇠로 어느 임시저장을 세웠나를 이 PC 에 며칠 적어 둔다 — 같은 열쇠로 다시 저장하면 두 번 안 세우게 하고, 이 스킬이 처음 세운 임시저장만 지울 수 있게 하며, 며칠 동안 기억하나가 여기서 정해진다.

부르는 꼴 — 쓰기 손(approval_write)만 싣는다::

    entry = approval_made.entry(key)                 # 그 열쇠의 앞 save — 없으면 None
    approval_made.settle(key, ids, made=True, asked=값의 해시)     # 그 열쇠의 save 가 맺은 임시저장
    approval_made.settle(key, ids, made=…, asked=…, unsure={…})  # 보냈는데 섰는지 모르는 save
    approval_made.made_here(doc_key)                 # 이 스킬이 세운 임시저장인가

기록의 꼴 — ``{"format", "saves": {열쇠: {"stamp", "ids", "made", "asked", "unsure"}}}``. ``ids`` 는 그 열쇠의 save 가 맺은 임시저장이고, ``made`` 는 그것이
이 스킬이 처음 세운 문서인가다(임시저장 고치기가 같은 문서에 저장했으면 사람의 문서라 거짓). ``asked`` 는 그 save 가 받은 값들의 해시(못 지었으면 None — 같은 열쇠에 다른 값이 왔나를 가린다),
``unsure`` 는 섰는지 모르는 save 의 답이 댄 열쇠들(``id`` · ``made`` 칸)이다 — 섰다고 안 save 는 None.

자리 — 임시 폴더 아래 ``iams.WORK_DIR/made.json``(사람마다 따로다). 줄은 ``DAYS`` 날이 지나면 다음 쓰기가 걷고, 파일은 그 날 동안 안
쓰이면 낡은 것으로 읽어 버린다 — 임시 폴더를 비우는 OS 의 청소도 걷는다.
"""

from __future__ import annotations

import time

import ep_command
import iams

RECORD = iams.work_dir() / "made.json"
FORMAT = 1
DAYS = 7                           # 저장한 열쇠와 이 스킬이 세운 임시저장을 기억하는 날 수 — 그보다 오래된 save 는 다시 불린 것이 아니다


def _read() -> dict:
    """기록 전체 — 없거나 낡았거나 깨졌으면 빈 기록. ``DAYS`` 날이 지난 줄은 뺀다."""
    got = ep_command.kept(RECORD, FORMAT, DAYS, by_mtime=True)
    saves = (got[0].get("saves") if got else None) or {}
    fresh = time.time() - DAYS * ep_command.DAY_SECONDS
    return {k: v for k, v in saves.items() if isinstance(v, dict) and float(v.get("stamp") or 0) > fresh}


def entry(key: str) -> dict | None:
    """그 확인 열쇠의 앞 save — 없으면 None."""
    return _read().get(key)


def settle(key: str, ids, *, made: bool, asked: str | None, unsure: dict | None = None) -> str:
    """그 열쇠의 save 가 맺은 임시저장(``ids`` — 모르면 비었다)을 남긴다 — ``made`` 는 이 스킬이 처음 세운 문서인가 · ``asked`` 는 받은 값의 해시 ·
    ``unsure`` 는 섰는지 모를 때 답이 댄 열쇠들. 못 남긴 까닭(남겼으면 빈 글자)."""
    saves = _read()
    saves[key] = {"stamp": time.time(), "ids": list(ids), "made": made, "asked": asked, "unsure": unsure}
    return ep_command.keep(RECORD, {"format": FORMAT, "saves": saves})


def doc_id(key: str) -> str:
    """문서 열쇠의 문서 id — 판(OVN · AVN · APVN)은 저장마다 바뀔 수 있어 같은 문서를 가릴 때는 이것만 본다."""
    return key.split(iams.KEY_SEP, 1)[0]


def made_here(key: str) -> bool:
    """이 스킬이 이 PC 에서 ``DAYS`` 날 안에 처음 세운 임시저장인가."""
    want = doc_id(key)
    return any(v.get("made") and want in map(doc_id, v.get("ids") or ()) for v in _read().values())
