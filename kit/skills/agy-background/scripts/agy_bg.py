"""제미나이(agy)에게 일을 맡기고 답을 파일로 받는다 — 어느 모델부터 부르나, 무엇을 한도 · 과부하로 보고 다음 모델로 넘기나, API 키로 띄울 때 우리 규범 · 스킬 · 훅을 어떻게 싣나, 언제 답이 다 왔다고 보나가 여기서 정해지고, 권한은 묻지 않으며
작업 자리 밖에 쓰는 것도 안 막는다. 맡기는 쪽(Claude · Codex)이 백그라운드 Bash 에서 `pythonw` 로 부른다.

    pythonw agy_bg.py --prompt-file <파일> --out <답 파일> --cwd <작업 자리> [--model <이름>] [--timeout <초>]
                      [--conversation <id>]

내는 것 — 답과 맨 끝 줄 `[agy-bg] …` 을 `--out` 파일에 쓴다(어느 갈래로 끝나든). 끝 줄의 칸 · 종료 코드 · 인자의 뜻은 `--help`
가 든다(표준 출력에 찍는 것은 그것뿐이다). 한도나 과부하면 다음 후보 모델로 다시 띄운다(`candidates`) —
이어 묻기는 그 대화가 있는 홈의 후보로만 넘어간다(`same_home`).
왜 `pythonw` 인가 · 로그를 훑는 까닭 · `api:` 후보의 가짜 홈은 `references/DESIGN.md` 가 든다.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

AGY = 'agy'
# 무는 꼴 넷 — 왜 그때 끊나 · 안 끊나와 잰 판은 references/DESIGN.md 「왜 로그를 훑나」 · 「로그인 방식의 과부하」 가 든다
# 한도 — 로그인 방식의 로그 · API 키 방식의 로그 `Error 429` 와 stderr `AGY_ERROR` JSON. 보이면 끊는다
QUOTA_RE = re.compile(r'RESOURCE_EXHAUSTED \(code 429\)|"error_code":\s*429|Error 429\b')
# API 키 방식의 과부하 — 로그의 `Run: attempt N failed (Error 503, …)`. 보이면 끊고 넘어간다
OVERLOAD_RE = re.compile(r'Error 503\b')
# 로그인 방식의 과부하 — 로그 · 결과 `error` · stderr `AGY_ERROR` 의 같은 꼴. 안 끊고 판이 답 없이 끝났을 때만 넘어간다(`verdict`)
UNAVAILABLE_RE = re.compile(r'UNAVAILABLE \(code 503\)|"error_code":\s*503')
# 다시 걸어 넘긴 과부하의 자국 — 답이 다 와도 결과 `error` 에 남는다. 「답이 왔나」는 종료 코드 · `AGY_ERROR` 줄 · 이 자국으로 가른다(`answered`)
RECOVERED_RE = re.compile(r'API error \(attempt \d+\): UNAVAILABLE \(code 503\)')
AGY_ERROR = 'AGY_ERROR'
# 넘어가는 갈래 — 이 둘은 다음 후보로 다시 띄운다. 나머지(실패 · 빈 답 · 시간 초과)는 모델 탓이 아니라 멈춘다.
FAILOVER = ('quota', 'overload')  # 다음 모델로 넘어가는 갈래
API_PREFIX = 'api:'                          # 이 머리를 단 후보는 API 키 방식으로 띄운다
API_SETTINGS = {'modelProvider': 'gemini'}   # agy 가 로그인 없이 API 키로 서는 설정 — agy 체인지로그
# agy 제 한도가 차면 종료 코드 0 · status SUCCESS · 빈 답으로 끝나고, 까닭은 stderr 한 줄에만 남는다.
PRINT_TIMEOUT_RE = re.compile(r'\[agy\] print timeout')
# agy 가 대화를 압축하는 문턱(토큰 수 · `K`/`M` 줄임 · 백분율) — print 모드도 읽는다. 사내 자리에서만 싣는다: 사내 창은 레인 문턱보다
#   커서 낮출 몫이 있고, 사외 판의 창은 이미 그 아래라 창보다 큰 값을 agy 가 어떻게 다루는지에 기대지 않는다
AGY_COMPACT_ENV = 'AGY_CLI_AUTO_COMPACT_OVERRIDE'
KILL_GRACE_SEC = 15         # agy 제 한도(--print-timeout) 뒤에 기다려 주는 여유
LOG_CARRY_CHARS = 200       # 읽기 경계에 걸친 패턴을 놓치지 않게 남기는 꼬리
MAX_PROMPT_CHARS = 30000    # 맡길 프롬프트의 글자 한도(윈도 명령줄에 들어야 한다)
EXIT = {'ok': 0, 'failed': 1, 'quota': 2, 'overload': 2, 'empty': 2, 'timeout': 3, 'usage': 4}
# 갈래 낱말의 뜻 — `--help` 의 종료 코드 표가 `EXIT` 의 이름마다 단다. 갈래 낱말은 끝 줄의 첫 낱말이기도 하다
STATUS_WORDS = {'ok': '답이 다 왔다(과부하를 만났어도 agy 가 다시 걸어 다 냈으면 이것이다)',
                'failed': 'agy 가 실패했다(API 홈을 못 지은 것 · 러너가 멈춘 것 포함)', 'quota': '한도 초과',
                'overload': '과부하로 답 없이 끝났다', 'empty': '빈 답', 'timeout': '시간 초과',
                'usage': '부르는 법이 틀렸다(인자 · 작업 자리 · 프롬프트 파일의 인코딩 · 길이)'}
FOOTER = '[agy-bg]'
# agy 훅 표 — 「이름 → 설정」이라 `entries` 가 없다. 명령에는 설치기가 훅 파일의 절대 경로를 박아(`agy-hooks.py`
# `command`) 홈을 가리키는 자리가 없어 그대로 옮긴다. 안 옮기면 API 키 방식 agy 는 우리 훅(BOM · 셸 실수 문 · 알림) 없이 돈다.
HOOKS_FILE = 'hooks.json'
# 우리 스킬이 사는 자리 — 진짜 홈의 agy 기본 전역 스킬 자리. API 홈의 스킬 목록에 절대 경로로 더한다(사본을 안 든다 —
# 까닭은 references/DESIGN.md 「API 홈의 스킬 자리」)
DEFAULT_SKILLS = ('.gemini', 'config', 'skills')
SKILLS_LIST = 'skills.json'
# 대화가 남는 자리 — `<홈>/.gemini/antigravity-cli/conversations/<id>.db`(agy 1.3.3 · 로그인 · API 홈 둘 다)
CONVERSATIONS = ('.gemini', 'antigravity-cli', 'conversations')
CONVERSATION_FILE = '{id}.db'
RECEIVER = 'agy 가'   # 이어 묻기 값을 못 싣는 까닭에 설 받는 쪽의 이름
# API 홈을 못 지은 판의 까닭 — 모델 탓이 아니라 자리 탓이다
API_HOME_SAY = ('API 홈을 못 지었다 — {kind}: {error}\n그 자리({where})에 못 쓰는 자리에서 돌았다. '
                '맡긴 쪽의 샌드박스 안이면 샌드박스 밖에서 다시 부른다(스킬 본문)')


# 러너 넷이 함께 쓰는 바탕은 곁에 깔린 스킬 agent-envelope 의 `runner_common.py` 가 들고, 싣는 이름은 그 스킬의 `handout.py` 에
# 적힌다.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
import runner_common as common
from runner_common import DEFAULT_TIMEOUT_SEC, Halt, Refused

# 끝 줄의 칸 — (이름, 뜻). 끝 줄을 짓는 `footer_line` 과 `--help` 가 같이 읽고, 차례가 끝 줄의 차례다
FOOTER_FIELDS = (
    common.shared_field('rc', 'agy 의 ', '. `-` 는 agy 를 못 띄운 것(API 홈을 못 지었다)'),
    common.shared_field('elapsed'),
    ('model', '마지막에 띄운 모델. `api:` 로 시작하면 API 키 방식, `agy 기본` 은 모델을 안 골라 띄운 것'),
    ('failover', '한도나 과부하로 다음 모델로 넘어온 자취 `<모델>: <갈래>`(`;` 로 여럿) — 넘어왔을 때만'),
    common.shared_field('tokens', after='. `-` 는 못 받은 것'),
    ('conversation', '이어 묻기 id — 그 홈에 대화가 실제로 남았을 때만, api: 후보로 돌았으면 `함께 --model …` 이 뒤에. 아니면 `-` 와 까닭'),
    common.shared_field('log'),
    ('agylog', 'agy 진단 로그 파일 경로 — 답이 안 온 갈래에서만'),
)


def conversation_path(home, conv):
    """대화 `conv` 의 실제 기록 절대 경로 — 남지 않았으면 None."""
    if not conv:
        return None
    path = os.path.join(home, *CONVERSATIONS, CONVERSATION_FILE.format(id=conv))
    return os.path.abspath(path) if os.path.isfile(path) else None


class LogTail:
    """로그를 읽은 데까지 기억해 새로 붙은 것만 훑는다 — 긴 일의 로그는 수 MB 로 자란다."""

    def __init__(self, path):
        self.path, self.pos, self.carry = path, 0, ''

    def failover_hit(self):
        """새로 붙은 로그에 넘어갈 까닭이 보이면 그 갈래('quota' · 'overload'), 없으면 None."""
        try:
            with open(self.path, encoding='utf-8', errors='replace') as f:
                f.seek(self.pos)
                chunk = f.read()
                self.pos = f.tell()
        except OSError:
            return None
        text = self.carry + chunk
        self.carry = text[-LOG_CARRY_CHARS:]
        return failover_reason(text)


def failover_reason(text):
    """한도가 과부하보다 앞선다 — 둘 다 보이면 한도 쪽이 오래 간다."""
    if QUOTA_RE.search(text):
        return 'quota'
    if OVERLOAD_RE.search(text):
        return 'overload'
    return None


def answered(rc, res, err_text):
    """agy 가 답을 다 냈나 — 종료 0 · stderr 에 `AGY_ERROR` 없음 · 빈 답 아님에, 판이 그대로 끝났거나(`SUCCESS` · `finished_reason`
    없음) 다시 걸어 넘긴 503 의 자국(`RECOVERED_RE`)만 남은 판이다. 잘린 판(`print_timeout` · `interrupted` · 그 밖의 `error`)은 안 센다."""
    if rc != 0 or AGY_ERROR in err_text or not (res.get('response') or '').strip():
        return False
    if res.get('status') == 'SUCCESS' and not res.get('finished_reason'):
        return True
    return (res.get('status') == 'ERROR' and res.get('finished_reason') == 'error'
            and bool(RECOVERED_RE.match(res.get('error') or '')))


def verdict(rc, res, err_text):
    """끊지 않고 끝난 판의 갈래 — (agy 의 종료 코드, 결과 JSON, stderr) 만 보고 가른다. 한도 · API 키 방식 과부하는 이 앞에서 이미
    갈렸다. 답 없이 끝난 판에 로그인 방식 503 이 남았으면 과부하다 — 다음 후보로 넘어간다."""
    if PRINT_TIMEOUT_RE.search(err_text) or res.get('finished_reason') == 'print_timeout':
        return 'timeout'
    if answered(rc, res, err_text):
        return 'ok'
    if UNAVAILABLE_RE.search(f'{res.get("error") or ""}\n{err_text}'):
        return 'overload'
    if rc != 0 or res.get('status') != 'SUCCESS' or res.get('finished_reason'):
        return 'failed'
    return 'empty'


def put(path, text):
    """같으면 안 쓴다 — 띄울 때마다 짓는 파일이라 매번 쓰면 시각만 바뀌고, 쓸 수 없는 자리에서는 그 쓰기에서 진다.
    ⚠ BOM 없는 UTF-8 로 쓴다 — 답 파일(`write`)과 달리 agy 설정 파일이라 JSON 앞의 BOM 이 읽는 쪽을 깨뜨린다."""
    try:
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return
    except (OSError, ValueError):
        pass
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def put_settings(path, wanted):
    """방식 설정을 심는다 — 그 값이 이미 서 있으면 안 쓴다. agy 는 이 파일을 제 꼴로 다시 써 두어(들여쓴
    `{"modelProvider": "gemini"}`) 글자로 견주면 띄울 때마다 다시 쓰게 되고, 쓸 수 없는 자리(맡긴 쪽의 샌드박스)에서는 그
    쓰기가 러너를 죽인다. 그래서 값으로 견준다. 우리 것 아닌 키는 둔다."""
    try:
        with open(path, encoding='utf-8') as f:
            current = json.load(f)
    except (OSError, ValueError):
        current = None
    if isinstance(current, dict) and all(current.get(k) == v for k, v in wanted.items()):
        return
    put(path, json.dumps(dict(current if isinstance(current, dict) else {}, **wanted), ensure_ascii=False, indent=2))


def api_key():
    """API 키 방식에 쓸 키 — agy 와 같은 차례다(둘 다 있으면 agy 가 `GOOGLE_API_KEY` 를 쓴다)."""
    return os.environ.get('GOOGLE_API_KEY') or os.environ.get('GEMINI_API_KEY') or ''


def derive_config(path, src_dir, real_home):
    """진짜 agy 설정 파일 하나를 가짜 홈에 쓸 꼴로 — 홈을 가리키는 자리만 진짜 홈의 절대 경로로 바꾼다.
    훅 표(`HOOKS_FILE`)는 그대로 옮긴다. 경로를 안 가리키는 파일(기계마다 갈리는 값)은 `None` — 옮기지 않는다."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding='utf-8') as f:
            text = f.read()
    except (OSError, ValueError):
        return None
    if os.path.basename(path) == HOOKS_FILE:
        return text
    fwd = real_home.replace('\\', '/')
    if path.endswith('.md'):
        return text.replace('](~/', f']({fwd}/')
    if not path.endswith('.json'):
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    entries = data.get('entries') if isinstance(data, dict) else None
    if not isinstance(entries, list):
        return None
    for e in entries:
        p = e.get('path') if isinstance(e, dict) else None
        if isinstance(p, str) and not os.path.isabs(p):
            p = os.path.join(real_home, p[2:]) if p.startswith('~/') else os.path.join(src_dir, p)
            e['path'] = os.path.normpath(p).replace('\\', '/')
    return json.dumps(data, ensure_ascii=False, indent=2)


def with_default_skills(text, real_home):
    """API 홈의 스킬 목록 글(`text` — 진짜 목록에서 지은 것 · 없으면 None)에 진짜 홈의 기본 스킬 자리를 더한다. 그 자리가
    없으면 목록을 그대로 두고, 이미 들었으면 또 넣지 않는다."""
    skills = os.path.join(real_home, *DEFAULT_SKILLS)
    if not os.path.isdir(skills):
        return text
    data = json.loads(text) if text else {'entries': []}
    want = os.path.normpath(skills).replace('\\', '/')
    paths = [e.get('path') for e in data['entries'] if isinstance(e, dict)]
    if not any(isinstance(p, str) and os.path.normcase(p) == os.path.normcase(want) for p in paths):
        data['entries'].append({'path': want})
    return json.dumps(data, ensure_ascii=False, indent=2)


def api_home_path(real_home):
    base = os.environ.get('LOCALAPPDATA') or os.path.join(real_home, '.cache')
    return os.path.join(base, 'agy-bg', 'api-home')


def api_home(real_home):
    """API 키 방식으로 띄울 홈을 짓는다 — 방식 한 줄과, 진짜 홈의 규범·스킬·룰·훅 설정 · 사용자 에이전트에서 **매번 다시 지은**
    가리킴 파일들. 스킬 목록에는 진짜 홈의 기본 스킬 자리를 더한다(`with_default_skills` — 우리 스킬이 거기 산다).
    사본을 들고 있지 않으므로 진짜 설정을 고치면 다음 실행에 따라오고, **진짜 설정에서 빠진 파일은
    여기서도 걷는다** — 남기면 로그인 방식에는 없는 규범으로 돌고, 걷힌 훅 파일을 부르는 훅은 도구마다 오류를 낸다.
    걷는 것은 이 함수가 지을 꼴(`derive_config` 가 None 이 아닌 것)뿐이다 — agy 가 제 손으로 둔 파일은 둔다.
    ⚠ 링크(정션)를 안 쓴다 — 파이썬 3.12 전의 `shutil.rmtree` 는 정션을 따라 들어가 진짜 홈을 지운다."""
    home = api_home_path(real_home)
    cli = os.path.join(home, '.gemini', 'antigravity-cli')
    os.makedirs(cli, exist_ok=True)
    put_settings(os.path.join(cli, 'settings.json'), API_SETTINGS)
    src = os.path.join(real_home, '.gemini', 'config')
    dst = os.path.join(home, '.gemini', 'config')
    mirror(src, dst, real_home, lambda derived: with_default_skills(derived.get(SKILLS_LIST), real_home))
    # 사용자 에이전트(`<홈>/.gemini/config/agents/*.md`) — agy 는 제 홈의 그 폴더만 읽는다. 안 옮기면 API 키 방식 agy 는 이름 댄
    # 에이전트(리뷰 에이전트 `change-review` 따위)를 못 찾는다
    mirror(os.path.join(real_home, *common.AGY_AGENTS), os.path.join(home, *common.AGY_AGENTS), real_home)
    return home


def mirror(src, dst, real_home, extra_list=None):
    """`src` 폴더 바로 밑의 설정 파일을 `derive_config` 로 지어 `dst` 에 둔다 — 같은 것은 안 쓰고, `src` 에서 빠진 것은 `dst` 에서도
    걷는다(이 함수가 지을 꼴만 · agy 가 제 손으로 둔 파일은 둔다). `extra_list` 는 지은 것들을 받아 스킬 목록 글(없으면 None)을 낸다."""
    derived = {}
    if os.path.isdir(src):
        for name in os.listdir(src):
            text = derive_config(os.path.join(src, name), src, real_home)
            if text is not None:
                derived[name] = text
    listed = extra_list(derived) if extra_list else None
    if listed is not None:
        derived[SKILLS_LIST] = listed
    if derived:
        os.makedirs(dst, exist_ok=True)
    for name, text in derived.items():
        put(os.path.join(dst, name), text)
    if os.path.isdir(dst):
        for name in os.listdir(dst):
            path = os.path.join(dst, name)
            if name not in derived and derive_config(path, dst, real_home) is not None:
                os.remove(path)


def candidates(model, has_key):
    """띄울 모델을 차례대로 — `--model` 이 있으면 그것이 차례의 머리이고, 없으면 맡기기 모델 · 기본 모델이 머리다.
    그 뒤에 넘길 모델들이 선다. `--model` 은 어디서 시작할지만 정하고 넘김은 끄지 않는다 — 가벼운 일은
    부르는 쪽이 `--model` 로 기본 모델을 줘서 맡기기 모델을 건너뛰되(스킬이 든다), 한도에 걸리면 똑같이 넘어간다.
    맡기기 모델(`AGY_MODEL_DELEGATE`)이 앞에 서는 까닭은 긴 일을 뒤에서 맡기는 것도 맡기기라서다.
    키가 없으면 `api:` 후보는 없는 것으로 친다. 아무것도 없으면 `[None]` — `--model` 없이 띄워
    agy 가 고르게 한다."""
    out = []
    first = [model] if model else os.environ.get('AGY_MODEL_DELEGATE', '').split(';') + [os.environ.get('AGY_DEFAULT_MODEL', '')]
    for m in first + os.environ.get('AGY_FALLBACK_MODELS', '').split(';'):
        m = m.strip()
        if not m or m in out or (m.startswith(API_PREFIX) and not has_key):
            continue
        out.append(m)
    return out or [None]


def same_home(models):
    """이어 물을 때의 후보 — 첫 후보와 같은 홈(로그인 · API 키 방식)으로 뜨는 것만. 대화는 그것이 돈 홈에만 있어, 다른 방식으로 넘기면
    앞 맥락이 없다."""
    by_key = [bool(m and m.startswith(API_PREFIX)) for m in models]
    return [m for m, key in zip(models, by_key) if key == by_key[0]]


def launch(model):
    """후보 하나를 띄울 꼴 — (agy 에 줄 모델 이름, 환경, agy 가 볼 홈). 환경은 이 러너의 것에 레인의 표지(`common.LANE_ENV`)와,
    사내 자리면 레인의 압축 문턱(`AGY_COMPACT_ENV` — 이미 선 값은 사람이 고른 것이라 둔다)을 싣는다 — 받는 agy 의 우리 훅(셸 실수 문 · 리뷰 지적 알림 — `agy-hooks.py`)이 그 값으로 레인을 안다. `api:` 후보는 API 홈을
    지어 그 홈을 보게 한다. 못 지으면 OSError 가 그대로 오른다 — 부른 쪽이 그 후보의 실패로 적는다."""
    real_home = os.path.expanduser('~')
    env = dict(os.environ, **{common.LANE_ENV: '1'})
    if os.environ.get(common.SITE_ENV, '').strip() == common.SITE_INSIDE:
        env.setdefault(AGY_COMPACT_ENV, str(common.LANE_COMPACT_TOKENS))
    if model and model.startswith(API_PREFIX):
        home = api_home(real_home)
        env.update(USERPROFILE=home, HOME=real_home, GEMINI_API_KEY=api_key())
        return model[len(API_PREFIX):], env, home
    return model, env, real_home


def agy_argv(a, prompt, model, log):
    """agy 를 띄울 명령 — 프롬프트는 명령줄에 싣는다. `model` 은 agy 에 줄 이름(없으면 agy 가 고른다)이다."""
    cmd = [AGY, '-p', prompt, '--output-format', 'json', '--dangerously-skip-permissions',
           '--print-timeout', f'{a.timeout}s', '--log-file', log]
    if model:
        cmd += ['--model', model]
    if a.conversation:
        cmd += ['--conversation', a.conversation]
    return cmd


def read_result(raw_path):
    """agy 의 날 표준 출력 → (결과 JSON · 못 풀면 빈 사전, 날 글)."""
    with open(raw_path, encoding='utf-8', errors='replace') as f:
        raw_text = f.read()
    try:
        return json.loads(raw_text), raw_text
    except ValueError:
        return {}, raw_text


def run_once(a, prompt, model, log, raw_path, err_path, env=None):
    """agy 를 한 번 띄워 끝까지 지켜본다(`model` 은 agy 에 줄 이름 · `env` 는 `launch` 의 것) → (갈래, 종료 코드, 답 JSON, 날 stdout,
    stderr). 도는 동안 로그의 새 꼬리에 넘어갈 까닭이 보이면 바로 끊는다 — agy 제 한도(`--print-timeout`) 뒤로 `KILL_GRACE_SEC` 를
    기다려 준다. 띄우지도 못했으면 갈래가 'spawn' 이고 stderr 자리에 까닭이 든다."""
    common.remove(log)   # 앞 시도의 로그를 걷는다 — 남아 있으면 그 429 · 503 줄을 이번 시도의 것으로 읽는다
    tail = LogTail(log)
    waited, rc, err_text = common.watch(agy_argv(a, prompt, model, log), a.cwd, env, raw_path, err_path,
                                        a.timeout + KILL_GRACE_SEC, tick=tail.failover_hit)
    if waited == 'spawn':
        return 'spawn', None, {}, '', err_text
    res, raw_text = read_result(raw_path)
    status = waited or tail.failover_hit() or failover_reason(err_text) or verdict(rc, res, err_text)
    return status, rc, res, raw_text, err_text


def candidate_loop(a, models, log, raw_path, err_path):
    """후보를 차례로 띄운다 — 한도 · 과부하면 다음 후보로 넘어가며 자취를 남기고, 그 밖의 갈래나 마지막 후보면 멈춘다 →
    (갈래, 종료 코드, 답 JSON, 날 stdout, stderr, 마지막 후보, 띄운 홈, 넘어온 자취). API 홈을 못 지으면 모델 탓이 아니라 넘기지
    않고 까닭을 단 실패로 멈춘다(실패는 멈춘다는 차례 규칙 그대로). agy 를 못 띄우면 Halt(failed)."""
    tried = []
    for i, model in enumerate(models):
        try:
            agy_model, env, home = launch(model)
        except OSError as e:
            err_text = API_HOME_SAY.format(kind=type(e).__name__, error=e, where=api_home_path(os.path.expanduser('~')))
            return 'failed', None, {}, '', err_text, model, None, tried
        status, rc, res, raw_text, err_text = run_once(a, a.prompt, agy_model, log, raw_path, err_path, env)
        if status == 'spawn':
            raise Halt('failed', f'agy 를 못 띄웠다 — {err_text}')
        if status not in FAILOVER or i == len(models) - 1:
            return status, rc, res, raw_text, err_text, model, home, tried
        tried.append((model, status))


def build_parser():
    ap = common.base_parser('agy(Antigravity CLI · 제미나이)에게 일을 맡기고, 답과 끝 줄을 --out 파일로 받는다.',
                            'agy 를 띄울 작업 자리 — 없는 폴더면 안 띄운다')
    ap.add_argument('--model', metavar='NAME', help='이 모델부터 쓴다(한도에 걸리면 AGY_FALLBACK_MODELS 로 넘어간다). 안 주면 자리 값(AGY_*)의 차례')
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT_SEC, metavar='SEC',
                    help=f'agy 한 번의 시간 한도(초). 기본 {DEFAULT_TIMEOUT_SEC}')
    ap.add_argument('--conversation', metavar='ID', help='이어 묻기 — 끝 줄 conversation= 의 값을 그대로')
    return ap


def help_epilog():
    """`--help` 의 아래쪽 — 모드 · 끝 줄 · 이어 묻기 · 프롬프트 파일 · 종료 코드. 끝 줄 칸은 `FOOTER_FIELDS` 에서, 종료 코드는
    `EXIT` 에서 짓는다."""
    return '\n'.join([
        '모드: 없다 — agy 는 권한을 묻지 않고 돌고 작업 자리 밖에도 쓴다. 작업 자리(--cwd)는 울타리가 아니라 출발점이다.',
        '  조사만 시키면 --cwd 는 스크래치패드로 주고, 저장소를 줬으면 끝난 뒤 `git status --porcelain` 으로 남긴 것을 본다.',
        '',
        *common.footer_help(FOOTER, FOOTER_FIELDS),
        '',
        '이어 묻기: 끝 줄 `conversation=<id>` 의 값을 그대로 --conversation 으로 주고, 칸 뒤의 `함께 --model …` 도 다시 준다(api: 후보로',
        '  돈 대화를 같은 방식으로 잇는다). `conversation=-` 는 대화가 안 남았다는 뜻이다 — 새로 맡긴다.',
        '  한도 · 과부하에서는 그 대화가 있는 방식(로그인 · API 키)의 후보로만 넘어가고, 더 없으면 그 갈래로 멈춘다.',
        '',
        *common.prompt_help('agy 의 명령줄에 싣는다', more=[
            f'  프롬프트는 명령줄로 가므로 {MAX_PROMPT_CHARS}자를 넘으면 `usage` 다 — 큰 자료는 경로를 주고 agy 가 읽게 한다.']),
        '',
        *common.exit_table(EXIT, STATUS_WORDS),
        '  한도 초과 · 과부하는 넘어갈 모델까지 다 막혔을 때다.',
    ]) + '\n'


def check_args(a):
    """이 러너의 인자 꼴 — 프롬프트 길이(명령줄 한도)와 `api:` 후보의 키. 틀리면 Refused."""
    if len(a.prompt) > MAX_PROMPT_CHARS:
        raise Refused(f'프롬프트가 {len(a.prompt)}자다 — {MAX_PROMPT_CHARS}자를 넘으면 명령줄에 안 든다. 큰 자료는 파일 경로를 주고 '
                      'agy 가 읽게 한다')
    if a.model and a.model.startswith(API_PREFIX) and not api_key():
        raise Refused('api: 후보는 키가 있어야 띄운다 — GOOGLE_API_KEY 나 GEMINI_API_KEY 가 없다')


def footer_cells(status, rc, elapsed, res, model, home, tried, log):
    """끝 줄 칸의 글 — 한 판의 갈래 · 결과 JSON · 마지막 후보 · 띄운 홈(대화 기록이 남았나는 `conversation_path`) · 넘어온 자취에서 짓는다."""
    conv = res.get('conversation_id')
    conv_log = conversation_path(home, conv)
    cells = {**common.shared_cells(rc, elapsed, common.tokens_text(res.get('usage')), log=conv_log),
             'model': f'model={model or "agy 기본"}',
             'conversation': common.resume_cell('conversation', conv, conv_log, conv and os.path.join(home, *CONVERSATIONS), RECEIVER,
                                                ['--model', model] if model and model.startswith(API_PREFIX) else ())}
    if tried:
        cells['failover'] = f'failover={common.trail(tried)}'
    if status != 'ok':
        cells['agylog'] = f'agylog={log}'
    return cells


def run(a):
    check_args(a)
    # 프롬프트는 명령줄로 간다 — UTF-8 로 옮기는 일은 파이썬이 한다. 받는 agy 는 작업 자리 밖 경로도 스스로 열어 붙인 파일은 안 싣는다.
    # 로그는 `--cwd` 에서 도는 agy 가 쓴다 — 러너가 훑을 자리와 같게 절대 경로로 준다
    log, raw_path, err_path = os.path.abspath(a.out + '.agy.log'), a.out + '.raw.json', a.out + common.ERR_EXT
    started = time.monotonic()
    models = candidates(a.model, bool(api_key()))
    status, rc, res, raw_text, err_text, model, home, tried = candidate_loop(
        a, same_home(models) if a.conversation else models, log, raw_path, err_path)
    elapsed = int(time.monotonic() - started)
    answer = res.get('response') or ''
    footer = common.footer_line(FOOTER, FOOTER_FIELDS, status, footer_cells(status, rc, elapsed, res, model, home, tried, log))
    if status == 'ok':
        common.remove(raw_path, err_path, log)
    # 실패 때는 다른 러너와 달리 agy 가 낸 것(답이 없으면 날 출력)과 stderr 를 통째로 둔다 — 까닭이 거기 있다. 로그도 남긴다
    common.write_answer(a.out, status, answer, footer, failure=f'{answer or raw_text}\n{err_text}')
    return EXIT[status]


def main():
    return common.main(build_parser, help_epilog, run, FOOTER, EXIT)


if __name__ == '__main__':
    sys.exit(main())
