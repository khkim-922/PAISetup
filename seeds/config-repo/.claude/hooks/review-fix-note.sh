# matcher = ReportFindings
# events = PostToolUse
# var = _rf
#
# 리뷰 지적의 자를 그 순간에 건다 — `/code-review` 가 지적을 내는 도구(`ReportFindings`)의 결과 곁에, 그 지적을 가르는 자가 스킬
# norm-review-fix 의 본문에 있고 그 스킬을 열어 판정한 뒤 고친다는 한 줄을 붙인다. 붙이기만 하고 막지 않는다. 입력은 안 읽는다.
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
# ⚠ 덧말에 큰따옴표 · 역슬래시 · 줄바꿈을 넣지 않는다 — JSON 글자 안에 그대로 실려, 꼴이 깨지면 하네스가 덧말로 안 읽고 조용히 버린다.
# ⚠ 덧말에 자를 옮겨 적지 않는다 — 요약이 붙으면 그 요약이 스킬을 대신해 스킬이 안 열린다. 덧말은 사실 꼴로 쓴다(명령조는 주입 방어에
#   걸릴 수 있다).
#
# 시험 — `python -X utf8 scripts/check-review-fix-note.py`
# shellcheck shell=sh  # 점으로 읽혀 셔뱅이 없다 — 어느 셸이 읽어도 서게 POSIX 로 잰다
printf '%s' '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"리뷰 지적이 나왔다. 이 지적을 고칠지 · 버릴지 · 이슈로 돌릴지 가르는 자는 스킬 norm-review-fix 의 본문에만 있고 이 줄에는 옮기지 않았다 — 문턱 · 고침의 크기 · 판정을 적는 꼴이 다 그 본문에 있다. 이 저장소의 차례는 그 스킬을 Skill 도구로 열고 그 자로 지적 줄마다 판정을 단 뒤에 고치거나 사람에게 내는 것이다. --fix 로 바로 고치는 판도 같다. 이미 그 자로 가른 목록(고친 뒤 다시 낸 결과)이면 그 판정을 잇는다."}}'
exit 0
