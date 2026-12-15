"""닫기 전에 재는 명령 셋 — norm-design 스킬 「5. 닫기 전에」의 재기를 한 명령으로 모은다.

    python -X utf8 -I weigh.py <명령>

명령 —
  sections <SKILL.md>
      SKILL.md 의 절(`## `)마다 무게 — 그 절의 UTF-8 바이트 수(줄끝 포함)와 제목. 첫 `## ` 앞 글자는 `(머리)` 절이다.
      찍는 숫자의 합은 파일의 바이트 수다.
  opened <스킬> [--days N] [--min-kb N] [--projects 폴더]
      최근 세션 기록(`*.jsonl` — `--projects` 아래 최대 두 층, 기본 `~/.claude/projects`) 가운데 `--days` 일 안에 바뀌고
      `--min-kb` KiB 보다 큰 것이 몇 개인지, 그중 그 스킬을 연 것(Skill 도구의 부름이나 사람이 친 `/<스킬>` 명령)이 몇 개인지 —
      `<열린 수> / <전체 수>`. 스킬 파일의 경로가 글에 나온 것(읽기 · 목록 · diff)은 연 것으로 안 센다.
  always [--root 폴더]
      늘 실리는 몫의 무게 — `<루트>/.claude/CLAUDE.global.md` · `<루트>/memory/global/MEMORY.md`(없는 것은 0 이고 줄에 이름을
      대고) · `<루트>/.claude/skills/*/SKILL.md` 의 description 값 바이트 · 합계 · 합계를 2.1 B/tok 로 나눈 어림 토큰. 프로젝트
      메모리 목차는 안 센다고 줄 끝에 댄다. 루트 아래에 SKILL.md 가 하나도 없으면 설정 저장소 뿌리가 아니라 재지 않는다(2).

종료 — 0 재었다 · 2 부르는 법이 틀렸다(사용법은 stderr) 또는 잰 자리에 파일이 없다.
"""
from __future__ import annotations

import argparse
import itertools
import re
import sys
import time
from pathlib import Path

ALWAYS_FILES = ('.claude/CLAUDE.global.md', 'memory/global/MEMORY.md')
DESC = re.compile(r'^description:\s*(.*)$', re.M)
DAY_SECONDS = 86400
TOK_BYTES = 2.1          # 한국어 글의 어림 — 토큰 하나당 바이트
SKILL_GLOB = '.claude/skills/*/SKILL.md'
# 세션 기록에서 스킬을 연 자리 둘 — Skill 도구의 부름과 사람이 친 명령. 이름 앞의 `<묶음>:` 은 플러그인 스킬의 꼴이다. `%s` 는 스킬 이름.
# 경로 글자로 세지 않는 까닭 — 스킬 파일을 읽거나 목록에 찍힌 기록까지 「열렸다」로 세고, 정작 도구로 연 기록은 경로 없이 남는다
OPENED = rb'"name":\s*"Skill",\s*"input":\s*\{[^{}]*?"skill":\s*"(?:[\w.-]+:)?%s"|<command-name>/(?:[\w.-]+:)?%s</command-name>'
EXIT_OK, EXIT_ARGS = 0, 2


def sections(path):
    """SKILL.md 의 절(`## `)마다 `<바이트>  <제목>` 한 줄 — 첫 `## ` 앞 글자는 `(머리)` 절."""
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        print(f'✗ 파일을 못 읽었다 — {e}', file=sys.stderr)
        return EXIT_ARGS
    name, size = '(머리)', 0
    parts = data.split(b'\n')
    for i, part in enumerate(parts):
        line = part if i == len(parts) - 1 else part + b'\n'
        if not line:
            continue
        if line.startswith(b'## '):
            print(f'{size:>6}  {name}')
            name, size = line.decode('utf-8', 'replace').rstrip('\r\n'), 0
        size += len(line)
    print(f'{size:>6}  {name}')
    return EXIT_OK


def opened(skill, days, min_kb, projects):
    """최근 세션 기록에서 그 스킬이 열린 비율 — `<열린 수> / <전체 수>` 한 줄."""
    root = Path(projects).expanduser() if projects else Path.home() / '.claude' / 'projects'
    if not root.is_dir():
        print(f'✗ 세션 기록 폴더가 없다 — {root}', file=sys.stderr)
        return EXIT_ARGS
    name = re.escape(skill.encode())
    opens = re.compile(OPENED % (name, name))
    cutoff = time.time() - days * DAY_SECONDS
    total = hit = 0
    for path in sorted(itertools.chain(root.glob('*.jsonl'), root.glob('*/*.jsonl'))):
        try:
            stat = path.stat()
            if stat.st_mtime < cutoff or stat.st_size <= min_kb * 1024:
                continue
            total += 1
            if opens.search(path.read_bytes()):
                hit += 1
        except OSError:
            continue
    print(f'{hit} / {total}')
    return EXIT_OK


def always(root):
    """늘 실리는 몫의 무게 — 규범 · 공용 메모리 목차 · 스킬 설명의 바이트와 어림 토큰 한 줄."""
    root = Path(root)
    try:
        parts, base = [], 0
        for rel in ALWAYS_FILES:
            path = root / rel
            if path.is_file():
                size = len(path.read_text(encoding='utf-8').encode())
                parts.append(f'{rel} {size} B')
            else:
                size = 0
                parts.append(f'{rel} 0 B(없음)')
            base += size
        skills = sorted(root.glob(SKILL_GLOB))
        if not skills:
            # 뿌리를 잘못 짚으면 0 B 가 「줄었다」로 읽힌다 — 재지 않고 멈춘다
            print(f'✗ {root.resolve()} 아래에 {SKILL_GLOB} 가 없다 — 설정 저장소 뿌리에서 부르거나 --root 로 뿌리를 준다',
                  file=sys.stderr)
            return EXIT_ARGS
        desc = 0
        for path in skills:
            match = DESC.search(path.read_text(encoding='utf-8'))
            desc += len((match.group(1) if match else '').encode())
    except OSError as e:
        print(f'✗ 파일을 못 읽었다 — {e}', file=sys.stderr)
        return EXIT_ARGS
    both = base + desc
    print(f'always-on {" + ".join(parts)} = {base} B + skill descriptions {desc} B = {both} B ≈ {both / TOK_BYTES:.0f} tok'
          ' · 프로젝트 메모리 목차는 안 셌다 — 그 저장소에서 더한다')
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """명령의 인자 꼴 — 명령 하나와 그 인자."""
    ap = argparse.ArgumentParser(prog='weigh.py', description=__doc__.split('\n\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('sections', help='SKILL.md 의 절마다 무게(바이트)와 제목')
    p.add_argument('skill_md', help='잰 SKILL.md')
    p = sub.add_parser('opened', help='최근 세션 기록에서 그 스킬이 열린 비율')
    p.add_argument('skill', help='스킬 이름 — SKILL.md 가 사는 폴더 이름')
    p.add_argument('--days', type=int, default=14, help='이 기간 안에 바뀐 기록만 센다(기본 14 일)')
    p.add_argument('--min-kb', type=int, default=20, help='이 KiB보다 큰 기록만 센다(기본 20)')
    p.add_argument('--projects', help='세션 기록 폴더(기본 ~/.claude/projects)')
    p = sub.add_parser('always', help='늘 실리는 몫의 무게 — 규범 · 공용 메모리 목차 · 스킬 설명')
    p.add_argument('--root', default='.', help='저장소 뿌리(기본 현재 자리)')
    return ap


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    if a.cmd == 'sections':
        return sections(a.skill_md)
    if a.cmd == 'opened':
        return opened(a.skill, a.days, a.min_kb, a.projects)
    return always(a.root)


if __name__ == '__main__':
    sys.exit(main())