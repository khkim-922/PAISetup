"""deps.dev 에서 패키지 한 판의 SPDX 라이선스와, 그 판을 깔면 함께 오는 의존성 판 목록을 받는다.

부르는 꼴 — ``version_info(kind, name, version)`` · ``dependencies(kind, name, version)``.
내는 것 — ``version_info`` 는 ``{"licenses": [SPDX…], "slsa": bool, "deprecated": bool}`` 이나 None(deps.dev 가 그 판을 모름).
``dependencies`` 는 ``[(name, version, relation), …]``(자기 자신은 뺀다).
던지는 것 — ``net.Unreached``(deps.dev 에 못 닿음 · 그 판의 그래프가 아직 없음 — 의존성이 「없다」가 아니라 못 쟀다).
"""

from __future__ import annotations

import urllib.parse

from consts import DEPSDEV_DEPS, DEPSDEV_SYSTEM, DEPSDEV_VERSION
from net import Unreached, get_json

SOURCE = "deps.dev"
SELF = "SELF"


def _url(template: str, kind: str, name: str, version: str) -> str:
    return template.format(
        system=DEPSDEV_SYSTEM[kind],
        name=urllib.parse.quote(name, safe=""),
        version=urllib.parse.quote(version, safe=""),
    )


def version_info(kind: str, name: str, version: str) -> dict | None:
    info = get_json(_url(DEPSDEV_VERSION, kind, name, version), SOURCE)
    if info is None:
        return None
    return {
        "licenses": info.get("licenses") or [],
        "slsa": bool(info.get("slsaProvenances") or info.get("attestations")),
        "deprecated": bool(info.get("isDeprecated")),
    }


def dependencies(kind: str, name: str, version: str) -> list[tuple[str, str, str]]:
    graph = get_json(_url(DEPSDEV_DEPS, kind, name, version), SOURCE)
    if graph is None:
        raise Unreached(SOURCE, "그 판의 의존성 그래프가 아직 없다")
    return [
        (n["versionKey"]["name"], n["versionKey"]["version"], n.get("relation", ""))
        for n in graph.get("nodes") or []
        if n.get("relation") != SELF
    ]
