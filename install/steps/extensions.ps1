# 걸음 「VS Code 확장」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# 고른 제품의 확장만 든다 — 목록이 진본이고 고르는 축은 `$Products` 다. 행의 `When='offsite'` 는 사외에서만이다(제품 표와 같은 자).
$ExtPicks = @($Extensions | Where-Object { $PickKeys -contains $_.Key -and (Test-ProductHere $_ (-not $inside)) })
# 할 일은 확장마다 `Get-InstallAction` 이 가른다 — 깔렸나는 `code --list-extensions` 가 잰다. **깔린 확장은 올리지 않는다**(`present`) —
#   올리기는 VS Code 의 자동 갱신이 든다 — `code --update-extensions` 는 우리 것만 고를 수 없고, 1GB 넘는 확장을 앞에서 받으면 걸음이
#   몇 분씩 선다. 설치기는 빠진 확장만 깐다.
# ⚠ **`code` 를 못 쟀으면 확장도 못 잰 것이다** — 「안 선다」로 읽어 빨갛게 끝내지 않고 확장마다 안 한 걸음으로 남긴다.
$extCodeRuns = if ($NoVsCode) { '' } else { Measure-Runs 'code' '--version' }
if ($NoVsCode) {
  Write-Host '  건너뜀 — VS Code 선택 해제 (확장은 VS Code 가 있어야 설치됨)'
} elseif ($extCodeRuns -ne 'no') {
  # `code --version` 을 못 쟀으면 `Measure-Runs` 가 남긴 그 까닭(넘김 · 못 띄움 · 종료 값)이 확장마다의 까닭이다 — `Why` 를 비워
  #   `Add-UnmeasuredStep` 이 `Get-ProbeWhy` 로 찍게 한다.
  $extRead   = if ($extCodeRuns -eq 'yes') { Get-ExtVersions } else { @{ Vers = $null; Why = '' } }
  $extBefore = $extRead.Vers
  $extProbe  = if ($extCodeRuns -eq 'yes') { 'code --list-extensions --show-versions' } else { 'code --version' }
  $extActs   = @{}
  foreach ($x in $ExtPicks) {
    $xHas = if ($null -eq $extBefore) { 'unmeasured' } elseif ($extBefore.ContainsKey($x.Id)) { 'yes' } else { 'no' }
    $xVer = if ($xHas -eq 'yes') { $extBefore[$x.Id] } else { '' }
    $extActs[$x.Id] = Get-InstallAction $xHas $xVer '' $null $false $true
  }
  if (-not $ExtPicks) { Write-Host '  선택한 제품이 없어 확장을 설치하지 않음' }
  Install-Extension $ExtPicks $extActs $extBefore $extProbe $extRead.Why
} else {
  Write-Host '  ! code 가 이 창의 PATH 에 없어 건너뜀 — VS Code 설치를 먼저 확인하세요' -ForegroundColor Red
  $Fails.Add('VS Code 확장 (code 를 찾을 수 없음)')
}
# ── 고른 확장의 주소를 VS Code 가 묻지 않고 연다 — 바깥(일일 보고 창)이 `vscode://anthropic.claude-code/…` 로 연 대화가 확인 창에 안 막히게 ──
# 확장 표의 `OpenUri` 행 가운데 고른 것만 든다. VS Code 를 뺐거나 `code` 가 안 서면 안 쓴다 — 그 판은 위가 이미 말했다. 확장이 아직 안 깔렸어도
#   쓴다 — 값은 이름이라 확장이 서는 순간부터 먹는다. 덧붙이기만 한다 — 제품을 꺼도 확장을 안 걷듯 이 이름도 안 걷는다.
# 못 고친 판은 실패로 안 센다 — VS Code 가 처음 한 번 묻고, 거기서 「다시 묻지 않음」을 켜면 같은 데 닿는다. 그 까닭과 길은 끝 검증이 댄다.
$uriConsentIds = @($ExtPicks | Where-Object { $_.OpenUri } | ForEach-Object { $_.Id })
if ($uriConsentIds.Count -and -not $NoVsCode -and $extCodeRuns -ne 'no') {
  $uc = Add-VsCodeUriConsent (Get-VsCodeUserSettings) $uriConsentIds
  if ($uc.Did -eq 'kept') { Write-Host "  VS Code 주소 열기 — 이미 묻지 않게 설정됨 ($($uriConsentIds -join ', '))" }
  elseif ($uc.Did -eq 'made' -or $uc.Did -eq 'added') {
    Write-Host "  VS Code 주소 열기 — 묻지 않게 설정함 ($($uriConsentIds -join ', ') · $($uc.Path))" -ForegroundColor Green
  } else { Write-Host "  ! VS Code 주소 열기 — 설정 파일을 고치지 않음: $($uc.Why) ($($uc.Path))" -ForegroundColor Yellow }
}
# ── 고른 확장이 VS Code 사용자 설정에서 읽는 값 — 확장 표의 `Settings` 칸. 위와 같은 조건 · 같은 자(덧붙이기만 · 사람이 둔 키는 안 고친다)다 ──
# 못 고친 판은 실패로 안 센다 — 확장은 서고 그 값만 기본값이다. 까닭과 길은 끝 검증이 댄다.
if (-not $NoVsCode -and $extCodeRuns -ne 'no') {
  foreach ($x in @($ExtPicks | Where-Object { $_.Settings })) {
    $vs = Add-VsCodeSettings (Get-VsCodeUserSettings) $x.Settings
    if ($vs.Did -eq 'kept') { Write-Host "  $($x.Label) 설정 — 이미 있음" }
    elseif ($vs.Did -eq 'made' -or $vs.Did -eq 'added') {
      Write-Host "  $($x.Label) 설정 — 더함 ($($vs.Added -join ', ') · $($vs.Path))" -ForegroundColor Green
    } else { Write-Host "  ! $($x.Label) 설정 — 설정 파일을 고치지 않음: $($vs.Why) ($($vs.Path))" -ForegroundColor Yellow }
  }
}
