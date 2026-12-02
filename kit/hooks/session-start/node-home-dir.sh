# ── 홈 배선의 자리와 이름 — 전역 선언의 node-link 이름이 저장소 밖에서도 풀리게 하는 자리 ──
#    저장소 배선(`wire_tool`)은 저장소 `node_modules` 안만 잇는다. 저장소 밖의 소비자(전역 스킬이 제 자리에 둔 스크립트)는 제
#    자리에서 위로 · NODE_PATH · Node 전역 폴더로만 이름을 찾고, npm 전역 자리는 그 어디에도 안 든다. Node 전역 폴더 가운데
#    홈의 `.node_modules` 는 환경변수 없이 모든 node 가 보는 자리라 거기 잇는다 — 이미 열린 셸에도 바로 든다. 잇는 것은
#    설치의 전역 걸음(`wire_node_home`)이 든다. 여기는 그 자리 · 이름과, 세션이 매번 보는 대조(`node_home_missing`)다.
#    전역 선언만 홈에 잇는다 — 저장소 선언(`tools.conf`)의 node-link 는 그 저장소 안의 소비자 몫이다. 잇는 것은 선언한 이름
#    하나씩이다 — npm 전역 폴더를 통째로 이으면 선언 안 한 패키지까지 모든 node 의 해석에 끼어든다.
#    ⚠ 이 자리는 CommonJS `require` 만 본다 — ESM `import` 는 Node 전역 폴더를 안 본다.

# node_home_dir — Node 가 보는 홈을 `NODE_HOME` 에 세운다 · 홈이 없으면 1
#   Node 가 고르는 법을 따른다 — 윈도는 USERPROFILE, 그 밖은 HOME. Git Bash 의 HOME 은 USERPROFILE 과 갈릴 수 있다. 어긋나면
#   잇고 나서 node 에 되묻는 자리(`wire_node_home`)가 진다. 프로세스를 안 띄운다 — 세션마다 도는 대조가 부른다.
node_home_dir() {
  if [ "$OS" = windows ]; then NODE_HOME="${USERPROFILE:-}"; NODE_HOME="${NODE_HOME//\\//}"
  else NODE_HOME="${HOME:-}"; fi
  [ -n "$NODE_HOME" ]
}

# node_home_wanted <선언파일> — 홈에 이을 이름을 「절 이름<탭>모듈」 줄로 낸다 · 늘 0
#   `wiring = node-link` 이고 on-demand 가 아닌 절이다 — on-demand 는 훅이 안 까는 도구라 이을 실물이 없다. 모듈은
#   `probe-target` 이다(`wire_tool` 이 저장소에 잇는 이름과 같다). 읽는 자는 `decl_pick_v` 와 같다 — 줄 머리의 키 · 첫 값이
#   이긴다 · `#` 뒤는 주석 · CRLF 를 걷는다. 파일을 한 번만 읽는다 — 세션마다 도는 대조가 부르므로 절마다 awk 를 안 띄운다.
#   읽는 것은 셸이다(`read` 고리 · 프로세스 없음). 줄마다 하는 일 — 꼬리 CR 하나를 떼고, `[` 로 열면 새 절(이름은 `[` · `]` 를 다
#   걷고 꼬리 공백을 뗀 글자), 절 안의 줄은 첫 `#` 과 그 앞 공백부터 끝까지 떼고(그 뒤 꼬리 공백은 안 뗀다 — `#` 이 없으면
#   그대로다), 값은 첫 `=` 과 뒤따르는 공백까지 떼고 꼬리 공백을 뗀 글자다. 키는 줄 머리에서 읽는다(앞 공백이 있으면 안 맞는다).
#   절 이름을 부르는 고리 밖 한 번만 낸다(`_nhw_flush`).
node_home_wanted() {
  [ -f "$1" ] || return 0
  _nws=''; _nww=''; _nwt=''; _nwo=''; _nwgw=''; _nwgt=''; _nwgo=''
  while IFS= read -r _nwl || [ -n "$_nwl" ]; do
    _nwl="${_nwl%$'\r'}"
    case "$_nwl" in
      '['*)
        _nhw_flush
        _nws="${_nwl//[][]/}"
        while :; do case "$_nws" in *[[:space:]]) _nws="${_nws%?}" ;; *) break ;; esac; done
        _nww=''; _nwt=''; _nwo=''; _nwgw=''; _nwgt=''; _nwgo=''
        continue ;;
    esac
    [ -n "$_nws" ] || continue
    case "$_nwl" in
      *'#'*) _nwl="${_nwl%%#*}"
             while :; do case "$_nwl" in *[[:space:]]) _nwl="${_nwl%?}" ;; *) break ;; esac; done ;;
    esac
    case "$_nwl" in
      *=*) _nwv="${_nwl#*=}"
           while :; do case "$_nwv" in [[:space:]]*) _nwv="${_nwv#?}" ;; *) break ;; esac; done ;;
      *)   _nwv="$_nwl" ;;
    esac
    while :; do case "$_nwv" in *[[:space:]]) _nwv="${_nwv%?}" ;; *) break ;; esac; done
    for _nwk in wiring probe-target on-demand; do
      case "$_nwl" in "$_nwk"*) ;; *) continue ;; esac
      _nwr="${_nwl#"$_nwk"}"
      while :; do case "$_nwr" in [[:space:]]*) _nwr="${_nwr#?}" ;; *) break ;; esac; done
      case "$_nwr" in =*) ;; *) continue ;; esac
      case "$_nwk" in
        wiring)       [ -n "$_nwgw" ] || { _nww="$_nwv"; _nwgw=1; } ;;
        probe-target) [ -n "$_nwgt" ] || { _nwt="$_nwv"; _nwgt=1; } ;;
        on-demand)    [ -n "$_nwgo" ] || { _nwo="$_nwv"; _nwgo=1; } ;;
      esac
    done
  done < "$1"
  _nhw_flush
}
_nhw_flush() {  # 고리가 읽은 절 하나를 낸다 — node-link 이고 on-demand 가 아니고 모듈이 있을 때만
  [ -n "$_nws" ] && [ "$_nww" = node-link ] && [ "$_nwo" != yes ] && [ -n "$_nwt" ] && printf '%s\t%s\n' "$_nws" "$_nwt"
  return 0
}

# node_home_missing — 0 = 홈 배선이 빠진 이름이 있다 · 1 = 다 섰거나 볼 것이 없다. 세션(auto)의 지문 게이트가 부른다
#   지문이 아니라 그 자리를 본다 — 링크는 선언이 그대로여도 사라진다(비영속 홈 · 사람의 정리 · 지워진 전역 패키지). 지문만
#   보면 도장이 남은 기계는 영영 다시 안 건다.
#   있나만 본다(`-e` — 링크면 따라간다). 무엇을 가리키나는 설치가 가른다 — 여기서 물으면 `npm root -g` 가 세션마다 뜬다.
#   지난 전역 설치가 그 이름의 실패를 적었으면 빠진 것으로 안 센다 — 막힌 자리를 매 세션 다시 띄우면 비용만 든다. 그 실패는
#   침묵 갈래가 매 세션 알리고, 다시 까는 손은 deploy.ps1 · --install 이 든다(전역 지문을 실패가 남아도 굳히는 것과 같은 결).
node_home_missing() {
  node_home_dir || return 1
  _nhq="$(node_home_wanted "$GCONF")"
  [ -n "$_nhq" ] || return 1
  while IFS="$_TAB" read -r _nhn _nhm; do
    [ -e "$NODE_HOME/.node_modules/$_nhm" ] && continue
    _nhf=''
    if [ -s "$GFAILS" ]; then
      while IFS="$_TAB" read -r _nhk _nhr; do
        [ "$_nhk" = "$_nhn" ] && { _nhf=1; break; }
      done < "$GFAILS"
    fi
    [ -n "$_nhf" ] || return 0
  done <<EOF
$_nhq
EOF
  return 1
}

