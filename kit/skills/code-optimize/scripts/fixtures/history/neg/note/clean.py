"""표본 — 지금 꼴의 주석만 든 모듈."""
STAMP = "2000-01-01"
COLOR = "#000"  # 색 값은 background 에 쓴다 #000


def value() -> int:
    # 값 하나를 돌려준다
    return len(STAMP + COLOR)
