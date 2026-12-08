# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 커밋 훅 배선 — `.githooks/` 를 둔 저장소만, 존재가 곧 선언이다. 늘 0 ───────
#    ⚠ 부르는 자리마다 맨 앞에 둔다(몸통 머리의 「가볍고 안 죽는 것을 앞에」). SessionStart 훅은 시간이 잘리므로 망을
#      타는 당김 뒤에 서면 느린 저장소에서 훅이 여기 닿기 전에 끊기고, 게이트가 안 걸린 채 커밋이 지나간다 — 그 부재는
#      조용하다. 로컬 `git config` 한 줄이라 앞에 둬서 잃는 것이 없다.
#    `--check` 는 이것을 안 부른다 — 재는 갈래가 상태를 바꾸면 판정이 늘 초록이 된다.
#    이미 그 값이면 안 쓴다 — 쓰는 자리(공통 git 폴더의 `config`)를 읽어 `[core]` 의 `hooksPath = .githooks` 한 줄만 있으면
#    `git config` 를 띄워도 바뀌는 것이 없다. 읽는 것은 쓰기가 닿는 그 파일 하나다 — 실제로 걸린 값(`hooks_wired`)이 아니다:
#    같은 폴더를 절대경로로 건 저장소도 이 걸음은 `.githooks` 로 고쳐 쓴다.
#    ⚠ 확실하지 않으면 쓴다 — 그 키가 둘 이상 · 따옴표 · 주석 · 이어 쓴 줄(`\`) · CR 을 든 줄 · 머리 줄에 붙은 키 · 못 읽는 파일 · `.git` 을
#      못 읽는 꼴(`git_dirs`) · `GIT_CONFIG` 가 선 환경. 더 쓰는 쪽이 틀리면 프로세스 하나가 들 뿐이다.
wire_commit_hooks() {
  [ -d "$PROJECT_DIR/.githooks" ] || return 0
  hooks_path_written && return 0
  git -C "$PROJECT_DIR" config core.hooksPath .githooks 2>/dev/null || true
}
hooks_path_written() {  # 0 = 쓰는 자리에 이미 `core.hooksPath = .githooks` 하나뿐이다 · 1 = 모른다 · 다르다
  _HP_KEY=hooksPath   # 읽는 키 — 값은 이 글자 길이 뒤에서 시작한다
  [ -z "${GIT_CONFIG+x}" ] || return 1
  git_dirs "$PROJECT_DIR" || return 1
  [ -f "$_gdc/config" ] && [ -r "$_gdc/config" ] || return 1
  _hpcore=''; _hpn=0; _hpok=''
  while IFS= read -r _hpl || [ -n "$_hpl" ]; do
    case "$_hpl" in *\\|*$'\r'*) return 1 ;; esac
    while :; do case "$_hpl" in [[:space:]]*) _hpl="${_hpl#?}" ;; *) break ;; esac; done
    case "$_hpl" in
      '['*)
        _hpclose=']'; _hps="${_hpl%%"$_hpclose"*}"; _hpt="${_hpl#*"$_hpclose"}"
        while :; do case "$_hpt" in [[:space:]]*) _hpt="${_hpt#?}" ;; *) break ;; esac; done
        case "$_hpt" in ''|'#'*|';'*) ;; *) return 1 ;; esac
        _hps="${_hps#[}"; _hps="${_hps,,}"
        _hpcore=''; [ "$_hps" = core ] && _hpcore=1 ;;
      '#'*|';'*|'') ;;
      *)
        [ -n "$_hpcore" ] || continue
        _hpk="${_hpl,,}"
        case "$_hpk" in hookspath|hookspath[[:space:]=]*) ;; *) continue ;; esac
        _hpn=$((_hpn + 1)); _hpok=''
        _hpv="${_hpl:${#_HP_KEY}}"
        while :; do case "$_hpv" in [[:space:]]*) _hpv="${_hpv#?}" ;; *) break ;; esac; done
        case "$_hpv" in =*) _hpv="${_hpv#=}" ;; *) continue ;; esac
        while :; do case "$_hpv" in [[:space:]]*) _hpv="${_hpv#?}" ;; *) break ;; esac; done
        while :; do case "$_hpv" in *[[:space:]]) _hpv="${_hpv%?}" ;; *) break ;; esac; done
        [ "$_hpv" = .githooks ] && _hpok=1 ;;
    esac
  done < "$_gdc/config"
  [ "$_hpn" -eq 1 ] && [ -n "$_hpok" ]
}

