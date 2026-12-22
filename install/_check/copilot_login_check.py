"""Copilot 전용 OAuth 와 설정 저장소용 gh 로그인이 분리되는지 재는 focused regression check.

층 — 쓰는 사람의 계약.
걷는 조건 — Copilot 로그인 흐름이 사라지거나 gh 키링이 Copilot 계정 저장에 쓰이지 않을 때.

막는 결함 — 설치가 개인 gh 토큰을 Copilot OAuth 보다 먼저 써 회사 Copilot 로그인이 저장되지 않아,
사용자가 설치 성공 뒤에도 라이선스 오류를 겪는다.
1. 실제로 났다: 사내 설치가 gh 자격을 Copilot 로그인으로 간주하던 흐름이다.
2. 조용하다: gh 성공 줄과 Copilot 실패가 서로 다른 상태인데 설치 완료처럼 보일 수 있다.
3. 크게 다친다: 회사 Copilot 을 사용할 수 없어 같은 로그인 문제를 다시 고쳐야 한다.
4. 다른 자리가 안 잡는다: 설치기 끝 검증은 기존에 사내 Copilot 로그인을 재지 않았다.

기록 파일 판정이 막는 결함 — 로그인 프로세스가 설치 창의 기록 파일 손잡이를 쥐어, 로그인을 안 마친 설치마다 임시 기록이 사람
PC 에 남는다. 지우기는 조용히 지고, 로그인 상태만 재는 다른 판정은 이것을 못 본다.

도는 자리 — 설정 저장소의 배포본 뽑기(`scripts/build-dist.sh`)의 건넴 전 문.

    python -X utf8 install/_check/copilot_login_check.py

망·OAuth 브라우저·실제 자격은 쓰지 않는다. 거짓 자식 프로세스가 환경과 종료 상태의 계약만 잰다.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
VERDICT = ROOT / "seeds" / "check" / "_check"
if str(VERDICT) not in sys.path:
    sys.path.insert(0, str(VERDICT))

from _verdict import Unmeasured, edge, finish, report  # noqa: E402


def _powershell():
    found = shutil.which("powershell.exe") or shutil.which("powershell")
    if not found:
        raise Unmeasured("PowerShell 을 못 찾아 Copilot OAuth 자식을 못 잰다")
    return found


def _ps_state():
    script = r"""
param([string]$Root)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
. (Join-Path $Root 'install\lib\process.ps1')
. (Join-Path $Root 'install\lib\gh.ps1')

$temp = Join-Path ([IO.Path]::GetTempPath()) ('paisetup-copilot-check-' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $temp -Force)
try {
  $env:COPILOT_GITHUB_TOKEN = 'copilot-marker'
  $env:GH_TOKEN = 'gh-marker'
  $env:GITHUB_TOKEN = 'github-marker'
  $env:COPILOT_FAKE_OUT = Join-Path $temp 'child.txt'
  $env:COPILOT_FAKE_RC = '0'
  $fake = Join-Path $temp 'copilot-fake.cmd'
  @'
@echo off
setlocal
  echo [%COPILOT_GITHUB_TOKEN%]^|[%GH_TOKEN%]^|[%GITHUB_TOKEN%]>"%COPILOT_FAKE_OUT%"
exit /b %COPILOT_FAKE_RC%
'@ | Set-Content -LiteralPath $fake -Encoding ASCII

  $ok = Start-CopilotLoginProcess $fake
  [void]$ok.WaitForExit(10000)
  $child = (Get-Content -LiteralPath $env:COPILOT_FAKE_OUT -Raw).Trim()
  $parentKept = @(
    $env:COPILOT_GITHUB_TOKEN -eq 'copilot-marker'
    $env:GH_TOKEN -eq 'gh-marker'
    $env:GITHUB_TOKEN -eq 'github-marker'
  ) -notcontains $false
  $okState = (Get-CopilotLoginResult $ok @()).State
  $persistentTokens = @(
    @{ Name = 'GH_TOKEN'; Scope = 'User' }
    @{ Name = 'GITHUB_TOKEN'; Scope = 'Machine' }
  )
  $overrideState = (Get-CopilotLoginResult $ok $persistentTokens).State
  $okLines = Get-CopilotLoginLines @{ State = 'ok' } @()
  $overrideLines = Get-CopilotLoginLines @{ State = 'override' } $persistentTokens

  $env:COPILOT_FAKE_RC = '7'
  $failed = Start-CopilotLoginProcess $fake
  [void]$failed.WaitForExit(10000)
  $failedState = (Get-CopilotLoginResult $failed @()).State

  $pendingFake = Join-Path $temp 'copilot-pending.cmd'
  '@echo off' + [Environment]::NewLine + 'ping -n 5 127.0.0.1 >nul' + [Environment]::NewLine |
    Set-Content -LiteralPath $pendingFake -Encoding ASCII
  $pending = Start-CopilotLoginProcess $pendingFake
  Start-Sleep -Milliseconds 100
  $pendingState = (Get-CopilotLoginResult $pending @()).State
  if (-not $pending.HasExited) { taskkill.exe /T /F /PID $pending.Id | Out-Null }

  $state = @{
    child = $child
    parentKept = $parentKept
    okState = $okState
    overrideState = $overrideState
    failedState = $failedState
    pendingState = $pendingState
    okText = ($okLines.Lines -join "`n")
    overrideText = ($overrideLines.Lines -join "`n")
  }
  'COPILOT_CHECK=' + ($state | ConvertTo-Json -Compress)
} finally {
  Remove-Item Env:COPILOT_GITHUB_TOKEN, Env:GH_TOKEN, Env:GITHUB_TOKEN, Env:COPILOT_FAKE_OUT, Env:COPILOT_FAKE_RC `
    -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue
}
"""
    with tempfile.TemporaryDirectory(prefix="paisetup-copilot-check-") as td:
        script_path = Path(td) / "check.ps1"
        script_path.write_text(script, encoding="ascii")
        run = subprocess.run(
            [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path), "-Root", str(ROOT)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
    if run.returncode != 0:
        raise Unmeasured(
            f"PowerShell 자식 검사가 끝나지 않았다 (코드 {run.returncode}) — "
            f"{(run.stderr or run.stdout).strip()[-500:]}"
        )
    rows = [line.removeprefix("COPILOT_CHECK=") for line in run.stdout.splitlines()
            if line.startswith("COPILOT_CHECK=")]
    if not rows:
        raise Unmeasured(f"PowerShell 자식 검사가 결과 JSON 을 내지 않았다 — {run.stdout[-500:]}")
    try:
        return json.loads(rows[-1])
    except json.JSONDecodeError as exc:
        raise Unmeasured(f"PowerShell 자식 결과 JSON 을 읽지 못했다 — {exc}") from exc


def _log_released():
    """로그인이 기다리는 동안 설치의 출력 파일이 지워지나 — 설치 창처럼 출력을 파일로 돌린 PowerShell 이 로그인을 띄우고 끝난다."""
    script = r"""
param([string]$Root, [string]$Fake)
. (Join-Path $Root 'install\lib\process.ps1')
. (Join-Path $Root 'install\lib\gh.ps1')
'PENDING_PID=' + (Start-CopilotLoginProcess $Fake).Id
"""
    with tempfile.TemporaryDirectory(prefix="paisetup-copilot-log-", ignore_cleanup_errors=True) as td:
        script_path, fake, log = Path(td) / "log.ps1", Path(td) / "pending.cmd", Path(td) / "install.out"
        script_path.write_text(script, encoding="ascii")
        fake.write_text("@ping -n 30 127.0.0.1 >nul\n", encoding="ascii")
        with log.open("wb") as out:
            subprocess.run(
                [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path),
                 "-Root", str(ROOT), "-Fake", str(fake)],
                stdin=subprocess.DEVNULL, stdout=out, stderr=out, timeout=45, check=False)
        said = log.read_text(encoding="ascii", errors="replace")
        if "PENDING_PID=" not in said:
            raise Unmeasured(f"기다리는 로그인을 못 띄웠다 — {said[-500:]}")
        pid = said.split("PENDING_PID=")[1].split()[0]
        try:
            listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                                    errors="replace", check=False).stdout
            if pid not in listed:
                raise Unmeasured("기다려야 할 로그인이 먼저 끝나 기록 파일을 못 잰다")
            try:
                log.unlink()
            except PermissionError:
                return False
            return True
        finally:
            subprocess.run(["taskkill", "/T", "/F", "/PID", pid], capture_output=True, check=False)


def main():
    state = _ps_state()
    report("OAuth 자식에서 토큰 우선 자격 셋이 모두 빠진다", state["child"] == "[]|[]|[]")
    report("OAuth 자식 환경만 바꾸고 설치기 부모 토큰은 그대로 둔다", state["parentKept"] is True)
    report("종료 0 은 Copilot OAuth 완료로 판정한다", state["okState"] == "ok")
    report("영속 토큰이 남으면 OAuth 0 도 저장 자격 성공으로 판정하지 않는다", state["overrideState"] == "override")
    report("종료 7 은 실패 상태로 판정한다", state["failedState"] == "failed")
    report("끝나지 않은 OAuth 는 대기 상태로 판정한다", state["pendingState"] == "pending")
    report("성공 안내가 계정 형식과 계정 검증 한계를 함께 알린다",
           "EP아이디_PFM" in state["okText"] and "계정 이름까지 확인하지는 않습니다" in state["okText"])
    report("우선 토큰 안내가 직접 고칠 명령과 계정을 함께 알린다",
           "Remove-Item Env:GH_TOKEN" in state["overrideText"]
           and "[Environment]::SetEnvironmentVariable('GH_TOKEN', $null, 'User')" in state["overrideText"]
           and "[Environment]::SetEnvironmentVariable('GITHUB_TOKEN', $null, 'Machine')" in state["overrideText"]
           and "관리자 PowerShell" in state["overrideText"]
           and "copilot login --web-flow" in state["overrideText"]
           and "EP아이디_PFM" in state["overrideText"])

    report("로그인이 끝나기 전에도 설치 창이 제 기록 파일을 지울 수 있다", _log_released())
    edge("실제 회사 Entra 승인과 Copilot 라이선스는 이 검사 밖 — 현장 브라우저 계정과 첫 CLI 요청으로 확인")
    return finish("설치기의 Copilot OAuth 우선순위 · 결과 안내 · gh 분리")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Unmeasured as exc:
        raise SystemExit(2) from exc
