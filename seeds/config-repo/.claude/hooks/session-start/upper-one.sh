# ── 한 글자를 대문자로 — 프로세스도 서브셸도 없이 ──────────────────────────
#   드라이브 문자를 굳히는 자리(`_canon_path`)에서만 쓴다. 답은 `_cpu` 에 둔다. `tr` 은 파일마다 프로세스를 하나 더 띄우고,
#   `${v^}` 는 bash 4 전용이라 `sh` 로 불린 자리에서 죽고, `$( )` 로 받으면 부를 때마다 서브셸이 선다 — `case` 는 내장이라
#   셋을 다 피한다.
_upper_one() {   # _upper_one <한 글자> — 대문자를 `_cpu` 에 둔다
  case "$1" in
    a) _cpu=A ;; b) _cpu=B ;; c) _cpu=C ;; d) _cpu=D ;; e) _cpu=E ;;
    f) _cpu=F ;; g) _cpu=G ;; h) _cpu=H ;; i) _cpu=I ;; j) _cpu=J ;;
    k) _cpu=K ;; l) _cpu=L ;; m) _cpu=M ;; n) _cpu=N ;; o) _cpu=O ;;
    p) _cpu=P ;; q) _cpu=Q ;; r) _cpu=R ;; s) _cpu=S ;; t) _cpu=T ;;
    u) _cpu=U ;; v) _cpu=V ;; w) _cpu=W ;; x) _cpu=X ;; y) _cpu=Y ;;
    z) _cpu=Z ;; *) _cpu="$1" ;;
  esac
}

