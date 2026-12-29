"""npm 레지스트리에서 패키지 한 판의 사실을 받는다 — 판 풀기 · 라이선스 · 설치 때 도는 스크립트 · 공개일 · 관리자 · 내려받기 · 압축본.

부르는 꼴 — ``facts(name, version)``. ``version`` 이 비었거나 배포 꼬리표(``latest`` 따위)면 그 꼬리표의 판으로 푼다.
내는 것 — 사실 사전(``collect.gather`` 가 ``facts`` 칸에 싣는다). 패키지가 레지스트리에 없으면 ``status`` 에 ``missing`` 을 단 사전이다.
던지는 것 — ``net.Unreached``(레지스트리에 못 닿음). 내려받기 수는 따로 묻고, 못 닿으면 그 칸만 ``None`` 이고 ``missed`` 에 적는다(``coverage`` 의 줄이 된다).
"""

from __future__ import annotations

from consts import NPM_DOWNLOADS, NPM_INSTALL_HOOKS, NPM_PACKUMENT
from net import Unreached, get_json

SOURCE = "npm registry"
SECURITY_HOLDER = "0.0.1-security"  # npm 이 악성으로 내린 패키지 자리에 세우는 빈 판


def _license(meta: dict) -> list[str]:
    raw = meta.get("license") or meta.get("licenses")
    if isinstance(raw, dict):
        raw = raw.get("type")
    if isinstance(raw, list):
        return [
            str(item.get("type") if isinstance(item, dict) else item) for item in raw
        ]
    return [str(raw)] if raw else []


def _hooks(meta: dict) -> dict[str, str]:
    scripts = meta.get("scripts") or {}
    return {hook: scripts[hook] for hook in NPM_INSTALL_HOOKS if hook in scripts}


def _previous(times: dict, version: str) -> str | None:
    """시간 차례로 이 판 바로 앞에 공개된 판."""
    ordered = sorted(
        (when, v) for v, when in times.items() if v not in ("created", "modified")
    )
    names = [v for _, v in ordered]
    if version not in names:
        return None
    at = names.index(version)
    return names[at - 1] if at > 0 else None


def _repo(meta: dict) -> str | None:
    repo = meta.get("repository")
    url = repo.get("url") if isinstance(repo, dict) else repo
    return str(url) if url else None


def _weekly_downloads(name: str, missed: list) -> int | None:
    try:
        answer = get_json(NPM_DOWNLOADS.format(name=name), "npm downloads")
    except Unreached as error:
        missed.append(error.line())
        return None
    return answer.get("downloads") if answer else None


def facts(name: str, version: str | None) -> dict:
    packument = get_json(NPM_PACKUMENT.format(name=name.replace("/", "%2F")), SOURCE)
    if packument is None:
        return {"name": name, "requested_version": version, "status": ["missing"]}
    tags = packument.get("dist-tags") or {}
    resolved = tags.get(version or "latest", version)
    times = packument.get("time") or {}
    status: list[str] = []
    if tags.get("latest") == SECURITY_HOLDER:
        status.append("security-holder")
    meta = (packument.get("versions") or {}).get(resolved)
    if meta is None:
        status.append("unpublished" if resolved in times else "no-such-version")
        meta = {}
    if meta.get("deprecated"):
        status.append("deprecated")
    previous = _previous(times, resolved)
    previous_hooks = (
        _hooks((packument.get("versions") or {}).get(previous, {})) if previous else {}
    )
    dist = meta.get("dist") or {}
    missed: list[dict] = []
    return {
        "name": name,
        "requested_version": version,
        "version": resolved,
        "latest_version": tags.get("latest"),
        # 내려진 판은 그 판의 칸이 없다 — 패키지 머리의 라이선스는 최신 판 것이라 빌려 오지 않는다
        "license_raw": _license(meta) or (_license(packument) if meta else []),
        "published": times.get(resolved),
        "first_published": times.get("created"),
        "latest_published": times.get(tags.get("latest", "")),
        "maintainers": len(packument.get("maintainers") or []),
        "weekly_downloads": _weekly_downloads(name, missed),
        "install_scripts": _hooks(meta),
        "new_install_scripts": sorted(set(_hooks(meta)) - set(previous_hooks))
        if previous
        else [],
        "previous_version": previous,
        "provenance": bool(dist.get("attestations")),
        "deprecated_reason": meta.get("deprecated"),
        "status": status,
        "missed": missed,
        "repo": _repo(meta) or _repo(packument),
        "description": packument.get("description"),
        "artifact": {
            "url": dist.get("tarball"),
            "integrity": dist.get("integrity"),
            "type": "npm-tgz",
        }
        if dist.get("tarball")
        else None,
    }
