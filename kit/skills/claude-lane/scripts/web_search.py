"""로컬 모델 레인이 셸로 웹을 검색하고 페이지 본문을 읽는다 — 검색 결과를 몇 건 · 요지를 몇 글자까지 보이나, 본문을 몇 글자에서 자르나, 키가 없거나 실패하면 레인에게 무엇을 하라고 하나가 여기서 정해진다. Tavily REST API 로 부르고, 키는
환경변수 `TAVILY_API_KEY` 에서 읽어 어디에도 안 찍는다.

    python -X utf8 web_search.py search "<검색어>" [--max-results N] [--depth basic|advanced]
    python -X utf8 web_search.py extract <주소> [--max-chars N]

**왜 있나.** local 레인은 요청이 로컬 추론 서버로 가서 Claude 의 내장 웹 검색(Anthropic 서버가 도는 도구)이 안 서고, 러너는 MCP 를
안 붙인다(`claude_lane.py` 의 `LOCAL_TOOLS`). 셸은 있어 이 손 하나로 검색과 본문 읽기를 둔다 — 키는 러너가 물려주는 환경에 이미
들어(`runner_common.claude_env`) 따로 싣지 않는다. 검색 엔진 화면을 긁는 길은 봇 확인에 막혀 쓰지 않는다.

내는 것 — 표준 출력에 결과(검색: 제목 · 주소 · 요지 / 본문: 주소와 글), 끝에 `다음:` 한 줄. 종료 코드 0 됐다 · 1 API · 망이 실패했다 ·
2 키가 없다. 본문은 `--max-chars` 에서 자른다 — local 레인의 창을 한 페이지가 다 먹지 않게.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

KEY_ENV = 'TAVILY_API_KEY'
API = 'https://api.tavily.com'
TIMEOUT_SEC = 60  # 웹 요청 한 번의 시한(초)
DEFAULT_MAX_CHARS = 20000  # 페이지 본문을 자르는 글자 수


def call(path, body, key):
    """Tavily 의 `path` 에 `body` 를 POST 하고 JSON 답을 돌려준다 — 실패는 RuntimeError(까닭에 키는 안 든다)."""
    req = urllib.request.Request(f'{API}/{path}', data=json.dumps(body).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {key}'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code} — {e.read().decode(errors="replace")[:300]}') from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise RuntimeError(f'망 — {e}') from None


def search(args, key):
    """검색어로 찾아 결과마다 제목 · 주소 · 요지를 찍는다."""
    ans = call('search', {'query': args.query, 'max_results': args.max_results, 'search_depth': args.depth}, key)
    rows = ans.get('results') or []
    for i, r in enumerate(rows, 1):
        print(f'[{i}] {r.get("title", "")}\n    {r.get("url", "")}\n    {(r.get("content") or "").strip()[:600]}\n')
    print(f'다음: 결과 {len(rows)}건 — 근거로 쓸 주소는 `extract <주소>` 로 본문을 읽고, 보고에 그 주소를 단다'
          if rows else '다음: 결과가 없다 — 검색어를 바꾸거나(낱말 · 영어) 찾은 것 없음을 보고에 적는다')


def extract(args, key):
    """주소 하나의 본문을 받아 `--max-chars` 까지 찍는다."""
    ans = call('extract', {'urls': [args.url]}, key)
    rows = ans.get('results') or []
    if not rows:
        why = '; '.join(f'{f.get("url")}: {f.get("error")}' for f in ans.get('failed_results') or []) or '본문 없음'
        raise RuntimeError(f'본문을 못 받았다 — {why}')
    text = rows[0].get('raw_content') or ''
    cut = len(text) > args.max_chars
    print(f'{rows[0].get("url", args.url)}\n\n{text[:args.max_chars]}')
    print(f'\n다음: 글 {len(text)}자 가운데 {args.max_chars}자에서 잘랐다 — 더 볼 자리면 --max-chars 를 늘린다' if cut
          else f'\n다음: 글 {len(text)}자 전부 — 인용은 이 주소를 단다')


def parse(argv):
    p = argparse.ArgumentParser(description='local 레인의 웹 검색 · 본문 읽기(Tavily). 키는 환경변수 TAVILY_API_KEY.')
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search', help='검색어로 찾는다')
    s.add_argument('query')
    s.add_argument('--max-results', type=int, default=5)
    s.add_argument('--depth', choices=('basic', 'advanced'), default='basic')
    e = sub.add_parser('extract', help='주소 하나의 본문을 읽는다')
    e.add_argument('url')
    e.add_argument('--max-chars', type=int, default=DEFAULT_MAX_CHARS)
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    key = (os.environ.get(KEY_ENV) or '').strip()
    if not key:
        print(f'키가 없다 — 환경변수 {KEY_ENV} 가 비었다.\n다음: 검색할 것(검색어나 주소와 확인할 주장)을 보고에 적어 부모에게 맡긴다')
        return 2
    try:
        (search if args.cmd == 'search' else extract)(args, key)
    except RuntimeError as e:
        print(f'실패 — {e}\n다음: 한 번 더 해 보고, 또 실패하면 검색할 것을 보고에 적어 부모에게 맡긴다')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
