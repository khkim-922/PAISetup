# ── git 폴더 둘을 `.git` 에서 읽는다 — git 을 안 띄운다 ──────────────────────────
#    `git rev-parse --git-dir` · `--git-common-dir` 의 답을 그 근거인 파일에서 바로 읽는다. 매 세션 도는 자리(본 작업 폴더 ·
#    커밋 훅 배선)가 이 손을 먼저 부른다.
#    읽는 꼴은 둘이다 — 저장소 뿌리의 `.git` 폴더(HEAD · objects · refs 를 든다), 그리고 `gitdir: <자리>` 한 줄을 든 `.git` 파일
#    (연결된 작업 트리 · 하위 모듈 · 따로 둔 git 폴더 — 공통 폴더는 그 자리의 `commondir` 가 가리키고, 없으면 그 자리 자신이다).
#    ⚠ 그 밖은 1 이다 — 부른 쪽이 git 에 묻는다. git 이 이 파일 말고도 보는 것이 있는 자리라서다: 환경이 git 폴더를 정한 판
#      (`GIT_DIR` · `GIT_COMMON_DIR`), 뿌리에 `.git` 이 없는 판(하위 폴더 — git 은 위로 찾아 올라간다 · 맨 저장소), 가리킨 자리가
#      git 폴더가 아닌 판(지운 작업 트리 — git 은 못 읽는다고 진다).
#    낸다: `_gdg` git 폴더 · `_gdc` 공통 git 폴더(둘 다 읽은 글자 그대로 — `..` 를 들 수 있다) · `_gdmain` 본 작업 폴더의 `.git`
#    폴더면 1. 쓰는 자는 경로로 파일을 열거나 `cd` 할 뿐 글자를 사람에게 안 낸다.
git_dirs() {  # git_dirs <저장소 뿌리> — 0 읽었다 · 1 git 에 물어야 한다
  _gdg=''; _gdc=''; _gdmain=''
  [ -z "${GIT_DIR+x}${GIT_COMMON_DIR+x}" ] || return 1
  if [ -d "$1/.git" ]; then
    { [ -f "$1/.git/HEAD" ] && [ -d "$1/.git/objects" ] && [ -d "$1/.git/refs" ] && [ ! -e "$1/.git/commondir" ]; } || return 1
    _gdg="$1/.git"; _gdc="$_gdg"; _gdmain=1
    return 0
  fi
  [ -f "$1/.git" ] || return 1
  _gd1 "$1/.git" || return 1
  case "$_gdl" in 'gitdir: '?*) _gdg="${_gdl#gitdir: }" ;; *) return 1 ;; esac
  case "$_gdg" in /*|[A-Za-z]:/*) ;; *) _gdg="$1/$_gdg" ;; esac
  [ -f "$_gdg/HEAD" ] || return 1
  if [ -f "$_gdg/commondir" ]; then
    _gd1 "$_gdg/commondir" || return 1
    case "$_gdl" in '') return 1 ;; /*|[A-Za-z]:/*) _gdc="$_gdl" ;; *) _gdc="$_gdg/$_gdl" ;; esac
  else
    _gdc="$_gdg"
  fi
  return 0
}
# 한 줄짜리 파일을 git 이 읽듯 `_gdl` 에 읽는다 — 꼬리 CR 은 다 뗀다. 둘째 줄이 있으면 1(git 은 그 꼴을 통째로 한 값으로 본다)
_gd1() {  # _gd1 <파일>
  _gdl=''; _gdx=''
  { IFS= read -r _gdl || [ -n "$_gdl" ] || return 1
    ! IFS= read -r _gdx && [ -z "$_gdx" ] || return 1; } < "$1"
  while :; do case "$_gdl" in *$'\r') _gdl="${_gdl%?}" ;; *) break ;; esac; done
}

