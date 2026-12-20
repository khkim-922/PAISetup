#!/bin/sh
# 조각 — 저장소가 선언한 게이트 목록을 미는 커밋에서 돈다. `[pre-push]` 절에 켠다.
#
# 목록의 진본은 저장소의 곁 선언(`_check/map_check.conf` 의 `[push_when]` · `[push_always]` · `[needs_arg]` 열쇠)이고,
# 경로 고르기 선언이 없는 저장소만 검사 지도(`_check/README.md` 의 게이트 절)를 그대로 읽는다 — 어느 쪽인지는
# `_check/map_check.py` 머리말 「게이트 명부는 어디서 읽나」가 든다. 그 명부를 읽어 돌리는 손은 저장소가 빌려 든
# `map_check.py --run-gates` 다 — 원격 CI 가 도는 목록과 같은 자리에서 읽는다. 이 조각은 목록을 모르고 옮겨 적지도
# 않는다. 옮겨 적으면 새 게이트가 한쪽에서만 조용히 빠진다.
#
# 받는 것 — 작업 디렉터리가 저장소 뿌리 · PROJECT_DIR · $1(원격 이름 — 러너가 넘긴다).
# 내는 것 — 0 통과 · 1 어긋남 · 2 못 쟀다.
#
# ⚠ **판정 계약은 CI 와 같다** — 러너가 목록을 모아 1(어긋남) · 2(못 쟀다) · 0 을 낸다. 목록에 있는데
#   파일이 없는 게이트는 어긋남이다. 2 는 막지 않고 「못 쟀다」로 이름을 댄다(0064 · 몸통 러너의 계약).
# ⚠ **돌린 기록은 파일로 남기고 화면에는 판정 줄만 낸다** — 게이트 수십 개의 출력을 푸시 창에 다
#   쏟으면 빨간 줄이 그 속에 묻힌다. 빨강이면 기록 자리를 댄다. 기록은 **저장소마다 한 자리**를 덮어써
#   푸시마다 임시 파일이 쌓이지 않는다.
# ⚠ **재는 것은 미는 커밋(HEAD)이다** — HEAD 를 임시 연결 작업 나무(`git worktree add --detach`)로 내보내 러너를 그 안에서
#   돌린다. 작업 트리를 재면 커밋에서 깨지고 작업 트리에서만 고쳐 둔 판이 초록으로 나가고, 남의 세션이 고치는 중인 파일이
#   멀쩡한 푸시를 막는다. 커밋 안 한 고침은 고르기에도 판정에도 안 든다. 다른 가지를 미는 푸시는 HEAD 와 다를 수 있다
#   (조각이 미는 참조를 못 받는다 — 몸통이 표준입력을 읽고 러너가 막는다).
# ⚠ **내보낸 나무는 저장소의 git 폴더 안에 선다** — 추적 안 되는 실행 환경을 본 나무에서 물려받는 자리다:
#   · 파이썬은 내보내기 전에 본 나무에서 고른다(씨앗의 `_py.sh` — 그 나무의 `.venv`). 내보낸 나무에서 고르면 `.venv` 가 없어
#     시스템 파이썬이 서고, 게이트가 싣는 꾸러미가 없어 거짓 빨강이 난다
#   · node 는 꾸러미를 부르는 파일 자리에서 위로 `node_modules` 를 찾는다. git 폴더는 본 나무 안이라 그 길이 본 나무의
#     `node_modules`(세션 시작 배선이 정션을 거는 자리)에 닿는다. 시스템 임시 폴더에 내보내면 그 길이 끊겨 node 를 부르는
#     게이트가 「못 쟀다」로 빠진다
#   · 정션 · 링크는 걸지 않는다 — 걷을 때 링크를 따라 내려가면 그것이 가리키는 전역 꾸러미가 지워진다
#   git 폴더 안은 본 나무의 `git status` 에도 다른 세션의 `git add -A` 에도 안 보인다. 연결 작업 나무에서 밀면 그 git 폴더가
#   공용 폴더(`.git/worktrees/<이름>`) 아래라 길이 본 사본의 `node_modules` 에 닿는다.
#   ⚠ 위로 찾는 길이라 내보낸 나무에 없는 것만 본 나무에서 집힌다 — 본 나무에만 있는 새 `package.json` 따위도 그렇다.
# ⚠ **서버를 띄워야 도는 화면 검사는 이 목록 밖이다** — 목록이 게이트 절만 든다. 아뜰리에의 화면 검사는 원격 CI 의 `screens` 잡이 돈다.
# ⚠ **고친 경로를 넘긴다** — 러너가 곁 선언 `[push_when]` 으로 그 경로를 지키는 게이트만 고른다(결정 0076).
#   경로는 올라갈 가지(upstream)와 갈라진 자리부터 **미는 커밋**까지다. 올라갈 가지가 없으면(가지 없이 `HEAD:main` 으로 미는
#   판) 미는 원격의 기본 가지(`refs/remotes/<원격>/HEAD`)와 갈라진 자리부터 센다 — 원격의 다른 가지는 기준으로 안 쓴다. 그 가지에만
#   있는 커밋(검사 없이 올라갔을 수 있다)을 이미 잰 것으로 치면 그 경로가 고르기에서 빠진다. 기본 가지를 모르면 경로를 안 넘기고
#   푸시 판 전부를 돈다고 말한다.
# ⚠ **같은 입력으로 이미 초록을 본 게이트는 다시 안 돈다** — 러너가 게이트마다 남긴 판정 도장을 보고 「앞서 쟀다」로
#   이름을 댄다(결정 0077). 도장은 git 공용 폴더에 살아 내보낸 자리가 푸시마다 달라도 같은 커밋이면 선다. 도장은 러너
#   (`--run-gates`)로 돌린 판에만 선다 — 검사 파일을 직접 부르면 없다.
# ⚠ 내보낸 나무는 어떻게 끝나든 걷는다(끊김 신호 포함). 못 걷으면(게이트가 띄운 프로세스가 파일을 쥐었다) 그 자리를 말하고 다음
#   판이 다시 걷는다 — 폴더를 손으로 통째 지우지 않는다(위 링크 까닭).
set -u
unset GIT_INDEX_FILE GIT_DIR GIT_WORK_TREE   # 내보낸 나무의 git 이 제 자리를 찾게 — 훅의 저장소 변수가 서면 본 나무를 본다

MAP_CHECK="_check/map_check.py"
_remote="${1:-}"

# ── 파이썬 찾기 — 본 나무에서, `borrowed.sh` 와 같은 자(씨앗의 `_py.sh`)가 고른다 ─────────────
_py_sh=""
for _cand in _check/_py.sh seeds/check/_check/_py.sh "$HOME/.claude/seeds/check/_check/_py.sh"; do
    [ -f "$_cand" ] && { _py_sh="$_cand"; break; }
done
[ -n "$_py_sh" ] || {
    printf '· 저장소 게이트 — 파이썬을 고를 _py.sh 가 없어 못 쟀다(홈 씨앗이 안 깔렸다 — deploy.ps1).\n' >&2
    exit 2
}
# shellcheck source=seeds/check/_check/_py.sh # 자리는 위에서 고르고, 진본은 이것이다
. "$_py_sh"     # $PY 가 선다 — 못 고르면 저쪽이 「python 이 없다」 한 줄과 2 로 나간다
# 상대 경로로 고른 해석기는 내보낸 나무로 옮겨 가면 엉뚱한 자리를 본다 — 본 나무 기준으로 박는다.
case "$PY" in /*|[A-Za-z]:*) ;; */*) PY="$PWD/$PY" ;; esac

log="${TMPDIR:-/tmp}/repo-gates-${PROJECT_DIR##*/}.log"   # 뿌리 경로는 git 이 낸 것이라 끝 빗금이 없다
: > "$log" 2>/dev/null || {
    printf '· 저장소 게이트 — 기록 자리(%s)에 못 쓴다. 못 쟀다.\n' "$log" >&2
    exit 2
}
_t0=$(date +%s)

# ── 미는 커밋을 내보낸다 ──────────────────────────────────────────────────────────────
# 내보낸 나무는 도는 동안 잠가 둔다 — 다른 판의 쓸기(`_rg_sweep`)가 도는 중인 나무를 안 걷는다.
# _rg_clean — 내보낸 나무를 걷는다(EXIT 에서 불린다). `--force` 둘이 잠금째 걷고, 서면 git 이 제 기록까지 지운 것이라 뒷손이 없다.
#   못 걷으면 잠금을 풀어 둔다 — 남은 자리는 잠금 없이 남아 다음 판의 쓸기가 걷는다.
_rg_clean() {
    [ -n "${wt:-}" ] || return 0
    if ! git worktree remove --force --force "$wt" >/dev/null 2>&1; then
        git worktree unlock "$wt" >/dev/null 2>&1
        [ ! -d "$wt" ] || rmdir "$wt" 2>/dev/null    # 내보내기가 못 선 빈 자리
        git worktree prune >/dev/null 2>&1
    fi
    [ ! -e "$wt" ] || printf '· 저장소 게이트 — 내보낸 나무를 못 걷었다(다음 푸시가 다시 걷는다): %s\n' "$wt" >&2
}
# _rg_sweep — 앞 판이 못 걷고 남긴 내보낸 나무(이 git 폴더의 `repo-gates.*`)를 걷는다. `--force` 하나는 잠금을 못 넘어 도는 판의 나무는 남는다.
_rg_sweep() {
    git worktree list --porcelain 2>/dev/null | sed -n 's/^worktree //p' | while IFS= read -r _old; do
        case "$_old" in "$_gd"/repo-gates.*) git worktree remove --force "$_old" >/dev/null 2>&1 ;; esac
    done
}
wt=''
trap _rg_clean EXIT
trap 'exit 130' INT TERM HUP
# ⚠ 아래 `_gd` 줄은 한 줄로 두라 — 게이트지기 검사가 그 줄을 시스템 임시 폴더로 바꾼 조각으로 양성 대조를 돈다.
_gd=$(git rev-parse --absolute-git-dir 2>/dev/null)
_rg_sweep
if ! wt=$(mktemp -d "$_gd/repo-gates.XXXXXX" 2>/dev/null) || [ -z "$wt" ]; then
    wt=''
    printf '· 저장소 게이트 — git 폴더 안에 내보낼 자리를 못 만들어 미는 커밋을 못 쟀다.\n' >&2
    exit 2
fi
git worktree add --detach --lock -q "$wt" HEAD >/dev/null 2>&1 || {
    printf '· 저장소 게이트 — HEAD 를 임시 작업 나무로 못 내보내 미는 커밋을 못 쟀다.\n' >&2
    exit 2
}

[ -f "$wt/$MAP_CHECK" ] || {
    printf '· 저장소 게이트 — 미는 커밋에 %s 가 없어 목록을 못 판다. 이 저장소는 [pre-push] 의 repo-gates 를 끈다.\n' "$MAP_CHECK" >&2
    exit 2
}
# 손의 판 — 씨앗이 판마다 더한 낱말(`_push_skip` · `_push_when`)을 한 번 읽어 둘 다 가른다.
_marks=$(grep -oE -- '_push_(skip|when)' "$wt/$MAP_CHECK")
# 목록을 돌리는 손은 씨앗의 새 판에서 왔다 — 옛 사본은 그 낱말을 모르고 폴더 이름으로 읽어 2 로 나간다.
case "$_marks" in
    *_push_skip*) ;;
    *) printf '· 저장소 게이트 — %s 가 옛 판이라 푸시 판(--push · --jobs)이 없다.\n' "$MAP_CHECK" >&2
       printf '  씨앗에서 다시 받는다:  python -X utf8 _check/borrowed_check.py --receive\n' >&2
       exit 2 ;;
esac

# ── 고친 경로 — 미는 커밋까지 ──────────────────────────────────────────────────────────
# 옮긴 파일은 옛 자리와 새 자리가 둘 다 서야 한다(`--no-renames`). 옮긴 것으로 접으면 새 이름만
# 남아, 떠난 폴더를 지키는 게이트가 빠진다. 경로 글자는 인용 없이 그대로 낸다(`core.quotePath=false`).
chg="${TMPDIR:-/tmp}/repo-gates-${PROJECT_DIR##*/}.changed"
_jobs=$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)
# 푸시 판(`--push`) — 저장소가 곁 선언 `[push_skip]` 에 뺀 무거운 게이트는 안 돈다(CI 는 전부 돈다).
# 동시(`--jobs`) — 코어 수만큼. 켜기 전에 차례 판과 같은 판정이 나오는지 쟀다(결정 0073).
set -- --run-gates --push --jobs "$_jobs"
_base=''
case "$_marks" in *_push_when*) _when=1 ;; *) _when='' ;; esac
if [ -z "$_when" ]; then
    printf '· 저장소 게이트 — %s 가 경로로 고르기 전 판이라 푸시 판 전부를 돈다(씨앗에서 다시 받는다).\n' "$MAP_CHECK" >&2
elif _base=$(git merge-base '@{upstream}' HEAD 2>/dev/null); then
    :
elif [ -n "$_remote" ] && _base=$(git merge-base "refs/remotes/$_remote/HEAD" HEAD 2>/dev/null); then
    printf '· 저장소 게이트 — 올라갈 가지(upstream)가 없어 원격 %s 의 기본 가지와 갈라진 자리부터 센다.\n' "$_remote" >&2
else
    _base=''
    printf '· 저장소 게이트 — 올라갈 가지(upstream)도 원격 %s 의 기본 가지(refs/remotes/%s/HEAD)도 없어 고친 경로를 못 가린다. 푸시 판 전부를 돈다\n' \
        "${_remote:-?}" "${_remote:-?}" >&2
    printf '  (기본 가지를 세우려면:  git remote set-head %s -a).\n' "${_remote:-<원격>}" >&2
fi
if [ -z "$_base" ]; then
    :
elif git -c core.quotePath=false diff --name-only --no-renames "$_base" HEAD >"$chg" 2>/dev/null; then
    set -- "$@" --changed "$chg"
else
    printf '· 저장소 게이트 — 고친 경로를 못 뽑았다(git diff). 푸시 판 전부를 돈다.\n' >&2
fi

printf '· 저장소 게이트 — 미는 커밋(%s)에서 선언된 목록을 돈다 (몇 분 걸린다 · 기록: %s)\n' \
    "$(git rev-parse --short HEAD 2>/dev/null)" "$log" >&2
# ⚠ 아래 줄의 `cd "$wt"` 를 지키라 — 게이트지기 검사가 그 자리를 본 나무로 바꾼 조각(작업 트리를 잰다)으로 양성 대조를 돈다.
(cd "$wt" && "$PY" -X utf8 "$MAP_CHECK" "$@") >"$log" 2>&1
rc=$?
_dt=$(( $(date +%s) - _t0 ))

# 러너가 스스로 낸 판정 줄만 올린다 — 어긋남 · 못 쟀다 · 모음 줄(안 돌린 이름 · 앞서 잰 이름 · 무엇으로 골랐나 포함) ·
# 도장을 못 남긴 게이트가 있을 때의 도장 줄(다음 푸시에서도 돈다는 뜻이라 조용하면 안 된다).
# 줄 꼴은 러너(`run_gates`)가 든다.
grep -E '^(❌ |⚠ .* — 못 쟀다|⚠ 못 쟀다 — |게이트 [0-9]+개 · |[[:space:]]+· (못 쟀다|안 돌렸다|앞서 쟀다) [0-9]+개|[[:space:]]+· 고른 판 — |[[:space:]]+· 도장 — .*(안 남겼다|못 썼다)|[[:space:]]+· 모두 [0-9]+초)' "$log" >&2
case "$rc" in
    0) printf '· 저장소 게이트 — 통과 (%s초 · 내보내기 포함)\n' "$_dt" >&2
       exit 0 ;;
    2) printf '· 저장소 게이트 — 못 잰 것이 있다 (%s초 · 기록: %s)\n' "$_dt" "$log" >&2
       exit 2 ;;
    *) printf '✖ 저장소 게이트가 어긋났다 (%s초) — 전문: %s\n' "$_dt" "$log" >&2
       exit 1 ;;
esac
