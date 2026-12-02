# ── 전역형 선언을 든 파일들 — 줄마다 경로 하나 · 늘 0. 이름을 안 박는다 ──
#    제 것 둘이 먼저고, 그 다음 작업 루트에 붙은 저장소들의 선언이다. 훅을 든 저장소를 루트에서 훑는 것은
#    `plant_session_state` 와 같은 자를 같은 뜻으로 드는 것이다.
#    겹침은 파일이 아니라 이름으로 걷는다 — 윈도우에서 한 폴더가 두 꼴(`/c/Users/…` · `C:/Users/…`)로 살아 경로 문자열로
#    겹침을 못 판정한다. 부르는 쪽이 절 이름을 본 순서대로 한 번만 들므로, 제 것을 앞에 두어 이 저장소의 선언이 이긴다.
global_conf_list() {
  printf '%s\n%s\n' "$GCONF" "$PCONF"
  for _gc in "$(home_hook_root)"/*/.claude/tools.global.conf "$(home_hook_root)"/*/.claude/tools.conf; do
    [ -f "$_gc" ] && printf '%s\n' "$_gc"
  done
  return 0
}

