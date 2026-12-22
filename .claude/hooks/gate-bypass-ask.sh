#!/bin/sh
# PreToolUse(Bash · PowerShell) — 커밋 게이트를 건너뛰는 git 명령이면 **막지 않고 묻는다.**
#
# 게이트는 `.githooks/` 가 돌리고, 그것을 끄는 길은 둘이다 — 건너뛰는 옵션(`--no-verify` · 커밋의 `-n`)과 훅 자리
# (`core.hooksPath`)를 딴 데로 돌리기. 둘 다 게이트를 **소리 없이** 끈다. 규범 [State Change Requires Approval] 가
# 말하는 「되돌리기 어렵거나 밖으로 나가는 일」이 여기서는 명령 한 줄로 드러난다.
# ⚠ **막지 않는다(exit 2 가 아니다).** 게이트가 틀렸거나 알면서 넘겨야 하는 때가 실제로 있다 —
#   그때 사람이 승인하면 지나간다. 묻는 까닭과 갈음할 길(게이트 몸통을 커밋과 떼어 바로 부르기)을 곁에 댄다.
# ⚠ **글 속의 낱말에는 안 묻는다** — 누를 사람이 없는 판은 헛물음 하나에 아침까지 멈춘다. 그래서 판정이 둘이다: 여기 글롭은
#   걸릴 글자가 있나만 보고, 정말 건너뛰나는 판정 몸통(`gate-bypass-ask.py` — 무엇에 걸고 무엇을 두나는 그 머리말)이 가른다.
#   글롭은 몸통이 거는 꼴을 다 덮어야 한다 — 좁으면 그 꼴은 조용히 지나간다.
# ⚠ **몸통은 저장소마다 두지 않고 게이트 러너가 선 자리에서 찾는다**(`.githooks/claude-config-path.sh` 의 GATES_HOME — 붙은
#   설정 저장소 → 홈 씨앗). 못 찾거나 · 파이썬이 없거나 · 몸통이 졌으면 가르지 못했다고 대며 **묻는다.**
# ⚠ **걸릴 글자가 없으면 셸 밖의 프로세스를 하나도 안 띄운다** — 회사에서는 프로세스 하나가 약 0.3 초이고 이 훅은 Bash 호출마다 돈다.
#   그래서 입력은 `cat` 이 아니라 셸 `read` 로 받고, 등록(`.claude/settings.json`)은 이 파일을 실행하지 않고 점(`.`)으로 읽는다 —
#   실행하면 `sh -c` 가 셔뱅으로 `sh` 를 하나 더 세운다. 점으로 읽히면 `exit 0` 이 훅을 끝낸다. 셔뱅은 직접 돌릴 때를 위해 둔다.
# ⚠ **등록은 `command` 곁에 `"powershell": "exit 0"` 을 든다** — Copilot CLI 도 신뢰한 저장소의 이 등록을 읽는데, 윈도에서는
#   `command` 글자를 PowerShell 로 돌려 sh 문법인 이 줄이 지고, 진 훅은 그 셸 호출을 막는다. 그 키가 있으면 Copilot 은 그 키만
#   돌려 아무것도 안 하고 지나가고, Claude Code 는 그 키를 안 읽는다. Copilot 의 물음은 홈의 어댑터(`copilot-hooks.py`)가 이
#   파일을 불러 낸다.
j=; while IFS= read -r _l || [ -n "$_l" ]; do j="$j$_l"; done
case "$j" in
  *--no-veri*|*[Hh][Oo][Oo][Kk][Ss][Pp][Aa][Tt][Hh]*) ;;
  # 짧은 옵션 — 앞은 빈칸이거나 JSON 이 적은 줄 · 탭(`\n` · `\t`)이고, `n` 앞에 글자가 다섯까지 묶인다
  *commit*[!A-Za-z0-9_-]-n*|*commit*\\[nt]-n*) ;;
  *commit*[!A-Za-z0-9_-]-[A-Za-z]n*|*commit*\\[nt]-[A-Za-z]n*) ;;
  *commit*[!A-Za-z0-9_-]-[A-Za-z][A-Za-z]n*|*commit*\\[nt]-[A-Za-z][A-Za-z]n*) ;;
  *commit*[!A-Za-z0-9_-]-[A-Za-z][A-Za-z][A-Za-z]n*|*commit*\\[nt]-[A-Za-z][A-Za-z][A-Za-z]n*) ;;
  *commit*[!A-Za-z0-9_-]-[A-Za-z][A-Za-z][A-Za-z][A-Za-z]n*|*commit*\\[nt]-[A-Za-z][A-Za-z][A-Za-z][A-Za-z]n*) ;;
  *commit*[!A-Za-z0-9_-]-[A-Za-z][A-Za-z][A-Za-z][A-Za-z][A-Za-z]n*|*commit*\\[nt]-[A-Za-z][A-Za-z][A-Za-z][A-Za-z][A-Za-z]n*) ;;
  *) exit 0 ;;
esac
case "$j" in *[Gg][Ii][Tt]*) ;; *) exit 0 ;; esac

# 저장소 뿌리는 하네스가 준다 — 바로 돌리면(검사) 이 파일의 자리에서 짓는다
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)}"
GATES_HOME=; unset GATES_CALLER
# shellcheck source=.githooks/claude-config-path.sh
[ -f "$PROJECT_DIR/.githooks/claude-config-path.sh" ] && . "$PROJECT_DIR/.githooks/claude-config-path.sh"
_body="${GATES_HOME%/.githooks}/.claude/hooks/gate-bypass-ask.py"
unsure="정밀 판정을 못 해(판정 몸통 gate-bypass-ask.py 나 파이썬이 없다) 글자만 보고 묻는다 — 글 속의 낱말이면 승인한다. "
# 붙은 설정 저장소가 몸통이 없는 옛 판이면 홈 씨앗의 것을 쓴다
[ -f "$_body" ] || _body="$HOME/.claude/seeds/config-repo/.claude/hooks/gate-bypass-ask.py"
if [ -f "$_body" ]; then
  # 파이썬은 존재가 아니라 불러 보고 고른다 — 윈도우의 `python3` 는 스토어 껍데기라 49 로 죽는다
  for _p in python python3; do
    case "$(printf '%s' "$j" | "$_p" -X utf8 "$_body" 2>/dev/null)" in
      pass) exit 0 ;;
      ask)  unsure=; break ;;
    esac
  done
fi
# 몸통 없이 묻는 것은 글자만으로 뜻이 서는 꼴뿐이다 — `git commit … | tail -n 3` 처럼 흔한 명령까지 물으면 몸통이 없는 PC 의 판이 다 멈춘다
if [ -n "$unsure" ]; then
  case "$j" in
    *--no-veri*|*[Hh][Oo][Oo][Kk][Ss][Pp][Aa][Tt][Hh]=*|*"commit -n"*|*"commit -"[A-Za-z]n*) ;;
    *"config "*[Hh][Oo][Oo][Kk][Ss][Pp][Aa][Tt][Hh]" "[!\"2\>\&\|\;\).]*) ;;
    *) exit 0 ;;
  esac
fi
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s커밋 게이트를 건너뛰는 git 명령이다(--no-verify · 커밋의 -n · core.hooksPath 를 딴 데로 돌리기). 갈음할 길 — 담은 채로 게이트 몸통을 커밋과 떼어 바로 부른다: sh .githooks/pre-commit (다른 사본의 게이트를 재려면 그 사본의 .githooks/pre-commit). 거기서 무엇이 막는지 보고 고친 뒤 그냥 커밋하고, 알면서 넘길 때만 승인한다."}}' "$unsure"
exit 0
