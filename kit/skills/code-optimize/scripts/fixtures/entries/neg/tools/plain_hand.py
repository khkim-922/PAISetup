"""표본 — 도움말이 앞서고 모르는 플래그를 거절하는 손(글을 찍는다)."""
import argparse


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    print(a.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
