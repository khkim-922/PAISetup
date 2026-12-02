# ── 방금 당겨 봤나 — 한 세션에 같은 저장소를 여러 번 당기지 않는다 ──
#    한 세션에 이 훅이 두 번 불릴 수 있다(저장소 설정이 거는 것과 홈 훅이 거는 것) — 둘 다 제 저장소를 당기면 같은 당김이
#    두 번이다. 프로세스가 갈려 있어 메모리로는 못 가르고 표식 파일이 유일한 자리다.
#    성공 · 실패를 안 가리고 찍는다 — 비싼 쪽이 실패 갈래라 실패만 다시 도는 판이면 걷는 뜻이 없다. 당김 자체가 아니라
#    시도를 적는 것이라 이름도 그렇게 둔다.
#    ⚠ 표식은 `.git` 안에 둔다 — 작업 트리를 더럽히면 그 더러움이 다음 세션의 당김을 막아, 이 함수가 줄이려는 실패를 이
#      함수가 만든다.
#    git 폴더는 부른 쪽이 넘긴다 — 부르는 자리(`pull_ff` · `sync_main_bg`)가 같은 물음(`--absolute-git-dir`)을 바로 앞에서 했다.
#    표식의 시각은 부르는 그 순간에 읽는다(`stat` 하나 · 지금 시각은 bash 의 `EPOCHSECONDS`) — 같은 순간에 뜬 다른 훅이 찍은
#    표식을 봐야 이 함수의 뜻이 선다. 시각을 못 읽으면 0 이다(아주 옛 표식 — 당길 차례).
#    ⚠ sh 로도 돈다 — 당김 검사(`scripts/check-home-hook.sh`)가 이 함수를 떼어 sh 에서 부른다. bash 의 값이 없는 셸은 `date` 에 묻는다.
pull_due() {   # pull_due <저장소> <git 폴더> — 0=당길 차례 · 1=방금 다른 프로세스가 해 봤다
  _gd="${2:-}"
  [ -n "$_gd" ] || return 0
  _st="$_gd/claude-pull-attempted"
  if [ -f "$_st" ]; then
    _stm="$(stat -L -c %Y -- "$_st" 2>/dev/null)"
    case "$_stm" in ''|*[!0-9]*) _stm=0 ;; esac
    _stn="${EPOCHSECONDS:-$(date +%s)}"
    _age=$(( _stn - _stm ))
    [ "$_age" -ge 0 ] && [ "$_age" -lt "$PULL_TTL" ] && return 1
  fi
  : > "$_st" 2>/dev/null || true
  return 0
}

