#!/bin/sh
# 표본 — twin_sh_b.sh 와 같은 몸을 든다.
summarize() {
    total=0
    worst=""
    for item in "$@"; do
        count=${item#*=}
        total=$((total + count))
        if [ -z "$worst" ] || [ "$count" -gt "${worst#*=}" ]; then
            worst=$item
        fi
    done
    printf 'total=%s worst=%s\n' "$total" "$worst"
}

summarize "a=1" "b=3" "c=2"
