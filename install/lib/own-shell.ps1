# 어느 터미널에서 띄웠든 Windows PowerShell 5.1 이 제 모듈로 돌게 한다 — 바로 불리는 스크립트(설치 창 · 몸통 · AI 에게 맡기는 손)가 첫 일로 부른다.
#
#   부르는 꼴  . <이 파일>; Use-OwnShell $PSCommandPath $PSBoundParameters $args; if ($PSEdition -eq 'Core') { exit $LASTEXITCODE }
#   하는 일    5.1 이면 이 프로세스의 `PSModulePath` 를 5.1 의 자리로 다시 세운다 — 뒤에 띄우는 자식이 다 물려받는다.
#              PowerShell 7 이면 부른 스크립트를 같은 인자로 5.1 에서 돌리고 그 종료 값을 `$LASTEXITCODE` 에 남긴다.
# ⚠ **PowerShell 7 이 띄운 프로세스는 7 의 모듈 자리를 앞에 둔 채 물려받는다** — 5.1 이 거기서 7 의 `Microsoft.PowerShell.Utility` · `Security` 를
#   먼저 찾고 못 실어 `Get-FileHash` · `Get-ExecutionPolicy` 가 「없는 명령」이 된다. 그래서 5.1 의 제 자리(`$PSHOME`)를 맨 앞에 둔다.
# ⚠ **여기서는 모듈에 든 명령(`Join-Path` · `Test-Path` 따위)을 안 쓴다** — 자리를 세우기 전에 부르면 그 모듈부터 잘못 찾는다.
function Use-OwnShell([string]$Entry, $Bound, $Rest) {
  if ($PSEdition -eq 'Core') {
    # 꺼진 스위치는 뺀다 — 5.1 의 `-File` 은 `-이름:False` 를 스위치로 못 바꾼다
    $argv = @(foreach ($k in $Bound.Keys) {
      if ($Bound[$k] -is [switch]) { if ($Bound[$k]) { "-$k" } } else { "-$k"; "$($Bound[$k])" }
    })
    $env:PAISETUP_HANDED_BY = $PID   # 끝나기를 기다리는 이 프로세스를 자식이 「도는 다른 설치」로 안 세게(`Find-EngineHolders`)
    & "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $Entry @argv @Rest
    $env:PAISETUP_HANDED_BY = $null
    return
  }

  # 사람과 회사가 더한 자리(레지스트리의 사용자 · 기계 값)는 그 뒤에 그대로 둔다 — 설치 끝에 여는 앱의 터미널도 이 값을 물려받는다
  $env:PSModulePath = @(
    "$PSHOME\Modules"
    "$([Environment]::GetFolderPath('MyDocuments'))\WindowsPowerShell\Modules"
    "$env:ProgramFiles\WindowsPowerShell\Modules"
    [Environment]::GetEnvironmentVariable('PSModulePath', 'User') -split ';'
    [Environment]::GetEnvironmentVariable('PSModulePath', 'Machine') -split ';'
  ).Where({ $_ }) -join ';'
}
