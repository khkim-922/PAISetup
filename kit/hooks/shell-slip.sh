#!/bin/sh
# events = PreToolUse,PostToolUse,PreCompact
# matcher.PreToolUse = Bash|PowerShell|Grep
# matcher.PostToolUse = Write|Read|Edit
# if.PostToolUse = Write(//**/skills/*/SKILL.md) | Write(//**/skills/*/scripts/**) | Read(//**/*.py) | Read(//**/*.js) | Read(//**/*.mjs) | Read(//**/*.sh) | Read(//**/*.ps1) | Edit(//**/*.py) | Edit(//**/*.js) | Edit(//**/*.mjs) | Edit(//**/*.sh) | Edit(//**/*.ps1)
# matcher.PreCompact = *
# var = _ss
#
# PreToolUse(Bash · PowerShell · Grep) — 셸 명령의 비싼 실수 넷을 그 순간에 건다. 이름 · 창 제목으로 프로세스 끄기 · 상태를 바꾸는
# 스크립트(설치기 · 배포)를 앞만 읽고 끊는 자에 물리기 · 한글이 든 파워셸 스크립트를 셸 넘김으로 쓰기 · 레인이 설치기를 돌리기를 막는다. 무엇에 걸고 무엇을 두나는 몸통(`shell-slip.py`) 머리말이 든다.
# 코드 파일을 처음 읽는 순간에는 코드 그래프가 아는 그 파일의 이웃(누가 부르고 무엇에 기대나 · 이웃마다 맡은 일)을 읽은 글 곁에 붙인다 —
# 고치기 전에 연결 구조와 이미 있는 장치가 눈앞에 놓이게. 셸 읽기는 PreToolUse, Read 도구는 PostToolUse 가 본다.
# 글자로 찾는 순간(grep · rg · Select-String · Grep 도구)에는 찾는 말에 든 함수를 누가 부르는지를 결과 곁에 붙인다 — 따로 물으러 가지 않아도 답이 보이게.
# 코드를 고치는 순간(heredoc · sed -i · Edit 도구)에는 그 글이 닿는 함수를 누가 부르는지를 붙인다 — 읽을 때 붙은 글은 고칠 때쯤 멀리 있거나 압축으로 사라졌다.
# 그리고 코드 일에서 스킬이 걸릴 순간 둘을 덧말 한 줄로 댄다(막지 않는다) — 셸로 코드 파일을 처음 읽을 때(룰은 파일 도구가 코드를 열 때
# 실려, 셸로만 읽는 판은 룰도 스킬 code-impact 도 모른 채 간다) · 스킬 폴더에 새 `SKILL.md` 나 스크립트가 처음 설 때(셸 넘김은
# PreToolUse, Write 도구는 PostToolUse 가 본다 — 거름 `if` 가 스킬 폴더의 쓰기에만 이 껍데기를 띄운다).
# 윗줄들이 홈 `~/.claude/settings.json` 등록의 진본이다(뜻과 심기는 `tool-homes.py` 머리말 · `tool-homes.conf` 의 hook 꼴). 홈 등록은 이 파일을 점(`.`)으로 읽고, 셔뱅과 끝의 `exit 0` 은 바로 돌려도(검사) 서게 둔다.
#
# ⚠ **파이썬은 낌새가 있을 때만 띄운다** — Bash · PowerShell 호출마다 도는 훅이라, 매번 띄우면 그 값이 모든 호출에 붙는다.
#   낌새는 아래 글롭이 입력 전체에서 잰다 — 대소문자는 글자 묶음(`[Kk]`)으로 안 가린다. 소문자로 누르는 `tr` 은 호출마다
#   프로세스를 하나 더 띄워 안 쓴다. 글롭은 몸통이 거는 꼴을 다 덮어야 한다 — 좁으면 그 꼴은 조용히 안 걸린다. 검사가
#   걸어야 할 표본마다 이 껍데기를 지나 걸리나를 잰다.
# ⚠ **낌새 앞 구간은 `sh` 밖의 프로세스를 하나도 안 띄운다** — 입력은 셸 `read` 로 받는다(`cat` 없이). 회사 PC 에서는 프로세스 하나가
#   약 0.3 초이고 이 훅은 Bash · PowerShell 을 부를 때마다 돌아, 호출마다 그 수만큼 값이 붙는다.
# ⚠ **몸통이 못 돌면 낌새의 이름을 댄 덧말을 내고 지나간다**(파이썬이 없다 · 몸통이 졌다) — 정밀 판정 없이 막으면 무해한 명령을 막고,
#   물으면 사람 없는 판이 승인 창에서 멈추고, 말없이 지나가면 문이 죽은 것이 안 보인다.
# ⚠ **덧말은 대화마다 · 레인마다 종류별로, 이웃은 파일마다 한 번이다. 대화가 압축되면(PreCompact) 그 세션의 표지를 걷어 다시 낸다** — 앞에
#   낸 글이 압축으로 사라지기 때문이다. 낸 표지(`<세션>.<레인>:<종류>`)를 임시 폴더의 한 줄 파일에 적고, 낌새가 선
#   호출만 그 줄을 셸로 읽어 표지가 있으면 파이썬을 안 띄운다. 적고 줄이는 쪽은 몸통이라 파일은 정한 크기를 안 넘는다. 표지를
#   잃으면(폴더를 비움 · 오래된 판) 덧말이 한 번 더 설 뿐이다. 대는 스킬이 홈에 없으면 묻지 않는다.
# ⚠ **파이썬은 존재가 아니라 불러 보고 고른다** — 윈도우의 `python3` 는 스토어 껍데기라 49 로 죽는다.
#
# 시험 — `python -X utf8 scripts/check-shell-slip.py` (실물 꼴의 입력을 홈 등록의 명령으로 먹여 막을 것 · 둘 것을 문다).
j=; while IFS= read -r _l || [ -n "$_l" ]; do j="$j$_l"; done
hint=
# 막는 문은 셸 명령만 본다 — Write 의 입력에는 파일 글이 통째로 들어, 글 속 낱말이 낌새로 읽힌다
_cmd=$j
case "$j" in *'"tool_name":"Write"'*|*'"tool_name":"Read"'*|*'"tool_name":"Grep"'*|*'"tool_name":"Edit"'*) _cmd= ;; esac
case "$_cmd" in
  *[Tt][Aa][Ss][Kk][Kk][Ii][Ll][Ll]*|*[Pp][Kk][Ii][Ll][Ll]*|*[Kk][Ii][Ll][Ll][Aa][Ll][Ll]*|*[!A-Za-z][Kk][Ii][Ll][Ll][!A-Za-z]*|\
  *[Ss][Tt][Oo][Pp]-[Pp][Rr][Oo][Cc][Ee][Ss][Ss]*|*[Ss][Pp][Pp][Ss]*|*[Mm][Aa][Ii][Nn][Ww][Ii][Nn][Dd][Oo][Ww][Tt][Ii][Tt][Ll][Ee]*)
    hint="프로세스 끄기" ;;
esac
case "$_cmd" in
  *[Dd][Ee][Pp][Ll][Oo][Yy].[Pp][Ss]1*|*[Ii][Nn][Ss][Tt][Aa][Ll][Ll].[Pp][Ss]1*|*[Ii][Nn][Ss][Tt][Aa][Ll][Ll].[Cc][Mm][Dd]*|\
  *[Ss][Ee][Tt][Uu][Pp]-[Rr][Ee][Mm][Oo][Tt][Ee].[Ss][Hh]*|*[Bb][Uu][Ii][Ll][Dd]-[Dd][Ii][Ss][Tt].[Ss][Hh]*|\
  *[Tt][Oo][Oo][Ll]-[Hh][Oo][Mm][Ee][Ss].[Pp][Yy]*)
    case "$_cmd" in
      *[Hh][Ee][Aa][Dd]*|*[Ss][Ee][Ll][Ee][Cc][Tt]*) hint="${hint:+$hint · }상태를 바꾸는 스크립트 끊기" ;;
    esac ;;
esac
case "$_cmd" in
  *[Ii][Nn][Ss][Tt][Aa][Ll][Ll].[Pp][Ss]1*|*[Ii][Nn][Ss][Tt][Aa][Ll][Ll].[Uu][Ii].[Pp][Ss]1*|*[Ii][Nn][Ss][Tt][Aa][Ll][Ll].[Cc][Mm][Dd]*|\
  *[Ss][Ee][Tt][Uu][Pp].[Ee][Xx][Ee]*)
    case "$_cmd" in
      *'"agent_id"'*) hint="${hint:+$hint · }레인의 설치기" ;;
      *) [ -n "$PAISETUP_LANE" ] && hint="${hint:+$hint · }레인의 설치기" ;;
    esac ;;
esac
case "$_cmd" in
  *.[Pp][Ss]1*|*.[Pp][Ss][Mm]1*|*.[Pp][Ss][Dd]1*)
    case "$_cmd" in
      *'>'*|*[Tt][Ee][Ee]*) hint="${hint:+$hint · }파워셸 스크립트를 셸로 쓰기" ;;
    esac ;;
esac
# 덧말의 낌새 — 종류(map · skill)를 _want 에 모은다. 판정은 몸통이 한다
_want=
_skills="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
_given="${TMPDIR:-${TEMP:-/tmp}}/paisetup-skill-notes"
_sid=${j#*'"session_id":"'}; _sid=${_sid%%'"'*}
case "$j" in
  *'"hook_event_name":"PreCompact"'*)   # 이 세션의 표지만 뺀다 — 레인의 것도 함께 빠져 한 번 더 설 뿐이다
    [ -n "$_sid" ] && [ -f "$_given" ] || exit 0
    IFS= read -r _done < "$_given" || :
    _kept=; set -f
    for _w in $_done; do case "$_w" in "$_sid".*) ;; *) _kept="$_kept $_w" ;; esac; done
    set +f; printf '%s' "$_kept" > "$_given"; exit 0 ;;
esac
# 이 자리에서 위로 올라가며 지어 둔 그래프가 있나 — 없는 저장소에서는 이웃을 찾으러 파이썬을 안 띄운다. JSON 의 경로는 `\\` 가 둘이다
graph_above() {
  _d=$1
  while [ -n "$_d" ]; do
    [ -f "$_d/graphify-out/graph.json" ] && return 0
    case "$_d" in *'\\'*) _d=${_d%'\\'*} ;; */*) _d=${_d%/*} ;; *) return 1 ;; esac
  done
  return 1
}
case "$j" in
  *'"tool_name":"Read"'*|*'"tool_name":"Edit"'*)
    _f=${j#*'"file_path":"'}; graph_above "${_f%%'"'*}" && _want=near ;;
  *'"tool_name":"Grep"'*)
    _c=${j#*'"cwd":"'}; graph_above "${_c%%'"'*}" && _want=near ;;
  *'"tool_name":"Write"'*)
    case "$j" in *'"type":"create"'*) _want=skill ;; esac ;;
  *)
    case "$j" in
      *.py[!A-Za-z0-9]*|*.js[!A-Za-z0-9]*|*.mjs[!A-Za-z0-9]*|*.sh[!A-Za-z0-9]*|*.[Pp][Ss]1[!A-Za-z0-9]*)
        case "$j" in
          *'cat '*|*'sed '*|*'head '*|*'tail '*|*'grep '*|*'rg '*|*[Gg]et-[Cc]ontent*|*'gc '*|*[Ss]elect-[Ss]tring*|*'sls '*|*'<<'*)
            _want=map; _c=${j#*'"cwd":"'}
            case "$j" in *'cd '*|*[Ss]et-[Ll]ocation*) _want='map near' ;; *) graph_above "${_c%%'"'*}" && _want='map near' ;; esac ;;
        esac ;;
    esac
    case "$_want:$j" in      # 코드 파일을 안 댄 찾기 — 저장소를 통째로 찾는 grep
      :*'grep '*|:*'rg '*|:*[Ss]elect-[Ss]tring*|:*'sls '*)
        _c=${j#*'"cwd":"'}
        case "$j" in *'cd '*|*[Ss]et-[Ll]ocation*) _want=near ;; *) graph_above "${_c%%'"'*}" && _want=near ;; esac ;;
    esac
    case "$j" in
      *skills*SKILL.md*|*skills*scripts*|*SKILL.md*skills*|*scripts*skills*)
        case "$j" in *'tee '*) _want="$_want skill" ;; esac
        # 넘김 글자 바로 뒤 낱말이 스킬 글 · 스크립트 꼴인 것만 — `2>/dev/null` 은 흔하다. 셸이 `>` 로 한 번에 가르게 한다: 앞을
        #   하나씩 잘라 가면 `>` 가 많은 긴 heredoc 에서 훅의 시한을 넘긴다
        _ifs=$IFS; IFS='>'; set -f
        # shellcheck disable=SC2086 # 가르려고 따옴표를 뺐다
        set -- $j
        IFS=$_ifs; set +f; shift
        for _w do
          _w=${_w# }
          case "$_w" in   # 따옴표로 싼 경로에는 빈칸이 든다 — JSON 안의 큰따옴표는 `\"` 다
            '\"'*) _w=${_w#??}; _w=${_w%%'"'*} ;;
            "'"*) _w=${_w#?}; _w=${_w%%"'"*} ;;
            *) _w=${_w%%[ ;&|<]*} ;;
          esac
          case "$_w" in *SKILL.md*|*.py*|*.js*|*.mjs*|*.sh*|*.[Pp][Ss]1*) _want="$_want skill"; break ;; esac
        done ;;
    esac ;;
esac
_ask=
if [ -n "$_want" ]; then
  _lane=
  case "$j" in *'"agent_id":"'*) _lane=${j#*'"agent_id":"'}; _lane=${_lane%%'"'*} ;; esac
  _done=; [ -f "$_given" ] && { IFS= read -r _done < "$_given" || :; }
  for _k in $_want; do
    case "$_k" in map|near) _s=code-impact ;; *) _s=skill-from-standard ;; esac   # near 는 파일마다라 낸 것인지 몸통이 가른다
    [ -f "$_skills/$_s/SKILL.md" ] || continue
    case " $_done " in *" $_sid.$_lane:$_k "*) ;; *) _ask="${_ask:+$_ask,}$_k" ;; esac
  done
  case "$_sid" in ''|*[!0-9A-Za-z-]*) _ask= ;; esac   # 세션 번호를 못 읽으면 한 번을 못 지켜 안 낸다
fi
[ -n "$hint$_ask" ] || exit 0
# 몸통은 껍데기 곁에 산다 — 홈 등록은 그 자리를 `_ss` 로 세우고 이 파일을 점으로 읽는다(`$0` 은 셸 이름). 바로 돌리면 `$0` 이 이 파일이다
case "$0" in */shell-slip.sh) _ss=$(dirname "$0") ;; esac
for p in python python3; do
  # shellcheck disable=SC2154 # _ss 는 홈에 심긴 한 줄이 이 파일을 읽기 전에 세운다(위)
  out=$(printf '%s' "$j" | "$p" -X utf8 "$_ss/shell-slip.py" "$_ask" "${_sid:-}.${_lane:-}" "${_given:-}" 2>/dev/null) && { printf '%s' "$out"; exit 0; }
done
[ -n "$hint" ] || exit 0   # 덧말만 물은 판은 못 내도 잃는 문이 없다
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"셸 실수 문의 몸통(shell-slip.py)이 못 돌아 이 명령을 못 쟀다 — 파이썬이 없거나 몸통이 졌다. 명령에 %s 의 낌새가 있다. 문이 다시 설 때까지 스스로 지킨다: 프로세스는 PID 로만 끄고, 설치기 · 배포 스크립트의 출력은 파일로 받아 거르고, 레인은 설치기를 -Describe 로만 돌린다. 문이 죽은 사실을 보고에 적는다."}}' "$hint"
exit 0
