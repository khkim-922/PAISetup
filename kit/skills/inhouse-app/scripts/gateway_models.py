"""사내 게이트웨이가 지금 드는 모델 목록(`GET /v1/models`)을 받아, 이 PC 가 게이트웨이로 보내는 모델 이름과 견준다 — 우리가 쓰는데 없는 이름 · 우리가 쓰는 판보다 높은 같은 계열의 새 판 · 나머지를 가른다.

부르는 꼴::

    python -X utf8 gateway_models.py          # 대조 — 우리 이름마다 있나 · 새 판 후보 · 안 쓰는 이름
    python -X utf8 gateway_models.py --raw    # 게이트웨이 이름만 한 줄씩(정렬) — 두 판을 찍어 diff 로 빠진 것을 본다

종료 값: 0 우리 이름이 다 있다 · 1 없는 이름이 있거나 우리 이름을 읽을 자리를 못 읽었다 · 2 게이트웨이에 못 물었다(주소 · 키 · 응답).

받는 것 — 키는 환경변수 ``KEY_ENVS`` 차례, 주소는 ``BASE_FROM`` 의 ``base_url``(같은 값을 여기 또 적지 않는다).
우리 이름은 ``SOURCES`` 의 자리에서 부를 때마다 읽는다 — 목록을 파일로 남기지 않는다. 남기면 그 파일이 손사본이 되어 낡은 채로
「빠진 것」을 가려 준다. 아무것도 안 쓴다.

⚠ 목록에 있는 것과 부르면 도는 것은 다르다 — 게이트웨이는 모르는 것을 거절하지 않고 삼키는 일이 있다. 새 이름은 한 턴 보내 보고 쓴다.
"""
import ast
import json
import os
import re
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
SKILLS = HOME / '.claude' / 'skills'
BASE_FROM = HOME / '.claude' / 'posco' / 'Codex-CLI.setting.toml'
KEY_ENVS = ('OPENAI_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'GEMINI_API_KEY')   # 게이트웨이 키는 셋이 같은 값이다 — 자리 파일이 세 이름으로 민다
WAIT_S = 25
GATEWAY_TOOLS = ('claude', 'codex')   # 맡기기 표에서 게이트웨이로 가는 도구 — agy 는 표시 이름 · copilot 과 local 은 게이트웨이 밖이다


def _settings():
    return json.loads((HOME / '.claude' / 'settings.json').read_text(encoding='utf-8-sig'))


def _claude_env():
    env = _settings().get('env') or {}
    return [(k, v) for k, v in env.items() if re.fullmatch(r'ANTHROPIC_(DEFAULT_\w+_)?MODEL', k) and v]


def _picker():
    return [('', o['model']) for o in (_settings().get('modelPicker') or {}).get('options', []) if o.get('model')]


def _codex():
    with open(HOME / '.codex' / 'config.toml', 'rb') as f:
        m = tomllib.load(f).get('model')
    return [('model', m)] if m else []


def _delegate_table():
    sys.path.insert(0, str(SKILLS / 'agent-envelope' / 'scripts'))
    from model_table import read_table, TABLE, NONE
    return [(f'{tool} {weight}', m) for (site, tool, weight), m in read_table(TABLE).items()
            if site == 'inside' and tool in GATEWAY_TOOLS and m != NONE and '-' in m]   # '-' 없는 claude 칸은 별칭 — 위의 ANTHROPIC_DEFAULT_* 가 푼다


def _constant(rel, name):
    """다른 스킬 파일의 모듈 상수 하나 — 그 이름이 없어지면 못 읽었다고 말한다(조용히 빠지지 않는다)."""
    def read():
        tree = ast.parse((SKILLS / rel).read_text(encoding='utf-8'))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == name for t in node.targets):
                return [(name, ast.literal_eval(node.value))]
        raise LookupError(f'{name} 상수가 없다')
    return read


# 이 PC 가 게이트웨이로 보내는 모델 이름이 사는 자리 — (보일 이름, 읽는 손). 새 자리가 생기면 여기 한 줄을 더한다.
SOURCES = (
    ('Claude Code 기본 모델(settings.json env)', _claude_env),
    ('/model 고르는 목록(settings.json modelPicker)', _picker),
    ('Codex 기본 모델(~/.codex/config.toml)', _codex),
    ('맡기기 모델 표(agent-envelope/models.conf 사내 줄)', _delegate_table),
    ('아뜰리에 보고서 기본 모델(atelier-report)', _constant('atelier-report/scripts/door.py', 'MODEL')),
    ('일일 보고의 회사 API 확인(daily-brief)', _constant('daily-brief/unattended/gateway_ask.py', 'MODEL')),
)


def fetch():
    """게이트웨이 목록 → [(임자, 이름)]. 못 물으면 SystemExit(2) 와 까닭."""
    def stop(why):
        print(f'게이트웨이에 못 물었다 — {why}', file=sys.stderr)
        print('다음: 사내 자리(회사 PC · 사내 VDI)인지, 설치가 키와 posco 폴더를 심었는지 본다', file=sys.stderr)
        raise SystemExit(2)
    try:
        with open(BASE_FROM, 'rb') as f:
            base = tomllib.load(f)['model_providers']['pgpt']['base_url'].rstrip('/')
    except (OSError, KeyError, tomllib.TOMLDecodeError) as e:
        stop(f'주소를 못 읽었다 ({BASE_FROM} 의 base_url · {e})')
    key = next((os.environ[k] for k in KEY_ENVS if os.environ.get(k)), '')
    if not key:
        stop(f'키가 없다 ({" · ".join(KEY_ENVS)})')
    req = urllib.request.Request(f'{base}/models', headers={'Authorization': f'Bearer {key}'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 환경의 프록시를 타면 사내 주소가 끊긴다
    try:
        with opener.open(req, timeout=WAIT_S) as r:
            data = json.load(r).get('data', [])
    except urllib.error.HTTPError as e:
        stop(f'HTTP {e.code} · {e.read()[:300].decode("utf-8", "replace")}')
    except (urllib.error.URLError, OSError, ValueError) as e:
        stop(f'{base}/models · {e}')
    return base, [(m.get('owned_by', '?'), m['id']) for m in data]


def spellings(name):
    """우리가 심는 하이픈 판(claude-opus-5-5)과 게이트웨이의 점 판(claude-opus-5.5) — 프록시가 목록에 선 쪽으로 고쳐 보낸다."""
    dotted = re.sub(r'-(\d+)-(\d+)$', r'-\1.\2', name)
    return [name] if dotted == name else [name, dotted]


def family(name):
    """계열과 판 — 숫자 조각이 판, 나머지가 계열(gpt-6.1-sol → ('gpt-sol', (6, 1)))."""
    parts = re.split(r'[-.]', name)
    return '-'.join(p for p in parts if not p.isdigit()), tuple(int(p) for p in parts if p.isdigit())


def main(argv):
    raw = argv[1:] == ['--raw']
    if argv[1:] and not raw:
        print(__doc__)
        return 2
    base, listed = fetch()
    names = {n for _, n in listed}
    if raw:
        print('\n'.join(sorted(names)))
        return 0

    ours, unread = {}, []   # ours: 게이트웨이 철자 또는 심은 이름 → [(자리, 칸, 심은 이름)]
    for label, read in SOURCES:
        try:
            for slot, name in read():
                hit = next((s for s in spellings(name) if s in names), None)
                ours.setdefault(hit or name, []).append((label, slot, name))
        except Exception as e:   # 자리마다 꼴이 달라 못 읽는 까닭도 갈린다 — 무엇이든 그 자리를 「못 읽었다」로 낸다
            unread.append((label, f'{type(e).__name__}: {e}'))

    missing = sorted(n for n in ours if n not in names)
    used = {family(n)[0]: max(family(m)[1] for m in ours if family(m)[0] == family(n)[0]) for n in ours if n in names}
    unused = sorted(names - set(ours))
    newer = [n for n in unused if family(n)[0] in used and family(n)[1] > used[family(n)[0]]]

    host = base.split('/')[2] if '//' in base else base
    print(f'게이트웨이 모델 — {host} · {len(names)}개 · 우리가 보내는 이름 {len(ours)}개 (자리 {len(SOURCES)}곳)\n')
    print('우리가 보내는 이름')
    for n in sorted(ours):
        mark = '있음' if n in names else '**없음**'
        for label, slot, given in ours[n]:
            note = f' (심은 철자 {given} → 프록시가 고친다)' if given != n else ''
            print(f'  {mark:<6} {n}{note} — {label}{" · " + slot if slot else ""}')
    print('\n같은 계열에서 우리가 쓰는 판보다 높은 판 (새 판 후보)')
    print('\n'.join(f'  {n}' for n in newer) or '  없음')
    print('\n그 밖에 우리가 안 쓰는 이름')
    owner = dict((n, o) for o, n in listed)
    rest = [n for n in unused if n not in newer]
    for o in sorted({owner[n] for n in rest}):
        print(f'  {o:<8} {" · ".join(n for n in rest if owner[n] == o)}')
    for label, why in unread:
        print(f'\n못 읽은 자리 — {label}: {why}')

    if missing or unread:
        print('\n다음: 없는 이름은 그 자리에서 목록에 선 판으로 바꾼다 — 설치기가 심는 이름(modelPicker · ANTHROPIC_*)은 설치기에서,'
              ' 맡기기 표는 models.conf 에서. 못 읽은 자리는 그 파일이 옮겨졌나 보고 이 파일의 SOURCES 를 고친다')
        return 1
    print('\n다음: 새 판 후보를 쓰려면 한 턴 보내 본 뒤 그 자리에서 바꾼다. 빠진 이름을 보려면 --raw 를 두 판 찍어 diff 한다')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
