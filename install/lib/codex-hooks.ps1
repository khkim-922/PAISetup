#region 도구별 · Codex · agy · Copilot 훅 — 씨앗의 파이썬 어댑터를 부르는 손가락 · 고르지 않은 도구에서 우리 훅을 걷는다

# 씨앗의 파이썬 어댑터(Codex 병합기 · 훅 신뢰 · agy · Copilot 훅 어댑터)를 한 번 부르고 그 말을 읽는다. 어댑터는 `KEY=값` 줄
#   (`CHANGED=1` · `BACKUP=` · `SKIP=` · `ERROR=` · `SET=` · `UNSET=` · `KEPT=` · `TRUSTED_NOW=` · `UNMEASURED=`)로 말하고, 그 약속은 씨앗 쪽
#   어댑터의 머리말이 든다 — 줄을 어떻게 읽나는 부르는 쪽이 정한다.
# 받는 것 — 어댑터 파일 · 그 인자 · 진 판에 찍을 빨간 줄(`$FailSay` — `@RC@` 자리에 종료 값이, `@ERR@` 자리에 ` (ERROR= 의 값)` 이
#   들어간다 · 비면 안 찍는다).
# 내는 것 — @{ Rc = 종료 값; Said = 다듬은 빈 줄 없는 줄들; Failed = 종료 값이 0 이 아니거나 `ERROR=` 줄이 섰나 }. 진 판에 `$FailSay` 를
#   주었으면 그 줄 뒤에 기록의 마지막 줄을 보인다(`Show-Log`). 실패를 `$Fails` 에 세는 것은 부르는 쪽이다 — 칸마다 이름이 다르다.
# 기록 파일은 여기서 짓고 지운다.
function Invoke-SeedAdapter([string]$Adapter, [string[]]$AdapterArgs, [string]$FailSay) {
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-Logged 'python' (@('-X', 'utf8', $Adapter) + $AdapterArgs) $log
    $said = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
    $err = @($said | Where-Object { $_ -like 'ERROR=*' }) | Select-Object -First 1
    $failed = ($rc -ne 0 -or [bool]$err)
    if ($failed -and $FailSay) {
      Write-Host $FailSay.Replace('@RC@', "$rc").Replace('@ERR@', $(if ($err) { " ($($err.Substring('ERROR='.Length)))" } else { '' })) -ForegroundColor Red
      Show-Log $log
    }
    @{ Rc = $rc; Said = $said; Failed = $failed }
  } finally { Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue }
}

# 어댑터가 고치기 전 파일을 떠 둔 자리(`BACKUP=`)를 한 줄로 알린다 — 그 줄이 없으면 아무것도 안 낸다.
function Write-AdapterBackup([string[]]$Said) {
  $bak = @($Said | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
  if ($bak) { Write-Host "     변경 전 파일은 $($bak.Substring('BACKUP='.Length)) 에 백업함" }
}

# 씨앗의 Copilot 어댑터가 거는 이벤트 이름들 — 그 배선 표(`EVENTS`)에서 읽는다. 손으로 적으면 어댑터가 이벤트를 걷거나 더한 날 끝
#   검증만 낡는다. 못 읽으면 아무것도 안 낸다.
function Get-CopilotHookEvents([string]$Adapter) {
  try {
    $table = [regex]::Match([IO.File]::ReadAllText($Adapter), '(?ms)^EVENTS\s*=\s*\{(.*?)\}')
    [regex]::Matches($table.Groups[1].Value, "'([A-Za-z]+)'\s*:") | ForEach-Object { $_.Groups[1].Value }
  } catch { }
}

# Copilot 설정(`$Config`)의 훅 등록에서 어긋난 것을 한 줄씩 낸다 — 다 섰으면 아무것도 안 낸다. 이벤트마다 우리 항목(인자에
#   `copilot-hooks.py` 가 선 것)이 꼭 하나고, 그 등록이 부르는 해석기와 어댑터가 디스크에 있나. 등록은 `cmd.exe` 가 둘 다 있을 때만 띄우고
#   진 끝도 0 으로 바꿔(어댑터 머리말 「재다 져도 막지 않는다」) 빠진 것은 훅이 말없이 안 돈 채로 남는다 — 그래서 돌려 보지 않고 경로를 잰다.
function Get-CopilotHookGaps([string]$Config, [string[]]$Events) {
  try { $now = Get-Content -LiteralPath $Config -Raw -Encoding UTF8 | ConvertFrom-Json } catch { return 'settings.json 을 읽지 못함' }
  if (-not $Events) { return '씨앗 어댑터의 이벤트 표(EVENTS)를 못 읽음' }
  if (-not $now) { return 'settings.json 이 비었음' }
  foreach ($ev in $Events) {
    $ours = @(if ($now.PSObject.Properties['hooks'] -and $now.hooks.PSObject.Properties[$ev]) {
      @($now.hooks.$ev) | Where-Object { @(@($_.args) | Where-Object { ([string]$_ -split '[\\/]')[-1] -ieq 'copilot-hooks.py' }).Count } })
    if ($ours.Count -ne 1) { "$ev 의 우리 항목 $($ours.Count)개"; continue }
    $words = @(@($ours[0].args) | ForEach-Object { [string]$_ })
    $x = [array]::IndexOf($words, '-X')
    $py = if ($x -gt 0) { $words[$x - 1] } else { '' }
    $script = @($words | Where-Object { ($_ -split '[\\/]')[-1] -ieq 'copilot-hooks.py' }) | Select-Object -Last 1
    if (-not $py -or -not (Test-Path -LiteralPath $py -PathType Leaf)) { "$ev 의 해석기가 없음($py)" }
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) { "$ev 의 어댑터가 없음($script)" }
  }
}

# 걷는 손은 씨앗의 Codex 병합기 · agy 어댑터의 걷기 판이다 — 무엇이 우리 것이고 남의 훅과 그 자리를 어떻게 지키나는 그 파일의
#   머리말이 든다. 여기는 부를지 가르고 뱉은 줄을 화면에 옮긴다. `$Parts` 는 있어야 부르는 씨앗 파일이고 맨 앞이 걷는 손이다.
#   · 설정 파일(`$Config`)이 없으면 안 부른다 — 걷을 것이 없고, 그 도구를 안 쓰는 PC 에 그 도구의 파일을 짓지 않는다
#   · 파이썬은 걷는 손이 드는 판으로 묻는다(`$Probe` — `python` 에 줄 인자 · 0 으로 끝나야 선다). 안 서면 노랑 한 줄로 건너뛴다 —
#     고르지 않은 도구라 이 칸 때문에 파이썬을 깔지 않고, 남은 우리 훅은 그 도구를 다시 고르면 그대로 쓰인다
#   · 못 걷으면 빨강 · `$Fails` 로 세고 설치는 잇는다 — 걷는 손은 못 걷으면 파일을 안 고친다(`ERROR=` · 종료 1)
function Remove-UnpickedHooks([string]$Label, [string]$Config, [string[]]$Parts, [string[]]$HandArgs, [string[]]$Probe,
                              [string]$ProbeWhat) {
  if (-not (Test-Path -LiteralPath $Config -PathType Leaf)) { return }
  $gone = @($Parts | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
  if ($gone.Count) {
    Write-Host "  ! $Label — 선택하지 않았지만 씨앗에 제거 스크립트가 없어 제거하지 못함 ($($gone -join ' · '))" -ForegroundColor Red
    $script:Fails.Add("$Label 제거 (씨앗 없음)")
    return
  }
  # 파이썬을 묻는 한 번에도 울타리를 두른다 — 멎으면 그 판을 못 잰 것이라 걷지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다.
  #   걷는 손(아래 `Invoke-Logged`)에는 안 두른다 — 쓰다 거두면 반쯤 고친 설정이 남는다
  $pl = [IO.Path]::GetTempFileName()
  try { $prc = Invoke-LoggedCapped 'python' $Probe $pl $ProbeCap -Quiet } finally { Remove-Item -LiteralPath $pl, "$pl.err" -ErrorAction SilentlyContinue }
  if ($prc -eq -2) {
    Add-ProbeOverflow "python $($Probe -join ' ')" $ProbeCap
    Add-UnmeasuredStep "$Label 제거" "python $($Probe -join ' ')" '제거도 건너뛰기도 하지 않음'
    return
  }
  if ($prc -ne 0) {
    Write-Host "  ! $Label — 선택하지 않았지만 $ProbeWhat 실행되지 않아 제거하지 못함 · 설치기 훅이 $Config 에 남아 있을 수 있음" -ForegroundColor Yellow
    return
  }
  $run = Invoke-SeedAdapter $Parts[0] $HandArgs "  ! $Label — 선택하지 않아 설치기 훅을 제거하려 했지만 실패 (종료 코드 @RC@) · $Config 는 그대로입니다. 마지막 출력:"
  if ($run.Failed) {
    $script:Fails.Add("$Label 제거 (실패)")
  } else {
    if ($run.Said -contains 'CHANGED=1') {
      Write-Host "  $Label — 선택하지 않아 설치기 훅을 제거함" -ForegroundColor Green
      Write-AdapterBackup $run.Said
    } else {
      Write-Host "  $Label — 선택 안 함 · 제거할 설치기 훅 없음"
    }
    $skipped = @($run.Said | Where-Object { $_ -like 'SKIP=*' })
    if ($skipped.Count) {
      Write-Host "  ! $Label — 알아볼 수 없는 형식의 이벤트는 변경하지 않음: $($skipped -join ' ') · 그 안의 설치기 훅은 남아 있을 수 있음" -ForegroundColor Yellow
    }
  }
}

#endregion 도구별 · Codex · agy 훅
