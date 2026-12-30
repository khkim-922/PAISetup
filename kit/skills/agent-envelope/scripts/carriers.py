"""일을 맡기기 전에 지금 이 PC · 이 자리에서 누구에게 맡길 수 있나를 찍고, 도구 이름을 주면 그 도구의 셸과 울타리 · 리뷰 부르는 법을 찍는다 — 도구마다 깊은 판단 · 심부름의 모델, 띄우는 러너와 열 글, 먼저 받는 일, 로컬 서버가 비었나, 레인을 몇이나 함께 둘까를 대며, 모델 이름은
`models.conf` 가 정하고 여기는 고르는 안내의 말을 짓는다.

    python carriers.py [--site inside|outside] [--table <models.conf>]      고르는 데 드는 것
    python carriers.py <도구> [<도구> …] [--site inside|outside]             고른 도구로 봉투를 쓰는 데 드는 것

읽는 것 — 이 스킬 폴더의 `models.conf` 와 사용자 환경변수 `PAISETUP_SITE`(설치기가 심는다. `--site` 가 이긴다), 그리고 로컬 추론
  서버의 모델 목록(떠 있나 · 무엇을 띄웠나).
내는 것(이름 없이) — 도구마다 한 줄: deep 모델 · errand 모델 · 그 도구의 러너 스킬이 깔린 자리. 그 밑에 러너를 여는 법(`RUNNER_RULE`)과
  그 도구가 먼저 받는 일(`takes_line`). 도구의 명령(`CLIS`)을 이 PC 에서 못 띄우면(`present` — copilot 은 대답까지 해야 한다) 그
  러너 칸에 그렇다고 단다. 표 밑에 copilot 한 줄이 더 선다 — 표의 제 줄은 창 없이 띄우는 판의 단계라, 맡길 때는 제 내장 에이전트
  종류(`COPILOT_AGENTS`)와 claude 줄의 모델 가문으로 무게를 진다. 칸이 `-` 면 그 도구는 이 자리에서 그 무게를 못 진다(표에
  줄이 없다). 「도구 기본」은 표가 `-` 로 두어 도구 제 설정의 모델로 뜨는 칸이다.
  자리를 모르면 두 자리에 다 있는 칸만 남기고 그렇다고 말한다 — 모를 때 넓게 남기면 그 자리에서 무게를 못 지는 칸을 고르게 된다.
  그 뒤에는 자리와 무관한 둘 — 이 PC 한 줄(논리 코어 수 · 메모리 — `machine_line`)과 이 저장소가 upstream 보다 앞선 커밋
  수(앞선 것이 있을 때만 — `ahead_line`).
내는 것(이름을 주면) — 도구마다 두 줄: 셸과 울타리(`FENCE`) · 리뷰를 부르는 법(이 PC · 이 자리에서 되는 것만 — `review_text`).
  표도 서버도 안 읽는다.
종료 — 0 찍었다 · 2 표를 못 읽었다(꼴에 안 맞는 줄은 번호와 까닭을 댄다) · 4 부르는 법이 틀렸다(모르는 도구 이름이면 아는 이름을 댄다).

표를 읽고 그 꼴을 재는 것은 곁의 `model_table.py` 다.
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
import machine   # noqa: E402 — 이 PC 의 코어 · 메모리
import runner_common as common   # noqa: E402 — 표준 출력의 인코딩 · agy 에이전트 자리
from model_table import NONE, SITES, TABLE, BadTable, read_table   # noqa: E402
from skill_kinds import HOW, menu   # noqa: E402

# 셸 · 제 격리 워크트리가 드는 레인을 `claude -p` 로 띄우는 러너 — 어느 도구가 맡기든 받는 쪽은 Claude 다
CLAUDE_LANE = 'claude-lane'
# 도구마다 그 도구에게 맡기는 러너 스킬 — Claude 는 같은 앱 안에서는 서브에이전트(Agent 도구)라 러너가 없다. 로컬 추론 서버의 레인은
#   셸 레인 러너를 그 서버로 돌린다(`--billing local`) — 셸 · 트리 · 끝 줄이 같고 요청이 가는 곳만 다르다
RUNNER = {'claude': 'claude-background', 'agy': 'agy-background', 'codex': 'codex-copilot-background', 'local': CLAUDE_LANE}
# 도구마다 띄울 명령 — PATH 에 하나도 없으면 그 도구의 러너는 이 PC 에서 못 띄운다. Codex 러너는 Codex 가 없으면 Copilot 으로 띄운다
CLIS = {'claude': ('claude',), 'codex': ('codex', 'copilot'), 'agy': ('agy',), 'copilot': ('copilot',)}
# 표의 copilot 줄은 다른 스킬이 창 없이 띄우는 판의 단계라 맡기기에는 안 쓴다 — `task` 도구의 `agent_type` 은 내장 에이전트로,
#   `model` 인자는 claude 줄의 모델 가문으로 고른다. `model` 을 비우면 무게와 상관없이 부모 모델로 뜬다
COPILOT = 'copilot'
# 찾기만으로 「있다」가 안 서는 명령 — VS Code 가 PATH 에 싣는 copilot 은 진짜 Copilot CLI 를 찾아 넘기는 발판이라, 진짜가 없으면 띄워도
#   「못 찾았다」로 끝난다. 이 명령은 `--version` 에 종료 0 으로 대답해야 있다고 본다
ANSWER_NEEDED = (COPILOT,)
ANSWER_TIMEOUT_S = 30   # copilot 이 `--version` 에 대답하기를 기다리는 시한(초) — npm 판은 node 를 띄워 첫 판이 느리다
COPILOT_AGENTS = {'deep': 'general-purpose', 'errand': 'explore·general-purpose'}
# 고르기에 드는 것 — 그 도구가 먼저 받는 일. 여기 없는 도구는 표의 모델과 러너 칸만으로 고른다(local 의 몫은 `LOCAL_ERRAND`)
TAKES = {'claude': '같은 앱이면 둘 가운데 일을 보고 고른다. 서브에이전트 — 세션의 도구와 승인을 물려받아 이 PC 의 실물(앱 · 홈 · 설정 · 세션 도구)을 만질 수 있고, '
                   '규범 · 스킬 · 도구를 통째로 싣고 떠 시작 값이 크다(Copilot 이면 copilot 줄). '
                   f'-p 레인({CLAUDE_LANE}) — 그 일에 드는 스킬(`--skills`)과 도구(`--tools`)만 골라 실어 가볍게 뜨고, 세션의 도구는 못 쓴다. '
                   '결제를 레인마다 고르고(`--billing`) 멈춘 레인도 다른 결제로 잇는다(`--resume`). 맡기는 쪽이 Codex · agy · Copilot 이면 셸 · 커밋이 드는 레인은 이쪽이다',
         'agy': '웹이 드는 조사 — 검색이 모델에 붙어 있다'}
# Codex 의 웹 — 자리 값이 웹을 끈 자리에서만 고르는 줄에 선다(그 자리의 Codex 에 웹이 드는 조사를 안 주게)
CODEX_WEB_OFF_TEXT = f'웹 ×({common.CODEX_WEB_SEARCH_ENV}={common.CODEX_WEB_OFF}) — 웹이 드는 조사는 다른 줄로'
# 고른 도구로 봉투를 쓰는 데 드는 것 — 셸(제 주장을 재 볼 손)과 울타리(상태 변화를 막는 것). 띄우는 법 · 플래그 · 한도는 러너 스킬이 든다
TOOLS_WEIGHT = ('안 고르면 앱의 나머지 도구까지 다 실려, 규범 · 룰 · 스킬보다 큰 몫이 시작 값에 붙는다. 갈리면 넉넉히 넣는다 — 갈래를 이름으로 대기만 하면 '
                '여럿이어도 그 몫은 안 붙고, 「-」 로 빼기만 하면 붙는다')
FENCE = {'claude': '같은 앱의 서브에이전트: 셸 ○ · 격리 워크트리 · 세션의 한도를 같이 쓴다. '
                   '러너(claude-background): 셸 × · 허락 + 작업 자리. '
                   f'-p 레인({CLAUDE_LANE}): 셸 ○ · 제 격리 워크트리 · 자동 모드 · push 막음 · 결제는 구독이나 API 키',
         'agy': '셸 ○ · 묻지 않고 작업 자리 밖에도 쓴다 — 막는 울타리가 없다(작업 자리는 출발점)',
         'codex': '셸 ○ · 사용자 권한(고치기 레인은 부모가 만든 격리 작업 자리와 봉투의 소유권이 울타리). Copilot 이 받으면 고치기 레인은 셸 ○ · '
                  'push 막음 · 같은 울타리, 읽기 · 리뷰 레인은 셸 ×',
         'local': f'{CLAUDE_LANE} 과 같다 — 셸 ○ · 제 격리 워크트리 · 자동 모드 · push 막음',
         COPILOT: '같은 앱의 서브에이전트(`task` 도구 · `agent_type`): 셸 ○ · 부모 세션의 권한을 그대로 받고 못 넓힌다 · `task` 에는 격리 '
                  '인자가 없다 — 고치는 레인을 병렬로 주려면 부모가 `git worktree add` 로 레인마다 자리를 만들어 봉투에 적는다(편집 · 명령은 그 '
                  '아래 절대 경로로) · 고치는 레인은 무게와 상관없이 general-purpose 다(explore 는 못 고친다) · `model` 인자를 늘 준다 · '
                  'explore · code-review 는 저장소 지시 글을 안 받으니 봉투가 다 든다'}
NEXT_LINE = '다음: 위 명령으로 띄우는 -p 레인이면 바로 봉투를 쓴다. 그 밖은 봉투를 쓰기 전에 고른 도구의 이름을 주어 다시 부른다(여럿이면 함께) — 그 도구의 셸 · 울타리와 리뷰 부르는 법: python carriers.py <도구>'
# 러너를 여는 법 — 받는 쪽이 러너로 정해진 맡기기만 지나는 글이라, 모든 맡기기가 읽는 스킬 본문이 아니라 러너 칸 곁에 찍는다
RUNNER_RULE = ('맡길 곳이 다른 도구면 사람에게 묻거나 봉투를 쓰기 전에 위 러너 칸의 「열 글」부터 읽고 그대로 띄우고 거둔다 — '
               '띄우는 꼴과 사람만 하는 일이 거기 있다. 러너는 스킬 목록에 안 떠 스킬 도구로 부르지 않고 그 파일을 읽는다(Claude Code 는 러너 '
               '호출을 거절하며 다른 길로 대신하지 말라고 답해, 그 답을 따르면 맡기기가 멈춘다). 맡기는 도구 제 러너는 제 홈에 없다 — 저에게는 '
               f'같은 앱의 서브에이전트(Claude 의 Agent · Copilot 의 task)로 맡기고, Claude 는 {CLAUDE_LANE} 도 고를 수 있다')
# 이 PC 가 한 번에 받는 레인 — 코어 수를 찍는 줄에 붙여, 그 수를 읽는 자리에서 그 수로 무엇을 가르나를 함께 본다
MACHINE_RULE = ('검사를 돌리는 레인은 코어 수 안에서만 동시에 두고 넘치는 것은 물결로 나눠 앞 물결을 거둔 뒤 띄운다(포화는 거짓 빨강으로 '
                '돌아온다). 레인의 커밋 게이트도 그 검사라, 게이트가 분 단위인 저장소에서는 커밋이 겹치지 않게 물결을 나눈다')
# 리뷰 — 도구마다 제 리뷰 기능을 부르는 법. 리뷰는 봉투가 아니라 이것으로 맡긴다. 띄우는 깃발 · 대상의 꼴은 러너 스킬이 든다
REVIEW_CLAUDE = '같은 앱이면 `/code-review`(레인이 제 트리를 리뷰하면 대상은 작업 트리 경로로 준다 · 부르는 쪽의 모델로 돈다) · 러너는 `--review [대상]`'
REVIEW_CODEX = {'inside': 'Codex 레인이 `--review` 로 제 변경을 직접 리뷰한다',
                'outside': 'Codex 레인이 `--review` 로 제 변경을 리뷰하고 한도면 Copilot 의 내장 리뷰 에이전트가 받는다',
                None: 'Codex 레인이 `--review` 로 제 변경을 리뷰한다(사외는 한도면 Copilot 의 내장 리뷰 에이전트가 받는다)'}
REVIEW_COPILOT_SESSION = '`task` 도구의 agent_type `code-review`(`model` 은 deep 칸) — `/review` 는 사람이 치는 명령이다'
# agy 는 내장 리뷰가 없어 우리가 놓은 사용자 에이전트로 리뷰한다 — 그 파일이 이 PC 의 agy 홈에 놓였을 때만 된다
AGY_REVIEW_AGENT = 'change-review'
# 러너 스킬이 깔리는 자리 — 설치기의 갈 곳 표(tool-homes.conf)가 맡기기 러너를 놓는 스킬 홈과, 이 스킬 곁(저장소의 스킬 폴더)
HOMES = (('Claude 홈', ('.claude', 'skills')), ('Codex 홈', ('.agents', 'skills')), ('agy 홈', ('.gemini', 'config', 'skills')),
         ('Copilot 홈', ('.copilot', 'skills')))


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


def takes_line():
    """도구마다 먼저 받는 일 한 줄 — `TAKES` 의 것에, 자리 값이 Codex 의 웹을 껐으면 `CODEX_WEB_OFF_TEXT` 를 더한다."""
    codex_off = os.environ.get(common.CODEX_WEB_SEARCH_ENV, '').strip() == common.CODEX_WEB_OFF
    takes = TAKES | ({'codex': CODEX_WEB_OFF_TEXT} if codex_off else {})
    return '먼저 받는 일 — ' + ' / '.join(f'{tool}: {text}' for tool, text in takes.items())


def shown(model):
    if model is None:
        return NONE
    return '도구 기본' if model == NONE else model


def has_review_agent(home=None):
    """이 PC 의 agy 홈(`home` — 없으면 사용자 홈)에 우리가 놓은 리뷰 에이전트가 있나."""
    return (Path(home or os.path.expanduser('~')).joinpath(*common.AGY_AGENTS) / f'{AGY_REVIEW_AGENT}.md').is_file()


def review_text(tool, site, has_agent):
    """그 도구의 리뷰를 부르는 법 — 이 PC(`has_agent` — agy 홈에 리뷰 에이전트가 있나)와 이 자리(`site` — 모르면 None)에서 되는 것만.
    리뷰 기능이 없는 도구는 그렇다고 적는다 — 그 도구의 리뷰만 봉투로 맡긴다."""
    return {'claude': REVIEW_CLAUDE,
            'agy': (f'리뷰 에이전트 `{AGY_REVIEW_AGENT}` 를 이름으로 부르게 한다' if has_agent
                    else f'리뷰 기능 없음(리뷰 에이전트 `{AGY_REVIEW_AGENT}` 가 이 PC 의 agy 홈에 없다) — 리뷰는 봉투로 맡긴다'),
            'codex': f'{RUNNER["codex"]} `--review [대상]` — {REVIEW_CODEX[site]}',
            COPILOT: REVIEW_COPILOT_SESSION,
            'local': '레인 안에서 리뷰하지 않는다 — 한 창에 짓기와 리뷰가 다 안 든다. 부모 몫이다'}[tool]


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
LOCAL_ERRAND = (' · 한도도 비용도 없어 묻지 않고 준다 · 남은 일이 그 결과를 기다리지 않고 다 됐나를 검사 · 개수로 재는 심부름을 하나씩 준다 — 고침이 닿는 자리를'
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
        return (f'같은 앱이면 서브에이전트(Agent)나 셸 레인 · 밖에서는 {RUNNER[tool]}{where(RUNNER[tool], "(없음)")}'
                f' · 셸 레인 {CLAUDE_LANE}{where(CLAUDE_LANE, "(없음)")}{absent_text(tool)}')
    return RUNNER[tool] + where(RUNNER[tool], '(없음 — 이 자리에서 못 띄운다)') + absent_text(tool)


def copilot_row(claude_deep, claude_errand):
    """Copilot 줄 — 내장 에이전트(`COPILOT_AGENTS`)와 claude 줄의 모델 가문으로 무게를 지고, 같은 앱이면 `task` 도구로 맡긴다.
    밖의 앱에서는 Codex 러너가 Codex 다음으로 Copilot 을 띄운다."""
    deep, errand = (f'{COPILOT_AGENTS[w]} · {shown(m)}' for w, m in (('deep', claude_deep), ('errand', claude_errand)))
    return (f'{COPILOT:<8}{deep:<34}{errand:<34}같은 앱이면 `task` 도구(앞이 agent_type, 뒤가 model 가문 — 그 가문의 최신 ID) · '
            f'밖에서는 {RUNNER["codex"]} 가 Codex 다음으로 받는다{absent_text(COPILOT)}')


def tool_rows(cell, site, here):
    """도구마다 셈한 칸 — [(도구, deep 모델, errand 모델, 러너 자리)]. 모델은 `model_of`, 러너 자리는 `runner_places` 의 것이다."""
    return [(tool, model_of(cell, site, tool, 'deep'), model_of(cell, site, tool, 'errand'), runner_places(tool, here)) for tool in RUNNER]


def machine_line():
    """이 PC 한 줄 — 논리 코어 수와 메모리(재는 손은 `machine.py`), 그 수로 레인을 몇이나 함께 두나(`MACHINE_RULE`)."""
    return f'이 PC — {machine.capacity()} — {MACHINE_RULE}'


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


def lane_lines(errand):
    """-p 레인을 이 출력만으로 띄우는 데 드는 줄들 — 띄우는 명령 · 고를 도구 · 고를 스킬. 부모의 긴 대화에서는 조회를 한 번 더 부르는 값이
    레인에서 아끼는 값만 해, 여기 다 싣는다. 이 자리에 그 러너가 없거나 심부름 모델이 없으면 빈 목록."""
    runner = Path(__file__).resolve().parents[2] / CLAUDE_LANE / 'scripts' / 'claude_lane.py'
    if not errand or not runner.is_file():
        return []
    return [f'-p 레인을 띄우는 명령(배경 셸 · 시한은 가장 길게) — 이 줄로 바로 띄운다(깊은 일이면 모델만 deep 으로). 셸이 있고 제 격리 워크트리에서 돌고 push 는 막힌다. {CLAUDE_LANE} 의 글과 `--help` 는 API · local 결제나 이어 묻기 때만 연다:',
            f'  python -X utf8 "{runner.as_posix()}" --name <레인 이름> --prompt-file <봉투> --out <답 파일> --cwd <고칠 저장소> --model {errand} --skills envelope --tools "<갈래 · 갈래>"',
            f'  도구(--tools) — {common.tools_menu()}. {TOOLS_WEIGHT}',
            '  메모리 목차는 안 실린다(규범은 실린다) — 네가 보고 있는 메모리 가운데 그 일에 드는 것만 봉투의 Materials 에 파일로 댄다.',
            '  스킬(봉투의 「Kinds of work」 줄) —', *(f'    {line}' for line in (*menu().splitlines(), HOW))]


def choose_lines(site, unknown, rows, served):
    """맡길 곳을 고르는 데 드는 줄들 — 자리 줄 · 도구마다 무게 둘과 러너 칸(`tool_rows` 의 것 · 로컬 서버가 띄운 모델 `served`) · 러너를 여는
    법 · 먼저 받는 일 · -p 레인(`lane_lines`) · 이 PC(`machine_line`) · 안 민 커밋(`ahead_line` — 있을 때만) · 다음 부름."""
    lines = [f'· PAISETUP_SITE={unknown} 는 모르는 자리다 — 두 자리의 교집합으로 본다'] if unknown else []
    lines.append(f'자리 {site} (PAISETUP_SITE)' if site else '자리를 모른다 — 두 자리에 다 있는 칸만 남겼다. 설치기가 PAISETUP_SITE 를 심는다')
    lines.append(f'{"도구":<8}{"deep":<34}{"errand":<34}러너')
    for tool, deep, errand, places in rows:
        lines.append(f'{tool:<8}{shown(deep):<34}{shown(errand):<34}{runner_text(tool, places, served)}')
    lines.append(copilot_row(*next((deep, errand) for tool, deep, errand, _ in rows if tool == 'claude')))
    lines.append('칸이 - 면 그 도구는 이 자리에서 그 무게를 못 진다. 넘길 차례(fallback)는 러너가 스스로 따른다.')
    lines.append('러너 — ' + RUNNER_RULE)
    lines.append(takes_line())
    lines += lane_lines(next(errand for tool, _, errand, _ in rows if tool == 'claude'))
    lines += [line for line in (machine_line(), ahead_line()) if line]
    return [*lines, NEXT_LINE]


def tool_lines(tools, site, has_agent):
    """고른 도구로 봉투를 쓰는 데 드는 줄들 — 도구마다 셸 · 울타리와 리뷰 부르는 법."""
    return [line for tool in dict.fromkeys(tools)
            for line in (f'[{tool}] 셸 · 울타리 — {FENCE[tool]}', f'[{tool}] 리뷰 — {review_text(tool, site, has_agent)}')]


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(add_help=True, description='이 자리에서 어느 도구가 어느 무게를 지나를 맡기기 모델 표에서 찍고, 도구 이름을 주면 그 도구의 셸 · 울타리와 리뷰 부르는 법을 찍는다')
    ap.add_argument('tool', nargs='*', help=f'고른 도구 — {" · ".join(FENCE)}. 없으면 고르는 데 드는 표')
    ap.add_argument('--site', choices=SITES, help='자리 — 없으면 PAISETUP_SITE, 그것도 없으면 두 자리의 교집합')
    ap.add_argument('--table', help='모델 표 — 없으면 이 스킬 폴더의 models.conf')
    try:
        a = ap.parse_args()
    except SystemExit as e:
        return 0 if e.code == 0 else 4
    strange = [t for t in a.tool if t not in FENCE]
    if strange:
        print(f'✗ 모르는 도구다 — {" · ".join(strange)}. 아는 이름: {" · ".join(FENCE)}')
        return 4
    site, unknown = pick_site(a.site)
    if a.tool:
        print('\n'.join(tool_lines(a.tool, site, has_review_agent())))
        return 0
    here = Path(__file__).resolve().parent.parent
    table = Path(a.table) if a.table else TABLE
    try:
        cell = read_table(table)
    except BadTable as e:
        print(f'✗ 맡기기 모델 표를 버렸다 — {e} ({table})')
        return 2
    print('\n'.join(choose_lines(site, unknown, tool_rows(cell, site, here), common.local_model())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
