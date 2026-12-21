# 걸음 「Claude 홈 설정」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

Assert-StepsDone 'keys'   # 자리 · 심은 값 · 안 밀 이름 목록(키 · 러너 값 · 사람이 친 값)으로 settings.json 에 밀고 걷는다
$homeAt  = ConvertTo-LedgerAt $homeCfg
New-Item -ItemType Directory -Path $homeDir -Force | Out-Null
$Ledger = Read-RunLedger $ClaudePlantLedger

# 읽기 — 바이트를 한 번 읽어 그 글을 고치고, 쓸 때 그 바이트와 다시 견준다(`Write-FileSafely`). 빈 파일은 빈 표로 읽는다 — 반쪽 쓰기의
#   가장 흔한 끝이 빈 파일이라, 「있음」으로 읽고 이 칸을 건너뛰면 사람이 둔 것을 잃은 자리가 그대로 남는다.
# 남기는 이름 — `$cfg` · `$homeBlank` · `$homeOld`
function Read-HomeSettings {
$cfg = $null
$homeOld = $null
$homeBlank = $false
if (Test-Path -LiteralPath $homeCfg) {
  try {
    $homeOld = [IO.File]::ReadAllBytes($homeCfg)
    $homeText = Read-TextOf $homeOld
    if ($homeText.Trim()) { $cfg = $homeText | ConvertFrom-Json } else { $cfg = [pscustomobject]@{}; $homeBlank = $true }
    if ($cfg -isnot [System.Management.Automation.PSCustomObject]) { throw '맨 위가 표가 아니다' }
    if ($homeBlank) { Write-Host '  ! 비어 있음 — 빈 설정으로 보고 필요한 항목을 추가' -ForegroundColor Yellow }
    else { Write-Host '  기존 설정 있음 — 그대로 두고 필요한 항목만 추가' }
  } catch {
    $cfg = $null
    # ⚠ **깨진 파일을 덮지 않는다.** 사람이 손댄 것이 거기 들어 있을 수 있고, 지우면 무엇을 잃었는지 물을 자리가 없다. 말하고 물러난다.
    Write-Host '  ! settings.json 을 읽지 못함 (형식 오류) — 변경하지 않음' -ForegroundColor Red
    $Fails.Add('홈 settings.json 을 읽지 못함')
  }
} elseif ($Uninstalling) {
  # 걷어내기는 없는 설정 파일을 짓지 않는다 — 걷을 것도 없다. `$cfg` 가 비어 아래 쓰기 칸(`if ($cfg)`)이 다 비켜선다.
  Write-Host '  설정 파일 없음 — 걷을 것 없음'
} else {
  # 새 파일에 옮기는 것은 이 걸음이 고른 씨앗의 맨 위 키뿐이다(`$HomeSeedKeys` — 이름은 여기, 값은 씨앗 `$HomeSeed`). 씨앗은
  #   사외 VDI 의 홈을 통째로 덮는 바탕이라 그 사람 취향의 키(테마 따위)도 들어, 다 옮기면 이 설치가 고른 적 없는 값을 심는다. `env` 는
  #   아래 기능 스위치 칸이 장부에 적으며 심고, `permissions` 는 아래 표(`$ClaudeHomePlants`)가 심는다 — 씨앗의 허용 줄은 설정 저장소의
  #   배포 스크립트를 여는 것이라 그 저장소의 세션 훅이 든다.
  $HomeSeedKeys = @('agentPushNotifEnabled', 'inputNeededNotifEnabled')
  $cfg = [pscustomobject]@{}
  if ($HomeSeed -and $HomeSeed.Obj) {
    foreach ($p in $HomeSeed.Obj.PSObject.Properties) {
      if ($HomeSeedKeys -ccontains $p.Name) { $cfg | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value }
    }
  } elseif ($HomeSeed) {
    Write-Host "  ! 홈 설정 씨앗을 읽지 못함 — $($HomeSeed.Why) · 빈 설정으로 만듦" -ForegroundColor Yellow
  }
  Write-Host '  설정 파일이 없어 씨앗으로 새로 만듦'
}
}
. Read-HomeSettings

# ── 기본 권한 모드 · 허용 규칙 — 심는 표 ( ㉲)─────────────────────────────────────────
# 기본 권한 모드(`permissions.defaultMode = bypassPermissions` — 권한 무시)는 Claude 를 고르면 심는다. 묻지도 분류기로 가르지도 않아
#   서브에이전트도 멈추지 않는다 — 편집 자동 승인(`acceptEdits`)은 허락 목록 밖 셸 명령마다 사람에게 물어 레인이 거기서 멈추고, 자동
#   모드(`auto`)는 회사 게이트웨이에서 분류기 판정이 끊겨 헛 멈춘다. 판이 값을 바꾸면 장부에 든 기존 우리 값 그대로인 것만 새 값으로
#   간다. 러너를 부르는 Bash 명령의 허락은 그 러너 스킬이 Claude 홈에 서는 조건(`$FreeSkills` 의 Claude 칸)에서 심는다 — 허락이 없으면
#   스킬이 시킨 호출마다 묻거나(편집 자동 승인) 분류기가 막는다(자동 모드).
# ⚠ **스킬이 Claude 에게 시키는 꼴(`pythonw "<스킬 폴더>/scripts/<러너>" …`)만 연다** — `python` 꼴을 열면 `python -c "…" agy_bg.py`
#   처럼 러너가 아닌 명령까지 분류기를 건너뛴다. 스킬 폴더는 홈마다 달라 `*` 로 파일 이름만 문다.
# 끝의 일곱 줄(`허용 규칙 — …`)은 러너와 상관없이 Claude 를 고른 모든 PC 에 심는다 — 자동 모드는 허용 목록에 안 맞는 도구 호출마다 분류기를 타는데
#   좁은 허용 규칙은 분류기 앞에서 풀려 그 시간을 던다. 연 것은 읽기 전용이거나 로컬에서 멱등인 꼴(이슈 읽기 · 원격 추적 참조만 바꾸는 `git fetch` ·
#   별표 없는 버전 · 도움말 명령 · 임시 폴더 읽기)뿐이고, 도구가 없는 PC 에서는 맞는 호출이 없어 해롭지 않으니 조건은 Claude 를 고른 것 하나다.
# ⚠ **쓰기 동사와 해석기 와일드카드는 이 표에 안 든다** — `gh issue comment` · `git push` · `python -c` 꼴을 규칙으로 열면 분류기를 건너뛰어 그대로
#   돈다. 접두 규칙이 못 막는 깃발(`git fetch --upload-pack=<명령>`)이 남는 줄은 알고 연다. `Label` 은 설치 창과 끝 검증이 그 줄을 부르는 이름이다.
# ⚠ **우리 것은 장부에 든 것뿐이다** — 사람이 그 모드를 고르면 Claude 도 같은 값을 적어, 값이 같다는 것으로는 못 가른다. 그래서 없을
#   때만 심고 그때 적는다(guard 꼴 · 같은 값을 우리 것으로 안 받는다). 조건이 빠지면 장부에 든 것 가운데 지금 값이 우리 값 그대로인 것만
#   걷고, 사람이 바꾼 것은 값을 두고 장부에서만 뺀다. 장부에 있는데 이 표에 없는 줄(물러난 것)도 같은 자로 걷는다. 지워진 것은 다음
#   설치가 다시 심는다 — 끄는 길은 다른 `defaultMode` 값이나 `permissions.deny` 다.
# 장부는 설치기 제 자리(자동 실행 기록 · 값 파일이 사는 폴더)에 둔다 — 중립 한 벌은 갈 곳 표의 손 몫이라 설치기가 그 자리를
#   들면 안 된다(갈 곳 표 손 검사 ⑰).
# `Env` 인 줄은 `permissions` 밖, 이 파일의 `env` 칸에 서는 이름이다 — 같은 guard 꼴 · 같은 장부(자리 settings-env · 심은 손 `plants-env`)로
#   심고 걷는다. 서브에이전트 캐시 수명(`CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL = 1h`)이 그 줄이다. 서브에이전트 · 맡긴
#   레인은 구독에서도 캐시가 5분이라(메인 대화는 1시간), 사람이 몇 분 사이를 두고 레인에 말을 이으면 이어 받을 때마다 대화 전체를 캐시 없이 다시
#   읽는다. 1시간은 캐시 쓰기 값이 더 비싸 한 시간 안에 다시 잇는 레인에서 값을 한다. 설정 키(`subagentPromptCacheTtl`)가 아니라 환경변수로 두는
#   것은 레인을 잇는 훅이 같은 값을 환경에서 읽기 때문이다 — 하네스도 환경변수를 그 키보다 먼저 본다(`FORCE_PROMPT_CACHING_5M` 만 이긴다).
# ⚠ **사람이 둔 그 설정 키는 지우지 않고 이기지도 않는다** — 환경변수가 키를 이기므로, 키가 우리 값과 다른 값으로 서 있으면 그 사람의 선택으로
#   보고 이 이름을 안 심는다(`Yield` · 이미 심은 우리 값은 장부로 걷는다). 같은 값이면 심는다 — 훅이 환경에서 그 값을 읽는다.
# 그 줄은 게이트웨이를 안 쓰는 자리(사외)에만 심는다. 게이트웨이를 쓰는 자리(`$useGateway`)에는 서브에이전트도 메인 대화
#   (`ENABLE_PROMPT_CACHING_1H`)도 1시간을 안 심는다 — 1시간 캐시 쓰기는 기본 입력의 2배(5분은 1.25배)라 같은 접두사가 5–60분 사이를 두고 다시
#   갈 때만 값을 하는데, 게이트웨이가 이 수명을 지키는지는 확인되지 않았다. 그 자리에서는 장부에 든
#   우리 값만 걷히고, 사람이 둔 값은 장부에 없어 그대로 선다.
# 붙인 폴더의 지시 글(`CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD = 1`)도 `Env` 줄이다. 세션에 다른 저장소를 붙이면(VS Code 작업 영역의
#   다른 폴더 · `--add-dir`) Claude 는 그 폴더의 스킬은 싣지만 `.claude/CLAUDE.md` 는 이 이름이 있을 때만 싣는다. 자리와 무관하게 Claude 를
#   고르면 심는다.
# 자동 압축 창(`CLAUDE_CODE_AUTO_COMPACT_WINDOW = 350000`)은 게이트웨이를 쓰는 자리에만 심는다. 거기서 Claude Code 는 1M 창으로 열리고, 저절로
#   고르는 창(`auto`)은 판과 모델 이름에 따라 400k 이기도 1M 이기도 해서(옛 판 · 알아보지 못하는 게이트웨이 별칭은 1M — 960k 근처에서야 압축)
#   압축 자리가 PC 마다 갈린다. 이 이름은 판과 이름에 상관없이 같은 자리(약 317k)에서 압축하게 한다. 컨텍스트 알림 훅이 같은 이름을 읽어 알림을
#   압축 앞으로 당긴다.
# ⚠ **이 환경변수는 `/autocompact` 와 `autoCompactWindow` 를 이긴다**(이 이름이 서면 `/autocompact` 는 저장도 안 한다) — 그래서 사람이 저장해 둔
#   창(맨 위 `autoCompactWindow` · 모델마다 `modelSettings.<모델>.autoCompactWindow`)이 다른 값이면 안 심는다(`Yield`). 심은 뒤에 창을 바꾸려면
#   `env` 의 이 값을 고친다 — 사람이 고친 값은 두고, 사외로 옮기면 우리 값만 걷는다.
$ClaudeHomePlants = @(
  @{ Label = '기본 권한 모드';            Key = 'defaultMode'; Value = $ClaudePermissionMode; Want = [bool]$hostClaude }
  @{ Label = 'agy 러너 허락';             Key = 'allow';       Value = 'Bash(pythonw *agy_bg.py *)'
     Want = [bool]($FreeSkills -and $FreeSkills['agy-background'].Claude) }
  @{ Label = 'Codex · Copilot 러너 허락'; Key = 'allow';       Value = 'Bash(pythonw *codex_copilot_bg.py *)'
     Want = [bool]($FreeSkills -and $FreeSkills['codex-copilot-background'].Claude) }
  @{ Label = '허용 규칙 — gh issue view (읽기)';     Key = 'allow'; Value = 'Bash(gh issue view *)';           Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — git fetch (원격 추적만)';  Key = 'allow'; Value = 'Bash(git fetch *)';               Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — codex --version';          Key = 'allow'; Value = 'Bash(codex --version)';           Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — agy --version';            Key = 'allow'; Value = 'Bash(agy --version)';             Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — agy --help';               Key = 'allow'; Value = 'Bash(agy --help)';                Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — Git Bash 임시 폴더 읽기';  Key = 'allow'; Value = 'Read(//tmp/**)';                  Want = [bool]$hostClaude }
  @{ Label = '허용 규칙 — 윈도 임시 폴더 읽기';      Key = 'allow'; Value = 'Read(~/AppData/Local/Temp/**)';   Want = [bool]$hostClaude }
  @{ Label = '서브에이전트 캐시 1시간'; Key = 'CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL'; Value = '1h'; Env = $true; Yield = 'subagentPromptCacheTtl'
     Want = [bool]($hostClaude -and -not $useGateway) }
  @{ Label = '붙인 폴더의 지시 글';     Key = 'CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD'; Value = '1'; Env = $true; Want = [bool]$hostClaude }
  @{ Label = '자동 압축 창 (사내)';     Key = 'CLAUDE_CODE_AUTO_COMPACT_WINDOW'; Value = '350000'; Env = $true
     Yield = @('autoCompactWindow', 'modelSettings.*.autoCompactWindow'); Want = [bool]($hostClaude -and $useGateway) }
)

# 맡기기 러너 값 — 이름마다 두 자리 표가 그 이름에 준 값들(이름 → 값 목록 · `Get-SiteValues`). 아래 「env 밀기」가 이 이름들을 안 밀고,
#   「러너 값 사본」이 이 값으로 우리 것을 가른다. ⚠ 손 목록으로 적지 않는다 — 표에 이름이 느는 날 손 목록만 안 늘어 그 이름이 다시
#   밀린다. 맡기기 모델 표는 맡기기를 안 고른 판에도 읽는다(「키와 값」) — 못 읽은 판에만 그 표의 이름이 비어 온다.
$RunnerEnvValues = Get-SiteValues @($AgyModelVarsBySite, $CcBgVarsBySite)

$homeWrote = $null
if ($cfg) {
  $wantEnv = (Read-Directive $DistEnvFile 'settings-env') -eq 'yes'
  $dirty = $homeBlank

  # env 칸을 먼저 세운다 — 아래 둘(기능 스위치 · 게이트웨이 값)이 같은 자리에 쓴다.
  if (-not $cfg.PSObject.Properties['env']) {
    $cfg | Add-Member -NotePropertyName env -NotePropertyValue ([pscustomobject]@{}) -Force
  }
  # 이 파일의 칸을 읽고 쓰는 손 — 장부 손이 부른다. 메모리의 `$cfg` 만 고치고 파일은 이 걸음 끝에서 한 번 쓴다. 장부 손이 무엇을 바꿨으면
  #   그 파일을 쓴다(`$HomeChanged`).
  $EnvGet    = { param($n) Get-SettingsSlot $cfg 'settings-env' $n }
  $EnvSet    = { param($n, $v) $cfg.env | Add-Member -NotePropertyName $n -NotePropertyValue $v -Force; $true }
  $EnvRemove = { param($n, $v) $cfg.env.PSObject.Properties.Remove($n); $true }
  $HomeChanged = { param($r) [bool]($r.Planted.Count + $r.Replaced.Count + $r.Removed.Count) }

  # 클라이언트 기능 스위치 — 자리도 값 파일도 안 탄다. 선언은 홈 설정 씨앗의 `env`(`$Features`)이고, 씨앗에서 뺀 스위치는 장부로 걷는다.
  #   씨앗을 못 읽은 판은 안 건드린다 — 그 판의 선언이 없다.
  if ($null -eq $Features) {
    Write-Host "  ! 기능 스위치 — 홈 설정 씨앗을 읽지 못해 변경하지 않음$(if ($HomeSeed -and $HomeSeed.Why) { " ($($HomeSeed.Why))" })" -ForegroundColor Yellow
  }
  # 걷어내기는 스위치를 하나도 안 심는다 — 빈 선언을 다 든 것으로 넘겨 장부의 우리 스위치를 다 걷는다.
  $fx = Sync-Planted -Ledger $Ledger -Place 'settings-env' -At $homeAt -By 'features' -Want $(if ($Uninstalling -or $null -eq $Features) { [ordered]@{} } else { $Features }) `
          -Complete ($Uninstalling -or $null -ne $Features) -Get $EnvGet -Set $EnvSet -Remove $EnvRemove -Where '기능 스위치 · env' -Speak
  if (& $HomeChanged $fx) { $dirty = $true }

  # 고를 모델 목록 — **게이트웨이에 닿는 자리에만 선다** (선언은 위 `$ModelPicker`). 사외면 선언이 비어 우리가 둔 목록을 걷는다 — 사내에서
  #   쓰고 사외로 간 기계에 그 줄이 남으면 구독으로 못 부르는 것이 목록에 선다.
  # `$useGateway` 가 자리 판정을 이미 들고 있다 — 두 자리가 재면 한쪽이 낡아 여기서 다시 안 잰다.
  # ⚠ **사람이 둔 목록은 안 덮고 안 걷는다** — 우리 것은 장부에 든 목록 그대로인 것뿐이다. 판이 목록을 바꾸면 장부의 기존 목록
  #   그대로인 것만 새 목록으로 간다. 장부를 처음 세우는 판은 호환 형식으로 덮고 적는다 — 기존 설정에 둔 목록은 기록이 없어 사람 것과 못 가르고,
  #   그대로 두면 기존 설치본의 목록이 사람 것으로 굳는다.
  $pickWant = [ordered]@{}
  # 고를 모델 목록을 장부로 맞춘다
  # 남기는 이름 — `$dirty`
  function Sync-HomeModelPicker {
  if ($useGateway) {
    $want = $ModelPicker | ForEach-Object { [pscustomobject]$_ }
    $pickerObj = [pscustomobject]@{ options = @($want); replaceBuiltInOptions = $ModelPickerOnly }
    $pickWant['modelPicker'] = [string]($pickerObj | ConvertTo-Json -Depth 10 -Compress)
  }
  $pick = Sync-Planted -Ledger $Ledger -Place 'settings' -At $homeAt -By 'model-picker' -Want $pickWant `
            -Mode $(if ($Ledger.Migrating) { 'overwrite' } else { 'guard' }) `
            -Get { param($n) Get-SettingsSlot $cfg 'settings' $n } `
            -Set { param($n, $v) $cfg | Add-Member -NotePropertyName modelPicker -NotePropertyValue ($v | ConvertFrom-Json) -Force; $true } `
            -Remove { param($n, $v) $cfg.PSObject.Properties.Remove('modelPicker'); $true } `
            -Label @{ modelPicker = '모델 목록' } -Where 'modelPicker' -Speak -SayKept
  if (& $HomeChanged $pick) { $dirty = $true }
  elseif ($useGateway -and -not $pick.Kept.Count -and -not $pick.Unread.Count) { Write-Host '  모델 목록 — 이미 설정됨' }
  }
  . Sync-HomeModelPicker

  # WebFetch 검증 건너뛰기 — **사내 자리에만 켠다** .
  # 사내 망이 `api.anthropic.com` 을 SNI 로 끊어, WebFetch 가 가져오기 전에 묻는 Anthropic 차단 목록 조회
  # (`/api/web/domain_info`)가 늘 져 열리는 주소도 못 가져온다. 이 키가 그 조회를 건너뛴다(Claude Code 설정 스키마의 키 · 2.1.293 에서 확인).
  # ⚠ **망 자리로 가른다 — 게이트웨이가 아니다.** 끊는 것은 사내 망 장비라 `$inside` 를 본다.
  # 잃는 것은 Anthropic 의 페치 차단 목록 검사다 — 그래서 사외에서는 안 켜고, 우리가 켠 값(참)이 남았으면 걷는다(거짓이나 다른 값은 사람이
  #   둔 것이라 안 건드린다).
  $skipOn = $cfg.PSObject.Properties['skipWebFetchPreflight'] -and ($cfg.skipWebFetchPreflight -eq $true)
  # WebFetch 검증 건너뛰기를 맞춘다
  # 남기는 이름 — `$dirty`
  function Sync-WebFetchPreflight {
  if ($inside) {
    if ($skipOn) {
      Write-Host '  WebFetch 검증 건너뛰기 — 이미 켜져 있음'
    } else {
      $cfg | Add-Member -NotePropertyName skipWebFetchPreflight -NotePropertyValue $true -Force
      $dirty = $true
      Write-Host '  WebFetch 검증 건너뛰기 — 켬 (사내 네트워크가 그 확인 요청을 차단함)' -ForegroundColor Green
    }
  } elseif ($skipOn) {
    $cfg.PSObject.Properties.Remove('skipWebFetchPreflight')
    $dirty = $true
    Write-Host '  WebFetch 검증 건너뛰기 — 제거함 (사외에서는 그 확인이 정상 동작함)' -ForegroundColor Green
  }
  }
  . Sync-WebFetchPreflight

  # 기본 권한 모드 · 허용 규칙 · env 의 이름 — 위 표(`$ClaudeHomePlants`)대로 장부 손이 심고 장부에 든 우리 것만 걷는다(guard 꼴 · 표의 값이 바뀌면
  #   장부의 기존 우리 값 그대로인 것만 새 값으로 간다). `permissions` 가 표가 아니거나 `allow` 가 목록이 아니면 그 칸을 안 건드리고 장부는
  #   잇는다 — 사람이 고친 뒤 다음 설치가 맞춘다. 장부는 설정을 쓴 뒤에 쓴다(이 걸음 끝).
  $permWant = [ordered]@{}; $allowWant = [ordered]@{}; $envWant = [ordered]@{}
  # 기본 권한 모드 · 허용 규칙 · env 이름을 장부로 심고 걷는다
  # 남기는 이름 — `$dirty`
  function Sync-HomePermissions {
  foreach ($p in @($ClaudeHomePlants | Where-Object { $_.Want })) {
    if ($p.Env) {
      $yield = if ($p.Yield) { Find-SettingYield $cfg $p.Yield $p.Value }
      if ($yield) { Write-Host "  $($p.Label) — 사용자가 설정한 $yield 가 있어 $($p.Key) 를 설정하지 않음 (사용자 설정을 따름)"; continue }
      $envWant[$p.Key] = $p.Value
    }
    elseif ($p.Key -ceq 'allow') {
      if (-not $allowWant.Contains('permissions.allow')) { $allowWant['permissions.allow'] = @() }
      $allowWant['permissions.allow'] += $p.Value
    } else { $permWant["permissions.$($p.Key)"] = $p.Value }
  }
  $PermGet = { param($n) Get-SettingsSlot $cfg 'settings' $n }
  $PermBox = {
    if (-not $cfg.PSObject.Properties['permissions']) { $cfg | Add-Member -NotePropertyName permissions -NotePropertyValue ([pscustomobject]@{}) -Force }
    $cfg.permissions
  }
  $PermTidy = { if ($cfg.PSObject.Properties['permissions'] -and -not @($cfg.permissions.PSObject.Properties).Count) { $cfg.PSObject.Properties.Remove('permissions') } }
  $pm = Sync-Planted -Ledger $Ledger -Place 'settings' -At $homeAt -By 'permissions' -Names @('permissions.defaultMode') -Want $permWant -Mode 'guard' `
          -Get $PermGet -Set { param($n, $v) (& $PermBox) | Add-Member -NotePropertyName defaultMode -NotePropertyValue $v -Force; $true } `
          -Remove { param($n, $v) $cfg.permissions.PSObject.Properties.Remove('defaultMode'); & $PermTidy; $true } `
          -Label @{ 'permissions.defaultMode' = '기본 권한 모드' } -Where 'permissions.defaultMode' -Speak -SayKept -ShowValue
  # 허용 줄은 줄마다 표의 `Label` 로 알린다 — `Sync-Planted` 의 이름표는 이름(`permissions.allow`) 하나뿐이라 줄을 못 가른다. 그래서 `-Speak` 를
  #   빼고 심고 걷는 손이 찍는다. 표에 없는 줄(물러난 것)과 칸 전체의 말(못 읽음 · 사람이 걷어 둠)은 이름표 `Claude 허용 규칙` 이다.
  $AllowSay = {
    param([string]$v, [bool]$planted)
    $row = @($ClaudeHomePlants | Where-Object { $_.Key -ceq 'allow' -and $_.Value -ceq $v }) | Select-Object -First 1
    $what = if ($planted) { "설정함 ($v)" } else { "제거함 (이전 설치가 설정한 $v · 이번에는 사용 안 함)" }
    Write-Host "  $(if ($row) { $row.Label } else { 'Claude 허용 규칙' }) — $what (permissions.allow)" -ForegroundColor Green
  }
  $pa = Sync-Planted -Ledger $Ledger -Place 'settings' -At $homeAt -By 'permissions' -Names @('permissions.allow') -Want $allowWant -Mode 'guard' -List `
          -Get $PermGet `
          -Set { param($n, $v) $box = & $PermBox; $box | Add-Member -NotePropertyName allow -NotePropertyValue @(@($box.allow | Where-Object { $null -ne $_ }) + $v) -Force; & $AllowSay $v $true; $true } `
          -Remove {
            param($n, $v)
            $left = @(@($cfg.permissions.allow) | Where-Object { $null -ne $_ -and $_ -cne $v })
            if ($left.Count) { $cfg.permissions | Add-Member -NotePropertyName allow -NotePropertyValue $left -Force }
            else { $cfg.permissions.PSObject.Properties.Remove('allow') }
            & $PermTidy; & $AllowSay $v $false; $true } `
          -Label @{ 'permissions.allow' = 'Claude 허용 규칙' } -Where 'permissions.allow' -SayKept
  # env 칸의 이름(`Env` 줄) — 이름표는 표의 `Label` 에 이름을 붙인다. 표에서 물러난 이름은 이름표가 없어 이름으로 알린다.
  $envLabel = @{}
  foreach ($p in @($ClaudeHomePlants | Where-Object { $_.Env })) { $envLabel[$p.Key] = "$($p.Label) ($($p.Key))" }
  $pe = Sync-Planted -Ledger $Ledger -Place 'settings-env' -At $homeAt -By 'plants-env' -Want $envWant -Mode 'guard' `
          -Get $EnvGet -Set $EnvSet -Remove $EnvRemove -Label $envLabel -Where 'settings.json 의 env' -Speak -SayKept -ShowValue
  if ((& $HomeChanged $pm) -or (& $HomeChanged $pa) -or (& $HomeChanged $pe)) { $dirty = $true }
  elseif (@($ClaudeHomePlants | Where-Object { $_.Want }).Count -and
          -not ($pm.Kept.Count + $pm.Unread.Count + $pa.Unread.Count + $pe.Kept.Count + $pe.Unread.Count)) {
    Write-Host '  기본 권한 모드 · 허용 규칙 · env 의 이름 — 이미 설정됨'
  }
  }
  . Sync-HomePermissions

  # 러너 값 사본 — 이 파일에 맡기기 러너 이름(`$RunnerEnvValues`)이 있으면 판마다 맞춘다. 이 칸은 그 이름을 안 밀지만, 그 이름을
  #   밀던 판(장부가 서기 전)이 남긴 줄이나 사람이 넣은 줄이 있을 수 있다.
  # ⚠ **`$Planted` 도 `#settings-env` 도 안 묻는다.** 사용자 환경이 이미 맞는 재설치는 아무것도 안 심어, 심은 이름만 훑는 꼴로는 바로
  #   그 판에 사본이 그대로 남는다.
  # 우리 것이라는 근거는 값이다 — 두 자리 표 어느 쪽이든 그 이름의 값과 글자까지 같으면 걷는다. 다르면 사람이 고른 값으로 보고 둔 채
  #   알린다 — 사람의 선택이 이기고 실패가 아니다. 이 파일의 값이 이기므로 그 세션의 러너가 그 값으로 나간다는 것까지 말한다.
  # ⚠ **알리는 것은 한 번이다** — 알린 값은 장부에 `seen` 으로 적고, 그 값 그대로면 다음 판은 다시 안 알린다. 값이
  #   바뀌거나 사라지면 그 기록을 뺀다(다시 서면 다시 알린다).
  # 남기는 이름 — `$dirty`
  function Sync-RunnerEnvCopies {
  if ($cfg.PSObject.Properties['env']) {
    $seenRows = @(Find-LedgerRows $Ledger 'settings-env' $homeAt 'seen')
    foreach ($p in @($cfg.env.PSObject.Properties)) {
      if (-not $RunnerEnvValues.ContainsKey($p.Name)) { continue }
      if ($p.Value -is [string] -and $RunnerEnvValues[$p.Name] -ccontains $p.Value) {
        $cfg.env.PSObject.Properties.Remove($p.Name)
        $dirty = $true
        Write-Host "  $($p.Name) — settings.json 에서 제거함 (위임 실행 값은 사용자 환경 변수에 둠)" -ForegroundColor Green
      } else {
        $shown = Get-SettingsSlot $cfg 'settings-env' $p.Name
        if (@($seenRows | Where-Object { $_.Name -ceq $p.Name -and (Test-SameText $_.Value $shown) }).Count) { continue }
        Write-Host "  ! $($p.Name) 이 settings.json 에 설치기 목록에 없는 값($($p.Value))으로 있음 — 사용자가 정한 값으로 보고 유지" -ForegroundColor Yellow
        Write-Host "     CLI · VS Code 세션이 실행하는 위임 도구는 이 값을 씁니다. 설치기 값으로 되돌리려면 이 줄을 지우세요 — 위치: $homeCfg  (env 항목)"
        Set-LedgerRow $Ledger 'settings-env' $homeAt $p.Name 'seen' $shown
      }
    }
    foreach ($r in $seenRows) {
      if (-not (Test-SameText (Get-SettingsSlot $cfg 'settings-env' $r.Name) $r.Value)) { [void]$Ledger.Rows.Remove($r) }
    }
  }
  }
  . Sync-RunnerEnvCopies

  # 안 밀기로 한 이름(`$SettingsEnvSkip` — 회사 키와 그 별칭 둘)이 남아 있으면 걷는다 — 심는 자리를 줄였으면 걷는 자리가 선다. 안
  #   걷으면 그 이름을 밀던 배포본으로 깐 기계는 키를 그대로 든다. 여기는 이름 대신 자리가 물러난 것이다.
  # ⚠ **회사 키일 때만 걷고, 이번 판에 심었나는 안 묻는다.** 우리 것인가는 값이 가른다(`Test-CompanyKey` · 「키와 값」의 「회사 키」
  #   칸) — 심은 이름만 훑으면 그 도구를 안 세우는 판과 사외 판에 회사 키가 이 파일에 남는다. 다른 값은 사람 것이다. 이번에 심은
  #   이름이면 이 파일의 값이 이겨 방금 심은 키를 가리므로 빨갛게 문다. 안 심은 이름은 두고 이름을 댄다(`ANTHROPIC_` 는 아래 「홀로
  #   있다」 칸이 든다). 키는 장부 밖이다 — 평문을 하나 더 두지 않는다.
  # 이 파일에서 우리 주소와 짝으로 선 키(사외 판)는 「키와 값」의 「회사 키」 칸이 이미 회사 키로 세우고 덩이에 두었다.
  # 남기는 이름 — `$dirty`
  function Remove-SettingsKeyCopies {
  if ($cfg.PSObject.Properties['env']) {
    foreach ($k in $SettingsEnvSkip) {
      if (-not $cfg.env.PSObject.Properties[$k]) { continue }
      if (Test-CompanyKey ([string]$cfg.env.$k)) {
        $cfg.env.PSObject.Properties.Remove($k)
        $dirty = $true
        Write-Host "  $k — settings.json 에서 제거함 (회사 키는 이 파일에 두지 않음)" -ForegroundColor Green
      } elseif ($Planted.ContainsKey($k)) {
        Write-Host "  ! $k 이 settings.json 에 다른 값으로 있음 — 설정한 값보다 우선 적용됨" -ForegroundColor Red
        Write-Host "     위치: $homeCfg  (env 항목)"
        $Fails.Add("$k 이 settings.json 에 다른 값으로 있음")
      } elseif ($k -notlike 'ANTHROPIC_*') {
        Write-Host "  $k — settings.json 에 설치기가 넣지 않은 값이 있음 · 그대로 유지"
      }
    }
  }
  }
  . Remove-SettingsKeyCopies

  # 사외면 프록시 주소와 사내 전용 이름도 이 파일에서 걷는다 — 걷는 자리가 둘이라는 말이 여기에도 선다. 밀기는 더하기만 해서
  #   안 밀기로 한 이름은 스스로 사라지지 않고, 아래 「홀로 있다」는 `ANTHROPIC_` 만 물어 `GOOGLE_GEMINI_BASE_URL` 같은 것을 못 잡는다.
  # ⚠ **걷어도 되나는 `Test-OurGatewayUrl` · `Test-OurProxyEntry` · `Test-OurInsideOnlyEntry` 가 판다 — 「사외로 간 자리의 사내 잔재」
  #   칸과 같은 문이다.** 판정을 여기 따로 적으면 이름 울타리가 한쪽에서 빠져 남의 값을 지운다. 왜 그 물음인지는 그 함수 머리가 든다.
  #   게이트웨이 주소는 「키와 값」이 사외에서 값 파일 표(`$fromFile`)에서 버린 이름이라 `Test-OurProxyEntry` 로는 못 가르고, 「회사 키」
  #   칸이 모은 우리 주소(`$OurGatewayUrls`)와 글자로 견준다. 다른 주소는 루프백이어도 두고, 아래 「홀로 있다」가 그 이름을 댄다.
  #   이 칸이 든 이름(짐의 값 파일이 든 이름 가운데 이 자리가 안 심은 것)은 아래 「env 밀기」의 장부 손이 기록만 잇는다.
  # ⚠ **훑는 목록을 먼저 뜬다** — 도는 중에 지우면 열거가 깨진다.
  # 남기는 이름 — `$dirty`
  function Remove-OffsiteSettingsEnv {
  if (-not $useGateway -and $cfg.PSObject.Properties['env']) {
    foreach ($p in @($cfg.env.PSObject.Properties)) {
      # 까닭마다 말이 다르다 — 로그를 읽는 사람이 주소가 죽어서인지, 이름이 사외에서 뜻이 없어서인지 가른다.
      $why = ''
      if ($p.Name -ceq 'ANTHROPIC_BASE_URL') {
        if (-not (Test-OurGatewayUrl ([string]$p.Value) $OurGatewayUrls)) { continue }
        $why = '사외에서는 게이트웨이를 쓰지 않음'
      }
      elseif (Test-OurProxyEntry $p.Name $p.Value $fromFile)  { $why = '사외에서는 프록시를 쓰지 않음' }
      elseif (Test-OurInsideOnlyEntry $p.Name $fromFile)  { $why = '사내 전용' }
      else { continue }
      $cfg.env.PSObject.Properties.Remove($p.Name)
      $dirty = $true
      Write-Host "  $($p.Name) — settings.json 에서 제거함 ($why)" -ForegroundColor Green
    }
  }
  }
  . Remove-OffsiteSettingsEnv

  # env 밀기 — 선언은 이번 판에 사용자 환경에 심은 값(`$Planted`)에서 키 · 맡기기 러너 값 · 물음에 사람이 친 값을 뺀 것이다(`#settings-env = yes` 일 때만 ·
  #   ). 장부 손이 민 것을 적고, 선언에서 빠진 우리 값(값 파일 · 표에서 걷힌 이름 · `#settings-env` 를 뺀 판 · 이 자리가 안
  #   심는 이름)을 장부의 그 값 그대로일 때 걷는다(⑦ ⑧). 사외 판에서 짐의 값 파일이 든 이름인데 이 자리가 안 심은 것은 바로 위 칸이 값으로
  #   가른다 — 장부는 기록만 잇는다(`-Owned`). 짐의 값 파일이 없는 판은 걷지 않는다(`$DistComplete`).
  # 게이트웨이에서 그 값이 세션에 실제로 이기나는 사내 PC 에서 사람이 한 판 잰다( 가-1 끝).
  $pushWant = [ordered]@{}
  # env 를 장부로 민다
  # 남기는 이름 — `$dirty` · `$push`
  function Sync-SettingsEnvPush {
  if ($wantEnv) {
    foreach ($k in @($Planted.Keys | Sort-Object)) {
      if ($SettingsEnvSkip -contains $k) { continue }
      if ($RunnerEnvValues.ContainsKey($k)) { continue }
      if ($HumanValueNames -contains $k) { continue }   # 물음에 사람이 친 값 — 「값 파일 이름의 장부」의 ⚠
      $pushWant[$k] = $Planted[$k]
    }
  }
  # 걷어내기는 `-Owned` 를 안 쓴다 — 「키와 값」의 장부 칸과 같은 까닭(짐의 나머지 이름을 장부 값 그대로일 때 걷는다).
  $push = Sync-Planted -Ledger $Ledger -Place 'settings-env' -At $homeAt -By 'env-push' -Want $pushWant -Complete ([bool]$DistComplete) `
            -Get $EnvGet -Set $EnvSet -Remove $EnvRemove -Where 'settings.json 의 env' `
            -Owned { param($n, $c) (-not $Uninstalling) -and (-not $useGateway) -and ($DistNames -contains $n) -and -not $Planted.ContainsKey($n) }
  if (& $HomeChanged $push) { $dirty = $true }
  if ($pushWant.Count) { Write-Host "  env 항목 $($pushWant.Count)개 설정함 (#settings-env = yes · 키와 위임 실행 값은 환경 변수에만 둠)" -ForegroundColor Green }
  elseif (-not $wantEnv) { Write-Host '  env 항목은 설정하지 않음 — 설정 파일에 #settings-env 가 없음 · 이전 설치가 넣은 값은 제거' }
  }
  . Sync-SettingsEnvPush
  foreach ($k in $push.Removed) { Write-Host "  $k — settings.json 에서 제거함 (이전 설치가 넣은 값 · 이번에는 사용 안 함)" -ForegroundColor Green }

  # 우리가 안 민 `ANTHROPIC_` 이름이 남아 있으면 문다(「홀로 있다」) — 사내 안내 문서가 손으로 적으라고 하는 자리라, 앞선 값이 남으면 그쪽이
  #   이겨 방금 심은 것이 가려진다. 지우지는 않는다 — 사람이 뜻을 두고 넣었을 수 있다. 우리 것은 장부에 든 밀기 줄이다(바로 위 칸이 이번
  #   판에 민 것을 적었다).
  # 남기는 이름 — 없음
  function Test-LoneAnthropicEnv {
  if ($cfg.PSObject.Properties['env']) {
    $pushedNow = @(Find-LedgerRows $Ledger 'settings-env' $homeAt 'env-push' | ForEach-Object { $_.Name })
    foreach ($p in $cfg.env.PSObject.Properties) {
      if ($p.Name -notlike 'ANTHROPIC_*') { continue }
      if ($pushedNow -contains $p.Name) { continue }
      Write-Host "  ! $($p.Name) 이 settings.json 에만 있음 — 설치기가 설정한 값보다 우선 적용될 수 있음" -ForegroundColor Red
      Write-Host "     위치: $homeCfg  (env 항목)"
      $Fails.Add("$($p.Name) 이 settings.json 에만 있음")
    }
  }
  }
  . Test-LoneAnthropicEnv

  # ── 걷힌 Tavily 키 안내 — 이전 배포본이 홈 SessionStart 에 심은 한 줄을 걷는다 ──────────────────────
  # 웹 검색 · 웹 가져오기가 대부분 서서 Tavily 키가 여는 덤(사이트 지도 · 크롤 · 리서치)의 값이 작고, 웹이 못 닿은 자리의
  #   다른 길은 모델이 먼저 대거나 사람이 한 번 짚는 몫이다(사내 검색은 agy 로 간다). 그래서 안내는 안 심는다.
  # ⚠ **우리가 심은 항목만 걷는다** — 그 명령 끝의 표지(`tavily-key-hint`)로 알아본다. 표지가 없는 SessionStart 항목은
  #   사람 것이거나 설정 저장소 훅의 것이라 안 건드린다.
  # 남기는 이름 — `$dirty`
  function Remove-TavilyHint {
  if ($cfg.hooks -and $cfg.hooks.SessionStart) {
    $hintKept = @(); $hintDropped = 0
    foreach ($entry in @($cfg.hooks.SessionStart)) {
      if (-not $entry) { continue }
      $c = @($entry.hooks | Where-Object { $_ } | ForEach-Object { [string]$_.command })
      if (@($c | Where-Object { $_ -cmatch '#\s*tavily-key-hint\s*$' }).Count) { $hintDropped++ } else { $hintKept += $entry }
    }
    if ($hintDropped) {
      $cfg.hooks | Add-Member -NotePropertyName SessionStart -NotePropertyValue $hintKept -Force
      Write-Host '  Tavily 키 안내(SessionStart) — 더 이상 쓰지 않는 안내라 제거함' -ForegroundColor Green
      $dirty = $true
    }
  }
  }
  . Remove-TavilyHint

  # 바뀌었으면 settings.json 을 쓴다
  # 남기는 이름 — `$homeWrote`
  function Write-HomeSettings {
  if ($dirty -or -not (Test-Path -LiteralPath $homeCfg)) {
    # ⚠ **BOM 없이 쓴다.** PowerShell 5.1 의 `Set-Content -Encoding UTF8` 은 BOM 을 붙이는데,
    #   JSON 을 읽는 쪽이 그 세 바이트에 걸릴 수 있다. 설정이 통째로 안 읽히면 고장이 조용하다.
    # 갈아 끼워 쓴다(`Write-FileSafely`) — 읽은 뒤 Claude · 사람이 그 파일을 고쳤으면(raced) 이 판은 안 쓰고, 다음 판이 그 글 위에서 맞춘다.
    $json = $cfg | ConvertTo-Json -Depth 10
    $homeWrote = Write-FileSafely $homeCfg ((New-Object Text.UTF8Encoding($false)).GetBytes($json)) $homeOld
    switch ($homeWrote.Did) {
      { $_ -ceq 'written' -or $_ -ceq 'unlinked' } { Write-Host '  settings.json 저장함' -ForegroundColor Green }
      'raced'   { Write-Host "  ! settings.json — $($homeWrote.Why) · 이번에는 저장하지 않음 (다음 설치에서 맞춤 · $homeCfg)" -ForegroundColor Yellow }
      'linked'  { Write-Host "  ! settings.json — $($homeWrote.Why) · 이 위치는 직접 맞춰 주세요 ($homeCfg)" -ForegroundColor Yellow }
      'overrun' { Write-Host "  ! settings.json — $($homeWrote.Why) · 현재 내용 유지 ($homeCfg)" -ForegroundColor Yellow }
      default {
        Write-Host "  ! settings.json 을 저장하지 못함 — $($homeWrote.Why) ($homeCfg)" -ForegroundColor Red
        $Fails.Add('홈 settings.json 저장 실패')
      }
    }
  } else {
    Write-Host '  settings.json — 이미 설정됨 (변경 없음)'
  }
  }
  . Write-HomeSettings

  # 장부 — 설정을 쓴 뒤에만 이 걸음의 줄을 쓴다(못 썼으면 디스크의 장부 그대로다 — 장부가 설정보다 앞서지 않게).
  if (-not $homeWrote -or $homeWrote.Did -ceq 'written' -or $homeWrote.Did -ceq 'unlinked' -or $homeWrote.Did -ceq 'same') { $null = Save-PlantLedger $Ledger }
}
