"""VS Code 마켓플레이스에서 확장 하나의 사실을 받는다 — 게시자 인증 · 가격 · 설치 수 · 최신 판 · 라이선스 글 · VSIX.

부르는 꼴 — ``facts("게시자.이름")``. 확장은 저절로 최신 판으로 올라가므로 최신 판만 잰다.
내는 것 — 사실 사전(``collect.gather`` 가 ``facts`` 칸에 싣는다). 확장이 없으면 ``status`` 에 ``missing``.
던지는 것 — ``net.Unreached``(마켓플레이스에 못 닿음).
"""

from __future__ import annotations

from consts import VSMARKET_ACCEPT, VSMARKET_FILTER_NAME, VSMARKET_FLAGS, VSMARKET_QUERY
from net import post_json

SOURCE = "VS Marketplace"
PRICING = "Microsoft.VisualStudio.Services.Content.Pricing"
EXECUTES_CODE = "Microsoft.VisualStudio.Code.ExecutesCode"
SOURCE_LINK = "Microsoft.VisualStudio.Services.Links.Source"
VSIX_SHA = "Microsoft.VisualStudio.Services.VsixSha256"
LICENSE_ASSET = "Microsoft.VisualStudio.Services.Content.License"
VSIX_ASSET = "Microsoft.VisualStudio.Services.VSIXPackage"
INSTALL_STAT = "install"


def facts(identifier: str) -> dict:
    body = {
        "filters": [
            {"criteria": [{"filterType": VSMARKET_FILTER_NAME, "value": identifier}]}
        ],
        "flags": VSMARKET_FLAGS,
    }
    answer = post_json(VSMARKET_QUERY, body, SOURCE, accept=VSMARKET_ACCEPT) or {}
    extensions = ((answer.get("results") or [{}])[0]).get("extensions") or []
    if not extensions:
        return {"name": identifier, "status": ["missing"]}
    ext = extensions[0]
    latest = (ext.get("versions") or [{}])[0]
    props = {p["key"]: p["value"] for p in latest.get("properties") or []}
    assets = {f["assetType"]: f.get("source") for f in latest.get("files") or []}
    stats = {s["statisticName"]: s["value"] for s in ext.get("statistics") or []}
    publisher = ext.get("publisher") or {}
    repo = props.get(SOURCE_LINK)
    return {
        "name": identifier,
        "version": latest.get("version"),
        "latest_version": latest.get("version"),
        "license_raw": [],
        "license_url": assets.get(LICENSE_ASSET),
        "pricing": props.get(PRICING, "Free"),
        "executes_code": props.get(EXECUTES_CODE) == "true",
        "published": latest.get("lastUpdated"),
        "first_published": ext.get("publishedDate"),
        "installs": int(stats[INSTALL_STAT]) if INSTALL_STAT in stats else None,
        "publisher": {
            "name": publisher.get("displayName"),
            "id": publisher.get("publisherName"),
            "domain": publisher.get("domain"),
            "verified": bool(publisher.get("isDomainVerified")),
        },
        "status": [],
        "repo": repo,
        "description": ext.get("shortDescription"),
        "artifact": {
            "url": assets.get(VSIX_ASSET),
            "sha256": props.get(VSIX_SHA),
            "type": "vsix",
        }
        if assets.get(VSIX_ASSET)
        else None,
    }
