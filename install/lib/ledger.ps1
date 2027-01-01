#region 장부 — 설치기가 심은 것을 적고, 선언 · 장부 · 지금 값으로 그 자리를 맞추고(심기 · 걷기 · 사람 값은 두고 알리기), 끝 검증이 장부와 실물을 견준다

# 장부의 꼴(`$ClaudePlantLedger`) — UTF-8(BOM 없음) · 첫 줄은 머리(`Read-PlantLedger` 의 Head · 첫 쓰기가 세운다 —
#   `Save-PlantLedger` 의 ⚠), 그 뒤 한 줄에 하나씩 `자리<탭>그 안의 자리<탭>이름<탭>심은 손<탭>값`.
#   · 자리 — user-env(사용자 환경) · settings-env(홈 settings.json 의 env) · settings(홈 settings.json 의 맨 위 키와 permissions) ·
#     tool(도구 설정 파일의 키) · file(홈에 놓은 자산 파일) · module(앞 판이 내 계정에 깐 PowerShell 모듈 — 걷기만 한다)
#   · 그 안의 자리 — 사용자 환경은 `HKCU`, 파일은 그 자리(홈 아래면 `~\…`)에 표가 있으면 `|표이름`, 모듈은 깐 판
#   · 심은 손 — 그 줄을 선언하는 무리: agy-model · ccbg · values(「키와 값」) · env-push · features · model-picker · permissions ·
#     plants-env(「Claude 홈 설정」) · autorun · codex-sandbox(「도구별 홈」) · assets · graph-module(「공용 자산」). `seen` 은 우리가 알린 사람 값이다 — 같은 값을 판마다 다시 알리지 않으려고 적는다
#   · 값 — 그 자리에 심은 글(JSON 칸의 표 · 참거짓은 압축 JSON 글), 놓은 파일은 그 SHA256, 모듈은 깔린 폴더. 탭 · 줄바꿈이 든 값은 안 적는다 — 그 값은 우리 것으로 못 알아본다
# ⚠ **permissions 의 두 줄(`defaultMode` · `allow`)은 호환 형식 `키<탭>값` 으로 쓴다** — 설정 저장소의 세션 훅(`home_settings_seed`)이 그 형식을 읽어
#   홈을 씨앗으로 덮을 때 우리 권한을 넘겨 준다. 머리 없는 파일은 기존 설치본의 기록이다 — 두 칸 줄을 permissions
#   줄로 읽고, 이 판이 장부를 처음 세우는 판(`Migrating`)으로 본다.
# ⚠ **비밀은 안 적는다** — 회사 키와 그 별칭(`$SettingsEnvSkip`)은 값으로 임자를 가른다(`Test-CompanyKey`). 적으면 평문이 하나 더 는다.
# 장부 손(`Sync-Planted`)은 값으로 임자를 가르는 손(회사 키 · 우리 주소 · 오늘 표 · 오늘 값 파일 — 첫 물결)이 그 판에 이미 가른 이름에는
#   기록만 잇는다(`-Owned`) — 그 손이 못 보는 것(표 · 값 파일에서 빠진 이름 · 바뀐 값 · 끈 자리)을 장부가 든다.

# 두 글이 글자까지 같은가 — 순서 견줌(ordinal)이다. 빈 값($null)은 빈 값과만 같다. `-ceq` 는 문화권 견줌이라 앞에 붙은 BOM(U+FEFF) 같은
#   빈 글자를 건너뛴다(`Read-CompanyKeyBlob` 의 ⚠).
function Test-SameText($A, $B) {
  if ($null -eq $A -or $null -eq $B) { return ($null -eq $A -and $null -eq $B) }
  return [string]::Equals([string]$A, [string]$B, [StringComparison]::Ordinal)
}

# 사람이 정한 설정 키가 우리 값과 다른 값으로 서 있나 — 서 있으면 「경로 = 값」을, 아니면 `$null` 을 낸다. 표의 `Yield` 줄이 부른다(심는 칸과
#   끝 검증이 같은 판정을 쓴다). 경로는 점으로 잇고, `*` 마디는 그 자리의 모든 칸을 훑는다(`modelSettings.*.autoCompactWindow` — 모델마다
#   저장된 창).
function Find-SettingYield($Cfg, [string[]]$Paths, $Value) {
  foreach ($path in $Paths) {
    $at = @(@{ Obj = $Cfg; Name = '' })
    foreach ($seg in $path.Split('.')) {
      $next = @()
      foreach ($a in $at) {
        if ($a.Obj -isnot [System.Management.Automation.PSCustomObject]) { continue }
        $props = if ($seg -ceq '*') { @($a.Obj.PSObject.Properties) } else { @($a.Obj.PSObject.Properties[$seg]) | Where-Object { $_ } }
        foreach ($p in $props) { $next += @{ Obj = $p.Value; Name = $(if ($a.Name) { "$($a.Name).$($p.Name)" } else { $p.Name }) } }
      }
      $at = $next
    }
    foreach ($a in $at) {
      if ($null -ne $a.Obj -and -not (Test-SameText ([string]$a.Obj) $Value)) { return "$($a.Name) = $($a.Obj)" }
    }
  }
  return $null
}

# 장부의 「그 안의 자리」 — 파일 자리를 홈(`USERPROFILE`) 아래면 `~\…` 로 적고, 표가 있으면 `|표` 를 붙인다(`|` 는 윈도 경로에 못 선다).
#   `ConvertFrom-LedgerAt` 이 거꾸로 푼다 — @{ Path; Under }.
function ConvertTo-LedgerAt([string]$Path, [string]$Table) {
  if (-not $Path) { return '' }
  $h = [IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\') + '\'
  $p = try { [IO.Path]::GetFullPath($Path) } catch { $Path }
  if ($p.StartsWith($h, [StringComparison]::OrdinalIgnoreCase)) { $p = '~\' + $p.Substring($h.Length) }
  if ($Table) { return "$p|$Table" }
  return $p
}
function ConvertFrom-LedgerAt([string]$At) {
  $under = ''
  $i = $At.IndexOf('|')
  if ($i -ge 0) { $under = $At.Substring($i + 1); $At = $At.Substring(0, $i) }
  if ($At.StartsWith('~\')) { $At = Join-Path $env:USERPROFILE $At.Substring(2) }
  return @{ Path = $At; Under = $under }
}

# 장부를 읽는다 — 받는 것: 자리. 내는 것 — @{ Path; Head; Rows(줄 목록 — @{ Place; At; Name; By; Value }); Bytes(읽은 바이트 · 없으면 $null);
#   Migrating(머리가 없다 — 이 판이 처음 세운다); Why(못 읽은 까닭 · 읽었으면 빈 글) }. 꼴에 안 맞는 줄은 버린다(다음 쓰기에 사라진다).
#   못 읽은 장부(Why)는 쓰지 않는다(`Save-PlantLedger`) — 쓰면 그 줄들이 사라진다. 그 판은 기록 없이 심기만 한다.
function Read-PlantLedger([string]$Path) {
  $L = @{ Path = $Path; Rows = New-Object System.Collections.Generic.List[hashtable]; Bytes = $null; Migrating = $true; Why = ''
          Head = '# PAISetup 장부 2 — 설치기가 심은 것: 자리 · 그 안의 자리 · 이름 · 심은 손 · 값 (탭으로 가른다 · 설치기가 판마다 다시 쓴다 · 손으로 고치지 않는다)' }
  if (-not $Path) { $L.Why = '설치 기록 위치가 정해지지 않음'; return $L }
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $L }
  try { $L.Bytes = [IO.File]::ReadAllBytes($Path) } catch { $L.Why = Say-Why $_; return $L }
  $mark = $L.Head.Substring(0, $L.Head.IndexOf(' —'))
  $homeAt = ConvertTo-LedgerAt (Join-Path $homeDir 'settings.json')
  foreach ($ln in @((Read-TextOf $L.Bytes) -split "`r?`n")) {
    if (-not $ln) { continue }
    if ($ln.StartsWith('#')) { if ($ln.StartsWith($mark)) { $L.Migrating = $false }; continue }
    $f = $ln.Split("`t")
    if ($f.Count -eq 5 -and $f[0] -and $f[2] -and $f[3]) {
      $L.Rows.Add(@{ Place = $f[0]; At = $f[1]; Name = $f[2]; By = $f[3]; Value = $f[4] })
    } elseif ($f.Count -eq 2 -and $f[0] -and $f[1]) {
      $L.Rows.Add(@{ Place = 'settings'; At = $homeAt; Name = "permissions.$($f[0])"; By = 'permissions'; Value = $f[1] })
    }
  }
  return $L
}

# 이 판의 장부를 읽는다 — 처음 세우는 판인가(Migrating)는 판의 첫 읽기(「키와 값」 · `$script:LedgerMigrating` 를 세운다)가 한 번 정하고, 뒤
#   걸음은 머리가 선 장부를 읽어도 그 판정을 잇는다 — 첫 쓰기가 머리를 세우므로(`Save-PlantLedger` 의 ⚠) 판정을 걸음마다 다시 하면 같은 판의
#   뒤 걸음이 기존 설정에 저장된 값을 안 받는다. 첫 읽기가 없는 판(걸음 하나만 떼어 돌린 판)은 그 장부의 머리로 가른다.
function Read-RunLedger([string]$Path) {
  $L = Read-PlantLedger $Path
  if ($null -ne $script:LedgerMigrating) { $L.Migrating = [bool]$script:LedgerMigrating }
  return $L
}

# 장부를 쓴다 — 받는 것: 장부. 머리를 세우고 줄을 한 차례로 늘어 쓴다(같으면 안 쓴다). 내는 것 — 썼거나 같으면 $true.
#   못 쓰면 노란 줄과 $false 다 — 이 판에 심은 것을 다음 판이 사람 값으로 읽어 안 걷을 수 있다(우리 것을 남의 것으로 세는 쪽으로만 진다).
# ⚠ **머리는 첫 쓰기가 세운다** — 머리가 곧 「처음 세우는 판이 지났다」는 표지다. 판이 중간에 져도 그 앞 걸음이 쓴 줄은 우리가 심은 것이라,
#   다음 판이 다시 처음 세우는 판이 되면 그 사이 사람이 고친 값을 기존 설치본의 값으로 받아 덮는다( 끝 조건 「앞 판이 중간에 진 뒤」).
#   같은 판의 뒤 걸음은 머리가 선 장부를 읽어도 그 판의 판정을 잇는다(`Read-RunLedger`).
function Save-PlantLedger($Ledger) {
  if ($Ledger.Why) { return $false }
  $homeAt = ConvertTo-LedgerAt (Join-Path $homeDir 'settings.json')
  $lines = foreach ($r in @($Ledger.Rows | Sort-Object -CaseSensitive -Property @{ Expression = { "$($_.Place)`t$($_.At)`t$($_.Name)`t$($_.By)`t$($_.Value)" } })) {
    if ($r.Place -ceq 'settings' -and $r.At -ceq $homeAt -and $r.By -ceq 'permissions' -and $r.Name -cmatch '^permissions\.(defaultMode|allow)$') {
      "$($Matches[1])`t$($r.Value)"
    } else {
      "$($r.Place)`t$($r.At)`t$($r.Name)`t$($r.By)`t$($r.Value)"
    }
  }
  $bytes = (New-Object Text.UTF8Encoding($false)).GetBytes(((@($Ledger.Head) + @($lines)) -join "`n") + "`n")
  $w = Write-FileSafely $Ledger.Path $bytes $Ledger.Bytes
  if ($w.Did -ceq 'written' -or $w.Did -ceq 'unlinked' -or $w.Did -ceq 'same') { $Ledger.Bytes = $bytes; return $true }
  if ($w.Did -ceq 'overrun') { try { $Ledger.Bytes = [IO.File]::ReadAllBytes($Ledger.Path) } catch { } }
  Write-Host "  ! 설치 기록을 저장하지 못함 — $($w.Why) · 다음 설치에서 이번 설정을 사용자 값으로 보고 정리하지 않을 수 있음 ($($Ledger.Path))" -ForegroundColor Yellow
  $script:LedgerSaveWhy = $w.Why
  return $false
}

# 장부 줄을 다룬다 — 한 자리 · 그 안의 자리 · 심은 손의 줄을 고르고(`Find-LedgerRows`), 한 이름의 줄을 갈고(`Set-LedgerRow` — 목록 칸이 아닌
#   이름), 줄을 더한다(`Add-LedgerRow` — 같은 줄이 있으면 안 더한다). 탭 · 줄바꿈이 든 값은 안 적고 그렇다고 말한다.
#   `Get-LedgerSlice` · `Set-LedgerSlice` 는 한 자리의 줄을 떠 두고 되돌린다 — 그 자리를 못 썼으면 장부가 실물보다 앞서지 않게 한다.
function Find-LedgerRows($Ledger, [string]$Place, [string]$At, [string]$By) {
  return @($Ledger.Rows | Where-Object { $_.Place -ceq $Place -and $_.At -ceq $At -and $_.By -ceq $By })
}
function Add-LedgerRow($Ledger, [string]$Place, [string]$At, [string]$Name, [string]$By, [string]$Value) {
  if ($Value -match "[`t`r`n]" -or $Name -match "[`t`r`n]") { Write-Host "  ($Name — 탭이나 줄바꿈이 든 값이라 설치 기록에 남기지 않음 · 다음 설치에서 이 값을 알아보지 못함)" -ForegroundColor DarkGray; return }
  foreach ($r in $Ledger.Rows) {
    if ($r.Place -ceq $Place -and $r.At -ceq $At -and $r.Name -ceq $Name -and $r.By -ceq $By -and (Test-SameText $r.Value $Value)) { return }
  }
  $Ledger.Rows.Add(@{ Place = $Place; At = $At; Name = $Name; By = $By; Value = $Value })
}
function Set-LedgerRow($Ledger, [string]$Place, [string]$At, [string]$Name, [string]$By, [string]$Value) {
  foreach ($r in @($Ledger.Rows | Where-Object { $_.Place -ceq $Place -and $_.At -ceq $At -and $_.Name -ceq $Name -and $_.By -ceq $By })) { [void]$Ledger.Rows.Remove($r) }
  Add-LedgerRow $Ledger $Place $At $Name $By $Value
}
function Get-LedgerSlice($Ledger, [string[]]$Places, [string]$At) {
  return @($Ledger.Rows | Where-Object { $Places -ccontains $_.Place -and (-not $At -or $_.At -ceq $At) } | ForEach-Object { $_.Clone() })
}
function Set-LedgerSlice($Ledger, [string[]]$Places, [string]$At, [object[]]$Rows) {
  foreach ($r in @($Ledger.Rows | Where-Object { $Places -ccontains $_.Place -and (-not $At -or $_.At -ceq $At) })) { [void]$Ledger.Rows.Remove($r) }
  foreach ($r in @($Rows)) { $Ledger.Rows.Add($r) }
}

# 자리마다 표가 준 값 — 받는 것: 자리마다 `[ordered]@{<이름> = <값>}` 인 표들(`$AgyModelVarsBySite` 꼴). 내는 것 — 이름 → 어느 자리든 그 이름에
#   준 값 목록. 맡기기 러너 값이 오늘 표의 값인가를 묻는 자리(걷는 손 · settings.json 의 러너 사본 · 장부 손의 `-Owned`)가 이것 하나로 묻는다.
function Get-SiteValues([object[]]$Tables) {
  $vals = @{}
  foreach ($bySite in @($Tables)) {
    if (-not $bySite) { continue }
    foreach ($s in @($bySite.Keys | Sort-Object)) {
      foreach ($k in @($bySite[$s].Keys)) {
        if (-not $vals.ContainsKey($k)) { $vals[$k] = @() }
        $vals[$k] += [string]$bySite[$s][$k]
      }
    }
  }
  return $vals
}

# 장부 손 — 한 자리 · 한 손(`$By`)의 선언 · 장부 · 지금 값으로 그 자리를 맞춘다.
# 받는 것 —
#   · 장부(`Read-PlantLedger`) · 자리(`$Place` · `$At` — 장부 칸 그대로) · 심은 손 이름 · 선언(`$Want` — 이름 → 값 글 · `-List` 면 이름 → 값 글 목록)
#   · 자리를 읽고 쓰는 손 셋 — `$Get`(이름 → $null 없음 · 글 · `@{ Unread = 까닭 }` 못 읽음 · `-List` 면 `@{ List = 글 목록 }`) · `$Set`(이름 · 값 →
#     참이면 섰다) · `$Remove`(이름 · 값 → 참이면 걷었다)
#   · 맞추는 꼴(`$Mode`) — overwrite 는 선언이 이긴다(지금 값이 달라도 덮는다 · 같은 값은 우리 것으로 적는다), guard 는 사람 값이 이긴다(장부의
#     우리 값 그대로일 때만 바꾸고, 다른 값은 두고 알린다)
#   · `$Plant`(거짓이면 없는 이름을 안 심는다 — 심는 손이 따로 있는 자리) · `$Adopt`(guard 꼴에서 같은 값을 우리 것으로 적을 이름 — 이 판이
#     방금 심었거나, 장부를 처음 세우는 판) · `$Complete`(선언이 이 손의 전부인가 — 거짓이면 아무것도 안 걷는다) · `$Hold`(이번 판에 못 가른
#     이름 — 안 걷는다) · `$Owned`(이름 · 지금 값 → 참이면 값으로 가르는 손이 이 판에 이미 가른 이름 — 장부는 기록만 잇는다) ·
#     `$Names`(주면 이 이름들의 줄만 본다 — 한 손의 줄을 칸마다 나눠 맞출 때)
#   · 화면 — `$Label`(이름 → 글) · `$Where`(줄 끝 괄호) · `-Speak`(심고 걷은 줄을 여기서 찍는다 — 안 주면 쓰는 손이 찍는다) ·
#     `-SayKept`(사람 값이라 둔 줄을 판마다 찍는다) · `-ShowValue`(그 줄에 사람 값을 찍는다 — 비밀이 아닌 자리만)
# 내는 것 — @{ Planted; Replaced; Removed; Kept; Failed; Unread }(이름 목록). 장부는 메모리에서만 고친다 — 쓰는 것은 부르는 쪽이 그 자리를
#   다 쓴 뒤 `Save-PlantLedger` 로 한다(자리보다 장부가 앞서지 않게).
# 규칙 — 선언에 든 이름: 지금 값이 선언과 같으면 둔다(overwrite 꼴 · `$Adopt` 이름은 우리 것으로 적는다) · 없으면 심고 적는다 · 다르면 장부의
#   우리 값 그대로일 때 바꾸고 적는다 — 아니면 overwrite 꼴은 덮고 적고, guard 꼴은 사람 값으로 두고 알린다. 장부에만 든 이름(선언이 전부일
#   때만): 지금 값이 장부의 값 그대로면 걷는다 · 다르면 사람이 바꾼 것이라 두고 그 이름을 한 번 대고 장부에서 뺀다 · 없으면 장부에서만 뺀다.
# ⚠ **넘기는 손 안에서 이 함수의 이름을 쓰지 않는다** — 손은 부르는 쪽의 변수를 그대로 본다(동적 범위). 이 함수의 지역 이름은 `sp` 로 시작한다.
function Sync-Planted {
  param($Ledger, [string]$Place, [string]$At, [string]$By, [System.Collections.IDictionary]$Want,
        [scriptblock]$Get, [scriptblock]$Set, [scriptblock]$Remove,
        [ValidateSet('overwrite', 'guard')][string]$Mode = 'overwrite', [bool]$Plant = $true, [string[]]$Adopt = @(),
        [bool]$Complete = $true, [string[]]$Hold = @(), [scriptblock]$Owned, [switch]$List, [string[]]$Names,
        [System.Collections.IDictionary]$Label = @{}, [string]$Where = '', [switch]$Speak, [switch]$SayKept, [switch]$ShowValue)
  $spRes = @{ Planted = @(); Replaced = @(); Removed = @(); Kept = @(); Failed = @(); Unread = @() }
  $spTail = if ($Where) { " ($Where)" } else { '' }
  $spMine = @(Find-LedgerRows $Ledger $Place $At $By)
  if ($Names) { $spMine = @($spMine | Where-Object { $Names -ccontains $_.Name }) }
  if ($List) {
    foreach ($spN in @($Want.Keys)) {
      $spNm = if ($Label.Contains($spN)) { $Label[$spN] } else { $spN }
      foreach ($spD in @($Want[$spN])) {
        $spCur = & $Get $spN
        if ($spCur -and $spCur.Unread) { $spRes.Unread += $spN; Write-Host "  ! $spNm — $($spCur.Unread) · 변경하지 않음$spTail" -ForegroundColor Yellow; break }
        $spHave = @(if ($spCur) { $spCur.List })
        $spRow = @($spMine | Where-Object { $_.Name -ceq $spN -and (Test-SameText $_.Value $spD) }) | Select-Object -First 1
        if ($spHave -ccontains $spD) {
          if (-not $spRow -and ($Mode -ceq 'overwrite' -or $Adopt -ccontains $spN)) { Add-LedgerRow $Ledger $Place $At $spN $By $spD }
          continue
        }
        if (-not $Plant) { continue }
        if (& $Set $spN $spD) {
          Add-LedgerRow $Ledger $Place $At $spN $By $spD
          $spRes.Planted += $spN
          if ($Speak) { Write-Host "  $spNm — 설정함 ($spD)$spTail" -ForegroundColor Green }
        } else { $spRes.Failed += $spN }
      }
    }
    if ($Complete) {
      foreach ($spRow in $spMine) {
        if ($Want.Contains($spRow.Name) -and @($Want[$spRow.Name]) -ccontains $spRow.Value) { continue }
        if ($Hold -ccontains $spRow.Name) { continue }
        $spNm = if ($Label.Contains($spRow.Name)) { $Label[$spRow.Name] } else { $spRow.Name }
        $spCur = & $Get $spRow.Name
        if ($spCur -and $spCur.Unread) { $spRes.Unread += $spRow.Name; continue }
        if (@(if ($spCur) { $spCur.List }) -ccontains $spRow.Value) {
          if (& $Remove $spRow.Name $spRow.Value) {
            [void]$Ledger.Rows.Remove($spRow); $spRes.Removed += $spRow.Name
            if ($Speak) { Write-Host "  $spNm — 제거함 (이전 설치가 설정한 $($spRow.Value) · 이번에는 사용 안 함)$spTail" -ForegroundColor Green }
          } else { $spRes.Failed += $spRow.Name }
        } else {
          [void]$Ledger.Rows.Remove($spRow)
          Write-Host "  $spNm — 사용자가 제거한 상태 유지 (설치 기록에서만 뺌)$spTail"
        }
      }
    }
    return $spRes
  }
  foreach ($spN in @($Want.Keys)) {
    $spNm = if ($Label.Contains($spN)) { $Label[$spN] } else { $spN }
    $spD = [string]$Want[$spN]
    $spC = & $Get $spN
    if ($spC -is [hashtable]) { $spRes.Unread += $spN; Write-Host "  ! $spNm — $($spC.Unread) · 변경하지 않음$spTail" -ForegroundColor Yellow; continue }
    $spRow = @($spMine | Where-Object { $_.Name -ceq $spN }) | Select-Object -First 1
    $spOurs = [bool]($spRow -and $null -ne $spC -and (Test-SameText $spRow.Value $spC))
    if ($null -ne $spC -and (Test-SameText $spC $spD)) {
      if ($spRow -and (Test-SameText $spRow.Value $spD)) { continue }
      if ($Mode -ceq 'overwrite' -or $Adopt -ccontains $spN) { Set-LedgerRow $Ledger $Place $At $spN $By $spD }
      elseif ($spRow) { [void]$Ledger.Rows.Remove($spRow) }
      continue
    }
    if ($null -eq $spC -and -not $Plant) { if ($spRow) { [void]$Ledger.Rows.Remove($spRow) }; continue }   # 심는 손이 따로다 — 사라진 값은 장부에서만 뺀다
    if ($null -ne $spC -and -not $spOurs -and ($Mode -ceq 'guard' -or -not $Plant)) {
      $spRes.Kept += $spN
      if ($SayKept) { Write-Host "  $spNm — 사용자가 정한 값$(if ($ShowValue) { "($spC)" })이라 유지$spTail" }
      if ($spRow) { [void]$Ledger.Rows.Remove($spRow) }
      continue
    }
    if (& $Set $spN $spD) {
      Set-LedgerRow $Ledger $Place $At $spN $By $spD
      if ($null -eq $spC) { $spRes.Planted += $spN } else { $spRes.Replaced += $spN }
      if ($Speak) {
        $spDid = if ($null -eq $spC) { '설정함' } elseif ($spOurs) { '이전 설치 값을 새 값으로 바꿈' } else { '설정을 맞춤' }
        Write-Host "  $spNm — $spDid$spTail" -ForegroundColor Green
      }
    } else { $spRes.Failed += $spN }
  }
  if ($Complete) {
    foreach ($spRow in $spMine) {
      if ($Want.Contains($spRow.Name) -or $Hold -ccontains $spRow.Name) { continue }
      $spNm = if ($Label.Contains($spRow.Name)) { $Label[$spRow.Name] } else { $spRow.Name }
      $spC = & $Get $spRow.Name
      if ($spC -is [hashtable]) { $spRes.Unread += $spRow.Name; continue }
      if ($null -eq $spC) { [void]$Ledger.Rows.Remove($spRow); continue }
      $spSame = Test-SameText $spC $spRow.Value
      if ($Owned -and (& $Owned $spRow.Name $spC)) { if (-not $spSame) { [void]$Ledger.Rows.Remove($spRow) }; continue }
      if ($spSame) {
        if (& $Remove $spRow.Name $spRow.Value) {
          [void]$Ledger.Rows.Remove($spRow); $spRes.Removed += $spRow.Name
          if ($Speak) { Write-Host "  $spNm — 제거함 (이전 설치가 설정한 값 · 이번에는 사용 안 함)$spTail" -ForegroundColor Green }
        } else { $spRes.Failed += $spRow.Name }
      } else {
        $spRes.Kept += $spRow.Name
        Write-Host "  $spNm — 설치 후 사용자가 바꾼 값이라 유지 (설치 기록에서만 뺌)$spTail"
        [void]$Ledger.Rows.Remove($spRow)
      }
    }
  }
  return $spRes
}

# 홈 settings.json 의 한 칸을 장부 손의 꼴로 읽는다 — 받는 것: 읽은 표 · 자리(settings-env 면 `env` 의 이름, settings 면 `modelPicker` ·
#   `permissions.defaultMode` · `permissions.allow`) · 이름. 내는 것 — 없음 $null · 값 글(글이 아닌 값은 압축 JSON) · `permissions.allow` 는
#   `@{ List = 글 목록 }` · 꼴이 틀린 칸은 `@{ Unread = 까닭 }`. 키 이름은 설치기의 다른 칸처럼 대소문자를 안 가린다.
function Get-SettingsSlot($Cfg, [string]$Place, [string]$Name) {
  $text = { param($v) if ($v -is [string]) { $v } else { [string]($v | ConvertTo-Json -Depth 10 -Compress) } }
  if ($Place -ceq 'settings-env') {
    $e = $Cfg.PSObject.Properties['env']
    if (-not $e) { return $null }
    if ($e.Value -isnot [System.Management.Automation.PSCustomObject]) { return @{ Unread = 'env 가 객체가 아님' } }
    $p = $e.Value.PSObject.Properties[$Name]
    if (-not $p) { return $null }
    return (& $text $p.Value)
  }
  if ($Name -ceq 'modelPicker') {
    $p = $Cfg.PSObject.Properties['modelPicker']
    if (-not $p) { return $null }
    return (& $text $p.Value)
  }
  if ($Name -cmatch '^permissions\.(.+)$') {
    $key = $Matches[1]
    $perm = $Cfg.PSObject.Properties['permissions']
    if (-not $perm) { return $null }
    if ($perm.Value -isnot [System.Management.Automation.PSCustomObject]) { return @{ Unread = 'permissions 가 객체 형식이 아님' } }
    $p = $perm.Value.PSObject.Properties[$key]
    if ($key -ceq 'allow') {
      if (-not $p -or $null -eq $p.Value) { return @{ List = @() } }
      if ($p.Value -isnot [array]) { return @{ Unread = 'permissions.allow 가 목록 형식이 아님' } }
      return @{ List = @($p.Value | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ }) }
    }
    if (-not $p) { return $null }
    return (& $text $p.Value)
  }
  return @{ Unread = "모르는 칸 $Name" }
}

# 도구 설정 파일 하나를 장부 손이 읽고 고치는 꼴로 연다 — 받는 것: 파일 자리 · 표 이름(맨 위면 빈 글) · TOML 인가 · 읽을 키(TOML 만 —
#   파이썬 `tomllib` 로 읽는다 · `Read-TomlTopKeys`).
# 내는 것 — @{ Path; Under; Toml; Bytes(원래 바이트 · 없으면 $null); Obj(JSON 의 맨 위 표 · 없는 파일은 빈 표); Text(TOML 글); Now(TOML 의 그 표 —
#   맨 위면 읽은 키들); Edits(TOML 고침 목록); Why(못 읽은 까닭 · 읽었으면 빈 글); Changed }. 못 읽은 파일은 Why 가 서고 장부 손이 안 건드린다
#   (`Get-ToolDocValue` 가 못 읽음으로 낸다). 고친 것은 `Save-ToolDoc` 이 쓴다.
# ⚠ TOML 의 키는 대소문자를 가린다 — `Get-PropExact` 로 찾는다(`Set-CodexSandboxKey` 와 같은 자).
function Get-PropExact($Obj, [string]$Name) {
  if ($null -eq $Obj) { return $null }
  return (@($Obj.PSObject.Properties | Where-Object { $_.Name -ceq $Name }) | Select-Object -First 1)
}
function Open-ToolDoc([string]$Path, [string]$Under, [bool]$Toml, [string[]]$Keys) {
  $d = @{ Path = $Path; Under = $Under; Toml = $Toml; Bytes = $null; Obj = $null; Text = ''; Now = $null
          Edits = New-Object System.Collections.Generic.List[object]; Why = ''; Changed = $false }
  if (Test-Path -LiteralPath $Path -PathType Leaf) {
    try { $d.Bytes = [IO.File]::ReadAllBytes($Path) } catch { $d.Why = "읽지 못함 ($(Say-Why $_))"; return $d }
  }
  if ($Toml) {
    $d.Now = [pscustomobject]@{}
    if ($null -eq $d.Bytes) { return $d }
    $d.Text = Read-TextOf $d.Bytes
    $timed = $script:ProbeTimedOut.Count
    $now = Read-TomlTopKeys $Path $(if ($Under) { @($Under) } else { @($Keys) })
    if ($null -eq $now) {
      $d.Why = if ($script:ProbeTimedOut.Count -gt $timed) { 'TOML 을 읽는 Python 이 제한 시간 안에 끝나지 않음' } else { 'TOML 로 읽지 못함 (파일이 깨졌거나 Python 3.11 이상이 실행되지 않음)' }
      return $d
    }
    if ($Under) {
      $u = Get-PropExact $now $Under
      if ($u -and $u.Value -isnot [System.Management.Automation.PSCustomObject]) { $d.Why = "$Under 가 표가 아님"; return $d }
      if ($u) { $d.Now = $u.Value }
    } else { $d.Now = $now }
    return $d
  }
  $obj = $null
  if ($null -ne $d.Bytes) {
    $text = Read-TextOf $d.Bytes
    if ($text.Trim()) {
      try { $obj = $text | ConvertFrom-Json } catch { $d.Why = 'JSON 으로 읽지 못함'; return $d }
      if ($obj -isnot [System.Management.Automation.PSCustomObject]) { $d.Why = '최상위가 객체가 아님'; return $d }
    }
  }
  if ($null -eq $obj) { $obj = [pscustomobject]@{} }
  $d.Obj = $obj
  if ($Under) {
    $u = $obj.PSObject.Properties[$Under]
    if ($u -and $u.Value -isnot [System.Management.Automation.PSCustomObject]) { $d.Why = "$Under 가 객체가 아님" }
  }
  return $d
}
# 그 문서의 한 키 — 장부 손의 `$Get` 꼴(없음 $null · 압축 JSON 글 · 못 읽음 `@{ Unread }`).
function Get-ToolDocValue($Doc, [string]$Name) {
  if ($Doc.Why) { return @{ Unread = $Doc.Why } }
  if ($Doc.Toml) { $p = Get-PropExact $Doc.Now $Name }
  else {
    $at = $Doc.Obj
    if ($Doc.Under) { $u = $Doc.Obj.PSObject.Properties[$Doc.Under]; $at = if ($u) { $u.Value } else { $null } }
    $p = if ($at) { $at.PSObject.Properties[$Name] } else { $null }
  }
  if (-not $p) { return $null }
  return [string]($p.Value | ConvertTo-Json -Depth 32 -Compress)
}
# 그 문서의 한 키를 바꾸거나(`Set-ToolDocValue` — 값은 압축 JSON 글) 걷는다(`Remove-ToolDocValue`). 내는 것 — 참이면 메모리에서 고쳤다.
#   TOML 은 글 값만 · 그 키가 이미 선 줄만 고친다(`Edit-TomlLine`) — 줄을 못 찾거나 꼴이 겹치면 거짓이고 안 고친다.
function Set-ToolDocValue($Doc, [string]$Name, [string]$Value) {
  if ($Doc.Why) { return $false }
  $v = $Value | ConvertFrom-Json
  if ($Doc.Toml) {
    $p = Get-PropExact $Doc.Now $Name
    if (-not $p -or $p.Value -isnot [string] -or $v -isnot [string]) { return $false }
    $t = Edit-TomlLine $Doc.Text $Doc.Under $Name $p.Value $v
    if ($null -eq $t) { return $false }
    $Doc.Text = $t; $p.Value = $v
    $Doc.Edits.Add(@('set', $(if ($Doc.Under) { $Doc.Under } else { '-' }), $Name, $v))
    $Doc.Changed = $true
    return $true
  }
  $at = $Doc.Obj
  if ($Doc.Under) {
    if (-not $Doc.Obj.PSObject.Properties[$Doc.Under]) { $Doc.Obj | Add-Member -NotePropertyName $Doc.Under -NotePropertyValue ([pscustomobject]@{}) }
    $at = $Doc.Obj.($Doc.Under)
  }
  $at | Add-Member -NotePropertyName $Name -NotePropertyValue $v -Force
  $Doc.Changed = $true
  return $true
}
function Remove-ToolDocValue($Doc, [string]$Name) {
  if ($Doc.Why) { return $false }
  if ($Doc.Toml) {
    $p = Get-PropExact $Doc.Now $Name
    if (-not $p -or $p.Value -isnot [string]) { return $false }
    $t = Edit-TomlLine $Doc.Text $Doc.Under $Name $p.Value $null
    if ($null -eq $t) { return $false }
    $Doc.Text = $t; $Doc.Now.PSObject.Properties.Remove($p.Name)
    $Doc.Edits.Add(@('del', $(if ($Doc.Under) { $Doc.Under } else { '-' }), $Name, '-'))
    $Doc.Changed = $true
    return $true
  }
  $at = $Doc.Obj
  if ($Doc.Under) { $u = $Doc.Obj.PSObject.Properties[$Doc.Under]; if (-not $u) { return $true }; $at = $u.Value }
  $at.PSObject.Properties.Remove($Name)
  $Doc.Changed = $true
  return $true
}
# TOML 글에서 한 키의 줄(`키 = "값"` · `키 = '값'` — 한 줄짜리 글 값)을 바꾸거나 걷는다 — 받는 것: 글 · 표 이름(맨 위면 빈 글) · 키 · 지금 값 ·
#   새 값($null 이면 걷는다). 그 구역(맨 위면 첫 표 머리 앞 · 표면 그 머리 다음부터 다음 머리 앞)에 그 줄이 꼭 하나일 때만 고친다 — 아니면 $null.
#   고친 줄 밖의 글은 바이트째 그대로다 — 줄마다 제 줄끝(CRLF · LF)을 든 채 나누고 이어 붙인다. 바꾼 줄은 `=` 앞뒤 꼴 · 따옴표 · 줄 끝 주석을 지킨다.
#   표에서 걷어 그 구역에 빈 줄만 남고 머리가 맨 `[표]` 면 머리와 그 빈 줄을 함께 걷는다 — 머리만 남으면 `Set-CodexSandboxKey` 가 그 표를 사람이
#   둔 것으로 읽어 다시 안 심는다. 구역에 주석이 남았거나 머리 줄에 주석이 붙었으면 사람의 글이라 머리째 둔다(빈 표로 남는다) — 머리만 걷으면
#   그 주석이 앞 표 밑으로 넘어간다. 뜻은 쓰기 앞에 파이썬이 잰다(`Save-ToolDoc`) — 여기는 글자만 고친다. 따옴표 · 역슬래시가 든 새 값은 안 다룬다.
function Edit-TomlLine([string]$Text, [string]$Table, [string]$Key, [string]$Old, $New) {
  if ($null -ne $New -and ([string]$New).IndexOfAny([char[]]@('"', "'", '\', "`r", "`n")) -ge 0) { return $null }
  $lines = New-Object System.Collections.Generic.List[string]
  foreach ($ln in [regex]::Split($Text, '(?<=\n)')) { if ($ln.Length) { $lines.Add($ln) } }
  $headPat = "^\[\s*$([regex]::Escape($Table))\s*\]"
  $from = 0; $head = -1
  if ($Table) {
    for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i].TrimEnd("`n").TrimEnd("`r") -cmatch "$headPat\s*(#.*)?$") { $head = $i; break } }
    if ($head -lt 0) { return $null }
    $from = $head + 1
  }
  $to = $lines.Count
  for ($i = $from; $i -lt $lines.Count; $i++) { if ($lines[$i] -cmatch '^\[') { $to = $i; break } }
  $o = [regex]::Escape($Old)
  $pat = "^(\s*$([regex]::Escape($Key))\s*=\s*)(`"$o`"|'$o')(\s*(#.*)?)$"
  $hit = @(for ($i = $from; $i -lt $to; $i++) { if ($lines[$i].TrimEnd("`n").TrimEnd("`r") -cmatch $pat) { $i } })
  if ($hit.Count -ne 1) { return $null }
  $at = $hit[0]
  if ($null -ne $New) {
    $b = $lines[$at].TrimEnd("`n").TrimEnd("`r")
    $m = [regex]::Match($b, $pat)
    $q = $m.Groups[2].Value.Substring(0, 1)
    $lines[$at] = $m.Groups[1].Value + $q + $New + $q + $m.Groups[3].Value + $lines[$at].Substring($b.Length)
  } else {
    $lines.RemoveAt($at); $to--
    if ($Table) {
      $rest = @(for ($i = $from; $i -lt $to; $i++) { if ($lines[$i].Trim()) { $i } })
      if (-not $rest.Count -and $lines[$head].Trim() -cmatch "$headPat$") {
        for ($i = $to - 1; $i -ge $head; $i--) { $lines.RemoveAt($i) }
      }
    }
  }
  return (-join $lines)
}
# 고친 문서를 쓴다 — 바이트는 갈아 끼우는 손(`Write-FileSafely`)이 쓴다. JSON 은 `Set-ToolAutoRun` 과 같은 꼴(`-Depth 32` · BOM 없음)로 다시 짓고,
#   TOML 은 고친 글을 원래 파일과 견줘 파이썬이 그 고침만 든 뜻인가를 잰 뒤에만 끼운다(못 재면 안 쓴다). 내는 것 — `Write-FileSafely` 의 꼴
#   (안 고쳤으면 same).
function Save-ToolDoc($Doc) {
  if (-not $Doc.Changed) { return @{ Did = 'same' } }
  $utf8 = New-Object Text.UTF8Encoding($false)
  if (-not $Doc.Toml) { return (Write-FileSafely $Doc.Path ($utf8.GetBytes(($Doc.Obj | ConvertTo-Json -Depth 32))) $Doc.Bytes) }
  # 큰따옴표 없이 적는다 — 값은 글로 받고(`set`), 걷어 빈 표가 그 글에서 사라졌으면 그것도 뜻이 같다
  $code = "import sys,tomllib`na=tomllib.load(open(sys.argv[1],'rb'));b=tomllib.load(open(sys.argv[2],'rb'));e=sys.argv[3:]`n" +
          "for i in range(0,len(e),4):`n  op,t,k,v=e[i:i+4]`n  d=a if t=='-' else a.setdefault(t,{})`n" +
          "  if op=='set':`n    d[k]=v`n  else:`n    d.pop(k,None)`n    if t!='-' and not d and t not in b: a.pop(t,None)`n" +
          "sys.exit(0 if a==b else 3)"
  $orig = $Doc.Path
  $edits = @($Doc.Edits | ForEach-Object { $_ })
  $check = {
    param($side)
    $tl = [IO.Path]::GetTempFileName()
    try { $rc = Invoke-LoggedCapped 'python' (@('-I', '-X', 'utf8', '-c', $code, $orig, $side) + $edits) $tl $ProbeCap -Quiet }
    finally { Remove-Item -LiteralPath $tl, "$tl.err" -ErrorAction SilentlyContinue }
    if ($rc -eq -2) { Add-ProbeOverflow $TomlReadProbe $ProbeCap }
    return ($rc -eq 0)
  }
  return (Write-FileSafely $Doc.Path ($utf8.GetBytes($Doc.Text)) $Doc.Bytes -Check $check)
}

# 끝 검증 — 장부에 든 우리 값이 실물에 그대로 섰나를 자리마다 한 칸씩 잰다. 받는 것: 장부 · 사용자 환경(레지스트리에서 읽은 표) · 홈
#   settings.json 자리. 내는 것 — 검증 칸 목록(@{ Name; Ok } · 못 잰 자리는 State unmeasured). 어긋난 칸은 자리와 이름만 댄다 — 값은 안 찍는다.
#   알린 사람 값(`seen`)은 우리 것이 아니라 안 잰다. 이 판에 장부를 못 썼으면(`$script:LedgerSaveWhy`) 그것도 한 칸이다.
function Get-PlantLedgerChecks($Ledger, [System.Collections.IDictionary]$UserEnv, [string]$HomeCfg) {
  $out = @()
  if ($Ledger.Why) { return @(@{ Name = "설치 기록 (읽지 못함 — $($Ledger.Why) · $($Ledger.Path))"; Ok = $false }) }
  if ($script:LedgerSaveWhy) { $out += @{ Name = "설치 기록 (이번에 저장하지 못함 — $($script:LedgerSaveWhy) · $($Ledger.Path))"; Ok = $false } }
  $rows = @($Ledger.Rows | Where-Object { $_.By -cne 'seen' })
  $say = { param([string]$what, [int]$n, [string[]]$bad) "설치 기록 대조 — $what (항목 ${n}개$(if ($bad.Count) { ' · 불일치: ' + ($bad -join ' · ') }))" }
  $u = @($rows | Where-Object { $_.Place -ceq 'user-env' })
  if ($u.Count) {
    $bad = @($u | Where-Object { -not (Test-SameText $(if ($UserEnv.Contains($_.Name)) { [string]$UserEnv[$_.Name] } else { $null }) $_.Value) } | ForEach-Object { $_.Name })
    $out += @{ Name = (& $say '사용자 환경' $u.Count $bad); Ok = (-not $bad.Count) }
  }
  $s = @($rows | Where-Object { $_.Place -ceq 'settings-env' -or $_.Place -ceq 'settings' })
  if ($s.Count) {
    $cfg = $null; $why = ''
    try { $t = [IO.File]::ReadAllText($HomeCfg); $cfg = if ($t.Trim()) { $t | ConvertFrom-Json } else { [pscustomobject]@{} } } catch { $why = '읽지 못함' }
    $bad = @(foreach ($r in $s) {
      if ($why) { "$($r.Name)($why)"; continue }
      $c = Get-SettingsSlot $cfg $r.Place $r.Name
      if ($r.Name -ceq 'permissions.allow') { if (-not ($c -and $c.List -and (@($c.List) -ccontains $r.Value))) { $r.Name } }
      elseif ($c -is [hashtable] -or -not (Test-SameText $c $r.Value)) { $(if ($r.Place -ceq 'settings-env') { "env.$($r.Name)" } else { $r.Name }) }
    })
    $out += @{ Name = (& $say "홈 settings.json ($HomeCfg)" $s.Count $bad); Ok = (-not $bad.Count) }
  }
  foreach ($g in @($rows | Where-Object { $_.Place -ceq 'tool' } | Group-Object { $_.At })) {
    $at = ConvertFrom-LedgerAt $g.Name
    $toml = $at.Path -like '*.toml'
    $doc = Open-ToolDoc $at.Path $at.Under $toml @($g.Group | ForEach-Object { $_.Name })
    if ($doc.Why -and $toml -and $doc.Why.Contains('제한 시간')) {
      $out += @{ Name = "설치 기록 대조 — $($g.Name)"; State = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) }
      continue
    }
    $bad = @($g.Group | Where-Object { $c = Get-ToolDocValue $doc $_.Name; $c -is [hashtable] -or -not (Test-SameText $c $_.Value) } | ForEach-Object { $_.Name })
    $out += @{ Name = (& $say $g.Name $g.Count $bad); Ok = (-not $bad.Count) }
  }
  return $out
}

#endregion 장부
