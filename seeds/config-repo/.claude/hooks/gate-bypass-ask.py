"""게이트 물음의 판정 — 명령이 커밋 게이트를 건너뛸 수 있나, 걸린 글자가 글 속의 낱말일 뿐인가를 가른다.

부르는 꼴: 껍데기(`gate-bypass-ask.sh`)가 PreToolUse 입력 JSON 을 표준입력으로 넘긴다(걸릴 글자가 있을 때만).
내는 것: 낱말 하나 — `ask`(건너뛸 수 있다) · `pass`(글이다). 물음의 글은 껍데기가 든다.
종료 값: 0 — 갈랐다. 입력을 못 읽거나 가르다 지면 예외로 끝나고, 껍데기는 두 낱말이 아닌 답을 다 묻기로 받는다.

**글이 놓인 자리만 센다.** 게이트를 건너뛰는 꼴(별칭 · 변수 · 함수 · 배열 · 적어서 돌리기)은 끝이 없어 하나씩 걸면 늘 빠진다.
그래서 걸릴 글자(`NEEDLE`)가 든 낱말마다 그 자리가 글인가를 묻고, 글이라고 댈 수 없으면 묻는다. 글인 자리는 이것이다
  · 찾을 말(grep · `git log` 따위의 인자) · 커밋과 태그의 메시지 · gh 의 인자 · 제자리(`.githooks`)를 대는 훅 자리 · 읽기만 하는 설정
  · 찍는 글(echo · heredoc 본문 · here-string) — 파이프 뒤가 글을 받기만 하고, 받아 적은 파일을 같은 명령이 돌리지 않을 때
  · 다른 언어의 코드 — 그 코드가 프로세스를 안 띄울 때
커밋의 `-n` 은 걸릴 글자로 못 세워(다른 명령에서는 딴 뜻이다) git 부름을 읽어 건다.
명령 글을 파이프 · 단 · 낱말로 가르는 일은 곁의 `shell-slip.py` 가 한다.
⚠ 못 보는 것 — 앞서 적어 둔 파일을 돌리기 · 환경 변수로 넣는 git 설정 · 글자를 쪼개 붙이기. 이 명령의 글에 안 보인다.
"""
import importlib.util
import json
import pathlib
import re
import sys

CLASSIFIER = 'shell-slip.py'                      # 곁의 가르개 — 이름에 `-` 가 들어 import 문으로는 못 부른다
HOOKS_KEY = 'core.hookspath'                      # git 설정 열쇠는 대소문자를 안 가린다
HOME_PLACE = '.githooks'                          # 저장소마다 게이트가 서는 제자리
# 걸릴 글자 — 건너뛰는 옵션(git 이 받는 줄임꼴까지) · 훅 자리 덮어쓰기 · 글 안에 통째로 든 `config` 돌리기와 `commit -n`
NEEDLE = re.compile(r'--no-veri|core\.hookspath=(?!\.githooks/?(?:[\"\'\s;|&)]|$))|config\b[^\n;|&]*core\.hookspath[ \t]+(?!\.githooks/?(?:[\"\'\s;|&)]|$))[^\s;|&)>12]'
                    r'|\bcommit\b[^\n;|&]*[ \t,]-[a-z]{0,5}n', re.I)
LAUNCH = re.compile(r'subprocess|popen|\bexec[lv]|startfile|\b(?:import|from) git\b|os\.system|\bsystem\(|spawn|execsync|execfile|child_process', re.I)   # 코드가 프로세스를 띄우는 말
READERS = ('grep', 'log', 'show', 'diff', 'rev-list', 'shortlog', 'blame', 'reflog')   # 인자가 찾을 말인 부명령
MESSAGE_SUBS = ('commit', 'tag', 'notes', 'stash')                       # `-m` 뒤가 메시지인 부명령
MESSAGE_OPTS = ('-m', '-F', '--message', '--file')
SEARCHES = ('grep', 'egrep', 'fgrep', 'rg', 'select-string')
PRINTS = ('echo', 'printf', 'write-output', 'write-host')
FILE_WRITERS = ('set-content', 'add-content', 'out-file')
FILTERS = SEARCHES + ('cat', 'tee', 'head', 'tail', 'sed', 'sort', 'tr', 'cut')        # 받은 글을 뒤로 흘리는 것
SINKS = FILTERS + FILE_WRITERS + ('git', 'gh', 'wc', 'jq', 'clip')       # 받은 글을 명령으로 안 돌리는 것
GIT_VALUE_OPTS = ('-C', '-c', '--git-dir', '--work-tree', '--namespace', '--config-env', '--attr-source')
COMMIT_SHORT_VALUES = 'mFcCtuS'                   # 묶은 짧은 옵션에서 뒤 글자를 값으로 삼키는 것
CONFIG_READS = ('get', '--get', '--get-all', '--get-regexp', '--get-urlmatch', '-l', '--list', 'list')
CONFIG_VALUE_OPTS = ('-f', '--file', '--blob', '--type', '--default')
CONFIG_UNSETS = ('unset', '--unset', '--unset-all')
VARIABLE = re.compile(r'\$(?:env:)?\{?\w+\}?')     # 명령 자리의 `$G` · `${git_exe}` — git 을 담았을 수 있다


def load_classifier():
    sys.dont_write_bytecode = True                # 훅 폴더에 캐시를 흘리지 않는다
    spec = importlib.util.spec_from_file_location('shell_slip', pathlib.Path(__file__).resolve().parent / CLASSIFIER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


slip = load_classifier()


class Skips(Exception):
    """게이트를 건너뛸 수 있다 — 글이라고 댈 수 없는 자리를 만난 순간 판정을 끝낸다."""


# ── git 부름 하나 ────────────────────────────────────────────────────────────────
def is_git(text):
    return slip.cmd_name(text) == 'git' or bool(VARIABLE.fullmatch(text))


def is_home_place(value):
    value = value.replace('\\', '/').rstrip('/')
    return (value[2:] if value.startswith('./') else value) == HOME_PLACE


def short_option(word):
    """커밋의 짧은 옵션 묶음 → (`n` 이 옵션으로 들었나, 끝 글자가 다음 낱말을 값으로 삼키나). 값을 받는 글자 뒤는 값이다."""
    if re.match(r'-[A-Za-z]', word):
        for i, c in enumerate(word[1:], 1):
            if c == 'n':
                return True, False
            if c in COMMIT_SHORT_VALUES:
                return False, i == len(word) - 1 and c not in 'uS'      # `-u` · `-S` 의 값은 붙여서만 온다
    return False, False


def commit_n(args):
    """커밋의 인자에 `-n` 이 옵션으로 섰나."""
    i = 0
    while i < len(args) and args[i] != '--':
        skip, takes = short_option(args[i])
        if skip:
            return True
        i += 2 if takes or args[i] in MESSAGE_OPTS else 1
    return False


def config_is_harmless(args):
    """`git config` 가 훅 자리를 읽기만 하거나 제자리에 두나."""
    key = next(i for i, a in enumerate(args) if a.lower() == HOOKS_KEY)
    if any(a in CONFIG_READS and args[i - 1:i] not in ([o] for o in CONFIG_VALUE_OPTS) for i, a in enumerate(args[:key])):
        return True
    if any(a in CONFIG_UNSETS for a in args):
        return False
    values = [a for a in slip.without_redirects(args[key + 1:]) if not a.startswith('-')]
    return not values or is_home_place(values[0])


def git_text(args):
    """git 뒤의 낱말들 가운데 글인 것의 자리. 훅 자리를 돌리거나 커밋에 `-n` 이 서면 Skips."""
    i, text = 0, set()
    while i < len(args) and args[i].startswith('-'):
        i += 1 if '=' in args[i] or args[i] not in GIT_VALUE_OPTS else 2
    sub, rest = (args[i] if i < len(args) else None), args[i + 1:]
    if sub in READERS:
        return set(range(i, len(args)))
    if sub == 'config' and any(a.lower() == HOOKS_KEY for a in rest):
        if not config_is_harmless(rest):
            raise Skips
        return set(range(i, len(args)))
    if sub == 'commit' and commit_n(rest):
        raise Skips
    if sub in MESSAGE_SUBS:
        for k in range(i + 1, len(args)):
            before = args[k - 1]
            if before in MESSAGE_OPTS or (short_option(before)[1] and before[-1] in 'mF') or args[k].startswith(('--message=', '-m')):
                text.add(k)
    return text


def substitutions(body):
    """끝말을 안 감싼 heredoc 본문에서 셸이 돌리는 `$( )` · 백틱의 안쪽 — 본문의 따옴표는 글자일 뿐이다."""
    i = 0
    while i < len(body):
        end = -1
        if body.startswith('$(', i):
            end, inner = slip.close_of(body, i + 1, '(', ')', slip.SH), i + 2
        elif body[i] == '`':
            end, inner = body.find('`', i + 1), i + 1
        if end > 0:
            yield body[inner:end]
        i = end + 1 if end > 0 else i + (2 if body[i] == '\\' else 1)


# ── 단 · 명령 글 ──────────────────────────────────────────────────────────────────
class Command:
    """명령 하나의 판정 — `ran` 은 이 명령이 셸로 돌리는 파일 이름, `coded` 는 다른 언어의 러너로 돌리는 파일 이름,
    `pours` 는 파일을 셸의 표준 입력으로 붓나(`cat x | sh` · `sh < x`) — 그러면 어느 파일이 도나를 못 대므로 적은 글을 다 묻는다."""

    def __init__(self, command, dialect):
        self.ran, self.coded, self.pours = set(), set(), False
        for pipe, d in slip.walk(command, dialect):
            for seg in pipe:
                name, args = slip.head_of(seg, d)
                files = self.coded if name in slip.RUNNERS else self.ran
                files.update(slip.cmd_name(a) for a in args if name in slip.SH_HOSTS + slip.PS_HOSTS + slip.RUNNERS + ('source',))
                self.ran.add(name or '')
                self.pours |= slip.runs_stdin(seg) and not any(t.startswith('<<') for t, _ in seg)

    def judge(self, command, dialect, depth=0):
        """명령 글을 읽는다. 내는 것: 걸릴 글자를 표준 출력으로 흘리나. 건너뛸 수 있으면 Skips."""
        if depth > slip.MAX_DEPTH:
            if NEEDLE.search(command):
                raise Skips
            return False
        bodies, emits = [], False
        for pipe in slip.parse(command, dialect, bodies):
            flows = False
            for seg in pipe:
                flows = self.segment(seg, [b for b in bodies if b[0] is seg], flows, dialect, depth)
            emits = emits or flows
        return emits

    def segment(self, seg, bodies, fed, dialect, depth):
        """단 하나 — `fed` 는 앞 단이 걸릴 글자를 흘려 넣나. 내는 것은 judge 와 같다."""
        words = [t for t, _ in seg]
        k = slip.effective(seg, dialect)
        head = slip.cmd_name(words[k]) if k is not None else ''
        carried = {i for i, (t, nested) in enumerate(seg) if self.carries(t, nested, dialect, depth)}
        if fed and (head not in SINKS + slip.SH_HOSTS + slip.RUNNERS or 'xargs' in words[:k] or self.runs_input(seg, head, dialect)):
            raise Skips
        emits = fed and head in FILTERS + FILE_WRITERS
        texts = set()
        for g in [i for i, w in enumerate(words) if is_git(w)] if head not in PRINTS + SEARCHES else []:
            texts |= {g + 1 + i for i in git_text(words[g + 1:])}
        if head in SEARCHES + ('gh',):
            texts = carried
        elif head in PRINTS + FILE_WRITERS or (dialect == slip.PS and len(words) == 1 and re.search(r'\s', words[0])):
            texts, emits = carried, emits or bool(carried or NEEDLE.search(' '.join(words)))     # 낱말로 나뉜 `commit -n` 도 본다
        elif head in slip.SH_HOSTS + slip.PS_HOSTS + slip.CMD_HOSTS:
            for inner, d in slip.host_inner(seg, dialect):
                emits = self.judge(inner, d, depth + 1) or emits
                texts |= {i for i in carried if words[i] == inner}
        elif head in slip.RUNNERS:
            texts = {i for i in carried if words[i - 1] in ('-c', '-e') and self.is_plain_code(words[i])}
            emits = emits or bool(texts)
        if carried - texts:
            raise Skips
        for _, body, quoted in bodies:
            emits = self.document(body, quoted, head, depth) or emits
        files = {slip.cmd_name(f) for f in slip.files_written(seg, dialect)}
        if head in FILE_WRITERS:
            files |= {slip.cmd_name(w) for w in words[k + 1:]}
        if emits and files and (self.pours or files & self.ran or (files & self.coded and any(LAUNCH.search(t) for t in words + [b[1] for b in bodies]))):
            raise Skips
        return emits and head not in FILE_WRITERS and (not files or head == 'tee')

    def carries(self, text, nested, dialect, depth):
        """낱말이 걸릴 글자를 드나 — 안쪽 명령은 제 판정으로 읽고, 그것이 흘리는 글만 이 낱말의 것으로 센다."""
        flows = [self.judge(n, dialect, depth + 1) for n in nested]
        for n in nested:
            text = text.replace(n, '')
        return any(flows) or bool(NEEDLE.search(text))

    def document(self, body, quoted, head, depth):
        """heredoc 본문 — 걸릴 글자를 흘리나. 끝말을 안 감쌌으면 안의 `$( )` · 백틱은 셸이 돌린다."""
        if not quoted:
            for nested in substitutions(body):
                self.judge(nested, slip.SH, depth + 1)
        if head in slip.SH_HOSTS or not NEEDLE.search(body):        # 셸이 받는 본문은 `<<` 낱말의 안쪽 명령으로 이미 읽었다
            return False
        if head not in SINKS and not (head in slip.RUNNERS and self.is_plain_code(body)):
            raise Skips
        return head in FILTERS + slip.RUNNERS

    def is_plain_code(self, code):
        """다른 언어의 코드가 프로세스를 안 띄우고, 이 명령이 돌리는 스크립트도 안 적나."""
        return not LAUNCH.search(code) and not any(f in code for f in self.ran if slip.SCRIPT_WORD.search(f))

    @staticmethod
    def runs_input(seg, head, dialect):
        """받은 글을 명령 · 코드로 돌리나."""
        if head in slip.SH_HOSTS:
            return slip.runs_stdin(seg)
        args = slip.without_redirects(slip.head_of(seg, dialect)[1])
        return head in slip.RUNNERS and all(a.startswith('-') and a not in ('-c', '-m', '-e') for a in args)


def skips(command, dialect):
    """명령 글이 게이트를 건너뛸 수 있나."""
    if 'git' not in command.lower():
        return False
    try:
        Command(command, dialect).judge(command, dialect)
    except Skips:
        return True
    return False


def main():
    hook_input = json.load(sys.stdin)
    command = (hook_input.get('tool_input') or {}).get('command')
    dialect = slip.TOOL_DIALECT.get(hook_input.get('tool_name') or '', slip.SH)
    sys.stdout.write('ask' if isinstance(command, str) and skips(command, dialect) else 'pass')
    return 0


if __name__ == '__main__':
    sys.exit(main())
