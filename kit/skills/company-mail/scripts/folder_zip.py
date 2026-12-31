"""첨부할 폴더 하나를 zip 으로 묶는다 — 어떤 이름의 폴더 · 파일을 잡동사니나 비밀로 보고 빼나의 목록과 뺀 까닭의 말, 못 읽는 파일이 있거나 zip 이 너무 클 때 멈추는 말이 여기 있고, 몇 MB 까지인가와 실은 것 · 뺀 것을 몇 줄 보이나는 부르는
`mail_draft` 가 정한다.

가름은 이름으로만 한다 — 파일 속은 안 본다. 넓게 빼는 쪽이 낫다: 잘못 뺀 것은 「뺐다」 줄을 보고 ``--attach`` 로 더하면 되지만,
잘못 실린 비밀은 나간 메일에서 못 거둔다.
"""

from __future__ import annotations

import fnmatch
import os
import pathlib
import stat
import unicodedata
import zipfile
from typing import NamedTuple

VCS = "버전 관리 폴더"
JUNK = "만들면 다시 서는 것 · 잡동사니"
SECRET = "비밀일 수 있는 이름"
LINK = "바로가기 — 따라가지 않는다"
EMPTY = "빈 폴더 — 실을 파일이 없다"

# 이름은 소문자로 견준다. 「비번」 은 낱말 머리에서만 본다 — 「장비번호」 에도 든다
SKIP_DIRS = {
    **dict.fromkeys((".git", ".svn", ".hg"), VCS),
    **dict.fromkeys(("__pycache__", "node_modules", ".venv", "venv", ".pytest_cache", ".mypy_cache", ".ruff_cache", "graphify-out"), JUNK),
    **dict.fromkeys(("secrets", "secrets.d", ".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker"), SECRET),
}
JUNK_FILES = ("*.pyc", "*.pyo", "*.tmp", "~$*", "thumbs.db", "desktop.ini", ".ds_store")
SECRET_FILES = (
    "*.env", "*.env.*", ".envrc", "env.local", ".netrc", "_netrc", ".npmrc", ".pypirc", ".git-credentials",   # 설정에 든 키
    "settings.local.json", "local.settings.json", ".mcp.json", "*.tfstate", "*.tfstate.*", "*.tfvars",
    "*.pem", "*.key", "*.pfx", "*.p12", "*.ppk", "*.kdbx", "*.jks", "*.keystore",                           # 열쇠 · 인증서 · 암호 금고
    "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*serviceaccount*.json", "*service[-_]account*.json",
    "token.txt", "apikey*.txt", "api[-_ ]key*.txt", "*password*", "*passwd*",
    "*비밀번호*", "*패스워드*", "비번*", "*[-_ ]비번*", "*암호*", "*계정정보*", "*계정 정보*", "*공인인증서*", "*공동인증서*", "*금융인증서*",
    "*session*.json", "*cookie*.json", "*cookie*.txt", "cookies", "cookies.*", "storage*state*.json", "*.har",  # 로그인 세션
    "*credential*.json", "credentials", "credentials.*", "secret.*", "secrets.*", "*[-_]secret*", "token.json",
    "tokens.json", "*[-_]token.json", "auth.json",
)
LINK_TAGS = (getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C), getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003))


class FolderZipError(Exception):
    """zip 을 못 짓는다 — 그 말이 그대로 사람에게 간다."""


class Packed(NamedTuple):
    path: pathlib.Path
    files: list       # zip 에 든 이름(폴더 이름부터)
    left: list        # (폴더 안의 상대 경로, 뺀 까닭) — 통째로 뺀 폴더는 끝에 /


def is_link(path: str) -> bool:
    """심볼릭 링크 · 정션 — 폴더 밖의 것이 딸려 온다. OneDrive 의 자리 표시 파일도 리파스 점이라 태그로 가린다."""
    return os.path.islink(path) or getattr(os.lstat(path), "st_reparse_tag", 0) in LINK_TAGS


def why_left_out(name: str) -> str:
    """파일 이름 → 빼는 까닭. 싣는 파일이면 빈 글."""
    low = unicodedata.normalize("NFC", name).casefold()   # 맥에서 온 한글 이름은 자모로 풀려 있다
    if any(fnmatch.fnmatchcase(low, p) for p in SECRET_FILES):
        return SECRET
    return JUNK if any(fnmatch.fnmatchcase(low, p) for p in JUNK_FILES) else ""


def pack(folder: pathlib.Path, into: pathlib.Path, most_bytes: int) -> Packed:
    """``folder`` 를 ``into`` 아래 ``<폴더 이름>.zip`` 으로. 실을 파일이 없거나 · zip 이 ``most_bytes`` 를 넘거나 · 못 읽는 것이
    있으면 ``FolderZipError`` — 말없이 빠진 채 나가지 않게."""
    if not folder.is_dir():
        raise FolderZipError(f"압축할 폴더가 없다: {folder}")
    if not folder.name:
        raise FolderZipError(f"드라이브 전체는 압축하지 않는다: {folder} — 그 안의 폴더를 준다")
    if any(SKIP_DIRS.get(part.casefold()) in (SECRET, VCS) for part in folder.parts):
        raise FolderZipError(f"비밀 · 버전 관리 폴더(와 그 안)는 압축하지 않는다: {folder}")
    target = into / f"{folder.name}.zip"
    files, left = [], []

    def unreadable(exc: OSError):
        raise FolderZipError(f"폴더를 못 읽었다: {exc.filename} ({exc.strerror})")

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as box:
        for root, dirs, names in os.walk(folder, onerror=unreadable):
            below = pathlib.Path(root).relative_to(folder)
            if not dirs and not names and below.parts:
                left.append((f"{below.as_posix()}/", EMPTY))
            kept = []
            for name in sorted(dirs):
                why = SKIP_DIRS.get(name.casefold()) or (LINK if is_link(os.path.join(root, name)) else "")
                if why:
                    left.append((f"{(below / name).as_posix()}/", why))
                else:
                    kept.append(name)
            dirs[:] = kept
            for name in sorted(names):
                path, rel = os.path.join(root, name), (below / name).as_posix()
                why = why_left_out(name) or (LINK if is_link(path) else "")
                if why:
                    left.append((rel, why))
                    continue
                arc = f"{folder.name}/{rel}"
                try:
                    box.write(path, arc)
                except OSError as exc:
                    raise FolderZipError(f"파일을 못 읽었다: {path} ({exc.strerror}) — 그 파일을 닫고 다시 한다") from exc
                files.append(arc)
                if box.fp.tell() > most_bytes:
                    raise FolderZipError(too_big(folder, most_bytes))
    if not files:
        raise FolderZipError(f"압축할 파일이 없다: {folder}" + (f" — 뺀 것 {len(left)} 개뿐이다" if left else ""))
    if target.stat().st_size > most_bytes:
        raise FolderZipError(too_big(folder, most_bytes))
    return Packed(target, files, left)


def too_big(folder: pathlib.Path, most_bytes: int) -> str:
    return (f"압축해도 {most_bytes // (1024 * 1024)}MB 를 넘는다: {folder} — 대용량 첨부는 웹메일 임시저장이 안 든다. 폴더를 줄이거나, "
            "직접 압축해 띄운 편집 화면에서 사람이 대용량으로 붙인다")
