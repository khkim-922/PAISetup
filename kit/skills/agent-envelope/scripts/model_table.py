"""맡기기 모델 표(`models.conf`)를 읽어 이 자리 · 이 도구 · 이 무게에 쓸 모델 하나를 답한다 — 한 줄이라도 꼴이 틀리거나 그 칸이 없으면 아무 모델도 대지 않고 까닭을 말하며, 어느 모델을 쓰나는 여기가 아니라 그 표에서 고친다. 맡길 곳
조회(`carriers.py`)와, 명령줄 AI 를 스스로 띄우는 다른 스킬이 함께 쓴다.

부르는 꼴::

    model = model_for('claude', 'errand', site)      # 이 자리의 그 도구 · 그 무게 — 없거나 표를 못 읽으면 BadTable
    cell = read_table(path)                          # {(자리, 도구, 무게): 모델}
    python model_table.py <도구> <무게> [<자리>]      # 다른 스킬의 코드를 싣지 않는 쪽이 부르는 꼴 — 모델 한 줄 · 못 읽으면 까닭과 종료 2

표의 꼴 검사는 설치기(`Read-ModelTable`)와 같은 규칙이다 — 한 줄이라도 틀리면 표 전체를 버린다. 틀린 줄만 빼고 읽으면
남은 줄이 다른 무게의 모델을 그 자리에 대어, 설치기는 안 심은 값을 여기서는 있는 것처럼 보인다.
"""
import sys
from pathlib import Path

TABLE = Path(__file__).resolve().parent.parent / 'models.conf'
SITES = ('inside', 'outside')
TOOLS = ('claude', 'agy', 'codex', 'copilot', 'local')
WEIGHTS = ('deep', 'errand', 'fallback')
NONE = '-'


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


def model_for(tool, weight, site=''):
    """이 자리(`site` — 사용자 환경변수 `PAISETUP_SITE` 의 값 · 모르는 값이면 사외)에서 그 도구가 그 무게에 쓰는 모델. 그 칸이 없거나 `-` 면
    BadTable 이다 — 부르는 쪽이 아무 이름이나 대신 대지 않게."""
    site = site if site in SITES else 'outside'
    found = read_table(TABLE).get((site, tool, weight), NONE)
    if found == NONE:
        raise BadTable(f'{site} {tool} {weight} 의 줄이 없다')
    return found


if __name__ == '__main__':
    try:
        print(model_for(*sys.argv[1:4]))
    except BadTable as e:
        print(e, file=sys.stderr)
        sys.exit(2)
