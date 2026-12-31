# matcher = ReportFindings
# events = PostToolUse
# var = _rf
#
# 리뷰 지적의 자를 그 순간에 건다 — `/code-review` 가 지적을 내는 도구(`ReportFindings`)의 결과 곁에, 그 지적을 가르는 자(홈에 놓인 스킬
# norm-review-fix 의 본문)를 통째로 붙인다. 붙이기만 하고 막지 않는다. 고친 뒤 결과(`outcome`)를 다시 내는 목록이면 이미 가른 것이라 말이 없다.
# 스킬이 홈에 없거나 못 읽으면 그 스킬을 열라는 한 줄로 갈음한다.
#
# 왜 훅인가 — 그 자는 스킬 설명 줄로만 걸려, 리뷰가 지적을 낸 그 순간에 안 열릴 때가 있다. 늘 실리는 규범이 아니라 그 순간에 걸리는
#   층이 맞다(규범 [Layer Triage]). 레인 리뷰는 부모가 봉투의 거두기 글로 가른다 — 이 훅은 메인 대화만 맡는다.
# 위 세 줄이 홈 `~/.claude/settings.json` 등록의 진본이다 — 갈 곳 표의 손(`tool-homes.py`)이 짓고, 등록은 이 파일을 점(`.`)으로 읽어
#   같은 셸에서 돈다. Claude 등록은 Claude Code 의 도구 이름이라 다른 도구에는 안 놓는다 — 그쪽은 어댑터(`copilot-hooks.py` ·
#   `agy-hooks.py` · `codex-safety-hooks.py`)가 알림 손(`note-hooks.py`)으로 이 파일을 돌려 같은 글을 받고, 레인이면 안 부른다 — 위 「메인
#   대화만 맡는다」.
#
# ⚠ 매처는 그 이름 하나다 — 글자 · 숫자 · `_` · `-` 밖의 글자(`.` · `*` · `^`)가 들면 Claude Code 가 정규식으로 읽어 다른 도구에도 뜬다.
# ⚠ 셸 밖 프로세스를 띄우지 않는다 — `printf` 는 셸 내장이다. 프로세스 하나가 비싼 PC 에서는 그만큼 리뷰마다 늦는다.
# ⚠ 덧말은 JSON 글자 안에 실린다 — 큰따옴표 · 역슬래시 · 줄바꿈을 달아나게 하지 않으면 하네스가 덧말로 안 읽고 조용히 버린다.
# ⚠ 자를 줄여 옮겨 적지 않는다 — 요약이 붙으면 모델이 그 요약으로 가르고, 요약에서 빠진 문턱은 판정에서도 빠진다. 열라고만 하면 안 열고
#   고친다. 그래서 원본을 그 자리에서 읽어 통째로 싣는다. 앞에 다는 말은 사실 꼴로 쓴다(명령조는 주입 방어에 걸릴 수 있다).
#
# 시험 — `python -X utf8 scripts/check-review-fix-note.py`
# shellcheck shell=sh  # 점으로 읽혀 셔뱅이 없다 — 어느 셸이 읽어도 서게 POSIX 로 잰다
_rf_in=; while IFS= read -r _rf_l || [ -n "$_rf_l" ]; do _rf_in="$_rf_in$_rf_l"; done
case "$_rf_in" in *'"outcome":"'*) exit 0 ;; esac

rf_swap() {   # rf_swap <글> <찾을 글자> <바꿀 글> — 바꾼 글을 _rf_o 에
  _rf_o=; _rf_r=$1
  while :; do
    case "$_rf_r" in *"$2"*) _rf_o="$_rf_o${_rf_r%%"$2"*}$3"; _rf_r=${_rf_r#*"$2"} ;; *) break ;; esac
  done
  _rf_o="$_rf_o$_rf_r"
}

# 스킬 본문을 JSON 글자로 — 머리말(첫 두 `---` 사이)은 뺀다. 줄끝이 CRLF 면 머리말을 못 알아봐 본문을 안 싣는다
_rf_body=; _rf_marks=0; _rf_skill="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/norm-review-fix/SKILL.md"
if [ -r "$_rf_skill" ]; then
  while IFS= read -r _rf_l || [ -n "$_rf_l" ]; do
    if [ "$_rf_marks" -lt 2 ]; then
      [ "$_rf_l" != --- ] || _rf_marks=$((_rf_marks + 1))
      continue
    fi
    # shellcheck disable=SC1003  # 역슬래시 하나를 글자로 넘긴다
    rf_swap "$_rf_l" '\' '\\'; rf_swap "$_rf_o" '"' '\"'; rf_swap "$_rf_o" '	' '\t'   # 셋째의 찾을 글자는 탭 하나다
    _rf_body="$_rf_body\n$_rf_o"
  done < "$_rf_skill"
fi
if [ -n "$_rf_body" ]; then
  _rf_say="리뷰 지적이 나왔다. 아래는 그 지적을 가르는 자 — 스킬 norm-review-fix 의 본문 전체라 스킬을 따로 열 일이 없다. 차례는 지적 줄마다 판정(고친다 · 버린다 · 이슈로)과 그 까닭을 사람이 보는 글에 적고, 그 뒤에 고치는 것이다. 이미 고치기 시작한 지적도 판정을 적는다.\n$_rf_body"
else
  _rf_say="리뷰 지적이 나왔다. 이 지적을 가르는 자는 스킬 norm-review-fix 의 본문에 있는데 여기에 못 실었다 — 차례는 그 스킬을 Skill 도구로 열고, 지적 줄마다 판정을 사람이 보는 글에 적은 뒤에 고치는 것이다."
fi
printf '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"%s"}}' "$_rf_say"
exit 0
