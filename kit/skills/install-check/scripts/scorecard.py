"""OpenSSF Scorecard 에서 GitHub 저장소 하나의 보안 관행 점수를 받는다.

부르는 꼴 — ``score("github.com/owner/repo" 또는 저장소 주소)``.
내는 것 — ``{"score": 0~10, "date": …, "low_checks": ["이름(점수)", …]}`` 이나 None(GitHub 저장소가 아니거나 Scorecard 가 그 저장소를 안 잼).
던지는 것 — ``net.Unreached``(Scorecard 에 못 닿음).
"""

from __future__ import annotations

import re

from consts import SCORECARD
from net import get_json

SOURCE = "OpenSSF Scorecard"
GITHUB_SLUG = re.compile(
    r"github\.com[/:]([^/\s]+)/([^/\s#?]+?)(?:\.git)?(?:[/#?].*)?$", re.IGNORECASE
)
LOW_CHECK = 3  # 이 점수 이하인 항목을 이름으로 든다 — -1 은 「잴 수 없음」이라 뺀다


def slug(repo: str | None) -> tuple[str, str] | None:
    match = GITHUB_SLUG.search(repo or "")
    return (match.group(1), match.group(2)) if match else None


def score(repo: str | None) -> dict | None:
    found = slug(repo)
    if found is None:
        return None
    answer = get_json(SCORECARD.format(owner=found[0], repo=found[1]), SOURCE)
    if answer is None:
        return None
    low = [
        f"{c['name']}({c['score']})"
        for c in answer.get("checks") or []
        if 0 <= c.get("score", -1) <= LOW_CHECK
    ]
    return {"score": answer.get("score"), "date": answer.get("date"), "low_checks": low}
