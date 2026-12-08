# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 파이썬 판 자 — 선언(probe = python-version)이 바닥을 들면 이 자로 잰다 ──
py_num() {  # py_num <해석기> — 3.13 → 313. 못 부르면 빈 값
  "$1" -c 'import sys; print(sys.version_info[0] * 100 + sys.version_info[1])' 2>/dev/null
}

ver_num() {  # ver_num <"3.12"> — 선언의 바닥 문자열을 같은 자로. 모양이 아니면 0
  case "$1" in
    *.*) _ma="${1%%.*}"; _mi="${1#*.}"; _mi="${_mi%%.*}"
         case "$_ma$_mi" in ''|*[!0-9]*) echo 0 ;; *) echo $(( _ma * 100 + _mi )) ;; esac ;;
    *) echo 0 ;;
  esac
}

# py_resolve — PY_CMD 를 진짜 해석기로 고쳐 세운다 · 늘 0. 부르는 자는 `py_ready` 하나다(파이썬이 한 번 뜬다).
# ⚠ 윈도우의 `python` 이름은 스토어 껍데기일 수 있다. PATH 앞의 `WindowsApps\python.exe` 는 스토어를 여는 자리표라
#   비대화에서 지고, 설치기가 같은 실행에서 파이썬을 막 깔았어도 이 셸의 PATH 는 그 전 것이라 껍데기가 먼저 걸린다.
#   그래서 이름을 믿지 않고 한 번 불러 보고 진짜를 고른다: 이름 → `py -3` 런처(python.org · winget 설치가 등록한다) →
#   winget/python.org 가 두는 자리. 셋 다 지면 이름을 그대로 둔다 — 심는 자리가 그때 사유를 댄다.
py_resolve() {
  "$PY_CMD" -c '' >/dev/null 2>&1 && return 0
  [ "$OS" = windows ] || return 0
  if command -v py >/dev/null 2>&1 && py -3 -c '' >/dev/null 2>&1; then
    _pf="$(py -3 -c 'import sys; print(sys.executable)' 2>/dev/null)"
    [ -n "$_pf" ] && [ -x "$_pf" ] && { PY_CMD="$_pf"; return 0; }
  fi
  for _pf in "$LOCALAPPDATA"/Programs/Python/Python3*/python.exe; do
    [ -x "$_pf" ] && "$_pf" -c '' >/dev/null 2>&1 && { PY_CMD="$_pf"; return 0; }
  done
  return 0
}

# py_ready — 해석기를 한 실행에 한 번 고르고(`py_resolve`) PC 파이썬(`PC_PY`)을 그 답으로 굳힌다 · 늘 0.
#   세션(auto)은 파이썬을 쓰는 걸음 앞에서만 부른다 — 할 일이 없는 세션은 파이썬을 안 쓰므로 안 띄운다. 그 밖의 갈래는
#   「해석기와 처음 값」 단계가 바로 부른다.
#   ⚠ `PY_CMD` 를 바꾸는 걸음(설치의 「파이썬 축」) 앞에서 불려야 한다 — `PC_PY` 는 고른 그대로의 이름이라야 전역 파이썬
#     패키지를 깔고 재는 자리가 같다. 그래서 auto 는 설치로 넘기기 전에도 부른다.
py_ready() {
  [ -n "${PY_READY:-}" ] && return 0
  PY_READY=1
  py_resolve
  PC_PY="$PY_CMD"
}
