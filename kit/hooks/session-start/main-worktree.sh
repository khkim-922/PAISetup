# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 본 작업 폴더 — 형제가 서는 자리는 이 폴더의 부모다 ─────────────────────
#    연결된 작업 트리(`.claude/worktrees/<이름>` — 데스크탑 앱이 세션마다 만든다)의 부모는 형제 자리가 아니다 — 거기서
#    훑으면 설정 저장소를 못 찾고 다른 작업 트리를 형제로 센다. 본 작업 폴더는 git 이 댄다: 공통 git 폴더
#    (`--git-common-dir`)가 `<본 작업 폴더>/.git` 이다. 검사가 쓰는 `scripts/sibling_base.py` 와 같은 자리를 내고, 찾는 자
#    (`claude-config-path.sh`)도 같은 손을 제 안에 든다 — `sibling_base.py` 는 안 실리고, 이 앞머리는 파이썬 없이도 돈다.
#    ⚠ `--path-format=absolute` 를 안 쓴다 — 그 옵션이 없는 git(2.31 앞)의 `rev-parse` 는 모르는 옵션을 출력에 그대로
#      되돌려 틀린 자리가 조용히 선다. 맨 꼴의 답은 상대 경로(`.git`)일 수 있어 저장소 자리에서 푼다.
#    git 이 없거나 · git 나무가 아니거나 · 공통 git 폴더가 `.git` 이 아니면(맨 저장소 · 따로 둔 git 폴더 · 하위 모듈) 제
#    자리를 본 작업 폴더로 본다. 본 작업 폴더에서는 받은 글자를 그대로 낸다 — 꼴 굳히기는 `home_hook_root` 한 자리가 든다.
#    git 에 묻기 전에 `.git` 을 읽는다(`git_dirs`) — 그 손이 못 가르는 꼴만 git 이 답한다. 찾는 자의 같은 손도 같은 차례다.
main_worktree() {   # main_worktree <저장소 뿌리> — 그 저장소의 본 작업 폴더를 낸다
  main_worktree_v "$1"; printf '%s' "$_mwv"
}
main_worktree_v() {   # main_worktree_v <저장소 뿌리> — 같은 답을 `_mwv` 에 둔다(부른 쪽에 명령 치환이 없다)
  if git_dirs "$1"; then
    # 본 작업 폴더의 `.git` 폴더 — git 은 상대 꼴(`.git`)로 답하고, 그 답이면 받은 글자가 본 작업 폴더다
    [ -n "$_gdmain" ] && { _mwv="$1"; return 0; }
    # `.git` 파일 — git 은 공통 git 폴더를 실경로로 답한다. 읽은 자리는 `..` 를 든 날 글자라 `cd -P` 로 같은 실경로에 세운다.
    #   읽은 자리는 부른 자리에서 본 경로다(상대 `gitdir:` 는 `<뿌리>/` 를 붙여 두었다) — 먼저 `<뿌리>` 로 들어가지 않는다
    _mwv="$( (cd -P "$_gdc" && case "$PWD" in */.git) cd .. && pwd ;; *) exit 1 ;; esac) 2>/dev/null)" || _mwv="$1"
    return 0
  fi
  _mw="$(git -C "$1" rev-parse --git-common-dir 2>/dev/null)" || _mw=""
  case "$_mw" in
    */.git) _mwv="$( (cd "$1" && cd "${_mw%/.git}" && pwd) 2>/dev/null)" || _mwv="$1" ;;
    *)      _mwv="$1" ;;
  esac
}

