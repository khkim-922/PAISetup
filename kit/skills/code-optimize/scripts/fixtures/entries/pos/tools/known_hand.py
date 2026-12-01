"""표본 — parse_known_args 의 남은 것을 _ 로 버리는 손."""
import argparse


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="")
    a, _ = ap.parse_known_args()
    print(a.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
