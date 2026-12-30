#!/bin/sh
# 코드 그래프를 지금 나무에 맞추고(update) · 함수 하나의 이웃을 보이고(explain) · 고치면 닿는 자리를 대고(affected) · graphify 새 판이 잃는 부름을 재는(--probe) 명령으로, 쓰는 graphify 판과 답 끝에 붙는 「다음:」
# 줄의 말이 여기서 정해진다. 판 번호와 환경은 이 한 자리만 든다.
#
# 부르는 꼴:  graph.sh update .                    그래프를 지금 트리에 맞춘다(뿌리의 graphify-out/ · 처음은 몇십 초, 그 뒤로는 고친 파일만)
#             graph.sh explain <이름|id|경로::이름()>   노드 하나와 그 이웃 · 붙은 근거 주석
#             graph.sh affected <id|경로::이름()> [--depth N]   그 노드에 기대는 자리(기본 깊이 2)
#             graph.sh --check                     묶어 둔 판 뒤로 PyPI 에 새 판이 났나만 본다(아무것도 안 바꾼다)
#             graph.sh --probe <판>                커밋된 나무를 묶은 판과 그 판으로 따로 지어 잃은 부름을 댄다(0 없음 · 1 있음 · 2 못 쟀다)
# 내는 것:    graphify 의 출력 그대로, 그 뒤에 「다음: …」 한 줄. 종료 값은 graphify 의 것 — 0 답 · 3 이름이 여러 파일에 겹침 · 4 노드 없음,
#             그리고 5 그래프를 못 채웠다 · 1 uv 가 없다. `--check` 는 0 새 판 없음 · 3 새 판 있음 · 2 못 물었다
# update 는 graphify 가 그래프를 지은 바로 뒤에 곁의 graph_fill.py 로 파이썬 · 파워셸 · 셸 · 자바스크립트 부름을 채운다 — 빠진 부름을
#   더하고 지역 이름이나 같은 이름의 남의 함수로 이은 간선을 걷는다. 자바스크립트는 페이지(HTML 이 싣는 고전 스크립트 · 안쪽
#   <script>)의 전역 · 화면 검사가 페이지 안에서 부르는 이름(check_calls) · fetch 가 닿는 서버의 손(http_calls)까지 잇는다.
#   채움도 못 잇는 부름은 explain · affected 의 다음 줄이 댄다.
# update 는 graphify 를 띄우기 전에 나무의 상태를 잡아 채운 뒤 맞춘 상태로 세우고, explain · affected 는 답 앞에 그래프가 지금 나무보다
#   낡았나를 곁의 graph_age.py 로 재어 낡았으면 그 한 줄을 먼저 낸다.
#
# GRAPHIFY_BACKEND=none — 묶음 이름 짓기가 `claude -p` 같은 LLM 을 부르지 않게 한다.
# GRAPHIFY_QUERY_LOG_DISABLE=1 — 물음을 홈의 기록 파일에 남기지 않는다.
# PYTHONUTF8=1 — 한국어 이름 · 주석을 윈도 콘솔 코드 페이지로 찍다 죽지 않게 한다.
set -u
VERSION=0.9.132
# 재 보고 안 쓰기로 한 판 — 까닭은 references/SOURCES.md 「판 고르기」. `--check` 는 PyPI 최신이 이 가운데 있으면 새 판으로 안 센다
SKIPPED="0.9.124 0.9.133 0.9.134 0.9.136 0.9.137 0.9.138"

case "${1:-}" in
  ''|-h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  --check)
    # 판에 묶이는 값(affected 줄의 꼴 따위)이 있다 — 올리는 차례는 references/SOURCES.md 「판 고르기」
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
HERE="$(cd "$(dirname "$0")" && pwd)"
FILL="$HERE/graph_fill.py"
AGE="$HERE/graph_age.py"
cd "$(git rev-parse --show-toplevel)" || exit 1
export GRAPHIFY_BACKEND=none GRAPHIFY_QUERY_LOG_DISABLE=1 PYTHONUTF8=1
GRAPH=graphify-out/graph.json
# 그래프 밖 — 노드가 아니거나 그것을 읽는 코드로 가는 간선이 없는 것. 찾는 법은 숨은 폴더(.claude/ 따위)까지 보는 rg 다
OUTSIDE="모듈 수준 값(상수 · 설정 열쇠 · 환경변수 이름) · 표 · 선언 · 설정 파일의 줄 · 문자열로 읽는 것(프롬프트 · 데이터 파일 · 객체의 필드) · 다른 프로세스가 쪼개 읽는 출력 줄의 꼴 · 결정 기록 인용"
RG="rg --hidden -w <이름>(--hidden 을 빼면 .claude/ 같은 숨은 폴더를 건너뛴다)"

# 그래프를 지은 판이 묶은 판과 다르면 처음부터 짓는다 — graphify 의 갱신은 바뀐 파일만 새 판으로 다시 읽어, 옛 판이 읽은 파일의
#   간선이 섞인 채 남는다. 판은 graphify 가 남기는 짓기 상태의 `epoch`(`v<판>-…`)가 든다.
if [ "$1" = update ] && [ -f graphify-out/.graphify_build_state.json ]; then
  _built="$(sed -n 's/.*"epoch": *"\(v[^-"]*\)[-"].*/\1/p' graphify-out/.graphify_build_state.json)"
  if [ "$_built" != "v$VERSION" ]; then
    echo "그래프를 지은 판(${_built:-모름})이 묶은 판 v$VERSION 과 달라 처음부터 짓는다"
    rm -rf graphify-out
  fi
fi

case "$1" in
  explain|affected) python -X utf8 -I "$AGE" "$GRAPH" ;;
  update) python -X utf8 -I "$AGE" --begin "$GRAPH" ;;
esac

if [ "$1" = affected ]; then
  # affected 가 걷는 관계는 graphify 의 기본에 채움이 다는 관계(graph_shape.CALL_RELATIONS 의 검사 · 문)를 더한 것이다 — 기본은 그 판의
  #   graphify 가 든다. 부르는 쪽이 --relation 을 주면 그대로 둔다.
  case " $* " in
    *" --relation"*) ;;
    *)
      _rels="$(uv tool run --from "graphifyy==$VERSION" python -I -c '
import sys
sys.path.insert(0, sys.argv[1])
from graphify.affected import DEFAULT_AFFECTED_RELATIONS
from graph_shape import CALL_RELATIONS
print(" ".join(f"--relation={r}" for r in dict.fromkeys((*DEFAULT_AFFECTED_RELATIONS, *CALL_RELATIONS))))
' "$HERE")"
      [ -n "$_rels" ] || echo "affected 에 검사 · 문 관계(check_calls · http_calls)를 못 더했다 — graphify 의 기본 관계만 걷는다. 다음: references/SOURCES.md 「판 고르기」 4 의 DEFAULT_AFFECTED_RELATIONS 를 이 판에서 다시 잰다" >&2
      # shellcheck disable=SC2086 # 관계 이름은 빈칸 없는 낱말이다 — 낱말로 갈라 인자로 붙인다
      set -- "$@" $_rels ;;
  esac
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
    echo "그래프를 못 채웠다 — graph.json 은 채우지 않은 판이다(곁 모듈 · 파워셸 · 셸 · 자바스크립트 부름이 빠지거나 앞 판에 채운 간선이 INFERRED 로 남았고, 지역 이름으로 지어낸 간선이 섞였다). 위 줄의 까닭을 풀고 update 를 다시 돌린다" >&2
    exit 5
  }
  python -X utf8 -I "$AGE" --stamp "$GRAPH"
  echo "다음: explain 으로 고칠 노드를 고른다 — 채움 $filled. 채움은 파이썬 · 파워셸 · 셸 · 자바스크립트 부름이고(자바스크립트는 페이지의 전역 · 화면 검사의 check_calls · fetch 의 http_calls 까지) 걷은 간선은 graphify-out/graph-fill.json 이 든다"
  git check-ignore -q "$GRAPH" ||
    echo "graphify-out/ 이 이 저장소의 git 무시 목록에 없다 — 다음: 사람에게 한 줄로 알리고 .gitignore 에 graphify-out/ 을 더한다(지은 그래프는 수십 MB 이고 지금 나무에서 언제든 다시 짓는다)"
fi

case "$1:$code" in
  explain:0|affected:0)
    echo "다음: 나온 자리를 줄 번호로 연다 — FILLED 는 소스의 구문 나무로 채운 부름이다. INFERRED 간선과 결정 문서에서 코드로 이은 간선은 이름이 같아 잘못 이었을 수 있고, 파워셸은 함수 밖 몸통의 부름을 엉뚱한 함수의 부름으로 붙일 때가 있어 함수 이름이 아니라 줄로 연다. 채움도 못 잇는 부름($(python -X utf8 -I "$FILL" gaps))으로 불리는 자리와 그래프 밖($OUTSIDE)은 $RG 로 메운다" ;;
  *:3)
    echo "다음: 위 후보 가운데 고칠 그 파일을 골라 '<경로>::<이름>()' 이나 id 로 다시 묻는다" ;;
  *:4)
    echo "다음: 그래프가 모르는 이름이다 — 그래프 밖($OUTSIDE)이면 $RG 로 찾고, 함수 · 클래스면 update 를 먼저 돌린다" ;;
esac
exit "$code"
