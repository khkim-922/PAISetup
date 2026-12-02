# ── 파이썬 판 자 — 선언(probe = python-version)이 바닥을 들면 이 자로 잰다 ──
py_num() {  # py_num <해석기> — 3.13 → 313. 못 부르면 빈 값
  "$1" -c 'import sys; print(sys.version_info[0] * 100 + sys.version_info[1])' 2>/dev/null
}

ver_num() {  # ver_num <"3.12"> — 선언의 바닥 문자열을 같은 자로. 모양이 아니면 0
  case "$1" in
    *.*) _ma="${1%%.*}"; _mi="${1#*.}"; _mi="${_mi%%.*}"
         case "$_ma$_mi" in ''|*[!0-9]*) echo 0 ;; *) echo $(( _ma * 100 + _mi )) ;; esac ;;
    *) echo 0 ;;
  esac
}

