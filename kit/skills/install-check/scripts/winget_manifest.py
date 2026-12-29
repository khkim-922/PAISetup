"""winget 패키지 하나의 사실을 공개 매니페스트 저장소(microsoft/winget-pkgs)에서 받는다 — 댄 판이나 가장 높은 판을 골라 게시자 · 라이선스 문구 · 설치 파일 주소와 SHA256 을 읽는다.

부르는 꼴 — ``facts("게시자.이름", version)``. ``version`` 이 비면 저장소에 선 가장 높은 판이다.
내는 것 — 사실 사전(``collect.gather`` 가 ``facts`` 칸에 싣는다). 그 아이디가 저장소에 없으면 ``status`` 에 ``missing``.
던지는 것 — ``net.Unreached``(GitHub 에 못 닿음 — 키 없이 시간당 60 번이라 공용 IP 에서는 찰 수 있다).

``winget show`` 대신 매니페스트를 읽는다 — 그 출력은 OS 말로 옮겨지고 기계가 읽는 꼴이 없다.
"""

from __future__ import annotations

import re

from consts import WINGET_DIR, WINGET_RAW
from net import get_bytes, get_json

SOURCE = "winget-pkgs"
SMALL = 1024 * 1024
LOCALE_KEYS = (
    "Publisher",
    "PublisherUrl",
    "PackageName",
    "License",
    "LicenseUrl",
    "Copyright",
    "ShortDescription",
    "PackageUrl",
    "PrivacyUrl",
)
INSTALLER_KEYS = (
    "Architecture",
    "InstallerType",
    "InstallerUrl",
    "InstallerSha256",
    "Scope",
)
LINE = re.compile(
    r"^\s*-?\s*([A-Za-z][A-Za-z0-9]*):\s*(.*?)\s*$"
)  # 열쇠에 숫자가 든다(InstallerSha256)


def _version_key(text: str) -> list[tuple[int, int, str]]:
    """판 이름의 정렬 열쇠 — 숫자 칸과 글자 칸이 같은 자리에 와도 견줄 수 있게 (종류, 수, 글) 짝으로 둔다."""
    return [
        (1, int(part), "") if part.isdigit() else (0, 0, part)
        for part in re.split(r"[.\-+]", text)
    ]


def _fields(text: str, keys: tuple[str, ...]) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in text.splitlines():
        match = LINE.match(line)
        if match and match.group(1) in keys and match.group(1) not in found:
            found[match.group(1)] = match.group(2).strip("'\"")
    return found


def _installers(text: str) -> list[dict[str, str]]:
    """설치 파일 목록 — 「- 」 로 시작하는 줄마다 새 항목이다."""
    items: list[dict[str, str]] = []
    in_list = False
    for line in text.splitlines():
        if line.startswith("Installers:"):
            in_list = True
            continue
        if not in_list:
            continue
        match = LINE.match(line)
        if line.lstrip().startswith("- "):
            items.append({})
        if match and items and match.group(1) in INSTALLER_KEYS:
            items[-1][match.group(1)] = match.group(2).strip("'\"")
    return [item for item in items if item.get("InstallerUrl")]


def _raw(letter: str, path: str, version: str, file: str) -> str | None:
    body = get_bytes(
        WINGET_RAW.format(letter=letter, path=path, version=version, file=file),
        SOURCE,
        SMALL,
    )
    return body.decode("utf-8", "replace") if body is not None else None


def facts(identifier: str, version: str | None) -> dict:
    letter, path = identifier[0].lower(), identifier.replace(".", "/")
    listing = get_json(WINGET_DIR.format(letter=letter, path=path), SOURCE)
    if not listing:
        return {"name": identifier, "requested_version": version, "status": ["missing"]}
    versions = sorted(
        (
            e["name"]
            for e in listing
            if e.get("type") == "dir" and any(c.isdigit() for c in e["name"])
        ),
        key=_version_key,
        reverse=True,
    )
    picked = (
        version
        if version in versions
        else (None if version else (versions[0] if versions else None))
    )
    if picked is None:
        return {
            "name": identifier,
            "requested_version": version,
            "latest_version": versions[0] if versions else None,
            "status": ["no-such-version"],
        }
    root = _raw(letter, path, picked, f"{identifier}.yaml")
    if (
        root is None
    ):  # 판이 아니라 하위 아이디의 폴더다(Microsoft.DotNet.SDK 아래 「8」)
        return {
            "name": identifier,
            "requested_version": version,
            "status": ["parent-id"],
        }
    locale_name = _fields(root, ("DefaultLocale",)).get("DefaultLocale", "en-US")
    locale = _fields(
        _raw(letter, path, picked, f"{identifier}.locale.{locale_name}.yaml") or "",
        LOCALE_KEYS,
    )
    installers = _installers(
        _raw(letter, path, picked, f"{identifier}.installer.yaml") or ""
    )
    main = next(
        (i for i in installers if i.get("Architecture") == "x64"),
        installers[0] if installers else None,
    )
    return {
        "name": identifier,
        "requested_version": version,
        "version": picked,
        "latest_version": versions[0],
        "license_raw": [locale["License"]] if locale.get("License") else [],
        "license_url": locale.get("LicenseUrl"),
        "publisher": {
            "name": locale.get("Publisher"),
            "url": locale.get("PublisherUrl"),
        },
        "homepage": locale.get("PackageUrl"),
        "description": locale.get("ShortDescription"),
        "status": [],
        "installers": installers,
        "artifact": {
            "url": main["InstallerUrl"],
            "sha256": (main.get("InstallerSha256") or "").lower(),
            "type": "installer",
        }
        if main
        else None,
    }
