#!/bin/sh
# 표본 — 앞쪽 case 의 *) 는 값을 받지만, 인자 가르기의 -*) 가 모르는 플래그를 exit 2 로 거절한다.
case "$1" in
  start) mode=start ;;
  *) mode=other ;;
esac
while [ "$#" -gt 0 ]; do
  case "$1" in
    --list) list=1 ;;
    -*) echo "? 모르는 인자: $1" >&2; exit 2 ;;
    *) name=$1 ;;
  esac
  shift
done
echo "$mode $list $name"
