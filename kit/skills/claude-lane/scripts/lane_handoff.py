"""로컬 모델 레인이 도구를 쓰기 전마다 막을지 가른다 — 문맥 창이 차 가면 먼저 읽기를 막아 초안을 남기게 하고 끝에서는 다 막아 인계를 쓰게 하며, 큰 파일을 줄 범위 없이 열기 · 커밋 게이트 파일 · 서버가 못 읽는 그림도 막고, 창의 어디서 막나와 막을 때
레인에 하는 말이 여기 있다. 레인이 도구를 부르기 전마다 뜨는 훅(PreToolUse)이고, 띄우고 잇는 것은 `claude_lane.py` 가 하며, 여기서 막는 것은 셋이다. 하나는 창 끝의 인계다: 로컬 추론 서버에 지금 문맥이 얼마나 찼나를 묻고, 창 끝이
가까워지면 두 단으로 막는다. 정리 단에서는 새 재료를 끌어오는 도구만 막아 레인이 아는 것을 트리에 남기게 하고, 인계 단에서는 모든 도구를 막아 마지막 말(보고나 인계)만 남긴다. 다른 하나는 게이트 파일이다: 커밋 게이트의 몸통 · 선언(`.githooks/` ·
`gates.conf`)을 짚는 부름은 창이 얼마나 찼든 막는다(`gate_file`). 그리고 그림 파일을 여는 Read 는 서버가 그림을 못 읽는 판이면 막는다(`image_read`).

    python lane_handoff.py < <훅 입력 JSON>

부르는 자리 — 러너(`claude_lane.py`)가 local 결제의 레인에만 `--settings` 로 건다. 홈 설정에 걸지 않는다: 도구 부름마다 프로세스가
뜨는 훅이라 모든 세션이 무거워진다.

**왜 있나.** local 레인은 CLI 의 자동 압축을 끈다 — 로컬 모델이 긴 대화를 요약하는 데 몇 분씩 생각하다 출력 상한에 닿아 빈 요약을
낸다. 압축 대신 레인이 창이 차기 전에 인계를 내고 멈추면, 부른 쪽이 그 인계로 새 대화의 레인을 띄워 잇는다(`--handoff`).

**재는 값** — 서버 슬롯의 `n_prompt_tokens`(마지막 요청의 프롬프트 + 낸 토큰 — 캐시분까지 든다)와 창 `n_ctx`. 서버가 제 토크나이저로
센 값이라 CLI 의 어림보다 맞고, 창도 같은 답에서 받아 서버 설정을 바꿔도 안 어긋난다. 서버 하나에 레인 하나라 슬롯은 첫 칸이다.

**천장** — 창이 아니라 창에서 CLI 의 출력 몫을 뺀 자리다(`ceiling`). 프롬프트가 그 자리를 넘으면 CLI 가 요청을 안 보내고 레인이 보고
없이 끝난다. 재는 값에는 지금 응답이 낸 토큰(생각 · 쓸 글)까지 들어, 다음 요청의 프롬프트에 가깝다.

**두 단** — 인계 단(`final_at`)은 천장에서 `EDGE_RESERVE` 를 뺀 자리, 정리 단(`save_at`)은 거기서 `SAVE_RESERVE` 를 더 뺀 자리다.
천장이 작으면 인계 단은 천장의 4분의 3 보다 앞당겨지지 않고, 정리 몫은 천장에 비례해 준다.
- 정리 단 — 읽는 도구(Read · Grep · Glob · Skill)와 `git` 밖의 셸은 막고, 쓰기(Write · Edit)와 상태를 보는 `git` 명령은 연다. 다음 대화가
  받는 것은 트리와 마지막 말뿐이라, 대화 맥락에만 든 앎은 다음 대화가 원본을 다시 읽어야 되찾는다. 앎이 산출물의 초안으로 트리에 서
  있으면 다음 대화는 그것을 잇는다(커밋 안 한 고침도 트리에 남아 다음 대화와 거두기가 잇는다). 읽기는 결과가 커서 이 단에서 멈추고, 쓰기는 결과가 작아
  천장 바로 앞까지 연다 — 아는 것을 쓰는 응답 하나가 긴 생각과 쓸 글을 함께 내 몇 만 토큰을 쓰기도 하니, 쓰기를 일찍 막으면 남기려던 그 응답이 막힌다
- 인계 단 — 모든 도구를 막는다. 남은 걸음은 마지막 말 하나다 — 그 말을 쓸 몫은 CLI 가 출력 몫으로 떼어 두었다
- 단 밖에서도 큰 파일을 줄 범위 없이 통째로 여는 Read 는 막는다 — 창이 넓어도 통째 읽기 몇 번이 정리 단을 앞당긴다. 막는 말이 크기와
  찬 양을 사실로 대고, 같은 파일도 줄 범위를 준 부름은 연다
- 한 응답이 부른 도구 여럿은 같은 문맥 값으로 하나씩 재이니, 같은 값에서 먼저 연 부름의 어림(Read 는 파일 크기)을 쌓아 그 합으로 가른다

**왜 알림이 아니라 막음인가** — 곁에 붙인 알림은 모델이 「남은 일이 작으니 끝내는 게 낫다」로 읽고 흘린다. 그 판단이 틀리면 레인은
창을 넘겨 보고 없이 멈추고 그때까지의 판이 빈손이 된다. 막으면 모델은 막힌 까닭이 연 길로 간다.

⚠ **재다 지면 아무 말 없이 0 으로 끝난다** — 도구 부름마다 걸리는 훅이라 실패 줄이 매 걸음 되풀이된다.
**왜 게이트 파일을 막나** — local 레인은 제 트리에서 커밋해 커밋 게이트를 지난다. 게이트에 막히면 작은 창의 레인이 막힌 까닭을
캐러 게이트 · 훅 파일을 읽다 창을 다 써 한 판이 빈손이 된다. 까닭은 게이트가 찍은 판정 줄이 이미 들고, 「열지 말라」는 글은 이
레인을 못 막는다 — 그래서 훅이 막는다. 재기와 무관해 서버에 묻기 전에 가른다.

**왜 그림을 막나** — 서버가 그림 해석기 없이 뜬 판이면 그림이 든 요청은 서버가 500 으로 거절하고, CLI 는 그 자리에서 레인을 끝낸다.
서버는 그림을 읽나를 상태(`/props` 의 `modalities.vision`)로 알린다 — 거짓일 때만 막고, 못 읽으면 막지 않는다. PDF 도 Read 가 페이지를
그림으로 싣는다.

⚠ **덧말은 사실로 쓴다** — 명령조의 바깥 글은 프롬프트 주입 방어에 걸릴 수 있다.
"""
import contextlib
import json
import os
import re
import shlex
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

EVENT = 'PreToolUse'
BASE_URL_ENV = 'ANTHROPIC_BASE_URL'   # 러너가 local 레인의 환경에 서버 주소로 싣는 이름(`runner_common.BASE_URL_ENV`) — 훅은 가볍게 떠야 해 바탕을 안 싣고, 셸 레인 검사가 둘이 같은지 잰다
SLOTS_PATH = '/slots'
SLOTS_TIMEOUT_SEC = 2  # 서버에 창과 찬 양을 묻는 시한(초)
# 문맥 크기는 레인 자신의 대화 기록(훅 입력의 `transcript_path`)에서, 이 부름이 든 응답의 사용량으로 읽는다 — 서버 칸(`/slots`)의 값은
#   자동 모드의 안전 분류기가 같은 서버 · 같은 칸으로 보낸 요청이 덮어, 레인 대화의 절반 크기로 읽히기도 한다. 칸은 창 크기와, 기록에서
#   못 찾을 때 물러설 값으로만 쓴다
USAGE_KEYS = ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens', 'output_tokens')
TRANSCRIPT_TRIES = 20        # 기록 끝에서부터 부름 id 가 든 줄을 몇 개까지 볼까 — 결과 · 훅 기록 줄 몇 개 뒤에 응답 줄이 있다
# CLI 가 요청마다 출력에 떼어 두는 몫 — 프롬프트가 창에서 이 몫을 뺀 자리를 넘으면 CLI 가 보내지도 않고 「Prompt is too long」으로
#   레인을 끝낸다(보고 없이). 그래서 두 단은 창이 아니라 그 천장에서 센다. 러너가 local 레인에 이 이름으로 값을 싣고, 훅은 CLI 와 같은
#   환경에서 뜨니 CLI 가 쓰는 값을 그대로 읽는다
OUTPUT_ENV = 'CLAUDE_CODE_MAX_OUTPUT_TOKENS'
# 인계 단의 여유(토큰) — 쓰기는 그 결과의 어림까지 더해 천장에서 이 여유 안에 들면 막는다. 요청마다 CLI 가 덧붙이는 짧은 알림의
#   몫이다. 마지막 말을 쓸 몫은 CLI 가 출력 몫으로 따로 떼어 두니 여기 안 든다 — 이 여유를 크게 잡으면 아는 것을 쓰는 응답(긴 생각 +
#   쓸 글) 하나가 천장 한참 앞에서 막힌다
EDGE_RESERVE = 3000  # 모든 도구를 막는 자리와 창의 천장 사이에 두는 여유(토큰)
# 정리 단의 몫(토큰) — 읽기를 멈춘 뒤 아는 것을 산출물 초안으로 쓰는 몫(잰 값은 `references/DESIGN.md` 「잰 것」).
#   쓸 몫은 읽은 만큼이라 작은 천장에서는 천장의 `SAVE_SHARE` 분의 1 로 준다 — 고정 몫이면 작은 창에서 읽을 자리가 안 남아, 잇는 판이
#   제 초안을 읽고 나면 원본 하나도 못 읽고 멈추기를 되풀이한다
SAVE_RESERVE = 50000  # 읽기를 멈춘 뒤 초안을 쓰게 남기는 몫(토큰)
SAVE_SHARE = 4  # 작은 창에서 그 몫을 천장의 몇 분의 1 로 줄이나
SAVE_TOOLS = ('Write', 'Edit')         # 정리 단에 여는 도구 — 셸은 `git` 명령만 따로 연다(`git_only`)
SHELL_TOOL = 'Bash'
# 셸 명령의 첫 줄을 따옴표 밖의 이 기호에서 마디로 갈라 마디마다 본다 — 둘째 줄부터는 here-doc 본문일 수 있어 안 본다
SHELL_OPS = ';&|'
# 출력 돌리기(`2>&1` · `&>` · `&>>`)는 마디를 가르기 전에 걷는다 — 그 안의 `&` 는 이음표가 아닌데 이음표로 잘려, 정리 단의
#   `git status … 2>&1` 이 막힌다
REDIRECT_RE = re.compile(r'\d*>&\d+|&>>?')
# 정리 단에 여는 git 명령 — 상태 보기와 파일 옮기기 · 지우기. `show` 와 내용을 내는 `diff` · `log` 는 파일 내용을 통째로 끌어올 수 있어 안 연다 —
#   `log` 는 한 줄 꼴(`SAVE_LOG_FLAG`)에 내용 깃발이 없을 때만, `diff` 는 이름 · 통계만 내는 깃발(`SAVE_DIFF_FLAGS`)이 있을 때만 연다
SAVE_GIT = ('status', 'rm', 'mv')  # 읽기를 막은 뒤에도 여는 git 명령
SAVE_LOG_FLAG = '--oneline'
CONTENT_FLAGS = ('-p', '-u', '--patch')
SAVE_DIFF_FLAGS = ('--stat', '--shortstat', '--name-only', '--name-status')
# 커밋 게이트의 몸통 · 선언 — 경로 조각이나 셸 글자 안의 `.githooks` 폴더와 `gates.conf` 파일. 부름의 입력 가운데 이 칸들의 글자로 가른다
GATE_FILE_RE = re.compile(r'(?:^|[\s\\/"\'=])\.githooks(?:[\s\\/"\']|$)|gates\.conf')
GATE_INPUT_KEYS = ('file_path', 'path', 'pattern', 'command')
HANDOFF_MARK = 'HANDOFF'   # 인계 보고의 첫 줄 표지(`runner_common.HANDOFF_MARK`) — 훅은 가볍게 떠야 해 바탕을 안 싣고, 셸 레인 검사가 둘이 같은지 잰다
SAVE, FINAL = 'save', 'final'
# 마지막 말의 꼴 — 정리 단 · 인계 단이 함께 알린다. 남은 일을 둔 채 표지 없이 보고하면 러너가 끝난 일(`ok`)로 읽는다
HANDOFF_SPEC = (f'맡은 일이 다 끝났으면 보통 보고, 남은 일이 있으면 인계다. 인계의 첫 줄은 `{HANDOFF_MARK}` 한 낱말이고, 그 아래에 한 것 · '
                '남은 것 · 고친 파일 · 다음 첫 걸음 · 다시 읽지 않아도 되는 결론(읽은 파일과 거기서 얻은 것)을 든다. '
                '다음 판이 옮겨 적을 원본 조각(문장 · 경계 · 명령)은 요약하지 않고 글자 그대로 싣는다 — 요약만 받은 판은 원본을 다시 연다.')
# 한 응답이 도구 여럿을 함께 부르면 훅은 결과가 붙기 전의 같은 문맥 값으로 하나씩 본다 — 하나씩은 문턱 아래여도 결과가 함께 붙어
#   천장을 넘는다. 그래서 같은 문맥 값에서 먼저 연 부름의 어림을 쌓아(`PENDING_DIR` · 대화마다 파일 하나) 단을 그 합으로 가른다
READ_TOOL = 'Read'
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.pdf')   # Read 가 그림으로 싣는 파일 — PDF 는 쪽마다 그림으로 그려 싣는다
PROPS_PATH = '/props'        # 서버 상태 — 그림을 읽나는 `modalities.vision` 이 든다(llama-server)
BYTES_PER_TOKEN = 2.5        # 읽은 결과(줄 번호 포함)의 바이트 대 토큰 — 잰 값보다 작게 둬 토큰을 넉넉히 센다(`DESIGN.md` 「잰 것」)
READ_MAX_TOKENS = 25000      # CLI 의 Read 가 한 번에 내는 상한 — 넘는 파일은 내용 대신 짧은 오류를 낸다
BIG_READ_SHARE = 16          # 줄 범위 없이 여는 Read 가 천장의 이 분의 1 을 넘으면 막는다 — 큰 파일 몇 장을 통째로 읽은 판이 인계로 끊겼다
OTHER_TOKENS = 2000          # 크기를 미리 모르는 부름(셸 · 찾기)의 어림
PENDING_DIR = 'claude-lane-handoff'   # 시스템 임시 자리 밑
LOCK_WAIT_SEC = 1.0          # 함께 뜬 훅끼리 차례를 기다리는 시간(초) — 못 쥐면 어림 없이 가른다


def server_json(path, url=None):
    """서버의 `path` 칸(풀린 JSON) — 서버 주소가 없으면 None, 못 물으면 OSError · ValueError. 서버 주소는 CLI 가 요청을 보내는 곳
    (`BASE_URL_ENV`)이다."""
    url = url or os.environ.get(BASE_URL_ENV)
    if not url:
        return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 루프백이다 — 사용자 프록시를 안 탄다
    with opener.open(url + path, timeout=SLOTS_TIMEOUT_SEC) as r:
        return json.loads(r.read())


def slot_fill(url=None):
    """서버 첫 슬롯의 (지금 찬 토큰, 창) — 못 물으면 None."""
    slots = server_json(SLOTS_PATH, url)
    first = slots[0] if isinstance(slots, list) and slots and isinstance(slots[0], dict) else {}
    used, window = first.get('n_prompt_tokens'), first.get('n_ctx')
    if isinstance(used, int) and isinstance(window, int) and window > 0:
        return used, window
    return None


def transcript_used(path, tool_use_id):
    """레인 대화 기록에서 이 부름이 든 응답의 사용량 합(입력 + 캐시 + 출력) — 다음 요청의 프롬프트에서 이 부름의 결과만 빠진 크기다.
    기록이나 그 응답을 못 찾으면 None. 기록 끝에서부터 부름 id 가 든 줄을 차례로 보며 그 부름을 든 응답 줄을 찾는다 — 같은 id 는 뒤쪽의
    도구 결과 · 훅 기록 줄에도 적힌다. 기록은 수 MB 라 통째로 풀지 않고 걸린 줄만 읽는다."""
    try:
        data = Path(path).read_bytes()
    except (OSError, TypeError, ValueError):
        return None
    key = str(tool_use_id).encode('utf-8') if tool_use_id else b''
    stop = len(data)
    for _ in range(TRANSCRIPT_TRIES if key else 0):
        at = data.rfind(key, 0, stop)
        if at < 0:
            return None
        start, end = data.rfind(b'\n', 0, at) + 1, data.find(b'\n', at)
        stop = start
        try:
            row = json.loads(data[start:end if end >= 0 else len(data)])
        except ValueError:
            continue
        message = (row.get('message') or {}) if row.get('type') == 'assistant' else {}
        usage = message.get('usage')
        calls = [b.get('id') for b in message.get('content') or [] if isinstance(b, dict) and b.get('type') == 'tool_use']
        if isinstance(usage, dict) and tool_use_id in calls:
            total = sum(usage.get(k) or 0 for k in USAGE_KEYS)
            return total if total > 0 else None
    return None


def ceiling(window, env=None):
    """프롬프트가 넘으면 CLI 가 안 보내는 토큰 — 창에서 CLI 의 출력 몫(`OUTPUT_ENV`)을 뺀 자리. 몫을 못 읽으면 창 그대로."""
    raw = (os.environ if env is None else env).get(OUTPUT_ENV, '')
    out = int(raw) if raw.strip().isdigit() else 0
    return window - out if 0 < out < window else window


def final_at(top):
    """인계 단이 서는 토큰 — 천장에서 인계 여유를 뺀 자리(천장의 4분의 3 보다 앞당기지 않는다)."""
    return max(top - EDGE_RESERVE, top * 3 // 4)


def save_at(top):
    """정리 단이 서는 토큰 — 인계 단에서 정리 몫(`SAVE_RESERVE` 와 천장의 `SAVE_SHARE` 분의 1 가운데 작은 것)을 더 뺀 자리."""
    return final_at(top) - min(SAVE_RESERVE, top // SAVE_SHARE)


def stage(tokens, top):
    """`tokens` 가 어느 단인가 → FINAL · SAVE · None(막지 않는다)."""
    if tokens >= final_at(top):
        return FINAL
    if tokens >= save_at(top):
        return SAVE
    return None


def estimate(tool, tool_input):
    """그 부름의 결과가 문맥에 더할 토큰의 어림 — Read 는 파일 크기(읽을 줄만큼)로, 쓰기는 0, 그 밖은 `OTHER_TOKENS`."""
    if tool in SAVE_TOOLS:
        return 0
    if tool != READ_TOOL:
        return OTHER_TOKENS
    try:
        data = Path((tool_input or {}).get('file_path', '')).read_bytes()
    except (OSError, ValueError):
        return OTHER_TOKENS
    share = 1.0
    limit = (tool_input or {}).get('limit')
    if isinstance(limit, int) and limit > 0:
        share = min(1.0, limit / max(1, data.count(b'\n') + 1))
    return min(int(len(data) * share / BYTES_PER_TOKEN), READ_MAX_TOKENS)


def pending_path(session):
    return Path(tempfile.gettempdir()) / PENDING_DIR / f'{session}.json'


@contextlib.contextmanager
def held_pending(session, used):
    """같은 문맥 값(`used`)에서 앞서 연 부름의 어림 합을 잠금째 쥔다 → [합] 한 칸짜리 목록. 안에서 이 부름을 열면 그 칸에 제 어림을 더하고,
    나갈 때 그 값을 적는다. 문맥 값이 바뀌었으면(새 요청이 결과를 실었다) 합은 0 에서 선다. 잠금을 못 쥐거나 파일을 못 다루면 0 을 주고
    아무것도 안 적는다 — 어림 없이 가른다."""
    path = pending_path(session)
    lock = path.with_suffix('.lock')
    fd = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + LOCK_WAIT_SEC
        while fd is None and time.monotonic() <= deadline:
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                time.sleep(0.02)
    except OSError:
        fd = None
    if fd is None:
        yield [0]
        return
    try:
        try:
            saved = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            saved = {}
        box = [saved.get('pending', 0) if saved.get('used') == used else 0]
        yield box
        try:
            path.write_text(json.dumps({'used': used, 'pending': box[0]}), encoding='utf-8')
        except OSError:
            pass
    finally:
        os.close(fd)
        try:
            os.unlink(lock)
        except OSError:
            pass


def shell_steps(line):
    """셸 한 줄 → 마디마다의 낱말 목록 — 따옴표 밖의 `SHELL_OPS` 에서 가른다. 못 가르면(따옴표가 안 닫혔다) None."""
    lexer = shlex.shlex(REDIRECT_RE.sub(' > ', line), posix=True, punctuation_chars=SHELL_OPS)
    lexer.whitespace_split = True
    steps, words = [], []
    try:
        for token in lexer:
            if token and set(token) <= set(SHELL_OPS):
                steps.append(words)
                words = []
            else:
                words.append(token)
    except ValueError:
        return None
    return [w for w in steps + [words] if w]


def save_step(words):
    """한 마디가 정리 단에 열린 꼴인가 — `cd <자리>` 이거나 `git [-C <자리>] <SAVE_GIT 의 명령> …` · 한 줄 `log` · 이름 · 통계 `diff`."""
    if words[0] == 'cd':
        return len(words) == 2
    if words[0] != 'git':
        return False
    rest = words[1:]
    if rest[:1] == ['-C']:
        rest = rest[2:]
    if not rest:
        return False
    sub, flags = rest[0], rest[1:]
    if sub == 'log':
        return SAVE_LOG_FLAG in flags and not any(f in CONTENT_FLAGS for f in flags)
    if sub == 'diff':
        return any(f in SAVE_DIFF_FLAGS for f in flags) and not any(f in CONTENT_FLAGS for f in flags)
    return sub in SAVE_GIT


def command_steps(command):
    """셸 명령의 마디들 — 첫 줄에서 가르고, 첫 줄에서 따옴표가 안 닫히면(여러 줄 `-m`) 명령 전체로 가른다. 빈 명령이면 None."""
    text = (command or '').strip()
    lines = text.splitlines()
    return (shell_steps(lines[0]) or shell_steps(text)) if lines else None


def git_only(command):
    """셸 명령이 열린 `git` 명령(과 그 앞의 `cd`)뿐인가 — 첫 줄의 마디마다 본다(`command_steps`). 빈 명령 · `cd` 만인 명령은 아니다."""
    steps = command_steps(command)
    return bool(steps) and all(save_step(w) for w in steps) and any(w[0] == 'git' for w in steps)


def save_allows(tool, tool_input):
    """정리 단에 그 도구 부름을 여나 — 쓰기 도구와 `git` 만 하는 셸."""
    if tool in SAVE_TOOLS:
        return True
    return tool == SHELL_TOOL and git_only((tool_input or {}).get('command'))


def fill_words(used, window, top):
    return (f'이 레인의 문맥이 창의 {used * 100 // window} %({used // 1000}k / {window // 1000}k 토큰 · CLI 가 요청을 안 보내는 천장 '
            f'{top // 1000}k)다')


def save_message(used, window, top):
    return (f'레인 정리 단 — {fill_words(used, window, top)}. 이 부름(과 같은 응답에서 먼저 연 부름)의 결과까지 더하면 정리 단에 든다. '
            f'이 단에도 열린 것: 쓰기(Write · Edit)와 git {" · ".join(SAVE_GIT)} · log --oneline · diff --stat. 막힌 것: 새 재료를 읽는 도구, git 밖의 셸, 내용을 내는 git 명령(grep · show · 내용을 내는 '
            'diff · log). '
            f'문맥이 {final_at(top) // 1000}k 에 닿으면 모든 도구가 막힌다. 다음 대화의 레인이 받는 것은 이 작업 트리와 이 레인의 마지막 '
            '말뿐이라, 대화 맥락에만 든 앎은 다음 레인이 원본을 다시 읽어야 되찾는다. 그래서 이 단에서 할 것은 하나다: '
            '지금까지 알게 된 것을 산출물 자체에 초안으로 쓴다(산출물을 묘사하는 글이 아니다 · 한 응답의 출력에는 상한이 있어 큰 글은 '
            '여러 번의 Write · Edit 로 나눠 쓴다). 쓴 파일은 커밋 없이 트리에 남아 다음 레인과 부모가 잇는다. 그 뒤의 걸음은 마지막 말 '
            f'하나다: {HANDOFF_SPEC}')


def final_message(used, window, top):
    return (f'레인 인계 막음 — {fill_words(used, window, top)}. 끝에 닿아 이 레인에서는 도구를 더 쓰지 못한다. 자동 압축이 꺼져 있어 '
            '천장을 넘기면 보고 없이 멈추기 때문이다. 남은 일은 새 대화의 레인이 이 작업 트리에서 잇는다 — 고친 파일은 트리에 그대로 '
            f'남는다. 이 레인에 남은 걸음은 마지막 말 하나다: {HANDOFF_SPEC}')


def big_read_at(top):
    """줄 범위 없이 여는 Read 를 막는 토큰 — 천장(`top`)의 `BIG_READ_SHARE` 분의 1. 러너의 시작 줄도 이 값으로 찍는다."""
    return top // BIG_READ_SHARE


def big_read(tool, tool_input, cost, top):
    """줄 범위(`limit`) 없이 큰 파일을 통째로 여는 Read 인가."""
    limit = (tool_input or {}).get('limit')
    return tool == READ_TOOL and not (isinstance(limit, int) and limit > 0) and cost >= big_read_at(top)


def big_read_message(tool_input, cost, used, window, top):
    name = Path(str((tool_input or {}).get('file_path', ''))).name or '그 파일'
    return (f'레인 큰 읽기 — {name} 는 통째로 열면 약 {cost // 1000}k 토큰으로, 천장 {top // 1000}k 의 {cost * 100 // top} % 다. '
            f'{fill_words(used, window, top)}. 줄 범위 없이 여는 Read 는 {big_read_at(top) // 1000}k 토큰을 넘는 파일에서 막힌다 — '
            '같은 파일도 offset · limit 를 준 Read 는 열리고, 볼 자리는 Grep(-n)으로 줄 번호를 잡을 수 있다.')


def gate_file(tool_input):
    """부름이 커밋 게이트의 몸통 · 선언을 짚나 — 읽기 · 찾기 · 셸 어느 도구든 입력의 경로 · 패턴 · 명령 글자로 가른다."""
    return any(isinstance(v := (tool_input or {}).get(k), str) and GATE_FILE_RE.search(v) for k in GATE_INPUT_KEYS)


def image_read(tool, tool_input):
    """그림(PDF 포함) 파일을 여는 Read 인가."""
    return tool == READ_TOOL and str((tool_input or {}).get('file_path', '')).lower().endswith(IMAGE_EXT)


def server_sees(url=None):
    """서버가 그림을 읽나 — `/props` 의 `modalities.vision`. 서버 주소가 없거나 그 칸을 못 읽으면 None(막지 않는다)."""
    try:
        props = server_json(PROPS_PATH, url)
    except (OSError, ValueError):
        return None
    vision = (props.get('modalities') or {}).get('vision') if isinstance(props, dict) else None
    return vision if isinstance(vision, bool) else None


def image_message(tool_input):
    name = Path(str((tool_input or {}).get('file_path', ''))).name or '그 파일'
    return (f'레인 그림 — 이 레인의 로컬 서버 판은 그림을 못 읽는다(서버 상태의 modalities.vision 이 거짓). {name} 같은 그림 · PDF 파일은 '
            '이 레인에서 열리지 않는다 — 여는 요청은 서버가 거절해 레인이 그 자리에서 끝난다. 같은 사실은 HTML · 표 · 글 원본에서 읽을 수 있고, '
            '그림으로만 볼 수 있는 것은 보고에 「그림으로 확인할 것」으로 적어 부른 쪽에 맡긴다.')


def gate_message():
    return ('레인 게이트 파일 — 커밋 게이트의 몸통 · 선언(.githooks/ · gates.conf)은 이 레인에서 열리지 않는다. 게이트가 막은 까닭은 '
            '커밋 출력의 판정 줄(✖ · 막은 검사)이 든다. 같은 빨강이 나아짐 없이 두 번이면 커밋 없이 고친 파일과 그 판정 줄을 보고로 '
            '내고, 거두는 쪽이 본 사본에서 커밋한다.')


def decide(tool, tool_input, used, window, top, pending):
    """한 부름의 가름 → (거절 까닭 또는 None, 열면 쌓을 어림). `pending` 은 같은 문맥 값에서 먼저 연 부름의 어림 합이다.
    인계 단(먼저 연 부름까지 더해)이면 다 막는다. 쓰기 · git 은 그 밖에서 연다. 읽기는 이 부름의 어림까지 더해 정리 단에 들면 막고,
    단 밖에서도 줄 범위 없이 큰 파일을 통째로 여는 Read(`big_read`)는 막는다."""
    now = stage(used + pending, top)
    if now == FINAL:
        return final_message(used, window, top), 0
    cost = estimate(tool, tool_input)
    if save_allows(tool, tool_input):
        if stage(used + pending + cost, top) == FINAL:
            return final_message(used, window, top), 0
        return None, cost
    if now == SAVE or stage(used + pending + cost, top):
        return save_message(used, window, top), 0
    if big_read(tool, tool_input, cost, top):
        return big_read_message(tool_input, cost, used, window, top), 0
    return None, cost


def verdict(data, fill, env=None):
    """훅 입력과 슬롯의 (찬 토큰, 창)에서 거절 까닭을 낸다 — 막지 않으면 None. 찬 토큰은 대화 기록의 값이 앞서고(`transcript_used`),
    못 찾으면 슬롯의 값이다. 연 부름의 어림은 대화(`session_id`)마다 쌓는다."""
    if not fill:
        return None
    window = fill[1]
    used = transcript_used(data.get('transcript_path'), data.get('tool_use_id')) or fill[0]
    top = ceiling(window, env)
    with held_pending(str(data.get('session_id') or 'none'), used) as box:
        reason, cost = decide(data.get('tool_name'), data.get('tool_input'), used, window, top, box[0])
        box[0] += cost
    return reason


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or data.get('hook_event_name') != EVENT:
            return 0
        tool, tool_input = data.get('tool_name'), data.get('tool_input')
        if gate_file(tool_input):
            reason = gate_message()
        elif image_read(tool, tool_input) and server_sees() is False:
            reason = image_message(tool_input)
        else:
            reason = verdict(data, slot_fill())
    except Exception:  # noqa: BLE001 — 재다 지면 조용히 끝난다(머리말 ⚠)
        return 0
    if reason:
        sys.stdout.write(json.dumps({'hookSpecificOutput': {'hookEventName': EVENT, 'permissionDecision': 'deny',
                                                            'permissionDecisionReason': reason}}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
