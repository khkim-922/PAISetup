"""로컬 서버의 판이나 값을 바꿔 가며 띄워 어느 것이 빠른가를 잰다 — 글 쓰기 · 긴 읽기 속도 · 초안 받아들임 · 카드 메모리를 표 한 장으로 내고, 무슨 글로 몇 바퀴 재나가 여기서 정해지며, 이긴 값을 판 파일에 옮기는 것은 사람이 한다. llama.cpp
판이나 로컬 모델을 바꿀 때 판 파일 머리말의 잰 값을 다시 내는 자리다.

    python -X utf8 local_bench.py [--server NAME]                         # 그 판 한 줄 — 안 주면 떠 있는 판, 안 떴으면 기본 판
    python -X utf8 local_bench.py [--server NAME] --vary <깃발> <값> …    # 기준 · 값마다 · 기준 차례로 띄워 재고, 판 그대로 되돌린다
    python -X utf8 local_bench.py --peak-context                          # 대화 기록에서 local 세션마다 가장 컸던 문맥(창을 고를 때)

내는 것 — 표준 출력에 마크다운 표 한 장, 표준 오류에 걸음. 종료 0 · 못 하면 까닭 한 줄과 4. 이긴 값을 판 파일에 쓰지 않는다 — 머리말에
옮기는 것은 사람 몫이다. `--vary` 의 깃발은 값을 하나 받는 서버 깃발이다 — 판의 인자에 있으면 그 값을 바꾸고, 없으면 끝에 붙인다.

재는 일은 레인 일과 닮게 짓는다 — 코드 고치기 · 영어로 따져 보기 · 설명 쓰기를 서버 기본 샘플링으로 두 바퀴(`WRITE_ROUNDS`) 돌리고,
긴 읽기는 이 스킬 곁 바탕의 글을 앞머리를 매번 바꿔(프롬프트 캐시가 못 받게) 한 번 읽힌다. 기준 판은 처음과 끝에 두 번 재서 흔들림
폭을 함께 낸다.

⚠ **서버를 내렸다 올린다** — 도는 local 레인이 있으면 끝을 기다리고, 재는 동안은 레인처럼 쓰는 중 표지를 둬 새 레인이 비켜 간다.
"""
import argparse
import contextlib
import glob
import json
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'agent-envelope' / 'scripts'))
import runner_common as common  # noqa: E402
from runner_common import Refused  # noqa: E402

BENCH_LANE = 'local-bench'       # 쓰는 중 표지에 적는 이름 — 조회 · 다른 러너가 누가 쓰나를 이 이름으로 찍는다
VARY_FLAG = '--vary'
HOLD_WAIT_SEC = 30               # 도는 레인의 끝을 다시 묻는 간격
ASK_TIMEOUT_SEC = 1800           # 서버에 한 번 묻고 답을 기다리는 시한(초) — 긴 읽기가 몇십 초, 적재 직후는 더 걸린다
CHAT_PATH = '/v1/chat/completions'
WRITE_ROUNDS = 2  # 글 쓰기를 재는 바퀴 수
WRITE_TOKENS = 700  # 글 쓰기 한 번에 내게 하는 토큰 수
READ_TOKENS = 120  # 긴 읽기 뒤에 내게 하는 토큰 수
HERE = Path(__file__).resolve().parent
CODE_SOURCE = HERE / 'lane_handoff.py'
CODE_CHARS = 12000  # 코드 고치기에 읽히는 글자 수
LONG_SOURCE = Path(common.__file__)   # 긴 읽기의 글 — 이 PC 어디서나 이 스킬과 함께 깔린다
LONG_CHARS = 90000  # 긴 읽기에 읽히는 글자 수
WRITE_PROMPTS = {
    'code': '{code}\n\nRewrite the function that decides whether a Read call is too big so it also returns the share of the '
            'ceiling it would use. Give the full new function and a unit test for it.',
    'reason': 'A build lane changed one Python module and the review found the change silently skips a check when an input folder '
              'is empty. List the ways this can hide a regression, then propose the smallest fix and how to prove it.',
    'explain': 'Write a 300-word plain explanation of safety stock and service level for a refractory materials warehouse.',
}
READ_QUESTION = '\n\nIn three sentences, what does this file do?'
# 대화 기록에서 local 세션을 가르는 법 — 모델 이름이 클라우드 모델 머리로 열리지 않고 CLI 가 지어 낸 이름(`<…>`)도 아니다
CLOUD_MODEL_PREFIX = 'claude'
MADE_MODEL_PREFIX = '<'
CONTEXT_KEYS = ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')
PEAK_MARKS = (128_000, 256_000, 384_000, 512_000)  # 가장 컸던 문맥을 세는 눈금(토큰)
PEAK_ROWS = 15  # 가장 컸던 문맥 표에 싣는 세션 수


def say(text):
    print(text, file=sys.stderr, flush=True)


def ask(model, content, max_tokens):
    """서버에 한 번 묻는다 → 서버가 센 시간표(`timings` — 생성 · 읽기 t/s · 토큰 수 · 초안 수). 샘플링은 서버 기본값이다."""
    body = json.dumps({'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': content}]}).encode()
    req = urllib.request.Request(common.LOCAL_URL + CHAT_PATH, body, {'Content-Type': 'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 루프백이다 — 사용자 프록시를 안 탄다
    with opener.open(req, timeout=ASK_TIMEOUT_SEC) as r:
        return json.load(r).get('timings') or {}


def measure(model, label, code, long_text):
    """떠 있는 서버 판 하나를 잰다 → 한 줄의 값(사전). `code` 는 코드 고치기에 줄 글, `long_text` 는 긴 읽기의 글이다 — 판마다 같은 글을
    읽게 재기 전에 한 번 읽어 넘긴다. 걸음마다 표준 오류에 찍는다."""
    rates, drafted, accepted = [], 0, 0
    for rnd in range(WRITE_ROUNDS):
        for kind, prompt in WRITE_PROMPTS.items():
            t = ask(model, prompt.format(code=code), WRITE_TOKENS)
            rates.append(t.get('predicted_per_second') or 0.0)
            drafted, accepted = drafted + (t.get('draft_n') or 0), accepted + (t.get('draft_n_accepted') or 0)
            say(f'  [{label}] {kind} {rnd + 1}: {t.get("predicted_n")} 토큰 · {rates[-1]:.1f} t/s')
    t = ask(model, f'[{label} {time.time()}]\n' + long_text + READ_QUESTION, READ_TOKENS)
    say(f'  [{label}] 긴 읽기: {t.get("prompt_n")} 토큰 · {t.get("prompt_per_second") or 0:.0f} t/s')
    card = common.card_memory()
    return {'label': label, 'median': statistics.median(rates), 'min': min(rates), 'max': max(rates),
            'accept': accepted / drafted if drafted else None, 'read': t.get('prompt_per_second'), 'read_n': t.get('prompt_n'),
            'card': card}


def varied(settings, flag, value):
    """판에서 깃발 `flag` 의 값만 `value` 로 바꾼 판 — 판의 인자에 없으면 끝에 붙인다."""
    exe, *args = settings.command
    if flag in args[:-1]:
        at = args.index(flag) + 1
        args = [*args[:at], value, *args[at + 1:]]
    else:
        args = [*args, flag, value]
    return settings._replace(command=[exe, *args])


def base_settings(name):
    """잴 판 — 이름을 주면 그 판, 안 주면 떠 있는 판, 서버가 없으면 기본 판. 판 파일이 없거나 떠 있는 서버가 어느 판과도 안 맞으면 Refused."""
    if name is None:
        running = common.running_profile()
        if running == '?':
            raise Refused('떠 있는 로컬 서버가 집의 어느 판과도 안 맞는다 — --server 로 잴 판을 고른다')
        name = running or None
    settings = common.local_settings(name=name)
    if settings is None:
        raise Refused(f'서버 판 파일이 없다 — {os.path.join(common.LOCAL_HOME, common.LOCAL_PROFILE_FILE.format(name) if name else common.LOCAL_SETTINGS)}')
    return settings


def hold_server(stack):
    """서버를 쓰는 중 표지를 둔다 — 도는 local 레인(이나 표지 없이 처리 중인 서버)이 있으면 끝날 때까지 기다렸다 둔다."""
    while True:
        try:
            stack.enter_context(common.local_lane_hold(lane=BENCH_LANE))
            return
        except Refused as e:
            say(f'기다린다 — {e}')
            time.sleep(HOLD_WAIT_SEC)


def bench(settings, flag, values):
    """판을 차례로 띄워 잰다 → 줄들. 값이 있으면 기준 · 값마다 · 기준이고 끝에 판 그대로 되돌린다."""
    base_label = settings.name or '(기본)'
    plan = [(base_label, settings)]
    if values:
        plan += [(f'{flag} {v}', varied(settings, flag, v)) for v in values] + [(base_label, settings)]
    code = CODE_SOURCE.read_text(encoding='utf-8')[:CODE_CHARS]
    long_text = LONG_SOURCE.read_text(encoding='utf-8')[:LONG_CHARS]
    rows = []
    try:
        for label, s in plan:
            say(f'[{label}] 띄운다')
            served = common.serve_settings(s)
            rows.append(measure(served.name, label, code, long_text))
    finally:
        if values:
            say(f'[{base_label}] 판 그대로 되돌린다')
            common.serve_settings(settings)
    return rows


def gb(value):
    return f'{value / common.GB:.2f}' if value is not None else '-'


def table(rows):
    """줄들 → 마크다운 표(글 줄들). 기준 판을 두 번 쟀으면 흔들림 폭을 표 아래에 붙인다."""
    out = ['| 판 | 글 쓰기 t/s 가운데 (최소–최대) | 초안 받아들임 | 긴 읽기 t/s (토큰) | 카드 전용 GB | 카드 공유 GB | 넘침 |',
           '|---|---|---|---|---|---|---|']
    for r in rows:
        card, accept = r['card'], r['accept']
        spill = '-' if card is None else ('넘침' if common.card_spilled(card.shared) else '아니오')
        out.append(f'| {r["label"]} | {r["median"]:.1f} ({r["min"]:.1f}–{r["max"]:.1f}) | {"-" if accept is None else f"{accept:.2f}"} | '
                   f'{r["read"] or 0:.0f} ({r["read_n"]}) | {gb(card and card.dedicated)} | {gb(card and card.shared)} | {spill} |')
    if len(rows) > 1:
        first, last = rows[0]['median'], rows[-1]['median']
        out += ['', f'기준 판 흔들림 — 가운데 값 {first:.1f} → {last:.1f} t/s (폭 {abs(first - last):.1f})']
    return out


def peak_context(root=None):
    """대화 기록에서 local 세션마다 가장 컸던 문맥(입력 + 캐시) → 표(글 줄들). 모델 이름으로 local 세션을 가른다(`CLOUD_MODEL_PREFIX`)."""
    root = Path(root or common.config_dir()) / 'projects'
    rows = []
    for path in glob.glob(os.path.join(glob.escape(str(root)), '*', '*.jsonl')):
        peak, model = 0, ''
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    message = json.loads(line).get('message')
                except (ValueError, AttributeError):
                    continue
                if not isinstance(message, dict) or message.get('role') != 'assistant':
                    continue
                name = str(message.get('model') or '')
                if not name or name.startswith((CLOUD_MODEL_PREFIX, MADE_MODEL_PREFIX)):
                    continue
                usage = message.get('usage') or {}
                size = sum(usage.get(k) or 0 for k in CONTEXT_KEYS)
                if size > peak:
                    peak, model = size, name
        if peak:
            rows.append((peak, model, path))
    rows.sort(reverse=True)
    out = [f'local 세션 {len(rows)} 개 — ' + ' · '.join(f'{m // 1000}K 넘은 것 {sum(r[0] >= m for r in rows)}' for m in PEAK_MARKS), '',
           '| 가장 큰 문맥 | 모델 | 기록 |', '|---|---|---|']
    out += [f'| {peak:,} | {model} | {path} |' for peak, model, path in rows[:PEAK_ROWS]]
    return out


def split_vary(argv):
    """`--vary <깃발> <값> …` 은 argparse 가 못 받는다(값이 `--` 로 연다) — 그 뒤를 떼어 (나머지 인자, 깃발, 값들)."""
    if VARY_FLAG not in argv:
        return argv, None, []
    at = argv.index(VARY_FLAG)
    rest = argv[at + 1:]
    if len(rest) < 2:
        raise Refused(f'{VARY_FLAG} 는 깃발 하나와 값 하나 이상을 받는다 — 예: {VARY_FLAG} --spec-draft-n-max 2 3 4')
    return argv[:at], rest[0], rest[1:]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split('\n\n', 1)[1])
    ap.add_argument('--server', metavar='NAME', help='잴 서버 판 — 로컬 모델 집의 server.<NAME>.conf. 안 주면 떠 있는 판, 안 떴으면 기본 판')
    ap.add_argument('--peak-context', action='store_true', help='서버를 안 재고 대화 기록에서 local 세션마다 가장 컸던 문맥만 센다')
    common.utf8_stdout()
    try:
        rest, flag, values = split_vary(sys.argv[1:] if argv is None else argv)
        a = ap.parse_args(rest)
        if a.peak_context:
            print('\n'.join(peak_context()))
            return 0
        with contextlib.ExitStack() as stack:
            hold_server(stack)
            rows = bench(base_settings(a.server), flag, values)
        print('\n'.join(table(rows)))
        return 0
    except Refused as e:
        say(f'못 쟀다 — {e}')
        return 4


if __name__ == '__main__':
    sys.exit(main())
