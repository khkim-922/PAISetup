r"""Codex 훅 어댑터 — 셸 실수 문 · PowerShell UTF-8 BOM 보정 · 알림 셋을 Codex 의 꼴로 건넨다.

    python -X utf8 codex-safety-hooks.py pre-tool    < PreToolUse 입력   (matcher 셸 · 하위 에이전트)
    python -X utf8 codex-safety-hooks.py post-tool   < PostToolUse 입력  (matcher apply_patch · 셸)
    python -X utf8 codex-safety-hooks.py utf8-bom    < PostToolUse 입력  (옛 등록의 이름 — post-tool 과 같다)

**왜 어댑터인가.** 판정은 몸통의 것을 불러 쓰고 여기서는 꼴만 바꾼다. 셸 실수 문은
`shell-slip.py` 의 `judge` · `is_lane`, 알림 셋은 `note-hooks.py`(Claude 껍데기의 글을 그대로 낸다)다. agy · Copilot 어댑터도 이
파일의 패치 경로 읽기(`patch_paths`)와 BOM 찍기(`add_bom`)를 부른다.

**입력 꼴** — Codex 문서 「Hooks」(<https://developers.openai.com/codex/hooks> → <https://learn.chatgpt.com/docs/hooks>)와 codex-rs
원본(`core/src/tools/handlers/unified_exec/exec_command.rs` · `core/src/tools/registry.rs` · `core/src/tools/hook_names.rs`)이다.
  · 셸 — `exec_command` 는 `tool_name` 이 `Bash` 이고 명령은 글 하나 `tool_input.command` 다("Unified exec (`exec_command`)" ·
    "Bash and apply_patch use tool_input.command"). 셸은 사용자의 기본 셸이라 윈도에서는 PowerShell 이다 — 훅 입력에는 셸
    이름이 없어 윈도면 PowerShell 문법으로 가른다
  · 고치기 — `apply_patch` 는 `*** Begin Patch` 로 여는 패치 글이 `tool_input.command` 에 든다. 셸 안에서 부른 apply_patch 도
    PostToolUse 에서는 `apply_patch` 로 온다
  · 하위 에이전트 — `spawn_agent`(matcher 별칭 `Agent`). 인자는 Codex 가 받은 그대로다 — 프롬프트는 `message`(옛 판은 `items`
    의 글 조각도). 이름공간이 있는 판(multi_agent v2 · 이 PC 의 0.179.0 기록은 `collaboration`)은 이름이 `<이름공간>spawn_agent` 로
    붙어 온다(`flat_tool_name`). 그 판의 `message` 는 암호 인자(`gAAAA…`)로 실린다 — 띄어 쓴 자리가 없는 글 · 프롬프트가 없는
    입력은 못 읽은 띄우기로 두고, 가리킴을 못 가르니 조건 꼴 꼬리 알림(「못 읽었다 — 안 가리켰으면 꼬리가 안 갔다」)을 받는다.
    하위 에이전트 쪽 기록에도 평문 프롬프트가 없어 다른 자리에서 읽을 길이 없다
  · 레인 표지 — 하위 에이전트 안의 훅 입력에는 `agent_id` 가 든다(`hooks/src/events/pre_tool_use.rs` 의 `command_input`).
    레인 러너가 띄운 `codex exec` 는 환경값(`PAISETUP_LANE`)이다 — 둘 다 `shell-slip.py` 의 `is_lane` 이 읽는다
문서 · 기록의 꼴이 아닌 입력(모르는 도구 이름 · 표가 아닌 `tool_input` · 글이 아닌 명령)에는 아무것도 안 내고 지나간다.

**말이 닿는 자리** — PreToolUse 의 막기(`permissionDecision: deny`)는 그 까닭이 「Command blocked by PreToolUse hook: <까닭>」으로
모델에 닿고(`core/src/hook_runtime.rs`), PreToolUse · PostToolUse 의 `hookSpecificOutput.additionalContext` 는 개발자 덧말로
모델에 닿는다(문서 · `hooks/src/events/pre_tool_use.rs` 의 `additional_contexts_for_model`). Codex 의 PreToolUse 는 `ask` 를 안 받는다 — 받으면 훅을 실패로 치고 도구를 그냥 돌린다(문서 · 원본의
`unsupported_permission_decision_fails_open`). 그래서 셸 실수 문이 묻는 답(이름으로 끄기)은 막기로 바꿔 까닭에 한 줄을 덧붙인다 —
지나가게 두면 그 사고(남의 프로그램까지 닫힌다)가 말없이 나고, 막으면 모델이 PID 로 끄거나 사람에게 묻는다(Copilot 의 묻지 않는
모드가 묻기를 막기로 바꾸는 것과 같은 판).

**싣는 것**
  · pre-tool · 셸 — 셸 실수 문(레인이면 레인의 판)
  · pre-tool · 하위 에이전트 — 봉투 꼬리(못 읽은 프롬프트면 조건 꼴). 종류 파일은 Codex 의 스킬 홈(`~/.agents/skills` — 갈 곳 표 `tool-homes.conf` 의
    `route skills codex` 줄)에서 찾는다
  · post-tool · 셸 — 끝난 명령이 리뷰 러너(`<누구>_bg.py … --review`)면 리뷰 지적 알림 — 그 출력이 리뷰 지적이다. Codex 는 셸의
    PostToolUse 를 명령이 끝난 때 한 번 낸다: 그 자리에서 끝나면 그 호출에서, 오래 돌아 세션 번호로 넘어가면 끝을 본
    `write_stdin` 에서 처음 명령 글로(codex-rs `core/src/tools/handlers/unified_exec/write_stdin.rs` · `core/src/tools/context.rs`).
    그래서 PreToolUse 가 아니다 — 거기 붙이면 리뷰가 돌기 전에 닿는다
  · post-tool · 그 밖(`apply_patch`) — 고친 PowerShell 파일에 BOM 을 찍고, 쓴 경로가 검사 파일 꼴이면 검사 남기기 알림
  Codex 의 `/review` 와 리뷰 스킬은 도구 부름이 아니라 리뷰 지적이 오는 순간에 거는 훅이 없다 — 그 칸은 안 싣는다.

**BOM 보정.** Windows PowerShell 5.1 은 BOM 없는 스크립트를 시스템 ANSI 코드페이지로 읽어 한글이 깨진다. 패치 글의
`*** Add File:` · `*** Update File:` · `*** Move to:` 줄에서 경로를 집어, 상대 경로는 입력의 `cwd` 기준으로 풀고
PowerShell 파일이면 BOM 을 붙인다.

⚠ **재다 져도 막지 않는다** — Codex 는 훅이 2 로 끝나면 막는다(PreToolUse 는 도구를, PostToolUse 는 결과를 갈아 끼운다). 그 밖의
  실패(다른 종료 값 · 시한 · 깨진 JSON)는 훅을 실패로 치고 그냥 간다(원본의 `on_failure` 기본값 Continue). 그래서
  · 등록 — 명령 끝의 `; exit 0` 이 셸의 종료 값을 0 으로 못박는다. 이 파일이 없으면 해석기가 2 로 끝나 모든 셸 호출이 막힌다
  · 갈래 — 모르는 갈래(등록과 이 파일의 판이 어긋난 자리)는 아무것도 안 내고 0 이다. argparse 를 안 쓴다 — 인자 오류에 2 로 끝난다
  · 판정 — 몸통마다 따로 감싸 하나가 져도 나머지는 선다. 진 사실은 stderr 한 줄로 남긴다
"""

import importlib.util
import json
import os
import pathlib
import re
import sys


HERE = pathlib.Path(__file__).resolve().parent
POWERSHELL_EXT = ('.ps1', '.psm1', '.psd1')
UTF16_BOMS = (b'\xff\xfe', b'\xfe\xff')   # 이 머리가 선 파일에는 UTF-8 BOM 을 안 붙인다(`add_bom`)

# Codex 의 도구 — 이름과 인자 열쇠(머리말 「입력 꼴」)
SHELL_TOOL = 'Bash'
PATCH_TOOL = 'apply_patch'
SPAWN_TOOL = 'spawn_agent'
MCP_PREFIX = 'mcp__'                    # 이름이 `spawn_agent` 로 끝나도 MCP 도구는 하위 에이전트가 아니다
COMMAND_KEY = 'command'
SPAWN_PROMPT_KEY = 'message'
SPAWN_ITEMS_KEY = 'items'               # 옛 판의 프롬프트 조각 — `{"type": "text", "text": …}`
SHELL_DIALECT = 'PowerShell' if os.name == 'nt' else 'Bash'   # 셸 실수 문의 도구 이름 — 그 문법으로 가른다
AGENTS_HOME = pathlib.Path.home() / '.agents'                 # Codex 스킬 홈의 부모 — 원본은 tool-homes.conf 의 route skills codex

# 리뷰 러너 — 맡기기 스킬의 `<누구>_bg.py` 가운데 `--review` 를 받는 것. 같은 이름 꼴 · 같은 깃발이면 새 러너도 걸린다
REVIEW_RUNNER = re.compile(r'(?:^|[\s"\'\\/])[\w.-]*_bg\.py(?=$|[\s"\'])', re.I)
REVIEW_FLAG = re.compile(r'(?:^|\s)--review(?=$|[\s="\'])')

SHELL_SLIP_BODY = 'shell-slip.py'
NOTES_BODY = 'note-hooks.py'
DECISION_RANK = {'ask': 1, 'deny': 2}
ASK_AS_DENY = (' (Codex 의 훅은 사람에게 묻는 답을 못 내 막았다 — 이름으로 꺼야 하면 사람에게 그 까닭을 말하고 목록에서 고른 PID 로 '
               '끄거나 사람이 끄게 한다.)')


# ── 패치 · BOM ───────────────────────────────────────────────────────────────────
def command_text(data):
    tool_input = data.get('tool_input') if isinstance(data.get('tool_input'), dict) else {}
    return str(tool_input.get('command') or '')


def patch_paths(text):
    for line in text.splitlines():
        # 이름을 바꾸며 고친 파일은 `*** Move to:` 줄의 새 이름에 있다
        m = re.match(r'^\*{3} (?:Add File|Update File|Move to):\s*(.+?)\s*$', line)
        if m:
            yield m.group(1)


def add_bom(path, cwd):
    """PowerShell 파일이면 UTF-8 BOM 을 앞에 붙인다 — 이미 있거나 다른 파일이면 그대로.
    ⚠ UTF-16 BOM(FF FE · FE FF)이 선 파일도 그대로다 — 그 앞에 UTF-8 BOM 을 붙이면 PowerShell 5.1 이 깨진 글로 읽는다
      (Claude 쪽 BOM 훅 `utf8-bom.sh` 와 같은 판정이다)."""
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    path = os.path.normpath(path)
    if not path.lower().endswith(POWERSHELL_EXT) or not os.path.isfile(path):
        return
    try:
        with open(path, 'rb') as f:
            body = f.read()
        if not body.startswith((b'\xef\xbb\xbf',) + UTF16_BOMS):
            part = path + '.codex-bom-part'
            with open(part, 'wb') as f:
                f.write(b'\xef\xbb\xbf' + body)
            os.replace(part, path)
    except OSError:
        return


def session_cwd(data):
    return str(data.get('cwd') or os.getcwd())


def utf8_bom(data):
    """패치 글이 고친 PowerShell 파일에 BOM 을 찍고 그 경로들을 돌려준다 — 경로 읽기와 파일마다의 찍기를 따로 감싼다."""
    cwd = session_cwd(data)
    paths = guarded('patch-paths', lambda: list(patch_paths(command_text(data))), failed=[])
    for p in paths:
        guarded('utf8-bom', add_bom, p, cwd)
    return paths


# ── 몸통 부르기 ──────────────────────────────────────────────────────────────────
def load(name, filename):
    """곁의 몸통을 모듈로 부른다 — 이름에 `-` 가 들어 import 문으로는 못 부른다."""
    sys.dont_write_bytecode = True   # 씨앗 자리는 거울로 깔린다 — 캐시를 흘리지 않는다
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def guarded(label, fn, *args, failed=None):
    """판정 하나를 감싼다 — 지면 stderr 한 줄을 남기고 `failed` 다(머리말 「재다 져도 막지 않는다」)."""
    try:
        return fn(*args)
    except BaseException as e:  # noqa: BLE001 — 몸통의 종료(`SystemExit`)까지 받는다
        sys.stderr.write('Codex 훅 %s — 재다 졌다(%s)\n' % (label, type(e).__name__))
        return failed


def shell_slip(command, data):
    """셸 실수 문 — 하위 에이전트(`agent_id`) 이거나 레인 러너가 띄운 세션이면 레인의 판으로 가른다."""
    slip = load('shell_slip', SHELL_SLIP_BODY)
    return slip.judge(command, SHELL_DIALECT, lane=slip.is_lane(data, os.environ))


def review_run(command):
    """리뷰 러너를 `--review` 로 부르는 명령인가."""
    return bool(REVIEW_RUNNER.search(command) and REVIEW_FLAG.search(command))


def spawn_prompt(tool_input):
    """하위 에이전트 프롬프트 — `message` 글, 없으면 옛 판의 `items` 글 조각. 못 읽는 꼴이면 None."""
    message = tool_input.get(SPAWN_PROMPT_KEY)
    if not isinstance(message, str):
        items = tool_input.get(SPAWN_ITEMS_KEY)
        texts = [x.get('text') for x in items if isinstance(x, dict)] if isinstance(items, list) else []
        message = '\n'.join(t for t in texts if isinstance(t, str)) if texts else None
    if not isinstance(message, str) or not message.strip() or not re.search(r'\s', message.strip()):
        return None   # 띄어 쓴 자리가 없는 글은 암호 인자일 수 있다(머리말 「입력 꼴」)
    return message


def is_spawn(name):
    return name == SPAWN_TOOL or (name.endswith(SPAWN_TOOL) and not name.startswith(MCP_PREFIX))


# ── 훅 둘 ────────────────────────────────────────────────────────────────────────
def answer(event, decision=None, reason='', context=''):
    inner = {'hookEventName': event}
    if decision:
        inner.update(permissionDecision=decision, permissionDecisionReason=reason)
    elif context:
        inner['additionalContext'] = context
    else:
        return ''
    return json.dumps({'hookSpecificOutput': inner})


def pre_tool(data):
    """PreToolUse — 셸은 셸 실수 문(막기), 하위 에이전트는 봉투 꼬리 알림."""
    name, tool_input = str(data.get('tool_name') or ''), data.get('tool_input')
    if not isinstance(tool_input, dict):
        return ''
    if name == SHELL_TOOL:
        command = tool_input.get(COMMAND_KEY)
        if not isinstance(command, str) or not command:
            return ''
        decision, why = guarded('shell-slip', shell_slip, command, data, failed=(None, ''))
        if decision in DECISION_RANK:
            return answer('PreToolUse', 'deny', why + (ASK_AS_DENY if decision == 'ask' else ''))
        return ''
    if is_spawn(name):
        prompt = spawn_prompt(tool_input)   # None 이면 조건 꼴 꼬리 알림(머리말 「입력 꼴」)
        notes = guarded('note-hooks', load, 'note_hooks', NOTES_BODY)
        return answer('PreToolUse', context=guarded('envelope-tail-note', notes.envelope_tail, prompt, AGENTS_HOME,
                                                    failed='') if notes else '')
    return ''


def review_note(data):
    """셸 명령이 끝난 뒤 — 메인 세션의 리뷰 러너 부름이면 리뷰 지적 알림, 아니면 ''."""
    if not review_run(command_text(data)):
        return ''
    notes = guarded('note-hooks', load, 'note_hooks', NOTES_BODY)
    return answer('PostToolUse', context=guarded('review-fix-note', notes.review_fix, data, failed='') if notes else '')


def post_tool(data):
    """PostToolUse — 셸은 리뷰 지적 알림. 그 밖(`apply_patch`)은 고친 PowerShell 파일에 BOM, 쓴 경로가 검사 파일 꼴이면 검사
    남기기 알림."""
    if str(data.get('tool_name') or '') == SHELL_TOOL:
        return review_note(data)
    paths = utf8_bom(data)
    if not paths or str(data.get('tool_name') or '') != PATCH_TOOL:
        return ''
    notes = guarded('note-hooks', load, 'note_hooks', NOTES_BODY)
    return answer('PostToolUse', context=guarded('keep-check-note', notes.keep_check, paths, session_cwd(data), failed='')
                  if notes else '')


HOOKS = {'pre-tool': pre_tool, 'post-tool': post_tool, 'utf8-bom': post_tool}   # 갈래 → 손


def main():
    mode = sys.argv[1] if len(sys.argv) == 2 else ''
    hook = HOOKS.get(mode)
    if not hook:
        return 0
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    out = guarded(mode, hook, data, failed='')
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
