# ── `dirname` 의 답을 `_dir` 에 둔다 — 경로가 `/` 만 쓰는 꼴이면 셸이 낸다 ─────────────
#    규칙은 POSIX 그대로다: 꼬리 `/` 를 떼고 · 마지막 토막을 떼고 · 꼬리 `/` 를 다시 뗀다. 남는 것이 없으면 `/`, `/` 가 없었으면 `.`.
#    ⚠ 이 PC 의 coreutils 는 `\` 를 구분자로 읽고 드라이브(`C:` → `C:`)와 머리 `//`(→ `//`)를 따로 다룬다 — 그 꼴은 셸이 같은 답을
#      못 내므로 `dirname` 에 그대로 묻는다.
_dir_of() {  # _dir_of <경로>
  case "$1" in *\\*|*:*|//*) _dir="$(dirname "$1")"; return 0 ;; esac
  _dir="$1"
  while :; do case "$_dir" in /) break ;; */) _dir="${_dir%/}" ;; *) break ;; esac; done
  case "$_dir" in
    /)   return 0 ;;
    */*) _dir="${_dir%/*}" ;;
    *)   _dir=.; return 0 ;;
  esac
  while :; do case "$_dir" in */) _dir="${_dir%/}" ;; *) break ;; esac; done
  [ -n "$_dir" ] || _dir=/
}

