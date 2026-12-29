"""PyPI 에서 패키지 한 판의 사실을 받는다 — 판 풀기 · 라이선스 칸 · 철회 · 프로젝트 상태 · 파일 꼴 · 내려받기 · 압축본.

부르는 꼴 — ``facts(name, version)``. ``version`` 이 비면 최신 판으로 푼다.
내는 것 — 사실 사전(``collect.gather`` 가 ``facts`` 칸에 싣는다). 프로젝트가 없으면(악성으로 내려간 것도 여기다) ``status`` 에 ``missing``.
던지는 것 — ``net.Unreached``(PyPI 에 못 닿음). 프로젝트 상태 · 내려받기는 따로 묻고, 못 닿으면 그 칸만 비우고 ``missed`` 에 적는다
(``coverage`` 의 줄이 된다).

압축본은 wheel 을 고른다 — sdist 는 설치할 때 ``setup.py`` 를 돌리므로, wheel 이 없으면 sdist 를 고르되 ``sdist_only`` 로 알린다.
"""

from __future__ import annotations

from consts import (
    PYPI_JSON,
    PYPI_SIMPLE,
    PYPI_SIMPLE_ACCEPT,
    PYPI_VERSION_JSON,
    PYPISTATS_RECENT,
)
from net import Unreached, get_json

SOURCE = "PyPI"
LICENSE_CLASSIFIER = "License :: "


def _license(info: dict) -> list[str]:
    found = []
    if info.get("license_expression"):
        found.append(info["license_expression"])
    text = (info.get("license") or "").strip()
    if (
        text and len(text) < 200
    ):  # 긴 값은 라이선스 전문을 통째 넣은 것이라 이름이 아니다
        found.append(text)
    found += [
        c.split(" :: ")[-1]
        for c in info.get("classifiers") or []
        if c.startswith(LICENSE_CLASSIFIER)
    ]
    return found


def _project_status(name: str, missed: list) -> str | None:
    try:
        simple = get_json(
            PYPI_SIMPLE.format(name=name), "PyPI simple", accept=PYPI_SIMPLE_ACCEPT
        )
    except Unreached as error:
        missed.append(error.line())
        return None
    status = (simple or {}).get("project-status") or {}
    return status.get("status")


def _weekly_downloads(name: str, missed: list) -> int | None:
    try:
        recent = get_json(PYPISTATS_RECENT.format(name=name), "pypistats")
    except Unreached as error:
        missed.append(error.line())
        return None
    return ((recent or {}).get("data") or {}).get("last_week")


def _artifact(files: list[dict]) -> tuple[dict | None, bool]:
    """설치에 쓰일 압축본 하나와 sdist 만 있는지."""
    wheels = [f for f in files if f.get("packagetype") == "bdist_wheel"]
    pick = (
        next(
            (f for f in wheels if f.get("filename", "").endswith("-none-any.whl")), None
        )
        or next((f for f in wheels if "win_amd64" in f.get("filename", "")), None)
        or (wheels[0] if wheels else None)
    )
    sdist_only = not wheels
    if pick is None:
        pick = next((f for f in files if f.get("packagetype") == "sdist"), None)
    if pick is None:
        return None, sdist_only
    kind = "wheel" if pick.get("packagetype") == "bdist_wheel" else "sdist"
    return {
        "url": pick.get("url"),
        "sha256": (pick.get("digests") or {}).get("sha256"),
        "filename": pick.get("filename"),
        "type": kind,
    }, sdist_only


def facts(name: str, version: str | None) -> dict:
    project = get_json(PYPI_JSON.format(name=name), SOURCE)
    if project is None:
        return {"name": name, "requested_version": version, "status": ["missing"]}
    latest = (project.get("info") or {}).get("version")
    resolved = version or latest
    release = (
        project
        if resolved == latest
        else get_json(PYPI_VERSION_JSON.format(name=name, version=resolved), SOURCE)
    )
    if release is None:
        return {
            "name": name,
            "requested_version": version,
            "version": resolved,
            "latest_version": latest,
            "status": ["no-such-version"],
        }
    info = release.get("info") or {}
    files = release.get("urls") or []
    uploads = sorted(
        f.get("upload_time_iso_8601") for f in files if f.get("upload_time_iso_8601")
    )
    latest_files = (project.get("releases") or {}).get(latest) or []
    latest_uploads = sorted(
        f.get("upload_time_iso_8601")
        for f in latest_files
        if f.get("upload_time_iso_8601")
    )
    every_upload = sorted(
        f.get("upload_time_iso_8601")
        for files_ in (project.get("releases") or {}).values()
        for f in files_
        if f.get("upload_time_iso_8601")
    )
    status, missed = [], []
    if any(f.get("yanked") for f in files):
        status.append("yanked")
    project_status = _project_status(name, missed)
    if project_status and project_status != "active":
        status.append(project_status)
    artifact, sdist_only = _artifact(files)
    if sdist_only and files:
        status.append("sdist-only")
    urls = info.get("project_urls") or {}
    repo = next((u for u in urls.values() if "github.com" in (u or "")), None)
    return {
        "name": name,
        "requested_version": version,
        "version": resolved,
        "latest_version": latest,
        "license_raw": _license(info),
        "published": uploads[0] if uploads else None,
        "first_published": every_upload[0] if every_upload else None,
        "latest_published": latest_uploads[0] if latest_uploads else None,
        "maintainers": None,
        "weekly_downloads": _weekly_downloads(name, missed),
        "install_scripts": {},
        "provenance": None,
        "status": status,
        "missed": missed,
        "repo": repo,
        "description": info.get("summary"),
        "known_vulnerabilities": len(release.get("vulnerabilities") or []),
        "artifact": artifact,
    }
