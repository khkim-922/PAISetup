"""이름 하나를 누가 쓰고 무엇에 기대는지 한 단씩 넓혀 가며 나무로 낸다 — 함수 · 클래스 · 상수 · 환경변수 · 필드 · 파일 · 폴더(스킬) 어느 이름이든, 그 이름을 적은 설정 · 글 · 이웃 저장소까지.

    graph.sh look <물음> [<물음> …] [--depth N] [--up | --down] [--all]

물음 — ``<파일>:<줄>``(그 줄을 품은 함수) · ``<파일>::<이름>`` · ``<이름>``(``Desk._open`` · ``_open()`` · ``RETRY_S`` · ``PAISETUP_SITE``) ·
주소(``/api/…``) · ``<파일>`` · ``<폴더>``(이웃 — 단이 없다). 파일 · 폴더는 그래프에 하나뿐이면 이름만 줘도 된다.
--depth N   몇 단까지(기본 1). --up 부르는 쪽만(고치면 닿는 데) · --down 기대는 쪽만(흐름 따라가기) · --all 접지 않고 다 편다.
내는 것 — 부르는 쪽의 줄 번호는 부르는 자리이고 기대는 쪽은 정의된 자리다. 함수는 가장 가까운 단에 한 번만 펴고, 다른 가지에서 또 만나면 그 줄 끝에
「다른 가지에도」로 이름만 댄다. 한 가지가 넓으면(``FAN``) 나머지를 파일마다의 수로 접는다 — 접힌 것이 있으면 그 수가 늘 보인다.
함수에는 그래프가 못 이은 자리(글자로 부름 · 값으로 넘김)도 따로 댄다. 상수 · 환경변수는 쓰는 함수가 1 단이고 그 함수를 부르는 쪽이 2 단이다.
종료 0 · 못 찾은 것이 있으면 까닭을 대고 4 · 인자가 틀리면 2. 그래프를 짓지도 고치지도 않는다.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from graph_age import NOT_CODE  # noqa: E402
from graph_names import PROSE, Found, Holders, doors, graft, namesakes, scan, value_at  # noqa: E402
from graph_near import LINKS, edited_since, folder_near, graph_of, loaded, near  # noqa: E402
from graph_shape import line_no  # noqa: E402

FAN = 12            # 한 가지에서 펴는 수 — 넘는 것은 접는다
LIMIT = 60          # 한 방향에서 펴는 줄 수 — 차면 더 깊은 단은 수만 댄다
SAME = 3            # 이름이 같은 것이 이보다 많으면 자리만 댄다
FOLD_FILES = 5      # 접은 줄에서 수를 대는 파일 수
PLACES = 8          # 설정 · 글 · 이웃 저장소에서 자리를 대는 파일 수
TWINS = "같은 이름을 정하는 다른 자리"
DECISION = re.compile(r"(?:^|/)(?:decisions|adr)/(\d+)-")      # 결정 기록 — 번호로만 댄다
NAMES_CACHE = "code-impact-names.txt"      # graph.json 곁 — 자리가 하나로 좁혀지는 함수 · 클래스의 이름. 검색마다 큰 그래프를 안 열게 한다
DRIVE = re.compile(r"^/([A-Za-z])(?=/)")      # Git Bash 의 드라이브 꼴 — /c/… 는 C:/… 다
CODE_PATH = re.compile(r"[/\\]|\.(?:py|js|mjs|sh|ps1)\b")
TELLING = 12         # 고치는 글의 조각이 이 글자 수를 넘어야 파일에서 자리를 짚는다 — 짧은 것은 아무 데나 맞는다
QUOTED = re.compile(r"""('''|\"\"\"|['"])(.+?)(?<!\\)\1""", re.S)
SED_OLD = re.compile(r"[\d,$]*s([/|#,@])((?:\\.|(?!\1).)+)\1")      # sed 의 바꾸기 — 둘째 묶음이 옛 글이다
UNQUOTE = {r"\n": "\n", r"\t": "\t", r"\'": "'", r'\"': '"', r"\\": "\\"}


def slashed(text: object) -> str:
    return str(text or "").replace("\\", "/")


def bare(label: str) -> str:
    """노드 이름표에서 괄호와 앞의 점을 뗀 이름."""
    return label.removesuffix("()").lstrip(".")


class Web:
    """그래프 하나를 함수에서 함수로 건너가는 꼴로 — ``up`` 은 부르는 쪽, ``down`` 은 기대는 쪽이고 값은 그 줄 번호들이다."""

    def __init__(self, graph: dict) -> None:
        self.nodes = {n["id"]: n for n in graph["nodes"] if n.get("source_file") and not slashed(n["source_file"]).endswith(NOT_CODE)}
        self.up: dict = defaultdict(lambda: defaultdict(set))
        self.down: dict = defaultdict(lambda: defaultdict(set))
        self.owner: dict = {}
        self.leans: set = set()      # (기대는 파일, 그 파일이 싣거나 부르는 파일)
        for e in graph["links"]:
            a, b = e["source"], e["target"]
            if a not in self.nodes or b not in self.nodes or a == b:
                continue
            if e.get("relation") == "method":
                self.owner[b] = bare(self.nodes[a]["label"])
            elif e.get("relation") in LINKS:
                self.up[b][a] |= {line_no(s.get("source_location")) for s in (e, *(e.get("also_seen") or ()))}
                self.down[a][b].add(line_no(self.nodes[b].get("source_location")))
                self.leans.add((self.file(a), self.file(b)))

    def file(self, i: str) -> str:
        return slashed(self.nodes[i]["source_file"])

    def callable(self, i: str) -> bool:
        """함수 · 클래스인가 — graphify 가 다는 표시로 가르고, 표시가 없는 채움의 노드는 괄호 든 이름표로 가른다."""
        return bool(self.nodes[i].get("_callable")) or self.nodes[i]["label"].endswith("()")

    def whole(self, i: str) -> bool:
        """함수가 아니라 파일 전체를 뜻하는 노드인가 — 맨 위 줄에서 부르거나 파일째 싣는 자리다."""
        return self.nodes[i]["label"] == self.file(i).rsplit("/", 1)[-1]

    def name(self, i: str) -> str:
        label = self.nodes[i]["label"].lstrip(".")
        return "(파일 맨 위)" if self.whole(i) else f"{self.owner[i]}.{label}" if i in self.owner else label


def pieces(web: Web, rel: str, name: str, line: int) -> list[str]:
    """찾는 함수 · 클래스의 id 들 — 줄을 주면 그 줄 위에서 가장 가까이 선 것 하나, 아니면 이름이 같은 것."""
    at = {i: line_no(n.get("source_location")) for i, n in web.nodes.items()
          if n.get("file_type") == "code" and (n["label"].endswith("()") or n["label"][:1].isupper()) and (not rel or web.file(i) == rel)}
    if line:
        above = [i for i, start in at.items() if start and start <= line]
        return [max(above, key=at.__getitem__)] if above else []
    owner, _, last = name.removesuffix("()").rpartition(".")
    return sorted((i for i, start in at.items() if start and bare(web.nodes[i]["label"]) == last and (not owner or web.owner.get(i) == owner)),
                  key=lambda i: (web.file(i), at[i]))


def spread(web: Web, start: str, side: dict, depth: int, fold: bool) -> tuple[dict, list[int]]:
    """가까운 단부터 넓힌 가지 — ({함수: (편 것, 접은 것, 다른 가지에서 편 것)}, 단마다의 함수 수). 파일 전체 노드에서는 더 안 넓힌다 —
    그 파일을 싣는 데가 다 딸려 와 이 함수와 상관없는 것이 섞인다."""
    seen, rows, counts, shown = {start}, {}, [], 0
    layer = [start]
    for _ in range(depth):
        found: list[str] = []
        for i in layer:
            near_by = sorted(side[i], key=lambda j: (web.file(j), min(side[i][j]))) if i in side and not (web.whole(i) and i != start) else []
            fresh = [j for j in near_by if j not in seen]
            seen.update(fresh)
            room = min(FAN, max(LIMIT - shown, 0)) if fold else len(fresh)
            if len(fresh) == room + 1:      # 하나를 접은 줄은 편 줄보다 짧지 않다
                room += 1
            rows[i] = (fresh[:room], fresh[room:], [j for j in near_by if j not in fresh and j != start])
            shown += len(rows[i][0])
            found += fresh
        counts.append(len(found))
        layer = [j for i in layer for j in rows[i][0]]
        if not layer:
            break
    return rows, counts


def drawn(web: Web, start: str, side: dict, rows: dict, late: set[str]) -> list[str]:
    """가지들의 줄 — 시작 함수와 같은 폴더의 파일은 이름만 적고, 그래프 뒤에 고친 파일은 줄 번호에 ``*`` 를 단다."""
    home = web.file(start).rpartition("/")[0]

    def short(path: str) -> str:
        folder, _, base = path.rpartition("/")
        return base if folder == home else path

    def branch(i: str, level: int, pad: str) -> list[str]:
        fresh, folded, again = rows.get(i, ((), (), ()))
        out = []
        for k, j in enumerate(fresh):
            last = k == len(fresh) - 1 and not folded
            lines = ",".join(map(str, sorted(side[i][j])))
            seen = [web.name(x) for x in rows.get(j, ((), (), ()))[2]]
            more = f" — 다른 가지에도: {', '.join(seen[:FAN])}" + (f" 외 {len(seen) - FAN}" if len(seen) > FAN else "") if seen else ""
            out.append(f"{pad}{'└' if last else '├'} {level}단 {web.name(j)}  {short(web.file(j))}:{lines}{'*' if web.file(j) in late else ''}{more}")
            out += branch(j, level + 1, pad + ("   " if last else "│  "))
        if folded:
            files = Counter(short(web.file(j)) for j in folded).most_common()
            rest = f" · 그 밖 파일 {len(files) - FOLD_FILES}" if len(files) > FOLD_FILES else ""
            out.append(f"{pad}└ {level}단 접음 {len(folded)} — " + " · ".join(f"{f} {n}" for f, n in files[:FOLD_FILES]) + rest)
        return out
    return branch(start, 1, "")


def tree(web: Web, start: str, root: Path, at: Path, args: argparse.Namespace) -> str:
    """함수 하나의 글."""
    value = start.startswith("@@")      # 그래프에 없어 찾아서 세운 이름 — 기대는 것이 없다
    sides = [(t, s) for t, s, skip in (("쓰는 쪽" if value else "부르는 쪽", web.up, args.down), ("기대는 것", web.down, args.up or value)) if not skip]
    grown = [(title, side, *spread(web, start, side, args.depth, not args.all)) for title, side in sides]
    files = {web.file(start)} | {web.file(j) for _, _, rows, _ in grown for fresh, _, _ in rows.values() for j in fresh}
    late = {f for f in files if edited_since(root / f, at)}
    place = f"{web.file(start)}:{line_no(web.nodes[start].get('source_location'))}{'*' if web.file(start) in late else ''}" if web.file(start) else "— 코드가 정하는 자리는 없다(환경변수 · 글자로 쓰는 이름)"
    out = [f"[코드 그래프] {web.name(start)}  {place}"]
    for title, side, rows, counts in grown:
        said = " · ".join(f"{n}단 {c}" for n, c in enumerate(counts, 1) if c)
        out += [f"{title} — {said or ('그래프에는 없다(글자 · 표로 부르는 것은 못 본다)' if args.brief else '없다')}", *drawn(web, start, side, rows, late)]
        if any(folded for _, folded, _ in rows.values()):
            out.append("접힌 것은 그 가지의 함수를 다시 묻거나 --all 로 편다. 접힌 가지의 다음 단은 안 셌다")
    if late:
        out.append("* 그래프를 지은 뒤 고친 파일이다 — 줄이 밀렸거나 새 연결이 빠졌을 수 있다. graph.sh update . 로 맞춘다")
    return "\n".join(out)


def named(path: Path, graphs: dict, here: Path | None = None) -> Path | None:
    """이름이나 끝쪽 경로만 준 파일의 온전한 자리 — 그래프에 그렇게 끝나는 파일이 없으면 None, 여럿이면 ``LookupError``."""
    at, tail = graph_of((here or Path.cwd()) / "x"), "/" + path.as_posix().removeprefix("./")
    files = {slashed(n.get("source_file")) for n in loaded(at, graphs)["nodes"]} if at else set()
    hits = sorted(f for f in files if ("/" + f).endswith(tail))
    if len(hits) > 1:
        raise LookupError(f"같은 이름의 파일이 {len(hits)} 곳이다 — {', '.join(hits[:FAN])}")
    return at.parent.parent / hits[0] if hits else None


def spots(title: str, places: dict) -> list[str]:
    """{파일: 줄들} 한 줄 — 많이 나오는 파일부터 ``PLACES`` 개, 나머지는 수로."""
    order = sorted(places, key=lambda f: (-len(places[f]), f))
    rest = f" · 그 밖 파일 {len(order) - PLACES}" if len(order) > PLACES else ""
    lines = lambda f: ",".join(map(str, sorted(places[f])[:3])) + ("…" if len(places[f]) > 3 else "")  # noqa: E731
    return [f"{title} {len(order)} — " + " · ".join(f"{f}:{lines(f)}" for f in order[:PLACES]) + rest] if order else []


def around(found: Found) -> list[str]:
    """코드의 부름 밖에서 이 이름을 적은 자리들."""
    told = {f: hit[1] for f in found.prose if (hit := DECISION.search(f))}
    papers = sorted(set(told.values()), reverse=True)
    more = f" · 그 앞 {len(papers) - PLACES}" if len(papers) > PLACES else ""
    return [*spots("설정 · 표", found.config), *spots("글", {f: x for f, x in found.prose.items() if f not in told}),
            *([f"결정 기록 {len(papers)} — {' · '.join(papers[:PLACES])}{more}"] if papers else []), *spots("코드의 주석 · 머리말", found.remarks), *spots("싣기만 하는 줄", found.imports),
            *(line for repo, (places, copies) in found.outside.items()
              for line in spots(f"이웃 저장소 {repo}{f'(뽑아 온 사본 {copies} 파일은 뺐다)' if copies else ''}", places))]


def met(paths: list[Path], graphs: dict) -> dict[Path, str]:
    """처음 읽는 파일마다의 이웃 글 — 훅이 부른다. 그래프가 없는 자리의 파일은 글이 비고, 그래프를 못 읽은(다시 짓는 중이다) 파일은 답에서 빠진다.
    이웃 저장소에는 파일 이름을 저장소마다 한 번에 묶어 묻는다."""
    at, out = {path: graph_of(path.resolve()) for path in paths}, {}
    roots = {graph.parent.parent for graph in at.values() if graph}
    beside = {root: doors([p.name for p in paths if at[p] and at[p].parent.parent == root], root) for root in roots}
    for path in paths:
        try:
            out[path] = met_one(path, at[path].parent.parent, beside, graphs) if at[path] else ""
        except (OSError, ValueError, KeyError):
            continue
    return out


def met_one(path: Path, root: Path, beside: dict, graphs: dict) -> str:
    """파일 하나의 이웃 글 — 이 저장소의 이웃에, 이웃 저장소의 코드 · 설정이 이 파일 이름을 적은 자리(``beside`` — {뿌리: ``doors`` 의 답})를 더한다."""
    outside = []
    for repo, (places, _) in beside[root][path.name].items():
        places = {f: lines for f, lines in places.items() if not f.lower().endswith(PROSE)}
        if places and (same := namesakes(root.parent / repo, path.name)):
            more = f" 외 {len(same) - 1}" if len(same) > 1 else ""
            outside.append(f"이웃 저장소 {repo} — 같은 이름의 파일이 거기에도 있다({same[0]}{more}). 이 이름을 적은 코드 · 설정 {len(places)} 파일이 어느 쪽 말인지는 look 으로 연다")
        else:
            outside += spots(f"이웃 저장소 {repo} 에서 이 이름을 적은 코드 · 설정", places)
    return near(path, graphs, outside)


def unlinked(web: Web, found: Found, ids: list[str], root: Path) -> list[str]:
    """코드가 이 함수의 이름을 쓰는데 그래프의 부름에는 없는 줄들 — 어느 함수 안인지와 함께."""
    callers = {j for i in ids for j in web.up[i]}
    holders, rows = Holders(web, root), defaultdict(set)
    for rel, lines in found.uses.items():
        for n in lines:
            if (j := holders.of(rel, n)) not in callers and j not in ids:
                rows[f"{rel} {web.name(j)}"].add(n)
    shown = {(web.file(i), line_no(web.nodes[i].get("source_location"))) for i in ids}
    others = {rel: left for rel, lines in found.defs.items() if (left := {n for n in lines if (rel, n) not in shown})}
    return [*spots("그래프가 못 이은 자리(글자로 부름 · 값으로 넘김 · 같은 이름의 다른 것)", rows), *spots(TWINS, others)]


def value(web: Web, name: str, rel: str, root: Path, at: Path, args: argparse.Namespace) -> str:
    """그래프에 노드가 없는 이름(상수 · 환경변수 · 필드 · 설정 열쇠)의 글 — 아무 데도 없으면 ``LookupError``."""
    found = scan(name, root)
    if not (found.defs or found.uses):
        if rest := around(found):
            return "\n".join([f"[코드 그래프] {name} — 코드에는 없고 아래에만 적혔다", *rest])
        raise LookupError(f"어디에도 없는 이름이다 — {name}. 이 저장소의 파일 전부와 그래프를 지어 둔 이웃 저장소를 봤다")
    ids, unsure = graft(web, name, found, Holders(web, root), rel if rel in found.defs else "")
    if len(ids) > SAME:
        places = "\n".join(f"- {web.file(i)}:{line_no(web.nodes[i].get('source_location'))} — 쓰는 함수 {len(web.up[i])}" for i in ids[:LIMIT])
        rest = f"\n- 그 밖 {len(ids) - LIMIT}" if len(ids) > LIMIT else ""
        return f"[코드 그래프] {name} — {len(ids)} 파일이 저마다 정한다. 하나를 <파일>::{name} 으로 다시 묻는다\n{places}{rest}"
    return "\n".join(["\n\n".join(tree(web, i, root, at, args) for i in ids), *spots("어느 것인지 못 가른 자리", unsure),
                      *spots(TWINS, {f: lines for f, lines in found.defs.items() if f != rel} if rel in found.defs else {}), *around(found)])


def folder(name: str, graphs: dict) -> str:
    """폴더(스킬) 하나의 이웃 — 그런 폴더가 그래프에 없으면 빈 글자."""
    at = graph_of(Path.cwd() / "x")
    if at is None:
        return ""
    tail = "/" + slashed(name).strip("/").removeprefix("./") + "/"
    hits = {("/" + f)[1:("/" + f).index(tail) + len(tail) - 1] for n in loaded(at, graphs)["nodes"] if tail in "/" + (f := slashed(n.get("source_file")))}
    said = [folder_near(rel, loaded(at, graphs), at.parent.parent) for rel in sorted(hits, key=lambda r: (r.count("/"), r))[:SAME]]
    return "\n\n".join(said)


def look(ask: str, graphs: dict, args: argparse.Namespace) -> str:
    """물음 하나의 답 — 못 찾으면 ``LookupError``, 그래프를 못 읽으면 ``OSError`` · ``ValueError``."""
    ask = DRIVE.sub(r"\1:", ask) if os.name == "nt" else ask
    hit = re.fullmatch(r"(.+?)(?:::(.+)|:L?(\d+))?", ask)
    path, name, line = Path(hit.group(1)), hit.group(2) or "", int(hit.group(3) or 0)
    plain, beside = not name and not line and not path.is_file(), []
    if plain and (said := folder(ask, graphs)):
        at = graph_of(Path.cwd() / "x")
        web = Web(loaded(at, graphs))
        if not any(web.callable(i) for i in pieces(web, "", ask, 0)):
            found = scan(Path(ask).name, at.parent.parent)
            return "\n".join([said, *spots("이름으로 부르거나 적은 코드", found.defs | found.uses), *around(found)])
        beside = [f"같은 이름의 폴더도 있다 — {ask}/ 로 묻는다"]
    if plain and ask.startswith("/"):      # 주소다 — 끝 낱말로 줄이면 남의 이름과 섞인다
        path, name = Path.cwd() / "x", ask
    elif not path.is_file() and (name or line or CODE_PATH.search(ask)):
        if here := named(path, graphs):
            path = here
        elif plain:
            path, name, beside = Path.cwd() / "x", path.name, [f"이 저장소의 그래프에 {ask} 라는 파일은 없다 — 위는 그 이름이 적힌 자리다"]
        else:
            raise LookupError(f"그런 파일이 없다 — {path}")
    elif not path.is_file():
        path, name = Path.cwd() / "x", ask
    path = path.resolve()
    if not name and not line:
        said = near(path, graphs) or f"[코드 그래프] {path.name} — 이웃 파일이 그래프에 없다"
        home = graph_of(path)
        found = scan(path.name, home.parent.parent) if home else Found()
        return "\n".join([said, *spots("이름으로 부르거나 적은 코드", found.uses), *around(found),
                          *(["단은 함수에만 있다 — <파일>:<줄> 로 묻는다"] if args.depth > 1 else [])])
    at = graph_of(path)
    if at is None:
        raise LookupError("이 저장소에는 그래프가 없다 — graph.sh update . 로 짓는다")
    root = at.parent.parent
    web = Web(loaded(at, graphs))
    rel = path.relative_to(root).as_posix() if path.is_file() else ""
    if line and (top := value_at(path, line)):
        name, line = top, 0
    found = pieces(web, rel, name, line)
    if not any(web.callable(i) for i in found):      # graphify 는 상수를 몇 언어에서만, 그것도 일부만 노드로 든다
        return "\n".join([value(web, name or path.name, rel, root, at, args), *beside])
    if len(found) > SAME:
        places = "\n".join(f"- {web.name(i)}  {web.file(i)}:{line_no(web.nodes[i].get('source_location'))}" for i in found)
        return "\n".join([f"[코드 그래프] {ask} — 같은 이름이 {len(found)} 곳이다. 하나를 <파일>:<줄> 로 다시 묻는다", places, *beside])
    trees = "\n\n".join(tree(web, i, root, at, args) for i in found)
    if args.brief or args.down:
        return "\n".join([trees, *beside])
    where = scan(bare(web.nodes[found[0]]["label"]), root)
    return "\n".join([trees, *unlinked(web, where, found, root), *around(where), *beside])


def known_names(at: Path, graphs: dict) -> set[str]:
    """검색 순간에 답을 붙일 이름들 — 정의가 ``SAME`` 곳 이하인 함수 · 클래스. 그래프가 새로 지어졌으면 다시 뽑아 적는다."""
    cache = at.with_name(NAMES_CACHE)
    if cache.is_file() and cache.stat().st_mtime >= at.stat().st_mtime:
        return set(cache.read_text(encoding="utf-8").split())
    count = Counter(bare(n["label"]) for n in Web(loaded(at, graphs)).nodes.values()
                    if n.get("file_type") == "code" and (n["label"].endswith("()") or n["label"][:1].isupper()))
    names = {w for w, n in count.items() if n <= SAME}
    cache.write_text("\n".join(sorted(names)), encoding="utf-8")
    return names


def asked(words: list[str], place: Path, graphs: dict) -> dict[str, str]:
    """글자로 찾는 낱말 가운데 이 자리의 그래프가 아는 함수 · 클래스마다 부르는 쪽 한 단 — 훅이 검색 결과 곁에 붙인다."""
    at = graph_of(place / "x")
    hits = [w for w in words if w in known_names(at, graphs)] if at else []
    if not hits:
        return {}
    web, args = Web(loaded(at, graphs)), argparse.Namespace(depth=1, up=True, down=False, all=False, brief=True)
    return {w: "\n".join(tree(web, i, at.parent.parent, at, args) for i in found) for w in hits if (found := pieces(web, "", w, 0))}


def touched(text: str, rows: list[str], script: bool = True) -> set[int]:
    """고치는 글(``text``)이 대는 줄들 — 그 글에 통째로 들었거나 조각을 품은, 이 파일에 하나뿐인 줄. 흔한 줄은 안 고치는 함수까지 짚는다.
    조각은 스크립트면 따옴표 안의 글(sed 의 바꾸기면 옛 글)이고, 아니면 그 글의 줄이다."""
    count = Counter(row.strip() for row in rows)
    hits = {n for n, row in enumerate(rows, 1) if len(row.strip()) >= TELLING and count[row.strip()] == 1 and row.strip() in text}
    for said in [said for _, said in QUOTED.findall(text)] if script else [text]:
        if script and (old := SED_OLD.match(said)):
            said = re.sub(r"\\(\W)", r"\1", old[2])
        for part in (re.sub(r"""\\[nt'"\\]""", lambda m: UNQUOTE[m[0]], said) if script else said).split("\n"):
            at = [n for n, row in enumerate(rows, 1) if part.strip() in row] if len(part.strip()) >= TELLING else []
            hits.update(at if len(at) == 1 else ())
    return hits


def changing(text: str, files: list[str], places: list[Path], graphs: dict, script: bool = True) -> dict[str, str]:
    """고치려는 글이 닿는 함수마다 {``파일::이름``: 부르는 쪽 한 단} — 부르는 쪽이 많은 것부터. 훅이 고치는 순간에 붙인다.
    ``files`` 는 그 글이 적은 파일 이름이고 ``places`` 의 폴더에서, 없으면 그래프에서 끝쪽 경로로 찾는다. 부르는 쪽이 없는 함수와 맨 위의 줄은 뺀다."""
    out, webs, args = [], {}, argparse.Namespace(depth=1, up=True, down=False, all=False, brief=True)
    for name in dict.fromkeys(files):
        path = next((p for at in places if (p := at / name).is_file()), None)
        try:
            path = (path or named(Path(slashed(name)), graphs, places[-1]) or Path()).resolve()
        except LookupError:
            continue
        if not path.is_file() or not (at := graph_of(path)):
            continue
        root = at.parent.parent
        rel, rows = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8", errors="replace").splitlines()
        if lines := touched(text, rows, script):
            if at not in webs:
                web = Web(loaded(at, graphs))
                webs[at] = web, Holders(web, root)
            web, holders = webs[at]
            out += [(len(web.up[i]), f"{rel}::{web.name(i)}", tree(web, i, root, at, args))
                    for i in dict.fromkeys(holders.of(rel, n) for n in sorted(lines)) if i in web.up and web.up[i] and not web.whole(i)]
    return {key: said for _, key, said in sorted(out, key=lambda row: -row[0])}


def steps(text: str) -> int:
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("1 이상이다")
    return n


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="graph.sh look", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("asks", nargs="+", metavar="물음")
    parser.add_argument("--depth", type=steps, default=1, metavar="N")
    way = parser.add_mutually_exclusive_group()
    way.add_argument("--up", action="store_true")
    way.add_argument("--down", action="store_true")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args(argv, argparse.Namespace(brief=False))
    graphs, code = {}, 0
    for ask in args.asks:
        try:
            print(look(ask, graphs, args))
        except (LookupError, OSError, ValueError) as exc:
            print(exc)
            code = 4
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
