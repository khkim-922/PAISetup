"""표본 — 지금 꼴의 주석만 든 모듈."""
STAMP = "2000-01-01"
COLOR = "#000"  # 색 값은 background 에 쓴다 #000
EDGE = "1px solid #222"  # 테두리 border: 1px solid #222 · 글자 color:#333


def value() -> int:
    # 값 하나를 돌려준다 — U+0085 · 0x0123 · 배율 1.0250 은 번호가 아니다
    return len(STAMP + COLOR + EDGE)
