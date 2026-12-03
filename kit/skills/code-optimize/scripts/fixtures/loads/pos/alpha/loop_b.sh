#!/bin/sh
# 표본 — loop_a.sh 와 서로 띄우는 고리의 다른 쪽(깊이를 넘기면 멈춘다).
depth="${1:-0}"
[ "$depth" -lt 1 ] && sh "$(dirname "$0")/loop_a.sh" "$((depth + 1))"
exit 0
