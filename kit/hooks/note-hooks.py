"""리뷰 지적 알림 훅을 다른 도구의 어댑터에 건네는 손 — 글과 거는 때는 껍데기가 든다.

    notes = load('note_hooks', 'note-hooks.py')        # 어댑터가 곁에서 부른다(이름에 `-` 가 들어 import 문으로는 못 부른다)
    notes.review_fix(hook_input=None)                 # 리뷰 지적 알림 — 레인 안이면 ''(`hook_input` 은 하위 에이전트 표지를 읽을 입력)
    notes.run_shell_hook(script, payload, env, cwd)   # 껍데기 하나를 Git 의 bash 로 돌려 stdout — bash 가 없으면 None
    notes.git_bash()                                  # 껍데기를 돌릴 Git 의 bash(Copilot 어댑터의 세션 시작 껍데기도 이것으로 돈다)

**원본은 껍데기다.** 알림 글 · 그 글을 낼지 가르는 판정은 Claude 의 홈 훅 껍데기(`review-fix-note.sh`)가
든다 — Claude 에서는 점(`.`)으로 읽혀 프로세스를 안 띄운다(그 머리말). 여기는 글을 옮겨 들지 않는다: 껍데기를 Git 의 bash 로
그대로 돌려 Claude 꼴 입력을 먹이고, 나온 덧말(`additionalContext`)만 돌려준다. 그래서 글이나 판정을 고치면 껍데기 한 자리만
고친다. 먹이는 도구 이름은 껍데기 머리말의 `matcher` 다.

**리뷰 지적은 메인 대화만 맡는다** — 레인의 리뷰는 부모가 봉투의 거두기 글로 가른다(`review-fix-note.sh` 머리말). 레인 러너가 띄운 세션에는
러너가 레인 표지 환경값을 싣고, 그 값을 읽는 판정은 셸 실수 문 몸통(`shell-slip.py` 의 `is_lane`)이 든다 — 여기서는 그것을 불러
레인이면 리뷰 지적을 안 낸다.

⚠ **지면 던진다** — 껍데기가 없거나 · bash 가 없거나 · 답이 JSON 이 아니면 예외다. 어댑터가 제 감싸기(「재다 져도 막지
  않는다」)로 받아 그 알림만 빠진다. 껍데기가 말이 없으면 ''.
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
REVIEW_FIX = 'review-fix-note.sh'

HEAD_LINE = re.compile(r'# ([A-Za-z]+(?:\.[A-Za-z]+)?) = (\S.*?)\s*$')   # 진본은 tool-homes.py 의 HEAD_LINE(머리말 ⚠)
SHEBANG = '#!'
MATCHER_KEY = 'matcher'
LANE_BODY = 'shell-slip.py'   # 레인 표지를 읽는 판정(`is_lane`)의 진본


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


def run_note(script, event, tool_input):
    """껍데기에 Claude 꼴 입력을 먹여 나온 덧말 — 말이 없으면 ''. 입력은 Claude 가 주는 꼴대로 압축된 JSON 이다."""
    payload = json.dumps({'hook_event_name': event, 'tool_name': tool_name(script), 'tool_input': tool_input},
                         ensure_ascii=False, separators=(',', ':'))
    stdout = run_shell_hook(HERE / script, payload)
    if stdout is None:
        raise RuntimeError('bash 가 없다')
    if not stdout.strip():
        return ''
    inner = json.loads(stdout).get('hookSpecificOutput') or {}
    return str(inner.get('additionalContext') or '')


# ── 알림 ──────────────────────────────────────────────────────────────────────
def in_lane(hook_input=None):
    """이 훅을 부른 세션이 레인(러너가 띄운 세션 · 입력에 `agent_id` 가 선 하위 에이전트)인가 — 셸 실수 문 몸통의 판정."""
    spec = importlib.util.spec_from_file_location('shell_slip', HERE / LANE_BODY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.is_lane(hook_input or {}, os.environ)


def review_fix(hook_input=None):
    """리뷰 지적 알림 — 레인 안이면 ''(머리말 「리뷰 지적은 메인 대화만 맡는다」)."""
    return '' if in_lane(hook_input) else run_note(REVIEW_FIX, 'PostToolUse', {})
