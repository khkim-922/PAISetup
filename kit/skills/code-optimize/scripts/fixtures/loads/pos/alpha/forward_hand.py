"""표본 — 싣는 도우미(`load`)를 값으로 넘겨 남(`guarded`)이 부르게 해 곁의 손 dash-hand 를 싣는 손."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
DASH_FILE = "dash-hand.py"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def guarded(label, fn, *args):
    try:
        return fn(*args)
    except Exception:  # noqa: BLE001 — 표본: 실패를 이름과 함께 삼킨다
        print(label)
        return None


def main() -> int:
    dash = guarded("dash-load", load, "dash_hand", DASH_FILE)
    return dash.main() if dash else 1


if __name__ == "__main__":
    raise SystemExit(main())
