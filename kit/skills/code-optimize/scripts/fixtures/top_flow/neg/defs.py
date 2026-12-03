"""표본 — 정의 · 싣기 · 머리 글만 든 모듈."""
import sys


def double(n: int) -> int:
    return n * 2


class Box:
    def size(self) -> int:
        return len(sys.argv)
