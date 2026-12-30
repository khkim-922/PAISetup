"""찾는 말에 잘 맞는 메일이 앞에 서게 점수를 매긴다 — 드문 말이 든 메일일수록, 짧은 글에서 맞을수록 높다(BM25). 무엇이 관련 있나는 안 가르고, 어느 칸을 얼마나 무겁게 치나와 메일을 고르고 보이는 일은 `reader` 가 한다.

    got = scores([[(4, "원료단가협의"), (2, "정민호")], …], ["단가", "가격"])   # 메일마다 (무게, 글)의 칸들 → 메일마다 점수. 0 이면 한 말도 안 들었다
"""

from __future__ import annotations

import math
from collections.abc import Sequence

REPEAT, LENGTH = 1.2, 0.75   # BM25 의 두 값(k1 · b) — 같은 말이 거듭 나온 것을 얼마나 더 치나 · 긴 글을 얼마나 깎나. 널리 쓰는 기본값이다


def scores(mails: Sequence[Sequence[tuple[float, str]]], words: Sequence[str]) -> list[float]:
    """메일마다의 점수 — 글과 말은 부르는 쪽이 같은 꼴(띄어쓰기 · 대소문자)로 맞춰 준다."""
    sizes = [sum(len(text) for _, text in fields) for fields in mails]
    usual = sum(sizes) / len(sizes) if any(sizes) else 1
    got = [0.0] * len(mails)
    for word in words:
        hits = [sum(weight * text.count(word) for weight, text in fields) for fields in mails]
        holding = sum(h > 0 for h in hits)
        rare = math.log(1 + (len(mails) - holding + 0.5) / (holding + 0.5))
        for i, h in enumerate(hits):
            got[i] += rare * h * (REPEAT + 1) / (h + REPEAT * (1 - LENGTH + LENGTH * sizes[i] / usual))
    return got
