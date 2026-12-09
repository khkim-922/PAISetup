#region 도구별 · 묻지 않고 돌기 — 고른 도구의 제 승인 설정을 사람 값을 안 덮고 심고, 끝 검증이 되읽는다

# 표 한 줄(`$ToolAutoRun` — 「도구별 홈」 걸음)이 받는 꼴 — Label · Want · Path(설정 파일) · Under(그 안의 표 이름 · 맨 위면 빈 글) ·
#   Set(심을 키와 값 · 순서대로) · Guard(있으면 사람이 정한 것으로 보는 키 · 없으면 Set 의 키) · Toml(참이면 TOML 맨 위 키) ·
#   Need(심기 전에 그 자리에 그 값으로 서 있어야 하는 키 · JSON 줄만 — 표의 앞 줄이 심은 뒤에 재므로 같은 파일의 앞 줄을 먼저 둔다) ·
#   Was(기존 설치본이 그 줄에 심던 키와 값 · JSON 줄만 — 서 있는 Guard 키가 꼭 이 키들이고 값도 같으면 우리 것이라 새 값으로 간다).
# 심는 규칙은 하나다 — **Guard 의 키가 하나라도 서 있으면 그 줄을 통째로 둔다.** 한 줄의 키들은 그 도구의 스위치 하나라, 사람이
#   하나만 정해 둔 자리에 나머지를 채우면 그 사람이 고른 적 없는 조합이 선다. 예외는 Was 하나다 — 우리가
#   심던 값을 바꾼 판에서, 기존 설정에 저장된 값을 사람 값으로 읽으면 새 값이 그 PC 에 끝내 안 닿는다.
# 내는 것 — @{ Did = set · kept · skipped(Need 가 안 섰다) · broken · nopython · unmeasured(파이썬 물음이 울타리를 넘겼다 — 안 건드렸다) ·
#   raced(쓰는 사이 다른 프로그램이 그 파일을 고쳤다 — 그 글을 둔다 · `Write-FileSafely`) · linked(그 파일이 링크다 — 안 썼다);
#   Have = 서 있던 Guard 키와 값(「키 = 값」 글 · set 이면 Was 로 갈아 낀 저장된 값) · Why = skipped · broken · unmeasured 의 까닭 ·
#   Probe = unmeasured 의 물음 }.
#   화면 · 실패 줄은 부르는 쪽이 든다. 파일을 못 읽으면 안 건드린다 — 사람이 손댄 것이 거기 들어 있을 수 있다.
# ⚠ 표인가는 `[System.Management.Automation.PSCustomObject]` 로 가른다 — `[pscustomobject]` 는 `[psobject]` 라 파이프에서 온 글 · 목록도
#   그 꼴로 읽혀, 맨 위가 목록인 파일을 표로 보고 덮는다.
function Set-ToolAutoRun($Row) {
  $guard = if ($Row.Guard) { @($Row.Guard) } else { @($Row.Set.Keys) }
  if ($Row.Toml) {
    # 「python 이 서나」는 세 값으로 묻는다 — 못 잰 것(넘김 · 선 이름이 짐)을 「없다」로 읽지 않는다(`Test-Runs` 곁말)
    $tpy = Measure-Runs 'python' '--version'
    if ($tpy -eq 'unmeasured') { return @{ Did = 'unmeasured'; Probe = 'python --version'; Why = (Get-ProbeWhy 'python --version') } }
    if ($tpy -ne 'yes') { return @{ Did = 'nopython'; Why = 'python 이 실행되지 않음' } }
    # `--version` 이 선 뒤 다시 부르는 자리라 울타리를 두른다 — 넘기면 못 잰 것이라 심지도 건너뛰지도 않는다
    $tl = [IO.Path]::GetTempFileName()
    # `-I` — 작업 폴더의 `tomllib.py` 를 안 집는다(3.11 이 전제라 받는다)
    try { $trc = Invoke-LoggedCapped 'python' @('-I', '-c', 'import tomllib') $tl $ProbeCap -Quiet } finally { Remove-Item -LiteralPath $tl, "$tl.err" -ErrorAction SilentlyContinue }
    if ($trc -eq -2) {
      Add-ProbeOverflow 'python -c import tomllib' $ProbeCap
      return @{ Did = 'unmeasured'; Probe = 'python -c import tomllib'; Why = (Format-ProbeWhy -2 $ProbeCap) }
    }
    if ($trc -ne 0) { return @{ Did = 'nopython'; Why = 'Python 3.11 이상(tomllib)이 실행되지 않음' } }
    $tomlTimed = $script:ProbeTimedOut.Count
    $old = ''
    $oldBytes = $null
    if (Test-Path -LiteralPath $Row.Path -PathType Leaf) {
      $oldBytes = [IO.File]::ReadAllBytes($Row.Path)
      $old = Read-TextOf $oldBytes
      $now = Read-TomlTopKeys $Row.Path $guard
      if ($null -eq $now -and $script:ProbeTimedOut.Count -gt $tomlTimed) { return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
      if ($null -eq $now) { return @{ Did = 'broken'; Why = 'TOML 로 읽지 못함' } }
      $have = @($guard | Where-Object { $now.PSObject.Properties[$_] } | ForEach-Object { "$_ = $($now.$_ | ConvertTo-Json -Compress)" })
      if ($have.Count) { return @{ Did = 'kept'; Have = $have } }
    }
    # TOML 의 맨 위 키는 첫 표 머리 앞에 서야 한다 — 파일 머리에 얹으면 늘 그 자리다. 값은 따옴표 · 역슬래시가 없는 글자뿐이다.
    $nl = if ($old.Contains("`r`n")) { "`r`n" } else { "`n" }
    $head = (@($Row.Set.Keys | ForEach-Object { "$_ = `"$($Row.Set[$_])`"" }) -join $nl) + $nl
    $probe = [IO.Path]::GetTempFileName()
    try {
      [IO.File]::WriteAllText($probe, $head + $old, (New-Object Text.UTF8Encoding($false)))
      # 얹은 결과를 다시 읽어 뜻을 잰 뒤에만 쓴다 — 같은 키가 둘이 되면 Codex 가 설정째 못 읽고 뜬다.
      $after = Read-TomlTopKeys $probe @($Row.Set.Keys)
      if ($null -eq $after -and $script:ProbeTimedOut.Count -gt $tomlTimed) { return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
      $miss = @($Row.Set.Keys | Where-Object { -not ($after -and $after.PSObject.Properties[$_] -and $after.$_ -ceq $Row.Set[$_]) })
      if ($miss.Count) { return @{ Did = 'broken'; Why = "추가한 결과를 다시 읽으니 의도와 다름 ($($miss -join ' · '))" } }
      $w = Write-FileSafely $Row.Path ((New-Object Text.UTF8Encoding($false)).GetBytes($head + $old)) $oldBytes
    } finally { Remove-Item -LiteralPath $probe -ErrorAction SilentlyContinue }
    if ($w.Did -ceq 'linked') { return @{ Did = 'linked'; Why = $w.Why } }
    if ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun') { return @{ Did = 'raced'; Why = $w.Why } }
    if ($w.Did -cne 'written' -and $w.Did -cne 'unlinked') { return @{ Did = 'broken'; Why = $w.Why } }
    return @{ Did = 'set' }
  }
  $obj = $null
  $oldBytes = $null
  if (Test-Path -LiteralPath $Row.Path -PathType Leaf) {
    $oldBytes = [IO.File]::ReadAllBytes($Row.Path)
    $text = Read-TextOf $oldBytes
    if ($text.Trim()) {
      try { $obj = $text | ConvertFrom-Json } catch { return @{ Did = 'broken'; Why = 'JSON 으로 읽지 못함' } }
      if ($obj -isnot [System.Management.Automation.PSCustomObject]) { return @{ Did = 'broken'; Why = '최상위가 객체가 아님' } }
    }
  }
  if ($null -eq $obj) { $obj = [pscustomobject]@{} }
  $at = $obj
  if ($Row.Under) {
    $u = $obj.PSObject.Properties[$Row.Under]
    if ($u -and $u.Value -isnot [System.Management.Automation.PSCustomObject]) { return @{ Did = 'broken'; Why = "$($Row.Under) 가 객체가 아님" } }
    if (-not $u) { $obj | Add-Member -NotePropertyName $Row.Under -NotePropertyValue ([pscustomobject]@{}) }
    $at = $obj.($Row.Under)
  }
  $have = @($guard | Where-Object { $at.PSObject.Properties[$_] } | ForEach-Object { "$_ = $($at.$_ | ConvertTo-Json -Compress)" })
  $was = @(if ($Row.Was) { $guard | Where-Object { $Row.Was.Contains($_) } | ForEach-Object { "$_ = $($Row.Was[$_] | ConvertTo-Json -Compress)" } })
  $ours = $was.Count -and (($have -join "`n") -ceq ($was -join "`n"))
  if ($have.Count -and -not $ours) { return @{ Did = 'kept'; Have = $have } }
  if ($Row.Need) {
    $unmet = @($Row.Need.Keys | Where-Object { -not ($at.PSObject.Properties[$_] -and $at.$_ -ceq $Row.Need[$_]) })
    if ($unmet.Count) { return @{ Did = 'skipped'; Why = (@($unmet | ForEach-Object { "$_ 가 $($Row.Need[$_] | ConvertTo-Json -Compress) 가 아님" }) -join ' · ') } }
  }
  if ($ours) { foreach ($k in $Row.Was.Keys) { $at.PSObject.Properties.Remove($k) } }
  foreach ($k in $Row.Set.Keys) { $at | Add-Member -NotePropertyName $k -NotePropertyValue $Row.Set[$k] }
  # ⚠ `-Depth` 를 준다 — 5.1 의 기본 깊이는 2 라 사람이 둔 깊은 표가 글자로 뭉개진다.
  $w = Write-FileSafely $Row.Path ((New-Object Text.UTF8Encoding($false)).GetBytes(($obj | ConvertTo-Json -Depth 32))) $oldBytes
  if ($w.Did -ceq 'linked') { return @{ Did = 'linked'; Why = $w.Why } }
  if ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun') { return @{ Did = 'raced'; Why = $w.Why } }
  if ($w.Did -cne 'written' -and $w.Did -cne 'unlinked') { return @{ Did = 'broken'; Why = $w.Why } }
  if ($ours) { return @{ Did = 'set'; Have = $have } }
  return @{ Did = 'set' }
}

# TOML 파일의 맨 위 키 가운데 `$Keys` 에 든 것을 표로 낸다(못 읽으면 $null). 판정은 파이썬 `tomllib` 이 든다 — 첫 표 머리가 어디인가 ·
#   여러 줄 배열과 글 안의 `[` 는 글자로는 못 가른다.
# ⚠ **파이썬에 줄 코드에 큰따옴표를 안 쓴다** — 5.1 은 네이티브 인자 안의 큰따옴표를 깨뜨려 넘긴다.
#   `$ProbeCap` 울타리를 두른다 — 넘기면 $null 이고 그 넘김이 `$script:ProbeTimedOut` 에 남아, 부르는 자리가 그 수로 「못 읽었다」와
#   「못 쟀다」를 가른다.
$TomlReadProbe = 'python -c tomllib.load'
function Read-TomlTopKeys([string]$Path, [string[]]$Keys) {
  $code = "import sys,json,tomllib;d=tomllib.load(open(sys.argv[1],'rb'));print(json.dumps({k:d[k] for k in sys.argv[2:] if k in d},default=str))"
  $tl = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'python' (@('-I', '-X', 'utf8', '-c', $code, $Path) + $Keys) $tl $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow $TomlReadProbe $ProbeCap; return $null }
    if ($rc -ne 0) { return $null }
    $out = @(Get-Content -LiteralPath $tl -Encoding UTF8 -ErrorAction SilentlyContinue)
  } finally { Remove-Item -LiteralPath $tl, "$tl.err" -ErrorAction SilentlyContinue }
  try { return (($out -join "`n") | ConvertFrom-Json) } catch { return $null }
}

# 끝 검증 한 줄 — 심은 뒤의 파일을 되읽어, Guard 의 키가 하나라도 서 있으면 [O] 다(사람이 정한 값은 그 사람의 기본값이라 안
#   덮었고 줄에 그 값을 적는다 · 기본 권한 모드 줄과 같은 자). Need 의 키가 다른 값으로 서 있으면 안 심은 것이 맞아 [O] 고, 그 키가
#   없으면 앞 줄이 못 심은 것이라 [X] 다.
function Get-ToolAutoRunCheck($Row) {
  $guard = if ($Row.Guard) { @($Row.Guard) } else { @($Row.Set.Keys) }
  $at = $null
  if (Test-Path -LiteralPath $Row.Path -PathType Leaf) {
    if ($Row.Toml) {
      $tomlTimed = $script:ProbeTimedOut.Count
      $at = Read-TomlTopKeys $Row.Path $guard
      if ($null -eq $at -and $script:ProbeTimedOut.Count -gt $tomlTimed) {
        return @{ Name = "자동 승인 · $($Row.Label) ($($Row.Path))"; State = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) }
      }
    } else {
      try { $at = [IO.File]::ReadAllText($Row.Path) | ConvertFrom-Json } catch { $at = $null }
      if ($at -and $Row.Under) { $at = if ($at.PSObject.Properties[$Row.Under]) { $at.($Row.Under) } else { $null } }
    }
  }
  $have = @()
  if ($at -is [System.Management.Automation.PSCustomObject]) { $have = @($guard | Where-Object { $at.PSObject.Properties[$_] } | ForEach-Object { "$_ = $($at.$_ | ConvertTo-Json -Compress)" }) }
  $waived = @()
  if (-not $have.Count -and $Row.Need -and $at -is [System.Management.Automation.PSCustomObject]) {
    $waived = @($Row.Need.Keys | Where-Object { $at.PSObject.Properties[$_] -and $at.$_ -cne $Row.Need[$_] } | ForEach-Object { "$_ = $($at.$_ | ConvertTo-Json -Compress)" })
  }
  $where = $Row.Path + $(if ($Row.Under) { " 의 $($Row.Under)" } else { '' })
  $shown = if ($have.Count) { $have -join ' · ' } elseif ($waived.Count) { "건너뜀 — $($waived -join ' · ')" } else { '없음' }
  @{ Name = "자동 승인 · $($Row.Label) ($where — $shown)"; Ok = [bool]($have.Count -or $waived.Count) }
}

#endregion 도구별 · 묻지 않고 돌기
