# shellcheck disable=SC2034 # 몸통과 조각이 전역 변수를 나눠 세우고 읽는다 — 파일 하나만 재면 안 쓰인 · 안 선 변수로 헛울린다
# ── 표식이 날수를 넘겼나 — `find <파일> -mtime +<날수>` 가 그 파일을 내나와 같은 답이다 ──────────────────
#    `-mtime +N` 은 지난 시간을 24시간으로 나눈 몫(버림)이 N 보다 큰 파일이다 — 곧 (N+1)×24시간 이상 지난 파일이다.
#    세션(auto)은 표식 셋(`PC_WIDE_STAMP` · `PC_WIDE_SEEN` · `FRESH`)의 시각을 처음 물을 때 `stat` 하나로 같이 읽어 두고 그 값으로
#    답한다(`MT_SNAP` 이 서 있을 때 · 표식마다 `find` 를 띄우면 셋이다). 그 세션 안에서 셋을 고쳐 쓰는 자리는 다 그 셋을 읽은
#    뒤에 선다 — 열쇠 적기(`pc_wide_mark`) · 「돌고 있다」(`PC_WIDE_SEEN` — 읽는 자는 형제 세션 갈래뿐이다) · 처음 표식(`FRESH` —
#    없을 때만 쓰고 그때는 안 읽는다).
#    ⚠ 읽어 둔 값이 없으면(그 갈래가 아니다 · 그때 없던 파일 · `stat` 이 숫자를 안 냈다) 그 파일에 `find` 를 띄운다 — 답을 지어내지 않는다.
#    지금 시각은 bash 가 낸다(`EPOCHSECONDS` — 5.0 부터 · 그 앞 판은 `date` 에 묻는다).
mtime_over() {  # mtime_over <파일> <날수> — 0 = 넘겼다 · 1 = 안 넘겼다 · 없는 파일
  if [ -n "${MT_SNAP:-}" ]; then
    if [ "$MT_SNAP" = want ]; then
      MT_SNAP=got; MT_LINES="$(stat -c '%Y %n' -- "${PC_WIDE_STAMP:-}" "${PC_WIDE_SEEN:-}" "${FRESH:-}" 2>/dev/null)"
    fi
    _mtv=''
    while IFS= read -r _mtl; do
      [ "${_mtl#* }" = "$1" ] && { _mtv="${_mtl%% *}"; break; }
    done <<EOF
${MT_LINES:-}
EOF
    case "$_mtv" in
      ''|*[!0-9]*) ;;
      *) _mtn="${EPOCHSECONDS:-$(date +%s)}"
         [ $((_mtn - _mtv)) -ge $(( ($2 + 1) * 86400 )) ]; return ;;
    esac
  fi
  [ -n "$(find "$1" -mtime "+$2" 2>/dev/null)" ]
}

pc_wide_key() {
  PW_RUN=full; PW_CHANGED=""; PW_REST=1; PW_HOMESET=1; PW_OID=""; PW_DIRTY=""
  [ -n "$CONFIG_ROOT" ] || return 0
  _pwst="$(git -C "$CONFIG_ROOT" --no-optional-locks -c core.quotepath=false \
             status --porcelain=v2 --branch --untracked-files=all 2>/dev/null)" || return 0
  while IFS= read -r _pwe; do
    case "$_pwe" in
      '# branch.oid '*) PW_OID="${_pwe#'# branch.oid '}" ;;
      '#'*|'') ;;
      # 1 XY sub mH mI mW hH hI <경로> · 2 … Xscore <경로><탭><옛 경로> — 앞 칸을 떼어 낸다
      '1 '*) _pwp="$_pwe"; for _pwi in 1 2 3 4 5 6 7 8; do _pwp="${_pwp#* }"; done
             PW_DIRTY="$PW_DIRTY$_pwp$_NL" ;;
      '2 '*) _pwp="$_pwe"; for _pwi in 1 2 3 4 5 6 7 8 9; do _pwp="${_pwp#* }"; done
             PW_DIRTY="$PW_DIRTY${_pwp%%"$_TAB"*}$_NL${_pwp#*"$_TAB"}$_NL" ;;
      '? '*) PW_DIRTY="$PW_DIRTY${_pwe#'? '}$_NL" ;;
      *) PW_OID=""; return 0 ;;   # u(병합이 덜 끝났다) · 모르는 꼴
    esac
  done <<EOF
$_pwst
EOF
  case "$PW_OID" in ''|*[!0-9a-f]*) PW_OID=""; return 0 ;; esac   # `(initial)` · 모르는 꼴
  [ -s "$PC_WIDE_STAMP" ] || return 0
  mtime_over "$PC_WIDE_STAMP" "$UPGRADE_DAYS" && return 0
  _pwso=""; _pwsd=""
  {
    IFS= read -r _pwso
    while IFS= read -r _pwl || [ -n "$_pwl" ]; do _pwsd="$_pwsd$_pwl$_NL"; done
  } < "$PC_WIDE_STAMP"
  [ "${#_pwso}" -ge 40 ] || return 0
  case "$_pwso" in *[!0-9a-f]*) return 0 ;; esac
  _pwc="$_NL$PW_DIRTY$_pwsd"
  if [ "$_pwso" != "$PW_OID" ]; then
    _pwd="$(git -C "$CONFIG_ROOT" -c core.quotepath=false diff --name-only "$_pwso" "$PW_OID" -- 2>/dev/null)" || return 0
    _pwc="$_pwc$_pwd$_NL"
  fi
  case "$_pwc" in *"$_NL\""*) return 0 ;; esac   # 따옴표로 감싼 경로 — 글자 그대로 못 견준다
  for _pwf in $PW_FULL_IF; do
    case "$_pwf" in
      */) case "$_pwc" in *"$_NL$_pwf"*) return 0 ;; esac ;;
      *)  case "$_pwc" in *"$_NL$_pwf$_NL"*) return 0 ;; esac ;;
    esac
  done
  PW_REST=""
  for _pwf in $PW_INPUTS; do
    case "$_pwf" in
      */) case "$_pwc" in *"$_NL$_pwf"*) PW_REST=1 ;; esac ;;
      *)  case "$_pwc" in *"$_NL$_pwf$_NL"*) PW_REST=1 ;; esac ;;
    esac
  done
  PW_HOMESET="$PW_REST"
  # 없는 settings.json 은 손이 되메울 때만 센다 — 고른 제품에 Claude 가 들면 홈 밀기의 손이 도구 훅 등록과 함께 그 파일을 다시
  #   짓는다. 안 들면 아무도 안 메워, 세면 그 PC 는 세션마다 홈 밀기를 돈다. 그 파일의 SessionStart 는 다음 설치가 심는다
  if [ -f "$HOME/.claude/settings.json" ]; then
    [ "$HOME/.claude/settings.json" -nt "$PC_WIDE_STAMP" ] && PW_HOMESET=1
  elif [ -z "$PW_HOMESET" ] && claude_picked; then
    PW_HOMESET=1
  fi
  PW_CHANGED="$_pwc"
  if [ -z "${_pwc//"$_NL"/}" ] && [ -z "$PW_HOMESET" ]; then
    PW_RUN=""
  else
    PW_RUN=part
  fi
  return 0
}

# 열쇠를 적는다(늘 0) — 적는 몸통은 여기 한 자리다. PC 전체 일을 끝내는 자리(auto · 밖에서 부른 --install · --install 의
# PC 전체 갈래)가 다 이것을 부른다. 판은 시작할 때 읽은 값(PW_OID)으로만 적는다.
# ⚠ 다 성공했고 그사이 판이 안 움직였을 때만 열쇠를 적는다. 아니면 내용을 비운 채 시각만 새로 찍는다 — 시각은 「맞추기를
#   돌았다」(형제 세션의 알림이 읽는다)라 살리고, 빈 내용은 다음 세션을 통째로 돌린다. 판이 움직이는 것은 다른 세션의 배경
#   당김이 작업 나무를 바꾼 판이다 — 무엇이 밀렸는지 섞였을 수 있다.
# 열쇠는 임시 파일에 쓰고 옮긴다 — 동시에 뜬 세션이 반쯤 쓰인 줄을 읽지 않게. 읽더라도 판이 짧거나 비면 full 이다.
pc_wide_mark() {
  if [ -n "$PC_WIDE_FAIL" ] || [ -z "$PW_OID" ] ||
     [ "$(git -C "$CONFIG_ROOT" rev-parse HEAD 2>/dev/null)" != "$PW_OID" ]; then
    : > "$PC_WIDE_STAMP" 2>/dev/null || true
    return 0
  fi
  if printf '%s\n%s' "$PW_OID" "$PW_DIRTY" > "$PC_WIDE_STAMP.$$" 2>/dev/null &&
     mv -f "$PC_WIDE_STAMP.$$" "$PC_WIDE_STAMP" 2>/dev/null; then
    return 0
  fi
  rm -f "$PC_WIDE_STAMP.$$" 2>/dev/null
  : > "$PC_WIDE_STAMP" 2>/dev/null || true
}

