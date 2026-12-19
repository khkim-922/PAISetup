# ── 로컬 main 을 원격에 맞춘다 — main 이 아닌 갈래 위에서만. main 위라면 당김(`pull_ff`) 몫이다 ──
#    `origin/main` 과 로컬 main 은 마지막 fetch 때의 사진이다 — 원격이 그 뒤에 움직이면 사진이 낡고, 낡은 사진을 지금으로
#    읽으면 「main 이 뒤처졌다」 같은 거짓 판정이 선다. 작업 나무는 안 건드린다 — 참조 둘(추적 갈래 · 로컬 main)만 옮긴다.
#    부르는 자리는 둘이다 — 설치 걸음의 「로컬 main」 칸(기다린다) · 리눅스 auto(배경, `sync_main_bg`).
#    ⚠ 빨리감기만 한다 — 로컬 main 에 밀지 않은 커밋이 있으면 git 이 `non-fast-forward` 로 거절하고 그 사유가 실패로 남는다.
#      억지로 옮기면(`branch -f`) 그 커밋이 경고 없이 main 에서 떨어진다.
#    ⚠ refspec 을 두 칸 다 적는다 — 한 갈래만 받게 클론된 저장소는 `fetch <원격> main` 이 추적 갈래를 안 옮기고 FETCH_HEAD 만
#      써서, 사진이 그대로인데 성공으로 끝난다.
#    원격 이름을 안 박는다 — 당김과 같이 추적 설정에서 읽는다. 없으면 맞출 자리가 없어 조용히 물러난다.
#    얕게 받은 저장소는 거절을 한 번 더 따진다 — 리모트 하네스는 얕게(깊이 50) 받아, 원격이 그 창을 넘게 앞서면 로컬 main 과
#    추적 갈래의 창이 안 겹쳐 갈라지지 않았는데도 git 이 빨리감기를 증명하지 못해 거절한다. 그래서 지면 로컬 main 의 커밋
#    시각(epoch · 같은 초의 커밋도 든다) 이후까지만 깊이를 늘려 한 번 더 한다 — 그래도 지면 정말 갈라진 것이라 그 사유를
#    낸다. 받는 양은 로컬 main 이 뒤처진 만큼으로 끝난다.
_fetch_main() {  # _fetch_main <저장소> <원격> — 추적 갈래(강제)와 로컬 main(빨리감기만)을 옮긴다. 출력은 부른 쪽이 붙잡는다
  git -C "$1" fetch "$2" "+refs/heads/main:refs/remotes/$2/main" "refs/heads/main:refs/heads/main" 2>&1
}

sync_main() {  # sync_main <저장소> — 0=맞췄거나 맞출 것이 없다 · 1=졌다(사유는 stdout)
  git -C "$1" rev-parse --git-dir >/dev/null 2>&1 || return 0
  git -C "$1" show-ref --verify --quiet refs/heads/main || return 0
  [ "$(git -C "$1" symbolic-ref --short -q HEAD 2>/dev/null)" != main ] || return 0
  _sr="$(git -C "$1" config --get branch.main.remote 2>/dev/null)" || true
  [ -n "$_sr" ] || return 0
  # ⚠ `-q` 를 안 준다 — 주면 거절 줄(`! [rejected] … (non-fast-forward)`)까지 숨어 사유 없이 진다. 대신 출력을
  #   붙잡아 두고 질 때 마지막 시도의 것만 낸다 — 사유의 원문에 갱신 표나 얕은 판에서 다시 해 넘은 첫 거절이 섞이지 않게.
  _so="$(_fetch_main "$1" "$_sr")" && return 0
  if [ "$(git -C "$1" rev-parse --is-shallow-repository 2>/dev/null)" = true ]; then
    _since="$(git -C "$1" log -1 --format=%ct main 2>/dev/null)"
    if [ -n "$_since" ]; then
      _so="$(git -C "$1" fetch "$_sr" --shallow-since="$_since" main 2>&1)" &&
        _so="$(_fetch_main "$1" "$_sr")" && return 0
    fi
  fi
  printf '%s\n' "$_so"; return 1
}

# 리눅스 auto 에서 붙은 저장소마다 배경으로 맞춘다(리눅스는 이 함대에서 리모트 컨테이너뿐이다) · 늘 0.
#   머신이 처음 뜰 때는 설치 걸음의 「로컬 main」 칸이 맞추지만, 같은 머신에서 훅이 다시 돌면(대화 압축 · `/clear` — 대화마다
#   머신은 따로 뜬다) 훅이 auto 로만 돌고 auto 의 당김은 main 체크아웃에서만 움직인다 — 리모트 세션은 대개 `claude/*` 갈래
#   위라서 로컬 main 이 머신이 뜬 순간의 사진으로 남는다.
#   기다리지 않는다 — 세션 시작 시간을 안 늘린다. 그래서 이번 대화의 첫 판정에는 늦을 수 있다(원격을 판정하기 전에 fetch
#   하는 것은 규범 몫이다). 붙은 저장소를 다 돈다 — 리모트는 설정 저장소 훅 하나가 대표로 돌아 형제는 제 훅이 안 선다.
#   진 사유는 `.git/claude-main-sync.log` 에, 끝 값은 `.git/claude-main-sync.exit` 에 남고, 다음 세션이 끝 값이 0 이 아닐 때
#   한 줄로 말한다(`bg_fail_report`).
# ⚠ main 위면 표식(`pull_due`)을 찍기 전에 물러난다 — 찍으면 같은 저장소의 당김이 「방금 해 봤다」로 막힌다.
sync_main_bg() {  # sync_main_bg <저장소>
  [ "$(git -C "$1" symbolic-ref --short -q HEAD 2>/dev/null)" != main ] || return 0
  _gd="$(git -C "$1" rev-parse --absolute-git-dir 2>/dev/null)" || return 0
  _lg="$_gd/claude-main-sync.log"
  bg_fail_report "$1" "$_lg" "$_gd/claude-main-sync.last-fail" "지난 세션에 로컬 main 을 원격에 못 맞췄다"
  pull_due "$1" "$_gd" || return 0
  bg_launch "$_lg" sync_main "$1"
}

# 당김이 어디서 멈출지 저장소에 묻는다 — 저장소가 둔 손(`.claude/hooks/pull-target.sh`)이 있을 때. 늘 0.
#   몸통은 어느 커밋이 좋은지 모른다 — 기전만 여기 살고 정책은 저장소가 든다(`run_repo_start` 와 같은 갈림).
#   부르는 자리는 셋이다 — 세션 당김(`pull_ff`) · 당김 문 갈래(`--pull-target` — PowerShell 의 당김이 부른다) · 맨바닥 설치의
#   형제 받기(`gate_fresh_clone`). 같은 원격을 받는 자리가 다 이 한 자를 지나야 같은 커밋에서 선다.
#   받는 것 — 저장소 · 추적 원격 이름 · `.git` 자리. fetch 가 이긴 뒤에 부른다. 내는 것 — 판정에 적은 병합할 커밋의 sha 한 줄
#   (받은 커밋, 아니면 원격 끝) — 원격 끝을 못 읽었으면 `<원격>/main` 이름을 그대로 내 병합이 git 의 사유로 진다.
#   부작용 — 판정 한 줄(`<까닭> <병합할 커밋> — <원격>/main <그 커밋> · 덧말`)을 `.git/claude-pull-target.last`
#   에 덮어 쓴다. 까닭은 no-script · no-opinion · accepted · rejected 넷이다.
#   손과의 약속 — `sh pull-target.sh <원격>/main` · 자리는 저장소 뿌리 · stdin 은 비었다. 0 으로 끝나며 온전한 커밋 sha 한 줄을
#   내면 「거기까지」, 빈 출력이나 0 이 아닌 끝은 「의견 없음」이다. 받는 것은 그 sha 가 이 저장소의 커밋이고 `<원격>/main` 의
#   조상(같아도 된다)일 때뿐이다 — 의견이 없거나 답을 못 받으면 원격 끝을 병합한다. 손이 지거나 틀려도 당김은 그대로 선다.
#   손의 stderr 는 당김 로그로 흐른다 — 당김이 지면 사유의 원문에 함께 남는다.
# ⚠ 판정은 당김 로그에 안 쓴다 — 그 로그는 진 당김의 사유 원문이라, 판정 한 줄이 끼면 사유 줄이 없는 판에서 `git_why` 가
#   그 줄을 사유로 집는다. 답을 재는 git 의 stderr 도 버린다 — 그 `fatal:` 줄을 `git_why` 가 진 병합의 사유보다 먼저 집는다.
# ⚠ 꼴(16진 40 · 64자)부터 본다 — 답은 git 의 인자로 들어가, 이름(`HEAD` · 갈래)이나 `-` 로 시작하는 답이 거기 닿으면 엉뚱한
#   자리나 옵션으로 읽힌다. 끝의 CR 하나는 걷는다 — 윈도우에서 난 도구는 줄을 CRLF 로 끝내고 `$(…)` 는 LF 만 걷는다.
_pull_target() {  # _pull_target <저장소> <원격> <.git 자리>
  _ptip="$2/main"; _ptw="$_ptip"; _ptn=""
  _pts="$1/.claude/hooks/pull-target.sh"
  if [ ! -f "$_pts" ]; then
    _ptk=no-script
  else
    _pta="$(cd "$1" && sh "$_pts" "$_ptip" </dev/null)"; _ptx=$?
    _pta="${_pta%"$(printf '\r')"}"
    if [ "$_ptx" -ne 0 ] || [ -z "$_pta" ]; then
      _ptk=no-opinion; _ptn="손의 끝 값 $_ptx"
    else
      _ptk=rejected; _ptn="답 '$(printf '%s\n' "$_pta" | head -n 1 | cut -c1-80)'"
      case "$_pta" in
        *[!0-9a-f]*) _ptn="$_ptn — sha 꼴이 아니다" ;;
        *) if [ "${#_pta}" -ne 40 ] && [ "${#_pta}" -ne 64 ]; then
             _ptn="$_ptn — sha 꼴이 아니다"
           elif [ "$(git -C "$1" rev-parse -q --verify "$_pta^{commit}" 2>/dev/null)" != "$_pta" ]; then
             _ptn="$_ptn — 이 저장소의 커밋이 아니다"
           elif ! git -C "$1" merge-base --is-ancestor "$_pta" "$_ptip" 2>/dev/null; then
             _ptn="$_ptn — $_ptip 위에 없다"
           else
             _ptk=accepted; _ptw="$_pta"; _ptn=""
           fi ;;
      esac
    fi
  fi
  _ptt="$(git -C "$1" rev-parse -q --verify "$_ptip^{commit}" 2>/dev/null)" || _ptt="?"
  if [ "$_ptk" = accepted ]; then _ptm="$_ptw"; else _ptm="$_ptt"; fi
  printf '%s %s — %s %s%s\n' "$_ptk" "$_ptm" "$_ptip" "$_ptt" "${_ptn:+ · $_ptn}" 2>/dev/null >"$3/claude-pull-target.last" || true
  if [ "$_ptm" = "?" ]; then printf '%s\n' "$_ptw"; else printf '%s\n' "$_ptm"; fi
}

# 갓 받은 나무를 당김 문의 답에 세운다 — 맨바닥 설치가 형제를 막 clone 한 뒤. 늘 0.
#   clone 은 원격 끝을 받고, 그 뒤의 당김은 빨리감기만이라 뒤로 못 간다 — 끝이 빨갛고 손이 그 앞의 초록을 골라도 나무는
#   빨간 끝에 남는다. 그래서 이 자리도 세션 · 부팅 · 배포의 당김과 같은 자(`_pull_target`)에 묻는다.
#   받는 것 — 저장소. 내는 것 — 옮겼거나 못 옮겼을 때 한 줄(설치기 기록에 든다). 부작용 — 판정 한 줄(`_pull_target`) · main 의 자리.
#   옮기는 것은 갓 받은 꼴일 때뿐이다 — main 체크아웃이고 HEAD 가 원격 끝과 같다. `reset --keep` 이라 편집이 끼어 있으면 git 이
#   거절하고 나무는 원격 끝에 남는다.

gate_fresh_clone() {  # gate_fresh_clone <저장소>
  [ "$(git -C "$1" symbolic-ref --short -q HEAD 2>/dev/null)" = main ] || return 0
  _gfg="$(git -C "$1" rev-parse --absolute-git-dir 2>/dev/null)" || return 0
  _gfr="$(git -C "$1" config --get branch.main.remote 2>/dev/null)" || return 0
  _gfh="$(git -C "$1" rev-parse -q --verify HEAD 2>/dev/null)" || return 0
  [ "$_gfh" = "$(git -C "$1" rev-parse -q --verify "$_gfr/main^{commit}" 2>/dev/null)" ] || return 0
  _gft="$(_pull_target "$1" "$_gfr" "$_gfg")"
  [ "$_gft" != "$_gfh" ] || return 0
  if git -C "$1" reset -q --keep "$_gft" >/dev/null 2>&1; then
    printf '%s: %s — 당김 문이 원격 끝 %.7s 앞 %.7s 에 세웠다\n' "$PROJECT_NAME" "$(basename "$1")" "$_gfh" "$_gft"
  else
    printf '%s: ⚠ %s — 당김 문의 답 %.7s 로 못 옮겨 원격 끝 %.7s 에 둔다\n' "$PROJECT_NAME" "$(basename "$1")" "$_gft" "$_gfh"
  fi
  return 0
}

# 원격을 당긴다 — main 체크아웃일 때만 · 빨리감기로만 · 배경에서. 늘 0.
#   어디까지 — 원격 main 의 끝이다. 저장소가 손을 두면 그 손이 고른 그 위의 커밋이다(`_pull_target`). 빨리감기만이라 이미 그
#   커밋을 지난 나무는 그 자리에 선다.
#   타임아웃은 안 씌운다 — 왕복이 원래 느린 자리(당김 하나가 몇 초인 망)가 있어 느린 것과 막힌 것이 시간으로는 안 갈린다.
#   자르면 되던 당김까지 실패로 찍혀, 진단을 세우려다 없던 고장을 만든다 — 가르는 것은 사유다.
#   기다리지도 않는다 — 배경으로 띄우고 결과는 다음 세션이 본다. 세션 시작에 당김이 둘 서는데 확장은 초기화를 60초만
#   기다린다. 당긴 것이 이 세션에 안 보이는 값을 치른다 — 규범 · 선언이 바뀐 커밋은 다음 세션부터 선다. 진 사유는
#   `.git/claude-pull.log` 에, 끝 값은 `.git/claude-pull.exit` 에 남고 다음 세션이 끝 값이 0 이 아닐 때만 말한다
#   (`bg_launch` · `bg_fail_report`) — 이긴 당김이 stderr 에 남긴 말(자격 도우미의 오류 · 경고)은 조용하다.
# git 폴더와 지금 갈래는 한 번에 묻는다 — `rev-parse --absolute-git-dir --abbrev-ref=loose HEAD` 의 두 줄이다. `loose` 는
#   `symbolic-ref --short` 와 같은 줄임 규칙(앞선 규칙의 이름만 피한다 — `core.warnAmbiguousRefs` 를 안 탄다)이다.
#   갈래 줄이 `HEAD` 이거나 비면 `symbolic-ref` 에 다시 묻는다 — rev-parse 는 떨어진 HEAD 와 아직 커밋이 없는 갈래를 둘 다
#   `HEAD` 로 답하는데, 뒤엣것은 main 일 수 있다(`symbolic-ref` 가 그 이름을 낸다). 떨어진 HEAD 는 `symbolic-ref` 가 져서
#   빈 값이고 main 이 아니다. 그 두 꼴에서만 git 이 하나 더 뜬다.
pull_ff() {  # pull_ff <저장소> — main 체크아웃일 때만, 빨리감기로만, 배경에서
  [ -e "$1/.git" ] || return 0
  _gdh="$(git -C "$1" rev-parse --absolute-git-dir --abbrev-ref=loose HEAD 2>/dev/null)"
  _nl='
'
  _gd="${_gdh%%"$_nl"*}"; _hb=""
  case "$_gdh" in *"$_nl"?*) _hb="${_gdh#*"$_nl"}" ;; esac
  case "$_hb" in ''|HEAD) _hb="$(git -C "$1" symbolic-ref --short -q HEAD 2>/dev/null)" ;; esac
  [ "$_hb" = main ] || return 0
  [ -n "$_gd" ] || _gd="$(git -C "$1" rev-parse --absolute-git-dir 2>/dev/null)" || return 0
  _lg="$_gd/claude-pull.log"
  # 원문 보관과 경고는 `bg_fail_report` 한 자리다 — main 맞추기도 같은 것을 쓴다.
  bg_fail_report "$1" "$_lg" "$_gd/claude-pull.last-fail" "지난 세션의 원격 당김이 졌다"
  # 지난 당김이 저장소 손의 답을 물리쳤으면 한 줄 말한다 — 물리친 당김은 문이 꺼진 채 원격 끝까지 간 것이라, 판정 파일에만
  #   두면 손이 틀린 줄을 아무도 모른다. 판정은 저장소에 한 장이라 어느 당김(세션 · `--pull-target`)이 적었든 여기서 읽힌다.
  #   덧말(첫 ` · ` 뒤)이 답과 물리친 까닭이다.
  _ptl=""; [ -f "$_gd/claude-pull-target.last" ] && IFS= read -r _ptl < "$_gd/claude-pull-target.last"
  case "$_ptl" in
    rejected\ *) echo "$(basename "$1"): ⚠ 지난 당김이 저장소 손(.claude/hooks/pull-target.sh)의 답을 물리치고 원격 끝까지 갔다 — ${_ptl#* · } · 판정 $_gd/claude-pull-target.last" ;;
  esac
  pull_due "$1" "$_gd" || return 0
  # ⚠ `pull` 이 아니라 `fetch` + `merge` 다. `pull` 은 제 fetch 뒤 `FETCH_HEAD` 를 읽어 무엇을 병합할지 정하는데, 그 파일은
  #   저장소당 한 장이라 다른 git 이 같은 순간에 끼어들면 갈래가 두 줄 적히고 pull 이 그것을 병합 대상 둘로 읽어
  #   `fatal: Cannot fast-forward to multiple branches.` 로 진다. `merge` 에 이름 있는 자리(추적 갈래)를 주면 남이 그
  #   파일에 무엇을 쓰든 무관해진다.
  # 원격 이름을 안 박는다 — 추적 설정에서 읽는다. 못 읽으면 당길 자리가 없다는 뜻이라 조용히 물러난다.
  _rm="$(git -C "$1" config --get branch.main.remote 2>/dev/null)" || true
  [ -n "$_rm" ] || return 0
  bg_launch "$_lg" _pull_fetch_merge "$1" "$_rm" "$_gd"
}

# 배경 당김의 몸 — fetch · 멈출 자리 고르기 · merge. 끝 값이 곧 당김의 승패다(0=당겼다 · 아니면 진 걸음의 끝 값).
#   셋을 `&&` 로 잇는다 — 어느 걸음이 져도 끝 값이 0 이 아니어야 다음 세션이 「졌다」로 읽는다.
#   고르기는 fetch 뒤라야 한다 — 손과 몸통이 이번에 받은 `<원격>/main` 을 같이 본다.
_pull_fetch_merge() {  # _pull_fetch_merge <저장소> <원격> <.git 자리>
  git -C "$1" fetch -q "$2" main &&
    _to="$(_pull_target "$1" "$2" "$3")" &&
    git -C "$1" merge --ff-only -q "$_to"
}
