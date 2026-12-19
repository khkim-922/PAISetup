"""표본 — 맨 위 상수에 든 파일 이름을 도우미(`load`)에 넘겨 곁의 손 dash-hand 를 싣는 손. 같은 꼴의 상수 NOTE_FILE 은 싣는 부름이
아닌 자리에만 서서 싣기가 아니다."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
DASH_FILE = "dash-hand.py"
NOTE_FILE = "hand_a.py"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    shown = str(NOTE_FILE)
    return load("dash_hand", DASH_FILE).main() + len(shown)


if __name__ == "__main__":
    raise SystemExit(main())
