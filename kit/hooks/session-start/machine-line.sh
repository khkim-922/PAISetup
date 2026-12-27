# shellcheck disable=SC2034,SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 이 PC 한 줄 — 여기가 어느 자리이고 얼마나 나를 수 있나를 세션에 싣는다 ──
#    재는 손과 글은 맡기기 스킬의 `scripts/machine.py` 하나다(맡길 곳 조회와 같은 손). 여기는 그것을 띄우고 받아 찍기만 한다.
#    둘로 가른다 — 세션 단계의 첫머리에서 곁에 띄우고(`machine_line_start`) 끝에서 받는다(`machine_line_put`). 재는 동안 단계의 다른
#    일이 돌아 파이썬이 뜨는 시간을 세션이 따로 안 기다린다.
#    받는 것 — `_body_dir` · `PY_CMD` · `OS`(진짜 해석기 고르기 `py_resolve` 가 읽는다). 고른 이름은 곁의 셸 안에만 선다
MACHINE_LINE_WAIT_S=3   # 단계의 일이 다 끝난 뒤에도 답이 없을 때 더 기다리는 끝(초) — 세션은 이 줄에 안 걸린다
machine_line_start() {  # 늘 0 — 재는 손이 없으면(맡기기 스킬을 안 깐 PC) 아무것도 안 띄운다
  MACHINE_PY=''
  for _mlp in "$_body_dir/../skills" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"; do
    [ -f "$_mlp/agent-envelope/scripts/machine.py" ] && { MACHINE_PY="$_mlp/agent-envelope/scripts/machine.py"; break; }
  done
  [ -n "$MACHINE_PY" ] || return 0
  exec 8< <(
    exec 2>/dev/null </dev/null
    # 진 실행의 출력은 버린다 — 스토어 껍데기는 제 이름 한 줄을 찍고 진다
    _mlo="$("$PY_CMD" -I -X utf8 "$MACHINE_PY")" || { py_resolve; _mlo="$("$PY_CMD" -I -X utf8 "$MACHINE_PY")"; }
    printf '%s\n' "$_mlo"
  )
}

machine_line_put() {  # 늘 0 — 잰 한 줄, 못 쟀으면 못 쟀다는 한 줄. 재는 손이 없던 판은 말이 없다
  [ -n "$MACHINE_PY" ] || return 0
  _mll=''
  IFS= read -r -t "$MACHINE_LINE_WAIT_S" -u 8 _mll
  exec 8<&-
  case "$_mll" in
    '이 PC — '*) printf '%s\n' "${_mll%$'\r'}" ;;
    *) echo "이 PC — 자리 · 코어 · 메모리를 못 쟀다. 나란히 돌릴 일을 정하기 전에 직접 잰다" ;;
  esac
}
