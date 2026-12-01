"""표본 — 바탕 파서가 인자 오류를 받아 JSON 약속을 지키는 손."""
import json

from base import base_parser


def main() -> int:
    ap = base_parser("based_hand")
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    print(json.dumps({"name": a.name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
