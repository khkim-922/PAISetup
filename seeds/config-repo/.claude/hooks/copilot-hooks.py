"""GitHub Copilot CLI 훅 어댑터 — 셸 실수 문 · 게이트 건너뛰기 물음 · PowerShell UTF-8 BOM 보정 · 알림 셋 · 홈 세션 시작 · 컨텍스트 알림을 Copilot 의 꼴로 건넨다.

    <cmd.exe> /d /c if exist <이 파일> if exist <해석기> <해석기> -X utf8 <이 파일> <갈래> || exit 0     (Copilot 이 띄우는 꼴)
      갈래 session-start      < sessionStart 입력           (세션 시작 · timeout 600초)
      갈래 prompt-transformed < userPromptTransformed 입력  (컨텍스트 알림)
      갈래 pre-tool           < preToolUse 입력             (matcher 셸)
      갈래 post-tool          < postToolUse 입력            (matcher 쓰기 도구 · 하위 에이전트)
    python -X utf8 copilot-hooks.py install --config ~/.copilot/settings.json
    python -X utf8 copilot-hooks.py remove  --config ~/.copilot/settings.json

**왜 어댑터인가.** 몸통은 Claude 훅 꼴(`tool_name` · `tool_input`)을 받는다. Copilot 은 제 이벤트(`preToolUse` 따위)에
`toolName` · `toolArgs` 를 주고, 도구 이름 · 열쇠도 다르다. 판정은 몸통의 것을 불러 쓰고 여기서는 꼴만 바꾼다. 입력 · 출력 꼴은
Copilot 문서 「Hooks reference」의 것이고(<https://docs.github.com/en/copilot/reference/hooks-reference>), `task` 의 인자 꼴은 Copilot
세션 기록에 남은 실제 호출에서 떴다. 무엇을 언제 싣나는 갈래마다의 손(「훅 넷」)과 그것이 부르는 판정의 머리가 든다. 그림 문 ·
이어 묻기 값 · 멈춤 메모는 안 싣는다 — Copilot 에 확장자 필터나 그 사고가 없다.

**모델에게 닿는 자리.** preToolUse 는 막는 출력(`permissionDecision` · `permissionDecisionReason`)의 까닭만 모델에 닿고 결정 없는
덧말은 버려진다. postToolUse · sessionStart 는 맨 위 `additionalContext` 로, userPromptTransformed 는 `modifiedTransformedPrompt` 로
닿는다. postToolUse 는 도구가 잘 끝난 뒤에만 돈다.

**`ask` 는 그대로 넘긴다.** 셸 실수 문과 게이트 물음은 사람에게 묻는 훅이라, 대화형 Copilot 에서는 사람에게 묻는다. Copilot 의
autopilot 모드(설치기가 심는다)와 `-p` 에서는 Copilot 이 `ask` 를 막기로 바꾸고 까닭은 그대로 모델에 닿는다. 묻기와 막기가
함께 서면 막기다(Copilot 도 하나라도 막으면 막는다) — 까닭은 다 잇는다.

**게이트 물음 · 세션 시작은 세션 저장소의 껍데기를 부른다.** 게이트 물음의 저장소 등록은 Copilot 에서 아무것도 안 하게 서 있다
(껍데기 머리말).
⚠ **Copilot 이 신뢰한 폴더에서만 부른다** — 남이 만든 저장소의 껍데기를 우리 홈 훅이 돌리면 Copilot 의 폴더 신뢰를 건너뛴다.

**재다 져도 막지 않는다** — Copilot 은 preToolUse 훅이 0 이 아닌 값으로 끝나거나 못 뜨면 그 도구 호출을 막는다. 깨진 훅
하나가 Copilot 의 모든 셸 호출을 막는 것이 이 어댑터가 막아야 할 사고다. 그래서 세 겹이다:
  · 등록 — `cmd.exe` 가 이 파일과 해석기가 있을 때만 띄우고, 해석기가 0 이 아닌 값으로 끝나면 0 으로 바꾼다(`|| exit 0`).
    해석기를 지우거나 판을 옮기거나 이 파일이 문법 오류여도 막지 않고 지나간다. `cmd.exe` 는 윈도에 늘 있다
  · 갈래 — 모르는 갈래(등록과 이 파일의 판이 어긋난 자리)는 아무것도 안 내고 0 이다
  · 판정 — 몸통마다 따로 감싸 하나가 져도 나머지는 선다. 진 사실은 stderr 한 줄로 남긴다
⚠ **둘 것에는 아무것도 안 낸다** — `"allow"` 는 Copilot 의 권한 묻기를 건너뛰게 한다. 우리 훅이 사람의 권한 설정을 넓히면
   안 된다.

**배선도 이 파일이 든다** — `install` 이 Copilot 사용자 설정(`settings.json`)의 `hooks` 에 이벤트마다 우리 항목 하나를 얹는다.
우리 항목은 인자에 이 파일 이름(`copilot-hooks.py`)이 선 것이다 — 항목에 우리 표지 열쇠를 안 단다: 그 파일의 `hooks` 칸은 항목
하나라도 틀리면 칸째 버려져 사람의 훅까지 죽는다. 다시 깔면 그 자리에서 지금 꼴로 갈고, 남의 항목 · 다른 열쇠 · BOM · 줄끝 ·
들여쓰기는 둔다. `remove` 는 우리 항목만 걷고, 걷어서 빈 이벤트 · 빈 `hooks` 는 지운다 — 우리 항목이 없던 빈 칸은 둔다.
⚠ 명령 글자는 셸을 안 지나 `exec` · `args` 로 간다 — 인자에 빈칸 · `cmd.exe` 가 가르는 글자가 들면 Copilot 이 따옴표를 치는데
  `cmd.exe` 는 그 따옴표 꼴을 모른다. 그래서 그런 폴더는 8.3 짧은 이름으로 바꾸고, 그것도 안 되면 안 심고 까닭을 낸다.
⚠ 해석기는 `install` 을 돌린 해석기(`sys.executable`)다 — 설치기가 다시 돌 때마다 그 자리로 갈린다.
⚠ 못 읽는 파일(JSON 이 아님 · 맨 위가 표가 아님 · `hooks` 나 이벤트 칸의 꼴이 다름)은 안 건드리고 까닭을 낸다.

출력 계약(`install` · `remove`) — 한 줄에 하나:
  CHANGED=0|1 · BACKUP=<경로>(고쳐 쓴 판에만) · ERROR=<까닭>(아무것도 안 썼다 · 종료 1)
"""
import functools
import importlib.util
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT_NAME = 'copilot-hooks.py'   # 우리 항목을 알아보는 표지 — 등록 인자에 선 이 이름

# Copilot 의 도구 — 이름과 인자 열쇠
SHELL_TOOL = 'powershell'           # 윈도의 셸 — 인자 `command`
EDITOR_TOOL = 'str_replace_editor'  # `command` 로 갈린다 — view · create · str_replace · insert
EDITOR_WRITES = ('create', 'str_replace', 'insert')
PATCH_TOOL = 'apply_patch'          # 인자가 패치 글 하나
PATH_WRITE_TOOLS = ('create', 'edit')
PATH_KEY = 'path'
COMMAND_KEY = 'command'
TASK_TOOL = 'task'                  # 하위 에이전트 — 인자 `agent_type` · `prompt`
TASK_AGENT_KEY = 'agent_type'
TASK_PROMPT_KEY = 'prompt'
REVIEW_AGENT = 'code-review'        # 내장 리뷰 에이전트
PRE_TOOLS = (SHELL_TOOL,)
POST_TOOLS = (PATCH_TOOL,) + PATH_WRITE_TOOLS + (EDITOR_TOOL, TASK_TOOL)

# 몸통 — 이 파일 곁에 같이 실린다
SHELL_SLIP_BODY = 'shell-slip.py'
BOM_BODY = 'codex-safety-hooks.py'
NOTES_BODY = 'note-hooks.py'         # 알림 셋 · Git bash 찾기
CONTEXT_ALERT_BODY = 'context-alert.py'   # 컨텍스트 알림 몸통(`step` · `tail_lines`)
AGY_ADAPTER = 'agy-hooks.py'         # `short_path` 의 진본
MERGER_FILE = 'codex-hook-install.py'   # 원본을 떠 두고 고쳐 쓰며 `BACKUP=` 줄을 내는 손(`write_reporting`)의 진본 — 곁에 같이 실린다
SHELL_DIALECT_TOOL = 'PowerShell'    # 셸 실수 문의 도구 이름 — 그 문법으로 가른다

GATE_SCRIPT = ('.claude', 'hooks', 'gate-bypass-ask.sh')
GATE_NEEDLE = 'git'                  # 껍데기의 두 글롭이 다 요구하는 글자 — 없으면 bash 를 안 띄운다(띄우는 값이 셸 호출마다 붙는다)
SESSION_START_SCRIPT = ('.claude', 'hooks', 'session-start.sh')
REPO_SETTINGS = ('.claude', 'settings.json')
CONFIG_REPO_FILE = 'deploy.ps1'
CONFIG_REPO_DIR = 'memory'
TRUST_KEY = 'trustedFolders'
TRUST_FILES = ('config.json', 'settings.json')
ALLOW_ALL_ENV = 'COPILOT_ALLOW_ALL'

SESSION_STATE_DIR = 'session-state'
EVENTS_FILE = 'events.jsonl'
SESSION_ID_RE = re.compile(r'^[A-Za-z0-9_-]+$')
USAGE_EVENT = 'session.usage_record'
COMPACT_START_EVENT = 'session.compaction_start'
COMPACT_DONE_EVENT = 'session.compaction_complete'
MODEL_CHANGE_EVENT = 'session.model_change'
SESSION_START_EVENT = 'session.start'
LONG_CONTEXT_TIER = 'long_context'
USAGE_TOKEN_TYPES = ('input', 'cache_read', 'cache_write')

DECISION_RANK = {'ask': 1, 'deny': 2}   # 함께 서면 큰 쪽 — 하나라도 막으면 막는다
HOOK_TIMEOUT = 10                    # 초 — Copilot 은 넘기면 지나간다
SESSION_START_TIMEOUT = 600          # 초 — 세션 시작 훅(당김 · 동기화 · 신뢰 심기)은 Claude 와 같은 한도
HOOKS_KEY = 'hooks'
EVENTS = {'sessionStart': ('session-start', None, SESSION_START_TIMEOUT),
          'userPromptTransformed': ('prompt-transformed', None, HOOK_TIMEOUT),
          'preToolUse': ('pre-tool', PRE_TOOLS, HOOK_TIMEOUT),
          'postToolUse': ('post-tool', POST_TOOLS, HOOK_TIMEOUT)}   # 이벤트 → (갈래, matcher 도구 또는 None, 시한)
CMD_UNSAFE = set(' \t&|<>^%"()')     # 따옴표 없이 cmd.exe 를 건너는 낱말에 못 드는 글자
BACKUP_SUFFIX = '.before-paisetup-'
DEFAULT_INDENT = 2


# ── 꼴 바꾸기 ────────────────────────────────────────────────────────────────────
@functools.lru_cache(maxsize=None)
def load(name, filename):
    """곁의 몸통을 모듈로 한 번 부른다 — 이름에 `-` 가 들어 import 문으로는 못 부른다."""
    sys.dont_write_bytecode = True   # 씨앗 자리는 거울로 깔린다 — 캐시를 흘리지 않는다
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def json_table(text):
    """JSON 글 → 표. 글이 JSON 이 아니거나 맨 위가 표가 아니면 None."""
    try:
        o = json.loads(text)
    except ValueError:
        return None
    return o if isinstance(o, dict) else None


def tool_call(data):
    """(도구 이름, 인자) — 인자는 표이거나(셸 · 읽기) 글이다(`apply_patch` 의 패치 글). Copilot 문서는 인자를 JSON 글로도
    적어, 표로 풀리는 글은 표로 받는다 — 패치 글은 JSON 이 아니라 글 그대로 남는다."""
    args = data.get('toolArgs')
    table = json_table(args) if isinstance(args, str) else None
    return str(data.get('toolName') or ''), args if table is None else table


def strip_win_prefix(path):
    """윈도 확장 경로 접두어(`\\\\?\\`)를 벗긴다 — Copilot 데스크탑이 그 꼴로 `cwd` 를 줘 `trustedFolders` 비교가 어긋난다."""
    if path.startswith('\\\\?\\UNC\\'):
        return '\\\\' + path[8:]
    if path.startswith('\\\\?\\'):
        return path[4:]
    return path


def session_cwd(data):
    raw = str(data.get('cwd') or '')
    return strip_win_prefix(raw) if raw else os.getcwd()


def decision_of(text):
    """게이트 껍데기의 출력(Claude 꼴 `hookSpecificOutput`) → (결정, 까닭). 묻기 · 막기가 아니면 (None, '')."""
    inner = (json_table(text) or {}).get('hookSpecificOutput')
    decision = inner.get('permissionDecision') if isinstance(inner, dict) else None
    if decision not in DECISION_RANK:
        return None, ''
    return decision, str(inner.get('permissionDecisionReason') or '')


def added_context(text):
    """postToolUse · sessionStart 의 답 — 모델에 닿을 덧말. 글이 없으면 아무것도 안 낸다."""
    return json.dumps({'additionalContext': text}, ensure_ascii=False) if text else ''


def guarded(label, fn, *args, failed=(None, '')):
    """판정 하나를 감싼다 — 지면 stderr 한 줄을 남기고 `failed` 다(머리말 「재다 져도 막지 않는다」)."""
    try:
        return fn(*args)
    except BaseException as e:  # noqa: BLE001 — 몸통의 종료(`SystemExit`)까지 받는다
        sys.stderr.write('Copilot 훅 %s — 재다 졌다(%s)\n' % (label, type(e).__name__))
        return failed


# ── 판정 ─────────────────────────────────────────────────────────────────────────
def shell_slip(command):
    """셸 실수 문 — 레인 러너가 띄운 세션(레인 표지 환경값)이면 레인의 판(설치기는 읽기만 하는 판 밖에서 막기)으로 가른다."""
    slip = load('shell_slip', SHELL_SLIP_BODY)
    return slip.judge(command, SHELL_DIALECT_TOOL, lane=slip.is_lane({}, os.environ))


def find_repo_script(cwd, rel_parts):
    """(저장소 뿌리, 스크립트) — 세션 자리에서 `.git` 이 선 자리까지 거슬러 올라 처음 만난 스크립트. 없으면 None.
    ⚠ 자리를 링크 끝으로 풀지 않는다 — 신뢰 목록은 사람이 쓴 꼴(매핑 드라이브 · subst)이라, 풀면 같은 폴더가 안 맞는다."""
    here = pathlib.Path(os.path.abspath(cwd))
    for d in (here,) + tuple(here.parents):
        script = d.joinpath(*rel_parts)
        if script.is_file():
            return d, script
        if (d / '.git').exists():
            return None
    return None


def run_repo_script(root, script, payload):
    """저장소의 껍데기를 그 뿌리에서 돌린 stdout — bash 가 없으면 None."""
    return load('note_hooks', NOTES_BODY).run_shell_hook(script, payload, {'CLAUDE_PROJECT_DIR': str(root)}, str(root))


def copilot_home():
    return pathlib.Path(os.environ.get('COPILOT_HOME') or pathlib.Path.home() / '.copilot')


def read_jsonc(path):
    """Copilot 홈의 설정 표 — 머리의 `//` 줄을 걷고 읽는다. 못 읽으면 빈 표."""
    try:
        text = path.read_text(encoding='utf-8-sig')
    except OSError:
        return {}
    return json_table('\n'.join(ln for ln in text.splitlines() if not ln.lstrip().startswith('//'))) or {}


def trusted_folders():
    """Copilot 설정의 `trustedFolders` 경로 목록(원래 차례)."""
    out = []
    for name in TRUST_FILES:
        folders = read_jsonc(copilot_home() / name).get(TRUST_KEY)
        for f in folders if isinstance(folders, list) else ():
            if isinstance(f, str) and f.strip():
                out.append(os.path.abspath(os.path.expanduser(f)).rstrip('\\/'))
    return out


def trusted(root):
    """Copilot 이 이 저장소를 신뢰했나 — `COPILOT_ALLOW_ALL=true` 이거나 `trustedFolders` 가운데 그 자리 또는 그 위가 있다."""
    if os.environ.get(ALLOW_ALL_ENV) == 'true':
        return True
    target = os.path.normcase(os.path.abspath(str(root))).rstrip('\\/')
    for folder in trusted_folders():
        base = os.path.normcase(folder)
        if target == base or target.startswith(base + os.sep):
            return True
    return False


def repo_registers_session_start(root):
    """저장소 `.claude/settings.json` 이 이미 `session-start.sh` 를 걸고 있나 — Copilot 이 저장소 훅으로 직접 돌리므로 겹치지 않게."""
    try:
        text = root.joinpath(*REPO_SETTINGS).read_text(encoding='utf-8-sig')
    except OSError:
        return False
    return SESSION_START_SCRIPT[-1] in text


def config_repo_hook():
    """신뢰된 설정 저장소(`deploy.ps1` + `memory/` + `.claude/hooks/session-start.sh`) — 없으면 None."""
    candidates = [pathlib.Path(f) for f in trusted_folders()]
    own_root = HERE.parent.parent
    if trusted(own_root):
        candidates.append(own_root)
    for d in candidates:
        script = d.joinpath(*SESSION_START_SCRIPT)
        if (d / CONFIG_REPO_FILE).is_file() and (d / CONFIG_REPO_DIR).is_dir() and script.is_file():
            return d, script
    return None


def own_events(ca, events_path):
    """본 대화의 세션 기록 (종류, 내용) — 끝에서부터. 하위 에이전트의 기록(`agentId`)은 창도 사용량도 본 대화의 것이 아니라 뺀다."""
    for raw in ca.tail_lines(events_path):
        obj = json_table(raw) if b'session.' in raw else None
        if obj and not obj.get('agentId') and isinstance(obj.get('data'), dict):
            yield obj.get('type'), obj['data']


def used_tokens(etype, d):
    """그 기록이 대는 본 대화의 크기 — 사용량 기록의 입력 토큰 합이거나 압축 뒤 잔량. 안 대는 기록이면 None."""
    if etype == COMPACT_DONE_EVENT:
        done = d.get('outcome') == 'applied' or d.get('success') is True
        return d['postCompactionTokens'] if done and isinstance(d.get('postCompactionTokens'), int) else None
    if etype != USAGE_EVENT:
        return None
    details = ((d.get('usage') or {}).get('copilotUsage') or {}).get('tokenDetails')
    return sum(x['tokenCount'] for x in (details if isinstance(details, list) else ())
               if isinstance(x, dict) and x.get('tokenType') in USAGE_TOKEN_TYPES and isinstance(x.get('tokenCount'), int)) or None


def window_size(ca, etype, d):
    """그 기록이 대는 창 크기 — 압축 시작의 `tokenLimit` 이거나 세션 · 모델의 `contextTier`. 안 대는 기록이면 None."""
    if etype == COMPACT_START_EVENT:
        limit = d.get('tokenLimit')
        return limit if isinstance(limit, int) and limit > 0 else None
    if etype in (MODEL_CHANGE_EVENT, SESSION_START_EVENT) and isinstance(d.get('contextTier'), str):
        return ca.WINDOW_1M if d['contextTier'] == LONG_CONTEXT_TIER else ca.WINDOW_200K
    return None


def copilot_usage(ca, events_path):
    """`events.jsonl` 에서 본 대화의 (현재 사용 토큰, 창 크기) — 저마다 그것을 대는 마지막 기록에서. 사용량 기록이 없으면 None."""
    used = win = None
    for etype, d in own_events(ca, events_path):
        used = used_tokens(etype, d) if used is None else used
        win = window_size(ca, etype, d) if win is None else win
        if used is not None and win is not None:
            break
    if used is None:
        return None
    win = win or ca.WINDOW_200K
    return used, ca.WINDOW_1M if used > win else win


def context_alert_note(data):
    """Copilot 세션의 컨텍스트 알림 문구 — 몸통의 문턱을 안 넘었거나 세션 기록이 없으면 ''. 기본 창(200k)은 몸통의 작은 창 하한
    아래라 조용하고, `long_context`(1M)에서 문턱을 처음 넘을 때 한 번 선다."""
    sid = str(data.get('sessionId') or '')
    if not SESSION_ID_RE.match(sid):
        return ''
    events = copilot_home() / SESSION_STATE_DIR / sid / EVENTS_FILE
    if not events.is_file():
        return ''
    ca = load('context_alert', CONTEXT_ALERT_BODY)
    got = copilot_usage(ca, str(events))
    return (ca.step(sid, *got) or '') if got is not None else ''


def gate_bypass(command, cwd):
    """세션 저장소의 게이트 물음 껍데기 — 그 답을 (결정, 까닭)으로. 껍데기 · 신뢰 · bash 가 없으면 (None, '')."""
    # 입력에 세션 자리를 안 싣는다 — 껍데기는 입력 글 전체에서 글자를 찾아, 자리 이름의 `git` 이 git 아닌 명령을 묻게 한다
    payload = json.dumps({'hook_event_name': 'PreToolUse', 'tool_name': SHELL_DIALECT_TOOL,
                          'tool_input': {'command': command}}, ensure_ascii=False)
    if GATE_NEEDLE not in payload:
        return None, ''
    found = find_repo_script(cwd, GATE_SCRIPT)
    if not found or not trusted(found[0]):
        return None, ''
    return decision_of(run_repo_script(*found, payload) or '')


def written_paths(name, args):
    """쓰기 도구가 쓴 경로들 — `apply_patch` 는 패치 글의 머리 줄(지운 파일은 빼고), 나머지는 `path`. 쓰기가 아니면 []."""
    if name == PATCH_TOOL and isinstance(args, str):
        return list(load('codex_safety_hooks', BOM_BODY).patch_paths(args))
    if isinstance(args, dict) and (name in PATH_WRITE_TOOLS
                                   or (name == EDITOR_TOOL and args.get(COMMAND_KEY) in EDITOR_WRITES)):
        return [p for p in (args.get(PATH_KEY),) if isinstance(p, str) and p]
    return []


def add_boms(paths, cwd):
    bom = load('codex_safety_hooks', BOM_BODY)
    for p in paths:
        bom.add_bom(p, cwd)


def task_note(args):
    """`task` 띄우기에 붙일 알림 — 리뷰 에이전트면 리뷰 지적(일을 맡긴 봉투가 아니라 리뷰를 받은 자리다), 아니면 봉투 꼬리(종류
    파일은 Copilot 의 스킬 홈에서 찾는다). 인자가 아는 꼴이 아니면 ''."""
    if not isinstance(args, dict):
        return ''
    agent, prompt = args.get(TASK_AGENT_KEY), args.get(TASK_PROMPT_KEY)
    if not isinstance(agent, str) or not isinstance(prompt, str):
        return ''
    notes = load('note_hooks', NOTES_BODY)
    return notes.review_fix() if agent == REVIEW_AGENT else notes.envelope_tail(prompt, copilot_home())


# ── 훅 넷 ────────────────────────────────────────────────────────────────────────
def session_start_script(cwd):
    """(뿌리, 세션 시작 껍데기) — 세션 저장소의 것, 그 파일이 없는 자리면 설정 저장소의 것. 저장소 설정이 이미 걸었거나 신뢰 안
    한 저장소면 None."""
    found = find_repo_script(cwd, SESSION_START_SCRIPT)
    if not found:
        return config_repo_hook()
    return None if repo_registers_session_start(found[0]) or not trusted(found[0]) else found


def session_start(data):
    """sessionStart — 세션 시작 껍데기를 돌리고, 출력이 있으면 `additionalContext` 로 건넨다."""
    found = session_start_script(session_cwd(data))
    return added_context((run_repo_script(*found, json.dumps(data, ensure_ascii=False)) or '').strip()) if found else ''


def prompt_transformed(data):
    """userPromptTransformed — 컨텍스트 알림이 서면 `modifiedTransformedPrompt` 뒤에 덧붙인다(화면 타임라인은 그대로)."""
    transformed = data.get('transformedPrompt')
    if not isinstance(transformed, str) or not transformed:
        return ''
    note = guarded('context-alert', context_alert_note, data, failed='')
    if not note:
        return ''
    return json.dumps({'modifiedTransformedPrompt': transformed + '\n\n' + note}, ensure_ascii=False)


def pre_tool(data):
    """preToolUse — 셸은 둘(셸 실수 문 · 게이트 물음). 묻기 · 막기가 있으면 한 덩이."""
    name, args = tool_call(data)
    command = args.get(COMMAND_KEY) if name == SHELL_TOOL and isinstance(args, dict) else None
    if not isinstance(command, str) or not command:
        return ''
    said = [(d, r) for d, r in (guarded('shell-slip', shell_slip, command),
                                guarded('gate-bypass-ask', gate_bypass, command, session_cwd(data))) if d in DECISION_RANK]
    if not said:
        return ''
    decision = max((d for d, _ in said), key=DECISION_RANK.get)
    reason = '\n\n'.join(r for _, r in said if r)
    return json.dumps({'permissionDecision': decision, 'permissionDecisionReason': reason}, ensure_ascii=False)


def post_tool(data):
    """postToolUse — 쓰기는 고친 PowerShell 파일에 BOM 과 검사 남기기 알림, `task` 는 봉투 꼬리나 리뷰 지적 알림. 알림이 있으면
    맨 위 `additionalContext` 한 덩이."""
    name, args = tool_call(data)
    if name == TASK_TOOL:
        return added_context(guarded('task-note', task_note, args, failed=''))
    cwd = session_cwd(data)
    paths = guarded('written-paths', written_paths, name, args, failed=[])
    if not paths:
        return ''
    guarded('utf8-bom', add_boms, paths, cwd, failed=None)
    return added_context(guarded('keep-check-note', lambda: load('note_hooks', NOTES_BODY).keep_check(paths, cwd), failed=''))


HOOKS = {'session-start': session_start, 'prompt-transformed': prompt_transformed,
         'pre-tool': pre_tool, 'post-tool': post_tool}   # 갈래 → 손


# ── 배선 ─────────────────────────────────────────────────────────────────────────
def cmd_word(path):
    """경로 → `cmd.exe` 가 따옴표 없이 한 낱말로 읽는 꼴 — 폴더만 8.3 짧은 이름으로 바꾸고 파일 이름은 둔다(우리 항목의
    표지가 파일 이름이다). 못 지으면 None."""
    p = pathlib.Path(path)

    def plain(w):
        return not any(c in CMD_UNSAFE for c in w)
    if plain(str(p)):
        return str(p)
    short = load('agy_hooks', AGY_ADAPTER).short_path(p.parent)
    word = str(pathlib.PureWindowsPath(short) / p.name) if short else ''
    return word if word and plain(word) else None


def launcher():
    """(`cmd.exe` 자리, 해석기 낱말, 이 파일 낱말) — 못 지으면 까닭 글."""
    if os.name != 'nt':
        return '윈도에서만 심는다 — 등록이 cmd.exe 로 실패를 0 으로 바꾸는 꼴이다'
    cmd = pathlib.Path(os.environ.get('SystemRoot') or r'C:\Windows') / 'System32' / 'cmd.exe'
    if not cmd.is_file():
        return '%s 가 없다' % cmd
    sources = (sys.executable, pathlib.Path(__file__).resolve())
    words = [cmd_word(src) for src in sources]
    for word, src in zip(words, sources):
        if word is None:
            return '%s 에 cmd.exe 가 가르는 글자가 있고 짧은 이름도 없다 — 따옴표 없이 부를 꼴을 못 지어 안 심는다' % src
    return str(cmd), *words


def wanted(cmd, py, script):
    """이벤트 → 우리 항목. 해석기 · 이 파일이 있을 때만 띄우고, 0 이 아닌 끝은 0 으로 바꾼다(머리말 「재다 져도 막지 않는다」)."""
    out = {}
    for event, (mode, tools, timeout) in EVENTS.items():
        entry = {'type': 'command', 'exec': cmd,
                 'args': ['/d', '/c', 'if', 'exist', script, 'if', 'exist', py, py, '-X', 'utf8', script, mode,
                          '||', 'exit', '0'],
                 'timeoutSec': timeout}
        if tools:
            entry['matcher'] = '|'.join(tools)
        out[event] = entry
    return out


def is_ours(item):
    args = item.get('args') if isinstance(item, dict) else None
    return isinstance(args, list) and any(isinstance(a, str) and re.split(r'[\\/]', a)[-1].lower() == SCRIPT_NAME
                                          for a in args)


def strip_ours(hooks):
    """`hooks` 표에서 우리 항목을 걷는다 — 걷어서 빈 이벤트는 지우고, 원래 빈 것은 둔다."""
    out = {}
    for event, items in hooks.items():
        if isinstance(items, list):
            kept = [x for x in items if not is_ours(x)]
            if kept or len(kept) == len(items):
                out[event] = kept
        else:
            out[event] = items
    return out


def merge(table, entries):
    """(새 표, 바뀌었나). 우리 항목은 있던 자리에서 지금 꼴로, 없으면 이벤트 끝에. 남의 항목 · 열쇠는 그대로."""
    old = table.get(HOOKS_KEY) or {}
    others = strip_ours({e: v for e, v in old.items() if e not in entries})   # 지금 판이 안 드는 이벤트의 우리 항목
    hooks = {}
    for event, items in old.items():
        if event in entries:
            items = items or []
            at = next((i for i, x in enumerate(items) if is_ours(x)), len(items))
            hooks[event] = items[:at] + [entries[event]] + [x for x in items[at:] if not is_ours(x)]
        elif event in others:
            hooks[event] = others[event]
    for event, entry in entries.items():
        hooks.setdefault(event, [entry])
    out = dict(table)
    out[HOOKS_KEY] = hooks
    return out, out != table


def without_ours(table):
    """(새 표, 바뀌었나) — 우리 항목만 걷는다. 걷어서 `hooks` 가 비면 그 열쇠도 지운다."""
    hooks = table.get(HOOKS_KEY)
    if not isinstance(hooks, dict):
        return table, False
    left = strip_ours(hooks)
    out = dict(table)
    if left or not hooks:
        out[HOOKS_KEY] = left
    else:
        del out[HOOKS_KEY]
    return out, out != table


def read_config(config):
    """(설정 표, 쓰는 꼴, 까닭) — 파일이 없으면 빈 표. 못 읽으면 표는 None 이고 까닭이 선다.
    쓰는 꼴 = (BOM, 줄끝, 들여쓰기, 끝 줄바꿈) — 고쳐 쓸 때 그대로 잇는다."""
    if not config.exists():
        return {}, (False, '\n', DEFAULT_INDENT, True), ''
    try:
        raw = config.read_bytes().decode('utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return None, None, '%s 를 못 읽는다(%s) — 안 건드린다' % (config, type(e).__name__)
    bom = raw.startswith('\ufeff')
    body = raw[1:] if bom else raw
    try:
        current = json.loads(body)
    except ValueError as e:
        return None, None, '%s 를 JSON 으로 못 읽는다(%s) — 안 건드린다' % (config, type(e).__name__)
    if not isinstance(current, dict):
        return None, None, '%s 의 맨 위가 이름 → 값의 표가 아니다 — 안 건드린다' % config
    hooks = current.get(HOOKS_KEY)
    if hooks is not None and not isinstance(hooks, dict):
        return None, None, '%s 의 %s 가 이벤트 → 목록의 표가 아니다 — 안 건드린다' % (config, HOOKS_KEY)
    for event in EVENTS:
        if isinstance(hooks, dict) and hooks.get(event) is not None and not isinstance(hooks[event], list):
            return None, None, '%s 의 %s.%s 가 목록이 아니다 — 안 건드린다' % (config, HOOKS_KEY, event)
    m = re.search(r'\n([ \t]+)\S', body)
    fmt = (bom, '\r\n' if '\r\n' in body else '\n', m.group(1) if m else None, body.endswith('\n'))
    return current, fmt, ''


def dump(table, fmt):
    bom, newline, indent, trailing = fmt
    text = json.dumps(table, ensure_ascii=False, indent=indent) + ('\n' if trailing else '')
    return ('\ufeff' if bom else '') + text.replace('\n', newline)


def rewire(config, change):
    """`change(표)` 가 낸 (새 표, 바뀌었나)로 설정을 고쳐 쓰고 출력 계약의 줄을 낸다 — 못 읽는 파일 · 바뀐 것이 없는 판은 안 쓴다."""
    config = pathlib.Path(config).expanduser()
    current, fmt, why = read_config(config)
    if current is None:
        print('ERROR=' + why)
        return 1
    table, changed = change(current)
    if changed:
        load('codex_hook_install', MERGER_FILE).write_reporting(config, dump(table, fmt), BACKUP_SUFFIX)
    print('CHANGED=%d' % changed)
    return 0


def install(config):
    made = launcher()
    if isinstance(made, str):
        print('ERROR=' + made)
        return 1
    return rewire(config, lambda table: merge(table, wanted(*made)))


def remove(config):
    """우리 항목만 걷는다 — 파일이 없거나 우리 항목이 없으면 안 쓴다."""
    return rewire(config, without_ours)


def hook_output(mode):
    """표준 입력의 훅 입력을 그 갈래의 손에 건넨다 — 입력이 표가 아니면 ''."""
    data = json.loads(sys.stdin.read() or '{}')
    return HOOKS[mode](data) if isinstance(data, dict) else ''


def main():
    argv = sys.argv[1:]
    mode = argv[0] if argv else ''
    if mode in ('install', 'remove'):
        if len(argv) != 3 or argv[1] != '--config':
            print('ERROR=%s 에는 --config <설정 파일> 이 든다' % mode)
            return 1
        try:
            return (install if mode == 'install' else remove)(argv[2])
        except Exception as e:  # noqa: BLE001 — 설치기는 이 한 줄로 까닭을 받는다
            print('ERROR=%s: %s' % (type(e).__name__, e))
            return 1
    # 훅 갈래 — 무엇이 져도 0 이고, 표준 출력에는 한 덩이 JSON 이거나 아무것도 없다(머리말 「재다 져도 막지 않는다」)
    if mode not in HOOKS:
        sys.stderr.write('Copilot 훅 — 모르는 갈래(%s) · 아무것도 안 한다\n' % mode)
        return 0
    out = guarded(mode, hook_output, mode, failed='')
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
