"""표본 — 맨 위 상수에 든 파일 이름을 `spec_from_file_location` 의 자리 인자에 바로 대어 곁의 손 dash-hand 를 싣는 손."""
import importlib.util
from pathlib import Path

BODY_FILE = "dash-hand.py"


def main() -> int:
    spec = importlib.util.spec_from_file_location("dash_hand", Path(__file__).resolve().parent / BODY_FILE)
    body = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(body)
    return body.main()


if __name__ == "__main__":
    raise SystemExit(main())
