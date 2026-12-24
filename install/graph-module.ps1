# Teams 로 보내기 · 답장이 쓰는 PowerShell 모듈 하나를 내 계정에 깐다 — 설치기가 백그라운드 자식으로 띄우고(`Start-GraphModule`) 결과 줄을
#   읽는다(`Complete-GraphModule`). 스킬 company-teams 의 보내는 손이 윈도 PowerShell 5.1 에서 이 모듈을 연다.
# 받는 것 — `-Name` 모듈 이름 · `-MinVersion` 스킬이 받는 가장 낮은 판이자 없을 때 까는 판(둘 다 `install/tables.ps1` 이 든다).
# 내는 것 — stdout 의 줄 `graph-module|<답>|<판이나 까닭>|<모듈 폴더>`. 끝 줄의 답은 `present`(열리는 것이 이미 있어 손대지 않음) ·
#   `installed`(깔았고 열린다) · `failed`(못 깔았거나 안 열린다)다. 앞 둘은 종료 0, `failed` 는 1 이다. 우리가 깐 판은 깔자마자 `put` 줄로
#   먼저 댄다 — 열어 보다 울타리에 걸려도 부르는 쪽이 그 판을 우리 것으로 적는다.
# ⚠ **로그인하지 않는다**(`Connect-MgGraph` 를 안 부른다) — 첫 로그인은 사람이 처음 보낼 때 제 손으로 한다.
# ⚠ **있나는 파일이 아니라 열리나로 가른다** — PowerShellGet 은 모듈을 제자리에 바로 복사해, 도중에 끊긴 설치가 이름과 판이 멀쩡한 반쪽
#   폴더를 남긴다. 목록만 보면 「있다」라 다시는 안 고쳐진다.
# ⚠ **열어 보기는 따로 띄운 프로세스가 한다** — 이 창이 열어 보면 연 DLL 을 쥔 채라, 안 열리는 폴더를 다시 깔 때 제가 쥔 파일에 막힌다.
param([Parameter(Mandatory = $true)][string]$Name, [Parameter(Mandatory = $true)][version]$MinVersion, [switch]$LoadOnly)

$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'   # 5.1 의 진행 막대는 받기를 몇 배로 늦춘다
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)   # 거두는 쪽이 UTF-8 로 읽는다

$Gallery      = 'https://www.powershellgallery.com/api/v2/'
$GalleryCap   = 30           # 갤러리에 닿나를 묻는 초 — 막힌 망에서 PowerShellGet 이 몇 분을 되풀이하기 전에 끝낸다. 프록시를 찾는 몫까지 덮는다
$NuGetMinimum = '2.8.5.201'  # PowerShellGet 이 요구하는 NuGet 공급자의 가장 낮은 판 — 없으면 확인 창을 띄우려다 진다

function Write-Answer([string]$Answer, [string]$Say, [string]$Folder) {
  $line = @('graph-module', $Answer, (($Say -replace '\|', '/') -replace '\s+', ' ').Trim(), $Folder) -join '|'
  [Console]::Out.WriteLine($line)
}

# 열어 보기만 하는 판(`-LoadOnly`) — 스킬과 같은 꼴로 열고 `load|<판>|<폴더>` 나 `fail|<까닭>` 한 줄을 낸다
if ($LoadOnly) {
  try {
    $m = Import-Module -Name $Name -MinimumVersion $MinVersion -PassThru
    [Console]::Out.WriteLine("load|$($m.Version)|$($m.ModuleBase)")
  } catch { [Console]::Out.WriteLine("fail|$($_.Exception.Message -replace '\s+', ' ')") }
  exit 0
}

# 새 윈도 PowerShell 에서 이 파일을 `-LoadOnly` 로 불러 열어 본다 — 내는 것 @{ Version; Folder; Why }. 열리면 `Why` 가 비고, 아니면 까닭이 든다.
function Test-ModuleLoad {
  $shell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
  $said = @(& $shell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $PSCommandPath -Name $Name -MinVersion $MinVersion -LoadOnly)
  $ok = @($said | Where-Object { "$_" -like 'load|*' }) | Select-Object -Last 1
  if ($ok) { $c = "$ok".Split('|'); return @{ Version = $c[1]; Folder = $c[2]; Why = '' } }
  $bad = @($said | Where-Object { "$_" -like 'fail|*' }) | Select-Object -Last 1
  return @{ Version = ''; Folder = ''; Why = $(if ($bad) { "$bad".Substring(5) } else { "PowerShell 이 답 없이 끝남 (종료 코드 $LASTEXITCODE)" }) }
}

$step = '설치된 모듈을 확인하지 못함'
try {
  # 목록에도 없으면 열어 볼 것이 없다 — 처음 까는 PC 가 프로세스 하나를 덜 띄운다
  $have = @(Get-Module -ListAvailable -Name $Name | Where-Object { $_.Version -ge $MinVersion } | Sort-Object Version -Descending)
  if ($have.Count) {
    $load = Test-ModuleLoad
    if (-not $load.Why) { Write-Answer 'present' $load.Version $load.Folder; exit 0 }
    if ($have[0].Version -gt $MinVersion) {   # 여는 쪽은 가장 새 판을 잡는다 — 옆에 깔아도 그 판이 먼저라 안 고쳐진다
      Write-Answer 'failed' "이미 있는 $($have[0].Version) 버전이 열리지 않음 — 이 폴더를 지우고 다시 설치하세요: $($have[0].ModuleBase)" ''
      exit 1
    }
    [Console]::Out.WriteLine("이미 있는 모듈이 열리지 않아 다시 설치함 — $($load.Why)")
  }

  # 5.1 의 기본은 기계에 따라 TLS 1.0 이고 갤러리는 1.2 부터 받는다. 있는 값에 더한다 — 갈아 끼우면 회사가 켠 다른 판이 꺼진다
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  $step = 'PowerShell Gallery(www.powershellgallery.com)에 연결하지 못함'
  # 답이 오류여도(프록시의 407 따위) 닿은 것이다 — 그때는 PowerShellGet 이 제 길로 해 보게 두고, 아무 답도 없을 때만 여기서 끝낸다
  try { Invoke-WebRequest -Uri $Gallery -UseBasicParsing -TimeoutSec $GalleryCap | Out-Null }
  catch { if (-not $_.Exception.Response) { throw } }

  $step = '설치에 필요한 NuGet 공급자를 받지 못함'
  if (-not @(Get-PackageProvider -ListAvailable -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq 'NuGet' -and $_.Version -ge [version]$NuGetMinimum }).Count) {
    Install-PackageProvider -Name NuGet -MinimumVersion $NuGetMinimum -Scope CurrentUser -Force -ErrorAction Stop | Out-Null
  }

  $step = '모듈을 받거나 설치하지 못함'
  Install-Module -Name $Name -RequiredVersion $MinVersion -Scope CurrentUser -Repository PSGallery -Force -ErrorAction Stop

  $put = @(Get-Module -ListAvailable -Name $Name | Where-Object { $_.Version -eq $MinVersion }) | Select-Object -First 1
  if ($put) { Write-Answer 'put' $put.Version $put.ModuleBase }

  $load = Test-ModuleLoad
  if ($load.Why) { Write-Answer 'failed' "설치했지만 열리지 않음 — $($load.Why)" ''; exit 1 }
  Write-Answer 'installed' $load.Version $load.Folder
  exit 0
} catch {
  Write-Answer 'failed' "$step — $($_.Exception.Message)" ''
  exit 1
}
