"""표본 — py_two 와 서로 싣는 파이썬 고리의 한쪽(이 손가락의 몫이 아니다)."""
import py_two


def first() -> str:
    return py_two.second()
