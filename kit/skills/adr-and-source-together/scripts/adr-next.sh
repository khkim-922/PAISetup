#!/bin/sh
# 다음 결정 번호와 파일 이름을 낸다.
#
# 결정 폴더의 NNNN-*.md 에서 다음 번호를 잡는다 — 작업 트리와 origin 기본 브랜치의 같은 폴더 양쪽에서.
# 병행 세션이 원격을 재기 전에 같은 번호를 먼저 쓰는 일을 막으려고 원격까지 본다 — origin 이 있으면 fetch 하고,
# fetch 가 실패하면 알리고 로컬이 가진 것으로 계속한다.
#
# 사용:  adr-next.sh <결정 폴더> [<제목-대시로-이어붙인>]
#
# 읽는 것: NNNN-*.md — 작업 트리의 결정 폴더와 origin 기본 브랜치(origin/HEAD, 없으면 origin/main)의 같은 폴더
set -eu

usage() {
    printf '사용: adr-next.sh <결정 폴더> [<제목-대시로-이어붙인>]\n' >&2
    exit 2
}

DIR="${1:-}"
TITLE="${2:-}"
[ -n "$DIR" ] || usage
[ -d "$DIR" ] || usage

# origin 이 있으면 원격 기본 브랜치를 받는다 — 저장소가 아니거나 origin 이 없으면 건너뛴다
if git -C "$DIR" remote get-url origin >/dev/null 2>&1; then
    git -C "$DIR" fetch -q origin || printf '⚠ fetch origin 실패 — 로컬이 가진 것만으로 번호를 낸다\n' >&2
fi

# origin 기본 브랜치 — origin/HEAD 가 없으면 origin/main, 그것도 없으면 원격 것 없이 로컬만 잰다
REF=''
if git -C "$DIR" show-ref --verify --quiet refs/remotes/origin/HEAD 2>/dev/null; then
    REF=refs/remotes/origin/HEAD
elif git -C "$DIR" show-ref --verify --quiet refs/remotes/origin/main 2>/dev/null; then
    REF=refs/remotes/origin/main
fi

max=0
# ⚠ 번호는 앞에 1 을 붙여 십진수로 읽는다(`0334` → `10334 - 10000`) — 셸의 정수 셈은 앞머리 0 을 팔진수로 읽고(`0334` → 220), `10#` 꼴은 bash 에만 있다
# 작업 트리 — 네 자리 번호로 시작하는 파일만
for f in "$DIR"/[0-9][0-9][0-9][0-9]-*.md; do
    [ -e "$f" ] || continue
    b="${f##*/}"
    d=1${b%%-*}; n=$((d - 10000))
    if [ "$n" -gt "$max" ]; then max="$n"; fi
done
# origin 기본 브랜치의 같은 폴더
if [ -n "$REF" ]; then
    while IFS= read -r b; do
        case "$b" in
            [0-9][0-9][0-9][0-9]-*.md)
                d=1${b%%-*}; n=$((d - 10000))
                if [ "$n" -gt "$max" ]; then max="$n"; fi
                ;;
        esac
    done <<EOF
$(git -C "$DIR" -c core.quotepath=false ls-tree --name-only "$REF" -- . 2>/dev/null || true)
EOF
fi

next=$((max + 1))
if [ -n "$TITLE" ]; then
    name="$(printf '%04d-%s.md' "$next" "$TITLE")"
    # ⚠ 글자 수는 UTF-8 의 이어지는 바이트(0x80–0xBF)를 빼고 센다 — `${#name}` · `wc -m` 은 로캘이 비었거나 dash 면 바이트를 세어 한글 한 자를 3 으로 잡는다
    len=$(printf '%s' "$name" | LC_ALL=C tr -d '\200-\277' | wc -c | tr -d ' ')
    if [ "$len" -gt 180 ]; then
        printf '파일 이름이 %d 자다 — 180 자 안으로 줄인다(윈도 경로 한도)\n' "$len" >&2
        exit 2
    fi
    printf '%s\n' "$name"
else
    printf '%04d\n' "$next"
fi