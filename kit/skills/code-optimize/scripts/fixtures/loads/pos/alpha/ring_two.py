"""표본 — ring_one 과 서로 싣는 고리의 다른 쪽(함수 안에서 싣는다)."""


def second() -> str:
    import ring_one
    return ring_one.__name__
