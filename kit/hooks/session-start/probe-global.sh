# ── 전역 갈래의 물음 — 저장소가 아니라 기계에게 묻는다. 0 이면 닿고 판도 맞다 ────────────────
#    `node-resolvable` 은 「이 저장소 안에서 import 되나」라 정션이 서기 전에 물으면 늘 진다 — 전역 고리가 그 물음을 쓰면
#    playwright 가 매번 지고 `npm install -g` 가 되풀이된다. 전역형 도구가 사는 자리는 `npm root -g` 이므로 거기서 묻는다:
#    그 폴더 밑에서 node 를 띄우면 맨 이름이 풀린다. 여전히 실행형이다 — 폴더가 있나로 안 묻는다(이 파일 머리말).
#    ⚠ 경로를 JS 소스에 안 박는다 — cwd 로 준다(`npm_global_version` 머리말과 같은 함정).
probe_global() {  # probe_global <선언파일> <이름>
  _pgk=''; _pgt=''
  decl_pick_v "$1" "$2" probe probe-target
  _pgk="${_dpv[0]:-}"; _pgt="${_dpv[1]:-}"
  case "$_pgk" in
    node-resolvable)
      npm_root_g || return 1
      _gr="$NPM_ROOT_G"
      ( cd "$_gr/.." 2>/dev/null &&
        node --input-type=module -e "await import('$_pgt')" ) >/dev/null 2>&1 || return 1 ;;
    *) probe_reach "$1" "$2" || return 1 ;;
  esac
  probe_pin "$1" "$2"
}

