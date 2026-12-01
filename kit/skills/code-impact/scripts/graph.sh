#!/bin/sh
# 코드 그래프의 손 — graphify 를 지금 저장소의 뿌리에서, 정해 둔 판으로, LLM 과 질의 기록 없이 부르고, 끝나면 다음 걸음을 한 줄로 낸다.
# 판 번호와 환경은 이 한 자리만 든다.
#
# 부르는 꼴:  graph.sh update .                    그래프를 지금 트리에 맞춘다(뿌리의 graphify-out/ · 처음은 몇십 초, 그 뒤로는 고친 파일만)
#             graph.sh explain <이름|id|경로::이름()>   노드 하나와 그 이웃 · 붙은 근거 주석
#             graph.sh affected <id|경로::이름()> [--depth N]   그 노드에 기대는 자리(기본 깊이 2)
# 내는 것:    graphify 의 출력 그대로, 그 뒤에 「다음: …」 한 줄. 종료 값은 graphify 의 것 — 0 답 · 3 이름이 여러 파일에 겹침 · 4 노드 없음,
#             그리고 5 그래프를 못 채웠다 · 1 uv 가 없다
# update 는 graphify 가 그래프를 지은 바로 뒤에 곁의 graph_fill.py 로 파이썬 부름을 채운다 — 빠진 곁 모듈 부름을 더하고 지역 이름을
#   남의 함수로 이은 간선을 걷는다. 무엇을 채우고 무엇을 안 채우나는 그 파일 머리말이 든다.
#
# GRAPHIFY_BACKEND=none — 묶음 이름 짓기가 `claude -p` 같은 LLM 을 부르지 않게 한다.
# GRAPHIFY_QUERY_LOG_DISABLE=1 — 물음을 홈의 기록 파일에 남기지 않는다.
# PYTHONUTF8=1 — 한국어 이름 · 주석을 윈도 콘솔 코드 페이지로 찍다 죽지 않게 한다.
# 빌린 자리 — mail-secretary `.claude/skills/code-impact/scripts/graph.sh` @ 21e97039.
set -u
VERSION=0.9.103

case "${1:-}" in
  ''|-h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
esac

command -v uv >/dev/null 2>&1 || {
  echo "uv 가 없다 — 코드 그래프는 uv 로 정해 둔 판의 graphify 를 받아 돈다. 다음: 설치(PAI Setup)를 한 번 더 돌리거나 uv 를 깐 뒤 같은 명령을 다시 부른다" >&2
  exit 1
}
FILL="$(cd "$(dirname "$0")" && pwd)/graph_fill.py"
cd "$(git rev-parse --show-toplevel)" || exit 1
export GRAPHIFY_BACKEND=none GRAPHIFY_QUERY_LOG_DISABLE=1 PYTHONUTF8=1
GRAPH=graphify-out/graph.json

if [ "$1" = affected ]; then
  # affected 는 간선의 표시를 안 찍는다 — 채운 간선으로 닿은 줄은 채우기 손이 줄 끝에 표시를 붙인다. 붙이기가 죽으면 원래 출력을 낸다.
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
  echo "다음: explain 으로 고칠 노드를 고른다 — 채움 $filled. 채움은 파이썬만이고(자바스크립트 · PowerShell · 셸은 graphify 가 이은 그대로) 걷은 간선은 graphify-out/graph-fill.json 이 든다"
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
