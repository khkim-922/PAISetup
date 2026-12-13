"""사람이 댄 대상을 점검할 대상 목록으로 푼다 — 종류 머리를 단 이름 · GitHub 주소 · 받은 파일 · 의존성 목록 파일.

부르는 꼴 — ``parse(텍스트)``. 꼴은 ``npm:이름[@판]`` · ``pypi:이름[==판]`` · ``vscode:게시자.이름`` · ``winget:아이디[@판]`` ·
``github:owner/repo``(또는 ``https://github.com/owner/repo``) · 파일 경로. 목록 파일(``package.json`` · ``package-lock.json`` ·
``requirements*.txt``)은 그 안의 패키지마다 대상 하나다.
내는 것 — ``(대상 목록, 함께 깔리는 판 목록)``. 함께 깔리는 판은 잠금 파일이 댄 간접 의존성 ``[(kind, name, version)]`` 이다.
던지는 것 — ``ValueError``(꼴을 못 읽음 — 글은 사람에게 그대로 보일 까닭이다).
"""

from __future__ import annotations

import json
import pathlib
import re
from dataclasses import dataclass, field

from consts import KIND_FILE, KIND_GITHUB, KIND_NPM, KIND_PYPI, KIND_WINGET, KINDS

GITHUB_URL = re.compile(
    r"^https?://github\.com/([^/\s]+)/([^/\s#?]+?)(?:\.git)?/?$", re.IGNORECASE
)
REQUIREMENT = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(==\s*([^\s;,#]+))?"
)
EXACT_SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][\w.\-]+)?$")
LOCK_PREFIX = "node_modules/"


@dataclass
class Target:
    kind: str
    name: str
    version: str | None = None
    notes: list[str] = field(default_factory=list)

    def label(self) -> str:
        return f"{self.kind}:{self.name}" + (f"@{self.version}" if self.version else "")


def _split_at(rest: str) -> tuple[str, str | None]:
    """이름@판 — 앞의 @ 는 npm 범위 이름의 것이다."""
    at = rest.rfind("@")
    return (rest[:at], rest[at + 1 :] or None) if at > 0 else (rest, None)


def _npm_manifest(
    path: pathlib.Path,
) -> tuple[list[Target], list[tuple[str, str, str]]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if path.name == "package-lock.json":
        packages = data.get("packages") or {}
        root = packages.get("") or {}
        direct = {
            **(root.get("dependencies") or {}),
            **(root.get("devDependencies") or {}),
        }
        installed = {
            key[len(LOCK_PREFIX) :]: meta.get("version")
            for key, meta in packages.items()
            if key.startswith(LOCK_PREFIX)
            and LOCK_PREFIX not in key[len(LOCK_PREFIX) :]
            and meta.get("version")
        }
        targets = [Target(KIND_NPM, name, installed.get(name)) for name in direct]
        nested = [
            (KIND_NPM, key.rsplit(LOCK_PREFIX, 1)[-1], meta["version"])
            for key, meta in packages.items()
            if key.startswith(LOCK_PREFIX)
            and meta.get("version")
            and key.rsplit(LOCK_PREFIX, 1)[-1] not in direct
        ]
        return targets, nested
    targets = []
    for section in ("dependencies", "devDependencies", "optionalDependencies"):
        for name, spec in (data.get(section) or {}).items():
            exact = spec if EXACT_SEMVER.match(str(spec)) else None
            notes = [] if exact else [f"범위 {spec} — 최신 판으로 쟀다"]
            targets.append(Target(KIND_NPM, name, exact, notes))
    return targets, []


def _requirements(path: pathlib.Path) -> list[Target]:
    targets = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped or stripped.startswith(
            ("-", "git+", "http:", "https:", "file:")
        ):
            continue
        match = REQUIREMENT.match(stripped)
        if not match:
            continue
        version = match.group(3)
        notes = (
            [] if version else [f"「{stripped}」 — 판이 고정되지 않아 최신 판으로 쟀다"]
        )
        targets.append(Target(KIND_PYPI, match.group(1), version, notes))
    return targets


def _file(path: pathlib.Path) -> tuple[list[Target], list[tuple[str, str, str]]]:
    name = path.name.lower()
    if name in ("package.json", "package-lock.json"):
        return _npm_manifest(path)
    if name.startswith("requirements") and name.endswith(".txt"):
        return _requirements(path), []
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
