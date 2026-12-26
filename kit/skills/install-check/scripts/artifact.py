"""설치에 쓰일 압축본 하나를 **실행 없이** 새 빈 폴더에 받고 풀어, 설치 때 도는 글과 의심 자리를 뽑는다.

부르는 꼴 — ``fetch(artifact, into)`` 로 받아 해시를 대 보고, ``inspect(path, kind, work_dir)`` 로 ``work_dir`` 에 풀어 읽는다. 푼 폴더를 지우기
앞에 ``keep_texts(found, work_dir, kept)`` 가 설치 때 도는 글이 있는 압축본의 글 파일을 남긴다.
내는 것 — ``fetch`` 는 ``{"file", "bytes", "hash_ok"}``(``hash_ok`` 는 원천이 단 해시와 같나 · 해시가 없으면 None).
``inspect`` 는 ``{"install_texts", "manifest_hooks", "pth_files", "binaries", "injection_hits", "unpack_error", "vanished"}`` —
못 풀었거나 푼 것을 못 읽은 압축본은 ``unpack_error`` 에 까닭을 적고 거기까지 본 것만 든다(남이 지은 압축본이 점검을 죽이지 못하게).
던지는 것 — ``net.Unreached`` · ``net.TooLarge``(받지 못함).

⚠ 받은 것은 남이 지은 데이터다 — 풀 때 바깥 경로로 새는 항목은 버리고(``tarfile`` 의 data 거름 · zip 은 경로를 대 본다), 아무것도
실행하지 않는다. 설치 스크립트가 부르는 파일은 글로만 읽는다.
"""

from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import re
import tarfile
import zipfile

from consts import ARTIFACT_MAX_BYTES, NPM_INSTALL_HOOKS, PROMPT_INJECTION_WORDS
from net import Unreached, get_bytes

SOURCE = "artifact download"
TEXT_LIMIT = 4000  # 설치 때 도는 글 하나를 모델에게 넘기는 길이
SCAN_TEXT_MAX = 1024 * 1024  # 이보다 큰 파일은 AI 에게 하는 말을 찾지 않는다
BINARY_SNIFF = (
    8192  # 머리의 이만큼에 NUL 바이트가 있으면 글 파일이 아니다(git 의 가름과 같다)
)
MAX_MEMBERS = 20000
BINARY_SUFFIXES = (
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".node",
    ".bin",
    ".scr",
    ".ps1",
    ".bat",
    ".cmd",
    ".vbs",
)
SCRIPT_FILE = re.compile(r"([\w./\\-]+\.(?:js|cjs|mjs|py|sh|ps1|bat|cmd))")
TEXT_SUFFIXES = (
    ".md",
    ".txt",
    ".json",
    ".js",
    ".cjs",
    ".mjs",
    ".ts",
    ".py",
    ".cfg",
    ".toml",
    ".yml",
    ".yaml",
    ".html",
)
READ_SUFFIXES = TEXT_SUFFIXES + (
    ".sh",
    ".ps1",
    ".bat",
    ".cmd",
    ".vbs",
    ".pth",
)  # NUL 을 섞어 바이너리로 보이게 해도 남기는 꼴


def _hash_ok(body: bytes, artifact: dict) -> bool | None:
    integrity = artifact.get("integrity") or ""
    if integrity.startswith("sha512-"):
        return (
            base64.b64encode(hashlib.sha512(body).digest()).decode()
            == integrity[len("sha512-") :]
        )
    if artifact.get("sha256"):
        return hashlib.sha256(body).hexdigest() == artifact["sha256"].lower()
    return None


def fetch(artifact: dict, into: pathlib.Path) -> dict:
    url = artifact["url"]
    name = (
        artifact.get("filename")
        or url.split("?")[0].rstrip("/").split("/")[-1]
        or "download.bin"
    )
    if artifact.get("type") == "vsix" and not name.endswith(".vsix"):
        name = "extension.vsix"
    body = get_bytes(url, SOURCE, ARTIFACT_MAX_BYTES)
    if body is None:
        raise Unreached(SOURCE, f"404 — {url}")
    into.mkdir(parents=True, exist_ok=False)
    path = into / name
    path.write_bytes(body)
    return {"file": str(path), "bytes": len(body), "hash_ok": _hash_ok(body, artifact)}


def _unpack(path: pathlib.Path, out: pathlib.Path) -> pathlib.Path | None:
    """tar · zip 꼴(vsix · wheel 포함)을 ``out`` 에 푼다 — 파일이 아니거나 다른 꼴이면 None."""
    if not path.is_file():
        return None
    if tarfile.is_tarfile(path):
        with tarfile.open(path) as archive:
            members = archive.getmembers()[:MAX_MEMBERS]
            archive.extractall(out, members=members, filter="data")
        return out
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            root = out.resolve()
            for info in archive.infolist()[:MAX_MEMBERS]:
                target = (out / info.filename).resolve()
                if root in target.parents or target == root:
                    archive.extract(info, out)
        return out
    return None


def _read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")[:TEXT_LIMIT]


def keep_texts(found: dict, unpacked: pathlib.Path, kept: pathlib.Path) -> None:
    """설치 때 도는 글이 있는 압축본이면 푼 글 파일을 다 ``kept`` 에 남기고 그 자리를 ``found["texts_dir"]`` 에 적는다 — 설치 글이 부르는
    다른 파일과 잘린 나머지를 푼 폴더를 지운 뒤에도 모델이 읽는다. 바이너리는 안 남긴다. 그 사이 못 읽게 된 파일(백신이 치운 것 따위)은
    ``found["vanished"]`` 에 더한다."""
    entries = found["install_texts"] + found["pth_files"]
    if not entries and not found["manifest_hooks"]:
        return
    gone = [e["file"] for e in entries if not (unpacked / e["file"]).is_file()]
    for source in [f for f in unpacked.rglob("*") if f.is_file()]:
        name = source.relative_to(unpacked)
        try:
            body = source.read_bytes()
            if (
                source.suffix.lower() not in READ_SUFFIXES
                and b"\0" in body[:BINARY_SNIFF]
            ):
                continue
            (kept / name).parent.mkdir(parents=True, exist_ok=True)
            (kept / name).write_bytes(body)
        except OSError:
            gone.append(str(name))
    found["vanished"] += gone
    if kept.is_dir():
        found["texts_dir"] = str(kept)


def _npm_hooks(root: pathlib.Path) -> tuple[dict, list[dict]]:
    """압축본 안 package.json 의 설치 훅과, 훅이 부르는 파일의 글."""
    manifest = next(iter(sorted(root.glob("*/package.json"))), None)
    if manifest is None:
        return {}, []
    scripts = (
        json.loads(manifest.read_text(encoding="utf-8", errors="replace")).get(
            "scripts"
        )
        or {}
    )
    hooks = {k: v for k, v in scripts.items() if k in NPM_INSTALL_HOOKS}
    texts = []
    for command in hooks.values():
        for ref in SCRIPT_FILE.findall(command):
            file = manifest.parent / ref
            if file.is_file():
                texts.append({"file": str(file.relative_to(root)), "text": _read(file)})
    return hooks, texts


def inspect(path: str, kind: str, work_dir: pathlib.Path) -> dict:
    found = {
        "manifest_hooks": None,
        "install_texts": [],
        "pth_files": [],
        "binaries": [],
        "injection_hits": [],
        "unpack_error": None,
        "vanished": [],
    }
    try:
        root = _unpack(pathlib.Path(path), work_dir)
        if root is not None:
            _look(root, kind, found)
    except (
        tarfile.TarError,
        zipfile.BadZipFile,
        OSError,
        ValueError,
        EOFError,
    ) as error:
        found["unpack_error"] = f"{type(error).__name__}: {error}"
    return found


def _look(root: pathlib.Path, kind: str, found: dict) -> None:
    """푼 폴더에서 설치 때 도는 글 · 실행 파일 · AI 에게 하는 말을 찾아 ``found`` 의 칸을 채운다."""
    files = [f for f in root.rglob("*") if f.is_file()]
    if kind == "npm-tgz":
        found["manifest_hooks"], found["install_texts"] = _npm_hooks(root)
    if kind == "sdist":
        found["install_texts"] = [
            {"file": str(f.relative_to(root)), "text": _read(f)}
            for f in files
            if f.name == "setup.py"
        ]
    found["pth_files"] = [
        {"file": str(f.relative_to(root)), "text": _read(f)}
        for f in files
        if f.suffix == ".pth"
    ]
    found["binaries"] = sorted(
        str(f.relative_to(root)) for f in files if f.suffix.lower() in BINARY_SUFFIXES
    )
    for file in files:
        if (
            file.suffix.lower() in TEXT_SUFFIXES
            and file.stat().st_size <= SCAN_TEXT_MAX
        ):
            lowered = file.read_text(encoding="utf-8", errors="replace").lower()
            hits = [w for w in PROMPT_INJECTION_WORDS if w in lowered]
            if hits:
                found["injection_hits"].append(
                    {"file": str(file.relative_to(root)), "words": hits}
                )
