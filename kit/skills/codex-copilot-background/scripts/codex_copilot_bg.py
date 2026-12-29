"""Codex 에게 일을 맡기고, Codex 가 한도면 자리 값이 허락할 때 Copilot 에게 넘겨 답을 파일로 받는다 — 누구부터 부르나, 읽기 · 고치기 · 리뷰마다 무슨 도구와 권한을 여나, Codex 의 모델과 웹 검색, 무엇을 한도로 보고 넘기나가 여기서
정해진다. 맡기는 쪽(Claude · agy)이 백그라운드 Bash 에서 `pythonw` 로 부른다.

    pythonw codex_copilot_bg.py --prompt-file <파일> --out <답 파일> --cwd <작업 자리> [--write | --review [대상]]
                                [--agent codex|copilot] [--resume <쪽>:<id>] [--model <이름>] [--timeout <초>]

내는 것 — 답과 맨 끝 줄 `[cc-bg] …` 을 `--out` 파일에 쓴다(어느 갈래로 끝나든). 모드 셋 · 차례 · 자리 값(`CC_BG_*`) · 끝 줄의
칸 · 종료 코드는 `--help` 가 든다(표준 출력에 찍는 것은 그것뿐이다).
레인마다 무엇으로 가두나 · 넘기는 까닭 · 자리 값이 오는 길은 `references/DESIGN.md` 가 든다.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import tomllib
except ImportError:   # 3.10 이하 — 설정을 못 읽으니 Codex 레인에 압축 문턱을 안 걸고 MCP 도 못 끈다(`codex_settings`)
    tomllib = None

AGENTS = ('codex', 'copilot')   # 자리 값이 없을 때 일을 받는 차례 — 1번 · 2번
EXIT = {'ok': 0, 'failed': 1, 'quota': 2, 'empty': 2, 'timeout': 3, 'usage': 4}
FOOTER = '[cc-bg]'
# 갈래 낱말의 뜻 — `--help` 의 종료 코드 표가 `EXIT` 의 이름마다 단다. 갈래 낱말은 끝 줄의 첫 낱말이기도 하다
STATUS_WORDS = {'ok': '답이 왔다', 'failed': '실패했다(러너가 멈춘 것 포함)', 'quota': '한도(받을 쪽까지 다)', 'empty': '빈 답',
                'timeout': '시간 초과',
                'usage': '부르는 법이 틀렸다(인자 · 자리 값 · 프롬프트 파일의 인코딩) 또는 띄울 쪽이 없다(안 깔렸거나 이 자리에서 안 쓴다)'}
# 셔틀(`.cmd`)이 부르는 꾸러미 — npm 전역 자리(셔틀 곁의 `node_modules`) 기준. 띄울 것은 그 `package.json` 의 `bin` 이
# 든다(`common.npm_head`) — 꾸러미가 JS 에서 실행 파일로 옮겨도 따라간다
NPM_PACKAGE = {'codex': ('@openai', 'codex'), 'copilot': ('@github', 'copilot')}

# Codex 의 한도 문구 — openai/codex `codex-rs/protocol/src/error.rs` 의 것이다. 「You’ve」의 아포스트로피가 판마다
# U+2019 · ASCII 로 갈려 그 뒤부터 문다. 마지막 둘은 API 키 방식 · 일반 429 를 재시도하다 다 쓴 꼴이다.
CODEX_QUOTA_RE = re.compile(r'hit your usage limit|Quota exceeded\. Check your plan|Selected model is at capacity|'
                            r'exceeded retry limit, last status: 429|rate limit exceeded')
# Codex 에 레인의 조건(`lane_options`) 말고 더 거는 것
CODEX_ARGS = ['--skip-git-repo-check', '--json']
# 이어 묻기가 서는 대화 기록의 자리 — (홈 변수 · 그 변수가 없을 때의 홈 · 홈 아래 폴더 · 파일 이름 꼴). Codex 는
# `sessions/<년>/<월>/<일>/rollout-<시각>-<id>.jsonl`, Copilot 은 `session-state/<id>/`
STORE = {'codex': ('CODEX_HOME', '.codex', ('sessions', '*', '*', '*'), 'rollout-*-{id}.jsonl'),
         'copilot': ('COPILOT_HOME', '.copilot', ('session-state',), '{id}')}
# Codex 설정의 창 · 자동 압축 문턱 열쇠(토큰) — 레인에 문턱을 걸지 가르려고 그 홈의 설정에서 읽는다(`codex_compact`)
CODEX_CONFIG = 'config.toml'
CODEX_WINDOW_KEY = 'model_context_window'
CODEX_COMPACT_KEY = 'model_auto_compact_token_limit'
CODEX_MCP_KEY = 'mcp_servers'   # 이어 둔 MCP — 표를 비워 덮는 것으로는 안 꺼져, 이름을 읽어 하나씩 끈다
# Copilot 이 배경 압축을 여는 문턱 — 창에 대한 비율만 받는다. 러너는 레인이 뜰 모델의 창을 모르니, 레인이 흔히 받는 백만 토큰 급
#   창에 맞춘 비율로 싣는다 — 창이 작은 모델로 뜨면 레인 문턱보다 일찍 압축한다
COPILOT_COMPACT_ENV = 'COPILOT_BACKGROUND_COMPACTION_THRESHOLD'
COPILOT_LANE_WINDOW = 1000000  # Copilot 의 압축 문턱을 비율로 바꿀 때 잡는 창의 크기(토큰)
RECEIVER = '받는 쪽이'   # 이어 묻기 값을 못 싣는 까닭에 설 받는 쪽의 이름

# 자리 값의 이름과 받는 값 — 받는 값은 Codex 설정의 낱말 그대로다(`web_search`).
KNOB_AGENTS = 'CC_BG_AGENTS'
KNOB_MODEL = 'CC_BG_CODEX_MODEL'
KNOB_MODEL_DELEGATE = 'CC_BG_CODEX_MODEL_DELEGATE'
MODEL_NAME_RE = re.compile(r'[A-Za-z0-9._:/-]+')  # TOML 따옴표 안에 그대로 들어간다 — 따옴표 · 공백을 막는다

# 이 러너를 Copilot 세션이 불렀다는 표 — Copilot 의 셸 도구가 세션 안에서 도는 명령에만 심는 환경변수다. 같은 때 심기는 CLI
# 설치 · 판 이름(`COPILOT_CLI*`)도 있으나 그것은 세션 없이 CLI 만 깔려도 서는 이름이라 「Copilot 이 부른 중」을 못 가른다.
# 러너가 시작할 때 제 환경에서만 읽는다 — 받는 쪽에 넘기는 환경(`run_once` 의 `env`)과 섞지 않는다
COPILOT_CALLER_ENV = 'COPILOT_AGENT_SESSION_ID'
CALLER_COPILOT_SAY = '부른 쪽이 Copilot 세션이다 — Copilot 이 부른 일은 Copilot 으로 되돌려 맡기지 않는다(차례는 codex 만)'

# Copilot 이 한도로 멈춘 꼴 — `session.error` 의 `errorType`(quota · 402 / rate_limit · 429). 종료 코드는 0 으로
# 끝난 기록도 있어 그것보다 이 이벤트를 먼저 본다.
COPILOT_QUOTA_TYPES = ('quota', 'rate_limit')
# Copilot 에 보일 도구의 갈래 — 이름은 `launch_options.COPILOT_TOOLS` 가 든다. 읽기 레인은 읽기 · 웹 읽기만이라 셸 · 쓰기는 모델이 아예 못 본다
READ_GROUPS, WRITE_GROUPS, REVIEW_GROUPS = ('read', 'web'), ('edit', 'shell'), ('agent',)
COPILOT_ARGS = ['--no-ask-user', '--output-format', 'json']
# 고치기 레인은 쓰기와 셸 명령을 묻지 않고 허락하되 `git push` 만 막고, 편집 도구의 경로 검사에서 시스템 임시 폴더를 뺀다. 경로 검사를 끄는
# 깃발(`--allow-all-paths` · `--allow-all` · `--yolo`)과 `--add-dir` 은 싣지 않는다. 셸은 사용자 권한으로 도므로 고치기 레인의 울타리는 부모가
# 세운 격리 작업 자리와 봉투의 소유권이다(references/DESIGN.md)
COPILOT_WRITE = ['--disallow-temp-dir']
# 리뷰 모드(`--review`)의 대상 — 값 꼴과 리뷰어에게 줄 한 줄. 문장은 `codex exec review` 의 세 대상과 같은 뜻이다.
REVIEW_TARGET_RE = re.compile(r'uncommitted|(base|commit):([A-Za-z0-9._/@^~][A-Za-z0-9._/@^~-]*)')   # `-` 머리는 git 깃발이 된다
REVIEW_TARGETS = {'uncommitted': 'Review the uncommitted changes: staged, unstaged and untracked.',
                  'base': 'Review the changes this branch would merge into `{ref}` (diff against `git merge-base HEAD {ref}`).',
                  'commit': 'Review the changes introduced by commit `{ref}`.'}
DEFAULT_REVIEW_TARGET = 'uncommitted'  # 대상을 안 준 리뷰가 보는 것
# 리뷰 모드에서 프롬프트 앞에 얹는 머리 — 쪽마다 제 공식 리뷰를 부른다. Codex 는 리뷰 스킬을 이름으로, Copilot 은 `/review` 가
# 부르는 내장 에이전트(`code-review`)를 `task` 도구로
REVIEW_CALL = {'codex': '$review-agent ',
               'copilot': ('Use the task tool with agent_type "code-review" (your built-in review agent) for this review, and '
                           'answer with the findings exactly as that agent returns them. ')}
# Copilot 리뷰의 diff 안내 — 그 세션에는 셸이 없어 러너가 대상의 diff 를 미리 뽑아 파일로 준다(`review_diff`). 본 세션이 diff 를
# 줄여 옮기지 않게 그 경로를 리뷰 에이전트에 그대로 넘기라고 한다
REVIEW_DIFF_SAY = ('This session has no shell, so git cannot run here. The runner has already written the complete diff of that '
                   'target to `{path}`. Pass this exact path to the code-review agent (do not paste or summarise the diff '
                   'yourself) and have it read the diff with the view tool (in ranges if it is long) and the changed files in '
                   'the working directory. Findings cite line numbers of the changed files themselves (the new side of each '
                   'hunk, or the file as viewed), never line positions inside the diff file.')
# Copilot 리뷰 레인 — 읽기 레인 도구에 하위 에이전트(`REVIEW_GROUPS` — `task` · 그 답을 읽는 `read_agent`)만 더 보인다. 셸 · 편집 도구는 안
# 보이고, 하위 에이전트도 이 도구만 받는다(Copilot CLI 1.0.114 실측) — 리뷰어가 작업 자리를 고칠 길이 도구째 없다
REVIEW_AGENT_NAME = 'code-review'              # 끝 줄 `reviewer=` 가 찾는 하위 에이전트 이름(`subagent.completed` 의 `agentName`)
# 러너가 diff 를 뽑는 git — 페이저 · 바깥 diff 도구 · 글 바꾸기(textconv) · 파일 감시(fsmonitor)를 끄고, 색인을 다시 안 쓰고
# (`GIT_OPTIONAL_LOCKS`), 부분 클론이 객체를 받아 오지 않게 한다(`GIT_NO_LAZY_FETCH`). 파일 이름은 그대로(`core.quotePath`)
REVIEW_GIT = ['git', '--no-pager', '-c', 'core.quotePath=false', '-c', 'core.fsmonitor=false']
REVIEW_GIT_DIFF = ['--no-ext-diff', '--no-textconv', '--no-color']
REVIEW_GIT_ENV = {'GIT_OPTIONAL_LOCKS': '0', 'GIT_PAGER': 'cat', 'GIT_NO_LAZY_FETCH': '1', 'GIT_TERMINAL_PROMPT': '0'}
REVIEW_GIT_TIMEOUT_SEC = 300                   # 리뷰할 diff 를 뽑는 git 한 번의 시한(초)
REVIEW_DIFF_PREFIX = 'cc-bg-review-'           # diff 를 두는 이 실행만의 임시 폴더 — 작업 자리 밖이고 끝나면 지운다
# Copilot 은 세션의 임시 파일을 실행마다 비우고, 경로 검사에서 그 폴더를 빼기 위해 TEMP · TMP · TMPDIR 을 이 자리로 돌린다
COPILOT_WRITE_TMP_PREFIX = 'cc-bg-write-'
COPILOT_TEMP_VARS = ('TEMP', 'TMP', 'TMPDIR')
REVIEW_NOTHING = '리뷰할 변경이 없다 — 대상 `{target}` 의 diff 가 비어 Copilot 을 띄우지 않았다.'
# 저장된 로그인(gh 키링)보다 앞서는 환경변수 토큰 — 받는 Copilot 에는 걷는다(Copilot 권한이 없는 토큰이면 인증부터 깨진다 ·
# `COPILOT_GITHUB_TOKEN` 은 Copilot 에 쓰라고 둔 것이라 남긴다). 이것이 선 셸에서는 `gh auth login` 이 로그인을 안 받는다
# (`gh_login_dead_say`)
COPILOT_DROP_ENV = ('GH_TOKEN', 'GITHUB_TOKEN')
# Copilot 이 gh 로그인의 토큰으로 인증하다 진 꼴(GitHub 의 401) — 보관본 references/copilot-gh-login-401.stderr.txt 그대로다.
# 뒤는 판마다 갈려 앞머리를 문다
COPILOT_GH_LOGIN_DEAD = 'Failed to fetch GitHub CLI user login (401)'
GH_LOGIN_DEAD_SAY = ('Copilot 이 쓰는 gh 로그인이 무효가 됐다(대개 다른 기기에서 같은 범위로 gh 에 로그인한 탓이다) — '
                     '터미널에서 `gh auth login` 한 번이면 되살아난다')
GH_LOGIN_ENV_SAY = '(환경변수 토큰 {names} 이 선 셸에서는 gh 가 로그인을 안 받는다 — 그 변수를 비운 셸에서 친다)'


# 러너 넷이 함께 쓰는 바탕은 곁에 깔린 스킬 agent-envelope 의 `runner_common.py` 가 들고, 싣는 이름은 그 스킬의 `handout.py` 에
# 적힌다.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
import runner_common as common
from launch_options import ALL, NONE, Conditions, options
from runner_common import CREATE_NO_WINDOW, DEFAULT_TIMEOUT_SEC, STDERR_TAIL_CHARS, Refused

# 웹 검색의 자리 값 — 이름과 끄는 값은 바탕이 든다(조회가 같은 값을 읽어 고르는 자리에 찍는다)
KNOB_WEB_SEARCH = common.CODEX_WEB_SEARCH_ENV
WEB_SEARCH_MODES = (common.CODEX_WEB_OFF, 'cached', 'indexed', 'live')
DEFAULT_WEB_SEARCH = 'live'                       # 값이 없으면 실시간 검색


# 끝 줄의 칸 — (이름, 뜻). 끝 줄을 짓는 `footer_line` 과 `--help` 가 같이 읽고, 차례가 끝 줄의 차례다
FOOTER_FIELDS = (
    ('note', 'Copilot 이 쓰는 gh 로그인이 무효라 졌을 때만 — 그 말과 되살리는 명령(`gh auth login`)이 갈래 바로 뒤에 선다'),
    common.shared_field('rc', '받은 쪽 CLI 의 '),
    common.shared_field('elapsed'),
    common.shared_field('mode'),
    ('agent', '답한(마지막에 띄운) 쪽 — codex · copilot'),
    ('model', 'Codex 에 넘긴 모델 이름. 안 넘겼거나 Copilot 이면 `-`'),
    ('caller', '부른 쪽이 Copilot 이면 `copilot` — 그 쪽은 차례에서 빠져 있다(Copilot 이 부른 일을 Copilot 으로 되돌리지 않는다)'),
    ('failover', 'Codex 한도로 다음 쪽에 넘어온 자취 `<쪽>: <갈래>`(`;` 로 여럿) — 있을 때만'),
    common.shared_field('tokens', after='. Copilot 은 `in=- out=-`'),
    ('web', 'Codex 가 실제로 마친 웹 검색 수 — 0 이면 기억으로 낸 답이다. Copilot 은 `-`'),
    ('resume', '이어 묻기 값 `<쪽>:<id>` — 그쪽 대화 기록이 실제로 남았을 때만, 이을 때 함께 다시 줄 깃발이 있으면 `함께 …` 로 뒤에. 아니면 `-` 와 까닭'),
    common.shared_field('log'),
    ('reviewer', 'Copilot 리뷰에서만 — 내장 리뷰 에이전트(code-review)가 끝까지 돌았으면 `code-review`, 아니면 `-`(본 세션이 스스로 '
                 '답했다 — 도구 · 에이전트 이름이 바뀐 판일 수 있다). 리뷰할 변경이 없어 띄우지 않았으면 `none`'),
    common.shared_field('raw'),
)
# 작업 자리 밖 경로를 못 여는 쪽 — 러너가 붙인 파일(`--attach`)의 글을 프롬프트 앞에 싣는다. Copilot 은 경로 검사가 작업 자리와 임시
# 폴더만 연다(references/DESIGN.md)
FENCED = ('copilot',)
# 셸로 읽은 글이 깨지는 쪽 — 윈도의 Codex(PowerShell 이 내보내는 글이 깨진다 — references/DESIGN.md). 붙인 파일의 글을
# 머리말만 이 까닭으로 바꿔 싣고(`GARBLED_LEAD`), 프롬프트 머리에 글 파일을 읽는 길(`READ_SAY`)을 얹는다
GARBLED = ('codex',) if os.name == 'nt' else ()
# 받는 쪽이 읽는 글이라 영어다. 머리말은 공유 머리말(`common.ATTACH_LEAD`)을 갈음한다 — 그 까닭(작업 자리 밖을 못 연다)은 Codex 에
# 거짓이라, 남기면 붙이지 않은 바깥 경로를 못 연다고 여겨 안 읽는다
GARBLED_LEAD = ('The runner attached the files below so that you need not read them through the shell. Wherever the prompt or '
                'one of these files tells you to read one of these paths, read it here instead.')
READ_SAY = ('This host is Windows, where PowerShell garbles non-ASCII text: what it prints itself, and any program output '
            'you pipe or assign in it. Read text files with '
            '`python -X utf8 -c "import sys; print(open(sys.argv[1], encoding=\'utf-8-sig\').read())" \'<path>\'` '
            'instead of Get-Content, type or cat, and let it print straight out; to see only some lines, slice them inside '
            'Python, never with `| Select-Object`. If text you read or a command prints still comes out garbled, say so '
            'instead of quoting it.\n\n')


def conversation_home(agent):
    """그쪽 CLI 의 홈 — 자리 변수가 서 있으면 그것, 아니면 사용자 홈 아래 기본 자리."""
    var, default = STORE[agent][:2]
    return os.environ.get(var) or os.path.join(os.path.expanduser('~'), default)


def conversation_dir(agent):
    """그쪽 CLI 가 대화 기록을 두는 맨 위 폴더."""
    return os.path.join(conversation_home(agent), STORE[agent][2][0])


def conversation_path(agent, conv):
    """그쪽 대화 `conv` 의 실제 기록 절대 경로 — 남지 않았으면 None."""
    if not conv:
        return None
    home = conversation_home(agent)
    sub, name = STORE[agent][2:]
    matches = glob.glob(os.path.join(glob.escape(home), *sub, name.format(id=glob.escape(conv))))
    return os.path.abspath(matches[0]) if matches else None


def gh_login_dead_say(agent, status, reason, env):
    """끝 줄에 실을 「gh 로그인이 무효다」 말 — 해당이 없으면 빈 글. Copilot 이 실패로 끝났고 그 까닭(오류 이벤트 · stderr)에
    `COPILOT_GH_LOGIN_DEAD` 가 들 때만이다 — 답 본문은 안 본다(그 문구를 인용한 답이 성공으로 올 수 있다). `env` 에
    `COPILOT_DROP_ENV` 가 서 있으면 그 이름을 대고 그 셸에서는 로그인이 안 선다고 덧붙인다 — 값은 안 싣는다."""
    if agent != 'copilot' or status != 'failed' or COPILOT_GH_LOGIN_DEAD not in reason:
        return ''
    names = [k for k in COPILOT_DROP_ENV if env.get(k)]
    return GH_LOGIN_DEAD_SAY + (GH_LOGIN_ENV_SAY.format(names='·'.join(names)) if names else '')


def head(agent):
    """띄울 머리. 못 찾으면 None."""
    return common.npm_head(agent, NPM_PACKAGE[agent])


def read_knobs(env):
    """자리 값을 읽는다 — (값들, 틀린 까닭). 틀린 값이면 값들은 None 이다."""
    raw = env.get(KNOB_AGENTS, '').strip()
    agents = [x.strip() for x in raw.split(',')] if raw else list(AGENTS)
    if not all(agents) or any(x not in AGENTS for x in agents) or len(set(agents)) != len(agents):
        return None, f'{KNOB_AGENTS}={raw!r} — {" · ".join(AGENTS)} 가운데서 쉼표로 겹치지 않게'
    web = env.get(KNOB_WEB_SEARCH, '').strip() or DEFAULT_WEB_SEARCH
    if web not in WEB_SEARCH_MODES:
        return None, f'{KNOB_WEB_SEARCH}={web!r} — {" · ".join(WEB_SEARCH_MODES)} 가운데 하나'
    models = {}
    for key, knob in (('model', KNOB_MODEL), ('model_delegate', KNOB_MODEL_DELEGATE)):
        name = env.get(knob, '').strip()
        if model_problem(name):
            return None, f'{knob}={name!r} — {model_problem(name)}'
        models[key] = name
    return {'agents': agents, 'web_search': web, **models}, None


def model_problem(name):
    """Codex 에 줄 모델 이름이 틀린 까닭 — TOML 따옴표 안에 그대로 들어가 따옴표 · 공백을 막는다. 맞거나 빈 값이면 빈 글."""
    return '모델 이름에 따옴표 · 공백이 든다' if name and not MODEL_NAME_RE.fullmatch(name) else ''


def codex_model(knobs, given=''):
    """Codex 에 줄 모델 — 준 것(`--model`) · 맡기기 모델 · 기본 모델 가운데 처음 선 것. 다 없으면 빈 글(안 넘긴다)."""
    return given or knobs['model_delegate'] or knobs['model']


def codex_config(knobs, model=''):
    """자리 값과 레인의 압축 문턱(`knobs['compact']` — `codex_compact`)을 Codex 설정 덮어쓰기(`-c`)로 — 이어 묻기에도 같이 건다.
    `model` 은 `--model` 로 받은 이름이다."""
    out = ['-c', f'web_search="{knobs["web_search"]}"']
    chosen = codex_model(knobs, model)
    if chosen:
        out += ['-c', f'model="{chosen}"']
    if knobs.get('compact'):
        out += ['-c', f'{CODEX_COMPACT_KEY}={knobs["compact"]}']
    return out


def codex_settings(env):
    """그 홈(`CODEX_HOME` · 없으면 홈 아래)의 Codex 설정. 없거나 못 읽으면 빈 표."""
    if tomllib is None:
        return {}
    var, default_home = STORE['codex'][0], STORE['codex'][1]
    home = env.get(var) or os.path.join(os.path.expanduser('~'), default_home)
    try:
        with open(os.path.join(home, CODEX_CONFIG), encoding='utf-8-sig') as f:
            return tomllib.loads(f.read())
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}


def codex_compact(conf):
    """레인에 걸 Codex 자동 압축 문턱(토큰) 또는 None(안 건다). 설정(`codex_settings`)이 창을 레인 문턱
    (`common.LANE_COMPACT_TOKENS`)보다 크게 적었고 제 문턱이 없거나 그보다 클 때만 레인 문턱을 낸다. 창을 안 적은 설정은 Codex 가
    모델에 맞춰 창을 잡아 크기를 모르고, 창보다 큰 문턱은 압축이 안 걸려 레인이 창 끝에서 멈춘다."""
    lane = common.LANE_COMPACT_TOKENS
    window, limit = conf.get(CODEX_WINDOW_KEY), conf.get(CODEX_COMPACT_KEY)
    if not isinstance(window, int) or window <= lane:
        return None
    if isinstance(limit, int) and limit <= lane:
        return None
    return lane


def argv(agent, resume, knobs, write=False, model='', review=False):
    """머리 뒤에 붙일 인자 — 프롬프트는 안 싣는다(표준 입력). 이어 물을 때도 고치기 레인이면 `--write` 를 다시 준다.
    `model` 은 `--model` 로 받은 이름이고 Codex 에만 간다. `review` 면 Copilot 은 리뷰 레인 도구(`REVIEW_GROUPS`)로 뜬다.
    Codex 의 리뷰 모드는 읽기 레인 인자 그대로다 — 리뷰는 프롬프트 머리(`review_head`)가 부른다."""
    skills = knobs.get('skills')
    if agent == 'codex':
        tail = [*lane_options(agent, skills=skills, mcp=knobs.get('mcp', ())).args, *CODEX_ARGS, *codex_config(knobs, model)]
        if resume:
            return ['exec', 'resume', *tail, resume, '-']
        return ['exec', *tail, '-']
    if review:
        return [*lane_options(agent, review=True, skills=skills).args, *COPILOT_ARGS]
    return [*lane_options(agent, write, skills=skills).args, *COPILOT_ARGS, *(COPILOT_WRITE if write else []), *([f'--resume={resume}'] if resume else [])]


def lane_options(agent, write=False, review=False, skills=None, mcp=()):
    """이 레인에 거는 조건을 바탕(`launch_options`)이 옮긴 것. Codex 는 사용자 권한으로 띄우되 앱 · 플러그인 · MCP 를 끄고 승인을 `never` 로 박는다.
    `mcp` 는 Codex 에 이어 둔 MCP 의 이름들이다. `skills` 를 안 주면 Codex 는 제 스킬을 다 싣고 Copilot 은 스킬 도구가 없다."""
    if agent == 'codex':
        return options('codex', Conditions(fenced=True, mcp=False, skills=skills or ALL), mcp_names=mcp)
    more = ('skill',) if skills not in (None, NONE) else ()
    return options('copilot', Conditions(fenced=True, read=(), write=None if write else (), commands=None if write else (), banned=('push',) if write else (),
                                         skills=skills or ALL, tools=READ_GROUPS + (REVIEW_GROUPS if review else WRITE_GROUPS if write else ()) + more))


def review_head(agent, target, diff_path=None):
    """리뷰 모드에서 프롬프트 앞에 얹을 글 — 그 쪽의 공식 리뷰 부르기 + 대상 한 줄(+ Copilot 이면 러너가 뽑은 diff 의 자리).
    `target` 은 `REVIEW_TARGET_RE` 를 통과한 값이다."""
    kind, _, ref = target.partition(':')
    said = REVIEW_DIFF_SAY.format(path=diff_path) if diff_path else ''
    return f'{REVIEW_CALL[agent]}{REVIEW_TARGETS[kind].format(ref=ref)}{" " + said if said else ""}\n\n'


# 읽기 레인의 머리에 싣는 한 줄 — Codex 는 사용자 권한으로 뜨니, 읽기 레인이 안 고치는 것은 이 지시와 봉투가 든다
READ_ONLY_SAY = 'Read-only lane: do not edit or create files.\n\n'

def prompt_text(a, agent, diff_path=None):
    """그 쪽의 표준 입력에 실을 글 — 리뷰 모드면 그 쪽의 머리, 셸로 읽은 글이 깨지는 쪽(`GARBLED`)이면 글 파일을 읽는 길, 그 쪽에 실을
    붙인 파일의 글(`carried`), 그 뒤에 프롬프트(`run` 이 읽어 BOM 을 걷은 글 — 머리 뒤에 BOM 이 남으면 본문 첫 글자가 된다)."""
    head_text = review_head(agent, a.review, diff_path) if a.review else ''
    mode_text = READ_ONLY_SAY if agent == 'codex' and not a.write else ''
    return head_text + mode_text + (READ_SAY if agent in GARBLED else '') + carried(agent, a.attached) + a.prompt


def carried(agent, attached):
    """붙인 파일의 글(`common.attached_text` 의 것) 가운데 그 쪽에 실을 것 — 작업 자리 밖을 못 여는 쪽(`FENCED`)은 그대로, 셸로 읽은
    글이 깨지는 쪽(`GARBLED`)은 머리말을 `GARBLED_LEAD` 로 갈아, 그 밖의 쪽은 빈 글(경로를 스스로 연다)."""
    if agent in FENCED:
        return attached
    if agent in GARBLED:
        return attached.replace(common.ATTACH_LEAD, GARBLED_LEAD, 1)
    return ''


# ── Copilot 리뷰의 diff ─────────────────────────────────────────────────────────────────────────────────────────
def _git(cwd, *args, ok=(0,), quiet=False):
    """`REVIEW_GIT` 로 git 을 한 번 — (표준 출력 바이트, 진 까닭 글). 종료 코드가 `ok` 밖이면 까닭에 명령과 stderr 를 싣는다.
    `quiet` 면 stderr 의 `error:` · `fatal:` 줄도 진 것이다 — `diff --no-index` 는 못 읽은 파일도 1(「다르다」)로 끝낸다(줄끝
    바꿈 경고 같은 `warning:` 은 그대로 둔다)."""
    cmd = [*REVIEW_GIT, *args]
    try:
        # 표준 입력은 비워 준다 — 물려받은 파이프를 `hash-object --stdin` 이 끝없이 기다리지 않게. 훅이 물려준 저장소 변수는
        # 걷는다(`common.git_env`) — git 훅 안에서 불리면 `GIT_DIR` · `GIT_INDEX_FILE` 이 서 있어 `--cwd` 가 아닌 저장소를 뽑는다
        # (이 러너를 들여오는 검사가 커밋 게이트 안에서 돈다)
        done = subprocess.run(cmd, cwd=cwd, input=b'', capture_output=True, env={**common.git_env(), **REVIEW_GIT_ENV},
                              creationflags=CREATE_NO_WINDOW, timeout=REVIEW_GIT_TIMEOUT_SEC)
    except (OSError, subprocess.TimeoutExpired) as e:
        return b'', f'`git {" ".join(args)}` 을 못 돌렸다 — {e}'
    said_error = quiet and any(line.startswith((b'error:', b'fatal:')) for line in done.stderr.splitlines())
    if done.returncode not in ok or said_error:
        err = done.stderr.decode('utf-8', errors='replace').strip()[-STDERR_TAIL_CHARS:]
        return b'', f'`git {" ".join(args)}` 이 {done.returncode} 로 졌다 — {err}'
    return done.stdout, ''


def review_diff(cwd, target):
    """Copilot 리뷰에 줄 diff 를 뽑는다 — (바이트, 진 까닭). 대상마다 Codex 리뷰가 보는 것과 같은 변경 묶음이다:
      · uncommitted — HEAD(없으면 빈 트리)와 작업 트리의 차이(색인 · 작업 트리) + 추적 안 하는 파일 하나하나를 새 파일로
      · base:<가지> — `git merge-base HEAD <가지>` 와 작업 트리의 차이(Codex 의 기준 가지 리뷰가 시키는 `git diff <merge base>`)
      · commit:<sha> — 그 커밋이 들인 변경(병합 커밋은 첫 부모에 대어)
    git 은 작업 자리를 안 고치는 꼴로만 돈다(`REVIEW_GIT` · `REVIEW_GIT_DIFF` · `REVIEW_GIT_ENV`). 바이너리 파일은 「다르다」 한 줄이다.
    `--cwd` 가 저장소 안 아래 폴더여도 저장소 뿌리에서 뽑는다 — 경로가 다 뿌리 기준으로 서고 추적 안 하는 파일도 저장소 전체에서
    모인다. 추적 안 하는 저장소(`<이름>/`)는 이 저장소의 변경이 아니라 빼고, diff 끝에 뺀 이름을 한 줄로 적는다."""
    kind, _, ref = target.partition(':')
    top, bad = _git(cwd, 'rev-parse', '--show-toplevel')
    if bad:
        return b'', bad
    cwd = top.decode('utf-8', errors='surrogateescape').strip()
    if kind == 'commit':
        return _git(cwd, 'show', *REVIEW_GIT_DIFF, '--diff-merges=first-parent', '--format=fuller', ref, '--')
    if kind == 'base':
        base, bad = _git(cwd, 'merge-base', 'HEAD', ref)
        return (b'', bad) if bad else _git(cwd, 'diff', *REVIEW_GIT_DIFF, base.decode().strip(), '--')
    head, _ = _git(cwd, 'rev-parse', '--verify', '-q', 'HEAD^{commit}', ok=(0, 1))
    if not head.strip():   # 첫 커밋 전 — 빈 트리에 댄다(객체는 안 쓴다 — `-w` 없음)
        head, bad = _git(cwd, 'hash-object', '-t', 'tree', '--stdin')
        if bad:
            return b'', bad
    out, bad = _git(cwd, 'diff', *REVIEW_GIT_DIFF, head.decode().strip(), '--')
    if bad:
        return b'', bad
    names, bad = _git(cwd, 'ls-files', '--others', '--exclude-standard', '-z')
    if bad:
        return b'', bad
    parts, nested = [out], []
    for name in filter(None, names.decode('utf-8', errors='surrogateescape').split('\0')):
        if name.endswith('/'):
            nested.append(name)
            continue
        part, bad = _git(cwd, 'diff', '--no-index', *REVIEW_GIT_DIFF, '--', '/dev/null', name, ok=(0, 1), quiet=True)
        if bad:
            return b'', bad
        parts.append(part)
    if nested:
        parts.append(f'# untracked nested repositories left out of this diff: {", ".join(nested)}\n'.encode('utf-8'))
    return b''.join(parts), ''


def judge_codex(events, rc, err_text):
    """(갈래, 답, 이어 묻기 id, 까닭, 토큰, 웹 검색 수). 답은 마지막 agent_message 다 — 앞의 것은 중간 말이다."""
    answer, conv, failed, last_error, usage, searches = '', None, None, '', {}, 0
    for e in events:
        t = e.get('type')
        item = e.get('item') or {}
        if t == 'thread.started':
            conv = e.get('thread_id')
        elif t == 'item.completed' and item.get('type') == 'agent_message':
            answer = item.get('text') or ''
        elif t == 'item.completed' and item.get('type') == 'web_search':
            searches += 1   # 마친 것만 센다 — 같은 검색이 item.started 로 한 번 더 온다
        elif t == 'turn.failed':
            failed = (e.get('error') or {}).get('message') or ''
        elif t == 'error':
            # 다시 시도하는 중에도 찍힌다 — 그래서 이것만으로 실패를 판정하지 않는다
            last_error = e.get('message') or ''
        elif t == 'turn.completed':
            usage = e.get('usage') or {}
    reason = failed if failed is not None else last_error
    tokens = common.tokens_text(usage)
    if failed is not None or rc != 0:
        status = 'quota' if CODEX_QUOTA_RE.search(f'{reason}\n{err_text}') else 'failed'
    elif not answer.strip():
        status = 'empty'
    else:
        status = 'ok'
    return status, answer, conv, reason, tokens, searches


def judge_copilot(events, rc, err_text):
    """(갈래, 답, 이어 묻기 id, 까닭, 토큰, 웹 검색 수 — 안 센다). 답은 내용이 든 마지막 assistant.message 다."""
    answer, conv, error = '', None, None
    for e in events:
        t = e.get('type')
        d = e.get('data') or {}
        if t == 'assistant.message' and d.get('content'):
            answer = d['content']
        elif t == 'session.error':
            error = d
        elif t == 'result':
            conv = e.get('sessionId')
    reason = (error or {}).get('message') or ''
    if error is not None and error.get('errorType') in COPILOT_QUOTA_TYPES:
        status = 'quota'
    elif error is not None or rc != 0:
        status = 'failed'
    elif not answer.strip():
        status = 'empty'
    else:
        status = 'ok'
    return status, answer, conv, reason, common.tokens_text({}), None


JUDGE = {'codex': judge_codex, 'copilot': judge_copilot}


def agent_env(agent, write):
    """받는 쪽에 줄 환경과 Copilot 의 쓰기 실행 임시 폴더(없으면 None). Copilot 은 저장된 로그인보다 앞서는 환경변수 토큰을 걷는다.
    레인의 표지(`common.LANE_ENV`)를 싣는다 — 받는 쪽 세션의 우리 훅(셸 실수 문 · 리뷰 지적 알림)이 그 값으로 레인을 안다. Copilot 에는
    레인의 압축 비율(`COPILOT_COMPACT_ENV`)을 싣는다 — 이미 선 값은 사람이 고른 것이라 둔다."""
    env = {k: v for k, v in os.environ.items() if not (agent == 'copilot' and k in COPILOT_DROP_ENV)}
    env[common.LANE_ENV] = '1'
    if agent == 'copilot':
        env.setdefault(COPILOT_COMPACT_ENV, f'{common.LANE_COMPACT_TOKENS / COPILOT_LANE_WINDOW:g}')
    tmp = tempfile.mkdtemp(prefix=COPILOT_WRITE_TMP_PREFIX) if agent == 'copilot' and write else None
    if tmp:
        env.update({k: tmp for k in COPILOT_TEMP_VARS})
    return env, tmp


def review_diff_file(cwd, target):
    """Copilot 리뷰에 줄 diff 를 작업 자리 밖 이 실행만의 폴더에 뽑아 둔다 → (폴더, diff 파일, 상태). 상태는 뽑았으면 None, 리뷰할
    변경이 없으면 'empty', git 이 졌으면 그 까닭이다(그 둘은 폴더 · 파일이 None). 그 세션에는 셸이 없어 러너가 미리 뽑는다."""
    diff, bad = review_diff(cwd, target)
    if bad:
        return None, None, bad
    if b'diff --git' not in diff:
        return None, None, 'empty'
    # Copilot 이 읽게 두는 시스템 임시 폴더에 둔다 — 윈도의 Node 는 TEMP · TMP 를, 파이썬은 TMPDIR 을 먼저 본다
    temp_root = (os.environ.get('TEMP') or os.environ.get('TMP')) if os.name == 'nt' else None
    diff_dir = tempfile.mkdtemp(prefix=REVIEW_DIFF_PREFIX, dir=temp_root or None)
    diff_path = os.path.join(diff_dir, 'review.diff')
    with open(diff_path, 'wb') as f:
        f.write(diff)
    return diff_dir, diff_path, None


def reviewer_ran(events):
    """끝 줄 reviewer= — 내장 리뷰 에이전트가 끝까지 돌았으면 `REVIEW_AGENT_NAME`, 아니면 `-`(본 세션이 스스로 답했다)."""
    done = any(e.get('type') == 'subagent.completed' and (e.get('data') or {}).get('agentName') == REVIEW_AGENT_NAME for e in events)
    return REVIEW_AGENT_NAME if done else '-'


def run_once(agent, cmd_head, a, resume):
    """한 쪽을 한 번 띄워 끝까지 지켜본다. 돌려주는 것 — (갈래, 종료 코드, 답, id, 까닭, 토큰, 웹 검색 수, 날 출력 경로, 리뷰어).
    리뷰어는 Copilot 리뷰에서만 선다 — 내장 리뷰 에이전트가 끝까지 돌았으면 `REVIEW_AGENT_NAME`, 아니면 `-`, 리뷰할 변경이 없어 안
    띄웠으면 `none`. 그 밖은 None."""
    raw_path, err_path = f'{a.out}.{agent}.jsonl', f'{a.out}.{agent}{common.ERR_EXT}'
    review = agent == 'copilot' and bool(a.review)
    diff_dir = diff_path = None
    if review:
        diff_dir, diff_path, bad = review_diff_file(a.cwd, a.review)
        if bad == 'empty':   # 리뷰할 변경이 없다 — 띄우지 않는다(빈 대상에 요청을 쓰지 않는다)
            return 'ok', None, REVIEW_NOTHING.format(target=a.review), None, '', common.tokens_text({}), None, None, 'none'
        if bad:
            return 'failed', None, '', None, f'리뷰 대상을 못 뽑았다 — {bad}', common.tokens_text({}), None, None, None
    env, tmp = agent_env(agent, a.write)
    try:
        waited, rc, err_text = common.watch(cmd_head + argv(agent, resume, a.knobs, a.write, a.model, review), a.cwd, env,
                                            raw_path, err_path, a.timeout, stdin_text=prompt_text(a, agent, diff_path))
    finally:
        for d in (tmp, diff_dir):
            if d:
                shutil.rmtree(d, ignore_errors=True)
    if waited == 'spawn':
        return 'spawn', None, '', None, err_text, common.tokens_text({}), None, raw_path, None
    events = common.read_jsonl(raw_path)
    judged, answer, conv, reason, tokens, searches = JUDGE[agent](events, rc, err_text)
    reviewer = reviewer_ran(events) if review else None
    status = waited or judged
    reason = common.wrap_up(status, reason, err_text, raw_path, err_path)
    return status, rc, answer, conv, reason, tokens, searches, raw_path, reviewer


def build_parser():
    ap = common.base_parser('Codex 에게 일을 맡기고(한도가 차면 자리 값이 허락할 때 Copilot 이 받는다), 답과 끝 줄을 --out 파일로 받는다.',
                            '띄울 작업 자리 — 없는 폴더면 안 띄운다. --write 가 고치는 범위이기도 하다',
                            '그 글은 작업 자리 밖을 못 여는 Copilot 과 셸로 읽은 한국어가 깨지는 윈도의 Codex 에게 프롬프트 앞에 '
                            '싣는다 — 그 밖의 Codex 는 경로를 스스로 연다')
    common.skills_option(ap)
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT_SEC, metavar='SEC',
                    help=f'한 쪽을 한 번 띄우는 시간 한도(초). 기본 {DEFAULT_TIMEOUT_SEC}')
    ap.add_argument('--agent', choices=AGENTS, help='처음부터 이 쪽에 맡긴다(안 주면 차례대로). 차례에 없는 쪽은 안 띄운다')
    ap.add_argument('--resume', metavar='AGENT:ID', help='이어 묻기 — 끝 줄 resume= 의 값을 그대로(<쪽>:<id>)')
    ap.add_argument('--write', action='store_true', help='고치기 레인 — 작업 자리 안만 고친다(아래 「모드」)')
    ap.add_argument('--model', default='', metavar='NAME',
                    help='이 실행의 Codex 모델 — 빈 값은 안 준 것(자리 값이 고른다). Copilot 에는 안 간다')
    ap.add_argument('--review', nargs='?', const=DEFAULT_REVIEW_TARGET, metavar='TARGET',
                    help=f'리뷰 모드 — 대상은 {DEFAULT_REVIEW_TARGET}(기본) · base:<가지> · commit:<sha>')   # 대상은 `REVIEW_TARGET_RE`
    return ap


def help_epilog():
    """`--help` 의 아래쪽 — 모드 · 차례 · 자리 값 · 끝 줄 · 이어 묻기 · 프롬프트 파일 · 종료 코드. 끝 줄 칸은 `FOOTER_FIELDS` 에서,
    종료 코드는 `EXIT` 에서 짓는다."""
    return '\n'.join([
        '모드(끝 줄 mode= 에 적힌다):',
        '  read(기본)       읽기만 한다. Codex 는 사용자 권한 + 승인 never, 앱 · 플러그인 · MCP 를 끄고 띄운다. Copilot 은 읽기 · 웹 읽기 도구만 보인다.',
        '  --write          고치기 레인 — 작업 자리(--cwd) 안만 고친다. Codex 도 사용자 권한으로 뜨며 작업 자리는 봉투의 소유권이 울타리다.',
        '                   Copilot 도 편집 · 셸 도구 + 쓰기 · 셸 허락(`git push` 만 막고 임시 폴더를 뺀다)으로 뜨며 격리 작업 자리와 봉투의 소유권이 울타리다. 이어 물을 때도 다시 준다(안 주면 읽기 레인으로 이어진다).',
        '  --review [대상]  리뷰 — 받는 차례는 읽기 레인과 같다. 쪽마다 제 공식 리뷰를 프롬프트 머리로 부른다: Codex 는 사용자 권한으로',
        '                   리뷰를 실행하고 파일 편집 금지 지시도 싣는다. Copilot 은 내장 리뷰 에이전트(code-review)를 부른다:',
        '                   읽기 레인 도구에 task · read_agent 만 더한다(셸 · 편집 도구 없음).',
        '                   Copilot 에는 러너가 대상의 diff 를 작업 자리 밖 임시 파일로 뽑아 그 자리를 준다. diff 가 비면 안 띄우고',
        '                   답 파일에 그 말을 쓴다(ok · reviewer=none). 끝 줄 reviewer= 가 내장 에이전트가 정말 돌았나를 적는다.',
        f'                   대상은 {DEFAULT_REVIEW_TARGET}(기본) · base:<가지> · commit:<sha>. --write · --resume 과 같이 못 준다(`usage`).',
        '',
        f'차례: 자리 값 {KNOB_AGENTS} 가 정한다(없으면 {" → ".join(AGENTS)}). 차례에 없는 쪽은 --agent · --resume 으로도 안 띄운다(`usage`).',
        '  Codex 가 한도(사용 한도 · 할당량 · 용량 초과)면 다음 쪽이 받고, 그 밖의 실패 · 시간 초과는 그 자리에서 멈춘다.',
        f'  Copilot 세션이 부른 러너(환경변수 {COPILOT_CALLER_ENV} 가 선 셸)는 차례에서 copilot 이 빠진다 — Codex 한도는 Codex 의 실패로 끝나고,',
        '  --agent copilot · --resume copilot:<id> 는 띄우기 전에 `usage` 다. 끝 줄 caller=copilot 이 그 자국이다.',
        '',
        '자리 값(환경변수 — 설치기가 자리마다 심고, 없으면 기본):',
        f'  {KNOB_AGENTS:<27}차례이자 쓸 수 있는 쪽(쉼표)',
        f'  {KNOB_WEB_SEARCH:<27}Codex web_search — {" · ".join(WEB_SEARCH_MODES)}(기본 {DEFAULT_WEB_SEARCH})',
        f'  {KNOB_MODEL_DELEGATE:<27}맡기기 모델(깊은 판단) — --model 이 없으면 이것을 먼저 쓴다',
        f'  {KNOB_MODEL:<27}기본 모델(심부름) — 맡기기 모델이 없을 때 쓴다. 값이 틀리면 그 이름을 대고 `usage` 로 멈춘다',
        '',
        *common.footer_help(FOOTER, FOOTER_FIELDS),
        '',
        '이어 묻기: 끝 줄 `resume=<쪽>:<id>` 의 값을 그대로 --resume 으로 준다 — 그 대화가 있는 쪽에서 잇는다. 칸 뒤의 `함께 …` 깃발',
        '  (--model · --write)도 그대로 다시 준다 — 빠뜨리면 맡기기 모델 · 읽기 레인으로 잇는다.',
        '  `resume=-` 는 대화 기록이 안 남았다는 뜻이다 — 새로 맡긴다.',
        '',
        *common.prompt_help(),
        '',
        *common.exit_table(EXIT, STATUS_WORDS),
    ]) + '\n'


def check_args(a):
    """이 러너의 인자 꼴 — 자리 값과 Codex 레인의 압축 문턱 · 실을 스킬(`a.knobs` 에 둔다) · 모델 이름 · 리뷰 모드 인자. 틀리면 Refused."""
    a.knobs, bad = read_knobs(os.environ)
    if bad:
        raise Refused(f'자리 값이 틀렸다 — {bad}')
    conf = codex_settings(os.environ)
    a.knobs['compact'], a.knobs['mcp'] = codex_compact(conf), tuple(conf.get(CODEX_MCP_KEY) or ())
    a.model, a.knobs['skills'] = a.model.strip(), common.skills_asked(a.skills, a.prompt)
    if model_problem(a.model):
        raise Refused(f'--model {a.model!r} — {model_problem(a.model)}')
    if a.review is not None:
        if not REVIEW_TARGET_RE.fullmatch(a.review):
            raise Refused(f'--review {a.review!r} — uncommitted · base:<가지> · commit:<sha> 가운데 하나')
        if a.write or a.resume:
            raise Refused('--review 는 --write · --resume 과 같이 못 준다 — 리뷰는 읽기만 하는 새 대화다')


def turn_order(a, caller_copilot):
    """띄울 차례와 이어 물을 id → (차례, id 또는 None). 이어 묻기면 그 대화가 있는 쪽 하나(다른 쪽으로 넘기면 앞 맥락이 없다),
    `--agent` 면 그 쪽 하나, 아니면 자리 값의 차례다. 부른 쪽이 Copilot 이면 Copilot 은 차례에서 빠진다. 손으로 고른 쪽이 차례
    밖이면 Refused — 부른 쪽이 Copilot 이라서인지 자리 값이 안 쓰는 쪽이라서인지 까닭을 갈라 댄다."""
    allowed = [x for x in a.knobs['agents'] if not (caller_copilot and x == 'copilot')]
    resume = None
    if a.resume:
        agent, _, resume = a.resume.partition(':')
        if agent not in AGENTS or not resume:
            raise Refused(f'--resume 은 `<쪽>:<id>` 꼴이다 — 쪽은 {" · ".join(AGENTS)}')
        order = [agent]
    else:
        order = [a.agent] if a.agent else allowed
    if caller_copilot and ('copilot' in order or not order):
        raise Refused(CALLER_COPILOT_SAY)
    if any(x not in allowed for x in order):
        raise Refused(f'이 자리에서 안 쓰는 쪽이다 — {KNOB_AGENTS}={",".join(allowed)}')
    return order, resume


def agent_loop(order, a, resume):
    """차례대로 띄운다 — 머리가 없거나 못 띄우면 다음 쪽, 한도면 다음 쪽, 그 밖의 갈래나 마지막 쪽이면 멈춘다 → (한 판 —
    (쪽,) + `run_once` 의 것 · 띄운 쪽이 없으면 None, 넘어온 자취)."""
    tried, ran = [], None
    for agent in order:
        cmd_head = head(agent)
        if cmd_head is None:
            tried.append((agent, '없음'))
            continue
        ran = (agent,) + run_once(agent, cmd_head, a, resume)
        status = ran[1]
        if status == 'spawn':
            tried.append((agent, f'못 띄움({ran[5]})'))
            ran = None
            continue
        if status != 'quota' or agent == order[-1]:
            break
        tried.append((agent, status))
    return ran, tried


def again_flags(write, model):
    """이어 물을 때 함께 다시 줄 깃발 — 이을 때 안 주면 맡기기 모델 · 읽기 레인으로 잇는다. 끝 줄 `model=` 이 `-` 면 모델은 안 준다."""
    return [*(['--model', model] if model and model != '-' else []), *(['--write'] if write else [])]


def footer_cells(a, ran, facts, tried, caller_copilot):
    """끝 줄 칸의 글 — 인자 · 한 판(`agent_loop` 의 것) · 그 판에서 셈한 것(`facts` — elapsed · model · said)과
    넘어온 자취에서 짓는다."""
    agent, status, rc, answer, conv, reason, tokens, searches, raw_path, reviewer = ran
    elapsed, model, said = (facts[k] for k in ('elapsed', 'model', 'said'))
    log = conversation_path(agent, conv)
    # 띄우기 전에 진 갈래(리뷰 대상 뽑기)는 날 출력이 없다(None)
    cells = {**common.shared_cells(rc, elapsed, tokens, raw_path if status != 'ok' else None, log),
             'mode': common.mode_cell(a.write, a.review is not None), 'agent': f'agent={agent}',
             'model': f'model={model}', 'web': f'web={"-" if searches is None else searches}',
             'resume': common.resume_cell('resume', conv and f'{agent}:{conv}', log, conv and conversation_dir(agent), RECEIVER,
                                          again_flags(a.write, model))}
    if reviewer:
        cells['reviewer'] = f'reviewer={reviewer}'
    if said:
        cells['note'] = said
    if caller_copilot:
        cells['caller'] = 'caller=copilot'
    if tried:
        cells['failover'] = f'failover={common.trail(tried)}'
    return cells


def run(a):
    check_args(a)
    caller_copilot = bool(os.environ.get(COPILOT_CALLER_ENV))
    order, resume = turn_order(a, caller_copilot)
    if cannot := [say for agent in order for say in lane_options(agent, a.write, a.review is not None, a.knobs['skills']).unheld]:
        raise Refused(' · '.join(cannot))
    started = time.monotonic()
    ran, tried = agent_loop(order, a, resume)
    elapsed = int(time.monotonic() - started)
    if ran is None:
        raise Refused(f'띄울 쪽이 없다 — {common.trail(tried)}')
    agent, status, answer, reason = ran[0], ran[1], ran[3], ran[5]
    facts = {'elapsed': elapsed, 'model': (codex_model(a.knobs, a.model) or '-') if agent == 'codex' else '-',
             'said': gh_login_dead_say(agent, status, reason, os.environ)}
    footer = common.footer_line(FOOTER, FOOTER_FIELDS, status, footer_cells(a, ran, facts, tried, caller_copilot))
    common.write_answer(a.out, status, answer, footer, reason)
    return EXIT[status]


def main():
    return common.main(build_parser, help_epilog, run, FOOTER, EXIT)


if __name__ == '__main__':
    sys.exit(main())
