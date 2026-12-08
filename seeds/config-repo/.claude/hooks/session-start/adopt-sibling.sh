# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── `.git` 없는 폴더를 그 자리에서 원격의 저장소로 세운다. 늘 0 ──
#    init → origin 을 걸고 받기 → 원격 기본 갈래를 따라 꺼낸다. 폴더의 파일은 그대로 두고, 원격이 든 경로만 채운다 —
#    원격이 같은 경로를 든 파일이 있으면 git 이 꺼내기를 멈추고, 그때는 세운 `.git` 을 걷어 폴더를 처음 꼴로 돌려 둔다
#    (반쯤 선 저장소를 남기면 다음 회차가 `.git` 을 보고 건너뛰어 영영 안 받는다). 겹친 경로는 git 의 줄이 말한다.
adopt_sibling() {  # adopt_sibling <자리> <주소>
  if git -C "$1" init -q &&
     git -C "$1" remote add origin "$2" &&
     git -C "$1" fetch -q origin &&
     git -C "$1" remote set-head origin -a >/dev/null; then
    _asb="$(git -C "$1" symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null)"; _asb="${_asb#origin/}"
    if [ -n "$_asb" ] && git -C "$1" checkout -q -b "$_asb" --track "origin/$_asb"; then
      return 0
    fi
    echo "$PROJECT_NAME: ⚠ $(basename "$1") — 원격과 같은 경로의 파일이 폴더에 있어 못 꺼냈다. 그 파일을 옮기고 설치를 다시 돌린다"
  else
    echo "$PROJECT_NAME: ⚠ $(basename "$1") 받기 실패 — 주소 · 계정 · 망을 본다"
  fi
  rm -rf "$1/.git"
  return 0
}

# 빨리감기를 막는 파일이 다 DRM 이 감싼 사본이면 백업하고 커밋본으로 되돌린다 — 갈래 `--clear-drm` 이 부른다.
#   회사 PC 의 Fasoo DRM 은 작업 트리의 오피스 · PDF 를 감싸 바이트를 바꾸고, git 은 그것을 손질로 읽어 그 파일을 바꾸거나
#   지우는 당김을 「덮어쓰면 날아간다」로 멈춘다 — 설치 · 배포의 당김이 날마다 같은 자리에서 지고 그 PC 는 옛 판에 묶인다.
#   받는 것 — 저장소 · 병합할 커밋(이름이나 sha). 내는 것 — 되돌린 파일마다 stdout 한 줄(`<경로> — 감싼 판: <백업 자리>`),
#   아무것도 안 건드린 까닭은 stderr 한 줄. 끝 — 0 막는 것이 없다 · 다 되돌렸다 / 1 감싼 사본이 아닌 막는 파일이 있어 아무것도
#   안 건드렸다 / 2 못 쟀다(커밋 · 표지 · 작업 트리를 못 읽었다 · 백업이나 되돌리기가 졌다).
#   부작용 — 감싼 판을 백업 자리(`~/.paisetup/backups/<시각>/<홈 기준 자리>` — 손 `tool-homes.py` 의 백업과 같은 규약)에 두고
#   그 파일을 HEAD 의 판으로 되돌린다.
# 감싼 사본은 둘을 다 채운 파일이다 — 작업 파일의 머리에 감싼 표지가 들고, HEAD 의 그 파일 머리에는 안 든다. 커밋본부터 감싼
#   채 담긴 파일(DRM 시험 재료)은 다시 감싸여도 손질로 안 뜨고, 표지 없는 손질은 사람의 것이다. 표지와 머리 길이는 곁의 DRM
#   길잡이(`drm-guide.py` 의 `FASOO_MARK` · `HEAD_BYTES`)에서 읽는다 — 여기 따로 적으면 길잡이가 표지를 고친 날 이쪽만 낡는다.
# ⚠ 감싼 판은 풀어 견줄 수 없어 그 안에 사람이 고친 것이 있는지 모른다 — 그래서 버리지 않고 늘 백업한다.
# ⚠ 하나라도 감싼 사본이 아니면 아무것도 안 건드린다 — 남은 하나가 어차피 당김을 막아, 되돌리기만 하고 전진은 못 한다(배포의
#   `Clear-PlantedCopies` 와 같은 규칙). 막는 파일은 들어올 커밋이 건드리는 파일 가운데 작업 트리 · 인덱스에서 바뀌었거나 git 이
#   모르는 것이다(작업 트리에서 지운 것은 뺀다) — 들어올 커밋이 안 건드리는 감싼 파일은 빨리감기를 안 막으니 두고 본다.
# ⚠ 경로는 글자 그대로 넘긴다(`--literal-pathspecs`) — 받아 온 재료의 이름에는 `[기타]` 같은 글롭 글자가 든다.
# ⚠ 머리를 재는 파이프는 `pipefail` 밖에서 돈다 — 표지를 찾은 grep 이 먼저 끝나면 앞의 git 이 SIGPIPE 로 지고, 그 끝 값이 판정을
#   「표지 없음」으로 뒤집는다.
clear_drm_wrapped() {  # clear_drm_wrapped <저장소> <병합할 커밋>
  _cdg="$(dirname "$_self")/drm-guide.py"
  _cdm="$(sed -n "s/^FASOO_MARK = b'\([A-Za-z0-9]*\)'.*/\1/p" "$_cdg" 2>/dev/null)"
  _cdn="$(sed -n 's/^HEAD_BYTES = \([0-9][0-9]*\).*/\1/p' "$_cdg" 2>/dev/null)"
  if [ -z "$_cdm" ] || [ -z "$_cdn" ]; then
    printf '감싼 표지를 못 읽었다(%s)\n' "$_cdg" >&2; return 2
  fi
  if ! _cdt="$(git -C "$1" rev-parse -q --verify "$2^{commit}" 2>/dev/null)"; then
    printf '병합할 커밋 「%s」 을 못 읽었다\n' "$2" >&2; return 2
  fi
  # 앞서 있거나 갈라진 나무 — 앞서 있으면 merge 가 할 일이 없고, 갈라졌으면 되돌려도 빨리감기가 안 선다
  git -C "$1" merge-base --is-ancestor HEAD "$_cdt" 2>/dev/null || return 0
  # 두 목록 다 `-z` 로 받는다 — 상태 줄은 빈칸이 든 경로를 따옴표로 감싸고 이름 목록은 안 감싸, 그대로 견주면 안 맞는다
  if ! _cdi="$(git -C "$1" diff -z --name-only --no-renames HEAD "$_cdt" 2>/dev/null | tr '\0' '\n')"; then
    printf '들어올 파일을 못 쟀다\n' >&2; return 2
  fi
  [ -n "$_cdi" ] || return 0
  if ! _cds="$(git -C "$1" status -z --porcelain=v1 --untracked-files=all --no-renames 2>/dev/null | tr '\0' '\n')"; then
    printf '작업 트리를 못 쟀다\n' >&2; return 2
  fi
  # 막는 파일 — 들어올 파일 가운데 상태 줄에 뜬 것. 줄은 `XY <경로>` 이고 경로는 글자 그대로다. 작업 트리에서 지운 파일(` D`)은
  #   빨리감기가 그대로 받아 막지 않는다.
  # ⚠ 들어올 목록에 드나는 파이프 없이 가른다(`case`) — 목록이 파이프 버퍼를 넘으면 `grep -q` 가 먼저 끝나 앞의 printf 가 SIGPIPE
  #   로 지고, pipefail 아래서 그 막는 파일이 「안 들어온다」로 빠진다. 상태 줄마다 프로세스를 띄우지 않는 값도 든다.
  _cdi="
$_cdi
"
  _cdw=""; _cdk=""
  while IFS= read -r _cde; do
    [ -n "$_cde" ] || continue
    _cdp="${_cde#???}"
    case "$_cdi" in *"
$_cdp
"*) ;; *) continue ;; esac
    _cdxy="${_cde%"${_cde#??}"}"
    [ "$_cdxy" != " D" ] || continue
    if [ "$_cdxy" != " M" ]; then
      _cdk="$_cdp 는 감싼 사본의 꼴이 아니다(상태 '$_cdxy')"; break
    fi
    if ! ( set +o pipefail; head -c "$_cdn" -- "$1/$_cdp" 2>/dev/null | LC_ALL=C grep -qaF -- "$_cdm" ); then
      _cdk="$_cdp 는 머리에 감싼 표지가 없다 — 사람이 고친 것으로 본다"; break
    fi
    if ( set +o pipefail; git -C "$1" cat-file blob "HEAD:$_cdp" 2>/dev/null | head -c "$_cdn" | LC_ALL=C grep -qaF -- "$_cdm" ); then
      _cdk="$_cdp 는 커밋본부터 감싼 채 담겼다 — 감싼 사본과 손질이 안 갈린다"; break
    fi
    _cdw="$_cdw$_cdp
"
  done <<EOF
$_cds
EOF
  if [ -n "$_cdk" ]; then printf '%s\n' "$_cdk" >&2; return 1; fi
  [ -n "$_cdw" ] || return 0

  # 백업 자리 — 한 번 부를 때 한 자리. 같은 초에 또 서면 `-2` · `-3` … 을 단다(손의 백업과 같은 규약)
  _cdr="$(cd "$1" && pwd)"
  case "$_cdr/" in "$HOME"/*) _cdh="${_cdr#"$HOME"/}" ;; *) _cdh="$(basename "$_cdr")" ;; esac
  _cdb="$HOME/.paisetup/backups/$(date +%Y%m%d-%H%M%S)"; _cdb0="$_cdb"; _cdx=2
  while [ -e "$_cdb" ]; do _cdb="$_cdb0-$_cdx"; _cdx=$((_cdx + 1)); done
  while IFS= read -r _cdp; do
    [ -n "$_cdp" ] || continue
    if ! { mkdir -p "$(dirname "$_cdb/$_cdh/$_cdp")" && cp -p -- "$1/$_cdp" "$_cdb/$_cdh/$_cdp"; }; then
      printf '%s 를 백업하지 못했다(%s) — 아무것도 안 되돌렸다\n' "$_cdp" "$_cdb" >&2; return 2
    fi
  done <<EOF
$_cdw
EOF
  while IFS= read -r _cdp; do
    [ -n "$_cdp" ] || continue
    _cdbw="$(cygpath -w "$_cdb/$_cdh/$_cdp" 2>/dev/null)" || _cdbw="$_cdb/$_cdh/$_cdp"
    if ! git --literal-pathspecs -C "$1" checkout -q -- "$_cdp" 2>/dev/null; then
      printf '%s 를 되돌리지 못했다 — 감싼 판은 %s 에 있다\n' "$_cdp" "$_cdbw" >&2; return 2
    fi
    printf '%s — 감싼 판: %s\n' "$_cdp" "$_cdbw"
  done <<EOF
$_cdw
EOF
  return 0
}

# 저장소가 제 세션 시작 일을 두는 자리(`.claude/hooks/repo-start.sh`) — 있으면 부르고 없으면 조용하다. 늘 0.
#   몸통은 무엇을 할지 모른다 — 기전만 여기 살고 정책은 저장소가 든다. 목록을 안 들므로 쓰는 저장소가 늘어도 안 낡는다.
#   자리가 여기인 까닭 — `.claude/settings.json` 은 배포가 통째로 덮는 파일이라(`deploy.repofiles.conf`), 저장소 제 훅을
#   거기 등록하면 다음 배포가 지운다. claude-config 를 안 붙인 세션은 그 파일이 관리 대상인 줄 알 길이 없다.
#   진다고 세션을 안 죽인다 — 저장소 제 일이라 사유만 내고 간다(`set -e` 가 없어도 `||` 로 명시해 둔다). 그 말은 stdout
#   이다 — 세션이 읽어야 손이 진 줄을 안다(머리말 「말은 stdout 으로」). 타임아웃은 안 씌운다(당김과 같은 결) — 오래 끄는
#   손은 세션 시작을 그만큼 늦추므로 막는 것은 저장소 몫이다.
#   auto 에만 선다 — 이 자리의 뜻이 「당김이 설 수 있는 꼴로 만든다」라 당김이 없는 갈래에는 지킬 것이 없다.
run_repo_start() {
  _rs="$PROJECT_DIR/.claude/hooks/repo-start.sh"
  [ -f "$_rs" ] || return 0
  sh "$_rs" || echo "$PROJECT_NAME: ⚠ 저장소 제 시작 일(.claude/hooks/repo-start.sh)이 졌다 — 저장소 제 일이라 넘어간다"
}

