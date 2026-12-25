#region 도구 홈의 규범 · 룰 · 스킬 — 손(`tool-homes.py`)을 부르고, 뱉은 줄을 화면과 끝 검증의 꼴로 옮긴다

# 무엇이 어느 도구 홈에 어떤 꼴로 가나는 짐의 표(`tool-homes.conf`)와 손(`tool-homes.py`)만 안다.
#   이 설치기는 그 사실을 안 들고 손을 부를 뿐이다. 줄의 꼴(`CHANGE=` · `WARN=` · `ERROR=` · `CHANGED=`)과 종료 값의 뜻은
#   손의 머리말이 들고, 그 꼴을 읽는 자리는 이 절의 세 함수뿐이다.

# 손을 한 번 부른다 — 돌려주는 것은 종료 값(`Rc` · 못 불렀으면 -1) · 뱉은 줄 전부(`Lines`) · `CHANGE=` 줄(`Changes`) ·
#   `ERROR=` 의 까닭(`Errors`). 판정이 종료 값에 서므로 `Invoke-Logged` 로 부른다(`Start-Process -PassThru` 가 아니다).
# `$CapSec` 를 주면 울타리 손(`Invoke-LoggedCapped`)으로 부른다 — 읽기만 하는 `check` 의 몫이다. 넘기면 `Rc` 가 -2 다. 홈을 쓰는 부름에는
#   안 준다 — 쓰다 거두면 반쯤 놓인 홈이 남는다. 홈을 쓰는 부름은 줄을 받는 즉시 `Show-ToolHomesLine` 으로 옮겨 찍는다 — 판정은
#   다 모은 `Lines` 로 부르는 쪽이 내린다.
function Invoke-ToolHomes([string]$Hand, [string[]]$HandArgs, [int]$CapSec = 0) {
  $log = [IO.Path]::GetTempFileName()
  if ($CapSec -gt 0) {
    $rc = Invoke-LoggedCapped 'python' (@('-X', 'utf8', $Hand) + $HandArgs) $log $CapSec -Quiet
    # 갈라 받은 오류 줄을 한 파일 꼴로 잇는다 — 꼴 밖의 줄(파이썬이 못 뜬 까닭)이 까닭으로 쓰인다. 자식이 쓴 바이트 그대로라(`-X utf8`)
    #   UTF-8 로 읽는다 — `*>` 가 짓는 파일과 달리 BOM 이 없어 이 파워셸의 기본(ANSI)으로 읽으면 한글이 깨진다
    $lines = @(@(Get-Content -LiteralPath $log, "$log.err" -Encoding UTF8 -ErrorAction SilentlyContinue) | ForEach-Object { "$_".TrimEnd() } | Where-Object { $_ })
  } else {
    $rc = Invoke-Logged 'python' (@('-X', 'utf8', $Hand) + $HandArgs) $log ${function:Show-ToolHomesLine}
    $lines = @(Get-Content -LiteralPath $log -ErrorAction SilentlyContinue | ForEach-Object { "$_".TrimEnd() } | Where-Object { $_ })
  }
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  return @{
    Rc      = $rc
    Lines   = $lines
    Changes = @($lines | Where-Object { $_ -like 'CHANGE=*' })
    Errors  = @($lines | Where-Object { $_ -like 'ERROR=*' } | ForEach-Object { $_.Substring('ERROR='.Length) })
  }
}

$UnitKeep  = 'keep'      # 소속을 못 가린 회차의 값 — 이미 깐 부서 스킬만 그대로 둔다
$UnitsCap  = 120         # 소속을 묻는 시한(초) — 세션 받기 한 번과 조직도의 부서 나무 한 벌을 덮는다. 넘기면 못 가린 것이다
$UnitValue = $UnitKeep   # 「도구별 홈」 걸음이 물어 바꾼다 — 그 걸음이 안 도는 회차(`-Only`)는 깔린 것을 그대로 읽는다
$UnitWhy   = ''          # 사내에서 물었는데 못 가린 까닭 한 줄 — 끝 줄 안내(`Show-UnitUnknownHint`)가 싣는다. 안 물은 회차는 빈 글자다

# 이 사람의 소속 값 — 손과 칸 없이 까는 걸음이 부서 스킬을 놓을지 가르는 글(`PAISETUP_UNITS`). 짐의 스킬 company-directory 가 사번으로 주소록 ·
#   조직도를 보고 답한다(`identity.py units` — 로그인을 새로 하지 않고 창을 안 연다). 받는 것 `$Uninstalling` · `$inside` · `$Kit` · `$ChoiceNone` ·
#   `$UnitKeep` · `$UnitsCap`.
#   내는 것 — 부서 열쇠들(쉼표) · 다른 부서면 `none` · 못 가렸으면 `keep`(사외 · python 없음 · 로그인 끊김 · 시한 넘김). 걷어내기면 `none`.
#   사내에서 물어 못 가렸으면 그 까닭을 `$script:UnitWhy` 에 남긴다 — 손의 `why|` 줄, 없으면 시한 · 종료 값.
# ⚠ **못 가린 것을 `none` 으로 내지 않는다** — 로그인이 끊긴 새벽 회차마다 쓰던 스킬이 말없이 걷힌다.
function Read-UnitValue {
  if ($Uninstalling) { return $ChoiceNone }
  $hand = Join-Path $Kit 'skills\company-directory\scripts\identity.py'
  if (-not $inside -or -not (Test-Path -LiteralPath $hand -PathType Leaf)) { return $UnitKeep }
  $log = [IO.Path]::GetTempFileName()
  $rc = Invoke-LoggedCapped 'python' @('-X', 'utf8', '-I', '-B', $hand, 'units') $log $UnitsCap -Quiet
  $out = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue)
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  $said = @($out | Where-Object { $_ -match '^units\|[a-z0-9,-]+\s*$' }) | Select-Object -Last 1
  $value = "$said".Trim() -replace '^units\|', ''
  if ($value -and $value -ne 'unknown') { return $value }
  $why = @($out | Where-Object { $_ -like 'why|*' }) | Select-Object -Last 1
  $script:UnitWhy = if ($why) { "$why".Substring(4).Trim() }
                    elseif ($rc -eq -2) { "소속을 묻다 $UnitsCap 초를 넘김" }
                    elseif ($rc -eq -1) { 'python 을 실행하지 못함' }
                    else { "소속을 묻는 도구가 답을 내지 못함 (종료 코드 $rc)" }
  return $UnitKeep
}

# 소속을 물어 못 가렸는데 부서 스킬(갈 곳 표의 `unit` 줄)이 어느 도구 홈에도 없으면 — 새 PC 의 첫 설치가 그 자리다 — 끝 줄 위에 까닭과 다음
#   걸음을 낸다. 그 부서 사람이 말없이 스킬 없이 끝나지 않게. 이미 깔린 홈이 있으면 그대로 두었으니(`$UnitKeep`) 말하지 않는다.
#   밤 자동 실행은 아무도 안 보니 안 낸다. 표에 남은 옛 이름은
#   깔려 있나만 보고 줄에는 안 댄다. 받는 것 `$UnitWhy` · `$UnitValue` · `$FreeSkillTable` · `$FreeSkills` · `$NightRun` · `$Uninstalling`.
# 다음 걸음은 스킬 ep-login 이다 — 사람이 그 창에서 로그인하면 사내 세션이 서고, 다시 돈 설치의 첫 길(있는 세션)이 소속을 묻는다. 설치기가
#   로그인을 띄우지는 않는다(결정 0377 — 설치는 로그인을 새로 시키지 않는다).
# 남기는 이름 — 없음
function Show-UnitUnknownHint {
  if (-not $UnitWhy -or $UnitValue -ne $UnitKeep -or $NightRun -or $Uninstalling) { return }
  $homes = @($FreeSkillTable.Homes.Values)
  $names = @($homes | ForEach-Object { $_.Unit } | ForEach-Object { $_.Name } | Select-Object -Unique)
  if (-not $names) { return }
  $placed = @(foreach ($h in $homes) { $names | Where-Object { Test-Path -LiteralPath (Join-Path $h.Skills $_) -PathType Container } })
  if ($placed) { return }
  Write-Host "  ! 부서 스킬 ($(@($names | Where-Object { $FreeSkills.Contains($_) }) -join ' · ')) — 소속 부서를 확인하지 못해 설치하지 않음" -ForegroundColor Yellow
  Write-Host '    해당 부서 소속이면: 에이전트에게 「EP 로그인 해 줘」라고 해 사내 로그인을 마친 뒤, 이 설치를 다시 실행하세요' -ForegroundColor Yellow
  Write-Host "    까닭 — $UnitWhy" -ForegroundColor DarkGray
}

# 손의 줄 하나를 이 설치기의 꼴로 찍는다 — `WARN=` 은 노랑, `ERROR=` 은 빨강, 꼴 밖의 줄(파이썬이 못 뜬 까닭 같은)은 그대로.
#   `CHANGE=`(파일 하나를 바꾼 줄)은 화면에 안 올린다 — 부르는 자리가 바꾼 수를 결과 줄 하나에 담고, 원문은 세부 기록이 든다.
#   `backup` 줄만은 올린다 — 사람이 고친 파일을 백업하고 덮은 자리라, 사람이 제 고침이 어디로 갔는지 알아야 한다.
#   초록 · 빨강 판정은 부르는 자리가 종료 값과 `Errors` 로 내린다.
function Show-ToolHomesLine([string]$Line) {
  $ln = "$Line".TrimEnd()
  if (-not $ln -or $ln -like 'CHANGED=*') { return }
  if ($ln -like 'CHANGE=*') {
    $f = @($ln.Substring('CHANGE='.Length).Split("`t"))
    if ($f[0] -ceq 'backup' -and $f.Count -gt 1) { Write-Host "     ! 백업한 뒤 새 버전으로 바꿈 — $($f[1])" -ForegroundColor Yellow }
    return
  }
  if ($ln -like 'WARN=*') {
    Write-Host "     ! $($ln.Substring('WARN='.Length))" -ForegroundColor Yellow
  } elseif ($ln -like 'ERROR=*') {
    Write-Host "     ! $($ln.Substring('ERROR='.Length))" -ForegroundColor Red
  } else {
    Write-Host "     $ln"
  }
}

# 끝 검증 한 칸 — 손의 `check` 를 한 번 부르고 `$checks` 의 꼴로 돌려준다. 0 홈이 표대로다 · 1 다르다(바꿀 자리와 막힌
#   까닭을 댄다) · 그 밖은 못 쟀다(짐에 손이 없다 · 층이나 표가 없다 · 손이 못 떴다) — 못 잰 것도 [X] 다. 울타리를 넘긴 것만 [?] 다
#   (그 칸이 든 물음이 멎었을 뿐 홈은 모른다 —).
function Get-ToolHomesCheck([string]$Hand) {
  $name = '규범 · 룰 · 에이전트 · 스킬'
  if (-not (Test-Path -LiteralPath $Hand -PathType Leaf)) { return @{ Name = "$name (확인하지 못함 — 설치 패키지에 설치 도구가 없음: $Hand)"; Ok = $false } }
  # 울타리 안에서 묻는다(`$ToolHomesCheckCap`) — 멎은 python 하나가 검증을 영구히 세운다( 과 같은 꼴). 넘기면 「못 쟀다」 칸이다
  $Result = Invoke-ToolHomes $Hand @('check') $ToolHomesCheckCap
  if ($Result.Rc -eq -2) {
    Add-ProbeOverflow 'python tool-homes.py check' $ToolHomesCheckCap
    return @{ Name = $name; State = 'unmeasured'; Probe = 'python tool-homes.py check'; Why = (Format-ProbeWhy -2 $ToolHomesCheckCap) }
  }
  if ($Result.Rc -eq 0) { return @{ Name = "$name (홈이 tool-homes.conf 와 일치)"; Ok = $true } }
  if ($Result.Rc -eq 1) {
    $places = @($Result.Changes | ForEach-Object { @($_.Split("`t"))[1] } | Where-Object { $_ } | Select-Object -Unique)
    $shown = @($places) + @($Result.Errors)
    return @{ Name = "$name (홈이 tool-homes.conf 와 다름 — $($shown -join ' · '))"; Ok = $false }
  }
  $other = @($Result.Lines | Where-Object { $_ -notmatch '^(CHANGE|CHANGED|WARN|ERROR)=' })
  $why = if ($Result.Errors.Count) { $Result.Errors[-1] }
         elseif ($Result.Rc -eq -1) { 'python 을 실행하지 못함' }
         elseif ($other.Count) { $other[0].Trim() }
         else { "종료 코드 $($Result.Rc)" }
  return @{ Name = "$name (확인하지 못함 — $why)"; Ok = $false }
}

#endregion 도구 홈의 규범 · 룰 · 스킬
