"""Claude 에게 일을 맡기고 답을 파일로 받는다 — 맡기는 쪽(Codex · agy)이 콘솔 있는 `python` 으로 부르고 끝날 때까지 기다린다.

    python claude_bg.py --prompt-file <파일> --out <답 파일> --cwd <작업 자리> [--write | --review [대상]]
                        [--resume <id>] [--model <이름>] [--timeout <초>] [--max-findings <n>]

내는 것 — 답과 맨 끝 줄 `[claude-bg] …` 을 `--out` 파일에 쓴다(인자가 틀렸어도 러너가 멈췄어도). 모드 셋 · 끝 줄의 칸 · 종료
코드 · 이어 묻기 · 규범이 어떻게 실리나는 `--help` 가 든다(표준 출력에 찍는 것은 그것뿐이다).
레인마다 무엇을 열고 닫나 · 사용자 설정을 어떻게 싣나 · 빌린 자리는 `references/DESIGN.md` 가 든다.
"""
import glob
import json
import os
import re
import sys
import time
from pathlib import Path

EXIT = {'ok': 0, 'failed': 1, 'denied': 1, 'quota': 2, 'empty': 2, 'timeout': 3, 'usage': 4}
FOOTER = '[claude-bg]'
# 갈래 낱말의 뜻 — `--help` 의 종료 코드 표가 `EXIT` 의 이름마다 단다. 갈래 낱말은 끝 줄의 첫 낱말이기도 하다
STATUS_WORDS = {'ok': '답이 왔다', 'failed': '실패했다(러너가 멈춘 것 포함)',
                'denied': '거절된 도구 호출이 있다(리뷰 모드 밖) — 답이 그 도구 없이 지어졌다', 'quota': '한도 · 과부하',
                'empty': '빈 답', 'timeout': '시간 초과',
                'usage': '부르는 법이 틀렸다(인자 · 작업 자리 · 프롬프트 파일의 인코딩) 또는 Claude CLI 가 없다'}
READ_TOOLS = 'Read,Glob,Grep,WebFetch,WebSearch'   # 읽기 · 찾기 · 웹 읽기 — 셸 · 쓰기는 모델이 아예 못 본다
WRITE_TOOLS = ('Edit', 'Write')                   # 고치기 레인에 더 보이는 것 — 셸은 끝내 안 연다
WRITE_SCOPE = './**'                              # 허락은 작업 자리 안만 — 띄우는 자리(`--cwd`) 기준이다
NO_HOOKS = {'disableAllHooks': True}
# 홈 규범 — 사용자 설정을 설정 원천으로 안 실으면 홈 CLAUDE.md 도 함께 꺼져, 래퍼가 그 글의 `@경로` 를 풀어 시스템 프롬프트에
# 덧붙인다(까닭은 references/DESIGN.md 「홈 규범」)
NORMS_FILE = 'CLAUDE.md'
IMPORT_DEPTH = 5                                               # `@경로` 를 따라 들어가는 깊이 — 하네스의 한도와 같다
IMPORT_TOKEN = re.compile(r'(?<![\w`])@(~?[^\s`()\[\]<>]+)')   # 줄 어디서든 `@경로` — 글자 · 백틱 바로 뒤의 @(메일 · 코드)는 아니다
CLAUDE_ARGS = ['--strict-mcp-config', '--permission-mode', 'dontAsk']   # 스트림 깃발(바탕의 `CLAUDE_STREAM_ARGS`) 뒤에 선다
NO_SETTING_SOURCES = ['--setting-sources', '']   # 사용자 설정을 설정 원천으로 안 싣는다 — 넘길 것은 `settings_copy` 가 쓴 파일뿐이다
NO_SKILLS = '--disable-slash-commands'   # 리뷰 모드 밖에서는 스킬을 끈다
# 리뷰 모드(`--review`) — 내장 리뷰 스킬과 그 등급. 등급은 후보마다 검증 에이전트를 띄우는 가장 낮은 것이다
REVIEW_COMMAND = '/code-review'
REVIEW_LEVEL = 'medium'
# 리뷰 모드에 더 보이는 것 — git 읽기용 셸 · 검증 에이전트. ⚠ 셸에 허락 규칙을 걸지 않는다 — `Bash(git diff:*)` 같은 접두
# 허락은 `git diff --output=<파일>` 같은 쓰기 꼴까지 연다(안 걸면 Claude Code 가 읽기로 가르는 명령만 선다)
REVIEW_TOOLS = ('Bash', 'Agent')
# 대상 칸 — 깃발 꼴(`--fix` · `--comment` …)과 등급 이름(`ultra` …)은 그 스킬이 대상이 아니라 다른 뜻으로 읽는다
REVIEW_TARGET_RE = re.compile(r'[^\s-]\S*')
REVIEW_LEVEL_NAMES = ('low', 'medium', 'high', 'xhigh', 'max', 'ultra')
MAX_FINDINGS_RE = re.compile(r'[1-9][0-9]*|all')
# 러너가 띄운 대화의 표 — 요청이 루프백 프록시를 지날 때만 받는 Claude 의 모든 요청(그 레인 것까지)에 머리 하나를 싣는다. 프록시는
# 그 대화를 레인처럼 도구 결과를 기다릴 때만 데운다 — 답하고 끝난 러너의 대화에 데우기를 안 버린다. 이름은 프록시의
# `RUNNER_HEADER` 와 같아야 한다. 하네스의 머리 칸(`Name: Value` 를 줄마다)에 이미 든 머리는 그대로 두고 덧붙인다
CUSTOM_HEADERS_ENV = 'ANTHROPIC_CUSTOM_HEADERS'
RUNNER_HEADER = 'x-agent-runner'
RUNNER_HEADER_VALUE = 'claude-background'
RECEIVER = '받는 Claude 가'   # 이어 묻기 값을 못 싣는 까닭에 설 받는 쪽의 이름


# 러너 넷이 함께 쓰는 바탕은 곁에 깔린 스킬 agent-envelope 의 `runner_common.py` 가 들고, 싣는 이름은 그 스킬의 `handout.py` 에
# 적힌다. 러너는 창 없이 돌아 말할 곳이 답 파일뿐이라, 그 부품을 못 실으면 여기서 답 파일에 끝 줄을 남기고 끝낸다.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
try:
    import runner_common as common
    from runner_common import DEFAULT_TIMEOUT_SEC
except ImportError as missing:
    _args = sys.argv[1:]
    _out = next((x[len('--out='):] for x in _args if x.startswith('--out=')), None)
    if _out is None and '--out' in _args[:-1]:
        _out = _args[_args.index('--out') + 1]
    if _out:
        try:
            with open(_out, 'w', encoding='utf-8-sig' if os.name == 'nt' else 'utf-8') as _f:
                _f.write(f'{FOOTER} failed · 공유 부품이 없다 — {missing}. 스킬 agent-envelope 이 이 스킬 곁에 깔려야 '
                         '한다(설치를 다시 돌린다)\n')
        except OSError:
            pass
    sys.exit(EXIT['failed'])


# 끝 줄의 칸 — (이름, 뜻). 끝 줄을 짓는 `footer_line` 과 `--help` 가 같이 읽고, 차례가 끝 줄의 차례다
FOOTER_FIELDS = (
    common.shared_field('rc', '받는 Claude 프로세스의 '),
    common.shared_field('elapsed'),
    ('mode', '레인 — read(읽기만) · write(--write) · review(--review)'),
    ('norms', '시스템 프롬프트에 실은 홈 규범 — 홈 CLAUDE.md 와 거기서 `@경로` 로 푼 파일의 수. 홈 CLAUDE.md 가 없으면 `-`'),
    ('model', '받는 Claude 가 쓴 모델. 못 읽으면 `-`'),
    ('tools', '쓴 도구와 횟수 `<이름>:<수>`(쉼표로 여럿), 없으면 `-` — 읽기 · 검색이 없는 답은 기억으로 낸 것이다'),
    ('denied', '거절된 도구 호출 `<이름>:<수>` — 리뷰 모드에서 답이 온 때만(울타리가 한 일이라 실패로 안 친다)'),
    common.shared_field('tokens'),
    ('resume', '이어 묻기 값 `<id>` — 대화 기록이 실제로 남았을 때만. 아니면 `-` 와 까닭'),
    common.shared_field('raw'),
)


def transcripts_dir():
    """대화 기록의 자리 — 설정 폴더(`config_dir`)의 `projects/<작업 자리 이름>/<id>.jsonl`(Claude Code 2.1.296). 작업 자리 이름을
    짓는 규칙은 빌리지 않는다 — `projects/*` 를 다 본다."""
    return os.path.join(common.config_dir(), 'projects')


def conversation_kept(conv):
    """대화 `conv` 의 기록 파일이 설정 폴더에 남았나 — (남았나, 본 자리). id 가 없으면 안 보고 거짓이다."""
    where = transcripts_dir()
    return bool(conv) and bool(glob.glob(os.path.join(glob.escape(where), '*', glob.escape(conv) + '.jsonl'))), where


def head():
    """띄울 머리. 못 찾으면 None. 검사가 가짜 CLI 로 바꿔 끼우는 자리다."""
    return common.claude_head()


def tool_args(write, review=False):
    """보일 도구와 미리 허락한 도구. 고치기 레인이면 편집 도구를 더하되 허락은 작업 자리 안으로 가둔다. 리뷰 모드면 셸 ·
    `Agent` 를 더하되 셸에는 허락 규칙을 안 건다(`REVIEW_TOOLS`)."""
    if review:
        return ['--tools', ','.join([READ_TOOLS, *REVIEW_TOOLS]), '--allowedTools', ','.join([READ_TOOLS, 'Agent'])]
    if not write:
        return ['--tools', READ_TOOLS, '--allowedTools', READ_TOOLS]
    shown = ','.join([READ_TOOLS, *WRITE_TOOLS])
    allowed = ','.join([READ_TOOLS, *(f'{t}({WRITE_SCOPE})' for t in WRITE_TOOLS)])
    return ['--tools', shown, '--allowedTools', allowed]


def settings_copy(dest):
    """받는 Claude 에 넘길 설정 파일을 `dest` 에 쓴다 — 사용자 설정에서 허락 규칙(`permissions.allow`)만 빼고 훅을 끈 것이다.
    레인의 울타리는 래퍼가 건 허락이 다여야 한다 — 사람의 허락 규칙이 서면 리뷰 모드의 셸(이슈 닫기 · 다른 레인 띄우기)과 고치기
    레인의 편집(작업 자리 밖)이 묻지 않고 선다. 자리 값(`env` · 모델)과 막는 규칙은 그대로 간다. 사용자 설정은 띄울 때마다 다시
    읽는다 — 사본을 안 든다.
    ⚠ 설정을 명령줄에 JSON 으로 싣지 않는다 — `env` 에 키가 든 설정이면 그 키가 같은 사용자의 모든 프로세스 목록에 보이고,
    명령줄 한도(32767 자)도 넘을 수 있다. `dest` 는 부르는 쪽(`run_once`)이 끝나면 지운다."""
    path = os.path.join(common.config_dir(), 'settings.json')
    try:
        with open(path, encoding='utf-8-sig') as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    permissions = dict(settings.get('permissions') or {})
    permissions.pop('allow', None)
    with open(dest, 'w', encoding='utf-8') as f:
        json.dump({**settings, 'permissions': permissions, **NO_HOOKS}, f)


def review_command(target, max_findings):
    """리뷰 모드의 표준 입력 — 내장 리뷰 스킬을 부르는 한 줄. 두 값은 `run` 이 꼴을 본 것이다."""
    return ' '.join([REVIEW_COMMAND, REVIEW_LEVEL, *(['--max-findings', max_findings] if max_findings else []),
                     *([target] if target else [])])


def expand_imports(text, base_dir, depth, seen):
    """`@경로` 를 그 파일의 글로 바꾼다 — 상대 경로는 가져오는 파일의 폴더 기준이고 `~` 는 홈이다. 없는 파일 · 되돌이 · 깊이를
    넘긴 것은 그대로 둔다. 돌려주는 것 — (바뀐 글, 푼 파일 수).
    하네스의 CLAUDE.md 가져오기를 작게 흉내 낸 것이다 — 걷는 조건: 하네스가 `--setting-sources` 와 CLAUDE.md 읽기를 따로
    가르게 되면 이 함수와 `norms_text` 를 걷고 `--setting-sources user` 로 돌아간다."""
    count = 0

    def sub(m):
        nonlocal count
        raw = m.group(1)
        stripped = raw.rstrip('.,;:')
        trail = raw[len(stripped):]
        path = os.path.normpath(os.path.join(base_dir, os.path.expanduser(stripped)))
        key = os.path.normcase(path)
        if depth <= 0 or key in seen or not os.path.isfile(path):
            return m.group(0)
        try:
            with open(path, encoding='utf-8-sig') as f:
                body = f.read()
        except (OSError, UnicodeDecodeError):
            return m.group(0)
        inner, n = expand_imports(body, os.path.dirname(path), depth - 1, seen | {key})
        count += 1 + n
        return inner.rstrip('\n') + trail
    return IMPORT_TOKEN.sub(sub, text), count


def norms_text(home):
    """홈 CLAUDE.md 를 가져오기까지 풀어 돌려준다 — (글, 푼 파일 수 — 홈 CLAUDE.md 포함). 홈 CLAUDE.md 가 없으면 (None, 0)."""
    path = os.path.join(home, NORMS_FILE)
    try:
        with open(path, encoding='utf-8-sig') as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return None, 0
    expanded, n = expand_imports(text, os.path.dirname(path), IMPORT_DEPTH, {os.path.normcase(path)})
    return expanded, n + 1


def system_prompt_file(dest, envelope):
    """시스템 프롬프트에 덧붙일 파일을 `dest` 에 쓴다 — (썼나, 실은 홈 규범 파일 수). 홈 규범을 싣고, `envelope`(리뷰 모드의 봉투 ·
    그 밖은 None)를 그 뒤에 잇는다 — 리뷰 모드의 표준 입력은 슬래시 명령이라 봉투가 거기 못 간다. 실을 것이 없으면 안 쓴다."""
    norms, norms_n = norms_text(common.config_dir())
    parts = ([norms] if norms else []) + ([] if envelope is None else [envelope])
    if parts:
        with open(dest, 'wb') as f:   # 바이트로 — 글 모드는 윈도에서 줄끝을 CRLF 로 바꿔 쓴다
            f.write(('\n\n'.join(p.rstrip('\n') for p in parts) + '\n').encode('utf-8'))
    return bool(parts), norms_n


def argv(model, resume, write=False, review=False, system_file=None, settings_file=None):
    """머리 뒤에 붙일 인자 — 프롬프트는 안 싣는다(표준 입력). 이어 물을 때도 고치기 레인이면 `--write` 를 다시 준다.
    `review` 면 리뷰 모드로 띄운다. `system_file` 은 시스템 프롬프트에 덧붙일 파일(홈 규범 · 리뷰 모드의 봉투), `settings_file` 은
    넘길 설정 파일(`settings_copy` 가 쓴 것)의 경로다."""
    out = ([*common.CLAUDE_STREAM_ARGS, *CLAUDE_ARGS, *NO_SETTING_SOURCES, '--settings', settings_file]
           + ([] if review else [NO_SKILLS]) + tool_args(write, review))
    if system_file:
        out += ['--append-system-prompt-file', system_file]
    if model:
        out += ['--model', model]
    if resume:
        out += ['--resume', resume]
    return out


def tools_used(events):
    """받는 Claude 가 부른 도구의 이름들(부른 차례) — `assistant` 이벤트의 `tool_use` 블록."""
    return [b.get('name') or '?' for e in events if e.get('type') == 'assistant'
            for b in (e.get('message') or {}).get('content') or [] if b.get('type') == 'tool_use']


def judge(result, rc, err_text, review=False):
    """(갈래, 까닭, 거절 칸의 글). `result` 는 바탕 `claude_result` 의 것이고 실패 · 한도는 바탕이 가른다. 거절된 도구 호출이 있으면
    `denied` 다 — 다만 리뷰 모드(`review`)의 거절은 실패로 안 친다: 셸을 읽기 명령으로만 연 울타리가 한 일이다(리뷰어가 코드를 돌려
    보려는 호출이 거절된다). 그때는 답을 그대로 받고 거절된 도구를 `<이름>:<수>` 로 내어 끝 줄이 `denied=` 로 남긴다."""
    status, reason = common.claude_failure(result, rc, err_text)
    if status:
        return status, reason, ''
    if result['denied_names'] and not review:
        return 'denied', '거절된 도구 호출 — 답이 그 도구 없이 지어졌다: ' + ', '.join(result['denied_names']), ''
    if not result['text'].strip():
        return 'empty', '', ''
    return 'ok', '', common.counted(result['denied_names'])


def child_env(env):
    """받는 Claude 에 줄 환경 — 부른 쪽 세션의 표지를 걷고, 요청이 루프백 프록시를 지나면 러너의 표 머리를 싣는다(`RUNNER_HEADER`).
    프록시가 없는 자리(사외 · 게이트웨이 직결)는 머리를 안 싣는다 — 그 자리의 요청은 지금과 같다."""
    out = common.claude_env(env)
    if common.loopback_proxy(out):
        lines = [line for line in (out.get(CUSTOM_HEADERS_ENV) or '').splitlines()
                 if line.strip() and line.split(':', 1)[0].strip().lower() != RUNNER_HEADER]
        out[CUSTOM_HEADERS_ENV] = '\n'.join(lines + [f'{RUNNER_HEADER}: {RUNNER_HEADER_VALUE}'])
    return out


def run_once(cmd_head, a):
    """받는 Claude 를 한 번 띄워 끝까지 지켜보고 가른다 → 판 사전: status(갈래) · rc · result(`claude_result`) · reason(까닭) ·
    denied(거절 칸의 글) · tools(쓴 도구 이름들) · norms(실은 규범 파일 수) · raw(날 출력 경로) · kept · where(대화 기록이 남았나 ·
    본 자리). 못 띄웠으면 Refused. 넘긴 설정 · 시스템 프롬프트 파일은 끝나면 지우고, 날 출력 · stderr 는 `ok` 가 아닐 때만 남긴다.
    프롬프트는 바로 싣는다 — 받는 Claude 는 작업 자리 밖 경로도 스스로 열어, 붙인 파일(`a.attached`)은 안 싣는다."""
    # stderr 를 .md 로 둔다 — 회사 PC 의 Fasoo 가 .txt 를 감싸 러너가 제 꼬리를 못 읽는다(.md · .json 은 평문으로 남는다)
    raw_path, err_path = f'{a.out}.claude.jsonl', f'{a.out}.claude.stderr.md'
    settings_path = f'{a.out}.claude.settings.json'
    system_path = os.path.abspath(f'{a.out}.claude.system.md')   # 받는 쪽은 `--cwd` 에서 돌아 절대 경로로 준다
    review = a.review is not None
    try:
        has_system, norms_n = system_prompt_file(system_path, a.prompt if review else None)
        settings_copy(settings_path)
        waited, rc, err_text = common.watch(
            cmd_head + argv(a.model, a.resume, a.write, review, system_path if has_system else None, settings_path),
            a.cwd, child_env(os.environ), raw_path, err_path, a.timeout,
            stdin_text=review_command(a.review, a.max_findings) if review else a.prompt)
    finally:
        common.remove(settings_path, system_path)
    if waited == 'spawn':
        raise common.Refused(common.NOT_LAUNCHED.format(why=err_text))
    events = common.read_jsonl(raw_path)
    result = common.claude_result(events)
    judged, reason, denied = judge(result, rc, err_text, review)
    status = waited or judged
    reason = common.wrap_up(status, reason, err_text, raw_path, err_path)
    kept, where = conversation_kept(result['session'])
    return {'status': status, 'rc': rc, 'result': result, 'reason': reason, 'denied': denied, 'tools': tools_used(events),
            'norms': norms_n, 'raw': raw_path, 'kept': kept, 'where': where}


def footer_cells(a, ran, elapsed):
    """끝 줄 칸의 글 — 인자와 한 판의 사전(`run_once`)에서 짓는다."""
    result, ok = ran['result'], ran['status'] == 'ok'
    lane = 'write' if a.write else 'review' if a.review is not None else 'read'
    cells = {**common.shared_cells(ran['rc'], elapsed, common.tokens_text(result['usage']), None if ok else ran['raw']),
             'mode': f'mode={lane}', 'norms': f'norms={ran["norms"] or "-"}', 'model': f'model={result["model"]}',
             'tools': f'tools={common.counted(ran["tools"]) or "-"}',
             'resume': common.resume_cell('resume', result['session'], ran['kept'], ran['where'], RECEIVER)}
    if ok and ran['denied']:
        cells['denied'] = f'denied={ran["denied"]}'   # 리뷰 모드의 거절 — `judge`
    return cells


def build_parser():
    ap = common.base_parser('Claude 에게 일을 맡기고, 답과 끝 줄을 --out 파일로 받는다. 기본은 읽기만 한다.',
                            '받는 Claude 를 띄울 작업 자리 — 없는 폴더면 안 띄운다. --write 가 고치는 범위이기도 하다')
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT_SEC, metavar='SEC', help=f'시간 한도(초). 기본 {DEFAULT_TIMEOUT_SEC}')
    ap.add_argument('--model', metavar='NAME', help='받는 Claude 의 모델. 안 주면 사용자 설정의 모델로 뜬다')
    ap.add_argument('--resume', metavar='ID', help='이어 묻기 — 끝 줄 resume= 의 값을 그대로')
    ap.add_argument('--write', action='store_true', help='고치기 레인 — 작업 자리 안만 고친다(아래 「모드」)')
    ap.add_argument('--review', nargs='?', const='', metavar='TARGET',
                    help='리뷰 모드 — 값은 리뷰 대상(<pr#> · <가지> · <경로> 하나), 없으면 지금의 diff')
    ap.add_argument('--max-findings', metavar='N|all', help='리뷰 모드에서 그 스킬에 넘기는 한도 — 수나 all')
    return ap


def help_epilog():
    """`--help` 의 아래쪽 — 모드 · 끝 줄 · 이어 묻기 · 프롬프트 파일 · 종료 코드. 끝 줄 칸은 `FOOTER_FIELDS` 에서, 종료 코드는
    `EXIT` 에서 짓는다."""
    return '\n'.join([
        '모드(끝 줄 mode= 에 적힌다):',
        f'  read(기본)       읽기만 한다 — 보이는 도구가 {READ_TOOLS.replace(",", " · ")} 뿐이고 셸 · 쓰기 도구는 모델이 아예 못 본다.',
        '                   MCP 서버 · 스킬 · 훅은 끄고, 사용자 설정의 허락 규칙은 안 넘긴다. 목록 밖 호출은 묻지 않고 거절되며, 거절이 있으면 실패다.',
        '                   홈 규범(CLAUDE.md 와 `@경로` 가져오기)은 래퍼가 풀어 시스템 프롬프트로 싣는다(끝 줄 norms=) — 세 레인이 다 그렇다.',
        f'  --write          고치기 레인 — 편집 도구({" · ".join(WRITE_TOOLS)})를 더 보이되 허락은 작업 자리 안({WRITE_SCOPE})만이다. 셸은 끝내 안 연다.',
        '                   이어 물을 때도 다시 준다(안 주면 읽기 레인으로 이어진다).',
        f'  --review [대상]  리뷰 — 내장 리뷰 스킬({REVIEW_COMMAND} {REVIEW_LEVEL})을 켜고 셸 · 검증 에이전트({" · ".join(REVIEW_TOOLS)})를 더 보인다.',
        '                   셸은 Claude Code 가 읽기로 가르는 명령(git diff · git log · cat · grep 같은)만 서고 코드 돌리기 · 파일로 내보내기는 거절된다.',
        '                   그 거절은 울타리가 한 일이라 실패로 안 치고 끝 줄 denied= 로 남는다. 프롬프트 파일은 봉투로 홈 규범 뒤에 이어 시스템 프롬프트에 덧붙는다.',
        f'                   대상은 <pr#> · <가지> · <경로> 하나(깃발 꼴 · 등급 이름 {" · ".join(REVIEW_LEVEL_NAMES)} 는 안 받는다).',
        '                   --max-findings <수|all> 은 이 모드에서만 받는다. --write · --resume 과 같이 못 준다(`usage`).',
        '',
        *common.footer_help(FOOTER, FOOTER_FIELDS),
        '',
        '이어 묻기: 끝 줄 `resume=<id>` 의 값을 그대로 --resume 으로 준다. 고치기 레인이면 --write 도 다시 준다.',
        '  `resume=-` 는 대화 기록이 안 남았다는 뜻이다 — 새로 맡긴다.',
        '',
        *common.prompt_help(more=[
            '  홈 규범(CLAUDE.md 와 거기서 `@경로` 로 가져온 파일)은 래퍼가 풀어 시스템 프롬프트 파일로 덧붙인다 — 사용자 설정을 안 싣는',
            '  띄우기에서는 하네스가 CLAUDE.md 를 안 읽어서다. 리뷰 모드의 봉투는 그 파일에 규범 뒤로 이어 간다(파일은 끝나면 지운다).']),
        '',
        *common.exit_table(EXIT, STATUS_WORDS),
    ]) + '\n'


def review_problem(a):
    """리뷰 모드 인자가 틀린 까닭 — 없으면 None."""
    if a.review is None:
        return '--max-findings 는 --review 와 같이 준다' if a.max_findings else None
    if a.write or a.resume:
        return '--review 는 --write · --resume 과 같이 못 준다 — 리뷰는 읽기만 하는 새 대화다'
    if a.review and (not REVIEW_TARGET_RE.fullmatch(a.review) or a.review.lower() in REVIEW_LEVEL_NAMES):
        return f'--review 대상 {a.review!r} — 빈칸 없는 <pr#> · <가지> · <경로> 하나(깃발 꼴 · 등급 이름은 안 받는다)'
    if a.max_findings and not MAX_FINDINGS_RE.fullmatch(a.max_findings):
        return f'--max-findings {a.max_findings!r} — 1 이상의 수나 all'
    return None


def check_args(a):
    """이 러너의 인자 꼴 — 모델 이름과 리뷰 모드 인자. 틀리면 Refused."""
    common.check_claude_model(a.model)
    bad = review_problem(a)
    if bad:
        raise common.Refused(bad)


def run(a):
    check_args(a)
    cmd_head = head()
    if cmd_head is None:
        raise common.Refused(common.CLAUDE_MISSING)
    started = time.monotonic()
    ran = run_once(cmd_head, a)
    elapsed = int(time.monotonic() - started)
    footer = common.footer_line(FOOTER, FOOTER_FIELDS, ran['status'], footer_cells(a, ran, elapsed))
    common.write_answer(a.out, ran['status'], ran['result']['text'], footer, ran['reason'])
    return EXIT[ran['status']]


def main():
    return common.main(build_parser, help_epilog, run, FOOTER, EXIT)


if __name__ == '__main__':
    sys.exit(main())
