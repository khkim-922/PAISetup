#region 도구별 · Codex · agy 훅 — 고르지 않은 도구에서 우리 훅을 걷는다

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
  # 파이썬을 묻는 한 번에도 울타리를 두른다 — 멎으면 그 판을 못 잰 것이라 걷지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다(결정 0141).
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
  $log = [IO.Path]::GetTempFileName()
  $rc = Invoke-Logged 'python' (@('-X', 'utf8', $Parts[0]) + $HandArgs) $log
  $said = @(Get-Content -LiteralPath $log -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
  if ($rc -ne 0 -or @($said | Where-Object { $_ -like 'ERROR=*' }).Count) {
    Write-Host "  ! $Label — 선택하지 않아 설치기 훅을 제거하려 했지만 실패 (종료 코드 $rc) · $Config 는 그대로입니다. 마지막 출력:" -ForegroundColor Red
    Show-Log $log
    $script:Fails.Add("$Label 제거 (실패)")
  } else {
    if ($said -contains 'CHANGED=1') {
      Write-Host "  $Label — 선택하지 않아 설치기 훅을 제거함" -ForegroundColor Green
      $bak = @($said | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
      if ($bak) { Write-Host "     변경 전 파일은 $($bak.Substring('BACKUP='.Length)) 에 백업함" }
    } else {
      Write-Host "  $Label — 선택 안 함 · 제거할 설치기 훅 없음"
    }
    $skipped = @($said | Where-Object { $_ -like 'SKIP=*' })
    if ($skipped.Count) {
      Write-Host "  ! $Label — 알아볼 수 없는 형식의 이벤트는 변경하지 않음: $($skipped -join ' ') · 그 안의 설치기 훅은 남아 있을 수 있음" -ForegroundColor Yellow
    }
  }
  Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue
}

#endregion 도구별 · Codex · agy 훅
