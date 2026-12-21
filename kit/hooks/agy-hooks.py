"""agy(Antigravity CLI) 훅 어댑터 — PowerShell UTF-8 BOM 보정 · 셸 실수 문 · 알림 셋 · 컨텍스트 알림을 agy 의 꼴로 건넨다.

    python -X utf8 agy-hooks.py notes         < PostToolUse 입력    (matcher 쓰기 도구 · 하위 에이전트 — 쓰기 도구에는 BOM 보정도)
    python -X utf8 agy-hooks.py shell-slip    < PreToolUse 입력     (matcher 셸)
    python -X utf8 agy-hooks.py context-alert < PreInvocation 입력  (matcher 없음 — 모델 부르기 전 한 자리)
    python -X utf8 agy-hooks.py install --config ~/.gemini/config/hooks.json
    python -X utf8 agy-hooks.py remove  --config ~/.gemini/config/hooks.json

**왜 어댑터인가.** 몸통은 Claude 훅 꼴(`tool_name` · `tool_input`)을 받는다. agy 는 `toolCall.name` · `toolCall.args` 로 주고
도구 이름 · 열쇠도 다르다. 판정은 몸통의 것을 불러 쓰고 여기서는 꼴만 바꾼다. 입력 · 출력
꼴은 agy 문서 「Hooks」(<https://antigravity.google/docs/hooks>)와 이 PC 의 agy 기록(`~/.gemini/antigravity-cli/brain/<대화>/
.system_generated/logs/transcript_full.jsonl` 의 `tool_calls`)에서 떴다:
  · 쓰기 — 지금 판은 `write_file` · `edit_file` 의 `Path`. 옛 판은 `write_to_file` · `replace_file_content` ·
    `multi_replace_file_content` 의 `TargetFile`. agy 의 matcher 는 지금 이름에만 맞고 옛 이름을 새 이름으로 옮겨 읽지
    않아(문서) 둘 다 건다 — 회사 agy 의 판을 모른다
  · 셸 — `run_command` 의 `CommandLine`(기록 · 문서). 윈도에서는 PowerShell 문법이다(기록의 `Get-ChildItem` · `$LASTEXITCODE` · `;`)
  · 하위 에이전트 — `invoke_subagent`. 기록은 `Prompt` · `Role` · `TypeName` 을 인자에 바로 두고, 문서는 그 셋(과 `Workspace`)을 든
    표의 목록을 `Subagents` 에 둔다 — 둘 다 받는다. 도구 결과(`result`)에 띄운 하위 에이전트의 `"conversationId": "<id>"` 가 선다(기록)
  · 리뷰 — 우리가 까는 agy 리뷰 에이전트(`agy-agents/agents/change-review.md`)를 `TypeName` `change-review` 로 띄운다(기록). 띄우기는
    바로 돌아오고, 지적은 도구 결과가 아니라 그 하위 에이전트가 보낸 메시지로 온다 — 기록에 `SYSTEM_MESSAGE` 줄로
    `[Message] … sender=<보낸 대화 id> priority=… content=…` 꼴이 선다(부모가 하위 에이전트에게 보낸 메시지에서 뜬 꼴)
  ⚠ 이 꼴이 아닌 입력(모르는 도구 이름 · 열쇠 · 값의 꼴)에는 아무것도 안 내고 지나간다.

**싣는 것** — 그림 문 · 게이트 건너뛰기 물음은 안 싣는다(그림 문은 Claude 쪽 사정이라 agy 에서는 막을 사고가 없다).
  · BOM 보정 — 쓰기 도구가 쓴 `.ps1` 에 BOM(`codex-safety-hooks.py` 의 `add_bom`)
  · 셸 실수 문 — `shell-slip.py` 의 `judge` 를 윈도에서는 PowerShell 문법으로 부른다. 레인이면 레인의 판으로 가른다: 레인 러너가
    띄운 agy(레인 표지 환경값 — `is_lane`)이거나, agy 하위 에이전트의 부름(입력의 `rootConversationId` 가 제 `conversationId` 와
    다르다 — 몸통이 읽는 서브에이전트 표지 열쇠로 옮겨 넘긴다)
  · 알림 셋 — 글과 거는 판정은 `note-hooks.py` 가 Claude 껍데기를 불러 낸다:
      검사 남기기 — 쓰기 도구가 쓴 경로가 검사 파일 꼴이면
      봉투 꼬리 — `invoke_subagent` 의 프롬프트가 봉투 종류 파일을 안 가리키면(리뷰 에이전트는 빼고). 종류 파일은 agy 의 스킬 홈
        (`~/.gemini/config/skills/` — 갈 곳 표 `route skills agy`)에서 찾는다
      리뷰 지적 — `change-review` 로 띄운 하위 에이전트가 메시지를 보내 왔으면

**모델에게 말이 닿는 자리.** PreToolUse 는 결정(`decision`)과 까닭(`reason` — 「agent or you」에게 보인다)을 받는다. PostToolUse 는
덧말 칸이 없고 도구 결과를 통째로 갈음하는 `overwriteResult`(CLI 1.5.21 · 앱 2.38 부터)만 있다. 모델을 부르기 전마다 도는
PreInvocation 의 `injectSteps` 는 판과 관계없이 닿는다 — 기록에서 도구 결과 바로 뒤 같은 턴 안에 낸 덧말이 선 것을 봤다
(`EPHEMERAL_MESSAGE` 가 `GENERIC` 도구 결과 다음 · 모델 응답 앞). 그래서 알림 셋은 다 이 길이다:
  · PostToolUse(`notes`)가 그 순간을 대화(`conversationId`)마다 임시 폴더의 줄 파일에 적어 두고, 다음 PreInvocation 이 한 번 싣고
    지운다. 같은 글은 한 번만 싣는다(나란히 돈 쓰기 둘). 리뷰는 띄운 하위 에이전트 id 를 적어 두고, PreInvocation 이 기록 꼬리
    (`transcriptPath`)에서 그 id 가 보낸 `SYSTEM_MESSAGE` 를 찾은 판에 싣는다 — 못 찾으면 id 를 다시 적어 다음 판을 기다린다
  · 늦음 — PreInvocation 이 도구 뒤 같은 턴에 돌면(위 기록) 도구 결과 바로 다음 모델 부름에 닿는다. 사람의 다음 말에만 돈다면
    한 박자 늦다. 리뷰 메시지가 기록에 적히기 전에 PreInvocation 이 돌면 그다음 부름에 닿는다
  · `overwriteResult` 로 결과 뒤에 붙이는 길은 안 쓴다 — 판이 낮은 agy 에서는 조용히 버려지고, 리뷰 지적은 도구 결과로 오지 않아
    그 길로는 못 닿는다. 한 길로 셋을 다 싣는다
  ⚠ 하위 에이전트가 끝나기 전에 길잡이를 묻는 메시지를 보내도 리뷰 지적이 붙는다 — 그 메시지의 꼴을 가를 기록이 없다.
**PreInvocation 은 한 손이 한 덩이로 낸다** — 항목 둘이 낸 `injectSteps` 가 합쳐지나를 문서가 안 적는다(PostToolUse 의
`overwriteResult` 는 마지막 것만 이긴다). 그래서 컨텍스트 알림 항목(`paisetup-context-alert`)의 손이 미룬 알림까지 싣는다 — 항목 이름은
배포본 설치기의 끝 검증이 그 이름을 읽어 그대로 둔다. 실는 꼴은 기록에서 닿은 것을 본 `ephemeralMessage` 다(문서는 이제
`systemMessage` 를 권한다 — 판이 바뀌어 안 닿으면 두 알림이 함께 빠진다).

**결정 값.** 셸 실수 문의 묻기(`ask`)는 agy 의 `force_ask` 로 옮긴다 — agy 의 `ask` 는 사람이 「늘 허락」한 도구면 안 묻는데,
Claude 의 묻기는 허락 규칙과 관계없이 묻는다. 막기(`deny`)는 `deny` 다. ⚠ 사람이 없는 판(러너의 `agy -p` ·
`--dangerously-skip-permissions`)에서 `force_ask` 가 지나가나 · 거절되나 · 시한까지 기다리나는 문서에 없다. 둘 것에는 결정을 안 낸다 — `allow` · `auto_approve` 는
사람의 권한 설정을 넓힌다.

⚠ **재다 져도 막지 않는다** — 어느 갈래든 무엇이 져도 0 으로 끝나고 빈 표(`{}`)를 낸다. 진 사실은 stderr 한 줄로 남긴다. 판정은
몸통마다 따로 감싸 하나가 져도 나머지는 선다. 문서는 사용자 훅의 실패(0 이 아닌 종료 · 시한 · JSON 아님)를 기록만 하고 넘긴다고
적지만, 옛 판은 0 이 아닌 훅을 도구 오류로 바꿔 그 도구를 다 막았다(아래 `script_word`).

**컨텍스트 알림은 모델을 부르기 전에 붙인다.** 문턱 · 한 번씩 · 다시 무장 · 창이 작아 알리지 않는 판정은 몸통
(`context-alert.py` 의 `step`)이 들고, 여기서는 사용량과 창을 재서 알릴 한 줄을 `injectSteps` 에 싣는다.
  · 사용량 — 훅 입력의 `transcriptPath` 가 이름 대는 기록에서 `input_tokens` 가 선 마지막 `PLANNER_RESPONSE` 줄의
    `input_tokens` + `cache_read_tokens`. 1.3.3 CLI 는 `<대화 폴더>/.system_generated/logs/transcript_full.jsonl` 을 대고
    (문서는 곁의 `transcript.jsonl`), 두 기록의 응답 줄 토큰 수는 같다 — 그래서 이름을 고르지 않고 대는 파일을
    읽는다. 캐시가 붙은 응답은 `input_tokens` 가 캐시 몫만큼 줄고 둘의 합이 앞 응답의 합에서 이어 는다 — 캐시 읽은 몫은
    `input_tokens` 밖에 있다
  · 창 — agy 는 창을 어디에도 안 적는다(기록 · 설정 · 훅 입력 · `agy models`). 그래서 자리 값(`PAISETUP_SITE` — 설치기가
    심는다)으로 가른다: 사외는 무료 판이라 200k, 사내는 회사 판이라 1M(사용자가 정한 값 · 모델별 표는 안 둔다). 자리를
    모르면 아무것도 안 붙인다
  · 압축 문턱 — agy 의 자동 압축 문턱(`AGY_CLI_AUTO_COMPACT_OVERRIDE` · 토큰 수 · `K`/`M` · 창의 백분율)이 서 있으면 알림
    문턱을 그 문턱보다 몸통의 `ALERT_ROOM` 앞으로 당긴다 — 안 당기면 압축과 같은 자리라 알림이 압축에 묻힌다
  · 한 번씩 — 모델을 부를 때마다 돌지만 몸통의 상태 파일이 대화(`conversationId`)마다 알린 문턱을 쥐어 같은 문턱에 두 번
    안 붙인다. 첫 부르기(`invocationNum` 0)도 잰다 — 그 번호는 사람의 글마다 0 부터 다시 세고, 도구 없이 한 번에
    답하는 턴은 0 하나뿐이다. 새 대화의 첫 부르기는 기록에 응답이 아직 없어 저절로 말이 없다
  ⚠ 재다 지면 아무 말 없이 빈 표(`{}`)를 낸다 — 모델을 부를 때마다 도는 훅이라 실패 줄은 매번 되풀이된다(몸통과 같은 규율).
  ⚠ 안티그래비티 앱의 기록(`~/.gemini/antigravity/brain/`)에는 응답 줄에 토큰 수가 없다 — 거기서 돌면 늘 말이 없다.

**배선도 이 파일이 든다** — `install` 이 agy 전역 훅 자리(`~/.gemini/config/hooks.json`)에 우리 이름(`paisetup-…`)의 항목만
얹는다. 그 파일은 「이름 → 설정」의 표라 남의 항목과 섞이지 않는다. 명령에는 이 파일의 절대 경로를 슬래시로 박고, 윈도에서는
따옴표를 안 친다(`script_word` — 까닭은 거기).
⚠ 사람이 우리 항목을 `"enabled": false` 로 꺼 두었으면 그 뜻을 잇는다.
`remove` 는 우리 이름의 항목만 걷는다(agy 를 고르지 않은 설치) — 사람이 꺼 둔 우리 항목도 우리 것이라 걷고, 파일이 없으면
짓지 않고, 다 걷혀 빈 표가 남아도 파일은 둔다.
⚠ 못 읽는 파일(JSON 이 아님 · 맨 위가 표가 아님)은 안 건드리고 까닭을 낸다.

출력 계약(`install` · `remove`) — 한 줄에 하나:
  CHANGED=0|1 · BACKUP=<경로>(고쳐 쓴 판에만) · ERROR=<까닭>(아무것도 안 썼다)
"""
import argparse
import importlib.util
import json
import os
import pathlib
import re
import shlex
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
# 쓰기 도구 → 쓴 경로의 열쇠(머리말 「왜 어댑터인가」 — 지금 판과 옛 판)
WRITE_PATH_KEYS = {'write_file': 'Path', 'edit_file': 'Path',
                   'write_to_file': 'TargetFile', 'replace_file_content': 'TargetFile',
                   'multi_replace_file_content': 'TargetFile'}
WRITE_TOOLS = tuple(WRITE_PATH_KEYS)
SHELL_TOOL = 'run_command'
SHELL_KEY = 'CommandLine'
SUBAGENT_TOOL = 'invoke_subagent'
SPECS_KEY = 'Subagents'               # 문서의 꼴 — 표의 목록
PROMPT_KEY = 'Prompt'
TYPE_KEY = 'TypeName'
REVIEW_TYPE = 'change-review'         # 우리가 까는 agy 리뷰 에이전트의 이름(agy-agents/agents/change-review.md)
SUBAGENT_ID = re.compile(r'"conversationId":\s*"([0-9A-Za-z-]+)"')   # 띄운 결과에 선 하위 에이전트 id
SYSTEM_MESSAGE = 'SYSTEM_MESSAGE'
REVIEW_SCAN_LINES = 200               # 리뷰 메시지를 찾는 기록 꼬리 — 모델 부름마다 보니 몇 걸음 안에 선다
SKILL_HOME = ('.gemini', 'config')    # agy 스킬 홈(`skills/`)의 부모 — 갈 곳 표 `route skills agy`
DECISION = {'ask': 'force_ask', 'deny': 'deny'}   # 몸통의 결정 → agy 의 결정(머리말 「결정 값」)
PENDING_SUBDIR = 'agy-pending-notes'  # 미룬 알림을 대화마다 적어 둘 폴더 — 시스템 임시 폴더 밑
HOOK_TIMEOUT = 10                  # 초 — agy 의 기본은 30. 다 파일 머리 · 꼬리만 읽는다
NOTES_TIMEOUT = 30                 # 초 — 알림 항목은 껍데기를 bash 로 띄운다(하나에 5 초 시한 · 하위 에이전트 여럿이면 차례로). agy 의 기본값
NAME_PREFIX = 'paisetup-'          # 우리 항목의 이름 머리 — 이 머리가 아닌 이름은 안 건드린다
BACKUP_SUFFIX = '.before-paisetup-'
RETIRED_MODES = ('drm-guide', 'utf8-bom')   # 더는 안 거는 갈래 — 옛 배선이 남은 홈에서 `install` 이 걷고, 걷기 전에 불리면 아무것도 안 하고 0 이다
RETIRED_NAMES = tuple(NAME_PREFIX + m for m in RETIRED_MODES)
MERGER_FILE = 'codex-hook-install.py'   # 원본을 떠 두고 쓰며 `BACKUP=` 줄을 내는 손(`write_reporting`)의 진본 — 곁에 같이 실린다
ENABLED_KEY = 'enabled'
CONTEXT_EVENT = 'PreInvocation'
CONTEXT_BODY = 'context-alert.py'   # 문턱 판정의 진본(`step`) · 기록 꼬리 읽기(`tail_lines`)
SHELL_SLIP_BODY = 'shell-slip.py'   # 셸 판정 · 레인 표지의 진본(`judge` · `is_lane`)
BOM_BODY = 'codex-safety-hooks.py'  # BOM 찍기의 진본(`add_bom`)
NOTES_BODY = 'note-hooks.py'        # 알림 셋의 손
# 자리 → agy 의 창(토큰) — 사용자가 정한 값이다. 사외는 무료 판, 사내는 회사 판. 표에 없는 자리는 알리지 않는다
SITE_WINDOW = {'outside': 200000, 'inside': 1000000}
AGY_COMPACT_ENV = 'AGY_CLI_AUTO_COMPACT_OVERRIDE'   # agy 의 자동 압축 문턱(머리말 「압축 문턱」)
PLANNER = 'PLANNER_RESPONSE'
PLANNER_USED_KEYS = ('input_tokens', 'cache_read_tokens')   # 둘의 합이 모델이 본 입력이다(머리말 「컨텍스트 알림」)


# ── 꼴 바꾸기 ────────────────────────────────────────────────────────────────────
def load(name, filename):
    """곁의 몸통을 모듈로 부른다 — 이름에 `-` 가 들어 import 문으로는 못 부른다."""
    sys.dont_write_bytecode = True   # 씨앗 자리는 거울로 깔린다 — 캐시를 흘리지 않는다
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tool_call(data):
    """(짧은 도구 이름, 인자 표). 이름에 묶음 머리(`default_api:` · `functions.`)가 붙어도 끝 이름으로 본다."""
    call = data.get('toolCall') if isinstance(data.get('toolCall'), dict) else {}
    args = call.get('args')
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    name = str(call.get('name') or '').split(':')[-1].split('.')[-1]
    return name, (args if isinstance(args, dict) else {})


def base_dir(data):
    """상대 경로를 풀 자리 — 첫 작업 폴더. 없으면 지금 자리."""
    ws = data.get('workspacePaths')
    if isinstance(ws, list) and ws and isinstance(ws[0], str) and ws[0]:
        return ws[0]
    return os.getcwd()


def guarded(label, fn, *args, failed=None):
    """판정 하나를 감싼다 — 지면 stderr 한 줄을 남기고 `failed` 다(머리말 「재다 져도 막지 않는다」)."""
    try:
        return fn(*args)
    except BaseException as e:  # noqa: BLE001 — 몸통의 종료(`SystemExit`)까지 받는다
        sys.stderr.write('agy 훅 %s — 재다 졌다(%s)\n' % (label, type(e).__name__))
        return failed


def written_paths(name, args):
    """쓰기 도구가 쓴 경로 — 쓰기가 아니거나 경로가 글이 아니면 []."""
    raw = args.get(WRITE_PATH_KEYS.get(name, ''))
    return [raw] if isinstance(raw, str) and raw else []


def conversation(data):
    cid = data.get('conversationId')
    return cid if isinstance(cid, str) and cid else ''


def subagent_specs(args):
    """`invoke_subagent` 인자 → [(유형, 프롬프트)]. 기록의 꼴(인자에 바로)과 문서의 꼴(`Subagents` 목록)을 받고, 어느 표든 두 칸이
    글이 아니면 None — 모르는 꼴이라 아무것도 안 낸다."""
    specs = args.get(SPECS_KEY) if SPECS_KEY in args else [args]
    if not isinstance(specs, list) or not specs:
        return None
    out = []
    for s in specs:
        kind, prompt = (s.get(TYPE_KEY), s.get(PROMPT_KEY)) if isinstance(s, dict) else (None, None)
        if not isinstance(kind, str) or not isinstance(prompt, str):
            return None
        out.append((kind, prompt))
    return out


# ── 미룬 알림 — 대화마다 줄 파일 하나 ────────────────────────────────────────────────
def pending_path(cid):
    name = re.sub(r'[^A-Za-z0-9_-]', '', cid)
    return os.path.join(tempfile.gettempdir(), PENDING_SUBDIR, name + '.jsonl') if name else None


def put_pending(cid, items):
    """미룬 것들({'note': 글} · {'review': 하위 에이전트 id})을 그 대화의 줄 파일 끝에 붙인다 — 나란히 돈 도구 훅이 겹쳐도
    줄 하나씩 붙는다."""
    path = pending_path(cid)
    if not path or not items:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(''.join(json.dumps(i, ensure_ascii=False) + '\n' for i in items))


def take_pending(cid):
    """그 대화의 미룬 것들을 거둔다 — 파일을 다른 이름으로 옮긴 뒤 읽고 지운다(옮기는 사이 붙는 줄은 새 파일로 간다)."""
    path = pending_path(cid)
    if not path or not os.path.isfile(path):
        return []
    taking = '%s.%d' % (path, os.getpid())
    os.replace(path, taking)
    try:
        with open(taking, encoding='utf-8') as f:
            lines = f.read().splitlines()
    finally:
        os.remove(taking)
    out = []
    for ln in lines:
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict):
            out.append(o)
    return out


def transcript_rows(ca, path, kind, limit=None):
    """기록 꼬리를 거꾸로 읽어 `type` 이 `kind` 인 줄들을 표로 — `limit` 은 읽을 줄 수(건너뛰는 줄도 센다). 파일이 없으면 빈 걸음."""
    if not path or not os.path.isfile(path):
        return
    for n, raw in enumerate(ca.tail_lines(path)):
        if limit is not None and n >= limit:
            break
        if kind.encode() not in raw:
            continue
        try:
            o = json.loads(raw)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get('type') == kind:
            yield o


def reviewers_spoke(ca, transcript, ids):
    """기록 꼬리에서 `ids` 가운데 메시지를 보내 온 하위 에이전트들 — `SYSTEM_MESSAGE` 줄의 `sender=<id> `(머리말 「리뷰」)."""
    found = set()
    for o in transcript_rows(ca, transcript, SYSTEM_MESSAGE, REVIEW_SCAN_LINES):
        content = o.get('content')
        if isinstance(content, str):
            found.update(i for i in ids if 'sender=%s ' % i in content)
    return found


def review_due(data, ca, waiting):
    """기다리던 리뷰들(하위 에이전트 id) 가운데 메시지가 온 것을 가려 → (실을 글 목록, 아직 기다리는 id 들)."""
    tp = os.path.expanduser(str(data.get('transcriptPath') or ''))
    spoke = guarded('review-scan', reviewers_spoke, ca, tp, waiting, failed=set())
    text = guarded('review-fix-note', lambda: load('note_hooks', NOTES_BODY).review_fix(), failed='') if spoke else ''
    return ([text] if text else []), [i for i in dict.fromkeys(waiting) if i not in spoke]


def due_notes(data, ca):
    """다음 모델 부름에 실을 미룬 알림 글들 — 차례대로 · 같은 글은 한 번. 아직 메시지가 안 온 리뷰는 다시 적어 둔다."""
    cid = conversation(data)
    items = take_pending(cid)
    notes = [i['note'] for i in items if isinstance(i.get('note'), str) and i['note']]
    waiting = [i['review'] for i in items if isinstance(i.get('review'), str) and i['review']]
    if waiting:
        texts, still_waiting = review_due(data, ca, waiting)
        notes += texts
        put_pending(cid, [{'review': i} for i in still_waiting])
    return list(dict.fromkeys(notes))


# ── 훅 갈래 ──────────────────────────────────────────────────────────────────────
def utf8_bom(name, args, data):
    """쓰기 도구가 쓴 PowerShell 파일에 BOM."""
    for p in written_paths(name, args):
        load('codex_safety_hooks', BOM_BODY).add_bom(p, base_dir(data))


def write_notes(name, args, data):
    """쓰기 도구가 쓴 경로가 검사 파일 꼴이면 검사 남기기 알림 → 미룰 것들."""
    paths = written_paths(name, args)
    text = guarded('keep-check-note', lambda: load('note_hooks', NOTES_BODY).keep_check(paths, base_dir(data)),
                   failed='') if paths else ''
    return [{'note': text}] if text else []


def review_ids(specs, data):
    """리뷰로 띄운 하위 에이전트들의 id — 결과의 id 와 띄운 표를 차례로 맞출 수 있을 때만."""
    ids = SUBAGENT_ID.findall(str(data.get('result') or ''))
    reviews = [n for n, (kind, _) in enumerate(specs) if kind == REVIEW_TYPE]
    return [ids[n] for n in reviews] if len(ids) == len(specs) else []


def envelope_note(specs):
    """리뷰가 아닌 띄우기들의 봉투 꼬리 알림 글 — 글은 띄우기마다 같아, 하나가 서면 나머지 껍데기는 안 띄운다(띄우기마다 bash 하나)."""
    home = os.path.join(os.path.expanduser('~'), *SKILL_HOME)
    for kind, prompt in specs:
        if kind != REVIEW_TYPE:
            text = guarded('envelope-tail-note', lambda p=prompt: load('note_hooks', NOTES_BODY).envelope_tail(p, home),
                           failed='')
            if text:
                return text
    return ''


def subagent_notes(args, data):
    """`invoke_subagent` → 미룰 것들 — 리뷰로 띄운 하위 에이전트마다 id, 봉투 꼬리 알림 글 하나."""
    specs = subagent_specs(args) or []
    text = envelope_note(specs)
    return [{'review': i} for i in review_ids(specs, data)] + ([{'note': text}] if text else [])


def notes(data):
    """PostToolUse — 쓰기 도구가 쓴 파일에 BOM 을 찍고, 알림 셋의 순간을 적어 둔다(머리말 「모델에게 말이 닿는 자리」). 둘은 따로
    감싸 하나가 져도 다른 하나는 선다. 알림은 도구가 진 판(`error`)이면 그 순간이 아니다."""
    name, args = tool_call(data)
    if name in WRITE_TOOLS:
        guarded('utf8-bom', utf8_bom, name, args, data)
    cid = conversation(data)
    if not cid or data.get('error'):
        return {}
    if name in WRITE_TOOLS:
        put_pending(cid, write_notes(name, args, data))
    elif name == SUBAGENT_TOOL:
        put_pending(cid, subagent_notes(args, data))
    return {}


def shell_slip(data):
    """PreToolUse — 셸 실수 문. 묻기 · 막기면 agy 의 결정과 까닭, 아니면 빈 표."""
    name, args = tool_call(data)
    command = args.get(SHELL_KEY)
    if name != SHELL_TOOL or not isinstance(command, str) or not command:
        return {}
    slip = load('shell_slip', SHELL_SLIP_BODY)
    cid, root = conversation(data), data.get('rootConversationId')
    marks = {slip.LANE_INPUT_KEY: cid} if isinstance(root, str) and root and cid and root != cid else {}
    decision, why = slip.judge(command, 'PowerShell' if os.name == 'nt' else 'Bash', lane=slip.is_lane(marks, os.environ))
    return {'decision': DECISION[decision], 'reason': why} if decision in DECISION else {}


def planner_used(ca, path):
    """agy 기록 → 마지막 응답이 본 입력 토큰 수 · 못 찾으면 None."""
    for o in transcript_rows(ca, path, PLANNER):
        if isinstance(o.get('input_tokens'), int):
            return sum(int(o.get(k) or 0) for k in PLANNER_USED_KEYS)
    return None


def context_line(data, ca):
    """PreInvocation 입력 → 알릴 한 줄 · 없으면 None(머리말 「컨텍스트 알림」)."""
    used = planner_used(ca, os.path.expanduser(str(data.get('transcriptPath') or '')))
    if used is None:
        return None
    window = SITE_WINDOW.get(ca.site())
    if window is None:
        return None
    compact = agy_compact(os.environ.get(AGY_COMPACT_ENV), window, ca)
    threshold = min(ca.THRESHOLD_TOKENS, compact - ca.ALERT_ROOM) if compact else ca.THRESHOLD_TOKENS
    return ca.step(data.get('conversationId'), used, window, threshold=max(0, threshold))


def agy_compact(val, window, ca):
    """agy 압축 문턱 값 → 토큰 수 · 못 읽으면 None(머리말 「압축 문턱」). 백분율은 창에 곱한다."""
    text = str(val or '').strip()
    if text.endswith('%'):
        try:
            pct = float(text[:-1])
        except ValueError:
            return None
        return int(window * pct / 100) if 0 < pct <= 100 else None
    return ca.tokens(text)


def pre_invocation(data):
    """PreInvocation — 컨텍스트 알림과 미룬 알림을 한 덩이 `injectSteps` 로(머리말 「PreInvocation 은 한 손이」)."""
    ca = guarded('context-alert-load', load, 'context_alert', CONTEXT_BODY)
    if ca is None:
        return {}
    lines = [guarded('context-alert', context_line, data, ca)]
    lines += guarded('pending-notes', due_notes, data, ca, failed=[])
    lines = [x for x in lines if x]
    return {'injectSteps': [{'ephemeralMessage': x} for x in lines]} if lines else {}


HOOKS = {'notes': notes, 'shell-slip': shell_slip, 'context-alert': pre_invocation}   # 갈래 → 손


# ── 배선 ─────────────────────────────────────────────────────────────────────────
def short_path(path):
    """윈도의 8.3 짧은 이름 — 못 얻으면 None. 짧은 이름이 꺼진 볼륨에서는 긴 이름이 그대로 돌아온다."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(32768)
        n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, len(buf))
    except (AttributeError, OSError):
        return None
    return buf.value if 0 < n < len(buf) else None


def script_word():
    """명령에 박을 이 파일의 자리 — 셸이 한 낱말로 읽는 꼴. 못 지으면 None.

    ⚠ **윈도에서는 따옴표를 안 친다.** agy 는 윈도에서 훅 명령을 cmd.exe 로 돌리면서 명령 속 큰따옴표를 `\\"` 로 감싸
      넘긴다(Go 의 인자 이스케이프). cmd 는 그 역슬래시를 모르고 python 은 따옴표를 글자로 받아,
      따옴표까지 붙은 경로를 못 찾고 2 로 진다 — agy 는 0 이 아닌 훅을 도구 오류로 바꿔 `view_file` 이 다 막히고 쓰기는
      「실패」로 보고된다. 그래서 cmd 가 가르는 글자(빈칸 · `&|<>^%"`)가 든 경로는 8.3 짧은 이름으로 그 글자를 없애고,
      그것도 안 되면 None 이다 — 깨진 훅을 심느니 안 심고 까닭을 낸다.
    """
    path = pathlib.Path(__file__).resolve()
    word = path.as_posix()
    if os.name != 'nt':
        return shlex.quote(word)

    def plain(w):
        return not any(c.isspace() or c in '&|<>^%"' for c in w)
    if plain(word):
        return word
    short = short_path(path)
    if short and plain(short):
        return pathlib.PureWindowsPath(short).as_posix()
    return None


def command(mode):
    return 'python -X utf8 %s %s' % (script_word(), mode)


def wanted():
    """우리 항목 — 이름 → agy 훅 설정. matcher 는 정규식이라 `^…$` 로 묶어 이름이 닮은 도구에 안 걸리게 한다.
    PreInvocation 은 matcher 를 안 받아 처리기를 이벤트 밑에 바로 둔다(agy 문서 「Hooks」의 꼴)."""
    def handler(mode, timeout=HOOK_TIMEOUT):
        return {'type': 'command', 'command': command(mode), 'timeout': timeout}

    def entry(event, tools, mode, timeout=HOOK_TIMEOUT):
        return {event: [{'matcher': '^(%s)$' % '|'.join(tools), 'hooks': [handler(mode, timeout)]}]}
    return {NAME_PREFIX + 'notes': entry('PostToolUse', WRITE_TOOLS + (SUBAGENT_TOOL,), 'notes', NOTES_TIMEOUT),
            NAME_PREFIX + 'shell-slip': entry('PreToolUse', (SHELL_TOOL,), 'shell-slip'),
            NAME_PREFIX + 'context-alert': {CONTEXT_EVENT: [handler('context-alert')]}}


def merge(current):
    """(새 표, 바뀌었나). 남의 이름은 그대로 · 걷힌 우리 이름은 빼고 · 우리 이름은 지금 꼴로 · 사람이 끈 우리 항목은 꺼진 채로."""
    out = dict((k, v) for k, v in current.items() if k not in RETIRED_NAMES)
    for name, spec in wanted().items():
        old = current.get(name)
        new = dict(spec)
        if isinstance(old, dict) and old.get(ENABLED_KEY) is False:
            new = {ENABLED_KEY: False, **new}
        out[name] = new
    return out, out != current


def without_ours(current):
    """(새 표, 바뀌었나) — 우리 이름(`paisetup-…`)의 항목만 걷는다. 사람이 꺼 둔 우리 항목도 우리 것이라 걷는다."""
    out = dict((k, v) for k, v in current.items() if not k.startswith(NAME_PREFIX))
    return out, out != current


def read_config(config):
    """(설정 표, 까닭) — 파일이 없으면 빈 표. 못 읽으면 표는 None 이고 까닭이 선다."""
    if not config.exists():
        return {}, ''
    try:
        current = json.loads(config.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as e:
        return None, '%s 를 JSON 으로 못 읽는다(%s) — 안 건드린다' % (config, type(e).__name__)
    if not isinstance(current, dict):
        return None, '%s 의 맨 위가 이름 → 설정의 표가 아니다 — 안 건드린다' % config
    return current, ''


def remove(config):
    """우리 항목만 걷는다 — 파일이 없거나 우리 항목이 없으면 안 쓴다. 출력 계약은 install 과 같다."""
    config = pathlib.Path(config).expanduser()
    current, why = read_config(config)
    if current is None:
        print('ERROR=' + why)
        return 1
    left, changed = without_ours(current)
    return save(config, left, changed)


def install(config):
    if script_word() is None:
        print('ERROR=이 파일의 자리(%s)에 셸이 가르는 글자가 있고 짧은 이름도 없다 — 따옴표 없이 부를 꼴을 못 지어 안 심는다'
              % pathlib.Path(__file__).resolve())
        return 1
    config = pathlib.Path(config).expanduser()
    current, why = read_config(config)
    if current is None:
        print('ERROR=' + why)
        return 1
    merged, changed = merge(current)
    return save(config, merged, changed)


def save(config, table, changed):
    """바뀌었으면 원본을 곁에 떠 두고 쓴다 — 출력 계약의 CHANGED · BACKUP 줄을 낸다."""
    if not changed:
        print('CHANGED=0')
        return 0
    load('codex_hook_install', MERGER_FILE).write_reporting(config, json.dumps(table, ensure_ascii=False, indent=2) + '\n',
                                                            BACKUP_SUFFIX)
    print('CHANGED=1')
    return 0


def hook_output(mode):
    """표준 입력의 훅 입력을 그 갈래의 손에 건넨다 — 입력이 표가 아니면 빈 표."""
    data = json.loads(sys.stdin.read() or '{}')
    return (HOOKS[mode](data) if isinstance(data, dict) else {}) or {}


def main():
    argv = sys.argv[1:]
    mode = argv[0] if argv else ''
    if mode in ('install', 'remove'):
        ap = argparse.ArgumentParser()
        ap.add_argument('mode')
        ap.add_argument('--config', required=True)
        args = ap.parse_args(argv)
        try:
            return (install if mode == 'install' else remove)(args.config)
        except Exception as e:  # noqa: BLE001 — 설치기는 이 한 줄로 까닭을 받는다
            print('ERROR=%s: %s' % (type(e).__name__, e))
            return 1
    # 훅 갈래 — 무엇이 져도 0 이고 표준 출력은 JSON 표 하나다(머리말 「재다 져도 막지 않는다」). 모르는 갈래(등록과 이 파일의
    # 판이 어긋난 자리) · 걷힌 갈래도 빈 표다
    out = {}
    if mode in HOOKS:
        out = guarded(mode, hook_output, mode, failed={})
    elif mode not in RETIRED_MODES:
        sys.stderr.write('agy 훅 — 모르는 갈래(%s) · 아무것도 안 한다\n' % mode)
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
