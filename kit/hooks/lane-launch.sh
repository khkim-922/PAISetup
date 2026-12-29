# matcher = Agent
# events = PreToolUse
# var = _et
#
# 레인 띄우기 문 — 서브에이전트를 띄우는 `Agent` 호출에서 레인의 일을 버리게 하는 두 꼴을 짚는다(PreToolUse 훅).
#   · 스킬 agent-envelope 의 종류 파일(`assets/lanes/` 아래)을 가리키는 봉투인데 `model` 인자가 없으면 막는다(아래 「모델」)
#   · 격리 워크트리 띄우기인데 세션의 저장소가 원격 기본 브랜치보다 앞섰으면 한 줄로 알린다 — 막지 않는다(아래 「워크트리 판」)
#
# 닿는 때 — PreToolUse 의 덧말(`additionalContext`)은 도구가 돈 뒤 그 결과 곁에 실린다(Claude Code 훅 문서 「PreToolUse decision
#   control」). 배경 레인은 띄우자마자(`async_launched`), 앞에서 도는 레인은 보고가 돌아올 때 부모에게 닿는다. 띄우기 전에 세우려면
#   막아야(`deny`) 한다.
#
# 거는 꼴 — 매처가 `Agent` 하나다. 글자만 든 매처는 정확한 이름으로 맞는다(Claude Code 훅 문서 「matcher」) — 다른 도구 호출에는
#   셸이 안 뜬다. ⚠ `.` · `*` · `^` 를 섞으면 이름의 일부로 맞기 시작한다 — 매처를 넓히지 않는다(띄우기 한 번에 셸 하나다).
#   입력의 tool_name 도 한 번 더 본다. 두 판정이 다 Claude `Agent` 의 인자(`model` · `isolation`)에 걸려, 다른 도구에는 안 싣는다.
#
# 가르는 글자 — 종류 파일 폴더의 경로 조각 `agent-envelope/assets/lanes/` 다. 부모가 쓰는 첫 줄(양식 `assets/envelope.md`)은 그
#   폴더의 종류 파일 하나를 절대 경로로 가리키므로 어느 종류든 이 조각이 선다. 입력 JSON 안에서 윈도 경로의 역슬래시는 둘로
#   싸이므로(`agent-envelope\\assets\\lanes\\`) 그 꼴도 맞추고, 양식대로 역슬래시로 실린 스킬 폴더 뒤에 `assets/lanes/` 를 붙인
#   꼴(`agent-envelope\\assets/lanes/`)도 맞춘다. 경로 조각이라 ASCII 뿐이어서 입력 JSON 이 비 ASCII 를 `\u` 로 싸든 안 싸든
#   같은 글자로 맞는다.
#   ⚠ 종류 파일 폴더를 옮기거나 이름을 바꾸면 이 조각이 낡아 모델 막기가 말없이 꺼진다.
# 홈 자리 — `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/agent-envelope/assets/lanes/common.md` 가 없으면 가리킬 종류 파일도
#   없어 막지 않는다.
#
# 모델 — 종류 파일을 가리키는 봉투인데 `model` 인자가 없으면 그 띄우기를 막는다(`permissionDecision` deny — 까닭이 모델에 닿는다).
#   레인의 모델을 정하는 것은 `Agent` 의 그 인자이고 봉투의 「Carrier · model」 칸은 레인이 읽는 글이라, 칸에 적어도 인자가 비면
#   띄우는 세션의 모델로 조용히 뜬다 — 모델 표가 무게마다 다른 모델을 대는 까닭(한도)이 그 띄우기에서 사라진다.
#   알리지 않고 막는 까닭 — 덧말은 띄운 결과 곁에 닿아(위 「닿는 때」) 읽을 때는 레인이 이미 돌고, 멈추면 그동안의 일을 버린다.
#   막으면 잃는 것이 없다: 인자를 주어 같은 띄우기를 다시 부르면 된다. 세션의 모델로 띄울 때도 그 모델을 인자로 적는다 —
#   봉투 레인은 모델을 늘 드러낸다. 봉투가 아닌 띄우기(한두 줄 조회)는 안 막는다.
#   가르는 글자는 `"model":"` 다 — 입력 JSON 에서 프롬프트 안의 큰따옴표는 `\"` 로 싸이므로 싸이지 않은 이 글자는 인자의 열쇠로만
#   선다. 답은 한 번만 낸다(JSON 하나).
#   ⚠ 하네스가 입력의 머리 칸에 `model` 이라는 열쇠를 더하면 이 막기는 조용히 안 서게 된다 — 검사가 머리 칸을 실물 꼴로 지어 문다.
#
# 워크트리 판 — `isolation` 인자가 `worktree` 인 띄우기에서, 훅이 도는 저장소의 HEAD 가 마지막으로 받은 원격 기본 브랜치
#   (`refs/remotes/origin/HEAD`)보다 앞섰으면 그 커밋 수와 「격리 워크트리는 원격 기본 브랜치에서 뜬다」를 덧말 한 줄로 붙인다.
#   Claude Code 의 격리 워크트리는 설정 `worktree.baseRef` 가 기본값(`fresh`)이면 원격 기본 브랜치에서, `head` 면 지금 HEAD 에서
#   뜬다(Claude Code 문서 「worktrees · Choose the base branch」) — 밀지 않은 커밋은 레인의 트리에 없어, 레인이 그것에 기대면 낡은
#   판 위에서 짓고 거둘 때 충돌로 돌아온다. 그 설정은 안 읽고 글에 조건으로 적는다 — 설정 파일 여럿(관리 · 사용자 · 프로젝트 ·
#   로컬)을 셸로 읽는 값을 안 들인다.
#   견주는 판은 마지막으로 받은 원격 판이다 — 이 훅은 받지 않는다(망을 타면 띄우기마다 느려진다). 하네스는 띄우며 새로 받을 수 있어
#   글에 「마지막으로 받은」을 적는다. 원격 `origin` 은 있는데 견주지 못했으면(`refs/remotes/origin/HEAD` 가 없다 — 밀기만 하고
#   받은 적 없는 저장소 · 그 자리를 세우지 않은 저장소) 못 견줬다는 한 줄과 그 자리를 세우는 명령을 붙이고,
#   원격이 없으면 말이 없다 — 그때 격리 워크트리는 지금 HEAD 에서 뜬다. 앞서지 않았거나(0) 저장소가 아니어도 말이 없다.
#   견주는 저장소는 훅이 도는 자리다 — 훅은 세션의 지금 작업 폴더에서 돈다(훅 문서 「Handlers run in the current directory」).
#   막지 않는 까닭 — 앞선 커밋에 안 기대는 레인(조회 · 다른 자리의 고침)도 많고, 배경 레인이면 덧말이 띄운 결과 곁에 바로 닿아(위
#   「닿는 때」) 부모가 그때 멈추고 다시 띄울 수 있다. 막는 답(모델)을 낼 때는 이 판을 안 잰다 — 다시 부른 띄우기에서 잰다.
#   가르는 글자는 `"isolation":"worktree"` 다 — 프롬프트 안의 따옴표는 `\"` 로 싸여, 싸이지 않은 이 글자는 인자로만 선다(「모델」과
#   같은 결).
#
# ⚠ **셸 밖의 프로세스는 워크트리 판에서만 띄운다** — 입력은 셸 `read` 로 읽고 판정은 `case` 와 `[ -f ]` 다. 등록 명령이 띄우는
#   셸 하나가 띄우기 한 번의 값 전부다 — 느린 PC 에서는 프로세스 하나가 띄우기마다 눈에 띄는 값이다. 입력(봉투 통째 · 몇 KB ~ 수십
#   KB)은 파이프라 셸이 바이트씩 읽는다. 격리 워크트리 띄우기만 git 을 한 번(못 견주면 두 번) 띄운다 — 커밋 수는 셸로 못 세고, 그
#   띄우기는 이미 워크트리 하나를 펴는 값을 낸다.
# ⚠ **입력은 압축된 JSON 이다**(키와 값 사이에 공백이 없다 — 실측). 가르는 글자는 입력 어디에 서든 맞는다 —
#   `prompt` 칸만 잘라 내려면 JSON 문자열의 끝을 셸로 가려야 해, 그 값을 안 들인다.
# ⚠ **덧말은 사실로 쓴다** — 명령조의 바깥 글은 프롬프트 주입 방어에 걸릴 수 있다(Claude Code 훅 문서). 덧말에 큰따옴표 ·
#   역슬래시 · 줄바꿈을 안 넣는다 — JSON 글자 안에 그대로 실린다.
#
# 윗줄들이 홈 `~/.claude/settings.json` 등록의 진본이다(뜻과 심기는 `tool-homes.py` 머리말 · `tool-homes.conf` 의 hook 꼴). 홈 등록은 이 파일을 점(`.`)으로 읽어 같은 셸 안에서 돌고, 끝의 `exit 0` 이 훅을 끝낸다.
#
# 시험 — `python -X utf8 scripts/check-lane-launch.py` (종류 파일을 가리키는데 모델 인자가 없으면 막나 · 격리 워크트리
#   띄우기에 앞선 커밋 수를 대나를 문다).
# shellcheck shell=sh  # 점으로 읽혀 셔뱅이 없다 — 어느 셸이 읽어도 서게 POSIX 로 잰다
j=; while IFS= read -r _l || [ -n "$_l" ]; do j="$j$_l"; done
case "$j" in *'"tool_name":"Agent"'*) ;; *) exit 0 ;; esac
# 모델 인자 — 머리말 「가르는 글자」 · 「모델」. 홈에 종류 파일이 없으면 막지 않는다(머리말 「홈 자리」)
if [ -f "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/agent-envelope/assets/lanes/common.md" ]; then
  case "$j" in
    *'agent-envelope/assets/lanes/'*|*'agent-envelope\\assets\\lanes\\'*|*'agent-envelope\\assets/lanes/'*)
      case "$j" in
        *'"model":"'*) ;;
        *) printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}' "레인 모델 — 이 Agent 띄우기는 스킬 agent-envelope 의 종류 파일을 가리키는 봉투인데 model 인자가 없어 막았다. 인자가 없으면 레인은 띄우는 세션의 모델로 뜬다 — 봉투의 Carrier · model 칸에 적은 것은 레인이 읽는 글일 뿐 모델을 정하지 않는다. 모델 표가 이 무게에 대는 모델은 스킬 agent-envelope 의 scripts/carriers.py 가 찍는 deep · errand 줄에 있다. 그 모델을 model 인자로 주어 같은 띄우기를 다시 부른다 — 세션의 모델로 띄우려던 것이면 그 모델 이름을 인자로 적는다."
           exit 0 ;;
      esac ;;
  esac
fi
# 워크트리 판 — 머리말 「워크트리 판」
_base=
case "$j" in
  *'"isolation":"worktree"'*)
    if _n=$(git rev-list --count refs/remotes/origin/HEAD..HEAD 2>/dev/null); then
      [ "$_n" = 0 ] || _base="격리 워크트리 판 알림 — 이 저장소의 HEAD 가 마지막으로 받은 원격 기본 브랜치(refs/remotes/origin/HEAD)보다 $_n 커밋 앞섰다. 격리 워크트리는 설정 worktree.baseRef 가 head 가 아니면 원격 기본 브랜치에서 뜨므로 이 레인의 트리에는 그 $_n 커밋이 없다 — 레인이 그것에 기대면 낡은 판 위에서 짓고 거둘 때 충돌로 돌아온다. 견준 원격 판은 마지막으로 받은 것이다 — 이 훅은 받지 않는다."
    elif git config --get remote.origin.url >/dev/null 2>&1; then
      _base="격리 워크트리 판 알림 — 이 저장소에 원격 기본 브랜치를 가리키는 refs/remotes/origin/HEAD 가 없어 HEAD 가 그보다 앞섰는지 못 견줬다(그 자리는 git remote set-head origin --auto 가 세운다). 격리 워크트리는 설정 worktree.baseRef 가 head 가 아니면 원격에서 그 판을 받아 뜨고, 못 받으면 지금 HEAD 에서 뜬다 — 밀지 않은 커밋이 레인의 트리에 있는지 이 훅은 모른다."
    fi ;;
esac
[ -n "$_base" ] || exit 0
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"%s"}}' "$_base"
exit 0
