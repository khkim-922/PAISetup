"""표본 — 받은 오류를 다시 던진다."""


def loud(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as exc:
        raise RuntimeError(f"못 읽었다: {path}") from exc


def picked(data: dict) -> list:
    return data["items"]
