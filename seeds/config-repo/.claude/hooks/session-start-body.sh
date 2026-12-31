#!/bin/bash
# shellcheck disable=SC2034,SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# 세션 시작 훅 — 익명 몸통 (SessionStart 훅 겸 설치기)
#
# 원본은 claude-config/.claude/hooks/session-start-body.sh 다. **저장소마다 사본을 두지 않는다** —
# 저장소마다 서는 것은 문지기 `session-start.sh` 이고, 문지기가 붙은 claude-config 의 이 몸통(없으면 홈 씨앗의
# 몸통)을 찾아 저장소를 넘기며 부른다. 그래서 이 파일을 고쳐도 형제 저장소 커밋이 따라 나오지 않는다.
#
# 이 파일은 프로젝트 이름도 도구 이름도 모른다. 목록의 진본은 선언 둘이다:
#   .claude/tools.global.conf   전역 도구 — 전역 스킬이 부르는 것 (claude-config 진본의 배포본)
#   .claude/tools.conf          이 저장소의 도구 — 저장소가 커밋한다
# 도구가 늘면 선언에 블록을 더한다. 이 파일을 고치는 것은 새 설치법 · 새 프로브 갈래가 필요할 때뿐이다.
#
# 부르는 꼴 — 하는 일 · 끝 값:
#   session-start.sh            세션(auto). 리모트면 깐다. PC 면 당겨 오고(ff-only · main 만 · 저장소가 고른 커밋에서
#                               멈출 수 있다) 홈 규범을 새로 민 뒤, 선언 지문이 어긋날 때만 깐다 — 까는 것은 배경에서
#                               돌아 세션 시작이 안 기다린다. 홈 밀기 같은 PC 전체 일은 설정 저장소 세션 · 저장소 밖
#                               세션만 하고, 형제 저장소 세션은 그 저장소 일만 한다. 늘 0
#   session-start.sh --install  기계를 안 가리고 깐다        ← deploy.ps1 이 저장소마다 이걸로 부른다
#                               PC 에서 밖(설치기 · 사람)이 부르면 사람에게 딸린 것(git 신원 · 형제 저장소 · 개인 키 ·
#                               홈 개인 설정)을 세우고 deploy.ps1 에 넘긴다 — 끝 값은 deploy 의 것이다.
#                               deploy.ps1 이 부른 자리(CLAUDE_CONFIG_DEPLOYING)에서는 저장소 몫만 든다 — 전역형
#                               도구는 아래 갈래가 이미 깔았다. 그 deploy.ps1 을 바깥 `--install` 이
#                               불렀으면(CLAUDE_CONFIG_PC_WIDE_HELD) PC 전체 일도 안 든다 — 바깥이 한 번 한다.
#                               꺼진 검사가 있으면 1
#   session-start.sh --install-global
#                               전역형 도구를 기계에 한 번 깐다 ← deploy.ps1 이 저장소 고리 앞에 한 번 부른다.
#                               전역 선언과 작업 루트에 붙은 모든 저장소의 전역형 선언을 이름으로 합쳐 같은 이름을
#                               한 번만 깐다. 브라우저 뒷길도 여기서 한 번. 저장소 것(venv · npm ci · 배선)은 안 든다.
#                               안 서는 전역형 도구가 있으면 1
#   session-start.sh --plant <작업 루트>
#                               심기만 한다 ← 설치기가 저장소 걸음 뒤에 PC 마다 부른다. 홈 SessionStart 훅 · 작업 루트
#                               우리 저장소의 폴더 신뢰 · 데스크탑 앱 목록과 권한(`plant_session_state`). 설정 저장소가
#                               없어도 돈다(홈 씨앗의 몸통) — 그 몸통은 제 자리로 루트를 못 잡으므로 작업 루트를 꼭
#                               받는다(씨앗 폴더의 부모로 심으면 홈 훅이 엉뚱한 루트를 가리키고 씨앗 폴더가 신뢰
#                               대상에 든다). 깔기 · 배포 · 당김 · 배선 · 홈 밀기는 안 한다.
#                               0 · 홈 훅이나 Claude 신뢰를 못 심었거나 심는 스크립트가 못 돌았으면 1 · 작업 루트가
#                               없거나 폴더가 아니면 아무것도 안 하고 2. 다른 칸(Codex · 데스크탑 앱 · agy · Copilot ·
#                               VS Code)은 못 심어도(`ERROR=desktop-state` 도) `!` 줄만 남기고 0 이다 — 다음 설치가
#                               다시 심는다
#   session-start.sh --check    안 깔고 진단만 낸다          ← 어디서 돌려도 안전. 꺼진 검사가 있으면 1
#   session-start.sh --needs-install
#                               「깔 게 있나」에 예/아니오만 낸다 ← deploy.ps1 의 계획 단계가 이걸로 묻는다. 파일만
#                               보고 1초 안에 끝난다 — 프로브도 망도 안 탄다. 0 안 깐다 · 1 깐다 · 2 못 쟀다
#   session-start.sh --pull-target <저장소> <원격>
#                               당김이 멈출 커밋을 묻는다 ← PowerShell 의 당김(deploy.ps1 · 부팅 라인)이 fetch 뒤 ·
#                               merge 앞에서 몸통을 바로 부른다. 세션 당김과 같은 자(`_pull_target`)로 저장소의 손에
#                               묻고 답을 재고 판정을 `.git/claude-pull-target.last` 에 적는다 — 같은 원격을 당기는
#                               자리가 다 같은 커밋에서 선다. stdout 에 병합할 커밋의 온전한 sha 한 줄과 0 · 저장소나
#                               `<원격>/main` 을 못 읽으면 stderr 한 줄과 2
#   session-start.sh --clear-drm <저장소> <병합할 커밋>
#                               빨리감기를 막는 파일이 다 DRM 이 감싼 사본이면 백업하고 커밋본으로 되돌린다 ← 배포
#                               (deploy.ps1)와 설치기의 설정 저장소 당김이 merge 앞에서 몸통을 바로 부른다. 되돌린
#                               파일마다 stdout 한 줄과 0 · 막는 것이 없어도 0 · 감싼 사본이 아닌 막는 파일이 있으면
#                               아무것도 안 건드리고 stderr 한 줄과 1 · 못 쟀거나 백업 · 되돌리기가 지면 stderr 한 줄과 2
#   session-start.sh <그 밖의 인자>
#                               아무것도 안 하고 stderr 한 줄과 2 로 끝난다 — 오타(`--chek`)가 인자 없는 갈래(당김 ·
#                               홈 밀기 · 설치)로 새지 않는다. 2 는 「답을 못 냈다」다 — 1 은 갈래마다 잰 판정(꺼진
#                               검사 · 깔 것 있음)이라 아무것도 안 잰 자리에 못 쓴다
# 명시한 셋(--install · --install-global · --plant)은 찍는 줄을 ~/.claude/logs/session-start-<날짜>.log 에도
# 남긴다 — 걸음마다 (n초) 가 붙는다.
#
# 지키는 것 —
#   부재가 통과로 읽히지 않게 한다. 게이트는 도구가 없으면 그 검사만 건너뛰고 통과시키므로 진단 단계가 그 자리를
#   메운다 — 판정 문구는 거기 한 자리에만 둔다.
#   깔린 것과 닿는 것은 다른 명제다. 프로브는 전부 실행형이다 — 파일 존재로 물으면 ✅ 가 거짓말을 한다.
#   ⚠ 말은 stdout 으로 낸다. SessionStart 훅에서 모델의 문맥에 들어가는 것은 stdout 뿐이고 stderr 는 기록에만
#   남는다 — 세션이 읽어야 할 줄에 `>&2` 를 붙이면 아무도 안 읽는 경고가 되어 부재와 같다.
#   순서가 값을 한다 — 가볍고 안 죽는 것(복사 · git config)을 앞에, 망을 타는 것을 뒤에. 설치는 저마다 실패를
#   삼키되 사유는 남긴다(`try`) — 반쯤 깔린 채 침묵하지 않는다.
set -uo pipefail

# ══ 단계 · 부름 — 모든 갈래 ════════════════════════
#    층 — 없음(준비). 무엇을 어느 저장소에 할지를 잡는다
#    하는 일 — 인자로 갈래(`MODE` · `ASKED`)를 고르고(모르는 인자 · 작업 루트 없는 `--plant` 는 무엇도 하기 전에 2 로
#      끝낸다), 대상 저장소(`PROJECT_DIR` · `PROJECT_NAME`)를 문지기가 넘긴 값 → 제 경로 → `CLAUDE_PROJECT_DIR`(없으면
#      지금 폴더) 차례로 잡는다. 명시한 갈래(`--install` · `--install-global` · `--plant`)의 바깥 실행은 기록 파일을 열고
#      저를 다시 띄워 그 줄을 받은 뒤, 안쪽의 종료코드로 끝난다
#    앞에서 받는 것 — 인자 하나(`--plant` 는 작업 루트 하나 더 · `PLANT_ROOT` · `--pull-target` 은 저장소와 원격 둘 더 ·
#      `PT_REPO` · `PT_REMOTE`) · `SESSION_START_REPO`(문지기 · deploy.ps1) ·
#      `SESSION_LOG`(바깥이 받고 있다는 표식) · `CLAUDE_PROJECT_DIR`
#    안 하는 것 — 라이브러리 함수를 부르지 않는다(라이브러리는 이 단계 뒤에 선다). 깔지도 홈에 밀지도 않는다 — 쓰는 것은
#      바깥 실행의 기록 파일(`~/.claude/logs/`) 하나다
read_call() {
MODE=auto
ASKED=""   # 인자로 명시된 갈래 — auto 가 지문 어긋남으로 install 이 되는 것과 가른다
PLANT_ROOT=""   # `--plant` 가 받은 작업 루트 — 아래에서 `pwd` 꼴로 굳혀 SIBLING_BASE 가 된다
case "${1:-}" in
  # 인자 없음 — 세션(auto). 프로그램이 일을 맡겨 띄운 판(`*-handed` — 띄우는 손이 다는 이름)은 아무것도 안 한다: 같은 대화를
  #   말마다 다시 띄워, 당김과 진단이 그때마다 돌고 그 줄이 대화에 쌓인다. 이 PC 를 맞추는 일은 사람이 여는 세션이 한다
  '')               case "${CLAUDE_CODE_ENTRYPOINT:-}" in *-handed) exit 0 ;; esac ;;
  --check)          MODE=check ;;
  --needs-install)  MODE=needs-install ;;
  --install)        MODE=install; ASKED=install ;;
  --install-global) MODE=install; ASKED=install-global ;;
  --plant)          MODE=plant; ASKED=plant; PLANT_ROOT="${2:-}" ;;
  --pull-target)    MODE=pull-target; PT_REPO="${2:-}"; PT_REMOTE="${3:-}" ;;
  --clear-drm)      MODE=clear-drm; CD_REPO="${2:-}"; CD_TARGET="${3:-}" ;;
  # 모르는 인자는 무엇도 하기 전에 끝낸다 — 기본 갈래가 없으면 오타 하나가 auto 를 통째로 돈다.
  #   stderr 로 낸다 — 세션 문맥에 실을 말이 아니라 부른 자의 실수이고, 훅으로 걸렸으면 하네스가 0 아닌
  #   끝의 stderr 를 사람에게 보인다
  *) printf '세션 훅: 모르는 인자 「%s」 — 아무것도 안 하고 끝낸다 (아는 것: 인자 없음 · --check · --needs-install · --install · --install-global · --plant · --pull-target · --clear-drm)\n' "$1" >&2
     exit 2 ;;
esac
# `--plant` 의 작업 루트는 무엇도 하기 전에 굳힌다 — 없거나 폴더가 아니면 모르는 인자와 같이 2 로 끝낸다.
#   `pwd` 꼴로 굳히는 것은 `--install` 이 제 자리에서 잡는 루트(`SIBLING_BASE`)와 같은 글자를 내려서다 — 글자가 다르면
#   두 갈래가 번갈아 홈 훅 명령을 갈아 심는다. 끝의 구분자도 여기서 떨어진다
if [ "$MODE" = plant ]; then
  _pr="$(cd "$PLANT_ROOT" 2>/dev/null && pwd)" || _pr=""
  if [ -z "$PLANT_ROOT" ] || [ -z "$_pr" ]; then
    printf '세션 훅: --plant 는 작업 루트(있는 폴더) 하나를 받는다 — 받은 것 「%s」 — 아무것도 안 하고 끝낸다\n' "$PLANT_ROOT" >&2
    exit 2
  fi
  PLANT_ROOT="$_pr"
fi
}
read_call "$@"

# ── 어느 저장소를 깔고 있나 — 넘겨받은 값 → 제 자리 → CLAUDE_PROJECT_DIR 차례로 잡는다 ──
#    문지기가 부른 자리는 저장소를 넘겨받는다(`SESSION_START_REPO`) — 몸통은 claude-config(또는 홈 씨앗)에 살아 제 경로가
#    대상 저장소가 아니다. 받은 글자를 그대로 쓴다: 꼴 굳히기는 `home_hook_root` 한 자리가 들고, 여기서 `pwd` 로 먼저
#    누르면 그 자리를 재는 검사가 딴 꼴을 못 밟는다.
#    ⚠ 받은 자리에서 끊는다(unset). 이 몸통은 deploy.ps1 을 부르고 그것이 claude-config 훅을 다시 부른다 — 값이 환경에
#      남으면 그쪽이 형제 저장소를 제 저장소로 잡는다. 이어 받을 자리(아래 기록의 다시 띄우기)는 값을 명시해 넘긴다.
#    넘겨받지 않았으면 제 경로에서 역산한다 — 이 스크립트는 <저장소>/.claude/hooks/ 에 산다. 그 꼴이 아닐 때만(파이프로
#    먹인 판) 환경변수로 물러선다.
#    ⚠ CLAUDE_PROJECT_DIR 은 저장소가 아니라 세션 루트다. 저장소를 둘 붙이면 루트가 한 칸 위로 올라가 홈을 가리키고, 여기서
#      파생되는 선언 넷 · venv · 지문이 통째로 엉뚱한 자리를 본다 — 훅은 아무것도 못 찾은 채 빈 지문에 「완료」 도장을
#      찍고 배선도 venv 가드에 걸려 걷힌다. 성공으로 보고되는 무작동이다.
_self="${BASH_SOURCE[0]:-$0}"
case "$_self" in */*) _body_dir="${_self%/*}" ;; *) _body_dir="." ;; esac
find_project() {
PROJECT_DIR=""
if [ -n "${SESSION_START_REPO:-}" ] && [ -d "$SESSION_START_REPO" ]; then
  PROJECT_DIR="$SESSION_START_REPO"
fi
unset SESSION_START_REPO
if [ -z "$PROJECT_DIR" ]; then
  case "$_self" in
    */.claude/hooks/*) PROJECT_DIR="$(cd "${_self%/*}/../.." 2>/dev/null && pwd)" ;;   # 꼴이 `/` 를 보장한다 — dirname 을 안 띄운다
  esac
fi
[ -n "$PROJECT_DIR" ] || PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"
# 진단 머리줄·profile.d 파일명이 여기서 파생된다. `basename` 의 답을 셸이 낸다 — 경로가 `/` 만 쓰는 꼴일 때만이다.
#   ⚠ 이 PC 의 coreutils 는 `\` 를 구분자로 읽고 드라이브(`C:`)와 머리 `//` 를 따로 다룬다 — 그 꼴(하네스 값으로 물러선 판)은
#   셸이 같은 답을 못 내므로 `basename` 에 그대로 묻는다.
case "$PROJECT_DIR" in
  *\\*|*:*|//*) PROJECT_NAME="$(basename "$PROJECT_DIR")" ;;
  *) PROJECT_NAME="$PROJECT_DIR"
     while :; do case "$PROJECT_NAME" in /) break ;; */) PROJECT_NAME="${PROJECT_NAME%/}" ;; *) break ;; esac; done
     case "$PROJECT_NAME" in /) ;; *) PROJECT_NAME="${PROJECT_NAME##*/}" ;; esac ;;
esac
}
find_project
# ── 명시한 갈래(`--install` · `--install-global` · `--plant`)는 찍는 줄을 파일에도 남긴다 ─────────────
#    설치 화면이 닫히면 화면의 줄은 사라진다 — 걸음마다 붙는 `(n초)` 도 이 파일에서 읽는다. 세션마다 도는 auto 갈래는
#    안 쓴다(매 세션 파일이 는다).
#    ⚠ 바깥 하나만 받는다. PC 의 `--install` 은 deploy.ps1 을 부르고 그것이 저장소마다 이 훅을 다시 `--install` 로
#      부른다 — 바깥이 받고 있으면 안쪽 줄은 그 파이프로 흘러야 같은 줄이 두 번 안 적힌다. 파일 이름(SESSION_LOG)이
#      환경에 서 있는 것이 「바깥이 받고 있다」는 표식이다.
#    stderr 도 같이 받는다 — pip · npm 이 죽은 까닭이 그쪽으로 나오고, 위층(PowerShell 5.1)이 stderr 를 오류로 올리는
#    자리도 안 밟는다. 제 경로를 못 잡은 세션(파이프로 먹인)은 다시 못 띄우므로 안 남긴다.
relaunch_logged() {
if [ -n "$ASKED" ] && [ -z "${SESSION_LOG:-}" ] && [ -f "$_self" ] && mkdir -p "$HOME/.claude/logs" 2>/dev/null; then
  SESSION_LOG="$HOME/.claude/logs/session-start-$(date +%Y%m%d).log"; export SESSION_LOG
  printf '── %s  %s  --%s  %s ──\n' "$(date +%Y-%m-%dT%H:%M:%S)" "$PROJECT_NAME" "$ASKED" "$PROJECT_DIR" >> "$SESSION_LOG"
  SESSION_START_REPO="$PROJECT_DIR" bash "$_self" "$@" 2>&1 | tee -a "$SESSION_LOG"
  _lrc=$?   # pipefail — tee 가 아니라 훅의 종료코드다. 위층(deploy.ps1)이 이 값을 판정으로 받는다
  exit "$_lrc"
fi
}
relaunch_logged "$@"

#region 라이브러리 — 흐름이 부르는 함수는 다 여기 선다. 정의와, 정의가 기대는 처음 값 · 배열 선언만 둔다
#   함수가 읽는 전역 값(상태 파일 자리 · 처음 값)은 흐름이 세운다 — 함수는 불릴 때 그 값을 읽는다
PIP_NET_TIMEOUT_S=15; PIP_NET_RETRIES=1   # pip · uv 가 망을 기다리는 값 — 막힌 망에서 물러나기 전에 무는 만큼(두 도구가 같다)

_migrate_name() {   # $1 옛 이름 · $2 새 이름
  [ -e "$1" ] || return 0
  [ -e "$2" ] || mv "$1" "$2"
}

. "$_body_dir/session-start/decl-fingerprint.sh"
. "$_body_dir/session-start/file-holds.sh"
. "$_body_dir/session-start/hooks-wired.sh"
. "$_body_dir/session-start/py-num.sh"
. "$_body_dir/session-start/uv-fresh.sh"
. "$_body_dir/session-start/uv-env.sh"
# ── 파이썬 패키지는 이 PC 에 맞는 wheel 이 있는 판을 먼저 고른다 ──
#    새 판은 플랫폼마다 wheel 이 늦게 오르거나 빠진다 — 가장 새 판만 보면 소스 묶음을 받아 빌드하러 가고, 컴파일러 없는
#    윈도에서 진다. pip 은 환경변수 하나로 이 훅이 띄우는 pip 전부에 건다(`--prefer-binary` — wheel 이 아예 없는 패키지는
#    여전히 빌드한다). uv 에는 같은 뜻의 칸이 없어 `--no-build` 로 wheel 만 보게 하고, 그 판이 wheel 이 아예 없는 패키지
#    때문에 지면(uv 가 `--no-build` 를 짚는다) 빌드를 열어 한 번 더 돈다 — 안 그러면 그런 패키지 하나가 묶음을 통째로 pip
#    의 하나씩 깔기로 떨군다. 「받을 판」을 묻는 자리(`tool_version_latest`)도 같은 자로 묻는다 — 안 그러면 깔린 판이 늘
#    「최신보다 낡았다」로 읽힌다.
export PIP_PREFER_BINARY=1
uv_pip_install() {  # uv_pip_install <uv pip install 인자…> — 끝 값은 마지막 uv 의 것 · 출력은 진 판의 것을 낸다
  _upo="$(uv_env uv pip install --no-build "$@" 2>&1)" && { [ -z "$_upo" ] || printf '%s\n' "$_upo"; return 0; }
  case "$_upo" in
    *--no-build*) uv_env uv pip install "$@" ;;
    *) printf '%s\n' "$_upo" >&2; return 1 ;;
  esac
}

. "$_body_dir/session-start/uv-link.sh"
# ── 선언 파서 — 셸 내장만 쓴다. [절] + KEY = VALUE, '#' 주석, \r 방어(CRLF 체크아웃 대비) ──
#    조회 하나가 외부 프로세스를 안 띄운다 — 파일을 `$(<파일)` 로 통째로 한 번 읽어 셸 안에서 줄로 쪼개 훑는다. 부르는
#    자리는 다 명령 치환(`$(…)`) 안이라 조회마다 제 서브셸에서 파일을 한 번 읽고 끝난다. 서브셸은 값을 부모로 못 돌려주므로
#    조회를 넘나드는 캐시는 두지 않는다.
#    읽는 규칙은 셋이 같다.
#    - 줄 끝 `\r` 하나를 걷는다. 빈 줄은 뜻이 없다.
#    - `[` 로 여는 줄은 절 머리다 — 괄호를 다 빼고 꼬리 공백을 걷은 글자가 절 이름이고, 다음 머리까지가 그 절이다. 같은
#      이름이 두 번 서면 두 덩어리가 다 그 절이다.
#    - 키 줄은 첫 `#` 부터 걷은 뒤 줄 머리가 `키 [공백] =` 인 줄이다. 키는 글자 그대로 견주고(공백 없는 낱말), 줄 머리에
#      공백이 있으면 키 줄이 아니다. 값은 첫 `=` 뒤의 앞뒤 공백을 걷은 글자고, 같은 키가 여럿이면 파일에서 먼저 선 줄이
#      이긴다.
# ⚠ 절 머리 줄에는 주석을 달지 않는다 — `[이름] # …` 은 `decl_sections` 가 안 내고(머리는 `[이름]` 과 꼬리 공백뿐이어야
#   한다), 조회 쪽은 그 줄을 `이름 # …` 이라는 절로 읽어 그 밑의 키가 다 안 잡힌다. 오류 없이 빈 값이 된다.

# _decl_lines <파일> — 파일의 줄을 배열 `_dla` 에 둔다(빈 줄은 빠진다). 파일이 있는지는 부르는 자가 먼저 가른다.
#   줄마다 `read`(또는 `mapfile`)로 읽으면 MSYS 에서 선언 하나에 awk 하나를 띄우는 만큼 든다 — 통째로 읽고 쪼갠다.
#   쪼개는 동안만 IFS 를 줄바꿈으로 · 글롭을 끈다(`local -`) — 안 끄면 글롭 글자(`[…]` · `*`)가 든 줄이 그 자리의 파일
#   이름으로 바뀐다.
#   읽은 글은 파일마다 한 번만 읽어 `_DECL_RAW` 에 둔다 — 읽기(`$(<…)`)도 서브셸이라 MSYS 에서 fork 하나이고, 진단은 도구마다
#   같은 파일을 몇 번씩 묻는다. 서브셸에서 읽은 것은 부모에 안 남으므로 주 셸이 먼저 읽어 둔다(`decl_prime`).
#   선언 파일은 한 실행 안에서 안 바뀐다 — 이 훅은 선언을 안 쓰고, 덮는 deploy.ps1 은 훅을 띄우기 전에 덮는다.
declare -A _DECL_RAW=()
_decl_lines() {
  local - IFS=$'\n'
  set -f
  [ -n "${_DECL_RAW[$1]+x}" ] || _DECL_RAW[$1]="$(<"$1")"
  # shellcheck disable=SC2206 # 줄로 쪼개려고 일부러 따옴표를 뺀다 — mapfile 은 위 까닭으로 안 쓰고, 글롭은 위에서 껐다
  _dla=(${_DECL_RAW[$1]})
}

# decl_prime <파일…> — 있는 선언 파일을 주 셸에서 읽어 둔다. 뒤의 조회는 서브셸 안에서도 다시 안 읽는다 · 늘 0
decl_prime() {
  for _dpf in "$@"; do [ -f "$_dpf" ] && _decl_lines "$_dpf"; done
  return 0
}

# ── 절 하나의 키 여럿을 한 번에 — 값을 `_dpv[번째]` 에 둔다(0 부터 · 없는 키 · 없는 파일은 빈 칸) · 늘 0 ──
#    프로브 · 판 검사 · 진단이 한 도구의 키 여럿을 물을 때 `decl_get` 을 키마다 부르지 않고 이것 하나로 묻는다. 명령 치환
#    없이 부른 셸에서 돈다 — 도구마다 몇 번씩 도는 자리라, 조회마다 서브셸 fork 를 띄우면 맨바닥 VDI 에서 진단 한 판이 그
#    fork 로 수 초를 쓴다. 부른 자는 다음 조회 전에 `_dpv` 를 제 변수로 옮긴다 — 다음 조회가 덮는다.
#    키 목록은 부르는 자가 제 자리에서 댄다 — 선언의 낱말을 이 함수가 들면 그 목록이 손사본이 되어 키가 늘 때 조용히 낡는다.
decl_pick_v() {  # decl_pick_v <파일> <절> <키…>
  [ -f "$1" ] || { _dpv=(); return 0; }
  _dps="$2"; _decl_lines "$1"; shift 2
  _dpv=(); _dpleft=$#; _dpin=0
  [ "$_dpleft" -gt 0 ] || return 0
  for _dpl in "${_dla[@]}"; do
    _dpl="${_dpl%$'\r'}"
    case "$_dpl" in
      '['*) _dpl="${_dpl//[][]/}"; _dpl="${_dpl%"${_dpl##*[![:space:]]}"}"
            if [ "$_dpl" = "$_dps" ]; then _dpin=1; else _dpin=0; fi
            continue ;;
    esac
    [ "$_dpin" = 1 ] || continue
    _dpl="${_dpl%%#*}"
    case "$_dpl" in *=*) ;; *) continue ;; esac
    _dpi=0
    for _dpk in "$@"; do
      if [ -z "${_dpv[_dpi]+x}" ]; then
        case "$_dpl" in
          "$_dpk"*) _dpr="${_dpl#"$_dpk"}"; _dpr="${_dpr#"${_dpr%%[![:space:]]*}"}"
                    case "$_dpr" in
                      =*) _dpr="${_dpl#*=}"; _dpr="${_dpr#"${_dpr%%[![:space:]]*}"}"
                          _dpv[_dpi]="${_dpr%"${_dpr##*[![:space:]]}"}"; _dpleft=$((_dpleft - 1)) ;;
                    esac ;;
        esac
      fi
      _dpi=$((_dpi + 1))
    done
    [ "$_dpleft" -gt 0 ] || break
  done
  return 0
}

decl_sections() {  # decl_sections <파일> — 절 이름을 파일 차례로 한 줄씩(겹친 이름은 겹친 만큼) · 파일이 없으면 빈 출력
  [ -f "$1" ] || return 0
  _decl_lines "$1"
  for _dsl in "${_dla[@]}"; do
    _dsl="${_dsl%$'\r'}"
    case "$_dsl" in '['*) ;; *) continue ;; esac
    _dst="${_dsl%"${_dsl##*[![:space:]]}"}"
    case "$_dst" in '['?*']') ;; *) continue ;; esac
    _dst="${_dst#?}"; _dst="${_dst%?}"
    case "$_dst" in *']'*) continue ;; esac
    _dsl="${_dsl//[][]/}"; printf '%s\n' "${_dsl%"${_dsl##*[![:space:]]}"}"
  done
  return 0
}

decl_get() {  # decl_get <파일> <절> <키> — 값 한 줄 · 키가 없거나 파일이 없으면 빈 출력
  decl_pick_v "$1" "$2" "$3"
  [ -z "${_dpv[0]+x}" ] || printf '%s\n' "${_dpv[0]}"
  return 0
}

. "$_body_dir/session-start/path-catchup.sh"
. "$_body_dir/session-start/probe-tool.sh"
. "$_body_dir/session-start/ps-module.sh"
# ── 묶어 묻기 — import 로 재는 갈래 셋(`python-importable` · `machine-python-importable` · `node-resolvable`)을 해석기마다 한 번에 ──
#    진단은 도구마다 해석기를 하나씩 띄운다 — 맨바닥 VDI 는 프로세스 하나가 몇 초라 저장소마다 그 물음이 진단 몫의 큰 덩이다
#   진단 단계 머리에서 한 번 묻고(`probe_batch`) 답을 `_PB` 에 둔다 — `probe_tool` 이 답을 먼저 본다.
#    진단은 깔지 않으므로 그동안 답이 안 낡는다. 설치 걸음은 깔기 앞뒤로 답이 바뀌므로 묶음을 안 쓴다(그때는 `_PB_ON` 이 비었다).
#    한 해석기 안에서 모듈마다 따로 import 하고, 하나가 던져도 나머지는 묻는다. 해석기가 끝 표지까지 못 갔으면(죽었다) 그
#    해석기의 답을 하나도 안 두고, 하나씩 띄우는 본래 길이 잰다.
#    인용될 도구는 안 묻는다 — 진단이 그 줄을 프로브 없이 내므로, 묶어 물으면 무거운 import(`markitdown`)를 헛되이 띄운다.
#    ⚠ 한 프로세스라 앞 모듈의 import 가 뒤 모듈을 바꿀 수 있다 — 따로 띄우면 지고 묶으면 서는 짝이 이론상 있다. 선언된
#      도구는 서로 독립한 꾸러미라 그 짝보다 프로세스 수가 값이 크다.
declare -A _PB=()
_PB_ON=''
_PB_PY='import importlib, sys
for m in sys.argv[1:]:
    try:
        importlib.import_module(m)
    except BaseException:
        continue
    print("@@probe-ok " + m)
print("@@probe-done")'
_PB_NODE='for (const m of process.argv.slice(1)) { try { await import(m); console.log("@@probe-ok " + m) } catch {} }
console.log("@@probe-done")'

_pb_store() {  # _pb_store <갈래> <해석기의 답> <물은 모듈…> — 끝 표지가 있을 때만 모듈마다 0(닿는다) · 1(안 닿는다)을 둔다
  _pbk="$1"; _pbo="${2//$'\r'/}"; shift 2
  case "$_pbo" in *"@@probe-done"*) ;; *) return 0 ;; esac
  for _pbm in "$@"; do
    case "$_NL$_pbo$_NL" in
      *"${_NL}@@probe-ok $_pbm${_NL}"*) _PB["$_pbk:$_pbm"]=0 ;;
      *) _PB["$_pbk:$_pbm"]=1 ;;
    esac
  done
  return 0
}

probe_batch() {  # probe_batch <선언파일…> — 늘 0
  _pbpy=''; _pbmpy=''; _pbnode=''
  for _pbf in "$@"; do
    [ -f "$_pbf" ] || continue
    for _pbn in $(decl_sections "$_pbf"); do
      decl_pick_v "$_pbf" "$_pbn" probe probe-target
      _pbp="${_dpv[0]:-}"; _pbt="${_dpv[1]:-}"
      [ -n "$_pbt" ] || continue
      repo_verified "$_pbf" "$_pbn" "$_pbp" "$_pbt" && continue
      global_verified "$_pbf" "$_pbn" "$_pbt" && continue
      case "$_pbp" in
        python-importable)         _pbpy="$_pbpy $_pbt" ;;
        machine-python-importable) _pbmpy="$_pbmpy $_pbt" ;;
        node-resolvable)           _pbnode="$_pbnode $_pbt" ;;
      esac
    done
  done
  # 해석기를 고르는 자는 `probe_tool` 의 그 갈래와 같다 — 여기서 다른 해석기를 물으면 묶음의 답이 딴 명제다.
  # shellcheck disable=SC2086 # 모듈 이름은 공백 없는 낱말이라 낱말로 쪼개 넘긴다
  if [ -n "$_pbpy" ]; then
    if [ -x "$VENV_PY" ]; then
      _pb_store python-importable "$("$VENV_PY" -c "$_PB_PY" $_pbpy 2>/dev/null)" $_pbpy
    elif command -v "$PY_CMD" >/dev/null 2>&1; then
      _pb_store python-importable "$("$PY_CMD" -c "$_PB_PY" $_pbpy 2>/dev/null)" $_pbpy
    fi
  fi
  # shellcheck disable=SC2086
  [ -z "$_pbmpy" ] || _pb_store machine-python-importable "$("$PC_PY" -c "$_PB_PY" $_pbmpy 2>/dev/null)" $_pbmpy
  # shellcheck disable=SC2086
  [ -z "$_pbnode" ] ||
    _pb_store node-resolvable "$(cd "$PROJECT_DIR" && node --input-type=module -e "$_PB_NODE" $_pbnode 2>/dev/null)" $_pbnode
  _PB_ON=1
  return 0
}

# npm 전역 자리 — 한 세션에 한 번만 묻는다. `npm root -g` 는 값을 내기까지 node 를 띄우는데 그 값은 세션 안에서 안
# 바뀐다 — 프로브 · 판 검사 · 진단이 저마다 물으면 도구 수만큼 되풀이되고, 프로세스가 비싼 자리에서는 그것이 곧 벽이다.
# ⚠ 값을 되돌리지 않고 변수에 세운다 — 명령 치환은 서브셸이라 캐시가 부모에 안 남는다. `$(npm_root_g)` 꼴로 부르면 매
#   호출이 제 서브셸에서 빈 캐시를 보고 다시 묻는데, 판정은 멀쩡하니 느린 것만 남고 까닭은 안 보인다. 그래서 부르는 자는
#   이것을 문장으로 부르고 값은 `$NPM_ROOT_G` 에서 읽는다.
# deploy.ps1 이 한 번 물어 넘긴 값(`CLAUDE_NPM_ROOT_G`)이 있으면 그것을 쓴다 — 저장소 걸음은 저장소마다 새 프로세스라 이 캐시가
#   안 이어지고, 맨바닥 VDI 에서 `npm root -g` 한 번이 몇 초다. 넘긴 자리가 폴더로 안 서면 넘김을 버리고 제가 묻는다.
npm_root_g() {  # 성공하면 $NPM_ROOT_G 에 자리가 선다
  [ -n "$NPM_ROOT_G_ASKED" ] || {
    NPM_ROOT_G_ASKED=1
    if [ -n "${CLAUDE_NPM_ROOT_G:-}" ] && [ -d "$CLAUDE_NPM_ROOT_G" ]; then
      NPM_ROOT_G="$CLAUDE_NPM_ROOT_G"
    else
      NPM_ROOT_G="$(npm root -g 2>/dev/null)" || NPM_ROOT_G=''
    fi
  }
  [ -n "$NPM_ROOT_G" ]
}

# npm 전역에 깔린 판 — 기계에게 묻는다. `--version` 출력을 파싱하지 않는다: 문구가 도구마다 달라 그 차이를 표로 들면 그
# 표가 곧 매핑 레이어다(규범 [Determinism First]). 패키지의 package.json 이 제 판의 진본이고 그것을 읽는 자는 node 다.
# ⚠ 경로를 JS 소스에 박지 않는다 — 인자로 넘긴다. 윈도우의 `npm root -g` 는 `C:\Users\…\node_modules` 를 내는데, 따옴표
#   사이에 그대로 넣으면 역슬래시가 이스케이프로 읽혀(`\n` 은 줄바꿈 · `\U` 는 글자가 날아간다) 이 함수가 늘 빈 값을 내고,
#   판이 정확히 깔린 기계에서도 판정이 「안 닿는다」로 굳는다. 리눅스에서만 재면 안 보이는 자리다.
npm_global_version() {  # npm_global_version <패키지 이름> — 못 읽으면 빈 값
  npm_root_g || return 1
  _nr="$NPM_ROOT_G"
  [ -f "$_nr/$1/package.json" ] || return 1
  node -e 'const p = require("path").join(process.argv[1], "package.json")
           console.log(require(p).version || "")' "$_nr/$1" 2>/dev/null
}

# ── 판 견주기 — 주기 밀기가 새 판이 있는 도구만 다시 깔게 한다 ─────────────────
#    깔린 판과 최신 판을 같은 자로 읽는다 — 글에서 처음 나오는 `숫자.숫자[.숫자]` 하나. `--version` 문구는 도구마다
#    다르지만(`ruff 0.16.9` · `version: 0.11.0`) 판 번호의 꼴은 같아, 도구마다 문구를 읽는 표 없이 규칙 하나로 선다.
#    태그도 같은 자로 읽는다(`lychee-v0.24.2` → `0.24.2`). npm 이 깐 것은 문구를 안 읽고 `npm_global_version` 이 든다.
#    못 읽으면 빈 값이고, 빈 값은 「다르다」로 간다 — 부르는 자는 그때 다시 깐다. 잘못 읽어도 치르는 값은 한 번 더 까는
#    것뿐이라 도구가 낡지는 않는다.
ver_first() { grep -oE '[0-9]+\.[0-9]+(\.[0-9]+)?' | head -n 1; }
ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | tail -n 1)" = "$1" ]; }   # ver_ge <가> <나> — 가 ≥ 나 면 0

# GitHub 의 최신 릴리스 태그 — API 를 안 탄다. 최신 자산 주소가 태그 주소로 넘기는 자리에서 태그를 읽는다 — API 와
# `releases/latest` 는 막히고 받는 주소만 열린 망이 있다. 자산 이름은 아무것이나 된다 — 넘기기는 자산이 있나를 안 보고 선다.
gh_latest_tag() {  # gh_latest_tag <owner/repo> — 못 읽으면 빈 값
  curl -sS --connect-timeout "$GH_CONNECT_S" --max-time "$GH_ASK_MAX_S" -o /dev/null -w '%{redirect_url}' \
    "https://github.com/$1/releases/latest/download/_" 2>/dev/null |
    sed -n 's|.*/releases/download/\([^/][^/]*\)/.*|\1|p'
}

# 이 PC 의 자산이 있는 가장 새 릴리스 태그 — 최신 릴리스가 서도 플랫폼마다 자산은 늦게 오르거나 빠진다. 최신 태그의 받는
#   주소가 404 일 때만 API 로 정식 릴리스(초안 · 미리보기를 뺀다)를 새것부터 훑어 그 자산이 든 첫 태그를 낸다. 그 밖의 값
#   (302 · 막힌 망 · 프록시의 다른 답)은 최신 태그 그대로다 — API 가 막힌 망에서도 지금처럼 최신을 받으러 간다. API 가
#   막혔거나 아무 릴리스에도 없으면 최신 태그를 내, 받기가 제 404 사유로 진다.
gh_asset_tag() {  # gh_asset_tag <owner/repo> <자산 이름 · `{tag}` 를 품어도 된다> — 못 읽으면 빈 값
  _gat="$(gh_latest_tag "$1")"
  [ -n "$_gat" ] && [ -n "$2" ] || { [ -z "$_gat" ] || printf '%s\n' "$_gat"; return 0; }
  _gac="$(curl -sS --connect-timeout "$GH_CONNECT_S" --max-time "$GH_ASK_MAX_S" -o /dev/null -w '%{http_code}' -I \
    "https://github.com/$1/releases/download/$_gat/$(asset_fill "$2" "$_gat")" 2>/dev/null)"
  [ "$_gac" = 404 ] || { printf '%s\n' "$_gat"; return 0; }
  _gaf="$(curl -sS --connect-timeout "$GH_CONNECT_S" --max-time "$GH_ASK_MAX_S" \
    "https://api.github.com/repos/$1/releases?per_page=$GH_RELEASE_SCAN" 2>/dev/null |
    awk -v want="$2" '
      function fill(s, t,   i, o) { o = ""; while ((i = index(s, "{tag}")) > 0) { o = o substr(s, 1, i - 1) t; s = substr(s, i + 5) }; return o s }
      /"draft":/      { dr = ($0 ~ /true/) }
      /"prerelease":/ { pre = ($0 ~ /true/) }
      /"browser_download_url":/ && !dr && !pre {
        u = $0; sub(/.*\/releases\/download\//, "", u); sub(/".*/, "", u)
        if (split(u, p, "/") == 2 && p[2] == fill(want, p[1])) { print p[1]; exit }
      }')"
  printf '%s\n' "${_gaf:-$_gat}"
}
asset_fill() { printf '%s' "${1//\{tag\}/$2}"; }   # asset_fill <자산 이름> <태그> — `{tag}` 를 태그로 채운다
grb_asset_name() {  # grb_asset_name <선언파일> <이름> — 이 OS 의 자산 이름(`{tag}` 를 품은 그대로)
  if [ "$OS" = linux ]; then decl_get "$1" "$2" asset-linux; else decl_get "$1" "$2" asset-windows; fi
}

# GitHub 릴리스 자산 받기 — `github-release-binary` 갈래의 세 푸는 꼴이 이 한 자리를 부른다. 끝 값은 curl 의 것이다.
#   이 값들은 매달리지 않게만 한다 — 세션(auto)의 설치는 통째로 배경에서 돌아(`install_bg`) 확장의 초기화 창 밖이다.
#   걸음 전체의 시간을 호출마다 나눠 지키면 호출 수만큼 더해져 상한이 안 선다.
#   기다림은 둘로 가른다: 닿기(`--connect-timeout`)는 막힌 망의 시도를 곧 떨구고, `--max-time` 은 닿은 뒤 느린 망이 30MB
#   를 끝까지 받을 몫이다 — 시도마다 새로 잰다. 되풀이 창은 따로 안 둔다 — 되풀이는 GitHub 의 순간 5xx 와 받다가 끊긴
#   시도를 건지려는 것이라, 창을 닿기 기다림에 묶으면 그 창보다 오래 돈 시도는 되풀이가 안 나 순간 결함이 다음 설치까지
#   「안 닿는다」로 굳는다. `--speed-limit` 은 안 단다 — 사내 프록시는 검사를 마칠 때까지 한 바이트도 안 넘기기도 해
#   멎음과 느림이 바이트로는 안 갈린다(그 몫은 `--max-time` 이 든다).
gh_asset_get() {  # gh_asset_get <받을 파일> <주소>
  curl -sSfL --connect-timeout "$GH_CONNECT_S" --retry 3 --max-time 180 -o "$1" "$2"
}
# 판을 안 박은 최신 받기(`…/releases/latest/download/<자산>`)는 먼저 그대로 받는다 — 묻는 것 없이 한 번에 끝나는 길이
#   대부분이다. 그것이 질 때만 이 OS 자산이 든 판을 찾아(`gh_asset_tag`) 그 판에서 한 번 더 받는다. 저장소와 자산
#   이름은 주소에서 뗀다. 태그를 박았거나 이미 고른 주소는 그대로 한 번이다.
grb_get() {  # grb_get <받을 파일> <주소> — 끝 값은 마지막 curl 의 것
  gh_asset_get "$1" "$2" && return 0
  case "$2" in https://github.com/*/releases/latest/download/*) ;; *) return 1 ;; esac
  _grr="${2#https://github.com/}"; _grr="${_grr%%/releases/*}"; _gra="${2##*/}"
  _grt="$(gh_asset_tag "$_grr" "$_gra")"
  [ -n "$_grt" ] || return 1
  gh_asset_get "$1" "https://github.com/$_grr/releases/download/$_grt/$_gra"
}

tool_version_have() {  # tool_version_have <선언파일> <이름> — 깔린 판 · 못 읽으면 빈 값
  _vhi=''; _vhp=''; _vht=''; _vha=''
  decl_pick_v "$1" "$2" install package probe-target probe-arg
  _vhi="${_dpv[0]:-}"; _vhp="${_dpv[1]:-}"; _vht="${_dpv[2]:-}"; _vha="${_dpv[3]:-}"
  case "$_vhi" in
    npm-global) case "$_vhp" in ?*@*) _vhp="${_vhp%@*}" ;; esac
                npm_global_version "$_vhp" ;;
    # 파이썬 패키지는 제 메타데이터가 판의 진본이다 — npm 갈래가 package.json 을 읽는 것과 같은 결.
    #   import 이름(`PIL`)이 아니라 배포 이름(`pillow`)으로 묻는다. 최신 판과 같은 자(`ver_first`)로 읽는다 —
    #   메타데이터는 `1.2.3.post1` 꼴도 내는데 색인 쪽은 `1.2.3` 으로 읽혀, 한쪽만 누르면 판이 같아도 밀 때마다
    #   「다르다」가 된다.
    pip-user) "$PC_PY" -c 'import importlib.metadata as m, sys; print(m.version(sys.argv[1]))' "$_vhp" 2>/dev/null |
                ver_first ;;
    # winget 이 깐 것도 실행해서 읽는다 — `winget list` 는 표를 내 칸을 가려야 하고, 도구가 제 판을
    #   말하는 자리가 이미 있다.
    powershell-module) ps_module_version "$_vhp" ;;
    github-release-binary|winget)
      command -v "$_vht" >/dev/null 2>&1 || return 0
      # shellcheck disable=SC2086 # probe-arg 는 인자 여럿을 한 줄에 든다 — 갈라야 인자가 된다
      "$_vht" ${_vha:---version} 2>/dev/null | ver_first ;;
  esac
}

tool_version_latest() {  # tool_version_latest <선언파일> <이름> — 받을 판 · 못 읽으면 빈 값
  _vli=''; _vlp=''; _vlr=''; _vlt=''; _vlw=''
  decl_pick_v "$1" "$2" install package repo tag winget-id
  _vli="${_dpv[0]:-}"; _vlp="${_dpv[1]:-}"; _vlr="${_dpv[2]:-}"; _vlt="${_dpv[3]:-}"; _vlw="${_dpv[4]:-}"
  case "$_vli" in
    npm-global) case "$_vlp" in
                  ?*@*) printf '%s\n' "${_vlp##*@}" | ver_first ;;   # 판을 박았으면 그 판이 받을 판이다
                  *)    npm view "$_vlp" version 2>/dev/null | ver_first ;;
                esac ;;
    # pip 에게 묻는다 — PyPI 주소를 직접 안 친다. pip 은 제 설정(사내 색인 · 프록시)을 따라 묻는데, 주소를 박아 `curl`
    #   로 치면 그 설정을 비켜서 받는 길과 묻는 길이 갈린다. 첫 줄이 `pillow (12.3.0)` 꼴이라 같은 자(`ver_first`)로
    #   읽힌다. 막힌 망은 빈 값 → 다시 깐다. 기다림 · 되풀이는 pip-user 설치 칸과 같은 값이고 까닭도 그 칸이 든다.
    #   wheel 이 있는 판부터 묻는다 — 설치가 그 판을 고르므로(`PIP_PREFER_BINARY`) 받을 판도 그것이다. wheel 이 아예 없는
    #   패키지는 그 물음이 비어 소스 판을 묻는다.
    pip-user)
      _vlv="$("$PC_PY" -m pip index versions "$_vlp" --only-binary=:all: --disable-pip-version-check --timeout "$PIP_NET_TIMEOUT_S" \
              --retries "$PIP_NET_RETRIES" 2>/dev/null | ver_first)"
      [ -n "$_vlv" ] || _vlv="$("$PC_PY" -m pip index versions "$_vlp" --disable-pip-version-check --timeout "$PIP_NET_TIMEOUT_S" \
              --retries "$PIP_NET_RETRIES" 2>/dev/null | ver_first)"
      printf '%s\n' "$_vlv" ;;
    powershell-module) ps_module_latest "$_vlp" ;;
    github-release-binary)
      if [ -n "$_vlt" ]; then printf '%s\n' "$_vlt" | ver_first
      else gh_asset_tag "$_vlr" "$(grb_asset_name "$1" "$2")" | ver_first; fi ;;
    # 이 자리가 없으면 winget 도구는 밀 때마다 「설치가 졌다」로 찍힌다 — 판을 못 읽으면 고리가 다시 까는데, 이미 깔린
    #   패키지에 `winget install` 은 「올릴 판이 없다」며 0 이 아닌 값(43)으로 끝나 멀쩡한 도구에 실패 사유가 붙는다.
    # 첫 줄을 버리고 읽는다 — 첫 줄은 이름과 id 이고(`찾음 jq [jqlang.jq]`) id 에 숫자가 드는 패키지가 있다. 둘째 줄이
    #   판이다(`버전: 1.8.2` — 낱말은 로캘을 타도 숫자는 안 탄다).
    winget)
      winget.exe show --id "$_vlw" --exact --source winget --accept-source-agreements --disable-interactivity \
        2>/dev/null | sed 1d | ver_first ;;
  esac
}

probe_reach() {  # probe_reach <선언파일> <이름> — **이 저장소에서** 닿나
  # `install` · `package` 을 같이 읽는다 — 실행 갈래가 npm 래퍼를 비켜서려면 「이것이 npm 이 깐 것인가」를 알아야
  #   하는데 그 답이 선언에 있다(`probe_tool` 머리말). 같은 파일을 두 번 안 읽도록 이 한 번의 조회에 칸을 더한다.
  _prk=''; _prt=''; _pra=''; _pri=''; _prp=''
  decl_pick_v "$1" "$2" probe probe-target probe-arg install package
  _prk="${_dpv[0]:-}"; _prt="${_dpv[1]:-}"; _pra="${_dpv[2]:-}"; _pri="${_dpv[3]:-}"; _prp="${_dpv[4]:-}"
  [ "$_pri" = npm-global ] || _prp=''
  # shellcheck disable=SC2086 # probe-arg 는 낱말 분리가 의도다
  probe_tool "$_prk" "$_prt" "$_prp" $_pra
}

probe_pin() {  # probe_pin <선언파일> <이름> — 선언이 판을 박았으면 깔린 판이 그것인가
  # 「깔렸나」와 「선언한 판인가」는 다른 명제다 — 선언이 `이름@판` 으로 판을 박았으면 그것도 잰다. 안 재면 낡은 판이
  #   깔린 기계에서 그냥 통과해 선언만 정확해진 채 실물은 그대로 간다(`python-version` 갈래가 같은 자를 든다). 판을 안
  #   박은 선언은 이 칸이 통째로 빠진다 — 최신을 받고 안 잰다. 0 이면 맞거나 안 잰다.
  # 판은 npm 전역 한 자리에 서서 저장소를 안 타므로, 저장소 갈래(`probe_decl`)와 전역 갈래(`probe_global`)가 이 몸통을 같이 쓴다.
  _ppi=''; _pk=''
  decl_pick_v "$1" "$2" install package
  _ppi="${_dpv[0]:-}"; _pk="${_dpv[1]:-}"
  [ "$_ppi" = npm-global ] || return 0
  # 스코프 패키지(@scope/name)는 맨 앞 `@` 가 판 구분자가 아니다 — 첫 글자 뒤의 `@` 만 문다.
  case "$_pk" in
    ?*@*) _pn="${_pk%@*}"; _pv="${_pk##*@}" ;;
    *) return 0 ;;
  esac
  [ -n "$_pn" ] && [ -n "$_pv" ] || return 0
  # 정확한 판이 아니면 안 잰다 — 비교가 문자열 일치라 `^21.0.0` · `latest` 를 적으면 어떤 판이 깔려도 다르고, 다시 깔아도
  #   안 바뀌는 영원한 ❌ 가 된다. 재려면 semver 해석기가 필요하고 그건 매핑 레이어다(규범 [Determinism First]).
  #   안 잰다는 사실은 `pin_shape` 가 진단 줄에 단다.
  case "$_pv" in ''|*[!0-9.]*) return 0 ;; esac
  [ "$(npm_global_version "$_pn" || true)" = "$_pv" ]
}

probe_decl() {  # probe_decl <선언파일> <이름> — 저장소의 물음. 진단이 쓰는 자다
  probe_reach "$1" "$2" || return 1
  probe_pin   "$1" "$2"
}

. "$_body_dir/session-start/probe-global.sh"
. "$_body_dir/session-start/grb-foreign.sh"
. "$_body_dir/session-start/wire-commit-hooks.sh"
# ── 홈 규범 · 룰 · 에이전트 · 씨앗 — 가볍고 멱등이라 설치 걸음만이 아니라 PC 매 세션(auto)에도 민다 ──
#    밀기는 견줌 뒤에 온다 — 규범 · 룰 · 에이전트 · 스킬은 손 하나(`tool_homes`)가 견주고 놓고, 씨앗은 `_push_file` 이 그
#    문이다. 재료는 claude-config 진본 한 자리다 — 저장소가 전역 사본을 지면 그 폴더가 「이 저장소 것」과 「전역 것」을
#    겸하고, 겸하면 이름으로 갈라야 하는데 그 이름이 PC 에서는 뜻이 없다. 안 붙어 있을 때 조용히 넘어가지 않는 것은 진단
#    단계의 「전역 규율」 줄이 든다 — 규율 없이 도는 세션은 스스로 그것을 모른다.
#
. "$_body_dir/session-start/push-file.sh"
# ── 도구 홈의 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록 — 손 하나를 부르고 그 줄만 읽는다. 늘 0 ──────────────
#    무엇이 어느 도구 홈에 어떤 꼴로 가나 · 제작자 칸 · 두 층 가운데 무엇이 이기나는 갈 곳 표와 손
#    (`.claude/hooks/tool-homes.py`)만 안다. 부르는 꼴 · 내는 줄 · 종료 값은 손의 머리말이 든다.
#    밀기 판은 `sync` 로, 견주기 판(`HOME_SYNC=check`)은 같은 명령에 `--dry-run` 을 붙여 부른다 — 밀었다면 바꿨을 자리가 곧
#    낡은 자리다. 손의 `check` 는 홈을 층과만 견주어, 설정 저장소가 층보다 앞선 판(형제 세션이 알려야 할 바로 그 자리)을 못
#    본다. 기록만 고치는 줄(`record`)은 파일이 이미 맞다는 뜻이라 안 센다.
#    바뀐 것만 보는 판(`PUSH_ONLY`)에서도 통째로 부른다 — 바뀐 파일이 이 일에 드나는 갈 곳 표가 드는 사실이다. 손은 바뀐
#    것이 없으면 안 쓴다.
#    내는 말 — 진 것(`ERROR=` · 0 아닌 종료)은 까닭째 내고, 밀기 판이면 열쇠를 안 적게 한다(`PC_WIDE_FAIL`). 밀기 판의
#    `WARN=` 도 낸다. 바꾼 줄은 안 낸다(내면 매 판 문맥만 문다) — 다만 손이 백업 자리로 옮기거나 떠 둔 파일(`backup`)은 한
#    줄로 댄다: 사람이 고친 파일이 제자리에서 사라진 까닭을 홈에서는 알 길이 없다. 견주기 판은 낡은 자리를 `HOME_STALE` 에 더한다.
#    손도 갈 곳 표도 없는 설정 저장소(갈 곳 표가 없던 씨앗에서 만든 것)는 말없이 지나간다 — 그 PC 의 규범은 설치기가 채운
#    표준 층에서 오고, 세션마다 경고하면 열쇠도 안 적혀 매번 다시 돈다. 표가 있는데 손이 없으면 진 것이다.
#    손이 없거나 해석기를 못 부르면 한 줄로 말하고 지나간다 — 세션 시작을 안 막는다. 해석기를 미리 불러 보지 않고 진
#    뒤에만 한 번 더 불러 까닭을 가른다(성한 판에 파이썬이 하나 더 뜨지 않게 · `plant_session_state` 와 같은 결).
tool_homes() {
  _th="$CONFIG_ROOT/.claude/hooks/tool-homes.py"
  if [ "$HOME_SYNC" = check ]; then
    _thn="도구 홈의 규범 · 룰 · 스킬 · 훅이 claude-config 와 같은지 못 쟀다"
  else
    _thn="도구 홈의 규범 · 룰 · 스킬 · 훅을 다 못 맞췄다 — 다음 세션이 다시 해 본다"
  fi
  if [ ! -f "$_th" ]; then
    [ -f "$CONFIG_ROOT/tool-homes.conf" ] || return 0
    [ "$HOME_SYNC" = check ] || PC_WIDE_FAIL=1
    echo "$PROJECT_NAME: ⚠ $_thn (손이 없다: $_th)"
    return 0
  fi
  set -- sync --layer personal --from "$CONFIG_ROOT"
  [ "$HOME_SYNC" = check ] && set -- "$@" --dry-run
  _tho="$("$PY_CMD" -X utf8 "$_th" "$@" 2>&1)"; _thr=$?
  _thf=""; _thx=""; _thb=""; _thl=""   # 진 까닭 · 계약 밖의 끝줄 · 백업한 자리 · 층 자리
  # ⚠ 파이프로 먹이지 않는다 — 고리가 하위 셸에서 돌면 `HOME_STALE` 이 밖으로 안 나온다.
  while IFS= read -r _tl; do
    _tl="${_tl%"$_CR"}"
    case "$_tl" in
      CHANGE=*)
        _tv="${_tl#CHANGE=}"; _tv="${_tv%%"$_TAB"*}"
        _tp="${_tl#*"$_TAB"}"; _tp="${_tp%%"$_TAB"*}"
        if [ "$HOME_SYNC" = check ]; then
          # 층을 채우는 줄(fill · drop)은 홈 자리 뒤에 둔다 — 알림이 앞 셋만 이름으로 든다
          case "$_tv" in
            record) ;;
            fill|drop) case " $_thl " in *" $_tp "*) ;; *) _thl="$_thl $_tp" ;; esac ;;
            *) case " $HOME_STALE " in *" $_tp "*) ;; *) HOME_STALE="$HOME_STALE $_tp" ;; esac ;;
          esac
        elif [ "$_tv" = backup ]; then
          case " $_thb " in *" $_tp "*) ;; *) _thb="$_thb $_tp" ;; esac
        fi ;;
      WARN=*)  [ "$HOME_SYNC" = check ] || echo "$PROJECT_NAME: ⚠ 도구 홈 — ${_tl#WARN=}" ;;
      ERROR=*) _thf="$_thf  · ${_tl#ERROR=}$_NL" ;;
      CHANGED=*|'') ;;
      *) _thx="$_tl" ;;   # 계약 밖의 줄 — 죽은 해석기가 남긴 stderr 다. 진 판의 까닭으로만 쓴다
    esac
  done <<EOF
$_tho
EOF
  HOME_STALE="$HOME_STALE$_thl"
  if [ -n "$_thb" ]; then
    # shellcheck disable=SC2086 # 자리 목록을 낱말로 편다(홈 아래 자리라 공백이 없다)
    set -- $_thb
    _thc="$1${2:+ · $2}${3:+ · $3}"
    [ "$#" -gt 3 ] && _thc="$_thc 외 $(($# - 3))개"
    echo "$PROJECT_NAME: 도구 홈 — 우리 것이 아니거나 옛 꼴인 파일을 백업 자리로 옮기거나 떠 두었다: $_thc (백업 자리는 tool-homes.py 머리말이 든다)"
  fi
  [ "$_thr" -eq 0 ] && [ -z "$_thf" ] && return 0
  [ "$HOME_SYNC" = check ] || PC_WIDE_FAIL=1
  if [ -n "$_thf" ]; then
    echo "$PROJECT_NAME: ⚠ $_thn (tool-homes.py):"
    printf '%s' "$_thf"
  elif ! "$PY_CMD" -c '' >/dev/null 2>&1; then
    echo "$PROJECT_NAME: ⚠ $_thn ($PY_CMD 를 못 부른다 · 윈도우면 스토어 껍데기다)"
  else
    echo "$PROJECT_NAME: ⚠ $_thn (tool-homes.py 가 exit $_thr 로 끝났다: ${_thx:-까닭 줄이 없다})"
  fi
  return 0
}

_retire_seeds() {
  # 걷은 씨앗 폴더 — 표에서 뺀 폴더(`$CONFIG_ROOT/deploy.seeds.retired.conf`)가 홈에 남았으면 걷는다. 읽는 값 CONFIG_ROOT · `_seed_dirs`
  #   (밀 폴더 — 다시 든 이름은 걷지 않는다) · 쓰는 값 PC_WIDE_FAIL(이력을 못 물었거나 못 옮겼다 — 다음 세션이 다시 본다) · 늘 0.
  # 걷는 것은 그 폴더에서 이 저장소 이력이 그 자리에 두었다 지운 파일과 그 파일의 `__pycache__/<이름>.*.pyc` 뿐이다 — deploy.ps1
  #   `Get-SeedColumn` 과 같은 자다(까닭은 그 선언의 머리말). 지우지 않고 백업 자리(`~/.claude/backups/session-seeds-<시각>/`)로 같은
  #   상대 자리에 옮기고, 빈 폴더를 걷는다. 이력에 없는 파일(사람이 둔 것)은 두고 경고 한 줄을 낸다 — 그것을 걷을지는 사람이 정한다.
  # 다 걷힌 홈에서는 프로세스를 하나도 안 띄운다 — 선언을 셸이 읽고 폴더 문(`[ -d ]`)만 돈다.
  _rconf="$CONFIG_ROOT/deploy.seeds.retired.conf"
  [ -f "$_rconf" ] || return 0
  _rhere=""
  while IFS= read -r _rl || [ -n "$_rl" ]; do
    _rl="${_rl%%#*}"
    for _rd in $_rl; do
      case "$_NL$_seed_dirs$_NL" in *"$_NL$_rd$_NL"*) continue ;; esac
      [ -d "$HOME/.claude/$_rd" ] && _rhere="$_rhere $_rd"
    done
  done < "$_rconf"
  [ -n "$_rhere" ] || return 0
  # shellcheck disable=SC2086 # 폴더 목록을 낱말로 편다(씨앗 폴더 이름이라 공백이 없다)
  if ! _rgone="$(git -C "$CONFIG_ROOT" -c core.quotepath=false log --no-renames --diff-filter=D --name-only --format= -- $_rhere 2>/dev/null)"; then
    PC_WIDE_FAIL=1
    echo "$PROJECT_NAME: ⚠ 씨앗 — 표에서 뺀 폴더를 홈에서 안 걷었다:$_rhere (이력을 git 이 못 댔다: git -C $CONFIG_ROOT log · 다음 세션이 다시 해 본다)"
    return 0
  fi
  _rbk="$HOME/.claude/backups/session-seeds-$(date +%Y%m%d-%H%M%S)"
  for _rd in $_rhere; do
    _rmoved=0; _rkept=0; _rfail=""
    # ⚠ 파이프로 먹이지 않는다 — 고리가 하위 셸에서 돌면 센 값과 PC_WIDE_FAIL 이 밖으로 안 나온다.
    while IFS= read -r _rf; do
      [ -n "$_rf" ] || continue
      _rr="${_rf#"$HOME/.claude/"}"
      # 지금 원본 나무에 있는 파일(과 그 .py 의 캐시)은 지운 이력이 있어도 다시 들인 산 파일이다 — 걷지도 세지도 않는다(두 선언이
      #   어긋난 때). deploy.ps1 `Get-SeedColumn` 이 같은 문을 쓴다
      [ -e "$CONFIG_ROOT/$_rr" ] && continue
      case "$_rr" in */__pycache__/*.pyc) _rpy="${_rr##*/}"; [ -e "$CONFIG_ROOT/${_rr%/__pycache__/*}/${_rpy%%.*}.py" ] && continue ;; esac
      _rown=""
      case "$_NL$_rgone$_NL" in *"$_NL$_rr$_NL"*) _rown=1 ;; esac
      if [ -z "$_rown" ]; then
        case "$_rr" in
          */__pycache__/*.pyc)
            _rpy="${_rr##*/}"
            case "$_NL$_rgone$_NL" in *"$_NL${_rr%/__pycache__/*}/${_rpy%%.*}.py$_NL"*) _rown=1 ;; esac ;;
        esac
      fi
      if [ -z "$_rown" ]; then
        _rkept=$((_rkept + 1))
      elif mkdir -p "$_rbk/${_rr%/*}" && mv -f "$_rf" "$_rbk/$_rr"; then
        _rmoved=$((_rmoved + 1))
      else
        _rfail="$_rr"
      fi
    done <<EOF
$(find "$HOME/.claude/$_rd" -type f 2>/dev/null)
EOF
    find "$HOME/.claude/$_rd" -depth -type d -empty -delete 2>/dev/null
    if [ -n "$_rfail" ]; then
      PC_WIDE_FAIL=1
      echo "$PROJECT_NAME: ⚠ 씨앗 — 표에서 뺀 $_rd 의 파일을 백업 자리로 못 옮겼다: $_rfail (다음 세션이 다시 해 본다)"
    elif [ "$_rkept" -gt 0 ]; then
      _rsaid=""
      [ "$_rmoved" -gt 0 ] && _rsaid=" · 우리 파일 ${_rmoved}개는 $_rbk 로 옮겼다"
      echo "$PROJECT_NAME: ⚠ 씨앗 — 표에서 뺀 $_rd 에 이 저장소 이력에 없는 파일 ${_rkept}개가 남아 폴더를 다 못 걷었다 — 보고 지우세요 ($HOME/.claude/$_rd$_rsaid)"
    else
      echo "$PROJECT_NAME: 씨앗 — 표에서 뺀 $_rd 를 홈에서 걷었다 (파일 ${_rmoved}개 · 옮긴 자리 $_rbk)"
    fi
  done
  return 0
}

# push_seed_dirs <선언파일> — 홈 씨앗 폴더(`deploy.seeds.conf` 가 든 목록)를 홈에 민다 · 견주기 판이면 다른 것을 `HOME_STALE` 에 적는다.
#   읽는 값 `CONFIG_ROOT` · `HOME_SYNC` · `PUSH_ONLY` · 쓰는 값 `HOME_STALE` · `HOME_UNMEASURED` · `PC_WIDE_FAIL`.
#   추적 파일 목록을 git 이 못 대 하나도 못 밀었으면 1 · 아니면 0
push_seed_dirs() {
  _seeds_conf="$1"
  # 사내 환경 문서와 씨앗 — 세션마다 민다. 진본은 이 저장소이고 스킬 · 형제 저장소 문서가 홈 좌표를 가리키며, 홈을
  #   진본으로 믿는 검사(`borrowed_check`)도 있다 — 홈 사본을 사람이 부르는 deploy.ps1 만 갱신하면 커밋이 쌓이는 만큼 홈만
  #   낡고, 그 검사는 낡은 판과 견준 초록을 낸다(부재보다 나쁘다).
  # 어느 폴더를 미나는 선언(`$CONFIG_ROOT/deploy.seeds.conf`)이 든다 — deploy.ps1 이 같은 줄을 읽고, `seeds/config-repo` 를
  #   일부러 안 미는 까닭도 그 머리말이 든다. 어떻게 미나(이 저장소가 추적하는 파일만 · 덮어쓰기만)는 deploy.ps1 의 같은 칸
  #   (`Get-SeedColumn`)과 같은 뜻이고,
  #   미는 폴더에서 홈에만 남은 파일은 여기서 안 지운다 — 원본 이력으로 걷는 손은 deploy.ps1 씨앗 칸 하나다(손을 둘 두면 걷는 규칙이
  #   갈린다). 표에서 뺀 폴더만은 여기서도 걷는다(`_retire_seeds` — deploy.ps1 을 안 부르는 PC · 컨테이너에도 낡은 손이 남지 않게).
  #   무엇을 안 미나는 git 이 든다(`.gitignore`) — 제외 목록을 따로 두지 않는다. 선언이 없는 저장소를
  #   위한 후퇴 목록은 없다 — 그 저장소는 위 문에서 끝난다. 목록을 여기 한 벌 더 두면 그것이 곧 손사본이다.
  # 미는 파일은 그 폴더에서 이 저장소가 추적하는 파일이다(`git ls-files`) — git 이 무시하는 런타임 기록(저장소 안에서 돌린 프록시의
  #   `proxy.log` · `*.pid`)은 안 가고, 홈의 같은 이름 파일(도는 프록시의 살아 있는 기록)도 안 덮는다. 씨앗이 폴더를 지므로
  #   (`seeds/gateway/app` · `_check/log`) 추적 목록의 뿌리 상대 경로 그대로 옮긴다. 목록은 낱개 문까지 가는 첫 폴더에서 폴더를 다
  #   아울러 한 번 묻는다(프로세스 하나) — 폴더 문이 다 「같다」를 내거나 바뀐 것만 보는 판의 목록이 씨앗 폴더를 안 건드리면 안 묻는다.
  #   못 물으면 하나도 안 민다 — 무엇이 남의 것인지 모른 채 밀면 남의 파일을 덮는다. 밀기 판이면 열쇠를 안 적게 해 다음 세션이 다시
  #   보고 판 줄도 안 적는다(안 민 판을 「깔렸다」로 적으면 판 줄을 믿는 검사가 낡은 홈과 견준다). 견주기 판이면 못 잰 것으로
  #   `HOME_UNMEASURED` 에 적는다 — 「다른 것이 없다」로 세면 부르는 쪽이 「같다」로 읽는다.
  # 문은 셋이다. 열쇠(`pc_wide_key`)가 먼저 서서, 홈이 같은 판으로 이미 맞춰졌으면 이 함수가 아예 안 불리고 그 뒤 바뀐
  #   것만 있으면 폴더 문을 건너뛰고 낱개 문이 `PUSH_ONLY` 목록 밖을 넘긴다 — 폴더 문이 도는 것은 열쇠를 못 믿는 판(표식이
  #   없다 · 판이 저장소에 없다 · 오래됐다)과 열쇠를 안 보는 설치 갈래뿐이다. 폴더 문은 폴더 한 벌을 `diff` 로 견주어 같으면
  #   고리를 통째로 아끼고, 낱개 문(`_push_file`)은 폴더 문이 「다르다」를 낼 때 정말 다른 파일만 남긴다. 정상 상태의
  #   홈은 이미 같다 — 밀 것이 없는데 매 세션 파일마다 프로세스를 띄우면 그 비용이 곧 이 칸을 걷어내자는 말이 된다.
  #   deploy.ps1 도 파일마다 해시를 견주어 같으면 복사 계획에서 뺀다 — 여기는 그 견줌을 폴더 단위로 한 벌 할 뿐이다.
  # 홈에만 남은 파일(이름이 바뀐 씨앗의 옛 사본 · 프록시의 기록)이나 저장소에만 있는 무시 파일이 있으면 `diff -rq` 가 그것도
  #   「다르다」로 세어 그 폴더는 매 세션 폴더 문을 못 지난다 — 그래도 낱개 문이 받아 실제로 밀리는 파일은 없다(느려지는 값은
  #   추적 목록 묻기 하나와 고리다 — 고리는 셸 안에서 돌아 프로세스를 안 띄운다). 산문을 읽어 「홈에만 있음」 줄만 걸러내려 들지 않는다: 그 문구는 로케일이 든다.
  _seed_dirs="$(awk '{ sub(/#.*/, ""); sub(/^[[:space:]]*/, ""); sub(/[[:space:]]*$/, ""); if (length) print }' "$_seeds_conf")"
  _seed_files=""; _seed_list=""   # 추적 목록 — 빈 값 = 아직 안 물었다 · ok · fail
  for _sd in $_seed_dirs; do
    [ -d "$CONFIG_ROOT/$_sd" ] || continue
    # 바뀐 것만 보는 판은 폴더를 안 견준다 — 목록이 곧 밀 후보라 그 폴더 아래 줄이 없으면 넘기고, 있으면 낱개 문이 목록 밖을
    #   넘긴다(폴더 견주기는 느린 파일시스템에서 폴더마다 초 단위다).
    if [ -n "$PUSH_ONLY" ]; then
      case "$PUSH_ONLY" in *"$_NL$_sd/"*) ;; *) continue ;; esac
    else
      diff -rq -x __pycache__ "$CONFIG_ROOT/$_sd" "$HOME/.claude/$_sd" >/dev/null 2>&1 && continue
    fi
    if [ -z "$_seed_list" ]; then
      # shellcheck disable=SC2086 # 폴더 목록을 낱말로 편다(위 고리와 같은 가름)
      if _seed_files="$(git -C "$CONFIG_ROOT" -c core.quotepath=false ls-files -- $_seed_dirs 2>/dev/null)"; then
        _seed_list=ok
      else
        _seed_list=fail
      fi
    fi
    [ "$_seed_list" = ok ] || break
    # ⚠ 파이프로 먹이지 않는다 — 고리가 하위 셸에서 돌면 견주기 판의 `HOME_STALE` 이 밖으로 안 나온다.
    while IFS= read -r _sr; do
      case "$_sr" in "$_sd"/*) _push_file "$CONFIG_ROOT/$_sr" "$HOME/.claude/$_sr" ;; esac
    done <<EOF
$_seed_files
EOF
  done
  if [ "$_seed_list" = fail ]; then
    if [ "$HOME_SYNC" = check ]; then
      HOME_UNMEASURED="$HOME_UNMEASURED${HOME_UNMEASURED:+ · }씨앗 · 사내 환경 문서 (추적 파일을 git 이 못 댔다: git -C $CONFIG_ROOT ls-files)"
      return 1
    fi
    PC_WIDE_FAIL=1
    echo "$PROJECT_NAME: ⚠ 씨앗 · 사내 환경 문서를 홈에 안 밀었다 — 추적 파일을 git 이 못 댔다 (git -C $CONFIG_ROOT ls-files · 다음 세션이 다시 해 본다)"
    return 1
  fi
  return 0
}

# write_seed_version — 씨앗의 판 줄을 홈에 남긴다(홈 사본이 어느 판에서 왔나). 판이 그대로면 안 쓴다. 읽는 값 `CONFIG_ROOT`
write_seed_version() {
  # ── 씨앗의 판 줄 — 홈 사본이 어느 판에서 왔나를 그 자리에 남긴다 ────────
  #    홈 사본을 진본으로 믿고 재는 자가 있다(`seeds/check/_check/borrowed_check.py` 의 `_stamp()`). 홈 뿌리는 git 나무가
  #    아니라 판을 물을 데가 없어, 이 줄이 없으면 낡은 홈과 견준 초록이 최신처럼 읽힌다. 이름은 그쪽 `VERSION_FILE` 이
  #    들고, 쓰는 자는 여기와 `deploy.ps1` 의 「씨앗의 판 줄」 칸 둘이다.
  #    민 뒤에 적어야 「그 판이 깔렸다」가 참이라 위 폴더 목록 밑에 선다. 판이 그대로면 안 쓴다 — 날짜 칸은 「이 판이
  #    홈에 깔린 날」이라, 매 세션 덮으면 그 날짜가 늘 오늘이 되어 낡음을 아무것도 말하지 않는다. 위 `diff` 는 이 줄을 안
  #    본다(견주는 자리는 `seeds/<이름>/` 안이고 이 줄은 뿌리 `seeds/` 에 산다) — 판 줄 때문에 폴더가 다시 밀리지 않는다.
  #    매 세션 프로세스 하나(`git rev-parse`)가 는다 — 그 값으로 홈이 어느 판인지 물을 데가 생긴다.
  _sv="$(git -C "$CONFIG_ROOT" rev-parse --short HEAD 2>/dev/null || true)"
  if [ -n "$_sv" ] && [ -d "$HOME/.claude/seeds" ]; then
    _svf="$HOME/.claude/seeds/.version"
    [ "$(awk 'NR==1{print $1}' "$_svf" 2>/dev/null)" = "$_sv" ] ||
      printf '%s %s\n' "$_sv" "$(date +%Y-%m-%d)" > "$_svf" 2>/dev/null || true
  fi
}

renew_teams_agent() {
  # 켜 둔 Teams 에이전트를 방금 놓은 스킬로 바꿔 띄운다 — 도는 에이전트는 뜬 때의 코드로 돌면서 글은 폴더에서 읽어, 스킬이 바뀐 채
  #   두면 둘이 어긋난다. 읽는 값 HOME_SYNC · PC_WIDE_FAIL · PUSH_ONLY(바뀐 경로 — 비면 통째 판이다) · 늘 0.
  # 켜 두었나 · 하던 일을 마치고 바꾸는 일은 부르는 명령(`adopt`)이 든다. 새로 뜰 때까지 기다리는 명령이라 배경에 두고, 훅의 파이프는
  #   다 뗀다(`install_bg` 와 같은 까닭).
  _tae="$HOME/.claude/skills/company-teams-agent/scripts/teams_ai.py"
  [ "$HOME_SYNC" = push ] && [ -z "$PC_WIDE_FAIL" ] && [ -f "$_tae" ] || return 0
  case "$PUSH_ONLY" in
    ''|*"$_NL.claude/skills/"*) ;;
    *) return 0 ;;
  esac
  ( "$PY_CMD" -X utf8 -I "$_tae" adopt ) >/dev/null 2>&1 </dev/null &
  return 0
}

refresh_code_graph() {  # refresh_code_graph <방금 띄운 당김의 끝 값 파일 · 안 띄웠으면 빈 값>
  # 이미 지어 둔 코드 그래프가 지금 코드보다 낡았으면 배경에서 다시 짓는다(나란히 있는 저장소의 것도 — 고칠 이름을 거기서도 부른다) — 코드를 처음 읽을 때 훅(shell-slip)이 그 그래프로 이웃을 붙인다.
  # 낡았나 · 한 번에 하나만 짓기는 부르는 명령(`refresh`)이 든다. 그래프가 없는 저장소에는 새로 안 짓는다. 늘 0.
  # 당김이 끝난 뒤에 견준다 — 먼저 재면 당겨 온 코드가 빠진 그래프가 이 세션 내내 남는다. 훅의 파이프는 다 뗀다(`bg_launch` 와 같은 까닭).
  _rgs="$HOME/.claude/skills/code-impact/scripts/graph.sh"
  [ -f "$PROJECT_DIR/graphify-out/graph.json" ] && [ -f "$_rgs" ] || return 0
  ( _rgn=0
    while [ -n "$1" ] && [ ! -s "$1" ] && [ "$_rgn" -lt 60 ]; do sleep 1; _rgn=$((_rgn + 1)); done
    cd "$PROJECT_DIR" && sh "$_rgs" refresh ) >/dev/null 2>&1 </dev/null &
  return 0
}

deploy_home_norms() {
  # 홈 밀기 — 읽는 값 CONFIG_ROOT · HOME_SYNC · PUSH_ONLY · 쓰는 값 HOME_STALE · HOME_UNMEASURED(견주기 판 · 못 잰 것과 그 까닭 —
  #   부르는 쪽이 비워 두고 부른다) · PC_WIDE_FAIL · 늘 0.
  # 규범 · 룰 · 에이전트 · 스킬 — 설정 저장소마다 손을 부른다. 씨앗에서 만든 동료 저장소도 그 갈 곳 표로 제 것을 댄다.
  #   아래 씨앗 칸의 문과 무관하다.
  [ -n "$CONFIG_ROOT" ] && tool_homes
  renew_teams_agent
  # ⚠ 씨앗 칸의 문은 「이 저장소가 홈 씨앗의 원본인가」 — 뿌리에 `deploy.seeds.conf` 가 있나다. 그 선언은 씨앗에 안
  #   실리는 제작자 저장소의 것이라 씨앗으로 만든 동료 저장소에는 없다. 그 PC 의 홈 씨앗은 설치기가 짐에서 깐 것이고
  #   판 줄도 설치기가 적은 그대로여야 한다 — 문 없이 돌면 밀 목록이 없는데도 판 줄을 동료 저장소의 커밋으로 덮는다.
  #   문을 못 지나면 이 칸은 아무것도 안 하고 아무 말도 안 한다. 동료가 그 파일을 두면 그 저장소가 홈 씨앗의 원본이다.
  #   deploy.ps1 의 씨앗 칸(`Get-SeedColumn`)이 같은 문을 쓴다.
  _seeds_conf="$CONFIG_ROOT/deploy.seeds.conf"
  if [ -n "$CONFIG_ROOT" ] && [ -f "$_seeds_conf" ]; then
    push_seed_dirs "$_seeds_conf" || return 0
    # 견주기 판은 여기까지다 — 아래 걷기와 판 줄은 「민 뒤에 한다」가 뜻이라 안 민 판에는 할 것이 없다.
    [ "$HOME_SYNC" = push ] || return 0
    _retire_seeds
    write_seed_version
  fi
}

. "$_body_dir/session-start/claude-picked.sh"
. "$_body_dir/session-start/mtime-over.sh"
. "$_body_dir/session-start/pc-wide-notice.sh"
. "$_body_dir/session-start/machine-line.sh"
# ── 사람에게 딸린 것 — git 신원 · 형제 저장소 · 슬러그 폴더 · 개인 키 · 홈 개인 설정 ──────
#    PC 에서만, 그리고 전역 저장소가 `personal.conf` 를 들 때만. 리모트는 저장소를 claude.ai 가 붙이고 키를 환경이 들어
#    이 칸이 통째로 조용히 지나간다. 회사 것(회사 키 · 주소 · 프록시 · 확장 · CLI)은 설치기가 자리만 보고 세우고
#    (`install.env`), 사람에게 딸린 것만 이 훅이 든다 — Claude Code 가 규격으로 보장하는 자리는 훅뿐이라, 리모트 Setup
#    script 와 설치기가 같은 한 줄(`--install`)로 선다.
#    몸통은 이름을 모른다 — 값은 전역 저장소의 `personal.conf`(git 신원 · 저장소 · 주소 꼴 · 자리)와 `secrets.env`(개인 키)가 든다.
#    가볍고 멱등인 것(git config · mkdir · 값이 같으면 건너뛰는 setx)은 매 세션(auto)도 민다 — 키가 돌면 다음 세션이 새 값을
#    심는다. 망을 타는 clone 과 자리를 재는 홈 설정 덮기는 `--install` 만.
#
# conf_get — 없으면 빈 값 · 늘 0. 부를 때마다 아무것도 스폰하지 않는다 — 파싱은 `case` 와 `${}` 로 다 된다. 앞의 공백을
#   걷고 · `이름=` 이 붙어 선 첫 줄만 들고(`이름 = 값` 은 안 든다 · 이름이 다른 이름의 앞토막인 줄도 안 든다) · 값은 첫
#   `=` 뒤 전부 · CR 은 어디 박혔든 지우고 · 꼬리 공백을 걷는다. 이름은 글자 그대로 맞춘다(선언의 이름은 다 영숫자 · 밑줄이다).
conf_get() {  # conf_get <파일> <이름> — `이름=값` 한 줄. eval 하지 않는다: 선언은 값이지 코드가 아니다
  [ -f "$1" ] || return 0
  while IFS= read -r _cgl || [ -n "$_cgl" ]; do
    while :; do case "$_cgl" in [[:space:]]*) _cgl="${_cgl#?}" ;; *) break ;; esac; done
    case "$_cgl" in "$2="*) ;; *) continue ;; esac
    _cgv="${_cgl#"$2="}"
    while :; do case "$_cgv" in *"$_CR"*) _cgv="${_cgv%%"$_CR"*}${_cgv#*"$_CR"}" ;; *) break ;; esac; done
    while :; do case "$_cgv" in *[[:space:]]) _cgv="${_cgv%?}" ;; *) break ;; esac; done
    printf '%s\n' "$_cgv"
    return 0
  done < "$1"
  return 0
}

# 자리를 가른다 — `secrets.d/*.env` 의 `#site-probe`(닿음) → `#site-path`(경로) → `#site-default`. 이름으로 안 가른다:
# DNS 는 사외에서도 사내 IP 를 풀어 준다. 답은 파일 이름(`posco` · `outside` · `home`)이고 `$_SITE`, 그 파일은 `$_SITE_FILE`,
# 그 파일의 덮기 모드(`#home-settings`)는 `$_SITE_MODE` 에 선다. `_site_meta <파일>` 은 기본 · 프로브 · 경로 · 모드를 네 줄로 낸다.
# 묻는 자가 있을 때만 잰다 — 프로브는 안 닿는 자리에서 3초를 문다. 한 번 잰 답은 들고 다시 안 잰다 — 부르는 자가 둘이다.
_site_meta() {
  awk '
    {
      line = $0
      gsub(/\r/, "", line)
      if (line ~ /^#[[:space:]]*site-default[[:space:]]*=/ && !seen_default) {
        sub(/^#[[:space:]]*site-default[[:space:]]*=[[:space:]]*/, "", line)
        defval = line; seen_default = 1
      } else if (line ~ /^#[[:space:]]*site-probe[[:space:]]*=/ && !seen_probe) {
        sub(/^#[[:space:]]*site-probe[[:space:]]*=[[:space:]]*/, "", line)
        sub(/[[:space:]]*$/, "", line)
        probe = line; seen_probe = 1
      } else if (line ~ /^#[[:space:]]*site-path[[:space:]]*=/ && !seen_path) {
        sub(/^#[[:space:]]*site-path[[:space:]]*=[[:space:]]*/, "", line)
        sub(/[[:space:]]*$/, "", line)
        path = line; seen_path = 1
      } else if (line ~ /^#[[:space:]]*home-settings[[:space:]]*=/ && !seen_mode) {
        sub(/^#[[:space:]]*home-settings[[:space:]]*=[[:space:]]*/, "", line)
        sub(/[[:space:]]*$/, "", line)
        mode = line; seen_mode = 1
      }
    }
    END {
      printf "%s\n%s\n%s\n%s\n", defval, probe, path, mode
    }
  ' "$1"
}

_site_of() {
  [ -n "$_SITE_DONE" ] && return 0
  _SITE_DONE=1
  # 이긴 파일의 모드를 그 자리에서 들고 간다 — 고른 뒤에 다시 읽으면 같은 파일을 두 번 읽는다. 그래서 후보 셋마다 짝을 둔다.
  _sf=''; _sd=''; _sp=''; _sfm=''; _sdm=''; _spm=''
  for _f in "$CONFIG_ROOT"/secrets.d/*.env; do
    [ -e "$_f" ] || continue
    _default=''; _probe=''; _path=''; _mode=''
    {
      IFS= read -r _default
      IFS= read -r _probe
      IFS= read -r _path
      IFS= read -r _mode
    } <<EOF
$(_site_meta "$_f")
EOF
    case "$_default" in *yes*) _sd="$_f"; _sdm="$_mode" ;; esac
    # 프로브는 **아직 안 이긴 자리에서만** 띄운다 — 3초를 무는 자라 한 번 이기면 그 뒤는 안 잰다.
    if [ -z "$_sf" ] && [ -n "$_probe" ]; then
      if timeout 3 bash -c "(exec 3<>/dev/tcp/${_probe%%:*}/${_probe#*:})" 2>/dev/null; then
        _sf="$_f"; _sfm="$_mode"
      fi
    fi
    if [ -z "$_sp" ] && [ -n "$_path" ] && [ -d "$_path" ]; then
      _sp="$_f"; _spm="$_mode"
    fi
  done
  # 우선순위는 **프로브 > 경로 > 기본** 이다 — 망이 답한 자리가 가장 세고, 기본은 바닥이다.
  if   [ -n "$_sf" ]; then            _SITE_MODE="$_sfm"
  elif [ -n "$_sp" ]; then _sf="$_sp"; _SITE_MODE="$_spm"
  elif [ -n "$_sd" ]; then _sf="$_sd"; _SITE_MODE="$_sdm"
  fi
  _SITE_FILE="$_sf"
  [ -n "$_sf" ] && _SITE="$(basename "$_sf" .env)"
  return 0
}

# personal_git_identity <auto|install> — git 신원과 윈도우에서 물리는 전역 git 설정을 심는다(`$1` 이 install 이면 빠진 신원을 알린다). 읽는 값 `_gn` `_ge`
personal_git_identity() {
  # git 신원 — **빈 값을 심지 않는다.** 이름을 빼먹은 채 심으면 `user.name` 이 빈 문자열로 굳고
  # 커밋이 「누가 했는지 없는」 채로 선다 — git 은 그걸 막지 않는다.
  if [ -n "$_gn" ] && [ -n "$_ge" ]; then
    [ "$(git config --global user.name 2>/dev/null)" = "$_gn" ] || git config --global user.name "$_gn"
    [ "$(git config --global user.email 2>/dev/null)" = "$_ge" ] || git config --global user.email "$_ge"
  elif [ "$1" = install ]; then
    echo "$PROJECT_NAME: ⚠ personal.conf 에 GIT_NAME · GIT_EMAIL 이 없다 — git 신원을 안 심었다"
  fi
  # 윈도우에서 물리는 것들. 바꿀 일이 있으면 이 줄들을 고친다.
  git config --global init.defaultBranch main
  # 줄끝 — 들일 때만 LF 로 누르고, 꺼낼 때는 바꾸지 않는다(input). `true` 는 체크아웃을 CRLF 로 풀어, 저장소가 LF 로
  #   못박지 않은 파일이 작업 폴더에서 CRLF 가 되고 `git apply --index` 도 LF 를 못박은 파일까지 CRLF 로 쓴다 — 배포가 같은
  #   파일을 매번 덮고 바이트로 견주는 검사가 헛돈다. `input` 은 이미 CRLF 로 풀린 작업 파일도 들일 때 LF 로 견주어
  #   「바뀌었다」로 안 세고, 새로 꺼내는 파일은 LF 로 둔다. CRLF 가 꼭 필요한 파일(`*.cmd`)은 저장소 `.gitattributes` 의
  #   `eol=crlf` 가 든다.
  git config --global core.autocrlf input
  git config --global core.longpaths true     # 260자 벽 — 깊은 나무에서 clone 이 진다
  personal_credential_helper
  git config --global pull.rebase false
}

# personal_credential_helper — 자격 도우미(credential.helper)는 아래 층에 맡기고, 어느 층에도 없을 때만 전역에 `manager` 를 심는다 · 늘 0
#   Git for Windows 의 기본 설치가 시스템 설정에 `manager`(GCM)를 둔다 — GitHub 밖의 사내 git 주소는 그것으로 선다.
#   GitHub 주소는 gh 가 든다(`gh auth setup-git` 이 전역에 `credential.https://github.com.helper` 를 빈 값 · gh 차례로 둔다).
# ⚠ 전역 `manager` 가 gh 의 칸보다 뒤에 적히면 GitHub 에서 도우미가 둘이 된다 — 빈 값은 그 앞에 읽힌 도우미만 지운다. 그러면
#   GCM 의 store 가 이긴 fetch 마다 stderr 에 오류를 찍는다. 그래서 시스템이 이미 `manager` 를 주면 전역의 `manager` 한 줄은
#   걷는다 — 그 값이 정확히 `manager` 하나일 때만이다. 사람이 고른 다른 값 · 여러 값은 둔다.
personal_credential_helper() {
  _chs=''; _chg=''; _chn=0
  while IFS=$'\t' read -r _chk _chv; do
    case "$_chk" in
      system) _chs="${_chs}[${_chv}]" ;;
      global) _chg="$_chv"; _chn=$((_chn + 1)) ;;
    esac
  done <<EOF
$(git config --show-scope --get-all credential.helper 2>/dev/null)
EOF
  if [ "$_chn" -eq 1 ] && [ "$_chg" = manager ]; then
    case "$_chs" in *'[manager]'*) git config --global --unset credential.helper '^manager$' ;; esac
  elif [ "$_chn" -eq 0 ] && [ -z "$_chs" ]; then
    git config --global credential.helper manager
  fi
  return 0
}

# personal_clone_siblings <auto|install> — `--install` 만 — 없는 형제 저장소를 받는다(`$1`). 읽는 값 `_repos` `_plain` `_url` `_root` · 내는 값 `CLONED_NOW`
personal_clone_siblings() {
  # 형제 저장소 — **없는 것만 받는다.** 당김은 각 저장소의 세션(auto)과 deploy.ps1 이 든다. `--install` 만 —
  # 망을 타고, 맨바닥 VDI 의 첫 판은 설치기가 부르는 이 갈래가 지지 세션 훅의 시간 한도가 지지 않는다.
  # 받은 나무는 당김 문의 답에 세운다(`gate_fresh_clone`) — clone 은 원격 끝을 받고 그 뒤의 당김은 뒤로 못 간다.
  if [ "$1" = install ] && [ -n "$_repos$_plain" ]; then
    if [ -z "$_url" ]; then
      echo "$PROJECT_NAME: ⚠ personal.conf 에 REPOS 는 있는데 REPO_URL 이 없다 — 어디서 받을지 모른다"
    else
      mkdir -p "$_root"
      # 첫 받기는 혼자 한다 — 자격이 아직 없는 PC 에서 같이 띄우면 로그인 창이 저장소 수만큼 한꺼번에 뜬다. 첫 받기가 서면
      #   도우미(credential.helper)에 자격이 선 것이라 나머지는 동시에 받는다 — 맨바닥 VDI 는 받기보다 파일을 푸는 쪽이 느리고
      #   저장소마다 자리가 따로라 서로 안 기댄다. 첫 받기가 지면 나머지도 하나씩 받는다(창이 겹치지 않게).
      #   동시에 받은 것의 줄은 저장소마다 모아 두었다가 차례대로 낸다 — 섞이면 어느 줄이 어느 저장소 것인지 못 읽는다.
      # ⚠ 기다리기는 띄운 것의 PID 로만 한다 — 맨 `wait` 는 이 셸이 앞서 띄운 배경 일까지 기다린다.
      # 이번 회차에 받은 저장소의 이름 — deploy.ps1 이 그 저장소를 다시 안 당긴다(`CLAUDE_CONFIG_FRESH_CLONES` · 아래 넘기는 줄).
      CLONED_NOW=''; _cone=''; _cpar=''; _cpids=''; _cwait=''
      _cdir="${TMPDIR:-/tmp}/sibling-clone-$$"
      for _r in $_repos $_plain; do
        [ -e "$_root/$_r/.git" ] && continue
        if [ -z "$_cpar" ]; then
          clone_sibling "$_r" "$_root" "$_url"
          if [ -e "$_root/$_r/.git" ]; then
            gate_fresh_clone "$_root/$_r"
            CLONED_NOW="$CLONED_NOW $_r"
            [ -z "$_cone" ] && _cpar=1
          fi
          _cone=1
          continue
        fi
        mkdir -p "$_cdir"
        clone_sibling "$_r" "$_root" "$_url" > "$_cdir/$_r" 2>&1 &
        _cpids="$_cpids $!"; _cwait="$_cwait $_r"
      done
      [ -z "$_cpids" ] || wait $_cpids
      for _r in $_cwait; do
        cat "$_cdir/$_r" 2>/dev/null
        if [ -e "$_root/$_r/.git" ]; then gate_fresh_clone "$_root/$_r"; CLONED_NOW="$CLONED_NOW $_r"; fi
      done
      [ -z "$_cwait" ] || rm -rf "$_cdir"
    fi
  fi
}

# personal_slug_folders — 저장소마다 메모리 슬러그 폴더를 짓는다. 읽는 값 `_repos` `_root`
personal_slug_folders() {
  # 슬러그 폴더 — deploy.ps1 은 폴더가 있을 때만 메모리를 민다. 슬러그는 윈도우 경로에서 파생한다(영숫자 아닌 글자가
  #   전부 `-`). `cygpath` 는 루트에 한 번만 부른다 — 영숫자 아닌 글자가 전부 `-` 가 되니 루트의 슬러그 + `-`(구분자 `\`
  #   가 바뀐 것) + 이름의 슬러그로 이어붙임이 선다.
  # ⚠ 글자로 센다 — bash 의 `${//}` 는 로케일을 타서, 맨 로케일에서는 한글 한 자가 대시 여럿이 되어 슬러그가 통째로
  #   어긋나고 메모리가 조용히 안 깔린다. 그래서 셸 제 `LC_ALL` 을 `C.UTF-8` 로 세운다(bash 는 `LC_ALL` 대입에서 곧바로
  #   setlocale 을 부른다). 빌린 뒤 돌려준다 — 안 돌려주면 뒤따르는 걸음의 정렬 · 메시지가 말없이 딴 로케일에서 선다.
  _olc="${LC_ALL+x}"; _olcv="${LC_ALL:-}"; LC_ALL=C.UTF-8
  _rw="$(cygpath -w "$_root" 2>/dev/null || printf '%s' "$_root")"
  _rs="${_rw//[^A-Za-z0-9]/-}"
  for _r in $_repos; do
    _pp="$HOME/.claude/projects/$_rs-${_r//[^A-Za-z0-9]/-}"
    [ -d "$_pp" ] || mkdir -p "$_pp" 2>/dev/null || true
  done
  # 전역 층 — 저장소들을 담은 폴더
  [ -d "$HOME/.claude/projects/$_rs" ] || mkdir -p "$HOME/.claude/projects/$_rs" 2>/dev/null || true
  if [ -n "$_olc" ]; then LC_ALL="$_olcv"; else unset LC_ALL; fi
}

# personal_secret_keys <auto|install> — `secrets.env` 를 사용자 환경변수로 심는다(`$1`). 읽는 값 `CONFIG_ROOT`
personal_secret_keys() {
  # 개인 키 — `secrets.env` 를 사용자 환경변수로. 값이 같으면 건너뛰고, 빈 값은 안 심는다(심으면 부재가 「있다」로
  #   뒤집힌다). 평문이다 — 저장소가 private 인 것이 유일한 울타리다.
  # 이 셸에도 심는다 — setx 는 새로 뜨는 프로세스부터 걸려서, 안 심으면 뒤따르는 deploy 와 그것이 부르는 도구(`gh` 등)가
  #   방금 넣은 키를 못 본다.
  # 이 고리는 줄마다 아무것도 스폰하지 않는다 — 윈도우는 프로세스가 비싸, 줄마다 `printf | tr | sed` 를 띄우면 값 몇을
  #   심으려고 백 번을 넘게 띄운다. 파싱은 `case` 와 `${}` 로 다 되고, 버릴 줄은 다듬기 전에 버린다.
  # 자리를 타는 이름이 섞여 있다 — 바로 위에 `#only = <자리>,<자리>` 를 단 줄은 거기서만 심는다(`GOOGLE_API_KEY` 는
  #   사내에서 회사 키를 제친다). 넣는 기준은 「여기서 쓰나」가 아니라 「저쪽에서 해로운가」이고, 그 자는
  #   `docs/sites-and-keys.md` 가 든다. auto 세션은 그 줄을 아예 안 본다 — 자리를 재려면 프로브가 3초를 무는데 심는 일은
  #   `--install` 이 한다. 안 심을 뿐 걷지는 않는다 — 이미 심긴 값을 걷는 자는 없다.
  if [ -f "$CONFIG_ROOT/secrets.env" ]; then
    _only=''
    while IFS= read -r _line || [ -n "$_line" ]; do
      case "$_line" in
        '#'*only*=*) _only="${_line#*=}"                        # 바로 다음 이름 한 줄에만 걸린다
                     while :; do case "$_only" in ' '*|"$_TAB"*) _only="${_only#?}" ;; *) break ;; esac; done
                     while :; do case "$_only" in *' '|*"$_TAB"|*"$_CR") _only="${_only%?}" ;; *) break ;; esac; done
                     continue ;;
        ''|'#'*)     continue ;;                 # CRLF 인 빈 줄은 CR 만 남아 아래 *=* 에서 걸린다
      esac
      case "$_line" in *=*) ;; *) continue ;; esac
      while :; do                                    # 꼬리의 CR·공백·탭을 걷는다 — sed 없이
        case "$_line" in *' '|*"$_TAB"|*"$_CR") _line="${_line%?}" ;; *) break ;; esac
      done
      _k="${_line%%=*}"; _v="${_line#*=}"
      if [ -n "$_only" ]; then                   # 바로 위 줄이 자리를 걸었다 — 쓰고 비운다
        _o="$_only"; _only=''
        [ "$1" = install ] || continue
        _site_of
        case ",$_o," in
          *",$_SITE,"*) ;;
          *) echo "$PROJECT_NAME: $_k — 안 심는다 (자리가 ${_SITE:-모름} · 이 이름은 $_o 에서만 산다)"
             continue ;;
        esac
      fi
      if [ -z "$_v" ]; then
        [ "$1" = install ] && echo "$PROJECT_NAME: ⚠ $_k — 비었다 (secrets.env 에 값을 넣고 커밋할 것)"
        continue
      fi
      [ "${!_k:-}" = "$_v" ] && continue
      if setx "$_k" "$_v" >/dev/null 2>&1; then
        export "$_k=$_v"; echo "$PROJECT_NAME: $_k — 심었다"
      else
        echo "$PROJECT_NAME: ⚠ $_k 심기 실패 (값이 1024자를 넘나 본다)"
      fi
    done < "$CONFIG_ROOT/secrets.env"
  fi
}

deploy_personal() {   # deploy_personal auto|install
  [ "$OS" = windows ] || return 0
  [ -n "$CONFIG_ROOT" ] && [ -f "$CONFIG_ROOT/personal.conf" ] || return 0
  _bc="$CONFIG_ROOT/personal.conf"
  _gn="$(conf_get "$_bc" GIT_NAME)"; _ge="$(conf_get "$_bc" GIT_EMAIL)"
  _repos="$(conf_get "$_bc" REPOS)"; _url="$(conf_get "$_bc" REPO_URL)"
  # 게이트 없는 저장소 — 받기 · 당기기는 `REPOS` 와 같고, 게이트 · 훅 사본 · 메모리는 `REPOS` 만 읽어 여기엔 안 놓인다.
  _plain="$(conf_get "$_bc" REPOS_PLAIN)"
  # `$HOME` 을 값에 쓸 수 있게 한 자리만 펴 준다 — 통째로 eval 하지 않는 대신이다.
  _root="$(conf_get "$_bc" ROOT)"; _root="$(printf '%s' "$_root" | sed "s|\$HOME|$HOME|g;s|^~|$HOME|")"
  [ -n "$_root" ] || _root="$HOME/repos"

  personal_git_identity "$1"
  personal_clone_siblings "$1"
  personal_slug_folders
  personal_secret_keys "$1"

  home_settings_seed "$1"
}

. "$_body_dir/session-start/home-settings-seed.sh"
. "$_body_dir/session-start/main-worktree.sh"
. "$_body_dir/session-start/dir-of.sh"
. "$_body_dir/session-start/git-dirs.sh"
# ── 전역 SessionStart 훅을 홈에 심는다 — 심는 명령(`home_hook_cmd`) · 그 루트 · 우리 꼴 · 심기(`plant_session_state`) ──
#    저장소 훅은 세션 루트가 그 저장소일 때만 걸린다. 그 밖에서 연 세션 — 저장소들을 담은 폴더(전역 층 · deploy 가
#    `[memory:global]` 로 슬러그까지 두는 자리)나 홈 — 은 아무 훅도 안 건다. 세션마다 auto 를 다시 걸 자는 홈 훅뿐이다.
#    심는 명령은 익명이다 — 저장소 이름을 모르고 작업 루트만 든다.
#    「훅이 심겼나」와 「도구가 갖춰졌나」는 다른 명제라 심기는 설치 걸음과 따로 선다 — 지문이 맞는 세션은 설치를
#    통째로 건너뛰고 deploy.ps1 도 꺼진 검사가 있을 때만 `--install` 을 계획하므로, 한 갈래에 묶으면 도구가 멀쩡한
#    기계에서 훅만 걷힐 때 다시 심을 자가 없다. 심기는 명시한 설치(`--install`)와 심기만(`--plant`)이 부른다.
#    ⚠ 해석기는 OS 가 정한다 — 윈도우는 `python`, 리눅스는 `python3`(준비 단계의 PY_CMD). 윈도우에서 `python3` 는 스토어로
#      보내는 껍데기라 `command -v` 로 물으면 「있다」가 나오고 부르면 49 로 죽는다 — 존재로 물으면 심기가 조용히 진다.
#      그래서 불러 보고 가른다(심기는 지면 말하고, 재기 `home_hook_planted` 는 `py_num` 으로 먼저 묻는다).
#    실패는 stdout 으로 말한다 — 기록 파일에 적으면 「파일을 열어 보라」는 말은 안 열린다.
#
. "$_body_dir/session-start/home-hook-root.sh"
. "$_body_dir/session-start/global-kind.sh"
. "$_body_dir/session-start/kind-here.sh"
. "$_body_dir/session-start/global-conf-list.sh"
. "$_body_dir/session-start/upper-one.sh"
. "$_body_dir/session-start/canon-path.sh"
. "$_body_dir/session-start/global-fingerprint.sh"
. "$_body_dir/session-start/plant-session-state.sh"
. "$_body_dir/session-start/home-hook-planted.sh"
. "$_body_dir/session-start/wire-python-path.sh"
. "$_body_dir/session-start/node-home-dir.sh"
. "$_body_dir/session-start/global-rule-reason.sh"
. "$_body_dir/session-start/git-why.sh"
. "$_body_dir/session-start/pull-due.sh"
. "$_body_dir/session-start/bg-fail-report.sh"
. "$_body_dir/session-start/fetch-main.sh"
# ── 기계에 하나씩 — 저장소 걸음이 동시에 돌 때(deploy.ps1) npm 캐시를 같이 쓰는 `npm ci` 를 겹치지 않게 ──
#    윈도우의 npm 캐시는 두 프로세스가 같이 쓰면 이름 바꾸기에서 EPERM 으로 진다. 자물쇠는 홈의 파일 하나이고 적힌 PID 가
#    살아 있는 동안만 선다 — 죽은 자물쇠는 걷고 잡는다(`install_bg` 와 같은 결). 비어 있는 자물쇠는 막 잡히는 중이라 안 걷는다.
#    기다림에 끝을 둔다 — 넘기면 안 잡고 간다. 막을 것은 드문 겹침이고, 영영 서는 쪽이 더 나쁘다.
NPM_CI_LOCK="$HOME/.claude/npm-ci.lock"
NPM_CI_LOCK_WAIT=900   # 초 — 맨바닥 VDI 에서 저장소 하나의 `npm ci` 가 걸리는 시간의 몇 배
npm_ci_lock() {  # 늘 0 · 잡았으면 NPM_CI_LOCKED=1
  NPM_CI_LOCKED=''; _nlw=$SECONDS
  # ⚠ 적는 PID 는 부르는 셸의 `$BASHPID` 다 — 세션(auto)의 설치는 `install_bg` 의 배경 서브셸에서 도는데 거기서 `$$` 는 곧
  #   끝나는 부모 훅이라, 쥔 자물쇠가 죽은 것으로 보여 다른 설치가 걷어 간다(`install_bg` 가 제 자물쇠를 고쳐 쓰는 까닭과 같다).
  #   아래 `( … )` 안에서 읽으면 그 짧은 서브셸의 PID 라 여기서 받아 둔다.
  _nlme=$BASHPID
  while :; do
    if ( set -C; printf '%s\n' "$_nlme" > "$NPM_CI_LOCK" ) 2>/dev/null; then NPM_CI_LOCKED=1; return 0; fi
    # 자물쇠가 없는데 못 만들었으면 자리 · 권한 탓이다(`~/.claude` 가 없는 컨테이너 등) — 기다려도 안 풀리니 안 잡고 간다.
    [ -e "$NPM_CI_LOCK" ] || return 0
    _nlp="$(cat "$NPM_CI_LOCK" 2>/dev/null)"
    if [ -n "$_nlp" ] && ! kill -0 "$_nlp" 2>/dev/null; then rm -f "$NPM_CI_LOCK"; continue; fi
    [ $((SECONDS - _nlw)) -lt "$NPM_CI_LOCK_WAIT" ] || return 0
    sleep 1
  done
}
npm_ci_unlock() { [ -z "$NPM_CI_LOCKED" ] || rm -f "$NPM_CI_LOCK"; NPM_CI_LOCKED=''; return 0; }

. "$_body_dir/session-start/clone-sibling.sh"
. "$_body_dir/session-start/adopt-sibling.sh"
. "$_body_dir/session-start/install-step.sh"
. "$_body_dir/session-start/install-bg.sh"
. "$_body_dir/session-start/gate-flush.sh"
. "$_body_dir/session-start/global-run-put.sh"
# ── 설치 걸음이 이 프로세스에서 「이 저장소에서 닿나」를 이미 물었나 — 저장소 도구의 인용 ──
#    배선 걸음(`wire_tool`)은 정션을 걸기 앞뒤로 `node-resolvable` 을 이 저장소에서 묻는다 — 진단의 `probe_reach` 와 같은
#    명령이다. 그 답이 참이었으면 진단은 닿나를 다시 안 묻고 이 기록을 인용한다.
#    기록은 파일이 아니라 이 셸의 변수다 — 설치 걸음과 진단이 한 프로세스에서 돌아(`--install`) 다른 실행에서 올 길이 없다.
#    처음 값은 「해석기와 처음 값」 단계가 비운다 — 환경에서 같은 이름이 들어와도 인용이 안 선다. `--check` 는 설치 걸음을
#    안 돌아 기록이 늘 비고, 그래서 늘 묻는다.
#    ⚠ 참만 적는다 — 거짓을 적으면 진단이 안 선 도구를 「확인했다」로 읽는다.
#    선언 파일 · 이름 · 프로브 갈래 · 대상을 다 견준다 — 배선 걸음은 선언의 프로브 갈래와 무관하게 `node-resolvable` 을
#    묻는다. 선언이 딴 갈래면 딴 명제라 인용이 안 선다(같은 이름이 두 선언에서 딴 갈래로 서는 저장소도 있다). 판은 인용하지
#    않는다 — 배선 걸음은 닿나만 물었고, 판(`probe_pin`)은 진단이 묻는다.
repo_verified_put() {  # repo_verified_put <선언파일> <이름> <probe> <probe-target>
  REPO_VERIFIED="$REPO_VERIFIED$1$_TAB$2$_TAB$3$_TAB$4$_NL"
}
repo_verified() {  # repo_verified <선언파일> <이름> <probe> <probe-target> — 0 이면 인용한다
  # 줄째로 견준다 — 줄 앞뒤에 줄바꿈을 붙여, 긴 줄의 꼬리가 짧은 줄로 읽히지 않게 한다.
  case "$_NL$REPO_VERIFIED" in
    *"$_NL$1$_TAB$2$_TAB$3$_TAB$4$_NL"*) return 0 ;;
  esac
  return 1
}

render_decl() {  # render_decl <선언파일> <층라벨>
  for _name in $(decl_sections "$1"); do
    # on-demand · install 도 여기서 같이 읽는다 — 같은 조회가 이미 그 절을 읽고 있어 키 한 칸을 더 받는 값이 0 이다.
    #   아래서 따로 물으면 프로세스 하나가 도구마다 더 뜬다.
    _probe=''; _target=''; _by=''; _ondemand=''; _inst=''
    decl_pick_v "$1" "$_name" probe probe-target called-by on-demand install
    _probe="${_dpv[0]:-}"; _target="${_dpv[1]:-}"; _by="${_dpv[2]:-}"; _ondemand="${_dpv[3]:-}"; _inst="${_dpv[4]:-}"
    # 판 일치 갈래는 저장소 venv 를 잰다 — venv 가 안 서는 저장소(`requirements.txt` 없음)에는 잴 것이 없어 안 그린다.
    #   전역 선언의 것은 저장소 선언이 같은 갈래를 두면 그쪽이 venv 의 판을 정하므로(「파이썬 축」) 안 그린다 — 그리면
    #   저장소 판으로 선 venv 를 전역 판으로 재는 헛빨강이 선다.
    if [ "$_probe" = python-version ]; then
      [ -f "$PROJECT_DIR/requirements.txt" ] || continue
      if [ "$1" = "$GCONF" ]; then
        for _rpn in $(decl_sections "$PCONF"); do
          [ "$(decl_get "$PCONF" "$_rpn" probe)" = python-version ] && continue 2
        done
      fi
    fi
    # 까는 걸음의 이름 — project-axis 도구는 이 이름으로 실패가 남는다 (why 곁주석). `try` 가
    # 적는 그 이름 그대로여야 한다 — 갈리면 사유가 또 안 붙는다.
    case "$_probe" in
      exec-npm-bin)      _step="노드 의존성" ;;
      python-importable) _step="파이썬 의존성" ;;
      *)                 _step="" ;;
    esac
    # `pin_mismatch` 는 판정 앞에서 부르지 않는다 — 그 안에서 `npm root -g` + `node` 가 도는데, 통과할 도구에도 그 쌍이
    #   돌면 세션마다 도구 수만큼 곱해진다.
    # 인용이 프로브 앞에 선다 — 이기면 프로브를 안 띄운다. 문 셋(표식 · 이름+대상 · 같은 표식)은 `global_verified` 가 들고,
    #   표식이 없는 자리에서는 첫 문에서 바로 진다. 설치 걸음이 이 프로세스에서 닿나를 이미 물었으면(`repo_verified`) 판만
    #   묻는다 — 기록이 없으면 둘 다 묻는다. 어느 쪽이든 지면 아래 갈래가 같은 줄을 낸다.
    _cited=''
    repo_verified "$1" "$_name" "$_probe" "$_target" && _cited=' — 설치 걸음이 이 실행에서 확인했다'
    if global_verified "$1" "$_name" "$_target"; then
      gate "$_name" ok "$_by ($2) — 전역 걸음이 이 실행에서 확인했다"
    elif { [ -n "$_cited" ] && probe_pin "$1" "$_name"; } ||
         { [ -z "$_cited" ] && probe_decl "$1" "$_name"; }; then
      _shape="$(pin_shape "$1" "$_name")"
      if [ -n "$_shape" ]; then gate "$_name" ok-partial "$_by ($2)$_cited — $_shape"
      else                      gate "$_name" ok "$_by ($2)$_cited"; fi
    elif _pin="$(pin_mismatch "$1" "$_name")"; [ -n "$_pin" ]; then
      gate "$_name" off "$_by ($2) — $_pin$(why "$_name" "$_step")"
    elif [ "$_probe" = node-resolvable ] && npm_root_g && [ -d "$NPM_ROOT_G/$_target" ]; then
      gate "$_name" off "$_by ($2) — 깔렸는데 프로브가 못 찾는다: 배선이 끊겼다$(why "$_name" "$_step")"
    elif [ "$_ondemand" = yes ]; then
      # 선언이 「필요할 때 깐다」로 둔 도구 — 부재가 이 저장소의 검사를 끄는 것이 아니다
      gate "$_name" aside "$_by ($2) — 안 닿는다 · 필요할 때 깐다 (on-demand)"
    elif ! kind_here "$_inst"; then
      # 이 자리에서 못 타는 설치법 — 깔 손이 없으니 꺼진 검사로 안 센다(`kind_here` 곁말)
      gate "$_name" aside "$_by ($2) — 안 닿는다 · 이 자리($OS)에서는 안 깐다 (설치법 $_inst)"
    elif global_kind "$_inst" && global_run_has "$GDOWNED" "$_name" "$_target"; then
      # 전역 걸음이 이 실행에서 이미 ❌ 로 내고 실패로 셌다 — 전역형 도구는 기계에 하나라 그 실패는 전역 걸음의 몫이다. 저장소마다
      #   또 세면 한 고장이 저장소 수만큼 「저장소 설치가 오류로 끝났다」가 된다.
      #   저장소의 프로브가 진 뒤에만 인용한다 — 저장소 안의 길로 서는 도구를 안 선 것으로 찍지 않는다.
      gate "$_name" held "$_by ($2) — 안 닿는다 · 전역 걸음이 이 실행에서 이미 ❌ 로 냈다 — 이 저장소의 꺼진 검사로는 안 센다$(why "$_name" "$_step")"
    else
      gate "$_name" off "$_by ($2) — 안 닿는다$(why "$_name" "$_step")"
    fi
  done
}

# home_hook_gate <재는 자의 종료 값> <낡은 항목의 루트(줄마다)> — 재는 자(`home_hook_planted`)의 답을 진단 줄 하나로 낸다.
#   낡은 항목은 이 루트의 것(명령 글자만 옛 꼴이다 — 몸통이 명령을 바꾼 뒤 아직 설치가 안 돌았다)과 딴 루트의 것으로 갈라 댄다.
#   견주기 전에 그 루트를 `home_hook_root` 의 꼴로 굳힌다 — 굳히기 전에 심긴 `/c/…` 도 같은 루트다.
home_hook_gate() {
  _hgh="$(home_hook_root)"; _hgsame=""; _hgother=""
  while IFS= read -r _hgr; do
    [ -n "$_hgr" ] || continue
    if [ "$(SIBLING_BASE="$_hgr"; home_hook_root)" = "$_hgh" ]; then _hgsame=1; else _hgother="$_hgother $_hgr"; fi
  done <<< "$2"
  _hgother="${_hgother# }"
  case "$1" in
    0) gate "홈 훅" ok  "심겼다 — 저장소 밖(전역 층·홈)에서 연 세션도 auto 가 선다" ;;
    1) if [ -n "$_hgsame" ]; then
         gate "홈 훅" off "이 루트($_hgh)로 심긴 항목이 옛 판의 명령이다${_hgother:+ — 딴 루트에도 심겨 있다: $_hgother}. 다음 설치(설치기 · 로그온 자동 실행의 --install)가 지금 명령으로 갈아 심는다"
       elif [ -n "$_hgother" ]; then
         gate "홈 훅" off "이 루트($_hgh)로는 안 심겼다 — 딴 루트만 심겨 있다: $_hgother. 저장소를 옮겼으면 다음 설치(설치기 · 로그온 자동 실행의 --install)가 이 루트로 심는다"
       else
         gate "홈 훅" off "안 심겼다 — 저장소 밖에서 연 세션은 아무 훅도 안 건다. 다음 설치(설치기 · 로그온 자동 실행의 --install)가 심는다"
       fi ;;
    2) gate "홈 훅" off "**못 잼** — $PY_CMD 를 못 부른다(윈도우면 스토어 껍데기다). 심기도 같은 가드에서 진다" ;;
    3) gate "홈 훅" off "이 루트로는 심겼는데 **낡은 항목이 남아 있다**: $(printf '%s' "$2" | tr '\n' ' ') — 그 루트의 저장소를 세션마다 헛돈다. ~/.claude/settings.json 에서 그 항목을 지운다" ;;
  esac
}

#endregion 라이브러리

# ══ 단계 · 당김 문 답 — pull-target 만 ════════════════════════
#    층 — 없음(묻는 갈래). 쓰는 것은 판정 한 줄(`.git/claude-pull-target.last`)뿐이다
#    하는 일 — 이미 받아 온 `<원격>/main` 을 놓고 당김이 어디서 멈출지를 세션 당김과 같은 자(`_pull_target`)로 정해, 병합할
#      커밋의 온전한 sha 한 줄을 내고 0 으로 끝난다. PowerShell 의 당김(deploy.ps1 · 부팅 라인)이 fetch 뒤 · merge 앞에서
#      부른다 — 손에 묻고 답을 재고 판정을 적는 규칙이 여기 한 벌이라, 같은 원격을 당기는 자리가 다 같은 커밋에서 선다
#    앞에서 받는 것 — 부름의 `PT_REPO` · `PT_REMOTE`
#    안 하는 것 — fetch · merge(부른 쪽이 한다) · 준비 단계부터의 모든 것(상태 파일 · 파이썬 · 알림 줄)
#    ⚠ 준비 단계 앞에 선다 — 준비 단계는 stdout 에 알림 줄을 낼 수 있는데, 부른 쪽은 stdout 을 통째로 병합할 커밋으로 읽는다.
#    못 답하면(저장소 · `<원격>/main` 을 못 읽는다) 까닭을 stderr 한 줄로 내고 2 다 — 부른 쪽은 그때 원격 끝으로 간다.
#    빈 저장소 인자는 여기서 막는다 — `git -C ""` 는 지금 폴더를 저장소로 읽는다.
stage_pull_target() {
if [ "$MODE" = pull-target ]; then
  if [ -z "$PT_REPO" ] || [ -z "$PT_REMOTE" ] ||
     ! _ptg="$(git -C "$PT_REPO" rev-parse --absolute-git-dir 2>/dev/null)"; then
    printf '세션 훅: --pull-target — 저장소 「%s」 를 못 읽는다(원격 「%s」) — 아무것도 안 하고 끝낸다\n' "$PT_REPO" "$PT_REMOTE" >&2
    exit 2
  fi
  _pto="$(_pull_target "$PT_REPO" "$PT_REMOTE" "$_ptg")"
  # 원격 끝을 못 읽은 판은 sha 가 아니라 `<원격>/main` 이름이 온다(`_pull_target` 머리말)
  case "$_pto" in
    ''|*[!0-9a-f]*) printf '세션 훅: --pull-target — %s 에서 %s/main 을 못 읽는다(fetch 뒤에 부른다)\n' "$PT_REPO" "$PT_REMOTE" >&2
                    exit 2 ;;
  esac
  printf '%s\n' "$_pto"
  exit 0
fi
}
stage_pull_target

# ══ 단계 · 감싼 사본 되돌리기 — clear-drm 만 ════════════════════════
#    층 — 없음(당김을 돕는 갈래). 쓰는 것은 백업 자리와 되돌린 작업 파일뿐이다
#    하는 일 — 병합할 커밋을 놓고 빨리감기를 막는 파일이 다 DRM 이 감싼 사본이면 백업하고 되돌린다(`clear_drm_wrapped`).
#      PowerShell 의 당김(deploy.ps1)과 설치기의 설정 저장소 당김이 merge 앞에서 부른다 — 판정이 여기 한 벌이라, 두 당김이
#      같은 파일을 같은 까닭으로 되돌린다
#    앞에서 받는 것 — 부름의 `CD_REPO` · `CD_TARGET`
#    안 하는 것 — fetch · merge(부른 쪽이 한다) · 준비 단계부터의 모든 것(상태 파일 · 파이썬 · 알림 줄)
#    ⚠ 준비 단계 앞에 선다 — 준비 단계는 stdout 에 알림 줄을 낼 수 있는데, 부른 쪽은 stdout 을 되돌린 파일의 줄로 읽는다.
#    빈 저장소 인자는 여기서 막는다 — `git -C ""` 는 지금 폴더를 저장소로 읽는다.
if [ "$MODE" = clear-drm ]; then
  if [ -z "$CD_REPO" ] || [ -z "$CD_TARGET" ] || ! git -C "$CD_REPO" rev-parse --git-dir >/dev/null 2>&1; then
    printf '세션 훅: --clear-drm — 저장소 「%s」 를 못 읽는다(병합할 커밋 「%s」) — 아무것도 안 하고 끝낸다\n' "$CD_REPO" "$CD_TARGET" >&2
    exit 2
  fi
  clear_drm_wrapped "$CD_REPO" "$CD_TARGET"
  exit $?
fi

# ══ 단계 · 준비 — 모든 갈래 ════════════════════════
#    층 — 없음(준비). 뒤 단계가 읽을 자리와 값을 세운다
#    하는 일 — 기계 상태 파일 자리(`install-*`)를 세우고 옛 이름(`bootstrap-*`)을 옮긴다. 선언이 하나도 없으면 한 줄
#      알린다. 형제가 서는 자리(`SIBLING_BASE`) · 설정 저장소 자리(`CONFIG_ROOT` — 저장소의 경로 스크립트를 먼저
#      읽는다) · 이 실행이 PC 전체 일을 맡나(`PC_WIDE`) · 기계(`OS` · `PY_CMD` · `VENV_BIN`)를 정한다
#    앞에서 받는 것 — 부름의 `MODE` · `PROJECT_DIR` · `PROJECT_NAME`
#    안 하는 것 — 깔기 · 홈 밀기 · 망. 쓰는 것은 옛 상태 파일의 이름 옮기기뿐이다
set_state_paths() {
VENV="$PROJECT_DIR/.venv"
FAILS="$PROJECT_DIR/.claude/install-fail"
# 전역 갈래의 실패는 기계 한 자리에 적는다 — 저장소 파일에 적으면 그 저장소를 여는 세션만 사유를 보고, 같은 도구가
# 꺼진 형제의 진단에는 ❌ 만 서고 까닭이 영영 안 붙는다.
GFAILS="$HOME/.claude/install-global-fail"
GCONF="$PROJECT_DIR/.claude/tools.global.conf"
PCONF="$PROJECT_DIR/.claude/tools.conf"
STAMP="$PROJECT_DIR/.claude/install-stamp"   # 기계 상태 — install-fail 과 같은 자리, 커밋 안 한다
GSTAMP="$HOME/.claude/install-global-stamp"  # 전역형 선언의 지문 — 저장소가 아니라 기계 하나다
# 전역 걸음이 이번 실행에서 ✅ 로 낸 도구들의 명부. 쓰는 자는 `install_global`, 읽는 자는 진단의 `global_verified` —
# 둘 다 이 한 자리를 가리킨다.
GVERIFIED="$HOME/.claude/install-global-verified"
# 같은 실행에서 ❌ 로 낸 도구들의 명부. 쓰는 자는 `install_global`, 읽는 자는 진단의 `render_decl` 이다.
GDOWNED="$HOME/.claude/install-global-down"
FRESH="$PROJECT_DIR/.claude/install-upgraded"  # 마지막으로 도구의 새 판을 견준 날. 같은 자리, 커밋 안 한다
UPGRADE_DAYS=7                                   # 그 뒤로 이만큼 지나면 한 번 견주고 새 판만 받는다
}
set_state_paths

# ── 옛 이름에서 옮긴다 — 상태 파일의 옛 이름 `bootstrap-*` 를 `install-*` 로 ─────────────────────────────────────────────
#    이름만 갈면 이미 깐 기계의 도장이 통째로 사라져 저장소마다 한 번씩 다시 깐다 — 그래서 옛 이름이 있고 새 이름이 없을
#    때만 옮긴다(`[ -e ]` 는 내장이라 스폰이 없고, `mv` 는 옛 파일을 든 기계에서 한 번만 돈다). 새 이름이 이미 서 있으면
#    안 덮는다 — 지금 값이 옛 값보다 새 것이다.
#    걷는 조건 — 옛 이름이 어느 기계에도 안 남았다고 사람이 판정하는 날 이 칸을 통째로 지운다(모든 기계가 이 줄을
#    밟았는지는 여기서 알 길이 없다).
_migrate_name "$PROJECT_DIR/.claude/bootstrap-fail"          "$FAILS"
_migrate_name "$PROJECT_DIR/.claude/bootstrap-stamp"         "$STAMP"
_migrate_name "$PROJECT_DIR/.claude/bootstrap-upgraded"      "$FRESH"
_migrate_name "$HOME/.claude/bootstrap-global-fail"          "$GFAILS"
_migrate_name "$HOME/.claude/bootstrap-global-stamp"         "$GSTAMP"
unset -f _migrate_name

# 선언이 하나도 없으면 깔 것을 못 찾은 것이다 — 빈 지문은 「선언이 없다」와 「자리를 잘못 봤다」를 구별하지 못해 엉뚱한
#   자리에서도 완료 도장이 찍힌다. 막지는 않고 자리를 말하고 간다(선언 없는 저장소도 정당하다).
#   `--needs-install` 은 이 줄을 안 낸다 — 그 갈래의 답은 기계가 읽는 한 줄이라 다른 줄이 섞이면 사유가 밀린다(이 말이
#   필요한 사람은 세션 · 설치 화면에서 듣는다). `--plant` 도 안 낸다 — 저장소를 깔러 온 갈래가 아니다.
[ "$MODE" = needs-install ] || [ "$MODE" = plant ] ||
[ -e "$PROJECT_DIR/requirements.txt" ] || [ -e "$PROJECT_DIR/package-lock.json" ] ||
[ -e "$GCONF" ] || [ -e "$PCONF" ] ||
  echo "$PROJECT_NAME: ⚠ 선언이 하나도 없다(requirements.txt · package-lock.json · tools*.conf) — $PROJECT_DIR 를 저장소로 보고 있다. 자리가 맞나 본다."

# 형제가 서는 자리 — 이 저장소 본 작업 폴더의 부모(`main_worktree_v`). 아래 설정 저장소 후보 · 작업 루트(`home_hook_root`) ·
# 리눅스의 붙은 저장소 훑기가 다 이 값을 읽는다 — 묻는 것은 한 번이고, 성한 꼴이면 `.git` 을 읽을 뿐 아무것도 안 띄운다.
SIBLING_BASE=""; main_worktree_v "$PROJECT_DIR"; MAIN_DIR="$_mwv"; _dir_of "$_mwv"; SIBLING_BASE="$_dir"
find_config_root() {
# claude-config 가 어디 붙었나 — 커밋 게이트와 같은 자리(.githooks 의 경로 스크립트)를 본다.
# 그 스크립트가 없거나 못 찾은 저장소(작업 트리를 모르는 옛 배포본 포함)는 아래서 직접 짚는다 — 후보 차례도 그 스크립트와 같다(자기 자신 →
# 형제 → /workspace → $HOME). 차례가 갈리면 두 자리가 있는 PC 에서 게이트와 진단이 서로 다른 설정 저장소를 본다.
CONFIG_ROOT=""; ADR_GEN=""; GATES_HOME=""
[ -f "$PROJECT_DIR/.githooks/claude-config-path.sh" ] &&
  . "$PROJECT_DIR/.githooks/claude-config-path.sh"
if [ -z "$CONFIG_ROOT" ]; then
  for _c in "$PROJECT_DIR" "$SIBLING_BASE/claude-config" "$SIBLING_BASE"/*/ /workspace/claude-config /workspace/*/ "$HOME/claude-config"; do
    _c="${_c%/}"
    [ -f "$_c/deploy.ps1" ] && [ -d "$_c/memory" ] && { CONFIG_ROOT="$_c"; break; }
  done
fi

}
find_config_root

# ── 이 실행이 PC 전체 일을 맡나 ─────────────────────────────
#    PC 전체 일 — 홈에 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록 · 씨앗 밀기 · 개인 설정(git 전역 설정 · 키) · 홈 훅과
#    신뢰 목록 심기 · 전역 도구 선언 대조. 저장소가 몇이든 PC 에 한 번이면 되는 일이다.
#    맡는 자리는 넷이다 — 로그인 자동 실행(`deploy.ps1` → `--install`) · 설정 저장소를 연 세션 · 저장소 밖에서 연 세션(홈
#    훅이 설정 저장소 훅을 부른다) · 리모트 설정 스크립트(`--install`). 형제 저장소를 연 세션(auto)은 안 맡는다 — 그 저장소
#    일만 하고, 맡는 자리가 오래 안 돌았거나 홈 파일이 설정 저장소와 다르면 알리기만 한다(`pc_wide_notice`).
#    명시한 `--install` 은 어느 저장소에서 불려도 맡는다 — 위 넷 가운데 셋이 그 입구로 들어온다. 하나만 빠진다 — 바깥
#    `--install` 이 부른 deploy.ps1 의 저장소 고리 안(아래 둘째 문).
#    ⚠ claude-config 가 이 PC 에 없으면 형제 세션도 맡는다 — 동료 PC(설치기만 쓰고 설정 저장소가 없는 자리)에는 위 넷
#      가운데 서는 자리가 없어(설치기는 설정 저장소가 없으면 이 몸통을 안 부르고, 설정 저장소 세션도 없다), 형제 세션까지
#      빠지면 전역 도구(게이트가 쓰는 lint 들)를 아무도 안 깐다.
#    ⚠ 설정 저장소 세션은 본 작업 폴더의 세션뿐이다 — 연결된 작업 트리(앱의 세션 트리 · 레인 트리)도 `CONFIG_ROOT` 가 제 자신이라
#      같은 문을 지나는데, 맡으면 그 가지의 안 거둔 룰 · 스킬이 홈에 깔려 이 PC 의 모든 세션에 실린다. 그 세션은 형제처럼 알림만 낸다.
decide_pc_wide() {
PC_WIDE=""
if [ "$MODE" != auto ] || [ -z "$CONFIG_ROOT" ] || { [ "$CONFIG_ROOT" = "$PROJECT_DIR" ] && [ "$PROJECT_DIR" = "$MAIN_DIR" ]; }; then
  PC_WIDE=1
fi
# deploy.ps1 의 저장소 고리 안이고 그 deploy.ps1 을 바깥 `--install` 이 불렀으면 안 맡는다 — 바깥이 deploy 앞에서 개인 칸을,
#   뒤에서 심기와 표식을 한 번 하고, deploy 가 제 걸음으로 도구 홈 · 씨앗을 한 번 민다. 고리 안의 저장소마다 다시 하면 같은
#   일이 저장소 수만큼 돈다. 둘째 표식(`CLAUDE_CONFIG_PC_WIDE_HELD`)은 바깥이 deploy.ps1 을 부르는 그 한 줄에만 세운다.
#   사람이 deploy.ps1 을 바로 돌린 판은 고리 표식(`CLAUDE_CONFIG_DEPLOYING`)만 서서 저장소마다 맡는다 — 그 판에는 심기 ·
#   개인 칸 · 표식을 할 바깥이 없다. 이 판이면 `PC_WIDE_HELD` 가 서고, 진단의 홈 훅 축이 그것을 읽는다.
PC_WIDE_HELD=""
if [ "$ASKED" = install ] && [ -n "${CLAUDE_CONFIG_DEPLOYING:-}" ] && [ -n "${CLAUDE_CONFIG_PC_WIDE_HELD:-}" ]; then
  PC_WIDE=""; PC_WIDE_HELD=1
fi
# PC 전체 일이 마지막으로 돈 때 — 파일의 시각이 곧 값이고, 내용은 그때 맞춘 설정 저장소의 판이다.
# 쓰는 몸통은 `pc_wide_mark` 한 자리(부르는 자리는 PC 전체 일을 끝내는 곳마다)이고, 시각과 내용을 `pc_wide_key` 가
# 읽는다 — 시각이 `UPGRADE_DAYS` 를 넘으면 통째로 다시 돈다.
PC_WIDE_STAMP="$HOME/.claude/pc-wide-ran"
# 맡는 자리가 열쇠를 견줘 할 일이 없다고 본 때 — 빈 파일이고 시각만 값이다. 건너뛴 세션은 위 표식을
# 안 건드리므로, 「맡는 자리가 돌고 있나」를 묻는 `pc_wide_notice` 는 두 시각 가운데 새것을 본다.
# ⚠ 한 파일에 두 뜻을 싣지 않는다 — 건너뛸 때 위 표식의 시각을 찍으면 통째로 다시 도는 안전망이 영영 안 선다.
PC_WIDE_SEEN="$HOME/.claude/pc-wide-seen"
}
decide_pc_wide

# 기계를 가른다. Git Bash 는 `uname -s` 가 MINGW64_NT-… 를 낸다.
pick_machine() {
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) OS=windows ;;
  *)                    OS=linux   ;;
esac
# ⚠ 파이썬의 stdio · open() 인코딩을 기계의 로케일에 안 맡긴다(PEP 540). 이 몸통이 띄우는 파이썬(홈 설정 병합 · 홈 훅 ·
#   신뢰 심기 · 심겼나 재기 · 고른 제품 묻기)은 한국어 문구를 파이프로 내는데, 윈도우의 기본 인코딩(cp949)은 `—` 를 못
#   담아 다 쓰고 나서 찍다가 죽는다. deploy 가 심는 사용자 환경변수(PYTHONUTF8)는 비영속 VDI 의 첫 로그인과 리모트에는
#   없다 — 훅이 어디서 돌든 이 한 줄이 덮는다.
export PYTHONUTF8=1
# `GRB_HOME` — 릴리스 바이너리(github-release-binary)를 훅이 놓는 자리. 놓는 자(`install_tool`)와 제 사본을 비키는 자
#   (`install_global`)가 이 한 값을 본다. 환경에 서 있으면 그 값이 이긴다 — 검사가 시스템 폴더 대신 임시 폴더를 가리키는
#   자리다.
# `GRB_FOREIGN_ROOTS` — 다른 손이 릴리스 바이너리를 놓는 자리(`%LOCALAPPDATA%` 밑) — 설치기의 winget 과, 설치기가 사용자 범위에
#   까는 자리(`Programs` — 벤더 zip 과 설치기의 파이썬 · 그 site 에 pip 으로 까는 선언의 `pip-package`)다. 리눅스는 비어 그 가름이
#   없다(`grb_foreign`).
if [ "$OS" = windows ]; then
  VENV_BIN="$VENV/Scripts"; PY_CMD=python;  GRB_HOME="${GRB_HOME:-$HOME/bin}"
  GRB_FOREIGN_ROOTS="Microsoft/WinGet/Links Microsoft/WinGet/Packages Programs"
else
  VENV_BIN="$VENV/bin";     PY_CMD=python3; GRB_HOME="${GRB_HOME:-/usr/local/bin}"
  GRB_FOREIGN_ROOTS=""
fi
}
pick_machine

# ══ 단계 · 「깔 게 있나」 답 — needs-install 만 ════════════════════════
#    층 — 없음(묻는 갈래)
#    하는 일 — 파일만 보고 이 저장소에 깔 게 있나를 한 줄과 종료코드(0 안 깐다 · 1 깐다 · 2 못 쟀다)로 내고 끝난다.
#      묻는 자는 `deploy.ps1` 의 계획 단계다 — 필요한 답은 진단이 아니라 이 한 마디라, 도구마다 프로브를 띄우면 설치 끝의
#      진단과 같은 판정을 두 벌 낸다. 「도구가 닿나」는 안 묻는다 — 그 물음의 자리는 깐 뒤의 진단 한 벌이다.
#      판정의 진본을 새로 짓지 않는다 — 「깔 게 있다」는 세션 단계의 지문 게이트가 든 명제라 같은 자(`decl_fingerprint`)를
#      부르고, 그 위에 설치가 세우는 것 가운데 파일로 보이는 것(배선 · 파이썬 선언이 있을 때의 venv · 지난 설치가 남긴
#      실패)만 더한다
#    앞에서 받는 것 — 준비의 상태 파일 자리 · 선언 자리 · `CONFIG_ROOT`
#    안 하는 것 — 아무것도 안 쓴다(지문 도장도 안 찍는다 — 재는 갈래가 제 자국을 남기면 다음 판정이 그것을 읽는다).
#      프로브 · 망 · 파이썬을 안 띄운다(해석기 고르기는 이 단계 뒤에 선다)
#    ⚠ 2 를 0 으로 접지 않는다 — 부재가 통과로 읽히는 자리가 거기다. 사유는 stdout 한 줄이고, 위층이 그 줄을 그대로 싣는다.
stage_needs_install() {
if [ "$MODE" = needs-install ]; then
  _nfp="$(decl_fingerprint)"
  if [ -z "$_nfp" ]; then
    echo "선언 지문을 못 쟀다 — sha256sum 을 못 부른다"; exit 2
  fi
  if [ -d "$PROJECT_DIR/.githooks" ] && ! hooks_wired; then
    # 「안 걸렸다」와 「못 물었다」를 가른다 — git 이 이 자리를 저장소로 안 읽으면 배선은 1 이
    # 아니라 2 다. 성한 자리에서는 이 한 번을 안 묻는다(위가 이미 답했다) — 왕복 하나가 값이다.
    git -C "$PROJECT_DIR" rev-parse --git-dir >/dev/null 2>&1 ||
      { echo "배선을 못 쟀다 — git 이 $PROJECT_DIR 를 저장소로 안 읽는다"; exit 2; }
    echo "커밋 훅 배선이 없다 (core.hooksPath=${HOOKS_PATH:-빈 값})"; exit 1
  fi
  file_holds "$STAMP" "$_nfp" ||
    { echo "선언 지문이 어긋난다 — 선언이 바뀌었거나 아직 안 깔렸다"; exit 1; }
  if [ -f "$PROJECT_DIR/requirements.txt" ] && ! venv_ready; then
    echo "venv 에 pip 이 안 닿는다 — 파이썬 선언이 있는데 .venv 가 없거나 반쯤 섰다"; exit 1
  fi
  # 지난 실패는 설치가 제 층을 다시 돌 때만 걷힌다 — 남아 있다는 것은 마지막 설치가 졌다는 뜻이다.
  # 전역 쪽도 같이 본다: 전역형 도구가 못 깔린 저장소는 그 사유를 제 파일에 안 진다.
  for _nff in "$FAILS" "$GFAILS"; do
    [ -s "$_nff" ] || continue
    _nwho=저장소; [ "$_nff" = "$GFAILS" ] && _nwho=전역
    echo "지난 $_nwho 설치의 실패가 남아 있다 — $(awk -F'\t' '{printf "%s%s", (NR>1 ? " · " : ""), $1}' "$_nff" 2>/dev/null)"
    exit 1
  done
  echo "배선·지문 맞음"
  exit 0
fi
}
stage_needs_install

# ══ 단계 · 해석기와 처음 값 — needs-install 을 뺀 갈래 다 ════════════════════════
#    층 — 없음(준비)
#    하는 일 — 파이썬 이름을 한 번 불러 보고 진짜를 고른다(`py_ready`). PC 파이썬(`PC_PY`) · venv 파이썬 · 저장소
#      npm 자리를 굳히고, 라이브러리 함수가 읽고 쓰는 전역 값의 처음 값을 세운다
#    앞에서 받는 것 — 준비의 `OS` · `PY_CMD` · `VENV_BIN` · `PROJECT_DIR`
#    안 하는 것 — 깔기 · 쓰기. 파이썬이 한 번 뜰 뿐이고, 세션(auto)은 여기서 안 띄운다 — 세션 단계가 파이썬을 쓰는 걸음
#      (홈 밀기 · 고른 제품 묻기 · 형제 세션의 견주기 · 설치로 넘기기) 앞에서 부른다
# PC 의 파이썬 — 전역 파이썬 패키지(`pip-user`)가 사는 자리라 고른 그 자리에서 굳힌다(`py_ready`).
# ⚠ `PY_CMD` 를 그대로 안 쓴다 — 「파이썬 축」이 선언한 판(`probe = python-version`)으로 venv 를 세우려고 그 이름을 다른
#   해석기로 바꿔 끼운다. 전역 패키지를 부르는 자는 저장소와 무관하게 PATH 의 파이썬으로 돈다 — 깔고 재는 자리도 그것이어야
#   명제가 같다.
PC_PY="$PY_CMD"; PY_READY=''
[ "$MODE" = auto ] || py_ready
VENV_PY="$VENV_BIN/python"; [ -x "$VENV_PY" ] || VENV_PY="$VENV_BIN/python.exe"
NPM_BIN="$PROJECT_DIR/node_modules/.bin"
# 이 저장소의 선언 둘을 주 셸에서 읽어 둔다 — 뒤의 조회가 서브셸 안에서 파일을 다시 안 읽는다(`_decl_lines` 곁말).
decl_prime "$GCONF" "$PCONF"

set_first_values() {
PATH_CAUGHT=''
NPM_ROOT_G=''; NPM_ROOT_G_ASKED=''
# 설치 걸음이 이 프로세스에서 닿는다고 확인한 저장소 도구 — 진단이 인용한다(`repo_verified`). 여기서 비운다:
#   환경에서 같은 이름이 들어와도 인용이 서면 안 된다.
REPO_VERIFIED=''
# 이 실행의 전역 걸음(「세션의 python3」 칸)이 세션의 python3 를 못 맞춘 까닭 — 진단이 꺼진 검사로 낸다. 여기서 비운다(위와 같은 결).
PY3_WHY=''

# GitHub 에 닿는 기다림(초) — 연결 마감 하나만 뜻한다. `gh_latest_tag` · `gh_asset_tag` · `gh_asset_get` 이 같이 쓴다.
#   ⚠ 되풀이 창에 이 값을 겹쳐 쓰지 않는다 — 한 값이 두 뜻을 지면, 연결을 넉넉히 하려고 올린 손이 되풀이까지 조용히 바꾼다.
GH_CONNECT_S=10
# GitHub 에 묻기만 하는 부름(태그 읽기 · 자산 있나 · 릴리스 목록)의 끝 마감(초) — 받기(`gh_asset_get`)의 마감과는 따로다.
GH_ASK_MAX_S=20
# 최신 릴리스에 이 OS 자산이 없을 때 새것부터 훑는 정식 릴리스 수 — `gh_asset_tag` 의 API 한 쪽이다.
GH_RELEASE_SCAN=20

HOME_SYNC=push
HOME_STALE=""
PUSH_ONLY=""

# ⚠ PC 전체 일의 입력(`PW_INPUTS`) — 개인 설정 · 심기 · 전역 도구 대조가 읽는 파일이다. 여기 없는 파일만 바뀐 판은 홈
#   밀기만 한다. 그 일이 새 파일을 읽기 시작하면 여기 더한다 — 새 입력은 대개 이 몸통을 고치는 커밋과 함께 와서 그 판은
#   다 돌지만, 그 뒤 그 파일만 바뀐 판은 여기서 갈린다.
#   바뀌면 바뀐 파일만으로는 모자라 통째로 가는 것이 둘이다(`PW_FULL_IF`) — `deploy.seeds.conf` 는 밀 폴더 목록이고, 이
#   몸통은 무엇을 어디로 미나 자체다. 몸통이 미는 칸을 넓히면 그 칸의 묵은 파일은 판 사이 diff 에 안 나오므로, 바뀐
#   파일만 보면 새 칸이 빈 채로 표식이 「맞췄다」를 적는다.
PW_INPUTS=".claude/hooks/ personal.conf secrets.env .claude/tools.global.conf .claude/tools.conf"
PW_FULL_IF="deploy.seeds.conf .claude/hooks/session-start-body.sh .claude/hooks/session-start/"
printf -v _TAB '\t'   # 옮김 줄의 두 경로를 가르는 글자 — 글자로 박으면 편집기가 공백으로 바꿔도 모른다 · `-v` 라 하위 셸이 없다
_NL='
'
PW_RUN=full; PW_CHANGED=""; PW_REST=1; PW_HOMESET=1; PW_OID=""; PW_DIRTY=""; PC_WIDE_FAIL=""; PW_DEFER=""

printf -v _CR '\r'   # 고리 밖에서 한 번
_SITE=''; _SITE_FILE=''; _SITE_MODE=''; _SITE_DONE=''
PULL_TTL=90   # 초. 훅 둘(저장소·홈)이 한 세션에서 40여 초 걸러 도는 것을 한 창으로 덮는다
}
set_first_values

# ══ 단계 · 심기만 — plant 만 ════════════════════════
#    층 — 홈과 환경(홈 SessionStart 훅 · 작업 루트 우리 저장소의 폴더 신뢰 · 데스크탑 앱 목록과 권한 — `plant_session_state`)
#    하는 일 — 심기 하나를 하고 끝난다. 설정 저장소가 없는 PC 에서도 설치기가 홈 씨앗의 이 몸통으로 부른다. 작업 루트는
#      받은 값(`PLANT_ROOT` — 부름 단계가 굳혔다)이다. 홈 훅이나 Claude 신뢰를 못 심었거나 심는 스크립트가 못 돌았으면
#      (`PC_WIDE_FAIL`) 1 로 끝난다(까닭은 위 줄). 다른 칸은 못 심어도 줄만 남기고 0 이다(머리말 `--plant`)
#    앞에서 받는 것 — `PLANT_ROOT` · `CONFIG_ROOT`(없어도 된다 — `plant_session_state` 머리말) · 고른 해석기
#    안 하는 것 — 깔기 · 배포 · 당김 · 커밋 훅 배선 · PC 전체 일(홈 밀기)과 그 표식 · 진단
if [ "$MODE" = plant ]; then
  SIBLING_BASE="$PLANT_ROOT"
  plant_session_state
  [ -n "$PC_WIDE_FAIL" ] && exit 1
  exit 0
fi

# ══ 단계 · 세션 — auto 만 ════════════════════════
#    층 — 저장소(커밋 훅 배선 · 저장소 제 시작 일 · 당김 · venv 를 세션 셸에 잇기) · 홈과 환경(PC 전체 일을 맡을
#      때 — 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록 · 씨앗 밀기 · 개인 칸의 가벼운 것). 홈 훅과 신뢰 심기는 명시한 설치만 한다
#    하는 일 — 매 세션 일을 하고(리눅스는 붙은 저장소마다 당김 · main 맞추기를 배경으로 더한다), 낡음과 선언 지문(전역 ·
#      저장소)을 견주고 홈 배선이 섰나를 본다. 깔 것이 없으면 여기서 0 으로 끝나고, 있으면 `MODE=install` · `INSTALL_BG=1` 로
#      설치 단계에 넘긴다
#    앞에서 받는 것 — 준비의 `PC_WIDE` · `CONFIG_ROOT` · 상태 파일 자리, 고른 해석기, 처음 값
#    늘 내는 줄 — 「이 PC — …」 하나(자리 · 코어 · 메모리 · `machine_line_put`). 나머지는 알릴 것이 있을 때만 낸다
#    안 하는 것 — 깔기(설치 단계가 배경에서 든다) · 진단 줄. 형제 저장소 세션은 홈에 안 쓰고 견주어 알리기만 한다
#    걸음 — 당김과 홈 밀기는 매 세션, 설치는 지문이 어긋나거나 도구가 낡았거나 홈 배선이 빠졌을 때만:
#      당김     원격을 ff-only 로, main 체크아웃일 때만. 로컬을 다치게 하지 않는다 — 갈라졌거나 오프라인이면 그대로 두고
#               사유까지 말한다(배경이라 다음 세션이 말한다). 저장소가 손(`pull-target.sh`)을 두면 원격 main 위의 그
#               손이 고른 커밋까지만 간다(`_pull_target`) — 손의 답을 물리쳤으면 그것도 다음 세션이 한 줄 말한다
#      홈 밀기  홈 규범 · 훅 배선을 새로 민다 — 멱등 · 싼 것이라 매 세션. PC 전체 일이라 설정 저장소 세션과 저장소 밖
#               세션만 한다(준비 단계의 PC_WIDE). 형제 저장소 세션은 게이트 배선만 하고 홈은 견주기만 해서, 맞출 것이
#               있으면 한 줄로 알린다(`pc_wide_notice`)
#      설치     설치의 무거움(npm ci)이 선언 바뀐 세션에만 든다. 그 설치도 배경에서 돌아 세션 시작을 안 잡는다(`install_bg`)
#      코드 그래프  지어 둔 것이 낡았을 때만 배경에서 다시 짓는다(`refresh_code_graph`)
#      리눅스(리모트 컨테이너)는 하나 더 — 붙은 저장소마다 main 을 배경으로 원격에 맞춘다(`sync_main_bg` · `pull_ff`).
#    리모트도 같은 걸음이다 — 도구 · venv · 지문은 환경 이미지 시점에 실려 오고 코드만 세션마다 최신이라, 지문이 「이미지가
#    낡았나」를 가른다. 맨 컨테이너에서도 옳다: 지문 파일이 없으면 어긋남이라 그대로 설치로 간다.
stage_session() {
if [ "$MODE" = auto ]; then
  machine_line_start # 맨 앞이다 — 아래 일이 도는 동안 곁에서 잰다
  wire_commit_hooks  # 당김 앞이다 — 망이 느리거나 훅이 잘려도 게이트만은 선다
  run_repo_start     # 당김 앞이다 — 저장소가 제 나무를 당김이 설 수 있는 꼴로 만든다
  MT_SNAP=want       # 표식 셋의 시각을 처음 물을 때 한 번에 읽는다(`mtime_over`) — 저장소 제 시작 일 뒤라야 그 손이 고친 것도 본다
  # 열쇠는 당김 앞에서 읽는다 — 배경 병합이 작업 나무를 바꾸기 전의 판을 잡는다. 그래도 도는 사이 판이
  #   움직이면 `pc_wide_mark` 가 열쇠를 안 적는다.
  [ -n "$PC_WIDE" ] && pc_wide_key
  _blx=""
  pull_ff "$PROJECT_DIR"
  refresh_code_graph "$_blx"
  # 리눅스(리모트 컨테이너)만 — 붙은 저장소마다 main 을 배경으로 원격에 맞춘다. main 이 아닌 갈래 위면 참조만
  #   (`sync_main_bg`), main 위면 작업 나무까지 빨리감기로(`pull_ff`) 옮긴다.
  # ⚠ `OS=linux` 가 아니라 `uname` 으로 가른다 — 저 값은 윈도우가 아닌 모든 것(맥 포함)을 받는 칸이다.
  # main 위 형제의 작업 나무를 옮기는 것은 뜻한 것이다 — 설정 저장소 세션이 형제 파일을 읽어 견주는 일(형제 사본 대조 ·
  #   규격 빌려 오기)이 최신을 보게. 커밋 안 한 편집과 겹치면 git 이 거절한다. 이 세션의 저장소는 위에서 이미 당겼다(두 번
  #   부르면 경고가 두 줄이 된다).
  #   훑는 자리는 본 작업 폴더의 곁(`SIBLING_BASE`)이다 — 작업 트리 세션이면 그 작업 트리는 안 나오고, 이 저장소의
  #   본 작업 폴더가 main 위 형제와 같이 당겨진다(main 이 거기 꺼내져 있어 `sync_main_bg` 는 비켜서고 `pull_ff` 가 옮긴다).
  SYNC_BG=""
  if [ "$(uname -s)" = Linux ]; then
    SYNC_BG=1
    for _g in "$SIBLING_BASE"/*/.git; do
      [ -e "$_g" ] || continue
      _r="${_g%/.git}"
      [ "$_r" = "$PROJECT_DIR" ] || pull_ff "$_r"
      sync_main_bg "$_r"
    done
  fi
  # PC 전체 일 — 설정 저장소 세션과 저장소 밖 세션만 맡는다. 형제 저장소 세션은 설정 저장소를 당기려고 따로 걸음을 두지
  #   않는다: 당겨 온 것은 홈에 밀어야 실리는데 그 밀기를 이 세션이 안 한다. 리눅스는 위 고리가 붙은 저장소를 다 돌아 main
  #   위 설정 저장소도 당겨지지만, 홈에 미는 것은 여전히 없다.
  # 같은 판으로 이미 맞춘 홈은 다시 안 맞춘다 — 로그인 자동 실행이 방금 다 한 일을 세션마다 되풀이하지 않는다. 열쇠가 안
  #   맞으면 그 사이 바뀐 걸음만 한다.
  if [ -n "$PC_WIDE" ]; then
    if [ -n "$PW_RUN" ]; then
      PC_WIDE_FAIL=""
      [ "$PW_RUN" = part ] && PUSH_ONLY="$PW_CHANGED"
      py_ready           # 홈 밀기의 손(`tool_homes`)과 개인 칸(`home_settings_seed`)이 파이썬을 쓴다
      deploy_home_norms  # 당김이 배경이라 이번엔 지난 판을 민다 — 방금 당긴 것은 다음 세션이 민다
      PUSH_ONLY=""
      [ -n "$PW_REST" ] && deploy_personal auto  # 가벼운 것만 — git 신원 · 슬러그 · 값이 바뀐 개인 키
      # 홈 훅 · 신뢰 · 데스크탑 목록은 여기서 안 심는다 — 명시한 설치만 심는다(plant_session_state 머리말)
      # 표식은 아래 지문 게이트 뒤에 적는다 — 전역 도구를 깔 판이면 그 설치가 끝나야 「맞췄다」가 참이다
    else
      # 할 일이 없다고 봤다 — 형제 세션 알림에 「맡는 자리가 돌고 있다」를 남긴다.
      # ⚠ 할 일이 있는 갈래에서는 안 찍는다 — 그 일이 도중에 죽으면 「돌고 있다」가 거짓이 된다.
      : > "$PC_WIDE_SEEN" 2>/dev/null || true
    fi
  else
    pc_wide_notice
  fi
  wire_python_path   # 지문 게이트 앞이다 — 배선은 설치의 사건이 아니라 세션의 상태다
  # ── 낡음 게이트 — 선언이 그대로여도 도구는 낡는다 ────────────────────────
  #    지문은 「선언이 바뀌었나」를 재지 「도구가 낡았나」를 안 잰다 — 선언을 안 고치는 기계(집 · 회사 PC)에서도 도구가
  #    올라가게, 마지막 견주기(`FRESH`)가 `UPGRADE_DAYS` 를 넘으면 한 번 견주고 새 판만 받는다.
  #    표식이 없으면 안 밀고 표식만 남긴다 — 컨테이너는 세션마다 새로 나서 표식이 늘 없는데, 거기서 밀면 매 세션 수십 초를
  #    문다(도구는 이미지만큼만 낡았고 이미지는 이 훅이 관리하는 것이 아니다). 영속 기계는 표식이 남아 제때 낡고, 그때 한 번 민다.
  UPGRADE=""
  # 홈 밀기 · 견주기가 돌았으면 초 단위가 지났다 — 그 사이 다른 세션의 설치가 표식을 고쳤을 수 있어 시각을 다시 읽는다
  [ -z "$PW_RUN" ] || MT_SNAP=want
  if [ ! -f "$FRESH" ]; then
    : > "$FRESH" 2>/dev/null || true
  elif mtime_over "$FRESH" "$UPGRADE_DAYS"; then
    UPGRADE=1
    echo "$PROJECT_NAME: 도구의 새 판을 견준다 (마지막 견주기가 ${UPGRADE_DAYS}일을 넘었다 · 새 판이 있는 것만 받는다)"
  fi

  # ── 지문 게이트 — 둘로 갈린다. 전역형 도구는 기계 하나에 서므로 지문도 하나고, 저장소 지문이 어긋나도 전역을 다시
  #    훑을 까닭이 없다(그 반대도 같다). 낡음(UPGRADE)은 둘 다 민다 — 「도구가 낡았나」는 어느 층에도 같이 걸리는 명제다.
  DO_GLOBAL=""; DO_REPO=""
  # 전역 도구는 PC 전체 일이다 — 형제 저장소 세션은 대조조차 안 한다(형제 선언을 전부 읽는 자리라서다). 대조도 열쇠를
  #   탄다 — 같은 판으로 맞춘 홈이면 그때 이미 대조했다. 형제 저장소의 전역 선언이 바뀐 것은 이 열쇠에 안 잡히고, 로그인
  #   자동 실행의 설치가 잡는다.
  if [ -n "$PC_WIDE" ] && { [ -n "$PW_REST" ] || [ -n "$UPGRADE" ]; }; then
    { [ -z "$UPGRADE" ] && file_holds "$GSTAMP" "$(global_fingerprint)"; } || DO_GLOBAL=1
  fi
  # 홈 배선은 지문이 아니라 그 자리를 본다(`node_home_missing`) — 위 대조는 열쇠를 타서 맞춘 홈에서는 안 돌고, 돌아도 선언만
  #   견준다. 빠졌으면 전역 걸음을 배경에서 한 번 돌려 다시 잇는다(`wire_node_home`). 홈은 PC 전체 일이라 맡는 세션만 본다.
  if [ -n "$PC_WIDE" ] && [ -z "$DO_GLOBAL" ] && node_home_missing; then DO_GLOBAL=1; fi
  { [ -z "$UPGRADE" ] && file_holds "$STAMP" "$(decl_fingerprint)"; } || DO_REPO=1
  # ⚠ PC 전체 일의 표식은 여기서 적는다 — 전역 도구를 깔 판이면 미룬다. 대조가 어긋나 설치로 가는 세션이 먼저 판을 적고
  #   설치 도중 죽으면(창을 닫았다 · 느린 망에서 끊겼다), 다음 세션은 판이 맞아 대조를 아예 안 하고 새 도구가 안 깔린 채
  #   조용히 남는다. 미룬 표식은 설치 걸음이 전역 지문을 굳힌 뒤(「선언 지문 굳히기」) 적는다.
  if [ -n "$PC_WIDE" ] && [ -n "$PW_RUN" ]; then
    if [ -n "$DO_GLOBAL" ]; then PW_DEFER=1; else pc_wide_mark; fi
  fi
  machine_line_put   # 깔 것이 있든 없든 세션이 읽게 두 갈래가 갈리기 앞에서 찍는다
  if [ -z "$DO_GLOBAL" ] && [ -z "$DO_REPO" ]; then
    # 침묵하되 실패까지 삼키지는 않는다 — 지난 설치의 실패가 남아 있으면 사유까지 알린다(저장소 기록 · 기계 한 자리의
    #   전역 기록 둘 다 — 전역 쪽을 안 읽으면 전역형 도구가 못 깔린 저장소는 사유를 아무 데서도 못 본다). 다시 깔지는
    #   않는다: 막힌 자리(예: 내려받기가 막힌 망)는 다시 깔아도 또 막혀 재시도가 매 세션 비용만 된다. 다시 까는 손은
    #   deploy.ps1 · --install 이 든다.
    # ⚠ stdout 이다 — 이 줄을 stderr 로 내면 세션이 못 읽고, 실패가 남은 채 게이트 없는 커밋이 지나간다(파일 머리의 「말은
    #   stdout 으로」). 사유를 같이 찍는 까닭도 같다 — 「파일을 열어 보라」는 말은 안 열린다.
    if [ -s "$FAILS" ] || [ -s "$GFAILS" ]; then
      echo "$PROJECT_NAME: ⚠ 지난 설치에 실패가 남아 있다 — deploy.ps1 이나 --install 로 다시 깐다. 사유:"
      # 하나가 없을 때 awk 가 그 자리에서 죽어 뒤엣것을 안 읽는다 — 파일마다 따로 부른다
      for _ff in "$FAILS" "$GFAILS"; do
        [ -s "$_ff" ] && awk -F'\t' '{printf "  · %s — %s\n", $1, $2}' "$_ff" 2>/dev/null
      done
    fi
    _gr="$(global_rule_reason)"
    [ -n "$_gr" ] && echo "$PROJECT_NAME: ⚠ 전역 규율 — $_gr"
    exit 0
  fi
  # 선언이 어긋났거나 도구가 낡았다 — 배경에서 깐다(`install_bg`). 지문은 설치 걸음 끝(「선언 지문 굳히기」)에 굳는다
  py_ready   # 설치 걸음은 고른 해석기와 `PC_PY` 위에 선다
  MT_SNAP=''   # 읽어 둔 표식 시각은 세션 단계 안에서만 맞다 — 설치 걸음은 표식을 고쳐 쓰고 다시 읽는다
  MODE=install; INSTALL_BG=1
fi
}
stage_session

# ══ 단계 · 설치 — install(명시한 갈래 · auto 에서 넘어온 판) ════════════════════════
#    층 — 기계(전역형 도구) · 저장소(venv · npm ci · 배선 · 로컬 main · 선언 지문) · 홈과 환경(PC 전체 일을 맡을 때)
#    하는 일 — auto 에서 넘어온 판은 `install_bg` 로 배경에 띄우고 0 으로 끝난다. 명시한 갈래는 `install_step` 을
#      기다린다 — PC 에서 밖이 부른 `--install` 은 개인 칸을 세우고 deploy.ps1 에 넘긴 뒤 그 종료코드로 끝나고,
#      `--install-global` 은 전역형 도구만 깔고 끝난다. 나머지(deploy.ps1 의 저장소 고리 · 리모트)는 진단으로 간다
#    앞에서 받는 것 — `ASKED` · `CLAUDE_CONFIG_DEPLOYING`, 세션 단계가 정한 `DO_GLOBAL` · `DO_REPO` · `UPGRADE` ·
#      `INSTALL_BG`
#    안 하는 것 — 저장소 도구의 ✅ · ❌ 줄(진단 단계가 낸다 — 전역형 도구 줄만 여기서 낸다)

INSTALL_BG_LOCK="$PROJECT_DIR/.claude/install-bg.lock"
INSTALL_BG_LOG="$PROJECT_DIR/.claude/install-bg.log"

if [ "$MODE" = install ]; then
  if [ -n "${INSTALL_BG:-}" ]; then
    install_bg
    _gr="$(global_rule_reason)"
    [ -n "$_gr" ] && echo "$PROJECT_NAME: ⚠ 전역 규율 — $_gr"
    exit 0
  fi
  install_step
fi

# ══ 단계 · 진단 — check · 진단까지 오는 install ════════════════════════
#    층 — 없음(재기)
#    하는 일 — 전역 규율 · 홈 훅(설정 저장소 세션만) · 커밋 훅 배선과 게이트 · 선언 도구마다 닿나를 한 줄씩 내고,
#      메모리 목차 한도를 잰다. `--install` 은 다 초록이면 그 줄들을 한 줄로 접는다(`gate_flush`)
#    앞에서 받는 것 — 설치가 남긴 실패 기록(`install-fail` · `install-global-fail`) · 전역 걸음의 확인 명부(`GVERIFIED`)와
#      ❌ 명부(`GDOWNED`) · 설치 걸음의 확인 기록(`REPO_VERIFIED`)
#    안 하는 것 — 깔기 · 심기 · 쓰기
#    판정 문구는 여기 한 자리에만 둔다. 위층이 죽으면 아래는 「실패」가 아니라 「못 잼」으로 낸다.

# ── 재기용 문(`CLAUDE_SKIP_DIAG`) — 진단 몫이 몇 초인가를 같은 조건에서 견주려면 끈 판이 있어야 한다 ──────
# ⚠ 이 문을 열면 설치의 성패 판정이 사라진다 — 판정 단계가 `--check` · `--install` 의 종료코드를 꺼진 검사 수(`down`)로
#   내는데, 진단을 안 돌면 그 수가 0 으로 남아 무엇이 꺼져 있어도 0 으로 끝난다. 그래서 재기 전용이고 기본값은 도는 쪽이다.
#   켠 판은 화면에 박는다 — 안 박으면 로그를 나중에 읽는 자리에서 그 판의 초록이 성공으로 읽힌다.
if [ -n "${CLAUDE_SKIP_DIAG:-}" ]; then
  echo "$PROJECT_NAME — ⚠ 진단을 건너뛴다 (CLAUDE_SKIP_DIAG · 재기 전용) — 이 판의 종료코드는 설치 성패를 안 가린다"
  exit 0
fi

down=0
GATE_N=0; GATE_PARTIAL=0; GATE_LINES=''   # 진단 줄의 수 · 접지 못하게 하는 줄(다 재지 않은 초록 · 「·」 · ⚠) · `--install` 이 모아 둔 줄 (`gate`)

_dt0=$SECONDS   # 진단 단계가 걸린 시간 — 끝줄에 붙는다
echo "$PROJECT_NAME — 지금 어느 검사가 도나  ($OS · $MODE)"

# 전역 축 — 판정과 문구는 위 global_rule_reason 이 든다. 여기는 내는 자리일 뿐이다
_gr="$(global_rule_reason)"
[ -n "$_gr" ] && gate "전역 규율" off "$_gr"

# 홈 훅 축 — 저장소 밖에서 연 세션에 auto 를 걸 자가 서 있나
#   내는 자리는 하나다 — 홈 훅은 기계당 하나인데 그 훅이 부르면 저장소마다 이 진단이 돌아 같은 줄이 저장소 수만큼 찍힌다.
#   홈 층의 진본을 든 저장소(설정 저장소)만 낸다 — 규범 · 룰 · 에이전트가 거기서만 나가는 것과 같은 자리다. 그 저장소가
#   안 붙은 세션은 이 줄이 없는 대신 위 「전역 규율」이 선다.
# 바깥 `--install` 이 쥔 deploy 고리 안(`PC_WIDE_HELD`)에서는 안 심겼거나 낡은 항목이 남은 것을 꺼진 검사로 안 센다 —
#   심기는 그 바깥이 deploy.ps1 뒤에 하고, 못 심었으면 바깥의 종료 값이 센다(설치기는 이어 부르는 `--plant` 로도 센다). 세면 맨바닥 PC 에서 아직
#   안 온 심기 때문에 deploy 가 1 로 끝나고, 바깥은 PC 전체 일의 표식을 못 적는다. 못 잼(2)은 그대로 센다.
if [ -n "$CONFIG_ROOT" ] && [ "$CONFIG_ROOT" = "$PROJECT_DIR" ]; then
  _stale="$(home_hook_planted)"; _hh=$?
  if [ -n "$PC_WIDE_HELD" ] && { [ "$_hh" -eq 1 ] || [ "$_hh" -eq 3 ]; }; then
    gate "홈 훅" held "설치 끝에 심는다 — 지금은 deploy.ps1 이 도는 중이라 아직 안 심겼다(실패 아님)"
  else
    home_hook_gate "$_hh" "$_stale"
  fi
fi

# 저장소 규약 축 — .githooks/ 의 존재가 곧 선언이다
diag_commit_gates() {
if [ -d "$PROJECT_DIR/.githooks" ]; then
  # 자리 일치로 재는 몸통은 앞머리의 `hooks_wired` 한 벌이다 — `--needs-install` 과 같은 자다.
  if hooks_wired; then
    gate "커밋 훅 배선" ok "core.hooksPath=$HOOKS_PATH"

    # 몸통을 다 본다 — 하나만 물으면 다른 몸통(`pre-commit` 등)에 실행권한이 없을 때 조각이 통째로 안 도는데 진단은 ✅ 다.
    for _b in pre-commit commit-msg pre-push; do
      [ -f "$PROJECT_DIR/.githooks/$_b" ] && [ ! -x "$PROJECT_DIR/.githooks/$_b" ] &&
        gate "커밋 게이트($_b)" off "실행권한이 없어 git 이 무시한다 — 조각이 다 멀쩡해도 안 돈다"
    done

    # 선언을 연다 — 폴더 존재와 `core.hooksPath` 만 보면 선언을 치워도 ✅ 이고, 커밋 때 러너는 「아무것도 안 잰다」고
    #   말한다. 「훅이 걸렸나」와 「무엇을 재나」는 다른 명제다. 파서를 여기 두 벌 두지 않는다 — 러너를 그대로 부른다(`gate_list`).
    # 러너는 찾는 자(`claude-config-path.sh`)가 정한 GATES_HOME(붙은 claude-config → 홈 씨앗 · 계약 표식을 든 러너만)에서
    #   찾고, 조각은 저장소 안을 먼저 보고 없으면 그 곁에서 찾는다 — 형제 저장소는 사본을 안 들어, 저장소 안만 보면 멀쩡한
    #   형제가 「조각이 없다」로 찍힌다. GATES_HOME 이 비면 러너를 못 찾았다고 낸다 — 저장소 안의 러너로 물러나지 않는다:
    #   형제에 남은 낡은 사본을 잡으면 진단이 몸통과 다른 러너를 본다.
    _gc="$PROJECT_DIR/.githooks/gates.conf"
    _gr="${GATES_HOME:+$GATES_HOME/gates-run.sh}"
    if [ ! -f "$_gc" ]; then
      gate "커밋 게이트" off "선언이 없다(.githooks/gates.conf) — 훅은 걸렸는데 **아무것도 안 잰다**"
    elif [ -z "$_gr" ]; then
      gate "커밋 게이트" off "러너를 못 찾았다 — 이 저장소 · claude-config · 홈 씨앗 어디에도 gates-run.sh 가 없다. 커밋이 **아무것도 안 재고** 지나간다"
    else
      # shellcheck source=/dev/null
      . "$_gr"
      _on=""; _gone=""
      for _stage in pre-commit commit-msg pre-push; do
        for _g in $(gate_list "$_stage" "$_gc"); do
          if [ -f "$PROJECT_DIR/.githooks/gates.d/$_g.sh" ] || [ -f "$GATES_HOME/gates.d/$_g.sh" ]; then _on="$_on $_g"
          elif command -v gate_retired >/dev/null 2>&1 && gate_retired "$_g"; then :   # 걷은 조각 — 러너도 말없이 지나간다
          else _gone="$_gone $_g"; fi
        done
      done
      if [ -n "$_gone" ]; then
        gate "커밋 게이트" off "선언에 있는데 조각을 못 찾았다:$_gone — 이 PC 의 claude-config 가 뒤처졌나 본다(선언의 오타일 수도 있다). 그 검사는 못 잰다 · 커밋은 안 막는다"
      elif [ -z "$_on" ]; then
        gate "커밋 게이트" off "선언은 있는데 켠 검사가 없다 — **아무것도 안 잰다**"
      else
        gate "커밋 게이트" ok "켜진 검사:$_on"
      fi
      # 자리가 아니라 찾는 자가 세운 값(`ADR_GEN`)으로 묻는다 — 생성기의 한 자리(`.githooks/adr-index.sh`)가 있나로 물으면
      #   그 사본을 안 든 저장소에서는 `adr-index` 를 켰는데도 한 줄도 안 난다.
      case " $_on " in
        *" adr-index "*)
          [ -n "$ADR_GEN" ] ||
            gate "커밋: 색인 대조" off "생성기를 못 찾아 **약한 검사로 갈음한다** — 머리말이 바뀐 것만 본다" ;;
      esac
    fi
  else
    gate "커밋 게이트" off "core.hooksPath 가 안 걸려 **못 잼** — 훅 자체가 안 돈다"
  fi
fi
}
diag_commit_gates

# 선언 축 — 전역·프로젝트 두 층. 이름·뜻은 전부 선언에서 온다
probe_batch "$GCONF" "$PCONF"
render_decl "$GCONF" "전역"
render_decl "$PCONF" "프로젝트"
# 세션의 python3 — 이 실행의 전역 걸음(「세션의 python3」 칸)이 못 맞췄을 때만 선다. 그 걸음을 돈 실행만 센다(전역 걸음이 없는 실행은 안 잰다)
[ -n "$PY3_WHY" ] && gate "세션의 python3" off "$PY3_WHY"
gate_flush

if [ "$down" -gt 0 ]; then
  echo "  ── 꺼진 검사 $down 개. 위 까닭이 곧 고칠 자리다."
  echo "     리모트는 세션을 다시 열면 다시 깐다. PC 는 deploy.ps1 이나 --install 로 다시 깐다."
  echo "     같은 줄이 또 꺼지면 다시 깔지 말고 위의 「설치 실패」 사유를 본다."
fi
# ── 메모리 목차 한도 — 넘으면 세션이 뒷줄을 말없이 버린다 ─────────────────────────
#    세션은 목차(MEMORY.md)를 앞 200줄 · 25KB 까지만 싣는다. 넘었다는 신호가 없으면 잘린 채 돈다.
#    막지 않는다 — 무엇을 남길지는 의미 판단이라 memory-stocktake 스킬이 든다(일반 훑기는 그 스킬이 번들 consolidate-memory 를
#    부르고 자리 · 층 · 꼴을 얹는다). 여기는 재고 부르기만 한다.
#    `wc` 는 한 번만 띄운다 — 파일마다 띄우면 세션마다 프로젝트 수만큼 곱해진다. `LC_ALL=C` 는 합계 줄
#    이름(`total`)이 로케일 따라 옮겨져 파일로 읽히지 않게 한다.
diag_memory_index() {
MEMORY_INDEX_MAX_LINES=200
MEMORY_INDEX_MAX_BYTES=25600
set -- "$HOME"/.claude/projects/*/memory/MEMORY.md
if [ -f "$1" ]; then
  LC_ALL=C wc -lc "$@" | while read -r _ml _mb _mi; do
    [ "$_mi" = total ] && continue
    if [ "$_ml" -gt "$MEMORY_INDEX_MAX_LINES" ] || [ "$_mb" -gt "$MEMORY_INDEX_MAX_BYTES" ]; then
      echo "  ⚠ 메모리 목차가 한도(${MEMORY_INDEX_MAX_LINES}줄 · $((MEMORY_INDEX_MAX_BYTES / 1024))KB)를 넘었다 — ${_ml}줄 · ${_mb}바이트: $_mi"
      echo "     뒷줄은 세션에 안 실린다. memory-stocktake 스킬로 정리한다(배포되는 메모리면 진본에서)."
    fi
  done
fi
}
diag_memory_index
printf '  ── 진단을 마쳤다 (%s초)\n' "$((SECONDS - _dt0))"

# ══ 단계 · 판정 — 진단을 지난 갈래 ════════════════════════
#    층 — 없음(마무리)
#    하는 일 — check · install 은 꺼진 검사가 있으면 1, 없으면 0 으로 끝난다
#    앞에서 받는 것 — 진단의 꺼진 검사 수(`down`)
#    안 하는 것 — 줄을 더 내지 않는다
#    가르는 것은 「깔았나」가 아니라 누가 물었나다. `auto` 는 세션 시작이라 0 이 아니면 세션 자체가 오류로 보인다 — 그래서
#    auto 는 이 단계에 오기 전에 0 으로 끝난다. `--check` 와 `--install` 은 판정을 받으러 온 자리라 꺼진 검사를 종료코드로
#    낸다 — deploy.ps1 은 종료코드만 보므로, 여기서 0 이면 설치가 목표를 못 이루고도 위층에 초록으로 보고된다. 설치의
#    목표는 「깔기를 돌았다」가 아니라 환경이 서 있다이다.
case "$MODE" in
  check|install) [ "$down" -gt 0 ] && exit 1 ;;
esac
exit 0
