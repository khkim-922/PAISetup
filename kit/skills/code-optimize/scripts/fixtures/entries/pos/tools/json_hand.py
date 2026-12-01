"""표본 — JSON 을 찍는데 argparse 오류를 안 돌려 받는 손."""
import argparse
import json


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    a = ap.parse_args()
    print(json.dumps({"name": a.name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
