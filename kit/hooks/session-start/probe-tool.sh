# ── 프로브 — 유한 갈래, 전부 실행형. 새 갈래가 필요할 때만 이 함수가 는다. 0 이면 닿는다 ──
#    npx --yes 는 갈래가 아니다 — 설치법과 도달 판정을 섞어 제3의 상태를 만든다.
#    실행 갈래의 인자는 기본 --version 이되 선언의 probe-arg 가 덮는다 — 인자를 받고도 멈추지 않는 도구가 있다(--version
#    을 받고 저장소 전체를 린트한다).
#    npm 이 깐 도구는 PATH 로 부르지 않는다. `npm install -g` 는 실행파일 앞에 셸 래퍼를 하나 더 깔고, 래퍼는 제 안에서
#    경로를 풀려고 보조 프로세스 몇을 띄운 뒤에야 node 를 부른다 — 프로세스 생성이 비싼 자리(가상 데스크톱 · 실시간 검사가
#    끼는 파일시스템)에서는 같은 패키지가 열 배 넘게 느리다. 그리고 여기서 묻는 것은 「이 이름이 PATH 에서 풀려 도나」가
#    아니라 「이 도구가 기계에 서 있나」라, 사는 자리가 `npm root -g` 한 곳인 npm 것은 그 자리에 대고 묻는 쪽이 뜻이 더
#    곧다(`probe_global` 의 node-resolvable 갈래와 같은 판단).
#    npm 패키지 이름은 인자로 받는다 — 밖의 변수를 훔쳐보면 새로 부르는 자가 그 칸을 빈 채 조용히 지나간다. 빈 값은 「npm 이
#    깐 것이 아니다」라 PATH 에서 실행해 잰다(단일 실행파일로 받은 도구 — 래퍼가 없어 애초에 빠르다).
probe_tool() {  # probe_tool <갈래> <대상> <npm패키지|빈값> [인자…]
  _k="$1"; _tg="$2"; _knp="$3"; shift 3
  # 진단이 묶어 물은 답이 있으면 그것이다(`probe_batch`).
  [ -z "$_PB_ON" ] || [ -z "${_PB["$_k:$_tg"]+x}" ] || return "${_PB["$_k:$_tg"]}"
  [ $# -gt 0 ] || set -- --version
  case "$_k" in
    exec-on-path)      if [ -n "$_knp" ]; then
                         # ⚠ 판 떼기는 첫 글자 뒤의 `@` 만 문다(`probe_pin` 과 같은 꼴). 그냥 `%@*` 면 판 없는
                         #   스코프 패키지(`@scope/name`)가 통째로 지워져 npm 전역 뿌리 자체를 재게 되고, 그
                         #   자리는 늘 있으니 안 깔린 것도 초록이 된다.
                         case "$_knp" in ?*@*) _knp="${_knp%@*}" ;; esac
                         npm_root_g && [ -d "$NPM_ROOT_G/$_knp" ]
                       else { command -v "$_tg" >/dev/null 2>&1 ||
                              { path_catchup && command -v "$_tg" >/dev/null 2>&1; }; } &&
                            "$_tg" "$@" >/dev/null 2>&1; fi ;;
    exec-npm-bin)      [ -e "$NPM_BIN/$_tg" ] && "$NPM_BIN/$_tg" "$@" >/dev/null 2>&1 ;;
    node-resolvable)   ( cd "$PROJECT_DIR" && node --input-type=module -e "await import('$_tg')" ) >/dev/null 2>&1 ;;
    python-importable) if [ -x "$VENV_PY" ]; then "$VENV_PY" -c "import $_tg" >/dev/null 2>&1
                       else command -v "$PY_CMD" >/dev/null 2>&1 && "$PY_CMD" -c "import $_tg" >/dev/null 2>&1; fi ;;
    # 위 갈래와 딴 명제다 — venv 를 안 본다. 위는 「이 저장소의 venv 에서 import 되나」라 venv 가 서 있으면 그쪽만
    #   잰다. 전역 파이썬 패키지는 PC 의 파이썬에 서고 부르는 자도 그것을 부르므로, 위 갈래로 재면 venv 가 있는
    #   저장소에서 깔린 패키지가 ❌ 로 읽힌다.
    machine-python-importable)
                       "$PC_PY" -c "import $_tg" >/dev/null 2>&1 ;;
    # 모듈이 사는 자리(문서 폴더)를 셸이 짐작하지 않고 Windows PowerShell 에 묻는다 — 부르는 자가 그 셸로 모듈을 싣는다.
    powershell-module) [ -n "$(ps_module_version "$_tg")" ] ;;
    python-version)    # 「깔렸나」가 아니라 「선언한 판(probe-target)과 같나」 — venv 가
                       # 서 있으면 그 판을, 아니면 venv 를 만들 판(PY_CMD)을 잰다 (판 일치)
                       if [ -x "$VENV_PY" ]; then _pv="$(py_num "$VENV_PY")"
                       else _pv="$(py_num "$PY_CMD")"; fi
                       [ -n "$_pv" ] && [ "$_pv" -eq "$(ver_num "$_tg")" ] ;;
    *) return 1 ;;
  esac
}

