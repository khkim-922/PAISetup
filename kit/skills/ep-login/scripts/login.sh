#!/usr/bin/env bash
# 대화에서 치는 로그인 명령의 껍데기로, 곁의 `ep_login.js` 를 그대로 부르기만 하고 여기서 정해지는 동작은 없다.
# 인자 · 종료 값은 그대로 넘긴다 — 뜻은 그 파일 머리말 「내는 것」이 든다.
#     bash login.sh [세션 파일] [domino] [ecm] [--profile <폴더>]
set -u
exec node "$(cd "$(dirname "$0")" && pwd)/ep_login.js" "$@"
