# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 설치 걸음 — 설치 단계가 기다려 부르고, 세션(auto)은 `install_bg` 가 배경으로 부른다 ──
#    읽는 값 ASKED · DO_GLOBAL · DO_REPO · UPGRADE(세션 단계가 정한다). 내는 것 — 칸마다 한 줄과 초 · 실패 기록(FAILS ·
#    GFAILS) · 지문 도장(STAMP · GSTAMP) · 전역형 도구의 ✅ · ❌ 줄. 끝 — PC 에서 밖이 부른 `--install` 은 deploy 의 끝
#    값으로, 전역만 돈 갈래는 여기서 끝나고(안 서는 전역형 도구가 있으면 1), 저장소 갈래는 돌아와 진단 단계로 간다.
#    칸 차례 — 갈래 → 바깥 `--install` 이면 deploy.ps1 에 넘김 → 커밋 훅 배선 · 홈 밀기 → 파이썬 축 → 노드 축 → 전역형
#    도구 → 세션의 python3 → 저장소 배선 → 로컬 main → 선언 지문 굳히기.
install_step() {

  # ── 갈래 둘 — 전역은 기계에 한 번, 저장소는 배선만 ────────────────────
  #    auto 는 세션 단계의 지문 게이트가 이미 정했다. 인자로 온 자리는 여기서 정한다:
  #      --install-global                    전역만          ← deploy.ps1 이 고리 앞에 한 번
  #      --install + CLAUDE_CONFIG_DEPLOYING 저장소만        ← deploy.ps1 이 고리 안에서
  #      --install (그 표식 없이)            전역 + 저장소   ← 리모트 Setup script
  #    리모트를 안 가른다 — 거기는 `deploy.ps1` 이 없어 `--install` 하나가 전부라, 가르면 전역형 도구를 아무도 안 깐다.
  #    표식이 곧 「위에서 갈라 부르고 있다」는 뜻이다.
  case "$ASKED" in
    install-global) DO_GLOBAL=1; DO_REPO="" ;;
    install)        DO_REPO=1
                    if [ -n "${CLAUDE_CONFIG_DEPLOYING:-}" ]; then DO_GLOBAL=""; else DO_GLOBAL=1; fi ;;
    *)              DO_GLOBAL="${DO_GLOBAL:-}"; DO_REPO="${DO_REPO:-}" ;;
  esac

  # ── PC 에서 밖(설치기 · 사람)이 `--install` 로 불렀으면 — 개인 칸을 세우고 `deploy.ps1` 에 넘긴다 ──
  # ⚠ 고리를 끊는 표식이 있다 — `deploy.ps1` 은 이 훅을 저장소마다 `--install` 로 부르는 자리라, 여기서 다시 그것을
  #   부르면 고리다. 그 표식(`CLAUDE_CONFIG_DEPLOYING`)은 deploy.ps1 이 세운다 — 있으면 저장소 하나의 설치로 간다. 명시된
  #   `--install` 만 탄다: 세션(auto)이 지문 어긋남으로 여기 온 판에서 배포 전체를 돌리면 세션이 그만큼 멎는다. 리모트는
  #   deploy.ps1 이 없어 이 갈래를 안 탄다.
  # 종료코드는 deploy 의 것이다 — 안 재고 0 으로 끝나면 deploy 가 죽어도 「완료」가 된다(부재가 통과로 읽히는 그 자리).
  #   deploy 가 0 인데 아래 심기가 졌으면 1 이다 — 고리 안의 저장소 훅은 심기를 이 갈래에 맡기고 안 심겼다를 안 센다.
  if [ "$ASKED" = install ] && [ "$OS" = windows ] && [ -z "${CLAUDE_CONFIG_DEPLOYING:-}" ] &&
     [ -n "$CONFIG_ROOT" ] && [ -f "$CONFIG_ROOT/deploy.ps1" ]; then
    # 열쇠는 deploy 앞에서 읽는다 — deploy 가 민 것이 그 판이다. deploy 가 도는 사이 판이 움직였으면
    #   `pc_wide_mark` 가 열쇠를 안 적는다.
    pc_wide_key; PC_WIDE_FAIL=""
    deploy_personal install
    echo "$PROJECT_NAME: deploy.ps1 에 넘긴다 — 저장소·메모리를 밀고 각 저장소 훅을 --install 로 부른다"
    # PC 전체 일은 이 갈래가 쥔다 — 표식을 그 부름 하나에만 실어, 고리 안의 저장소 훅이 그 일을 또 안 하게 한다(준비 단계의 PC_WIDE)
    # 이번 회차에 막 받은 형제(`CLONED_NOW` — `deploy_personal`)는 deploy 의 당김이 건너뛴다 — clone 이 원격 끝에 세웠다.
    CLAUDE_CONFIG_PC_WIDE_HELD=1 CLAUDE_CONFIG_FRESH_CLONES="${CLONED_NOW:-}" \
      powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -w "$CONFIG_ROOT/deploy.ps1")" -Yes
    _drc=$?
    # 홈 훅 · 신뢰를 여기서 심고 PC 전체 일의 표식을 남긴다 — deploy.ps1 은 할 일이 없는 평소 상태면 저장소 훅을 안
    #   부르므로(`--needs-install` 이 0), 이 입구(로그인 자동 실행이 매번 지나는 자리)가 안 남기면 표식이 안 서고 형제
    #   세션이 멀쩡한 PC 를 「자동 실행이 안 돈다」고 말한다. 표식은 deploy 가 성공했을 때만 — 진 판에 찍으면 「맞췄다」가
    #   거짓이 된다.
    plant_session_state
    if [ "$_drc" -eq 0 ]; then
      pc_wide_mark
      if [ -n "$PC_WIDE_FAIL" ]; then
        echo "$PROJECT_NAME: ⚠ deploy.ps1 은 성공했는데 홈 훅 · 신뢰를 다 못 심었다 — 위 줄이 곧 고칠 자리"
        exit 1
      fi
    else
      echo "$PROJECT_NAME: ⚠ deploy.ps1 이 exit $_drc 로 끝났다 — 위 진단의 ❌ 줄이 곧 고칠 자리"
    fi
    exit "$_drc"
  fi

  # ── 선언을 지금 다시 읽고 이 순간의 지문을 쥔다 ────────────────────
  #    세션(auto)은 배경 당김(`pull_ff`)이 이 걸음과 겹쳐 선언을 바꿀 수 있다 — 까는 동안은 이 읽기로만 보고(`_DECL_RAW`),
  #    끝에 굳히는 지문도 이 순간의 것이다(아래 「선언 지문 굳히기」). deploy.ps1 에 넘기는
  #    바깥 `--install` 은 위에서 끝나 도장을 안 찍으므로 그 뒤에 쥔다.
  _DECL_RAW=(); decl_prime "$GCONF" "$PCONF"
  INSTALL_FP=''; INSTALL_GFP=''
  [ -z "$DO_REPO" ]   || INSTALL_FP="$(decl_fingerprint)"
  [ -z "$DO_GLOBAL" ] || INSTALL_GFP="$(global_fingerprint)"

  # 실패는 삼키되 까닭까지 버리지는 않는다 — 진단이 ❌ 줄에 사유를 이어 붙인다. 지난 실패는 지우기 전에 찍는다 — 안
  #   그러면 「무엇이 왜 실패했었나」가 성공한 재설치와 함께 사라져 다시 못 잰다.
  # 이번에 안 도는 층의 기록은 안 지운다 — 저장소 갈래가 전역 기록을 비우면 전역형 도구가 못 깔린 사유가 깔아 보지도
  #   않은 채 사라진다. 지우는 자와 채우는 자를 층마다 맞춘다.
  for _ff in ${DO_REPO:+"$FAILS"} ${DO_GLOBAL:+"$GFAILS"}; do
    if [ -s "$_ff" ]; then
      echo "$PROJECT_NAME: 지난 설치 실패 — 이번에 다시 깐다:"
      awk -F'\t' '{printf "  · %s — %s\n", $1, $2}' "$_ff" 2>/dev/null
    fi
    mkdir -p "$(dirname "$_ff")" 2>/dev/null; : > "$_ff" 2>/dev/null
  done
  try() {   # try <이름> <명령…> — 안 죽고, 실패하면 출력 한 줄을 사유로 남긴다
    # 스택 프레임은 사유가 아니다 — 끝줄을 그대로 집으면 node 계열이 뱉는 `    at ChildProcess…` 한 줄만 남아 기록이
    #   있는데 원인이 없다. 프레임을 걷고 남은 끝줄을 집되, 전부 프레임이면 그때는 끝줄이라도 남긴다(빈 사유보다 낫다).
    # 끝줄이 요약이면 원인 줄을 먼저 집는다 — pip · uv 는 빌드가 지면 끝에 요약(`╰─> lxml` · `hint: …`)을 내고 까닭은 그
    #   위의 `error:` · `cause:` · `Caused by:` 줄에 둔다. 그 가운데 말인 줄만 집는다 — pip 은 끝에 낱말 꼬리표 줄
    #   (`error: failed-wheel-build-for-install`)을 한 번 더 낸다. 대문자 `ERROR:` 는 안 본다 — pip 의 그 줄은
    #   「무엇이 졌나」만 말하고 까닭 줄보다 뒤에 선다. 묶음(requirements.txt · 여럿을 한 번에)이 지면 그 안의 한 패키지
    #   탓이라, 빌드가 진 패키지 이름을 머리에 단다 — 안 달면 묶음의 모든 도구에 남의 사유가 그냥 붙는다.
    _n="$1"; shift
    _o="$(mktemp)"; _r=0
    "$@" >"$_o" 2>&1 || { _r=$?
      _lines="$(grep -v '^[[:space:]]*$' "$_o" 2>/dev/null)"
      _msg="$(printf '%s\n' "$_lines" | grep -E '^[[:space:]]*(error|cause|Caused by): *[^ ]+ [^ ]' | tail -1 |
              sed 's/^[[:space:]]*//')"
      [ -n "$_msg" ] || _msg="$(printf '%s\n' "$_lines" | grep -v '^[[:space:]]*at [^[:space:]]' | tail -1)"
      [ -n "$_msg" ] || _msg="$(printf '%s\n' "$_lines" | tail -1)"
      _bw="$(printf '%s\n' "$_lines" |
             sed -n -E 's/.*Failed (building wheel for |to build `)([A-Za-z0-9_.-]+).*/\2/p' | tail -1)"
      [ -z "$_bw" ] || [ "$_bw" = "$_n" ] || _msg="$_bw 빌드가 졌다 — $_msg"
      printf '%s\t%s\n' "$_n" "$(printf '%s' "$_msg" | cut -c1-160)" >> "$FAILS" 2>/dev/null; }
    # 마지막 출력 줄(`TRY_LAST`)은 부르는 쪽이 판정으로 쓴다 — 뒷길이 「받았다」인지 「이미 있다」인지는 이 줄에만
    # 있고, 삼키면 초만 남아 헛받기가 안 보인다. 설치 갈래에서만 도는 자리라 `tail` 하나는 싸다.
    TRY_LAST="$(tail -1 "$_o" 2>/dev/null)"
    rm -f "$_o"
    return "$_r"
  }
  # ── nogo <이름> <사유> — 「전제가 안 맞아 설치 갈래를 못 탔다」를 `try` 와 같은 형식으로 적고 1 을 낸다 ──
  #    `try` 의 형제다: 저쪽은 돌려 보고 진 사유를, 이쪽은 돌려 보지도 못한 사유를 남긴다. 전제 가드는 `try` 앞에서
  #    빠져나가므로, 여기서 안 적으면 진단이 「안 닿는다」만 내고 무엇을 갖추면 닿는지는 아무 데도 없다 — 사유 없는 ❌ 는
  #    다음 사람에게 부재와 같다.
  nogo() {
    printf '%s\t%s\n' "$1" "$2" >> "$FAILS" 2>/dev/null
    return 1
  }

  # ── 커밋 훅 배선 · 홈 밀기 — 가볍고 안 죽는 것이 맨 앞이고, 그 안에서도 안 죽는 쪽이 더 앞이다 ──
  #    배선은 로컬 한 줄이라 뒤따르는 복사가 무엇으로 지든 살아남는다. 몸통은 `wire_commit_hooks` · `deploy_home_norms` 각 한
  #    벌이다 — PC 매 세션 갈래(auto)와 같은 것을 같은 차례로 민다.
  #    배선은 저장소 몫이라 `DO_REPO` 아래 선다 — `--install-global` 은 저장소를 안 든다(같은 배포 안에서 `deploy.ps1` 의
  #    저장소 고리가 저장소마다 이것을 이미 민다).
  if [ -n "$DO_REPO" ]; then
    wire_commit_hooks
  fi
  # PC 전체 일은 맡는 실행만 한다 — 형제 저장소 세션이 도구 선언 어긋남으로 여기 온 판은 저장소 몫만 깐다. 명시한
  #   `--install` 은 어디서 불려도 맡고, 바깥 `--install` 이 부른 deploy.ps1 의 고리 안만 안 맡는다(준비 단계의 PC_WIDE).
  if [ -n "$DO_REPO" ] && [ -n "$PC_WIDE" ]; then
    # 설치 갈래는 열쇠를 안 믿고 다 한다 — 다 한 뒤 그 판을 적는다
    pc_wide_key; PC_WIDE_FAIL=""
    deploy_home_norms
    deploy_personal auto  # 가벼운 것만 — 무거운 것(clone · 홈 설정 덮기)은 위 PC 분기가 이미 들었다

    # ── 홈 훅 · 신뢰 심기 — 몸통은 `plant_session_state` 한 벌이다 ──
    #    명시한 `--install` 로 들어온 갈래(사람이 바로 돌린 deploy.ps1 의 저장소마다 · 리눅스 설정 스크립트)만 심는다. 세션
    #    (auto)이 지문 어긋남으로 이 갈래에 온 판은 `ASKED` 가 비어 안 심는다 — 심기는 세션의 일이 아니다(plant_session_state
    #    머리말). 멱등이라 겹쳐 불려도 항목은 하나다.
    [ "$ASKED" = install ] && plant_session_state
    # 전역 도구를 깔 판이면 표식은 전역 지문을 굳힌 뒤(「선언 지문 굳히기」)로 미룬다 — 세션 단계의 지문 게이트와 같은 까닭이다
    if [ -n "$DO_GLOBAL" ]; then PW_DEFER=1; else pc_wide_mark; fi
  fi

  # ── 파이썬 축 — requirements.txt 의 존재가 곧 선언이다. venv 에 깐다 ──
  #    프로젝트 축이라 저장소마다 돈다 — 실물이 저장소 안 `.venv` 다.
  if [ -n "$DO_REPO" ] && [ -f "$PROJECT_DIR/requirements.txt" ]; then
    # 판 일치 — 선언(probe = python-version)이 들면 그 판으로 venv 를 만든다. 개발 세계의 판(선언 값)과 다른 판으로 재면
    #   같은 코드가 두 세계에서 다르게 판정된다 — 바닥(최저선)이 아니라 일치다. 기본 python3 이 낡은 판이면 코드가 import
    #   부터 죽는데 의존성 프로브는 초록이다(부재가 통과로 읽히는 자리). 그 판을 찾는 차례 — PATH 의 그 판 이름 → 윈도우
    #   py 런처 → uv 로 내려받기.
    PY_TGT=0; PY_TGT_BY=""; PY_TGT_STR=""
    for _pf in "$GCONF" "$PCONF"; do
      for _pn in $(decl_sections "$_pf"); do
        [ "$(decl_get "$_pf" "$_pn" probe)" = python-version ] || continue
        PY_TGT_STR="$(decl_get "$_pf" "$_pn" probe-target)"
        PY_TGT="$(ver_num "$PY_TGT_STR")"; PY_TGT_BY="$_pn"
      done
    done
    if [ "$PY_TGT" -gt 0 ]; then
      if [ "$(py_num "$PY_CMD")" != "$PY_TGT" ]; then
        # PATH 에 그 판 이름이 이미 있나 — uv 가 깐 것도 다음 세션부턴 이 이름으로 선다
        _ma="${PY_TGT_STR%%.*}"; _mi="${PY_TGT_STR#*.}"; _mi="${_mi%%.*}"
        if [ "$(py_num "python${_ma}.${_mi}")" = "$PY_TGT" ]; then
          PY_CMD="python${_ma}.${_mi}"
        # 윈도우 py 런처 — python.org · winget 설치는 `python3.14` 같은 이름을 안 만들고 `py -3.14` 런처에만 등록한다.
        #   런처가 내주는 실행 파일 경로를 잡아야 venv/-m 호출에 단일 실행형으로 쓸 수 있다.
        elif [ "$OS" = windows ] && command -v py >/dev/null 2>&1 &&
             py "-${_ma}.${_mi}" -c '' >/dev/null 2>&1; then
          _found="$(py "-${_ma}.${_mi}" -c 'import sys; print(sys.executable)' 2>/dev/null)"
          [ -n "$_found" ] && [ "$(py_num "$_found")" = "$PY_TGT" ] && PY_CMD="$_found"
        # uv 로 내려받는다 — 패치판은 uv 목록의 최신이 정한다(선언은 부판까지만 문다). 받기 전에 uv 부터 새 판으로
        #   올린다(`uv_fresh` 머리말).
        elif command -v uv >/dev/null 2>&1; then
          uv_fresh
          try "$PY_TGT_BY" uv python install "$PY_TGT_STR" || true
          _found="$(uv python find "$PY_TGT_STR" 2>/dev/null)"
          [ -n "$_found" ] && [ "$(py_num "$_found")" = "$PY_TGT" ] && PY_CMD="$_found"
        fi
      fi
      # 고른 해석기를 실물로 편다 — 그 이름이 uv 의 링크(~/.local/bin)면 그것이 venv 의 home 으로 앉아 표준 라이브러리를
      # 못 찾고 venv 가 깨진다(encodings 부재로 즉사). 다른 venv 의 감싸개(`wire_python_path`)면 남의
      # venv 를 거쳐 선다 — 감싸개는 보통 파일이라 링크 풀기로는 안 펴진다. 그래서 해석기에게 제 바탕 실행파일의
      # 실경로를 묻는다: 링크도 감싸개도 같은 실물로 펴진다. 윈도우는 venv 를 복사로 만들어 이 함정이 없다.
      if [ "$OS" = linux ]; then
        _rp="$("$PY_CMD" -c 'import os, sys; print(os.path.realpath(getattr(sys, "_base_executable", "") or sys.executable))' 2>/dev/null)"
        [ -n "$_rp" ] && [ -x "$_rp" ] && PY_CMD="$_rp"
      fi
      if [ "$(py_num "$PY_CMD")" != "$PY_TGT" ]; then
        printf '%s\t%s\n' "$PY_TGT_BY" \
          "선언한 판($PY_TGT_STR)을 못 구했다 — PATH 에 없고 uv 로도 못 받았다. $("$PY_CMD" -V 2>&1 | tail -1) 로 선다" >> "$FAILS"
      else
        # 다른 판으로 이미 선 venv 는 그대로 두면 프로브만 빨갛다 — 다시 만든다
        _vv=""; [ -x "$VENV_PY" ] && _vv="$(py_num "$VENV_PY")"
        [ -n "$_vv" ] && [ "$_vv" != "$PY_TGT" ] && rm -rf "$VENV"
      fi
    fi
    # venv 는 폴더가 서 있나가 아니라 pip 이 닿나로 잰다(`venv_ready` — `--needs-install` 과 같은 자). 반쯤 선 것은 지우고
    #   다시 만든다.
    if ! venv_ready; then
      [ -d "$VENV" ] && rm -rf "$VENV"
      # ⚠ stdin 을 물려준다 — venv 는 pip 을 깔 때 제 안에서 파이썬을 한 번 더 띄우며 부모의 표준입력 손잡이를 복제하는데,
      #   창 없이 띄워진 사슬(`CreateNoWindow` — 설치 화면이 엔진을 그렇게 띄운다)을 타고 오면 그 손잡이가 없어
      #   `[WinError 6]` 으로 죽는다. 부르는 자리마다 고치면 다음 런처에서 또 만나므로 여기서 막는다 — `/dev/null` 은
      #   윈도우에서 NUL 로 서서 어느 부모 밑에서도 성한 손잡이가 된다.
      _vt0=$SECONDS
      # uv 가 있으면 uv 로 세운다 — 빈 캐시에서 venv + 설치가 4–5 배 빠르다(#219). 지면 남은 것을 걷고 `python -m venv`
      #   로 물러나며, 뒷길이 받으므로 uv 의 실패는 사유로 안 적고 줄 끝에 물러났다고만 단다. 손잡이 셋(`uv_env`)은 pip 과
      #   같은 망에 서게 한다. 리눅스도 같은 길이다 — uv 는 venv 의 python 을 해석기 실물로 걸어 `~/.local/bin` 의 감싸개
      #   (`wire_python_path`)를 거치지 않으므로, 감싸개가 저를 되부르는 고리가 안 선다(링크를 끝까지 따라간 실측 · #219).
      _vuv=''
      if command -v uv >/dev/null 2>&1; then
        if uv_env uv venv --quiet --seed --no-python-downloads --python "$PY_CMD" "$VENV" </dev/null >/dev/null 2>&1 &&
           venv_ready; then _vuv=ok; else _vuv=fell; fi
      fi
      if [ "$_vuv" = ok ]; then
        printf '  · venv — 만들었다 · uv (%s초)\n' "$((SECONDS - _vt0))"
      else
        [ -d "$VENV" ] && rm -rf "$VENV"
        if try "venv" "$PY_CMD" -m venv "$VENV" </dev/null; then
          printf '  · venv — 만들었다%s (%s초)\n' "${_vuv:+ · uv 가 져 물러났다}" "$((SECONDS - _vt0))"
        else
          printf '  · venv — 못 만들었다 (%s초)\n' "$((SECONDS - _vt0))"
        fi
      fi
    fi
    # 방금 만든 venv 를 프로브가 보게 한다 — VENV_PY 는 「해석기와 처음 값」 단계(venv 가 아직 없던 때)에 굳었다. 안 풀면
    #   첫 회 진단이 맨 해석기를 재서 헛빨강을 낸다.
    VENV_PY="$VENV_BIN/python"; [ -x "$VENV_PY" ] || VENV_PY="$VENV_BIN/python.exe"
    if venv_ready; then
      _pip="$VENV_BIN/pip"; [ -x "$_pip" ] || _pip="$VENV_BIN/pip.exe"
      _pt0=$SECONDS
      # venv 와 같은 차례다 — uv 가 먼저 깔고, 지면 pip 이 받는다(uv 의 실패는 줄 끝에만 단다).
      # ⚠ uv 에는 해석기가 아니라 venv 폴더를 준다 — Git Bash 는 `.exe` 없는 이름도 `-x` 로 참이라 윈도우의 VENV_PY 가
      #   `Scripts/python` 으로 서는데, uv 는 그 이름을 못 찾아 진다.
      _puv=''
      if command -v uv >/dev/null 2>&1; then
        if uv_pip_install --quiet --python "$VENV" -r "$PROJECT_DIR/requirements.txt" </dev/null >/dev/null 2>&1
        then _puv=ok; else _puv=fell; fi
      fi
      if [ "$_puv" = ok ]; then
        printf '  · 파이썬 의존성 — 깔았다 · uv (%s초)\n' "$((SECONDS - _pt0))"
      elif try "파이썬 의존성" "$_pip" install --quiet --disable-pip-version-check \
           -r "$PROJECT_DIR/requirements.txt"; then
        printf '  · 파이썬 의존성 — 깔았다%s (%s초)\n' "${_puv:+ · uv 가 져 물러났다}" "$((SECONDS - _pt0))"
      else
        printf '  · 파이썬 의존성 — 못 깔았다 (%s초)\n' "$((SECONDS - _pt0))"
      fi
    else
      # 조용히 건너뛰지 않는다 — pip 이 없을 때 말없이 지나가면 다음 세션은 실패 줄조차 못 본 채 의존성만 꺼진 상태로
      #   돈다. 사유가 있어야 다음 사람이 무엇을 갖추면 닿는지 안다.
      nogo "파이썬 의존성" "venv 에 pip 이 없다 — 위 「venv」 사유를 본다. 그것이 서야 requirements.txt 를 깐다" || true
    fi
    # 세션 셸 배선은 wire_python_path 한 벌이다 — auto 매 세션 갈래와 같은 것을 민다
    wire_python_path
  fi

  # ── 노드 축 — package-lock.json 의 존재가 곧 선언이다. install 이 아니라 ci 다 ──
  #    잠금을 추적하는 까닭이 「판이 갈리면 게이트를 못 믿는다」라서다. 프로젝트 축이라 저장소마다 돈다 — 실물이 저장소 안
  #    `node_modules` 다.
  if [ -n "$DO_REPO" ] && [ -f "$PROJECT_DIR/package-lock.json" ] && command -v npm >/dev/null 2>&1; then
    _nt0=$SECONDS
    npm_ci_lock
    if ( cd "$PROJECT_DIR" && try "노드 의존성" npm ci --no-audit --no-fund --silent ); then
      printf '  · 노드 의존성 — 깔았다 (%s초)\n' "$((SECONDS - _nt0))"
    else
      printf '  · 노드 의존성 — 못 깔았다 (%s초)\n' "$((SECONDS - _nt0))"
    fi
    npm_ci_unlock
  fi

  # ── 선언 도구를 까는 손 — 프로브 → 설치 → 배선 → 재프로브. 판정은 진단 단계 한 자리가 낸다 ──
  install_tool() {  # install_tool <선언파일> <이름> — 끝 값은 못 믿는다(갈래마다 끝 명령이 덮는다) · 성패는 실패 기록이 든다
    _f="$1"; _t="$2"
    case "$(decl_get "$_f" "$_t" install)" in
      github-release-binary)
        _repo="$(decl_get "$_f" "$_t" repo)"; _bin="$(decl_get "$_f" "$_t" bin)"
        _asset="$(grb_asset_name "$_f" "$_t")"
        [ -n "$_repo" ] && [ -n "$_asset" ] && [ -n "$_bin" ] ||
          { nogo "$_t" "선언에 repo·asset-$OS·bin 중 빠진 것이 있다"; return 1; }
        # 태그를 박은 선언은 그 릴리스를 받고, 안 박으면 이 OS 의 자산이 든 가장 새 릴리스다. 자산 이름에 판이 물린 도구는
        # 그 태그를 먼저 골라(`gh_asset_tag`) `{tag}` 를 채운다. 판이 안 물렸으면 최신 받는 주소로 가고, 그 받기가 질 때만
        # 받는 손(`grb_get`)이 자산이 든 판을 찾는다 — 태그 읽기만 막힌 망에서도 받는다.
        _tag="$(decl_get "$_f" "$_t" tag)"
        case "$_asset" in *'{tag}'*)
          [ -n "$_tag" ] || _tag="$(gh_asset_tag "$_repo" "$_asset")"
          [ -n "$_tag" ] ||
            { nogo "$_t" "자산 이름에 판이 물렸는데 최신 태그를 못 읽었다 — github.com 에 닿나 본다"; return 1; } ;;
        esac
        if [ -n "$_tag" ]; then
          _asset="$(asset_fill "$_asset" "$_tag")"
          _url="https://github.com/$_repo/releases/download/$_tag/$_asset"
        else
          _url="https://github.com/$_repo/releases/latest/download/$_asset"
        fi
        case "$_asset" in
          *.tar.gz)   # 리눅스 — 풀어서 훅 자리(`GRB_HOME`)에 놓는다
            { [ "$OS" = linux ] && [ -w "$GRB_HOME" ]; } ||
              { nogo "$_t" "$_asset 는 tar.gz 인데 여기는 $OS 이거나 $GRB_HOME 에 쓸 권한이 없다"; return 1; }
            _tgz="$(mktemp)"
            if try "$_t" grb_get "$_tgz" "$_url"; then
              try "$_t" tar xzf "$_tgz" --strip-components=1 -C "$GRB_HOME" "${_asset%.tar.gz}/$_bin" &&
                chmod +x "$GRB_HOME/$_bin" 2>/dev/null
            fi
            rm -f "$_tgz" ;;
          *.tar.xz)   # 리눅스 — 묶음 안 폴더 이름이 자산 이름과 다를 수 있어(판만 든다) 풀고 찾는다
            { [ "$OS" = linux ] && [ -w "$GRB_HOME" ]; } ||
              { nogo "$_t" "$_asset 는 tar.xz 인데 여기는 $OS 이거나 $GRB_HOME 에 쓸 권한이 없다"; return 1; }
            _work="$(mktemp -d)"
            if try "$_t" grb_get "$_work/pkg.tar.xz" "$_url" &&
               try "$_t" tar xJf "$_work/pkg.tar.xz" -C "$_work"; then
              _found="$(find "$_work" -name "$_bin" -type f 2>/dev/null | head -1)"
              # 못 찾거나 못 놓으면 사유를 남긴다 — 안 남기면 진단이 사유 없는 ❌ 를 낸다
              if [ -z "$_found" ]; then nogo "$_t" "$_asset 을 풀었는데 안에 $_bin 이 없다 — 묶음 꼴이 바뀌었나 본다"
              elif cp "$_found" "$GRB_HOME/$_bin" 2>/dev/null; then chmod +x "$GRB_HOME/$_bin"
              else nogo "$_t" "$_bin 을 $GRB_HOME 에 못 놓았다 — 도는 중이거나 권한이 없다"; fi
            fi
            rm -rf "$_work" ;;
          *.zip)      # 윈도우 — Git Bash 에 unzip 이 없을 수 있어 PowerShell 로 풀고 훅 자리(`GRB_HOME`)에 놓는다
            _work="$(mktemp -d)"; mkdir -p "$GRB_HOME"
            if try "$_t" grb_get "$_work/pkg.zip" "$_url"; then
              powershell.exe -NoProfile -Command \
                "Expand-Archive -Force -Path '$(cygpath -w "$_work/pkg.zip")' -DestinationPath '$(cygpath -w "$_work")'" \
                >/dev/null 2>&1
              _found="$(find "$_work" -name "$_bin.exe" -type f 2>/dev/null | head -1)"
              if [ -z "$_found" ]; then nogo "$_t" "$_asset 을 풀었는데 안에 $_bin.exe 가 없다 — 풀기가 졌거나 묶음 꼴이 바뀌었다"
              elif ! cp "$_found" "$GRB_HOME/$_bin.exe" 2>/dev/null; then
                nogo "$_t" "$_bin.exe 를 $GRB_HOME 에 못 놓았다 — 도는 중이면 창을 닫고 다시 연다"; fi
            fi
            rm -rf "$_work" ;;
          *) nogo "$_t" "$_asset — 모르는 자산 꼴이다(푸는 갈래는 .tar.gz · .tar.xz · .zip 셋뿐)"; return 1 ;;
        esac ;;
      npm-global)
        npm_ready "$_f" "$_t" || return 1
        try "$_t" npm install -g --no-audit --no-fund --silent "$_pkg" || true
        npm_browsers "$_f" "$_t" ;;
      apt-package)   # 배포판 저장소에서 깐다 — 자산 이름에 판이 안 물려 선언이 안 낡는다.
        _pkg="$(decl_get "$_f" "$_t" package)"
        { [ "$OS" = linux ] && [ -n "$_pkg" ] && command -v apt-get >/dev/null 2>&1; } ||
          { nogo "$_t" "apt 갈래를 못 탄다 — 여기는 $OS 이거나 선언에 package 가 없거나 apt-get 이 없다"; return 1; }
        # 권한이 없으면 물러난다 — sudo 를 부르지 않는다(물어볼 사람이 없는 자리다). 물러나되 사유는 남긴다 — 안 남기면
        #   진단이 「안 닿는다」만 낸다.
        [ "$(id -u)" = 0 ] ||
          { nogo "$_t" "루트가 아니라 apt 로 못 깐다 — sudo 는 부르지 않는다"; return 1; }
        # 목록이 신선하면 한 걸음, 낡았으면 갱신하고 한 번 더. 갱신을 앞에 세우면 매 설치가
        # 느려지고, 아예 안 두면 이미지가 오래된 기계에서 영영 못 깐다.
        try "$_t" sh -c "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $_pkg ||
          { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $_pkg; }" ;;
      winget)        # 윈도우 패키지 관리자 — 폴더째 와야 도는 도구가 여기 산다.
                     # ⚠ `github-release-binary` 로는 못 깐다 — 그 갈래는 자산 zip 에서 실행파일 하나만 꺼내
                     #   `$HOME/bin` 에 놓는데, 곁의 `lib/` 가 있어야 도는 물건은 깔린 것처럼 보이고 안 돈다.
                     # 자산 이름에 판이 안 물려 선언이 안 낡는다 — `apt-package` 와 같은 값이다.
        _id="$(decl_get "$_f" "$_t" winget-id)"
        { [ "$OS" = windows ] && [ -n "$_id" ]; } ||
          { nogo "$_t" "winget 갈래를 못 탄다 — 여기는 $OS 이거나 선언에 winget-id 가 없다"; return 1; }
        command -v winget.exe >/dev/null 2>&1 ||
          { nogo "$_t" "winget 이 없다 — 옛 윈도우이거나 앱 설치 관리자가 안 깔렸다"; return 1; }
        # 사용자 자리에 깐다 — 관리자 없이 서야 하는 것이 이 훅의 규율이다(apt 갈래가 sudo 를 안 부르는 것과 같은 축).
        # ⚠ `--source winget` 을 박는다 — 안 박으면 msstore 까지 훑다가 그쪽 인증서 오류(`0x8a15005e`)로 설치가 아예 시작을
        #   못 한다. 묻지 않게 한다 — 물어볼 사람이 없는 자리다.
        # 깐 뒤 이 세션에서는 아직 PATH 에 안 걸린다 — winget 은 사용자 PATH 를 고치고 그 값은 이미 뜬 셸에 안 온다. 그래서
        #   부르는 쪽이 winget 의 링크 자리도 보게 둔다(`scripts/build-setup-exe.ps1` 이 그렇게 한다).
        # winget 에 이미 있는데 실행파일이 안 보이면 다시 깔지 않는다 — 낡은 PATH 는 프로브가 레지스트리에서 따라잡으므로
        #   (`path_catchup`) 여기 오는 것은 따라잡고도 안 보이는 자리다: 선언의 `probe-target` 이 winget 이 세운 실행파일
        #   이름과 다르다. 그대로 깔러 가면 winget 이 「올릴 판이 없다」(43)로 지고 고칠 자리가 winget 인 것처럼 읽힌다.
        #   실행파일이 PATH 에 있을 때는 안 묻는다 — 판을 올리러 온 것이라 그대로 깐다.
        _wtg="$(decl_get "$_f" "$_t" probe-target)"
        if ! command -v "$_wtg" >/dev/null 2>&1 &&
           winget.exe list --id "$_id" --exact --source winget --accept-source-agreements --disable-interactivity >/dev/null 2>&1; then
          nogo "$_t" "winget 에는 $_id 가 깔려 있는데 사용자 PATH 에서도 $_wtg 가 안 보인다 — 선언의 probe-target 이 winget 이 세운 실행파일 이름과 맞는지 본다"
          return 1
        fi
        try "$_t" winget.exe install --id "$_id" --exact --source winget --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
        # 깐 자리를 winget 이 **방금** 레지스트리에 적었다 — 설치 앞의 프로브가 이미 한 번 따라잡았으므로
        #   표식을 풀어 뒤따르는 프로브가 다시 읽게 한다. 안 풀면 첫 설치가 「안 닿는다」로 선다.
        PATH_CAUGHT='' ;;
      pip-user)      # 파이썬 패키지 — **저장소 venv 가 아니라 PC 의 파이썬**에 깐다(`PC_PY` 곁말).
        _pkg="$(decl_get "$_f" "$_t" package)"
        [ -n "$_pkg" ] || { nogo "$_t" "선언에 package 가 없다"; return 1; }
        "$PC_PY" -c '' >/dev/null 2>&1 ||
          { nogo "$_t" "파이썬이 안 선다 — $PC_PY 가 안 불린다. 파이썬을 깔면 다음 설치가 깐다"; return 1; }
        # 그 해석기의 site 에 쓸 수 있으면 거기에 깐다 — uv 묶음이 까는 자리와 같고, 손 · 검사가 부르는 `python -I` 는 사용자
        #   자리를 안 본다(-I 는 -s 를 품는다). 사용자 설치 파이썬(`AppData\Local\Programs`)이 그렇다.
        # 못 쓰면 `--user` 로 깐다 — 관리자 없이 서야 한다(winget 갈래와 같은 축). `Program Files` 에 선 파이썬은 사이트 폴더에 못 쓴다.
        #   ⚠ 그 자리의 패키지는 `-I` 로 도는 손 · 검사가 못 본다 — 관리자가 든 파이썬에서만 남는 틈이다.
        # ⚠ `--upgrade` 를 단다 — 이 걸음은 없을 때만이 아니라 판이 다를 때도 불린다. 안 달면 pip 이 「이미 있다」로 끝나 새
        #   판이 영영 안 온다.
        # ⚠ 배포판 파이썬의 잠금(PEP 668)은 환경변수로 연다 — 리눅스 배포판의 파이썬은 pip 을 「밖에서 관리된다」며 거절하는데,
        #   사용자 자리 설치는 배포판 패키지를 안 건드린다. 인자(`--break-system-packages`)로 주면 그 인자를 모르는 낡은 pip 이
        #   통째로 지고, 환경변수는 모르는 판이 그냥 지나친다.
        # 기다림 15초 · 되풀이 한 번 — 되풀이는 순간 결함을 건지는 몫이라 없애지 않는다. 패킷을 떨구는 망에서는 한 번 묻는 데
        #   `기다림 × (되풀이 + 1)` 이 들지만 세션의 설치는 배경에서 돌아(`install_bg`) 세션 시작을 안 잡는다.
        # venv 에 물린 파이썬에는 `--user` 를 안 단다 — venv 는 user site 를 안 보고(ENABLE_USER_SITE 꺼짐) `--user` 를
        #   거절한다. 리눅스의 세션 python3 는 저장소 venv 감싸개(`wire_python_path`)라 PC_PY 가 venv 이고, 전역 패키지를
        #   부르는 자도 그 venv 로 돌아 깔고 재고 부르는 자리가 같다. 「관리자 없이」는 venv 안에서는 걸릴 일이 없다.
        if "$PC_PY" -c 'import sys; sys.exit(0 if sys.prefix != sys.base_prefix else 1)' >/dev/null 2>&1; then _pu=''
        elif "$PC_PY" -c 'import os, sys, sysconfig; sys.exit(0 if os.access(sysconfig.get_paths()["purelib"], os.W_OK) else 1)' \
          >/dev/null 2>&1; then _pu=''
        else _pu='--user'; fi
        try "$_t" env PIP_BREAK_SYSTEM_PACKAGES=1 "$PC_PY" -m pip install ${_pu:+"$_pu"} --upgrade \
          --disable-pip-version-check --no-input --timeout 15 --retries 1 "$_pkg" ;;
      powershell-module)   # PowerShell 모듈 — Windows PowerShell(5.1)의 사용자 자리에 갤러리에서 깐다(`ps-module.sh` 머리말)
        _pkg="$(decl_get "$_f" "$_t" package)"
        [ -n "$_pkg" ] || { nogo "$_t" "선언에 package 가 없다"; return 1; }
        { [ "$OS" = windows ] && command -v "$PS_MODULE_EXE" >/dev/null 2>&1; } ||
          { nogo "$_t" "powershell-module 갈래를 못 탄다 — 여기는 $OS 이거나 Windows PowerShell($PS_MODULE_EXE)이 없다"; return 1; }
        try "$_t" ps_module_install "$_pkg" ;;
      project-axis) : ;;   # 설치 없음 — 판의 진본은 package.json·requirements.txt 다
      # 모르는 갈래도 사유를 남긴다 — 선언에 `install` 을 빠뜨리거나 오타를 내면 아무것도 안 하고 지나가, 진단은 「안
      #   닿는다」만 내고 선언이 틀렸다는 말은 아무 데도 없다. 이름을 그대로 되돌려 준다.
      *) nogo "$_t" "설치법(install)이 선언에 없거나 모르는 갈래다: $(decl_get "$_f" "$_t" install)"; return 1 ;;
    esac
  }
  # ── npm-global 갈래의 앞뒤 — 하나씩 까는 `install_tool` 과 묶어 까는 `install_npm_batch` 가 같이 쓴다 ──
  npm_ready() {  # npm_ready <선언파일> <이름> — 깔 수 있으면 0 이고 $_pkg 가 선다 · 아니면 사유를 남기고 1
    _pkg="$(decl_get "$1" "$2" package)"
    [ -n "$_pkg" ] || { nogo "$2" "선언에 package 가 없다"; return 1; }
    command -v npm >/dev/null 2>&1 ||
      { nogo "$2" "npm 이 없다 — 노드를 깔면 다음 설치가 깐다"; return 1; }
  }
  npm_browsers() {  # npm_browsers <선언파일> <이름> — 패키지를 깐 뒤에 부른다 · 값은 늘 0
    # 브라우저는 패키지와 따로 온다 — 선언이 browsers 를 들 때만, 컨테이너가 미리
    # 받아 둔 자리(skip-browsers-env)가 없을 때만 받는다.
    _pkg="$(decl_get "$1" "$2" package)"
    _br="$(decl_get "$1" "$2" browsers)"
    _skipname="$(decl_get "$1" "$2" skip-browsers-env)"
    _skipval=""; [ -n "$_skipname" ] && _skipval="${!_skipname:-}"
    if [ -n "$_br" ] && [ -z "$_skipval" ] && command -v "$_pkg" >/dev/null 2>&1; then
      # ⚠ 뒷길(browsers-fallback)이 선언돼 있으면 제 CDN 을 아예 안 부른다 — 그 명령은 받기 전에 제 판과 안 맞는 브라우저를
      #   「쓸모없다」며 먼저 지워, 받는 길이 막힌 자리에서는 지우기만 하고 못 받아 멀쩡히 있던 것(이미지가 미리 들고 온
      #   브라우저)까지 없어진다. 뒷길이 선언돼 있다는 것은 받는 길이 따로 서 있다는 뜻이라 여기서 걸 값이 없다(뒷길로
      #   받은 것은 실행 파일을 직접 가리켜 쓰므로 playwright 의 판과 어긋나도 된다).
      if [ -z "$(decl_get "$1" "$2" browsers-fallback)" ]; then
        # shellcheck disable=SC2086 # browsers 는 브라우저 이름 여럿을 한 줄에 든다 — 갈라야 인자가 된다
        try "$2" "$_pkg" install $_br || true
      fi
    fi
    return 0
  }
  install_one() {  # install_one <선언파일> <이름> — 하나씩 깐다 · 걸린 초를 `GQ_SECS` 에 이름과 함께 더한다
    _io0=$SECONDS
    install_tool "$1" "$2" || true
    GQ_SECS="$GQ_SECS $2=$((SECONDS - _io0))"
  }
  # ── npm-global 을 한 번에 깐다 — `npm install -g` 한 번의 고정 값(노드 띄우기 · 레지스트리 묻기)을 도구마다 안 문다 ──
  #    한 패키지가 지면 npm 은 묶음 전체를 되돌린다 — 그때는 하나씩 다시 깔아 진 것을 제 이름으로 가른다.
  #    묶음의 사유는 실패 기록에 안 적고 화면 한 줄로만 낸다: 기록은 도구 이름으로 읽히는데(진단 · 다음 설치의
  #    「지난 실패」) 묶음은 도구가 아니고, 진 도구는 하나씩 깔 때 제 이름으로 적힌다.
  install_npm_batch() {  # install_npm_batch <차례 파일> — 그 파일의 npm-global 줄만 깐다 · 판정은 안 낸다
    _nbsrc="$1"; _nbq="$(mktemp)"; _nbn=''
    set --
    while IFS="$GQ_SEP" read -r _nbf _nbt _nbi _nbrest <&4; do
      [ "$_nbi" = npm-global ] || continue
      npm_ready "$_nbf" "$_nbt" || continue
      set -- "$@" "$_pkg"
      _nbn="$_nbn $_nbt"
      printf '%s%s%s\n' "$_nbf" "$GQ_SEP" "$_nbt" >> "$_nbq"
    done 4< "$_nbsrc"
    if [ $# -le 1 ]; then
      # 하나면 묶을 것이 없다 — 하나씩 까는 길 그대로다(지면 같은 것을 두 번 깔지 않는다)
      while IFS="$GQ_SEP" read -r _nbf _nbt <&4; do install_one "$_nbf" "$_nbt"; done 4< "$_nbq"
      rm -f "$_nbq"; return 0
    fi
    _nbt0=$SECONDS; _nbfl="$(mktemp)"; _nbsave="$FAILS"; FAILS="$_nbfl"
    # 받는 동안 한 줄 흘린다 — `try` 는 끝나야 한 줄을 내므로 그 사이 화면이 멈춘 것으로 읽힌다
    printf '  · npm 전역 묶음 (%s) — 받는 중 (끝나면 한 줄 낸다)\n' "${_nbn# }"
    try "npm 전역 묶음" npm install -g --no-audit --no-fund --silent "$@"; _nbr=$?
    FAILS="$_nbsave"
    if [ "$_nbr" -eq 0 ]; then
      printf '  · npm 전역 묶음 (%s) — 한 번에 깔았다 (%s초)\n' "${_nbn# }" "$((SECONDS - _nbt0))"
      while IFS="$GQ_SEP" read -r _nbf _nbt <&4; do npm_browsers "$_nbf" "$_nbt"; done 4< "$_nbq"
    else
      printf '  · npm 전역 묶음 (%s) — 한 번에 못 깔아 하나씩 다시 깐다: %s (%s초)\n' "${_nbn# }" \
        "$(awk -F'\t' '{print $2; exit}' "$_nbfl" 2>/dev/null)" "$((SECONDS - _nbt0))"
      while IFS="$GQ_SEP" read -r _nbf _nbt <&4; do install_one "$_nbf" "$_nbt"; done 4< "$_nbq"
    fi
    rm -f "$_nbq" "$_nbfl"
  }
  # ── pip-user 를 uv 로 한 번에 깐다 — 받고 푸는 것이 pip 보다 빠르고, 묶으면 해석기 띄우기 · 색인 묻기를 도구마다 안 문다(#219) ──
  #    uv 에는 사용자 자리(`--user`)가 없어 그 해석기의 site 에 깐다 — PC_PY 가 venv 면 venv 에, 기계 파이썬이면 그 site 에.
  #    부르는 자 · 탐침(machine-python-importable)이 같은 PC_PY 로 돌아 보이는 자리는 같다. 못 쓰는 site(관리자가 든 파이썬) ·
  #    uv 없음 · 막힌 망이면 지고, 그때는 하나씩 까는 pip 길(`install_tool` 의 pip-user)이 받는다 — npm 묶음과 같은 차례다.
  #    묶음의 사유는 실패 기록에 안 적고 화면 한 줄로만 낸다(npm 묶음과 같은 까닭). `--upgrade` · `--break-system-packages` 는
  #    pip 길의 `--upgrade` · PIP_BREAK_SYSTEM_PACKAGES 와 같은 몫이다 — 판이 다를 때도 불리고, 배포판 파이썬의 잠금(PEP 668)을 연다.
  install_pip_batch() {  # install_pip_batch <차례 파일> — 그 파일의 pip-user 줄만 깐다 · 판정은 안 낸다
    _pbsrc="$1"; _pbq="$(mktemp)"; _pbn=''
    set --
    while IFS="$GQ_SEP" read -r _pbf _pbt _pbi _pbrest <&4; do
      [ "$_pbi" = pip-user ] || continue
      _pbp="$(decl_get "$_pbf" "$_pbt" package)"
      # 선언이 빈 것은 묶음에 못 든다 — 하나씩 길이 그 사유를 제 이름으로 적는다
      [ -n "$_pbp" ] || { install_one "$_pbf" "$_pbt"; continue; }
      set -- "$@" "$_pbp"
      _pbn="$_pbn $_pbt"
      printf '%s%s%s\n' "$_pbf" "$GQ_SEP" "$_pbt" >> "$_pbq"
    done 4< "$_pbsrc"
    [ $# -ge 1 ] || { rm -f "$_pbq"; return 0; }
    if ! command -v uv >/dev/null 2>&1 || ! "$PC_PY" -c '' >/dev/null 2>&1; then
      while IFS="$GQ_SEP" read -r _pbf _pbt <&4; do install_one "$_pbf" "$_pbt"; done 4< "$_pbq"
      rm -f "$_pbq"; return 0
    fi
    # ⚠ uv 에는 이름이 아니라 경로를 준다 — 이름(`python3`)은 uv 가 판 요청으로 읽어 venv 를 찾다 「venv 가 없다」로 진다.
    #   경로는 해석기에게 묻는다(`sys.executable`) — `command -v` 는 Git Bash 에서 `.exe` 없는 이름을 내고 uv 는 그것을 못
    #   찾아 윈도우에서 늘 진다. 감싸개(`wire_python_path`)는 그 venv 의 실물로 풀린다.
    _pbpy="$("$PC_PY" -c 'import sys; print(sys.executable)' 2>/dev/null)"; _pbpy="${_pbpy%$'\r'}"
    [ -n "$_pbpy" ] || _pbpy="$PC_PY"
    _pbt0=$SECONDS; _pbfl="$(mktemp)"; _pbsave="$FAILS"; FAILS="$_pbfl"
    printf '  · 파이썬 전역 묶음 (%s) — uv 로 받는 중 (끝나면 한 줄 낸다)\n' "${_pbn# }"
    try "파이썬 전역 묶음" uv_pip_install --quiet --python "$_pbpy" --upgrade --break-system-packages "$@"; _pbr=$?
    FAILS="$_pbsave"
    if [ "$_pbr" -eq 0 ]; then
      printf '  · 파이썬 전역 묶음 (%s) — uv 로 한 번에 깔았다 (%s초)\n' "${_pbn# }" "$((SECONDS - _pbt0))"
    else
      printf '  · 파이썬 전역 묶음 (%s) — uv 가 져 pip 으로 하나씩 다시 깐다: %s (%s초)\n' "${_pbn# }" \
        "$(awk -F'\t' '{print $2; exit}' "$_pbfl" 2>/dev/null)" "$((SECONDS - _pbt0))"
      while IFS="$GQ_SEP" read -r _pbf _pbt <&4; do install_one "$_pbf" "$_pbt"; done 4< "$_pbq"
    fi
    rm -f "$_pbq" "$_pbfl"
  }
  # ── 깔 차례를 깐다 — 릴리스 자산은 배경에서 나란히, npm-global · pip-user 는 한 번에, 나머지는 하나씩 ──────────
  #    받기는 망을 기다리는 일이라 겹쳐도 서로 안 늦춘다 — 릴리스 자산을 먼저 배경에 띄우고 그동안 앞에서 나머지를 깐다.
  #    ⚠ 배경 작업은 출력 · 실패 기록 · 임시 파일을 작업마다 제 자리(`<작업 폴더>/<번호>.*`)에 둔다 — 한 파일에 같이
  #      적으면 줄이 섞인다. 다 끝난 뒤 차례대로 붙이고 작업 폴더째 걷는다. 성패는 이 뒤 다시 재기가 도구마다 낸다 —
  #      여기서는 판정을 안 낸다.
  install_queue() {  # install_queue <차례 파일> — 표준 입력은 부르는 쪽이 뗀다(`</dev/null`)
    _iqd="$(mktemp -d)"; _iqk=0; _iqpids=''; _iqn=''
    while IFS="$GQ_SEP" read -r _iqf _iqt _iqi _iqrest <&4; do
      [ "$_iqi" = github-release-binary ] || continue
      _iqk=$((_iqk + 1)); _iqw="$_iqd/$_iqk"
      mkdir -p "$_iqw.tmp"; printf '%s' "$_iqt" > "$_iqw.name"
      # 받기의 초는 작업이 안에서 찍는다 — 바깥에서 재면 앞에서 도는 npm · winget 을 기다린 초가 섞인다.
      # 4 번은 닫고 띄운다 — 차례 파일을 같이 쥐면 작업이 읽는 만큼 이 고리의 읽기 자리가 밀린다.
      ( printf '%s\n' "$SECONDS" > "$_iqw.t0"
        TMPDIR="$_iqw.tmp"; export TMPDIR; FAILS="$_iqw.fail"
        install_tool "$_iqf" "$_iqt"; _iqr=$?
        printf '%s\n' "$SECONDS" > "$_iqw.t1"
        exit "$_iqr" ) 4<&- > "$_iqw.log" 2>&1 &
      _iqpids="$_iqpids $!"; _iqn="$_iqn $_iqt"
    done 4< "$1"
    install_npm_batch "$1"
    install_pip_batch "$1"
    while IFS="$GQ_SEP" read -r _iqf _iqt _iqi _iqrest <&4; do
      case "$_iqi" in github-release-binary|npm-global|pip-user) continue ;; esac
      install_one "$_iqf" "$_iqt"
    done 4< "$1"
    [ -n "$_iqpids" ] || { rm -rf "$_iqd"; return 0; }
    _iqj=0; _iqs=''; _iqe=''
    for _iqp in $_iqpids; do
      _iqj=$((_iqj + 1)); _iqw="$_iqd/$_iqj"
      wait "$_iqp"; _iqr=$?
      # 신호로 죽은 작업은 `try` · `nogo` 가 적을 틈이 없다 — 여기서 적지 않으면 ❌ 가 사유 없이 서고, 낡은 실행파일이 남은
      #   자리에서는 다시 재기가 「앞선 옛 것이 가린다」로 읽어 진짜 까닭이 가려진다.
      _iqm=''
      if [ "$_iqr" -ge 128 ]; then _iqm="설치 작업이 신호로 끝났다 (rc $_iqr)"
      elif [ "$_iqr" -ne 0 ] && [ ! -s "$_iqw.fail" ]; then _iqm="설치 작업이 사유를 안 남기고 끝났다 (rc $_iqr)"; fi
      if [ -n "$_iqm" ]; then
        IFS= read -r _iqnm < "$_iqw.name"
        printf '%s\t%s\n' "$_iqnm" "$_iqm" >> "$_iqw.fail"
      fi
      # 받기의 초 — 가장 이른 시작부터 가장 늦은 끝까지(받고 풀어 놓기까지). 끝을 못 찍고 죽은 작업은 끝에 안 든다
      _iqv=''; [ -s "$_iqw.t0" ] && IFS= read -r _iqv < "$_iqw.t0"
      [ -n "$_iqv" ] && { [ -z "$_iqs" ] || [ "$_iqv" -lt "$_iqs" ]; } && _iqs="$_iqv"
      _iqv=''; [ -s "$_iqw.t1" ] && IFS= read -r _iqv < "$_iqw.t1"
      [ -n "$_iqv" ] && { [ -z "$_iqe" ] || [ "$_iqv" -gt "$_iqe" ]; } && _iqe="$_iqv"
    done
    _iqsec='?'; [ -n "$_iqs" ] && [ -n "$_iqe" ] && _iqsec=$((_iqe - _iqs))
    printf '  · 릴리스 자산 (%s) — 나란히 받았다 (%s초)\n' "${_iqn# }" "$_iqsec"
    _iqj=0
    while [ "$_iqj" -lt "$_iqk" ]; do
      _iqj=$((_iqj + 1))
      [ -s "$_iqd/$_iqj.log" ] && cat "$_iqd/$_iqj.log"
      [ -s "$_iqd/$_iqj.fail" ] && cat "$_iqd/$_iqj.fail" >> "$FAILS" 2>/dev/null
    done
    rm -rf "$_iqd"
  }
  browsers_ready() {  # browsers_ready <선언파일> <이름> — 브라우저는 패키지와 따로 온다
    # 설치 안이 아니라 따로 서는 까닭 — 줄기가 `프로브 실패 → 설치`라 패키지가 한 번 깔린 뒤로는 설치가 안 불리는데,
    #   패키지가 있다고 브라우저가 있는 것이 아니다(컨테이너가 새로 뜨면 브라우저만 사라진다). 그래서 프로브와 무관하게
    #   전역 걸음이 도구마다 한 번 댄다. 받을지 말지는 스크립트가 스스로 가른다 — 있으면 두고, 없으면 그때의 최신을 받는다.
    _f="$1"; _t="$2"
    _br=''; _skipname=''; _fb=''
    decl_pick_v "$_f" "$_t" browsers skip-browsers-env browsers-fallback
    _br="${_dpv[0]:-}"; _skipname="${_dpv[1]:-}"; _fb="${_dpv[2]:-}"
    [ -n "$_br" ] || return 0
    _skipval=""; [ -n "$_skipname" ] && _skipval="${!_skipname:-}"
    [ -z "$_skipval" ] || return 0
    [ -n "$_fb" ] || return 0
    # 경로는 **그 선언을 든 저장소** 기준이다(선언은 <저장소>/.claude/ 에 산다) — 그래서
    # 몸통은 무엇을 받는지도 어디서 받는지도 모른 채로 남는다.
    _fbroot="$(dirname "$(dirname "$_f")")"
    [ -f "$_fbroot/$_fb" ] || return 0
    _bt0=$SECONDS
    # 판정을 같이 싣는다 — 스크립트의 마지막 `[browser]` 줄(받았다 / 이미 있다). 초만 찍으면
    # 「받는 데 30초」와 「있는 것 확인에 30초」가 같은 얼굴이라 헛받기가 안 보인다.
    if try "$_t" bash "$_fbroot/$_fb"; then
      printf '  · %s — 브라우저 뒷길 (%s초 · %s)\n' "$_t" "$((SECONDS - _bt0))" "${TRY_LAST#\[browser\] }"
    else
      printf '  · %s — 브라우저 뒷길이 졌다 (%s초 · %s)\n' "$_t" "$((SECONDS - _bt0))" "${TRY_LAST#\[browser\] }"
    fi
  }
  wire_tool() {  # wire_tool <선언파일> <이름> — node-link: 이름 해석이 되게 만든다
    _f="$1"; _t="$2"
    _wg=''; _mod=''; _env=''; _wod=''
    decl_pick_v "$_f" "$_t" wiring probe-target wiring-env on-demand
    _wg="${_dpv[0]:-}"; _mod="${_dpv[1]:-}"; _env="${_dpv[2]:-}"; _wod="${_dpv[3]:-}"
    [ "$_wg" = node-link ] || return 0
    # 닿으면 그 답을 적는다 — 진단이 같은 물음을 다시 안 띄우고 인용한다(`repo_verified` 곁말).
    # 저장소 안에 그 이름이 아직 없으면 묻지 않고 바로 잇는다 — 갓 받은 저장소에서 이 물음은 늘 지고, node 한 번이 맨바닥 VDI
    #   에서 몇 초다. 바깥 자리에서 풀렸을 이름에 정션이 하나 더 설 뿐이고, 닿나는 잇고 난 뒤의 물음이 잰다.
    [ -e "$PROJECT_DIR/node_modules/$_mod" ] && probe_tool node-resolvable "$_mod" "" &&
      { repo_verified_put "$_f" "$_t" node-resolvable "$_mod"; return 0; }
    # ⚠ 못 건 배선은 실패로 적는다 — 이 걸음 뒤에 지문 도장이 찍히므로(「선언 지문 굳히기」) 조용히 나가면 그 저장소는
    #   「배선됐다」로 굳고, 다음 세션(auto)도 재설치(`--needs-install`)도 파일만 봐서 영영 다시 안 건다. 전역 도구가 저장소
    #   걸음보다 늦게 서는 판(노드가 설치 도중에 들어온 새 PC)이 그 자리다. 적어 두면 `--needs-install` 이 1 을 내 다음
    #   배포가 이 걸음을 다시 돌고, auto 는 매 세션 사유를 알린다.
    # on-demand 는 빼고 적는다 — 그 도구는 전역에 없는 것이 정상이다(부르는 자가 제 손으로 찾는다).
    [ "$_wod" = yes ] && return 0
    npm_root_g; _groot="$NPM_ROOT_G"
    [ -n "$_groot" ] ||
      { nogo "$_t" "배선을 못 걸었다 — npm 이 없다. 노드를 깔면 다음 설치가 잇는다"; return 0; }
    [ -d "$_groot/$_mod" ] ||
      { nogo "$_t" "배선을 못 걸었다 — 전역에 $_mod 가 아직 없다. 전역 설치가 선 뒤 다음 설치가 잇는다"; return 0; }
    # 전역 설치는 저장소 node_modules 밖이라 import 가 못 찾는다 — 저장소 안으로 건다.
    # ⚠ npm ci 가 node_modules 를 지우고 다시 만든다 — 그래서 「노드 축」 뒤에 선다.
    # ⚠ 스코프 패키지는 중간 폴더가 먼저 서야 한다 — `@scope/name` 은 링크 자리가 `node_modules/@scope/name` 이라, 뿌리만
    #   만들면 `ln` 이 조용히 진다.
    mkdir -p "$(dirname "$PROJECT_DIR/node_modules/$_mod")" 2>/dev/null
    if [ "$OS" = linux ]; then
      ln -sfn "$_groot/$_mod" "$PROJECT_DIR/node_modules/$_mod" 2>/dev/null || true
    elif [ ! -e "$PROJECT_DIR/node_modules/$_mod" ]; then
      # Git Bash 는 심링크를 못 건다 — 정션(관리자 권한 불요)으로 같은 효과를 낸다.
      # ⚠ 명령 전체를 한 문자열로 주면 cmd 인용이 깨진다 — 낱개 인자 + //J 로 넘긴다.
      cmd //c mklink //J "$(cygpath -w "$PROJECT_DIR/node_modules/$_mod")" "$(cygpath -w "$_groot/$_mod")" \
        >/dev/null 2>&1 || true
    fi
    probe_tool node-resolvable "$_mod" "" && { repo_verified_put "$_f" "$_t" node-resolvable "$_mod"; return 0; }
    # 이름 해석이 그래도 안 되면 소비자 계약(환경변수)으로 넘긴다 — 이름은 선언이 든다(`_env` 는 위 조회가 이미 읽었다).
    # 진입점을 손으로 찾지 않는다 — 폴더를 넘긴다. `index.js` 는 추측이라 그 이름이 아닌 패키지에서는 배선이 조용히 안
    #   선다. 진입점의 진본은 그 패키지의 `package.json` 이고 그것을 읽는 자는 받는 쪽의 해석기다.
    _entry="$_groot/$_mod"
    if [ -n "$_env" ]; then
      # 이 훅 **안에서도** 곧바로 선다 — 아래 걸음이 이 값을 본다. 파일로만 내보내면
      # 다음 세션에서야 서고, 이번 세션의 뒷걸음은 배선 없이 돈다.
      export "$_env=$_entry"
      [ -n "${CLAUDE_ENV_FILE:-}" ] && echo "export $_env=\"$_entry\"" >> "$CLAUDE_ENV_FILE"
      if [ "$OS" = linux ] && [ -w /etc/profile.d ] 2>/dev/null; then
        printf 'export %s="%s"\n' "$_env" "$_entry" > "/etc/profile.d/${PROJECT_NAME}-${_t}.sh"
      fi
    else
      # 넘길 계약도 없으면 이름 해석이 안 선 채로 남는다 — 위와 같은 까닭으로 적는다.
      nogo "$_t" "배선을 걸었는데 저장소 안에서 $_mod 가 안 풀린다 — node_modules/$_mod 를 본다"
    fi
    return 0
  }
  # ── 전역 자리의 값 배선 — 정션이 아니라 값 하나다. 늘 0 ──
  #    저장소 배선(`wire_tool`)은 `node_modules` 에 정션을 걸어 저장소 안에서 이름이 풀리게 한다. 전역 갈래에는 걸 저장소가
  #    없다 — 여기서 서야 하는 것은 바로 뒤의 브라우저 뒷길이 「playwright 가 이미 브라우저를 들고 있나」를 그 모듈에 물을
  #    수 있게 하는 것뿐이다. 그 값의 이름은 선언이 든다(`wiring-env`) — 몸통은 여기서도 도구 이름을 모른다. 홈에 거는
  #    정션은 따로 선다(`wire_node_home`).
  wire_global() {  # wire_global <선언파일> <이름>
    _wf="$1"; _wn="$2"
    _we=''; _wm=''
    decl_pick_v "$_wf" "$_wn" wiring-env probe-target
    _we="${_dpv[0]:-}"; _wm="${_dpv[1]:-}"
    [ -n "$_we" ] || return 0
    [ -n "$_wm" ] || return 0
    npm_root_g || return 0
    _wr="$NPM_ROOT_G"
    [ -d "$_wr/$_wm" ] || return 0
    export "$_we=$_wr/$_wm"
  }
  # ── 홈 배선 — 전역 선언의 node-link 이름을 홈 `.node_modules` 에 잇는다. 늘 0 · 진 것은 실패 기록과 `GDOWN` ──
  #    자리 · 이름 · 까닭은 `node_home_wanted` 곁말이 든다. 전역 설치 뒤에 선다 — 이을 실물이 npm 전역에 서 있어야 한다.
  #    자리의 꼴로 가른다:
  #      없다                잇는다
  #      매달린 링크다        걷고 다시 잇는다 — 가리키는 것이 없어 걷어도 잃는 것이 없다(npm 전역 자리가 옮겨 갔다 등)
  #      그 실물을 가리킨다    둔다
  #      그 밖의 것이다        안 덮고 실패로 적는다 — 사람이 둔 사본이나 다른 자리의 판일 수 있고, 덮으면 그것이 사라진다.
  #                          두면 저장소 밖의 소비자는 설치가 안 올리는 그것을 쓴다
  #    잇고 나면 node 에 묻는다 — 거는 것과 풀리는 것은 다른 명제다. 파일 시스템 뿌리에서 NODE_PATH 를 걷고 맨 이름을
  #    `require.resolve` 로 푼다 — 그 자리에는 Node 전역 폴더만 남아, 홈을 잘못 골랐거나 링크가 안 섰으면 여기서 진다.
  #    npm 전역에 그 패키지가 없으면 잇지 않고 기록만 남긴다 — 줄은 그 도구의 ❌ 가 이미 냈다. 기록은 세션의 대조
  #    (`node_home_missing`)가 같은 자리를 매 세션 다시 띄우지 않게 하려는 것이다.
  #    ⚠ 고리는 차례를 4 번으로 읽고 표준 입력을 뗀다 — `npm` · `node` · `cmd` 가 표준 입력을 먹으면 남은 차례가 사라진다.
  wire_node_home() {
    _nht0=$SECONDS; _nhok=''
    _nhq="$(node_home_wanted "$GCONF")"
    [ -n "$_nhq" ] || return 0
    node_home_dir
    while IFS="$_TAB" read -r _nhn _nhm <&4; do
      if [ -z "$NODE_HOME" ]; then
        _nhw="홈 배선을 못 걸었다 — Node 가 볼 홈이 없다(USERPROFILE · HOME 이 비었다)"
        printf '  ❌ %s — %s\n' "$_nhn" "$_nhw"; nogo "$_nhn" "$_nhw"; GDOWN=$((GDOWN + 1)); continue
      fi
      if ! npm_root_g || [ ! -d "$NPM_ROOT_G/$_nhm" ]; then
        nogo "$_nhn" "홈 배선을 못 걸었다 — npm 전역에 $_nhm 가 없다. 전역 설치가 선 뒤 다음 설치가 잇는다"
        continue
      fi
      _nhg="$NPM_ROOT_G/$_nhm"; _nhl="$NODE_HOME/.node_modules/$_nhm"
      if [ -L "$_nhl" ] && [ ! -e "$_nhl" ]; then rm -f "$_nhl" 2>/dev/null; fi
      if [ -e "$_nhl" ] || [ -L "$_nhl" ]; then
        # 같은 자리인가는 글자가 아니라 파일로 견준다(`-ef`) — Git Bash 는 링크 너머를 마운트 꼴(`/tmp/…`)로 내기도 해서
        #   글자로 견주면 같은 자리가 다르게 읽힌다.
        if [ ! "$_nhl" -ef "$_nhg" ]; then
          _nhw="홈 배선을 못 걸었다 — $_nhl 에 다른 것이 서 있다(안 덮는다). 치우면 다음 설치가 잇는다"
          printf '  ❌ %s — %s\n' "$_nhn" "$_nhw"; nogo "$_nhn" "$_nhw"; GDOWN=$((GDOWN + 1)); continue
        fi
      else
        # ⚠ 스코프 패키지는 중간 폴더가 먼저 서야 한다 — `wire_tool` 과 같은 함정이다.
        mkdir -p "$(dirname "$_nhl")" 2>/dev/null
        if [ "$OS" = linux ]; then
          ln -sfn "$_nhg" "$_nhl" 2>/dev/null || true
        else
          # Git Bash 는 심링크를 못 건다 — 정션(관리자 권한 불요)이고, 인자는 낱개로 넘긴다(`wire_tool` 과 같은 함정).
          cmd //c mklink //J "$(cygpath -w "$_nhl")" "$(cygpath -w "$_nhg")" >/dev/null 2>&1 || true
        fi
      fi
      if ( cd / && env -u NODE_PATH node -e 'require.resolve(process.argv[1])' "$_nhm" ) >/dev/null 2>&1; then
        _nhok="$_nhok $_nhn"
      else
        _nhw="홈 배선을 걸었는데 저장소 밖에서 $_nhm 가 안 풀린다 — node 가 $NODE_HOME/.node_modules 를 안 보거나 링크가 안 섰다"
        printf '  ❌ %s — %s\n' "$_nhn" "$_nhw"; nogo "$_nhn" "$_nhw"; GDOWN=$((GDOWN + 1))
      fi
    done 4<<EOF </dev/null
$_nhq
EOF
    printf '  · 홈 배선 — 전역 선언의 node-link 이름을 %s 에 잇는다%s (%s초)\n' \
      "${NODE_HOME:-?}/.node_modules" "${_nhok:+ · 풀린다:$_nhok}" "$((SECONDS - _nht0))"
  }

  # ── 전역형 도구 — 기계에 한 번이다 ─────────────────────────────────
  #    전역 선언과 작업 루트에 붙은 모든 저장소의 전역형 선언을 이름으로 합쳐 같은 이름은 한 번만 깐다. 브라우저 뒷길도
  #    여기서 한 번. 저장소 고리 안에 두면 프로브 비용이 저장소 수에 비례하고, 저장소 안의 import 로 묻는 프로브가 정션
  #    전에 져서 `npm install -g` 가 저장소마다 되풀이된다 — 「전역은 한 번, 저장소는 배선만」이다.
  #    프로브를 빼서 빨리 하지 않는다 — 「깔린 것과 닿는 것은 다른 명제」다(이 파일 머리말). 줄인 것은 재는 일이 아니라
  #    묻는 횟수다.
  #    판정을 여기서 낸다 — 이 갈래는 진단 단계(저장소의 물음)를 안 지나므로, 여기서 말하지 않으면 무엇이 섰는지 아무 데도
  #    안 남는다. 설치의 목표는 「깔기를 돌았다」가 아니라 환경이 서 있다이다.
  GDOWN=0
  # ── 이 실행이 확인한 것을 적는다 — 캐시가 아니라 같은 실행의 인용문이다 ──────
  #    `CLAUDE_CONFIG_RUN` 은 배포 한 번을 가리키는 표식이고 그것을 세우는 자는 `deploy.ps1` 하나다. 표식이 없으면(세션 auto
  #    · `--check` · 사람이 손으로 부른 설치) 아무것도 안 적는다 — 그러면 저장소 진단도 볼 것이 없어 매번 프로브한다.
  #    ⚠ ✅ 명부에는 ✅ 만 적는다 — ❌ 를 적으면 저장소 진단이 안 선 도구를 「확인했다」로 읽는다. ❌ 는 따로 ❌ 명부
  #      (`GDOWNED`)에 적는다 — 저장소 진단이 같은 실패를 저장소마다 또 세지 않게 인용한다(`render_decl`).
  #    이름과 프로브 대상을 함께 적는다 — 이름만 적으면 대상이 다른 선언(같은 이름, 딴 모듈)이 같은 명제로 읽힌다. 어긋나면
  #    인용하지 않는 것이 규율이다. 줄의 꼴은 `global_run_put` 이 든다.
  gverified_put() {  # gverified_put <이름> <probe-target>
    global_run_put "$GVERIFIED" "$1" "$2"
  }
  install_global() {
    _gseen=""; _gl="$(mktemp)"; _gq="$(mktemp)"; GQ_SECS=''
    # 깔 차례의 칸 구분자 — 빈 칸(판을 못 읽었다)이 있어 공백류가 아닌 글자라야 칸이 안 접힌다
    GQ_SEP="$(printf '\037')"
    # 이번 실행의 명부는 **이번 실행이 처음부터 짓는다** — 이어 적으면 지난 실행에서 ✅ 였다가
    # 이번에 ❌ 인 도구가(❌ 명부는 그 반대가) 옛 줄로 살아남는다. 표식이 없으면 파일에 손도 안 댄다.
    [ -z "${CLAUDE_CONFIG_RUN:-}" ] || : > "$GVERIFIED" 2>/dev/null || true
    [ -z "${CLAUDE_CONFIG_RUN:-}" ] || : > "$GDOWNED" 2>/dev/null || true
    global_conf_list > "$_gl" 2>/dev/null
    # ── 걸음은 셋이다 — 다 재고 → 깔 것만 한꺼번에 깔고(`install_queue`) → 깐 것을 하나씩 다시 잰다.
    #    닿는 도구의 줄은 재는 자리에서 바로 내고, 깐 도구의 줄은 다시 재는 자리에서 차례대로 낸다.
    # ⚠ 걸린 초는 줄 끝에 붙는다 — 재는 자(installer · deploy)가 줄 앞을 보므로 앞은 안 바꾼다.
    #   깐 도구의 줄은 제 두 번의 재기에 하나씩 깐 초(`install_one`)를 더한다. 묶어 깐 초는 묶음 줄이 든다 —
    #   도구마다 붙이면 합이 실제보다 부푼다. `npm 전역 묶음` 은 그 한 번의 초고, `릴리스 자산` 은 작업들이 안에서
    #   찍은 가장 이른 시작부터 가장 늦은 끝까지 — 받고 풀어 놓기까지다(앞에서 도는 npm · winget 과 겹친 초라 걸음
    #   합에 더하지 않는다).
    # ⚠ 고리들은 차례를 4 번으로 읽고 표준 입력을 뗀다 — 프로브 · 깔기 · 브라우저 뒷길이 표준 입력을 먹으면 남은
    #   차례가 사라지고, 사람이 터미널에서 부른 판에서는 숨은 물음이 그 입력을 기다리며 멎는다.
    while IFS= read -r _gf <&4; do
      [ -f "$_gf" ] || continue
      for _gn in $(decl_sections "$_gf"); do
        _gi=''; _god=''; _gcb=''; _gtg=''; _gbn=''
        decl_pick_v "$_gf" "$_gn" install on-demand called-by probe-target bin
        _gi="${_dpv[0]:-}"; _god="${_dpv[1]:-}"; _gcb="${_dpv[2]:-}"; _gtg="${_dpv[3]:-}"; _gbn="${_dpv[4]:-}"
        global_kind "$_gi" || continue
        case " $_gseen " in *" $_gn "*) continue ;; esac
        _gseen="$_gseen $_gn"
        # on-demand 는 안 깐다 — 부르는 자가 제 손으로 찾는다(선언 필드 표). 이름은 찍는다:
        # 안 찍으면 「선언했는데 왜 안 깔렸나」를 다음 사람이 훅에서 판다.
        if [ "$_god" = yes ]; then
          # 첫 낱말은 셸이 뗀다 — `cut` 을 띄우면 도구마다 프로세스가 하나 더 뜬다
          printf '  · %s — 필요할 때 깐다 (on-demand · %s)
' "$_gn" "${_gcb%% *}"
          continue
        fi
        # 밀 때는 「있나」에서 멈추지 않는다 — 「있나」와 「최신인가」는 다른 명제라, 있으면 건너뛰는 규칙으로는 영영 안
        # 올라간다. 그래서 깔린 판과 최신 판을 견주고 다를 때만 다시 깐다(`tool_version_*`). 둘 중 하나라도 못 읽으면 다시
        # 깐다 — 견주기가 져서 도구가 낡는 일은 없게 한다.
        _gt0=$SECONDS; _gvh=''; _gvw=''
        # 못 타는 설치법 — 있으면 초록, 없으면 비켜선다. 판 견주기도 안 한다(올릴 손이 없다).
        if ! kind_here "$_gi"; then
          if probe_global "$_gf" "$_gn"; then
            printf '  ✅ %s — 이미 닿는다 (전역) (%s초)\n' "$_gn" "$((SECONDS - _gt0))"
            gverified_put "$_gn" "$_gtg"
          else
            printf '  · %s — 이 자리(%s)에서는 안 깐다 — 설치법 %s 가 여기서 안 선다\n' "$_gn" "$OS" "$_gi"
          fi
          continue
        fi
        # winget 이 든 릴리스 바이너리는 판을 견주지도 않는다 — 깔지도 올리지도 않는다(`grb_foreign`).
        GRB_FOREIGN=''; _gvh=''   # 앞 도구의 판이 이 도구 줄에 안 묻게 — 다른 손 갈래는 판을 안 잰다
        if probe_global "$_gf" "$_gn" &&
           { { [ "$_gi" = github-release-binary ] && grb_foreign "$_gtg"; } ||
             [ -z "${UPGRADE:-}" ] ||
             { _gvh="$(tool_version_have "$_gf" "$_gn" || true)"
               _gvw="$(tool_version_latest "$_gf" "$_gn" || true)"
               # 파이썬 패키지는 깔린 판이 받을 판보다 높아도 최신이다 — 받을 판은 wheel 이 있는 판이라, 소스로 빌드해 깐
               #   더 새 판이 그보다 높게 선다. 다른 갈래는 같아야 한다 — 박은 판보다 높으면 그 판으로 내려 깐다.
               [ -n "$_gvh" ] && { [ "$_gvh" = "$_gvw" ] ||
                 { [ "$_gi" = pip-user ] && [ -n "$_gvw" ] && ver_ge "$_gvh" "$_gvw"; }; }; }; }; then
          printf '  ✅ %s — 이미 닿는다 (전역)%s%s (%s초)\n' "$_gn" "${_gvh:+ · 최신 $_gvh}" \
            "${GRB_FOREIGN:+ · 다른 손이 든다($GRB_FOREIGN) — 훅은 깔지도 올리지도 않는다}" "$((SECONDS - _gt0))"
          # 다른 손이 드는데 훅 자리에도 제 사본이 남았으면 비킨다 — 안 비키면 PATH 앞에 선 그 사본(Git Bash 는 `~/bin` 이
          #   앞이다)이 계속 불리면서 이제 아무도 안 올려 낡는다. 지우지 않고 이름만 바꾼다 — 이름이 바뀌면 PATH 에서 안 풀린다.
          #   다른 손이 서는 것은 윈도뿐이라(`grb_foreign`) 훅이 놓는 이름(`<bin>.exe` · `install_tool`)만 본다.
          if [ -n "$GRB_FOREIGN" ] && [ -n "$_gbn" ] && [ -e "$GRB_HOME/$_gbn.exe" ]; then
            _gro="$GRB_HOME/$_gbn.exe"; _grn="$GRB_HOME/$_gbn.paisetup-retired"
            # `-n` — 앞서 비킨 것이 있으면 덮지 않는다. 덮지 않았으면 원본이 남으므로 남았나로 가른다
            mv -n "$_gro" "$_grn" 2>/dev/null
            if [ -e "$_gro" ]; then
              printf '  ⚠ %s — 훅 자리의 사본을 못 비켰다(%s) — 도는 중이거나 앞서 비킨 %s 가 있다. 두 벌이 PATH 에 남는다\n' \
                "$_gn" "$_gro" "$_grn"
            else
              printf '  · %s — 훅 자리의 사본을 비켰다(%s → %s) — 이제 다른 손의 것만 닿는다\n' "$_gn" "$_gro" "$_grn"
            fi
          fi
          gverified_put "$_gn" "$_gtg"
          wire_global "$_gf" "$_gn"
          browsers_ready "$_gf" "$_gn"
        else
          # 깔 차례 — 칸: 선언파일 · 이름 · 설치법 · 프로브 대상 · 깔린 판 · 최신 판 · 이 재기에 든 초
          printf '%s\n' "$_gf$GQ_SEP$_gn$GQ_SEP$_gi$GQ_SEP$_gtg$GQ_SEP$_gvh$GQ_SEP$_gvw$GQ_SEP$((SECONDS - _gt0))" >> "$_gq"
        fi
      done
    done 4< "$_gl" </dev/null
    [ -s "$_gq" ] && install_queue "$_gq" </dev/null
    while IFS="$GQ_SEP" read -r _gf _gn _gi _gtg _gvh _gvw _gtp <&4; do
      case "$GQ_SECS" in *" $_gn="*) _gxs="${GQ_SECS##* "$_gn"=}"; _gxs="${_gxs%% *}" ;; *) _gxs=0 ;; esac
      _gt0=$((SECONDS - _gtp - _gxs))
      if probe_global "$_gf" "$_gn"; then
        # 민 자리면 무엇이 무엇으로 갔나를 적는다 — 새 판이 규칙을 바꿔 어제 통과한 파일이
        # 막히면, 까닭을 짚을 자리가 이 한 줄이다.
        # ⚠ 설치가 졌나는 종료코드가 아니라 실패 기록으로 가른다 — 갈래마다 끝 명령(`rm` 등)이 종료코드를 덮어
        #   `install_tool` 의 값을 못 믿는다. 이 실행 머리에서 비운 기록에 이 도구의 줄이 섰으면 졌다 — 낡은 실행파일이
        #   남아 프로브는 참이어도, 「다시 깔았다」나 「옛 것이 가린다」로 읽으면 진짜 사유(받기가 막힌 망 등)가 가려진다.
        _gvf="$(awk -F'\t' -v k="$_gn" '$1==k{print $2; exit}' "$GFAILS" 2>/dev/null)"
        _gvn=''; [ -n "$_gvh" ] && _gvn="$(tool_version_have "$_gf" "$_gn" || true)"
        if [ -n "$_gvf" ]; then _gvm="닿지만 설치가 졌다 — ${_gvf}${_gvn:+ · 지금 $_gvn}${_gvw:+ (최신 $_gvw)}"
        elif [ -z "$_gvh" ]; then _gvm='이번에 깔았다'
        elif [ "$_gvn" != "$_gvh" ]; then _gvm="새 판으로 올렸다: $_gvh → $_gvn"
        elif [ -z "$_gvw" ]; then _gvm="다시 깔았다 — 최신 판을 못 읽었다 · 지금 $_gvn"
        else
          # 깔았는데 판이 그대로다 — 받은 자리보다 앞선 옛 것이 이름을 쥐고 있다.
          _gvm="다시 깔았는데 여전히 $_gvn 다 (최신 $_gvw) — 앞선 옛 것: $(command -v "$_gtg" 2>/dev/null || echo '?')"
        fi
        printf '  ✅ %s — %s (전역) (%s초)\n' "$_gn" "$_gvm" "$((SECONDS - _gt0))"
        gverified_put "$_gn" "$_gtg"
      else
        printf '  ❌ %s — 안 닿는다%s (%s초)\n' "$_gn" \
          "$(awk -F'\t' -v k="$_gn" '$1==k{printf " · 설치 실패: %s", $2; exit}' "$GFAILS" 2>/dev/null)" \
          "$((SECONDS - _gt0))"
        GDOWN=$((GDOWN + 1))
        global_run_put "$GDOWNED" "$_gn" "$_gtg"
      fi
      wire_global "$_gf" "$_gn"
      browsers_ready "$_gf" "$_gn"
    done 4< "$_gq" </dev/null
    rm -f "$_gl" "$_gq"
  }
  if [ -n "$DO_GLOBAL" ]; then
    echo "전역: 전역형 도구 — 기계에 한 번 깐다 · 깔리는 자리는 저장소가 아니라 홈이다 ($(home_hook_root) 에 붙은 저장소의 선언까지 합친다)"
    # 전역 갈래의 실패는 기계 한 자리에 적는다 — `try`·`nogo` 가 보는 이름을 그 동안만 바꾼다
    _savefails="$FAILS"; FAILS="$GFAILS"
    install_global
    wire_node_home
    FAILS="$_savefails"
  fi

  # ── 세션의 python3 — 리눅스는 전역 선언(`probe = python-version`)의 판을 기계 파이썬으로 세운다 ──────────────
  #    설치기가 안 도는 자리(클라우드 컨테이너)라 이 걸음이 든다 — 윈도우는 설치기가 같은 선언에서 winget id 를 지어 깐다.
  #    uv 의 `--default` 가 `~/.local/bin` 에 `python3` · `python` 링크를 세우고 시스템 파이썬은 그대로 둔다. 판을 올리면
  #    전역 지문이 바뀌어 다음 세션이 이 걸음을 다시 돈다.
  #    재는 자리는 `~/.local/bin/python3` 다 — 도구 셸은 그 폴더가 PATH 맨 앞이라(`wire_python_path` 곁말) 거기 선 것이
  #    세션의 python3 다. 그 자리의 꼴로 가른다:
  #      비었다          PATH 의 python3 이 그 판이면 둔다 · 아니면 uv 로 세운다
  #      uv 의 링크다    그 판이면 둔다 · 아니면 uv 로 다시 세운다
  #      그 밖의 것이다  안 건드리고 그렇다고 한 줄 낸다 — 저장소 venv 감싸개면 그 자리의 python3 는 그 venv 이고 venv 의
  #                      판은 「파이썬 축」이 맞춘다. uv 는 제가 안 세운 파일을 안 덮고 경고만 남긴 채 0 으로 끝나므로,
  #                      불러도 같은 거절이 매번 되풀이될 뿐이다
  #    전역 선언만 읽는다 — 저장소 선언이 이기는 것은 그 저장소의 venv 까지고, 기계에 하나인 python3 는 전역 판을 따른다.
  #    진 것은 까닭을 달고 꺼진 검사로 센다 — `PY3_WHY` 를 진단 단계가 「세션의 python3」 줄로 내고, `--install` 의 종료코드가
  #    그 수에서 나온다(`--check` 는 이 걸음을 안 돈다). 저장소를 안 드는 갈래는 진단에 안 가므로 `GDOWN` 이 같은 몫을 든다.
  #    ⚠ uv 의 자리를 못 읽은 링크(`uv_link` 의 2)는 「uv 것이 아니다」로 안 보고 다시 세우는 쪽으로 간다 — 모르는 것을 둘
  #      쪽으로 읽으면 틀린 판이 소리 없이 남는다.
  if [ -n "$DO_GLOBAL" ] && [ "$OS" = linux ]; then
    _gpv=''; _gpn=''
    for _rpn in $(decl_sections "$GCONF"); do
      [ "$(decl_get "$GCONF" "$_rpn" probe)" = python-version ] || continue
      _gpv="$(decl_get "$GCONF" "$_rpn" probe-target)"; _gpn="$_rpn"
    done
    _gl3="$HOME/.local/bin/python3"
    if [ "$(ver_num "$_gpv")" -eq 0 ]; then
      echo "  · python3 — 전역 선언에 판 일치 절(probe = python-version)이 없어 세션의 python3 를 안 맞춘다"
    elif { [ -e "$_gl3" ] || [ -L "$_gl3" ]; } && { _ul=0; uv_link "$_gl3" || _ul=$?; [ "$_ul" -eq 1 ]; }; then
      printf '  · %s — %s 가 uv 의 링크가 아니라(저장소 venv 감싸개 등) 기계 파이썬을 안 건드린다 · 그 자리는 지금 %s\n' \
        "$_gpn" "$_gl3" "$("$_gl3" -V 2>&1 | tail -1)"
    else
      _gt0=$SECONDS
      _gpc=python3; { [ -e "$_gl3" ] || [ -L "$_gl3" ]; } && _gpc="$_gl3"
      if [ "$(py_num "$_gpc")" = "$(ver_num "$_gpv")" ]; then
        printf '  ✅ %s — 세션의 python3 가 선언한 판(%s)이다 (전역) (%s초)\n' "$_gpn" "$_gpv" "$((SECONDS - _gt0))"
      else
        _savefails="$FAILS"; FAILS="$GFAILS"; TRY_LAST=''
        if ! command -v uv >/dev/null 2>&1; then
          nogo "$_gpn" "uv 가 없어 python3 를 $_gpv 로 못 세운다 — 전역 선언의 [uv] 가 서야 한다" || true
        elif uv_fresh && try "$_gpn" uv python install "$_gpv" --default; then
          _gpc=python3; { [ -e "$_gl3" ] || [ -L "$_gl3" ]; } && _gpc="$_gl3"
          [ "$(py_num "$_gpc")" = "$(ver_num "$_gpv")" ] ||
            nogo "$_gpn" "uv 가 0 으로 끝났는데 세션의 python3 가 그 판이 아니다 — uv 끝 줄: ${TRY_LAST:-없음}" || true
        fi
        FAILS="$_savefails"
        _gpw="$(awk -F'\t' -v k="$_gpn" '$1==k{print $2; exit}' "$GFAILS" 2>/dev/null)"
        if [ -z "$_gpw" ]; then
          printf '  ✅ %s — 세션의 python3 를 선언한 판(%s)으로 세웠다 (전역) (%s초)\n' "$_gpn" "$_gpv" "$((SECONDS - _gt0))"
        else
          PY3_WHY="선언한 판($_gpv)이 아니다 · 지금 $("$_gpc" -V 2>&1 | tail -1) · 설치 실패: $_gpw"
          printf '  ❌ %s — 세션의 python3 가 %s (%s초)\n' "$_gpn" "$PY3_WHY" "$((SECONDS - _gt0))"
          GDOWN=$((GDOWN + 1))
        fi
      fi
    fi
  fi

  # ── 저장소 배선 — 깔지 않는다. 잇기만 한다 ────────────────────────
  #    전역 설치는 저장소 `node_modules` 밖이라 import 가 못 찾는다 — 그 한 칸을 잇는 것이 저장소의 몫이다. 도구가 닿나는
  #    진단 단계가 도구마다 한 번 든다 — 잇는 걸음이 정션을 걸려고 이미 물어 닿은 도구는 진단이 그 답을 인용한다
  #    (`repo_verified`). 잇는 일 밖의 프로브는 여기 안 둔다 — 설치 앞에서 한 번, 진단에서 또 한 번 물으면 저장소마다 두
  #    벌이고, 판정 문구의 진본은 진단 단계 한 자리다.
  if [ -n "$DO_REPO" ]; then
    _wt0=$SECONDS
    for _conf in "$GCONF" "$PCONF"; do
      for _name in $(decl_sections "$_conf"); do
        wire_tool "$_conf" "$_name"
      done
    done
    printf '  · 배선 — 전역 도구를 저장소 node_modules 에 잇는다 (%s초)\n' "$((SECONDS - _wt0))"
  fi

  # ── 로컬 main — 컨테이너가 뜬 순간의 스냅샷에 박제된 채 남는다. 원격 최신으로 맞춘다 ──
  #    main 이 지금 체크아웃돼 있으면 건드리지 않는다 — 작업 중인 브랜치일 수 있다. 저장소 몫이라 전역 갈래에는 맞출 저장소가
  #    없다. 맞추는 몸통은 `sync_main` 한 자리다 — 리눅스 auto 도 같은 것을 배경으로 부른다.
  #    ⚠ auto 에서 배경 맞추기가 이미 떴으면 건너뛴다 — auto 가 설치로 넘어온 판에 여기서 또 부르면 같은 저장소에 fetch 둘이
  #      겹쳐 참조 잠금에서 한쪽이 지고, 거짓 「못 맞췄다」가 선다.
  #    리눅스(리모트 컨테이너)는 여기서 안 맞춘다 — 세션마다 새로 받은 클론이라 main 이 이미 지금이고, 설정 스크립트가 도는
  #      때는 git 자격이 아직 안 실려 fetch 가 「Username 을 못 읽는다」로 질 뿐이다. 같은 머신에서 훅이 다시 도는 판은 auto 의
  #      배경 맞추기(`sync_main_bg`)가 자격이 실린 세션 안에서 든다.
  if [ -n "$DO_REPO" ] && [ -z "${SYNC_BG:-}" ] && [ "$OS" != linux ]; then
    # 사유를 삼키지 않는다 — 여기가 조용히 지면 낡은 main 을 든 채 세션이 돈다. 당김과 같은 자(`git_why`)로 낸다.
    if ! _fe="$(sync_main "$PROJECT_DIR")"; then
      echo "$PROJECT_NAME: ⚠ 로컬 main 을 원격에 못 맞췄다 — $(git_why "$_fe"). 스냅샷 시점의 낡은 main 이 그대로 남는다."
    fi
  fi

  # ── 선언 지문 굳히기 — PC 세션(auto)의 「깔 것이 있나」가 이 값과 대조된다 ──
  #    실패가 남아도 굳는다 — 안 굳히면 막힌 망에서 매 세션 재설치가 돈다. 남은 실패는 auto 갈래가 매 세션 한 줄로 알려
  #    부재가 통과로 안 읽힌다.
  #    ⚠ 돈 층만 굳힌다 — 전역만 돈 갈래가 저장소 지문까지 찍으면 저장소가 깔린 적 없는데 「깔 것이 없다」가 되어, 그 침묵이
  #      무작동을 성공으로 보이게 한다.
  #    굳히는 값은 걸음 첫머리에 쥔 지문이다(`INSTALL_FP`) — 끝에 다시 재면, 그 사이 배경 당김이 선언을 바꾼 판에서 옛 선언으로
  #    깔고 새 선언의 지문을 적어 다음 세션이 새 도구를 영영 안 깐다. 첫머리 지문이면 다음 세션이 어긋남을 보고 다시 깐다.
  if [ -n "$DO_REPO" ]; then
    if [ -n "$INSTALL_FP" ]; then printf '%s\n' "$INSTALL_FP" > "$STAMP" 2>/dev/null || true
    else decl_fingerprint > "$STAMP" 2>/dev/null || true; fi
  fi
  if [ -n "$DO_GLOBAL" ]; then
    mkdir -p "$(dirname "$GSTAMP")" 2>/dev/null || true
    # 저장소 지문과 같은 까닭으로 걸음 첫머리의 지문을 굳힌다(`INSTALL_GFP`).
    if [ -n "$INSTALL_GFP" ]; then printf '%s\n' "$INSTALL_GFP" > "$GSTAMP" 2>/dev/null
    else global_fingerprint > "$GSTAMP" 2>/dev/null; fi
    # ⚠ 종료코드로 안 가른다 — 이 함수는 pipefail 아래서 지문을 다 내고도 1 을 낸다(마지막 선언 파일이 줄바꿈으로 끝나면
    #   꼬리 검사가 거짓이다). 적혔나를 파일로 본다 — 폴더 자리면 `-f` 가 거짓이다.
    { [ -f "$GSTAMP" ] && [ -s "$GSTAMP" ]; } || PC_WIDE_FAIL=1
  fi
  # 미룬 PC 전체 일의 표식 — 전역 지문이 굳은 지금이 「맞췄다」가 참인 자리다. 못 굳혔으면 판을 안 적는다.
  [ -n "$PW_DEFER" ] && pc_wide_mark
  # ⚠ 낡음 표식은 민 뒤에만 찍는다 — 선언이 바뀌어 깐 세션은 밀기가 아니라, 찍으면 낡음 시계가 공짜로 되감겨 선언을 자주
  #   고치는 기계는 영영 안 밀린다.
  [ -n "${UPGRADE:-}" ] && { : > "$FRESH" 2>/dev/null || true; }

  # ── 전역만 돈 갈래는 여기서 끝난다 — 아래 진단은 **저장소의 물음**이라 부를 자리가 없다.
  #    판정은 위 고리가 이미 냈다(GDOWN). `--check`·`--install` 과 같은 규율로 종료코드를 낸다:
  #    꺼진 것이 있으면 0 으로 안 끝나고, 그 신호를 deploy.ps1 이 받아 위층까지 물고 간다.
  if [ -z "$DO_REPO" ]; then
    if [ "${GDOWN:-0}" -gt 0 ]; then
      echo "  ── 전역형 도구 $GDOWN 개가 안 선다. 위 까닭이 곧 고칠 자리다."
      exit 1
    fi
    exit 0
  fi
}

