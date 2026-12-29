"""라이선스 이름 · 문구를 회사 사용의 갈래(무료 · 카피레프트 · 비상용 전용 · 유료 · 모름)로 가른다.

부르는 꼴 — ``db = load_db()`` 로 ScanCode LicenseDB 분류 목록을 홈 캐시에서 읽고(낡았거나 없으면 받는다), ``classify(texts, db)`` 로 가른다.
내는 것 — ``classify`` 는 ``{"class": LIC_*, "parts": [{"text", "spdx", "category", "class"}, …]}``. 목록을 못 받았으면 ``load_db`` 는
빈 사전을 내고, 그때 SPDX 이름은 모두 ``unknown`` 으로 가른다(낱말로 짚히는 문구만 갈린다).

가르는 차례 — SPDX 식이면 낱낱의 이름을 ScanCode 분류에 대고, ``OR`` 로 이어졌으면 가장 너그러운 것을, 아니면 가장 엄한 것을 고른다.
SPDX 가 아닌 문구는 흔한 별칭 → SPDX 이름 → 낱말(``LIC_WORDS``) 차례로 대 본다. 회사 사용은 상업적 사용이라 비상용 전용은 유료와 같은 무게다.
유료 · 비상용이 낱말로만 짚혔으면 ``unknown`` 이다 — 「GPL or commercial license」 처럼 무료로 쓸 수 있는 글에도 그 낱말이 들어, 글을 읽어야 가린다.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import time

from consts import (
    CACHE_DIR,
    LIC_ALIASES,
    LIC_TITLES,
    LIC_COPYLEFT,
    LIC_FREE,
    LIC_NONCOMMERCIAL,
    LIC_PAID,
    LIC_UNKNOWN,
    LIC_WORDS,
    LICENSEDB_DAYS,
    SCANCODE_CATEGORY,
    SCANCODE_LICENSEDB,
)
from net import Unreached, get_bytes

SOURCE = "ScanCode LicenseDB"
DB_FILE = "scancode-licensedb.json"
DB_MAX_BYTES = 20 * 1024 * 1024
# 엄한 차례 — 뒤로 갈수록 회사에서 쓰기 어렵다
STRICTNESS = (LIC_FREE, LIC_COPYLEFT, LIC_UNKNOWN, LIC_NONCOMMERCIAL, LIC_PAID)
SPDX_TOKEN = re.compile(r"[A-Za-z0-9.+\-]+")
SPDX_OPERATORS = {"AND", "OR", "WITH"}


def _db_path() -> pathlib.Path:
    return pathlib.Path.home() / CACHE_DIR / DB_FILE


def load_db() -> dict[str, str]:
    """SPDX · ScanCode 이름(소문자) → ScanCode 분류. 캐시가 ``LICENSEDB_DAYS`` 안이면 그것을 쓰고, 아니면 받아 둔다."""
    path = _db_path()
    fresh = (
        path.exists() and time.time() - path.stat().st_mtime < LICENSEDB_DAYS * 86400
    )
    if not fresh:
        try:
            body = get_bytes(SCANCODE_LICENSEDB, SOURCE, DB_MAX_BYTES)
            if body and isinstance(
                json.loads(body), list
            ):  # 꼴이 맞는 목록만 캐시에 세운다
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_suffix(".part")
                temp.write_bytes(body)
                os.replace(temp, path)
        except (Unreached, ValueError):
            pass  # 낡은 캐시라도 있으면 그것을 쓴다 — 분류는 드물게 바뀐다
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # 없거나 깨진 캐시 — 다음 판이 다시 받는다
    table: dict[str, str] = {}
    for entry in entries:
        category = entry.get("category")
        for key in [
            entry.get("license_key"),
            entry.get("spdx_license_key"),
            *(entry.get("other_spdx_license_keys") or []),
        ]:
            if key:
                table[key.lower()] = category
    return table


def _by_words(text: str) -> str | None:
    lowered = text.lower()
    for klass, words in LIC_WORDS:
        if any(word in lowered for word in words):
            return klass
    return None


def _part(text: str, db: dict[str, str]) -> dict:
    spdx = LIC_ALIASES.get(text.strip().lower(), text.strip())
    category = db.get(spdx.lower())
    if category:
        return {
            "text": text,
            "spdx": spdx,
            "category": category,
            "class": SCANCODE_CATEGORY.get(category, LIC_UNKNOWN),
        }
    return {
        "text": text,
        "spdx": None,
        "category": None,
        "class": _by_words(text) or LIC_UNKNOWN,
    }


def _expression(text: str, db: dict[str, str]) -> dict:
    """SPDX 식 하나 — 낱낱의 이름을 가르고 OR 면 너그러운 쪽, 아니면 엄한 쪽."""
    tokens = [t for t in SPDX_TOKEN.findall(text) if t.upper() not in SPDX_OPERATORS]
    if len(tokens) <= 1 or not all(t.lower() in db for t in tokens):
        return _part(text, db)
    classes = [SCANCODE_CATEGORY.get(db[t.lower()], LIC_UNKNOWN) for t in tokens]
    pick = min if " OR " in f" {text.upper()} " else max
    return {
        "text": text,
        "spdx": text,
        "category": None,
        "class": pick(classes, key=STRICTNESS.index),
    }


def names_in_text(text: str | None) -> list[str]:
    """라이선스 전문에서 표제로 짚히는 SPDX 이름 — 첫 표제 하나만(인용된 다른 라이선스에 끌려가지 않게)."""
    if not text:
        return []
    hits = [
        (match.start(), spdx)
        for pattern, spdx in LIC_TITLES
        if (match := re.search(pattern, text, re.IGNORECASE))
    ]
    return [min(hits)[1]] if hits else []


def classify(texts: list[str], db: dict[str, str]) -> dict:
    parts = [
        _expression(t, db)
        for t in dict.fromkeys(t.strip() for t in texts if t and t.strip())
    ]
    if not parts:
        return {"class": LIC_UNKNOWN, "parts": []}
    known = [p for p in parts if p["class"] != LIC_UNKNOWN] or parts
    # 여러 칸이 같은 라이선스를 달리 적은 것이다 — 갈린 칸 가운데 가장 엄한 것을 고른다
    # 유료 · 비상용은 이름으로 짚힌 칸이 있어야 정해지고, 낱말로만 짚힌 칸은 「못 가림」으로 센다
    charged = (LIC_NONCOMMERCIAL, LIC_PAID)
    classes = [
        LIC_UNKNOWN if p["class"] in charged and not p["spdx"] else p["class"]
        for p in known
    ]
    return {"class": max(classes, key=STRICTNESS.index), "parts": parts}
