"""끝난 레인의 작업 트리를 본 사본에 거둔다 — 커밋은 하나씩 그대로 얹고 커밋 안 한 파일은 복사하며, 충돌한 커밋은 되물리고 본 사본도 바꾼 파일은 그대로 남겨 다음에 할 일을 대고, 레인의 인계 초안은 빼고 git 이 무시하는 파일은 이름을 대며, 남은 것이 없을 때만 트리와 가지를 걷는다.

    python harvest_worktree.py <트리> [--into <본 사본>] [--merge] [--dry-run] [--remove [--force]]

차례
  1. 트리의 출발점(본 사본 HEAD 와의 공통 조상)을 잡고, 본 사본이 그 사이 바꾼 파일을 센다 — 출발점 뒤의 커밋과 지금 작업 사본의 변경
  2. 레인이 커밋한 것 가운데 본 사본에 같은 고침이 아직 없는 커밋을 오래된 것부터 본 사본 HEAD 위에 하나씩 얹는다(`git cherry-pick`).
     못 얹은 커밋(충돌 · 본 사본의 커밋 안 한 변경과 겹침)은 그 얹기를 되물려 본 사본을 얹기 전 꼴로 두고, 거기서 멈춘다 — 종료 1.
     본 사본에 담아 둔(staged) 변경이 있으면 시작하지 않고 멈춘다 — 얹어 보지도 않은 커밋이라 `--force` 로도 안 걷는다.
     이미 든 고침은 「같다」로 둔다(두 번째 부름 · 손으로 얹은 뒤).
     레인의 병합 커밋이 합치며 따로 고친 것은 하나씩 얹기에 안 실린다 — 볼 명령을 대고 겹친 파일처럼 손에 남은 것으로 센다
     충돌이 다 생성기가 짓는 자리(뽑은 자리)에만 있으면 멈추지 않고 푼다 — 저장소 선언(`.githooks/gates.conf`)의 [drawn] 절이
     생성기를 댈 때만이다. 충돌한 덩어리를 본 사본 쪽으로 · 레인 쪽으로 각각 풀어 둘 다 그 생성기로 다시 그리고, 둘이 같으면(생성기가
     짓는 자리뿐이다) 본 사본 쪽을 다시 그린 판을 담아 `git cherry-pick --continue` 로 얹는다 — 본 사본의 커밋 훅이 돈다. 다르거나,
     생성기 · 그 검사가 지거나, 본 사본의 커밋 안 한 고침을 덮어야 하면 위처럼 되물리고 멈춘다. 다시 그리기는 담긴 판을 편 임시
     나무에서 돈다. 선언 꼴 —
         [drawn]
         redraw = <뽑은 자리를 다시 그리는 명령>
         check = <그 생성기의 검사 — 0 이 맞다>
     명령은 셸 없이 낱말로 갈라 저장소 뿌리에서 띄우고(따옴표는 셸처럼 · `#` 부터는 주석), 첫 낱말이 `python` 이면 이 손을 띄운 해석기로 띄운다
  3. 레인이 커밋 안 한 파일 — 레인의 인계 초안(`HANDOFF-<꼬리>.md` 꼴 · 본 사본에 없는 파일)은 안 옮기고 그렇다고 대며 손에 남은 것으로
     센다(커밋에 든 초안도 같다). 본 사본과 이미 같으면 「같다」로 두고, 겹치지 않으면 바이트 그대로 실행 비트까지 복사하고(레인이 지운
     것은 지운다) 해시로 같음을 본다. 겹친 파일은 손대지 않고 양쪽을 볼 명령을 댄다 — 어떻게 얹나는 사람의 판단이다.
     `--merge` 면 겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다(`git merge-file` — 출발점 판이 바탕). 충돌이
     난 파일은 표식을 남긴 채 손에 남긴다. 본 사본에 커밋 안 한 변경이 있는 파일과 더하기 · 지우기가 엇갈린 파일은 안 얹는다
     git 이 무시하는 파일(`.gitignore` 에 걸린 산출물)은 커밋에도 복사에도 안 실린다 — 본 사본에 없는 것을 대고 손에 남은 것으로 센다.
     도구가 다시 짓는 폴더(`CACHE_DIRS`)와 연결된 폴더 안은 안 본다. ⚠ 본 사본에 같은 이름이 있으면 내용이 달라도 대지 않는다
  4. 복사한 글 파일에서 충돌 표식(`<<<<<<<` 로 열리고 `=======` · `>>>>>>>` 가 따르는 것)을 찾는다
  5. `--remove` 면 못 얹은 커밋 · 겹침 · 어긋남 · 표식 · 안 실은 인계 초안 · 안 옮긴 무시 파일이 없을 때만 트리와 그 브랜치를 걷는다. 손으로
     얹거나 그 파일들을 본 뒤에는 `--force` 를 같이 준다 — 얹었는지 · 봤는지는 기계가 못 가른다. 잠긴 트리(레인이 도는 중)는 `--force` 로도 안 걷고 말한다.
     `--into` 없는 `--remove` 는 첫 worktree 에 얹을 레인 커밋이 다른 worktree 하나에 이미 다 들었으면 그 worktree 를 본 사본으로
     잡는다 — 다른 사본에 거둔 레인을 걷기만 하는 부름이다. 거두기의 끝 줄은 본 사본을 `--into` 로 박은 걷기 명령을 댄다
종료 — 0 다 거뒀다 · 1 손에 남은 것이 있다(못 얹은 커밋 · 겹침 · 인계 초안 · 무시 파일 · 해시 어긋남 · 충돌 표식 · 잠긴 트리) · 2 못 쟀다(트리가 아니다 ·
  git 이 졌다) · 4 부르는 법이 틀렸다
안 하는 것 — 레인 가지의 병합 커밋은 안 얹는다 · 본 사본을 밀지 않는다.
커밋은 커밋째 · 파일은 바이트 복사인 까닭 · 임시 커밋 없이 파일마다 합치는 까닭 · 뽑은 자리 충돌을 두 쪽 다 다시 그려 가르는 까닭은
references/DESIGN.md 「거두기」 가 든다.
"""
import argparse
import collections
import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

# 곁의 바탕은 제 폴더에서 싣는다 — 해석기를 `-I` 로 띄우면 스크립트의 폴더가 찾는 길에 저절로 안 든다
sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner_common as common   # noqa: E402 — git 에 줄 환경 · 하네스 트리 자리 · 표준 출력의 인코딩

MARK_OPEN, MARK_MID, MARK_CLOSE = '<<<<<<< ', '=======', '>>>>>>> '
TEXT_SCAN_MAX = 4 * 1024 * 1024   # 충돌 표식을 찾을 글 파일의 크기 한도 — 그보다 크면 안 본다고 말한다
HARNESS_TREES = '/'.join(common.HARNESS_TREES) + '/'   # 본 사본의 변경을 셀 때 뺀다(다른 레인의 트리다)
NUL = chr(0)
# 레인의 인계 초안 파일 이름 — 표지로 여는 글 파일만이다(`HANDOFF.md` · `HANDOFF-lane-3.md`). 이름 가운데 그 낱말이 든 코드 · 글은 산출물이다
DRAFT_RE = re.compile(re.escape(common.HANDOFF_MARK) + r'([-_. ].*)?\.(md|txt)')
# 도구가 언제든 다시 짓는 폴더 — 무시 파일을 셀 때 어느 깊이에서든 이름으로 뺀다
CACHE_DIRS = frozenset(('__pycache__', '.ruff_cache', '.pytest_cache', 'node_modules', 'graphify-out'))
EXEC_BIT = stat.S_IXUSR   # git 이 싣는 실행 비트는 임자 것 하나다
COMMIT_RE = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')   # 커밋 해시(SHA-1 · SHA-256)
MERGE_CONFLICTS_MAX = 127   # `git merge-file` 이 충돌 수로 내는 끝값 — 충돌 수는 127 에서 잘리고, 오류(-1)는 종료 값으로 255 가 된다
# 저장소 선언 — 게이트 씨앗이 저장소마다 읽는 자리다. 거두기는 그 가운데 생성기를 대는 절 하나만 읽는다(머리말 차례 2)
DECL = ('.githooks', 'gates.conf')
DECL_SECTION, DECL_KEYS = 'drawn', ('redraw', 'check')
Drawn = collections.namedtuple('Drawn', DECL_KEYS)   # 선언 [drawn] — 낱말로 가른 명령 둘
PYTHON_WORD = 'python'   # 선언의 명령이 이 낱말로 열리면 이 손의 해석기로 띄운다 — PATH 의 python 은 윈도 스토어 껍데기일 수 있다
REGULAR_MODES = ('100644', '100755')   # 다시 그려 풀 수 있는 파일 — 보통 파일(실행 비트는 세 판이 같아야 한다)
STAGES = (2, 1, 3)   # `git merge-file` 이 받는 차례 — 본 사본(2) · 바탕(1) · 레인(3)
SIDES = ('--ours', '--theirs')   # 충돌한 덩어리를 푸는 두 쪽 — 앞이 본 사본 쪽이고, 담는 것은 그쪽이다
CONFLICT_SHOWN = 3   # 못 얹은 까닭에 이름을 대는 파일의 수 — 그 위는 수로만 댄다


class GitFailed(Exception):
    pass


class Fence(Exception):
    """아무것도 만지기 전에 멈춘다 — 글이 그 까닭이다(종료 2)."""


def git_run(cwd, *args, quote=False, env=None, data=None, capture=True):
    """git 한 번 → 끝난 프로세스(종료 코드 · 바이트 출력). 훅이 물려준 저장소 변수는 걷고 `cwd` 에서 돈다. `quote` 면 파일 이름을
    그대로 낸다(`core.quotePath=false`). `env` 는 더할 변수 · `data` 는 표준 입력 바이트 · `capture` 가 거짓이면 출력을 그대로 흘린다."""
    return subprocess.run(['git', *(['-c', 'core.quotePath=false'] if quote else []), '-C', str(cwd), *args], capture_output=capture,
                          input=data, env={**common.git_env(), **(env or {})})


def git_bytes(cwd, *args, quote=False, env=None, data=None):
    """git 의 답을 바이트 그대로 — 파일 내용(`show <판>:<경로>`)을 줄끝째 옮길 때. 지면 GitFailed."""
    p = git_run(cwd, *args, quote=quote, env=env, data=data)
    if p.returncode != 0:
        raise GitFailed(f'git {" ".join(args)} → {p.returncode}: {p.stderr.decode("utf-8", "replace").strip()}')
    return p.stdout


def git(cwd, *args, env=None, data=None):
    """git 의 답을 글로(파일 이름은 그대로). 지면 GitFailed."""
    return git_bytes(cwd, *args, quote=True, env=env, data=data).decode('utf-8', 'replace')


def merge_one(main, base, path, src, dst):
    """겹친 파일 하나를 3-way 로 얹는다 — 바탕은 출발점 판. 충돌 수를 낸다(0 이면 깨끗하다). 안 얹었으면 그 까닭(글)을 낸다."""
    if git_run(main, 'diff', '--quiet', 'HEAD', '--', path).returncode != 0:
        return '본 사본에 커밋 안 한 변경이 있다 — 합치다 틀리면 되돌릴 데가 없다'
    with tempfile.TemporaryDirectory() as d:
        b = Path(d) / 'base'
        b.write_bytes(git_bytes(main, 'show', f'{base}:{path}'))
        p = git_run(main, 'merge-file', '-L', 'main', '-L', f'base {base[:7]}', '-L', 'lane', str(dst), str(b), str(src))
    # 그 위(바이너리 파일 같은 오류)는 충돌이 아니라 진 것이다 — 충돌로 세면 없는 표식을 갈라 얹으라고 말한다
    if not 0 <= p.returncode <= MERGE_CONFLICTS_MAX:
        return f'git merge-file 이 졌다 — {p.stderr.decode("utf-8", "replace").strip()}'
    return p.returncode


def zsplit(out):
    return [s for s in out.split(NUL) if s]


def worktree_changes(repo):
    """작업 사본의 변경 — {경로: 'A' | 'M' | 'D'}. 이름을 바꾼 것은 옛 자리 D · 새 자리 A. 추적 안 하는 폴더는 `경로/` 로 온다."""
    items = zsplit(git(repo, 'status', '--porcelain=v1', '-z', '--untracked-files=all'))
    out, i = {}, 0
    while i < len(items):
        xy, path = items[i][:2], items[i][3:]
        i += 1
        if xy[0] in 'RC':          # -z 꼴은 새 경로 다음 항목이 옛 경로다
            old = items[i]
            i += 1
            if xy[0] == 'R':
                out[old] = 'D'
            out[path] = 'A'
            continue
        if xy == '??' or 'A' in xy:
            out[path] = 'A'
        elif 'D' in xy:
            out[path] = 'D'
        else:
            out[path] = 'M'
    return out


def lane_commits(main, main_head, tree_head):
    """레인이 커밋했고 본 사본에 같은 고침이 아직 없는 커밋 — [(커밋, `<짧은 해시> <제목>`)] 오래된 것부터, 제목까지 한 번에 받는다.
    패치가 같은 커밋(앞서 얹은 것)과 병합 커밋은 뺀다."""
    # 사용자 설정의 서명 보기(`log.showSignature`)가 서면 서명 줄이 목록에 섞인다 — 끄고, 해시로 열지 않는 줄은 건너뛴다
    out = git(main, '-c', 'log.showSignature=false', 'log', '--reverse', '--no-merges', '--cherry-pick', '--right-only',
              '--format=%H %h %s', f'{main_head}...{tree_head}')
    rows = [line.split(' ', 1) for line in out.splitlines()]
    return [(row[0], row[1].rstrip()) for row in rows if len(row) == 2 and COMMIT_RE.fullmatch(row[0])]


def lane_merges(main, main_head, tree_head):
    """레인의 병합 커밋 가운데 저절로 합친 것과 다르게 고친 것(충돌 풀이 · 덧붙인 고침) — [(커밋, `<짧은 해시> <제목>`)]. 하나씩 얹기는 이것을 못 옮긴다."""
    out = git(main, '-c', 'log.showSignature=false', 'log', '--reverse', '--merges', '--right-only', '--format=%H %h %s', f'{main_head}...{tree_head}')
    rows = [tuple(line.split(' ', 1)) for line in out.splitlines() if COMMIT_RE.fullmatch(line.split(' ', 1)[0])]
    return [row for row in rows if git(main, 'show', '--remerge-diff', '--format=', row[0]).strip()]


def is_draft(main, path):
    """레인의 인계 초안인가 — 이름이 초안 꼴(`DRAFT_RE`)이고 본 사본 HEAD 에 없는 파일이다. 레인이 창이 차기 전에 트리에 남긴 앎이라 본
    사본의 몫이 아니다. 본 사본이 이미 든 같은 이름은 초안이 아니다. 안 실은 초안은 손에 남은 것으로 센다(`left_drafts`)."""
    return DRAFT_RE.fullmatch(Path(path).name) is not None and git_run(main, 'cat-file', '-e', f'HEAD:{path}').returncode != 0


def left_drafts(seat, lane):
    """본 사본에 안 실은 인계 초안들 — 레인의 커밋이나 작업 변경(`lane`)에 들고 트리에 아직 있는 것. 트리를 걷으면 함께 사라진다."""
    main, tree = seat['main'], seat['tree']
    committed = zsplit(git(main, 'diff', '--name-only', '--no-renames', '-z', seat['base'], seat['tree_head']))
    return sorted(p for p in {*committed, *lane} if is_draft(main, p) and (tree / p).is_file())


def files_under(top, tree):
    """폴더 `top` 아래 파일들의 트리 경로 — `CACHE_DIRS` 와 연결된 폴더에는 안 들어간다. 못 연 폴더는 `경로/` 로 든다(그 안을 못 봤다)."""
    found = []
    for at, dirs, files in os.walk(top, onerror=lambda e: found.append(Path(e.filename).relative_to(tree).as_posix() + '/')):
        dirs[:] = [d for d in dirs if d not in CACHE_DIRS and not is_link(os.path.join(at, d))]
        found.extend((Path(at) / f).relative_to(tree).as_posix() for f in files)
    return found


def left_ignored(seat):
    """git 이 무시해 커밋에도 복사에도 안 실리는 레인의 파일 가운데 본 사본에 없는 것 — {git 이 댄 자리(파일 · `폴더/`): [파일들]}. 트리를
    걷으면 함께 사라진다. git 에는 무시 규칙에 걸린 자리만 묻는다 — 파일까지 풀게 하면 연결된 `node_modules` 를 따라 들어간다."""
    main, tree, left = seat['main'], seat['tree'], {}
    for item in zsplit(git(tree, 'status', '--porcelain=v1', '-z', '--ignored=matching', '--untracked-files=all')):
        place = item[3:]
        if not item.startswith('!! ') or CACHE_DIRS & set(place.split('/')) or is_link(tree / place):
            continue
        files = files_under(tree / place, tree) if place.endswith('/') else [place]
        absent = [f for f in files if f.endswith('/') or not (main / f).exists()]
        if absent:
            left[place] = absent
    return left


def held_words(held):
    """손에 남긴 갈래들(`held` — {갈래 이름: 이름들})을 한 구절로 — 빈 갈래는 뺀다."""
    return ' · '.join(f'{kind} {named(names)}' for kind, names in held.items() if names)


def drafts_of(main, commit):
    """커밋이 고친 파일 가운데 레인의 인계 초안(`is_draft`) → (초안들, 고친 파일 전부)."""
    names = git(main, 'diff-tree', '--no-commit-id', '--name-only', '-r', '--root', commit).splitlines()
    return [n for n in names if is_draft(main, n)], names


def has_staged(main):
    """본 사본에 담아 둔(staged) 변경이 있나."""
    return git_run(main, 'diff', '--cached', '--quiet').returncode != 0


def carry_without(main, commit, drafts, subject, tell):
    """초안과 섞인 레인 커밋을 초안을 뺀 채 얹는다 — ('carried' | 'same' | 'stuck', 까닭). 얹기를 커밋 없이 연 뒤 초안 자리를 색인 ·
    작업 사본에서 걷고(초안이 앞 커밋에 있어 본 사본에 없으면 그 자리의 충돌도 이것으로 풀린다) 남은 충돌이 없으면 같은 메시지로
    커밋한다 — 본 사본의 커밋 훅이 돈다. 다른 충돌이 남으면 되물려 얹기 전 꼴로 둔다. 본 사본에 담아 둔 변경이 있으면 시작하지 않는다 —
    여느 `git cherry-pick` 은 스스로 거절하지만 `--no-commit` 은 안 거절해, 부모의 고침이 레인 커밋에 섞이거나 되물릴 때 지워진다."""
    if has_staged(main):
        return 'stuck', '본 사본에 담아 둔(staged) 변경이 있다'
    p = git_run(main, 'cherry-pick', '--no-commit', commit)
    why = (p.stderr or p.stdout).decode('utf-8', 'replace').strip().splitlines()
    why = why[0] if why else 'git cherry-pick 이 졌다'
    if p.returncode != 0 and not git(main, 'ls-files', '-u').strip():
        return 'stuck', why   # 시작도 못 했다(본 사본의 커밋 안 한 변경과 겹침 따위) — 색인은 그대로다
    for path in drafts:
        git_run(main, 'rm', '-q', '-f', '--ignore-unmatch', '--', path)
    if git(main, 'ls-files', '-u').strip():
        aborted = git_run(main, 'cherry-pick', '--abort').returncode == 0 or git_run(main, 'reset', '-q', '--merge').returncode == 0
        return 'stuck', why + ('' if aborted else ' · 되물리지 못했다')
    git_run(main, 'cherry-pick', '--quit')
    if git_run(main, 'diff', '--cached', '--quiet').returncode == 0:
        return 'same', ''
    tell(('draft-cut', subject, named(drafts)))
    if git_run(main, 'commit', '-q', '-C', commit, capture=False).returncode == 0:
        return 'carried', ''
    git_run(main, 'reset', '-q', '--merge')
    return 'stuck', 'git commit 이 졌다(본 사본의 커밋 훅이 막았나 — 위 출력)'


def drawn_decl(main):
    """본 사본의 선언에서 생성기를 대는 절 → (Drawn | None, 못 쓴 까닭). 선언이나 절이 없으면 (None, ''). 줄은 게이트 러너가 선언을
    읽는 꼴로 읽는다 — `#` 부터 줄 끝은 주석 · 앞뒤 빈칸은 걷는다 · 절 안의 줄은 `열쇠 = 값`."""
    path = main.joinpath(*DECL)
    try:
        lines = path.read_text(encoding='utf-8-sig').splitlines()
    except FileNotFoundError:
        return None, ''
    except (OSError, UnicodeDecodeError) as e:
        return None, f'{path} 를 못 읽었다 — {e}'
    found, inside, vals = False, False, {}
    for raw in lines:
        line = raw.split('#', 1)[0].strip()
        if line.startswith('[') and line.endswith(']'):
            inside = line[1:-1].strip() == DECL_SECTION
            found = found or inside
        elif inside and line:
            key, eq, val = line.partition('=')
            if not eq:
                return None, f'[{DECL_SECTION}] 의 줄이 `열쇠 = 명령` 꼴이 아니다: {line}'
            vals[key.strip()] = val.strip()
    if not found:
        return None, ''
    missing = [k for k in DECL_KEYS if not vals.get(k)]
    if missing:
        return None, f'[{DECL_SECTION}] 에 {" · ".join(missing)} 가 없다'
    try:
        return Drawn(*(shlex.split(vals[k]) for k in DECL_KEYS)), ''
    except ValueError as e:
        return None, f'[{DECL_SECTION}] 의 명령을 낱말로 못 갈랐다 — {e}'


def run_declared(argv, cwd):
    """선언의 명령 하나를 셸 없이 `cwd` 에서 띄운다 → (종료 값, 까닭에 붙일 끝 줄 — ` — <줄>` 꼴이거나 빈 글자). 못 띄웠으면
    (None, 그 까닭)."""
    argv = [sys.executable, *argv[1:]] if argv[0] == PYTHON_WORD else argv
    try:
        p = subprocess.run(argv, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, env=common.git_env())
    except OSError as e:
        return None, f' — {e}'
    tail = (p.stderr.strip() or p.stdout.strip()).decode('utf-8', 'replace').splitlines()
    return p.returncode, (f' — {tail[-1]}' if tail else '')


def named(paths):
    """까닭에 댈 파일 이름 — 앞의 몇과 나머지 수."""
    paths = sorted(paths)
    more = len(paths) - CONFLICT_SHOWN
    return ' · '.join(paths[:CONFLICT_SHOWN]) + (f' 외 {more}' if more > 0 else '')


def unmerged(main):
    """얹기 도중 못 합친 파일 → {경로: {단: (모드, 해시)}} — 단 1 바탕 · 2 본 사본 · 3 레인."""
    out = {}
    for item in zsplit(git(main, 'ls-files', '-u', '-z')):
        meta, path = item.split('\t', 1)
        mode, obj, stage = meta.split()
        out.setdefault(path, {})[int(stage)] = (mode, obj)
    return out


def side_trees(main, conflicts, work):
    """충돌한 파일마다 본 사본 쪽 · 레인 쪽으로 푼 두 나무 → (본 쪽 나무, 레인 쪽 나무) · 못 풀면 그 까닭(글). 푸는 것은 충돌한
    덩어리뿐이라 깨끗이 합쳐진 레인의 고침은 두 나무에 다 든다(`git merge-file --ours` · `--theirs`). 나무는 본 사본 색인의 사본에
    지어 본 사본의 색인은 안 건드린다 — 푼 파일의 객체만 본 사본 저장소에 쓴다."""
    feeds = {side: [] for side in SIDES}
    for path, stages in sorted(conflicts.items()):
        modes = {stages[st][0] for st in stages}
        if set(stages) != set(STAGES) or len(modes) != 1 or not modes <= set(REGULAR_MODES):
            return f'{path} — 양쪽이 고치기만 한 보통 파일이 아니다(더하기 · 지우기 · 이름 바꿈 · 모드가 엇갈렸다)'
        files = []
        for st in STAGES:
            f = work / f'stage{st}'
            f.write_bytes(git_bytes(main, 'cat-file', 'blob', stages[st][1]))
            files.append(str(f))
        mode = stages[2][0]
        for side in SIDES:
            p = git_run(main, 'merge-file', '-p', side, *files)
            if p.returncode != 0:
                return f'{path} — git merge-file {side} 가 졌다: {p.stderr.decode("utf-8", "replace").strip()}'
            obj = git(main, 'hash-object', '-w', '--no-filters', '--stdin', data=p.stdout).strip()
            feeds[side].append(f'{mode} {obj} 0\t{path}\n')
    index = git(main, 'rev-parse', '--path-format=absolute', '--git-path', 'index').strip()
    trees = []
    for side in SIDES:
        side_index = work / f'index{side}'
        shutil.copyfile(index, side_index)
        env = {'GIT_INDEX_FILE': str(side_index)}
        # 0 단 항목은 그 경로의 못 합친 단들을 갈아 낸다 — 남은 단이 있으면 write-tree 가 진다
        git(main, 'update-index', '--index-info', env=env, data=''.join(feeds[side]).encode('utf-8'))
        trees.append(git(main, 'write-tree', env=env).strip())
    return tuple(trees)


def scratch_repo(main, work):
    """본 사본의 객체를 빌려 쓰는 빈 저장소를 `work` 아래 세운다 → 그 자리. 줄끝이 본 사본과 같게 펴지도록 그 줄끝 설정과 저장소의
    exclude · attributes 를 옮긴다 — 다시 그린 파일을 바이트째 본 사본에 옮긴다."""
    tree = work / 'tree'
    git(work, 'init', '-q', str(tree))
    objects = git(main, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').strip()
    # 바이트로 쓴다 — 글로 쓰면 윈도에서 줄끝이 CRLF 가 되어 git 이 그 자리를 `objects\r` 로 읽는다
    (tree / '.git' / 'objects' / 'info' / 'alternates').write_bytes((objects + '\n').encode('utf-8'))
    for key in ('core.autocrlf', 'core.eol'):
        got = git_run(main, 'config', '--local', '--get', key)
        if got.returncode == 0:
            git(tree, 'config', key, got.stdout.decode('utf-8', 'replace').strip())
    info = Path(git(main, 'rev-parse', '--path-format=absolute', '--git-path', 'info').strip())
    for name in ('exclude', 'attributes'):
        if (info / name).is_file():
            shutil.copyfile(info / name, tree / '.git' / 'info' / name)
    return tree


def redrawn_state(tree, git_tree, redraw):
    """임시 나무를 그 나무로 펴고 생성기를 돌린다 → (생성기가 고치거나 새로 둔 파일 집합, '') · 지거나 지웠으면 (None, 까닭)."""
    git(tree, 'read-tree', '--reset', '-u', git_tree)
    # 무시되는 파일(생성기가 띄운 해석기의 캐시)은 둔다 — 견주기에 안 들고, 지우면 다음 판이 처음부터 다시 짓느라 느리다
    git(tree, 'clean', '-fdq')
    rc, last = run_declared(redraw, tree)
    if rc != 0:
        return None, f'생성기({shlex.join(redraw)})가 {rc} 로 끝났다{last}'
    deleted = set(zsplit(git(tree, 'diff', '--name-only', '--no-renames', '--diff-filter=D', '-z')))
    if deleted:
        return None, f'생성기가 파일을 지웠다 — {named(deleted)}'
    changed = set(zsplit(git(tree, 'diff', '--name-only', '--no-renames', '-z')))
    return changed | set(zsplit(git(tree, 'ls-files', '-o', '--exclude-standard', '-z'))), ''


def untouched_in_main(main, path):
    """본 사본의 작업 사본에서 그 파일을 덮어도 잃는 것이 없나 — 색인과 같은 추적 파일이거나, 추적 안 하는 자리에 아무것도 없다."""
    if git_run(main, '--literal-pathspecs', 'ls-files', '--error-unmatch', '--', path).returncode == 0:
        return git_run(main, '--literal-pathspecs', 'diff', '--quiet', '--', path).returncode == 0
    return not (main / path).exists()


def settle(main, drawn):
    """생성기가 짓는 자리만 부딪친 얹기를 본 사본 쪽으로 풀고 다시 그려 담는다 → (담은 파일들, '') · 못 풀면 ([], 까닭) — 그때 본
    사본은 얹기가 멈춘 꼴 그대로다. 가름은 두 쪽을 다 다시 그려 견주는 것이다 — 같으면 충돌은 생성기가 짓는 자리뿐이다. 다시
    그리기 · 검사는 임시 나무에서 돌고, 본 사본에는 담을 파일만 쓴다."""
    conflicts = unmerged(main)
    with tempfile.TemporaryDirectory(prefix='harvest-drawn-') as d:
        work = Path(d)
        trees = side_trees(main, conflicts, work)
        if isinstance(trees, str):
            return [], trees
        # 레인 쪽을 먼저 그린다 — 본 사본 쪽을 뒤에 그려 두면 임시 나무가 곧 담을 판이다
        tree, states = scratch_repo(main, work), []
        for git_tree in reversed(trees):
            changed, why = redrawn_state(tree, git_tree, drawn.redraw)
            if changed is None:
                return [], why
            states.append((changed, {p: (tree / p).read_bytes() for p in changed | set(conflicts)}))
        (theirs_set, theirs_bytes), (ours_set, ours_bytes) = states
        if theirs_set - set(conflicts) != ours_set - set(conflicts) or theirs_bytes != ours_bytes:
            differ = ((theirs_set ^ ours_set) - set(conflicts)) | {p for p in theirs_bytes.keys() & ours_bytes.keys()
                                                                   if theirs_bytes[p] != ours_bytes[p]}
            return [], f'두 쪽을 다시 그려도 다르다(생성기가 짓는 자리 밖에도 충돌이 있다) — {named(differ)}'
        rc, last = run_declared(drawn.check, tree)
        if rc != 0:
            return [], f'검사({shlex.join(drawn.check)})가 {rc} 로 끝났다{last}'
        paths = sorted(ours_set | set(conflicts))
        marked = [p for p in paths if marker_lines(tree / p)]
        if marked:
            return [], f'다시 그린 판에 충돌 표식이 남았다 — {named(marked)}'
        kept = [p for p in paths if p not in conflicts and not untouched_in_main(main, p)]
        if kept:
            return [], f'본 사본에 커밋 안 한 고침이 있어 다시 그린 판을 못 쓴다 — {named(kept)}'
        for p in paths:
            (main / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(tree / p, main / p)
    git(main, '--literal-pathspecs', 'add', '--', *paths)
    return paths, ''


def carry(main, commit, subject, drawn, tell):
    """레인 커밋 하나를 본 사본 HEAD 위에 얹는다 — ('carried' | 'redrawn' | 'same' | 'stuck', 까닭). 못 얹은 얹기는 되물려 본 사본을
    얹기 전 꼴로 둔다. 'same' 은 얹어 보니 빈 커밋인 것 — 그 고침이 본 사본에 이미 들었다. 'redrawn' 은 생성기가 짓는 자리의 충돌을
    풀고 본 사본의 커밋 훅을 지나 얹은 것이다 — 견주기 앞과 커밋 앞에 `tell` 로 한 줄씩 말한다(둘 다 오래 걸리고 훅의 출력이 그 뒤에
    흐른다)."""
    p = git_run(main, 'cherry-pick', commit)
    if p.returncode == 0:
        return 'carried', ''
    why = (p.stderr or p.stdout).decode('utf-8', 'replace').strip().splitlines()
    why = why[0] if why else 'git cherry-pick 이 졌다'
    # 되물리는 것은 이 부름이 연 얹기뿐이다 — 본 사본이 다른 얹기 도중이라 시작도 못 했으면 그것은 남의 일이다
    head = git_run(main, 'rev-parse', '-q', '--verify', 'CHERRY_PICK_HEAD')
    if head.returncode != 0 or head.stdout.decode().strip() != commit:
        return 'stuck', why
    staged = git_run(main, 'diff', '--cached', '--quiet').returncode != 0
    empty = not staged and not git(main, 'ls-files', '-u').strip()
    if not empty and drawn:
        tell(('settling', subject, ''))
        try:
            paths, reason = settle(main, drawn)
        except (GitFailed, OSError) as e:   # 다시 그리다 지면 아래에서 되물린다 — 본 사본을 얹기 도중으로 두지 않는다
            paths, reason = [], f'다시 그리다 졌다 — {e}'
        if paths and git_run(main, 'diff', '--cached', '--quiet').returncode == 0:
            empty = True   # 다시 그려 보니 본 사본 HEAD 와 같다 — 그 고침이 이미 들었다
        elif paths:
            tell(('redrawing', subject, named(paths)))
            if git_run(main, 'cherry-pick', '--continue', env={'GIT_EDITOR': 'true'}, capture=False).returncode == 0:
                return 'redrawn', ''
            reason = 'git cherry-pick --continue 가 졌다(본 사본의 커밋 훅이 막았나 — 위 출력)'
        if reason:
            why = f'{why} · 다시 그려 풀지 않았다 — {reason}'
    git(main, 'cherry-pick', '--abort')
    return ('same', '') if empty else ('stuck', why)


def worktree_blocks(repo):
    """저장소의 worktree 목록 → 항목마다 줄들(첫 항목이 본 사본이고, 항목의 첫 줄은 `worktree <경로>`)."""
    return [block.splitlines() for block in git(repo, 'worktree', 'list', '--porcelain').strip().split('\n\n')]


def entry_of(blocks, tree):
    """worktree 목록에서 이 트리의 항목(줄들) — 없으면 None."""
    want = os.path.normcase(os.path.realpath(tree))
    for lines in blocks:
        if lines and lines[0].startswith('worktree ') and os.path.normcase(os.path.realpath(lines[0][9:])) == want:
            return lines
    return None


def same_exec(src, dst):
    """두 파일의 실행 비트가 같나 — 윈도에는 실행 비트가 없어 늘 같다."""
    return os.name == 'nt' or not (src.stat().st_mode ^ dst.stat().st_mode) & EXEC_BIT


def copy_exec(src, dst):
    """`src` 의 실행 비트를 `dst` 에 옮긴다 — 켤 때는 읽을 수 있는 자리(임자 · 묶음 · 남)에만 켠다. 다른 권한은 그대로 둔다."""
    if not same_exec(src, dst):
        mode = stat.S_IMODE(dst.stat().st_mode)
        dst.chmod(mode | (mode & 0o444) >> 2 if src.stat().st_mode & EXEC_BIT else mode & ~0o111)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def marker_lines(path):
    """충돌 표식이 선 줄 번호들 — `<<<<<<<` 로 여는 줄이 없으면 빈 목록(`=======` 홀로는 제목 밑줄일 수 있다). 글이 아니거나 크면 None."""
    if path.stat().st_size > TEXT_SCAN_MAX:
        return None
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except (UnicodeDecodeError, OSError):
        return None
    if not any(line.startswith(MARK_OPEN) for line in lines):
        return []
    return [n for n, line in enumerate(lines, 1) if line.startswith((MARK_OPEN, MARK_CLOSE)) or line == MARK_MID]


def moved_in_main(main, base, head):
    """본 사본이 출발점 뒤에 바꾼 것 — (파일 집합, 추적 안 하는 폴더 접두사들). 이름을 바꾼 것은 옛 자리 · 새 자리 둘 다 든다 —
    `--name-only` 는 이름 바꿈을 새 자리 하나로 접어, 레인이 옛 자리를 고쳤으면 본 사본이 치운 파일을 되살린다."""
    files = set(zsplit(git(main, 'diff', '--name-only', '--no-renames', '-z', base, head)))
    dirs = []
    for path in worktree_changes(main):
        if path.startswith(HARNESS_TREES):
            continue
        if path.endswith('/'):
            dirs.append(path)
        else:
            files.add(path)
    return files, dirs


# ── 말 ── 걸음마다 낸 상태 한 줄을 사람에게 하는 말로. 열쇠는 상태 낱말이고 칸은 `{path}` · `{detail}` · `{tag}`(dry-run 머리)다
SAY = {
    'dry-carry': '{tag}커밋 얹음  {path}', 'carried': '커밋 얹음  {path}', 'same-commit': '같다  {path} (본 사본에 이미 든 고침이다)',
    'stuck': '✗ 커밋 못 얹음  {path} — {detail}',
    'merge-own': '⚠ 병합 커밋이 따로 고친 것은 안 얹힌다  {path} — 보고 손으로 얹는다: git -C "{main}" show --remerge-diff {detail}',
    'draft': '안 얹음  {path} (레인의 인계 초안만 든 커밋이다 — 인계는 러너가 레인 보고로 다음 대화에 싣는다)',
    'draft-file': '안 옮김  {path} (레인의 인계 초안이다 — 인계는 러너가 레인 보고로 다음 대화에 싣는다)',
    'ignored': '안 옮김  {path} (git 이 무시하는 파일이라 커밋에도 복사에도 안 실린다 — 본 사본에 없다{detail})',
    'draft-cut': '· 초안을 빼고 얹는다  {path} — 뺀 것: {detail}. 본 사본의 커밋 훅을 지나 얹는다',
    'settling': '· 충돌  {path} — 생성기가 짓는 자리뿐인지 두 쪽을 다시 그려 견준다(선언 [drawn] · 생성기를 세 번 돌린다)',
    'redrawing': '· 충돌이 생성기가 짓는 자리에만 있다  {path} — 본 사본 쪽을 두고 다시 그렸다({detail}). 본 사본의 커밋 훅을 지나 얹는다',
    'redrawn': '커밋 얹음  {path} (생성기가 짓는 자리의 충돌을 다시 그려 풀었다)',
    'decl-unused': '· 선언 [drawn] 을 안 쓴다 — {detail} (충돌한 커밋은 다시 그리지 않고 멈춘다)',
    'gone': '같다  {path} (이미 없다)', 'same-file': '같다  {path} (이미 거뒀다)',
    'overlap': '겹침  {path} — 본 사본도 그 사이 바꿨다. 레인 판: git -C "{tree}" diff {base} -- "{path}" · 본 판: git -C "{main}" diff {base} -- "{path}"',
    'deleted': '{tag}지움  {path}', 'not-file': '✗ 못 잼  {path} — 트리에 보통 파일로 없다(서브모듈 · 링크?)', 'dry-copy': '{tag}복사  {path}',
    'copied': '복사  {path}  =', 'copied-differs': '복사  {path}  ≠ 해시가 다르다',
    'merge-shape': '겹침 그대로  {path} — 양쪽이 고치기만 한 파일만 합친다(더하기 · 지우기가 엇갈렸다)', 'dry-merge': '{tag}합침  {path}',
    'merge-refused': '겹침 그대로  {path} — {detail}', 'merge-conflict': '⚠ 합침 · 충돌 {detail}  {path} — 표식을 갈라 얹는다',
    'merged': '합침  {path}',
    'markers-unread': '· 충돌 표식을 안 봤다  {path} (글이 아니거나 크다)', 'markers': '⚠ 충돌 표식  {path}:{detail}',
    'dry-remove': '(dry-run) 걷기는 안 한다', 'blocked': '걷지 않는다 — 손에 남은 것이 {detail} 이다',
    'blocked-overlaps': '걷지 않는다 — 손에 남은 것이 {detail} 이다 (겹친 파일을 손으로 얹었으면 --force)',
    'blocked-held': '걷지 않는다 — 손에 남은 것이 {detail} 이다 ({path} — 다 봤고 겹친 파일도 손으로 얹었으면 --force)',
    'forced-stuck': '못 얹은 커밋 {detail} 은 손으로 얹은 것으로 보고 걷는다(--force)',
    'forced-overlaps': '겹침 {detail} 은 손으로 얹은 것으로 보고 걷는다(--force)',
    'forced-held': '{path} — 다 본 것으로 보고 트리와 함께 걷는다(--force)',
    'locked': '걷지 않는다 — 트리가 잠겨 있다(레인이 아직 도는가). 끝났으면: git -C "{main}" worktree unlock "{tree}"',
    'not-listed': '✗ 본 사본의 worktree 목록에 이 트리가 없다 — 손으로 본다: git -C "{main}" worktree list',
    'removed': '걷음  {tree}', 'branch-kept': '브랜치 {path} 는 다른 트리가 쓰고 있어 둔다', 'branch-removed': '브랜치 {path} 걷음',
}
# 손에 남는 것으로 세는 상태 — 겹침은 따로(`--force` 가 걷는다), 걷기에서 멈춘 것은 그 이름으로 남는다
PENDING_WORDS = ('not-file', 'copied-differs', 'merge-conflict', 'markers')
TAKE_DOWN_LEFT = {'locked': '잠긴 트리', 'not-listed': 'worktree 목록'}
COPIED_WORDS = ('copied', 'copied-differs', 'merged')
MERGED_WORDS = ('merged', 'merge-conflict')

DRY_TAG = '(dry-run) '


def carryable(main, main_head, tree_head):
    """본 사본에 얹을 레인 커밋을 가른다 → (얹을 커밋들, 인계 초안만 든 커밋들) — 둘 다 `lane_commits` 꼴이다."""
    todo, drafts = lane_commits(main, main_head, tree_head), []
    for commit in todo:
        cut, names = drafts_of(main, commit[0])
        if cut and len(cut) == len(names):
            drafts.append(commit)
    return [c for c in todo if c not in drafts], drafts


def harvested_into(blocks, entry, main, tree_head):
    """기본 본 사본(첫 worktree)에 얹을 레인 커밋이 다른 worktree 하나에 이미 다 들었으면 그 worktree 의 자리 — 아니면 None.
    `--into` 로 다른 사본에 거둔 레인을 `--into` 없이 걷을 때다. 그대로 두면 거둔 커밋이 첫 worktree 에 한 번 더 얹혀 해시만 다른
    같은 고침이 서고, 다음 빨리감기가 막힌다. 「들었다」는 둘 가운데 하나다 — 커밋마다 같은 패치가 있다(`git log --cherry-pick`) ·
    레인이 고친 파일(인계 초안은 뺀다)이 그 worktree HEAD 에서 레인 끝과 같다. 뒤의 것은 초안을 빼고 얹어 패치가 달라진 커밋을
    알아본다. 레인 끝 위에 선 worktree(레인 위에 띄운 레인)는 고르지 않는다 — 거둔 사본이 아니라 그 레인을 이어 짓는 트리다."""
    head = git(main, 'rev-parse', 'HEAD').strip()
    if not carryable(main, head, tree_head)[0]:
        return None
    base = git(main, 'merge-base', head, tree_head).strip()
    paths = [p for p in zsplit(git(main, 'diff', '--name-only', '--no-renames', '-z', base, tree_head)) if not is_draft(main, p)]
    for lines in blocks[1:]:
        if lines is entry or not lines or any(line == 'bare' or line.startswith('prunable') for line in lines):
            continue
        heads = [line[len('HEAD '):] for line in lines if line.startswith('HEAD ')]
        place = Path(lines[0][len('worktree '):])
        # 레인 끝과 같은 HEAD 는 고른다 — 같은 초 안에 얹으면 얹은 커밋의 해시가 레인 커밋과 같아진다
        if not heads or not place.is_dir() or (heads[0] != tree_head and git_run(
                main, 'merge-base', '--is-ancestor', tree_head, heads[0]).returncode == 0):
            continue
        if not carryable(main, heads[0], tree_head)[0] or (paths and git_run(
                main, '--literal-pathspecs', 'diff', '--quiet', heads[0], tree_head, '--', *paths).returncode == 0):
            return place.resolve()
    return None


def grasp(a):
    """트리 · 본 사본 · 출발점을 잡는다 → 자리 사전(tree · main · tree_head · main_head · base · branch · ahead · first).
    아무것도 만지기 전의 울타리 셋 — 트리가 저장소 뿌리가 아니거나, 본 사본과 같거나, 본 사본의 worktree 목록에 없으면 Fence. 목록에
    없으면 본 사본을 잘못 가린 것이라(훅이 물려준 변수 · 다른 저장소의 트리) 복사가 엉뚱한 저장소를 고친다. worktree 목록은 한 판에
    한 번 읽는다. `--into` 없는 `--remove` 는 레인을 이미 거둔 다른 worktree(`harvested_into`)가 있으면 그것을 본 사본으로 잡고,
    비껴 간 첫 worktree 를 `first` 에 둔다(아니면 None)."""
    tree = Path(a.tree).resolve()
    try:
        top = Path(git(tree, 'rev-parse', '--show-toplevel').strip()).resolve()
    except GitFailed as e:
        raise Fence(f'트리가 아니다 — {e}') from e
    if os.path.normcase(str(top)) != os.path.normcase(str(tree)):
        raise Fence(f'저장소 뿌리가 아니다 — {tree} (뿌리는 {top})')
    blocks = None if a.into else worktree_blocks(tree)
    main = Path(a.into).resolve() if a.into else Path(blocks[0][0][len('worktree '):]).resolve()
    if os.path.normcase(str(main)) == os.path.normcase(str(tree)):
        raise Fence('본 사본과 트리가 같다 — 거둘 것이 없다')
    blocks = blocks or worktree_blocks(main)
    entry = entry_of(blocks, tree)
    if entry is None:
        raise Fence(f'본 사본 {main} 의 worktree 목록에 이 트리가 없다 — 거두지 않는다. 본 사본이 맞으면 --into 로 대고, 다른 저장소의 트리면 이 스크립트의 일이 아니다')
    tree_head = git(tree, 'rev-parse', 'HEAD').strip()
    first = None
    if a.remove and not a.into:
        elsewhere = harvested_into(blocks, entry, main, tree_head)
        if elsewhere is not None:
            first, main = main, elsewhere
    main_head = git(main, 'rev-parse', 'HEAD').strip()
    base = git(main, 'merge-base', main_head, tree_head).strip()
    try:
        branch = git(tree, 'symbolic-ref', '--short', 'HEAD').strip()
    except GitFailed:
        branch = None
    ahead = git(main, 'rev-list', '--count', f'{base}..{main_head}').strip()
    return {'tree': tree, 'main': main, 'tree_head': tree_head, 'main_head': main_head,
            'base': base, 'branch': branch, 'ahead': ahead, 'first': first}


CARRY_WORDS = {'carried': 'carried', 'redrawn': 'redrawn', 'same': 'same-commit'}   # 얹기의 끝 → 상태 낱말


def carry_commits(main, todo, dry, drawn, tell):
    """레인 커밋을 차례로 얹고 상태 줄을 바로 말한다(`tell`) → (못 얹은 것부터 남은 커밋들, 얹은 수). 못 얹은 커밋에서 멈춘다.
    dry-run 은 안 얹는다. 바로 말하는 까닭 — 다시 그려 얹는 커밋은 본 사본의 커밋 훅이 돌아 오래 걸리고 그 출력이 사이에 흐른다."""
    carried = 0
    for n, (commit, subject) in enumerate(todo):
        if dry:
            tell(('dry-carry', subject, ''))
            continue
        cut, _ = drafts_of(main, commit)
        state, why = carry_without(main, commit, cut, subject, tell) if cut else carry(main, commit, subject, drawn, tell)
        if state == 'stuck':
            tell(('stuck', subject, why))
            return todo[n:], carried
        carried += state != 'same'
        tell((CARRY_WORDS[state], subject, ''))
    return [], carried


def move_files(seat, lane, moved, moved_dirs, dry):
    """레인이 커밋 안 한 파일을 옮긴다 → 상태 줄들. 이미 같은 것은 둔다 · 본 사본도 바꾼 것은 겹침으로 둔다 · 지운 것은 지운다 ·
    나머지는 바이트째 실행 비트까지 복사하고 해시로 본다(파일마다 원본 해시는 한 번). dry-run 은 안 바꾼다."""
    tree, main, said = seat['tree'], seat['main'], []
    for path in sorted(lane):
        kind, src, dst = lane[path], tree / path, main / path
        # 이미 거둔 것 — 본 사본과 레인이 같으면 할 일이 없다(두 번째 부름 · 손으로 얹은 뒤의 --remove)
        if kind == 'D' and not dst.exists():
            said.append(('gone', path, ''))
            continue
        src_sha = sha(src) if kind != 'D' and src.is_file() and dst.is_file() else None
        if src_sha and src_sha == sha(dst) and same_exec(src, dst):
            said.append(('same-file', path, ''))
            continue
        if path in moved or any(path.startswith(d) for d in moved_dirs):
            said.append(('overlap', path, ''))
            continue
        if kind == 'D':
            if not dry:
                dst.unlink()
            said.append(('deleted', path, ''))
            continue
        if not src.is_file():
            said.append(('not-file', path, ''))
            continue
        if dry:
            said.append(('dry-copy', path, ''))
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        copy_exec(src, dst)
        said.append(('copied' if (src_sha or sha(src)) == sha(dst) else 'copied-differs', path, ''))
    return said


def merge_overlaps(seat, overlaps, lane, moved, dry):
    """겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다 → 상태 줄들. 더하기 · 지우기가 엇갈린 것은 안 얹는다."""
    tree, main, said = seat['tree'], seat['main'], []
    for path in overlaps:
        src, dst = tree / path, main / path
        if lane[path] != 'M' or path not in moved or not (src.is_file() and dst.is_file()):
            said.append(('merge-shape', path, ''))
        elif not same_exec(src, dst):
            said.append(('merge-refused', path, '실행 비트가 두 쪽에서 다르다 — 어느 쪽이 맞나는 손으로 정한다'))
        elif dry:
            said.append(('dry-merge', path, ''))
        else:
            got = merge_one(main, seat['base'], path, src, dst)
            said.append(('merge-refused', path, got) if isinstance(got, str)
                        else ('merge-conflict', path, got) if got else ('merged', path, ''))
    return said


def scan_markers(main, copied):
    """옮긴 글 파일의 충돌 표식 → 상태 줄들(표식이 없는 파일은 줄이 없다)."""
    said = []
    for path in copied:
        hits = marker_lines(main / path)
        if hits is None:
            said.append(('markers-unread', path, ''))
        elif hits:
            said.append(('markers', path, ','.join(map(str, hits))))
    return said


def is_link(path):
    """디렉터리 연결(심볼릭 링크 · 윈도우 정션)인가 — 정션은 `islink` 가 못 봐 재해석 표지로 본다."""
    return os.path.islink(path) or bool(getattr(os.lstat(path), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def cut_link(path):
    """연결 하나를 끊는다 — 가리키는 폴더는 그대로 남는다."""
    try:
        os.rmdir(path)
    except NotADirectoryError:
        os.unlink(path)


def unlink_modules(tree):
    """트리의 `node_modules` 에 걸린 연결을 끊고 비게 된 폴더를 걷는다 — 연결이 남은 트리는 git 이 걷었다고 답하고도 폴더째 남긴다.
    연결은 두 꼴이다: `node_modules` 통째가 본 사본의 것을 가리키거나(하네스가 세운 레인 트리), 그 안의 꾸러미(`<이름>` ·
    `@묶음/<이름>`)가 전역 꾸러미를 가리킨다(세션 시작 훅의 배선).
    ⚠ 통째로 지우지 않는다 — 연결을 따라 내려가면 그것이 가리키는 꾸러미가 지워진다. 연결은 하나씩 끊고 폴더는 비었을 때만 걷는다."""
    top = Path(tree) / 'node_modules'
    if not os.path.lexists(top):
        return
    if is_link(top):
        cut_link(top)
        return
    if not top.is_dir():
        return
    for entry in list(top.iterdir()):
        if is_link(entry):
            cut_link(entry)
        elif entry.is_dir() and entry.name.startswith('@'):
            for inner in list(entry.iterdir()):
                if is_link(inner):
                    cut_link(inner)
            if not any(entry.iterdir()):
                entry.rmdir()
    if not any(top.iterdir()):
        top.rmdir()


def take_down(seat, pending, overlaps, held, stuck, force):
    """트리와 그 브랜치를 걷는다 → 상태 줄들. 손에 남은 것(`held` — 안 실은 인계 초안 · 안 옮긴 무시 파일 — 도)이 있으면 안 걷고, 목록에서 사라졌거나 잠긴 트리(레인이 도는 중)는 `--force`
    로도 안 걷는다(`not-listed` · `locked` — 부른 쪽이 그것을 남은 것으로 센다). 브랜치는 다른 트리가 쓰지 않을 때만 걷는다. 잠금과 쓰임은
    걷기 바로 앞에 worktree 목록을 다시 읽어 본다 — 얹고 옮기는 사이 레인이 트리를 잠갔을 수 있다."""
    main, tree, branch = seat['main'], seat['tree'], seat['branch']
    words = held_words(held)
    blockers = pending + ([] if force else overlaps + sum(held.values(), []))
    if blockers:
        return [('blocked-held', words, len(blockers)) if words and not force
                else ('blocked-overlaps' if overlaps else 'blocked', '', len(blockers))]
    said = ([('forced-stuck', '', len(stuck))] if stuck else []) + ([('forced-overlaps', '', len(overlaps))] if overlaps else [])
    said += [('forced-held', words, '')] if words else []
    blocks = worktree_blocks(main)
    entry = entry_of(blocks, tree)
    if entry is None:
        return said + [('not-listed', '', '')]
    if any(line.startswith('locked') for line in entry):
        return said + [('locked', '', '')]
    unlink_modules(tree)
    git(main, 'worktree', 'remove', '--force', str(tree))
    said.append(('removed', '', ''))
    if branch:
        others = [lines for lines in blocks if lines is not entry]
        if any(line.strip() == f'branch refs/heads/{branch}' for lines in others for line in lines):
            said.append(('branch-kept', branch, ''))
        else:
            git(main, 'branch', '-D', branch)
            said.append(('branch-removed', branch, ''))
    return said


def short_head(main):
    """본 사본 HEAD 의 짧은 해시."""
    return git(main, 'rev-parse', '--short', 'HEAD').strip()


def overlaps_of(said):
    """상태 줄들에서 아직 겹친 채인 파일 — 겹침으로 둔 것 가운데 합쳐지지(깨끗이든 충돌이든) 않은 것."""
    merged = {path for word, path, _ in said if word in MERGED_WORDS}
    return [path for word, path, _ in said if word == 'overlap' and path not in merged]


def words_of(said, words):
    """상태 줄들에서 그 낱말들의 파일(차례 그대로)."""
    return [path for word, path, _ in said if word in words]


# ── 말 ── 한 판의 머리 줄 · 못 얹은 커밋에서 멈춘 말 · 끝 말
def header_line(seat, todo):
    """한 판의 머리 줄 — 트리 · 브랜치 · 출발점 · 본 사본 HEAD · 그 사이 앞선 수 · 얹을 커밋 수."""
    return (f'트리 {seat["tree"]}' + (f' · 브랜치 {seat["branch"]}' if seat['branch'] else ' · 떼어 낸 HEAD')
            + f' · 출발점 {seat["base"][:7]} · 본 사본 {seat["main"]} HEAD {seat["main_head"][:7]}'
            + (f' (출발점에서 {seat["ahead"]} 커밋 앞)' if seat['ahead'] != '0' else '') + (f' · 얹을 레인 커밋 {len(todo)}' if todo else ''))


def stuck_line(count, head, staged):
    """못 얹은 커밋에서 멈춘 판의 말 — 남은 수와 다음 걸음(본 사본 HEAD 위로 다시 세우게 한다 · 본 사본에 담아 둔 변경이 있으면 그것부터)."""
    if staged:
        return (f'남은 것 — 못 얹은 커밋 {count}. 본 사본에 담아 둔(staged) 변경이 있어 얹지 않았고 커밋 안 한 파일은 안 옮겼다.\n'
                '다음: 그 변경을 커밋하거나 `git restore --staged` 로 내린 뒤 다시 거둔다')
    return (f'남은 것 — 못 얹은 커밋 {count}. 이 부름이 연 얹기는 되물렸고 커밋 안 한 파일은 안 옮겼다.\n'
            f'다음: 그 레인에 이어 물어 제 가지를 본 사본 HEAD({head}) 위로 다시 세우게(rebase) 한 뒤 '
            f'다시 거둔다. 손으로 얹었으면 다시 부른다 — 이미 든 고침은 「같다」로 센다')


def remove_command(seat, merge, force):
    """트리를 걷는 다음 명령 한 줄 — 이 판의 본 사본을 `--into` 로 박고 받은 `--merge` 를 잇는다. 본 사본을 빼면 걷는 부름이 거둘
    곳을 다시 골라, 첫 worktree 가 아닌 사본에 거둔 커밋을 첫 worktree 에 한 번 더 얹는다."""
    return shlex.join([PYTHON_WORD, Path(__file__).resolve().as_posix(), seat['tree'].as_posix(), '--into', seat['main'].as_posix(),
                       *(['--merge'] if merge else []), '--remove', *(['--force'] if force else [])])


def closing_lines(left, held, dry, remove, carried, seat, merge):
    """끝 말 — 남은 것이 있으면 그 수와 다음 걸음, 없으면 다 거뒀다(또는 dry-run) · 커밋을 얹었으면 얹은 나무를 재라는 말. 걷는 걸음은
    그대로 칠 명령(`remove_command`)으로 댄다."""
    if left:
        steps = [f'{held_words(held)} — 열어 보고 쓸 것은 본 사본에 옮기고'] if any(held.values()) else []
        steps += ['겹친 파일은 손으로 얹고, 다 얹으면'] if len(left) > sum(map(len, held.values())) else ['다 봤으면']
        return [f'남은 것 {len(left)} — {", ".join(steps)} 트리를 걷는다: {remove_command(seat, merge, True)}']
    lines = ['dry-run — 아무것도 바꾸지 않았다'] if dry else ([] if remove else [f'다 거뒀다 — 트리는 이것으로 걷는다: {remove_command(seat, merge, False)}'])
    return lines + (['다음: 레인들을 다 얹은 뒤 얹은 나무를 한 번 잰다 — 레인의 게이트는 제 트리만 쟀다'] if carried else [])


def show(lines):
    """줄들을 표준 출력에 하나씩 찍는다."""
    for line in lines:
        print(line)


def say(seat, tag, row):
    """상태 줄 하나 → 사람에게 하는 말 한 줄(`SAY`)."""
    word, path, detail = row
    return SAY[word].format(path=path, detail=detail, tag=tag, tree=seat['tree'], main=seat['main'], base=seat['base'][:7])


def run(a):
    """거두기 한 판 — 잡기 → 모으기 → 커밋 얹기 → 파일 옮기기 → 합치기 → 표식 훑기 → 걷기 → 끝 말을 차례로 엮는다."""
    try:
        seat = grasp(a)
    except Fence as e:
        print(f'✗ {e}')
        return 2
    tree, main, tag = seat['tree'], seat['main'], DRY_TAG if a.dry_run else ''
    lane = worktree_changes(tree)
    loose = sorted(path for path, kind in lane.items() if kind != 'D' and is_draft(main, path))
    ignored = left_ignored(seat)
    held = {'안 실은 인계 초안': left_drafts(seat, lane), 'git 이 무시해 안 옮긴 것': sorted(ignored)}
    lane = {path: kind for path, kind in lane.items() if path not in loose}
    moved, moved_dirs = moved_in_main(main, seat['base'], seat['main_head'])
    todo, drafts = carryable(main, seat['main_head'], seat['tree_head'])
    if seat['first']:
        print(f'이미 {main} 에 거둔 레인이다 — 그 사본을 본 사본으로 잡는다(첫 worktree {seat["first"]} 에는 안 얹는다)')
    print(header_line(seat, todo))
    show(say(seat, tag, ('draft', subject, '')) for _, subject in drafts)
    show(say(seat, tag, ('draft-file', path, '')) for path in loose)
    show(say(seat, tag, ('ignored', place, f' · 파일 {len(files)}: {named(files)}' if files != [place] else '')) for place, files in sorted(ignored.items()))

    drawn, unused = drawn_decl(main) if todo and not a.dry_run else (None, '')
    if unused:
        print(say(seat, tag, ('decl-unused', '', unused)))
    stuck, carried = carry_commits(main, todo, a.dry_run, drawn, lambda row: print(say(seat, tag, row), flush=True))
    staged = bool(stuck) and has_staged(main)
    if stuck and (staged or not (a.remove and a.force)):
        print(stuck_line(len(stuck), short_head(main), staged))
        return 1
    merges = lane_merges(main, seat['main_head'], seat['tree_head'])
    show(say(seat, tag, ('merge-own', subject, commit)) for commit, subject in merges)
    if not lane and not todo and not merges and not ignored:
        print('레인이 손댄 것이 없다')

    # 걸음마다 그 줄을 바로 찍는다 — 뒤 걸음의 git 이 져도 본 사본에 이미 한 일(복사 · 지움)의 기록이 남는다
    said = move_files(seat, lane, moved, moved_dirs, a.dry_run)
    show(say(seat, tag, row) for row in said)
    rows = merge_overlaps(seat, overlaps_of(said), lane, moved, a.dry_run) if a.merge else []
    show(say(seat, tag, row) for row in rows)
    said += rows
    rows = scan_markers(main, words_of(said, COPIED_WORDS))
    show(say(seat, tag, row) for row in rows)
    said += rows
    pending, overlaps = words_of(said, PENDING_WORDS), overlaps_of(said) + [subject for _, subject in merges]
    if a.remove:
        rows = [('dry-remove', '', '')] if a.dry_run else take_down(seat, pending, overlaps, held, stuck, a.force)
        show(say(seat, tag, row) for row in rows)
        pending += [TAKE_DOWN_LEFT[word] for word, _, _ in rows if word in TAKE_DOWN_LEFT]
    left = pending + ([] if (a.remove and a.force) else overlaps + sum(held.values(), []))
    show(closing_lines(left, held, a.dry_run, a.remove, carried, seat, a.merge))
    return 1 if left else 0


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description='레인의 커밋은 커밋째 본 사본에 얹고 커밋 안 한 파일은 복사하며, 본 사본도 그 사이 바꾼 것은 손에 남긴다')
    ap.add_argument('tree', help='레인의 작업 트리(저장소 뿌리)')
    ap.add_argument('--into', help='본 사본 — 없으면 트리가 매인 본 사본')
    ap.add_argument('--merge', action='store_true', help='겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다(git merge-file)')
    ap.add_argument('--dry-run', action='store_true', help='무엇을 할지만 찍고 아무것도 안 바꾼다')
    ap.add_argument('--remove', action='store_true', help='다 거뒀으면 트리와 그 브랜치를 걷는다')
    ap.add_argument('--force', action='store_true', help='--remove 와 함께 — 겹친 파일을 손으로 얹었고 안 실은 인계 초안 · 무시 파일을 다 봤으면 그것이 남아도 걷는다')
    try:
        a = ap.parse_args()
    except SystemExit as e:
        return 0 if e.code == 0 else 4
    try:
        return run(a)
    except GitFailed as e:
        print(f'✗ 못 잼 — {e}')
        return 2


if __name__ == '__main__':
    sys.exit(main())
