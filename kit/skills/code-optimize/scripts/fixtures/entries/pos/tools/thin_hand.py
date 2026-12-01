"""표본 — 실은 모듈의 끝 함수로 JSON 을 찍는데 argparse 오류를 안 돌려 받는 손."""
import argparse

from answer import finish


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    a = ap.parse_args()
    return finish({"name": a.name})


if __name__ == "__main__":
    raise SystemExit(main())
