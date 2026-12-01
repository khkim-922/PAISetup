"""표본 — 오류를 삼키는 꼴 셋."""


def quiet(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        pass
    return ""


def empty(path: str) -> list[str]:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().split()
    except OSError:
        return []


def picked(data: dict) -> list:
    return data.get("items") or []
