"""대상 하나의 사실을 원천마다 받아 모으고, 원천마다 닿았나를 적어 한 사전으로 낸다 — 받아 오는 손이다.

부르는 꼴 — ``gather(target, nested, run_dir)``. ``nested`` 는 잠금 파일이 댄 간접 의존성, ``run_dir`` 은 이 판의 폴더다. 그 폴더를 지우기
앞에, 신호를 뽑기 앞에 ``detach(gathered, run_dir)`` 를 부른다.
내는 것 — ``{"target", "facts", "license", "vulns", "dependencies", "scorecard", "artifact", "local", "coverage"}``.
``coverage`` 는 ``[{"source", "ok", "reason"}]`` — 못 닿은 원천은 여기에만 적히고, 그 칸은 비어(None) 「없다」와 갈린다.
부작용 — ``run_dir/`` 아래 압축본을 받아 푼다(실행하지 않는다). 원천에 닿는 것 말고는 바깥에 아무것도 안 쓴다.
"""

from __future__ import annotations

import pathlib

import artifact
import depsdev
import github_repo
import localscan
import npm_registry
import osv
import pypi_registry
import scorecard
import vscode_market
import winget_manifest
from consts import (
    ARTIFACT_MAX_BYTES,
    DEPSDEV_SYSTEM,
    KIND_FILE,
    KIND_GITHUB,
    KIND_NPM,
    KIND_PYPI,
    KIND_UNREAD,
    KIND_VSCODE,
    KIND_WINGET,
    OSV_ECOSYSTEM,
)
from licenses import classify, names_in_text
from net import TooLarge, Unreached, get_bytes
from targets import Target

LICENSE_TITLE_SPAN = 3000  # 라이선스 표제를 찾는 앞 글자 수 — 뒤에는 함께 든 다른 부품의 라이선스 글이 온다
OSV_VSCODE = "VSCode"
UNPACK_DIR = "unpacked"  # 이 판의 폴더 안 — 사람이 댄 파일 곁에는 아무것도 풀지 않는다
TEXTS_SUFFIX = (
    "-texts"  # 이 판의 폴더 곁 — 설치 때 도는 글이 있는 압축본의 글 파일이 남는 자리
)


class Ledger:
    """원천마다 닿았나를 적는다 — ``run(source, fn)`` 은 못 닿으면 적고 None 을 낸다."""

    def __init__(self) -> None:
        self.lines: list[dict] = []

    def run(self, source: str, fn):
        try:
            value = fn()
        except Unreached as error:
            self.lines.append({**error.line(), "source": source})
            return None
        except TooLarge as error:
            self.lines.append(
                {"source": source, "ok": False, "reason": f"안 받음 — 크기 {error}"}
            )
            return None
        self.lines.append({"source": source, "ok": True, "reason": None})
        return value


def _registry(target: Target, ledger: Ledger) -> dict:
    hands = {
        KIND_NPM: (
            "npm registry",
            lambda: npm_registry.facts(target.name, target.version),
        ),
        KIND_PYPI: ("PyPI", lambda: pypi_registry.facts(target.name, target.version)),
        KIND_VSCODE: ("VS Marketplace", lambda: vscode_market.facts(target.name)),
        KIND_WINGET: (
            "winget-pkgs",
            lambda: winget_manifest.facts(target.name, target.version),
        ),
        KIND_GITHUB: ("GitHub API", lambda: github_repo.facts(target.name)),
    }
    if target.kind == KIND_FILE:
        return {"name": target.name, "status": [], "artifact": None}
    if target.kind == KIND_UNREAD:  # 까닭은 대상의 notes 가 든다 — 물을 원천이 없다
        return {"name": target.name, "status": ["unread"]}
    source, hand = hands[target.kind]
    facts = ledger.run(source, hand) or {"name": target.name, "status": ["unreached"]}
    ledger.lines += facts.pop("missed", [])
    return facts


def _license_text(url: str | None, ledger: Ledger) -> str | None:
    if not url:
        return None
    body = ledger.run(
        "license text", lambda: get_bytes(url, "license text", ARTIFACT_MAX_BYTES)
    )
    return body.decode("utf-8", "replace") if body else None


def _osv_keys(
    target: Target, facts: dict, deps: list[tuple[str, str, str]], nested: list
) -> list[tuple[str, str, str]]:
    # 원천에서 지워진 패키지는 판이 안 풀린다 — 댄 판으로, 판도 없으면 모든 판으로 OSV 에 묻는다
    gone = "missing" in (facts.get("status") or [])
    version = facts.get("version") or target.version or ("" if gone else None)
    if version is None:
        return []
    if target.kind == KIND_VSCODE:
        return [(OSV_VSCODE, target.name, version)]
    eco = OSV_ECOSYSTEM.get(target.kind)
    if eco is None:
        return []
    keys = [(eco, target.name, version)] + [(eco, n, v) for n, v, _ in deps]
    keys += [(OSV_ECOSYSTEM[k], n, v) for k, n, v in nested]
    return list(dict.fromkeys(keys))


def _artifact(
    facts: dict, target: Target, run_dir: pathlib.Path, ledger: Ledger
) -> dict | None:
    if target.kind == KIND_FILE:
        found = {
            "file": target.name,
            "bytes": pathlib.Path(target.name).stat().st_size,
            "hash_ok": None,
        }
        kind = "local"
    else:
        meta = facts.get("artifact")
        if not meta or not meta.get("url"):
            return None
        found = ledger.run("artifact download", lambda: artifact.fetch(meta, run_dir))
        if found is None:
            return None
        kind = meta.get("type", "")
    found.update(artifact.inspect(found["file"], kind, run_dir / UNPACK_DIR))
    return found


def _local(found: dict | None, run_dir: pathlib.Path, target: Target) -> dict | None:
    if not found:
        return None
    path = found["file"]
    scan_root = path if target.kind == KIND_FILE else str(run_dir)
    try:
        digest = localscan.sha256(path)
    except OSError:  # 받자마자 백신이 치웠다 — 점검은 이어 가고 신호가 사람에게 알린다
        digest = None
        found["vanished"].append(pathlib.Path(path).name)
    return {
        "sha256": digest,
        "signature": localscan.signature(path),
        "defender": localscan.defender(scan_root),
    }


def detach(gathered: dict, run_dir: pathlib.Path) -> None:
    """모은 사실이 ``run_dir`` 없이도 서게 한다 — 설치 때 도는 글이 있으면 글 파일을 ``<run_dir>-texts`` 에 남기고, 받은 파일의 경로는 이름만
    남긴다(사람이 댄 파일 경로는 그대로다). 부른 쪽이 그 뒤 ``run_dir`` 을 지운다."""
    found = gathered.get("artifact")
    if found:
        kept = run_dir.with_name(run_dir.name + TEXTS_SUFFIX)
        artifact.keep_texts(found, run_dir / UNPACK_DIR, kept)
        if gathered["target"]["kind"] != KIND_FILE:
            found["file"] = pathlib.Path(found["file"]).name


def gather(
    target: Target, nested: list, run_dir: pathlib.Path, license_db: dict
) -> dict:
    ledger = Ledger()
    facts = _registry(target, ledger)
    version = facts.get("version")
    deps_info, deps = None, []
    if (
        target.kind in DEPSDEV_SYSTEM
        and version
        and "missing" not in facts.get("status", [])
    ):
        deps_info = ledger.run(
            "deps.dev", lambda: depsdev.version_info(target.kind, target.name, version)
        )
        deps = (
            ledger.run(
                "deps.dev graph",
                lambda: depsdev.dependencies(target.kind, target.name, version),
            )
            or []
        )
    license_texts = list(facts.get("license_raw") or []) + list(
        (deps_info or {}).get("licenses") or []
    )
    license_text = (
        None
        if license_texts or target.kind != KIND_VSCODE
        else _license_text(facts.get("license_url"), ledger)
    )
    license_texts = license_texts or names_in_text(
        (license_text or "")[:LICENSE_TITLE_SPAN]
    )
    keys = _osv_keys(target, facts, deps, nested)
    vulns = ledger.run("OSV", lambda: osv.lookup(keys)) if keys else None
    card = (
        ledger.run("OpenSSF Scorecard", lambda: scorecard.score(facts.get("repo")))
        if facts.get("repo")
        else None
    )
    found = _artifact(facts, target, run_dir, ledger)
    return {
        "target": {
            "kind": target.kind,
            "name": target.name,
            "requested_version": target.version,
            "notes": target.notes,
            "wanted": target.wanted,
        },
        "facts": facts,
        "provenance_depsdev": (deps_info or {}).get("slsa"),
        "license": {
            **classify(license_texts, license_db),
            "text": license_text,
            "url": facts.get("license_url"),
        },
        "vulns": None
        if vulns is None
        else [{"package": list(k), "vulns": v} for k, v in vulns.items() if v],
        "dependencies": len(deps),
        "scorecard": card,
        "artifact": found,
        "local": _local(found, run_dir, target),
        "coverage": ledger.lines,
    }
