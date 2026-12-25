#region 칸 없이 까는 스킬 — 제작자 칸에 안 든 도구의 홈에 고른 제품이 부르는 스킬을 깔고, 우리 기록에서 이번에 안 까는 것을 걷는다

# 짐의 갈 곳 표(`tool-homes.conf`)에서 칸 없이 까는 걸음이 쓰는 두 사실을 읽는다 — 도구마다 스킬 홈과 기록 자리(`was <대상> <기록>
#   shared` 줄 · 그 대상으로 가는 `route <항목> <도구> copy <대상>` 줄이 도구 이름을 댄다)와, 그 홈에 안 놓는 이름(`not <항목> <이름>
#   <도구 | *>` · 사외에서만 안 놓는 `inside <항목> <이름>` · 그 부서 사람이 아니면 안 놓는 `unit <항목> <이름> <부서>`). 두 사실은 손(`tool-homes.py`)이 칸을 켠 홈에서 같은 줄로 쓴다 — 칸을 켜고 끌 때 손과 이 걸음이 같은 기록을 넘겨받고,
#   받는 쪽 홈에 러너가 안 가는 것이 두 손에서 같다. 그래서 여기 다시 적지 않고 표에서 짓는다.
# 표의 꼴(주석은 `#` 로 여는 줄 전체 · 칸은 빈칸으로 가른다)은 표 머리가 든다. 여기는 다섯 낱말의 줄만 읽고 나머지 줄은 안 본다 —
#   표의 다른 줄을 가르는 것은 손의 몫이다. 파이썬을 안 부른다 — 칸 없이 까는 걸음은 Codex · agy 만 고른 PC(파이썬이 안 깔릴 수
#   있다)에서도 돈다.
# 내는 것 — @{ Homes = @{ <도구> = @{ Skills; Ledger; Root; Not; Inside; Unit } }; Why }. Unit 은 @{ Name; Unit } 들이다. Root 는 기록이 든 폴더(백업의 뿌리)다. 표가 없거나 못
#   읽으면 Homes 가 비고 Why 가 까닭이다 — 그 홈은 부르는 쪽이 빨간 줄로 댄다.
function Read-FreeSkillTable([string]$Table) {
  $t = @{ Homes = @{}; Why = '' }
  $lines = $null
  try { $lines = [IO.File]::ReadAllLines($Table, [Text.Encoding]::UTF8) } catch { $t.Why = "설치 위치 표를 읽지 못함 ($Table · $(Say-Why $_))"; return $t }
  $expand = { param([string]$p)
    $p = $p.TrimEnd('/')
    if ($p.StartsWith('~/')) { $p = Join-Path $env:USERPROFILE ($p.Substring(2).Replace('/', '\')) }
    $p }
  $routes = @(); $wases = @(); $nots = @(); $insides = @(); $units = @()
  foreach ($ln in $lines) {
    $s = $ln.Trim()
    if (-not $s -or $s.StartsWith('#')) { continue }
    $f = @($s -split '\s+')
    if ($f[0] -ceq 'route' -and $f.Count -ge 6 -and $f[3] -ceq 'copy') { $routes += @{ Item = $f[1]; Tool = $f[2]; At = $f[4].TrimEnd('/') } }
    elseif ($f[0] -ceq 'was' -and $f.Count -ge 4 -and $f[3] -ceq 'shared') { $wases += @{ At = $f[1].TrimEnd('/'); Ledger = $f[2] } }
    elseif ($f[0] -ceq 'not' -and $f.Count -ge 4) { $nots += @{ Item = $f[1]; Name = $f[2]; Tool = $f[3] } }
    elseif ($f[0] -ceq 'inside' -and $f.Count -ge 3) { $insides += @{ Item = $f[1]; Name = $f[2] } }
    elseif ($f[0] -ceq 'unit' -and $f.Count -ge 4) { $units += @{ Item = $f[1]; Name = $f[2]; Unit = $f[3] } }
  }
  foreach ($w in $wases) {
    $r = @($routes | Where-Object { $_.At -ceq $w.At }) | Select-Object -First 1
    if (-not $r) { continue }
    $ledger = & $expand $w.Ledger
    $t.Homes[$r.Tool] = @{ Skills = (& $expand $w.At); Ledger = $ledger; Root = (Split-Path $ledger -Parent)
                           Not = @($nots | Where-Object { $_.Item -ceq $r.Item -and ($_.Tool -ceq $r.Tool -or $_.Tool -ceq '*') } | ForEach-Object { $_.Name })
                           Inside = @($insides | Where-Object { $_.Item -ceq $r.Item } | ForEach-Object { $_.Name })
                           Unit = @($units | Where-Object { $_.Item -ceq $r.Item }) }
  }
  if (-not $t.Homes.Count) { $t.Why = "설치 위치 표에 기본 설치 스킬용 기록 줄(was … shared)이 없음 ($Table)" }
  return $t
}

# 그 홈에 우리가 깐 채로 선 스킬 — 기록(`.paisetup-skills`)에 들고 폴더도 있는 이름. 받는 것 홈의 자리(`Place` · 없으면 빈 목록).
function Get-FreeSkillsPlaced($Place) {
  if (-not $Place -or -not (Test-Path -LiteralPath $Place.Ledger -PathType Leaf)) { return }
  [IO.File]::ReadAllLines($Place.Ledger) | ForEach-Object { $_.Trim() } | Where-Object { $_ -and (Test-Path -LiteralPath (Join-Path $Place.Skills $_) -PathType Container) }
}

# 그 도구 홈에 깔 이름 — `$FreeSkills` 의 그 도구 칸(`Claude` · `Codex` · `Agy` · `Copilot`)이 참이고, 갈 곳 표가 그 홈에 안 놓는다고 하지 않은
#   것. 사내(`$inside`)가 아니면 표의 `inside` 줄 이름도 뺀다 — 사내에서만 놓는 이름은 그 표 한 자리가 들고, 손도 같은 줄을 읽는다
#   . 소속 값(`$UnitValue` — `Read-UnitValue`)에 없는 부서의 `unit` 줄 이름도 뺀다 — 소속을 못 가린 회차(`$UnitKeep`)는 그 홈에 우리가 이미 깐
#   것만 남긴다. 까는 칸과 끝 검증이 같은 목록을 쓴다.
function Get-FreeSkillNames([string]$Tool) {
  $not = @($FreeSkillHomes[$Tool].Place.Not)
  if (-not $inside) { $not += @($FreeSkillHomes[$Tool].Place.Inside) }
  $units = @($UnitValue -split ',')
  $kept = @(if ($units -contains $UnitKeep) { Get-FreeSkillsPlaced $FreeSkillHomes[$Tool].Place })
  $not += @($FreeSkillHomes[$Tool].Place.Unit | Where-Object { $units -notcontains $_.Unit -and $kept -notcontains $_.Name } | ForEach-Object { $_.Name })
  return @($FreeSkills.Keys | Where-Object { $FreeSkills[$_].$Tool -and $not -notcontains $_ })
}

# 한 도구 홈의 칸 없이 까는 걸음 — 고르기(`Get-FreeSkillNames`) · 깔기 · 기록 맞추기. 홈의 자리는 `$FreeSkillHomes` 의 `Place`(갈 곳
#   표에서 지었다)가 든다. 짐에 없는 스킬 · 표에 자리가 없는 홈은 빨간 줄 · `$Fails` 다.
# ⚠ **한 스킬 폴더에 쓰는 자는 하나다.** 그 도구가 제작자 칸에 들면(`Box`) 손(`tool-homes.py`)이 짐 · 저장소의 스킬을 다 놓으므로
#   이 함수는 그 홈을 안 건드린다 — 안 깔고 · 안 걷고 · 기록을 안 쓴다. 칸에 안 들면 이 함수만 그 홈에 스킬을 쓴다. 그 제품을 이
#   자리에서 안 내놓는 판(`Hold`)도 그 홈을 안 건드린다.
#   · 우리 것은 이 설치기의 기록(`.paisetup-skills`)에 든 이름뿐이다 — 그 홈에는 사람이나 다른 도구가 둔 스킬이 섞여 산다. 깔
#     자리에 기록에 없는 같은 이름의 폴더가 있으면 통째로 백업 자리(`<Root>/backups/install-aside-<시각>/`)로 옮긴 뒤 깔고(그 위에
#     복사하면 남의 파일과 섞인다) 노란 줄로 알린다. 기록이 없는 홈에는 우리 것이 없다 — 깔 이름이 아닌 폴더는 이름이 무엇이든
#     안 건드린다
#   · 우리 폴더는 거울로 깐다 — 짐의 그 스킬에 없는 파일은 홈의 그 폴더에서도 빠진다(`__pycache__` 는 안 본다). 덧붙이기만 하면
#     씨앗에서 파일을 빼도 기존 파일은 스킬에 남으므로, 빼는 파일은 지우지 않고
#     `<Root>/backups/install-skills-<시각>/<이름>/` 아래 같은 상대 자리로 옮기고 그 자리를 찍는다 — 짐이 걷은 기존 파일인지 사람이
#     우리 폴더에 둔 메모인지 가를 기록(놓은 바이트의 해시)이 없다. 못 옮긴 파일은 빨간 줄 · `$Fails` 다
#   · 남길 목록은 이번에 깔 목록뿐이다 — 기록에 있는데 이번 목록에 없는 이름(짐에서 빠진 것 · 지난 판이 짐에서 깐 제작자 스킬 ·
#     고른 제품이 더는 안 부르는 것)은 같은 `<Root>/backups/install-skills-<시각>/` 로 폴더째 옮긴다(아래 옛 이름만 빼고). 지우지 않는다 — 같은 이름을
#     사람이 손수 두었을 수도 있다. 거울이 옮긴 파일과 한 자리에 서도 안 겹친다(이 이름은 이번에 깔 이름이 아니다). 깔 것이 없는
#     판도 기록을 맞추고, 기록도 깔 것도 없는 홈은 안 건드린다(그 도구를 안 쓰는 PC 에 홈을 안 짓는다)
#   · 이름이 바뀐 부서 스킬의 옛 이름은 소속을 못 가린 회차(`$UnitKeep`)에 그대로 둔다 — 새 이름은 그 회차에 안 깔려, 옛것을 걷으면 쓰던 사람이
#     스킬을 잃는다. 옛 이름은 표의 `unit` 줄에는 있고 `$FreeSkills` 에는 없는 이름이다. 소속이 가려진 회차나 그 도구를 안
#     고른 회차가 걷는다. 손도 같은 줄로 같은 답을 낸다
# 기록에 적는 것 — 이번에 깐 이름 더하기, 앞 기록 가운데 이번 목록에 남은 이름(짐에 없어 못 깐 이름도 빠지지 않는다)과 그대로 둔 옛 이름. BOM
#   없는 UTF-8 · 한 줄에 이름 하나(이름이 한글이어도 읽힌다). 백업 자리는 매번 새로 잡는다(`Get-FreePath`) — 같은 초에 두 번
#   돌아도 앞 백업 안으로 옮겨 들어가지 않는다.
# 짝 — 설정 저장소 `scripts/check-free-skills.ps1` 이 이 함수를 떼어 가짜 홈에 부른다.
function Install-FreeSkills([string]$Tool) {
  $h = $FreeSkillHomes[$Tool]
  if ($h.Box -or $h.Hold) { return }
  $names = @(Get-FreeSkillNames $Tool)
  $p     = $h.Place
  if (-not $p) {
    if ($names.Count) {
      $why = if ($FreeSkillTable.Why) { $FreeSkillTable.Why } else { '설치 위치 표에 이 홈의 기록 줄(was … shared)이 없음' }
      Write-Host "  ! $($h.Label) — 스킬 설치 위치를 몰라 설치할 수 없음: $why" -ForegroundColor Red
      $Fails.Add("$($h.Label) 스킬 (설치 위치 표에 항목 없음)")
    }
    return
  }
  $ledger    = $p.Ledger
  $hasLedger = Test-Path -LiteralPath $ledger -PathType Leaf
  if (-not $hasLedger -and -not $names.Count) { return }
  $ours    = @(if ($hasLedger) { [IO.File]::ReadAllLines($ledger) | ForEach-Object { $_.Trim() } | Where-Object { $_ } })
  $backups = Join-Path $p.Root 'backups'
  $aside   = $null
  # 걷는 것의 백업 자리 — 이름만 여기서 잡고, 폴더는 옮길 것이 생길 때 짓는다
  $bk      = Get-FreePath (Join-Path $backups ('install-skills-' + (Get-Date -Format 'yyyyMMdd-HHmmss')))
  $done    = @()
  foreach ($n in $names) {
    $from = Join-Path $KitSkills $n
    if (-not (Test-Path -LiteralPath (Join-Path $from 'SKILL.md'))) {
      Write-Host "  ! $($h.Label) 스킬 $n — 설치 패키지에 없음" -ForegroundColor Red
      $Fails.Add("$($h.Label) 스킬 $n (설치 패키지에 없음)")
      continue
    }
    $to = Join-Path $p.Skills $n
    if ((Test-Path -LiteralPath $to) -and ($ours -notcontains $n)) {
      if (-not $aside) {
        $aside = Get-FreePath (Join-Path $backups ('install-aside-' + (Get-Date -Format 'yyyyMMdd-HHmmss')))
        New-Item -ItemType Directory -Path $aside -Force | Out-Null
      }
      Move-Item -LiteralPath $to -Destination (Join-Path $aside $n) -Force
      Write-Host "  ! $($h.Label) 스킬 $n — 같은 이름의 폴더가 설치 기록에 없어 통째로 옮겨 두고 설치 (옮긴 위치: $aside)" -ForegroundColor Yellow
    }
    New-Item -ItemType Directory -Path $to -Force | Out-Null
    Copy-Item -Path (Join-Path $from '*') -Destination $to -Recurse -Force
    # 거울 — 여기까지 온 폴더는 우리 것이다(없었다 · 기록에 들었다 · 방금 비켜 두고 새로 지었다)
    $toFull = (Get-Item -LiteralPath $to).FullName.TrimEnd('\')
    $stale = @(Get-ChildItem -LiteralPath $toFull -Recurse -File -Force -ErrorAction SilentlyContinue |
               Where-Object { $_.FullName -notmatch '[\\]__pycache__[\\]' -and
                              -not (Test-Path -LiteralPath (Join-Path $from $_.FullName.Substring($toFull.Length + 1)) -PathType Leaf) })
    $staleKept = Join-Path $bk $n
    $staleMoved = @(); $staleFail = @()
    foreach ($x in $stale) {
      $rel = $x.FullName.Substring($toFull.Length + 1)
      $dst = Join-Path $staleKept $rel
      try {
        [IO.Directory]::CreateDirectory((Split-Path $dst -Parent)) | Out-Null
        Move-Item -LiteralPath $x.FullName -Destination $dst -Force -ErrorAction Stop
        $staleMoved += $rel
      }
      catch { $staleFail += $rel }
    }
    foreach ($d in @(Get-ChildItem -LiteralPath $toFull -Recurse -Directory -Force -ErrorAction SilentlyContinue | Sort-Object { $_.FullName.Length } -Descending)) {
      if (-not (Get-ChildItem -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue | Select-Object -First 1)) {
        Remove-Item -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue
      }
    }
    if ($staleFail.Count) {
      Write-Host "  ! $($h.Label) 스킬 $n — 설치 패키지에 없는 파일을 옮기지 못함: $($staleFail -join ' · ')" -ForegroundColor Red
      $Fails.Add("$($h.Label) 스킬 $n (설치 패키지에 없는 파일 옮기기)")
    }
    if ($staleMoved.Count) {
      Write-Host "    $n — 설치 패키지에 없는 파일 $($staleMoved.Count)개를 옮겨 둠: $($staleMoved -join ' · ') (옮긴 위치: $staleKept)" -ForegroundColor Green
    }
    $done += $n
  }
  if ($done.Count) { Write-Host "  $($h.Label) 스킬 — 설치 완료 ($($done -join ' · '))" -ForegroundColor Green }
  $units = @($UnitValue -split ',')
  $held = @(if ($inside -and $names.Count -and $units -contains $UnitKeep) {
              $p.Unit | Where-Object { $units -notcontains $_.Unit -and -not $FreeSkills.Contains($_.Name) } | ForEach-Object { $_.Name } })
  $gone = @($ours | Where-Object { $names -notcontains $_ -and $held -notcontains $_ } |
            Where-Object { Test-Path -LiteralPath (Join-Path $p.Skills $_) -PathType Container })
  if ($gone.Count) {
    New-Item -ItemType Directory -Path $bk -Force | Out-Null
    foreach ($n in $gone) {
      Move-Item -LiteralPath (Join-Path $p.Skills $n) -Destination (Join-Path $bk $n) -Force
      Write-Host "  $($h.Label) 스킬 $n — 이번 설치 목록에 없어 제거함 (옮긴 위치: $bk)" -ForegroundColor Green
    }
  }
  $keep = @(@($ours | Where-Object { $names -contains $_ -or ($held -contains $_ -and (Test-Path -LiteralPath (Join-Path $p.Skills $_) -PathType Container)) }) + $done | Select-Object -Unique)
  New-Item -ItemType Directory -Path $p.Root -Force | Out-Null
  [IO.File]::WriteAllLines($ledger, [string[]]$keep, (New-Object Text.UTF8Encoding($false)))
}

#endregion 칸 없이 까는 스킬
