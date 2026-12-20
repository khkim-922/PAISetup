# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 모아 둔 진단 줄을 낸다 — `--install` 에서 다 초록이면 저장소마다 한 줄로 접는다 ──
#    `--install` 을 읽는 자는 설치 화면과 기록이고, 거기서 필요한 것은 성패와 고칠 자리다. ❌ 가 하나라도 있거나 다 재지
#    않은 초록(`ok-partial`) · 안 닿는데 안 세는 「·」(`aside`) · 다른 자리가 세는 ⚠(`held`)가 있으면 줄을 다 낸다 —
#    접힌 한 줄이 그것을 가리면 다 선 저장소와 구별이 안 된다.
#    `--check` 는 접지 않는다 — 사람이 「어느 검사가 도나」를 물으러 온 자리이고, 배포가 진 저장소마다 그 명령을 고칠
#    자리로 건넨다(deploy.ps1). 거기서 목록을 접으면 물은 것에 답을 안 한다.
#    종료코드와 무관하다 — 판정은 `down` 하나가 들고, 여기는 줄을 어떻게 내나만 정한다.
gate_flush() {
  [ -n "$GATE_LINES" ] || return 0
  if [ "$down" -eq 0 ] && [ "$GATE_PARTIAL" -eq 0 ]; then
    printf '  ✅ 검사 %s개가 다 선다 — 줄마다 보려면 session-start.sh --check\n' "$GATE_N"
  else
    printf '%s' "$GATE_LINES"
  fi
  GATE_LINES=''
}

why() {  # why <도구> [<설치 걸음>] — 도구 이름으로 못 찾으면 그 도구를 깐 걸음의 실패를 든다
  # project-axis 도구(commitlint · markdownlint · pyyaml…)는 제 이름으로 실패를 안 남긴다 — 까는 자가 `npm ci` ·
  #   `pip install` 한 걸음이라 사유는 「노드 의존성」 · 「파이썬 의존성」으로 적힌다. 도구 이름으로만 찾으면 ❌ 줄에 사유가
  #   영영 안 붙는다. 전역 갈래의 기록도 본다 — 전역형 도구는 `--install-global` 이 기계 한 자리에 적는다. 늘 0
  #   (찾으면 「 · 설치 실패: …」 를 낸다).
  _w=""
  for _wf in "$FAILS" "$GFAILS"; do
    [ -f "$_wf" ] || continue
    [ -n "$_w" ] || _w="$(awk -F'\t' -v k="$1" '$1==k{print $2; exit}' "$_wf" 2>/dev/null)"
    [ -n "$_w" ] || [ -z "${2:-}" ] || _w="$(awk -F'\t' -v k="$2" '$1==k{print $2; exit}' "$_wf" 2>/dev/null)"
  done
  [ -n "$_w" ] && printf ' · 설치 실패: %s' "$_w"
  return 0
}

# 선언의 판이 잴 수 있는 꼴인가 — 선언만 읽는다(npm 을 안 부르므로 통과 갈래에서도 싸다).
#   범위 · 딱지는 안 잰 것이다 — 통과 옆에 그 사실이 안 찍히면 「전부 통과」가 「판까지 봤다」로 읽힌다. 초록의 폭을 검사가
#   스스로 말하게 한다(규범 [Goal-Driven Execution]).
pin_shape() {  # pin_shape <선언파일> <이름> — 안 잰 까닭 한 줄, 잴 수 있으면 빈 값
  _psi=''; _sk=''
  decl_pick_v "$1" "$2" install package
  _psi="${_dpv[0]:-}"; _sk="${_dpv[1]:-}"
  [ "$_psi" = npm-global ] || return 0
  case "$_sk" in ?*@*) ;; *) return 0 ;; esac   # 판을 안 박은 선언은 애초에 안 잰다고 적혀 있다
  _sv="${_sk##*@}"
  case "$_sv" in ''|*[!0-9.]*)
    printf '판 「%s」 는 정확한 판이 아니라 **판은 안 쟀다**(`이름@1.2.3` 꼴이어야 잰다)' "$_sv" ;;
  esac
  return 0
}

# 선언이 판을 박았는데 깔린 판이 다른가 — 「안 깔렸다」와 「판이 다르다」는 고칠 자리가 다르다. 둘 다 ❌ 로 나오는데
# 사유가 「안 닿는다」 하나면 다음 사람은 npm 이 없나부터 뒤진다(`nogo` 머리말과 같은 결).
pin_mismatch() {  # pin_mismatch <선언파일> <이름> — 어긋나면 읽을 한 줄, 아니면 빈 값
  _pmi=''; _mk=''
  decl_pick_v "$1" "$2" install package
  _pmi="${_dpv[0]:-}"; _mk="${_dpv[1]:-}"
  [ "$_pmi" = npm-global ] || return 0
  # 스코프 패키지(@scope/name)는 맨 앞 `@` 가 판 구분자가 아니다 — 첫 글자 뒤의 `@` 만 문다.
  case "$_mk" in ?*@*) ;; *) return 0 ;; esac
  _mv="${_mk##*@}"
  # 꼴 판정은 `pin_shape` 한 자리가 든다 — 여기서도 말하면 같은 문장이 두 벌이 된다.
  case "$_mv" in ''|*[!0-9.]*) return 0 ;; esac
  _mh="$(npm_global_version "${_mk%@*}" || true)"
  [ -n "$_mh" ] && [ "$_mh" != "$_mv" ] &&
    printf '깔린 판이 다르다: %s (선언은 %s) — 다시 깔면 선언한 판을 받는다' "$_mh" "$_mv"
  return 0
}

gate() {  # gate <이름> <ok|ok-partial|aside|held|off> <까닭> — 진단 줄 하나. off 는 꺼진 검사(`down`)로 센다
  # ok-partial 은 ✅ 이되 그 초록이 다 재지는 않은 줄이다 — 닿는데 판을 못 쟀다. `down` 에는 안 들고, 저장소를 한 줄로
  #   접을지(`gate_flush`)만 가른다.
  # aside 는 안 닿는데 꺼진 검사가 아닌 줄이다(on-demand · 못 타는 설치법) — 초록도 빨강도 아니라 ✅ 를 안 붙이고 전역
  #   걸음의 같은 줄처럼 「·」로 찍는다. 세기는 ok-partial 과 같다 — `down` 에 안 들고, 접지 않는다.
  # held 는 안 서는데 그 실패를 다른 자리가 센다는 줄이다(전역 걸음이 이 실행에서 ❌ 로 낸 전역형 도구 · 바깥 `--install` 이 deploy
  #   뒤에 심는 홈 훅). 서지 않았으니 ✅ 가 아니라 ⚠ 로 찍고, `down` 에는 안 들며, 접지도 않는다.
  case "$2" in
    ok)         _gate_line="  ✅ $1 — $3" ;;
    ok-partial) _gate_line="  ✅ $1 — $3"; GATE_PARTIAL=$((GATE_PARTIAL + 1)) ;;
    aside)      _gate_line="  · $1 — $3"; GATE_PARTIAL=$((GATE_PARTIAL + 1)) ;;
    held)       _gate_line="  ⚠ $1 — $3"; GATE_PARTIAL=$((GATE_PARTIAL + 1)) ;;
    *)          _gate_line="  ❌ $1 — $3"; down=$((down + 1)) ;;
  esac
  GATE_N=$((GATE_N + 1))
  # `--install` 만 모아 두고 끝에 낸다 — 접을지는 마지막 줄까지 봐야 갈린다. 다른 갈래는 바로 낸다.
  if [ "$MODE" = install ]; then GATE_LINES="$GATE_LINES$_gate_line$_NL"
  else printf '%s\n' "$_gate_line"; fi
}
