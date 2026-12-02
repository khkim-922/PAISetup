# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 파일로 재는 자 둘 — 배선이 섰나 · venv 가 닿나 ─────────────────────────────────
#    `--needs-install` 과 진단 단계가 같은 것을 묻는다 — 자를 두 벌 두면 한쪽만 고쳐져 같은 저장소를 놓고 두 자리가
#    다르게 말한다. 둘 다 읽기만 한다 — 재는 갈래가 상태를 바꾸면 판정이 늘 초록이 된다(`--check` 가
#    `wire_commit_hooks` 를 안 부르는 것과 같은 규율). 파이썬을 안 띄워, 해석기를 고르기(`py_resolve`) 전에 끝나는
#    `--needs-install` 이 쓸 수 있다.
hooks_wired() {  # 0 이면 이 저장소의 .githooks 로 배선돼 있다. 걸린 글자는 HOOKS_PATH 가 든다
  HOOKS_PATH="$(git -C "$PROJECT_DIR" config core.hooksPath 2>/dev/null)"
  [ -d "$PROJECT_DIR/.githooks" ] || return 1
  # 글자 일치가 아니라 자리 일치다 — 절대경로(`C:/…/.githooks`)로 걸어 둔 저장소도 같은 폴더를 가리키면 배선된 것이다.
  case "$HOOKS_PATH" in
    .githooks|./.githooks) return 0 ;;
    "") return 1 ;;
    *) _hw_here="$(cd "$PROJECT_DIR" 2>/dev/null && cd "$HOOKS_PATH" 2>/dev/null && pwd -P)"
       [ -n "$_hw_here" ] || return 1
       _hw_want="$(cd "$PROJECT_DIR/.githooks" && pwd -P)"
       [ "$_hw_here" = "$_hw_want" ] && return 0
       # 설정 저장소의 원본 `.githooks` 를 바로 가리켜도 배선된 것이다 — 원본 게이트는 제 자리를
       #   기준으로 서서, 저장소의 선언과 조각을 먼저 쓰고 없는 것만 제 곁에서 찾는다.
       # 설정 저장소가 어디냐는 준비 단계의 CONFIG_ROOT 한 자리가 든다 — 그 표지를 여기 또 적지 않는다.
       [ -n "$CONFIG_ROOT" ] &&
         [ "$_hw_here" = "$(cd "$CONFIG_ROOT/.githooks" 2>/dev/null && pwd -P)" ] ;;
  esac
}

# venv_ready — 0 이면 venv 에 pip 이 있다.
# ⚠ venv 는 폴더가 서 있나가 아니라 pip 이 닿나로 잰다. `python -m venv` 는 트리를 만들고 해석기를 복사한 뒤에 pip 을
#   깐다 — 그 마지막 걸음만 져도 폴더가 남아, 존재로 물으면 반쯤 선 venv 가 「있다」로 읽히고 다시 깔아도 안 낫는다
#   (만들기를 건너뛰고, 의존성 칸도 조용히 지나가고, 실패는 한 줄도 안 남는다).
venv_ready() { [ -x "$VENV_BIN/pip" ] || [ -f "$VENV_BIN/pip.exe" ]; }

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

