"""레인 작업 트리 거두기 — 레인의 커밋은 커밋째 본 사본에 얹고, 커밋 안 한 파일은 복사하며, 본 사본도 그 사이 바꾼 것은 손에 남긴다.

    python harvest_worktree.py <트리> [--into <본 사본>] [--merge] [--dry-run] [--remove [--force]]

차례
  1. 트리의 출발점(본 사본 HEAD 와의 공통 조상)을 잡고, 본 사본이 그 사이 바꾼 파일을 센다 — 출발점 뒤의 커밋과 지금 작업 사본의 변경
  2. 레인이 커밋한 것 가운데 본 사본에 같은 고침이 아직 없는 커밋을 오래된 것부터 본 사본 HEAD 위에 하나씩 얹는다(`git cherry-pick`).
     못 얹은 커밋(충돌 · 본 사본의 커밋 안 한 변경과 겹침)은 그 얹기를 되물려 본 사본을 얹기 전 꼴로 두고, 거기서 멈춘다 — 종료 1.
     이미 든 고침은 「같다」로 둔다(두 번째 부름 · 손으로 얹은 뒤)
  3. 레인이 커밋 안 한 파일 — 본 사본과 이미 같으면 「같다」로 두고, 겹치지 않으면 바이트 그대로 복사하고(레인이 지운 것은 지운다)
     해시로 같음을 본다. 겹친 파일은 손대지 않고 양쪽을 볼 명령을 댄다 — 어떻게 얹나는 사람의 판단이다.
     `--merge` 면 겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다(`git merge-file` — 출발점 판이 바탕). 충돌이
     난 파일은 표식을 남긴 채 손에 남긴다. 본 사본에 커밋 안 한 변경이 있는 파일과 더하기 · 지우기가 엇갈린 파일은 안 얹는다
  4. 복사한 글 파일에서 충돌 표식(`<<<<<<<` 로 열리고 `=======` · `>>>>>>>` 가 따르는 것)을 찾는다
  5. `--remove` 면 못 얹은 커밋 · 겹침 · 어긋남 · 표식이 없을 때만 트리와 그 브랜치를 걷는다. 손으로 얹은 뒤에는 `--force` 를 같이
     준다 — 얹었는지는 기계가 못 가른다. 잠긴 트리(레인이 도는 중)는 `--force` 로도 안 걷고 말한다
종료 — 0 다 거뒀다 · 1 손에 남은 것이 있다(못 얹은 커밋 · 겹침 · 해시 어긋남 · 충돌 표식 · 잠긴 트리) · 2 못 쟀다(트리가 아니다 ·
  git 이 졌다) · 4 부르는 법이 틀렸다
안 하는 것 — 레인 가지의 병합 커밋은 안 얹는다 · 본 사본을 밀지 않는다.
커밋은 커밋째 · 파일은 바이트 복사인 까닭 · 임시 커밋 없이 파일마다 합치는 까닭은 references/DESIGN.md 「거두기」 가 든다.
"""
import argparse
import hashlib
import os
import re
import shutil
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
COMMIT_RE = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')   # 커밋 해시(SHA-1 · SHA-256)
MERGE_CONFLICTS_MAX = 127   # `git merge-file` 이 충돌 수로 내는 끝값 — 충돌 수는 127 에서 잘리고, 오류(-1)는 종료 값으로 255 가 된다


class GitFailed(Exception):
    pass


class Fence(Exception):
    """아무것도 만지기 전에 멈춘다 — 글이 그 까닭이다(종료 2)."""


def git_run(cwd, *args, quote=False):
    """git 한 번 → 끝난 프로세스(종료 코드 · 바이트 출력). 훅이 물려준 저장소 변수는 걷고 `cwd` 에서 돈다. `quote` 면 파일 이름을
    그대로 낸다(`core.quotePath=false`)."""
    return subprocess.run(['git', *(['-c', 'core.quotePath=false'] if quote else []), '-C', str(cwd), *args], capture_output=True,
                          env=common.git_env())


def git_bytes(cwd, *args, quote=False):
    """git 의 답을 바이트 그대로 — 파일 내용(`show <판>:<경로>`)을 줄끝째 옮길 때. 지면 GitFailed."""
    p = git_run(cwd, *args, quote=quote)
    if p.returncode != 0:
        raise GitFailed(f'git {" ".join(args)} → {p.returncode}: {p.stderr.decode("utf-8", "replace").strip()}')
    return p.stdout


def git(cwd, *args):
    """git 의 답을 글로(파일 이름은 그대로). 지면 GitFailed."""
    return git_bytes(cwd, *args, quote=True).decode('utf-8', 'replace')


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


def carry(main, commit):
    """레인 커밋 하나를 본 사본 HEAD 위에 얹는다 — ('carried' | 'same' | 'stuck', 까닭). 못 얹은 얹기는 되물려 본 사본을 얹기 전 꼴로 둔다.
    'same' 은 얹어 보니 빈 커밋인 것 — 그 고침이 본 사본에 이미 들었다."""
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
    'forced-stuck': '못 얹은 커밋 {detail} 은 손으로 얹은 것으로 보고 걷는다(--force)',
    'forced-overlaps': '겹침 {detail} 은 손으로 얹은 것으로 보고 걷는다(--force)',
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


def grasp(a):
    """트리 · 본 사본 · 출발점을 잡는다 → 자리 사전(tree · main · tree_head · main_head · base · branch · ahead).
    아무것도 만지기 전의 울타리 셋 — 트리가 저장소 뿌리가 아니거나, 본 사본과 같거나, 본 사본의 worktree 목록에 없으면 Fence. 목록에
    없으면 본 사본을 잘못 가린 것이라(훅이 물려준 변수 · 다른 저장소의 트리) 복사가 엉뚱한 저장소를 고친다. worktree 목록은 한 판에
    한 번 읽는다."""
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
    main_head = git(main, 'rev-parse', 'HEAD').strip()
    base = git(main, 'merge-base', main_head, tree_head).strip()
    try:
        branch = git(tree, 'symbolic-ref', '--short', 'HEAD').strip()
    except GitFailed:
        branch = None
    ahead = git(main, 'rev-list', '--count', f'{base}..{main_head}').strip()
    return {'tree': tree, 'main': main, 'tree_head': tree_head, 'main_head': main_head,
            'base': base, 'branch': branch, 'ahead': ahead}


def carry_commits(main, todo, dry):
    """레인 커밋을 차례로 얹는다 → (상태 줄들, 못 얹은 것부터 남은 커밋들, 얹은 수). 못 얹은 커밋에서 멈춘다. dry-run 은 안 얹는다."""
    said, carried = [], 0
    for n, (commit, subject) in enumerate(todo):
        if dry:
            said.append(('dry-carry', subject, ''))
            continue
        state, why = carry(main, commit)
        if state == 'stuck':
            said.append(('stuck', subject, why))
            return said, todo[n:], carried
        carried += state == 'carried'
        said.append(('carried' if state == 'carried' else 'same-commit', subject, ''))
    return said, [], carried


def move_files(seat, lane, moved, moved_dirs, dry):
    """레인이 커밋 안 한 파일을 옮긴다 → 상태 줄들. 이미 같은 것은 둔다 · 본 사본도 바꾼 것은 겹침으로 둔다 · 지운 것은 지운다 ·
    나머지는 바이트째 복사하고 해시로 본다(파일마다 원본 해시는 한 번). dry-run 은 안 바꾼다."""
    tree, main, said = seat['tree'], seat['main'], []
    for path in sorted(lane):
        kind, src, dst = lane[path], tree / path, main / path
        # 이미 거둔 것 — 본 사본과 레인이 같으면 할 일이 없다(두 번째 부름 · 손으로 얹은 뒤의 --remove)
        if kind == 'D' and not dst.exists():
            said.append(('gone', path, ''))
            continue
        src_sha = sha(src) if kind != 'D' and src.is_file() and dst.is_file() else None
        if src_sha and src_sha == sha(dst):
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
        said.append(('copied' if (src_sha or sha(src)) == sha(dst) else 'copied-differs', path, ''))
    return said


def merge_overlaps(seat, overlaps, lane, moved, dry):
    """겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다 → 상태 줄들. 더하기 · 지우기가 엇갈린 것은 안 얹는다."""
    tree, main, said = seat['tree'], seat['main'], []
    for path in overlaps:
        src, dst = tree / path, main / path
        if lane[path] != 'M' or path not in moved or not (src.is_file() and dst.is_file()):
            said.append(('merge-shape', path, ''))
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


def take_down(seat, pending, overlaps, stuck, force):
    """트리와 그 브랜치를 걷는다 → 상태 줄들. 손에 남은 것이 있으면 안 걷고, 목록에서 사라졌거나 잠긴 트리(레인이 도는 중)는 `--force`
    로도 안 걷는다(`not-listed` · `locked` — 부른 쪽이 그것을 남은 것으로 센다). 브랜치는 다른 트리가 쓰지 않을 때만 걷는다. 잠금과 쓰임은
    걷기 바로 앞에 worktree 목록을 다시 읽어 본다 — 얹고 옮기는 사이 레인이 트리를 잠갔을 수 있다."""
    main, tree, branch = seat['main'], seat['tree'], seat['branch']
    blockers = pending + ([] if force else overlaps)
    if blockers:
        return [('blocked-overlaps' if overlaps else 'blocked', '', len(blockers))]
    said = ([('forced-stuck', '', len(stuck))] if stuck else []) + ([('forced-overlaps', '', len(overlaps))] if overlaps else [])
    blocks = worktree_blocks(main)
    entry = entry_of(blocks, tree)
    if entry is None:
        return said + [('not-listed', '', '')]
    if any(line.startswith('locked') for line in entry):
        return said + [('locked', '', '')]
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


def stuck_line(count, head):
    """못 얹은 커밋에서 멈춘 판의 말 — 남은 수와 다음 걸음(본 사본 HEAD 위로 다시 세우게 한다)."""
    return (f'남은 것 — 못 얹은 커밋 {count}. 이 부름이 연 얹기는 되물렸고 커밋 안 한 파일은 안 옮겼다.\n'
            f'다음: 그 레인에 이어 물어 제 가지를 본 사본 HEAD({head}) 위로 다시 세우게(rebase) 한 뒤 '
            f'다시 거둔다. 손으로 얹었으면 다시 부른다 — 이미 든 고침은 「같다」로 센다')


def closing_lines(left, dry, remove, carried):
    """끝 말 — 남은 것이 있으면 그 수와 다음 걸음, 없으면 다 거뒀다(또는 dry-run) · 커밋을 얹었으면 얹은 나무를 재라는 말."""
    if left:
        return [f'남은 것 {len(left)} — 겹친 파일은 손으로 얹고, 다 얹으면 --remove --force 로 트리를 걷는다']
    lines = ['dry-run — 아무것도 바꾸지 않았다'] if dry else ([] if remove else ['다 거뒀다 — 트리는 --remove 로 걷는다'])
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
    moved, moved_dirs = moved_in_main(main, seat['base'], seat['main_head'])
    todo = lane_commits(main, seat['main_head'], seat['tree_head'])
    print(header_line(seat, todo))

    said, stuck, carried = carry_commits(main, todo, a.dry_run)
    show(say(seat, tag, row) for row in said)
    if stuck and not (a.remove and a.force):
        print(stuck_line(len(stuck), short_head(main)))
        return 1
    if not lane and not todo:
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
    pending, overlaps = words_of(said, PENDING_WORDS), overlaps_of(said)
    if a.remove:
        rows = [('dry-remove', '', '')] if a.dry_run else take_down(seat, pending, overlaps, stuck, a.force)
        show(say(seat, tag, row) for row in rows)
        pending += [TAKE_DOWN_LEFT[word] for word, _, _ in rows if word in TAKE_DOWN_LEFT]
    left = pending + ([] if (a.remove and a.force) else overlaps)
    show(closing_lines(left, a.dry_run, a.remove, carried))
    return 1 if left else 0


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description='레인의 커밋은 커밋째 본 사본에 얹고 커밋 안 한 파일은 복사하며, 본 사본도 그 사이 바꾼 것은 손에 남긴다')
    ap.add_argument('tree', help='레인의 작업 트리(저장소 뿌리)')
    ap.add_argument('--into', help='본 사본 — 없으면 트리가 매인 본 사본')
    ap.add_argument('--merge', action='store_true', help='겹친 파일 가운데 양쪽이 고치기만 한 것을 파일마다 3-way 로 얹는다(git merge-file)')
    ap.add_argument('--dry-run', action='store_true', help='무엇을 할지만 찍고 아무것도 안 바꾼다')
    ap.add_argument('--remove', action='store_true', help='다 거뒀으면 트리와 그 브랜치를 걷는다')
    ap.add_argument('--force', action='store_true', help='--remove 와 함께 — 겹친 파일을 손으로 얹었으면 겹침이 남아도 걷는다')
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
