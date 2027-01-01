#region 파일 — 값 파일을 읽고, 백업 자리와 설정 저장소를 받는 자리를 잡고, 나른 파일 수를 센다





# 회차를 넘기는 사람의 기록을 읽는다 — 설치 창(`-Describe`) · 콘솔 · 자동 실행이 다 이 손을 지난다(「회차를 넘기는 기록의 자리」).
# 받는 것 — 기록 파일 · 호환 형식의 선택 파일(`autorun.args`) · 호환 형식의 얼린 값 파일 · 끈 자동 실행 기록(안 주면 안 본다). 내는 것 — 이름 →
#   값 표. 이름은 `$ChoiceKeys` 에 `autorun`(끈 기록이 있으면 `off`)을 더한 것이고, 값은 적힌 글자 그대로다(빈 선택은 `$ChoiceNone`).
#   기록에 없는 이름은 표에도 없다 — 부르는 쪽이 기본값으로 간다.
# 새 기록에 값이 하나라도 서 있으면 그것만 읽는다. 없거나 값이 하나도 없으면(빈 파일 · `pick=` 만 든 파일) 없는 것으로 보고 호환 형식을
#   읽는다 — 그것도 없으면 빈 표다:
#   · 선택 파일 — 그 판이 고른 것을 다 적은 파일이다(스위치가 없으면 켬 · `-PersonalFor` 가 없으면 없음 · `-WithPersonalConfig` 는
#     Claude). `-Pick` 은 하나도 안 고른 판에서 안 적혀, 그 줄이 없으면 제품을 모른다
#   · 얼린 값 파일 — `#config-repo` 줄(없으면 없음)과 주소 줄만 읽는다. 나머지는 그때 판의 짐이 든 줄이라 안 읽는다
function Read-ChoiceRecord([string]$Path, [string]$LegacyArgs, [string]$LegacyEnv, [string]$OffRecord) {
  $rec = @{}
  if (Test-Path -LiteralPath $Path) {
    $m = Read-EnvFile $Path
    foreach ($k in $m.Keys) { if ($m[$k]) { $rec[$k] = $m[$k] } }
  }
  if (-not $rec.Count) {
    if (Test-Path -LiteralPath $LegacyArgs) {
      $al = @(Get-Content -LiteralPath $LegacyArgs -Encoding UTF8 | ForEach-Object { $_.Trim() } | Where-Object { $_ })
      $pi = [array]::IndexOf($al, '-Pick')
      if ($pi -ge 0 -and $pi + 1 -lt $al.Count -and -not $al[$pi + 1].StartsWith('-')) { $rec['pick'] = $al[$pi + 1] }
      $rec['vscode']   = if ($al -contains '-NoVsCode')   { 'no' } else { 'yes' }
      $rec['devtools'] = if ($al -contains '-NoDevTools') { 'no' } else { 'yes' }
      $fi = [array]::IndexOf($al, '-PersonalFor')
      $rec['personal'] = if ($fi -ge 0 -and $fi + 1 -lt $al.Count -and -not $al[$fi + 1].StartsWith('-')) { $al[$fi + 1] }
                         elseif ($al -contains '-WithPersonalConfig') { 'claude' } else { $ChoiceNone }
    }
    if (Test-Path -LiteralPath $LegacyEnv) {
      $repo = Read-Directive $LegacyEnv 'config-repo'
      $rec['config-repo'] = if ($repo) { $repo } else { $ChoiceNone }
      $url = (Read-EnvFile $LegacyEnv)['ANTHROPIC_BASE_URL']
      if ($url) { $rec['gateway-url'] = $url }
    }
  }
  if ($OffRecord -and (Test-Path -LiteralPath $OffRecord)) { $rec['autorun'] = 'off' }
  return $rec
}

# 이번 회차의 값 줄 — 「키와 값」 걸음이 심을 이름 → 값 표를 짓는다.
# 받는 것 — 짐의 값 파일 · 넘겨받은 값 파일 · 사람이 친 게이트웨이 주소(없으면 빈 값). 내는 것 — 이름 → 값 표.
#   짐의 줄이 다 서고, 사람의 이름 둘에만 사람의 값을 얹는다:
#   · 키(`ANTHROPIC_AUTH_TOKEN`) — 넘겨받은 파일이 들면 그것이 이긴다. 짐 파일에 키를 적어 둔 PC(여러 대를 세우는 사람)도 창에 새로
#     친 키 · `-EnvFile` 로 준 키가 이번 뜻이다
#   · 주소(`ANTHROPIC_BASE_URL`) — 짐이 안 들 때만 사람이 친 값. 짐이 들면 짐의 사실이다
#   넘겨받은 파일의 나머지 줄은 안 읽는다 — 호환 자동 실행이 넘기는 얼린 사본은 기존 설치본 짐의 줄이라, 읽으면 새 판의 값이 안 서고 새 판이
#   뺀 이름이 되살아난다. 그 사본은 키 줄을 안 든다.
function Read-RunValues([string]$Kit, [string]$Passed, [string]$TypedUrl) {
  $map = Read-EnvFile $Kit
  if ($Passed -and $Passed -ne $Kit) {
    $key = (Read-EnvFile $Passed)['ANTHROPIC_AUTH_TOKEN']
    if ($key) { $map['ANTHROPIC_AUTH_TOKEN'] = $key }
  }
  if ($TypedUrl -and -not $map['ANTHROPIC_BASE_URL']) { $map['ANTHROPIC_BASE_URL'] = $TypedUrl }
  return $map
}

# 맡기기 모델 표(짐의 스킬 `agent-envelope` 폴더의 `models.conf`)를 러너의 자리 값으로 옮긴다 — 표의 꼴과 칸마다 가는 자리는
#   그 표의 머리가 든다. 모델 이름은 표에만 산다.
# 받는 것 — 표의 경로. 내는 것 — @{ Agy = @{ inside = [ordered]@{<이름> = <값>}; outside = … }; Codex = (같은 꼴); Why = <못 읽은
#   까닭 · 읽었으면 $null> }. 못 읽으면 Agy · Codex 가 빈 채로 온다.
# ⚠ 한 줄이라도 꼴에 안 맞으면 표 전체를 버린다 — 틀린 줄만 빼고 옮기면 남은 줄이 다른 무게의 모델을 그 자리 값에 심는다.
function Read-ModelTable([string]$Path) {
  $sites   = @('inside', 'outside')
  $tools   = @('claude', 'codex', 'agy', 'copilot', 'local')
  $weights = @('deep', 'errand', 'fallback')
  $none    = '-'
  $empty   = @{ Agy = @{ inside = [ordered]@{}; outside = [ordered]@{} }; Codex = @{ inside = [ordered]@{}; outside = [ordered]@{} }; Why = $null }
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { $empty.Why = "표 파일 없음: $Path"; return $empty }
  try { $lines = [IO.File]::ReadAllLines($Path, [Text.Encoding]::UTF8) }
  catch { $empty.Why = "표 파일을 읽지 못함: $($_.Exception.Message)"; return $empty }
  $cell = @{}
  $fall = @{ inside = @(); outside = @() }
  $rows = @{ inside = 0; outside = 0 }
  $why  = $null
  for ($i = 0; $i -lt $lines.Count; $i++) {
    $t = $lines[$i].Trim()
    if (-not $t -or $t.StartsWith('#')) { continue }
    $at = "$($i + 1) 줄"
    if ($t -notmatch '^(\S+)\s+(\S+)\s+(\S+)\s+(\S.*)$') { $why = "$at — 항목이 4개가 아님"; break }
    $site = $Matches[1]; $tool = $Matches[2]; $weight = $Matches[3]; $model = $Matches[4].Trim()
    if ($sites -cnotcontains $site)     { $why = "$at — 모르는 자리 $site"; break }
    if ($tools -cnotcontains $tool)     { $why = "$at — 모르는 도구 $tool"; break }
    if ($weights -cnotcontains $weight) { $why = "$at — 모르는 무게 $weight"; break }
    if ($model.Contains(';'))           { $why = "$at — 모델 이름에 ; 가 들어 있음"; break }
    $rows[$site]++
    if ($weight -ceq 'fallback') {
      if ($tool -cne 'agy')    { $why = "$at — 대체 순서는 agy 만 지정할 수 있음"; break }
      if ($model -ceq $none)   { $why = "$at — 대체 순서에 - 가 들어 있음"; break }
      $fall[$site] += $model
      continue
    }
    $key = "$site $tool $weight"
    if ($cell.ContainsKey($key)) { $why = "$at — $key 가 두 줄 있음"; break }
    $cell[$key] = $model
  }
  # 줄이 하나도 없는 자리는 잘린 표다 — 어느 자리든 claude 줄은 선다
  if (-not $why) { foreach ($s in $sites) { if (-not $rows[$s]) { $why = "네트워크 환경 $s 의 줄 없음"; break } } }
  $out = @{ Agy = @{}; Codex = @{}; Why = $null }
  foreach ($s in $sites) {
    if ($why) { break }
    $delegate = $cell["$s agy deep"]; $errand = $cell["$s agy errand"]
    $agy = [ordered]@{}
    if ($errand -and ($errand -cne $none))     { $agy['AGY_DEFAULT_MODEL']  = $errand }
    if ($delegate -and ($delegate -cne $none)) { $agy['AGY_MODEL_DELEGATE'] = $delegate }
    if ($fall[$s].Count)                       { $agy['AGY_FALLBACK_MODELS'] = $fall[$s] -join ';' }
    $out.Agy[$s] = $agy
    $delegate = $cell["$s codex deep"]; $errand = $cell["$s codex errand"]
    $codex = [ordered]@{}
    if ($errand -and ($errand -cne $none))     { $codex['CC_BG_CODEX_MODEL']          = $errand }
    if ($delegate -and ($delegate -cne $none)) { $codex['CC_BG_CODEX_MODEL_DELEGATE'] = $delegate }
    $out.Codex[$s] = $codex
  }
  if ($why) { $empty.Why = $why; return $empty }
  return $out
}

# 아직 없는 자리를 낸다 — `$Path` 가 있으면 `$Path-2` · `$Path-3` … 가운데 처음 빈 것. 백업 자리는 늘 새로 잡는다 — 같은 초에
#   두 번 돌거나 앞 백업에 같은 이름이 있으면, 이미 있는 폴더로 옮기기가 그 안으로 들어가 앞 백업과 겹친다.
function Get-FreePath([string]$Path) {
  $p = $Path; $i = 2
  while (Test-Path -LiteralPath $p) { $p = "$Path-$i"; $i++ }
  return $p
}

# 바이트를 글로 — `[IO.File]::ReadAllText` 와 같은 자다(UTF-8 · 앞의 BOM 을 읽고 뺀다). 쓰는 손(`Write-FileSafely`)에 넘길 원래 바이트와
#   읽은 글이 한 번 읽은 것에서 나오게, 부르는 쪽은 바이트를 한 번 읽고 이것으로 글을 얻는다.
function Read-TextOf([byte[]]$Bytes) {
  $sr = New-Object IO.StreamReader((New-Object IO.MemoryStream(, $Bytes)), [Text.Encoding]::UTF8, $true)
  try { return $sr.ReadToEnd() } finally { $sr.Dispose() }
}

# 설정 · 장부 · 기록 파일을 갈아 끼워 쓴다 — 설치기가 사람과 같이 쓰는 파일을 쓰는 손은 이것 하나다.
# 받는 것 — 자리 · 새 바이트 · 원래 바이트(부르는 쪽이 읽어 둔 것 · 그때 파일이 없었으면 $null) · 끼우기 전에 곁 파일을 재는 손(`$Check` —
#   곁 파일 자리를 받아 참이면 끼운다 · 안 주면 안 잰다).
# 내는 것 — @{ Did; Why }. Did — same(원래와 같아 안 썼다) · written · unlinked(썼다 — 그 파일이 다른 사용자 프로필에만 남은 이름과 하드 링크라 링크를 풀었다 ·
#   Why 가 그 이름들을 댄다 · 노란 줄은 여기서 낸다 · 부르는 쪽은 written 으로 다룬다) · raced(재는 사이 다른 프로그램이 고쳤거나 지었다 — 안 썼다) ·
#   overrun(썼는데 되읽으니 다른 글이다 — 그 사이 다른 프로그램이 썼다 · 그 글을 둔다) · refused(`$Check` 가 거절했다 — 안 썼다) ·
#   linked(그 자리가 링크다 — 안 썼다) · left(못 썼다 — Why 가 까닭과 원래 파일을 되돌렸나를 든다). 화면 줄은 부르는 쪽이 든다 — unlinked 와 못 지운
#   임시 사본 줄만 여기서 낸다. linked 는 노란 줄이다 — 사람이 둔 꼴이라 실패가 아니고, 그 자리는 그 사람이 손으로 맞춘다.
# · 곁 파일(`<자리>.paisetup-<무작위>.new`)에 다 쓴 뒤 `File.Replace` 로 끼우고 원래 파일은 곁 사본(`….old`)으로 받는다 — 쓰다 멎어도
#   반쪽 파일이 제자리에 안 남는다. 원래 파일이 없던 판은 그 자리가 아직 비었을 때만 옮겨 놓는다
# · 끼울 때마다 원래 바이트와 다시 견준다 — 재는 사이 · 기다리는 사이 다른 프로그램(그 도구 · 사람의 편집기)이 고친 글을 말없이 덮지
#   않는다. 잠깐 붙잡힌 파일(백신 · 색인 · 동기화)은 세 번까지 다시 끼운다
# · 끼우다 지면 곁 사본을 제자리로 옮기고, 못 옮기면 쥐고 있던 원래 바이트를 쓴다(곁 사본은 둔다). 곁 사본은 제자리의 파일이 우리가
#   아는 글(원래 글 · 새 글)일 때만 걷는다 — 아니면 그것이 원래 글의 하나뿐인 사본일 수 있다
# · 링크는 안 건드린다(linked) — 재분석 지점(심볼릭 링크 · 정션)은 갈아 끼우면 링크가 끊기고, 하드 링크는 갈아 끼우면 다른 이름이 기존 글을 든 채
#   갈라진다(어느 쪽이든 말없이). `Set-CodexSandboxKey` 와 같은 자다 — 링크 자리는 그 사람이 손으로 맞춘다. 하드 링크는 파워셸이 그 파일에
#   붙이는 `LinkType`(이름이 둘 이상이면 HardLink)으로 가린다
# · 하드 링크의 다른 이름이 전부 이 사용자의 프로필(`$env:USERPROFILE`) 밖이면 프로필을 옮기고 남은 흔적이라, 말하고 갈라 쓴다(unlinked) — 그 이름들은
#   옛 글을 그대로 들고 이 자리만 새 파일이 된다. 하나라도 프로필 안이거나 이름을 못 읽으면 사람이 둔 링크라 linked 다
# ⚠ **곁 사본 자리를 꼭 준다** — 안 주면 끼우기가 중간에 질 때(ERROR_UNABLE_TO_MOVE_REPLACEMENT) 원래 파일이 사라진다.
# ⚠ **원래 바이트는 메서드의 반환을 바로 받아 넘긴다** — `$x = if (…) { [IO.File]::ReadAllBytes(…) }` 처럼 파이프를 지나면 바이트 목록이
#   풀려 빈 파일은 $null(「없던 파일」)이 되고 나머지는 글자 목록이 된다.
function Write-FileSafely([string]$Path, [byte[]]$New, $Old, [scriptblock]$Check) {
  $oldB64 = if ($null -ne $Old) { [Convert]::ToBase64String([byte[]]$Old) } else { $null }
  $newB64 = [Convert]::ToBase64String($New)
  if ($null -ne $oldB64 -and $oldB64 -ceq $newB64) { return @{ Did = 'same' } }
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return @{ Did = 'linked'; Why = '그 위치가 링크(재분석 지점)라 저장하지 않음 — 덮어쓰면 링크가 끊어짐' } }
  $splitFrom = @()
  if ($item -and -not $item.PSIsContainer -and [string]$item.LinkType -ceq 'HardLink') {
    # 다른 이름이 전부 이 사용자의 프로필 밖이면(프로필을 옮기고 남은 흔적) 갈라 쓴다 — 그 이름들은 옛 글을 그대로 든다. 하나라도 프로필 안이거나
    #   이름을 못 읽으면 사람이 둔 링크로 보고 안 쓴다. `fsutil` 은 드라이브 글자 없이 같은 볼륨의 경로를 낸다
    $fullPath = [IO.Path]::GetFullPath($Path)
    $hereName = Split-Path $fullPath -NoQualifier
    $profName = (Split-Path ([IO.Path]::GetFullPath($env:USERPROFILE)) -NoQualifier).TrimEnd('\') + '\'
    $listed = $null
    try { $listed = @(& fsutil hardlink list $fullPath 2>$null | ForEach-Object { "$_".Trim() } | Where-Object { $_ }); if ($LASTEXITCODE -ne 0) { $listed = $null } } catch { $listed = $null }
    if ($null -ne $listed -and -not @($listed | Where-Object { $_ -match '[?\uFFFD]' -or -not $_.StartsWith('\') }).Count) {
      $others = @($listed | Where-Object { $_ -ine $hereName })
      if ($others.Count -and -not @($others | Where-Object { ($_.TrimEnd('\') + '\').StartsWith($profName, [StringComparison]::OrdinalIgnoreCase) }).Count) { $splitFrom = $others }
    }
    if (-not $splitFrom.Count) { return @{ Did = 'linked'; Why = '그 파일이 하드 링크라 저장하지 않음 — 덮어쓰면 다른 이름의 파일과 분리됨' } }
  }
  if ($item -and $item.PSIsContainer) { return @{ Did = 'left'; Why = '그 위치가 폴더임' } }
  $tag = "$Path.paisetup-$([guid]::NewGuid().ToString('N').Substring(0, 8))"
  $side = "$tag.new"; $bak = "$tag.old"
  $out = @{ Did = 'written' }
  if ($splitFrom.Count) { $out = @{ Did = 'unlinked'; Why = "하드 링크를 풀고 저장함 — 다른 이름($($splitFrom -join ' · '))은 옛 내용 그대로" } }
  try {
    New-Item -ItemType Directory -Path (Split-Path $Path -Parent) -Force | Out-Null
    [IO.File]::WriteAllBytes($side, $New)
    if ($Check -and -not (& $Check $side)) { return @{ Did = 'refused'; Why = '저장할 내용을 확인해 보니 의도와 다름' } }
    for ($i = 1; ; $i++) {
      $now = $null
      if (Test-Path -LiteralPath $Path -PathType Leaf) { $now = [Convert]::ToBase64String([IO.File]::ReadAllBytes($Path)) }
      if ($now -cne $oldB64) {
        return @{ Did = 'raced'; Why = $(if ($null -eq $oldB64) { '저장하는 사이 다른 프로그램이 그 위치에 파일을 만듦' } else { '확인하는 사이 다른 프로그램이 그 파일을 수정함' }) }
      }
      try {
        if ($null -eq $oldB64) { [IO.File]::Move($side, $Path) } else { [IO.File]::Replace($side, $Path, $bak) }
        break
      } catch [IO.IOException] {
        if ($i -ge 3 -or ($null -ne $oldB64 -and -not (Test-Path -LiteralPath $Path))) { throw }
        Start-Sleep -Milliseconds 300
      }
    }
    # 끼운 뒤에는 원래 글로 덮어쓰지 않는다 — 되읽은 글이 다르면 그 사이 다른 프로그램이 쓴 것이라 그 글을 둔다
    $back = try { [Convert]::ToBase64String([IO.File]::ReadAllBytes($Path)) } catch { $null }
    if ($null -ne $back -and $back -cne $newB64) { $out = @{ Did = 'overrun'; Why = '저장 후 다시 읽으니 내용이 다름 — 그 사이 다른 프로그램이 저장함' } }
  } catch {
    $why = "저장 실패 ($($_.Exception.Message))"
    if ($null -ne $oldB64 -and -not (Test-Path -LiteralPath $Path)) {
      $restored = $false
      if (Test-Path -LiteralPath $bak) { try { Move-Item -LiteralPath $bak -Destination $Path; $restored = $true } catch { } }
      if (-not $restored) { try { [IO.File]::WriteAllBytes($Path, [byte[]]$Old); $restored = $true } catch { } }
      $why += $(if ($restored) { ' — 원래 파일로 되돌림' } else { " — 원래 파일로 되돌리지 못함$(if (Test-Path -LiteralPath $bak) { " · 원래 내용은 $bak 에 있음" })" })
    }
    return @{ Did = 'left'; Why = $why }
  } finally {
    $cur = try { [Convert]::ToBase64String([IO.File]::ReadAllBytes($Path)) } catch { $null }
    $known = $null -ne $cur -and ($cur -ceq $newB64 -or $cur -ceq $oldB64)
    foreach ($f in @($side) + @(if ($known) { $bak })) {
      for ($j = 0; $j -lt 3 -and (Test-Path -LiteralPath $f); $j++) {
        if ($j) { Start-Sleep -Milliseconds 300 }
        Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue
      }
      if (Test-Path -LiteralPath $f) { Write-Host "  ! 임시 사본이 남아 있음 — 원본 내용이 그대로 들어 있으니 직접 지우세요: $f" -ForegroundColor Yellow }
    }
  }
  if ($out.Did -ceq 'unlinked') { Write-Host "  ! $Path — $($out.Why)" -ForegroundColor Yellow }
  return $out
}

# 홈 설정 씨앗을 읽는다 — 짐에 실린 `vdi-home-settings.json`(claude-config 의 그 파일을 뽑은 것). 받는 것: 자리. 내는 것 — @{ Obj = <맨 위 표 ·
#   못 읽었으면 $null>; Why = <못 읽은 까닭> }. 「Claude 홈 설정」이 그 파일이 없을 때 이것으로 짓고, 기능 스위치(`$Features`)가 그 `env` 를 읽는다.
function Read-HomeSeed([string]$Path) {
  if (-not $Path -or -not (Test-Path -LiteralPath $Path -PathType Leaf)) { return @{ Obj = $null; Why = "씨앗 없음 ($Path)" } }
  $o = $null
  try { $o = [IO.File]::ReadAllText($Path) | ConvertFrom-Json } catch { return @{ Obj = $null; Why = "씨앗을 JSON 으로 읽지 못함 ($Path)" } }
  if ($o -isnot [System.Management.Automation.PSCustomObject]) { return @{ Obj = $null; Why = "씨앗의 최상위가 객체가 아님 ($Path)" } }
  return @{ Obj = $o; Why = '' }
}

# 씨앗의 `env` 를 기능 스위치 표(이름 → 글)로 낸다 — 못 읽은 씨앗은 $null 이다(빈 표가 아니다 — 빈 표면 장부가 우리 스위치를 다 걷는다).
#   글이 아닌 값은 그 JSON 글로 옮긴다(env 의 값은 글이다).
function Get-SeedSwitches($Seed) {
  if (-not $Seed -or -not $Seed.Obj) { return $null }
  $out = [ordered]@{}
  $e = $Seed.Obj.PSObject.Properties['env']
  if ($e -and $e.Value -is [System.Management.Automation.PSCustomObject]) {
    foreach ($p in $e.Value.PSObject.Properties) { $out[$p.Name] = $(if ($p.Value -is [string]) { $p.Value } else { [string]($p.Value | ConvertTo-Json -Compress) }) }
  }
  return $out
}

# 설정 저장소를 받는 자리 — 주소의 끝 이름을 `$configRepoRoot` 아래에 붙여 낸다. 「설정 저장소」 걸음이 clone 하는 자리이자, 씨앗
#   칸이 그 저장소가 홈으로 미는 자리를 찾는 자리다 — 자리를 짓는 자를 한 벌로 둔다(「준비」의 「설정 저장소의 주소와 자리」).
function Get-ConfigRepoDir([string]$Url) {
  return (Join-Path $configRepoRoot ([IO.Path]::GetFileNameWithoutExtension($Url)))
}

# 두 git 주소가 같은 저장소를 가리키나 — 받을 자리는 주소 끝 이름으로만 서서(`Get-ConfigRepoDir`), 주인만 다른 주소(포크)도 같은 폴더로
#   간다. 그 폴더의 origin 이 칸의 주소와 다른지를 이것으로 가른다.
# 받는 것 — 주소 둘. 내는 것 — 같으면 참. 꼴만 다른 같은 주소는 같다고 본다: 자격 부분 · 끝의 `/` · `.git` · 대소문자 ·
#   `git@호스트:경로` 와 `https://호스트/경로`.
# ⚠ **대소문자를 안 가린다** — GitHub 는 경로의 대소문자를 안 가려, 가리면 대소문자만 다르게 친 주소 하나에 사람의 폴더가 옆으로
#   옮겨진다. 대소문자만 다른 두 저장소를 같다고 보는 쪽은 호환 형식으로 당기기만 해 아무것도 안 잃는다.
function Test-SameRepoUrl([string]$A, [string]$B) {
  $key = {
    param([string]$u)
    $u = ($u.Trim() -replace $UrlCredential, '').Replace('\', '/')   # 이 PC 의 bare 폴더는 `\` 로도 온다
    if ($u -match '^[^/:@\s]+@([^:/\s]+):(.+)$') { $u = "$($Matches[1])/$($Matches[2])" }   # git@호스트:경로
    elseif ($u -match '^[a-z][a-z0-9+.-]*://([^/]+)/(.+)$') { $u = "$($Matches[1])/$($Matches[2])" }
    return ($u.TrimEnd('/') -replace '\.git$', '').TrimEnd('/')
  }
  return ((& $key $A) -eq (& $key $B))
}

# 받아 둔 저장소의 당김이 졌을 때, 빨리감기를 막는 파일이 다 DRM 이 감싼 사본이면 백업하고 커밋본으로 되돌린다 — 회사 PC 의 DRM 은
#   작업 트리의 오피스 · PDF 를 감싸 바이트를 바꾸고, git 은 그것을 손질로 읽어 원격이 그 파일을 바꾸거나 지우는 당김을 날마다 멈춘다.
#   그러면 그 PC 는 설정 저장소의 기존 설치본(형제 목록 · 규범 · 룰)에 묶인다.
#   받는 것 — 저장소 · Git Bash. 내는 것 — @{ Code; Lines }. Code 는 몸통의 끝 값이다 — 0 다 되돌렸거나 막는 것이 없다 · 1 감싼 사본이
#   아닌 막는 파일이 있어 아무것도 안 건드렸다 · 2 못 쟀다 · 몸통을 못 불렀으면 $null 이나 -1. Lines 는 몸통이 낸 줄(되돌린 파일과 그 백업
#   자리, 안 되돌린 까닭)이다. 당기지는 않는다 — 부른 쪽이 다시 당긴다.
# 판정 · 백업 · 되돌리기는 홈 씨앗의 세션 훅 몸통(`--clear-drm`)이 든다 — 배포(deploy.ps1)의 형제 당김도 같은 자리를 불러, 두 당김이
#   같은 파일을 같은 까닭으로 되돌린다. 받아 둔 저장소의 몸통이 아니라 씨앗의 몸통을 부른다 — 막힌 저장소는 기존 설치본이라 그 갈래를 모를 수 있다.
# 병합할 커밋은 그 갈래가 따르는 원격 갈래의 끝이다 — 바로 앞의 `pull` 이 그 끝까지 받아 놓았다.
# ⚠ 원격 갈래 이름(`@{u}`)을 몸통에 그대로 넘기지 않는다 — 윈도 프로세스가 Git Bash 를 부르면 MSYS 가 인자의 중괄호를 펼쳐 `@u` 가
#   된다. git 에 물어 sha 로 풀어 넘긴다.
# ⚠ 몸통의 말은 `2>&1` 로 받아 줄마다 글로 바꾼다(`"$_"`) — 오류 레코드를 파일로 그대로 돌리면 stderr 가 「위치 …」 · 「+ CategoryInfo …」
#   장식과 함께 적혀 까닭 한 줄이 묻힌다.
function Clear-RepoDrmWrapped([string]$Repo, [string]$Bash) {
  $body = Join-Path $ConfigSeedHome '.claude\hooks\session-start-body.sh'
  if (-not $Bash -or -not (Test-Path -LiteralPath $body -PathType Leaf)) { return @{ Code = $null; Lines = @() } }
  $to = "$(@(Get-Quiet 'git' @('-C', $Repo, 'rev-parse', '-q', '--verify', '@{u}^{commit}'))[0])".Trim()
  if ($to -cnotmatch '^[0-9a-f]{40}([0-9a-f]{24})?$') { return @{ Code = $null; Lines = @('추적하는 원격 브랜치의 커밋을 읽지 못함') } }
  try {
    $lines = @(& { $ErrorActionPreference = 'Continue'; & $Bash ($body -replace '\\', '/') --clear-drm ($Repo -replace '\\', '/') $to 2>&1 } |
               ForEach-Object { "$_" -replace $UrlCredential, '***@' } | Where-Object { $_.Trim() })
    return @{ Code = $LASTEXITCODE; Lines = $lines }
  } catch { return @{ Code = -1; Lines = @("훅 본체를 실행하지 못함: $(Say-Why $_)") } }
}

# JSON 을 두 칸 들여쓰기 · `"키": 값` 꼴로 쓴다 — 씨앗 저장소 설정과 같은 꼴이다. ASCII 밖의 글자(한글 등)는 그대로 두고 따옴표 · 역슬래시 ·
#   제어 문자만 이스케이프한다. 윈도 PowerShell 5.1 의 `ConvertTo-Json` 은 ASCII 밖의 글자와 `<>&'` 를 \uXXXX 로 바꾸고 들여쓰기를 제 꼴로
#   흩어, 사람이 쓴 설정의 글자가 안 읽히고 바뀐 줄이 는다. 받는 값은 `ConvertFrom-Json` 이 낸 꼴(표 · 목록 · 글 · 수 · 참거짓 · 빈 값)이다.
#   ⚠ `ConvertFrom-Json` 은 `"\/Date(…)\/"` 꼴의 글을 날짜로 바꾸고, 날짜는 아래 값 갈래가 따옴표 없이 써 JSON 이 깨진다 — 부르는 쪽이
#   쓰기 전에 엄격하게 되읽는다(`Merge-RepoSettings`).
function ConvertTo-PlainJson($Value, [string]$Pad = '') {
  if ($null -eq $Value) { return 'null' }
  if ($Value -is [bool]) { if ($Value) { return 'true' } else { return 'false' } }
  if ($Value -is [string]) {
    $sb = New-Object Text.StringBuilder
    [void]$sb.Append('"')
    foreach ($ch in $Value.ToCharArray()) {
      $code = [int]$ch
      if ($ch -eq '"') { [void]$sb.Append('\"') }
      elseif ($ch -eq '\') { [void]$sb.Append('\\') }
      elseif ($code -eq 10) { [void]$sb.Append('\n') }
      elseif ($code -eq 13) { [void]$sb.Append('\r') }
      elseif ($code -eq 9) { [void]$sb.Append('\t') }
      elseif ($code -lt 32) { [void]$sb.Append(('\u{0:x4}' -f $code)) }
      else { [void]$sb.Append($ch) }
    }
    [void]$sb.Append('"')
    return $sb.ToString()
  }
  if ($Value -is [ValueType]) { return [Convert]::ToString($Value, [Globalization.CultureInfo]::InvariantCulture) }
  $in = $Pad + '  '
  if ($Value -is [System.Collections.IList]) {
    if (-not $Value.Count) { return '[]' }
    $items = foreach ($e in $Value) { $in + (ConvertTo-PlainJson $e $in) }
    return "[`n" + (@($items) -join ",`n") + "`n$Pad]"
  }
  $props = @($Value.PSObject.Properties)
  if (-not $props.Count) { return '{}' }
  $items = foreach ($p in $props) { $in + (ConvertTo-PlainJson $p.Name) + ': ' + (ConvertTo-PlainJson $p.Value $in) }
  return "{`n" + (@($items) -join ",`n") + "`n$Pad}"
}

# 걷은 우리 훅의 등록 — 배포가 한때 저장소 설정(`.claude/settings.json`)에 뿌렸고 지금 씨앗은 그 훅을 안 거는 명령 글이다. 훅 파일은 저장소에 남아 있고
#   우리 표지를 단 적이 없는 것도 있어, 우리 것인지는 이 글로만 가른다 — 글이 한 자라도 다르면 사람의 등록이다.
# 씨앗에서 훅의 등록을 걷으면 그 훅이 쓴 글을 다 여기 더한다 — 배포본 검사(claude-config `scripts/check-dist-hook-handoff.ps1`)가 그 파일의 이력과
#   견준다. 씨앗이 아직 거는 훅의 옛 꼴은 넣지 않는다 — 지우기만 하는 판(`-RetiredOnly`)이 그 훅을 꺼 버린다.
function Get-RetiredHookCmds {
  @('. "$CLAUDE_PROJECT_DIR/.claude/hooks/gate-bypass-ask.sh"'
    '"$CLAUDE_PROJECT_DIR/.claude/hooks/gate-bypass-ask.sh"'
    '"$CLAUDE_PROJECT_DIR/.claude/hooks/bash-backslash-deny.sh"'
    '"$CLAUDE_PROJECT_DIR/.claude/hooks/utf8-bom.sh"'
    '$CLAUDE_PROJECT_DIR/.claude/hooks/utf8-bom.sh')
}

# 저장소 설정(`.claude/settings.json`)에서 우리 항목만 홈 씨앗의 지금 판으로 맞춘다( 「저장소 설정」). 그 파일은 사람이 많이
#   고친다 — 우리 항목 밖의 키 · 값 · 훅은 안 건드린다:
#   · 엄격한 JSON 만 고친다 — Claude Code 는 엄격하지 않은 파일(작은따옴표 · 앞의 0 · 꼬리 쉼표 · 주석)을 통째로 안 읽는데, PowerShell 5.1 의
#     `ConvertFrom-Json` 은 그것을 받아들인다. 고쳐 쓰면 그동안 안 돌던 사람의 설정(권한 등)이 살아난다. 쓸 글도 엄격하게 되읽는다 —
#     `ConvertTo-PlainJson` 이 옮기지 못하는 값(날짜로 읽힌 글)이 있으면 안 쓴다
#   · 키는 대소문자를 가린다(Claude Code 와 같다). 우리가 읽거나 더하는 키(`hooks` · `env` · 씨앗의 이벤트)와 대소문자만 다른 키가 있으면
#     안 고친다 — PowerShell 의 표는 그 둘을 한 이름으로 다뤄 엉뚱한 키에 쓴다. 한 표에 대소문자만 다른 두 키가 함께 서면(`hooks` 와 `Hooks`)
#     PowerShell 5.1 의 `ConvertFrom-Json` 이 던져 못 고친다 — 그 말이 두 키 이름을 댄다. `env` 안의 키만은 대소문자를 안 가린다 — 윈도의
#     환경 변수 이름이 그렇다(사람의 `pythonutf8` 은 같은 변수다)
#   · 우리 항목 — 훅 명령 객체의 명령이 홈 씨앗 저장소 설정의 등록 명령이나 걷은 우리 훅의 등록(`Get-RetiredHookCmds`)과 글이 같은 것, 또는 앞의
#     점(`. `) · 따옴표를 벗기면
#     `$CLAUDE_PROJECT_DIR/.claude/hooks/<이름>` 이고 그 이름이 홈 씨앗이 싣는 훅(`<씨앗>/.claude/hooks/` 의 파일)이거나 · 저장소에 그 파일이 없거나(걷은 우리 훅의 남은 등록 — Dropped 에 댄다) · 저장소의
#     그 파일이 우리 표지를 든 것. 그 파일이 있고 표지가 없으면 그 사람의 훅이라 말없이 둔다. 이름에 경로에 못 쓰는 글자가
#     들면 파일일 수 없어 우리 것이 아니다
#   · 우리 명령 객체를 제 묶음에서 걷고 — 우리 것을 걷어 비게 된 묶음과 이벤트만 걷는다(사람의 훅이 같은 묶음에 있을 수 있다) — 씨앗의
#     등록을 그 이벤트 끝에 더한다. 그래서 씨앗의 등록이 하나씩만 선다
#   · `env` — 씨앗이 든 키가 없을 때만 더한다. 사람이 정한 값은 안 덮는다( 의 규칙). `env` 가 없으면 맨 앞에 둔다(씨앗의 차례)
#   · `permissions` 와 그 밖의 키는 안 본다 — 우리 것과 사람 것을 가를 길이 없다
# 쓸 글은 위 꼴(`ConvertTo-PlainJson`)로 다시 짓고, 원래 파일의 줄끝 · BOM 을 따른다. 뜻이 안 바뀌면(맞춘 뒤의 글과 맞추기 전 글을 같은 꼴로
#   지어 견준다) 안 쓴다.
# `-RetiredOnly` — 걷은 우리 훅의 등록만 걷는다. 씨앗을 안 읽고 아무것도 더하지 않는다.
# 내는 것 — @{ Ok; Changed; Bytes; Why; Fix; Dropped }. Dropped 는 걷은 우리 훅의 등록 가운데 지운 것의 훅 이름이다. 못 고치면 Ok 가 거짓이고 안 쓴다 — Why · Fix 가 그 까닭과 길이다
function Merge-RepoSettings([string]$Path, [string]$SeedPath, [string]$Repo, [string]$SeedHooks, [switch]$RetiredOnly) {
  $res = @{ Ok = $false; Changed = $false; Bytes = $null; Why = ''; Fix = ''; Dropped = @() }
  $jsonFix = '그 파일을 엄격한 JSON 으로 바로잡은 뒤(편집기가 문법 오류 자리를 짚는다) 설치를 다시 누른다 — 그 사이 그 파일은 그대로다'
  # 엄격한 JSON 인데 꼴이 다른 것 — 편집기는 짚을 오류가 없다
  $shapeFix = '그 자리를 Claude Code 설정의 꼴(맨 위 · hooks · env 는 표, hooks 의 이벤트는 목록)로 바로잡은 뒤 설치를 다시 누른다 — 그 사이 그 파일은 그대로다'
  $refuse = { param([string]$why, [string]$fix)
    $res.Why = "저장소 설정(.claude/settings.json)을 $why 안 고쳤다"
    $res.Fix = if ($fix) { $fix } else { $jsonFix }
    $res }
  # 엄격한 JSON 인가 — 참 · 거짓, 잴 자가 없으면 빈 값. 윈도 런타임의 `JsonValue` 가 엄격하다(PowerShell 5.1 에서 작은따옴표 · 앞의
  #   0 · 꼬리 쉼표 · 주석을 거절하고, 범위 밖의 수에는 던진다 — 던지면 거짓이다)
  $strict = { param([string]$t)
    $jv = $null
    try { $jv = [Windows.Data.Json.JsonValue, Windows.Data.Json, ContentType = WindowsRuntime] } catch { }
    if (-not $jv) { return $null }
    try { $v = $null; return [bool]$jv::TryParse($t, [ref]$v) } catch { return $false } }
  $propOf = { param($o, [string]$k) @($o.PSObject.Properties | Where-Object { $_.Name -ceq $k }) | Select-Object -First 1 }
  $twinOf = { param($o, [string]$k) @($o.PSObject.Properties | Where-Object { $_.Name -ieq $k -and $_.Name -cne $k } | ForEach-Object { $_.Name }) | Select-Object -First 1 }
  $caseFix = { param([string]$k) "그 키를 $k 로 바로잡거나 지운 뒤 설치를 다시 누른다 — Claude Code 는 대소문자가 다른 키를 안 읽는다" }
  $pso = [System.Management.Automation.PSCustomObject]
  $bytes = [IO.File]::ReadAllBytes($Path)
  $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF
  $skip = if ($bom) { 3 } else { 0 }
  $raw = (New-Object Text.UTF8Encoding($false)).GetString($bytes, $skip, $bytes.Length - $skip)
  $nl = if ($raw.Contains("`r`n")) { "`r`n" } else { "`n" }
  $isStrict = & $strict $raw
  if ($null -eq $isStrict) { return (& $refuse '이 PowerShell 에서 엄격한 JSON 으로 잴 자(Windows.Data.Json)가 없어' '설치 창(Windows PowerShell 5.1)으로 설치를 다시 누른다 — 같으면 이 줄을 그대로 보낸다') }
  if (-not $isStrict) { return (& $refuse '엄격한 JSON 으로 못 읽어(Claude Code 도 그 파일을 통째로 안 읽는다)') }
  $obj = $null
  # 엄격한 JSON 을 PowerShell 5.1 이 못 읽는 자리는 한 표에 대소문자만 다른 두 키다 — 그 말에 두 키 이름이 든다
  try { $obj = $raw | ConvertFrom-Json -ErrorAction Stop }
  catch {
    $msg = ([string]$_.Exception.Message -replace '\s+', ' ').Trim()
    return (& $refuse "PowerShell 5.1 이 못 읽어($msg)" '그 말이 댄 두 키 가운데 하나를 지우거나 이름을 바로잡은 뒤 설치를 다시 누른다(Claude Code 는 대소문자가 다른 두 키를 따로 읽는다) — 다른 말이면 이 줄을 그대로 보낸다')
  }
  if ($obj -isnot $pso) { return (& $refuse '맨 위가 표가 아니라' $shapeFix) }
  foreach ($k in @('hooks', 'env')) { $tw = & $twinOf $obj $k; if ($tw) { return (& $refuse "키 $tw 가 우리 키 $k 와 대소문자만 달라" (& $caseFix $k)) } }
  $hooksProp = & $propOf $obj 'hooks'
  if ($hooksProp -and $hooksProp.Value -isnot $pso) { return (& $refuse 'hooks 가 표가 아니라' $shapeFix) }
  $seedObj = if ($RetiredOnly) { [pscustomobject]@{} } else { [IO.File]::ReadAllText($SeedPath) | ConvertFrom-Json }
  $retired = @(Get-RetiredHookCmds)
  if ($hooksProp) {
    foreach ($sev in @($seedObj.hooks.PSObject.Properties)) { $tw = & $twinOf $hooksProp.Value $sev.Name; if ($tw) { return (& $refuse "hooks.$tw 가 이벤트 $($sev.Name) 와 대소문자만 달라" (& $caseFix $sev.Name)) } }
    foreach ($ev in @($hooksProp.Value.PSObject.Properties)) { if ($ev.Value -isnot [System.Collections.IList]) { return (& $refuse "hooks.$($ev.Name) 가 목록이 아니라" $shapeFix) } }
  }
  $envProp = & $propOf $obj 'env'
  if ($envProp -and $envProp.Value -isnot $pso) { return (& $refuse 'env 가 표가 아니라' $shapeFix) }
  $before = ConvertTo-PlainJson $obj
  $shipped = if ($RetiredOnly) { @() } else { @(Get-ChildItem -LiteralPath $SeedHooks -File -ErrorAction SilentlyContinue | ForEach-Object { $_.Name }) }
  # 씨앗이 등록한 명령 — 글이 같으면 꼴을 안 묻고 우리 것이다. 지금 판의 꼴을 씨앗 파일 하나가 들어, 씨앗이 등록 꼴을 바꿔도 이미 지금
  #   판인 등록을 사람 것으로 두고 씨앗의 것을 또 더하지 않는다
  $seedCmds = @(foreach ($sev in @($seedObj.hooks.PSObject.Properties)) { foreach ($sg in @($sev.Value)) { foreach ($sh in @($sg.hooks)) { if ($sh.command) { [string]$sh.command } } } })
  # 우리 꼴의 명령이면 훅 이름, 아니면 빈 글 — 기존 설치본의 등록을 알아보는 자다. 앞의 점(`. `)도 벗긴다 — 셔뱅의 둘째 sh 를 안 세우려고 점으로
  #   읽게 한 우리 등록 꼴이라, 씨앗이 다른 꼴로 옮기면 남은 점 꼴 등록이 기존 설치본이 된다
  $nameOf = { param($cmd)
    $c = ([string]$cmd).Trim()
    if ($c -match '^\.\s+(\S.*)$') { $c = $Matches[1] }
    if ($c.Length -ge 2 -and (($c[0] -eq '"' -and $c[-1] -eq '"') -or ($c[0] -eq "'" -and $c[-1] -eq "'"))) { $c = $c.Substring(1, $c.Length - 2) }
    if ($c -match '^\$CLAUDE_PROJECT_DIR/\.claude/hooks/([^/\\\s"'']+)$' -and $Matches[1].IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -lt 0) { $Matches[1] } else { '' } }
  # 걷기 — 이벤트마다 우리 명령 객체를 걷고, 우리 것을 걷어 비게 된 묶음은 뺀다. 우리 것을 걷은 이벤트를 적어 둔다(비면 뒤에서 뺀다)
  $touched = @()
  if ($hooksProp) {
    foreach ($ev in @($hooksProp.Value.PSObject.Properties)) {
      $keep = @(); $removed = $false
      foreach ($grp in @($ev.Value)) {
        $hp = if ($grp -is $pso) { & $propOf $grp 'hooks' } else { $null }
        if ($hp -and $hp.Value -is [System.Collections.IList]) {
          $rest = @()
          foreach ($h in @($hp.Value)) {
            $cp = if ($h -is $pso) { & $propOf $h 'command' } else { $null }
            if ($cp -and $seedCmds -ccontains [string]$cp.Value) { $removed = $true; continue }
            $n = if ($cp) { & $nameOf $cp.Value } else { '' }
            if ($cp -and $retired -ccontains [string]$cp.Value) {
              $removed = $true
              if ($res.Dropped -notcontains $n) { $res.Dropped += $n }
              continue
            }
            if ($n -and -not $RetiredOnly) {
              $file = Join-Path $Repo ".claude\hooks\$n"
              $gone = -not (Test-Path -LiteralPath $file -PathType Leaf)
              if (($shipped -contains $n) -or $gone -or (Test-OurMark $file ".claude/hooks/$n")) {
                $removed = $true
                if ($gone -and $shipped -notcontains $n -and $res.Dropped -notcontains $n) { $res.Dropped += $n }
                continue
              }
            }
            $rest += , $h
          }
          if ($rest.Count -lt @($hp.Value).Count) {
            if (-not $rest.Count) { continue }
            $hp.Value = $rest
          }
        }
        $keep += , $grp
      }
      $ev.Value = $keep
      if ($removed) { $touched += $ev.Name }
    }
  }
  # 더하기 — 씨앗의 등록을 그 이벤트 끝에(없으면 이벤트를 hooks 끝에) 더한다
  if ($seedObj.hooks) {
    if (-not $hooksProp) { $obj | Add-Member -NotePropertyName 'hooks' -NotePropertyValue ([pscustomobject]@{}); $hooksProp = & $propOf $obj 'hooks' }
    foreach ($sev in @($seedObj.hooks.PSObject.Properties)) {
      $cur = & $propOf $hooksProp.Value $sev.Name
      if ($cur) { $cur.Value = @(@($cur.Value) + @($sev.Value)) }
      else { $hooksProp.Value | Add-Member -NotePropertyName $sev.Name -NotePropertyValue @($sev.Value) }
    }
  }
  # 우리 것을 걷어 빈 이벤트는 뺀다 — 원래 빈 이벤트는 사람 것이라 둔다
  foreach ($name in $touched) {
    $cur = & $propOf $hooksProp.Value $name
    if ($cur -and -not @($cur.Value).Count) { $hooksProp.Value.PSObject.Properties.Remove($name) }
  }
  # env — 씨앗의 키가 없을 때만 더한다
  if ($seedObj.env) {
    if (-not $envProp) {
      $front = [pscustomobject]@{}
      $front | Add-Member -NotePropertyName 'env' -NotePropertyValue ([pscustomobject]@{})
      foreach ($p in @($obj.PSObject.Properties)) { $front | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value }
      $obj = $front; $envProp = & $propOf $obj 'env'
    }
    foreach ($sp in @($seedObj.env.PSObject.Properties)) {
      if (-not $envProp.Value.PSObject.Properties[$sp.Name]) { $envProp.Value | Add-Member -NotePropertyName $sp.Name -NotePropertyValue $sp.Value }
    }
  }
  $after = ConvertTo-PlainJson $obj
  if ($after -ceq $before) { $res.Ok = $true; return $res }
  if (-not (& $strict $after)) { return (& $refuse '맞춘 글이 엄격한 JSON 으로 안 읽혀(그 파일의 어느 값을 설치기가 그대로 못 옮긴다)' '설치를 다시 누른다 — 같으면 이 줄을 그대로 보낸다') }
  $res.Ok = $true
  $res.Changed = $true
  $body = (New-Object Text.UTF8Encoding($false)).GetBytes((($after + "`n") -replace "`n", $nl))
  $res.Bytes = if ($bom) { [byte[]](@([byte]0xEF, [byte]0xBB, [byte]0xBF) + @($body)) } else { $body }
  return $res
}

# 우리 파일인가 — 머리 12 줄 안의 주석 줄(`#` · `//`)이 우리 표지 문구로 그 파일의 원본 좌표를 대나( 「우리 표지」).
#   문구는 둘이다: 「진본은|원본은 claude-config/<저장소 상대 경로> 다」 · 「(진본: claude-config/<저장소 상대 경로>)」. 배포가 뿌린 우리
#   파일의 머리말이 이 꼴이다. 문구로 좁힌다 — 주석이나 코드 줄에서 그 경로를 부르기만 하는 사람의 감싸개는 우리 것이 아니다.
#   못 읽으면 거짓이다.
function Test-OurMark([string]$Path, [string]$Rel) {
  $at = [regex]::Escape('claude-config/' + ($Rel -replace '\\', '/'))
  $mark = '^\s*(#|//).*(?:(?:진본|원본)은 ' + $at + ' 다|\(진본: ' + $at + '\))'
  try {
    foreach ($ln in @(Get-Content -LiteralPath $Path -TotalCount 12 -Encoding UTF8 -ErrorAction Stop)) {
      if ($ln -match $mark) { return $true }
    }
  } catch { }
  return $false
}

# 받은 저장소의 세션 훅을 가른다 — 우리 것인가 · 저장소의 꼴 · 이 설치기와 같은 세대인가. 「설정 저장소」 걸음이 넘기기 전에, 작업 루트
#   훑기가 갈기 전에 묻는다. 이 설치기의 세대는 홈의 규범 · 룰 · 에이전트 · 훅 놓기를 손(`tool-homes.py`)에 맡긴다.
#   그보다 기존 설치기 세대의 우리 훅 · 몸통 · 배포는 그것을 제 사본으로 붓는다 — 넘기면 「도구별 홈」 걸음이 손으로 놓은 것이 덮이고 끝 검증의 손 줄이
#   빨개진다.
# 가르는 글자는 그 `--install` 이 실제로 돌릴 것의 글이다:
#   · 우리 것인가 — 훅의 머리말 주석이 우리 표지 문구를 대나(`Test-OurMark`). 아니면 그 사람의 훅이라 가르지 않는다 — 붙인 저장소의 훅은
#     누구 것이든 부른다
#   · 꼴(안 쓸 자리를 가른다) — 몸통(`session-start-body.sh`)을 곁에 들거나 뿌리에 `deploy.ps1` · `deploy.repofiles.conf` 를 든 저장소는
#     설정 저장소 꼴이다(claude-config 클론 · 씨앗을 떠 만든 저장소 · 그 밖에 제 배포를 든 저장소). 둘은 배포가 형제에 미는 묶음에 없어
#     형제에는 안 선다. 그 밖은 형제 꼴이고, 거기 든 우리 파일은 배포가 형제에 미는 묶음(`deploy.repofiles.conf`)이다
#   · 세대 — 훅이 몸통으로 넘기는 문지기인가(그 이름이 없으면 그 파일이 곧 몸통인 기존 설치기 세대다) · 곁의 몸통이 손을 부르나 · 제 설정 저장소면
#     그 `deploy.ps1` 이 손을 부르나. 제 설정 저장소는 찾는 자(`claude-config-path.sh`)의 지문 — 뿌리의 `deploy.ps1` 과 `memory/` — 이고, 몸통이
#     `deploy.ps1` 을 부르는 것은 그때뿐이라 지문이 없는 저장소의 `deploy.ps1`(팀의 배포 스크립트 등)은 세대를 안 가른다. 손의 이름이 없으면
#     기존 설치기 세대다
# 내는 것 — 훅이 없으면 `$null`. 있으면 @{ Repo; Ours; Shape(sibling | config); Current; Why; Fix; Refreshed; Overwrote; Edited; Kept;
#   SettingsNote; Dropped; Blocked }:
#   Fix — 손으로 고치는 길 한 줄. 설정 저장소 꼴만 여기서 짓고, 형제 꼴은 갈기(`Invoke-HookRefresh`)나 작업 루트 훑기가 그 결과대로 짓는다
#   그 밖은 비어 나온다. 갈기와 넘길 자리를 고르는 줄이 채운다 — 쓴 파일 · 그 가운데 덮은 파일 · 우리 항목만 고친 파일 · 우리 표지가 없어 둔
#     파일 · 저장소 설정을 못 고친 까닭 · 저장소 설정에서 지운, 걷은 우리 훅의 등록 · 설정 저장소 때문에 못 넘기는 까닭
function Get-SessionHookGen([string]$Repo) {
  $hooks = Join-Path $Repo '.claude\hooks'
  $hook = Join-Path $hooks 'session-start.sh'
  if (-not (Test-Path -LiteralPath $hook -PathType Leaf)) { return $null }
  $r = @{ Repo = $Repo; Ours = $false; Shape = 'sibling'; Current = $true; Why = ''; Fix = ''; Refreshed = @(); Overwrote = @(); Edited = @(); Kept = @()
          SettingsNote = ''; Dropped = @(); Blocked = '' }
  # 훅을 못 읽으면 표지도 못 읽어 그 사람의 훅으로 본다(계약대로 부른다)
  if (-not (Test-OurMark $hook '.claude/hooks/session-start.sh')) { return $r }
  $r.Ours = $true
  # 못 읽은 몸통 · 배포는 빈 글로 본다 — 손을 부르는지 모르니 안 넘긴다
  $read = { param([string]$p) try { [IO.File]::ReadAllText($p) } catch { '' } }
  $body = Join-Path $hooks 'session-start-body.sh'
  $deploy = Join-Path $Repo 'deploy.ps1'
  $hasBody = Test-Path -LiteralPath $body -PathType Leaf
  $hasDeploy = Test-Path -LiteralPath $deploy -PathType Leaf
  $ownRoot = $hasDeploy -and (Test-Path -LiteralPath (Join-Path $Repo 'memory') -PathType Container)
  if ($hasBody -or $hasDeploy -or (Test-Path -LiteralPath (Join-Path $Repo 'deploy.repofiles.conf') -PathType Leaf)) { $r.Shape = 'config' }
  if (-not (& $read $hook).Contains('session-start-body.sh')) {
    $r.Current = $false
    $r.Why = '몸통을 제 안에 든 옛 판 훅이다 — 넘기면 「도구별 홈」이 손으로 놓은 규범 · 룰을 제 사본으로 덮는다'
  } elseif ($hasBody -and -not (& $read $body).Contains('tool-homes.py')) {
    $r.Current = $false
    $r.Why = '곁의 몸통(session-start-body.sh)이 손(tool-homes.py)을 안 부르는 옛 판이다 — 넘기면 「도구별 홈」이 손으로 놓은 것을 제 손으로 덮는다'
  } elseif ($ownRoot -and -not (& $read $deploy).Contains('tool-homes.py')) {
    $r.Current = $false
    $r.Why = '이 저장소의 deploy.ps1 이 손(tool-homes.py)을 안 부르는 옛 판이다 — 넘기면 몸통이 그것을 불러 「도구별 홈」이 손으로 놓은 것을 덮는다'
  }
  if ($r.Current) { return $r }
  if ($r.Shape -eq 'config') {
    $r.Fix = "설정 저장소 꼴이라 설치기가 안 고친다 — 원본에서 받은 저장소면 당기고(git pull), 씨앗으로 만든 저장소면 $ConfigSeedHome 의 지금 판으로 손수 올린다 · 그 훅을 안 쓰면 그 파일과 .claude/settings.json 의 SessionStart 줄을 함께 걷는다"
  }
  return $r
}

# 저장소 안의 자리까지 가는 길에 저장소 밖으로 이어진 갈래(정션 · 링크 폴더)가 있나 — 있으면 그 갈래의 자리를 내고, 없으면 빈 글.
#   갈래의 끝을 못 풀어도 그 자리를 낸다(안 쓴다). 그 갈래를 지나 쓰면 새 파일이 저장소 밖에 앉는다.
function Get-OutsideHop([string]$Root, [string]$Path) {
  $parts = @($Path.Substring($Root.Length).TrimStart('\') -split '\\')
  $cur = $Root
  for ($i = 0; $i -lt $parts.Count - 1; $i++) {
    $cur = Join-Path $cur $parts[$i]
    $it = Get-Item -LiteralPath $cur -Force -ErrorAction SilentlyContinue
    if (-not $it) { break }
    if (-not ($it.Attributes -band [IO.FileAttributes]::ReparsePoint)) { continue }
    $tg = [string](@($it.Target) | Select-Object -First 1)
    if (-not $tg) { return $cur }
    if (-not [IO.Path]::IsPathRooted($tg)) { $tg = Join-Path (Split-Path $cur -Parent) $tg }
    $full = [IO.Path]::GetFullPath($tg).TrimEnd('\')
    if (-not ($full -ieq $Root -or $full.StartsWith("$Root\", [StringComparison]::OrdinalIgnoreCase))) { return $cur }
  }
  return ''
}

# 형제 꼴 저장소에 든 우리 파일을 홈 씨앗의 지금 판으로 간다. 묶음은 씨앗의 `deploy.repofiles.conf` — 배포가
#   형제에 미는 것과 같은 목록이고, 씨앗과 바이트가 다른 것만 덮는다. 묶음 밖의 파일은 안 건드린다 — 배포도 덮어쓰기만 한다.
# git 은 읽기만 한다 — 커밋 · 스테이징 · 되돌리기를 안 한다. 바뀐 파일은 작업 나무에 남고 그 사람이 보고 커밋한다.
# 안 쓰는 자리 — 아래 하나라도 걸리면 아무것도 안 쓴다(읽다 진 것도 같다). 까닭(Why)과 그 까닭에 맞는 고치는 길(Fix)을 함께 낸다:
#   · git 저장소가 아닌 폴더 — 고치는 길은 비어 나온다(설치가 가리킬 길이 없다)
#   · 저장소 밖으로 이어진 갈래를 지나는 자리(`Get-OutsideHop`) — 그 갈래를 걷는다
#   ⚠ 덮을 파일의 작업 나무가 git 인덱스의 것과 다르다 — `git hash-object --path` 가 그 자리의 걸러짐(줄끝 등)을 입혀 지은 값이 인덱스의
#     값과 같아야 덮는다. 상태(`status`)로 묻지 않는다 — 건너뛰기 · 안 바뀐 셈 표시(skip-worktree · assume-unchanged)가 서면 바뀐 파일도
#     깨끗하게 나와, 덮은 손질을 되돌릴 길이 없다. 고치는 길은 셋으로 갈린다: 커밋 안 한 손질(커밋 · stash) · 표시 아래 손질(표시를 걷고
#     커밋 · stash — 표시가 서 있으면 둘 다 그 손질을 못 본다) · git 밖의 파일(지우거나 옮긴다 — 무시된 파일에 「커밋」은 안 맞는다)
#   · 표시 아래 손질은 덮을 파일만이 아니라 저장소에 있는 우리 파일 전부(저장소 설정 포함 · 표지가 없어 둔 파일은 빼고)에서 본다 — 그런
#     손질이 든 저장소는 하나도 안 간다. 저장소 설정의 합치기를 거절해 그 파일을 안 쓰는 판도 같다
# 있는 파일은 머리말이 우리 표지를 댈 때만 덮고(`Test-OurMark`), 아니면 그 사람의 것이라 두고 Kept 에 댄다. 사람이 고쳐 커밋한 우리
#   파일도 덮는다( — 사용자가 받아들인 위험). 저장소 설정(`.claude/settings.json`)은 덮지 않고 우리 항목만 고친다(`Merge-RepoSettings`) —
#   뜻이 안 바뀌면 안 쓰고, JSON 으로 못 읽으면 그 파일만 두고 SettingsNote 에 까닭과 길을 댄다(다른 파일은 간다 — 위 표시 아래 손질이
#   없을 때).
# 훅(`.claude/hooks/session-start.sh`)은 맨 뒤에 쓴다 — 쓰다 지면 기존 훅이 남아 다음 실행이 다시 기존 설치기 세대로 읽고 이어 간다. 먼저 쓴 것은
#   씨앗과 같아 그때 건너뛴다.
# `-RetiredOnly` — 저장소 설정 하나에서 걷은 우리 훅의 등록만 걷는다. 안 쓰는 자리는 위와 같다.
# 내는 것 — @{ Ok; Why; Fix; Files; Overwrote; Edited; Kept; SettingsNote; Dropped }. Files 는 쓴 파일(저장소 상대 경로) · Overwrote 는 그
#   가운데 있던 파일을 덮은 것 · Edited 는 우리 항목만 고친 것(저장소 설정) · Dropped 는 저장소 설정에서 지운, 걷은 우리 훅의 등록 — 쓰다 졌으면
#   그때까지 쓴 것
function Update-OurRepoFiles([string]$Repo, [string]$Seed, [switch]$RetiredOnly) {
  $out = @{ Ok = $false; Why = ''; Fix = ''; Files = @(); Overwrote = @(); Edited = @(); Kept = @(); SettingsNote = ''; Dropped = @() }
  $hookRel = '.claude/hooks/session-start.sh'
  $again = '설치를 다시 누른다'
  try {
    $conf = Join-Path $Seed 'deploy.repofiles.conf'
    if (-not (Test-Path -LiteralPath $conf -PathType Leaf)) {
      $out.Why = "홈 씨앗에 묶음 목록이 없어 안 갈았다 ($conf)"
      $out.Fix = "$again — 같으면 이 줄을 그대로 보낸다(홈 씨앗이 덜 깔렸다)"
      return $out
    }
    $root = [IO.Path]::GetFullPath($Repo).TrimEnd('\')
    # git 저장소가 아닌 폴더(풀어 놓은 사본 등)는 덮기 전 판을 들 자가 없다 — 안 쓰고, 고치는 길도 안 댄다(설치가 가리킬 길이 없다)
    $inTree = [string](@(Get-Quiet 'git' @('-C', $root, 'rev-parse', '--is-inside-work-tree')) | Select-Object -Last 1)
    if ($LASTEXITCODE -ne 0 -or $inTree -ne 'true') {
      $out.Why = 'git 저장소가 아닌 폴더라 안 갈았다 — 덮으면 되돌릴 길이 없다'
      return $out
    }
    $todo = @(); $present = @()
    $rels = if ($RetiredOnly) { @('.claude/settings.json') } else { @(Get-Content -LiteralPath $conf -Encoding UTF8 | ForEach-Object { ($_ -replace '#.*$', '').Trim() } | Where-Object { $_ }) }
    foreach ($rel in $rels) {
      $from = Join-Path $Seed ($rel -replace '/', '\')
      if (-not (Test-Path -LiteralPath $from -PathType Leaf)) { continue }
      $to = Join-Path $root ($rel -replace '/', '\')
      $hop = Get-OutsideHop $root $to
      if ($hop) {
        $out.Why = "저장소 밖으로 이어진 갈래($hop)를 지나야 해서 안 갈았다 — 쓰면 저장소 밖에 앉는다"
        $out.Fix = "그 갈래($hop)를 걷거나 저장소 안의 진짜 폴더로 바꾼 뒤 $again"
        return $out
      }
      $has = Test-Path -LiteralPath $to -PathType Leaf
      if ($has) { $present += @{ Rel = $rel; From = $from; To = $to } }
      if ($has -and (Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash) { continue }
      if ($has -and $rel -eq '.claude/settings.json') {
        $m = Merge-RepoSettings $to $from $root (Join-Path $Seed '.claude\hooks') -RetiredOnly:$RetiredOnly
        $out.Dropped = @($m.Dropped)
        if (-not $m.Ok) { $out.SettingsNote = "$($m.Why) · 고치는 길: $($m.Fix)"; continue }
        if ($m.Changed) { $todo += @{ Rel = $rel; To = $to; Has = $true; Bytes = $m.Bytes } }
        continue
      }
      if ($has -and -not (Test-OurMark $to $rel)) { $out.Kept += $rel; continue }
      $todo += @{ Rel = $rel; From = $from; To = $to; Has = $has }
    }
    $todo = @(@($todo | Where-Object { $_.Rel -ne $hookRel }) + @($todo | Where-Object { $_.Rel -eq $hookRel }))
    $over = @($todo | Where-Object { $_.Has })
    $overRels = @($over | ForEach-Object { $_.Rel })
    # 표시 아래 손질은 갈 목록 밖의 우리 파일에서도 막는다 — 계약이 저장소 단위다(표시 아래 손질이 든 저장소는 하나도 안 간다).
    #   합치기를 거절했거나 뜻이 같아 안 쓰는 저장소 설정 · 씨앗과 같은 파일이 그 자리다. 표지가 없어 둔 파일(Kept)은 그 사람의 것이라 안 본다.
    #   ⚠ **바이트가 지금 씨앗과 같은 파일은 표시 아래 달라도 그 사람의 손질로 안 친다** — 표시가 선 파일을 설치기가 갈았으면 그 쓴
    #   것이 인덱스와 다르게 남는데(표시 탓에 `git add` 가 안 담는다), 그것을 손질로 치면 그 저장소는 다른 우리 파일이 바뀔 때마다 막힌다.
    #   그 파일은 안 쓰므로 잃는 것도 없다
    $watch = @($present | Where-Object { $overRels -notcontains $_.Rel -and $out.Kept -notcontains $_.Rel })
    $guard = if ($todo.Count) { @($over) + @($watch) } else { @() }
    if ($guard.Count) {
      $listed = @(Get-Quiet 'git' (@('-C', $root, 'ls-files', '-s', '--') + @($guard | ForEach-Object { $_.Rel })))
      if ($LASTEXITCODE -ne 0) {
        $out.Why = 'git 에 우리 파일의 인덱스를 못 물어 안 갈았다'
        $out.Fix = "그 폴더가 git 저장소로 서는지 본다(git -C `"$root`" status) — 고친 뒤 $again"
        return $out
      }
      $index = @{}
      foreach ($ln in $listed) { if ($ln -match '^\d+ ([0-9a-f]+) \d+\t(.+)$') { $index[$Matches[2]] = $Matches[1] } }
      $outside = @(); $differ = @()
      foreach ($t in $guard) {
        $blob = $index[$t.Rel]
        # git 밖의 파일은 덮을 것만 막는다 — 안 쓰는 파일에는 표시가 설 자리가 없다
        if (-not $blob) { if ($overRels -contains $t.Rel) { $outside += $t.Rel }; continue }
        if ($overRels -notcontains $t.Rel -and (Get-FileHash -LiteralPath $t.From).Hash -eq (Get-FileHash -LiteralPath $t.To).Hash) { continue }
        $now = [string](@(Get-Quiet 'git' @('-C', $root, 'hash-object', "--path=$($t.Rel)", '--', $t.To)) | Select-Object -Last 1)
        if ($LASTEXITCODE -ne 0 -or $now -cne $blob) { $differ += $t.Rel }
      }
      # 인덱스와 다른 것 가운데 표시가 선 것 — `ls-files -v` 의 꼬리표가 S(건너뛰기) · 작은 글자(안 바뀐 셈)다
      $flagged = @()
      if ($differ.Count) {
        foreach ($ln in @(Get-Quiet 'git' (@('-C', $root, 'ls-files', '-v', '--') + $differ))) {
          if ($ln -match '^(\S) (.+)$' -and @('S', 's', 'h') -ccontains $Matches[1]) { $flagged += $Matches[2] }
        }
      }
      # 안 쓰는 파일의 표시 없는 손질은 막지 않는다 — git 이 그대로 보이고 우리가 안 건드린다
      $differ = @($differ | Where-Object { $flagged -contains $_ -or $overRels -contains $_ })
      if ($outside.Count -or $differ.Count) {
        $plain = @($differ | Where-Object { $flagged -notcontains $_ })
        $whyParts = @(); $fixParts = @()
        if ($plain.Count) {
          $whyParts += "커밋 안 한 손질: $($plain -join ' · ')"
          $fixParts += "커밋 안 한 손질($($plain -join ' · '))은 커밋하거나 stash 하고"
        }
        if ($flagged.Count) {
          $whyParts += "건너뛰기 · 안 바뀐 셈 표시 아래 손질: $($flagged -join ' · ')"
          $fixParts += "표시를 걷고(git -C `"$root`" update-index --no-skip-worktree --no-assume-unchanged -- $($flagged -join ' ')) 그 손질을 커밋하거나 stash 하고"
        }
        if ($outside.Count) {
          $whyParts += "git 밖의 파일(추적 안 됨 · 무시됨): $($outside -join ' · ')"
          $fixParts += "git 밖의 파일($($outside -join ' · '))은 지워도 되면 지우고 둘 것이면 다른 이름으로 옮기고"
        }
        $out.Why = "우리 파일의 작업 나무가 git 에 든 것과 달라 안 갈았다 — 덮으면 되돌릴 길이 없다 ($($whyParts -join ' / '))"
        $out.Fix = ($fixParts -join ' · ') + " 그 뒤 $again"
        return $out
      }
    }
  } catch {
    $out.Why = "우리 파일을 못 읽어 안 갈았다 — $($_.Exception.Message)"
    $out.Fix = "그 저장소의 파일을 쥔 프로그램(편집기 · 동기화 · 백신)을 닫고 $again"
    return $out
  }
  foreach ($t in $todo) {
    try {
      # 대상이 링크면 링크를 걷고 쓴다 — 복사가 링크를 따라가 가리키는 원본을 덮는다(배포의 저장소 칸과 같은 까닭)
      $it = Get-Item -LiteralPath $t.To -Force -ErrorAction SilentlyContinue
      if ($it -and $it.LinkType) { Remove-Item -LiteralPath $t.To -Force }
      [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($t.To))
      if ($t.Bytes) { [IO.File]::WriteAllBytes($t.To, [byte[]]$t.Bytes); $out.Edited += $t.Rel }
      else { Copy-Item -LiteralPath $t.From -Destination $t.To -Force; if ($t.Has) { $out.Overwrote += $t.Rel } }
      $out.Files += $t.Rel
    } catch {
      $out.Why = "쓰다 졌다 — $($t.Rel): $($_.Exception.Message)$(if ($out.Files.Count) { " · 먼저 쓴 것: $($out.Files -join ' · ')" }) · 훅은 맨 뒤라 옛 판 그대로다"
      $out.Fix = "그 파일을 쥔 프로그램(편집기 · 동기화 · 백신)을 닫고 $again — 다음 실행이 이어서 간다"
      return $out
    }
  }
  $out.Ok = $true
  return $out
}

# 형제 꼴 기존 사본 하나를 간다 — `Update-OurRepoFiles` 를 부르고 다시 가른다. 가른 표(`Get-SessionHookGen` 의 꼴)의 Refreshed · Overwrote ·
#   Edited · Kept · SettingsNote · Dropped · Current · Why · Fix 를 그 결과로 채운다. 칸에서 받은 저장소와 작업 루트
#   훑기가 같은 자를 쓴다.
function Invoke-HookRefresh([hashtable]$g, [string]$Seed) {
  $u = Update-OurRepoFiles $g.Repo $Seed
  $g.Refreshed = @($u.Files); $g.Overwrote = @($u.Overwrote); $g.Edited = @($u.Edited); $g.Kept = @($u.Kept)
  $g.SettingsNote = $u.SettingsNote; $g.Dropped = @($u.Dropped)
  if (-not $u.Ok) { $g.Why = $u.Why; $g.Fix = $u.Fix; return }
  $now = Get-SessionHookGen $g.Repo
  if ($now -and $now.Current) { $g.Current = $true; $g.Why = ''; $g.Fix = ''; return }
  $g.Why = "지금 판으로 갈았는데도 옛 판으로 읽힌다 — 홈 씨앗($Seed)이 이 설치기의 판이 아닐 수 있다$(if ($g.Refreshed.Count) { " · 쓴 것: $($g.Refreshed -join ' · ')" })"
  $g.Fix = '설치를 다시 누른다 — 같으면 이 줄을 그대로 보낸다'
}

# 간 저장소의 줄 — 「우리 파일을 지금 판으로 갈았다」 한 줄에 덮은 파일 · 우리 항목만 고친 파일(저장소 설정) · 새로 둔 파일 · 우리 표지가 없어
#   둔 파일과, 바뀐 파일 하나를 보고 되돌리는 명령을 댄다. 사람이 고쳐 커밋한 우리 파일도 덮인다( — 사용자가 받아들인 위험)라 덮은 것은
#   하나하나 이름을 댄다. 작업 나무에만 썼으니 그 사람이 보고 커밋해야 선다. 저장소 설정을 못 고쳤거나 우리 것인지 모르는 등록을 뒀으면 그 줄이
#   하나씩 뒤따른다.
function Write-RefreshLine([hashtable]$g) {
  $changed = @(@($g.Overwrote) + @($g.Edited))
  $added = @($g.Refreshed | Where-Object { $changed -notcontains $_ })
  $parts = @("우리 파일을 지금 판으로 갈았다 — $($g.Repo)")
  if ($g.Overwrote.Count) { $parts += "덮은 것: $($g.Overwrote -join ' · ')" }
  if ($g.Edited.Count) { $parts += "우리 항목만 고쳤다: $($g.Edited -join ' · ')$(if ($g.Dropped.Count) { " (걷은 우리 훅의 등록을 지웠다: $($g.Dropped -join ' · '))" })" }
  if ($added.Count) { $parts += "새로 둔 것: $($added -join ' · ')" }
  if ($g.Kept.Count) { $parts += "우리 표지가 없어 둔 것: $($g.Kept -join ' · ')" }
  if ($changed.Count) { $parts += "바뀐 파일 하나 보기 git -C `"$($g.Repo)`" diff -- <파일> · 되돌리기 git -C `"$($g.Repo)`" checkout -- <파일>" }
  $parts += '그 저장소에서 보고 커밋한다'
  Write-Host ('  ' + ($parts -join ' · ')) -ForegroundColor Green
  if ($g.SettingsNote) { Write-Host "     $($g.SettingsNote)" }
}

# 못 갈았거나 못 넘기는 저장소의 세 줄 — 머리 · 까닭 · 고치는 길(설치가 가리킬 길이 없으면 — git 저장소가 아닌 폴더 — 고치는 길 줄은 없다).
#   실패로 세지 않는다 — 이 설치기의 몫은 다 섰고 남은 것은 그 저장소의 사본이나 곁의 설정 저장소다. 빨강으로 세면 멀쩡한 설치가 빨갛게 끝난다.
function Write-HookNotice([hashtable]$o, [string]$Head) {
  Write-Host "  ! $Head — $($o.Repo)" -ForegroundColor Yellow
  Write-Host "     $(if ($o.Blocked) { $o.Blocked } else { $o.Why })"
  if ($o.Fix) { Write-Host "     고치는 길: $($o.Fix)" }
}

# 저장소 설정에 남은 걷은 우리 훅의 등록을 지운다 — 세션 훅의 세대와 상관없이. 남으면 Copilot 이 그 등록을 PowerShell 로 돌려 지고, 지면 모든 셸 호출을
#   막는다. 쓰기의 지킴은 `Update-OurRepoFiles` 가 든다.
# 받는 것 — 저장소 · 홈 씨앗 · 안 고칠 까닭(비면 고친다)
# 내는 것 — 그런 등록이 없으면 `$null`. 있으면 @{ Repo; Names; Cleared; Why; Fix } — 못 지웠으면 Why · Fix 가 까닭과 손으로 지우는 길이다
function Clear-RetiredHookRegs([string]$Repo, [string]$Seed, [string]$Hold) {
  $path = Join-Path $Repo '.claude\settings.json'
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $null }
  $r = @{ Repo = $Repo; Names = @(); Cleared = $false; Why = $Hold; Fix = '' }
  try {
    $raw = [IO.File]::ReadAllText($path)
    $cmds = @(Get-RetiredHookCmds | Where-Object { $raw.Contains((ConvertTo-PlainJson $_)) })
    if (-not $cmds.Count) { return $null }
    $r.Names = @($cmds | ForEach-Object { ($_ -split '/')[-1].Trim('"') } | Select-Object -Unique)
    $r.Fix = "$path 의 hooks 에서 명령이 다음과 같은 항목을 지운다(그 묶음에 다른 훅이 없으면 묶음째) — $($cmds -join ' 또는 ')"
    $m = Merge-RepoSettings $path '' $Repo '' -RetiredOnly
    if ($m.Ok -and -not $m.Changed) { return $null }
    if ($Hold) { return $r }
    $u = Update-OurRepoFiles $Repo $Seed -RetiredOnly
    $r.Cleared = [bool]$u.Files.Count
    $r.Why = if ($m.Ok) { $u.Why } else { $m.Why }
  } catch { $r.Why = "저장소 설정을 못 읽었다 — $($_.Exception.Message)" }
  return $r
}

# 작업 루트를 훑는다 — 바로 아래 저장소의 기존 사본과, 걷은 우리 훅의 남은 등록을 다룬다. 칸에서 받은 것의 기존 사본은 부르는 쪽이 이미 다뤘다.
#   칸에 저장소를 안 넣은 동료도 기존 설치 · 배포가 놓은 우리 훅을 작업 저장소에 든다. 작업 루트는 칸의 저장소를 받는 그
#   자리(`$configRepoRoot`)다 — 배포가 형제를 두는 자리(`ROOT`)와 찾는 자가 형제를 보는 자리가 그 바로 아래다.
#   · 형제 꼴 기존 사본 — 제작자 칸을 켰으면 칸에서 받은 것과 같은 지킴으로 간다(`Invoke-HookRefresh`). 끄면 알리기만 한다
#   · 작업 루트 밖으로 이어진 갈래(정션 · 링크 폴더)인 아이 — 그 너머에 안 쓰고 알린다(`Get-OutsideHop` 과 같은 까닭 — 쓰면 작업 루트 밖에 앉는다)
#   · 설정 저장소 꼴 기존 사본 — 안 쓰고 알린다
#   · 넘기지 않는다 — 그 사람이 그 저장소의 훅에 설치를 맡긴 적이 없다
#   · 우리 것이 아니거나 지금 판 — 걷은 우리 훅의 등록만 지운다(`Clear-RetiredHookRegs` · 칸에서 받은 저장소도). 제작자 칸을 껐거나(칸에서 받은
#     저장소는 빼고) · 설정 저장소 꼴이거나 · 작업 루트 밖이면 알리기만 한다. 그런 등록이 없으면 말없이 지나간다
#   갈래는 끝까지 따라가 실제 자리로 견준다 — 칸에서 받은 저장소나 앞서 본 아이를 다른 이름으로
#   가리키는 갈래는 두 번 안 본다(진짜 폴더를 먼저 본다).
# 받는 것 — 작업 루트 · 칸에서 받은 저장소(기존 사본은 두 번 안 본다) · 제작자 칸을 켰나 · 홈 씨앗
# 내는 것 — 찾은 기존 사본의 가른 표 목록. 간 것은 「갈았다」 줄(`Write-RefreshLine`), 못 간 것 · 알릴 것은 `Write-HookNotice` 로 그 자리에서 낸다.
#   남은 등록은 목록에 안 들고 줄로만 낸다
function Invoke-WorkRootScan([string]$Root, [string[]]$Handled, [bool]$CreatorOn, [string]$Seed) {
  $found = @(); $regs = @()
  if (-not (Test-Path -LiteralPath $Root -PathType Container)) { return , $found }
  $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd('\')
  # 실제 자리 — 갈래를 끝까지 따라간 전체 경로. 끝을 못 풀면 빈 글
  $realOf = { param([string]$p)
    $cur = [IO.Path]::GetFullPath($p).TrimEnd('\')
    for ($i = 0; $i -lt 16; $i++) {
      $it = Get-Item -LiteralPath $cur -Force -ErrorAction SilentlyContinue
      if (-not $it -or -not ($it.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return $cur }
      $tg = [string](@($it.Target) | Select-Object -First 1)
      if (-not $tg) { return '' }
      if (-not [IO.Path]::IsPathRooted($tg)) { $tg = Join-Path (Split-Path $cur -Parent) $tg }
      $cur = [IO.Path]::GetFullPath($tg).TrimEnd('\')
    }
    return '' }
  $seen = @()
  $given = @($Handled | Where-Object { $_ } | ForEach-Object { & $realOf $_ } | Where-Object { $_ })
  $kids = @(Get-ChildItem -LiteralPath $Root -Directory -Force -ErrorAction SilentlyContinue |
            Sort-Object -Property @{ Expression = { [bool]($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } }, Name)
  foreach ($d in $kids) {
    $real = & $realOf $d.FullName
    if ($real -and $seen -contains $real) { continue }
    if ($real) { $seen += $real }
    $isGiven = $real -and $given -contains $real
    $away = if ($real -and $real.StartsWith("$rootFull\", [StringComparison]::OrdinalIgnoreCase)) { '' }
            else { "이 자리는 작업 루트 밖($(if ($real) { $real } else { '끝을 못 푼 갈래' }))으로 이어진 갈래라 설치가 그 너머에 안 쓴다" }
    $g = Get-SessionHookGen $d.FullName
    if (-not $g -or -not $g.Ours -or $g.Current) {
      $hold = if ($away) { $away } elseif ($g -and $g.Shape -eq 'config') { '설정 저장소 꼴이라 설치기가 안 고친다' }
              elseif (-not $CreatorOn -and -not $isGiven) { '제작자 칸을 꺼 두어 안 고쳤다' } else { '' }
      $regs += @(Clear-RetiredHookRegs $d.FullName $Seed $hold | Where-Object { $_ })
      continue
    }
    if ($isGiven) { continue }
    if ($g.Shape -eq 'sibling') {
      if ($away) {
        $g.Why = "$($g.Why) · $away"
        $g.Fix = '그 저장소를 작업 루트 안으로 옮기면 다음 설치가 같은 지킴으로 간다 · 이 훅을 안 쓰면 그 저장소의 .claude/hooks/session-start.sh 와 .claude/settings.json 의 SessionStart 줄을 걷는다'
      } elseif ($CreatorOn) { Invoke-HookRefresh $g $Seed }
      else { $g.Fix = '제작자 칸을 켜고 설치를 다시 누르면 설치가 같은 지킴으로 지금 판으로 간다 · 그 저장소에서 이 훅을 안 쓰면 .claude/hooks/session-start.sh 와 .claude/settings.json 의 SessionStart 줄을 걷는다' }
    }
    $found += $g
  }
  foreach ($g in @($found | Where-Object { $_.Refreshed.Count -and $_.Current })) { Write-RefreshLine $g }
  foreach ($o in @($found | Where-Object { -not $_.Current })) { Write-HookNotice $o '작업 루트의 이전 버전 훅 — 입력하지 않은 저장소' }
  foreach ($r in $regs) {
    if (-not $r.Cleared) { Write-HookNotice $r "걷은 우리 훅의 등록이 남았다($($r.Names -join ' · ')) — Copilot 의 셸이 막힐 수 있다"; continue }
    $at = "git -C `"$($r.Repo)`""
    Write-Host "  걷은 우리 훅의 등록을 지웠다($($r.Names -join ' · ')) — $($r.Repo) · 바뀐 것 보기 $at diff -- .claude/settings.json · 되돌리기 $at checkout -- .claude/settings.json · 그 저장소에서 보고 커밋한다" -ForegroundColor Green
  }
  return , $found
}

# 우리 훅을 넘기면 그 몸통이 잡을 설정 저장소(`CONFIG_ROOT`)가 이 설치기와 같은 세대인가. 문지기는 그 저장소의
#   몸통을 홈 씨앗보다 먼저 부르고, 몸통은 PC 에서 `--install` 이면 그 저장소의 `deploy.ps1` 에 넘긴다. 손 기존 설치본의 몸통과
#   `deploy.ps1` 은 홈 규범을 제 손으로 붓는다 — 받은 저장소가 지금 판이어도 곁에 낡은 claude-config 클론이 서 있으면 넘기는 순간 덮인다.
# 찾기는 홈 씨앗의 찾는 자(`.githooks/claude-config-path.sh` — 문지기와 몸통이 읽는 그 자)를 Git Bash 로 불러 맡긴다 — 후보를 여기
#   옮겨 적지 않는다. 답은 파일로 받아 UTF-8 로 읽는다 — 자식의 표준 출력은 이 창의 콘솔 코드 페이지로 풀려, 그것이 UTF-8 이 아니면
#   한글 자리가 깨진다.
# 부르는 자리는 둘이다 — 「설정 저장소」 걸음(넘길 자리를 고른다)과 「공용 자산」 걸음(홈 씨앗의 임자를 가른다). Why 는 두 자리에 다 서는
#   글이고, 어느 일이었나는 부르는 쪽의 머리줄이 댄다.
# 내는 것 — @{ Root; Current; Why; Fix }. 설정 저장소가 없거나 그 저장소 자신이면 Current 다(자신의 판은 `Get-SessionHookGen` 이 쟀다).
#   못 잰 것은 Current 가 아니다 — Git Bash · 찾는 자가 없다 · 찾는 자가 졌다 · 찾은 자리가 있는 폴더가 아니다 · 읽다 졌다
function Get-ConfigRootGen([string]$Repo, [string]$Bash, [string]$Finder) {
  $r = @{ Root = ''; Current = $true; Why = ''; Fix = '' }
  $unmeasured = { param([string]$why)
    $r.Current = $false
    $r.Why = "곁의 설정 저장소를 못 쟀다 — $why"
    $r.Fix = '설치를 다시 누른다 — 같으면 이 줄을 그대로 보낸다'
    $r }
  $tag = [guid]::NewGuid().ToString('N')
  $probe = Join-Path ([IO.Path]::GetTempPath()) "paisetup-config-root-$tag.sh"
  $answer = Join-Path ([IO.Path]::GetTempPath()) "paisetup-config-root-$tag.txt"
  $saveLc = $env:LC_ALL
  try {
    if (-not $Bash) { return (& $unmeasured 'Git Bash 가 없다') }
    if (-not (Test-Path -LiteralPath $Finder -PathType Leaf)) { return (& $unmeasured "찾는 자가 없다 ($Finder)") }
    # 찾는 자를 점으로 읽고 찾은 자리를 윈도 꼴로 파일에 쓰는 세 줄 — 파일로 넘긴다. `-c` 로 넘기면 파워셸 5.1 이 글 안의 큰따옴표를 안
    #   감싸 깨진다. 로캘을 UTF-8 로 세워 인자와 답이 UTF-8 로 오간다
    [IO.File]::WriteAllText($probe, ('PROJECT_DIR="$1"' + "`n" + '. "$2"' + "`n" + '[ -z "$CONFIG_ROOT" ] || cygpath -w "$CONFIG_ROOT" > "$3"' + "`n"),
                            (New-Object Text.UTF8Encoding($false)))
    $env:LC_ALL = 'C.UTF-8'
    $null = Get-Quiet $Bash @(($probe -replace '\\', '/'), ($Repo -replace '\\', '/'), ($Finder -replace '\\', '/'), ($answer -replace '\\', '/'))
    if ($LASTEXITCODE -ne 0) { return (& $unmeasured "찾는 자가 exit $LASTEXITCODE 로 끝났다") }
    $root = if (Test-Path -LiteralPath $answer -PathType Leaf) { [IO.File]::ReadAllText($answer, [Text.Encoding]::UTF8).Trim() } else { '' }
    if (-not $root) { return $r }
    $r.Root = $root
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { return (& $unmeasured "찾은 자리가 있는 폴더가 아니다 ($root)") }
    if ([IO.Path]::GetFullPath($root).TrimEnd('\') -ieq [IO.Path]::GetFullPath($Repo).TrimEnd('\')) { return $r }
    $read = { param([string]$p) try { [IO.File]::ReadAllText($p) } catch { '' } }
    $old = @()
    foreach ($f in @('.claude\hooks\session-start-body.sh', 'deploy.ps1')) {
      $p = Join-Path $root $f
      if ((Test-Path -LiteralPath $p -PathType Leaf) -and -not (& $read $p).Contains('tool-homes.py')) { $old += ($f -replace '\\', '/') }
    }
    if ($old.Count) {
      $r.Current = $false
      $r.Why = "넘기면 곁의 설정 저장소($root)의 $($old -join ' · ') 가 도는데 손(tool-homes.py)을 안 부르는 옛 판이다 — 「도구별 홈」이 손으로 놓은 것을 덮는다"
      $r.Fix = "그 설정 저장소를 지금 판으로 당긴 뒤(git -C `"$root`" pull --ff-only) 설치를 다시 누른다"
    }
    return $r
  } catch {
    return (& $unmeasured $_.Exception.Message)
  } finally {
    $env:LC_ALL = $saveLc
    Remove-Item -LiteralPath $probe, $answer -Force -ErrorAction SilentlyContinue
  }
}

# 홈 씨앗의 임자 — 찾는 자 하나가 정한다 . 임자는 설정 저장소 찾는 자(`.githooks/claude-config-path.sh` 의
#   `CONFIG_ROOT`)가 찾은 저장소이고, 그 저장소가 그 폴더를 선언했을 때만이다(`deploy.seeds.conf` 에 든 줄이고 그 저장소에 그 폴더가
#   있다) — 세션 훅과 그 훅이 넘기는 `deploy.ps1` 이 같은 자 · 같은 문을 쓴다. 값 파일의 주소(`#config-repo`)로 가르면 주소 없는 판(콘솔로
#   깐 판)이 씨앗을 릴리스 판으로 되돌리고, 세션 훅은 바뀐 파일만 밀어 다음 통째 판까지 일부가 기존 설치본에 머문다.
# 묻는 자리는 세션이 열릴 자리다 — 받을 저장소마다, 그리고 작업 루트 아래 아무 자리(찾는 자는 그 자리 곁의 저장소를 본다 · 그 자리는
#   없어도 된다). Git Bash 가 없으면 묻지 않는다 — 세션 훅도 bash 라 그 PC 에서는 밀 자가 없다.
# 부르는 자리는 둘이다 — 「공용 자산」 걸음(비켜설지 가른다)과 끝 검증(무엇과 견줄지 가른다). 답은 부른 그때의 것이다 — 맨바닥 판은
#   「공용 자산」 때 저장소가 아직 없어 임자가 없고, 「설정 저장소」 걸음이 받은 저장소의 배포가 그 뒤에 같은 자리를 덮는다.
# 받는 것 — Git Bash(없으면 빈 값) · 찾는 자 · 받을 저장소의 주소 목록 · 작업 루트. 내는 것 — @{ Map(`seeds\gateway` 꼴의 홈 상대 경로
#   → 그것을 든 저장소); Roots(찾은 저장소들); Why(못 잰 까닭 — 첫 것만) }.
function Get-OwnedHome([string]$Bash, [string]$Finder, [string[]]$RepoUrls, [string]$WorkRoot) {
  $roots = @(); $why = ''
  if ($Bash) {
    foreach ($pd in @(@($RepoUrls | ForEach-Object { Get-ConfigRepoDir $_ }) + @(Join-Path $WorkRoot '.paisetup-owner-probe'))) {
      $c = Get-ConfigRootGen $pd $Bash $Finder
      if ($c.Root -and (Test-Path -LiteralPath $c.Root -PathType Container)) {
        if (-not @($roots | Where-Object { $_ -ieq $c.Root }).Count) { $roots += $c.Root }
      } elseif (-not $c.Current -and -not $why) { $why = $c.Why }
    }
  }
  $map = @{}
  foreach ($d in $roots) {
    $conf = Join-Path $d 'deploy.seeds.conf'
    if (-not (Test-Path -LiteralPath $conf -PathType Leaf)) { continue }
    foreach ($ln in (Get-Content -LiteralPath $conf -Encoding UTF8)) {
      $rel = (($ln -replace '#.*$', '').Trim()) -replace '/', '\'
      if ($rel -and -not $map.ContainsKey($rel) -and (Test-Path -LiteralPath (Join-Path $d $rel))) { $map[$rel] = $d }
    }
  }
  return @{ Map = $map; Roots = $roots; Why = $why }
}

# 나른 것을 동봉본과 견주는 자 — 이름 · 원본 · 나른 자리를 받아 @{ Name = '이름 (나른 수/원본 수 · 여분 N)'; Ok } 를 낸다.
#   「공용 자산」 걸음의 자산이 다 이 자를 쓴다.
# ⚠ **폴더가 있나로 묻지 않고 파일 수를 센다** — `New-Item` 이 먼저 도니 복사가 실패해도 폴더는 남아, 빈 폴더를 [O] 로 찍으면
#   「깔렸는데 안 든 것」이 성공으로 보고된다.
# 여분은 판정이 아니라 눈금이다 — 수는 찍되 [X] 는 모자랄 때만 든다. 그래서 거울로 까는 자리(씨앗)와 덮어쓰기로 두는 자리(사내
#   환경 문서)가 같은 자를 쓴다.
function New-CountCheck([string]$Name, [string]$From, [string]$To) {
  $isDir = Test-Path -LiteralPath $From -PathType Container
  $srcN = if ($isDir) { @(Get-ChildItem -LiteralPath $From -Recurse -File -ErrorAction SilentlyContinue).Count } else { 1 }
  $dstN = 0
  if (Test-Path -LiteralPath $To) {
    $dstN = if ($isDir) { @(Get-ChildItem -LiteralPath $To -Recurse -File -ErrorAction SilentlyContinue).Count } else { 1 }
  }
  $extra = if ($dstN -gt $srcN) { " · 여분 $($dstN - $srcN)" } else { '' }
  return @{ Name = "$Name ($dstN/$srcN$extra)"; Ok = ($srcN -gt 0 -and $dstN -ge $srcN) }
}

# 한 폴더 아래 파일 — 상대 자리(`\` 로 · 대소문자를 안 가리는 표의 열쇠) → 온 자리. `__pycache__` 아래는 안 센다 — 파이썬이 남긴 그 PC 의
#   부산물이지 자산이 아니다(설정 저장소의 배포 · 세션 훅도 안 민다). 폴더가 없으면 빈 표다.
function Get-AssetFiles([string]$Dir) {
  $out = @{}
  if (-not (Test-Path -LiteralPath $Dir -PathType Container)) { return $out }
  $base = (Get-Item -LiteralPath $Dir -Force).FullName.TrimEnd('\')
  foreach ($f in @(Get-ChildItem -LiteralPath $base -Recurse -File -Force -ErrorAction SilentlyContinue)) {
    $rel = $f.FullName.Substring($base.Length + 1)
    if (('\' + $rel) -match '[\\]__pycache__[\\]') { continue }
    $out[$rel] = $f.FullName
  }
  return $out
}

# 저장소의 한 폴더에서 git 이 추적하는 파일 — 그 폴더 기준 상대 자리(`\` 로)의 목록. git 이 답을 못 내면 `$null` 이다(빈 목록과 다르다).
#   설정 저장소가 든 자리의 원본은 이것이다 — 그 폴더에는 git 이 무시하는 런타임 기록(`posco/pgpt-proxy/proxy.log`)도 산다. 「공용 자산」
#   걸음의 채우기와 끝 검증이 같이 쓴다.
function Get-TrackedFiles([string]$Dir) {
  $tracked = $null
  $saveOut = [Console]::OutputEncoding
  try {
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    try { $tracked = @(& git -C $Dir -c core.quotepath=false ls-files 2>$null) } catch { $tracked = $null }
    if ($null -ne $tracked -and $LASTEXITCODE -ne 0) { $tracked = $null }
  } catch { $tracked = $null } finally { [Console]::OutputEncoding = $saveOut }
  if ($null -eq $tracked) { return $null }
  return ,@($tracked | Where-Object { $_ } | ForEach-Object { $_.Replace('/', '\') })
}

# 원본의 파일 가운데 그 자리에 없는 것만 채운다 — 있는 파일은 바이트가 달라도 안 건드린다(고친 사람의 것이거나 도는 프록시가 쓰는 것이다).
#   받는 것: 원본 폴더 · 채울 자리 · 상대 자리 목록. 내는 것: 채운 수. 복사가 지면 던진다.
function Copy-MissingFiles([string]$From, [string]$To, [string[]]$Files) {
  $n = 0
  foreach ($f in $Files) {
    $src = Join-Path $From $f; $dst = Join-Path $To $f
    if ((Test-Path -LiteralPath $dst) -or -not (Test-Path -LiteralPath $src -PathType Leaf)) { continue }
    $dir = Split-Path -Parent $dst
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force -ErrorAction Stop | Out-Null }
    Copy-Item -LiteralPath $src -Destination $dst -ErrorAction Stop
    $n++
  }
  return $n
}

# 놓은 자리가 원본과 같은가 — 원본의 파일마다 그 자리에 바이트까지 같은 파일이 있나(모자람 · 다름), 그 자리에만 있는 파일(여분)이 있나.
#   여분은 `-ExtraOk` 면 판정에 안 든다 — 남이 쓰는 파일이 같이 사는 자리(사내 환경 문서)다. 내는 것 — @{ Ok; Say(어긋난 것을 짧게) }.
#   `-Only` 를 주면 원본은 그 상대 자리의 파일뿐이다 — 원본 폴더에 원본이 아닌 파일(git 이 무시하는 런타임 기록)이 같이 사는 자리다.
# ⚠ **못 읽는 파일 하나에 던지지 않는다** — 다른 프로세스가 공유 없이 쥔 파일(백신 · DRM)은 해시가 던지고, 부르는 칸(끝 검증)이 통째로
#   멎는다. 그 파일은 `Unread`(못 읽은 자리)에 들고 Ok 가 아니다 — 끝 검증은 다른 어긋남(`Bad`)이 없으면 못 잰 칸으로 낸다(`New-AssetRow`).
# 내는 것 — @{ Ok; Bad(잰 어긋남이 있다); Say(어긋난 것을 짧게); N(원본 파일 수); Unread(못 읽은 파일의 온 자리 목록) }.
function Compare-AssetTree([string]$From, [string]$To, [switch]$ExtraOk, [string[]]$Only) {
  $src = Get-AssetFiles $From
  if ($PSBoundParameters.ContainsKey('Only')) {
    $keep = @{}; foreach ($k in @($Only)) { $keep[$k] = $true }
    foreach ($k in @($src.Keys)) { if (-not $keep.ContainsKey($k)) { $src.Remove($k) } }
  }
  $dst = Get-AssetFiles $To
  $miss = @(); $diff = @(); $unread = @(); $unreadSay = @()
  foreach ($k in $src.Keys) {
    if (-not $dst.ContainsKey($k)) { $miss += $k; continue }
    $hash = @()
    foreach ($p in @($src[$k], $dst[$k])) {
      try { $hash += (Get-FileHash -LiteralPath $p -Algorithm SHA256 -ErrorAction Stop).Hash }
      catch { $unread += $p; $unreadSay += $k; break }
    }
    if ($hash.Count -eq 2 -and $hash[0] -ne $hash[1]) { $diff += $k }
  }
  $extra = @($dst.Keys | Where-Object { -not $src.ContainsKey($_) })
  $say = @()
  if (-not $src.Count) { $say += '원본이 비어 있음' }
  if ($miss.Count)  { $say += "모자람 $($miss.Count): $((@($miss | Sort-Object | Select-Object -First 3)) -join ', ')" }
  if ($diff.Count)  { $say += "다름 $($diff.Count): $((@($diff | Sort-Object | Select-Object -First 3)) -join ', ')" }
  if ($extra.Count) { $say += "여분 $($extra.Count)$(if (-not $ExtraOk) { ': ' + ((@($extra | Sort-Object | Select-Object -First 3)) -join ', ') })" }
  if ($unread.Count) { $say += "못 읽음 $($unread.Count): $((@($unreadSay | Sort-Object | Select-Object -First 3)) -join ', ')" }
  $bad = (-not $src.Count) -or $miss.Count -or $diff.Count -or (-not $ExtraOk -and $extra.Count)
  return @{ Ok = (-not $bad -and -not $unread.Count); Bad = [bool]$bad; Say = ($say -join ' · '); N = $src.Count; Unread = $unread }
}

# 나른 자리의 끝 검증 칸 하나 — 받는 것: 칸 이름 · 판정 · 잰 어긋남이 있나 · 못 읽은 파일 목록(`Compare-AssetTree` 의 Unread 꼴). 잰 어긋남이
#   있으면 못 읽은 파일이 있어도 진 칸이고, 못 읽은 파일만 있으면 못 잰 칸이다 — 넘긴 물음은 그 파일의 해시다.
function New-AssetRow([string]$Name, [bool]$Ok, [bool]$Bad, [object[]]$Unread) {
  $u = @($Unread | Where-Object { $_ })
  if ($u.Count -and -not $Bad) { return @{ Name = $Name; State = 'unmeasured'; Probe = "Get-FileHash $($u[0])"; Why = '다른 프로세스가 쥐었거나 읽기를 막아 파일을 못 읽어' } }
  return @{ Name = $Name; Ok = $Ok }
}

# 끝 검증 칸 한 줄을 찍는다 — 섰다 `[O]` · 졌다 `[X]` · 못 쟀다 `[?]` · 알림 `[!]`.
# ⚠ **못 쟀다를 `[X]` 로 찍지 않는다** — 사람은 `[X]` 를 「그 제품이 없다」로 읽고 이미 깔린 것을 다시 깔러 간다. `[X]` 밑에
#   덧댄 노란 줄로는 못 막는다 — 끝에 서는 빨간 요약이 그 줄을 덮는다. 초록으로도 안 올린다 — 못 쟀으면 선 것도 아니라,
#   올리면 안 선 기계가 성공으로 보고된다(검증 칸 머리의 규율).
# 못 잰 칸의 까닭은 그 칸이 든 것(`Why` — 「``명령`` 이 …」 뒤에 이어 읽히는 꼴)이고, 없으면 `Measure-Runs` 가 그 물음에
#   남긴 까닭(`Get-ProbeWhy` — 넘김 · 못 띄움 · 종료 값)이다.
# 딸린 것의 칸(`Side`)은 졌어도 · 못 쟀어도 알림 `[!]` 이다 — 없어도 고른 도구를 쓸 수 있다(`Test-SideRow`).
function Write-CheckRow($c) {
  if ($c.State -eq 'unmeasured') {
    $over = "``$($c.Probe)`` 이 $(if ($c.Why) { $c.Why } else { Get-ProbeWhy $c.Probe })서"
    $why  = if ($c.Premise) { "$($c.Premise) 와 한 전제 — $over" } else { $over }
    Write-Host "  $(if ($c.Side) { '[!]' } else { '[?]' }) $($c.Name) — 확인하지 못함: $why" -ForegroundColor Yellow
  }
  elseif ($c.Ok)     { Write-Host "  [O] $($c.Name)" -ForegroundColor Green }
  elseif ($c.Advice -or $c.Side) { Write-Host "  [!] $($c.Name)" -ForegroundColor Yellow }
  else               { Write-Host "  [X] $($c.Name)" -ForegroundColor Red }
}

# 끝 검증 칸을 부르는 자리의 `$checks` 에 쌓고 바로 찍는다(`Write-CheckRow`) — 칸 하나든 목록이든 받는다(목록은 낱낱이 쌓는다).
#   쌓는 꼴은 `$checks += 칸` 과 같다. 내는 것 없음. `$Row` 는 그 칸이 재는 표의 행이다 — 딸린 것이면 칸에 그 이름(`Side`)을 단다.
# ⚠ **부른 자리의 변수에 쓴다(`-Scope 1`)** — `$script:` 로 쓰면 검증 글을 떼어 제 칸에서 돌리는 배포 검사의 `$checks` 를 비켜 간다.
function Add-Check($Rows, $Row = $null) {
  foreach ($c in @($Rows)) {
    if ($null -eq $c) { continue }   # 아무것도 안 낸 칸 손 — `$checks += (빈 결과)` 처럼 아무것도 안 쌓는다
    if (Test-SideRow $Row) { $c.Side = Get-RowName $Row }
    Set-Variable -Name checks -Scope 1 -Value ($checks + $c)
    Write-CheckRow $c
  }
}

# 남의 파일이 같이 사는 공용 자산(사내 환경 문서)을 장부로 맞춘다  — 원본을 덮어 깐 뒤 부른다. 받는 것: 「공용 자산」의
#   자산 한 줄(@{ From; To; Name }). 내는 것: 걷은 파일 수. 장부 줄의 꼴은 「장부」 칸이 든다 — 자리 `file` · 그 안의 자리는 그 폴더 ·
#   이름은 폴더 안의 상대 자리 · 심은 손 `assets` · 값은 놓은 바이트의 SHA256.
#   · 우리 것은 장부의 그 자리 줄에 든 파일뿐이다 — 프록시의 기록(`proxy.log` · `*.pid`) · 시험 결과 · 사람이 둔 파일은 줄이 없어 안
#     건드린다. 런타임 파일 이름을 여기 따로 적지 않는 까닭이다
#   · 줄에 있는데 원본에서 빠진 파일은 놓은 바이트 그대로면 지우고, 바뀌었으면 사람 것으로 두고 노란 줄로 알린다(줄은 뺀다 — 다시
#     안 알린다). 못 지웠으면 빨간 줄 · `$Fails` 이고 줄을 둔다 — 다음 판이 다시 걷는다
#   · 그 자리 줄이 하나도 없으면(장부 앞에 깐 판) 원본에 없는 파일을 노란 줄로 한 번 알리고 둔다 — 우리가 깐 것인지 알 길이 없다
#   · 그 뒤 원본의 파일마다 놓인 바이트로 줄을 갈아 쓴다. `-Drop` 이면 걷지도 놓지도 않고 그 자리 줄만 뺀다(설정 저장소가 든 판)
#   · 장부를 못 읽었으면 걷지 않고 쓰지 않는다 — 노란 줄
function Sync-AssetLedger($Asset, [switch]$Drop) {
  $L = Read-RunLedger $ClaudePlantLedger
  if ($L.Why) {
    if (-not $Drop) { Write-Host "  ! $($Asset.Name) — 설치 기록을 읽지 못해 원본에서 빠진 파일을 정리하지 않음 ($($L.Why) · $($L.Path))" -ForegroundColor Yellow }
    return 0
  }
  $at = ConvertTo-LedgerAt $Asset.To
  $rows = @(Find-LedgerRows $L 'file' $at 'assets')
  if ($Drop) {
    if ($rows.Count) { foreach ($r in $rows) { [void]$L.Rows.Remove($r) }; $null = Save-PlantLedger $L }
    return 0
  }
  $src = Get-AssetFiles $Asset.From
  $swept = 0; $kept = @(); $fail = @()
  foreach ($r in $rows) {
    if ($src.ContainsKey($r.Name)) { continue }
    $p = Join-Path $Asset.To $r.Name
    if (Test-Path -LiteralPath $p -PathType Leaf) {
      if ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -cne $r.Value) { $kept += $r.Name }
      else {
        try { Remove-Item -LiteralPath $p -Force -ErrorAction Stop; $swept++ } catch { $fail += $r.Name; continue }
        # 걷은 파일의 빈 폴더를 위로 걷는다 — 그 자산 폴더 자체는 둔다
        $up = Split-Path $p -Parent
        while ($up.Length -gt $Asset.To.Length -and -not (Get-ChildItem -LiteralPath $up -Force -ErrorAction SilentlyContinue | Select-Object -First 1)) {
          Remove-Item -LiteralPath $up -Force -ErrorAction SilentlyContinue
          $up = Split-Path $up -Parent
        }
      }
    }
    [void]$L.Rows.Remove($r)
  }
  if (-not $rows.Count) {
    $odd = @((Get-AssetFiles $Asset.To).Keys | Where-Object { -not $src.ContainsKey($_) } | Sort-Object)
    if ($odd.Count) {
      Write-Host "  ! $($Asset.Name) — 원본에 없는 파일 $($odd.Count)개 · 설치 기록 이전에 설치된 위치라 그대로 유지 (이번 한 번만 알림): $((@($odd | Select-Object -First 5)) -join ' · ')$(if ($odd.Count -gt 5) { ' …' })" -ForegroundColor Yellow
      Write-Host "     $($Asset.To)"
    }
  }
  if ($kept.Count) { Write-Host "  ! $($Asset.Name) — 원본에서 빠졌지만 설치 후 수정된 파일이라 유지: $($kept -join ' · ')" -ForegroundColor Yellow }
  if ($fail.Count) {
    Write-Host "  ! $($Asset.Name) — 원본에서 빠진 파일을 정리하지 못함: $($fail -join ' · ')" -ForegroundColor Red
    $Fails.Add("$($Asset.Name) (원본에서 빠진 파일 정리)")
  }
  foreach ($k in $src.Keys) {
    $p = Join-Path $Asset.To $k
    if (Test-Path -LiteralPath $p -PathType Leaf) { Set-LedgerRow $L 'file' $at $k 'assets' (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
  }
  $null = Save-PlantLedger $L
  return $swept
}

#endregion 파일
