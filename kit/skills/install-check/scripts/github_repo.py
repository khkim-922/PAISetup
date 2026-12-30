"""GitHub 저장소 하나의 사실을 받는다 — 라이선스(SPDX) · 별 · 만든 날 · 마지막 push · 보관 여부 · 최신 릴리스의 내려받을 파일.

부르는 꼴 — ``facts("owner/repo")``.
내는 것 — 사실 사전(``collect.gather`` 가 ``facts`` 칸에 싣는다). 저장소가 없거나 비공개면 ``status`` 에 ``missing``.
던지는 것 — ``net.Unreached``(GitHub API 에 못 닿음 — 키 없이 시간당 60 번). 릴리스는 따로 묻고, 못 닿으면 그 칸만 비우고
``missed`` 에 적는다(``coverage`` 의 줄이 된다) — 릴리스가 없는 저장소와 갈린다.
"""

from __future__ import annotations

from consts import GITHUB_LATEST_RELEASE, GITHUB_REPO
from net import Unreached, get_json

SOURCE = "GitHub API"
NOASSERTION = (
    "NOASSERTION"  # GitHub 가 라이선스 파일은 있는데 무엇인지 못 가렸을 때 다는 값
)


def _release(owner: str, repo: str, missed: list) -> dict | None:
    try:
        release = get_json(
            GITHUB_LATEST_RELEASE.format(owner=owner, repo=repo), "GitHub release"
        )
    except Unreached as error:
        missed.append(error.line())
        return None
    if not release:
        return None
    return {
        "tag": release.get("tag_name"),
        "published": release.get("published_at"),
        "assets": [
            {
                "name": a.get("name"),
                "url": a.get("browser_download_url"),
                "size": a.get("size"),
                "digest": a.get("digest"),
            }
            for a in release.get("assets") or []
        ],
    }


def facts(slug: str) -> dict:
    owner, _, repo = slug.partition("/")
    info = get_json(GITHUB_REPO.format(owner=owner, repo=repo), SOURCE)
    if info is None:
        return {"name": slug, "status": ["missing"]}
    spdx = (info.get("license") or {}).get("spdx_id")
    missed: list[dict] = []
    release = _release(owner, repo, missed)
    status = ["archived"] if info.get("archived") else []
    if info.get("fork"):
        status.append("fork")
    return {
        "name": slug,
        "version": release["tag"] if release else None,
        "latest_version": release["tag"] if release else None,
        "license_raw": [spdx]
        if spdx and spdx != NOASSERTION
        else (
            ["(라이선스 파일은 있으나 GitHub 가 못 가림)"]
            if spdx == NOASSERTION
            else []
        ),
        "license_url": f"https://github.com/{slug}/blob/HEAD/LICENSE" if spdx else None,
        "published": release["published"] if release else None,
        "first_published": info.get("created_at"),
        "latest_published": info.get("pushed_at"),
        "stars": info.get("stargazers_count"),
        "status": status,
        "missed": missed,
        "repo": f"github.com/{slug}",
        "description": info.get("description"),
        "release_assets": release["assets"] if release else [],
        "artifact": None,
    }
