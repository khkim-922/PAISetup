#!/bin/sh
# 표본 — 도움말 · 모르는 인자 거절 · 어느 자리든 읽기를 갖춘 손.
while [ "$#" -gt 0 ]; do
  case "$1" in
    -h|--help) echo "usage: loop.sh [--name N]"; exit 0 ;;
    --name) name=$2; shift ;;
    *) echo "unknown: $1" >&2; exit 2 ;;
  esac
  shift
done
echo "$name"
