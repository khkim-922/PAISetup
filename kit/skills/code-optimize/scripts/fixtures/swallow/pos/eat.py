"""표본 — 오류를 삼키는 세 꼴."""
import os


def read_or_none(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        pass
    return None


def numbers(items: list[str]) -> list[int]:
    out = []
    for item in items:
        try:
            out.append(int(item))
        except Exception:
            continue
    return out


def quiet_remove(path: str) -> None:
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
