# matcher = Write|Edit
# events = PostToolUse
# if.PostToolUse = Write(//**/check_*.py) | Edit(//**/check_*.py) | Write(//**/check_*.sh) | Edit(//**/check_*.sh) | Write(//**/check_*.ps1) | Edit(//**/check_*.ps1) | Write(//**/check-*.py) | Edit(//**/check-*.py) | Write(//**/check-*.sh) | Edit(//**/check-*.sh) | Write(//**/check-*.ps1) | Edit(//**/check-*.ps1) | Write(//**/test_*.py) | Edit(//**/test_*.py) | Write(//**/*_test.py) | Edit(//**/*_test.py) | Write(//**/tests/*.py) | Edit(//**/tests/*.py) | Write(//**/tests/*.sh) | Edit(//**/tests/*.sh) | Write(//**/tests/*.ps1) | Edit(//**/tests/*.ps1) | Write(//**/tests/*.mjs) | Edit(//**/tests/*.mjs) | Write(//**/_check/*.py) | Edit(//**/_check/*.py) | Write(//**/_check/*.sh) | Edit(//**/_check/*.sh) | Write(//**/_check/*.ps1) | Edit(//**/_check/*.ps1) | Write(//**/_check/*.mjs) | Edit(//**/_check/*.mjs) | Write(//**/gates.d/*.sh) | Edit(//**/gates.d/*.sh)
# var = _cn
#
# 검사를 남길지 가르는 자를 검사 파일을 처음 쓴 그 자리에 건다 — 검사 파일 꼴의 경로에 Write · Edit 가 돈 뒤, 그 판정을 영구 검사로
# 남길지는 스킬 check-design 이 가르니 아직 안 열었으면 더 짓거나 돌리기 전에 연다는 한 줄을 결과 곁에 붙인다. 막지 않는다. 입력은 안 읽는다.
#
# 왜 훅인가 — 그 스킬은 설명 줄로만 걸려, 다 짓고 돌린 뒤 커밋 게이트에 막혀서야 열리는 일이 있다. 그때는 남기지 않을 검사를 지은
#   품이 버려진다. 늘 실리는 규범이 아니라 쓰는 그 자리에 걸리는 층이 맞다(규범 [Layer Triage]). 셸로 고친 파일과 게이트를 켠
#   저장소 밖은 이 훅이 못 보니, 커밋 게이트의 같은 물음은 뒷그물로 그대로 선다.
# 닿는 때 — 덧말은 도구가 돈 뒤 결과 곁에 실린다(PreToolUse 의 덧말도 그렇다). 그래서 첫 쓰기 하나는 앞서 가고, 그 뒤의 짓기 ·
#   돌리기 · 커밋이 이 줄을 본 다음에 선다. 쓰기 전에 세우려면 막아야(`deny`) 하는데, 판마다 한 번만 막으려면 상태가 들어 짓지 않는다.
# 위 네 줄이 홈 `~/.claude/settings.json` 등록의 진본이다 — 갈 곳 표의 손(`tool-homes.py`)이 거름 규칙마다 등록 하나를 짓고,
#   등록은 이 파일을 점(`.`)으로 읽어 같은 셸에서 돈다. 등록 명령은 다 같은 글자라 한 쓰기에 거름 둘이 맞아도 하네스가 하나로 합쳐
#   한 번 돈다. Claude 등록은 Claude Code 의 도구 이름이라 다른 도구에는 안 놓는다 — 그쪽은 어댑터(`copilot-hooks.py` · `agy-hooks.py` ·
#   `codex-safety-hooks.py`)가 알림 손(`note-hooks.py`)으로 이 파일을 돌려 같은 글을 받고, 거름은 그 손이 이 머리말에서 읽는다 — 줄의 꼴을
#   바꾸면 그 읽기도 본다(`scripts/check-copilot-hooks.py` 가 두 읽기를 견준다).
#
# ⚠ 거름은 하네스가 셸을 띄우기 전에 잰다 — 검사 파일이 아닌 쓰기에는 프로세스가 안 뜬다. 거름 규칙은 폴더 이름에도 맞아 그 아래
#   파일을 다 끌어오니(`check-*` 는 `check-design/` 아래 전부), 규칙마다 확장자를 붙인 파일 이름으로 묶는다.
# ⚠ 거름은 커밋 게이트가 검사 파일로 세는 꼴(`.githooks/gates.d/check-files.pattern`)을 옮겨 든 사본이다 — 그 꼴을 고치면 여기도 함께
#   고친다. 거름 글롭은 확장자 묶음을 못 받아 원본에서 뽑지 않는다.
# ⚠ 셸 밖 프로세스를 띄우지 않는다 — `printf` 는 셸 내장이다. 프로세스 하나가 비싼 PC 에서는 그만큼 쓰기마다 늦는다.
# ⚠ 덧말에 큰따옴표 · 역슬래시 · 줄바꿈을 넣지 않는다 — JSON 글자 안에 그대로 실려, 꼴이 깨지면 하네스가 덧말로 안 읽고 조용히 버린다.
# ⚠ 덧말에 자를 옮겨 적지 않는다 — 요약이 붙으면 그 요약이 스킬을 대신해 스킬이 안 열린다. 덧말은 사실 꼴로 쓴다(명령조는 주입 방어에
#   걸릴 수 있다).
# shellcheck shell=sh  # 점으로 읽혀 셔뱅이 없다 — 어느 셸이 읽어도 서게 POSIX 로 잰다
printf '%s' '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"방금 검사 파일 꼴의 경로에 썼다. 이 쓰기가 판정(검사 파일 · 사례 줄 · 판정 함수 · 게이트 조각)을 더한 것이면, 그 판정을 영구 검사로 남길지 · 확인만 할지는 스킬 check-design 의 「남길지 먼저 가른다」 절이 가르고 그 자는 이 줄에 옮기지 않았다. 차례는 이 판에 그 스킬을 아직 안 열었으면 더 짓거나 돌리기 전에 Skill 도구로 열어 가르는 것이다 — 다 짓고 커밋 게이트에 막힌 뒤에 열면 남기지 않을 검사를 지은 품이 버려진다. 이미 그 자로 가른 판정이거나, 문구만 고치거나 판정을 걷는 쓰기면 그대로 잇는다."}}'
exit 0
