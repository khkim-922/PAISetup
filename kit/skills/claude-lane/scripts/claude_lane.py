"""셸과 제 격리 워크트리를 가진 헤드리스 Claude 레인(`claude -p`)을 띄우고, 끝나면 보고 · 비용 · 인증 · 거절 · 이어 묻기 값을 거둔다.

    python claude_lane.py --name <이름> --prompt-file <봉투> --out <보고 파일> --cwd <저장소>
                          [--base <가지>] [--billing subscription|api] [--key-env <환경변수 이름>] [--max-budget-usd <USD>]
                          [--model <이름>] [--effort <깊이>] [--timeout <초>]
    python claude_lane.py --resume <이름> --prompt-file <이어 줄 말> --out <보고 파일> --cwd <저장소> [...]

내는 것 — 띄우자마자 표준 출력에 시작 줄(트리 · 가지 · 피어 세션 이름) 하나, 끝나면 `--out` 에 보고(레인의 마지막 말)와 끝 줄
`[claude-lane] …`, 곁에 `<out>.result.json`(칸 전부) · `<out>.jsonl`(날 출력)을 쓰고 같은 끝 줄을 표준 출력에도 찍는다. 레인의 기록
(이어 묻기 값 · 결제 · 출발점)은 그 워크트리의 git 자리 `claude-lane/lane.json` 에 남아 트리를 걷으면 함께 걷힌다.
인자 · 끝 줄의 칸 · 종료 코드는 `--help` 가 든다. 왜 이렇게 띄우나와 잰 것은 `references/DESIGN.md` 가 든다.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

EXIT = {'ok': 0, 'failed': 1, 'billing': 1, 'budget': 2, 'quota': 2, 'empty': 2, 'timeout': 3, 'usage': 4}
FOOTER = '[claude-lane]'
# 갈래 낱말의 뜻 — `--help` 의 종료 코드 표가 `EXIT` 의 이름마다 단다. 갈래 낱말은 끝 줄의 첫 낱말이기도 하다
STATUS_WORDS = {'ok': '레인이 끝까지 돌고 보고를 냈다', 'failed': '실패했다(러너가 멈춘 것 포함)',
                'billing': '고른 결제와 다른 인증으로 돌았다(api 를 골랐는데 키가 안 셌다)',
                'budget': '지출 상한(--max-budget-usd)에 닿아 멈췄다 — 이어 묻기로 잇는다', 'quota': '한도 · 과부하',
                'empty': '빈 보고', 'timeout': '시간 초과 — 레인을 끊었다',
                'usage': '부르는 법이 틀렸다(인자 · 저장소 · 트리 · 키 환경변수 · 프롬프트 파일의 인코딩) 또는 Claude CLI 가 없다'}
LANE_NAME_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,47}')   # 트리 폴더 · 가지 · 피어 세션 이름에 같이 들어 빈칸 · `/` 를 안 받는다
TREE_PREFIX = 'lane-'                  # 트리 폴더 · 피어 세션 이름 머리 — 트리는 바탕의 `HARNESS_TREES` 자리에 선다
BRANCH_PREFIX = 'lane/'                # 레인 가지 머리
DEFAULT_BASE = 'main'                  # 트리가 뜨는 판 — 로컬 가지 이름(원격을 안 당긴다)
RECORD_DIR = 'claude-lane'             # 트리의 git 자리 안 기록 폴더 — 트리를 걷으면 git 이 함께 걷는다
RECORD_FILE = 'lane.json'
BILLINGS = ('subscription', 'api')
# 추론 깊이 — Claude CLI `--effort` 가 받는 낱말 그대로(`claude --help`). 안 주면 안 넘겨 CLI 가 사용자 설정을 따른다
EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
KEY_VAR = 'ANTHROPIC_API_KEY'          # Claude CLI 가 API 키로 읽는 이름 — api 결제는 이 이름에만, 레인 프로세스에만 싣는다
KEY_ENV_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# 요청이 Anthropic 으로 바로 가는 주소의 호스트 끝 — 이 길(또는 주소가 없을 때)에 선 `KEY_VAR` 는 Console 키다. 게이트웨이 자리의
#   `KEY_VAR` 는 그 게이트웨이의 키라 구독 결제에서도 둔다
DIRECT_HOST_SUFFIX = 'anthropic.com'
# push 막음 — 트리 밖으로 나가는 상태는 부모가 바꾼다. `git -C <자리> push` 꼴도 막는다. `git * push*` 처럼 넓히면 메시지에 push 가 든
#   커밋까지 막혀 쓰지 않는다. 가운데 `*` 뒤에는 `:*` 가 안 먹어(`git -C . push <원격>` 이 섰다) 빈칸 `*` 로 잇는다
PUSH_BAN = ['--disallowedTools', 'Bash(git push:*)', 'Bash(git push)', 'Bash(git -C * push *)', 'Bash(git -C * push)']
# 시간 한도 — Claude 부모의 배경 셸 한도(2 시간)보다 짧게 둬, 셸이 끊기 전에 러너가 레인을 끊고 끝 줄을 남긴다
LANE_TIMEOUT_SEC = 7000
BUDGET_RE = re.compile(r'[0-9]+(\.[0-9]+)?')
BUDGET_SUBTYPE = 'error_max_budget_usd'   # 상한에 닿은 결과의 subtype
GIT_TIMEOUT_SEC = 60
# 곁 파일 — 답 파일 이름 뒤에 붙는다. stderr 는 .md 로 둔다(회사 PC 의 DRM 이 .txt 를 감싼다)
RAW_SUFFIX, ERR_SUFFIX, RESULT_SUFFIX = '.jsonl', '.stderr.md', '.result.json'
# 프로세스가 살았나 묻기 — 윈도는 열쇠만 받아 종료 값을 읽는다(신호를 안 보낸다 — 윈도의 `os.kill` 은 프로세스를 끝낸다)
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259


# 러너 넷이 함께 쓰는 바탕은 곁에 깔린 스킬 agent-envelope 의 `runner_common.py` 가 들고, 싣는 이름은 그 스킬의 `handout.py` 에
# 적힌다. 그 부품을 못 실으면 여기서 말하고 끝낸다.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
try:
    import runner_common as common
    from runner_common import Refused
except ImportError as missing:
    print(f'{FOOTER} failed · 공유 부품이 없다 — {missing}. 스킬 agent-envelope 이 이 스킬 곁에 깔려야 한다(설치를 다시 돌린다)')
    sys.exit(EXIT['failed'])

# 끝 줄의 칸 — (이름, 뜻). 끝 줄을 짓는 `footer_line` 과 `--help` 가 같이 읽고, 차례가 끝 줄의 차례다
FOOTER_FIELDS = (
    common.shared_field('rc', '레인 프로세스의 '),
    common.shared_field('elapsed'),
    ('billing', '고른 결제 — subscription · api'),
    ('auth', '레인이 실제로 쓴 인증(날 출력 첫 줄의 apiKeySource) — api 면 ANTHROPIC_API_KEY 여야 한다. 못 읽으면 `-`'),
    ('cost', '`cost=$<USD>` — 레인이 센 비용(구독이면 한도로 치른 몫의 어림값)'),
    ('model', '레인이 쓴 모델'),
    ('turns', '레인의 턴 수'),
    ('denied', '거절된 도구 호출 `<이름>:<수>`(쉼표로 여럿), 없으면 `-` — 자동 모드 분류기와 push 막음이 한 일이다'),
    ('commits', '`commits=<N>` 출발점 뒤 레인 가지의 커밋 수 · `dirty=<N>` 커밋 안 한 경로 수'),
    ('resume', '`resume=<이름>` — 이어 묻기는 `--resume <이름>` 으로. 대화 id 가 안 남았으면 `-`'),
    ('tree', '레인의 워크트리 — 거두기는 agent-envelope 의 harvest_worktree.py 로'),
    ('result', f'칸 전부를 든 `<out>{RESULT_SUFFIX}` · 날 출력 `<out>{RAW_SUFFIX}`'),
)
# api 결제에서 레인 환경에서 걷는 것 — 다른 인증 값이 키를 앞지르거나, 게이트웨이 주소가 키를 그 게이트웨이로 보내지 않게
API_DROP_ENV = ('ANTHROPIC_AUTH_TOKEN', common.BASE_URL_ENV)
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


def child_env(billing, key_env, env=None):
    """레인 프로세스에 줄 환경 — 부른 세션의 표지를 걷고, api 결제면 `key_env` 의 값을 `KEY_VAR` 로 싣고 다른 인증 값 · 게이트웨이
    주소를 걷는다. 구독은 Claude CLI 가 제 설정으로 붙는 길이라 게이트웨이 값(사내)은 두고, Anthropic 으로 바로 가는 자리에 선
    Console 키만 걷는다 — 키로 띄운 레인이 다시 띄우는 구독 레인이 그 키를 물려받아 크레딧을 쓰지 않게. 키 값이 비었으면 Refused —
    값은 어디에도 안 찍는다."""
    env = dict(os.environ if env is None else env)
    out = common.claude_env(env)
    if billing != 'api':
        if direct_to_anthropic(env):
            out.pop(KEY_VAR, None)
        return out
    key = env.get(key_env or '') or ''
    if not key.strip():
        raise Refused(f'환경변수 {key_env} 에 키가 없다 — api 결제는 그 이름의 환경변수에 든 키를 레인에만 싣는다')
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


def lane_argv(name, model, effort, budget, session):
    """머리 뒤에 붙일 인자 — 프롬프트는 안 싣는다(표준 입력). 피어 세션 이름은 트리 폴더 이름과 같다. 빈 값은 그 깃발을 안 싣는다."""
    out = [*CLAUDE_ARGS, *PUSH_BAN, '--name', TREE_PREFIX + name]
    if model:
        out += ['--model', model]
    if effort:
        out += ['--effort', effort]
    if budget:
        out += ['--max-budget-usd', budget]
    if session:
        out += ['--resume', session]
    return out


def judge(result, rc, err_text, billing):
    """(갈래, 까닭). `result` 는 바탕 `claude_result` 의 것이다. 결제 약속(api 면 키가 셌다)과 지출 상한을 먼저 보고, 실패 · 한도는
    바탕이 가른다."""
    if billing == 'api' and result['auth'] != '-' and result['auth'] != KEY_VAR:
        return 'billing', f'api 결제를 골랐는데 레인이 {result["auth"]} 로 붙었다 — 키가 안 셌다'
    if result['subtype'] == BUDGET_SUBTYPE:
        return 'budget', '지출 상한에 닿았다'
    status, reason = common.claude_failure(result, rc, err_text)
    if status:
        return status, reason
    return ('ok', '') if result['text'].strip() else ('empty', '')


def lane_name(a):
    """부른 꼴에서 레인 이름을 낸다 — `--name`(새 레인)과 `--resume`(끝난 레인 잇기) 가운데 하나여야 하고 이름 꼴이 맞아야 한다.
    아니면 Refused."""
    if bool(a.name) == bool(a.resume):
        raise Refused('--name(새 레인)과 --resume(끝난 레인 잇기) 가운데 하나만 준다')
    name = a.name or a.resume
    if not LANE_NAME_RE.fullmatch(name):
        raise Refused(f'레인 이름 {name!r} — 영숫자로 열고 영숫자 · . · _ · - 만(48 자까지)')
    return name


def resumable(main, name):
    """이어 물을 레인의 (트리, 기록) — 트리가 있고 기록이 읽히고 레인이 끝났고 대화 id 가 남았을 때만. 아니면 Refused."""
    tree = tree_of(main, name)
    if not tree.is_dir():
        raise Refused(f'트리가 없다 — {tree}. 이미 거뒀으면 새 레인으로 띄운다')
    record = read_record(tree)
    if alive(record.get('pid')):
        raise Refused(f'레인이 아직 돈다(러너 pid {record["pid"]}) — 도는 레인에는 피어 세션 {TREE_PREFIX}{name} 에 SendMessage 로 '
                      '보내고, 이어 묻기는 끝 줄이 난 뒤에 한다')
    if not record.get('session'):
        raise Refused('레인 기록에 대화 id 가 없다 — 앞 판이 대화를 세우기 전에 멈췄다. 새 레인으로 띄운다')
    return tree, record


def inherited(a, record, name):
    """이 판의 값 — 준 인자가 이기고, 안 준 것은 앞 판 기록(새 레인이면 빈 기록)을 물려받는다. 키 환경변수 이름은 api 결제에서만
    물려받는다."""
    billing = a.billing or record.get('billing') or BILLINGS[0]
    budget = a.max_budget_usd or record.get('budget')
    return {'name': name, 'billing': billing, 'key_env': a.key_env or (record.get('key_env') if billing == 'api' else None),
            'budget': budget and str(budget), 'model': a.model or record.get('model'), 'effort': a.effort or record.get('effort')}


def check_values(values, a):
    """이 판의 값 꼴 — 결제와 키 환경변수 이름의 짝 · 지출 상한 · 모델 이름 · 시간 한도. 틀리면 Refused."""
    api, key_env, budget, model = values['billing'] == 'api', values['key_env'], values['budget'], values['model']
    if api and not (key_env and KEY_ENV_RE.fullmatch(key_env)):
        raise Refused('api 결제는 --key-env <키가 든 환경변수 이름> 을 준다(키 값이 아니라 이름)')
    if not api and a.key_env:
        raise Refused('--key-env 는 --billing api 와 같이 준다')
    if api and not budget:
        raise Refused('api 결제는 --max-budget-usd <USD> 로 지출 상한을 준다 — 크레딧을 쓰는 판이라 상한은 부르는 쪽이 정한다')
    if budget and not BUDGET_RE.fullmatch(budget):
        raise Refused(f'--max-budget-usd {budget!r} — 0 보다 큰 수')
    common.check_claude_model(model)
    if a.timeout <= 0:
        raise Refused('--timeout 은 1 이상의 초')


def settle(a):
    """인자 · 기록에서 이 판의 값을 정한다 → (본 사본, 트리 또는 None, 기록). 새 레인은 아직 트리를 안 세운다(None). 틀리면 Refused."""
    name = lane_name(a)
    main = main_checkout(a.cwd)
    tree, record = resumable(main, name) if a.resume else (None, {})
    values = inherited(a, record, name)
    check_values(values, a)
    record.update(values)
    return main, tree, record


def prepare(a):
    """띄울 채비 → (트리, 기록, 레인 환경, 띄울 머리). 값 · 환경 · 머리를 다 본 뒤에 새 레인의 트리를 세워, 못 띄울 판에 빈 트리가
    안 남는다. 도는 동안의 표(러너 pid)를 기록에 남긴다 — 러너가 끊겨 남아도 그 pid 가 죽어 있어 이어 묻기를 안 막는다. 어느
    걸음이든 틀리면 Refused."""
    main, tree, record = settle(a)
    env = child_env(record['billing'], record['key_env'])
    head = common.claude_head()
    if head is None:
        raise Refused(common.CLAUDE_MISSING)
    if tree is None:
        tree, base_sha = make_tree(main, record['name'], a.base)
        record.update({'tree': str(tree), 'branch': BRANCH_PREFIX + record['name'], 'base': a.base, 'base_sha': base_sha})
    record['pid'] = os.getpid()
    save_record(tree, record)
    return tree, record, env, head


def close_record(tree, record, session, out):
    """끝난 판을 기록에 적는다 — 도는 동안의 표를 걷고, 대화 id(있으면)와 이 판의 보고 파일을 남긴다."""
    record.pop('pid', None)
    if session:
        record['session'] = session
    record.setdefault('runs', []).append(out)
    save_record(tree, record)


def alive(pid):
    """러너 프로세스 `pid` 가 살았나 — 레인 프로세스는 러너와 함께 끝나 러너가 살았으면 레인이 돈다. 없거나 못 물으면 거짓."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
        except PermissionError:
            return True
        except OSError:
            return False
        return True
    import ctypes
    kernel = ctypes.windll.kernel32
    handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == STILL_ACTIVE
    finally:
        kernel.CloseHandle(handle)


def launch(cmd, tree, env, prompt, out, timeout):
    """레인을 한 번 띄워 끝까지 지켜본다 → (갈래 또는 None, 종료 코드, stderr 글). 날 출력은 `<out>.jsonl` 에 남기고, 빈 stderr 파일은
    걷는다. 못 띄웠으면 Refused."""
    err_path = out + ERR_SUFFIX
    waited, rc, err_text = common.watch(cmd, str(tree), env, out + RAW_SUFFIX, err_path, timeout, stdin_text=prompt)
    if waited == 'spawn':
        raise Refused(common.NOT_LAUNCHED.format(why=err_text))
    if not err_text.strip():
        common.remove(err_path)
    return waited, rc, err_text


def started_line(tree, record, out):
    """띄우자마자 표준 출력에 찍을 시작 줄 — 트리 · 가지 · 출발점 · 결제 · 피어 세션 이름 · 끝 줄이 설 자리."""
    return (f'{FOOTER} 떴다 · 트리 {tree} · 가지 {record["branch"]} · 출발 {record["base_sha"][:8]} · 결제 {record["billing"]} · '
            f'피어 세션 {TREE_PREFIX}{record["name"]} — 도는 동안 부모 Claude 세션은 ListAgents 에서 이 이름을 찾아 SendMessage 로 '
            f'고침을 보낼 수 있다 · 끝 줄은 {out}')


def footer_cells(facts, name, denied_names, out):
    """끝 줄 칸의 글 — 한 판의 칸 전부(`facts` — `.result.json` 에 쓰는 것)와 레인 이름 · 거절된 도구 이름들에서 짓는다."""
    cost = facts['cost_usd']
    return {**common.shared_cells(facts['rc'], facts['elapsed_sec']), 'billing': f'billing={facts["billing"]}',
            'auth': f'auth={facts["auth"]}', 'cost': f'cost=${cost:.4f}' if isinstance(cost, (int, float)) else 'cost=-',
            'model': f'model={facts["model"]}', 'turns': f'turns={facts["turns"] if facts["turns"] is not None else "-"}',
            'denied': f'denied={common.counted(denied_names) or "-"}', 'commits': f'commits={facts["commits"]} dirty={facts["dirty"]}',
            'resume': f'resume={name if facts["session"] else "-"}', 'tree': f'tree={facts["tree"]}',
            'result': f'result={out}{RESULT_SUFFIX} · {out}{RAW_SUFFIX}'}


def save_result(out, facts):
    """한 판의 칸 전부를 `<out>.result.json` 에 쓴다."""
    with open(out + RESULT_SUFFIX, 'w', encoding='utf-8') as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)


def run(a):
    out = os.path.abspath(a.out)
    tree, record, env, head = prepare(a)
    print(started_line(tree, record, out), flush=True)
    started = time.monotonic()
    cmd = head + lane_argv(record['name'], record['model'], record.get('effort'), record['budget'],
                           record.get('session') if a.resume else None)
    waited, rc, err_text = launch(cmd, tree, env, a.prompt, out, a.timeout)
    elapsed = int(time.monotonic() - started)
    result = common.claude_result(common.read_jsonl(out + RAW_SUFFIX))
    judged, reason = judge(result, rc, err_text, record['billing'])
    status = waited or judged
    session = result['session'] or result['started_session']   # 결과 없이 끊긴 판도 시작 줄의 id 로 잇는다
    close_record(tree, record, session, out)
    commits, dirty = tree_state(tree, record['base_sha'])
    facts = {'status': status, 'reason': reason, 'rc': rc, 'elapsed_sec': elapsed, 'billing': record['billing'],
             'auth': result['auth'], 'cost_usd': result['cost'], 'model': result['model'], 'turns': result['turns'],
             'session': session, 'denials': result['denials'], 'commits': commits, 'dirty': dirty,
             'tree': str(tree), 'branch': record['branch'], 'base_sha': record['base_sha']}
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
    ap.add_argument('--base', default=DEFAULT_BASE, metavar='REF', help=f'트리가 뜨는 본 사본의 판. 기본 {DEFAULT_BASE}(로컬)')
    ap.add_argument('--billing', choices=BILLINGS, help='결제 — subscription(기본 · claude 가 제 설정으로 붙는다) · api(--key-env 의 키)')
    ap.add_argument('--key-env', metavar='VAR', help='api 결제의 키가 든 환경변수 이름 — 값은 레인 프로세스에만 실린다')
    ap.add_argument('--max-budget-usd', metavar='USD', help='이 판의 지출 상한 — api 결제면 꼭 준다. 이어 묻기는 앞 판 값을 물려받는다')
    ap.add_argument('--model', metavar='NAME', help='레인의 모델 — 무게마다의 이름은 agent-envelope 의 models.conf')
    ap.add_argument('--effort', choices=EFFORTS, metavar='LEVEL',
                    help=f'레인의 추론 깊이 — {" · ".join(EFFORTS)}. 안 주면 안 넘겨 Claude CLI 가 사용자 설정을 따른다')
    ap.add_argument('--timeout', type=int, default=LANE_TIMEOUT_SEC, metavar='SEC', help=f'시간 한도(초). 기본 {LANE_TIMEOUT_SEC}')
    return ap


def help_epilog():
    """`--help` 의 아래쪽 — 레인 · 결제 · 끝 줄 · 이어 묻기 · 프롬프트 파일 · 종료 코드. 끝 줄 칸은 `FOOTER_FIELDS` 에서, 종료 코드는
    `EXIT` 에서 짓는다."""
    return '\n'.join([
        '레인:',
        f'  본 사본의 --base 에서 트리 {"/".join(common.HARNESS_TREES)}/{TREE_PREFIX}<이름> 과 가지 {BRANCH_PREFIX}<이름> 을 세우고 그 트리에서 claude -p 를 띄운다.',
        '  권한은 자동 모드(분류기가 가르고 .claude/ 아래 편집도 선다) · 묻는 창은 아무도 안 받아 묻는 대신 거절된다(끝 줄 denied=).',
        f'  셸 · 편집 · 스킬 · 홈 규범 · 사용자 설정 · 훅은 대화형 세션과 같이 실린다. {" ".join(PUSH_BAN[1:])} 는 막는다 — 트리 밖으로 나가는 상태는 부모 몫이다.',
        '  표준 출력: 띄우자마자 시작 줄(트리 · 가지 · 피어 세션 이름), 끝나면 끝 줄. 도는 동안 같은 PC 의 Claude 세션에는 피어 세션',
        f'  {TREE_PREFIX}<이름> 으로 보여 SendMessage 로 고침을 보낼 수 있다.',
        '',
        '결제:',
        '  subscription(기본)  Claude CLI 가 제 설정으로 붙는다 — 사외는 claude 로그인(구독 한도), 사내는 그 자리의 게이트웨이 값.',
        f'                      Anthropic 으로 바로 가는 자리에 선 {KEY_VAR}(키로 띄운 레인이 물려받은 Console 키)만 걷는다 — 게이트웨이 키는 둔다.',
        f'  api                 --key-env 이름의 환경변수 값을 레인 프로세스에만 {KEY_VAR} 로 싣고 {" · ".join(API_DROP_ENV)} 를 걷는다.',
        '                      --max-budget-usd 가 꼭 선다. 끝 줄 auth= 가 ANTHROPIC_API_KEY 가 아니면 billing 으로 끝난다. 키 값은 어디에도 안 찍는다.',
        '',
        *common.footer_help(FOOTER, FOOTER_FIELDS, where='--out 파일의 맨 끝 줄이자 표준 출력의 끝 줄이다',
                            more=['  --out 의 끝 줄 앞은 레인의 마지막 말(보고)이다.']),
        '',
        '이어 묻기: --resume <이름> --prompt-file <이어 줄 말> --out <새 보고 파일> --cwd <저장소>. 같은 트리에서 대화 id 로 잇고,',
        '  결제 · 키 환경변수 이름 · 상한 · 모델 · 추론 깊이는 앞 판 기록을 물려받는다(주면 이긴다). 트리를 거두면 기록도 함께 걷혀 못 잇는다.',
        '',
        *common.prompt_help(),
        '',
        *common.exit_table(EXIT, STATUS_WORDS),
    ]) + '\n'


def main():
    return common.main(build_parser, help_epilog, run, FOOTER, EXIT, echo=True)


if __name__ == '__main__':
    sys.exit(main())
