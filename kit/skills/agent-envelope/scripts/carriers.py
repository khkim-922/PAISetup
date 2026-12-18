"""맡길 곳 조회 — 이 자리에서 어느 도구가 어느 무게를 지나를 맡기기 모델 표에서 찍는다.

    python carriers.py [--site inside|outside] [--table <models.conf>]

읽는 것 — 이 스킬 폴더의 `models.conf` 와 사용자 환경변수 `PAISETUP_SITE`(설치기가 심는다. `--site` 가 이긴다), 그리고 로컬 추론
  서버의 모델 목록(떠 있나 · 무엇을 띄웠나).
내는 것 — 도구마다 한 줄: deep 모델 · errand 모델 · 그 도구의 러너 스킬이 깔린 자리, 러너를 여는 법(`RUNNER_RULE`), 그리고 도구마다
  셸과 울타리 · 그 도구가 먼저 받는 일(고르기에 드는 차이 — FENCE)과 리뷰를 부르는 법(이 PC · 이 자리에서 되는 것만 —
  `review_lines`). 도구의 명령(`CLIS`)을 이 PC 에서 못 띄우면(`present` — copilot 은 대답까지 해야 한다) 그 러너 칸에 그렇다고 단다. 표 밑에 copilot 한 줄이 더 선다 — 표의 모델이
  아니라 제 내장 에이전트 종류(`COPILOT_AGENTS`)로 무게를 진다. 칸이 `-` 면 그 도구는
  이 자리에서 그 무게를 못 진다(표에 줄이 없다). 「도구 기본」은 표가 `-` 로 두어 도구 제 설정의 모델로 뜨는 칸이다.
  자리를 모르면 두 자리에 다 있는 칸만 남기고 그렇다고 말한다 — 모를 때 넓게 남기면 그 자리에서 무게를 못 지는 칸을 고르게 된다.
  맨 뒤에는 자리와 무관한 둘 — 이 PC 한 줄(논리 코어 수 · 남은 메모리 — `machine_line`)과 이 저장소가 upstream 보다 앞선 커밋
  수(앞선 것이 있을 때만 — `ahead_line`).
종료 — 0 찍었다 · 2 표를 못 읽었다(꼴에 안 맞는 줄은 번호와 까닭을 댄다) · 4 부르는 법이 틀렸다.

표의 꼴 검사는 설치기(`Read-ModelTable`)와 같은 규칙이다 — 한 줄이라도 틀리면 표 전체를 버린다. 틀린 줄만 빼고 읽으면
남은 줄이 다른 무게의 모델을 그 자리에 대어, 설치기는 안 심은 값을 여기서는 있는 것처럼 보인다.
"""
import argparse
import functools
import os
import shutil
import subprocess
import sys
from pathlib import Path

# 곁의 바탕은 제 폴더에서 싣는다 — 해석기를 `-I` 로 띄우면 스크립트의 폴더가 찾는 길에 저절로 안 든다
sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner_common as common   # noqa: E402 — 표준 출력의 인코딩 · agy 에이전트 자리

SITES = ('inside', 'outside')
TOOLS = ('claude', 'agy', 'codex', 'local')
WEIGHTS = ('deep', 'errand', 'fallback')
NONE = '-'
# 셸 · 제 격리 워크트리가 드는 레인을 `claude -p` 로 띄우는 러너 — 어느 도구가 맡기든 받는 쪽은 Claude 다
CLAUDE_LANE = 'claude-lane'
# 도구마다 그 도구에게 맡기는 러너 스킬 — Claude 는 같은 앱 안에서는 서브에이전트(Agent 도구)라 러너가 없다. 로컬 추론 서버의 레인은
#   셸 레인 러너를 그 서버로 돌린다(`--billing local`) — 셸 · 트리 · 끝 줄이 같고 요청이 가는 곳만 다르다
RUNNER = {'claude': 'claude-background', 'agy': 'agy-background', 'codex': 'codex-copilot-background', 'local': CLAUDE_LANE}
# 도구마다 띄울 명령 — PATH 에 하나도 없으면 그 도구의 러너는 이 PC 에서 못 띄운다. Codex 러너는 Codex 가 없으면 Copilot 으로 띄운다
CLIS = {'claude': ('claude',), 'codex': ('codex', 'copilot'), 'agy': ('agy',), 'copilot': ('copilot',)}
# Copilot 은 표의 모델이 아니라 제 내장 에이전트로 무게를 진다 — `task` 도구의 `agent_type` 이 고르고, 그 에이전트의 모델은 Copilot 이 정한다.
#   부를 때 모델을 주는 인자는 공식 문서에 이름이 없어 안 쓴다
COPILOT = 'copilot'
# 찾기만으로 「있다」가 안 서는 명령 — VS Code 가 PATH 에 싣는 copilot 은 진짜 Copilot CLI 를 찾아 넘기는 발판이라, 진짜가 없으면 띄워도
#   「못 찾았다」로 끝난다. 이 명령은 `--version` 에 종료 0 으로 대답해야 있다고 본다
ANSWER_NEEDED = (COPILOT,)
ANSWER_TIMEOUT_S = 30   # 그 대답을 기다리는 시한 — npm 판은 node 를 띄워 첫 판이 느리다
COPILOT_AGENTS = {'deep': 'general-purpose', 'errand': 'explore(읽기) · task(명령으로 재기)'}
# 고르기에 드는 차이 둘 — 셸(제 주장을 재 볼 손)과 울타리(상태 변화를 막는 것). 띄우는 법 · 플래그 · 한도는 러너 스킬이 든다
FENCE = {'claude': '같은 앱의 서브에이전트: 셸 ○ · 격리 워크트리 · 세션의 한도를 같이 쓴다 · 세션의 도구와 승인을 물려받는 것은 같은 앱의 서브에이전트뿐이라(Copilot 이면 copilot 줄) '
                   '이 PC 의 실물(앱 · 홈 · 설정 · 세션 도구)을 만지는 일과 맡기는 앱이 부르는 모델로 할 일은 여기로 준다. '
                   '러너(claude-background): 셸 × · 허락 + 작업 자리. '
                   f'-p 레인({CLAUDE_LANE}): 셸 ○ · 제 격리 워크트리 · 자동 모드 · push 막음 · 결제는 구독이나 API 키 — 셸 · 커밋이 드는 '
                   '레인을 서브에이전트가 못 질 때(맡기는 쪽이 Codex · agy · Copilot), 결제를 API 크레딧으로 돌리거나 맡기는 세션의 한도를 비워 둘 때',
         'agy': '셸 ○ · 묻지 않고 작업 자리 밖에도 쓴다 — 막는 울타리가 없다(작업 자리는 출발점) · 검색이 모델에 붙어 있어 웹이 드는 '
                '조사는 여기가 먼저 받는다',
          'codex': '셸 ○ · 사용자 권한(고치기 레인은 부모가 만든 격리 작업 자리와 봉투의 소유권이 울타리). Copilot 이 받으면 고치기 레인은 셸 ○ · '
                  'push 막음 · 같은 울타리, 읽기 · 리뷰 레인은 셸 ×',
         'local': f'{CLAUDE_LANE} 과 같은 울타리(셸 ○ · 제 격리 워크트리 · 자동 모드 · push 막음) · 한도도 비용도 없다 — 묻지 않고 준다',
         COPILOT: '같은 앱의 서브에이전트(`task` 도구 · `agent_type`): 셸 ○ · 부모 세션의 권한을 그대로 받고 못 넓힌다 · 격리 워크트리가 없어 '
                  '파일을 고치는 레인은 한 번에 하나다(병렬은 찾기 · 재기 · 리뷰만) · 고치는 레인은 무게와 상관없이 general-purpose 다(explore 는 '
                  '못 고친다) · 모델은 에이전트 종류가 정한다(explore · task 는 가벼운 판, general-purpose · code-review 는 무거운 판) · '
                  'explore · task · code-review 는 저장소 지시 글을 안 받으니 봉투가 다 든다'}
# Codex 의 웹 — 자리 값이 웹을 끈 자리에서만 울타리 줄에 덧붙인다(그 자리의 Codex 에 웹이 드는 조사를 안 주게)
CODEX_WEB_OFF_TEXT = f' · 웹 ×({common.CODEX_WEB_SEARCH_ENV}={common.CODEX_WEB_OFF}) — 웹이 드는 조사는 다른 줄로'
# 러너를 여는 법 — 받는 쪽이 러너로 정해진 맡기기만 지나는 글이라, 모든 맡기기가 읽는 스킬 본문이 아니라 러너 칸 곁에 찍는다
RUNNER_RULE = ('맡길 곳이 다른 도구나 -p 레인이면 사람에게 묻거나 봉투를 쓰기 전에 위 러너 칸의 「열 글」부터 읽고 그대로 띄우고 거둔다 — '
               '띄우는 꼴과 사람만 하는 일이 거기 있다. 러너는 스킬 목록에 안 떠 스킬 도구로 부르지 않고 그 파일을 읽는다(Claude Code 는 러너 '
               '호출을 거절하며 다른 길로 대신하지 말라고 답해, 그 답을 따르면 맡기기가 멈춘다). 맡기는 도구 제 러너는 제 홈에 없다 — 저에게는 '
               '러너가 아니라 같은 앱의 서브에이전트(Claude 의 Agent · Copilot 의 task)로 맡긴다')
# 이 PC 가 한 번에 받는 레인 — 코어 수를 찍는 줄에 붙여, 그 수를 읽는 자리에서 그 수로 무엇을 가르나를 함께 본다
MACHINE_RULE = ('검사를 돌리는 레인은 코어 수 안에서만 동시에 두고 넘치는 것은 물결로 나눠 앞 물결을 거둔 뒤 띄운다(포화는 거짓 빨강으로 '
                '돌아온다). 레인의 커밋 게이트도 그 검사라, 게이트가 분 단위인 저장소에서는 커밋이 겹치지 않게 물결을 나눈다')
# 리뷰 — 도구마다 제 리뷰 기능을 부르는 법. 리뷰는 봉투가 아니라 이것으로 맡긴다. 띄우는 깃발 · 대상의 꼴은 러너 스킬이 든다
REVIEW_CLAUDE = '같은 앱이면 `/code-review`(레인이 제 트리를 리뷰하면 대상은 작업 트리 경로로 준다 · 부르는 쪽의 모델로 돈다) · 러너는 `--review [대상]`'
REVIEW_CODEX = {'inside': 'Codex 레인이 `--review` 로 제 변경을 직접 리뷰한다',
                'outside': 'Codex 레인이 `--review` 로 제 변경을 리뷰하고 한도면 Copilot 의 내장 리뷰 에이전트가 받는다',
                None: 'Codex 레인이 `--review` 로 제 변경을 리뷰한다(사외는 한도면 Copilot 의 내장 리뷰 에이전트가 받는다)'}
REVIEW_COPILOT_SESSION = 'copilot: 세션 안에서는 `/review` · 레인의 리뷰는 `task` 도구의 agent_type `code-review`'
# agy 는 내장 리뷰가 없어 우리가 놓은 사용자 에이전트로 리뷰한다 — 그 파일이 이 PC 의 agy 홈에 놓였을 때만 된다
AGY_REVIEW_AGENT = 'change-review'
# 러너 스킬이 깔리는 자리 — 설치기의 갈 곳 표(tool-homes.conf)가 맡기기 러너를 놓는 스킬 홈과, 이 스킬 곁(저장소의 스킬 폴더)
HOMES = (('Claude 홈', ('.claude', 'skills')), ('Codex 홈', ('.agents', 'skills')), ('agy 홈', ('.gemini', 'config', 'skills')),
         ('Copilot 홈', ('.copilot', 'skills')))


class BadTable(Exception):
    pass


def read_table(path):
    """표 → {(자리, 도구, 무게): 모델}. 꼴이 틀리면 BadTable(줄 번호와 까닭)."""
    try:
        lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    except OSError as e:
        raise BadTable(f'표를 못 읽었다 — {e}') from e
    cell, rows = {}, {s: 0 for s in SITES}
    for n, raw in enumerate(lines, 1):
        t = raw.strip()
        if not t or t.startswith('#'):
            continue
        parts = t.split(None, 3)
        if len(parts) != 4:
            raise BadTable(f'{n} 줄 — 칸이 넷이 아니다')
        site, tool, weight, model = parts[0], parts[1], parts[2], parts[3].strip()
        if site not in SITES:
            raise BadTable(f'{n} 줄 — 모르는 자리 {site}')
        if tool not in TOOLS:
            raise BadTable(f'{n} 줄 — 모르는 도구 {tool}')
        if weight not in WEIGHTS:
            raise BadTable(f'{n} 줄 — 모르는 무게 {weight}')
        if ';' in model:
            raise BadTable(f'{n} 줄 — 모델 이름에 ; 가 든다')
        rows[site] += 1
        if weight == 'fallback':
            if tool != 'agy':
                raise BadTable(f'{n} 줄 — 넘길 차례는 agy 만 든다')
            if model == NONE:
                raise BadTable(f'{n} 줄 — 넘길 차례에 - 가 든다')
            continue   # 넘김은 러너가 스스로 따른다 — 고르는 자리에는 안 보인다
        key = (site, tool, weight)
        if key in cell:
            raise BadTable(f'{n} 줄 — {site} {tool} {weight} 가 두 줄이다')
        cell[key] = model
    for s in SITES:
        if not rows[s]:
            raise BadTable(f'자리 {s} 의 줄이 없다')
    return cell


def runner_homes(name, here):
    """러너 스킬 `name` 이 보이는 자리들 — 이 스킬 곁에 있으면 열 글(그 SKILL.md)의 절대 경로 하나, 없으면 도구 홈의 이름들, 어디에도
    없으면 빈 목록. 부모는 고른 러너의 글을 이 경로로 연다."""
    beside = here.parent / name / 'SKILL.md'
    if beside.is_file():
        return [f'열 글 {beside}']
    found = []
    home = Path(os.path.expanduser('~'))
    for label, parts in HOMES:
        if (home.joinpath(*parts) / name / 'SKILL.md').is_file():
            found.append(label)
    return found


def fence_text(tool):
    """도구 `tool` 의 셸 · 울타리 칸 — `FENCE` 의 것에, Codex 면 자리 값이 웹을 껐을 때 `CODEX_WEB_OFF_TEXT` 를 덧붙인다."""
    off = tool == 'codex' and os.environ.get(common.CODEX_WEB_SEARCH_ENV, '').strip() == common.CODEX_WEB_OFF
    return FENCE[tool] + (CODEX_WEB_OFF_TEXT if off else '')


def shown(model):
    if model is None:
        return NONE
    return '도구 기본' if model == NONE else model


def has_review_agent(home=None):
    """이 PC 의 agy 홈(`home` — 없으면 사용자 홈)에 우리가 놓은 리뷰 에이전트가 있나."""
    return (Path(home or os.path.expanduser('~')).joinpath(*common.AGY_AGENTS) / f'{AGY_REVIEW_AGENT}.md').is_file()


def review_lines(site, has_agent):
    """도구마다 리뷰를 부르는 법 — 이 PC(`has_agent` — agy 홈에 리뷰 에이전트가 있나)와 이 자리(`site` — 모르면 None)에서 되는 것만.
    리뷰 기능이 없는 도구는 그렇다고 적는다 — 그 도구의 리뷰만 봉투로 맡긴다."""
    agy = (f'리뷰 에이전트 `{AGY_REVIEW_AGENT}` 를 이름으로 부르게 한다' if has_agent
           else f'리뷰 기능 없음(리뷰 에이전트 `{AGY_REVIEW_AGENT}` 가 이 PC 의 agy 홈에 없다) — 리뷰는 봉투로 맡긴다')
    return [f'claude: {REVIEW_CLAUDE}', f'agy: {agy}',
            f'codex: {RUNNER["codex"]} `--review [대상]` — {REVIEW_CODEX[site]}', REVIEW_COPILOT_SESSION,
            'local: 레인 안에서 리뷰하지 않는다 — 한 창에 짓기와 리뷰가 다 안 든다. 부모 몫이다']


def pick_site(given):
    """자리 → (자리 또는 None, 모르는 값 또는 None). `--site` 가 이기고, 없으면 `PAISETUP_SITE`. 모르는 값이면 자리를 모르는 것으로 본다."""
    site = given or os.environ.get('PAISETUP_SITE', '').strip() or None
    return (None, site) if site and site not in SITES else (site, None)


def model_of(cell, site, tool, weight):
    """그 칸의 모델 — 자리를 알면 그 자리의 것, 모르면 두 자리가 같을 때만 그것(다르면 그렇다는 말 · 한쪽이라도 없으면 None)."""
    if site:
        return cell.get((site, tool, weight))
    a_, b_ = cell.get(('inside', tool, weight)), cell.get(('outside', tool, weight))
    if a_ is None or b_ is None:
        return None
    return a_ if a_ == b_ else '(자리마다 다르다)'


def runner_places(tool, here):
    """그 도구에게 맡기는 러너들이 깔린 자리 — {러너 스킬 이름: 자리 이름들}. Claude 는 셸 레인 러너가 하나 더 선다."""
    names = (RUNNER[tool], CLAUDE_LANE) if tool == 'claude' else (RUNNER[tool],)
    return {name: runner_homes(name, here) for name in names}


# 로컬에 맡기는 일 — 서버 하나가 레인 하나를 차례로 받아, 뒤의 일이 그 결과를 기다리면 그만큼 멈춘다. 한 봉투의 크기는 러너가 든다
# 받아들이기가 기계로 끝나야 하는 까닭 — 생각을 끈 판은 봉투의 글자는 해내도 고침이 닿는 자리를 안 찾아, 짓지 않은 눈을 붙이면 그
# 값이 로컬로 아낀 값을 넘는다. 이 칸은 로컬 서버가 있는 PC 에서만 찍혀 로컬을 안 쓰는 맡기기에는 안 실린다.
LOCAL_ERRAND = (' · 남은 일이 그 결과를 기다리지 않고 다 됐나를 검사 · 개수로 재는 심부름을 하나씩 준다 — 고침이 닿는 자리를'
                ' 찾아야 하는 일(짜임 바꾸기 따위)은 판이 맞아도 다음 줄로 간다')


def local_text(served):
    """로컬 서버 칸의 말 — 떠 있나(모델 · 문맥 · 판)와 집에 둔 서버 판마다 고르는 깃발과 쓰는 때. 판을 고르는 것은 부모다 — 일의 갈래를
    판의 쓰는 때에 대어 `--server` 를 준다(안 주면 기본 판)."""
    profiles = common.local_profiles()
    holders = common.local_holders(common.LOCAL_HOME)
    if holders:
        taken = f' · 지금 {common.holders_phrase(holders)}가 쓰는 중이다 — 한 번에 하나라 이 심부름은 다음 줄로 넘기거나 끝난 뒤 준다'
    elif served and common.local_busy():
        taken = ' · 지금 표지 없이 쓰이는 중이다(러너 밖의 앱이나 스크립트) — 한 번에 하나라 이 심부름은 다음 줄로 넘기거나 끝난 뒤 준다'
    else:
        taken = ' · 지금 비어 있다' if served else ''
    if not profiles and not served:
        return f'서버가 안 떴고 띄울 설정({os.path.join(common.LOCAL_HOME, common.LOCAL_SETTINGS)})도 없다 — 이 PC 에서 못 띄운다' + taken
    running = common.running_profile() if served else None
    state = (f'서버 {common.LOCAL_URL} 에 {served.name} 가 떠 있다(문맥 {served.window or "?"} 토큰 · 판 '
             f'{"기본" if running == "" else running or "?"})' if served else '서버가 안 떴다 — 맡기면 러너가 고른 판으로 띄운다') + taken
    picks = [f'{"(기본)" if not p.name else "--server " + p.name}: {p.use or "쓰는 때가 안 적혔다"}'
             f'{" · 노력 " + p.effort if p.effort else ""}' for p in profiles]
    return (state + LOCAL_ERRAND + (' · 판 — ' + ' / '.join(picks) if picks else '')
            + (' · 맡길 일에 맞는 쓰는 때의 판이 없으면 로컬에 안 준다' if picks else ''))


@functools.cache
def present(name):
    """그 명령을 이 PC 에서 띄울 수 있나 — PATH 에 있고, `ANSWER_NEEDED` 의 것이면 `--version` 에 종료 0 으로 대답까지 한다."""
    found = shutil.which(name)
    if not found or name not in ANSWER_NEEDED:
        return bool(found)
    try:
        return subprocess.run([found, '--version'], stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=ANSWER_TIMEOUT_S).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def absent_text(tool):
    """그 도구의 명령(`CLIS`)을 하나도 못 띄우면(`present`) 그렇다는 말 — 러너가 깔려 있어도 띄울 것이 없다. 첫 명령만 없고 뒤의 것으로 띄우면
    그렇다는 말(Codex 러너가 Copilot 으로만 뜬다 — Copilot 세션이 부르면 러너가 저를 되부르는 길이라 스스로 자른다), 다 있으면 빈 말."""
    names = CLIS.get(tool, ())
    found = [n for n in names if present(n)]
    if not names or names[0] in found:
        return ''
    if found:
        return f' · 이 PC 에 {names[0]} 명령이 없다 — {found[0]} 로만 띄운다(Copilot 세션이면 copilot 줄로)'
    return f' · 이 PC 에 {" · ".join(names)} 명령이 없다 — 러너로는 못 띄운다'


def runner_text(tool, places, served):
    """러너 칸의 말 — `runner_places` 의 것을 사람이 읽는 한 칸으로. `served` 는 로컬 추론 서버가 띄운 모델(`LocalServed` · 안 떴으면 None)."""
    def where(name, missing):
        return f'({" · ".join(places[name])})' if places[name] else missing
    if tool == 'local':
        return f'{CLAUDE_LANE} --billing local{where(CLAUDE_LANE, "(없음)")} · {local_text(served)}'
    if tool == 'claude':
        return (f'같은 앱이면 서브에이전트(Agent) · 밖에서는 {RUNNER[tool]}{where(RUNNER[tool], "(없음)")}'
                f' · 셸 레인 {CLAUDE_LANE}{where(CLAUDE_LANE, "(없음)")}{absent_text(tool)}')
    return RUNNER[tool] + where(RUNNER[tool], '(없음 — 이 자리에서 못 띄운다)') + absent_text(tool)


def copilot_row():
    """Copilot 줄 — 표가 아니라 제 내장 에이전트(`COPILOT_AGENTS`)로 무게를 지고, 같은 앱이면 `task` 도구로 맡긴다. 밖의 앱에서는 Codex 러너가
    Codex 다음으로 Copilot 을 띄운다."""
    return (f'{COPILOT:<8}{COPILOT_AGENTS["deep"]:<34}{COPILOT_AGENTS["errand"]:<34}같은 앱이면 `task` 도구(agent_type 이 위 칸) · '
            f'밖에서는 {RUNNER["codex"]} 가 Codex 다음으로 받는다{absent_text(COPILOT)}')


def tool_rows(cell, site, here):
    """도구마다 셈한 칸 — [(도구, deep 모델, errand 모델, 러너 자리)]. 모델은 `model_of`, 러너 자리는 `runner_places` 의 것이다."""
    return [(tool, model_of(cell, site, tool, 'deep'), model_of(cell, site, tool, 'errand'), runner_places(tool, here)) for tool in TOOLS]


def free_memory():
    """남은 메모리 바이트 — 윈도는 GlobalMemoryStatusEx 의 사용 가능한 물리 메모리, 그 밖에는 /proc/meminfo 의 MemAvailable.
    못 읽으면 None."""
    try:
        if sys.platform == 'win32':
            import ctypes

            class MemoryStatusEx(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                            ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                            ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                            ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                            ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]

            status = MemoryStatusEx()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.ullAvailPhys
            return None
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) * 1024
        return None
    except Exception:
        return None


def machine_line():
    """이 PC 한 줄 — 논리 코어 수(`os.cpu_count`)와 남은 메모리, 그 수로 레인을 몇이나 함께 두나(`MACHINE_RULE`). 메모리를 못 읽으면
    「못 쟀다」."""
    free = free_memory()
    mem = f'{free / 2 ** 30:.1f} GB' if free is not None else '못 쟀다'
    return f'이 PC — 논리 코어 {os.cpu_count()} · 남은 메모리 {mem} — {MACHINE_RULE}'


AHEAD_BASES = ('origin/HEAD', '@{upstream}')   # 안 민 커밋을 견줄 자리 — 원격 기본 브랜치가 먼저, 없으면 이 가지의 upstream


def ahead_line():
    """안 민 커밋 줄 — 이 자리의 HEAD 가 원격 기본 브랜치(`AHEAD_BASES` 의 첫째 — 하네스의 격리 워크트리가 뜨는 자리)보다 앞선 커밋 수.
    그 참조가 없으면 upstream 과 견준다. 앞선 것이 있을 때만 그 수를 대고, 저장소가 아니거나 견줄 원격이 없거나 git 이 없거나 0 이면 빈 줄."""
    count = ''
    for base in AHEAD_BASES:
        try:
            run = subprocess.run(['git', 'rev-list', '--count', f'{base}..HEAD'], capture_output=True, text=True)
        except OSError:
            return ''
        count = run.stdout.strip() if run.returncode == 0 else ''
        if count.isdigit():
            break
    if not count.isdigit() or int(count) == 0:
        return ''
    return f'이 저장소 — 로컬이 원격보다 {count} 커밋 앞섰다: 하네스의 격리 워크트리는 원격에서 뜨니 레인이 기댈 커밋이면 먼저 민다'


def report(site, unknown, rows, has_agent, served):
    """찍을 줄들 — 자리 줄 · 도구마다 무게 둘과 러너 칸(`tool_rows` 의 것 · 로컬 서버가 띄운 모델 `served`) · 셸과 울타리 · 리뷰 ·
    이 PC(`machine_line`) · 안 민 커밋(`ahead_line` — 있을 때만)."""
    lines = [f'· PAISETUP_SITE={unknown} 는 모르는 자리다 — 두 자리의 교집합으로 본다'] if unknown else []
    lines.append(f'자리 {site} (PAISETUP_SITE)' if site else '자리를 모른다 — 두 자리에 다 있는 칸만 남겼다. 설치기가 PAISETUP_SITE 를 심는다')
    lines.append(f'{"도구":<8}{"deep":<34}{"errand":<34}러너')
    for tool, deep, errand, places in rows:
        lines.append(f'{tool:<8}{shown(deep):<34}{shown(errand):<34}{runner_text(tool, places, served)}')
    lines.append(copilot_row())
    lines.append('칸이 - 면 그 도구는 이 자리에서 그 무게를 못 진다. copilot 의 칸은 모델이 아니라 내장 에이전트 종류다. '
                 '넘길 차례(fallback)는 러너가 스스로 따른다.')
    lines.append('러너 — ' + RUNNER_RULE)
    lines.append('셸 · 울타리 — ' + ' / '.join(f'{tool}: {fence_text(tool)}' for tool in (*TOOLS, COPILOT)))
    lines.append('리뷰 — ' + ' / '.join(review_lines(site, has_agent)))
    for line in (machine_line(), ahead_line()):
        if line:
            lines.append(line)
    return lines


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(add_help=True, description='이 자리에서 어느 도구가 어느 무게를 지나를 맡기기 모델 표에서 찍는다')
    ap.add_argument('--site', choices=SITES, help='자리 — 없으면 PAISETUP_SITE, 그것도 없으면 두 자리의 교집합')
    ap.add_argument('--table', help='모델 표 — 없으면 이 스킬 폴더의 models.conf')
    try:
        a = ap.parse_args()
    except SystemExit as e:
        return 0 if e.code == 0 else 4
    here = Path(__file__).resolve().parent.parent
    table = Path(a.table) if a.table else here / 'models.conf'
    try:
        cell = read_table(table)
    except BadTable as e:
        print(f'✗ 맡기기 모델 표를 버렸다 — {e} ({table})')
        return 2
    site, unknown = pick_site(a.site)
    print('\n'.join(report(site, unknown, tool_rows(cell, site, here), has_review_agent(), common.local_model())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
