"""파워셸 · 셸 스크립트에서 부른 이름이 어느 파일의 어느 함수인지 같은 파일 · 함께 실린 파일의 차례로 찾아 정하고, 하나로 못 정하면 잇지 않는다 — 셸은 여기서 읽고 파워셸은 `ps_reader.ps1` 이 읽어 준다.

채움 손(``graph_fill.py``)이 부른다. 파워셸은 PowerShell 자신의 구문 나무(곁의 ``ps_reader.ps1``)로, 셸은 따옴표 · 주석 · here-doc 을
가린 글에서 명령 자리의 낱말로 읽는다 — graphify 의 셸 읽기(tree-sitter-bash)는 몇 꼴(``${x%]}`` 따위)에서 오류를 내고 그 뒤 수백 줄의
함수와 부름을 통째로 잃어, 그 자리를 이 손이 다시 읽는다.

이름 고르기(``resolve``) — 부른 이름은 이 차례로 한 정의에 닿을 때만 잇는다(인자로 넘긴 이름은 아래 「인자로 돌려 부르는 이름」):
  1. 같은 파일에 그 이름의 정의가 하나 있다
  2. 아니면 그 파일이 함께 놓이는 파일들(이 파일이 싣는 파일 · 이 파일을 싣는 파일이 싣는 파일, 끝까지 따라간다) 가운데 그 이름을 둔
     파일이 하나고 그 안의 정의도 하나다
  그 밖(어디에도 없다 · 둘 넘게 걸린다)은 잇지 않는다 — 같은 이름의 남의 함수를 이름만으로 잇지 않는다.
  파워셸 이름은 대소문자를 가리지 않고, 셸 이름은 가린다.

인자로 돌려 부르는 이름(셸만) — 명령 자리가 아닌 낱말이 정의된 함수 이름이어도 보통은 부름이 아니다(`echo same`). 부름으로 세는 것은 둘:
  `trap 함수 EXIT` 의 낱말, 그리고 위치 인자를 명령 자리에서 돌리는 함수(몸에 `"$@"` · `$1` 따위가 명령 자리에 선다 — `judge() { "$@"; }`)를
  부르며 그 첫 낱말 인자로 넘긴 이름. 이름은 위와 같은 법으로 한 정의에 풀릴 때만 잇는다.
"""

from __future__ import annotations

import bisect
import os
import pathlib
import posixpath
import re
import shutil
import subprocess

PS_EXTS = (".ps1", ".psm1")
SH_EXTS = (".sh", ".bash")
PS_READER = pathlib.Path(__file__).resolve().parent / "ps_reader.ps1"
PS_TIMEOUT = 300  # 파워셸 파일들을 읽는 한 번의 시한(초)
SH_NAME = r"[A-Za-z_][\w-]*"
SH_DEF = re.compile(rf"(?m)^[ \t]*(?:function[ \t]+(?P<a>{SH_NAME})[ \t]*(?:\([ \t]*\))?|(?P<b>{SH_NAME})[ \t]*\([ \t]*\))[ \t]*(?:\n[ \t]*)?(?P<open>[{{(])")
SH_LOAD = re.compile(r"(?:^\s*|[;&|]\s*|\b(?:then|do|else)\s+)(?:\.|source)\s+(?P<path>\S+)")
# 명령 자리 — 줄 머리 · 명령을 가르는 표 · 감싸는 괄호 · 명령을 받는 낱말 뒤, 그리고 앞에 붙는 `이름=값` 대입들. 배열(`x=(a b)`) ·
# 셈(`$(( a ))` · `(( a ))`)의 여는 괄호는 명령 자리가 아니다
SH_COMMAND_AT = (r"(?:^|[;&|){`!]|(?<![=$(])\((?!\()|\$\((?!\()|\b(?:then|do|else|elif|if|while|until|time)\b)[ \t]*"
                 r"(?:[A-Za-z_]\w*=[^\s(]*[ \t]+)*")
# 위치 인자를 통째로 · 낱개로 내는 꼴 — `"$@"` · `$@` · `"$1"` · `${1}` 따위
SH_POSITIONAL = re.compile(r'"\$(?:[@*]|[1-9]|\{[1-9]\})"|\$(?:[@*]|[1-9]|\{[1-9]\})')
# 파워셸 · 셸의 싣기 줄 — `. 경로` · `source 경로` · 줄 머리나 명령을 가르는 표 · 키워드 뒤
SOURCE_LINE = re.compile(r"[ \t]*(?:(?:[;&|]|then|do|else)[ \t]+)?(?:\.|source)[ \t]+(?P<path>\S.*?)[ \t]*(?:[;&|].*)?$")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(?P<tag>\w+)\1")
# PowerShell 의 구문 나무를 못 쓸 때의 글 읽기 — 함수 정의 · 점 부름(`. 함수`) · 점으로 실은 파일만 줄로 읽는다
PS_TEXT_DEF = re.compile(r"(?im)^[ \t]*function[ \t]+(?P<name>[\w-]+)")
PS_TEXT_DOT = re.compile(r"(?m)^[ \t]*\.[ \t]+(?P<name>[A-Za-z_][\w-]*)[ \t]*\r?$")
PS_TEXT_LOAD = re.compile(r"(?m)^[ \t]*\.[ \t]+.*?(?P<path>[^'\"\s()]*\.psm?1)\b")


class Facts:
    """한 파일의 부름 사실 — defs [(이름, 첫 줄, 끝 줄, 안쪽인가)] · calls [(이름, 줄, 점 부름인가)] · loads [(줄, 경로 글자)] · broken(구문 오류) ·
    argcalls [(이름, 줄, 받는 명령 — trap 이면 `trap`)](셸의 명령 자리가 아닌 낱말) · posrun {정의 첫 줄}(위치 인자를 명령 자리에서 돌리는 정의)."""

    def __init__(self) -> None:
        self.defs: list = []
        self.calls: list = []
        self.loads: list = []
        self.broken = False
        self.argcalls: list = []
        self.posrun: set = set()


def key_of(name: str, rel: str) -> str:
    """이름을 견주는 열쇠 — 파워셸은 대소문자를 가리지 않는다."""
    return name.casefold() if rel.endswith(PS_EXTS) else name


def read_powershell(root: pathlib.Path, rels: list) -> tuple[dict, str]:
    """파워셸 파일들의 사실 {경로: Facts} 와 못 읽은 까닭(읽었으면 빈 글). PowerShell 이 없으면 빈 사실과 까닭."""
    if not rels:
        return {}, ""
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        return read_powershell_text(root, rels), "PowerShell 이 없다 — 점 부름만 글로 읽었다"
    try:
        proc = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(PS_READER)],
                              input="\n".join(str(root / r) for r in rels), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=PS_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return read_powershell_text(root, rels), f"PowerShell 을 못 돌렸다({exc}) — 점 부름만 글로 읽었다"
    if proc.returncode != 0:
        why = f"PowerShell 읽기 종료 {proc.returncode}({proc.stderr.strip()[:200]}) — 점 부름만 글로 읽었다"
        return read_powershell_text(root, rels), why
    back = {os.path.normcase(str(root / r)): r for r in rels}
    out: dict = {}
    read: set = set()
    for line in proc.stdout.splitlines():
        part = line.split("\t")
        rel = back.get(os.path.normcase(part[1])) if len(part) > 1 else None
        if rel is None:
            continue
        facts = out.setdefault(rel, Facts())
        if part[0] == "D" and len(part) == 6:
            facts.defs.append((part[2], int(part[3]), int(part[4]), part[5] == "1"))
        elif part[0] == "C" and len(part) == 5:
            facts.calls.append((part[2], int(part[3]), part[4] == "1"))
        elif part[0] == "L" and len(part) == 4:
            facts.loads.append((int(part[2]), part[3]))
        elif part[0] == "F":
            read.add(rel)
        elif part[0] in "EU":
            facts.broken = True
    unread = [r for r in rels if r not in read]
    out.update(read_powershell_text(root, unread))
    return out, (f"{len(unread)} 개는 구문 나무로 못 읽어 점 부름만 글로 읽었다({', '.join(unread[:3])})" if unread else "")


def read_powershell_text(root: pathlib.Path, rels: list) -> dict:
    """PowerShell 을 못 쓸 때 파워셸 파일들의 사실 — 함수 정의(끝 줄을 몰라 첫 줄로 두고 노드로는 안 올린다) · 점 부름 · 점으로 실은
    파일만 글에서 줄로 읽는다. 함수 몸의 일반 부름은 명령 자리를 못 가려 안 읽는다."""
    out: dict = {}
    for rel in rels:
        facts = out.setdefault(rel, Facts())
        facts.broken = True
        try:
            text = (root / rel).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue

        def line_of(pos: int, text: str = text) -> int:
            return text.count("\n", 0, pos) + 1

        facts.defs = [(m["name"], line_of(m.start("name")), line_of(m.start("name")), True) for m in PS_TEXT_DEF.finditer(text)]
        facts.calls = [(m["name"], line_of(m.start("name")), True) for m in PS_TEXT_DOT.finditer(text)]
        facts.loads = [(line_of(m.start("path")), m["path"]) for m in PS_TEXT_LOAD.finditer(text)]
    return out


def mask_shell(text: str) -> str:
    """셸 글에서 부름을 읽지 말아야 할 자리를 가린 같은 길이의 글 — 따옴표 안(`$(…)` · `` `…` `` 안은 남긴다)은 `\\x01` 로,
    주석과 here-doc 몸은 빈칸으로. 줄바꿈은 그대로 둬 줄 번호가 안 바뀐다. 따옴표 안을 빈칸이 아닌 글자로 가리는 까닭 —
    `x="a b" f` 의 대입이 한 낱말로 남아야 그 뒤의 `f` 가 명령 자리로 읽힌다."""
    out = list(text)
    stack = [["top", 0]]
    heredocs: list = []
    i, n = 0, len(text)

    def hide(a: int, b: int, ch: str) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = ch

    while i < n:
        c, kind = text[i], stack[-1][0]
        if c == "\n" and heredocs and kind != "dq":
            start = i + 1
            for strip, tag in heredocs:
                while start < n:
                    end = text.find("\n", start)
                    end = n if end < 0 else end
                    body = text[start:end]
                    hide(start, end, " ")
                    start = end + 1
                    if (body.lstrip("\t") if strip else body).rstrip("\r") == tag:
                        break
            heredocs = []
            i = start
            continue
        if kind == "dq":
            if c == "\\":
                hide(i, i + 2, "\x01")
                i += 2
            elif c == '"':
                stack.pop()
                i += 1
            elif text.startswith("$(", i):
                stack.append(["sub", 0])
                i += 2
            elif c == "`":
                stack.append(["bt", 0])
                i += 1
            else:
                hide(i, i + 1, "\x01")
                i += 1
            continue
        if c == "\\":
            i += 2
        elif c == "'":
            ansi = text[i - 1:i] == "$"
            end = i + 1
            while end < n and text[end] != "'":
                end += 2 if ansi and text[end] == "\\" else 1
            hide(i + 1, end, "\x01")
            i = end + 1
        elif c == '"':
            stack.append(["dq", 0])
            i += 1
        elif c == "#" and (i == 0 or text[i - 1] in " \t\n;&|()"):
            end = text.find("\n", i)
            end = n if end < 0 else end
            hide(i, end, " ")
            i = end
        elif text.startswith("$(", i):
            stack.append(["sub", 0])
            i += 2
        elif c == "(":
            stack[-1][1] += 1
            i += 1
        elif c == ")":
            if kind == "sub" and stack[-1][1] == 0:
                stack.pop()
            elif stack[-1][1]:
                stack[-1][1] -= 1
            i += 1
        elif c == "`":
            if kind == "bt":
                stack.pop()
            else:
                stack.append(["bt", 0])
            i += 1
        elif text.startswith("<<", i) and not text.startswith("<<<", i):
            m = HEREDOC.match(text, i)
            if m:
                heredocs.append((text.startswith("<<-", i), m["tag"]))
                i = m.end()
            else:
                i += 2
        else:
            i += 1
    return "".join(out)


def block_end(masked: str, at: int) -> int:
    """`at` 자리의 여는 괄호(`{` · `(`)와 짝인 닫는 괄호의 자리. 짝이 없으면 글 끝."""
    open_, close = masked[at], "}" if masked[at] == "{" else ")"
    depth = 0
    for k in range(at, len(masked)):
        if masked[k] == open_:
            depth += 1
        elif masked[k] == close:
            depth -= 1
            if depth == 0:
                return k
    return len(masked)


def read_shell(root: pathlib.Path, rels: list) -> dict:
    """셸 파일들의 사실 {경로: Facts}. 못 읽은 파일은 broken 으로 둔다."""
    command_before = re.compile(SH_COMMAND_AT + r"$")
    word = re.compile(rf"(?<![\w$\-./=:\x01]){SH_NAME}(?=[ \t;&|)<>]|$)")
    out: dict = {}
    for rel in rels:
        facts = out.setdefault(rel, Facts())
        try:
            text = (root / rel).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            facts.broken = True
            continue
        masked = mask_shell(text)
        starts = [0] + [k + 1 for k, ch in enumerate(masked) if ch == "\n"]

        def line_at(pos: int, starts: list = starts) -> int:
            return bisect.bisect_right(starts, pos)

        spans = [(m["a"] or m["b"], line_at(m.start("a") if m["a"] else m.start("b")), line_at(block_end(masked, m.start("open"))))
                 for m in SH_DEF.finditer(masked)]
        facts.defs = [(name, s, e, any(o < s and e <= oe for _, o, oe in spans)) for name, s, e in spans]
        carried = False   # 앞 줄이 `\` 로 끝나 이 줄이 그 명령의 인자로 이어진다 — 줄 머리가 명령 자리가 아니다
        last = None       # 지금 읽는 명령 줄에서 가장 나중의 명령 자리 낱말 — 뒤따르는 낱말이 그 명령의 인자다(`\` 로 이은 줄까지)
        continued = [False]   # 줄마다 앞 줄이 `\` 로 이어졌나(1 부터)
        for no, (line, raw) in enumerate(zip(masked.split("\n"), text.split("\n")), 1):
            continued.append(line.rstrip().endswith("\\"))
            last = last if carried else None
            seen = False   # 이 명령의 첫 인자 낱말을 이미 만났나
            for m in SH_LOAD.finditer(line):
                path = re.match(r"\s*([\"']?)([^\"'\s;]+)\1", raw[m.start("path"):])
                facts.loads.append((no, path[2] if path else ""))
            for m in word.finditer(line):
                before, after = line[:m.start()], line[m.end():]
                pattern = after[:1] in (")", "|") and not re.search(r"\(\s*$", before)   # case 갈래의 무늬(`a|b)`) — `$(f)` 는 부름
                if pattern or re.match(r"[ \t]*\([ \t]*\)", after):
                    continue
                if (carried and not before.strip()) or not command_before.search(before):
                    if last is not None and (last == "trap" or not seen):   # 인자로 돌려 부를 수 있는 낱말 — 머리말 「인자로 돌려 부르는 이름」
                        facts.argcalls.append((m[0], no, last))
                    seen = True
                    continue
                facts.calls.append((m[0], no, False))
                last, seen = m[0], False
            carried = continued[-1]
        for m in SH_POSITIONAL.finditer(text):   # 위치 인자를 명령 자리에서 돌리는 정의 — 가려진 글에서 그 자리가 그대로 남은 것만(따옴표 · 주석 · here-doc 안은 가려진다)
            a, b = m.start(), m.end()
            if masked[a] != text[a] or masked[b - 1] != text[b - 1]:
                continue
            no = line_at(a)
            before = masked[starts[no - 1]:a]
            if not command_before.search(before) or (continued[no - 1] and not before.strip()):
                continue
            homes = [(start, name) for name, start, end, _ in facts.defs if start <= no <= end]
            if homes:
                facts.posrun.add(max(homes)[0])
    return out


def load_target(rel: str, text: str, known: set) -> str | None:
    """싣는 줄의 경로 글자가 가리키는 파일 — 앞의 변수 마디(`$PSScriptRoot\\` · `"$_dir/`)를 떼고 부르는 파일의 폴더 · 저장소 뿌리 ·
    끝이 같은 파일 하나 차례로 찾는다. 변수가 가운데 남거나 못 정하면 None."""
    tail = re.sub(r"^(?:\$\{?\w+\}?[\\/])+", "", text.replace("\\", "/"))
    if not tail or "$" in tail:
        return None
    folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
    for guess in (posixpath.normpath(posixpath.join(folder, tail)), posixpath.normpath(tail)):
        if guess in known:
            return guess
    tail = posixpath.normpath(tail).lstrip("./")
    ends = [k for k in known if k == tail or k.endswith("/" + tail)]
    return ends[0] if len(ends) == 1 else None


def together(facts: dict) -> dict:
    """파일마다 함께 놓일 수 있는 파일들 {경로: {경로}} — 그 파일이 싣는 파일(끝까지)과, 그 파일을 싣는 파일이 싣는 파일(끝까지).
    점으로 실으면 한 자리에서 이름을 함께 쓰므로, 싣는 쪽이 함께 실은 이웃 파일의 함수도 부를 수 있다."""
    known = set(facts)
    loads = {rel: {t for _, text in f.loads if (t := load_target(rel, text, known))} for rel, f in facts.items()}
    closure: dict = {}
    for rel in facts:
        seen, todo = {rel}, [rel]
        while todo:
            for nxt in loads.get(todo.pop(), ()):
                if nxt not in seen:
                    seen.add(nxt)
                    todo.append(nxt)
        closure[rel] = seen
    out = {rel: set(c) for rel, c in closure.items()}
    for loader, c in closure.items():
        for rel in c:
            out[rel] |= c
    return out


def enclosing(defs: list, line: int) -> tuple:
    """줄을 감싼 정의들의 첫 줄 — 안쪽부터. 맨 위 문장이면 빈 튜플."""
    return tuple(sorted((start for _, start, end, _ in defs if start <= line <= end), reverse=True))


def resolve(facts: dict) -> list:
    """부름마다 이름이 가리키는 정의 — (부르는 파일, 감싼 정의들의 첫 줄(안쪽부터 · 맨 위면 빈 튜플), 불린 파일, 불린 정의 줄, 부른 줄, 꼴) 목록.
    고르는 차례는 머리말 「이름 고르기」. 꼴은 `dot-call`(파워셸의 `. 함수`) · `powershell` · `shell` · `shell-argument`(셸의 인자로 돌려 부르는 이름)."""
    names: dict = {}
    for rel, f in facts.items():
        for name, start, _, _ in f.defs:
            names.setdefault(key_of(name, rel), {}).setdefault(rel, []).append(start)
    near = together(facts)
    out = []

    def pick(rel: str, name: str) -> tuple | None:
        """`rel` 안에서 `name` 이 가리키는 정의 (파일, 첫 줄) — 머리말 「이름 고르기」. 정해지지 않으면 None."""
        homes = names.get(key_of(name, rel), {})
        if rel in homes:
            pool = [rel]
        else:
            pool = [h for h in homes if h in near.get(rel, ()) and h.endswith(PS_EXTS) == rel.endswith(PS_EXTS)]
        return (pool[0], homes[pool[0]][0]) if len(pool) == 1 and len(homes[pool[0]]) == 1 else None

    for rel, f in facts.items():
        how = "powershell" if rel.endswith(PS_EXTS) else "shell"
        for name, line, dot in f.calls:
            hit = pick(rel, name)
            if hit:
                out.append((rel, enclosing(f.defs, line), hit[0], hit[1], line, "dot-call" if dot else how))
        for name, line, via in f.argcalls:
            hit = pick(rel, name)
            runner = None if via == "trap" else pick(rel, via)
            if hit and (via == "trap" or (runner and runner[1] in facts[runner[0]].posrun)):
                out.append((rel, enclosing(f.defs, line), hit[0], hit[1], line, "shell-argument"))
    return out
