#!/bin/sh
# 조각 — 빌려 온 사본이 진본과 같은가.
#
# 층 — 만드는 사람의 흐름
# 걷는 조건 — 씨앗 사본을 진본에서 만들어 내 손으로 받는 길이 사라지면 걷는다
#
# 씨앗에서 빌려 온 사본(머리말에 「빌려 온 자다」가 있는 파일)이 진본과 어긋나지 않았나를
# `borrowed_check.py` 로 잰다.
#
# 이 저장소(claude-config)에서는 게이트웨이 가족 둘 · 스킬 drm-office-read 의 `scripts/` 를 물고, 형제 저장소에서는 `_check/` 사본과 그 밖 폴더의
# 사본을 문다 — 담긴 파일 가운데 머리말에 곁말이 든 것의 폴더마다 한 번씩 잰다(`borrowed_check.py` 는 한 폴더를 잰다).
#
# ⚠ 담긴 것에 `_check/` · `seeds/` · 스킬 drm-office-read 의 `scripts/` 나 곁말 든 사본이 있을 때만 돈다 (repo-copies.sh · dist.sh 와 같은 자).
# ⚠ 형제가 없는 기계에서는 2 (안 잰 자리)로 말하고 넘어간다.
set -u

# ── 담긴 것 확인 ─────────────────────────────────────────────────────────────
# `--no-renames` — 옮긴 파일은 떠난 자리도 바뀐 것이다(`_check/` 밖으로 옮긴 사본도 문을 연다).
staged="$(git -c core.quotePath=false diff --cached --name-only --no-renames 2>/dev/null || true)"
[ -n "$staged" ] || exit 0

nl='
'
has_target=0
case "$nl$staged$nl" in
    *"${nl}_check/"*|*"${nl}seeds/"*|*"${nl}.claude/skills/drm-office-read/scripts/"*) has_target=1 ;;
esac

# 곁말 든 사본의 폴더 — 형제 저장소에서는 `_check/` 밖에도 빌린 사본이 선다(앱 모듈 따위). 곁말은 머리말(`HEAD_LINES` 40줄)에 산다.
#   이 문은 글롭으로 못 적어 선언은 [always] 다(깨우는 경로가 없다 — 러너가 늘 띄운다).
# 씨앗 진본을 든 제 나무는 정한 폴더 둘(게이트웨이 가족 · 스킬 drm-office-read 의 `scripts/`)만 재니 머리를 안 읽는다 — 읽은 폴더를 쓰는 갈래가 없다.
marked=""
[ -f "seeds/check/_check/borrowed_check.py" ] || while IFS= read -r _f; do
    [ -f "$_f" ] || continue
    head -n 40 "$_f" 2>/dev/null | grep -qF '**빌려 온 자다**' || continue
    _d="$(dirname "$_f")"
    case " $marked " in *" $_d "*) ;; *) marked="$marked $_d" ;; esac
    has_target=1
done <<EOF
$staged
EOF

[ "$has_target" -eq 1 ] || exit 0

# ── 파이썬 찾기 ─────────────────────────────────────────────────────────────
# 파이썬은 **불러 보고** 고른다 — 씨앗의 `_py.sh` 가 그 자다(환경변수 PY → .venv → 시스템 · 각각 `-c ""` 로 확인).
# 존재(`command -v`)로 고르면 윈도우의 스토어 `python3` 껍데기를 잡아 49 로 죽는다 — 씨앗 커밋마다 막혔다(0028 · #86).
# 자리는 셋 — 씨앗 진본을 든 저장소 · 씨앗을 받아 `_check/` 에 둔 저장소 · 홈 씨앗. 없으면 「못 쟀다」(2).
_py_sh=""
for _cand in seeds/check/_check/_py.sh _check/_py.sh "$HOME/.claude/seeds/check/_check/_py.sh"; do
    [ -f "$_cand" ] && { _py_sh="$_cand"; break; }
done
[ -n "$_py_sh" ] || {
    printf '· 파이썬을 고를 _py.sh 가 없어 borrowed 검사를 못 쟀다(홈 씨앗이 안 깔렸다 — deploy.ps1).\n' >&2
    exit 2
}
# shellcheck source=seeds/check/_check/_py.sh # 자리는 위에서 고르고, 진본은 이것이다
. "$_py_sh"     # $PY 가 선다 — 못 고르면 저쪽이 「python 이 없다」 한 줄과 2 로 나간다
_py="$PY"

# ── 실행할 자리 결정 ─────────────────────────────────────────────────────────
if [ -f "seeds/check/_check/borrowed_check.py" ] && [ -d "seeds/gateway/_check" ]; then
    # claude-config 저장소 제 나무 — 게이트웨이 가족과 스킬 drm-office-read 의 씨앗 사본 폴더. 가장 나쁜 판정이 선다(1 이 2 를 이긴다)
    out="" rc=0
    for _d in seeds/gateway/_check .claude/skills/drm-office-read/scripts; do
        _o="$("$_py" -X utf8 seeds/check/_check/borrowed_check.py "$_d" --seeds seeds 2>&1)"
        _r=$?
        out="$out== $_d
$_o
"
        if [ "$_r" -eq 1 ] || { [ "$_r" -eq 2 ] && [ "$rc" -eq 0 ]; }; then rc=$_r; fi
    done
elif [ -f "_check/borrowed_check.py" ]; then
    # 형제 저장소 (배포본이 도는 자리) — `_check/` 와 곁말 든 사본의 폴더마다. 가장 나쁜 판정이 선다(1 이 2 를 이긴다)
    out="" rc=0
    case " $marked " in *" _check "*) ;; *) marked="_check$marked" ;; esac
    for _d in $marked; do
        _o="$("$_py" -X utf8 _check/borrowed_check.py "$_d" 2>&1)"
        _r=$?
        out="$out== $_d
$_o
"
        if [ "$_r" -eq 1 ] || { [ "$_r" -eq 2 ] && [ "$rc" -eq 0 ]; }; then rc=$_r; fi
    done
else
    # 잴 자리가 없는 저장소
    exit 0
fi

if [ "$rc" -eq 0 ]; then
    exit 0
elif [ "$rc" -eq 2 ]; then
    printf '%s\n' "$out" >&2
    exit 2
else
    printf '%s\n' "$out" >&2
    exit 1
fi
