"""OSV 에 여러 패키지 판을 한 번에 묻고, 걸린 취약점 · 악성 판정을 패키지마다 줄로 낸다.

부르는 꼴 — ``lookup([(ecosystem, name, version), …])``.
내는 것 — ``{(ecosystem, name, version): [취약점 줄, …]}``. 줄은 ``id`` · ``aliases`` · ``severity`` · ``summary`` · ``malicious`` ·
``fixed``(이 패키지에서 고친 판들). 같은 결함을 GHSA · PYSEC · CVE 가 겹쳐 내면 하나로 묶는다. 걸린 것이 없는 판은 빈 목록이다.
던지는 것 — ``net.Unreached``(OSV 에 못 닿음). 세부를 못 받은 번호는 ``summary`` 를 비운 줄로 남긴다 — 번호가 걸렸다는 사실은 산다.

악성 판정 — OpenSSF 악성 패키지 목록 번호(``MAL-``)이거나 약점 번호가 악성 코드(CWE-506)인 것.
"""

from __future__ import annotations

from consts import MALICIOUS_CWE, MALICIOUS_PREFIX, MALICIOUS_WORDS, OSV_BATCH, OSV_VULN
from net import Unreached, get_json, post_json

SOURCE = "OSV"
BATCH_MAX = 1000
VERSION_RANGES = ("SEMVER", "ECOSYSTEM")


def _severity(vuln: dict) -> str | None:
    graded = (vuln.get("database_specific") or {}).get("severity")
    if graded:
        return str(graded).upper()
    for affected in vuln.get("affected") or []:
        graded = (affected.get("ecosystem_specific") or {}).get("severity") or (
            affected.get("database_specific") or {}
        ).get("severity")
        if graded:
            return str(graded).upper()
    return None


def _fixed(vuln: dict, name: str) -> list[str]:
    fixed = []
    for affected in vuln.get("affected") or []:
        if (affected.get("package") or {}).get("name", "").lower() != name.lower():
            continue
        for span in affected.get("ranges") or []:
            if (
                span.get("type") not in VERSION_RANGES
            ):  # GIT 범위의 고친 자리는 커밋 해시라 판이 아니다
                continue
            fixed += [
                event["fixed"] for event in span.get("events") or [] if "fixed" in event
            ]
    return sorted(set(fixed))


def _line(vuln_id: str, detail: dict | None, name: str) -> dict:
    if not detail:
        return {
            "id": vuln_id,
            "aliases": [],
            "severity": None,
            "summary": None,
            "malicious": vuln_id.startswith(MALICIOUS_PREFIX),
            "fixed": [],
        }
    cwes = (detail.get("database_specific") or {}).get("cwe_ids") or []
    return {
        "id": vuln_id,
        "aliases": detail.get("aliases") or [],
        "severity": _severity(detail),
        "summary": detail.get("summary") or (detail.get("details") or "")[:200],
        "malicious": vuln_id.startswith(MALICIOUS_PREFIX)
        or MALICIOUS_CWE in cwes
        or any(w in (detail.get("summary") or "").lower() for w in MALICIOUS_WORDS),
        "fixed": _fixed(detail, name),
    }


def _merge(lines: list[dict]) -> list[dict]:
    """같은 결함을 가리키는 줄을 하나로 — 번호나 별칭이 겹치면 같은 것이다. 악성 표시는 어느 한쪽만 서도 산다."""
    merged: list[dict] = []
    for line in lines:
        keys = {line["id"], *line["aliases"]}
        twin = next((m for m in merged if keys & ({m["id"], *m["aliases"]})), None)
        if twin is None:
            merged.append(dict(line))
            continue
        twin["aliases"] = sorted(set(twin["aliases"]) | keys - {twin["id"]})
        twin["malicious"] = twin["malicious"] or line["malicious"]
        twin["severity"] = twin["severity"] or line["severity"]
        twin["summary"] = twin["summary"] or line["summary"]
        twin["fixed"] = sorted(set(twin["fixed"]) | set(line["fixed"]))
    return merged


def _detail(vuln_id: str, cache: dict) -> dict | None:
    if vuln_id not in cache:
        try:
            cache[vuln_id] = get_json(OSV_VULN.format(id=vuln_id), SOURCE)
        except Unreached:
            cache[vuln_id] = None
    return cache[vuln_id]


def lookup(
    packages: list[tuple[str, str, str]],
) -> dict[tuple[str, str, str], list[dict]]:
    found: dict[tuple[str, str, str], list[dict]] = {}
    cache: dict[str, dict | None] = {}
    for start in range(0, len(packages), BATCH_MAX):
        chunk = packages[start : start + BATCH_MAX]
        queries = [
            # 판이 빈 물음은 그 패키지의 모든 판을 묻는다 — 지워진 패키지의 악성 번호를 찾는 자리다
            {
                "package": {"ecosystem": eco, "name": name},
                **({"version": version} if version else {}),
            }
            for eco, name, version in chunk
        ]
        results = (post_json(OSV_BATCH, {"queries": queries}, SOURCE) or {}).get(
            "results"
        ) or []
        if len(results) != len(chunk):
            raise Unreached(SOURCE, f"물음 {len(chunk)} 개에 답 {len(results)} 개")
        for key, result in zip(chunk, results, strict=True):
            ids = [v["id"] for v in (result or {}).get("vulns") or []]
            found[key] = _merge([_line(i, _detail(i, cache), key[1]) for i in ids])
    return found
