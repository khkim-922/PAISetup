"""표본 — 함수 안 변수에 담은 경로로 곁의 손을 싣는 손. `load_dash` 는 맨 위 상수에 든 이름을 변수에 담아 dash-hand 를 싣고,
`load_beside` 는 hand_a 를 가리키는 변수에서 `with_name` 의 글로 hand_b 를 싣는다 — 실리는 것은 hand_b 이고 hand_a 가 아니다."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
DASH_FILE = "dash-hand.py"
NOTE_FILE = "hand_a.py"


def load_dash():
    path = HERE / DASH_FILE
    spec = importlib.util.spec_from_file_location("dash_hand", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_beside():
    note = HERE / NOTE_FILE
    spec = importlib.util.spec_from_file_location("hand_b", note.with_name("hand_b.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    return load_dash().main() + load_beside().main()


if __name__ == "__main__":
    raise SystemExit(main())
