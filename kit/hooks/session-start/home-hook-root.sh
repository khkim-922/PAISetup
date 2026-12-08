# ── 심는 명령의 작업 루트 — 굳힌 꼴 하나를 낸다 ──
#    작업 루트는 형제가 서는 자리(`SIBLING_BASE` — 준비 단계가 `main_worktree_v` 로 세운다)다 — 작업 트리에서 연 세션도 본
#    작업 폴더에서 연 세션과 같은 루트를 심고 훑는다. 심는 명령에는 이 루트가 박히므로 「심겼나」는 이름이 아니라 루트로만
#    정직하게 물을 수 있다 — 명령의 진본은 `home_hook_cmd` 한 자리고, 심는 자와 재는 자가 그것을 인자로 받는다(재는 쪽에
#    같은 꼴을 또 적으면 손사본이라 루트가 바뀐 날 둘이 말없이 갈린다).
#    ⚠ 꼴을 굳혀야 완전일치가 선다 — 윈도우에서 같은 폴더가 두 꼴(`C:/Users/…` · `/c/Users/…`)로 살고, 어느 꼴이 오는지는
#      부르는 자리에 따라 갈린다(`CLAUDE_PROJECT_DIR` 의 꼴은 하네스가 정한다). 안 굳히면 부르는 자가 바뀔 때마다 심긴
#      명령이 두 꼴 사이를 오가 세션마다 홈 설정을 다시 쓴다. 고치려는 것은 「왜 갈렸나」가 아니라 「갈려도 안 쌓이나」다.
home_hook_root() {   # 작업 루트 — 굳힌 꼴. 명령도 진단 문구도 이것을 쓴다
  _hr="$SIBLING_BASE"
  [ "$OS" = windows ] && _hr="$(cygpath -m "$_hr" 2>/dev/null || printf '%s' "$_hr")"
  printf '%s' "$_hr"
}

home_hook_cmd() {
  # 홈 SessionStart 에 심는 명령을 낸다 — 진본은 여기 한 자리다(인자는 `home_hook_root`).
  # 저장소 안에서 연 세션이면 이 훅은 빠진다 — 그 저장소의 제 설정이 훅을 걸므로, 쓸면 형제 전부의 훅이 돌고 연 저장소는
  #   두 번 돈다. 그래서 제 설정이 거는지 물어보고(`grep`) 안 걸 때만 여기서 직접 부른다 — 「걸 것이다」로 가정하면 설정
  #   없는 저장소가 아무것도 안 도는데 그 부재는 조용하다.
  # 저장소 밖(홈 · 전역 층)에서는 설정 저장소의 훅 하나만 부른다 — VS Code 확장은 첫 스폰을 홈 cwd 로 띄우고 초기화를
  #   60초만 기다려, 형제 훅을 차례로 다 부르면 그 60초를 넘겨 죽는다. 형제 훅은 그 저장소를 열 때 제 설정이 부른다 — 전역
  #   층에서 필요한 것은 홈 규범 · 개인 칸 · 전역 도구뿐이고 그것은 설정 저장소 훅이 든다. 이름은 안 박는다 — `deploy.ps1` 과
  #   `memory/` 를 든 저장소가 곧 그것이다(준비 단계의 CONFIG_ROOT 와 같은 자).
  # ⚠ 끝은 `exit 0` 이다 — 안 두면 고리의 마지막 시험(설정 저장소가 아닌 형제)이 명령의 종료 값이 되어, 저장소 밖에서 연
  #   세션마다 훅이 1 로 진 것으로 보인다. 글자가 바뀐 명령은 설치 갈래의 심기가 옛 항목을 걷고 한 번 갈아 심는다.
  printf 'p="$CLAUDE_PROJECT_DIR"; if [ -f "$p/.claude/hooks/session-start.sh" ]; then grep -q session-start.sh "$p/.claude/settings.json" 2>/dev/null || bash "$p/.claude/hooks/session-start.sh"; else for h in "%s"/*/.claude/hooks/session-start.sh; do d="${h%%/.claude/*}"; [ -f "$d/deploy.ps1" ] && [ -d "$d/memory" ] && bash "$h"; done; fi; exit 0' \
    "$(home_hook_root)"
}

# 홈 SessionStart 항목이 걸리는 사건 — 진본은 여기 한 자리다. 저장소 설정(`.claude/settings.json`)의 같은 값은 배포 파일이라 손으로
#   같게 둔다 — 어긋나면 한쪽만 압축에 뜬다. 압축(compact)은 같은 프로세스라 당김 · 홈 밀기 · 배선이 새로 필요 없는데 세션 시작 한
#   번 값(회사 PC 7 초 · #216)을 또 문다 — 그래서 세션이 새로 서는 셋에만 건다.
home_hook_matcher() {
  printf '%s' 'startup|resume|clear'
}

# 홈 SessionStart 의 어느 항목이 우리 것인가 — 파이썬 정규식 하나를 낸다. 심기(`plant_session_state` 가 옛 꼴을 걷는다)와
#   재기(`home_hook_planted` 가 낡은 항목을 댄다)가 이 한 자를 받는다.
#   우리 꼴은 작업 루트를 훑는 고리다 — 이 몸통이 심어 온 홈 명령은 판마다 다 그 고리를 들었다(위 `home_hook_cmd`). 이름에
#   `session-start.sh` 가 든 다른 항목은 그 사람의 것이라 안 걷고 낡았다고도 안 한다. 첫 묶음이 그 항목의 작업 루트다 — 재기가
#   낡은 항목을 그 루트로 댄다(명령의 첫 따옴표 안은 판에 따라 루트가 아니라 `$CLAUDE_PROJECT_DIR` 다)
home_hook_shape() {
  printf '%s' 'for h in "([^"]*)"/\*/\.claude/hooks/session-start\.sh; do'
}
