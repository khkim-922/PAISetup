"""표본 — 함수 밖에서 돌며 찍는 스크립트."""
import sys


def double(n: int) -> int:
    return n * 2


total = 0
for arg in sys.argv[1:]:
    total += double(int(arg))
print(total)
