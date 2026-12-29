"""사람이 댄 대상을 점검할 대상 목록으로 푼다 — 종류 머리를 단 이름 · GitHub 주소 · 받은 파일 · 의존성 목록 파일(안의 어느 줄을 재고, 어느 줄을 왜 못 재나까지)을 알아본다.

부르는 꼴 — ``parse(텍스트)`` · ``within(범위, 판)``. 꼴은 ``npm:이름[@판]`` · ``pypi:이름[==판]`` · ``vscode:게시자.이름`` · ``winget:아이디[@판]`` ·
``github:owner/repo``(또는 ``https://github.com/owner/repo``) · 파일 경로. 목록 파일(``package.json`` · ``package-lock.json`` ·
``requirements*.txt``)은 그 안의 패키지마다 대상 하나다. ``-r`` 로 부르는 파일은 따라가 함께 싣는다.
내는 것 — ``(대상 목록, 함께 깔리는 판 목록)``. 함께 깔리는 판은 잠금 파일이 댄 간접 의존성 ``[(kind, name, version)]`` 이다. 목록 파일이 대는데
재지 못하는 것(주소로 준 패키지 · 다른 저장소를 대는 옵션 따위)은 종류가 ``KIND_UNREAD`` 인 대상이다 — 이름이 그 줄, ``notes`` 가 까닭이고
잴 수 있는 대상 뒤에 선다. 말없이 빠지는 줄은 없다.
던지는 것 — ``ValueError``(꼴을 못 읽음 — 글은 사람에게 그대로 보일 까닭이다).
"""

from __future__ import annotations

import json
import pathlib
import re
import urllib.parse
from collections import Counter
from dataclasses import dataclass, field

from consts import (
    KIND_FILE,
    KIND_GITHUB,
    KIND_NPM,
    KIND_PYPI,
    KIND_UNREAD,
    KIND_WINGET,
    KINDS,
)

GITHUB_URL = re.compile(
    r"^https?://github\.com/([^/\s]+)/([^/\s#?]+?)(?:\.git)?/?$", re.IGNORECASE
)
REQUIREMENT = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*\(?((?:[=<>!~][^;()]*)?)\)?\s*(?:;.*)?"
)
EXACT_PIN = re.compile(r"^===?\s*([^\s,*]+)$")
EXACT_SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][\w.\-]+)?$")
CLAUSE = re.compile(r"(\^|~=|~|===?|!=|<=|>=|<|>|)v?(\d+(?:\.\d+)*)((?:\.[x*])*)", re.I)
FOLLOWS = re.compile(r"^(?:-r|--requirement)[\s=]*(.+)$")
USERINFO = re.compile(r"://[^/@\s]+@")  # 주소에 든 계정 · 토큰 — 출력에 안 싣는다
# 다음 줄로 이어지는 줄 — 주석 줄은 끝이 \ 여도 안 이어진다(pip 과 같다)
CONTINUED = re.compile(r"^(?![ \t]*#)(.*)\\\r?\n", re.M)
LOCK_PREFIX = "node_modules/"
NPM_SECTIONS = ("devDependencies", "dependencies", "optionalDependencies")
NPM_UNFOLLOWED = {
    "workspaces": "딸린 폴더마다 제 package.json 이 있는데 안 읽었다 — 그 파일들이나 잠금 파일을 댄다",
    "overrides": "함께 깔리는 판을 바꾸는데 안 읽었다 — 잠금 파일을 대면 깔릴 판을 잰다",
}
NPM_HOSTS = ("registry.npmjs.org", "registry.yarnpkg.com")
PYPI_HOST = "pypi.org"
# 무엇을 어디서 받나를 안 바꾸는 옵션 — 이 밖의 옵션 줄은 못 잰 것으로 남긴다
QUIET_OPTIONS = (
    "--require-hashes",
    "--trusted-host",
    "--prefer-binary",
    "--only-binary",
    "--use-feature",
)
INDEX_OPTIONS = ("-i", "--index-url", "--extra-index-url")
BY_ADDRESS = (
    "주소 · 폴더로 준 것이라 공개 저장소의 같은 이름과 다른 것일 수 있어 재지 않았다 — "
    "그 파일을 받아 경로로 대거나, 무엇인지 아는 사람이 확인한다"
)
OTHER_INDEX = (
    "공개 저장소가 아닌 데서 받는다 — 여기서는 공개 저장소의 같은 이름을 쟀다. "
    "그 자리가 공개 저장소를 그대로 비추는 곳인지 확인한다"
)
OPTION_REASONS = {
    **dict.fromkeys((*INDEX_OPTIONS, "-f", "--find-links", "--no-index"), OTHER_INDEX),
    **dict.fromkeys(("-e", "--editable"), BY_ADDRESS),
    **dict.fromkeys(
        ("-c", "--constraint"),
        "이 파일이 묶는 판을 안 읽었다 — 판 없이 적힌 패키지는 최신 판으로 쟀으니, 묶인 판을 대어 다시 잰다",
    ),
}
ODD_OPTION = "이 옵션이 깔릴 것을 바꾸는지 모른다 — 확인한다"
ODD_LINE = "꼴을 못 읽었다 — 종류 머리와 판을 대어 다시 잰다"


@dataclass
class Target:
    kind: str
    name: str
    version: str | None = None
    notes: list[str] = field(default_factory=list)
    wanted: str | None = None  # 목록이 판 대신 댄 범위 — 최신 판을 재고 견준다

    def label(self) -> str:
        return f"{self.kind}:{self.name}" + (f"@{self.version}" if self.version else "")


def _unread(line: str, reason: str) -> Target:
    return Target(KIND_UNREAD, USERINFO.sub("://…@", line), notes=[reason])


def _ranged(kind: str, name: str, wanted: str) -> Target:
    note = f"판이 고정되지 않아(「{wanted or '판 없음'}」) 최신 판으로 쟀다"
    return Target(kind, name, None, [note], wanted)


def _split_at(rest: str) -> tuple[str, str | None]:
    """이름@판 — 앞의 @ 는 npm 범위 이름의 것이다."""
    at = rest.rfind("@")
    return (rest[:at], rest[at + 1 :] or None) if at > 0 else (rest, None)


def _held(op: str, base: list[int]) -> int:
    """앞에서 몇 자리가 그대로여야 그 범위 안인가 — ``base`` 는 범위에 적힌 자리들이다."""
    if op == "^":  # 0 이 아닌 첫 자리까지
        return next((i + 1 for i, n in enumerate(base) if n), len(base))
    if op == "~":
        return min(len(base), 2)
    if op == "~=":
        return len(base) - 1
    return len(base) if op in ("", "=", "==", "===") else 0


def _meets(clause: str, version: list[int]) -> bool:
    match = CLAUSE.fullmatch(clause)
    if not match:
        return False
    op, base = match.group(1), [int(n) for n in match.group(2).split(".")]
    size = max(len(base), len(version))
    have, want = (v + [0] * (size - len(v)) for v in (version, base))
    if op == "!=":
        held = len(base) if match.group(3) else size
        return have[:held] != want[:held]
    if op in ("<", "<=", ">"):
        return {"<": have < want, "<=": have <= want, ">": have > want}[op]
    held = _held(op, base)
    return have >= want and have[:held] == want[:held]


def within(wanted: str, version: str) -> bool:
    """잰 판(``version``)이 목록이 댄 범위(npm · pip 의 꼴) 안인 것이 뚜렷한가 — 못 읽는 꼴이면 거짓이다(깔릴 판을 쟀는지 모른다)."""
    numbers = re.match(r"\d+(?:\.\d+)*", version)
    if not numbers:
        return False
    have = [int(n) for n in numbers.group().split(".")]
    for choice in wanted.split("||"):
        joined = re.sub(r"([\^~=<>!])\s+", r"\1", choice)  # 「>= 1.2」 → 「>=1.2」
        clauses = [c for c in re.split(r"[,\s]+", joined) if c]
        if all(c in ("*", "x", "latest") or _meets(c, have) for c in clauses):
            return True
    return False


def _registry_tarball(source: str, name: str, version: str) -> bool:
    """받는 주소가 npm 저장소의 그 이름 · 그 판인가 — git · 파일 주소도, 이름과 다른 패키지를 가리키는 주소도 아니다."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(source).path)
    file = f"{name.rsplit('/', 1)[-1]}-{version}.tgz"
    return f"/{name}/-/" in path and path.endswith(f"/{file}")


def _npm_lock(data: dict, file: str) -> tuple[list[Target], list[tuple[str, str, str]]]:
    packages = data.get("packages") or {}
    if not packages and data.get("dependencies"):
        reason = "옛 꼴 잠금 파일이라 안의 판을 못 읽는다 — 곁의 package.json 을 대거나 npm 7 이상으로 다시 지어 댄다"
        return [_unread(file, reason)], []
    root = packages.get("") or {}
    direct = {LOCK_PREFIX + n for s in NPM_SECTIONS for n in root.get(s) or {}}
    targets, nested, hosts = [], [], Counter()
    unread = [
        _unread(f"{file} 의 {key}", "잠금 파일에 판이 없다 — 판을 대어 다시 잰다")
        for key in sorted(direct - set(packages))
    ]
    for key, meta in packages.items():
        if LOCK_PREFIX not in key or (meta.get("link") and key not in direct):
            continue  # 이 저장소 안의 폴더다 — 받아 까는 것이 아니다
        # 다른 이름으로 단 패키지(별칭)는 진짜 이름이 name 칸에 선다
        name = meta.get("name") or key.rsplit(LOCK_PREFIX, 1)[-1]
        version, source = meta.get("version"), meta.get("resolved") or ""
        if (
            meta.get("link")
            or not version
            or (source and not _registry_tarball(source, name, version))
        ):
            unread.append(_unread(f"{file} 의 {key} ({source})", BY_ADDRESS))
            continue
        if source:
            hosts[urllib.parse.urlsplit(source).hostname] += 1
        if key in direct:
            targets.append(Target(KIND_NPM, name, version))
        else:
            nested.append((KIND_NPM, name, version))
    unread += [
        _unread(f"{file} 의 {host} ({count} 개)", OTHER_INDEX)
        for host, count in hosts.items()
        if host not in NPM_HOSTS
    ]
    if (
        nested and not targets
    ):  # 뿌리가 직접 대는 것이 없는 잠금 파일 — 딸린 판을 실을 대상 하나는 세운다
        targets.append(Target(*nested.pop(0)))
    return targets + unread, nested


def _npm_manifest(data: dict, file: str) -> list[Target]:
    targets, unread = [], []
    wanted = {}
    for section in ("peerDependencies", *NPM_SECTIONS):
        wanted.update(data.get(section) or {})
    for listed, spec in wanted.items():
        name, spec = listed, str(spec).strip()
        if spec.startswith("npm:"):  # 별칭 — 깔리는 것은 뒤에 적힌 패키지다
            name, spec = _split_at(spec[len("npm:") :])
        spec = spec or ""
        if ":" in spec or "/" in spec:
            unread.append(_unread(f"{file} 의 {listed} ({spec})", BY_ADDRESS))
        elif EXACT_SEMVER.match(spec):
            targets.append(Target(KIND_NPM, name, spec))
        else:
            targets.append(_ranged(KIND_NPM, name, spec))
    for part, reason in NPM_UNFOLLOWED.items():
        if data.get(part):
            unread.append(_unread(f"{file} 의 {part}", reason))
    return targets + unread


def _requirement(line: str, where: str) -> Target | None:
    """목록의 한 줄 — 잴 것이 없는 줄이면 None."""
    if line.startswith("-"):
        option = re.split(r"[\s=]", line, maxsplit=1)[0]
        address = line[len(option) :].strip(" =")
        if option in QUIET_OPTIONS or (
            option in INDEX_OPTIONS
            and urllib.parse.urlsplit(address).hostname == PYPI_HOST
        ):
            return None
        return _unread(where, OPTION_REASONS.get(option, ODD_OPTION))
    match = REQUIREMENT.fullmatch(re.split(r"\s--", line, maxsplit=1)[0].strip())
    if not match:
        by_address = any(mark in line for mark in "@/\\")
        return _unread(where, BY_ADDRESS if by_address else ODD_LINE)
    name, spec = match.group(1), match.group(2).strip()
    pin = EXACT_PIN.match(spec)
    return (
        Target(KIND_PYPI, name, pin.group(1)) if pin else _ranged(KIND_PYPI, name, spec)
    )


def _requirements(path: pathlib.Path, seen: set[pathlib.Path]) -> list[Target]:
    """목록 파일 하나와 그것이 ``-r`` 로 부르는 파일들 — ``seen`` 은 이미 읽은 파일이다(서로 부르는 파일에서 맴돌지 않는다)."""
    seen.add(path.resolve())
    raw = path.read_bytes()
    # 윈도의 PowerShell 이 지은 목록은 UTF-16, 메모장의 것은 BOM 이 든 UTF-8 이다
    text = raw.decode(json.detect_encoding(raw))
    targets, number = [], 1
    for joined in CONTINUED.sub("\\1\0", text).splitlines():
        at, number = number, number + 1 + joined.count("\0")
        line = re.sub(r"(^|\s)#.*$", "", joined.replace("\0", " ")).strip()
        if not line:
            continue
        where = f"{path.name} {at} 째 줄 「{line}」"
        follows = FOLLOWS.match(line)
        if not follows:
            targets.append(_requirement(line, where))
            continue
        if "://" in line:
            targets.append(_unread(where, BY_ADDRESS))
            continue
        child = path.parent / follows.group(1).strip("\"' ")
        if child.resolve() in seen:
            continue
        try:
            called = _requirements(child, seen)
        except (OSError, UnicodeError) as error:
            targets.append(_unread(where, f"부르는 파일을 못 읽었다: {error}"))
            continue
        for target in called:
            target.notes.append(f"{path.name} 이 부르는 {child.name} 에 적혔다")
        targets += called
    found = [target for target in targets if target]
    return sorted(found, key=lambda t: t.kind == KIND_UNREAD)


def _file(path: pathlib.Path) -> tuple[list[Target], list[tuple[str, str, str]]]:
    name = path.name.lower()
    if name == "package-lock.json":
        return _npm_lock(json.loads(path.read_bytes()), path.name)
    if name == "package.json":
        return _npm_manifest(json.loads(path.read_bytes()), path.name), []
    if name.startswith("requirements") and name.endswith(".txt"):
        return _requirements(path, set()), []
    return [Target(KIND_FILE, str(path.resolve()))], []


def parse(text: str) -> tuple[list[Target], list[tuple[str, str, str]]]:
    text = text.strip()
    url = GITHUB_URL.match(text)
    if url:
        return [Target(KIND_GITHUB, f"{url.group(1)}/{url.group(2)}")], []
    head, sep, rest = text.partition(":")
    if sep and head.lower() in KINDS and head.lower() != KIND_FILE:
        kind = head.lower()
        if kind == KIND_PYPI and "==" in rest:
            name, version = rest.split("==", 1)
            return [Target(kind, name.strip(), version.strip() or None)], []
        if kind in (KIND_NPM, KIND_PYPI, KIND_WINGET):
            name, version = _split_at(rest.strip())
            return [Target(kind, name, version)], []
        return [Target(kind, rest.strip())], []
    path = pathlib.Path(text).expanduser()
    if path.exists():
        return _file(path)
    raise ValueError(
        f"「{text}」 을 못 읽었다 — 종류 머리(npm: · pypi: · vscode: · winget: · github:)를 달거나 있는 파일 경로를 댄다"
    )
