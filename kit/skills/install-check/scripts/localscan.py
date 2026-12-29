"""받은 파일 · 폴더를 이 PC 에서 잰다 — SHA256 · 디지털 서명(Authenticode) · Microsoft Defender 사용자 지정 검사.

부르는 꼴 — ``sha256(path)`` · ``signature(path)`` · ``defender(path)``.
내는 것 — ``signature`` 는 ``{"status", "signer", "issuer", "not_after", "timestamped"}`` 이나 None(서명을 다는 꼴의 파일이 아님).
재지 못했으면(윈도가 아니다 · 시한을 넘겼다) ``status`` 가 ``unavailable`` 이고 ``message`` 가 까닭이다.
``defender`` 는 ``{"verdict": clean|threat|error|unavailable, "mode", "detail"}`` — Defender 가 돌지 않으면
검사 없이 ``unavailable``, 검사가 실패하면 ``error`` 다(실패도 종료 2 로 와 ``threat`` 와 갈리지 않는다).
부작용 — 없다. Defender 는 ``-DisableRemediation`` 으로 돌려 찾아도 지우거나 격리하지 않는다(관리자 권한 없이 돈다).
윈도가 아니면 서명 · Defender 는 ``unavailable`` 로 낸다.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import sys

from consts import (
    DEFENDER_CLEAN,
    DEFENDER_DIRS,
    DEFENDER_EXE,
    DEFENDER_FAILED_TAG,
    DEFENDER_FOUND,
    DEFENDER_NOT_RUNNING,
    DEFENDER_TIMEOUT,
)

SIGNED_SUFFIXES = (".exe", ".msi", ".dll", ".msix", ".appx", ".sys", ".ps1", ".cab")
PS_TIMEOUT = 60
CHUNK = 1024 * 1024
# 콘솔 프로그램(PowerShell · MpCmdRun)은 OEM 코드 페이지로 찍는다 — 한국어 윈도는 cp949 다
CONSOLE_ENCODING = "oem" if sys.platform == "win32" else "utf-8"
DETAIL_LINES = 6
# Get-AuthenticodeSignature 의 결과를 JSON 으로 — 경로는 환경 변수로 넘겨 따옴표 탈출을 피한다
SIGNATURE_PS = (
    "$s = Get-AuthenticodeSignature -LiteralPath $env:INSTALL_CHECK_PATH; "
    "[pscustomobject]@{status=$s.Status.ToString(); message=$s.StatusMessage; "
    "signer=$s.SignerCertificate.Subject; issuer=$s.SignerCertificate.Issuer; "
    "not_after=if ($s.SignerCertificate) { $s.SignerCertificate.NotAfter.ToString('s') } else { $null }; "
    "timestamped=($null -ne $s.TimeStamperCertificate)} | ConvertTo-Json -Compress"
)
MODE_PS = "(Get-MpComputerStatus).AMRunningMode"


def sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def _powershell(
    command: str, env_path: str | None = None
) -> subprocess.CompletedProcess:
    """PowerShell 한 줄을 돌린 끝 — 시한을 넘기거나 못 띄우면 출력이 비고 ``stderr`` 가 까닭인 실패로 낸다(그 칸만 못 잰 것이 되게)."""
    env = dict(os.environ, INSTALL_CHECK_PATH=env_path or "")
    args = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
    try:
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=PS_TIMEOUT,
            env=env,
            encoding=CONSOLE_ENCODING,
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        why = f"{PS_TIMEOUT}초 안에 안 끝났다"
    except OSError as error:
        why = f"PowerShell 을 못 띄웠다: {error}"
    return subprocess.CompletedProcess(args, 1, "", why)


def signature(path: str) -> dict | None:
    if not path.lower().endswith(SIGNED_SUFFIXES):
        return None
    if sys.platform != "win32":
        return {"status": "unavailable", "message": "윈도가 아니다"}
    done = _powershell(SIGNATURE_PS, path)
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {
            "status": "unavailable",
            "message": (done.stderr or done.stdout).strip()[:300],
        }


def _defender_exe() -> pathlib.Path | None:
    for variable, below in DEFENDER_DIRS:
        base = pathlib.Path(os.environ.get(variable, "")) / below
        if not base.is_dir():
            continue
        direct = base / DEFENDER_EXE
        if direct.is_file():
            return direct
        platforms = sorted(
            (p for p in base.iterdir() if (p / DEFENDER_EXE).is_file()),
            key=lambda p: [
                int(x) if x.isdigit() else 0 for x in p.name.split("-")[0].split(".")
            ],
        )
        if platforms:
            return platforms[-1] / DEFENDER_EXE
    return None


def defender(path: str) -> dict:
    exe = _defender_exe() if sys.platform == "win32" else None
    if exe is None:
        return {
            "verdict": "unavailable",
            "mode": None,
            "detail": "Defender 를 못 찾았다",
        }
    mode = _powershell(MODE_PS).stdout.strip() or None
    if mode == DEFENDER_NOT_RUNNING:
        return {
            "verdict": "unavailable",
            "mode": mode,
            "detail": "Defender 가 이 PC 에서 돌지 않는다(꺼졌거나 다른 백신이 맡았다)",
        }
    try:
        done = subprocess.run(
            [
                str(exe),
                "-Scan",
                "-ScanType",
                "3",
                "-File",
                str(pathlib.Path(path).resolve()),
                "-DisableRemediation",
            ],
            capture_output=True,
            text=True,
            timeout=DEFENDER_TIMEOUT,
            encoding=CONSOLE_ENCODING,
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return {
            "verdict": "error",
            "mode": mode,
            "detail": f"{DEFENDER_TIMEOUT}초 안에 안 끝났다",
        }
    except OSError as error:
        return {"verdict": "error", "mode": mode, "detail": f"못 띄웠다: {error}"}
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    detail = "\n".join(lines[-DETAIL_LINES:])
    if done.returncode == DEFENDER_CLEAN:
        return {"verdict": "clean", "mode": mode, "detail": detail}
    # 종료 2 는 찾았다는 뜻이지만 검사 실패도 2 로 온다 — 실패는 지역화되지 않는 꼬리표로 가른다
    failed = any(DEFENDER_FAILED_TAG in line for line in lines)
    verdict = "threat" if done.returncode == DEFENDER_FOUND and not failed else "error"
    return {"verdict": verdict, "mode": mode, "detail": detail}
