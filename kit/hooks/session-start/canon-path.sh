# shellcheck disable=SC2154 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 경로 꼴 굳히기 — `/c/…` → `C:/…` ──────────────────────────────────────────
#   드라이브 문자는 대문자로 눌러 글롭이 내는 꼴(`home_hook_root` 의 `cygpath -m`)과 맞춘다. 답은 `_cpath` 에 둔다 —
#   `$( )` 로 받으면 부를 때마다 서브셸이 서고, 지문 한 번에 이 손을 경로마다 부른다.
_canon_path() {   # _canon_path <경로> — 굳힌 꼴을 `_cpath` 에 둔다
  _cpath="$1"
  case "$_cpath" in
    /?/*) _cpd="${_cpath#/}"; _cpd="${_cpd%%/*}"
          case "$_cpd" in
            [a-z]) _upper_one "$_cpd"; _cpd="$_cpu" ;;
          esac
          _cpath="$_cpd:/${_cpath#/?/}" ;;
  esac
}

