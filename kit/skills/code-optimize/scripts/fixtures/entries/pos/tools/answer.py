"""표본 — 답을 JSON 으로 짓고 표준 출력에 쓰는 끝 함수를 내주는 모듈."""
import json
import sys


def answer_bytes(result: dict) -> bytes:
    return (json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8")


def print_answer(result: dict) -> None:
    data = answer_bytes(result)
    raw = getattr(sys.stdout, "buffer", None)
    raw.write(data)


def finish(result: dict) -> int:
    print_answer(result)
    return 0
