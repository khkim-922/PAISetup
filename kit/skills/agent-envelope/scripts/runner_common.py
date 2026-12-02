"""맡기기 러너 넷(agy-background · codex-copilot-background · claude-background · claude-lane)이 함께 쓰는 바탕 — 러너마다 같은 사실을
한 번 셈하는 자리다: 같이 받는 인자와 그 약속(프롬프트 파일 · 작업 자리 · 붙인 파일) · 부르는 법이 틀린 판의 끝 줄 · 띄울 머리
찾기(npm 셔틀) · 띄워 기다리기 · 날 출력 풀기 · Claude CLI 의 결과 꼴 · 답 파일 쓰기 · 끝 줄과 함께 쓰는 칸 · 도움말의 함께 쓰는
문단 · git 에 줄 환경 · stderr 곁 파일의 확장자 · agy 의 사용자 에이전트 자리. 띄우는 명령 · 그 러너만의 갈래 · 끝 줄의 칸 표 · 종료 코드 표는 러너가 든다. 러너가 여기서 싣는 이름은 곁의
``handout.py`` 한 자리에 적힌다.

부르는 꼴 — 러너는 스킬 홈에 이 스킬과 나란히 깔린다::

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
    import runner_common as common
    common.main(build_parser, help_epilog, run, FOOTER, EXIT)

`run(a)` 는 가른 인자에 프롬프트 글(`a.prompt`)과 붙인 파일 글(`a.attached`)이 선 채로 불린다. 부르는 법이 틀렸으면 `Refused(까닭)`
를, 띄우기 전에 다른 갈래로 멈추면 `Halt(갈래, 까닭)` 를 올린다 — 한 판(`main`)이 그 까닭을 답 파일의 칸 없는 끝 줄로 남긴다.

러너가 도는 동안 부른 Claude 대화가 식지 않게, 요청이 루프백 프록시를 지나는 자리에서는 그 프록시에 「이 세션(의 이 레인)이
나를 기다린다」를 알린다(`waiting_notice`). 프록시가 없거나 답이 없으면 아무 일도 없다.
"""
import argparse
import codecs
import contextlib
import functools
import glob
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from urllib.parse import urlsplit

CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
DEFAULT_TIMEOUT_SEC = 1800      # 기본 한도 — 짧은 일도 그대로 둔다(끝나는 대로 돌아온다)
POLL_SEC = 2                    # 받는 쪽이 끝났나 보는 간격
STDERR_TAIL_CHARS = 2000        # 실패 때 답 파일에 옮기는 stderr 꼬리
# stderr 곁 파일의 확장자 — 러너가 답 파일 이름과 제 머리 뒤에 붙인다. .md 로 둔다 — 회사 PC 의 Fasoo 가 .txt 를 감싸 러너가
# 제 꼬리를 못 읽는다(.md · .json 은 평문으로 남는다)
ERR_EXT = '.stderr.md'
SHIM_EXT = ('.cmd', '.bat')     # npm 이 윈도에 까는 실행 껍데기 — 그것이 부르는 것을 바로 띄운다(`npm_head`)
JS_EXT = ('.js', '.mjs', '.cjs')
# ── Claude CLI ── 받는 쪽이 Claude CLI 인 러너(claude-background · claude-lane)가 같이 쓰는 그 CLI 의 사실
CLAUDE_BIN = 'claude'
CLAUDE_NPM_PACKAGE = ('@anthropic-ai', 'claude-code')   # 셔틀(`.cmd`)이 부르는 꾸러미 — 띄울 것은 그 `package.json` 의 `bin`(`npm_head`)
# 부른 쪽 Claude 세션의 표지 — 남으면 받는 쪽이 그 대화 id 를 이어 쓴다(리모트 세션은 `CLAUDE_CODE_REMOTE_SESSION_ID` 까지 걷어야 새 id 가 선다)
CLAUDE_DROP_ENV = ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_CODE_REMOTE_SESSION_ID')
# 한도 · 과부하의 꼴 — 결과의 `api_error_status`(429 · 529)나 문구. 다른 실패와 갈라야 「잠시 뒤 다시」와 「고칠 것」이 갈린다
CLAUDE_QUOTA_STATUS = (429, 529)
CLAUDE_QUOTA_RE = re.compile(r'usage limit|rate[_ ]limit|overloaded|\b429\b|\b529\b', re.I)
CLAUDE_MODEL_RE = re.compile(r'[A-Za-z0-9._:/\[\]-]+')   # `--model` 값의 꼴 — 따옴표 · 공백을 막는다
# 프롬프트를 표준 입력으로 받아 날 출력을 한 줄에 JSON 하나로 내게 하는 깃발 — `claude_result` 가 읽는 꼴이 이 깃발에 매인다
CLAUDE_STREAM_ARGS = ('-p', '--output-format', 'stream-json', '--verbose')
# ── agy ── 사용자 에이전트 자리(홈 아래) — 설치가 리뷰 에이전트를 여기 둔다. 맡길 곳 조회와 agy 러너의 API 홈이 같이 읽는다
AGY_AGENTS = ('.gemini', 'config', 'agents')
# ── 끝 줄 ── 러너 넷이 함께 쓰는 칸의 뜻 — 칸 표(`FOOTER_FIELDS`)는 러너가 들고 이 칸들의 줄만 `shared_field` 로 받는다. 칸의 글은
# `shared_cells` 가 짓는다
SHARED_FIELDS = {'rc': '종료 코드', 'elapsed': '걸린 시간 — `<N>s` 꼴(초)', 'tokens': '`tokens in=<N> out=<N>` — 입력 · 출력 토큰',
                 'raw': '날 출력(jsonl) 파일 경로 — 답이 안 온 갈래에서만',
                 'log': '받는 쪽의 대화 기록 절대 경로 — 기록이 남았을 때만'}
FIELD_COLUMN_MIN = 9            # `--help` 의 칸 표에서 이름 칸의 너비 — 가장 긴 이름 + 1 이 이보다 크면 그쪽
PROMPT_VIA_STDIN = '표준 입력으로 넘긴다(길이 한도 없음)'   # 프롬프트가 받는 쪽에 가는 길 — `--help` 의 「프롬프트 파일」 문단이 읽는다
# 이어 묻기 값을 못 싣는 까닭 — `{who}` 는 받는 쪽의 이름, `{where}` 는 그 대화가 남았어야 할 자리
NO_RESUME = ('이어 묻기 못 함 — 대화 기록이 안 남았다({where} 에 이 대화가 없다). {who} 제 홈에 못 쓰는 자리'
             '(맡긴 쪽의 샌드박스)에서 돌았거나 대화가 서기 전에 멈췄다')
# ── 붙인 파일 ── 받는 쪽이 읽는 글이라 영어다. 파일마다 절대 경로를 단 덩어리로 프롬프트 앞에 선다
ATTACH_LEAD = ('The runner attached the files below because this session cannot open paths outside its work directory. '
               'Wherever the prompt or one of these files tells you to read one of these paths, read it here instead.')
ATTACH_OPEN, ATTACH_CLOSE = '===== BEGIN ATTACHED FILE: {path} =====', '===== END ATTACHED FILE: {path} ====='
# `--attach` 의 도움말 — 앞은 러너 넷이 같고, 뒤(누구에게 싣나)는 러너가 준다. 작업 자리 밖 경로를 스스로 여는 받는 쪽만 받는 러너는
# 기본 말을 쓴다
ATTACH_HELP = '붙일 파일 — 여럿 줄 수 있고, 프롬프트 파일과 같은 인코딩만 받는다(못 읽으면 띄우기 전에 usage).'
ATTACH_NOT_CARRIED = '이 러너의 받는 쪽은 작업 자리 밖 경로도 스스로 열어 안 싣는다 — 프롬프트에 경로만 두면 된다'
# ── git ── 훅이 자식에게 물려주는 저장소 변수 — 남겨 두면 git 이 받은 자리가 아니라 훅을 돌린 저장소를 읽고 고친다. 이름은 git 이
# 댄다(`git rev-parse --local-env-vars`). git 이 못 대면 이 목록으로 걷는다
GIT_LOCAL_VARS = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                  'GIT_COMMON_DIR', 'GIT_PREFIX', 'GIT_IMPLICIT_WORK_TREE', 'GIT_CONFIG_PARAMETERS', 'GIT_NAMESPACE')
GIT_ASK_TIMEOUT_SEC = 20
# 하네스와 셸 레인 러너가 레인의 작업 트리를 세우는 자리 — 본 사본 뿌리 기준. 저장소가 무시하고, 거두기는 본 사본의 변경을 셀 때 뺀다
HARNESS_TREES = ('.claude', 'worktrees')
# 프롬프트 파일이 받는 인코딩 — `decode_prompt` 가 받는 것과 같은 말이고 거절 사유 · `--help` 가 이 글을 읽는다
PROMPT_ENCODINGS = 'UTF-8(BOM 은 있어도 없어도) · UTF-16 LE/BE(BOM 이 있어야)'
# 답 파일의 인코딩 — 윈도는 BOM 을 단다(PowerShell 5.1 `Get-Content` 는 BOM 없는 파일을 ANSI 로 읽어 한글 · `·` 를 깨뜨린다).
# 다른 OS 는 BOM 없이 둔다 — 첫 줄을 끝 줄 머리(`^[…-bg]`)로 찾는 손을 BOM 이 헛짚게 한다
ANSWER_ENCODING = 'utf-8-sig' if os.name == 'nt' else 'utf-8'
# ── 기다리는 대화 알리기 ── 부른 Claude 의 Bash 가 자식에게 주는 환경에서 읽는다 — 세션 번호는 메인 · 레인이 같이 받고,
# 레인 번호는 어느 환경 값에도 없다. 요청이 지나는 길은 Claude Code 와 같은 `ANTHROPIC_BASE_URL`
SESSION_ENV = 'CLAUDE_CODE_SESSION_ID'
BASE_URL_ENV = 'ANTHROPIC_BASE_URL'
CONFIG_DIR_ENV = 'CLAUDE_CONFIG_DIR'
LOOPBACK_HOSTS = ('127.0.0.1', 'localhost', '::1')
WAIT_PATH = '/runner-wait'      # 프록시의 로컬 문 — 상류로 안 넘긴다. 옛 프록시는 403 으로 답해 아무 일도 없다
WAIT_EVERY_SEC = 60             # 알리는 간격 — 프록시의 데우기 간격(270초)보다 짧으면 러너가 도는 동안 횟수가 안 찬다
WAIT_TIMEOUT_SEC = 0.5          # 알림 한 번의 끝 — 곁 스레드에서만 기다려 러너를 안 늦춘다
# 부른 레인 찾기 — 그 세션의 레인 기록(`projects/*/<세션>/subagents/agent-<레인>.jsonl`, 이어 묻기 값 훅과 같은 자리)에서
# 끝 조각만 읽는다. 러너를 띄운 도구 호출은 기록의 끝에 있다
LANE_TAIL_BYTES = 262144
SESSION_RE = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
LANE_FILE_RE = re.compile(r'agent-([A-Za-z0-9_-]{1,128})\.jsonl')
# 부른 레인을 찾는 판 수 — 러너를 띄운 호출은 러너가 뜰 때 이미 기록에 있다. 못 찾으면 그 뒤로는 메인만 알린다
LANE_SCANS = 2


def write(path, text):
    """답 파일을 쓴다 — 인코딩은 `ANSWER_ENCODING`."""
    with open(path, 'w', encoding=ANSWER_ENCODING) as f:
        f.write(text)


class Usage(Exception):
    """인자를 못 갈랐다. argparse 는 그 말을 stderr 에 찍고 끝내지만 부른 쪽은 답 파일만 읽는다 — 답 파일에 옮긴다."""


class Halt(Exception):
    """띄우기 전에, 또는 띄우지 못해 멈췄다 — (갈래, 까닭). 러너의 어느 조각이 올리든 한 판(`main`)이 답 파일의 끝 줄
    `<footer> <갈래> · <까닭>` 로 남기고 그 갈래의 종료 코드로 끝낸다."""

    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


class Refused(Halt):
    """부르는 법이 틀렸다 — 글이 그 까닭이고 갈래는 `usage` 다."""

    def __init__(self, reason):
        super().__init__('usage', reason)


class Parser(argparse.ArgumentParser):
    shared_args = False   # `base_parser` 가 켠다 — 켜면 한 판이 같이 받는 인자의 약속을 본다(`common_args`)
    cwd_is_dir = False    # `--cwd` 가 있는 폴더여야 하나 — 그 자리에서 바로 띄우는 러너가 켠다

    def error(self, message):
        raise Usage(message)


class HelpFormat(argparse.RawDescriptionHelpFormatter):
    """`--help` 의 꼴 — 폭만 넓혀 플래그마다 한 줄에 둔다(아래쪽 절은 러너의 `help_epilog` 가 짠 그대로 간다)."""

    def __init__(self, prog):
        super().__init__(prog, max_help_position=26, width=140)


def out_arg(args):
    """인자를 못 갈랐을 때 답 파일 자리 — `--out <경로>` · `--out=<경로>` 만 찾는다. 없으면 None."""
    for i, x in enumerate(args):
        if x == '--out' and i + 1 < len(args):
            return args[i + 1]
        if x.startswith('--out='):
            return x[len('--out='):]
    return None


def decode_prompt(raw):
    """프롬프트 파일 바이트 → 글. 받는 인코딩은 `PROMPT_ENCODINGS` — 그 밖이면 UnicodeDecodeError. BOM 은 걷힌다.
    글에 NUL 이 있어도 거절한다: BOM 없는 UTF-16 · BOM 있는 UTF-32 는 UTF-8 로도 읽혀 NUL 이 낀 채 받는 쪽으로 간다."""
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = raw.decode('utf-16')
    else:
        text = raw.decode('utf-8-sig')
    if '\x00' in text:
        raise UnicodeDecodeError('utf-8', raw, 0, len(raw), 'NUL 문자가 든다')
    return text


def read_prompt(path, what='프롬프트 파일'):
    """프롬프트 파일 → (글, None), 못 넘기면 (None, 까닭). 받는 쪽은 프롬프트를 UTF-8 로 받는다 — PowerShell 5.1 의
    `Set-Content` 기본값(ANSI)으로 쓴 파일은 글자가 깨진 채 넘어가 답이 조용히 틀어진다. 그래서 `decode_prompt` 가 받는
    인코딩만 넘기고, 러너는 이 글을 UTF-8 로 옮겨 넘긴다(파일을 다시 안 읽는다). `what` 은 까닭에 설 그 파일의 이름이다 — 붙인
    파일도 같은 규칙으로 읽는다."""
    if not os.path.isfile(path):
        return None, f'{what}이 없다 — {path}'
    try:
        with open(path, 'rb') as f:
            return decode_prompt(f.read()), None
    except OSError as e:
        return None, f'{what}을 못 읽었다 — {e}'
    except UnicodeDecodeError:
        return None, (f'{what}이 받는 인코딩이 아니다 — {PROMPT_ENCODINGS} 만 받는다. '
                      f'PowerShell 5.1 이면 `Set-Content -Encoding utf8` 로 쓴다: {path}')


def base_parser(description, cwd_help, attach_note=ATTACH_NOT_CARRIED, cwd_is_dir=True):
    """러너 넷이 같이 받는 인자 다섯(`-h` · `--prompt-file` · `--out` · `--cwd` · `--attach`)을 단 인자 가르개 — 나머지 인자는 러너가
    제 차례로 잇는다(`--timeout` 도 러너마다 뜻 · 자리가 달라 러너가 단다). `attach_note` 는 그 러너가 붙인 파일을 누구에게 싣나를
    말한다. `cwd_is_dir` 가 거짓이면 `--cwd` 가 폴더인지는 러너가 제 물음으로 본다."""
    ap = Parser(add_help=False, formatter_class=HelpFormat, description=description)
    ap.shared_args, ap.cwd_is_dir = True, cwd_is_dir
    ap.add_argument('-h', '--help', action='store_true', help='이 도움말을 표준 출력에 찍고 끝낸다(파일은 안 쓴다)')
    ap.add_argument('--prompt-file', required=True, metavar='FILE', help='맡길 프롬프트 파일 — 받는 인코딩은 아래 「프롬프트 파일」')
    ap.add_argument('--out', required=True, metavar='FILE', help='답 파일 — 어느 갈래로 끝나든 답과 끝 줄을 여기 쓴다')
    ap.add_argument('--cwd', required=True, metavar='DIR', help=cwd_help)
    ap.add_argument('--attach', action='append', default=[], metavar='FILE', help=f'{ATTACH_HELP} {attach_note}')
    return ap


def common_args(ap, a):
    """같이 받는 인자의 약속 — 프롬프트 파일을 읽어 `a.prompt` 에, 붙인 파일들을 읽어 `a.attached`(없으면 빈 글)에 두고, 가르개가
    시키면 `--cwd` 가 폴더인지 본다. 하나라도 틀리면 Refused. `base_parser` 로 짓지 않은 가르개에는 아무것도 안 한다."""
    if not ap.shared_args:
        return
    a.prompt, bad = read_prompt(a.prompt_file)
    if bad:
        raise Refused(bad)
    if ap.cwd_is_dir and not os.path.isdir(a.cwd):
        raise Refused(f'--cwd 가 폴더가 아니다 — {a.cwd}')
    a.attached = attached_text(a.attach)


def attached_text(paths):
    """붙인 파일들 → 프롬프트 앞에 실을 글(없으면 빈 글). 머리말 한 줄 뒤에 파일마다 절대 경로를 단 덩어리가 준 차례로 선다 —
    받는 쪽이 「이 경로를 읽어라」를 그 덩어리에 대어 읽는다. 받는 인코딩은 프롬프트 파일과 같고, 못 읽으면 Refused."""
    if not paths:
        return ''
    parts = [ATTACH_LEAD]
    for path in paths:
        text, bad = read_prompt(path, '붙인 파일')
        if bad:
            raise Refused(bad)
        full = os.path.abspath(path)
        parts.append(f'{ATTACH_OPEN.format(path=full)}\n{text.rstrip()}\n{ATTACH_CLOSE.format(path=full)}')
    return '\n\n'.join(parts) + '\n\n'


def npm_head(name, package):
    """띄울 머리 — PATH 의 `name` 이 npm 셔틀(`.cmd`)이면 곁의 꾸러미(`node_modules/<package>`)의 `package.json` `bin` 을
    따라간다: JS 면 node 로, 실행 파일이면 그대로. 셔틀은 인자를 cmd.exe 에 거쳐 넘겨(8191자 · `& | % ^` 해석) 건너뛴다.
    꾸러미가 판을 올리며 JS 에서 네이티브 실행 파일로 옮겨도(claude-code 가 옮겼다) 따라간다. 셔틀이 아니면 찾은 그것, 못
    찾거나 못 풀면 None."""
    found = shutil.which(name)
    if not found:
        return None
    if not found.lower().endswith(SHIM_EXT):
        return [found]
    pkg = os.path.join(os.path.dirname(found), 'node_modules', *package)
    try:
        with open(os.path.join(pkg, 'package.json'), encoding='utf-8') as f:
            bin_field = json.load(f).get('bin')
    except (OSError, ValueError):
        return None
    rel = bin_field.get(name) if isinstance(bin_field, dict) else bin_field
    target = os.path.join(pkg, rel) if isinstance(rel, str) else ''
    if not os.path.isfile(target):
        return None
    if not target.lower().endswith(JS_EXT):
        return [target]
    node = shutil.which('node')
    return [node, target] if node else None


def claude_head():
    """Claude CLI 를 띄울 머리 — `npm_head` 로 찾는다. 못 찾으면 None."""
    return npm_head(CLAUDE_BIN, CLAUDE_NPM_PACKAGE)


CLAUDE_MISSING = 'Claude Code CLI(`claude`)를 못 찾는다'   # Claude CLI 를 받는 러너가 머리를 못 찾았을 때의 까닭
NOT_LAUNCHED = '못 띄웠다 — {why}'                          # 받는 쪽 프로세스가 OS 에서 안 떴을 때의 까닭(`watch` 의 'spawn')


def claude_env(env):
    """받는 Claude 에 줄 환경의 바탕 — `env` 에서 부른 쪽 세션의 표지(`CLAUDE_DROP_ENV`)를 걷은 사본."""
    return {k: v for k, v in env.items() if k not in CLAUDE_DROP_ENV}


def check_claude_model(model):
    """`--model` 값의 꼴 — 따옴표 · 공백이 들면 Refused. 빈 값은 안 준 것이다."""
    if model and not CLAUDE_MODEL_RE.fullmatch(model):
        raise Refused(f'--model 에 따옴표 · 공백이 든다 — {model!r}')


def claude_quota(api_error_status, text):
    """Claude CLI 의 실패가 한도 · 과부하인가 — 결과의 `api_error_status` 가 `CLAUDE_QUOTA_STATUS` 에 들거나 글(까닭 · stderr)에
    `CLAUDE_QUOTA_RE` 가 걸리면 참."""
    return api_error_status in CLAUDE_QUOTA_STATUS or bool(CLAUDE_QUOTA_RE.search(text))


def claude_result(events):
    """Claude CLI 의 날 출력 이벤트(`CLAUDE_STREAM_ARGS` 로 띄운 것) → 결과 상태 한 벌. 첫 `system/init` 이 인증 · 시작한 대화 id 를,
    모델이 선 마지막 `system/init` 이 쓴 모델을, 마지막 `result` 가 나머지를 든다. 못 읽은 칸은 `-` · 빈 글 · None 이다.
      auth · model — 쓴 인증(apiKeySource) · 모델          session — 결과가 든 대화 id · started_session — 시작 줄이 든 대화 id
      text — 마지막 말                                      has_result · subtype · is_error · api_error_status — 판정에 쓰는 칸
      cost · turns · usage — 비용(USD) · 턴 수 · 토큰 사전   denials — 거절 그대로 · denied_names — 그 도구 이름을 난 차례로"""
    init, result, model = {}, {}, '-'
    for e in events:
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            init = init or e
            model = e.get('model') or model
        elif e.get('type') == 'result':
            result = e
    denials = [d for d in result.get('permission_denials') or [] if d]
    return {'auth': init.get('apiKeySource') or '-', 'model': model,
            'session': result.get('session_id') or '', 'started_session': init.get('session_id') or '',
            'text': result.get('result') or '', 'has_result': bool(result), 'subtype': result.get('subtype') or '',
            'is_error': bool(result.get('is_error')), 'api_error_status': result.get('api_error_status'),
            'cost': result.get('total_cost_usd'), 'turns': result.get('num_turns'), 'usage': result.get('usage') or {},
            'denials': denials,
            'denied_names': [str(d.get('tool_name') or '?') if isinstance(d, dict) else str(d) for d in denials]}


def claude_failure(result, rc, err_text):
    """Claude CLI 한 판이 실패했나 — (갈래, 까닭). 실패가 아니면 (None, ''), 한도 · 과부하면 'quota', 그 밖의 실패면 'failed'.
    `result` 는 `claude_result` 의 것이다. 빈 답 · 거절 · 결제처럼 러너마다 갈리는 갈래는 러너가 이 앞뒤에서 가른다."""
    if rc == 0 and result['has_result'] and not result['is_error'] and result['subtype'] == 'success':
        return None, ''
    reason = result['text'] or result['subtype'] or '결과 이벤트가 없다'
    return ('quota' if claude_quota(result['api_error_status'], f'{reason}\n{err_text}') else 'failed'), reason


def counted(names):
    """이름 목록 → `<이름>:<수>` 를 이름 차례로 쉼표로 이은 글(끝 줄의 도구 · 거절 칸). 비면 빈 글."""
    return ','.join(f'{n}:{names.count(n)}' for n in sorted(set(names)))


def watch(cmd, cwd, env, raw_path, err_path, timeout, stdin_text=None, tick=None):
    """받는 쪽을 한 번 띄워 끝나거나 끊을 때까지 기다린다 → (갈래, 종료 코드, stderr 글). 갈래는 다 돌았으면 None(가르는 것은
    러너의 판정이다), `timeout` 초를 넘겨 끊었으면 'timeout', 못 띄웠으면 'spawn'(stderr 글 자리에 까닭)이다.
    `stdin_text` 를 주면 UTF-8(BOM 없이)로 표준 입력에 싣고 안 주면 표준 입력을 닫아 띄운다. `tick` 을 주면 도는 동안 볼 때마다
    불러, 그것이 갈래를 내는 순간 끊고 그 갈래를 낸다. 답은 파이프가 아니라 `raw_path` · `err_path` 파일로 받는다 — 파이프를 안
    비운 채 기다리면 큰 답에서 멈추고, stderr 가 같은 파일에 섞이면 그 한 줄이 날 출력을 깨뜨린다. 날 출력은 부른 쪽이 푼다."""
    started = time.monotonic()
    status = None
    with open(raw_path, 'wb') as raw, open(err_path, 'wb') as err, stdin_of(stdin_text) as stdin:
        try:
            proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=stdin, stdout=raw, stderr=err, creationflags=CREATE_NO_WINDOW)
        except OSError as e:
            return 'spawn', None, str(e)
        while proc.poll() is None:
            hit = tick() if tick else None
            if hit or time.monotonic() > started + timeout:
                kill_tree(proc)
                status = hit or 'timeout'
                break
            time.sleep(POLL_SEC)
    with open(err_path, encoding='utf-8', errors='replace') as f:
        err_text = f.read()
    return status, proc.returncode, err_text


@contextlib.contextmanager
def stdin_of(text):
    """받는 쪽의 표준 입력 — 글이 없으면 닫힌 입력, 있으면 그 글을 UTF-8(BOM 없이)로 담아 처음으로 되감은 임시 파일(나가면 지워진다)."""
    if text is None:
        yield subprocess.DEVNULL
        return
    with tempfile.TemporaryFile() as f:
        f.write(text.encode('utf-8'))
        f.seek(0)
        yield f


def wrap_up(status, reason, err_text, *side_files):
    """한 판의 끝 손질 → 답 파일에 쓸 까닭. `ok` 면 곁 파일(날 출력 · stderr)을 지우고 까닭은 그대로, 아니면 곁 파일은 남기고(끝 줄
    `raw=` 가 가리킨다) 까닭 뒤에 stderr 꼬리를 잇는다."""
    if status == 'ok':
        remove(*side_files)
        return reason
    return with_stderr_tail(reason, err_text)


def with_stderr_tail(reason, err_text):
    """실패한 판의 까닭 — 받은 까닭 뒤에 stderr 꼬리(`STDERR_TAIL_CHARS`)를 줄을 바꿔 잇는다. 빈 쪽은 빠진다."""
    return '\n'.join(s for s in (reason, err_text[-STDERR_TAIL_CHARS:].strip()) if s)


def remove(*paths):
    """파일을 지운다 — None 은 건너뛰고, 없거나 못 지우는 것은 그대로 둔다."""
    for path in paths:
        try:
            if path:
                os.remove(path)
        except OSError:
            pass


def write_answer(path, status, answer, footer, reason='', failure=None):
    """답 파일 — `ok` 면 답 · 빈 줄 · 끝 줄, 아니면 답 · 까닭 · 끝 줄. 날 출력은 길어 옮기지 않는다 — 그 자리는 끝 줄이 든다.
    실패 때의 글을 달리 짓는 러너는 `failure` 로 준다(그 글 · 끝 줄)."""
    if status == 'ok':
        write(path, f'{answer.rstrip()}\n\n{footer}\n')
    elif failure is None:
        write(path, f'{answer.rstrip()}\n{reason}\n{footer}\n')
    else:
        write(path, f'{failure}\n{footer}\n')


def kill_tree(proc):
    """띄운 프로세스와 그 밑 자식까지 같이 끊는다 — 머리만 끊으면 자식이 남는다."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(proc.pid)],
                       capture_output=True, creationflags=CREATE_NO_WINDOW)
    else:
        proc.kill()
    proc.wait()


def read_jsonl(path):
    """한 줄에 JSON 하나인 날 출력 → 객체 목록. `{` 로 안 여는 줄과 못 푸는 줄은 건너뛰고, 파일이 없으면 빈 목록이다."""
    out = []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line.startswith('{'):
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def footer_line(footer, fields, status, cells):
    """끝 줄 — `<footer> <갈래>` 뒤에 칸을 `fields`(이름, 뜻)의 차례로 ` · ` 로 잇는다. `cells` 는 {칸 이름: 꼴을 갖춘 글}이고 있는
    칸만 든다. 이름이 `fields` 에 없으면 KeyError — 칸을 더하면서 뜻을 안 다는 일을 막는다."""
    unknown = set(cells) - {name for name, _ in fields}
    if unknown:
        raise KeyError(f'끝 줄 칸의 표에 없는 칸: {sorted(unknown)}')
    return ' · '.join([f'{footer} {status}'] + [cells[name] for name, _ in fields if name in cells])


def bare_footer(footer, status, reason):
    """칸 없는 끝 줄 `<footer> <갈래> · <까닭>` — 띄우기 전에 끝난 판(부르는 법이 틀렸다 · 러너가 멈췄다)이 남긴다."""
    return f'{footer} {status} · {reason}'


def shared_field(name, before='', after=''):
    """러너의 칸 표에 설 함께 쓰는 칸의 줄 (이름, 뜻) — 뜻은 `SHARED_FIELDS` 의 것이고 러너는 앞뒤에 제 말만 덧댄다."""
    return name, f'{before}{SHARED_FIELDS[name]}{after}'


def tokens_text(usage):
    """받는 쪽이 센 토큰 사전(`input_tokens` · `output_tokens` — 세 CLI 가 같은 열쇠로 낸다) → `in=<N> out=<N>`. 못 받은 칸은 `-`."""
    usage = usage or {}
    return f'in={usage.get("input_tokens", "-")} out={usage.get("output_tokens", "-")}'


def shared_cells(rc, elapsed, tokens=None, raw=None, log=None):
    """함께 쓰는 칸의 글 — `rc`(받는 쪽의 종료 코드 · None 이면 `-`)와 `elapsed`(초)는 늘, `tokens`(`tokens_text` 의 글)를 주면
    `tokens`, `raw`(날 출력 경로)를 주면 `raw`, `log`(대화 기록 경로)를 주면 절대경로 `log` 를 든다."""
    cells = {'rc': f'rc={"-" if rc is None else rc}', 'elapsed': f'{elapsed}s'}
    if tokens is not None:
        cells['tokens'] = f'tokens {tokens}'
    if raw:
        cells['raw'] = f'raw={raw}'
    if log:
        cells['log'] = f'log={os.path.abspath(log)}'
    return cells


def resume_cell(name, value, kept, where, who):
    """이어 묻기 칸 — 값이 있고 그 대화가 남았으면(`kept`) `<name>=<value>`, 값이 없으면 `<name>=-`, 값은 있는데 대화가 안 남았으면
    `<name>=-` 뒤에 까닭(`NO_RESUME` — `where` 는 남았어야 할 자리 · `who` 는 받는 쪽의 이름)을 단다. 남았나는 부른 쪽이 본다."""
    if not value:
        return f'{name}=-'
    return f'{name}={value}' if kept else f'{name}=- · ' + NO_RESUME.format(where=where, who=who)


def trail(tried):
    """넘어온 자취 — (넘긴 것, 그 갈래) 쌍들을 `<것>: <갈래>` 로 적어 `; ` 로 잇는다."""
    return '; '.join(f'{what}: {status}' for what, status in tried)


def footer_help(footer, fields, where='답 파일의 맨 끝 줄이다', more=()):
    """`--help` 의 「끝 줄」 문단 — 끝 줄의 자리(`where`) · 꼴 · 칸 없는 끝 줄 · 러너가 덧대는 줄(`more`) · 칸 표."""
    width = max(FIELD_COLUMN_MIN, max(len(name) for name, _ in fields) + 1)
    return [f'끝 줄: {where}. `{footer} <갈래>` 뒤에 아래 칸이 " · " 로 이어진다(없는 칸은 빠진다).',
            '  갈래는 아래 종료 코드 표의 이름이다. 인자가 틀렸거나 러너가 멈췄으면 칸 없이 `<갈래> · <까닭>` 만 든다.',
            *more, *[f'  {name:<{width}}{meaning}' for name, meaning in fields]]


def prompt_help(route=PROMPT_VIA_STDIN, more=()):
    """`--help` 의 「프롬프트 파일」 문단 — 받는 인코딩 · 받는 쪽에 가는 길(`route`) · 못 받는 인코딩의 끝 · 러너가 덧대는 줄(`more`)."""
    return [f'프롬프트 파일: {PROMPT_ENCODINGS} 만 받는다. 래퍼가 UTF-8 로 옮겨 {route}.',
            '  그 밖(PowerShell 5.1 의 Set-Content 기본인 ANSI 따위)은 `usage` 로 끝나고 까닭이 --out 파일에 남는다.', *more]


def exit_table(exit_codes, words):
    """`--help` 의 「종료 코드」 문단 — 머리 줄과 표. `exit_codes` 에서 같은 코드를 쓰는 이름끼리 묶고 `words` 로 뜻을 단다. 이름은
    끝 줄의 갈래다."""
    names = {}
    for name, code in exit_codes.items():
        names.setdefault(code, []).append(name)
    joined = {code: ' · '.join(ns) for code, ns in names.items()}
    width = max(len(j) for j in joined.values())
    return ['종료 코드(끝 줄의 갈래 이름과 같다):',
            *[f'  {code}  {joined[code]:<{width}}  ' + ' · '.join(words.get(n, n) for n in names[code]) for code in sorted(names)]]


def utf8_stdout():
    """표준 출력을 UTF-8 로 돌린다 — 윈도 파이프의 기본 인코딩(cp949)은 `—` 를 못 적어 죽고, 에이전트 셸은 UTF-8 로 읽는다.
    pythonw 처럼 표준 출력이 없으면 아무것도 안 한다."""
    if sys.stdout is not None and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')


def show_help(ap, epilog, ok):
    """`--help` — 도움말을 표준 출력에 찍고 `ok`(종료 코드)를 낸다. 인자 검사보다 앞서고 파일은 안 쓴다."""
    ap.epilog = epilog
    if sys.stdout is not None:   # pythonw 에는 표준 출력이 없다 — 찍을 곳이 없다
        sys.stdout.write(ap.format_help())
    return ok


def git_env(env=None):
    """git 을 띄울 환경 — `env`(없으면 이 프로세스의 것)에서 훅이 물려준 저장소 변수를 걷은 사본. 걷을 이름은 `git_local_vars` 가 댄다."""
    drop = git_local_vars()
    return {k: v for k, v in (os.environ if env is None else env).items() if k not in drop}


@functools.lru_cache(maxsize=1)
def git_local_vars():
    """git 이 「저장소에 매인 변수」로 치는 이름들 — git 에 처음 쓸 때 한 번 묻고(`git rev-parse --local-env-vars`) 그 답을 이
    프로세스 동안 쓴다. `GIT_LOCAL_VARS` 는 늘 든다 — git 이 못 대도 그 목록으로 걷는다."""
    try:
        said = subprocess.run(['git', 'rev-parse', '--local-env-vars'], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=GIT_ASK_TIMEOUT_SEC, creationflags=CREATE_NO_WINDOW).stdout.split()
    except (OSError, subprocess.SubprocessError):
        said = []
    return frozenset(said) | frozenset(GIT_LOCAL_VARS)


def config_dir(env=None):
    """부른 쪽 Claude 의 설정 폴더 — `CLAUDE_CONFIG_DIR` 가 서 있으면 그것, 아니면 홈의 `.claude`."""
    return (os.environ if env is None else env).get(CONFIG_DIR_ENV) or os.path.join(os.path.expanduser('~'), '.claude')


def claude_conversation_path(conv):
    """Claude 대화 `conv` 의 실제 프로젝트 기록 절대 경로 — 남지 않았으면 None."""
    if not conv:
        return None
    transcripts = os.path.join(config_dir(), 'projects')
    matches = glob.glob(os.path.join(glob.escape(transcripts), '*', glob.escape(conv) + '.jsonl'))
    return os.path.abspath(matches[0]) if matches else None


def loopback_proxy(env=None):
    """요청이 루프백 프록시를 지나면 (호스트, 포트) — `ANTHROPIC_BASE_URL` 이 `http://127.0.0.1:<포트>/…` · `localhost` ·
    `[::1]` 일 때만이다. 아니면(사외 · 게이트웨이 직결 · 값이 없다) None."""
    url = (os.environ if env is None else env).get(BASE_URL_ENV) or ''
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != 'http' or parts.hostname not in LOOPBACK_HOSTS or not port:
        return None
    return parts.hostname, port


def caller_lane(session, marker, config_dir):
    """이 러너를 부른 레인의 번호 — 그 세션의 레인 기록 가운데 끝 조각의 도구 호출(`command` 칸)에 `marker`(이 러너의 답 파일
    이름)가 든 기록이 꼭 하나면 그 번호, 없거나 둘 이상이면 빈 글(메인이 불렀거나 못 가른다 — 레인은 어림하지 않는다)."""
    if not (marker and SESSION_RE.fullmatch(session or '')):
        return ''
    pattern = os.path.join(glob.escape(long_path(config_dir)), 'projects', '*', session, 'subagents', 'agent-*.jsonl')
    found = set()
    for path in glob.glob(pattern):
        name = LANE_FILE_RE.fullmatch(os.path.basename(path))
        if name and _calls_with(path, marker):
            found.add(name.group(1))
    return found.pop() if len(found) == 1 else ''


def long_path(path):
    """윈도에서는 긴 경로 머리(`\\\\?\\`)를 단 절대 경로 — 작업 자리 이름을 접은 기록 폴더 이름이 길어 레인 기록의 경로가 260 자를
    넘으면 머리 없이는 `glob` 이 조용히 빈손으로 온다. 다른 OS 는 그대로."""
    if os.name != 'nt':
        return path
    full = os.path.abspath(path)
    if full.startswith('\\\\?\\'):
        return full
    return '\\\\?\\UNC\\' + full[2:] if full.startswith('\\\\') else '\\\\?\\' + full


def _calls_with(path, marker):
    """기록 끝 조각의 assistant 줄에 `marker` 를 `command` 에 든 도구 호출이 있나. 못 읽는 줄 · 잘린 첫 줄은 건너뛴다."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - LANE_TAIL_BYTES))
            tail = f.read().decode('utf-8', errors='replace')
    except OSError:
        return False
    for line in tail.splitlines():
        if marker not in line or '"tool_use"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get('message') if isinstance(entry, dict) and entry.get('type') == 'assistant' else None
        content = message.get('content') if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            command = (block.get('input') or {}).get('command') if isinstance(block, dict) and block.get('type') == 'tool_use' else None
            # 이름 앞뒤가 이름 글자가 아니어야 한다 — `final_answer.md` 가 `answer.md` 로 걸리지 않게
            if isinstance(command, str) and re.search(rf'(?<![\w.-]){re.escape(marker)}(?![\w.-])', command):
                return True
    return False


def notify_waiting(target, session, lane):
    """루프백 프록시에 한 번 알린다 — 답의 상태 코드, 못 닿았으면 None. `http.client` 는 시스템 프록시 설정을 안 탄다(루프백을
    시스템 프록시로 돌리면 제 길을 끊는다)."""
    host, port = target
    conn = http.client.HTTPConnection(host, port, timeout=WAIT_TIMEOUT_SEC)
    try:
        body = json.dumps({'session': session, 'lane': lane}).encode('utf-8')
        conn.request('POST', WAIT_PATH, body=body, headers={'Content-Type': 'application/json'})
        response = conn.getresponse()
        response.read()
        return response.status
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        conn.close()


class waiting_notice:
    """러너가 도는 동안 곁 스레드가 `WAIT_EVERY_SEC` 마다 부른 대화를 프록시에 알린다 — 부른 쪽이 Claude 이고(세션 번호가 환경에
    선다) 요청이 루프백 프록시를 지날 때만. 레인 번호는 그 레인의 기록에서 찾고, 못 찾으면 세션만 알린다(프록시는 그 세션의
    메인을 잇는다). 러너가 끝나거나 죽으면 알림이 멎고, 프록시는 그 뒤 데우기 세 번에서 제 규칙대로 멈춘다 — 끝을 따로 안
    알린다. 스레드는 데몬이라 러너의 끝을 붙잡지 않고, 어떤 실패도 러너 쪽으로 새지 않는다(답 파일에 아무것도 안 쓴다)."""

    def __init__(self, out, env=None, every=WAIT_EVERY_SEC):
        env = os.environ if env is None else env
        self.target = loopback_proxy(env)
        self.session = env.get(SESSION_ENV) or ''
        self.marker = os.path.basename(out or '')
        self.config_dir = config_dir(env)
        self.every = every
        self.stop = threading.Event()
        self.thread = None

    def __enter__(self):
        if self.target and SESSION_RE.fullmatch(self.session):
            self.thread = threading.Thread(target=self._loop, daemon=True, name='runner-wait')
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        return False

    def _loop(self):
        lane, scans = '', 0
        try:
            while True:
                if not lane and scans < LANE_SCANS:
                    lane, scans = caller_lane(self.session, self.marker, self.config_dir), scans + 1
                notify_waiting(self.target, self.session, lane)
                if self.stop.wait(self.every):
                    return
        except Exception:   # 알림은 덤이다 — 무엇이 지든 러너는 그대로 돈다
            return


def main(build_parser, help_epilog, run, footer, exit_codes, echo=False):
    """러너 한 판 — 표준 출력을 UTF-8 로 돌리고, 인자를 가르고, 같이 받는 인자의 약속을 본 뒤 `run(a)` 의 종료 코드를 낸다.
    `--help` 는 인자 검사보다 앞선다. 인자가 틀렸거나 러너가 `Halt`(`Refused`)를 올렸거나 멈추면 그 까닭을 `--out` 파일의 칸 없는
    끝 줄(`<footer> usage · …` · `<footer> failed · …`)로 남긴다 — 부른 쪽은 그것만 본다. `echo` 면 `Halt` 의 끝 줄을 표준 출력에도
    찍는다(표준 출력에 끝 줄을 내는 러너)."""
    utf8_stdout()
    ap = build_parser()
    args = sys.argv[1:]
    if '-h' in args or '--help' in args:
        return show_help(ap, help_epilog(), exit_codes['ok'])
    try:
        a = ap.parse_args(args)
    except Usage as e:
        out = out_arg(args)
        if out:
            try:
                write(out, bare_footer(footer, 'usage', f'인자가 틀렸다 — {e}') + '\n')
            except OSError:
                pass
        return exit_codes['usage']
    try:
        with waiting_notice(getattr(a, 'out', None)):
            common_args(ap, a)
            return run(a)
    except Halt as e:
        line = bare_footer(footer, e.status, e)
        write(a.out, line + '\n')
        if echo:
            print(line, flush=True)
        return exit_codes[e.status]
    except Exception as e:   # 어디서 멈췄든 답 파일과 끝 줄을 남긴다
        write(a.out, f'{traceback.format_exc()}\n' + bare_footer(footer, 'failed', f'러너가 멈췄다 — {type(e).__name__}: {e}') + '\n')
        return exit_codes['failed']
