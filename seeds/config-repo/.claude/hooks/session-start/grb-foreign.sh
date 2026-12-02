# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 다른 손이 든 릴리스 바이너리인가 — 그 이름이 winget 자리(`GRB_FOREIGN_ROOTS`)에서 PATH 에 닿나 ──────────
#    닿으면 설치기의 winget 이 그 도구를 들고, 훅은 깔지도 올리지도 않는다 — 훅이 제 자리에 한 벌 더 놓으면 한 도구가
#    두 길로 서고, 판이 갈리는 날 PATH 앞자리가 어느 쪽이냐에 따라 조용히 어긋난다.
#    다른 손은 winget 하나다 — 배포판의 낡은 판 · 켜진 venv · 저장소 감싸개는 훅이 제 자리를 앞에 세워 일부러 가리는
#    것이라, 그것까지 다른 손으로 보면 훅이 도구를 안 깔거나 안 올린다. 리눅스는 그 자리가 비어(`GRB_FOREIGN_ROOTS`) 이
#    가름이 통째로 없다 — 훅이 `/usr/local/bin` 에 놓아 배포판 것을 가린다.
#    PATH 의 모든 자리를 본다 — Git Bash 는 `~/bin` 을 PATH 앞에 세워 첫 자리가 늘 훅 것이라, 두 벌이 된 기계에서 첫
#    자리만 보면 winget 것을 못 본다. winget 자리에서 못 찾으면 사용자 PATH 를 따라잡고 한 번 더 본다(`path_catchup` —
#    프로브가 「닿나」를 재는 것과 같은 자). 윈도우는 경로의 대소문자를 안 가려 굳힌 자리(`pwd -P`)를 낮춰서 견준다.
#    ⚠ 문장으로 부르고 값은 `GRB_FOREIGN` 에서 읽는다 — 명령 치환으로 부르면 따라잡은 PATH 가 서브셸에 갇힌다.
#    ⚠ `LOCALAPPDATA` 는 `cygpath -u` 로 옮긴다 — 글자 치환으로 안 옮긴다. Git Bash 는 윈도 PATH 를 마운트 표대로 옮겨
#      마운트 밑의 자리를 `/c/…` 가 아니라 마운트 꼴(`/tmp/…`)로 낸다 — 같은 자로 옮겨야 PATH 자리와 견줘진다. 프로세스라
#      한 실행에 한 번만 옮긴다(`GRB_FOREIGN_LAD`).
grb_foreign() {  # grb_foreign <실행 이름> — 0 = winget 의 것이 닿는다(그 경로가 `GRB_FOREIGN`) · 1 = 아니다
  GRB_FOREIGN=''
  { [ -n "$GRB_FOREIGN_ROOTS" ] && [ -n "${LOCALAPPDATA:-}" ]; } || return 1
  if [ -z "${GRB_FOREIGN_LAD:-}" ]; then
    GRB_FOREIGN_LAD="$(cygpath -u "$LOCALAPPDATA" 2>/dev/null)" || return 1
    _gfp="$(cd "$GRB_FOREIGN_LAD" 2>/dev/null && pwd -P)" && GRB_FOREIGN_LAD="$_gfp"
    GRB_FOREIGN_LAD="${GRB_FOREIGN_LAD,,}"
  fi
  _gfl="$GRB_FOREIGN_LAD"
  while :; do
    while IFS= read -r _gfp; do
      [ -n "$_gfp" ] || continue
      _gfd="$(cd "${_gfp%/*}" 2>/dev/null && pwd -P)" || continue
      _gfd="${_gfd,,}/"
      for _gfr in $GRB_FOREIGN_ROOTS; do
        case "$_gfd" in "$_gfl/${_gfr,,}/"*) GRB_FOREIGN="$_gfp"; return 0 ;; esac
      done
    done <<EOF
$(type -aP "$1" 2>/dev/null)
EOF
    path_catchup || return 1
  done
}

