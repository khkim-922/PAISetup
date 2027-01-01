"""셸 실수 문의 몸통 — Bash · PowerShell 도구의 명령에서 비싼 실수 넷을 그 순간에 골라 막는다.

부르는 꼴: 껍데기(`shell-slip.sh`)가 훅 입력 JSON 을 표준입력으로 넘긴다(낌새가 있을 때만). 인자는 셋이다 — 아직 안 낸 덧말의
  종류(`map,near,skill` · 비면 덧말을 안 본다) · 이 대화 · 레인의 이름 · 낸 표지를 적는 파일.
내는 것: 걸리면 `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":…}}`
  한 덩이. 안 걸리면 아무것도 안 낸다. 묻는 답(`ask`)은 안 낸다 — 권한 모드가 bypass 여도 승인 창이 떠, 누를 사람이 없는 판이
  거기서 멈춘다. 막으면 까닭이 모델에 닿아 고쳐 친다.
  안 막는 판에서 물은 덧말이 걸리면 `additionalContext` 한 덩이를 내고 그 종류의 표지를 파일에 적는다.
종료 값: 0 — 냈거나 낼 것이 없다. 입력을 못 읽거나 가르다 지면 예외로 끝나고, 껍데기가 못 쟀다는 덧말을 내며 지나간다.

거는 넷 — 무엇에 걸고 무엇을 두나. 커밋의 출력을 파이프로 넘기는 실수는 안 건다 — 두 달에 369 번 걸릴 물음은 소음이다.
  이름 · 창 제목으로 끄기(막는다) — 같은 이름 · 제목을 가진 남의 프로그램까지 함께 닫힌다.
    건다: pkill · killall · taskkill /IM · taskkill /FI 의 PID 아닌 거르개 · Stop-Process(spps · PowerShell 의 kill)가 -Name 이거나
    -Id 없이 Get-Process 가 고른 것을 받을 때 · 창 제목(MainWindowTitle)으로 고른 것을 끄기 · 이름으로 고른 것의 .Kill() ·
    pgrep 이 고른 것을 kill.
    둔다: Stop-Process -Id · taskkill /PID · kill <PID> · 그 낱말을 찾거나 찍는 명령(grep · echo 의 인자 · 따옴표 안의 글).
  상태를 바꾸는 스크립트를 앞만 읽고 끊는 자에(막는다) — STATE_SCRIPTS 가운데 하나를 실행한 출력이 같은 파이프에서 head ·
    Select-Object -First 로 간다. 그 줄 수가 차면 스크립트가 그 자리에서 멈춰, 쓰기 전에 끊기면 성공처럼 보이고 아무것도 안
    바뀐다.
    둔다: 스크립트 글을 읽는 명령(Get-Content · cat · grep · git diff) · -Last · tail · 파일로 받은 뒤 거르기 · 읽기만 하는 판
    (설치기 -Describe · 뽑기 --check · --touches · --gate-only · 손 check · --dry-run · 배포의 -Yes 없는 계획 판) — 끊겨도 잃는 것이 없다.
  한글이 든 파워셸 스크립트를 셸 넘김으로 쓰기(막는다) — sh 문법의 `>` · `>>` · tee 가 .ps1 · .psm1 · .psd1 에 쓰고 명령 글에 ASCII
    밖 글자가 든다. BOM 은 Write · Edit 뒤의 훅만 찍어, 그 파일을 PowerShell 5.1 이 cp949 로 읽고 파서가 죽는다.
    둔다: 글이 다 ASCII · 그 스크립트를 읽거나 돌리기만 하는 명령 · 다른 확장자에 쓰기.
  레인이 설치기를 돌리기(막는다) — 부른 쪽이 레인(훅 입력의 `agent_id` · 환경값 LANE_ENV)이고 INSTALLERS 가운데 하나를 실행한다.
    레인은 봉투의 「돌리지 말라」를 제 판단으로 넘고, 설치 · 걷어내기는 되돌릴 수 없는 이 PC 의 동작이다.
    둔다: install.ps1 -Describe · 설치기를 떼어 돌리는 검사 스크립트 · 설치기 글을 읽는 명령 · 부모 세션(사람)의 실제 설치.

이웃(near) — 코드 파일을 처음 읽을 때(셸의 읽는 명령 · Read 도구) 그 파일을 누가 부르고 무엇에 기대는지, 이웃마다 맡은 일과 함께 붙인다 —
  나란히 있는 저장소의 코드 · 설정이 그 이름을 적은 자리까지. 글은 스킬 code-impact 의 `graph_look.py` 가 짓는다. 파일마다 한 번이고 한 명령에 NEAR_FILES 개까지다 — 넘는 파일은 다음에 읽을 때 붙는다.
  안 붙인다: 그래프가 없는 저장소 · 그래프가 모르는 파일.
  글자로 찾는 순간(grep · rg · git grep · Select-String · Grep 도구)에는 찾는 말에 든 함수 · 클래스마다 부르는 쪽 한 단을 붙인다. 글은 같은 스킬의
  `graph_look.py` 가 짓는다. 이름마다 한 번이고 한 명령에 NEAR_NAMES 개까지다. 안 붙인다: 정의가 여러 곳인 흔한 이름 · 앞 명령의 출력을 거르는 grep.
  고치는 순간(heredoc · sed -i 로 코드 파일을 고치는 명령 · Edit 도구)에는 그 글이 닿는 함수마다 부르는 쪽 한 단을 붙인다 — 읽거나 찾을 때 붙은 글은 고칠 때쯤
  멀리 있거나 압축으로 사라졌다. 함수마다 한 번이고 한 명령에 NEAR_NAMES 개까지이며, 넘는 것은 이름만 댄다. 못 본다: 파일로 지어 둔 스크립트가 고치는 것 ·
  맨 위의 상수 · 부르는 쪽이 그래프에 없는 함수.
덧말 둘 — 스킬이 걸릴 순간을 사실로 댄다. 스킬 본문은 옮기지 않는다(요약이 붙으면 그 요약이 스킬을 대신한다).
  map — 셸로 코드 파일을 읽는다: 읽는 명령(CODE_READERS)의 파일 인자가 코드 파일이다. 안 건다: 코드 파일을 돌리거나 담거나 쓰는 명령 ·
    grep 의 찾는 말에만 든 파일 이름.
  skill — 스킬 폴더에 새 `SKILL.md` 나 `scripts/` 의 스크립트가 선다: 셸 넘김 · tee 의 받는 파일이 아직 없거나, Write 가 새로 지었다.
    못 본다: cp · mv · 파이썬이 쓴 파일 · 경로에 변수가 든 것.

어떻게 읽나 — 따옴표 · heredoc · here-string · 묶음(`( )` · `{ }` · `$( )` · 백틱)을 아는 작은 가르개로 명령 글을 파이프 ·
단 · 낱말로 가르고, 단마다 실제로 도는 명령을 앞붙이(sudo · env · xargs · & · .)를 걷고 고른다. 셸을 띄우는 명령
(powershell -Command · -File · -EncodedCommand · bash -c · cmd /c)과 묶음의 안은 그 문법으로 다시 갈라 같은 판정에 넣는다.
⚠ 셸 문법을 다 따르지는 않는다 — 모르는 꼴은 낱말로 읽혀 안 걸리는 쪽으로 진다. 무해한 명령을 막으면 일이 헛돈다.
"""
import base64
import importlib.util
import json
import os
import pathlib
import re
import sys
import zlib

SH, PS, CMD = 'sh', 'ps', 'cmd'                 # 명령 글의 문법 — 도구가 첫 문법을, 셸을 띄우는 명령이 안쪽 문법을 정한다
TOOL_DIALECT = {'PowerShell': PS}               # 그 밖의 도구(Bash)는 SH
ESCAPE = {SH: '\\', PS: '`', CMD: '^'}          # 따옴표 밖에서 다음 글자를 그대로 두는 글자
GROUP = '\x00'                                  # 낱말 안의 묶음 자리 — 낱말 글에서 묶음을 알아보는 표지
MAX_DEPTH = 4                                   # 안쪽 명령을 다시 가르는 깊이 한도

# 상태를 바꾸는 스크립트 — 설치기(install) · 배포(deploy) · 원격 설치(setup-remote) · 배포본 뽑기(build-dist) · 홈에 놓는 손
#   (tool-homes). 이름으로만 알아본다 — 다른 저장소의 같은 이름(deploy.ps1 · install.ps1)도 상태를 바꾸는 꼴이라 같이 막는다.
STATE_SCRIPTS = ('deploy.ps1', 'install.ps1', 'install.cmd', 'setup-remote.sh', 'build-dist.sh', 'tool-homes.py')
STATE_NAME = re.compile(r'(?:^|[\\/.:])(%s)$' % '|'.join(re.escape(s) for s in STATE_SCRIPTS))
# 읽기만 하는 판 — 그 스크립트가 아무것도 안 쓰는 깃발 · 부명령. 끊겨도 잃는 것이 없어 안 막는다(소문자로 견주고 PowerShell 의
#   `-깃발:값` 은 `:` 앞까지). deploy.ps1 은 `-Ask` 를 주면 계획만 찍고 묻는다.
READ_ONLY_ARGS = {'install.ps1': ('-describe',), 'build-dist.sh': ('--check', '--touches', '--gate-only'),
                  'tool-homes.py': ('check', '--dry-run'), 'deploy.ps1': ('-ask',)}
# 설치기 — 창(install.ui.ps1) · 감싸개(install.cmd) · 묶은 실행 파일(Setup.exe)도 몸통(install.ps1)을 부른다. 레인은 읽기만 하는 판
#   (install.ps1 -Describe)만 돌린다 — 나머지는 이 PC 의 설치를 깔거나 걷는다. 앞 셋은 -Describe 를 안 받아 늘 막힌다.
INSTALLERS = ('install.ps1', 'install.ui.ps1', 'install.cmd', 'setup.exe')
INSTALLER_NAME = re.compile(r'(?:^|[\\/.:])(%s)$' % '|'.join(re.escape(s) for s in INSTALLERS))
# 레인의 표지 — 서브에이전트 안에서 부른 훅의 입력에는 `agent_id` 가 들고(부모 세션에는 없다), 레인 러너가 띄운 `claude -p` 에는
#   러너가 이 환경값을 싣는다(agent-envelope `runner_common.LANE_ENV` 가 원본 · 검사가 그 상수로 견준다). 값이 비지 않으면 레인이다.
LANE_INPUT_KEY = 'agent_id'
LANE_ENV = 'PAISETUP_LANE'

# 앞붙이 — 뒤의 명령을 돌리는 말. 그 선택 가운데 값을 하나 받는 것 · 이름=값 꼴 · timeout 의 시간도 같이 걷는다
PREFIX_CMDS = ('sudo', 'exec', 'nohup', 'time', 'command', 'builtin', 'nice', 'stdbuf', 'env', 'timeout', 'xargs', '&', '.', 'call')
PREFIX_VALUE_OPTS = {'xargs': ('-n', '-P', '-I', '-L', '-s', '-d', '-E', '-a'), 'sudo': ('-u', '-g'), 'env': ('-u', '-C', '-S'),
                     'nice': ('-n',), 'timeout': ('-s', '-k')}
SH_KEYWORDS = ('if', 'then', 'else', 'elif', 'do', 'while', 'until', '!')      # 뒤에 명령이 오는 셸 예약어
ASSIGN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*=')

PS_HOSTS = ('powershell', 'pwsh')
SH_HOSTS = ('bash', 'sh', 'zsh', 'dash')
CMD_HOSTS = ('cmd',)
RUNNERS = ('python', 'python3', 'pythonw', 'py', 'node', 'uv', 'uvx')   # 스크립트 파일을 인자로 받아 돌리는 것
LAUNCHERS = ('start-process', 'saps', 'start')  # 실행 파일을 인자로 받아 띄우는 것
SCRIPT_WORD = re.compile(r'\.(ps1|psm1|py|pyw|sh|bash|cmd|bat|exe|js|mjs|cjs)$', re.I)   # 셸 · 러너가 돌리는 스크립트 꼴 낱말
PS_HOST_VALUE = ('windowstyle', 'inputformat', 'outputformat', 'version', 'configurationname', 'psconsolefile',
                 'settingsfile', 'workingdirectory')                   # 값을 하나 받는 powershell 매개변수(앞 두 글자 이상)
PS_HOST_VALUE_SHORT = ('w', 'v', 'wd', 'if', 'of', 'ep')
SH_HOST_VALUE = ('-o', '+o', '-O', '+O')

STOP_VERBS = ('stop-process', 'spps')           # PowerShell 의 kill 별칭은 문법이 PS 일 때만 이 무리다
LISTERS = ('get-process', 'gps')                # 프로세스를 이름 · 속성으로 고르는 자 — PowerShell 의 ps 별칭도
PID_LOOKUPS = ('pgrep', 'pidof')
PID_WORD = re.compile(r'\d+(,\d+)*,?')          # 숫자로 적은 PID 한 낱말 — `12,34` · 쉼표 뒤에 띄어 쓴 `12,` 도

WHY_KILL = ('이름 · 창 제목으로 프로세스를 끈다(%s). 같은 이름 · 제목을 가진 다른 프로그램(브라우저 · 편집기)까지 함께 닫힌다. '
            '직접 띄운 프로세스라면 띄울 때 PID 를 받아(Start-Process -PassThru 의 .Id · $!) 그 PID 로 자식까지 끈다 — '
            'taskkill /T /F /PID(Git Bash 는 앞에 MSYS_NO_PATHCONV=1). Stop-Process -Id 는 그 하나만 꺼 자식이 부모 없이 남는다. '
            'PID 를 못 받았으면 띄우기 전에 뜬 목록과의 차집합만 끈다. 그것도 없으면 목록(PID · 이름 · 명령줄)을 먼저 찍어 보고 '
            '제 것인 PID 만 끈다. 어느 것이 제 것인지 못 가르면 끄지 말고 사람에게 말한다.')
WHY_STATE = ('상태를 바꾸는 스크립트(%s)의 출력을 앞만 읽고 끊는 자(head · Select-Object -First)에 물렸다 — 그 줄 수가 차면 '
             '스크립트가 그 자리에서 멈춘다. 쓰기 전에 끊기면 성공처럼 보이고 아무것도 안 바뀐다. 출력을 파일로 받고(> out.txt '
             '2>&1) 그 파일을 거른다 — head -n N out.txt · Get-Content out.txt -TotalCount N.')
WHY_LANE = ('레인이 설치기(%s)를 돌린다 — 읽기만 하는 판(install.ps1 -Describe) 밖의 설치기는 이 PC 의 설치를 깔거나 걷고, 틀린 깃발도 '
            '그 자리에서 멈춘다는 보장이 없다. 설치기의 동작은 -Describe 판 · 설치기를 떼어 가짜 홈에서 돌리는 검사'
            '(scripts/check-dist-*.ps1)로 잰다. 실제 설치 · 걷어내기가 꼭 들면 멈추고 부모 세션에 그 까닭을 보고한다 — 돌리는 것은 사람이 정한다.')

# 파워셸 스크립트 — Windows PowerShell 5.1 은 BOM 없는 스크립트를 cp949 로 읽어 한글이 깨지고 파서가 죽는다. BOM 은 Write · Edit 뒤의
#   훅(utf8-bom.sh)이 찍고, 셸 넘김(> · >> · tee)으로 쓴 파일은 그 훅이 못 본다. 글이 다 ASCII 면 BOM 이 없어도 같아 둔다.
PS_SCRIPT = re.compile(r'\.ps[md]?1$', re.I)
REDIRECT_WORD = re.compile(r'(?:[0-9]|&)?(?:>>?|<<?<?)&?')
REDIRECT = re.compile(r'^(?:[0-9]|&)?>>?(.*)$')
WHY_PS_WRITE = ('한글이 든 파워셸 스크립트(%s)를 셸 넘김으로 쓴다 — BOM 이 안 붙어 PowerShell 5.1 이 cp949 로 읽고 한글 · 따옴표가 깨진다. '
                'BOM 은 Write · Edit 도구 뒤의 훅이 찍으니 그 도구로 쓴다. 길면 코드 룰 [Small Writes] 대로 뼈대를 먼저 Write 하고 '
                'Edit 로 덩어리씩 덧붙인다 — 한 번에 크게 쓴 호출은 잘려 통째로 진다.')

# 덧말(머리말 「덧말 둘」) — 확장자는 코드 룰이 걸리는 것 가운데 셸로 읽는 것이다. ⚠ 껍데기의 낌새 글롭이 이 셋을 다 덮어야 한다
CODE_FILE = re.compile(r'\.(?:py|js|mjs|sh|ps1)$', re.I)
CODE_READERS = {SH: ('cat', 'sed', 'head', 'tail', 'grep', 'rg'), PS: ('get-content', 'gc', 'cat', 'select-string', 'sls')}
PATTERN_FIRST = ('grep', 'rg')                   # 첫 맨 인자가 찾는 말인 것 — `-e` · `-f` 로 준 판은 다 파일이다
PATTERN_OPTS = ('-e', '-f', '--regexp', '--file')
SKILL_FILE = re.compile(r'(?:^|/)skills/[^/]+/(?:SKILL\.md|scripts/.+\.(?:py|js|mjs|sh|ps1))$', re.I)
CHANGE_DIR = ('cd', 'pushd', 'set-location', 'sl')
MSYS_DRIVE = re.compile(r'^/([A-Za-z])(?=/|$)')  # Git Bash 의 드라이브 꼴 — /c/… 는 C:/… 다
CODE_RULE = 'rules/code-implementation.md'       # Claude 홈 아래의 자리
GIVEN_LIMIT = 48000                              # 낸 표지 파일의 글자 한도 — 넘으면 뒤 절반만 남긴다
NEAR_HAND = 'skills/code-impact/scripts/graph_look.py'   # Claude 홈 아래의 자리 — 이웃 글과 이름의 답을 짓는 손
NEAR_FILES = 3                                   # 한 명령에 이웃을 붙이는 파일 수
NEAR_NAMES = 3                                   # 한 명령에 부르는 쪽을 붙이는 이름 수
REST_NAMES = 8                                   # 그 수를 넘은 함수 가운데 이름을 대는 수
SEARCHERS = {SH: ('grep', 'rg', 'egrep'), PS: ('select-string', 'sls', 'rg')}
PATTERN_VALUE = ('-e', '--regexp', '-pattern')   # 찾는 말을 값으로 받는 선택
REGEX_ESCAPE = re.compile(r'\\[A-Za-z]')         # `\b` · `\s` — 뒤 낱말에 글자가 붙지 않게 먼저 걷는다
CODE_NAME = re.compile(r'[\w./~:\\-]+\.(?:py|js|mjs|sh|ps1)\b', re.I)   # 명령 글에 적힌 코드 파일 이름
SEARCH_NAME = re.compile(r'[A-Za-z_][\w-]{3,}')
NOTE_NAMES = ('%s\n찾는 이름을 부르는 쪽이다(정의가 여러 곳인 이름과 넷째 이름부터는 안 붙였다). 이 일과 상관있는 자리인지는 읽고 가른다. 상수 · 환경변수 · 파일 · '
              '스킬까지 어떤 이름이든 sh "%s" look <이름> 한 번이 쓰는 함수 · 설정 · 글 · 이웃 저장소를 함께 낸다(더 넓히려면 --depth 2).')
NOTE_NEAR = ('%s\n고치기 전에 — 하려는 일을 이미 하는 조각이 위에 있는지부터 본다. 고칠 함수가 정해지면 sh "%s" look "<파일>:<줄>" 로 '
             '그 함수를 부르는 줄과 기대는 것만 본다(1 초 안 · 한 단 더 넓히려면 --depth 2).')
NOTE_EDIT = ('%s\n지금 고치는 함수를 부르는 쪽이다. 이름 · 인자 · 내는 값 · 동작이 바뀌면 이 자리들을 열어 함께 맞춘다 — 같은 까닭으로 함께 고칠 자리인지는 읽고 가른다. '
             '더 넓히려면 sh "%s" look "<파일>:<줄>" --up --depth 2.')
NOTE_MAP = ('이 %s에서 셸로 코드를 읽는 첫 자리다.%s 함수 · 클래스가 어디 정의되고 누가 부르나를 줄 번호로 먼저 잡는 길은 '
            '스킬 code-impact 에 있다 — 본문은 이 줄에 옮기지 않았다.')
NOTE_RULE = (' 코드 룰(%s)은 파일 도구가 코드를 열 때 실리는 글이라 셸 읽기로는 대개 안 실리고, cd 로 시작하는 명령이면 거의 안 실린다 — '
             '앞에 그 글이 안 보이면 아직 안 실린 것이다.')
NOTE_SKILL = ('이 %s에서 스킬 폴더에 새 파일(%s)이 서는 첫 자리다. 스킬을 새로 짓거나 명령 · 스크립트를 더하는 차례는 스킬 '
              'skill-from-standard 에 있다 — 본문은 이 줄에 옮기지 않았다.')


# ── 가르개 ───────────────────────────────────────────────────────────────────────────────────────────────
def quote_end(src, i, dialect, depth=0):
    """src[i] 의 큰따옴표를 닫는 따옴표의 자리 — 안의 `$( )` 는 제 따옴표를 따로 센다. 짝이 없으면 -1."""
    k, n, esc = i + 1, len(src), ESCAPE[dialect]
    while k < n and src[k] != '"':
        if dialect != CMD and src[k] == esc:
            k += 2
            continue
        if dialect != CMD and depth < MAX_DEPTH and src.startswith('$(', k):
            end = close_of(src, k + 1, '(', ')', dialect, depth + 1)
            k = end + 1 if end > 0 else k + 2
            continue
        k += 1
    return k if k < n else -1


def close_of(src, i, opener, closer, dialect, depth=0):
    """src[i] 의 여는 글자에 짝인 닫는 글자의 자리 — 따옴표 · 주석 · heredoc 본문 안은 안 센다. 짝이 없으면 -1."""
    level, j, n, esc = 0, i, len(src), ESCAPE[dialect]
    docs, shifts = [], src.startswith('((', i)      # `$(( ))` 안의 `<<` 는 셈이다
    while j < n:
        c = src[j]
        if c == esc and dialect != CMD:
            j += 2
            continue
        if c == "'" and dialect != CMD:
            k = src.find("'", j + 1)
            if k < 0:
                return -1
            j = k + 1
            continue
        if c == '"':
            k = quote_end(src, j, dialect, depth)
            if k < 0:
                return -1
            j = k + 1
            continue
        if c == '$' and src.startswith('${', j):     # `${#x}` 의 `#` 는 주석이 아니다
            k = src.find('}', j)
            if k < 0:
                return -1
            j = k + 1
            continue
        if c == '#' and dialect != CMD and src[j - 1:j] in (' ', '\t', '\n', ';', opener):
            k = src.find('\n', j)
            if k < 0:
                return -1
            j = k
            continue
        if dialect == SH and not shifts and src.startswith('<<', j):
            here = src.startswith('<<<', j)
            m = None if here else HEREDOC_OPEN.match(src, j)
            if m:
                docs.append((heredoc_delim(m), bool(m.group('strip')), None, False))
            j = m.end() if m else j + (3 if here else 2)
            continue
        if c == '\n' and docs:
            j, docs = skip_heredocs(src, j + 1, docs), []
            continue
        if c == opener:
            level += 1
        elif c == closer:
            level -= 1
            if level == 0:
                return j
        j += 1
    return -1


def skip_heredocs(src, i, docs, bodies=None):
    """줄 머리 i 부터 heredoc 본문을 건너뛴 자리 — docs 는 (끝말, 탭 걷기, 본문을 받을 단 또는 None, 끝말을 감쌌나)를 나온 차례대로.
    본문은 글이지만 셸이 받아 돌리는 단(`bash <<EOF`)이면 명령이다 — 그 단의 `<<` 낱말에 안쪽 명령 글로 붙인다.
    bodies 를 주면 (단, 본문, 끝말을 감쌌나)를 거기에 모은다."""
    n = len(src)
    for delim, strip, seg, quoted in docs:
        start = end = i
        while i < n:
            j = src.find('\n', i)
            line = src[i:j if j >= 0 else n].rstrip('\r')
            end, i = i, j + 1 if j >= 0 else n
            if (line.lstrip('\t') if strip else line) == delim:
                break
        else:
            end = n
        if seg is not None and runs_stdin(seg):
            next(nested for text, nested in seg if text == '<<' + delim).append(src[start:end])
        if seg is not None and bodies is not None:
            bodies.append((seg, src[start:end], quoted))
    return i


ANSI_C = {'n': '\n', 't': '\t', 'r': '\r'}      # `$'…'` 가 푸는 글자 가운데 명령을 가르는 것
HEREDOC_OPEN = re.compile(r"""<<(?P<strip>-?)[ \t]*(?:'([^']*)'|"([^"]*)"|\\?([^\s;&|<>()'"]+))""")


def heredoc_delim(m):
    return next(g for g in m.groups()[1:] if g is not None)


def runs_stdin(seg):
    """sh 단이 표준 입력을 명령으로 돌리나 — 셸이고 돌릴 스크립트 파일 · `-c` 글을 따로 안 받았다."""
    name, args = head_of(seg, SH)
    if name not in SH_HOSTS or sh_inner(args):
        return False
    args = without_redirects(args)
    files = [a for i, a in enumerate(args) if a != '/dev/stdin' and a[:1] not in ('-', '+') and args[i - 1:i] not in ([o] for o in SH_HOST_VALUE)]
    return '-s' in args or not files


def without_redirects(args):
    """넘김(`2>&1` · `> 자리` · `<<끝말`)을 걷은 낱말들 — 글자와 자리가 떨어져 있으면 뒤 낱말도 걷는다."""
    out, i = [], 0
    while i < len(args):
        m = REDIRECT_WORD.match(args[i])
        if not m:
            out.append(args[i])
        i += 2 if m and not args[i][m.end():] else 1
    return out


def parse(src, dialect, bodies=None):
    """명령 글 → 파이프 목록. 파이프 = 단 목록, 단 = 낱말 목록, 낱말 = (글, [안쪽 명령 글]).

    && · || · ; · 줄 · (sh 의) 홑 & 는 파이프를 끊고, | · |& 는 단을 끊는다. 넘김(2>&1 · &>)은 낱말이다.
    묶음은 낱말 안에 GROUP 표지로 남고(큰따옴표 안의 `$( )` 는 글 그대로) 그 안의 글이 안쪽 명령 글로 붙는다. heredoc ·
    here-string 본문은 글이지 명령이 아니다 — 셸이 받아 돌리는 heredoc 만 안쪽 명령 글이다. bodies 를 주면
    heredoc 의 (단, 본문, 끝말을 감쌌나)를 거기에 모은다."""
    pipes, segs, words = [], [], []
    cur, docs = None, []
    esc, i, n = ESCAPE[dialect], 0, len(src)

    def word():
        nonlocal cur
        if cur is None:
            cur = [[], []]
        return cur

    def end_word():
        nonlocal cur
        if cur is not None:
            words.append((''.join(cur[0]), cur[1]))
            cur = None

    def end_seg():
        nonlocal words
        end_word()
        segs.append(words)
        words = []

    def end_pipe():
        nonlocal segs
        end_seg()
        if any(segs):
            pipes.append(segs)
        segs = []

    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ''
        if c == '\n':
            end_pipe()
            i = skip_heredocs(src, i + 1, docs, bodies) if docs else i + 1
            docs = []
            continue
        if c in ' \t\r':
            end_word()
            i += 1
            continue
        if c == '#' and cur is None and dialect != CMD:
            j = src.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == esc:
            if nxt == '\n' or (nxt == '\r' and src[i + 2:i + 3] == '\n'):
                i += 2 if nxt == '\n' else 3        # 줄 이음
                continue
            word()[0].append(nxt)
            i += 2
            continue
        if dialect == PS and c == '@' and cur is None and nxt in ('"', "'") and src[i + 2:i + 3] in ('\n', '\r'):
            end = src.find('\n' + nxt + '@', i + 2)      # here-string — 본문은 글이다
            end = n if end < 0 else end
            word()[0].append(src[i + 2:end])
            i = end + 3
            continue
        if dialect == SH and c == '$' and nxt == "'":
            j, buf = i + 2, []
            while j < n and src[j] != "'":
                if src[j] == '\\' and j + 1 < n:
                    buf.append(ANSI_C.get(src[j + 1], src[j + 1]))
                    j += 2
                    continue
                buf.append(src[j])
                j += 1
            word()[0].extend(buf)
            i = j + 1
            continue
        if c == "'" and dialect != CMD:
            j, buf = i + 1, []
            while j < n:
                if src[j] == "'":
                    if dialect == PS and src[j + 1:j + 2] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                buf.append(src[j])
                j += 1
            word()[0].extend(buf)
            i = j + 1
            continue
        if c == '"':
            j, buf = i + 1, []
            while j < n:
                d = src[j]
                if d == '"':
                    if dialect == PS and src[j + 1:j + 2] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    break
                if dialect == SH and d == '\\' and src[j + 1:j + 2] in ('"', '\\', '$', '`', '\n'):
                    buf.append(src[j + 1])
                    j += 2
                    continue
                if dialect == PS and d == '`' and j + 1 < n:
                    buf.append(src[j + 1])
                    j += 2
                    continue
                tick = re.compile(r'`((?:[^`\\]|\\.)*)`', re.S).match(src, j) if dialect == SH else None
                if tick:                             # 따옴표 안의 백틱도 셸이 돌린다
                    buf.append(tick.group(0))
                    word()[1].append(tick.group(1))
                    j = tick.end()
                    continue
                end = close_of(src, j + 1, '(', ')', dialect) if dialect != CMD and src.startswith('$(', j) else -1
                if end > 0:                          # 따옴표 안의 묶음 — 글로 남기되 그 안은 도는 명령이다
                    buf.append(src[j:end + 1])
                    word()[1].append(src[j + 2:end])
                    j = end + 1
                    continue
                buf.append(d)
                j += 1
            word()[0].extend(buf)
            i = j + 1
            continue
        if dialect == SH and c == '`':
            j = i + 1
            while j < n and src[j] != '`':
                j += 2 if src[j] == '\\' else 1
            w = word()
            w[0].append(GROUP)
            w[1].append(src[i + 1:j])
            i = j + 1
            continue
        if c == '$' and nxt == '{':
            j = src.find('}', i)                     # ${변수} — 글이다
            j = n - 1 if j < 0 else j
            word()[0].append(src[i:j + 1])
            i = j + 1
            continue
        if c in '({' or (c == '$' and nxt == '('):
            at = i + 1 if c == '$' else i
            opener = src[at]
            closer = ')' if opener == '(' else '}'
            j = close_of(src, at, opener, closer, dialect)
            if j > 0:
                w = word()
                w[0].append(GROUP)
                w[1].append(src[at + 1:j])
                i = j + 1
                continue
        if c == ';':
            end_pipe()
            i += 1
            continue
        if c == '|':
            if nxt == '|':
                end_pipe()
                i += 2
                continue
            end_seg()
            i += 2 if nxt == '&' else 1
            continue
        if c == '&':
            prev = ''.join(cur[0])[-1:] if cur is not None else ''
            if prev in ('>', '<') or nxt == '>':     # 2>&1 · >&2 · &> — 넘김이다
                word()[0].append('&')
                i += 1
                continue
            if nxt == '&':
                end_pipe()
                i += 2
                continue
            if dialect == PS:                        # 부름 연산자 — 뒤가 돌 명령이다
                end_word()
                words.append(('&', []))
                i += 1
                continue
            end_pipe()
            i += 1
            continue
        if dialect == SH and c == '<' and nxt == '<' and src[i + 2:i + 3] != '<':
            m = HEREDOC_OPEN.match(src, i)
            if m:
                end_word()
                words.append(('<<' + heredoc_delim(m), []))
                docs.append((heredoc_delim(m), bool(m.group('strip')), words, bool(re.search(r'[\'"\\]', m.group(0)))))
                i = m.end()
                continue
        word()[0].append(c)
        i += 1
    end_pipe()
    return pipes


# ── 단 읽기 ───────────────────────────────────────────────────────────────────────────────────────────────
def cmd_name(text):
    """낱말의 명령 이름 — 마지막 경로 조각 · 소문자 · `.exe` 뺌."""
    base = re.split(r'[\\/]', text)[-1].lower()
    return base[:-4] if base.endswith('.exe') else base


def effective(seg, dialect):
    """단에서 실제로 도는 명령 낱말의 자리 — 셸 예약어 · 앞붙이 · 이름=값 · PowerShell 의 `$x =` 를 걷는다. 없으면 None."""
    k = 0
    while k < len(seg):
        text = seg[k][0]
        name = cmd_name(text)
        if dialect == SH and (text in SH_KEYWORDS or ASSIGN.match(text)):
            k += 1
            continue
        if dialect == PS and text.startswith('$') and k + 1 < len(seg) and seg[k + 1][0] == '=':
            k += 2
            continue
        if name in PREFIX_CMDS:
            k += 1
            while k < len(seg):
                opt = seg[k][0]
                if opt.startswith('-') and len(opt) > 1:
                    k += 2 if opt in PREFIX_VALUE_OPTS.get(name, ()) else 1
                    continue
                if name == 'env' and ASSIGN.match(opt):
                    k += 1
                    continue
                break
            if name == 'timeout' and k < len(seg):
                k += 1
            continue
        return k
    return None


def head_of(seg, dialect):
    """(명령 이름, 인자 글 목록) — 도는 명령이 없으면 (None, [])."""
    k = effective(seg, dialect)
    if k is None:
        return None, []
    return cmd_name(seg[k][0]), [t for t, _ in seg[k + 1:]]


def params(args):
    """PowerShell 꼴 매개변수 이름들 — `-` 를 떼고 소문자 · `:값` 뺌."""
    return [a[1:].lower().split(':')[0] for a in args if a.startswith('-') and len(a) > 1]


def ps_host_kind(p):
    """powershell 매개변수 → command · file · encoded · value · flag."""
    if p == 'c' or (len(p) >= 2 and 'command'.startswith(p)):
        return 'command'
    if p == 'f' or (len(p) >= 2 and 'file'.startswith(p)):
        return 'file'
    if p in ('e', 'ec') or (len(p) >= 2 and 'encodedcommand'.startswith(p)):
        return 'encoded'
    if p in PS_HOST_VALUE_SHORT or (len(p) >= 2 and 'executionpolicy'.startswith(p)) or \
            (len(p) >= 2 and any(v.startswith(p) for v in PS_HOST_VALUE)):
        return 'value'
    return 'flag'


def ps_inner(args):
    """PowerShell 호스트의 인자 → 안쪽 명령 글 — [(글, 문법)]. 이름 있는 갈래(-Command · -File · -EncodedCommand)와 맨 인자를 읽는다."""
    j = 0
    while j < len(args):
        a = args[j]
        if a.startswith('-') and len(a) > 1:
            kind = ps_host_kind(a[1:].lower().split(':')[0])
            if kind == 'command':
                rest = args[j + 1:]
                return [] if not rest or rest == ['-'] else [(' '.join(rest), PS)]
            if kind == 'file':
                return [(' '.join(args[j + 1:]), PS)]
            if kind == 'encoded':
                try:
                    return [(base64.b64decode(args[j + 1]).decode('utf-16-le'), PS)]
                except (IndexError, ValueError):
                    return []
            j += 2 if kind == 'value' else 1
            continue
        return [(' '.join(args[j:]), PS)]
    return []


def sh_inner(args):
    """sh · bash 호스트의 인자 → `-c` 뒤의 명령 글 — [(글, 문법)]."""
    j = 0
    while j < len(args):
        a = args[j]
        if a in SH_HOST_VALUE:
            j += 2
            continue
        if a.startswith('-') and not a.startswith('--') and 'c' in a[1:]:
            return [(args[j + 1], SH)] if j + 1 < len(args) else []
        if a[:1] in ('-', '+'):
            j += 1
            continue
        return []
    return []


def cmd_inner(args):
    """cmd 호스트의 인자 → `/c` · `/k` 뒤의 명령 글 — [(글, 문법)]."""
    for j, a in enumerate(args):
        if a.lower() in ('/c', '/k', '//c', '//k'):
            return [(' '.join(args[j + 1:]), CMD)]
    return []


def host_inner(seg, dialect):
    """셸을 띄우는 단이 돌리는 안쪽 명령 글 — [(글, 문법)]. 셸 사투리마다 읽는 손이 따로 있다."""
    name, args = head_of(seg, dialect)
    if name in PS_HOSTS:
        return ps_inner(args)
    if name in SH_HOSTS:
        return sh_inner(args)
    if name in CMD_HOSTS:
        return cmd_inner(args)
    return []


def inner_texts(seg, dialect):
    """이 단이 **돌리는** 안쪽 명령 글 — 도는 낱말이 묶음이면 그 안 · 셸을 띄우는 명령이면 그 안. [(글, 문법)]."""
    k = effective(seg, dialect)
    out = []
    if k is not None and seg[k][0].startswith(GROUP):
        out += [(t, dialect) for t in seg[k][1]]
    return out + host_inner(seg, dialect)


def find(seg, dialect, fn, depth=0):
    """fn(단, 문법)이 참인 첫 값 — 이 단과, 이 단이 돌리는 안쪽 명령의 모든 단에서 찾는다. 없으면 None."""
    got = fn(seg, dialect)
    if got or depth >= MAX_DEPTH:
        return got
    for text, d in inner_texts(seg, dialect):
        for pipe in parse(text, d):
            for s in pipe:
                got = find(s, d, fn, depth + 1)
                if got:
                    return got
    return None


def walk(src, dialect, depth=0):
    """명령 글과 그 안쪽(묶음 · 셸을 띄우는 명령 · 인자 안의 묶음)의 파이프를 다 낸다 — (파이프, 문법)."""
    if depth > MAX_DEPTH:
        return
    for pipe in parse(src, dialect):
        yield pipe, dialect
        for seg in pipe:
            for _, nested in seg:
                for text in nested:
                    yield from walk(text, dialect, depth + 1)
            for text, d in host_inner(seg, dialect):
                yield from walk(text, d, depth + 1)


# ── 판정 ─────────────────────────────────────────────────────────────────────────────────────────────────
def is_kill_verb(seg, dialect):
    name, _ = head_of(seg, dialect)
    return name in STOP_VERBS or name == 'taskkill' or (name == 'kill' and dialect == PS)


def is_lister(seg, dialect):
    """Get-Process 가 -Id 없이 고른다 — 이름 · 속성으로 고른 것이다."""
    name, args = head_of(seg, dialect)
    return (name in LISTERS or (name == 'ps' and dialect == PS)) and 'id' not in params(args)


def is_pid_lookup(seg, dialect):
    return head_of(seg, dialect)[0] in PID_LOOKUPS


def arg_runs(seg, dialect, fn):
    """인자 안의 묶음(`$(pgrep x)` · `(Get-Process x)`)이 fn 에 걸리나."""
    for _, nested in seg[1:]:
        for text in nested:
            for pipe in parse(text, dialect):
                if any(find(s, dialect, fn) for s in pipe):
                    return True
    return False


def taskkill_kind(args):
    """taskkill 의 인자가 이름(`/IM`) · 필터(`/FI`)로 끄는 꼴이면 그 이름 — 아니면 None."""
    low = [a.lower() for a in args]
    for j, a in enumerate(low):
        flag = a.lstrip('/-')
        if a[:1] in ('/', '-') and flag == 'im':
            return 'taskkill /IM'
        if a[:1] in ('/', '-') and flag == 'fi' and j + 1 < len(low) and not low[j + 1].lstrip().startswith('pid'):
            return 'taskkill /FI'
    return None


def stop_process_kind(name, seg, args, upstream, dialect):
    """Stop-Process(PowerShell 의 kill)가 이름 · 앞단이 고른 것으로 끄는 꼴이면 그 이름 — 아니면 None."""
    ps_ = params(args)
    least = 2 if name == 'kill' else 1
    if any((len(p) >= least and 'name'.startswith(p)) or (len(p) >= 3 and 'processname'.startswith(p)) for p in ps_):
        return 'Stop-Process -Name'
    if arg_runs(seg, dialect, is_lister):       # -Id (Get-Process x).Id · -InputObject (Get-Process x)
        return 'Get-Process 가 고른 것을 Stop-Process'
    if 'id' in ps_:
        return None
    if any(find(s, dialect, is_lister) for s in upstream):
        return 'Get-Process 가 고른 것을 Stop-Process'
    return None


def kill_by_name(pipe, i, dialect):
    """파이프의 i 째 단이 이름 · 창 제목으로 끄면 그 꼴 이름 — 아니면 None."""
    seg = pipe[i]
    name, args = head_of(seg, dialect)
    upstream = pipe[:i]
    if name in ('pkill', 'killall'):
        return name
    if name == 'taskkill':
        return taskkill_kind(args)
    if name in STOP_VERBS or (name == 'kill' and dialect == PS):
        return stop_process_kind(name, seg, args, upstream, dialect)
    if name in ('foreach-object', '%', 'foreach') and any(a.lower() == 'kill' for a in args):
        if any(find(s, dialect, is_lister) for s in upstream):
            return 'Get-Process 가 고른 것을 ForEach-Object Kill'
        return None
    if name == 'kill':
        if any(find(s, dialect, is_pid_lookup) for s in upstream) or arg_runs(seg, dialect, is_pid_lookup):
            return 'pgrep 이 고른 것을 kill'
    return None


def literal_pid_kill(seg, dialect):
    """끄는 단이 숫자로 적은 PID 만 받나(Stop-Process -Id 12,34 · taskkill /PID 12) — 그런 끄기는 창 제목으로 고른 것일 수 없다."""
    _, args = head_of(seg, dialect)
    low = [a.lower() for a in args]
    for j, a in enumerate(low):
        if a[:1] in ('/', '-') and a.lstrip('/-') in ('id', 'pid'):
            pids = []
            for b in low[j + 1:]:
                if not PID_WORD.fullmatch(b):
                    break
                pids.append(b)
            return bool(pids)
    return False


def script_run(seg, dialect, names):
    """이 단이 실행하는 스크립트 가운데 `names`(이름 정규식)에 걸린 것의 이름 — 도는 낱말이거나, 스크립트를 받아 돌리는 명령의
    인자다. 읽기만 하는 판(READ_ONLY_ARGS)이거나 안 걸리면 None."""
    k = effective(seg, dialect)
    if k is None:
        return None
    j = k
    m = names.search(seg[k][0].lower())
    if not m and cmd_name(seg[k][0]) in PS_HOSTS + SH_HOSTS + RUNNERS + LAUNCHERS:
        # 도는 것은 셸 뒤의 첫 스크립트 꼴 낱말 하나다 — 그 뒤의 낱말은 그 스크립트의 인자다(설치기를 떼어 재는 검사가
        #   `-Installer …/install.ps1` 로 받는다)
        for j in range(k + 1, len(seg)):
            if SCRIPT_WORD.search(seg[j][0]) or seg[j - 1][0].lower() == '-file':      # `-File $s` 처럼 이름이 변수여도 그것이 돈다
                m = names.search(seg[j][0].lower())
                break
    if not m:
        return None
    name = m.group(1)
    args = [t.lower().split(':')[0] if t.startswith('-') else t.lower() for t, _ in seg[j + 1:]]
    if any(a in READ_ONLY_ARGS.get(name, ()) for a in args):
        return None
    return name


def state_script(seg, dialect):
    return script_run(seg, dialect, STATE_NAME)


def installer_run(seg, dialect):
    return script_run(seg, dialect, INSTALLER_NAME)


def truncates(seg, dialect):
    """앞만 읽고 끊는 자 — head · Select-Object -First."""
    name, args = head_of(seg, dialect)
    if name == 'head':
        return True
    return name in ('select-object', 'select') and any(p and 'first'.startswith(p) for p in params(args))


def state_truncated(pipe, dialect):
    for i, seg in enumerate(pipe):
        script = find(seg, dialect, state_script)
        if script and any(truncates(s, dialect) for s in pipe[i + 1:]):
            return script
    return None


def files_written(seg, dialect):
    """이 단이 셸 넘김(> · >>) · tee 로 쓰는 파일 경로들."""
    out, words = [], [t for t, _ in seg]
    for i, t in enumerate(words):
        m = REDIRECT.match(t)
        if m:
            target = m.group(1) or (words[i + 1] if i + 1 < len(words) else '')
            if target:
                out.append(target)
    k = effective(seg, dialect)
    if k is not None and cmd_name(seg[k][0]) == 'tee':
        out += [t for t in words[k + 1:] if not t.startswith('-')]
    return out


def ps_script_written(seg, dialect):
    """이 단이 셸 넘김 · tee 로 쓰는 파워셸 스크립트 경로들 — sh 문법에서만 본다."""
    return [t for t in files_written(seg, dialect) if PS_SCRIPT.search(t)] if dialect == SH else []


def collect(command, dialect, lane):
    """명령 글을 훑어 걸린 것을 모은다 — `(이름으로 끄는 꼴들, 상태 스크립트 비우기들, 파워셸 스크립트 쓰기들, 레인이 도는 설치기들)`."""
    raw = command.lower()
    kills, scripts, ps_writes, installers = [], [], [], []
    segs = []
    non_ascii = any(ord(c) > 127 for c in command)
    for pipe, d in walk(command, dialect):
        if non_ascii:
            for seg in pipe:
                ps_writes += [p for p in ps_script_written(seg, d) if p not in ps_writes]
        for i in range(len(pipe)):
            why = kill_by_name(pipe, i, d)
            if why and why not in kills:
                kills.append(why)
        script = state_truncated(pipe, d)
        if script and script not in scripts:
            scripts.append(script)
        if lane:
            installers += [n for n in (installer_run(s, d) for s in pipe) if n and n not in installers]
        segs += [(s, d) for s in pipe]
    if 'mainwindowtitle' in raw and (any(is_kill_verb(s, d) and not literal_pid_kill(s, d) for s, d in segs)
                                     or '.kill(' in raw or '.closemainwindow(' in raw):
        kills.append('창 제목(MainWindowTitle)으로 고른 것을 끈다')
    if '.kill(' in raw and (any(is_lister(s, d) for s, d in segs) or 'getprocessesbyname' in raw):
        kills.append('이름으로 고른 프로세스의 .Kill()')
    return kills, scripts, ps_writes, installers


def explain(kills, scripts, ps_writes, installers):
    """모은 것 → `(판단, 까닭)` — 판단은 'deny' · None. 말 조각은 모은 것만 읽는다."""
    why = []
    if installers:
        why.append(WHY_LANE % ' · '.join(installers))
    if scripts:
        why.append(WHY_STATE % ' · '.join(scripts))
    if ps_writes:
        why.append(WHY_PS_WRITE % ' · '.join(ps_writes))
    if kills:
        why.append(WHY_KILL % ' · '.join(kills))
    return ('deny', ' '.join(why)) if why else (None, '')


def judge(command, tool_name, lane=False):
    """(판단, 까닭) — 판단은 'deny' · None. lane — 부른 쪽이 레인이다(설치기를 읽기만 하는 판 밖에서 막는다)."""
    return explain(*collect(command, TOOL_DIALECT.get(tool_name, SH), lane))


def is_lane(hook_input, env):
    """부른 쪽이 레인인가 — 훅 입력의 서브에이전트 표지나 레인 러너가 실은 환경값."""
    return bool(hook_input.get(LANE_INPUT_KEY)) or bool((env.get(LANE_ENV) or '').strip())


# ── 덧말 ─────────────────────────────────────────────────────────────────────────────────────────────────
def code_read(seg, dialect):
    """이 단이 읽는 코드 파일들 — 읽는 명령의 파일 인자(넘김은 뺀다) 가운데 코드 파일. 읽는 명령이 아니면 빈 목록."""
    name, args = head_of(seg, dialect)
    if name not in CODE_READERS.get(dialect, ()):
        return []
    args = without_redirects(args)
    if name == 'sed' and any(a.startswith(('-i', '--in-place')) for a in args):
        return []
    if name in PATTERN_FIRST and not any(a.startswith(PATTERN_OPTS) for a in args):
        first = next((i for i, a in enumerate(args) if not a.startswith('-')), len(args))
        args = args[:first] + args[first + 1:]
    return [a for a in args if CODE_FILE.search(a)]


def segs_of(command, dialect, cwd):
    """명령의 단마다 (단, 문법, 그 단이 도는 폴더, 파이프의 첫 단인가) — 앞선 `cd` 를 따라간다."""
    for pipe, d in walk(command, dialect):
        for i, seg in enumerate(pipe):
            name, args = head_of(seg, d)
            place = next((a for a in without_redirects(args) if not a.startswith('-')), None) if name in CHANGE_DIR else None
            if place:
                cwd = os.path.join(cwd, local_path(place))
            yield seg, d, cwd, not i


def paths_of(command, dialect, cwd, pick):
    """명령의 단마다 `pick(단, 문법)` 이 고른 파일 글 → 온전한 경로들. 상대 경로를 풀고, 변수가 든 것은 뺀다."""
    for seg, d, at, _ in segs_of(command, dialect, cwd):
        for target in pick(seg, d):
            path = os.path.normpath(os.path.join(at, local_path(target)))
            if '$' not in path and GROUP not in path:
                yield path


def names_in(text):
    """찾는 말에 든 이름들."""
    return SEARCH_NAME.findall(REGEX_ESCAPE.sub(' ', text))


def names_sought(command, dialect, cwd):
    """글자로 찾는 명령마다 (찾는 이름, 그 폴더) — 앞 명령의 출력을 거르는 단은 뺀다. 찾는 말은 `-e` · `-Pattern` 의 값이고, 없으면 이름이 든 첫 맨 인자다."""
    for seg, d, at, first in segs_of(command, dialect, cwd):
        name, args = head_of(seg, d)
        if name == 'git' and 'grep' in args:
            name, args = 'grep', args[args.index('grep') + 1:]
        if not first or name not in SEARCHERS.get(d, ()):
            continue
        args = without_redirects(args)
        given = [b for a, b in zip(args, args[1:]) if a.lower() in PATTERN_VALUE]
        bare = (a for a in args if not a.startswith('-') and names_in(a))
        yield from ((w, at) for a in given or [next(bare, '')] for w in names_in(a))


def new_skill_file(command, dialect, cwd):
    """셸 넘김 · tee 가 스킬 폴더에 새로 세우는 글 · 스크립트의 경로 — 없으면 None."""
    return next((p for p in paths_of(command, dialect, cwd, files_written)
                 if SKILL_FILE.search(p.replace('\\', '/')) and not os.path.exists(p)), None)


def local_path(text):
    """셸이 적은 경로 → 이 해석기가 여는 경로 — 홈 표지(`~`)와 윈도의 Git Bash 드라이브 꼴을 푼다."""
    return os.path.expanduser(MSYS_DRIVE.sub(r'\1:', text) if os.name == 'nt' else text)


def claude_home():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')


def edit_of(hook_input, cwd):
    """코드를 고치는 부름이면 (고치는 글, 그 글이 적은 코드 파일 이름들, 이름을 풀 폴더들, 스크립트 글인가) — 아니면 None."""
    tool_input, tool = hook_input['tool_input'], hook_input.get('tool_name')
    if tool == 'Edit':
        return str(tool_input.get('new_string') or ''), [str(tool_input.get('file_path') or '')], [cwd], False
    command, dialect = str(tool_input.get('command') or ''), TOOL_DIALECT.get(tool, SH)
    if tool in ('Read', 'Grep') or not ('<<' in command or 'sed -i' in command):
        return None
    places = [cwd, *(at for _, _, at, _ in segs_of(command, dialect, cwd) if '$' not in at and GROUP not in at)]
    # 겹친 구분 글자를 줄인다 — 글자열 안의 `\\\\` 로 시작하는 이름을 그대로 열면 윈도가 망의 서버를 찾느라 몇 초를 멈춘다
    names = [re.sub(r'[\\/]+', '/', name) for name in CODE_NAME.findall(command)]
    return command, [local_path(name if os.name != 'nt' or MSYS_DRIVE.match(name) else name.lstrip('/')) for name in names], list(dict.fromkeys(places)), True


def near_notes(hook_input, who, given):
    """처음 읽는 코드 파일마다 · 처음 찾는 이름마다 · 처음 고치는 함수마다 (글, 그 표지, 감쌀 말) — 이웃이 없는 파일은 글이 빈다. 손이 없거나 그래프를 못
    읽으면(다시 짓는 중이다) 표지 없이 건너뛰어 다음에 다시 본다."""
    tool_input, tool = hook_input['tool_input'], hook_input.get('tool_name')
    cwd, paths, sought = str(hook_input.get('cwd') or os.getcwd()), [], []
    editing = edit_of(hook_input, cwd)
    if tool == 'Edit':
        pass
    elif tool == 'Read':
        paths = [str(tool_input.get('file_path') or '')]
    elif tool == 'Grep':
        sought = [(w, cwd) for w in names_in(str(tool_input.get('pattern') or ''))]
    else:
        command, dialect = str(tool_input.get('command') or ''), TOOL_DIALECT.get(tool, SH)
        paths, sought = paths_of(command, dialect, cwd, code_read), names_sought(command, dialect, cwd)
    try:
        with open(given, encoding='utf-8') as f:
            done = set(f.read().split())
    except OSError:
        done = set()
    marks = {'%s:near=%08x' % (who, zlib.crc32(os.path.normcase(p).encode('utf-8'))): p for p in paths if os.path.isfile(p)}
    names = {}
    for w, at in sought:
        names.setdefault(at, {})['%s:name=%08x' % (who, zlib.crc32(w.encode('utf-8')))] = w
    names = {at: {m: w for m, w in found.items() if m not in done} for at, found in names.items()}
    hand = os.path.join(claude_home(), NEAR_HAND)
    if not (set(marks) - done or any(names.values()) or editing) or not os.path.isfile(hand):
        return []
    spec = importlib.util.spec_from_file_location('graph_look', hand)
    graph_look = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(graph_look)
    out, graphs = [], {}
    fresh = {m: pathlib.Path(p) for m, p in marks.items() if m not in done}
    fresh = dict(list(fresh.items())[:NEAR_FILES])
    try:
        met = graph_look.met(list(fresh.values()), graphs)
    except (OSError, ValueError, KeyError):
        met = {}
    out += [(met[p], mark, NOTE_NEAR) for mark, p in fresh.items() if p in met]
    for at, found in names.items():
        try:
            said = graph_look.asked(list(found.values()), pathlib.Path(at).resolve(), graphs)
        except (OSError, ValueError, KeyError):
            continue
        out += [(said[w], mark, NOTE_NAMES) for mark, w in found.items() if w in said][:NEAR_NAMES]
    if editing:
        text, files, places, script = editing
        try:
            hit = graph_look.changing(text, files, [pathlib.Path(p) for p in places], graphs, script)
        except (OSError, ValueError, KeyError):
            hit = {}
        fresh = [(said, mark, key) for key, said in hit.items() if (mark := '%s:edit=%08x' % (who, zlib.crc32(key.encode('utf-8')))) not in done]
        out += [(said, mark, NOTE_EDIT) for said, mark, _ in fresh[:NEAR_NAMES]]
        if rest := [key for _, _, key in fresh[NEAR_NAMES:]]:
            out.append(('함께 고치는 다른 함수 %d — %s' % (len(rest), ' · '.join(rest[:REST_NAMES])), '', NOTE_EDIT))
    return out


def map_note(hook_input, where):
    """셸로 코드를 읽는 명령이면 코드 룰과 코드 지도의 덧말 — 아니면 ''. 룰은 이 PC 의 홈에 놓였을 때만 댄다."""
    command = hook_input['tool_input'].get('command')
    dialect = TOOL_DIALECT.get(hook_input.get('tool_name'), SH)
    if not isinstance(command, str) or not any(code_read(seg, d) for pipe, d in walk(command, dialect) for seg in pipe):
        return ''
    rule = os.path.join(claude_home(), CODE_RULE).replace('\\', '/')
    return NOTE_MAP % (where, NOTE_RULE % rule if os.path.isfile(rule) else '')


def skill_note(hook_input, where):
    """스킬 폴더에 새 글 · 스크립트가 서면 스킬 짓기의 덧말 — 아니면 ''. Write 가 새로 지었나는 껍데기가 도구의 답에서 보았다."""
    tool_input = hook_input['tool_input']
    if hook_input.get('tool_name') == 'Write':
        path = str(tool_input.get('file_path') or '')
        path = path if SKILL_FILE.search(path.replace('\\', '/')) else None
    else:
        path = new_skill_file(str(tool_input.get('command') or ''), TOOL_DIALECT.get(hook_input.get('tool_name'), SH),
                              str(hook_input.get('cwd') or os.getcwd()))
    return NOTE_SKILL % (where, os.path.basename(path)) if path else ''


NOTES = {'map': map_note, 'skill': skill_note}   # 대화마다 한 번인 덧말의 종류 → 손


def mark_given(path, marks):
    """낸 표지를 한 줄 파일의 끝에 잇는다 — 한도를 넘으면 오래된 앞쪽을 버린다."""
    with open(path, 'a', encoding='utf-8', newline='') as f:
        f.write(''.join(' ' + m for m in marks))
        size = f.tell()
    if size > GIVEN_LIMIT:
        with open(path, encoding='utf-8') as f:
            kept = f.read()[-GIVEN_LIMIT // 2:].partition(' ')[2]
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(' ' + kept)


def give_notes(hook_input, kinds, who, given):
    """물은 종류 가운데 걸린 덧말을 한 글로 잇고 그 표지를 적는다 — 걸린 것이 없으면 ''. 표지를 못 적어도 '' 다: 한 번을 못 지키고,
    덧말의 실패가 막는 문의 실패로 읽히면 안 된다."""
    where = '레인' if is_lane(hook_input, os.environ) else '대화'
    notes = [(NOTES[k](hook_input, where), '%s:%s' % (who, k)) for k in kinds if k in NOTES]
    notes = [(text, mark) for text, mark in notes if text]
    near = near_notes(hook_input, who, given) if 'near' in kinds else []
    if notes or near:
        try:
            mark_given(given, [mark for _, mark in notes] + [mark for _, mark, _ in near if mark])
        except OSError:
            return ''
    hand = os.path.join(claude_home(), NEAR_HAND).replace('\\', '/').replace('graph_look.py', 'graph.sh')
    pictures = [note % ('\n\n'.join(texts), hand) for note in (NOTE_EDIT, NOTE_NEAR, NOTE_NAMES)
                if (texts := [text for text, _, kind in near if text and kind is note])]
    return '\n\n'.join(t for t in (' '.join(text for text, _ in notes), *pictures) if t)


def answer(event, **fields):
    sys.stdout.write(json.dumps({'hookSpecificOutput': dict(hookEventName=event, **fields)}, ensure_ascii=False))


def main():
    kinds, who, given = (sys.argv[1:] + [''] * 3)[:3]
    hook_input = json.load(sys.stdin)
    hook_input['tool_input'] = hook_input.get('tool_input') or {}
    command = hook_input['tool_input'].get('command')
    if isinstance(command, str):
        decision, why = judge(command, hook_input.get('tool_name') or '', is_lane(hook_input, os.environ))
        if decision:
            answer('PreToolUse', permissionDecision=decision, permissionDecisionReason=why)
            return 0
    text = give_notes(hook_input, kinds.split(','), who, given) if kinds else ''
    if text:
        answer(hook_input['hook_event_name'], additionalContext=text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
