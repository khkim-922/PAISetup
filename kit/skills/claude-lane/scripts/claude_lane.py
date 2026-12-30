"""셸로 검사를 돌리고 커밋까지 하는 Claude 레인을 제 작업 트리에서 띄우고 보고 · 비용 · 커밋 수를 거둔다 — 구독 · API 크레딧 · 로컬 서버 가운데 무엇으로 치르나, 지출 상한과 시간 한도, push 막음, 로컬 레인에 여는 도구와 미리 허락하는
명령, 끝난 레인을 대화째나 새 대화로 잇기가 여기서 정해진다.

    python claude_lane.py --name <이름> --prompt-file <봉투> --out <보고 파일> --cwd <저장소>
                          [--base <가지>] [--billing subscription|api|local] [--server <판>] [--key-env <환경변수 이름>] [--max-budget-usd <USD>]
                          [--model <이름>] [--effort <깊이>] [--timeout <초>]
    python claude_lane.py --resume <이름> --prompt-file <이어 줄 말> --out <보고 파일> --cwd <저장소> [...]
    python claude_lane.py --handoff <이름> --prompt-file <덧말> --out <보고 파일> --cwd <저장소> [...]

내는 것 — 띄우자마자 표준 출력에 시작 줄(트리 · 가지 · 피어 세션 이름) 하나, 끝나면 `--out` 에 보고(레인의 마지막 말)와 끝 줄
`[claude-lane] …`, 곁에 `<out>.result.json`(칸 전부) · `<out>.jsonl`(날 출력)을 쓰고 같은 끝 줄을 표준 출력에도 찍는다. 레인의 기록
(이어 묻기 값 · 결제 · 출발점)은 그 워크트리의 git 자리 `claude-lane/lane.json` 에 남아 트리를 걷으면 함께 걷힌다.
인자 · 끝 줄의 칸 · 종료 코드는 `--help` 가 든다. 왜 이렇게 띄우나와 잰 것은 `references/DESIGN.md` 가 든다.
"""
import contextlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

EXIT = {'ok': 0, 'failed': 1, 'billing': 1, 'budget': 2, 'handoff': 2, 'quota': 2, 'empty': 2, 'timeout': 3, 'usage': 4}
FOOTER = '[claude-lane]'
# 갈래 낱말의 뜻 — `--help` 의 종료 코드 표가 `EXIT` 의 이름마다 단다. 갈래 낱말은 끝 줄의 첫 낱말이기도 하다
STATUS_WORDS = {'ok': '레인이 끝까지 돌고 보고를 냈다', 'failed': '실패했다(러너가 멈춘 것 포함)',
                'billing': '고른 결제와 다른 인증으로 돌았다(api 를 골랐는데 키가 안 셌다)',
                'budget': '지출 상한(--max-budget-usd)에 닿아 멈췄다 — 이어 묻기로 잇는다',
                'handoff': '문맥 창이 차기 전에 인계를 내고 멈췄다(local) — 보고가 인계다. --handoff 로 새 대화를 잇는다',
                'quota': '한도 · 과부하',
                'empty': '빈 보고', 'timeout': '시간 초과 — 레인을 끊었다',
                'usage': '부르는 법이 틀렸다(인자 · 저장소 · 트리 · 키 환경변수 · 프롬프트 파일의 인코딩) 또는 Claude CLI 가 없다'}
LANE_NAME_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,47}')   # 트리 폴더 · 가지 · 피어 세션 이름에 같이 들어 빈칸 · `/` 를 안 받는다
TREE_PREFIX = 'lane-'                  # 트리 폴더 · 피어 세션 이름 머리 — 트리는 바탕의 `HARNESS_TREES` 자리에 선다
BRANCH_PREFIX = 'lane/'                # 레인 가지 머리
DEFAULT_BASE = 'main'                  # 트리가 뜨는 판 — 로컬 가지 이름(원격을 안 당긴다)
# 홈 막이 — 이 커밋부터 설정 저장소의 SessionStart 훅이 작업 트리에서 뜬 세션의 홈 동기화를 막는다. 트리는 제 판의 훅을 돌리므로 이 커밋을
#   안 든 판의 트리는 이 PC 의 홈(규범 · 스킬 · 훅 · settings.json)을 그 판으로 덮는다. 이 커밋이 없는 저장소는 재지 않는다
HOME_GUARD_COMMIT = '380896549a97d10806bd837ea78246de197e3f5d'
RECORD_DIR = 'claude-lane'             # 트리의 git 자리 안 기록 폴더 — 트리를 걷으면 git 이 함께 걷는다
RECORD_FILE = 'lane.json'
BILLINGS = ('subscription', 'api', 'local')
# local 결제에서 Claude CLI 가 별칭(배경 일 · 서브에이전트)으로 고르는 모델 — 서버는 모델 하나만 띄워 다른 이름을 못 받으니 다 그 이름으로
LOCAL_ALIAS_ENV = ('ANTHROPIC_DEFAULT_HAIKU_MODEL', 'ANTHROPIC_DEFAULT_SONNET_MODEL', 'ANTHROPIC_DEFAULT_OPUS_MODEL',
                   'CLAUDE_CODE_SUBAGENT_MODEL')
AUTH_TOKEN_VAR = 'ANTHROPIC_AUTH_TOKEN'
# ⚠ CLI 는 모르는 모델 이름의 문맥을 1M 으로 어림해, 서버의 문맥보다 큰 요청을 보낼 때까지 압축하지 않는다 — 이 값이 그 어림을 바꾼다.
#   모델 이름이 `claude-` 로 시작하거나 `[1m]` 을 품으면 이 값만으로는 안 먹는다
LOCAL_WINDOW_ENV = 'CLAUDE_CODE_MAX_CONTEXT_TOKENS'
# ⚠ 도구 찾기(ToolSearch)는 미뤄 둔 도구를 Anthropic 만 아는 내용 조각(`tool_reference`)으로 불러온다 — 로컬 서버의 템플릿이 그 조각에
#   오류(500)를 내고 CLI 는 거절(400)이 아니라 재시도로 읽어 레인이 멈춘다. 꺼 두면 실린 도구를 처음부터 다 싣는다(`LOCAL_TOOLS`)
LOCAL_TOOL_SEARCH_ENV = 'ENABLE_TOOL_SEARCH'
# 자동 압축을 끈다 — 로컬 모델은 긴 대화를 요약하는 데 몇 분씩 생각하다 출력 상한에 닿아 빈 요약을 낸다. 대신 인계 훅(`HANDOFF_HOOK`)이
#   창 끝 앞에서 레인을 인계로 끊고, 부른 쪽이 `--handoff` 로 새 대화를 띄운다
LOCAL_COMPACT_OFF_ENV = 'DISABLE_AUTO_COMPACT'
HANDOFF_HOOK = Path(__file__).with_name('lane_handoff.py')
BENCH = Path(__file__).with_name('local_bench.py')   # 서버 판 재기 — `--help` 가 가리킨다
# local 레인의 웹 손 — 내장 웹 검색은 Anthropic 서버의 도구라 local 레인에 안 서고 MCP 도 안 붙인다. 셸로 부르는 이 손이 검색 · 본문
#   읽기를 들고, 프롬프트 끝의 약속(`LOCAL_LANE_RULE`)이 부르는 꼴을 알리며, 허락 규칙(`local_allowed`)이 그 꼴을 미리 연다
WEB_SEARCH = f'python -X utf8 "{Path(__file__).with_name("web_search.py").resolve().as_posix()}"'
# local 레인의 프롬프트 끝에 붙이는 약속 — local 레인은 제 트리에서 커밋해 커밋 게이트를 스스로 지난다. 게이트에 막힌 레인이 까닭을
#   캐러 게이트 · 훅 파일을 읽으며 창을 다 쓰는 길은 인계 훅이 막고(`lane_handoff.gate_file`), 기계로 고칠 린트를 판단거리로 들고 멈추는
#   길은 이 글이 고치는 명령으로 돌린다. 같은 빨강이 되풀이되면 커밋 없이 보고한다 — 고친 파일은 커밋 없이도 이어진다(인계로 잇는 판은
#   커밋 안 한 파일 목록 `tree_facts` 를 받고, 거두기는 그 파일을 바이트 그대로 옮긴다)
LOCAL_LANE_RULE = (
    '## This lane runs on the local model\n\n'
    "Run the touched skills' checks once your edits are done, then commit them in this tree with hooks on — the commit gate "
    'measures them. When the gate is red, fix from the verdict lines it prints; the gate and hook files themselves are closed '
    "to this lane. Fix lint with the linter's own fix command. If the same red comes back twice with no progress, stop "
    'committing: leave the edits in the working tree and put the verdict lines in your report — the parent commits them in '
    'its own checkout. End with a report that lists the files you changed and your commits. This '
    'lane has no context compaction: when the window fills, a hook stops reading tools and shell commands, and whoever '
    'continues (the next lane or the parent) starts from the files in this tree.\n\n'
    'Web: there is no built-in web tool here. To search, run `' + WEB_SEARCH + ' search "<query>"`; to read a page whose '
    'address you have, run `' + WEB_SEARCH + ' extract <url>`. Cite the addresses you lean on in your report. If it says the '
    'key is missing or the call fails twice, put what to look up (query or address, and the claim to check) in your report '
    'for the parent.\n')
# local 레인에 싣는 기본 도구 — 도구 찾기를 꺼 실린 도구는 설명이 다 창에 들어가고, 다른 도구 · MCP 를 다 실으면 대화를 시작하기도
#   전에 창이 크게 빈다. 그래서 파일 읽고 쓰기 · 셸 · 스킬만 싣고 MCP 는 안 붙인다(`--strict-mcp-config`). PowerShell 은 셸이 부를 수 있고,
#   서브에이전트(Agent)는 서버가 요청을 하나씩만 받아 레인 안에서 띄울 자리가 없다
LOCAL_TOOLS = ('read', 'edit', 'shell', 'skill')  # 로컬 레인에 여는 도구의 갈래 — 이름은 `launch_options.CLAUDE_TOOLS`
# local 레인에 미리 허락하는 셸 명령 — 자동 모드는 허락 규칙에 걸리지 않는 셸 명령마다 안전 분류기를 부르는데, local 레인의 분류기는
#   같은 로컬 서버로 대화의 상당 몫을 새로 셈해 부름마다 몇십 초가 든다. 뒤에 무엇이 붙어도 읽기만 하는 명령과 트리 안에만 남는 git 만 앞머리로 연다 —
#   지우기 · 옮기기 · 스크립트 실행 · `find`(`-delete` · `-exec`) · `xargs` · `awk` · `git remote`(설정을 바꾸는 하위 명령이 같은 앞머리) 는
#   분류기에 둔다. ⚠ 읽는 명령도 인자로 아무 데나 쓰거나 다른 프로그램을 띄우는 것은 앞머리로 열지 않는다 — `git diff` · `log` · `show` ·
#   `blame` 의 `--output=<파일>`, `git branch -D`(가지는 작업 트리가 다 함께 쓴다), `sort -o`, `uniq <입력> <출력>`, `sed` 의 `w` · `-i`,
#   `rg --pre`. 흔한 꼴만 글자 그대로 열고(`LOCAL_SAFE_FORMS`), git 보기에는 `--` 뒤의 경로를 더 받는다(`LOCAL_GIT_VIEWS` — `--` 뒤는
#   깃발로 안 읽힌다). 그 밖의 꼴은 CLI 가 스스로 읽기로 가르거나 분류기를 거친다. `git -C <자리>` 도 앞머리로 안 연다 — 레인은 제 트리에서
#   돌고, 그 꼴은 본 사본에 커밋하는 길이다. 커밋(`add` · `commit`)은 레인 가지에만 남아 연다. push 막음(`lane_options`)은 그대로 이긴다. 작업 트리 안으로의 `cd` 와 출력 돌리기는 CLI 가 스스로 허락한다
LOCAL_SAFE_SHELL = ('ls', 'pwd', 'cat', 'head', 'tail', 'wc', 'grep', 'cut', 'diff', 'echo')  # 로컬 레인에 미리 허락하는 셸 명령
LOCAL_SAFE_GIT = ('status', 'ls-files', 'rev-parse', 'check-ignore', 'add', 'commit')  # 로컬 레인에 미리 허락하는 git 명령
LOCAL_SAFE_FORMS = ('sort', 'sort -u', 'sort -n', 'sort -r', 'sort -rn', 'sort -nr', 'uniq', 'uniq -c', 'uniq -d',
                    'git branch', 'git branch -a', 'git branch -r', 'git branch -v', 'git branch -vv', 'git branch --list',
                    'git branch --show-current')
LOCAL_GIT_VIEWS = ('git diff', 'git diff HEAD', 'git diff --stat', 'git diff --stat HEAD', 'git diff --name-only', 'git diff --name-status',
                   'git diff --cached', 'git diff --staged', 'git diff --cached --stat', 'git diff --cached --name-only',
                   'git log', 'git log -1', 'git log --stat -1', 'git log --oneline', 'git log --oneline -1', 'git log --oneline -3',
                   'git log --oneline -5', 'git log --oneline -10', 'git log --oneline -20', 'git show', 'git show HEAD', 'git show --stat',
                   'git show --stat HEAD', 'git show --name-only HEAD')
# gh 는 읽기 하위 명령만 — gh 는 사용자의 GitHub 로그인으로 돌아 쓰기 하위 명령(코멘트 · 닫기 · 병합 · 지우기)이 사용자 이름으로 바깥 상태를
#   바꾸고, 트리 밖 상태는 부모가 바꾼다. `gh api` 는 `-f` 하나로 쓰기가 되어 분류기에 둔다
LOCAL_SAFE_GH = ('issue view', 'issue list', 'pr view', 'pr list', 'pr diff', 'pr checks', 'repo view', 'run view', 'run list',
                 'release view', 'release list')
# local 레인의 출력 몫(토큰) — CLI 는 창에서 이 몫을 떼어 두고 프롬프트가 나머지를 넘으면 안 보낸다. 정해 두어야 인계 훅이 같은 천장을 센다.
#   한 응답이 긴 생각과 큰 글을 함께 내면 이 몫에 닿아 잘리고 그 응답의 도구 부름을 잃으니 잰 최대보다 넉넉히 두고(`DESIGN.md` 「잰 것」),
#   작은 창에서는 창의 4분의 1 로 줄인다(`LOCAL_OUTPUT_SHARE`)
LOCAL_OUTPUT_TOKENS = 48000  # 로컬 레인이 한 응답에 낼 수 있는 몫(토큰)
LOCAL_OUTPUT_SHARE = 4  # 작은 창에서 그 몫을 창의 몇 분의 1 로 줄이나
# 추론 깊이 — Claude CLI `--effort` 가 받는 낱말 그대로(`claude --help`). 안 주면 안 넘겨 CLI 가 사용자 설정을 따른다
EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
KEY_VAR = 'ANTHROPIC_API_KEY'          # Claude CLI 가 API 키로 읽는 이름 — api 결제는 이 이름에만, 레인 프로세스에만 싣는다
KEY_ENV_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# api 결제의 키가 든 환경변수 — `--key-env` 를 안 주면 이 이름이다. 설정 저장소 `secrets.env` 의 Claude API 크레딧 키 줄이 진본이고,
#   설치가 그 줄을 사용자 환경변수로 심는다. 이름을 바꾸면 그 줄과 함께 바꾼다
DEFAULT_KEY_ENV = 'CLAUDE_CREDIT_API_KEY'  # API 결제의 키를 읽는 환경변수 이름
# 요청이 Anthropic 으로 바로 가는 주소의 호스트 끝 — 이 길(또는 주소가 없을 때)에 선 `KEY_VAR` 는 Console 키다. 게이트웨이 자리의
#   `KEY_VAR` 는 그 게이트웨이의 키라 구독 결제에서도 둔다
DIRECT_HOST_SUFFIX = 'anthropic.com'
# 시간 한도 — 레인을 띄운 때부터 센다. 그 앞에 로컬 서버를 기다리는 몫(`common.LOCAL_START_SEC` 300 초)을 더해도 Claude 부모의 배경 셸 한도
# (2 시간)보다 짧게 둬, 셸이 끊기 전에 러너가 레인을 끊고 끝 줄을 남긴다
LANE_TIMEOUT_SEC = 6800  # 레인 한 판의 기본 시간 한도(초)
BUDGET_RE = re.compile(r'[0-9]+(\.[0-9]+)?')
BUDGET_SUBTYPE = 'error_max_budget_usd'   # 상한에 닿은 결과의 subtype
GIT_TIMEOUT_SEC = 60  # 트리를 세우고 살피는 git 한 번의 시한(초)
# 곁 파일 — 답 파일 이름 뒤에 붙는다(stderr 는 바탕의 `ERR_EXT`)
RAW_SUFFIX, RESULT_SUFFIX = '.jsonl', '.result.json'


# 러너 넷이 함께 쓰는 바탕은 곁에 깔린 스킬 agent-envelope 의 `runner_common.py` 가 들고, 싣는 이름은 그 스킬의 `handout.py` 에
# 적힌다.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
import runner_common as common
from launch_options import ALL, CLAUDE_TOOLS, MCP, NONE, Conditions, git_rules, only, options
from runner_common import Refused
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lane_handoff import BYTES_PER_TOKEN, EVENT as HOOK_EVENT, OUTPUT_ENV, big_read_at, ceiling, save_at  # noqa: E402

# 끝 줄의 칸 — (이름, 뜻). 끝 줄을 짓는 `footer_line` 과 `--help` 가 같이 읽고, 차례가 끝 줄의 차례다
FOOTER_FIELDS = (
    common.shared_field('rc', '레인 프로세스의 '),
    common.shared_field('elapsed'),
    ('billing', '고른 결제 — subscription · api · local'),
    ('auth', '레인이 실제로 쓴 인증(날 출력 첫 줄의 apiKeySource) — api 면 ANTHROPIC_API_KEY 여야 한다. 못 읽으면 `-`'),
    ('cost', '`cost=$<USD>` — 레인이 센 비용(구독이면 한도로 치른 몫의 어림값)'),
    ('model', '레인이 쓴 모델'),
    ('turns', '레인의 턴 수'),
    ('denied', '거절된 도구 호출 `<이름>:<수>`(쉼표로 여럿), 없으면 `-` — 자동 모드 분류기와 push 막음이 한 일이다'),
    ('commits', '`commits=<N>` 출발점 뒤 레인 가지의 커밋 수 · `dirty=<N>` 커밋 안 한 경로 수'),
    ('card', f'local 결제만 — 레인이 끝난 때 서버 카드의 `card=shared <GB>GB`(시스템 RAM 으로 넘긴 몫). '
             f'{common.CARD_SPILL_BYTES / common.GB:g} GB 를 넘으면 `(넘침)` 이 붙는다 — 생성이 느려진다. 못 읽으면 `-`'),
    ('update', 'local 결제만 · 알릴 것이 있을 때만 — 서버 판이 상류보다 뒤졌다: `llama.cpp b<최신>(+<빌드 수>)` · `weights changed`'
               '(-hf 가중치 파일이 상류 main 에서 바뀌었다) · `?`(못 쟀다 — 갱신 없음이 아니다)를 `, ` 로 잇는다. 무엇을 하나는 시작 줄 뒤의 갱신 줄'),
    ('resume', '`resume=<이름>` — 이어 묻기는 `--resume <이름>` 으로. 대화 id 가 안 남았으면 `-`'),
    common.shared_field('log'),
    ('tree', '레인의 워크트리 — 거두기는 agent-envelope 의 harvest_worktree.py 로'),
    ('result', f'칸 전부를 든 `<out>{RESULT_SUFFIX}` · 날 출력 `<out>{RAW_SUFFIX}`'),
)
# api 결제에서 레인 환경에서 걷는 것 — 다른 인증 값이 키를 앞지르거나, 게이트웨이 주소가 키를 그 게이트웨이로 보내지 않게
API_DROP_ENV = (AUTH_TOKEN_VAR, common.BASE_URL_ENV)
# 레인을 띄우는 깃발 — 자동 모드(분류기가 가른다 — `.claude/` 아래 편집도 선다), 묻는 창은 아무도 안 받아 묻는 대신 거절된다
CLAUDE_ARGS = [*common.CLAUDE_STREAM_ARGS, '--permission-mode', 'auto', '--permission-prompts', 'none']


def git(args, cwd):
    """git 한 번 → (종료 코드, 표준 출력, 표준 오류). 못 띄우면 (None, '', 까닭). 훅이 물려준 저장소 변수는 걷고 띄운다 — `cwd` 의
    저장소만 본다."""
    try:
        p = subprocess.run(['git', *args], cwd=cwd, env=common.git_env(), capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=GIT_TIMEOUT_SEC, creationflags=common.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        return None, '', str(e)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def main_checkout(cwd):
    """`cwd` 가 든 저장소의 본 사본 뿌리 — 트리 안에서 불러도 본 사본이다(공통 git 자리의 부모). 못 찾으면 Refused."""
    rc, out, err = git(['rev-parse', '--path-format=absolute', '--git-common-dir'], cwd)
    common_dir = Path(out) if rc == 0 and out else None
    if common_dir is None or common_dir.name != '.git':
        raise Refused(f'--cwd 가 본 사본이 있는 git 저장소가 아니다 — {cwd} {err}'.rstrip())
    return common_dir.parent


def tree_of(main, name):
    return main.joinpath(*common.HARNESS_TREES, TREE_PREFIX + name)


def make_tree(main, name, base):
    """본 사본의 `base` 에서 레인 트리와 가지를 세운다 → (트리, 출발 커밋). 트리 · 가지가 이미 있거나 git 이 지면 Refused."""
    tree = tree_of(main, name)
    if tree.exists():
        raise Refused(f'트리가 이미 있다 — {tree}. 끝난 레인을 이으면 --resume {name}, 새 레인이면 다른 --name')
    rc, sha, err = git(['rev-parse', '--verify', '--quiet', f'{base}^{{commit}}'], main)
    if rc != 0 or not sha:
        raise Refused(f'--base {base} 를 본 사본에서 못 찾는다 {err}'.rstrip())
    if git(['cat-file', '-e', f'{HOME_GUARD_COMMIT}^{{commit}}'], main)[0] == 0 \
            and git(['merge-base', '--is-ancestor', HOME_GUARD_COMMIT, sha], main)[0] != 0:
        raise Refused(f'--base {base} 는 홈 막이({HOME_GUARD_COMMIT[:8]}) 앞의 판이다 — 그 트리의 시작 훅이 이 PC 의 홈을 그 판으로 '
                      f'덮는다. 막이를 든 판(main 따위)에서 띄운다')
    rc, _, err = git(['worktree', 'add', '-q', str(tree), '-b', BRANCH_PREFIX + name, sha], main)
    if rc != 0:
        raise Refused(f'트리를 못 세웠다 — {err}')
    return tree, sha


def record_path(tree):
    """레인 기록 파일 자리 — 트리의 git 자리 안. 트리가 git 트리가 아니면 Refused."""
    rc, out, err = git(['rev-parse', '--path-format=absolute', '--git-dir'], tree)
    if rc != 0 or not out:
        raise Refused(f'레인 트리를 git 이 못 읽는다 — {tree} {err}'.rstrip())
    return Path(out) / RECORD_DIR / RECORD_FILE


def read_record(tree):
    path = record_path(tree)
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Refused(f'레인 기록을 못 읽는다 — {path} ({e}). 이 러너로 띄운 트리가 아니다') from e


def save_record(tree, record):
    path = record_path(tree)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding='utf-8')


def tree_state(tree, base_sha):
    """(출발점 뒤 커밋 수, 커밋 안 한 경로 수) — 못 세면 '-'."""
    rc, n, _ = git(['rev-list', '--count', f'{base_sha}..HEAD'], tree)
    commits = n if rc == 0 else '-'
    rc, out, _ = git(['status', '--porcelain'], tree)
    dirty = len(out.splitlines()) if rc == 0 else '-'
    return commits, dirty


def child_env(billing, key_env, env=None, model=None, window=None):
    """레인 프로세스에 줄 환경 — 부른 세션의 표지를 걷고, api 결제면 `key_env` 의 값을 `KEY_VAR` 로 싣고 다른 인증 값 · 게이트웨이
    주소를 걷는다. 구독은 Claude CLI 가 제 설정으로 붙는 길이라 게이트웨이 값(사내)은 두고, Anthropic 으로 바로 가는 자리에 선
    Console 키만 걷는다 — 키로 띄운 레인이 다시 띄우는 구독 레인이 그 키를 물려받아 크레딧을 쓰지 않게. local 결제는 요청을 로컬
    추론 서버로 보내고 키를 걷어, 레인이 Anthropic 에 닿을 길이 없다 — 별칭 모델도 다 `model` 로 두고, 서버의 문맥 크기(`window`)를
    CLI 에 알리고, 출력 몫을 정하고(인계 훅이 같은 천장을 센다), 도구 찾기와 자동 압축을 끈다. 키 값이 비었으면 Refused —
    값은 어디에도 안 찍는다."""
    env = dict(os.environ if env is None else env)
    out = common.claude_env(env)
    if billing == 'local':
        out.pop(KEY_VAR, None)
        out[common.BASE_URL_ENV] = common.LOCAL_URL
        out[AUTH_TOKEN_VAR] = common.LOCAL_TOKEN
        out.update({k: model for k in LOCAL_ALIAS_ENV})
        out[LOCAL_TOOL_SEARCH_ENV] = 'false'
        out[LOCAL_COMPACT_OFF_ENV] = '1'
        if window:
            out[LOCAL_WINDOW_ENV] = str(window)
            out[OUTPUT_ENV] = str(min(LOCAL_OUTPUT_TOKENS, window // LOCAL_OUTPUT_SHARE))
        return out
    if billing != 'api':
        if direct_to_anthropic(env):
            out.pop(KEY_VAR, None)
        return out
    key = env.get(key_env or '') or ''
    if not key.strip():
        raise Refused(f'환경변수 {key_env} 에 키가 없다 — api 결제는 그 이름의 환경변수에 든 키를 레인에만 싣는다. '
                      f'기본 이름({DEFAULT_KEY_ENV})의 키는 설정 저장소 secrets.env 를 설치가 심는다 — 심은 뒤 새 셸에서 띄운다')
    for k in API_DROP_ENV:
        out.pop(k, None)
    out[KEY_VAR] = key.strip()
    return out


def direct_to_anthropic(env):
    """요청이 Anthropic 으로 바로 가나 — 주소가 없거나 그 호스트가 `DIRECT_HOST_SUFFIX` 로 끝나면 참."""
    url = (env.get(common.BASE_URL_ENV) or '').strip()
    if not url:
        return True
    try:
        host = urlsplit(url).hostname or ''
    except ValueError:
        return False
    return host == DIRECT_HOST_SUFFIX or host.endswith('.' + DIRECT_HOST_SUFFIX)


def handoff_settings():
    """local 레인에만 얹는 설정 — 도구를 부르기 전마다 인계 훅을 띄운다. 훅은 러너와 같은 파이썬으로 뜬다.
    경로는 `/` 로 적는다 — 훅 명령은 셸이 읽어 `\\` 가 이스케이프로 먹힌다."""
    command = f'"{Path(sys.executable).as_posix()}" -X utf8 "{HANDOFF_HOOK.resolve().as_posix()}"'
    return {'hooks': {HOOK_EVENT: [{'hooks': [{'type': 'command', 'command': command}]}]}}


def local_argv():
    """local 레인에만 붙일 인자 — 미리 허락하는 셸 명령(`local_allowed`)."""
    return ['--allowedTools', *local_allowed()]


def lane_options(local, skills=ALL, tools=None):
    """레인에 거는 조건 — push 를 막는다(트리 밖으로 나가는 상태는 부모가 바꾼다). local 레인은 기본 도구(`LOCAL_TOOLS`)만 싣고 MCP 를 안 붙인다.
    `tools` 는 부르는 쪽이 고른 도구의 갈래(`tools_asked` 의 넣는 것 · 빼는 것)이고, 없으면 그 결제가 여느 때 싣는 대로다.
    `skills` 는 실을 스킬이고, 기록에서 되읽은 목록 꼴도 받는다. 메모리 목차는 늘 뺀다 — 부모가 보고 있어 드는 것만 봉투로 준다."""
    if not isinstance(skills, str):
        skills = only(*skills[1])
    add, drop = tools or ((), ())
    shown = add or ([g for g in LOCAL_TOOLS if g not in drop] if local else None)
    return options('claude', Conditions(banned=('push',), tools=None if shown is None else tuple(g for g in shown if g != MCP),
                                        hidden=() if shown is not None else tuple(g for g in drop if g != MCP),
                                        mcp=MCP in add if add else not local and MCP not in drop, skills=skills,
                                        memory=False))


def local_allowed():
    """local 레인의 허락 규칙 — 앞머리로 여는 `LOCAL_SAFE_SHELL` · `LOCAL_SAFE_GIT` · `LOCAL_SAFE_GH` · 웹 손(`WEB_SEARCH`)과, 글자 그대로만
    여는 `LOCAL_SAFE_FORMS` · `LOCAL_GIT_VIEWS`(뒤에 `-- <경로>` 가 붙은 꼴까지)."""
    out = [f'Bash({c}:*)' for c in (*LOCAL_SAFE_SHELL, *(f'git {g}' for g in LOCAL_SAFE_GIT))]
    out += [f'Bash({c})' for c in (*LOCAL_SAFE_FORMS, *LOCAL_GIT_VIEWS)] + [f'Bash({c} -- *)' for c in LOCAL_GIT_VIEWS]
    return out + [f'Bash(gh {g}:*)' for g in LOCAL_SAFE_GH] + [f'Bash({WEB_SEARCH}:*)']


def lane_argv(name, model, effort, budget, session, local=False, skills=ALL, tools=None):
    """머리 뒤에 붙일 인자 — 프롬프트는 안 싣는다(표준 입력). 피어 세션 이름은 트리 폴더 이름과 같다. 빈 값은 그 깃발을 안 싣는다.
    `local` 이면 로컬 레인의 인자(`local_argv`)를 더한다."""
    opts = lane_options(local, skills, tools)
    settings = opts.settings | (handoff_settings() if local else {})
    out = [*CLAUDE_ARGS, *opts.args, *(['--settings', json.dumps(settings)] if settings else []), '--name', TREE_PREFIX + name, *(local_argv() if local else ())]
    if model:
        out += ['--model', model]
    if effort:
        out += ['--effort', effort]
    if budget:
        out += ['--max-budget-usd', budget]
    if session:
        out += ['--resume', session]
    return out


def judge(result, rc, err_text, billing, name):
    """(갈래, 까닭). `result` 는 바탕 `claude_result` 의 것이다. 결제 약속(api 면 키가 셌다)과 지출 상한을 먼저 보고, 실패 · 한도는
    바탕이 가른다. 인계면 까닭이 레인 이름 `name` 으로 잇는 명령을 든다 — 답 파일에서 인계 바로 뒤에 서는 다음 걸음이다."""
    if billing == 'api' and result['auth'] != '-' and result['auth'] != KEY_VAR:
        return 'billing', f'api 결제를 골랐는데 레인이 {result["auth"]} 로 붙었다 — 키가 안 셌다'
    if result['subtype'] == BUDGET_SUBTYPE:
        return 'budget', '지출 상한에 닿았다'
    status, reason = common.claude_failure(result, rc, err_text)
    if status:
        return status, reason
    if is_handoff(result['text']):
        return 'handoff', (f'레인이 문맥 창이 차기 전에 인계를 냈다 — 위 인계에 남은 일이 있으면 같은 트리에서 새 대화로 잇는다: '
                           f'--handoff {name} --prompt-file <덧말> --out <새 보고 파일> --cwd <저장소>. 사실상 끝났으면 잇지 않고 거둔다. '
                           '대화째 잇는 --resume 은 찬 창을 물려받아 여기 안 쓴다')
    return ('ok', '') if result['text'].strip() else ('empty', '')


def is_handoff(text):
    """보고가 인계인가 — 첫 글줄의 첫 낱말이 표지다. 모델이 표지를 꾸미거나(마크다운 · 백틱) 같은 줄에 말을 이어 써도 인계로 읽는다 —
    인계를 ok 로 읽으면 부른 쪽이 덜 끝난 일을 끝난 것으로 받는다."""
    first = next((line for line in text.splitlines() if line.strip()), '')
    words = re.split(r'[\s:—\-]+', first.strip().strip('`*#> ').strip(), maxsplit=1)
    return words[0].strip('`*') == common.HANDOFF_MARK


def lane_name(a):
    """부른 꼴에서 레인 이름을 낸다 — `--name`(새 레인) · `--resume`(끝난 레인을 대화째 잇기) · `--handoff`(인계로 멈춘 레인을 새
    대화로 잇기) 가운데 하나여야 하고 이름 꼴이 맞아야 한다. 아니면 Refused."""
    given = [n for n in (a.name, a.resume, a.handoff) if n]
    if len(given) != 1:
        raise Refused('--name(새 레인) · --resume(끝난 레인을 대화째 잇기) · --handoff(인계로 새 대화 잇기) 가운데 하나만 준다')
    name = given[0]
    if not LANE_NAME_RE.fullmatch(name):
        raise Refused(f'레인 이름 {name!r} — 영숫자로 열고 영숫자 · . · _ · - 만(48 자까지)')
    return name


def tree_facts(tree, base_sha):
    """인계로 잇는 판에 실을 트리의 사실 — 출발점 뒤의 커밋 · 그 커밋들이 고친 파일 · 커밋 안 한 파일. git 이 못 답한 칸은 뺀다."""
    asks = (('출발점 뒤의 커밋', ['log', '--oneline', f'{base_sha}..HEAD']),
            ('그 커밋들이 고친 파일', ['diff', '--stat', f'{base_sha}..HEAD']),
            ('커밋 안 한 파일', ['status', '--short']))
    out = []
    for title, args in asks:
        rc, text, _ = git(args, tree)
        if rc == 0:
            out.append(f'### {title}\n\n```\n{text.strip() or "(없음)"}\n```')
    return '\n\n'.join(out)


def handoff_prompt(record, note, facts=''):
    """새 대화로 잇는 판의 프롬프트 — 처음 맡긴 봉투 · 앞 판의 인계 · 트리의 사실(`facts` — `tree_facts`) · 부른 쪽의 덧말(`note`).
    빈 칸은 뺀다. 봉투나 인계가 기록에 없으면 Refused."""
    if not record.get('envelope') or not record.get('last_report'):
        raise Refused('레인 기록에 처음 봉투나 앞 판의 보고가 없다 — 인계를 이을 재료가 없다. 새 레인으로 띄운다')
    parts = ['이 레인은 앞 레인의 일을 같은 작업 트리에서 잇는다. 앞 레인은 문맥 창이 차 아래 인계를 내고 멈췄다 — 인계의 「다음 첫 '
             '걸음」부터 이어 처음 맡긴 일을 끝낸다. 앞 레인이 남긴 커밋과 초안은 이 트리에 있다(아래 「트리의 사실」) — 산출물은 그 초안을 '
             '이어 고친다. 인계가 끝냈다고 한 일과 다시 읽지 않아도 된다고 한 결론은 되풀이하지 않고, 원본은 옮겨 적을 줄을 확인할 때만 '
             '다시 연다. 보고는 처음 맡긴 일이 바라는 꼴로 낸다.',
             '## 처음 맡긴 일', record['envelope'].strip(), '## 앞 레인의 인계', record['last_report'].strip()]
    if record.get('unreported'):
        parts.append('이 인계 뒤에 한 판이 더 돌다 보고 없이 끊겼다 — 그 판이 한 것은 인계에 없다. 인계의 걸음을 밟기 전에 아래 트리의 사실과 파일에서 '
                     '이미 된 것을 가려, 된 걸음은 되풀이하지 않는다.')
    if facts.strip():
        parts += ['## 트리의 사실', facts.strip()]
    if note.strip():
        parts += ['## 부른 쪽의 덧말', note.strip()]
    return '\n\n'.join(parts) + '\n'


def resumable(main, name, need_session=True):
    """이을 레인의 (트리, 기록) — 트리가 있고 기록이 읽히고 레인이 끝났고, 대화째 잇는 판(`need_session`)이면 대화 id 가 남았을 때만.
    아니면 Refused."""
    tree = tree_of(main, name)
    if not tree.is_dir():
        raise Refused(f'트리가 없다 — {tree}. 이미 거뒀으면 새 레인으로 띄운다')
    record = read_record(tree)
    if common.pid_alive(record.get('pid')):
        raise Refused(f'레인이 아직 돈다(러너 pid {record["pid"]}) — 도는 레인에는 말을 보탤 수 없다(SendMessage 는 받기가 보류된 채 '
                      '만료된다). 봉투를 고치려면 레인을 멈추고 새 레인으로 띄우고, 이어 묻기는 끝 줄이 난 뒤에 한다')
    if need_session and not record.get('session'):
        raise Refused('레인 기록에 대화 id 가 없다 — 앞 판이 대화를 세우기 전에 멈췄다. 새 레인으로 띄운다')
    return tree, record


def inherited(a, record, name):
    """이 판의 값 — 준 인자가 이기고, 안 준 것은 앞 판 기록(새 레인이면 빈 기록)을 물려받는다. 키 환경변수 이름은 api 결제에서만
    물려받고, 어디에도 없으면 설치가 심는 이름(`DEFAULT_KEY_ENV`)이다. 모델은 결제가 그대로일 때만 물려받는다 — 로컬 서버의 모델 이름과
    Claude 의 모델 이름은 서로의 자리에 없다."""
    billing = a.billing or record.get('billing') or BILLINGS[0]
    budget = a.max_budget_usd or record.get('budget')
    model = a.model or (record.get('model') if billing == record.get('billing') else None)
    tools = common.tools_asked(a.tools)
    if tools is None and billing == record.get('billing'):
        tools = record.get('tools')
    return {'name': name, 'billing': billing, 'key_env': (a.key_env or record.get('key_env') or DEFAULT_KEY_ENV) if billing == 'api' else None,
            'budget': budget and str(budget), 'model': model, 'skills': common.skills_asked(a.skills, a.prompt) or record.get('skills') or ALL, 'tools': tools, 'effort': a.effort or record.get('effort'),
            'server': (a.server or record.get('server')) if billing == 'local' else None}


def check_values(values, a):
    """이 판의 값 꼴 — 결제와 키 환경변수 이름의 짝 · 지출 상한 · 모델 이름 · 시간 한도. 틀리면 Refused."""
    api, key_env, budget, model = values['billing'] == 'api', values['key_env'], values['budget'], values['model']
    if api and not (key_env and KEY_ENV_RE.fullmatch(key_env)):
        raise Refused('--key-env 는 환경변수 이름 꼴로 준다(키 값이 아니라 이름)')
    if not api and a.key_env:
        raise Refused('--key-env 는 --billing api 와 같이 준다')
    if a.server and values['billing'] != 'local':
        raise Refused('--server 는 --billing local 과 같이 준다 — 이 PC 의 로컬 서버 판을 고른다')
    if api and not budget:
        raise Refused('api 결제는 --max-budget-usd <USD> 로 지출 상한을 준다 — 크레딧을 쓰는 판이라 상한은 부르는 쪽이 정한다')
    if budget and not BUDGET_RE.fullmatch(budget):
        raise Refused(f'--max-budget-usd {budget!r} — 0 보다 큰 수')
    add, drop = values['tools'] or ((), ())
    if values['skills'] not in (ALL, NONE) and (add and 'skill' not in add or 'skill' in drop):
        raise Refused('--tools — 고른 스킬을 여는 갈래 skill 이 빠졌다. skill 을 넣거나 --skills none 으로 띄운다')
    common.check_claude_model(model)
    if a.timeout <= 0:
        raise Refused('--timeout 은 1 이상의 초')


def settle(a):
    """인자 · 기록에서 이 판의 값을 정한다 → (본 사본, 트리 또는 None, 기록). 새 레인은 아직 트리를 안 세운다(None). 틀리면 Refused."""
    name = lane_name(a)
    main = main_checkout(a.cwd)
    continued = a.resume or a.handoff
    tree, record = resumable(main, name, need_session=bool(a.resume)) if continued else (None, {})
    values = inherited(a, record, name)
    check_values(values, a)
    record.update(values)
    return main, tree, record


def local_serve(model, server):
    """local 결제의 (모델, 문맥 크기, 판의 기본 노력, 판의 갱신 확인) — 서버는 판 `server`(없으면 기본 판)로 서야 한다. 안 떴으면 바탕이
    그 판으로 띄우고, 다른 판으로 떠 있으면 아무 레인도 안 쓸 때 다시 띄운다 — 못 하면 Refused. 모델은 준 이름, 없으면 서버가 띄운 이름이고
    문맥 크기는 서버가 알린 것(없으면 None). 갱신 확인은 바탕의 `LocalUpdate` 다. 트리를 세우기 전에 불러, 못 띄운 판에 빈 트리가 안 남는다."""
    served = common.ensure_local_server(name=server)
    settings = common.local_settings(name=server)
    return model or served.name, served.window, settings.effort if settings else None, common.local_update(settings)


def prepare(a, stack):
    """띄울 채비 → (트리, 기록, 레인 환경, 띄울 머리, 레인에 줄 프롬프트, 노력, 서버 판의 갱신 확인 — local 이 아니면 None). 값 · 환경 ·
    머리를 다 본 뒤에 새 레인의 트리를 세워, 머리(CLI)를 못 찾는 판에 빈 트리가 안 남는다. 새 레인은 봉투를 기록에 남기고(인계로 이을 때 다시 싣는다), 인계로 잇는 판은 그 봉투와 앞 판의
    보고로 프롬프트를 짓는다. local 결제는 서버를 쓰는 동안의 표를 `stack` 에 걸어 다른 러너가 판을 바꾸려 서버를 내리지 못하게 하고, 판의
    기본 노력을 노력을 안 받은 레인에 준다. 도는 동안의 표(러너 pid)를 기록에 남긴다 — 러너가 끊겨 남아도 그 pid 가 죽어 있어 이어 묻기를
    안 막는다. 어느 걸음이든 틀리면 Refused."""
    main, tree, record = settle(a)
    prompt = handoff_prompt(record, a.prompt, tree_facts(tree, record['base_sha'])) if a.handoff else a.prompt
    if record['billing'] == 'local':
        prompt = prompt.rstrip('\n') + '\n\n' + LOCAL_LANE_RULE
    window = update = None
    effort = record.get('effort')
    if record['billing'] == 'local':
        stack.enter_context(common.local_lane_hold(lane=record['name']))
        record['model'], window, profile_effort, update = local_serve(record['model'], record.get('server'))
        effort = effort or profile_effort
    env = child_env(record['billing'], record['key_env'], model=record['model'], window=window)
    head = common.claude_head()
    if head is None:
        raise Refused(common.CLAUDE_MISSING)
    if tree is None:
        tree, base_sha = make_tree(main, record['name'], a.base)
        record.update({'tree': str(tree), 'branch': BRANCH_PREFIX + record['name'], 'base': a.base, 'base_sha': base_sha,
                       'envelope': a.prompt})
    if a.handoff:
        record['handoffs'] = record.get('handoffs', 0) + 1
    record['pid'] = os.getpid()
    save_record(tree, record)
    return tree, record, env, head, prompt, effort, update


def close_record(tree, record, session, out, report):
    """끝난 판을 기록에 적는다 — 도는 동안의 표를 걷고, 대화 id(있으면) · 이 판의 보고 파일 · 보고 글(인계로 이을 재료)을 남긴다. 보고 없이
    끝난 판(시간 초과 따위)은 앞 판의 보고를 두고 그렇다는 표(`unreported`)만 단다 — 이을 재료를 빈 글로 덮지 않는다."""
    record.pop('pid', None)
    if session:
        record['session'] = session
    if report.strip():
        record['last_report'] = report
        record.pop('unreported', None)
    else:
        record['unreported'] = True
    record.setdefault('runs', []).append(out)
    save_record(tree, record)


def launch(cmd, tree, env, prompt, out, timeout):
    """레인을 한 번 띄워 끝까지 지켜본다 → (갈래 또는 None, 종료 코드, stderr 글). 날 출력은 `<out>.jsonl` 에 남기고, 빈 stderr 파일은
    걷는다. 못 띄웠으면 Refused."""
    err_path = out + common.ERR_EXT
    waited, rc, err_text = common.watch(cmd, str(tree), env, out + RAW_SUFFIX, err_path, timeout, stdin_text=prompt)
    if waited == 'spawn':
        raise Refused(common.NOT_LAUNCHED.format(why=err_text))
    if not err_text.strip():
        common.remove(err_path)
    return waited, rc, err_text


def started_line(tree, record, out, env=None):
    """띄우자마자 표준 출력에 찍을 시작 줄 — 트리 · 가지 · 출발점 · 결제 · 피어 세션 이름 · 끝 줄이 설 자리. local 레인이면 창과
    일할 몫(`local_reading`)을 덧붙인다 — 인계로 다시 띄울 때도 같은 줄이 서서, 봉투를 고친 쪽이 그 크기를 이 자리에서 본다."""
    line = (f'{FOOTER} 떴다 · 트리 {tree} · 가지 {record["branch"]} · 출발 {record["base_sha"][:8]} · 결제 {record["billing"]} · '
            f'피어 세션 {TREE_PREFIX}{record["name"]} · 끝 줄은 {out}')
    reading = local_reading(env or {}) if record['billing'] == 'local' else ''
    return line + (f' · {reading}' if reading else '')


def local_reading(env):
    """local 레인의 일할 몫 한 구 — 창(`LOCAL_WINDOW_ENV`)과 정리 단이 서는 토큰(인계 훅의 `save_at`), 인계 훅이 통째 읽기를 막는
    크기를 댄다. 정리 단까지의 몫은 레인의 시작 몫 · 생각 · 읽기 · 고침이 함께 쓴다 — 창 전체를 읽을 바이트로 바꾼 어림은 생각과 고침을
    빼먹어 봉투를 몇 배 크게 짓게 했다. 창을 못 받았으면 빈 글자."""
    raw = env.get(LOCAL_WINDOW_ENV, '')
    if not raw.isdigit():
        return ''
    window = int(raw)
    kb = lambda tokens: int(tokens * BYTES_PER_TOKEN) // 1024  # noqa: E731
    top = ceiling(window, env)
    return (f'창 {window:,} 토큰 · 정리 단까지 일할 몫 ≈ {save_at(top) // 1000:,}k 토큰(시작 몫 · 생각 · 읽기 · 고침이 함께 쓴다) · '
            f'줄 범위 없이 {kb(big_read_at(top)):,}KB 를 넘는 파일을 여는 Read 는 레인 훅이 막는다 — 봉투는 claude-lane 「local 레인의 봉투」')


def footer_cells(facts, name, denied_names, out):
    """끝 줄 칸의 글 — 한 판의 칸 전부(`facts` — `.result.json` 에 쓰는 것)와 레인 이름 · 거절된 도구 이름들에서 짓는다."""
    cost = facts['cost_usd']
    return {**common.shared_cells(facts['rc'], facts['elapsed_sec'], log=common.claude_conversation_path(facts['session'])),
            'billing': f'billing={facts["billing"]}',
            'auth': f'auth={facts["auth"]}', 'cost': f'cost=${cost:.4f}' if isinstance(cost, (int, float)) else 'cost=-',
            'model': f'model={facts["model"]}', 'turns': f'turns={facts["turns"] if facts["turns"] is not None else "-"}',
            'denied': f'denied={common.counted(denied_names) or "-"}', 'commits': f'commits={facts["commits"]} dirty={facts["dirty"]}',
            'resume': f'resume={name if facts["session"] else "-"}', 'tree': f'tree={facts["tree"]}',
            'result': f'result={out}{RESULT_SUFFIX} · {out}{RAW_SUFFIX}', **card_cell(facts), **update_cell(facts.get('update'))}


def card_cell(facts):
    """local 레인의 카드 칸 — 다른 결제면 빈 사전(칸이 안 선다)."""
    if facts['billing'] != 'local':
        return {}
    shared = facts.get('card_shared')
    if shared is None:
        return {'card': 'card=-'}
    return {'card': f'card=shared {shared / common.GB:.2f}GB' + ('(넘침)' if common.card_spilled(shared) else '')}


def behind(update):
    """서버 판의 빌드가 상류 최신보다 몇 빌드 뒤인가 — 둘 다 읽었고 뒤졌을 때만 그 수, 아니면 0. `update` 는 `LocalUpdate` 의 칸 사전이다."""
    build, latest = update.get('build'), update.get('latest')
    return latest - build if build and latest and latest > build else 0


def update_cell(update):
    """local 레인의 갱신 칸 — 알릴 것(뒤진 빌드 · 바뀐 가중치 · 못 잰 것)이 없거나 local 이 아니면(`update` 가 None) 빈 사전(칸이 안 선다)."""
    if not update:
        return {}
    parts = [f'llama.cpp b{update["latest"]}(+{behind(update)})'] if behind(update) else []
    if update['changed']:
        parts.append('weights changed')
    if update['unknown']:
        parts.append('?')
    return {'update': 'update=' + ', '.join(parts)} if parts else {}


def update_lines(update):
    """시작 줄 뒤에 한 번 찍을 갱신 줄들 — 뒤진 빌드(바뀐 것 견주기 주소) · 바뀐 가중치 파일 · 못 잰 것, 그리고 바꾸는 차례. 알릴 것이 없으면 빈 목록."""
    if not update:
        return []
    lines = []
    if behind(update):
        lines.append(f'{FOOTER} 갱신 — llama.cpp b{update["latest"]} 이 나왔다(이 판은 b{update["build"]} · {behind(update)} 빌드 뒤) · '
                     f'바뀐 것 {common.LLAMA_COMPARE_URL.format(update["build"], update["latest"])}')
    for repo in dict.fromkeys(r for r, _ in update['changed']):
        files = ', '.join(f for r, f in update['changed'] if r == repo)
        lines.append(f'{FOOTER} 갱신 — {repo} 의 가중치가 상류 main 에서 바뀌었다: {files}')
    steps = ([f'빌드는 새 릴리스를 받아 {BENCH.name} 로 지금 판과 견준 뒤 판의 exe 줄을 고친다'] if behind(update) else []) + \
            ([f'가중치는 판의 env 줄 LLAMA_ARG_OFFLINE 을 한 번 빼고 띄워 받은 뒤 {BENCH.name} 로 견준다'] if update['changed'] else [])
    if steps:
        lines.append(f'{FOOTER} 러너는 아무것도 받거나 바꾸지 않는다 — 판에 적은 잰 속도는 지금 빌드 · 가중치의 것이다. ' + ' · '.join(steps))
    if update['unknown']:
        lines.append(f'{FOOTER} 갱신을 다 못 쟀다 — {"; ".join(update["unknown"])}. 갱신이 없다는 뜻이 아니다')
    return lines


def save_result(out, facts):
    """한 판의 칸 전부를 `<out>.result.json` 에 쓴다."""
    with open(out + RESULT_SUFFIX, 'w', encoding='utf-8') as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)


def run(a):
    out = os.path.abspath(a.out)
    with contextlib.ExitStack() as stack:
        tree, record, env, head, prompt, effort, update = prepare(a, stack)
        update = update and update._asdict()
        print('\n'.join([started_line(tree, record, out, env), *update_lines(update)]), flush=True)
        started = time.monotonic()
        cmd = head + lane_argv(record['name'], record['model'], effort, record['budget'],
                               record.get('session') if a.resume else None,
                               record['billing'] == 'local', record['skills'], record['tools'])
        waited, rc, err_text = launch(cmd, tree, env, lane_options(False, record['skills']).stdin(prompt), out, a.timeout)
        elapsed = int(time.monotonic() - started)
        result = common.claude_result(common.read_jsonl(out + RAW_SUFFIX))
        judged, reason = judge(result, rc, err_text, record['billing'], record['name'])
        status = waited or judged
        session = result['session'] or result['started_session']   # 결과 없이 끊긴 판도 시작 줄의 id 로 잇는다
        # 오류로 끝난 판의 글은 CLI 의 오류 말이다 — 앞 판의 보고가 있으면 그것을 덮지 않는다
        close_record(tree, record, session, out, '' if result['is_error'] and record.get('last_report') else result['text'])
        commits, dirty = tree_state(tree, record['base_sha'])
        # local 결제의 비용 칸은 비운다 — CLI 는 모르는 모델 이름에도 어떤 단가를 대어 셈해, 치르지 않은 돈이 찍힌다
        cost = None if record['billing'] == 'local' else result['cost']
        facts = {'status': status, 'reason': reason, 'rc': rc, 'elapsed_sec': elapsed, 'billing': record['billing'],
                 'auth': result['auth'], 'cost_usd': cost, 'model': result['model'], 'turns': result['turns'],
                 'session': session, 'denials': result['denials'], 'commits': commits, 'dirty': dirty,
                 'tree': str(tree), 'branch': record['branch'], 'base_sha': record['base_sha']}
        if record['billing'] == 'local':
            card = common.card_memory()
            facts['card_dedicated'], facts['card_shared'] = (card.dedicated, card.shared) if card else (None, None)
            facts['update'] = update
        save_result(out, facts)
        footer = common.footer_line(FOOTER, FOOTER_FIELDS, status, footer_cells(facts, record['name'], result['denied_names'], out))
        # 날 출력은 성공에도 남긴다(끝 줄 result= 가 가리킨다) — 곁 파일은 안 넘긴다
        common.write_answer(out, status, result['text'], footer, common.wrap_up(status, reason, err_text))
        print(footer, flush=True)
        return EXIT[status]


def build_parser():
    ap = common.base_parser('셸과 제 격리 워크트리를 가진 헤드리스 Claude 레인(claude -p)을 띄우고, 보고와 끝 줄을 --out 파일로 받는다.',
                            '레인 트리를 세울 저장소 — 그 안 어디든(트리 안이어도) 본 사본의 .claude/worktrees/ 에 선다',
                            cwd_is_dir=False)   # 폴더인가가 아니라 본 사본이 있는 저장소인가를 묻는다(`main_checkout`)
    ap.add_argument('--name', metavar='NAME', help='새 레인 이름 — 트리 lane-<NAME> · 가지 lane/<NAME> · 피어 세션 lane-<NAME>')
    ap.add_argument('--resume', metavar='NAME', help='끝난 레인을 제 트리에서 대화째 잇는다 — 프롬프트 파일이 이어 줄 말이다')
    ap.add_argument('--handoff', metavar='NAME',
                    help='인계로 멈춘 레인을 제 트리에서 새 대화로 잇는다 — 처음 봉투 · 앞 판의 인계 · 트리의 사실을 러너가 싣고, 프롬프트 파일은 덧말이다')
    ap.add_argument('--base', default=DEFAULT_BASE, metavar='REF', help=f'트리가 뜨는 본 사본의 판. 기본 {DEFAULT_BASE}(로컬). 홈 막이 커밋을 안 든 판은 거절한다 — 그 트리가 이 PC 의 홈을 그 판으로 덮는다')
    ap.add_argument('--billing', choices=BILLINGS,
                    help='결제 — subscription(기본 · claude 가 제 설정으로 붙는다) · api(--key-env 의 키) · local(이 PC 의 로컬 추론 서버)')
    ap.add_argument('--server', metavar='NAME',
                    help='local 결제의 서버 판 — 로컬 모델 집의 server.<NAME>.conf. 안 주면 기본 판(server.conf). 판과 쓰는 때는 carriers.py 가 찍는다')
    ap.add_argument('--key-env', metavar='VAR',
                    help=f'api 결제의 키가 든 환경변수 이름 — 값은 레인 프로세스에만 실린다. 안 주면 {DEFAULT_KEY_ENV}(설정 저장소 secrets.env 를 설치가 심는 이름)')
    ap.add_argument('--max-budget-usd', metavar='USD', help='이 판의 지출 상한 — api 결제면 꼭 준다. 이어 묻기는 앞 판 값을 물려받는다')
    ap.add_argument('--model', metavar='NAME', help='레인의 모델 — 무게마다의 이름은 carriers.py 가 찍는다')
    ap.add_argument('--effort', choices=EFFORTS, metavar='LEVEL',
                    help=f'레인의 추론 깊이 — {" · ".join(EFFORTS)}. 안 주면 안 넘겨 Claude CLI 가 사용자 설정을 따른다')
    common.skills_option(ap)
    ap.add_argument('--tools', default='', metavar='WHICH', help=f'레인이 실을 도구의 갈래를 「·」 로 이어 — {common.tools_menu()}. 앞에 「-」 를 붙이면 뺀다(하나만 뺄 때는 --tools=-mcp). 안 주면 앞 판이 고른 대로, 새 레인이면 여느 때 싣는 대로다(되돌리기는 all)')
    ap.add_argument('--timeout', type=int, default=LANE_TIMEOUT_SEC, metavar='SEC', help=f'시간 한도(초). 기본 {LANE_TIMEOUT_SEC}')
    return ap


def help_epilog():
    """`--help` 의 아래쪽 — 레인 · 결제 · 끝 줄 · 이어 묻기 · 프롬프트 파일 · 종료 코드. 끝 줄 칸은 `FOOTER_FIELDS` 에서, 종료 코드는
    `EXIT` 에서 짓는다."""
    return '\n'.join([
        '레인:',
        f'  본 사본의 --base 에서 트리 {"/".join(common.HARNESS_TREES)}/{TREE_PREFIX}<이름> 과 가지 {BRANCH_PREFIX}<이름> 을 세우고 그 트리에서 claude -p 를 띄운다.',
        '  권한은 자동 모드(분류기가 가르고 .claude/ 아래 편집도 선다) · 묻는 창은 아무도 안 받아 묻는 대신 거절된다(끝 줄 denied=).',
        f'  셸 · 편집 · 스킬 · 홈 규범 · 사용자 설정 · 훅은 대화형 세션과 같이 실리고 메모리 목차는 빠진다(드는 것은 봉투에 적는다). 일에 드는 것만 --skills · --tools 로 고르면 그것만 싣고 가볍게 뜬다. {" ".join(git_rules("push"))} 는 막는다 — 트리 밖으로 나가는 상태는 부모 몫이다.',
        '  표준 출력: 띄우자마자 시작 줄(트리 · 가지 · 피어 세션 이름), 끝나면 끝 줄. 도는 레인에는 말을 보탤 수 없다 — SendMessage 는',
        '  받기가 보류된 채 만료된다. 봉투나 원본이 바뀌었으면 레인을 멈추고 고친 봉투로 다시 띄운다.',
        '',
        '결제:',
        '  subscription(기본)  Claude CLI 가 제 설정으로 붙는다 — 사외는 claude 로그인(구독 한도), 사내는 그 자리의 게이트웨이 값.',
        f'                      Anthropic 으로 바로 가는 자리에 선 {KEY_VAR}(키로 띄운 레인이 물려받은 Console 키)만 걷는다 — 게이트웨이 키는 둔다.',
        f'  api                 --key-env 이름(안 주면 {DEFAULT_KEY_ENV})의 환경변수 값을 레인 프로세스에만 {KEY_VAR} 로 싣고 {" · ".join(API_DROP_ENV)} 를 걷는다.',
        '                      --max-budget-usd 가 꼭 선다. 끝 줄 auth= 가 ANTHROPIC_API_KEY 가 아니면 billing 으로 끝난다. 키 값은 어디에도 안 찍는다.',
        f'  local               요청을 이 PC 의 로컬 추론 서버({common.LOCAL_URL})로 보내고 {KEY_VAR} 를 걷는다 — 한도도 비용도 없다.',
        f'                      서버가 안 떴으면 {os.path.join(common.LOCAL_HOME, common.LOCAL_SETTINGS)} 로 띄우고 설 때까지 기다린다 — 설정이',
        '                      없거나 못 서면 트리를 세우기 전에 usage 로 끝난다. 띄운 서버는 레인 뒤에도 살고, 요청 없이',
        f'                      {common.LOCAL_IDLE_SEC // 60}분이 지나면 잠들어 GPU 메모리를 놓는다 — 다음 요청이 몇 초 만에 모델을 다시 올린다.',
        f'                      설정의 꼴: {common.LOCAL_SETTINGS_SHAPE}.',
        '                      서버 런타임이 환경으로 받는 값은 `env = 이름=값 …` 한 줄에 둔다 — 서버 프로세스에만 실린다.',
        f'                      잠드는 시간은 args 에 {common.LOCAL_IDLE_FLAG} <초> 를 적으면 그 값이 이긴다(-1 은 안 잠든다).',
        '                      그 폴더는 AppData 밖이어야 한다. --model 을 안 주면 서버가 띄운 모델 이름으로 뜬다.',
        '                      서버 하나에 레인 하나다 — 다른 local 레인이 쓰는 중이면 트리를 세우기 전에 usage 로 끝난다.',
        f'                      서버 판: 같은 꼴의 {common.LOCAL_PROFILE_FILE.format("<이름>")} 을 --server <이름> 으로 고른다. 서버가 다른 판으로 떠',
        '                      있으면 다른 local 레인이 안 쓸 때 내리고 그 판으로 다시 띄운다(쓰는 중이면 usage). 판의 use 줄은 쓰는 때,',
        '                      effort 줄은 노력을 안 받은 레인의 기본이다. 이어 묻기 · 인계로 잇기는 앞 판의 서버 판을 물려받는다.',
        f'                      CLI 의 자동 압축을 끄고({LOCAL_COMPACT_OFF_ENV}), 도구를 부르기 전마다 인계 훅({HANDOFF_HOOK.name})이 서버에',
        '                      문맥이 얼마나 찼나를 묻는다. 창 끝이 가까워지면 두 단으로 막는다 — 정리 단은 읽는 도구만 막아 아는 것을 산출물',
        '                      초안으로 남기게 하고, 인계 단은 다 막아 레인이 첫 줄 HANDOFF 의 인계를 보고로 내고 handoff 로 끝난다.',
        '                      레인은 제 트리에서 커밋해 커밋 게이트를 지나고, 게이트 · 훅 파일(.githooks/ · gates.conf)은 인계 훅이 못 열게 막는다.',
        '                      서버가 그림을 못 읽는 판(서버 상태의 modalities.vision 이 거짓)이면 그림 · PDF 파일 Read 도 인계 훅이 막는다 —',
        '                      그런 요청은 서버가 거절해 레인이 그 자리에서 끝난다. 끝 줄 card= 는 레인이 끝난 때 카드가 시스템 RAM 으로 넘긴 몫이다.',
        '                      띄울 때 판의 서버 빌드와 -hf 가중치가 상류(GitHub 의 llama.cpp 빌드 · Hugging Face 의 main)보다 뒤졌나를 한 번',
        f'                      보고(답은 {os.path.join(common.LOCAL_HOME, common.UPDATE_CACHE)} 에 {common.UPDATE_CACHE_SEC // 3600}시간 둔다),'
        ' 알릴 것이 있으면 시작 줄 뒤의 갱신 줄과 끝 줄',
        '                      update= 로 낸다. 받거나 바꾸지는 않는다 — 판의 잰 속도는 한 빌드 · 한 가중치의 것이다.',
        f'                      서버 판 견주기(글 쓰기 · 초안 받아들임 · 긴 읽기 · 카드 메모리)는 {BENCH.name} --help.',
        f'                      도구는 {" · ".join(name for group in LOCAL_TOOLS for name in CLAUDE_TOOLS[group])} 만 싣고 MCP 는 안 붙인다 — 실린 도구의 설명이 다 창에 든다.',
        f'                      읽기만 하는 셸 명령({" · ".join(LOCAL_SAFE_SHELL)}) · git {" · ".join(LOCAL_SAFE_GIT)} ·',
        '                      git diff · log · show · branch 와 sort · uniq 의 흔한 읽기 꼴(뒤에 다른 깃발이 안 붙은 것) ·',
        f'                      gh {" · ".join(LOCAL_SAFE_GH)} · 웹 손(web_search.py) 은 미리 허락해',
        '                      안전 분류기를 안 거친다 — local 레인의 분류기는 같은 로컬 서버로 부름마다 몇십 초가 든다.',
        '                      웹: 내장 웹 검색이 안 서서 프롬프트 끝의 약속이 웹 손(web_search.py — Tavily, 키는 환경변수',
        '                      TAVILY_API_KEY)으로 검색 · 본문 읽기를 하게 알린다. 키가 없으면 레인은 찾을 것을 보고에 적어 부른 쪽에 맡긴다.',
        '',
        '인계로 잇기: --handoff <이름> --prompt-file <덧말> --out <새 보고 파일> --cwd <저장소>. 같은 트리에서 새 대화를 띄우고 처음 봉투와',
        '  앞 판의 인계 · 트리의 사실(출발점 뒤의 커밋 · 고친 파일 · 커밋 안 한 파일)을 프롬프트로 싣는다 — 덧말 파일은 부른 쪽이 더할',
        '  말이다. 인계를 읽고 일이 사실상 끝났으면 잇지 않는다.',
        '',
        *common.footer_help(FOOTER, FOOTER_FIELDS, where='--out 파일의 맨 끝 줄이자 표준 출력의 끝 줄이다',
                            more=['  --out 의 끝 줄 앞은 레인의 마지막 말(보고)이다.']),
        '',
        '이어 묻기: --resume <이름> --prompt-file <이어 줄 말> --out <새 보고 파일> --cwd <저장소>. 같은 트리에서 대화 id 로 잇고,',
        '  결제 · 키 환경변수 이름 · 상한 · 모델 · 추론 깊이는 앞 판 기록을 물려받는다(주면 이긴다 · 결제를 바꾸면 모델은 안 물려받는다). 트리를 거두면 기록도 함께 걷혀 못 잇는다.',
        '',
        *common.prompt_help(),
        '',
        *common.exit_table(EXIT, STATUS_WORDS),
    ]) + '\n'


def main():
    return common.main(build_parser, help_epilog, run, FOOTER, EXIT, echo=True)


if __name__ == '__main__':
    sys.exit(main())
