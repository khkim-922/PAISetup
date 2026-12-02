# ── 사용자 PATH 따라잡기 — 윈도우에서만 · 프로브가 질 때 · 프로세스에 한 번 ──────────────
#    앱은 뜰 때 PATH 를 한 번 복사한다. winget 은 깐 자리를 사용자 PATH(레지스트리)에 적는데, 그 전에 뜬 앱(VS Code ·
#    데스크탑 앱 · 터미널)과 그 자식인 이 훅은 그것을 모른다 — 방금 깐 도구가 「안 닿는다」로 서고, 다시 깔려 들면
#    winget 은 「올릴 판이 없다」(43)로 진다. 레지스트리를 한 번 읽어 뒤에 붙인다 — 이미 선 자리가 이기고, 겹친 항목은
#    해가 없다. 값은 `cygpath -p` 한 번으로 목록째 옮긴다(항목마다 부르면 그 수만큼 프로세스가 뜬다). 통과하는 프로브에는
#    안 붙는다.
#    ⚠ `//v` — Git Bash 가 `/v` 를 경로로 바꿔 넘긴다.
path_catchup() {  # 0 = 이번에 붙였다 · 1 = 붙일 것이 없거나 이미 붙였다
  [ "$OS" = windows ] || return 1
  [ -z "$PATH_CAUGHT" ] || return 1
  PATH_CAUGHT=1
  _pcu="$(reg.exe query 'HKCU\Environment' //v Path 2>/dev/null |
          sed -n 's/^.*REG_[A-Z_]*SZ[[:space:]]*//p' | tr -d '\r')"
  [ -n "$_pcu" ] || return 1
  _pcu="$(cygpath -u -p "$_pcu" 2>/dev/null)" || return 1
  [ -n "$_pcu" ] || return 1
  PATH="$PATH:$_pcu"; export PATH
}

