"""이름 하나가 적힌 자리를 저장소 전체와 이웃 저장소에서 그때그때 찾아, 코드 · 설정 · 글로 가르고 코드면 어느 함수 안인지까지 댄다 — 그래프에 노드가 없는 상수 · 환경변수 · 필드 · 파일 이름도 답이 서게.

부르는 쪽 — ``graph_look.py``. ``scan`` 이 찾고(이웃 저장소만이면 ``doors``), ``graft`` 가 그래프에 없는 이름을 노드로 세워 함수와 같은 나무로 넓히게 한다.
색인을 두지 않는다 — ``git grep`` 이 저장소 전체를 1 초 안에 훑고, 지어 둔 색인은 고친 순간 낡는다.
⚠ git 은 한 번에 하나씩 띄운다 — 프로세스 시작에 다른 프로그램이 끼는 PC 에서는 함께 띄운 것 가운데 하나가 몇 초 늦게 시작하기도 해, 이 답을 기다리는 훅이 시한을 넘긴다. 빠르기는 이름 여럿을 한 번에 물어 얻는다.
이웃 저장소 — 같은 폴더에 나란히 있고 그래프를 지어 둔 저장소다. 거기서 뽑아 온 사본(``.graphifyignore`` 가 빼는 파일)은 안 센다.
가르는 것은 구문이 정하는 사실뿐이다 — 어느 파일의 몇 줄 · 어느 함수 안 · 맨 위에서 정하는 줄인가. 파이썬은 파이썬 자신의 구문 나무로 읽고, 그 밖의 말은 줄
첫 칸의 대입과 줄머리 주석 표시만 본다. 이 일과 상관있나 · 이름만 같은 다른 것인가는 부르는 모델이 읽고 가른다 — 그래서 찾은 줄은 하나도 안 버리고
어느 묶음엔가 싣는다.
못 보는 것 — 조각을 이어 붙여 만드는 이름, git 이 무시하는 파일.
"""
from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from graph_age import NOT_CODE, git_out  # noqa: E402
from graph_near import GRAPH  # noqa: E402
from graph_shape import line_no  # noqa: E402

PROSE = (".md", ".html", ".txt", ".svg", ".jsonl", ".log", ".csv", ".tsv", ".vtt")   # 사람이 읽는 글과 기록
HASH, SLASH = ("#", "<#"), ("//", "/*", "*")
REMARK = {".sh": HASH, ".ps1": HASH, ".psm1": HASH, ".js": SLASH, ".mjs": SLASH, ".cjs": SLASH, ".ts": SLASH, ".tsx": SLASH, ".cs": SLASH,
          ".rs": SLASH, ".c": SLASH, ".cmd": ("::", "rem ", "REM "), ".bat": ("::", "rem ", "REM ")}      # 코드의 끝 → 주석 줄의 머리
ASSIGN = r"(?:export\s+)?(?:const\s+|let\s+|var\s+|\$(?:script:|global:)?)?"      # 줄 첫 칸의 대입 앞에 오는 말 — 파이썬 밖
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@dataclass
class Found:
    """이름 하나의 자리 — 값은 다 {파일: 줄 번호들} 이고, 찾은 줄은 이 묶음들 가운데 하나에 꼭 든다."""
    defs: dict = field(default_factory=lambda: defaultdict(set))       # 코드의 맨 위 · 클래스 몸에서 정하는 줄
    uses: dict = field(default_factory=lambda: defaultdict(set))       # 그 밖의 코드 줄
    imports: dict = field(default_factory=lambda: defaultdict(set))    # 이름을 싣기만 하는 줄
    config: dict = field(default_factory=lambda: defaultdict(set))
    prose: dict = field(default_factory=lambda: defaultdict(set))
    remarks: dict = field(default_factory=lambda: defaultdict(set))    # 코드 파일 안의 주석 · 머리말
    outside: dict = field(default_factory=dict)                        # {이웃 저장소: ({파일: 줄들}, 사본이라 뺀 파일 수)}


class Shape:
    """파이썬 파일 하나를 구문 나무로 읽은 것 — 줄마다 무엇이 서나."""

    def __init__(self, text: str) -> None:
        self.docs: set[int] = set()          # 머리말이 덮는 줄
        self.imports: set[int] = set()
        self.made: dict = defaultdict(set)   # {이름: 맨 위 · 클래스 몸에서 정하거나 def · class 로 세우는 줄}
        self.spans: list = []                # (첫 줄, 끝 줄, 이름) — 함수 · 클래스
        self.code: set[int] = set()          # 구문이 서는 줄 — 여기 없는 줄은 주석이다
        self.visit(ast.parse(text), True)

    def visit(self, node: ast.AST, outer: bool) -> None:
        for n in ast.iter_child_nodes(node):
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                self.docs |= set(range(n.lineno, n.end_lineno + 1))
                continue
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                self.imports |= set(range(n.lineno, n.end_lineno + 1))
            if isinstance(n, DEFS):
                self.spans.append((n.lineno, n.end_lineno, n.name))
                self.made[n.name].add(n.lineno)
            if outer and isinstance(n, (ast.Assign, ast.AnnAssign)):
                for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name):
                            self.made[x.id].add(x.lineno)
            if isinstance(n, ast.Constant):      # 여러 줄 글자는 통째로 코드가 든 값이다
                self.code |= set(range(n.lineno, n.end_lineno + 1))
            elif hasattr(n, "lineno"):
                self.code |= {n.lineno, n.end_lineno}
            self.visit(n, outer and isinstance(n, (ast.ClassDef, ast.If, ast.Try)))


def shape_of(path: Path) -> Shape | None:
    """파이썬 파일의 구문 — 파이썬이 아니거나 못 읽으면 None."""
    if path.suffix.lower() != ".py":
        return None
    try:
        return Shape(path.read_text(encoding="utf-8-sig", errors="replace"))
    except (OSError, SyntaxError, ValueError, RecursionError):      # 되부름이 넘치는 것은 아주 깊게 겹친 식이다
        return None


def grep(root: Path, *names: str) -> list[tuple[str, int, str]]:
    """저장소에서 이 이름들 가운데 하나라도 낱말로 선 줄들 — (파일, 줄 번호, 줄). 없으면 빈 목록, git 저장소가 아니면 ``OSError``. 주소(``/api/…``)는 앞에
    호스트가 글자로 붙을 수 있어 낱말로 안 자르고 찾는다 — 주소는 하나만 준다."""
    said = git_out(root, "grep", "-nIFz" if names[0].startswith("/") else "-nIwFz", "--untracked", *(x for name in names for x in ("-e", name)))
    if said is None:                      # 못 찾음도 실패 종료라, 저장소인지를 따로 본다
        if not (root / ".git").exists():
            raise OSError(f"git 저장소의 뿌리가 아니라 이름을 못 찾는다 — {root}")
        return []
    rows = (row.split("\0", 2) for row in said.split("\n") if row.count("\0") >= 2)
    return [(rel, int(n), text) for rel, n, text in rows]


def neighbours_with_graph(root: Path) -> list[Path]:
    """나란히 있는 저장소 가운데 그래프를 지어 둔 것 — 워크트리(``.git`` 이 파일이다)는 같은 저장소라 뺀다."""
    try:
        return sorted(p for p in root.parent.iterdir() if p != root and (p / GRAPH).is_file() and (p / ".git").is_dir())
    except OSError:
        return []


def copied(repo: Path) -> set[str]:
    """이 저장소가 다른 데서 뽑아 온 사본들."""
    if not (repo / ".graphifyignore").is_file():
        return set()
    return set((git_out(repo, "ls-files", "-ci", "--exclude-from=.graphifyignore") or "").split("\n"))


def namesakes(repo: Path, name: str) -> list[str]:
    """이 저장소가 제 것으로 든 같은 이름의 파일들 — 있으면 거기서 이 이름을 적은 줄은 그 파일을 말하는 것일 수 있다."""
    return sorted(set((git_out(repo, "ls-files", f":(glob)**/{name}") or "").split("\n")) - copied(repo) - {""})


def next_door(repo: Path, names: list[str]) -> dict[str, tuple[dict, int]]:
    """이웃 저장소에서 이름마다 선 자리와, 뽑아 온 사본이라 뺀 파일 수 — {이름: ({파일: 줄들}, 수)}. 안 선 이름은 뺀다."""
    rows = grep(repo, *names)
    copies, out = copied(repo) if rows else set(), {}
    for name in names:
        word = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.ASCII)      # git 의 `-w` 와 같은 금 — 여럿을 함께 물은 줄을 이름으로 도로 가른다
        mine = rows if len(names) == 1 else [row for row in rows if word.search(row[2])]
        places = defaultdict(set)
        for rel, n, _ in mine:
            if rel not in copies:
                places[rel].add(n)
        if mine:
            out[name] = places, len({rel for rel, _, _ in mine} & copies)
    return out


def doors(names: list[str], root: Path) -> dict[str, dict]:
    """이름마다 그 이름이 선 이웃 저장소들 — {이름: {저장소: ({파일: 줄들}, 사본이라 뺀 파일 수)}}."""
    out = {name: {} for name in names}
    for repo in neighbours_with_graph(root):
        for name, found in next_door(repo, list(out)).items():
            out[name][repo.name] = found
    return out


def scan(name: str, root: Path) -> Found:
    """이름 하나의 자리를 다 모은다."""
    rows, out = grep(root, name), Found(outside=doors([name], root)[name])
    assigned, shapes = re.compile(rf"{ASSIGN}{re.escape(name)}\s*=(?!=)"), {}
    for rel, n, text in rows:
        low = rel.lower()
        end = "." + low.rsplit(".", 1)[-1] if "." in low.rsplit("/", 1)[-1] else ""
        if rel not in shapes:
            shapes[rel] = shape_of(root / rel)
        shape = shapes[rel]
        if shape:
            kind = (out.defs if n in shape.made[name] else out.imports if n in shape.imports else out.remarks if n in shape.docs or n not in shape.code
                    else out.uses)
        elif end in PROSE:
            kind = out.prose
        elif end in NOT_CODE or end and end != ".py" and end not in REMARK:
            kind = out.config
        else:
            kind = out.remarks if text.lstrip().startswith(REMARK.get(end, HASH)) else out.defs if assigned.match(text) else out.uses
        kind[rel].add(n)
    return out


def value_at(path: Path, line: int) -> str:
    """그 줄이 맨 위에서 정하는 값의 이름 — 아니면 빈 글자."""
    shape = shape_of(path)
    if shape:
        starts = {first for first, _, _ in shape.spans}
        return next((w for w, lines in shape.made.items() if line in lines and line not in starts), "")
    rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hit = re.match(ASSIGN + r"([A-Za-z_]\w*)\s*=(?!=)", rows[line - 1]) if 0 < line <= len(rows) else None
    return hit[1] if hit else ""


class Holders:
    """코드의 줄이 어느 함수 안인가 — 파이썬은 구문 나무가, 그 밖의 말은 들여쓰기로 감싼 줄에 서는 그래프의 함수가 답이다."""

    def __init__(self, web, root: Path) -> None:
        self.web, self.root, self.text, self.shapes = web, root, {}, {}
        self.starts, self.files = defaultdict(dict), {}      # {파일: {함수가 서는 줄: id}}
        for i, n in web.nodes.items():
            if n.get("file_type") != "code":
                continue
            if web.whole(i):
                self.files[web.file(i)] = i
            elif n["label"].endswith("()") or n["label"][:1].isupper():
                self.starts[web.file(i)][line_no(n.get("source_location"))] = i

    def stand(self, i: str, label: str, rel: str, line: int = 0) -> str:
        """그래프에 아직 없는 함수 · 파일의 노드를 세운다."""
        self.web.nodes.setdefault(i, {"id": i, "label": label, "source_file": rel, "source_location": f"L{line}", "file_type": "code"})
        return i

    def top(self, rel: str) -> str:
        if rel not in self.files:
            self.files[rel] = self.stand(f"@{rel}", rel.rsplit("/", 1)[-1], rel)
        return self.files[rel]

    def of(self, rel: str, line: int) -> str:
        """그 줄을 감싼 함수의 id — 없으면 파일의 맨 위."""
        if rel not in self.shapes:
            self.shapes[rel] = shape_of(self.root / rel)
        if shape := self.shapes[rel]:
            inside = [(last - first, first, name) for first, last, name in shape.spans if first <= line <= last]
            return self.named(rel, *min(inside)[1:]) if inside else self.top(rel)
        if rel not in self.text:
            self.text[rel] = (self.root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        rows = self.text[rel]
        indent = len(rows[line - 1]) - len(rows[line - 1].lstrip())
        for n in range(line - 1, 0, -1):
            deep = len(rows[n - 1]) - len(rows[n - 1].lstrip())
            if rows[n - 1].strip() and deep < indent:
                if n in self.starts[rel]:
                    return self.starts[rel][n]
                indent = deep
        return self.top(rel)

    def named(self, rel: str, line: int, name: str) -> str:
        """이 이름의 함수 — 그래프를 지은 뒤 줄이 밀렸을 수 있어 이름으로 찾고, 같은 이름이 여럿이면 가까운 것이다."""
        same = [(abs(at - line), i) for at, i in self.starts[rel].items() if self.web.nodes[i]["label"].removesuffix("()").lstrip(".") == name]
        return min(same)[1] if same else self.stand(f"@{rel}::{name}", name + "()", rel, line)


def graft(web, name: str, found: Found, holders: Holders, only: str = "") -> tuple[list[str], dict]:
    """그래프에 없는 이름을 노드로 세워 쓰는 함수들과 잇는다 — (정해진 파일마다의 id, 어느 것을 쓰는지 못 가른 {파일: 줄들}). 정해진 데가
    없는 이름(환경변수 · 글자로만 쓰는 이름)은 노드 하나다. 여러 파일이 같은 이름을 정하면, 저마다 제 파일의 것과 그 파일만 싣는 파일의 것을 갖는다."""
    homes = sorted(found.defs) or [""]
    made = {}
    for home in homes:
        at = min(found.defs[home]) if home else 0
        made[home] = f"@@{home}::{name}"
        web.nodes[made[home]] = {"id": made[home], "label": name, "source_file": home, "source_location": f"L{at}", "file_type": "code"}
    unsure = {}
    for rel, lines in sorted((*found.uses.items(), *((h, found.defs[h] - {min(found.defs[h])}) for h in homes if h))):
        near = homes if len(homes) == 1 else [h for h in homes if h == rel] or [h for h in homes if (rel, h) in web.leans]
        if len(near) != 1:
            unsure[rel] = lines
            continue
        for n in lines:
            web.up[made[near[0]]][holders.of(rel, n)].add(n)
    return [i for home, i in made.items() if not only or home == only], unsure
