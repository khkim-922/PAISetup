"""알림 훅 셋(검사 남기기 · 봉투 꼬리 · 리뷰 지적)을 다른 도구의 어댑터에 건네는 손 — 글과 거는 때는 껍데기가 든다.

    notes = load('note_hooks', 'note-hooks.py')        # 어댑터가 곁에서 부른다(이름에 `-` 가 들어 import 문으로는 못 부른다)
    notes.keep_check(paths, cwd)                      # 쓴 파일 경로들 → 검사 남기기 알림 또는 ''
    notes.envelope_tail(prompt, config_dir)           # 하위 에이전트 프롬프트(못 읽었으면 None) → 봉투 꼬리 알림 또는 ''
    notes.review_fix(hook_input=None)                 # 리뷰 지적 알림 — 레인 안이면 ''(`hook_input` 은 하위 에이전트 표지를 읽을 입력)
    notes.run_shell_hook(script, payload, env, cwd)   # 껍데기 하나를 Git 의 bash 로 돌려 stdout — bash 가 없으면 None
    notes.git_bash()                                  # 껍데기를 돌릴 Git 의 bash(Copilot 어댑터의 세션 시작 껍데기도 이것으로 돈다)

**원본은 껍데기다.** 알림 글 · 그 글을 낼지 가르는 판정은 Claude 의 홈 훅 껍데기(`keep-check-note.sh` · `envelope-tail-note.sh` ·
`review-fix-note.sh`)가 든다 — 그 셋은 Claude 에서 점(`.`)으로 읽혀 프로세스를 안 띄운다(각 머리말). 여기는 글을 옮겨 들지
않는다: 껍데기를 Git 의 bash 로 그대로 돌려 Claude 꼴 입력을 먹이고, 나온 덧말(`additionalContext`)만 돌려준다. 그래서 글이나
판정을 고치면 껍데기 한 자리만 고친다. 먹이는 도구 이름은 껍데기 머리말의 `matcher` 다 — 봉투 꼬리 껍데기는 그 이름을 입력에서 한
번 더 본다.

**검사 남기기는 거름도 머리말에서 읽는다.** Claude 에서는 하네스가 머리말의 `if.PostToolUse` 거름(`Write(//**/check_*.py)` 따위)으로
껍데기를 띄울지 가른다 — 껍데기 안에는 판정이 없다. 어댑터에는 그 하네스가 없어 여기서 같은 거름을 읽어 쓴 경로에 댄다.
거름은 `//` 로 여는 절대 경로 글롭만 읽는다(`**/` 는 폴더 여럿 · 없음, `*` · `?` 는 폴더 안) — 다른 꼴의 규칙은 안 맞는 것으로 둔다.
거름의 원본 자리는 커밋 문의 검사 파일 꼴(`.githooks/gates.d/check-files.pattern`)이지만 그 파일은 씨앗에 안 실려(`dist.manifest.conf`)
어댑터가 도는 자리에 없다 — 씨앗에 실리고 Claude 가 그 순간에 쓰는 것이 껍데기 머리말이라 그것을 읽는다.
⚠ 머리말 줄의 꼴(`# <열쇠> = <값>`)을 읽는 진본은 갈 곳 표의 손(`tool-homes.py` 의 `hook_head`)이다. 그 손은 큰 파일이라 쓰기마다
  불러 들이면 그만큼 늦어 여기서는 열쇠 하나만 읽고, 두 읽기가 같은 규칙을 내나는 `scripts/check-copilot-hooks.py` 가 잰다.

**봉투 꼬리의 홈 자리** — 껍데기는 `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/agent-envelope/…` 에 종류 파일이 없으면 말이 없다.
그 도구의 스킬이 놓이는 홈(갈 곳 표 `tool-homes.conf` 의 `route skills` 줄 — Copilot `~/.copilot` · Codex `~/.agents` ·
agy `~/.gemini/config`)을 `config_dir` 로 받아 그 변수로 넘긴다. 껍데기의 다른 두 판(종류 파일을 가리키는데 `model` 인자가 없으면
막기 · 격리 워크트리의 앞선 커밋)은 Claude `Agent` 도구의 인자(`model` · `isolation`)에 걸린 것이라 안 옮긴다 — 입력에 그 인자를
안 실어 워크트리 판은 안 서고, 막는 답(`permissionDecision`)은 덧말이 아니라 버린다.

**리뷰 지적은 메인 대화만 맡는다** — 레인의 리뷰는 봉투의 보고 꼬리가 든다(`review-fix-note.sh` 머리말). 레인 러너가 띄운 세션에는
러너가 레인 표지 환경값을 싣고, 그 값을 읽는 판정은 셸 실수 문 몸통(`shell-slip.py` 의 `is_lane`)이 든다 — 여기서는 그것을 불러
레인이면 리뷰 지적을 안 낸다. 검사 남기기 · 봉투 꼬리는 레인에서도 낸다 — Claude 쪽 껍데기도 레인을 안 가린다.

⚠ **지면 던진다** — 껍데기가 없거나 · bash 가 없거나 · 답이 JSON 이 아니면 예외다. 어댑터가 제 감싸기(「재다 져도 막지
  않는다」)로 받아 그 알림만 빠진다. 거름에 안 맞거나 껍데기가 말이 없으면 ''.
⚠ **껍데기 실행에 제 시한을 두지 않는다** — 훅 한 번의 시간 한도는 그 도구의 등록(`timeout` · `timeoutSec`)이 든다. 바쁜 Windows 는
  새 프로세스를 몇 초씩 붙잡기도 해, 그 한도 아래 짐작으로 둔 안쪽 시한은 멀쩡한 껍데기를 끊고 알림을 말없이 떨군다.
"""
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
KEEP_CHECK = 'keep-check-note.sh'
ENVELOPE_TAIL = 'envelope-tail-note.sh'
REVIEW_FIX = 'review-fix-note.sh'

HEAD_LINE = re.compile(r'# ([A-Za-z]+(?:\.[A-Za-z]+)?) = (\S.*?)\s*$')   # 진본은 tool-homes.py 의 HEAD_LINE(머리말 ⚠)
SHEBANG = '#!'
MATCHER_KEY = 'matcher'
KEEP_CHECK_IF = 'if.PostToolUse'
RULE = re.compile(r'([A-Za-z]+)\((.*)\)\Z')   # `Write(//**/check_*.py)` — 도구(글롭)
ABS_GLOB = '//'
CONFIG_ENV = 'CLAUDE_CONFIG_DIR'
PROMPT_UNREADABLE = 'prompt_unreadable'        # 못 읽은 띄우기의 표지 — 봉투 꼬리 껍데기가 이 열쇠로 가른다
LANE_BODY = 'shell-slip.py'                    # 레인 표지를 읽는 판정(`is_lane`)의 진본


# ── 머리말 ───────────────────────────────────────────────────────────────────────
def head(script):
    """껍데기의 등록 머리말 — {열쇠: 값}. 셔뱅 줄을 건너 `# <열쇠> = <값>` 줄이 잇달아 서는 데까지."""
    out = {}
    with open(str(HERE / script), encoding='utf-8-sig', errors='replace') as f:
        for n, line in enumerate(f):
            if n == 0 and line.startswith(SHEBANG):
                continue
            m = HEAD_LINE.match(line)
            if not m:
                break
            out[m.group(1)] = m.group(2)
    return out


def tool_name(script):
    """그 껍데기가 Claude 에서 걸리는 도구 이름 — 머리말 `matcher` 의 첫 이름."""
    return head(script)[MATCHER_KEY].split('|')[0].strip()


def glob_regex(glob):
    """`//` 로 여는 절대 경로 글롭 → 정규식. 다른 꼴은 None."""
    if not glob.startswith(ABS_GLOB):
        return None
    body, out, i = glob[len(ABS_GLOB):], ['/'], 0
    while i < len(body):
        if body.startswith('**/', i):
            out.append('(?:[^/]*/)*')
            i += 3
        elif body.startswith('**', i):
            out.append('.*')
            i += 2
        elif body[i] == '*':
            out.append('[^/]*')
            i += 1
        elif body[i] == '?':
            out.append('[^/]')
            i += 1
        else:
            out.append(re.escape(body[i]))
            i += 1
    return re.compile(''.join(out) + r'\Z')


def keep_check_rules():
    """검사 남기기 껍데기의 거름 → [(규칙 글, 정규식 또는 None)]. None 은 이 손이 못 읽는 꼴이다(검사가 문다)."""
    raw = head(KEEP_CHECK).get(KEEP_CHECK_IF, '')
    rules = []
    for r in (x.strip() for x in raw.split('|') if x.strip()):
        m = RULE.match(r)
        rules.append((r, glob_regex(m.group(2)) if m else None))
    return rules


def posix_abs(path, cwd):
    """쓴 경로 → 거름이 재는 꼴 — 절대 경로 · 슬래시 · 맨 앞 `/`(윈도 드라이브는 `/C:/…`)."""
    p = os.path.expanduser(path)
    if not os.path.isabs(p):
        p = os.path.join(cwd, p)
    p = os.path.normpath(p).replace('\\', '/')
    return p if p.startswith('/') else '/' + p


# ── 껍데기 부르기 ─────────────────────────────────────────────────────────────────
def git_bash():
    """껍데기를 돌릴 Git 의 bash — PATH 의 git 곁, 없으면 기본 설치 자리. 못 찾으면 None.
    PATH 의 맨 `bash` 는 쓰지 않는다 — PowerShell 에서 띄운 도구의 PATH 에서는 WSL 런처가 잡힌다."""
    if os.name != 'nt':
        return shutil.which('sh')
    git = shutil.which('git')
    if git:
        for d in pathlib.Path(git).resolve().parents:
            bash = d / 'bin' / 'bash.exe'
            if bash.is_file():
                return str(bash)
    bash = pathlib.Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Git' / 'bin' / 'bash.exe'
    return str(bash) if bash.is_file() else None


def run_shell_hook(script, payload, env=None, cwd=None):
    """Claude 껍데기 하나를 Git 의 bash 로 돌려 stdout 을 돌려준다 — `payload` 는 먹일 입력 글, `env` 는 더할 환경값. bash 가 없으면 None."""
    shell = git_bash()
    if not shell:
        return None
    return subprocess.run([shell, str(script)], input=payload, capture_output=True, text=True, encoding='utf-8', cwd=cwd,
                          env=dict(os.environ, **(env or {})), check=False).stdout


def run_note(script, event, tool_input, env=None):
    """껍데기에 Claude 꼴 입력을 먹여 나온 덧말 — 말이 없으면 ''. 입력은 압축된 JSON 이다(봉투 꼬리 껍데기가 그 꼴로 가른다)."""
    payload = json.dumps({'hook_event_name': event, 'tool_name': tool_name(script), 'tool_input': tool_input},
                         ensure_ascii=False, separators=(',', ':'))
    stdout = run_shell_hook(HERE / script, payload, env)
    if stdout is None:
        raise RuntimeError('bash 가 없다')
    if not stdout.strip():
        return ''
    inner = json.loads(stdout).get('hookSpecificOutput') or {}
    return str(inner.get('additionalContext') or '')


# ── 알림 셋 ──────────────────────────────────────────────────────────────────────
def keep_check(paths, cwd):
    """쓴 파일 경로(절대 또는 `cwd` 기준) 가운데 하나라도 거름에 맞으면 검사 남기기 알림, 아니면 ''."""
    regs = [rx for _, rx in keep_check_rules() if rx]
    hit = next((p for p in paths if isinstance(p, str) and p and any(rx.match(posix_abs(p, cwd)) for rx in regs)), None)
    return run_note(KEEP_CHECK, 'PostToolUse', {'file_path': hit}) if hit else ''


def envelope_tail(prompt, config_dir):
    """하위 에이전트 프롬프트가 스킬 agent-envelope 의 종류 파일을 안 가리키면 봉투 꼬리 알림, 아니면 ''. `prompt` 가 None 이면
    못 읽은 띄우기라 껍데기에 표지를 실어 조건 꼴 꼬리 알림을 받는다(껍데기 머리말 「못 읽은 프롬프트」).
    `config_dir` — 그 도구의 스킬 홈의 부모(머리말 「봉투 꼬리의 홈 자리」)."""
    tool_input = {PROMPT_UNREADABLE: True} if prompt is None else {'prompt': prompt}
    return run_note(ENVELOPE_TAIL, 'PreToolUse', tool_input, env={CONFIG_ENV: pathlib.Path(config_dir).as_posix()})


def in_lane(hook_input=None):
    """이 훅을 부른 세션이 레인(러너가 띄운 세션 · 입력에 `agent_id` 가 선 하위 에이전트)인가 — 셸 실수 문 몸통의 판정."""
    spec = importlib.util.spec_from_file_location('shell_slip', HERE / LANE_BODY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.is_lane(hook_input or {}, os.environ)


def review_fix(hook_input=None):
    """리뷰 지적 알림 — 레인 안이면 ''(머리말 「리뷰 지적은 메인 대화만 맡는다」)."""
    return '' if in_lane(hook_input) else run_note(REVIEW_FIX, 'PostToolUse', {})
