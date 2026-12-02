# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 전역형 지문 — `decl_fingerprint` 의 짝이다. 저쪽은 저장소 몫, 이쪽은 기계 몫. sha256 한 줄을 낸다 ──
#    절을 안 가리고 파일을 통째로 문다 — 전역형만 골라 담으려면 파싱해 다시 이어야 하는데, 그 이음새가 어긋나면 선언이
#    바뀌었는데 지문이 그대로가 된다(부재가 통과로 읽히는 그 자리). 넘치게 무는 쪽은 전역 갈래를 한 번 더 돌 뿐이고 그
#    갈래는 정상 상태에서 프로브뿐이다. 바이트를 내는 프로세스는 `sha256sum` 하나다 — 목록은 파이프로 먹이고, 파일은
#    `read` 로 읽어 `printf` 로 도로 낸다.
#    ⚠ 무는 바이트와 그 차례를 안 바꾼다 — 바뀌면 이미 깔린 기계의 도장이 통째로 어긋나 저장소마다 한 번씩 다시 깐다.
#      `$(<"$f")` 는 꼬리 줄바꿈을 먹어 바이트가 갈리므로 안 쓴다 — 줄바꿈 없이 끝나는 파일은 고리가 끝난 뒤 `$_gln` 에
#      남은 토막으로 잇는다.
#    무는 것은 이 기계에 붙은 전역 선언의 집합이라 순서가 없다 — 그래서 목록을 굳혀서 정렬하고 겹침을 걷는다.
#    `global_conf_list` 는 부르는 저장소의 것을 맨 앞에 놓고(그쪽의 뜻이다 — 제 선언이 이긴다) 제 저장소 선언이 앞자리와
#    글롭에 두 번 들어, 그대로 물면 저장소마다 지문이 갈리고 도장은 기계 하나라 다른 저장소를 열 때마다 전역 걸음이 선다.
#    ⚠ 경로 꼴을 먼저 굳힌다 — 윈도우에서 한 파일이 두 꼴(`/c/Users/…` 는 `PROJECT_DIR` 파생 · `C:/Users/…` 는 글롭 파생 —
#      `home_hook_root` 가 `cygpath -m` 을 탄다)로 살아, 드라이브 문자까지 한 꼴로 눌러야 `sort -u` 가 한 줄로 만든다.
#      굳히기는 순정 치환이다(`_canon_path`) — 파일마다 `cygpath` 를 부르면 프로세스가 그 수만큼 는다.
#    ⚠ 정렬은 이 자리 안에서 끝낸다 — `global_conf_list` 에 정렬을 넣으면 같은 이름의 절을 형제가 들 때 누가 이길지가
#      알파벳순이 되어 「제 저장소의 선언이 이긴다」가 깨진다. 고칠 것은 무는 방식이지 목록이 아니다.
#    한 저장소는 한 자리로 문다 — 작업 트리에서 연 세션도. 글롭은 작업 루트 바로 아래만 봐서, 본 클론 안에 선 작업 트리
#    (`.claude/worktrees/<이름>` — 데스크탑 앱 · 레인 격리)는 안 잡히고 그 저장소는 본 클론 자리로 잡힌다. 제 선언(`$GCONF`
#    · `$PCONF`)을 제 경로로 물면 한 저장소가 두 자리로 들어 같은 바이트를 두 번 씹고, 지문이 본 클론 세션과 갈려 둘이
#    번갈아 도장을 깬다. 그래서 그 세션의 제 선언은 본 클론의 자리에 세우고, 그 자리의 바이트는 제 파일에서 읽는다 —
#    선언이 같으면 본 클론 세션과 지문이 같고, 고친 선언이면 지문이 달라 그 선언이 깔린다. 작업 루트 바로 아래 선 나무
#    (본 클론 · 형제 자리에 둔 작업 트리)는 글롭이 제 경로로 이미 보므로 자리를 안 옮긴다 — 옮기면 다른 세션들이 따로
#    세는 형제 작업 트리를 이 세션만 본 클론 자리에 겹쳐 집합이 갈린다. 그 자리에서는 git 을 안 띄운다.
#    ⚠ 옮기는 것은 연결된 작업 트리의 뿌리(`.git` 이 파일)일 때뿐이다 — 세션 자리가 본 클론의 하위 폴더(`<본 클론>/sub` —
#      `CLAUDE_PROJECT_DIR` 물러섬)면 `main_worktree` 가 본 클론을 내는데, 그때 옮기면 되읽기가 본 클론 자리를 없는 하위
#      폴더 파일로 돌려 본 클론의 선언이 지문에서 빠진다.
#    겹침을 내용으로 걷지 않는다 — `tools.global.conf` 는 저장소마다 같은 바이트의 사본이라, 내용으로 걸으면 이미 깔린 모든
#    기계의 도장이 한 번씩 어긋난다.
global_fingerprint() {
  _canon_path "$PROJECT_DIR"; _gown="$_cpath"; _gmain="$_gown"
  _canon_path "${SIBLING_BASE:-}"
  [ "${_gown%/*}" = "$_cpath" ] || [ ! -f "$PROJECT_DIR/.git" ] ||
    { _canon_path "$(main_worktree "$PROJECT_DIR")"; _gmain="$_cpath"; }
  global_conf_list | {
    while IFS= read -r _gf; do
      _canon_path "$_gf"; _gf="$_cpath"
      case "$_gf" in "$_gown"/*) _gf="$_gmain${_gf#"$_gown"}" ;; esac
      printf '%s\n' "$_gf"
    done
  } | sort -u | {
    while IFS= read -r _gf; do
      case "$_gf" in "$_gmain"/*) _gf="$_gown${_gf#"$_gmain"}" ;; esac
      [ -f "$_gf" ] || continue
      _gln=""
      while IFS= read -r _gln; do printf '%s\n' "$_gln"; done < "$_gf"
      [ -n "$_gln" ] && printf '%s' "$_gln"
    done
  } | sha256sum | { read -r _gh _grest; printf '%s\n' "$_gh"; }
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

