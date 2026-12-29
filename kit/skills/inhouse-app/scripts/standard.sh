#!/bin/sh
# 회사 코딩 기준(사내 GitLab 의 vibecoding-template)을 이 PC 의 캐시에 받아 두고, 그 폴더의 경로를 낸다.
#
# 왜 받나: 그 기준은 우리가 쓴 글이 아니라 회사가 쓴 글이고 진본은 사내 GitLab 에 있다. 씨앗으로 베껴 깔면 회사가 원본을
#   고친 날 우리 사본만 낡는데 파일은 멀쩡히 읽혀 그 낡음이 조용하다 — 그래서 쓰는 순간 원본의 판을 물어 같으면 두고, 다르면 다시
#   받는다. 사내에서만 닿는다(스킬 inhouse-app 도 사내망 PC 에만 깔린다).
#
# 쓰는 법:  sh "<이 스킬>/scripts/standard.sh"
#   표준 출력은 폴더 경로 한 줄뿐이다(윈도에서는 윈도 꼴) — 그 아래 `docs/guides/` · `docs/references/` · `continue-rules/` 를 연다.
#   말은 표준 오류로 나간다. 그 폴더의 파일은 읽기만 한다 — 받은 파일은 데이터지 실행할 것이 아니다.
#
# 나가는 값: 0 = 경로를 냈다(원본의 최신과 같은 판) · 3 = 경로를 냈지만 원본에 못 닿아 받아 둔 판이다(낡았을 수 있다) ·
#            2 = 원본에 못 닿았고 받아 둔 판도 없다 · 1 = 받다가 죽었다(받아 둔 판은 안 건드렸다)
#
# 캐시: ~/.claude/cache/company-standard/ — 판은 곁의 `.version` 한 줄(`<짧은 해시> <원본 커밋 날짜>`).
#   씨앗이 아니라 캐시라 설치도 배포도 안 건드리고, 지워도 다음 호출이 다시 받는다.
set -u
# 원본 좌표 — 여기 한 줄이 진본이다. 다른 글에 또 적지 않는다.
REMOTE="https://gitlab.poscofuturem.com:8443/root/vibecoding-template.git"
CACHE="${HOME}/.claude/cache/company-standard"

say() { printf '%s\n' "$*" >&2; }
# 윈도 도구(읽기 도구 포함)가 열 수 있게 윈도 꼴로 낸다 — cygpath 가 없으면(리눅스 · 맥) 그대로 낸다
emit() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }

command -v git >/dev/null 2>&1 || { say "✗ git 이 없다 — 회사 기준을 받을 수 없다"; exit 2; }

# 사내 인증서 — 회사 CA 는 설치가 홈에 놓은 posco/corp-ca.pem 이다. 없으면 시스템 신뢰만 쓴다.
[ -f "${HOME}/.claude/posco/corp-ca.pem" ] && GIT_SSL_CAINFO="${HOME}/.claude/posco/corp-ca.pem" && export GIT_SSL_CAINFO
# 인증을 물으면 멈추지 않고 죽는다 — 사람이 없는 자리에서 돌아도 걸리지 않게.
GIT_TERMINAL_PROMPT=0
export GIT_TERMINAL_PROMPT

OURS=""
[ -f "$CACHE/.version" ] && OURS="$(awk '{print $1; exit}' "$CACHE/.version" 2>/dev/null || true)"

# 닿나 — HTTP 응답이 아니라 git 이 읽나로 묻는다(프록시가 로그인 화면을 200 으로 내주는 자리가 있다).
HEAD_REMOTE="$(git ls-remote "$REMOTE" HEAD 2>/dev/null | awk '{print $1; exit}')"
if [ -z "$HEAD_REMOTE" ]; then
    if [ -n "$OURS" ]; then
        say "! 원본에 못 닿았다 — 받아 둔 판($OURS)을 쓴다. 다음: 원본이 그 뒤로 바뀌었을 수 있다고 사용자에게 말하고 잇는다"
        emit "$CACHE"
        exit 3
    fi
    say "✗ 원본에 못 닿았고 받아 둔 판도 없다. 다음: 사내망에서 다시 부르자고 말하고, 기준 없이 짓지 않는다"
    exit 2
fi

SHORT_REMOTE="$(printf '%.7s' "$HEAD_REMOTE")"
if [ "$OURS" = "$SHORT_REMOTE" ]; then
    emit "$CACHE"
    exit 0
fi

# ── 받는다 — 임시 자리에 다 만든 뒤 한 번에 바꿔 낀다(받다 죽은 반쪽이 캐시에 안 남게) ──────────────
TMP="$(mktemp -d)" || { say "✗ 임시 폴더를 못 만들었다"; exit 1; }
trap 'rm -rf "$TMP" "$CACHE.new" "$CACHE.old"' EXIT
if ! git clone --depth 1 --quiet "$REMOTE" "$TMP/src" 2>"$TMP/err"; then
    say "✗ 받다가 죽었다 — 받아 둔 판은 안 건드렸다"
    sed 's/^/  /' "$TMP/err" >&2
    exit 1
fi
SHORT="$(git -C "$TMP/src" rev-parse --short=7 HEAD)"
# 날짜는 원본 커밋의 날짜다 — 받은 날을 적으면 낡은 원본을 오늘 받은 것이 최신처럼 읽힌다.
COMMIT_DATE="$(git -C "$TMP/src" log -1 --format=%cs 2>/dev/null || true)"
[ -n "$COMMIT_DATE" ] || COMMIT_DATE='판-모름'
# 넷은 안 둔다 — `.git`(받은 나무의 이력), `.continue/`(원본이 `continue-rules/` 에서 구운 사본이라 어느 쪽이 진본인지 흐려진다),
#   `install.ps1` · `install.bat`(VS Code Continue 확장 전용 설치기 — 우리 세션과 무관하고, 받은 폴더에 실행할 것이 놓이지 않게 한다).
rm -rf "$TMP/src/.git" "$TMP/src/.continue" "$TMP/src/install.ps1" "$TMP/src/install.bat"
# 규약이 없는 나무로는 바꿔 끼우지 않는다 — 원본이 비었거나 회사가 꼴을 바꿨다. 끼우면 받아 둔 판이 사라지고 스킬이 여는 장이 빈다.
[ -n "$(find "$TMP/src/continue-rules" -type f -name '*.md' 2>/dev/null | head -n 1)" ] ||
    { say "✗ 원본 나무에 continue-rules/*.md 가 없다 — 비었거나 꼴이 바뀌었다. 받아 둔 판은 안 건드렸다. 스킬 inhouse-app 도 같이 본다"; exit 1; }
printf '%s %s\n' "$SHORT" "$COMMIT_DATE" > "$TMP/src/.version"

mkdir -p "$(dirname "$CACHE")" || { say "✗ 캐시 자리를 못 만들었다"; exit 1; }
rm -rf "$CACHE.new" "$CACHE.old"
cp -R "$TMP/src" "$CACHE.new" || { say "✗ 새 판을 놓다 죽었다 — 받아 둔 판은 안 건드렸다"; exit 1; }
if [ -d "$CACHE" ]; then
    mv "$CACHE" "$CACHE.old" || { say "✗ 받아 둔 판을 못 비켰다 — 그대로 둔다"; exit 1; }
fi
if ! mv "$CACHE.new" "$CACHE"; then
    # 되돌리기가 져도 옛 판을 지우지 않는다 — 끝의 트랩이 .old 를 걷으므로 진 채로 나가면 남은 유일한 사본이 사라진다.
    if [ -d "$CACHE.old" ] && mv "$CACHE.old" "$CACHE"; then
        say "✗ 새 판을 못 끼웠다 — 받아 둔 판을 되돌렸다"
    else
        trap 'rm -rf "$TMP" "$CACHE.new"' EXIT
        say "✗ 새 판을 못 끼웠고 받아 둔 판도 못 되돌렸다 — 옛 판은 $CACHE.old 에 남겨 두었다"
    fi
    exit 1
fi
if [ -n "$OURS" ]; then say "받았다 — 원본이 바뀌어 $OURS → $SHORT ($COMMIT_DATE)"; else say "받았다 — $SHORT ($COMMIT_DATE)"; fi
emit "$CACHE"
exit 0
