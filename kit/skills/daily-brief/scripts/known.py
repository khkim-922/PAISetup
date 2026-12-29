"""「보고 맞추기」에 고치실 수 있게 서는 값 — 부를 호칭 · 윗분 · 올리는 자리 · 업무의 갈래 · 아는 분으로 해 두신 주소 — 를 업무 파일과 보낸 주소 기록에서 읽어 사람이 볼 글로 다듬는다. 읽기만 한다 — 고치는 것은
`unattended/known_fix.py` 다."""

from __future__ import annotations

import pathlib
import re

import areas
import store as S
from brief_sections import section_rows
from secretary_base import WORK_FILE, decode
from work_facts import BOSS, CALL, FIXED_FILE, REPORTS, USER, USER_ROW

LABELS = (CALL, BOSS, REPORTS)
SENDERS_FILE, TRUSTED = "senders.json", "trusted"   # 사용자 폴더의 보낸 주소 기록(`unattended/senders.py` 가 쓴다)과, 그 안의 아는 분으로 해 두신 주소들
STRANGE = "회사 주소가 아닙니다 · 메일을 보내신 적이 없는 주소입니다"   # 카드에 서는 그 주소의 사실 — 이 줄에만 「아는 분입니다」가 선다(닮은 주소의 줄은 글이 다르다)
PART = " · "
SOURCE = re.compile(r"\s*\((?:[^()]|\([^()]*\))*\)\s*$")   # 값 끝의 괄호 — 어디서 알았나 · 언제 고치셨나
ADDRESS = re.compile(r"\S+@\S+")


def read(folder: pathlib.Path | None) -> dict:
    """{ready 업무 파일이 있나, user [{label, value}], areas [이름], cut [빼신 갈래의 이름], from [아는 분으로 해 두신 주소], unread 못 읽었나}."""
    kept = S.read_or_empty(folder and folder / SENDERS_FILE)[0]
    none = {"ready": False, "user": [], "areas": [], "cut": [], "from": sorted(kept.get(TRUSTED) or []), "unread": False}
    try:
        raw = S.read_bytes(folder / WORK_FILE) if folder else None
        fixed = (S.read_json(folder / FIXED_FILE) if folder else None) or {}
    except S.Unreadable:
        return none | {"unread": True}
    if raw is None:
        return none
    names = list(areas.read(folder).names)
    cut = [str(e.get("was")) for e in fixed.get("areas") or [] if not e.get("now") and e.get("was") not in names]
    return none | {"ready": True, "user": user_lines(section_rows(decode(raw), USER)), "areas": names, "cut": cut}


def user_lines(rows: list[str]) -> list[dict]:
    """「사용자」 절에서 고치실 수 있는 줄들 — 적힌 것이 없는 이름은 빈 값으로 선다."""
    found = [(m["label"].strip(), shown(m["value"])) for row in rows for m in [re.match(USER_ROW, row)] if m]
    return [{"label": label, "value": value} for want in LABELS
            for label, value in ([x for x in found if x[0] == want or x[0].startswith(want + PART)] or [(want, "")])]


def shown(value: str) -> str:
    """사람이 볼 값 — 끝의 출처를 걷고, 「이름 · 주소 · 직책」이면 「이름 직책」으로."""
    parts = [x.strip() for x in SOURCE.sub("", value).split(PART)]
    return " ".join(x for x in parts if not ADDRESS.fullmatch(x)) if any(map(ADDRESS.fullmatch, parts)) else PART.join(parts)
