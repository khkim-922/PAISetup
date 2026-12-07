#!/bin/sh
# 코드 그래프의 손 — graphify 를 지금 저장소의 뿌리에서, 정해 둔 판으로, LLM 과 질의 기록 없이 부르고, 끝나면 다음 걸음을 한 줄로 낸다.
# 판 번호와 환경은 이 한 자리만 든다.
#
# 부르는 꼴:  graph.sh update .                    그래프를 지금 트리에 맞춘다(뿌리의 graphify-out/ · 처음은 몇십 초, 그 뒤로는 고친 파일만)
#             graph.sh explain <이름|id|경로::이름()>   노드 하나와 그 이웃 · 붙은 근거 주석
#             graph.sh affected <id|경로::이름()> [--depth N]   그 노드에 기대는 자리(기본 깊이 2)
#             graph.sh --check                     묶어 둔 판 뒤로 PyPI 에 새 판이 났나만 본다(아무것도 안 바꾼다)
#             graph.sh --probe <판>                커밋된 나무를 묶은 판과 그 판으로 따로 지어 잃은 부름을 댄다(0 없음 · 1 있음 · 2 못 쟀다)
# 내는 것:    graphify 의 출력 그대로, 그 뒤에 「다음: …」 한 줄. 종료 값은 graphify 의 것 — 0 답 · 3 이름이 여러 파일에 겹침 · 4 노드 없음,
#             그리고 5 그래프를 못 채웠다 · 1 uv 가 없다. `--check` 는 0 새 판 없음 · 3 새 판 있음 · 2 못 물었다
# update 는 graphify 가 그래프를 지은 바로 뒤에 곁의 graph_fill.py 로 파이썬 부름을 채운다 — 빠진 곁 모듈 부름을 더하고 지역 이름을
#   남의 함수로 이은 간선을 걷는다. 무엇을 채우고 무엇을 안 채우나는 그 파일 머리말이 든다.
#
# GRAPHIFY_BACKEND=none — 묶음 이름 짓기가 `claude -p` 같은 LLM 을 부르지 않게 한다.
# GRAPHIFY_QUERY_LOG_DISABLE=1 — 물음을 홈의 기록 파일에 남기지 않는다.
# PYTHONUTF8=1 — 한국어 이름 · 주석을 윈도 콘솔 코드 페이지로 찍다 죽지 않게 한다.
# 빌린 자리 — mail-secretary `.claude/skills/code-impact/scripts/graph.sh` @ 21e97039.
set -u
VERSION=0.9.127
# 재 보고 안 쓰기로 한 판 — 까닭은 references/SOURCES.md 「판 고르기」. `--check` 는 PyPI 최신이 이 가운데 있으면 새 판으로 안 센다
SKIPPED="0.9.124"

case "${1:-}" in
  ''|-h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  --check)
    # 판을 올리면 「잰 값」(references/SOURCES.md)과 affected 줄의 꼴(graph_fill.py 의 AFFECTED_LINE)을 새 판으로 다시 잰 뒤 바꾼다
    python -X utf8 -I -c '
import json, sys, urllib.request
pinned, skipped = sys.argv[1], sys.argv[2].split()
try:
    latest = json.load(urllib.request.urlopen("https://pypi.org/pypi/graphifyy/json", timeout=20))["info"]["version"]
except Exception as e:
    print(f"PyPI 에 못 물었다 — {e}. 다음: 망이 닿는 자리에서 다시 부른다"); sys.exit(2)
key = lambda v: tuple(int(p) if p.isdigit() else 0 for p in v.split("."))
if key(latest) > key(pinned) and latest not in skipped:
    print(f"새 판이 있다 — 묶은 판 {pinned} · PyPI {latest}. 다음: graph.sh --probe {latest} 로 잃는 부름이 있나 잰다"); sys.exit(3)
note = f" (PyPI 최신 {latest} 은 재고 건너뛴 판)" if latest in skipped else ""
print(f"새 판 없음 — 묶은 판 {pinned}{note}")
' "$VERSION" "$SKIPPED"
    exit $? ;;
  --probe)
    # 지금 저장소의 커밋된 나무를 두 판으로 따로 지어 부름 간선을 견준다 — 기준은 묶은 판의 답이라 기대값을 손으로 안 적는다
    _new="${2:-}"
    [ -n "$_new" ] || { echo "새 판을 준다 — graph.sh --probe <판>"; exit 2; }
    command -v uv >/dev/null 2>&1 || { echo "uv 가 없다 — 못 쟀다"; exit 2; }
    _root="$(git rev-parse --show-toplevel)" || exit 2
    _box="$(mktemp -d)"; trap 'rm -rf "$_box"' EXIT
    export GRAPHIFY_BACKEND=none GRAPHIFY_QUERY_LOG_DISABLE=1 PYTHONUTF8=1
    for _v in "$VERSION" "$_new"; do
      mkdir -p "$_box/$_v" && git -C "$_root" archive HEAD | tar -x -C "$_box/$_v" && git -C "$_box/$_v" init -q \
        && (cd "$_box/$_v" && uv tool run --from "graphifyy==$_v" graphify update . >/dev/null 2>&1) \
        || { echo "graphifyy $_v 로 그래프를 못 지었다 — 못 쟀다"; exit 2; }
    done
    python -X utf8 -I "$(cd "$(dirname "$0")" && pwd)/version_diff.py" \
      "$_box/$VERSION/graphify-out/graph.json" "$_box/$_new/graphify-out/graph.json" "$VERSION" "$_new"
    _rc=$?
    case "$_rc" in
      0) echo "다음: 잃은 부름이 없다 — VERSION 을 $_new 로 올리고 update 로 그래프를 다시 짓는다" ;;
      1) echo "다음: 잃은 줄을 열어 새 판이 놓친 것인지 가른다 — 놓쳤으면 SKIPPED 에 $_new 를 넣고 references/SOURCES.md 「판 고르기」에 까닭을 적는다" ;;
    esac
    exit "$_rc" ;;
esac

command -v uv >/dev/null 2>&1 || {
  echo "uv 가 없다 — 코드 그래프는 uv 로 정해 둔 판의 graphify 를 받아 돈다. 다음: 설치(PAI Setup)를 한 번 더 돌리거나 uv 를 깐 뒤 같은 명령을 다시 부른다" >&2
  exit 1
}
FILL="$(cd "$(dirname "$0")" && pwd)/graph_fill.py"
cd "$(git rev-parse --show-toplevel)" || exit 1
export GRAPHIFY_BACKEND=none GRAPHIFY_QUERY_LOG_DISABLE=1 PYTHONUTF8=1
GRAPH=graphify-out/graph.json

# 그래프를 지은 판이 묶은 판과 다르면 처음부터 짓는다 — graphify 의 갱신은 바뀐 파일만 새 판으로 다시 읽어, 옛 판이 읽은 파일의
#   간선이 섞인 채 남는다. 판은 graphify 가 남기는 짓기 상태의 `epoch`(`v<판>-…`)가 든다.
if [ "$1" = update ] && [ -f graphify-out/.graphify_build_state.json ]; then
  _built="$(sed -n 's/.*"epoch": *"\(v[^-"]*\)[-"].*/\1/p' graphify-out/.graphify_build_state.json)"
  if [ "$_built" != "v$VERSION" ]; then
    echo "그래프를 지은 판(${_built:-모름})이 묶은 판 v$VERSION 과 달라 처음부터 짓는다"
    rm -rf graphify-out
  fi
fi

if [ "$1" = affected ]; then
  # affected 는 간선의 표시를 안 찍고 한 쌍에 첫 부름 줄만 낸다 — 채우기 손이 채운 간선의 줄 끝에 표시를 붙이고, 바로 부르는 파일마다
  #   그 파일의 다른 부름 줄을 단다. 붙이기가 죽으면 원래 출력을 낸다.
  out="$(uv tool run --from "graphifyy==$VERSION" graphify "$@")"
  code=$?
  [ -z "$out" ] || printf '%s\n' "$out" | python -X utf8 -I "$FILL" mark "$GRAPH" || printf '%s\n' "$out"
else
  uv tool run --from "graphifyy==$VERSION" graphify "$@"
  code=$?
fi

if [ "$1:$code" = update:0 ]; then
  filled="$(python -X utf8 -I "$FILL" fill "$GRAPH")" || {
    echo "그래프를 못 채웠다 — graph.json 은 채우지 않은 판이다(곁 모듈 부름이 빠지거나 앞 판에 채운 간선이 INFERRED 로 남았고, 지역 이름으로 지어낸 간선이 섞였다). 위 줄의 까닭을 풀고 update 를 다시 돌린다" >&2
    exit 5
  }
  echo "다음: explain 으로 고칠 노드를 고른다 — 채움 $filled. 채움은 파이썬 부름과 파일 싣기로 읽힌 파워셸 점 부름이고(자바스크립트 · 셸은 graphify 가 이은 그대로) 걷은 간선은 graphify-out/graph-fill.json 이 든다"
fi

case "$1:$code" in
  explain:0|affected:0)
    echo "다음: 나온 자리를 연다 — INFERRED 간선은 이름으로 이은 짐작이고 FILLED 는 소스의 구문 나무로 채운 부름이다. 이름 붙은 값 · 문자열 열쇠 · 표의 줄은 그래프 밖이니 rg -w 로 메운다" ;;
  *:3)
    echo "다음: 위 후보 가운데 고칠 그 파일을 골라 '<경로>::<이름>()' 이나 id 로 다시 묻는다" ;;
  *:4)
    echo "다음: 그래프가 모르는 이름이다 — 모듈 수준 값 · 문자열 열쇠 · 표의 줄 · 프롬프트 파일이면 rg -w <이름> 으로 찾고, 함수 · 클래스면 update 를 먼저 돌린다" ;;
esac
exit "$code"
