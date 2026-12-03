#!/bin/sh
# 표본 — loop_b.sh 와 서로 띄우는 고리의 한쪽(깊이를 넘기면 멈춘다).
depth="${1:-0}"
[ "$depth" -lt 1 ] && sh "$(dirname "$0")/loop_b.sh" "$((depth + 1))"
exit 0
