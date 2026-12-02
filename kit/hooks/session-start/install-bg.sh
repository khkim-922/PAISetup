# ── 세션(auto)의 설치는 배경에서 돈다 — 세션 시작은 설치를 안 기다린다. 늘 0 · 기록은 `INSTALL_BG_LOG` ──────────────
#    확장은 초기화를 60초만 기다리는데 설치 걸음은 망을 타는 명령이 여럿이라(태그 읽기 · 자산 받기 · pip · npm · winget ·
#    브라우저) 막힌 망에서 그 기다림이 호출 수만큼 더해진다. 호출마다 기다림을 줄여서는 합이 안 묶인다 — 걸음을 창 밖으로
#    뺀다. 이 세션에는 새 도구가 늦게 서고, 진 사유는 실패 기록(`install-fail` · `install-global-fail`)에 남아 다음 세션이
#    말한다.
#    자물쇠 하나로 한 번에 하나만 돈다 — 한 세션에 훅이 둘(저장소 설정 · 홈 훅) 불리고, 배경 설치가 도는 사이 새 세션이
#    떠도 지문은 아직 어긋나 있다. 둘이 같은 자리에 `npm ci` 를 겹치면 서로 깨뜨린다. 자물쇠는 저장소의 기계 상태
#    자리(`install-*`)에 산다 — 전역형 도구는 PC 전체 일을 맡는 세션에서만 깔리므로 그 저장소의 자물쇠가 곧 기계의 자물쇠다.
#    죽은 자물쇠는 말하고 걷는다 — 적힌 프로세스가 없으면 지난 배경 설치가 끝을 못 본 것이다(창을 닫아 함께 죽었다 등).
#    지문을 못 굳혔으니 이번에 다시 띄우고, 그 사실과 기록의 끝줄을 낸다 — 안 내면 「매 세션 다시 띄우는데 매번 못
#    끝낸다」가 아무 데도 안 보인다.
#    ⚠ stdin · stdout · stderr 를 다 뗀다 — 하나라도 훅의 파이프를 물면 Claude Code 가 그 자식을 기다려 배경으로 뺀 뜻이
#      없어진다(`pull_ff` 와 같은 결).
install_bg() {
  if ! ( set -C; printf '%s\n' "$$" > "$INSTALL_BG_LOCK" ) 2>/dev/null; then
    _bp="$(cat "$INSTALL_BG_LOCK" 2>/dev/null)"
    if [ -n "$_bp" ] && kill -0 "$_bp" 2>/dev/null; then
      echo "$PROJECT_NAME: 다른 세션이 배경에서 도구를 맞추고 있다 — 이번엔 안 띄운다 · 결과는 다음 세션이 말한다"
      return 0
    fi
    echo "$PROJECT_NAME: ⚠ 지난 배경 설치가 끝을 못 봤다 — 다시 띄운다 · 기록 끝줄: $(grep -v '^[[:space:]]*$' "$INSTALL_BG_LOG" 2>/dev/null | tail -1 | cut -c1-160)"
    rm -f "$INSTALL_BG_LOCK"
    ( set -C; printf '%s\n' "$$" > "$INSTALL_BG_LOCK" ) 2>/dev/null || {
      echo "$PROJECT_NAME: 다른 세션이 방금 배경 설치를 띄웠다 — 이번엔 안 띄운다"; return 0; }
  fi
  # ⚠ 자물쇠를 쥔 쪽은 배경 프로세스가 스스로 적는다 — 부모가 `$!` 로 적으면, 곧 끝난 자식이 자물쇠를
  #   걷은 뒤에 부모가 죽은 번호로 다시 세워 다음 세션이 「끝을 못 봤다」로 잘못 읽는다.
  ( printf '%s\n' "$BASHPID" > "$INSTALL_BG_LOCK"
    trap 'rm -f "$INSTALL_BG_LOCK"' EXIT
    printf '── %s  %s  auto 배경 설치  %s ──\n' "$(date +%Y-%m-%dT%H:%M:%S)" "$PROJECT_NAME" "$PROJECT_DIR"
    install_step ) >"$INSTALL_BG_LOG" 2>&1 </dev/null &
  echo "$PROJECT_NAME: 도구를 배경에서 맞춘다 ($(printf '%s' "${DO_GLOBAL:+전역형 도구 · }${DO_REPO:+이 저장소 도구 · }${UPGRADE:+새 판 견주기 · }" | sed 's/ · $//')) — 세션 시작은 안 기다린다. 이 세션에는 아직 안 선 도구가 있을 수 있고, 진 사유는 다음 세션이 말한다 · 기록 $INSTALL_BG_LOG"
}

gate() {  # gate <이름> <ok|ok-partial|held|off> <까닭> — 진단 줄 하나. off 는 꺼진 검사(`down`)로 센다
  # ok-partial 은 ✅ 이되 그 초록이 다 재지는 않은 줄이다 — 안 닿는데 안 세거나(on-demand · 못 타는 설치법)
  #   판을 못 쟀다. `down` 에는 안 들고, 저장소를 한 줄로 접을지(`gate_flush`)만 가른다.
  # held 는 안 서는데 그 실패를 다른 자리가 센다는 줄이다(전역 걸음이 이 실행에서 ❌ 로 낸 전역형 도구 · 바깥 `--install` 이 deploy
  #   뒤에 심는 홈 훅). 서지 않았으니 ✅ 가 아니라 ⚠ 로 찍고, `down` 에는 안 들며, 접지도 않는다.
  case "$2" in
    ok)         _gate_line="  ✅ $1 — $3" ;;
    ok-partial) _gate_line="  ✅ $1 — $3"; GATE_PARTIAL=$((GATE_PARTIAL + 1)) ;;
    held)       _gate_line="  ⚠ $1 — $3"; GATE_PARTIAL=$((GATE_PARTIAL + 1)) ;;
    *)          _gate_line="  ❌ $1 — $3"; down=$((down + 1)) ;;
  esac
  GATE_N=$((GATE_N + 1))
  # `--install` 만 모아 두고 끝에 낸다 — 접을지는 마지막 줄까지 봐야 갈린다. 다른 갈래는 바로 낸다.
  if [ "$MODE" = install ]; then GATE_LINES="$GATE_LINES$_gate_line$_NL"
  else printf '%s\n' "$_gate_line"; fi
}

