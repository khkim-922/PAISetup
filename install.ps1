# 맨바닥 윈도우 PC 에서 **VS Code 의 Claude Code 확장이 돌게** 한다 — 기계를 세우는 층이다. 진입점은 `install.cmd`.
#
#   .\install.ps1                    깔고, 없는 값은 묻는다
#   .\install.ps1 -Yes               안 묻는다 — 값 파일이 다 들고 있을 때만 (자동화용)
#   .\install.ps1 -NoDevTools        git·python·gh 를 건너뛴다 (확장만 쓸 사람)
#   .\install.ps1 -DevTools          기록에 남은 위 끔을 되돌려 git·python·gh 를 깐다
#   .\install.ps1 -PersonalFor claude,codex,agy,copilot  제작자의 규범·룰·스킬을 그 도구에 (고른 것만 · 결정 0099 ·
#                                  설정 저장소를 넣었으면 그 저장소의 것이 간다 · 결정 0107)
#   .\install.ps1 -WithPersonalConfig  위를 Claude 에만 (옛 자동 실행 기록이 드는 칸 — 아래 「옛 제작자 칸」)
#   .\install.ps1 -NoLaunch          끝에 창을 안 띄운다 (기본은 띄운다)
#   나머지 칸은 `param` 바로 위의 칸별 설명이 든다.
#
# 내는 것 — 프로그램 · VS Code 확장 · CLI · 사용자 환경변수 · 도구 홈 설정. 화면에는 걸음마다 `[n/N] 이름` 머리줄과 걸린
#   초를 찍고, 끝에 재서 [O]/[X] 를 찍는다. 메모리(세션 기록)는 안 깐다 — 저장소마다 슬러그 폴더에 서는 것이라 저장소를
#   다루는 `deploy.ps1` 의 몫이다.
#
# 값은 이 파일에 없다 — 이름과 설명만 들고, 값은 옆의 `install.env`(`이름=값` 한 줄씩 · `secrets.env` 와 같은 꼴)나 사람의
#   입력에서 온다. 그래서 한 몸통이 두 갈래를 다 든다: 값 파일을 든 사람은 아무것도 안 묻고 지나가고, 값이 모자란 사람은
#   묻는 것에 답하면 선다(**몸통은 이름을 모른다**). 다만 자리를 재는 줄(`#site-probe`)은 값 파일이 꼭 든다 — 없으면 사내 · 사외를
#   못 갈라 아무것도 안 깔고 멈춘다(「준비」의 「자리」 칸).
#   값 파일이 `#config-repo` 를 들면 다 세운 뒤 그 저장소를 받고, 뿌리에 훅(`.claude/hooks/session-start.sh` — 우리 옛 세대
#   사본이면 지금 판으로 간 뒤)이 있으면 `--install` 로 부른다 — 사람에게 딸린 것(git 신원 · 형제 저장소 · 개인 키 · 배포)은
#   그쪽이 든다.
# ⚠ **개인 정보를 이 파일에 넣지 않는다** — 계정 · 저장소 이름 · 키 · 사용자명 · 게이트웨이 주소 어느 것도. 이 파일은 공개
#   저장소에 살고 설치본(Setup.exe)의 짐에 그대로 실려 남의 PC 로 가므로, 하나라도 들면 그대로 따라 나간다.

# 칸별 설명
#   `-EnvFile` — 화면 껍데기(`install.ui.ps1`)가 사람이 넣은 값을 임시 파일로 건넨다. 몸통은 평소처럼 읽는다 — 값을 받는
#     길이 하나라 화면 갈래와 콘솔 갈래가 같은 코드를 탄다.
#   `-NoUpgrade` — 기본은 **있으면 올리고 없으면 깐다.** 이미 서 있는 PC(집 · 회사)는 「있으면 건너뛴다」로는 영영 안
#     올라가고, 자리를 물어 가르는 것은 이 파일의 몫이 아니다.
#     ⚠ **올리기를 꺼도 VC++ 런타임은 14.40 아래면 올린다** — 새 판을 따라가는 일이 아니라 그 판 아래에서 파이썬 확장이 죽는
#     것을 막는 일이다(`Install-VcRuntime` · claude-config 결정 0146). 설치 창의 「올리기」 칸 글자가 같은 말을 한다.
#   `-NoLaunch` — 기본은 끝에 창을 띄운다(그 한 손이 안 가면 심은 값이 아무 데도 안 걸린다). 자동화는 이 칸을 준다 — 이미
#     떠 있는 것이 있으면 여는 자리가 끌지 묻는 창을 띄우는데, 아무도 안 보는 자리에서는 영영 안 눌린다.
#     ⚠ **그 물음을 `-Yes` 에 걸지 않는다** — 화면 껍데기가 사람을 앞에 두고도 몸통을 `-Yes` 로 부르므로, 걸면 화면으로
#     깐 사람이 안 물어지게 된다. 누를 사람이 없는 자리(세션 0 · 서비스 · 스케줄러)는 `Ask-Restart` 가 잰다.
#   `-Describe` — 아무것도 안 깔고 고를 목록 · 저장소 자리 · 지난번에 고른 것 · 몸통만 아는 사실(자리 · 기본값 · 데스크탑 앱 행)만
#     내주고 나간다(라이브러리 뒤 `if ($Describe)` — 줄의 꼴은 그 머리말이 든다).
#     화면 껍데기가 칸을 짓는 목록의 진본은 `$Products` 하나다.
#   `-Pick claude,codex` — 고른 제품만 깐다. `none` 은 「하나도 안 고름」이다. `-NoVsCode` 는 VS Code 와 확장을 통째로 건너뛴다.
#     준 깃발이 먼저고 안 준 것은 지난번 기록이 채운다(「준비」의 「지난번에 고른 것」 칸). 기록도 없으면 `$Products` 의 기본값이다.
#   `-ChoicesFull` — 「고른 것을 다 넘긴다」. 설치 창이 준다 — 그 판은 안 준 스위치가 켬 · 안 준 `-PersonalFor` 가 없음 · 넘겨받은 값
#     파일에 없는 저장소 · 주소가 없음이다. 스위치의 「켬」은 글로 못 넘겨서다(파워셸 5.1 의 `-File` 은 `-NoVsCode:$false` 를 못 받는다).
#   `-DevTools` — 기록의 개발 도구 끔(`-NoDevTools` 로 깐 PC)을 되돌린다. 설치 창에는 그 칸이 없어 `Setup.exe -DevTools` 가 이 깃발을 넘긴다.
#   `-AutoRun` / `-NoAutoRun` — 로그온(보이는 콘솔 창)과 밤(숨긴 창)마다 작업 스케줄러가 이 몸통을 다시 돌려 깔린 것을
#     올리고 환경을 다시 맞춘다. 기본값은 값 파일의 `#autorun = yes|no` 인데, `-NoAutoRun` 으로 끈 PC 는 작업이 없는 한 `yes` 여도
#     안 건다(「자동 실행을 켜나」 칸). 설치본도 `#update-repo` 의 최신 릴리스로 간다(「마무리」의 「설치본 자신을 새 릴리스로 간다」 칸).
#   `-GhLoginOnly <결과 파일>` — 사람이 주는 칸이 아니다. 「프로그램」 걸음이 이 몸통을 숨은 자식으로 다시 띄울 때 넘긴다
#     (`Start-GhLoginChild`). 자식은 라이브러리만 읽고 빗장 앞에서 GitHub 로그인 창 하나를 띄운 뒤 결과를 그 파일에 적고 나간다.
#   `-Only key|repo` — 「바꾸기」. 설치 창의 키 칸 · 설정 저장소 칸 곁 단추가 준다. 그 값이 닿는 걸음 묶음(`$OnlyBundles`)만 돌고, 끝
#     검증도 그 묶음의 줄만 잰다. 고른 것은 지난번 기록이 채우고(`-Pick` · `-ChoicesFull` 을 안 받는다) 기록이 없으면 안 돈다 — 한 번은 설치
#     전체가 서야 묶음이 기댈 바탕(프로그램 · 홈 씨앗 · 기록)이 있다. 넘겨받은 값 파일이 그 칸의 값(키 · 주소 · `#config-repo`)을 든다.
#   `-Only uninstall` — 「걷어내기」. 설치 창의 [걷어내기]가 준다. 고른 것을 다 끈 채(제품 · 제작자 칸 없음 · 자동 실행 · 올리기 끔 ·
#     자리는 사외로 본다) 걷는 손이 든 걸음을 돌리고, 끝 걸음 「걷어내기」가 그 길로 안 걷히는 것을 걷는다. 기록이 없어도 돈다.
#     `-Remove a,b` 는 물어서 걷는 것 가운데 사람이 고른 열쇠(`$UninstallAsk`)고, `-Preview` 는 아무것도 안 건드리고 걷힐 것 · 물을
#     것 · 남길 것을 줄로 내주고 나간다(`remove|<갈래>|…` · 줄의 꼴은 `$UninstallPlan` 머리말이 든다).
#   `-RowOnly <요청 파일>` — 사람이 주는 칸이 아니다. 「데스크탑 앱」 · 「CLI」 걸음이 이 몸통을 숨은 자식으로 다시 띄울 때 넘긴다
#     (`Start-RowChild`). 자식은 라이브러리만 읽고 빗장 앞에서 그 파일이 고른 표의 한 행을 깐 뒤 결과를 파일에 적고 나간다.
# ⚠ **`install.cmd` 에 한글을 넣지 않는다.** cmd.exe 는 배치 파일을 콘솔 OEM 코드페이지(한국은 cp949)로 읽어, UTF-8 한글이
#   어긋나면 `rem` 이 안 잡히고 깨진 글자가 **명령으로 실행된다.** 그 파일의 설명은 BOM 이 붙은 이 파일이 든다.
param([switch]$Yes, [switch]$NoDevTools, [switch]$WithPersonalConfig, [string]$PersonalFor, [switch]$NoUpgrade,
      [switch]$NoLaunch, [string]$EnvFile, [switch]$Describe,
      [string]$Pick, [switch]$NoVsCode, [switch]$AutoRun, [switch]$NoAutoRun, [string]$GhLoginOnly,
      [switch]$ChoicesFull, [switch]$DevTools, [string]$RowOnly, [string]$Only, [string]$Remove, [switch]$Preview)

$ErrorActionPreference = 'Stop'

# ── 걸린 초 — 걸음마다 갈라 찍는다. 훅이 서기 전의 시간은 여기서만 갈린다 ────────────
# 초는 머리줄(`[n/N] 이름`)에 안 달고 걸음이 끝나는 자리에 따로 한 줄로 찍는다(`Exit-Step`) — 머리줄은 걸음이 시작될 때
#   찍히고, 화면 껍데기가 그 줄의 이름을 그대로 쓴다. 초 줄은 `[` 로 안 시작해 머리줄 무늬에 안 걸리고, 껍데기는 그것을
#   걸음 안의 낱줄로 읽어 막대를 조금 민다.
# 시계는 하나다 — 누적 초의 차로 재므로 「준비」부터 끝까지가 빠짐없이 갈리고, 걸음별 합이 끝의 총계와 맞는다.
$Sw     = [Diagnostics.Stopwatch]::StartNew()
$SwMark = 0

# ⚠ **네이티브 명령의 stderr 를 성공 스트림에 합치지 않는다 (`2>&1`).** 합치면 파워셸이 그 줄을 오류 레코드로 감싸고, 위
#   `Stop` 이 **그 자리에서 스크립트를 끝낸다** — `code --install-extension` 이 뱉는 Node deprecation 경고 한 줄이 설치를
#   통째로 죽인다. 판정도 망가진다: `Get-Ver` 가 판 대신 경고 줄을 읽는다.
# 버리지도 않는다 — 판정만 재는 자리는 버리고(`Get-Ver` 는 울타리 손 `Invoke-LoggedCapped` 가 받은 나가는 글만, 「도나」
#   `Test-Runs` · `Measure-Runs` 는 `Invoke-ProbeCapped` 가 띄운 자식의 두 스트림을 읽어 버린다), 설치하는 자리는 실패의 까닭이
#   유일한 단서라 파일로 잡아 두고(`Invoke-Logged` 머리말) 화면에는 경보 줄만 올리며, 실패하면 끝 줄을 다시 편다.

# 콘솔 UTF-8 강제. PowerShell 5.1 기본은 시스템 코드페이지(한국은 cp949)라 한글이 깨진다.
# ⚠ **던지게 두지 않는다.** 출력이 파일로 돌려진 채로 뜨면 이 줄이 걸릴 수 있고, 위 `Stop` 이 그 자리에서 끝내 **한 줄도
#   안 찍힌 채 죽는다.** 인코딩은 편의지 조건이 아니다.
$OutputEncoding = [System.Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$Here    = Split-Path -Parent $MyInvocation.MyCommand.Path
# 로컬 페이지를 기본 브라우저로 여는 손(`Open-InBrowser`)은 곁의 조각이 든다 — 설치 창과 같이 쓴다
$OpenPageLib = Join-Path $Here 'open-page.ps1'
if (Test-Path -LiteralPath $OpenPageLib) { . $OpenPageLib }
if (-not $EnvFile) { $EnvFile = Join-Path $Here 'install.env' }
# ── 짐의 사실을 읽는 값 파일 — **이 엔진 곁에 딸려 온 `install.env` 다.** 없을 때만 넘겨받은 값 파일을 읽는다 (PAISetup #45) ──
# 지시(`#이름 = 값`)와 값 줄은 뽑는 자가 진본에서 싣는 배포본의 사실이지 사람이 고른 것이 아니라, 판마다 그 판의 짐에서 읽는다.
#   넘겨받은 값 파일(`$EnvFile`)에서 읽는 것은 이 회차가 받은 것뿐이다 — 화면 · 밤 자동 실행이 넘긴 자리(`#site`) · 사람이 넣은 키와 주소 ·
#   설정 저장소 주소(「준비」의 「지난번에 고른 것」 칸 · `Read-RunValues`).
# ⚠ **줄이 아니라 파일로 물러선다.** 딸려 온 파일에 줄이 없으면 그 배포본이 그 값을 안 든 것이다 — 넘겨받은 파일의 줄로
#   메우면 새 배포본이 뺀 값이 되살아난다. 옛 자동 실행이 넘기는 얼린 사본은 지난 판 짐의 줄을 다 든다.
$DistEnvFile = Join-Path $Here 'install.env'
if (-not (Test-Path -LiteralPath $DistEnvFile)) { $DistEnvFile = $EnvFile }
$Fails   = New-Object System.Collections.Generic.List[string]
$Planted = @{}
# 도중에 멎은 칸 — 칸 열쇠(걸음은 `$Steps` 의 열쇠 · 그 밖은 칸 이름) → 던진 자리. 걸음 경계(`Write-StepFault`)가 채운다.
$StepFaults = [ordered]@{}
# 끝 검증의 칸 목록 — 「검증」 칸이 채우고, 「설정 저장소」 걸음이 당김을 막은 손질을 알림 칸으로 더한다. 칸 경계 밖에서 비워 둔다 — 검증이 첫 칸 앞에서 멎으면 빈 값이 끝 셈에서 빨간 칸 하나로 읽힌다.
$checks = @()

# ── 옛 제작자 칸으로 창 없이 불리면 — 설치는 그대로 가고, 끝나면 한 번만 알린다 (claude-config 결정 0099) ──────────
# 옛 자동 실행 기록(`autorun.args`)은 도구별로 갈리기 전의 `-WithPersonalConfig` 하나를 들고, 옛 자동 실행 스크립트가 그 기록으로
#   이 몸통을 창 없이(`-Yes`) 부른다. 그 칸은 Claude 로 읽고(「준비」의 「제작자 세트를 받을 도구」) 설치를 멈추지 않는다 —
#   자동 실행은 조용히 올리려고 있는 것이라, 고를 때까지 세우면 올림이 멎고 로그온마다 창이 뜬다. 대신 끝에서 기록을 새 꼴로
#   쓰고(「마무리」의 「회차를 넘기는 기록」) 설치 창을 한 번 띄운다(「옛 제작자 칸을 이어받은 판의 마무리」). 창이 부르는 판은
#   `-PersonalFor` 로 넘기므로 여기 안 걸린다.
$PersonalUpgrade = [bool]($Yes -and $WithPersonalConfig -and -not $PersonalFor -and -not $Describe)

# ── 이 배포본의 판 — **진본은 곁의 `VERSION` 한 줄이고 릴리스 태그가 그 값에서 난다.** ──
# 창(`install.ui.ps1`)도 같은 파일을 같은 꼴로 읽는다 — 무인 실행(autorun)에는 창이 없어 넘겨받을 수 없다. 없으면 빈 값으로
#   가고, 이 값을 쓰는 자리(씨앗 판 줄)가 안 적고 넘어간다.
# ⚠ **BOM 을 손으로 걷는다.** 이 파일은 인코딩 문지기가 안 보는 종류라(`*.ps1`·`*.cmd` 만 본다) BOM 이 붙어 저장되면 번호
#   앞에 안 보이는 글자가 붙고, 화면에는 멀쩡히 찍히되 **견주는 자리에서만** 안 맞는다.
$DistVersion = ''
$DistVersionPath = Join-Path $Here 'VERSION'
if (Test-Path -LiteralPath $DistVersionPath) {
  try {
    $DistVersion = (([string](Get-Content -LiteralPath $DistVersionPath -TotalCount 1 -Encoding UTF8)) `
                     -replace "^﻿", '').Trim()
  } catch { $DistVersion = '' }
}

# ── 홈 아래 우리가 쓰는 자리 — **이름은 여기 한 자리다** ────────────────────────
# 걸음들이 이 아래에 파일을 쓰고 끝의 검증이 같은 자리를 다시 잰다 — 글자를 자리마다 박으면 한쪽만 고쳐지는 날 재는 자가
#   딴 자리를 보고 [O] 를 찍는다 (#3).
$homeDir = Join-Path $env:USERPROFILE '.claude'
# 홈 씨앗 — 짐의 설정 저장소 씨앗이 「공용 자산」 걸음에서 거울로 깔리는 자리(그 걸음의 `$envAssets` 줄이 이 값을 쓴다)와 그 훅 폴더.
#   씨앗의 손 · 훅 · 예시를 부르는 자리와 끝 검증은 다 이 둘에서 잇는다(PAISetup #47 ③).
$ConfigSeedHome  = Join-Path $homeDir 'seeds\config-repo'
$ConfigSeedHooks = Join-Path $ConfigSeedHome '.claude\hooks'
# 저장소를 받는 자리 — `-Describe` 갈래가 이 값을 `config-repo-root` 줄로 내주고, 화면이 그 줄로 자리를 보여 주고 폴더를 연다.
# ⚠ **넘겨받는 쪽의 `ROOT` 와 짝이다** — 자리를 옮기면 둘을 같이 고친다. 하나만 고치면 설치는 한 데로 받고 다른 쪽은 딴
#   데서 찾는다.
$configRepoRoot = Join-Path $env:USERPROFILE 'repos'
# 작업 폴더 — 저장소를 받는 자리 아래 늘 짓는 폴더 하나(`New-WorkDir`). 설정 저장소를 안 받은 사람도 처음부터 정해진 자리에서 일하게,
#   심기(`Invoke-Plant`)가 이 폴더에 고른 도구의 신뢰를 걸고 끝의 VS Code 가 이 폴더로 뜬다.
# ⚠ **홈 씨앗 몸통의 `WORK_DIR` 과 짝이다** — 몸통이 신뢰를 거는 폴더 이름이 그 값이다. 같은가는 설정 저장소의
#   `scripts/check-home-hook.sh` 가 잰다.
$WorkDirName = 'work'
# 작업 폴더의 자리를 남기는 사용자 환경값 — 보고 창의 여는 손과 맡긴 일을 띄우는 손이 이 이름 하나로 작업 폴더를 안다(`Set-WorkDirVar`).
$WorkDirVar = 'PAISETUP_WORK'

# ── 회차를 넘기는 기록의 자리 — **사람이 고른 것만 든다** (PAISetup #45) ────────────────────────
# 설치 창 · 콘솔 · 로그온 · 밤 자동 실행이 다 이 자리를 몸통의 한 손(`Read-ChoiceRecord`)으로 읽는다 — 창은 `-Describe` 의
#   `record|이름|값` 줄로 받는다. 자동 실행의 켜짐과 상관없이 회차마다 「마무리」의 「회차를 넘기는 기록」 칸이 다시 쓴다.
#   짐의 사실(지시 · 값 줄)은 안 든다 — 판마다 그 판의 짐에서 읽는다(`$DistEnvFile`).
# 꼴은 `이름=값` 한 줄씩이다(`Read-EnvFile` 이 읽는다). 이름은 `$ChoiceKeys` 이고, 골랐는데 아무것도 없으면 `$ChoiceNone` 이다 —
#   빈 값으로 적지 않는다: 몸통의 `-Pick` · `-PersonalFor` 도 같은 글자를 받는데, 파워셸 5.1 의 `-File` 은 빈 인자를 떨궈
#   「Missing an argument」로 몸통이 안 뜬다.
# 옛 꼴 둘(선택 파일 `autorun.args` · 얼린 값 파일 `install.env`)은 새 기록이 없을 때만 읽고, 새 기록을 쓴 뒤 걷는다.
$RecordRoot       = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$ChoiceRecord     = Join-Path $RecordRoot 'choices.env'
$LegacyChoiceArgs = Join-Path $RecordRoot 'autorun.args'
$LegacyChoiceEnv  = Join-Path $RecordRoot 'install.env'
$ChoiceKeys       = @('pick', 'vscode', 'devtools', 'personal', 'config-repo', 'gateway-url')
$ChoiceNone       = 'none'
# 사람이 끈 자동 실행의 기록 — `-Describe` 가 `record|autorun|off` 로 내고, 「자동 실행을 켜나」 칸과 「부팅 시 자동 실행」 칸이
#   읽고 쓴다. 언제 적고 지우나는 그 두 칸이 든다.
$AutoRunOffRecord = Join-Path $RecordRoot '.autorun-off'
# 자동 실행 작업 이름 둘 — 「부팅 시 자동 실행」 칸이 이 이름으로 걸고 걷고, 깃발 없는 판의 켜나(`Get-AutoRunDefault`)가 이 이름으로
#   작업이 있나 묻는다. 설치 창은 이름을 모른다 — `-Describe` 의 `autorun|on·off` 줄로 그 답만 받는다.
$AutoRunTaskName      = 'PAISetup-AutoRun'
$AutoRunNightTaskName = 'PAISetup-AutoRun-Night'
# 로그온 EP 로그인 창 작업 — 설치기는 이 작업을 걸지 않는다. 「부팅 시 자동 실행」 칸이 회차마다 있으면 걷는다(옛 판이 회사 PC 에 걸어
#   둔 것). 자동 실행이 켜졌나를 묻는 자리(`Get-AutoRunDefault` · `-Describe`)는 위 둘만 본다.
$AutoRunEpTaskName    = 'PAISetup-EpLogin'
# 회사 키 덩이 — 이 사용자만 푸는 암호(DPAPI)로 둔 회사 키다. 「키와 값」이 맞추고 푼다(PAISetup #44). `-Describe` 는 풀리는 덩이가 있나만
#   `company-key|yes·no` 로 낸다 — 값은 안 낸다. 창은 그 답으로 사내 키 칸이 비어도 설치를 받는다.
$CompanyKeyBlob   = Join-Path $RecordRoot 'company-key.dpapi'
# 장부 — 설치기가 심은 것이다(사람이 고른 것이 아니다). 걸음마다 제 자리를 맞춘 뒤 다시 쓰고, 다음 판이 걷을 것을 이것으로 가른다 —
#   꼴과 읽고 쓰는 손은 라이브러리의 「장부」 칸이 든다(PAISetup #44). 이름 · 자리는 옛 판의 「Claude 홈 설정」 기록 그대로다 — 설정
#   저장소의 세션 훅이 그 permissions 줄을 읽고(claude-config 결정 0119), 옛 판이 남긴 줄을 이어 읽는다.
$ClaudePlantLedger = Join-Path $RecordRoot 'claude-settings.tsv'

# ── 고르는 축 — **제품이다.** 표 셋(CLI · 확장 · 데스크탑 앱)은 같은 축의 세 단면이고, 한 제품이 그 셋에 한 줄씩 든다 ──
# 사람은 「어느 도구를 쓰나」로 고르지 「CLI 냐 확장이냐」로 안 고른다. 기본값도 이 표가 든다 — 화면이 제 값을 따로 들면 두
#   벌이 된다.
# `When` — 이 제품을 어느 자리에서 내놓나(`Test-ProductHere`). 안 적으면 `any`(자리를 안 가린다) · `offsite` 는 사외에서만이다. 사내에서
#   안 내놓는 제품은 설치 창에 칸이 잠긴 채 서고(`-Describe` 의 `product-here|키|no` 줄), 고른 기록이 있어도 그 판의 걸음 · 끝 검증에서 빠진다 —
#   깔린 것을 걷지도 기록에서 지우지도 않는다(「준비」의 「자리」 칸 뒤 `$PickHeld`).
$Products = @(
  @{ Key='claude';      Label='Claude';      Default=$true  }
  @{ Key='codex';       Label='Codex';       Default=$true  }
  @{ Key='antigravity'; Label='구글 Antigravity'; Default=$true  }
  # 기본이 꺼져 있다 — 파일럿이라 켜는 사람만 받는다(이슈 #16). 데스크탑 앱과 CLI 에 한 줄씩 들고 확장 표에는 없다.
  # 사내 지원 전 — 지원되면 any 로
  @{ Key='copilot';     Label='GitHub Copilot'; Default=$false; When='offsite' }
)
# 걷은 제품 이름 — 지난 설치가 고른 값(로그온 자동 실행이 든 `-Pick`)에 남아 들어온다. 「준비」의 「고른 제품」 칸이 이 이름을
#   말없이 빼고, 「모르는 제품 이름」 노란 줄은 이 목록 밖의 이름에만 선다(claude-config 결정 0136).
$RetiredProducts = @('gemini')
# 제작자 세트를 받는 도구 — 도구 이름(`-PersonalFor` · `PAISETUP_PERSONAL` 에 드는 글자) · 그 도구의 홈이 서는 제품 · 화면 글자.
#   「제작자 세트를 받을 도구」 칸이 이 표로 고른 도구를 가르고, `-Describe` 가 `personal|도구|제품|글자` 줄로 내 설치 창이 칸을 짓는다.
$PersonalTools = @(
  @{ Tool = 'claude'; Product = 'claude';      Label = 'Claude' }
  @{ Tool = 'codex';  Product = 'codex';       Label = 'Codex' }
  @{ Tool = 'agy';    Product = 'antigravity'; Label = 'agy' }
  @{ Tool = 'copilot'; Product = 'copilot';    Label = 'Copilot' }
)

# ── 공용 프로그램 — **목록이 진본이다.** 늘리려면 한 줄을 더한다 ────────────────
#    `Need` — core = 확장이 돌기까지 없으면 안 되는 것 · dev = 코드를 짤 사람에게만(`-NoDevTools` 가 건너뛴다) ·
#    vscode = core 의 갈래로 `-NoVsCode` 가 이 한 줄과 확장을 같이 건너뛴다. CLI 들은 npm 이나 winget 이 깔아 `$Clis` 가 든다.
#    `Dirs` — 그 프로그램이 서는 폴더. 배선(`Update-RuntimePath`)이 레지스트리 PATH 를 태운 뒤 이 창 앞에 끼우는 보험이다 — 깐 직후 이
#    창은 설치본이 레지스트리에 쓴 PATH 를 못 본다. 있는 폴더만 든다.
#    `LineFrom` — 판 줄(부판까지 · `3.14`)을 행에 박지 않고 값 파일의 그 지시에서 받는다. 「준비」의 「판 줄」 칸이 행의 글자 칸에 든
#    `{line}` 을 `3.14` 로, `{line_nodot}` 을 `314` 로 채운다(`Set-RowLine` — CPython 의 `py_version_nodot` 꼴). 못 받으면 그 줄을 뺀다.
#    `VerArgs` — 판을 찍는 인자가 `Arg` 와 다를 때(`Get-Ver`). `Arg` 는 「도나」를 재고, 판 글자는 이 인자로 읽는다.
#
# ── 길 목록(`Ways`) — **세 표(`$Apps` · `$DesktopApps` · `$Clis` 의 winget 줄)가 같은 꼴로 든다** (claude-config 결정 0180) ──
#   깔 때는 앞에서부터 차례로 가고, 앞길이 지면 다음 길이다. 안 적으면 `@(@{ Via = 'winget' })` 하나다.
#   · `@{ Via = 'winget' }` — 행의 `Id`(데스크탑 앱은 `Source` 도)로 winget 이 깐다
#   · `@{ Via = 'vendor'; … }` — 벤더 주소에서 받아 깐다. `Read` 가 있으면 벤더의 최신 판을 읽는 길이고(아래), 없으면 판 없는 고정 주소
#     (`Url`)다 — 판을 모르니 깔 때만 쓴다
#   벤더가 판을 내는 꼴 — `Read` 의 낱말이 가르고 읽는 손은 하나다(`Get-VendorLatest`). 행은 이름이 아니라 이 꼴로 갈린다:
#     · `redirect` — `Url` 이 판 없는 주소이고 그 판의 파일로 넘긴다. 넘김 주소의 경로에서 판을 읽고, 받기는 `Url` 그대로다. `Sibling`
#       (확장자)을 들면 넘김이 가리키는 파일 곁에 같은 이름 · 그 확장자로 선 파일을 받는다 — 벤더가 한 판의 여러 꼴을 한 이름으로 나란히
#       두고, 판 없는 주소는 그 가운데 한 꼴에만 이 설치기에 열려 있을 때다. 넘김을 못 읽으면 받을 주소도 판도 모른다
#     · `listing`  — `List` 가 판마다 폴더를 둔 목록이다. 행의 판 줄(`Line`)에 든 판 가운데 받을 파일(`Url` 의 `{ver}` 틀)이 있는
#       가장 높은 판이다 — 보안 고침만 낸 판은 설치본이 없어 받기 전에 그 주소가 있나를 묻는다. 200 이나 넘김(30x)이면 있다 — 미러로
#       넘기는 배포 서버는 파일을 직접 안 준다
#     · `feed`     — `Feed` 가 앱의 갱신 피드(electron-builder 의 `latest-*.yml`)다. 판 · 받을 주소 · SHA512 를 피드가 댄다
#     · `github`   — `Repo` 의 GitHub 릴리스 `latest` 가 넘기는 태그에서 판을 읽고, 자산 이름은 `Asset` 틀이다(`{tag}` 는 태그에서 머리
#       `v` 를 뗀 글자). 자산 이름에 판이 박힌 릴리스라 `latest/download/<이름>` 으로는 못 받는다
#     · `manifest` — `Manifest` 가 앱의 판 목록 JSON 이다(`version` · `url` · `sha512` 16진). 판 · 받을 주소 · SHA512 를 그 JSON 이 댄다
#   받은 것을 까는 꼴 — `SilentArgs` 면 설치본을 무음으로 돌리고(winget 이 그 설치본에 주는 인자와 같다), `Unzip` 이면 zip 을 고정
#     자리(`Dir`)에 푼다 — zip 안에서 판마다 이름이 바뀌는 폴더가 `Root`(`{ver}` 틀)다(`Install-VendorZip`). `Exe` 면 받은 것이 실행 파일
#     하나라 고정 자리(`Dir`)에 행의 `Cmd` 이름으로 둔다(`Install-VendorExe`).
#   이미 받아 둔 같은 파일 — `Local` 이 이 PC 에서 다른 손이 같은 파일을 받아 두는 자리들이면, 받기 전에 그 파일을 울타리에 대 보고
#     맞으면 받지 않고 그것을 쓴다(지문을 대는 꼴 — `feed` · `manifest` — 에서만). 안 맞거나 못 읽으면 받는다. `Msi` 면 받은 것이 MSI 라
#     `msiexec /i` 에 `SilentArgs` 를 붙여 승격으로 돌린다 — 승인 창은 winget 이 그 MSI 에 띄우는 것과 같다
#   받는 곳 — `Mirrors = 'metalink'` 면 받을 주소의 Metalink(`<주소>.meta4` — 배포 서버가 내는 미러 순위 · 원본 지문)를 읽어 순위 앞
#     곳들의 받기 빠르기를 재고 가장 빠른 곳에서 받는다(`Get-VendorMirror`). 미러로 넘기는 배포 서버는 회차마다 다른 미러를 주고, 한
#     연결로 받는 빠르기가 미러마다 열 배까지 갈린다
#   울타리 — `Signer` 면 받은 파일의 Authenticode 서명이 유효하고 서명자(인증서 CN)가 그 이름일 때만 돌린다(winget 의 지문 대신 서는
#     울타리). 서명이 없는 배포는 `Unsigned` 에 그래도 받는 까닭을 적고, 그 길은 https 주소에서만 받는다. 피드가 SHA512 를, Metalink 가
#     SHA-256 을 대면 그것도 맞아야 한다(`Test-VendorFence`). 둘 다 없는 벤더 길은 안 돌린다
#   판을 읽는 벤더 길은 x64 PC 에서만 타고, 깔린 것 위에서는 사용자 범위(`%LOCALAPPDATA%` 밑)에 선 사본에만 탄다 — 기계 범위 · 앱 실행
#     별칭 자리에 선 것 위에 돌리면 두 벌이 된다(`Get-VendorWay`). 기계 범위 MSI 길은 그래서 깔 때만 탄다.
# 깔린 것을 올리는 길은 따로 안 적으면 이 목록을 따른다 — 벤더 판을 읽었으면 그 판으로 가르고 그 길에서 받으며, 못 읽었으면 winget
#   「올릴 것」 목록이다(`Get-UpgradeRoute`). 다른 길은 데스크탑 앱 표의 `Upgrade` 가 든다.
$Apps = @(
  @{ Name='VS Code';    Id='Microsoft.VisualStudioCode'; Cmd='code';   Arg='--version'; Need='vscode'
     Dirs=@("$env:ProgramFiles\Microsoft VS Code\bin", "$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin")
     Ways=@(@{ Via='vendor'; Read='redirect'; Url='https://update.code.visualstudio.com/latest/win32-x64-user/stable'; Signer='Microsoft Corporation'
               SilentArgs=@('/SP-', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/MERGETASKS=!runcode') }
            @{ Via='winget' }) }
  # `Scope='machine'` — winget 이 이 꾸러미에 고르는 설치본이 기계 범위(MSI)라 승격이 든다. 승인 창이 뜨는 PC 의 무인 판에서는
  #   안 걸고 노란 줄로 미루고, 승격이 안 서는 PC 에서는 안 건다(`Test-ElevationDoor` · 결정 0146 의 VC++ 규칙과 같은 자 · PAISetup #34 ③)
  @{ Name='Node.js';    Id='OpenJS.NodeJS.LTS';          Cmd='node';   Arg='--version'; Need='core'; Scope='machine'
     Dirs=@("$env:ProgramFiles\nodejs") }
  @{ Name='Git';        Id='Git.Git';                    Cmd='git';    Arg='--version'; Need='dev'
     Dirs=@("$env:ProgramFiles\Git\cmd") }
  # 판 줄은 값 파일의 `#python-version` 이 든다 — 진본은 설정 저장소의 전역 도구 선언이고 뽑는 자가 싣는다. winget 에는 판 없는 CPython
  #   id 가 없어 Id 도 그 줄로 짓는다.
  # `VerArgs` — DRM(Fasoo)이 프로세스 초기화를 가로채는 PC 에서 `--version` 의 글자가 자주 사라지고 종료 0 만 남는다(#32). 인터프리터가
  #   다 선 뒤의 출력은 안 잃어 판은 `-c` 로 찍는다. 「도나」는 종료 코드라 `Arg` 그대로다.
  # 벤더 길 — 설치본은 사용자 범위(`InstallAllUsers=0`)이고 winget 의 설치본과 같은 UpgradeCode 라 깔린 판 위에서 제자리로 오른다. 무음
  #   인자는 winget 이 그 설치본에 주는 것이다.
  @{ Name='Python';     Id='Python.Python.{line}';       Cmd='python'; Arg='--version'; Need='dev'
     LineFrom='python-version'; VerArgs=@('-c', 'import sys;print(sys.version.split()[0])')
     Dirs=@("$env:LOCALAPPDATA\Programs\Python\Python{line_nodot}", "$env:LOCALAPPDATA\Programs\Python\Python{line_nodot}\Scripts")
     Ways=@(@{ Via='vendor'; Read='listing'; List='https://www.python.org/ftp/python/'; Line='{line}'
               Url='https://www.python.org/ftp/python/{ver}/python-{ver}-amd64.exe'; Signer='Python Software Foundation'
               SilentArgs=@('/quiet', '/norestart', 'InstallAllUsers=0', 'PrependPath=1') }
            @{ Via='winget' }) }
  @{ Name='GitHub CLI'; Id='GitHub.cli';                 Cmd='gh';     Arg='--version'; Need='dev';  Scope='machine'
     Dirs=@("$env:ProgramFiles\GitHub CLI") }
)

# ── 확장과 CLI — **목록이 진본이다.** 깔 때도 끝에 잴 때도 이 두 표에서 판다 (결정 0041 · 0045) ──
# 어디서나 깐다(행의 `When='offsite'` 는 사외에서만) — 자리가 가르는 것은 대개 프로그램이 아니라 그 뒤에 무엇으로 붙나다. 사내는 회사 키 · 설정 틀 · 프록시로
#   게이트웨이에 붙고(`$wantCodex` · `$wantAgy`), 사외는 각자 로그인(Codex 는 ChatGPT · 안티그래비티는 Google)으로 쓴다.
# Codex 확장은 CLI 의 `~/.codex/config.toml` 을 같이 읽어 게이트웨이를 탄다. 사용자 정의 프로바이더에서 CLI 와 다르게 구는
#   이슈(openai/codex #27695)가 열려 있는 동안 확장 안의 한 턴은 사람이 잰다 — 그 이슈가 닫히면 이 줄을 걷는다.
# 안티그래비티 확장은 `$DesktopApps` 의 「Antigravity 데스크탑」(VS Code 를 대신하는 별개 편집기)과 다른 물건이다 — VS Code 에
#   붙어 사이드바를 내고, 짝인 `agy`(`~/.gemini/bin/agy.exe` · 188MB · `AGY_ENABLE_HUB=1` 로 띄운다)를 스스로 받는다. 설치기는
#   그 바이너리를 안 심는다. 사외에서만 깐다(`When='offsite'`) — 사이드바는 Google 계정 · Google Cloud(법인) 로그인을 요구해 회사 키로는
#   안 서고, 회사 키로 게이트웨이에 붙는 것은 터미널의 안티그래비티 CLI 다(「사내 연결」의 「Codex · 안티그래비티 설정」 칸).
# `OpenUri` — 바깥(일일 보고 창 등)이 `vscode://<확장>/…` 주소로 그 확장을 부르는 행이다. VS Code 는 그 주소를 열 때마다 확장마다
#   묻는데, 고른 확장의 일이 그 물음 없이 끝까지 서게 VS Code 사용자 설정에 묻지 않을 확장으로 적는다(`Add-VsCodeUriConsent`).
$Extensions = @(
  @{ Key='claude';      Id='anthropic.claude-code';                  Label='클로드 확장'; OpenUri=$true }
  @{ Key='codex';       Id='openai.chatgpt';                         Label='Codex 확장'                 }
  @{ Key='antigravity'; Id='Google.google-antigravity';              Label='안티그래비티 확장'; When='offsite' }
)
# `Via` — 없으면 npm, `winget` 이면 `Install-WingetCli` 가 든다. 구글이 `agy` 를 npm 으로 안 내주고(그 이름은 남이 올린
#   자리표시자다), 갈림이 표 안에 있어 CLI 가 늘 때 볼 자리가 한 곳이다. winget 줄은 `Ways` 로 벤더 길을 앞에 둘 수 있다(`$Apps` 머리의
#   「길 목록」).
# 누가 받나 — `Key` 의 제품을 골랐거나 · `Maker` 면 제작자 칸을 하나라도 켰거나 · `For` 의 제품 가운데 하나를 골랐거나 · `Always` 면
#   늘(`$CliPicks`). npm 행에서 `Cmd` 대신 `Module` 을 든 줄은 명령이 없는 꾸러미(스크립트가 `require` 로 부른다)라 끝 검증이 새 터미널의
#   이름 대신 저장소 밖의 `require` 가 풀리나를 잰다(`Measure-NodeResolvable`). `Link` 는 Node 가 보는 홈 자리에 이을 이름이다
#   (`Install-NodeHomeLink`).
# 안티그래비티 CLI 는 x64 PC 에서 공식 판 목록(공식 설치 스크립트가 읽는 JSON — 판 · 주소 · SHA512)으로 받고, 그 길이 지거나 arm64 면
#   winget(`Google.AntigravityCLI`)이 받는다. 설치 스크립트는 안 돌린다 — 그 스크립트는 한 연결로 받고, 우리는 같은 파일을 나눠 받는다.
#   깔린 뒤 올리기는 `agy update`(제 갱신기 · 제 지문을 재고 묻지 않고 돈다)가 든다 — `Upgrade` 칸.
#   ⚠ **winget 으로는 못 올린다** — agy 는 돌 때 제 손으로 `agy.exe` 를 갈아 끼우고(곁에 `agy.exe.<수>.old`), winget 은 장부의 지문과
#   다른 휴대용 파일을 「바뀌었다」(`0x8a150057`)로 보고 받은 판을 버린다. 장부의 판도 처음 깐 판에 머물러 「올릴 것」에 늘 뜬다(PAISetup #58).
#   VS Code 의 안티그래비티 확장이 받는 `agy` 는 PATH 에 안 서므로 확장을 깐 기계도 이 줄을 건너뛰지 않는다(같은 것을 두 번
#   받는다 — 줄이려면 제품 칸을 끈다).
# `Upgrade` — 깔린 CLI 를 무엇이 올리나. 안 적으면 winget 「올릴 것」 목록이다(`Get-UpgradeRoute`). `@{ Via = 'updater'; Args }` 는 그 명령
#   자신을 `Args` 로 부른다(`Invoke-CliUpdater`) — 어느 길로 깔렸든 같은 손이 올리고, 그 행은 「올릴 것」 목록에 안 묻는다.
$Clis = @(
  # `NativeBin` — 진짜 실행 파일을 선택 꾸러미로 받아 이 자리의 자리표시를 덮는 꾸러미의 그 자리(전역 꾸러미 폴더 기준).
  #   선택 꾸러미 받기가 지면 npm 은 0 으로 끝나고 자리표시만 남는다 — 「CLI」 걸음과 끝 검증이 `Measure-NpmNativeStub` 로 잰다.
  @{ Key='claude'; Pkg='@anthropic-ai/claude-code'; Cmd='claude'; Label='Claude Code CLI'; NativeBin='bin\claude.exe' }
  @{ Key='codex';  Pkg='@openai/codex';             Cmd='codex';  Label='Codex CLI'       }
  # `Cmd` 는 winget 매니페스트의 `Commands:` 가 정한다 — winget 이 받은 `cli_windows_x64.exe` 를 `agy` 로 세워 제 패키지 자리
  #   (`…\WinGet\Packages\Google.AntigravityCLI_…\agy.exe`)에 두고 그 자리를 사용자 PATH 에 심는다.
  # `Back` — 「CLI」 걸음이 이 행을 숨은 자식(`Start-RowChild`)으로 띄워 두고 거둔다. 폴더를 심는 행(`PathDir` — 이 행도 든다)은 「Claude
  #   플러그인」 걸음 끝에서, 안 심는 행은 끝 검증이 처음 쓰므로 「마무리」 끝에서 거둔다. 회사 영속 PC 에서
  #   이 한 행이 550초 넘게 걸렸고(2026-11-09), 그 사이 뒤 걸음은 `agy` 를 안 부른다 — 회사 설정 · 훅 · 허용 규칙은 파일만 쓴다.
  #   이 칸을 다는 행의 조건: 뒤 걸음이 그 명령을 안 부르고, 설정 저장소의 세션 훅이 같은 도구를 따로 깔지 않는다(lychee 는 훅이
  #   winget 사본이 없으면 제 사본을 깐다). 기계 범위 행도 된다 — 승인 문은 자식이 부모와 같은 답을 낸다(요청의 `Yes` · `NoLaunch`).
  # 처음 깔 때는 공식 판 목록(공식 설치 스크립트가 읽는 그 JSON)의 실행 파일을 직접 받는다 — 2백 MB 넘는 한 파일이라 받는 손이 여러
  #   연결로 나눠 받고(`$DownloadParts`), 서명(Google LLC)과 판 목록이 댄 SHA512 가 다 맞아야 둔다. 자리는 공식 스크립트와 같은 `%LOCALAPPDATA%\agy\bin` 이다.
  #   판 목록을 못 읽거나 받기 · 확인 · 실행이 지면 winget 이 깐다. 깔린 뒤에는 어느 길로 깔렸든 `agy update` 가 올린다(`Upgrade`).
  #   `Local` — VS Code 의 안티그래비티 확장이 같은 실행 파일을 제 자리(`~\.gemini\bin`)에 받아 둔다. 그 지문이 판 목록과 맞으면 받지
  #   않고 그것을 복사한다(확장은 그 자리를 바꾸는 설정이 없어, 두 손이 판마다 따로 받는 것을 처음 깔 때만이라도 덜어 준다).
  @{ Key='antigravity'; Via='winget'; Cmd='agy';    Label='안티그래비티 CLI'; Back=$true
     Id='Google.AntigravityCLI'; Upgrade = @{ Via = 'updater'; Args = @('update') }
     PathDir="$env:LOCALAPPDATA\agy\bin"
     Ways=@(@{ Via='vendor'; Read='manifest'
               Manifest='https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/windows_amd64.json'
               Exe=@{ Dir="$env:LOCALAPPDATA\agy\bin" }; Local=@("$env:USERPROFILE\.gemini\bin\agy.exe")
               Signer='Google LLC' }
            @{ Via='winget' }) }
  # 이 줄은 자리를 안 가린다(결정 0045 · 0093) — 사내에서 안 까는 것은 제품 표의 `When` 이 든다. Codex · Copilot 맡기기가 Copilot 을
  #   쓰나는 자리 값 `CC_BG_AGENTS` 를 읽는 래퍼의 몫이다. winget 의 `GitHub.Copilot` 은 이름이 비슷한 딴 물건이라 npm 꾸러미로 받는다.
  @{ Key='copilot'; Pkg='@github/copilot';          Cmd='copilot'; Label='Copilot CLI' }
  # 브라우저 MCP 의 꾸러미 — 고른 제품이 `For` 가운데 하나라도 있으면 깐다. 그 제품들에 다는 서버(`playwright mcp`)가 이 전역
  #   꾸러미에 들어 있다(claude-config 결정 0149). 브라우저 받기와 등록은 「도구별 홈」 걸음의 「브라우저 MCP」 칸이 든다.
  @{ Key='playwright'; Pkg='playwright'; Cmd='playwright'; Label='Playwright (브라우저 MCP)'; For=@('claude','codex','antigravity','copilot') }
  # Claude Code 의 Read 가 PDF 를 열 때 페이지를 그림으로 그리는 손 — poppler 의 `pdftoppm`. 없으면 Read 가 「pdftoppm is not installed」로
  #   지고, 사내 게이트웨이는 `document` 블록을 삼키므로 PDF 가 모델에 보이는 길은 그림뿐이다(claude-config #193 ③㉡ · 회사 실측
  #   2026-10-18). 사용자 범위라 승인이 안 든다. 공식 pptx 스킬이 덱을 그림으로 보는 길의 뒷손이기도 해서, 그 스킬이 서는 Codex ·
  #   안티그래비티를 고른 PC 에도 깐다.
  #   ⚠ `Arg='-v'` — pdftoppm 은 `--version` 을 모르는 옵션으로 받아 0 아닌 값을 내니, 그 자로 재면 「못 쟀다」로 접혀 영영 안 깔린다.
  #   벤더 길 — GitHub 릴리스의 zip 을 고정 자리에 푼다. zip 안의 폴더 이름이 판마다 바뀌어(`poppler-<판>`) 그대로 풀면 PATH 줄이 판마다
  #   갈리므로, 그 폴더를 `Dir` 하나로 옮겨 PATH 는 `PathDir` 한 줄로 둔다(아래 LibreOffice 줄의 `PathDir` 와 같은 손이 심는다).
  #   `Unsigned` — 실행 파일에 서명이 없다. winget 사본도 같은 자산의 해시를 옮겨 적을 뿐이라, 벤더 길의 울타리는 그 자산을 https 로
  #   받는 것이다.
  #   `RetireWinget` — winget 사본은 패키지 폴더(판 폴더)를 사용자 PATH 에 심어 두어, 새 줄을 끝에 덧대면 옛 `pdftoppm` 이 이긴다. 그래서 이
  #   길로 더 높은 판을 세우고 그 사본이 도는 것을 잰 뒤에는 이 행의 winget 꾸러미(`Id`) 하나를 걷는다 — 「프로그램은 지우지 않는다」의
  #   예외다(`Remove-WingetCopy`).
  #   `NeedsVcRuntime` — winget 매니페스트가 드는 짝(VC++ 런타임)을 벤더 zip 은 안 싣는다. 그 런타임이 없는 PC 에서 새 사본을 재면 로더의
  #   「DLL 이 없다」 창이 사람을 기다려 무인 회차가 선다 — 그래서 받기 전에 런타임을 재고(`Measure-VcRuntime`), 없으면 짝을 함께 까는
  #   winget 길로 간다.
  @{ Key='poppler'; Via='winget'; Cmd='pdftoppm'; Arg='-v'; Label='poppler (PDF 를 그림으로)'; Id='oschwartz10612.Poppler'; For=@('claude','codex','antigravity','copilot')
     PathDir="$env:LOCALAPPDATA\Programs\poppler\Library\bin"
     Ways=@(@{ Via='vendor'; Read='github'; Repo='oschwartz10612/poppler-windows'; Asset='Release-{tag}.zip'
               Unzip=@{ Root='poppler-{ver}'; Dir="$env:LOCALAPPDATA\Programs\poppler" }; RetireWinget=$true; NeedsVcRuntime=$true
               Unsigned='실행 파일에 서명이 없다 — GitHub 릴리스 자산을 https 로 받는다' }
            @{ Via='winget' }) }
  # 공식 pptx 스킬이 덱을 그림으로 보는 길(soffice → PDF → pdftoppm)의 앞 손 — LibreOffice 의 `soffice`. 그 스킬이 이 이름을 PATH 에서
  #   부르고, 회사 PC 에서 LibreOffice 가 쓴 PDF 는 10분까지 DRM 에 안 감겼다(claude-config #204 · 결정 0172). 공식 pptx 스킬이 서는
  #   제품(Claude 는 공식 플러그인 · Codex · 안티그래비티는 짐의 스킬)마다 깐다.
  #   `Scope='machine'` — winget 이 이 꾸러미에 내는 설치본이 기계 범위(MSI)뿐이라 승격이 든다. 문은 `$Apps` 의 같은 칸과 같다.
  #   `PathDir` — winget 도 그 MSI 도 이 자리를 PATH 에 안 심는다. 배선(`Update-RuntimePath`)이 이 창 끝에, 마무리의 「사용자 범위
  #   명령 자리」가 사용자 PATH 끝에 붙이고, 끝 검증이 새 터미널의 PATH(기계 · 사용자)에서 잰다. ⚠ 그 폴더에 LibreOffice 의 `python.exe` 가 같이 서서
  #   앞에 끼우면 진짜 파이썬을 가린다 — 늘 끝에 붙인다.
  #   ⚠ `Cmd` 는 콘솔 껍데기 `soffice.com` 이다 — `soffice.exe --version` 은 따로 콘솔 창을 띄워 판을 찍고 Enter 를 기다려, 프로브가
  #   사람이 누를 때까지 선다. 맨 이름(`soffice`)은 파워셸 · cmd 가 PATHEXT 차례로 `.com` 을 집지만 그 차례에 기대지 않는다.
  #   `Arg` 는 기본(`--version`)이다 — `soffice.com` 은 이 창에 판을 찍고 0 으로 끝난다.
  #   `Ways` — 깔 때는 배포 서버의 미러 순위에서 잰 가장 빠른 곳으로 받는다(`Mirrors`). 배포 서버가 넘겨 주는 미러를 그대로 타는
  #   winget 은 느린 미러에 걸리면 수백 MB 를 10분 가까이 받는다. 판은 `stable/` 의 가장 높은 판 폴더다 — winget 목록이 대는 판과 같다.
  #   winget 매니페스트가 VC++ 런타임을 짝으로 들어, 벤더 MSI 도 그 런타임이 선 PC 에서만 간다(`NeedsVcRuntime`). 깔린 것을 올리는 일은
  #   winget 이 든다(기계 범위).
  #   `Back` — 수백 MB 를 받는 자리라 안티그래비티 CLI 처럼 뒤에서 깐다(그 줄의 곁말). 뒤 걸음은 `soffice` 를 안 부르고, 폴더(`PathDir`)는
  #   거둔 뒤의 마무리가 심는다. 승인 창이 뜨는 PC 면 띄울 때 그 말을 한 줄 미리 한다(「CLI」 걸음).
  @{ Key='libreoffice'; Via='winget'; Cmd='soffice.com'; Label='LibreOffice (덱을 그림으로)'; Id='TheDocumentFoundation.LibreOffice'
     Scope='machine'; PathDir="$env:ProgramFiles\LibreOffice\program"; For=@('claude','codex','antigravity','copilot'); Back=$true
     Ways=@(@{ Via='vendor'; Read='listing'; List='https://download.documentfoundation.org/libreoffice/stable/'
               Url='https://download.documentfoundation.org/libreoffice/stable/{ver}/win/x86_64/LibreOffice_{ver}_Win_x86-64.msi'
               Mirrors='metalink'; Msi=$true; SilentArgs='/quiet /norestart'; NeedsVcRuntime=$true; Signer='The Document Foundation' }
            @{ Via='winget' }) }
  # 공식 docx 스킬이 워드 문서를 읽고 바꾸는 손 — pandoc. 공식 문서 스킬이 서는 제품마다 깐다. winget 의 설치본(MSI)이 사용자 범위
  #   (`%LOCALAPPDATA%\Pandoc`)에 깔려 승격이 없다. 뒤 걸음이 `pandoc` 을 안 불러 뒤에서 깐다(`Back`).
  @{ Key='pandoc'; Via='winget'; Cmd='pandoc'; Label='pandoc (워드 문서 변환)'; Id='JohnMacFarlane.Pandoc'
     PathDir="$env:LOCALAPPDATA\Pandoc"; For=@('claude','codex','antigravity','copilot'); Back=$true }
  # 공식 pdf 스킬이 PDF 를 합치고 · 쪼개고 · 고치고 · 줄이는 명령 — qpdf. 망가진 PDF 고치기 · 용량 줄이기 · 웹용 정리는 파이썬 패키지로
  #   대신 못 한다. 공식 문서 스킬이 서는 제품마다 깐다.
  #   벤더 길 — GitHub 릴리스의 mingw64 zip 을 고정 자리에 푼다. 그 zip 은 gcc 런타임을 같이 실어 따로 깔 짝이 없고, 판마다 이름이 바뀌는
  #   폴더(`qpdf-<판>-mingw64`)를 `Dir` 하나로 옮겨 PATH 는 `PathDir` 한 줄이다. winget 설치본(NSIS)은 판 이름이 붙은 폴더에 깔려 그
  #   줄이 판마다 갈리므로 벤더 길이 먼저다.
  @{ Key='qpdf'; Via='winget'; Cmd='qpdf'; Label='qpdf (PDF 다루기)'; Id='QPDF.QPDF'; For=@('claude','codex','antigravity','copilot')
     PathDir="$env:LOCALAPPDATA\Programs\qpdf\bin"; Back=$true
     Ways=@(@{ Via='vendor'; Read='github'; Repo='qpdf/qpdf'; Asset='qpdf-{tag}-mingw64.zip'
               Unzip=@{ Root='qpdf-{ver}-mingw64'; Dir="$env:LOCALAPPDATA\Programs\qpdf" }
               Unsigned='실행 파일에 서명이 없다 — GitHub 릴리스 자산을 https 로 받는다' }
            @{ Via='winget' }) }
  # 제작자 칸이 보내는 문서 점검 스킬(`doc-coordinate-audit`)이 링크 · 경로를 재는 도구 — lychee. 칸을 켠 PC 에만 깐다(`Maker`). 설정 저장소의
  #   세션 훅도 까지만(전역 도구 선언의 `[lychee]`), 그 저장소를 안 붙인 PC 에도 서야 해서 여기서도 깐다 — 훅은 이 자리(`Programs`)의 사본을
  #   보면 제 사본을 안 깐다. 훅이 같은 도구를 따로 까는 행이라 뒤에서 안 깐다(위 `Back` 의 조건) — 6 MB 남짓을 바로 받는다.
  #   벤더 길 — GitHub 릴리스의 zip 을 고정 자리에 푼다. zip 안의 폴더 하나에 실행 파일이 바로 들어, 그 폴더를 `Dir` 로 옮기면 PATH 는
  #   `PathDir` 한 줄이다. 앞서 winget 으로 깐 사본은 새 사본이 서면 걷는다(`RetireWinget`).
  @{ Key='lychee'; Via='winget'; Cmd='lychee'; Label='lychee'; Id='lycheeverse.lychee'; Maker=$true
     PathDir="$env:LOCALAPPDATA\Programs\lychee"
     Ways=@(@{ Via='vendor'; Read='github'; Repo='lycheeverse/lychee'; Asset='lychee-x86_64-pc-windows-msvc.zip'
               Unzip=@{ Root='lychee-x86_64-pc-windows-msvc'; Dir="$env:LOCALAPPDATA\Programs\lychee" }; RetireWinget=$true
               Unsigned='실행 파일에 서명이 없다 — GitHub 릴리스 자산을 https 로 받는다' }
            @{ Via='winget' }) }
  # 설정 저장소의 전역 도구 선언이 든 도구는 여기 안 적는다 — npm 도구는 「준비」의 「선언의 npm 도구」 칸이 값 파일의 `#npm-global`
  #   줄을 이 표의 npm 행으로 붙이고(`ConvertFrom-NpmDirective`), PyPI 로 받는 도구(선언의 `pip-package` · 코드 그래프의 uv 따위)는 값
  #   파일의 `#pip-packages` 에 실려 「공용 자산」의 파이썬 패키지와 함께 깔린다. 손으로 적으면 선언에만 더한 도구가 이 PC 에서 조용히 빠진다.
)
# npm 이 전역에 깐 CLI 가 서는 자리 — 배선(`Update-RuntimePath`)이 이 창에 태우고, 마무리의 「사용자 범위 명령 자리」가 새 터미널의
#   PATH 에 심고, 끝 검증이 거기서 잰다(claude-config 결정 0143 · PAISetup #30 ② · #56). 세 자리가 이 한 값을 읽는다.
# 값은 npm 에 묻는다(`Update-NpmGlobalDir` — `npm prefix -g`). 사람이 `npm config set prefix` 를 했거나 Node 가 다른 길(nvm 류 · 다른
#   계정의 MSI)로 선 PC 는 npm 의 기본 자리와 갈린다. 아래 줄은 묻기 전 · 못 물은 판의 물러설 값(npm 의 윈도 기본 자리)이고, 끝 검증은
#   못 물은 판을 「못 쟀다」로 찍는다.
$NpmGlobalDir = "$env:APPDATA\npm"
$script:NpmGlobalAsk = @{ State = 'unasked'; Probe = 'npm prefix -g'; Why = '띄우지 못해' }
# Node 가 환경변수 없이 보는 홈의 전역 폴더 — 윈도에서 Node 는 홈을 `USERPROFILE` 로 잡는다. npm 전역 자리는 Node 의 이름 찾기에 안 들어,
#   저장소 밖의 스크립트가 `require` 로 부르는 꾸러미(행의 `Link`)는 여기 잇는다(`Install-NodeHomeLink`). 설정 저장소를 붙인 PC 의 세션
#   훅(`wire_node_home`)도 같은 자리에 같은 것을 잇는다. 홈이 비면 빈 값이고 잇지 않는다.
$NodeHomeModules = if ($env:USERPROFILE) { Join-Path $env:USERPROFILE '.node_modules' } else { '' }
# 저장소 밖의 `require` 가 그 이름을 푸나 — 파일 시스템 뿌리를 자리로 삼아 맨 이름을 푼다. 그 자리에는 Node 전역 폴더만 남는다(세션
#   훅의 재는 법과 같다). 이름은 첫 인자로 받는다.
$NodeResolveCode = "require('module').createRequire(require('path').parse(process.execPath).root + 'noop.js').resolve(process.argv[1])"

# ── VC++ 런타임 — 파이썬의 C++ 확장이 싣는 `msvcp140.dll` (claude-config 결정 0146) ─────────────────────────
# markitdown → magika → onnxruntime 의 확장 모듈이 이 런타임을 싣는다 — 판이 낮으면 `import` 하는 순간 파이썬이 죽는다(PAISetup #30).
#   공식 재배포 패키지를 winget 으로 받는다. 기계 범위라 관리자 승격이 든다(`Get-ElevationGo`).
$VcRuntime = @{ Name = 'VC++ 런타임'; Id = 'Microsoft.VCRedist.2015+.x64'; Dll = 'msvcp140.dll' }
# 받아들이는 가장 낮은 판 — 14.40 에서 STL 의 `std::mutex` 꼴이 바뀌어, 그 뒤 도구로 지은 모듈을 그보다 옛 런타임에서 돌리면 초기화 중에 죽는다.
#   설치 창의 「올리기」 칸 글자는 이 값을 `-Describe` 의 `vcruntime-min|` 줄로 받는다. `-NoUpgrade` 칸별 설명은 이 판을 글자로 든다 —
#   옮기면 그것도 고친다.
$VcRuntimeMin = [version]'14.40'
# winget · 설치본이 낸 값 가운데 뜻이 정해진 것(결정 0146 — winget 「Return codes」 · Windows Installer 오류 값). 올랐나는 파일의 판이
#   가르고, 이 값들은 안 오른 까닭의 말만 고른다.
$VcRedistRcReboot    = @(3010, 1641, 0x8A150109, 0x8A15010A, 0x8A15010B)   # 다시 시작해야 끝난다 · 다시 시작한 뒤 다시 깐다
$VcRedistRcCancelled = @(1602, 1223, 0x8A15010C, 0x800704C7)                # 사람이(승인 창에서) 물렸다
$VcRedistRcNewer     = @(1638, 0x8A15002B, 0x8A150061, 0x8A15010D, 0x8A15010E)  # 같거나 더 새 판이 이미 깔렸다
# `msiexec` 가 「깔았고 다시 시작해야 끝난다」로 낸 값(Windows Installer 오류 값) — 벤더 MSI 길(`Invoke-VendorWay`)은 섰다로 친다
$MsiRcReboot = @(3010, 1641)

# ── winget 에 넘기는 옵션 — 프로그램 · 데스크탑 앱 · CLI 가 같이 쓴다 ─────────────────────────────
# ⚠ `--source winget` 을 박는다 — 사내에서 빼면 인증서 검증에 걸린다.
# 판정은 종료코드가 아니라 프로브다 — winget 은 이미 깔려 있으면 「올릴 것이 없다」로 0 이 아닌 값을 낸다.
# 소스를 뗀 옵션(`$WGOpts`)을 따로 둔다 — 데스크탑 앱 하나가 스토어 소스에 살아서(`$DesktopApps` 의 `Source`) 소스를 붙박이로 두면 그 앱을
#   못 부른다. 나머지는 `$WG` 를 쓴다 — 붙이는 자리를 한 줄로 두어 둘이 안 갈린다.
$WGOpts = @('--exact','--silent',
            '--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
$WG = @('--source','winget') + $WGOpts
# winget 이 「입력 조건과 일치하는 설치된 패키지를 찾을 수 없다」로 끝난 값(`APPINSTALLER_CLI_ERROR_NO_APPLICATIONS_FOUND`). `winget list`
#   의 0 아닌 값 가운데 이것만 「없다」다 —소스를 못 열었거나(인증서 `0x8A15005E`) 그 밖으로 진 값은 「못 쟀다」다(결정 0145).
$WingetNotInstalled = 0x8A150014

# ── 데스크탑 앱의 짝으로 먼저 서야 하는 런타임 — **있으면 안 깐다** (PAISetup #16 · 결정 0059) ──────────────────
# ⚠ **`Test-DesktopApp` 으로 못 잰다 — 레지스트리에 묻는다.** WebView2 는 GUI 앱이 아니라 런타임이라 시작 메뉴(`Get-StartApps`)에
#   안 서고, `winget list` 는 찾기는 하는데 이름과 판을 Edge 의 것으로 낸다. 레지스트리가 WebView2 를 찾는 앱이 실제로 보는
#   자리다. 기계 자리와 사용자 자리를 둘 다 본다(설치 갈래가 둘이다).
# 판을 안 견주고 「있나」만 본다 — 하한을 벤더가 안 내(매니페스트에 `Dependencies` 가 없다) 숫자를 박으면 근거 없는 규칙표가 된다.
#   이 런타임은 Edge 채널을 타는 Evergreen 이라 한 번 서면 저절로 따라간다.
# ⚠ **`--source winget` 을 박는다.** 안 박으면 msstore 까지 훑다가 그쪽 인증서 오류(`0x8a15005e`)로 설치가 시작도 못 하는데,
#   종료코드는 0 이라 성공으로 보인다.
$WebView2Guid = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'

# ── Node 가 말을 거는 자리 — **목록이 진본이다** ─────────────────────────────────
# 신뢰를 이을 근거를 여기서 잰다(`Wire-NodeTrust`). Node 를 태우는 곳이 늘면 한 줄 더한다.
#   이 설치가 실제로 여는 곳만 든다 — 신뢰 저장소를 통째로 훑으면 이 PC 가 믿는 CA 를 다 옮겨 적게 되고, 사본은 낡는다.
$TlsHosts = @(
  'marketplace.visualstudio.com'   # 확장을 받는 곳
  'update.code.visualstudio.com'   # VS Code 가 판을 묻는 곳
  'registry.npmjs.org'             # Claude Code CLI 를 받는 곳
)

# ── 묻고 잴 이름 표(`$Vars`)는 「준비」에 선다 — 이름과 설명만 들고 값은 없다 ────────────────────────
# 심는 목록이 아니다 — 값 파일에 있는 이름은 표에 없어도 다 심는다(「키와 값」의 「값 파일이 든 나머지 이름」 칸). 표가 드는
#   것은 없을 때 물을 것과 끝에 재서 [O]/[X] 로 찍을 것이다.
# 게이트웨이는 `ANTHROPIC_API_KEY`(x-api-key)와 `ANTHROPIC_AUTH_TOKEN`(Bearer)을 둘 다 받는다. CLI 는 AUTH_TOKEN 으로도 서므로
#   이름을 하나로 둔다 — 둘을 다 물으면 받는 사람이 어느 것이 제 키인지 판단해야 한다.
# `Gateway` 는 「게이트웨이를 쓸 때 필요」다 — 쓰나는 자리에 달렸고 자리는 프로브(`#site-probe`)가 가른다. 표는 주소가 있으면
#   쓰고 없으면 안 쓰는 것으로만 판정한다 — 자리 판별을 표에 옮겨 적으면 같은 규칙이 두 자리에 산다.

# ── 데스크탑 앱 — **목록이 진본이다.** 「데스크탑 앱」 걸음이 깔 때도, 「마무리」의 「연다」 칸이 띄울 것을
#    찾을 때도 이 표에서 판다 ──
# 앱마다 설치 길이 달라 표가 id 만이 아니라 길 목록(`Ways` — `$Apps` 머리의 「길 목록」과 같은 꼴)까지 든다 — 갈림이 설치 칸 안에
#   숨으면 앱이 늘 때 표만 고쳐서는 안 걸린다. `Id` · `Source` 는 winget 이 이 앱을 아는 이름과 소스다 — 깔렸나 · 「올릴 것」 목록 ·
#   winget 길이 다 이 둘로 묻는다.
# `Upgrade` — 깔린 앱을 무엇이 올리나. 안 적으면 길 목록을 따른다(벤더 판으로 가르고 못 읽으면 winget 「올릴 것」 목록 · `Get-UpgradeRoute`).
#   · `@{ Via = 'none' }` — 올리지 않는다. 있으면 두고 없으면 깐다
#   · `@{ Via = 'updater'; Exe; Args }` — 앱의 제 갱신기를 깐 직후와 이미 있을 때 한 번씩 부른다(`Invoke-AppUpdater`). 갱신기는 새 판이
#     없으면 받지 않고 끝난다. 갱신기 파일이 없는 PC(다른 꼴로 깔린 앱)는 길 목록 그대로다. winget 이 없는 PC 에서도 돈다
#     `Msix = @{ Family; App; Url }` — 갱신기 파일이 없고 이 꾸러미 가족(MSIX)으로 깔렸으면 벤더 MSIX 주소(`Url` — 판 없는 넘김)의
#     판과 견주고 MSIX 로 올린다(`Update-MsixApp`). winget 목록과는 견주지 않는다 — 번호 체계가 달라 「최신」이 거짓이 된다
# `App` — 시작 메뉴에 뜨는 이름(띄울 때 찾는 글자). 패키지 id 와 다른 것을 가리켜 따로 적는다 — 스토어 제품은 id 가
#   `9PLM9XGG6VKS` 꼴이라 거기서 팔 것이 없다.
# 「깔렸나」는 시작 메뉴 이름(`App`) → 윈도우의 설치 목록 → winget 목록 차례로 묻는다(`Measure-DesktopApp` · 결정 0145).
#   설치 목록의 자는 행이 든다:
#     · `Reg`  — 레지스트리 `Uninstall` 의 `DisplayName` 에 거는 `-like` 꼴. 「있다」만 세운다(이름은 벤더가 바꾼다)
#     · `Appx` — 스토어 꼴 앱의 꾸러미 가족. 「있다」도 「없다」도 세우고, 이 행에는 winget 목록을 안 묻는다
#   둘 다 없는 행은 시작 메뉴와 winget 목록이 잰다.
# `When` — 언제 까나는 행이 든다(이슈 #16 · 결정 0059). 게이트웨이를 물어야 쓸모가 있나는 앱의 성질이라서다. 값 파일의
#   `#desktop-app` 은 전체 스위치로 남는다(없으면 아무것도 안 깐다).
#     · `offsite` — 사외로 판정될 때만. 게이트웨이를 물어야 쓸모가 있는 앱들. 안 적으면 이 값이다
#     · `any`     — 자리를 안 가린다. 제 인증으로 서는 앱
# `Requires` — 짝으로 먼저 깔 런타임. winget 매니페스트의 `Dependencies` 가 비어 winget 이 안 챙기는 자리를 우리가 챈다.
#   공용 목록(`$Apps`)에 안 넣어 그 앱을 고른 사람만 받는다.
# `Front` — 「데스크탑 앱」 걸음이 이 행을 설치 창에서 깐다. 설치가 사람이 누를 창으로 넘어갈 수 있는 행이다 — 그 안내 줄은 창이
#   뜨는 때 서야 한다. 안 적은 행은 숨은 자식(`Start-RowChild`)으로 다른 행과 동시에 깔고 「공용 자산」 걸음 끝에서 화면 줄을 거둔다.
# Claude 데스크탑의 판 없는 MSIX 주소 — 최신 판의 MSIX 파일로 넘긴다. Claude 행의 벤더 길(판 읽기 · 곁의 Squirrel 설치본)과 MSIX 꼴로 선
#   PC 의 올리기(`Upgrade.Msix`)가 같이 읽는다.
$ClaudeMsixLatest = 'https://claude.ai/api/desktop/win32/x64/msix/latest/redirect'
$DesktopApps = @(
  # Claude 는 Squirrel 꼴(사용자 범위 · 제 갱신기 `Update.exe`)로 깐다. 깔 때는 벤더 길이 먼저다 — 판 없는 공식 주소 가운데 이 설치기의
  #   받는 손(.NET)에 열린 것은 MSIX 주소(`$ClaudeMsixLatest`) 하나이고(exe · setup 주소는 403), 그 넘김이 가리키는 판 폴더에 같은 이름의
  #   Squirrel 설치본(`…/releases/win32/x64/<판>/Claude-<지문>.exe`)이 나란히 선다(`Sibling`). 그 설치본은 winget 매니페스트의 exe 설치본과
  #   같은 꼴 · 같은 무음 인자(`--silent`)다. 판을 넘김 주소의 경로에서 읽으므로 한 번에 최신 판이 선다 — winget 은 매니페스트에 박힌
  #   옛 판을 깔아 갱신기가 곧바로 한 번 더 받게 된다. 벤더 길이 지면(곁 파일이 없다 · 서명이 다르다) winget 이다. 서명자는 Claude 의
  #   MSIX 꾸러미 게시자 · Claude Code CLI 의 서명자와 같은 이름이다.
  #   MSIX 파일로는 깔지 않는다 — 관리자 승인이 드는 꾸러미 서비스를 싣고, 설정 자리가 Squirrel 꼴과 갈린다. 깔린 앱의 판은 갱신기가 공식
  #   배포 주소에서 따라간다. 공식 배포 주소는 그 갱신기가 읽는 공개 목록(`RELEASES`)이 선 자리다 — 앱이 제 안에서 쓰는 주소는 기기 값이
  #   붙어야 열린다.
  # 이미 MSIX 꼴(`Claude_pzs8sxrjxfjjc`)로 선 PC 는 앱이 제 안에서 새 꾸러미를 받아 두지만, 떠 있으면 윈도우가 등록을 앱이 닫힐 때로
  #   미룬다 — 로그온 때 윈도우의 시작 작업(`ClaudeStartup`)이 앱을 먼저 띄워 오토런 자리에서는 늘 떠 있다. 그래서 설치기가 닫고
  #   세우고 다시 띄운다(`Msix`). winget 목록은 Squirrel 번호(`2.x`)라 MSIX 번호(`4.x`)와 견줄 수 없다.
  # `Reg` — 설치 목록 이름이 `Claude` 그대로다(HKCU · Squirrel 이 판을 올릴 때 같이 고친다). 이름 전체로 건다.
  @{ Key = 'claude'; Label = 'Claude 데스크탑'; App = 'Claude'; Reg = 'Claude'
     Id = 'Anthropic.Claude'; Source = 'winget'
     Ways = @(@{ Via = 'vendor'; Read = 'redirect'; Url = $ClaudeMsixLatest; Sibling = '.exe'
                 SilentArgs = @('--silent'); Signer = 'Anthropic, PBC' }
              @{ Via = 'winget' })
     Upgrade = @{ Via = 'updater'; Exe = '%LOCALAPPDATA%\AnthropicClaude\Update.exe'
                  Args = @('--update=https://downloads.claude.ai/releases/win32/x64')
                  Msix = @{ Family = 'Claude_pzs8sxrjxfjjc'; App = 'Claude'; Url = $ClaudeMsixLatest } } }
  # ⚠ **코덱스는 ChatGPT 앱 안에 산다 — `App` 은 `ChatGPT` 여야 한다.** 사람 눈에 닿는 이름(시작 메뉴 · 매니페스트
  #   `DisplayName` · 실행 파일 `app/ChatGPT.exe`)이 다 `ChatGPT` 이고 `Codex` 는 꾸러미 이름(`OpenAI.Codex_…!App`)에만 남는다.
  #   `Codex` 로 두면 멀쩡히 깔아 놓고 이름으로 되찾지 못해 「설치 실패」로 찍는다.
  # 길이 둘이고 두 길이 지는 자리가 엇갈린다 — 앞길이 흔한 갈래를 들고 지면 뒷길로 간다:
  #     · winget msstore — TLS 를 가로채는 회선에서는 고정 인증서 검사가 `0x8a15005e` 로 져 소스를 못 연다 · 열린 회선에서는
  #       조용히 깐다
  #     · 스토어 설치 스텁(`StoreInstaller.exe /S` · 웹의 [다운로드] 단추가 주는 공식 길) — 스토어가 막힌 회선에서는 넘길 곳이
  #       없어 제가 조용히 깐다 · 열린 회선에서는 스토어 창으로 넘기고 빠진다. 판 없는 고정 주소라 깔 때만 쓴다. 서명자는 아직 안
  #       쟀다(`Unsigned`)
  # `Upgrade = none` — 스토어 앱 갱신은 윈도우 업데이트를 타는데 사내에서 그쪽이 끊긴다(`0x80072EFD`) — 없으면 깔고 있으면 둔다.
  # 깔렸나는 꾸러미 가족(`Appx`)이 잰다 — msstore 의 winget 목록은 깔린 채로 「안 깔렸다」를 내고, 막힌 회선에서는 열리지도
  #   않는다. 가족 이름은 시작 메뉴 손잡이(`OpenAI.Codex_2p2nqsd0c76g0!App`)의 앞마디다.
  # `Front` — 스토어 설치 스텁이 열린 회선에서 스토어 창으로 넘기면 사람이 [다운로드]를 눌러야 선다. 그 안내 줄이 창이 뜨는 때 서도록
  #   이 창에서 깐다(`Front` 의 뜻은 표 머리말).
  @{ Key = 'codex';  Label = 'Codex 데스크탑';  App = 'ChatGPT'; Appx = 'OpenAI.Codex_2p2nqsd0c76g0'; Front = $true
     Id = '9PLM9XGG6VKS'; Source = 'msstore'; Upgrade = @{ Via = 'none' }
     Ways = @(@{ Via = 'winget' }
              @{ Via = 'vendor'; Url = 'https://get.microsoft.com/installer/download/9PLM9XGG6VKS'; SilentArgs = @('/S')
                 Unsigned = '스토어 설치 스텁 — 서명자를 아직 안 쟀다' }) }
  # Gemini 데스크탑은 안 깐다 — 사내 회선에서 구글 스텁(11.8MB)은 받아지는데 그 스텁이 알맹이를 받으러 갈 때 끊기고
  #   (`0x80072EFE` 연결 중단), 구글 갱신기가 제 작업을 지우고 되돌아 나간다. 집에서는 깔리므로 필요하면 사람이
  #   <https://gemini.google.com/app> 에서 받는다 — 그 자리는 안티그래비티가 든다.
  # 안티그래비티는 판 없는 공식 주소가 없다(공식 다운로드 페이지도 판 · 빌드 번호가 박힌 주소를 준다). 대신 앱이 제 자동 갱신
  #   (electron-builder · 설치본 안의 `resources/app-update.yml` · 채널 `latest-${arch}-win`)에 쓰는 피드가 판 · 받을 주소 · SHA512 를
  #   댄다(`Read = 'feed'`). 설치본은 winget 이 돌리는 그 nullsoft 설치본이다(사용자 범위 · `/S`).
  #   ⚠ 피드 주소는 공개 약속이 아니다(Cloud Run 프로젝트 번호가 든 호스트) — 바뀌면 판을 못 읽어 winget 으로 물러선다. 피드는 앱 판
  #   머리(`x-app-version`)와 단계 배포 값(`x-user-staging-id`)에 따라 답을 가른다 — 머리 없이 묻는 우리는 단계 배포를 앞질러 받을 수 있다.
  # ⚠ **패키지 이름을 바꿀 때 받는 호스트를 다시 본다.** `Google.Antigravity`(「Antigravity 2.0」)는 `storage.googleapis.com`
  #   에서 와 사내 회선에서 열리고, 같은 페이지의 「Antigravity IDE (Standalone)」은 `edgedl.me.gvt1.com` 에서 와 사내에서
  #   TLS 악수부터 진다 — 둘은 판 번호도 계보도 다른 별개 물건이다.
  # `Reg` — 설치 목록 이름에 판이 붙는다(`Antigravity 2.22.0` · HKCU). 곁에 같은 머리의 딴 물건 `Antigravity CLI` 가 서므로 이름
  #   뒤에 숫자가 오는 꼴만 잡는다.
  @{ Key = 'antigravity'; Label = 'Antigravity 데스크탑'; App = 'Antigravity'; Reg = 'Antigravity [0-9]*'
     Id = 'Google.Antigravity'; Source = 'winget'
     Ways = @(@{ Via = 'vendor'; Read = 'feed'
                 Feed = 'https://antigravity-hub-auto-updater-974169037036.us-central1.run.app/manifest/latest-x64-win.yml'
                 SilentArgs = @('/S'); Signer = 'Google LLC' }
              @{ Via = 'winget' }) }
  # `When = 'any'` — 게이트웨이를 안 타고 제 인증으로 GitHub 에 붙어 사내에서도 깔 값이 있다. 제품이 사내에서 안 서는 동안(제품 표의
  #   `When`)은 이 행도 안 깐다.
  # ⚠ **id 는 `GitHub.CopilotApp` 이다** — `GitHub.Copilot` 은 CLI 쪽 딴 물건이다. 지문은 winget 매니페스트의
  #   `InstallerSha256` 이 든다.
  # `Requires` — WebView2 를 타는데 매니페스트에 `Dependencies` 가 없어, 없는 기계(사내 VDI 이미지)에서는 설치가 그 자리에서
  #   진다. 있으면 안 깐다(레지스트리에 묻는다).
  # 로그인은 사람이 한다 — 대화형 인증(회사 IdP · MFA · 기기 조건)이라 설치기가 낄 자리가 없다. 사외 개인 PC 에서 회사 계정은
  #   조건부 액세스가 막고(기기 미등록 `53003`) 그때는 개인 계정으로 쓴다 — 설치의 실패가 아니다.
  # `Reg` — 설치 목록 이름은 `GitHub Copilot` 그대로다(HKCU). 기계 범위의 `Copilot` 은 Microsoft Copilot 이라 이름 전체로 건다.
  # 벤더 길(`redirect`) — GitHub 릴리스의 `latest/download/<자산>` 은 API 를 안 묻고(공용 출구 IP 의 API 한도) 그 판의 자산으로 넘긴다.
  #   자산 이름에 판이 없어 주소가 판마다 같다. 설치본은 winget 이 돌리는 그 nullsoft 설치본이다(사용자 범위 · `/S`).
  @{ Key = 'copilot'; Label = 'GitHub Copilot 데스크탑'; App = 'GitHub Copilot'; Reg = 'GitHub Copilot'
     Id = 'GitHub.CopilotApp'; Source = 'winget'; When = 'any'
     Ways = @(@{ Via = 'vendor'; Read = 'redirect'; Url = 'https://github.com/github/app/releases/latest/download/GitHub-Copilot-windows-x64-setup.exe'
                 SilentArgs = @('/S'); Signer = 'GitHub, Inc.' }
              @{ Via = 'winget' })
     Requires = @('Microsoft.EdgeWebView2Runtime') }
)

# ── 큰 걸음 — **머리줄과 걸린 초 줄이 이 표에서 난다** ─────────────────────────────────────
#    번호는 표의 차례, 분모는 표의 길이다. 흐름은 열쇠로 들고 난다(`Enter-Step` · `Exit-Step`).
$Steps = @(
  @{ Key = 'programs';   Title = '프로그램' }
  @{ Key = 'extensions'; Title = 'VS Code 확장' }
  @{ Key = 'desktop';    Title = '데스크탑 앱' }
  @{ Key = 'cli';        Title = 'CLI' }
  @{ Key = 'keys';       Title = '키와 값' }
  @{ Key = 'site';       Title = '사내 연결' }
  @{ Key = 'home';       Title = 'Claude 홈 설정' }
  @{ Key = 'assets';     Title = '공용 자산' }
  @{ Key = 'tools';      Title = '도구별 홈' }
  @{ Key = 'repo';       Title = '설정 저장소' }
  @{ Key = 'register';   Title = 'Claude 플러그인' }
  # `Only` — 묶음이 이름을 댈 때만 도는 걸음이다. 설치 전체의 흐름에는 안 들어 그 머리줄 번호 · 분모에도 안 센다.
  @{ Key = 'remove';     Title = '걷어내기'; Only = $true }
)

# ── 「바꾸기」 묶음 — 사람이 바꾼 값 하나가 닿는 걸음만 다시 돈다(`-Only`) ─────────────────────────────
# 사람이 고르는 것은 값(키 · 저장소)이고, 어느 걸음이 도는지는 이 표가 든다 — 걸음 이름을 사람에게 고르게 하면 걸음을 가를 때마다 문이 는다.
#   `Steps` — 도는 걸음. 걸음 차례는 `$Steps` 의 차례다. 묶음의 걸음이 기대는 앞 걸음은 묶음 안에 둔다 — 빠지면 `Assert-StepsDone` 이
#     그 걸음을 멈춘다(빈 값으로 걷거나 심지 않는다).
#   `Launch` — 끝에 앱을 다시 여나. 환경을 바꾼 묶음만 연다 — 이미 뜬 창은 새 환경을 안 문다.
#   `Record` — 지난번에 고른 것의 기록 위에서만 도나(바꾸기). 걷어내기는 기록이 없는 PC 에서도 돈다.
# 키 묶음에 「사내 연결」이 드는 것은 실제 키로 게이트웨이에 묻는 끝 검증이 그 걸음이 세운 프록시를 지나고 주소가 바뀌면 프록시 포트도
#   바뀌어서다. 「Claude 홈 설정」은 사외 판에서 홈 settings.json 의 env 로 미는 주소 · 모델과 옛 키 사본을 맞춘다.
# 걷어내기 묶음은 칸을 끈 도구의 것을 걷는 손이 든 걸음이다 — 고른 것을 다 끄고 돌리면 그 손들이 우리 것을 걷는다. 그래서 걸음에 심는
#   자리를 더하면서 칸을 껐을 때 걷는 손을 같이 지으면 걷어내기에도 저절로 든다. 프로그램 · 확장 · 앱 · CLI · 공용 자산 · 설정 저장소 ·
#   플러그인 걸음은 까는 걸음이라 안 돈다. 그 길로 안 걷히는 것은 끝 걸음 「걷어내기」가 든다.
$OnlyBundles = [ordered]@{
  key       = @{ Steps = @('keys', 'site', 'home');                    Launch = $true;  Record = $true }
  repo      = @{ Steps = @('repo');                                    Launch = $false; Record = $true }
  uninstall = @{ Steps = @('keys', 'site', 'home', 'tools', 'remove'); Launch = $false; Record = $false }
}
# ── 걷어내기 표 — 미리 보기와 끝 걸음 「걷어내기」가 같이 읽는다 ─────────────────────────────────────────
# 갈래는 셋이다. 미리 보기(`-Preview`)는 갈래마다 한 줄씩 낸다 — `remove|always|<이름>|<무엇>|<절>` · `remove|ask|<열쇠>|<이름>|<무엇>|<절>` ·
#   `remove|keep|<이름>|<까닭>|<절>`. 설치 창이 그 줄로 확인 창을 짓고, 안내 글(`UNINSTALL.md`)의 걷어내기 목록도 그 줄에서 지어진다
#   (claude-config `scripts/build-uninstall-list.ps1` — 배포본 뽑기의 건넴 전 문이 낡음을 잰다).
#   `Doc` 는 그 줄을 손으로 되돌리는 법이 든 안내 글의 절 제목들이다(미리 보기에서는 `;` 로 잇는다) — 없는 절을 대면 짓는 손이 멈춘다.
#   · 늘 걷는다(`$UninstallAlways`) — 설치가 넣었다는 기록이 있거나 우리 이름이 든 것. 앞 넷은 걷어내기 묶음의 걸음이 칸을 끈 도구의
#     것을 걷는 손으로 걷고, 뒤 셋은 끝 걸음이 걷는다. 차례가 곧 걷는 차례다 — 자동 실행 작업이 맨 먼저(남기면 로그온 · 밤 회차가 다
#     깐다), `~/.paisetup` 과 고른 도구 값이 맨 나중(그 값을 읽는 손이 다 돈 뒤다)
#   · 물어서 걷는다(`$UninstallAsk`) — 설치 전부터 쓰던 프로그램일 수 있고 기록 · 글자는 사람의 자료다. 설치가 「깔았다」와 「이미
#     있었다」를 적어 두지 않아 프로그램은 다 묻는다. 고른 열쇠만 `-Remove` 로 받는다. 프로그램은 설치 표(`$Clis` · `$DesktopApps` ·
#     `$Extensions` · `$Apps`)에서 뽑는다 — 이름과 Id 를 여기 다시 적지 않는다
#   · 남긴다(`$UninstallKeep`) — 사용자가 남기라 한 것 · 다른 프로그램이 쓰는 것 · 누가 넣었는지 못 가리는 것 · 사람의 작업
$UninstallAlways = @(
  @{ Label = '자동 업데이트 작업'; Doc = @('자동 실행 작업'); What = "작업 스케줄러에 등록한 $AutoRunTaskName · $AutoRunNightTaskName 작업" }
  @{ Label = '회사 게이트웨이 연결'; Doc = @('사용자 환경변수', '프록시 감시 작업', 'Codex 와 안티그래비티의 회사 설정'); What = '게이트웨이 주소와 API 키, 로컬 프록시, Codex · Antigravity 의 회사 설정' }
  @{ Label = '설치가 넣은 설정 값'; Doc = @('사용자 환경변수', 'Claude 홈 설정', 'agy 맡기기 값', 'Codex 와 Copilot 맡기기 값'); What = '환경변수와 Claude 설정(settings.json)에 넣은 값 — 설치 뒤 직접 바꾼 값은 그대로 둡니다' }
  @{ Label = '도구에 넣은 규범 · 스킬'; Doc = @('제작자 칸이 놓은 것', '칸 없이 깔린 스킬', '안티그래비티의 훅', '안티그래비티의 리뷰 에이전트', 'Copilot 의 훅과 스킬 설명 한도', 'Codex 훅', '브라우저 MCP', '자동 승인'); What = 'Claude · Codex · agy · Copilot 에 넣은 규범 · 룰 · 에이전트 · 스킬 · 훅, 브라우저 MCP 등록, 자동 승인 설정' }
  @{ Label = '홈 폴더에 넣은 자료'; Doc = @('홈에 깔린 환경 자료'); What = '~/.claude 의 posco · seeds 폴더, 회사 인증서 사본, Node 모듈 연결 — 설치 뒤 직접 고친 파일은 그대로 둡니다' }
  @{ Label = '바로 가기'; Doc = @('바로가기'); What = '바탕화면과 시작 메뉴에 만든 설치기 바로 가기' }
  @{ Label = '설치 파일과 기록'; Doc = @('paisetup 폴더와 고른 도구 값', '펴 둔 설치 묶음'); What = '~/.paisetup · %LOCALAPPDATA%\Claude Code Setup 의 설치 파일과 기록, PAISETUP_* 환경변수 — 백업과 설치 로그(logs)는 남기고, 지금 실행 중인 설치 파일은 창을 닫은 뒤 지웁니다' }
)
$UninstallProductKeys = @($Products | ForEach-Object { $_.Key })
$UninstallAsk = @(
  @{ Key = 'cli'; Label = '도구 CLI'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'
     Npm = @($Clis | Where-Object { $_.Pkg -and $UninstallProductKeys -contains $_.Key })
     Winget = @($Clis | Where-Object { $_.Via -eq 'winget' -and $_.Id -and $UninstallProductKeys -contains $_.Key }) }
  @{ Key = 'doc-tools'; Label = '문서 도구'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'
     Winget = @($Clis | Where-Object { $_.Via -eq 'winget' -and $_.Id -and $UninstallProductKeys -notcontains $_.Key }) }
  @{ Key = 'browser'; Label = 'Playwright 와 내려받은 브라우저'; Doc = @('브라우저 MCP'); Why = '다른 도구도 쓸 수 있습니다'
     Npm = @($Clis | Where-Object { $_.Key -eq 'playwright' }); Dirs = @((Join-Path $env:LOCALAPPDATA 'ms-playwright')) }
  @{ Key = 'desktop'; Label = '데스크탑 앱'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'; Desktop = @($DesktopApps) }
  @{ Key = 'vscode-ext'; Label = 'VS Code 확장'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'; Ext = @($Extensions) }
  @{ Key = 'vscode'; Label = 'VS Code'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓰는 편집기입니다'; Winget = @($Apps | Where-Object { $_.Need -eq 'vscode' } | ForEach-Object { @{ Label = $_.Name; Id = $_.Id } }) }
  @{ Key = 'gh'; Label = 'GitHub CLI'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓸 수 있습니다'; Winget = @($Apps | Where-Object { $_.Cmd -eq 'gh' } | ForEach-Object { @{ Label = $_.Name; Id = $_.Id } }) }
  # 아래 셋의 자리는 스킬 · 훅이 쓰는 자리다(설치기가 심지 않는다) — 걷어내기가 찾아 걷을 수 있게 여기 둔다.
  @{ Key = 'mail'; Label = '메일 비서의 예약 작업과 기록'; Doc = @('메일 비서가 건 작업과 그 기록'); Why = 'PC 를 넘길 때는 지우세요'
     Tasks = @(@{ Path = '\mail-secretary\'; Name = 'mailbox-scan' }, @{ Path = '\mail-secretary\'; Name = 'daily-brief' }); Dirs = @((Join-Path $env:LOCALAPPDATA 'mail-secretary')) }
  @{ Key = 'texts'; Label = '문서에서 뽑은 글과 이미지 문의 기록'; Doc = @('그림 문의 기록', '읽어 둔 글자'); Why = 'PC 를 넘길 때는 지우세요'
     Dirs = @((Join-Path $env:USERPROFILE '.drm-read-text'), (Join-Path $env:USERPROFILE '.company-ecm-text'), (Join-Path $env:USERPROFILE '.image-gate')) }
  @{ Key = 'key-blob'; Label = '암호화해 둔 회사 API 키'; Doc = @('사외에서 다시 누르면'); Why = 'PC 를 넘길 때는 지우세요'; Files = @($CompanyKeyBlob) }
)
$UninstallKeep = @(
  @{ Label = 'Python · Git · Node.js'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓰는 기본 도구입니다' }
  @{ Label = 'VC++ 런타임'; Doc = @('남겨도 되는 것'); Why = '다른 프로그램도 사용합니다' }
  @{ Label = 'PATH · PowerShell · winget 설정'; Doc = @('사용자 PATH 의 두 줄', 'PowerShell 의 스크립트 실행', 'winget 다운로드 방식'); Why = 'PATH 의 npm · pip 폴더, PowerShell 실행 정책, winget 설정은 다른 프로그램이 넣었을 수도 있어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요' }
  @{ Label = 'Word 의 PDF 변환 설정'; Doc = @('워드의 PDF 변환 안내'); Why = '설치가 바꿨는지 알 수 없어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요' }
  @{ Label = '~/repos 의 저장소와 폴더 신뢰 설정'; Doc = @('남겨도 되는 것'); Why = '내 작업물입니다' }
)

# 이번 실행이 도는 걸음 — 묶음을 안 골랐으면 묶음 전용(`Only`)이 아닌 걸음 전부다. 머리줄의 번호 · 분모(`Get-StepTitle`)와 걸음의
#   문(`Test-StepOn`)이 이것을 읽는다.
$StepsOn = @($Steps | Where-Object { -not $_.Only } | ForEach-Object { $_.Key })
$Uninstalling = ($Only -ceq 'uninstall')
if ($Only) {
  if (-not $OnlyBundles.Contains($Only)) {
    Write-Host "! -Only 는 $(@($OnlyBundles.get_Keys()) -join ' · ') 가운데 하나입니다 — 받은 값: $Only" -ForegroundColor Red
    exit 2
  }
  # 고른 것을 바꾸는 깃발은 같이 못 준다 — 묶음 밖 걸음이 안 도는데 기록만 새 선택으로 바뀌면, 깔지 않은 것이 깔린 것으로 남는다.
  $choiceFlags = @('Pick', 'ChoicesFull', 'PersonalFor', 'WithPersonalConfig', 'NoVsCode', 'NoDevTools', 'DevTools', 'AutoRun', 'NoAutoRun', 'NoUpgrade')
  $clash = @($choiceFlags | Where-Object { $PSBoundParameters.ContainsKey($_) })
  if ($clash.Count) {
    Write-Host "! -Only 는 고른 것을 바꾸는 깃발과 함께 줄 수 없습니다 — $(@($clash | ForEach-Object { "-$_" }) -join ' · ') (설치 전체로 실행하세요)" -ForegroundColor Red
    exit 2
  }
  $StepsOn = @($Steps | ForEach-Object { $_.Key } | Where-Object { $OnlyBundles[$Only].Steps -contains $_ })
}
if (($Remove -or $Preview) -and -not $Uninstalling) {
  Write-Host '! -Remove · -Preview 는 걷어내기(-Only uninstall)에서만 씁니다' -ForegroundColor Red
  exit 2
}
# 물어서 걷을 것 가운데 사람이 고른 열쇠 — 표에 없는 열쇠는 멈춘다(오타 하나로 걷을 것이 조용히 빠지지 않게).
$RemoveKeys = @($Remove -split '[,\s]+' | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
$removeUnknown = @($RemoveKeys | Where-Object { @($UninstallAsk | ForEach-Object { $_.Key }) -notcontains $_ })
if ($removeUnknown.Count) {
  Write-Host "! -Remove 에 모르는 열쇠 — $($removeUnknown -join ' · ') (쓸 수 있는 것: $(@($UninstallAsk | ForEach-Object { $_.Key }) -join ' · '))" -ForegroundColor Red
  exit 2
}

# 「도는 중」 한 줄(`Say-Busy`)이 고르는 동작 낱말 표 — 줄의 꼴 `  <대상> — <동작>중 … (<수단> · <덧말>)` 은 그 함수 하나가 든다.
# 설치 창은 몸통이 찍은 마지막 한 줄을 「지금 하는 일」로 띄운다(`install.ui.ps1` 의 `Step-Line`) — 안 찍는 자리는 직전 결과
#   줄이 걸린 채 오래 돌아 멎은 것과 구분이 안 된다. 그래서 시간이 드는 걸음은 들어가기 전에 `Say-Busy` 를 부르고, 동작 낱말은
#   이 표에서만 고른다. 결과 줄(`— 깔았다 · 있음 · 최신 · 올렸다`)은 자리마다 까닭이 달라 제 자리가 찍는다.
$BusyVerbs = [ordered]@{
  install = '설치 중'
  upgrade = '업데이트 중'
  upcheck = '업데이트 확인 중'
  fetch   = '다운로드 중'
  wait    = '기다리는 중'
  remove  = '제거 중'
  background = '백그라운드에서 설치 중'
}

#region 라이브러리 — 흐름이 부르는 함수는 다 여기 선다. 정의만 있고 도는 문장은 없다

. "$PSScriptRoot/install/lib/screen.ps1"

. "$PSScriptRoot/install/lib/process.ps1"
# 자동 실행 몸통과 설치 창은 오래된 코드일 수 있어 설치된 엔진 파일에서 함수 이름으로 읽는다.
# 이 함수들은 이 파일에 두고 조각으로 옮기지 않는다.

# 「우리 엔진인가」 — 프로세스 하나(Win32_Process)를 받아 `install`(설치 몸통) · `autorun`(자동 실행 몸통) · `deploy`(설정 저장소의
#   배포 — 설치의 손자로 서서 홈 사본을 쓴다) · 빈 글자(우리 것이 아니다)를 낸다. **이 자는 하나다** — 몸통의 겹침 찾기
#   (`Find-EngineHolders`)와 자동 실행 몸통의 가드(`Get-OtherEngines` — 가장 높은 판의 엔진에서 이 함수를 떼어 들인다)가 다 이것으로
#   가른다. 따로 적으면 한쪽만 고친 판이 나와 두 가드가 다른 것을 센다.
#   · 돌리는 스크립트는 `-File` 의 인자다(5.1 이 받는 줄임 `-f` · `-fi` · `-fil` 도). `-File` 이 없는 꼴(`-Command "& '…'"`)은 명령줄에서
#     세 이름으로 끝나는 첫 낱말이다. 그 스크립트 이름이 `install.ps1` · `autorun.ps1` · `deploy.ps1` 이 아니면 우리 것이 아니다 — 남의 스크립트가 우리 설치기 자리를 인자로 받는
#     판(검사가 `-Installer …\install.ps1` 을 넘긴다)을 안 센다
#   · 같은 이름의 남 스크립트(scoop · 사내 도구의 `install.ps1` · 팀의 `deploy.ps1`)는 우리 표지로 가른다. 설치 · 자동 실행 몸통은
#     그 파일에 `$mark` 를 든다(빗장 이름 · 이 함수 자신). 배포는 설정 저장소 뿌리의 것이다 — 곁에 `memory/` 가 서고(찾는 자
#     `claude-config-path.sh` 의 지문) 파일이 제 이름 줄(`$markDeploy` — 첫 판부터 머리 줄이다)을 든다
#   · **못 가르면 우리 것으로 센다** — 상대 경로(그 프로세스의 작업 폴더를 모른다) · 못 읽는 파일(지워진 옛 판 폴더). 놓치면 겹쳐 돌아
#     반쪽 상태가 남고, 더 센 것은 기다리고 묻는 것으로 끝난다
#   · 로그인 창 자식(`-GhLoginOnly`)은 빗장 앞에서 나가 빗장을 안 쥐므로 우리 엔진으로 안 센다(`Start-GhLoginChild`). 다른 사용자
#     것은 `CommandLine` 이 비어 와 안 골라진다 — 못 본 것을 끝내지 않는다
# ⚠ **이 함수는 다른 함수에 기대지 않는다** — 자동 실행 몸통이 이름으로 떼어 혼자 세운다.
function Get-EngineKind($Proc) {
  $mark = 'PAISetup'
  $markDeploy = '# claude-config -> '
  $cl = [string]$Proc.CommandLine
  if (-not $cl -or $cl -like '*-GhLoginOnly*') { return '' }
  $m = [regex]::Match($cl, '(?i)(?:^|\s)-f(?:i(?:le?)?)?\s+(?:"([^"]+)"|(\S+))')
  if (-not $m.Success) {
    $m = [regex]::Match($cl, '(?i)(?:"([^"]*(?:install|autorun|deploy)\.ps1)"|''([^'']*(?:install|autorun|deploy)\.ps1)''|([^\s"'']*(?:install|autorun|deploy)\.ps1))(?=["''\s]|$)')
  }
  if (-not $m.Success) { return '' }
  $path = @(for ($g = 1; $g -lt $m.Groups.Count; $g++) { if ($m.Groups[$g].Success) { $m.Groups[$g].Value } })[0]
  $leaf = ''
  try { $leaf = [IO.Path]::GetFileName($path) } catch { return '' }
  $kind = if ($leaf -ieq 'install.ps1') { 'install' } elseif ($leaf -ieq 'autorun.ps1') { 'autorun' } elseif ($leaf -ieq 'deploy.ps1') { 'deploy' } else { '' }
  if (-not $kind -or -not [IO.Path]::IsPathRooted($path)) { return $kind }
  $text = $null
  try { $text = [IO.File]::ReadAllText($path) } catch { return $kind }
  if ($kind -eq 'deploy') {
    $repoMemory = $false
    try { $repoMemory = [IO.Directory]::Exists([IO.Path]::Combine([IO.Path]::GetDirectoryName($path), 'memory')) } catch { return $kind }
    if ($repoMemory -and $text.Contains($markDeploy)) { return $kind }
    return ''
  }
  if ($text.Contains($mark)) { return $kind }
  return ''
}

. "$PSScriptRoot/install/lib/file.ps1"
# 자동 실행 몸통과 설치 창은 오래된 코드일 수 있어 설치된 엔진 파일에서 함수 이름으로 읽는다.
# 이 함수들은 이 파일에 두고 조각으로 옮기지 않는다.

# `#이름 = 값` 꼴 지시를 읽는다 — 파일 · 이름을 받아 처음 맞는 줄의 값을 내고, 파일이나 줄이 없으면 `$null` 이다. 값(`이름=값`)과
#   달리 지시는 어디로 갈지를 든다 — 몸통은 주소를 모르고 파일이 든다. `-All` 이면 맞는 줄의 값을 차례대로 다 낸다(없으면 아무것도
#   안 낸다) — 한 줄이 한 항목인 지시(`#npm-global`)의 꼴이다.
function Read-Directive([string]$Path, [string]$Key, [switch]$All) {
  if (-not (Test-Path -LiteralPath $Path)) { if ($All) { return }; return $null }
  foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
    if ($line -match "^\s*#\s*$([regex]::Escape($Key))\s*=\s*(.+?)\s*$") { if (-not $All) { return $Matches[1] }; $Matches[1] }
  }
  if (-not $All) { return $null }
}
# 값 파일을 이름 → 값 표로 읽는다(없으면 빈 표) — `이름=값` 한 줄씩, `#` 로 시작하는 줄은 주석, 값에 따옴표를 안 씌운다
#   (secrets.env 와 같은 꼴).
# ⚠ **줄끝 CR 을 턴다**(`Trim`) — CRLF 로 받은 값 끝의 CR 이 그대로 심기면 아무 데서도 안 먹히는 키가 된다.
function Read-EnvFile([string]$Path) {
  $map = @{}
  if (-not (Test-Path -LiteralPath $Path)) { return $map }
  foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
    $t = $line.Trim()
    if (-not $t -or $t.StartsWith('#') -or ($t -notmatch '=')) { continue }
    $k = $t.Substring(0, $t.IndexOf('=')).Trim()
    $v = $t.Substring($t.IndexOf('=') + 1).Trim()
    if ($k) { $map[$k] = $v }
  }
  return $map
}

. "$PSScriptRoot/install/lib/ledger.ps1"

. "$PSScriptRoot/install/lib/environment.ps1"

. "$PSScriptRoot/install/lib/network.ps1"
# 자동 실행 몸통과 설치 창은 오래된 코드일 수 있어 설치된 엔진 파일에서 함수 이름으로 읽는다.
# 이 함수들은 이 파일에 두고 조각으로 옮기지 않는다.

# `호스트:포트` 에 TCP 로 물어 한도 안에 붙으면 참, 못 붙으면 거짓이다. 꼴이 `호스트:포트` 가 아니면 `$null` 이다 — 못 붙은 것과 못 묻는
#   것은 다른 명제라, 자리를 가르는 자(`Measure-Site`)가 뒤엣것을 「사외」로 읽지 않게 갈라 낸다. 호스트는 이름이나 IPv4 이고(ASCII
#   글자 · 숫자 · `.` · `-` · `_`) 포트는 1–65535 다. `-ShapeOnly` 는 망에 안 묻고 꼴만 잰다 — 꼴이 맞으면 참이다.
# 꼴의 진본은 이 함수 하나다 — 배포본을 뽑는 자(claude-config `scripts/build-dist.sh`)가 이 함수를 `-ShapeOnly` 로 떼어 불러 틀린
#   `#site-probe` 가 실려 나가지 않게 막는다. 자동 실행 몸통도 이름으로 떼어 쓰므로 다른 함수에 기대지 않는다.
# ⚠ **글자 묶음은 `[0-9]` · `[A-Za-z]` 로 쓰고 대소문자를 가려 맞춘다(`-cnotmatch`).** `\d` 는 전각 숫자(`８０`)도 물어 아래 `[int]` 가
#   잡히지 않는 오류로 몸통을 죽이고, 대소문자를 안 가리는 맞춤은 `[A-Za-z]` 에 켈빈 기호(U+212A) 같은 글자를 들인다.
# ⚠ **이름으로 안 가른다** — DNS 는 사외에서도 사내 호스트를 사내 IP 로 풀어 주고 포트만 안 열린다(결정 0026).
function Test-Reach([string]$HostPort, [int]$TimeoutMs = 3000, [switch]$ShapeOnly) {
  if ($HostPort -cnotmatch '^([A-Za-z0-9._-]+):([0-9]{1,5})$') { return $null }
  $h = $Matches[1]; $p = [int]$Matches[2]
  if ($p -lt 1 -or $p -gt 65535) { return $null }
  if ($ShapeOnly) { return $true }
  $c = New-Object Net.Sockets.TcpClient
  try {
    if ($c.ConnectAsync($h, $p).Wait($TimeoutMs)) { return $c.Connected }
    return $false
  } catch { return $false } finally { $c.Dispose() }
}
# 이 PC 의 자리 — 짐의 `#site-probe` 에 닿으면 `inside`, 안 닿으면 `outside` 다. 자리는 이 둘뿐이고 재는 자는 `Test-Reach` 하나다 —
#   몸통(「준비」의 「자리」 칸) · 설치 창(`-Describe` 의 `site|` 줄) · 자동 실행(엔진에서 이 함수를 떼어 쓴다)이 다 이 손을 지난다.
# 받는 것 — 프로브 값(`Read-Directive … 'site-probe'` 의 답 · 없으면 빈 값). 내는 것 — @{ Site = inside · outside · `$null`; Why = 못
#   정한 까닭 }. 프로브가 없거나 꼴이 틀리면 `Site` 가 `$null` 이다 — 부르는 쪽은 그것을 빨강으로 말하고 어느 갈래로도 안 간다. 안 재고
#   한 갈래를 고르면 같은 PC 가 회차마다 다른 자리로 돌아 키와 주소를 잃는다(PAISetup #46).
function Measure-Site([string]$Probe) {
  if (-not $Probe) { return @{ Site = $null; Why = '설치 패키지의 설정 파일(install.env)에 #site-probe 가 없음' } }
  $r = Test-Reach $Probe
  if ($null -eq $r) { return @{ Site = $null; Why = "설치 패키지 설정 파일의 #site-probe 가 호스트:포트 형식이 아님 ($Probe)" } }
  return @{ Site = $(if ($r) { 'inside' } else { 'outside' }); Why = $null }
}

. "$PSScriptRoot/install/lib/packages.ps1"

. "$PSScriptRoot/install/lib/unselected-skills.ps1"

. "$PSScriptRoot/install/lib/mail-tasks.ps1"

. "$PSScriptRoot/install/lib/tool-homes.ps1"

. "$PSScriptRoot/install/lib/claude.ps1"

. "$PSScriptRoot/install/lib/codex-hooks.ps1"

. "$PSScriptRoot/install/lib/browser-mcp.ps1"

. "$PSScriptRoot/install/lib/no-prompt.ps1"

. "$PSScriptRoot/install/lib/vscode-settings.ps1"

. "$PSScriptRoot/install/lib/local-proxy.ps1"

. "$PSScriptRoot/install/lib/gh.ps1"

. "$PSScriptRoot/install/lib/open-apps.ps1"

. "$PSScriptRoot/install/lib/capabilities.ps1"

. "$PSScriptRoot/install/lib/uninstall.ps1"

#endregion 라이브러리

# ── 앱 이름 — **진본은 값 파일의 `#app-name` 한 줄이다** ─────────────────────────
# 이름이 찍히는 자리(바로가기 이름 · 바로가기 설명 · 물음 상자 제목 · 설치 창의 제목)는 다 `$AppName` 에서 판다 — 자리마다 글자를
#   박으면 이름을 바꾸는 날 한 자리만 낡는다. 설치 창은 `-Describe` 의 `app-name|` 줄로 받으므로 그 갈래보다 앞에 선다.
#   여기 든 글자는 진본이 아니라 울타리다: 값 파일이 그 줄을 안 들면(이전 배포본 · 이 파일만 떼어 받은 사람) 바로가기가 `.lnk` 라는
#   이름 없는 아이콘으로 서고 상자 제목이 빈칸이 된다.
$AppNameDefault = 'PAI Setup Wizard'
$AppName = Read-Directive $DistEnvFile 'app-name'
if (-not $AppName) { $AppName = $AppNameDefault }
# 우리가 예전에 쓴 바로 가기 이름 — `.lnk` 는 파일 이름이 곧 표시 이름이라, 이름을 바꾸면 옛 것이 그대로 남아 같은 `Setup.exe` 를
#   가리키는 아이콘이 둘 선다. 마무리의 바로 가기 칸이 옛 이름을 걷고, 걷어내기가 지금 이름과 함께 걷는다.
# ⚠ **값 파일의 `#app-name` 을 바꾸는 판에 지금 이름을 이 목록에 더한다** — 지금 이름은 그 줄이 진본이고(`$AppName`), 옛 이름은
#   어느 원본에도 안 남는 이력이라 여기만 든다. 남이 만든 바로가기를 안 지우려고 아무 `.lnk` 가 아니라 목록으로 걷는다.
$OldLnkNames = @('Claude Code 설치')

# ── `-Describe` 갈래 — 고를 목록 · 저장소 자리 · 지난번에 고른 것 · 몸통만 아는 사실을 내주고 나간다 ──────────────────────
# 내는 줄 — `product|키|글자|기본값`(제품마다) · `product-here|키|no`(이 자리에서 안 내놓는 제품 · `Test-ProductHere`) · `config-repo-root|자리` · `record|이름|값`(기록에 든 것마다 · `Read-ChoiceRecord`) ·
#   `company-key|yes·no`(이 사용자가 풀 수 있는 회사 키 덩이가 있나 · 값은 안 낸다), 그 뒤에 몸통만 아는 사실(PAISetup #46):
#     · `app-name|이름` · `vcruntime-min|판` · `personal|도구|제품|글자`(`$PersonalTools` 마다) — 설치 창의 제목 · 「올리기」 칸 글자 ·
#       제작자 칸
#     · `site|inside·outside|프로브` 나 `site|error|까닭` — 이 PC 의 자리(`Measure-Site`). `error` 면 창은 설치를 안 받는다
#     · `vscode|required·optional` — 이 자리에서 VS Code 가 필수인가(`Test-VsCodeRequired`)
#     · `autorun|on·off` — 깃발 없는 판의 자동 실행(`Get-AutoRunDefault` · 그대로 둠은 작업이 있나로)
#     · `app|키|yes·outside·no` — 데스크탑 앱 행이 이 자리에서 깔리나 · 사외에서만 깔리나 · 안 깔리나(`Test-DesktopAppHere`)
#   종료 0. 여기까지는 선언과 함수 정의뿐이라 부수효과가 없다 — 빗장 앞이라 다른 설치가 돌아도 답한다.
#   이것들을 내주는 것은 화면이 몸통의 자리 · 규칙 · 기본값 · 기록 자리 · 기록 꼴을 제 글자로 다시 짓지 않게 하려는 것이다 — 다시
#   지으면 같은 PC 가 창 회차와 로그온 회차에서 다른 자리 · 다른 칸으로 돈다(`$configRepoRoot` · 「회차를 넘기는 기록의 자리」 곁말).
# 덩이는 「키와 값」과 같은 손(`Convert-CompanyKeyBlob`)으로 풀어 보고, 풀려 빈 키가 아닐 때만 `yes` 다 — 다른 사용자 · 다른 PC 의
#   덩이나 깨진 덩이에 `yes` 라 하면 창이 빈 키 칸을 받고 그 판은 「미입력」 빨강으로 끝난다. 푼 바이트는 바로 지운다. 못 푸는 덩이를
#   여기서 지우지 않는다 — 지우는 것은 그 덩이를 다시 쓸 수 있는 「키와 값」의 몫이다(`Read-CompanyKeyBlob`).
if ($Describe) {
  # 자리를 먼저 잰다 — 안 내놓는 제품은 줄을 빼지 않고 `product-here|키|no` 로 알린다(`Test-ProductHere`). 창은 칸을 그 자리에 둔 채
  #   잠근다 — 자리마다 칸이 생기고 사라지면 사내 · 사외를 오가는 사람에게 다른 창이 된다(claude-config 결정 0167).
  $descProbe = Read-Directive $DistEnvFile 'site-probe'
  $descSite  = Measure-Site $descProbe
  $Products | ForEach-Object {
    'product|{0}|{1}|{2}' -f $_.Key, $_.Label, $(if ($_.Default) { 'on' } else { 'off' })
    if (-not (Test-ProductHere $_ ($descSite.Site -eq 'outside'))) { 'product-here|{0}|no' -f $_.Key }
  }
  'config-repo-root|{0}' -f $configRepoRoot
  $described = Read-ChoiceRecord $ChoiceRecord $LegacyChoiceArgs $LegacyChoiceEnv $AutoRunOffRecord
  foreach ($k in @($described.Keys | Sort-Object)) { 'record|{0}|{1}' -f $k, $described[$k] }
  $keySaved = $false
  $keyPlain = $null
  try {
    if (Test-Path -LiteralPath $CompanyKeyBlob -PathType Leaf) {
      $keyPlain = Convert-CompanyKeyBlob ([IO.File]::ReadAllBytes($CompanyKeyBlob))
      $keySaved = [bool]($keyPlain -and $keyPlain.Length)
    }
  } catch { $keySaved = $false } finally { if ($keyPlain) { [Array]::Clear($keyPlain, 0, $keyPlain.Length) } }
  'company-key|{0}' -f $(if ($keySaved) { 'yes' } else { 'no' })
  'app-name|{0}' -f $AppName
  'vcruntime-min|{0}' -f $VcRuntimeMin
  $PersonalTools | ForEach-Object { 'personal|{0}|{1}|{2}' -f $_.Tool, $_.Product, $_.Label }
  if ($descSite.Site) { 'site|{0}|{1}' -f $descSite.Site, $descProbe } else { 'site|error|{0}' -f $descSite.Why }
  'vscode|{0}' -f $(if (Test-VsCodeRequired $descSite.Site) { 'required' } else { 'optional' })
  $descAuto = Get-AutoRunDefault (Read-Directive $DistEnvFile 'autorun')
  if ($null -eq $descAuto) { $descAuto = (Test-AutoRunTask $AutoRunTaskName) -or (Test-AutoRunTask $AutoRunNightTaskName) }
  'autorun|{0}' -f $(if ($descAuto) { 'on' } else { 'off' })
  $descApp = Read-DesktopAppSwitch (Read-Directive $DistEnvFile 'desktop-app')
  foreach ($da in $DesktopApps) {
    $here = if (Test-DesktopAppHere $da $descApp.When ($descSite.Site -eq 'outside')) { 'yes' }
            elseif (Test-DesktopAppHere $da $descApp.When $true) { 'outside' } else { 'no' }
    'app|{0}|{1}' -f $da.Key, $here
  }
  exit 0
}

# ── GitHub 로그인 창만 띄우는 자식 — 「프로그램」 걸음이 띄운다(`Start-GhLoginChild`) ───────────────────────
# 라이브러리를 다 읽은 뒤 · 빗장 **앞에서** 나간다. 빗장을 쥐면 저를 띄운 설치와 겹침으로 읽혀 물러나고, 아래 준비는 사람 환경을
#   만진다 — 이 자식이 할 일은 창 하나와 답 한 줄뿐이다(`Invoke-GhLoginChild`).
if ($GhLoginOnly) {
  Invoke-GhLoginChild $GhLoginOnly
  exit 0
}

# ── 표의 한 행만 까는 자식 — 「데스크탑 앱」 · 「CLI」 걸음이 띄운다(`Start-RowChild`) ───────────────────────
# 위 로그인 창 자식과 같은 자리에서 나간다 — 빗장을 쥐면 저를 띄운 설치와 겹침으로 읽혀 물러나고, 아래 준비는 사람 환경을 만진다.
#   준비가 가르는 값(winget 유무 · 올릴 것 목록 · 밤 회차)은 요청 파일이 부모의 것을 그대로 든다(`Invoke-RowChild`).
# ⚠ 던짐은 여기서 받아 까닭을 오류 흐름에 쓰고 1 로 나간다 — 아래 `trap` 은 스크립트 전체에 걸려 이 자리의 던짐도 받는데, 그 손이
#   부르는 `Stop-RunLog` 는 아직 안 선 자리라 까닭이 「Stop-RunLog 를 모른다」로 가려진다. 부모는 결과 파일이 없으면 그 글을 편다.
if ($RowOnly) {
  try { Invoke-RowChild $RowOnly }
  catch { [Console]::Error.WriteLine("행 자식이 결과를 쓰지 못함 — $(Say-Why $_)"); exit 1 }
  exit 0
}

# ── 걷어내기 미리 보기 — 아무것도 안 건드리고 걷어내기 표의 줄을 내주고 나간다(`-Only uninstall -Preview`) ──────────────
# 줄의 꼴은 걷어내기 표 머리말이 든다. 설치 창이 이 줄로 확인 창(항상 지우는 것 · 골라서 지우는 것 · 남기는 것)을 짓고 안내 글의
#   목록도 이 줄에서 지어진다 — 창이나 글이 목록을 따로 들면 걷는 것과 보여 준 것이 갈린다.
if ($Preview) {
  foreach ($a in $UninstallAlways) { 'remove|always|{0}|{1}|{2}' -f $a.Label, $a.What, ($a.Doc -join ';') }
  foreach ($q in $UninstallAsk) { 'remove|ask|{0}|{1}|{2} — {3}|{4}' -f $q.Key, $q.Label, (Get-UninstallAskWhat $q), $q.Why, ($q.Doc -join ';') }
  foreach ($k in $UninstallKeep) { 'remove|keep|{0}|{1}|{2}' -f $k.Label, $k.Why, ($k.Doc -join ';') }
  exit 0
}

# ══ 준비 ═══════════════════════════════════════════════════════════════════════════════════════
#   층 — 없음(걸음 앞)
#   하는 일 — 겹쳐 도는 것을 막는 빗장 · 고른 제품 · 묻고 잴 이름 표 · winget 되살리기 · 자리 재기 · 조건 값 ·
#     설정 저장소 주소 · 올릴 것 훑기
#   앞에서 받는 것 — 매개변수 · 값 파일 · 위의 표와 라이브러리
#   안 하는 것 — 고른 제품을 안 깔고, 사용자 환경과 홈을 안 만진다. winget 되살리기만 깔 도구 자체를 세운다

# ── 단일 실행 빗장 (Mutex) — **겹쳐 도는 것을 뿌리에서 막는다** ────────────────
# 부팅 자동화 · 로그온 자동 실행 · 사람의 실행이 겹치면 같은 환경변수와 설정 파일을 동시에 덮어써 반쪽 상태가 남는다(PAISetup #13).
# 막힌 쪽에는 쥔 쪽의 번호와 경과를 댄다 — 「진행 중」만으로는 정상 진행과 멎은 고아를 못 가른다. 사람이 있으면 끝내고 이어갈
#   길을 준다 — 고아는 기다려서 안 풀린다(PAISetup #17).
# 밤 자동 실행이 부른 설치인가(`$NightRun`) — 자동 실행 몸통이 이 프로세스에만 넘기는 환경변수로 안다. 값 파일의 줄로 안 넘긴다 —
#   그 파일은 자동 실행용 사본으로 얼려져 다음 로그온 회차까지 따라간다. 밤 회차는 어떤 창도 안 띄운다 — 겹침 물음(아래) · 로그인
#   브라우저 · 알림 창 · 「제공기능」이 이 값을 보고 건너뛰거나 물러난다(PAISetup #36).
$NightRun = ($env:PAISETUP_AUTORUN_NIGHT -eq '1')

$script:EngineMutex = $null
$script:HasEngineMutex = $false
try {
  $script:EngineMutex = New-Object System.Threading.Mutex($false, "Local\PAISetup-Engine-Lock")
  $script:HasEngineMutex = $script:EngineMutex.WaitOne(0, $false)
} catch {
  $script:HasEngineMutex = $true
}

$holders = @(Find-EngineHolders)
if (-not $script:HasEngineMutex -or $holders.Count -gt 0) {
  Write-Host ''
  Write-Host '  이미 다른 설치 또는 자동 실행이 진행 중입니다.' -ForegroundColor Yellow
  foreach ($h in $holders) { Write-Host ('  ' + (Format-EngineHolder $h)) }
  if (-not $holders) {
    Write-Host '    · 잠금을 가진 프로세스를 찾지 못함 — 방금 끝났거나 다른 사용자의 프로세스입니다'
  }

  # ⚠ **묻는 자리를 가르는 것은 `-Yes` 가 아니라 「누를 사람이 있나」다**(`Ask-Restart` 와 같은 자) — 화면 껍데기는 사람을 앞에
  #   두고도 몸통을 늘 `-Yes` 로 부르므로, `-Yes` 에 걸면 화면으로 깐 사람은 영영 안 물어본다. 누를 사람이 없는 것은 세션 0
  #   (서비스 · 「로그온하지 않아도 실행」 스케줄러 · CI)뿐이고 `UserInteractive` 가 그것을 가른다.
  if (-not [Environment]::UserInteractive) {
    Write-Host '  물어볼 수 없는 환경 (세션 0 · 서비스 · 스케줄러) — 겹치지 않도록 이번 실행을 중단합니다.' -ForegroundColor Yellow
    exit 1
  }
  if ($NightRun) {
    Write-Host '  야간 자동 실행이라 묻거나 기다리지 않고 중단합니다 — 다음 실행 때 이어서 진행합니다.' -ForegroundColor Yellow
    exit 1
  }

  Write-Host '  잠시 기다립니다 (최대 60초)...'
  # ⚠ **버려진 빗장은 잡힌 것이다.** 기다리는 동안 쥔 쪽이 죽으면 `WaitOne` 이 던지는데, 그때 소유권은 이쪽에 넘어와 있다 —
  #   삼키고 거짓으로 두면 방금 얻은 것을 못 쓴다. 세션이 다른 프로세스(S4U 등)는 Mutex 로 안 잡혀 `Find-EngineHolders` 도 함께 잰다.
  $swWait = [Diagnostics.Stopwatch]::StartNew()
  while ($swWait.Elapsed.TotalSeconds -lt 60) {
    Start-Sleep -Seconds 2
    try {
      if (-not $script:HasEngineMutex) {
        $script:HasEngineMutex = $script:EngineMutex.WaitOne(1000, $false)
      }
    } catch { $script:HasEngineMutex = $true }
    $holders = @(Find-EngineHolders)
    if ($holders.Count -eq 0 -and $script:HasEngineMutex) { break }
  }

  if (-not $script:HasEngineMutex -or $holders.Count -gt 0) {
    # 기본값은 「안 끝낸다」다 — 일하는 중인 것을 끝내면 빗장이 막으려던 반쪽 상태를 우리가 만든다. 무엇을 끝내는지 대고
    #   사람이 예라고 할 때만 끝낸다. 쥔 쪽을 못 찾았으면 끝낼 것을 못 대므로 묻지 않는다.
    $holders = @(Find-EngineHolders)
    if ($holders) {
      $msg = "이미 돌고 있는 설치가 있습니다.`n`n" +
             (($holders | ForEach-Object { Format-EngineHolder $_ }) -join "`n") + "`n`n" +
             "그것을 끝내고 새로 시작할까요?`n`n" +
             "아직 일하는 중이면 반쯤 깔린 상태가 남을 수 있습니다."
      if (Show-AskDialog '설치가 겹쳤습니다' $msg) {
        # 나무째 끄고 **다시 재어** 말한다(`Stop-HolderTree`) — 뿌리만 끄면 손자 배포가 살아 파일을 쥔 채 이 판을 깬다(claude-config #198).
        #   다 끝났으면 그 나무가 쥐던 잠금이 풀렸나를 홈 씨앗(`~/.claude/seeds` — 배포가 쓰다 멈춘 자리)의 파일마다 재고, 다른 자리의
        #   잠금은 그 프로세스들이 다 사라진 것으로 갈음한다. 남은 것이 하나라도 있으면 이름을 대고 들어가지 않는다.
        $treeLeft = @()
        foreach ($h in $holders) {
          $tr = Stop-HolderTree $h
          foreach ($x in $tr.Ended) { Write-Host "  $x — 종료함 (다시 확인하니 없음)" }
          foreach ($x in $tr.Left)  { Write-Host "  ! $x — 종료하지 못함 (다시 확인해도 있음)" -ForegroundColor Red }
          $treeLeft += $tr.Left
        }
        $seedLocks = @()
        if (-not $treeLeft) {
          $seedRoot = Join-Path $homeDir 'seeds'
          $seedLocks = @(Find-LockedFiles $seedRoot)
          if ($seedLocks) { foreach ($x in $seedLocks) { Write-Host "  ! 아직 다른 프로세스가 사용 중인 파일 — $x" -ForegroundColor Red } }
          else { Write-Host "  잠금 — 홈 씨앗($seedRoot)의 파일 잠금이 모두 풀림" }
        }
        if ($treeLeft -or $seedLocks) {
          Write-Host '  ! 종료하지 못한 프로세스가 있어 설치를 시작하지 않습니다 — 작업 관리자에서 위 프로세스를 끝낸 뒤 다시 실행하세요.' -ForegroundColor Red
          exit 1
        }
        # 주인이 죽으면 윈도우가 빗장을 놓는다 — 그 버려진 빗장을 여기서 받는다(위 「버려진 빗장」과 같다).
        try { $script:HasEngineMutex = $script:EngineMutex.WaitOne(10000, $false) }
        catch { $script:HasEngineMutex = $true }
      }
    }
  }

  $holders = @(Find-EngineHolders)
  if (-not $script:HasEngineMutex -or $holders.Count -gt 0) {
    Write-Host '  ! 다른 설치 프로세스가 끝나지 않아 이번 실행을 중단합니다.' -ForegroundColor Red
    exit 1
  }
}

# ── 남은 임시 값 파일을 치운다 — 빗장을 쥔 첫 자리 (PAISetup #49 ⑩) ─────────────────────────────
# 설치 창이 몸통에 값을 건네는 `%TEMP%\claude-setup-<창 PID>.env` 에는 평문 키가 든다. 창과 몸통(「마무리」)이 다 지우지만 둘 다 멎은
#   판(전원 · 강제 종료)에는 남고, 다음 창은 PID 가 달라 그 이름을 다시 안 써 아무도 안 지운다. 여기서 이름의 PID 가 살아 있지 않은
#   것을 지운다 — 산 창의 파일은 그 창이 아직 쓰는 중이다(이 회차가 받은 파일도 그렇고, 「마무리」가 지운다). PID 를 남이 물려받았으면
#   한 회차 더 남을 뿐이다. 못 훑으면 조용히 넘긴다 — 설치를 막을 일이 아니다.
# ⚠ **이 회차가 받은 값 파일(`-EnvFile`)은 안 지운다** — 그 창이 이미 죽었어도(PID 가 안 산다) 몸통은 이 뒤 걸음에서 그 파일을 읽는다.
try {
  $liveIds = @{}
  foreach ($lp in @(Get-Process -ErrorAction SilentlyContinue)) { $liveIds["$($lp.Id)"] = $true }
  $ownEnv = ''
  try { if ($EnvFile) { $ownEnv = [IO.Path]::GetFullPath($EnvFile) } } catch { $ownEnv = '' }
  Get-ChildItem -LiteralPath ([IO.Path]::GetTempPath()) -Filter 'claude-setup-*.env' -File -ErrorAction Stop |
    Where-Object { $_.Name -match '^claude-setup-(\d+)\.env$' -and -not $liveIds.ContainsKey($Matches[1]) -and
                   -not [string]::Equals($_.FullName, $ownEnv, [StringComparison]::OrdinalIgnoreCase) } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue }
} catch { }

# ── 지난번에 고른 것 — 이번 회차의 사람 값을 정한다 (PAISetup #45) ──────────────────────────────
# 준 깃발과 넘겨받은 값 파일의 줄이 먼저고, 안 준 것은 기록(`Read-ChoiceRecord`)이 채운다 — `-Pick` 을 준 판도 그렇다. 콘솔에서
#   `-Pick claude` 만 친 사람이 껐던 VS Code · 개발 도구 · 제작자 칸 · 저장소를 잃지 않는다. 기록에도 없으면 기본값이다.
# 고른 것을 다 넘긴 판은 `-ChoicesFull` 로 그렇다고 말한다(설치 창) — 준 그대로가 이번 선택이다: 안 준 스위치는 켬 · 안 준
#   `-PersonalFor` 는 없음 · 넘겨받은 값 파일에 `#config-repo` 줄이나 주소 줄이 없으면 없음. 창에서 켠 VS Code · 끈 제작자 칸 · 비운
#   저장소가 기록으로 되살아나지 않게 하는 길은 이것뿐이다 — 스위치는 「켬」을 글로 못 넘긴다.
# 옛 자동 실행(옛 선택 파일의 줄을 인자로 넘긴다)은 이 깃발을 모르지만, 그 판이 채우러 읽는 기록이 같은 옛 선택 파일 · 얼린 사본이라
#   결과가 다 넘긴 판과 같다(`Read-ChoiceRecord` 의 옛 꼴).
# `-DevTools` 는 기록의 개발 도구 끔을 되돌린다 — 설치 창에는 그 칸이 없어 한 번 끈 PC 가 다시 켤 길이 이것이다.
# 사람이 친 게이트웨이 주소는 짐이 주소를 안 들 때만 사람의 값이다 — 짐이 주소를 들면 창은 칸을 안 열고, 그 주소는 짐의 사실이다.
# 기록은 다 넘긴 판에서도 읽어 둔다 — 「회차를 넘기는 기록」 칸이 이번 회차가 못 정한 제품(오타뿐인 `-Pick`)을 그 값으로 잇는다.
$ChoicesGiven = [bool]$ChoicesFull
$Recorded     = Read-ChoiceRecord $ChoiceRecord $LegacyChoiceArgs $LegacyChoiceEnv
# 「바꾸기」는 지난번 기록 위에서만 돈다 — 기록이 없는 PC 는 설치 전체가 선 적이 없어, 묶음이 기댈 프로그램 · 홈 씨앗이 없고 고른
#   것도 기본값으로 서서 사람의 선택과 어긋난다.
if ($Only -and $OnlyBundles[$Only].Record -and -not $Recorded.Count) {
  Write-Host '! 이 PC 에 지난 설치 기록이 없어 바꾸기를 하지 않음 — 설치 전체를 먼저 한 번 실행하세요' -ForegroundColor Red
  exit 2
}
$PickSet      = $PSBoundParameters.ContainsKey('Pick')
# 걷어내기는 고른 것을 다 끈 판이다 — 칸을 끈 도구 · 뺀 제품의 것을 걷는 손들이 그 판에서 우리 것을 다 걷는다. 기록으로 안 채운다.
if ($Uninstalling) {
  $ChoicesGiven = $true; $Pick = $ChoiceNone; $PickSet = $true; $PersonalFor = ''; $WithPersonalConfig = $false
  $NoVsCode = $true; $AutoRun = $false; $NoAutoRun = $true; $NoUpgrade = $true
}
if (-not $ChoicesGiven) {
  if (-not $PickSet -and $Recorded['pick']) { $Pick = $Recorded['pick']; $PickSet = $true }
  if ($Recorded['vscode'] -eq 'no')   { $NoVsCode = $true }
  if ($Recorded['devtools'] -eq 'no') { $NoDevTools = $true }
  if (-not $PersonalFor -and -not $WithPersonalConfig -and $Recorded['personal']) { $PersonalFor = $Recorded['personal'] }
}
if ($DevTools) { $NoDevTools = $false }
# 사람이 고른 VS Code 끔 — 「회차를 넘기는 기록」 칸이 이 값을 적는다. 깔 때의 `$NoVsCode` 는 「자리」 칸이 사내에서 내린다(사내는 필수).
$NoVsCodeChosen = [bool]$NoVsCode
$repoChoice = Read-Directive $EnvFile 'config-repo'
if ($null -eq $repoChoice -and -not $ChoicesGiven) { $repoChoice = $Recorded['config-repo'] }
$TypedGatewayUrl = ''
if (-not (Read-EnvFile $DistEnvFile)['ANTHROPIC_BASE_URL']) {
  $TypedGatewayUrl = [string](Read-EnvFile $EnvFile)['ANTHROPIC_BASE_URL']
  if (-not $TypedGatewayUrl -and -not $ChoicesGiven -and $Recorded['gateway-url'] -ne $ChoiceNone) {
    $TypedGatewayUrl = [string]$Recorded['gateway-url']
  }
}

# 고른 제품. **안 주면 지난번 기록, 그것도 없으면 표의 기본값** — 화면 갈래와 콘솔 갈래가 같은 자를 쓴다. `$ChoiceNone` 은
#   「하나도 안 고름」이다.
# 모르는 이름은 삼키지 않고 경고한다 — 오타 하나로 제품이 조용히 안 깔리면 초록으로 끝나 값을 준 사람이 제일 늦게 안다.
$PickUnreadable = $false
if ($PickSet) {
  # ⚠ **쉼표만 구분자로 두지 않는다 — 공백도 받는다.** 파워셸에서 `-Pick a,b,c` 를 따옴표 없이 넘기면 껍데기가 배열로 읽고
  #   `[string]` 이 공백으로 이어 붙여, 몸통에는 `a b c` 한 덩이가 온다. 제품 이름에는 공백이 없어 넓혀도 잃는 것이 없다.
  $PickKeys = @($Pick -split '[,\s]+' | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
  # ⚠ **이름을 `$known` 으로 두지 않는다 — 아래 「값 파일이 든 나머지 이름」 칸이 그 이름을 `$Vars` 뜻으로 쓴다.** 지금은 그쪽이
  #   먼저 덮어써서 맞게 돌지만, 그 대입 앞에 `$known` 을 읽는 줄이 붙으면 조용히 뜻이 바뀐다 — 파워셸은 대소문자도 스코프도
  #   안 가려 준다.
  $ProductKeys = @($Products | ForEach-Object { $_.Key })
  # 걷은 제품 이름(`$RetiredProducts`)은 오타가 아니라 이전 배포본이 고른 값이라 말없이 빠진다 — 그 이름만 든 값은 빈 값과 같다.
  $unknown     = @($PickKeys | Where-Object { $ProductKeys -notcontains $_ -and $RetiredProducts -notcontains $_ -and $_ -ne $ChoiceNone })
  foreach ($k in $unknown) {
    Write-Host ('  ! 알 수 없는 제품 이름 — {0} (사용 가능: {1})' -f $k, ($ProductKeys -join ', ')) -ForegroundColor Yellow
  }
  # 모르는 이름은 들고 가지 않는다 — 아래 걸음마다 아무것도 안 맞는 열쇠가 섞여 다닐 까닭이 없다.
  $PickKeys = @($PickKeys | Where-Object { $ProductKeys -contains $_ })
  # 아는 이름이 하나도 안 남으면 그것은 오타지 「아무것도 안 깔겠다」가 아니다 — 위 경고 줄은 걸음 로그에 묻혀, 제품을 하나도
  #   안 깐 채 초록으로 끝난다. 막지는 않고(프로그램 · 키 · 씨앗은 설 자리가 있다) `$Fails` 에 적어 맨 끝 검증을 빨갛게 한다.
  if ($unknown -and -not $PickKeys) {
    Write-Host ('  ! 선택한 제품을 하나도 알아보지 못함 — 쉼표로 구분해 지정하세요: -Pick "{0}" (아무것도 설치하지 않으려면 -Pick {1})' -f
                ($ProductKeys -join ','), $ChoiceNone) -ForegroundColor Red
    $Fails.Add(('-Pick 에 알 수 있는 제품 이름이 없음 (지정한 값: {0})' -f $Pick))
    $PickUnreadable = $true
  }
} else {
  $PickKeys = @($Products | Where-Object { $_.Default } | ForEach-Object { $_.Key })
}
# 제품을 하나도 안 고른 판에도 `$PickKeys` 는 빈 배열로 선다 — 아래 걸음들은 `$null` 이 아닌 빈 목록을 돈다.
if (-not $PickKeys) { $PickKeys = @() }

$Vars = @(
  @{ Name='ANTHROPIC_BASE_URL';   Desc='게이트웨이 주소 — 사내는 로컬 프록시 루프백 · 끝에 /v1 을 붙이지 마세요 (CLI 가 붙임)'; Gateway=$true }
  @{ Name='ANTHROPIC_AUTH_TOKEN'; Desc='게이트웨이 API 키';                                          Gateway=$true; Secret=$true }
  @{ Name='ANTHROPIC_MODEL';      Desc='기본 모델 이름 (비우면 CLI 기본값 사용)';                Gateway=$false }
)

# ── 클라이언트 기능 스위치 — **씨앗이 아니라 늘 맞춘다 · 진본은 홈 설정 씨앗의 `env` 다** (PAISetup #47 ⑦) ────────────────────────
# 씨앗은 settings.json 이 없을 때만 깔려, 한 번 돌린 기계는 그 뒤에 늘어난 스위치를 씨앗으로는 못 받는다 — 그래서 「Claude 홈 설정」이
#   판마다 맞추고, 씨앗에서 뺀 스위치는 장부로 걷는다. 게이트웨이 값(`#settings-env` 가 묻는다)과 달리 켜거나 안 켜거나뿐이라 늘 맞춰도
#   사람에게서 뺏는 것이 없다.
# 진본은 짐에 실린 홈 설정 씨앗(`$HomeSeed` — claude-config 의 `vdi-home-settings.json` 을 뽑은 것)이다. 사외 VDI 의 세션 훅이 홈을 덮는
#   바탕도 그 씨앗이라, 여기 또 적으면 두 저장소가 같은 사실을 따로 들어 한쪽만 는다. 스위치가 늘면 그 씨앗의 `env` 에 한 줄을 더한다.
#   「Claude 홈 설정」이 settings.json 이 없을 때 짓는 바탕도 이 씨앗이다(그 걸음 머리).
# 씨앗을 못 읽으면 `$Features` 는 `$null` 이다 — 그 판은 스위치를 안 건드리고 노란 줄을 낸다(빈 표로 읽으면 장부가 우리 스위치를 다 걷는다).
$HomeSeed = Read-HomeSeed (Join-Path $Here 'seeds\config-repo\vdi-home-settings.json')
$Features = Get-SeedSwitches $HomeSeed

# ── 고를 모델 목록 — **자리를 탄다. 게이트웨이에 닿는 자리에만 선다** (결정 0047 · 0048) ────
# `/model` 목록에 설 줄을 우리가 선언한다. 접미사 `[1m]` 은 안 붙인다 — 지금 Claude Code 는 게이트웨이 모델을 접미사 없이도
#   1M 창으로 연다(claude-config 결정 0207).
# ⚠ **씨앗(`vdi-home-settings.json`)에 두지 않는다.** 이 이름들은 게이트웨이가 등록한 것이라 자리를 타는데 씨앗은 익명 층이고
#   포크를 따라간다. 사외는 구독으로 돌아 이 이름이 없어서, 씨앗에 두면 사외 VDI 목록에 못 부르는 줄이 서고 고르면 깨진다 —
#   그 자리는 씨앗 덮기가 이 설치보다 나중이라(위 「클라이언트 기능 스위치」) 여기서 안 쓴 것도 씨앗이 되살린다.
# 목록의 진본은 게이트웨이의 `GET /v1/models` 다 — 거기 없는 Sonnet 5 · Haiku 는 내장 줄로 보여도 고르면 400 이라
#   `$ModelPickerOnly` 로 내장 줄을 숨긴다. 줄이 늘면 여기 한 줄을 더하되, 게이트웨이가 그 이름을 내는지 먼저 묻는다.
# ⚠ **이름은 하이픈으로 적는다.** 하이픈이 CLI 카탈로그가 아는 이름이라 표시명과 모델 기능(자동 모드 · 노력 수준)이 걸리고, 점
#   표기는 「모르는 모델」로 떨어진다. 게이트웨이의 철자는 모델마다 달라(`claude-opus-5.5` 는 점 · `claude-fable-5-1` 은 하이픈)
#   하이픈을 직결로 보내면 400 인 이름도 있지만, 사내 Claude Code 는 로컬 프록시를 지나고 프록시가 나가는 철자와 돌아오는
#   응답 이름을 맞춘다.
$ModelPicker = @(
  @{ model = 'claude-opus-5-5';   description = 'Opus 5.5 · 게이트웨이' }
  @{ model = 'claude-sonnet-5-5'; description = 'Sonnet 5.5 · 게이트웨이' }
  @{ model = 'claude-haiku-5-5';  description = 'Haiku 5.5 · 게이트웨이' }
  @{ model = 'claude-fable-5-1';  description = 'Fable 5.1 · 게이트웨이' }
  @{ model = 'claude-opus-5';     description = 'Opus 5 · 게이트웨이' }
)
# 내장 줄(Sonnet 5 · Haiku · Custom 칸)을 숨긴다 — 이 게이트웨이가 안 내는 것들이다.
# `Default` 행은 이 값과 무관하게 남는다.
$ModelPickerOnly = $true

# 사내에서만 뜻이 있는 이름 — **값이 주소가 아니라 프록시 걷기(`Test-OurProxyEntry`)가 못 가른다.** 저쪽은 「값이 죽은 포트를
#   가리키나」를, 이쪽은 「이 이름이 사외에서 뜻이 있나」를 묻는다 — 값으로만 재면 `ATELIER_SITES=posco` 같은 사내 전용 값이 사외로
#   새어 아뜰리에의 갈래가 다 막힌다. 값은 안 보고, 이름 울타리(`Test-OurInsideOnlyEntry` · 값 파일이 그 이름을 드는가)로 우리가
#   실어 보낸 이름만 건드린다. 이름이 늘면 여기 한 줄.
# 끄기 셋도 사내 전용이다 — 회사망이 막는 곳으로 안 가려고 끄는 것이라 사외에서는 끌 까닭이 없고, 끄면 잃는다:
#   `DISABLE_TELEMETRY` 는 원격 제어가 기대는 기능 플래그 평가까지 꺼 켤 때마다 「Remote Control initialization failed」로 진다
#   (공식 문서 remote-control 요구 조건). 값 파일이 늘 이 이름을 들어 울타리를 넘으므로, 사용자가 손수 넣은 값도 사외에서는 걷힌다.
# 모델 고정 둘도 사내 전용이다 — 게이트웨이 이름(`claude-opus-5-5`)이라 구독 로그인으로 서는 사외에서는 뜻이 없다. 남으면
#   시작 모델이 그 값에 묶여 `/model` 로 고른 것이 새 창마다 밀린다.
#   `ANTHROPIC_MODEL` 은 위 `$Vars` 표에도 있어 표 루프도 이 목록을 묻는다.
# 안티그래비티의 주소도 사내 전용이다 — 루프백이 아니라 게이트웨이를 바로 가리켜(claude-config 결정 0203) 프록시 걷기가 못 가르고,
#   사외에서는 닿지 않는 회사 주소라 남으면 그 사람의 키로 도는 agy 가 죽은 곳으로 나간다.
# 자동 모드 서버 검토 끔도 사내 전용이다 — 게이트웨이가 그 부탁을 떨궈 자동 모드가 도구를 다 거절하는 것을 막는 손잡이라,
#   Anthropic 에 바로 붙는 사외에서는 멀쩡히 도는 서버 검토를 끄는 값이 된다.
$InsideOnly = @('ATELIER_SITES', 'DISABLE_TELEMETRY', 'DISABLE_ERROR_REPORTING', 'CLAUDE_CODE_DISABLE_FAST_MODE',
                'ANTHROPIC_MODEL', 'ANTHROPIC_DEFAULT_OPUS_MODEL', 'GOOGLE_GEMINI_BASE_URL', 'CLAUDE_CODE_AUTO_MODE_SERVER')

# ── 설치 기록 — 화면은 지금 읽을 것만, 기록은 그보다 많이 ─────────────────────────────────────────
# 화면은 사람이 지금 읽을 것을 든다 — 자식 줄은 `Show-ChildLine` 이 경보 줄만 올린다. 기록은 거른 것까지 든다 — 하는 부름마다 명령 ·
#   원문 · 종료 값 · 걸린 초를 세부 기록(`$script:DetailLog`)에 덧붙인다(`Add-RunDetail`).
# 화면 기록은 출력을 받는 쪽이 남긴다 — 설치 창(`install.ui.ps1` 의 `Save-RunLog`) · 로그온 자동 실행(`autorun-*.log`). 출력이 콘솔인
#   판(사람이 `install.ps1` 을 직접 돌린 판)은 받는 쪽이 없어 여기서 화면을 옮겨 적는다(`Start-Transcript`).
# 자리는 그 둘과 같은 폴더다. 못 지으면 기록 없이 간다 — 기록은 설치를 안 막는다.
# ⚠ **세부 기록은 `install-` 로 시작하지 않는다** — 설치 창의 「설치기록」이 `install-*.log` 가운데 가장 새 것을 화면 기록으로 집는다.
#   콘솔 판의 화면 기록은 그 무늬에 들어 그 단추가 그대로 집는다.
# ⚠ **옮겨 적기는 몸통이 나가는 자리마다 끈다(`Stop-RunLog`)** — `exit` 는 스크립트만 끝내고 사람이 연 창은 남아, 안 끄면 그 창에서
#   뒤에 치는 명령과 그 출력(붙여 넣은 토큰까지)이 이 기록에 계속 붙는다. 잡히지 않은 던짐도 아래 `trap` 이 끄고 그대로 끝낸다.
$RunLogDir  = Join-Path $RecordRoot 'logs'
$RunLogKeep = 15   # 세부 기록을 몇 판까지 두나 — 자동 실행 기록(`autorun-*.log`)과 같은 수. 화면 기록은 설치 창 기록처럼 안 걷는다
$runStamp = "$(Get-Date -Format 'yyyyMMdd-HHmmss')-$PID"
$script:DetailLog = ''
$script:RunTranscript = $false
# 끄기 앞에서 안 거둔 백그라운드 부름을 거둔다(`Stop-BackRuns`) — 그 끝 줄이 화면 기록에 남아야 한다.
function Stop-RunLog {
  Stop-BackRuns
  if (-not $script:RunTranscript) { return }
  $script:RunTranscript = $false
  try { Stop-Transcript | Out-Null } catch { }
}
trap { Stop-RunLog; break }
try {
  New-Item -ItemType Directory -Path $RunLogDir -Force -ErrorAction Stop | Out-Null
  Get-ChildItem -LiteralPath $RunLogDir -Filter 'detail-*.log' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending |
    Select-Object -Skip ($RunLogKeep - 1) | ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue }
  $detailAt = Join-Path $RunLogDir "detail-$runStamp.log"
  [IO.File]::WriteAllText($detailAt, "PAISetup $DistVersion 설치 세부 기록 — $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') · 하는 부름마다 명령 · 원문 · 종료 값 · 걸린 초`r`n",
                          (New-Object Text.UTF8Encoding($false)))
  $script:DetailLog = $detailAt
} catch { $script:DetailLog = '' }
# 옮겨 적기는 세부 기록과 따로 둔다 — 옮겨 적기를 못 하는 창에서도 세부 기록은 선다
if ($script:DetailLog -and -not [Console]::IsOutputRedirected) {
  try { Start-Transcript -LiteralPath (Join-Path $RunLogDir "install-$runStamp.log") | Out-Null; $script:RunTranscript = $true } catch { }
}

Write-Host ''
Write-Host '=== Claude Code 환경 설치 ===' -ForegroundColor Cyan
Write-Host ''
if ($script:DetailLog) { Write-Host "  세부 기록 — $script:DetailLog"; Write-Host '' }

# ── 자리 — **무엇이든 깔기 전이다** — 무엇을 깔지가 자리에 달렸고(데스크탑 앱), 못 정한 판은 아무것도 안 깔아야 한다 ──
#    아래 걸음들의 갈래가 다 이 한 값에서 난다 — 게이트웨이를 쓰나(`$useGateway`) · 주소 심기 · 프록시와 감시 작업 · Codex · agy 회사
#    설정 · 구독 로그인 · WebFetch · 모델 목록 · 사외 잔재 걷기 · 「사내는 VS Code 필수」. 한 번 재고 다 나눠 쓴다. winget 되살리기보다
#    앞에 서는 까닭은 못 정한 판이 그것도 안 깔게 하려는 것이다.
# ⚠ **자리는 둘이다 — 사내 · 사외.** 재는 자는 `Measure-Site`(짐의 `#site-probe` 에 닿나) 하나고, 프로브가 없거나 꼴이 틀리면 어느
#   갈래로도 안 가고 빨강으로 멈춘다 — 안 재고 한 갈래를 고르면 같은 PC 가 회차마다 다른 자리로 돌아, 사내 PC 의 회사 연결을 걷거나
#   사외 PC 에 닿지 않는 주소를 심은 채 초록으로 끝난다(PAISetup #46).
# ⚠ **넘겨받은 자리(`#site`)가 있어도 회차마다 다시 잰다 — 다르면 아무것도 안 심고 멈춘다.** 넘기는 자는 설치 창(`-Describe` 로 연
#   때 잰 자리)과 밤 자동 실행(잰 자리를 박는다)이다. 창을 연 뒤 망이 바뀌면(무선 전환 · 회사망 재인증 · 집에 가져간 노트북) 창이
#   보여 준 칸과 지금 자리가 갈려, 그대로 가면 창이 받은 키를 버리거나(사내→사외) 사외 칸이 안 받은 주소 없이 게이트웨이를 쓴다
#   (사외→사내). 밤 회차는 자리를 안 바꾸므로 그 회차도 멈춘다. 프로브의 있음 · 꼴도 넘겨받은 판에서 같이 잰다(`Measure-Site`).
# 프로브는 짐의 사실이라 짐에서, `#site` 는 이 회차가 받은 것이라 넘겨받은 값 파일에서 읽는다.
$probe      = Read-Directive $DistEnvFile 'site-probe'
$sitePassed = Read-Directive $EnvFile 'site'
# 걷어내기는 재지 않고 사외로 본다 — 사외 판의 「사내 잔재」 칸이 회사 연결 값(주소 · 키 · 프록시 · 감시 작업)을 우리 것만 가려 걷고,
#   사내 전용 이름도 안 심는다. 망이 안 닿아 자리를 못 재는 PC 도 걷어낼 수 있어야 한다.
if ($Uninstalling) { $sitePassed = ''; $siteFact = @{ Site = 'outside' } } else { $siteFact = Measure-Site $probe }
if (-not $siteFact.Site) {
  Write-Host "  ! 네트워크 환경을 판단하지 못함 — $($siteFact.Why)" -ForegroundColor Red
  Write-Host '    아무것도 설치하지 않고 중단합니다 — 사내인지 사외인지 모른 채 설치하면 회사 연결을 지우거나 연결할 수 없는 주소를 설정하게 됩니다'
  Write-Host '    설치 파일(Setup.exe)을 새로 받아 다시 실행하세요 · 설정 파일을 직접 만들었다면 #site-probe = 호스트:포트 줄을 넣으세요'
  Stop-RunLog
  exit 1
}
$site    = $siteFact.Site
$offsite = ($site -eq 'outside')
$siteSaid = @{ inside = '사내'; outside = '사외' }
if ($sitePassed -and $sitePassed -cne $site) {
  $passedSaid = if ($siteSaid.ContainsKey($sitePassed)) { $siteSaid[$sitePassed] } else { $sitePassed }
  if ($NightRun) {
    Write-Host "  ! 야간 실행이 확인한 뒤 네트워크 환경이 바뀜 — 야간 실행 확인 당시 $passedSaid · 현재 $($siteSaid[$site]) ($probe)" -ForegroundColor Red
    Write-Host '    야간 실행은 네트워크 환경을 바꾸지 않습니다 — 아무것도 설치하지 않고 중단합니다 (다음 로그온 실행이나 설치 창에서 이어서 진행)'
  } else {
    Write-Host "  ! 창을 연 뒤 네트워크 환경이 바뀜 — 설치 창을 다시 여세요 (창을 열 때 $passedSaid · 현재 $($siteSaid[$site]) · $probe)" -ForegroundColor Red
    Write-Host '    아무것도 설치하지 않고 중단합니다 — 창에 표시된 항목(주소 · 키)과 현재 네트워크 환경이 다르면 입력한 키를 잃거나 연결할 수 없는 주소를 설정하게 됩니다'
  }
  Stop-RunLog
  exit 1
}
$siteBy = if ($offsite) { '연결 안 됨' } else { '연결됨' }
if ($sitePassed) { $siteBy += ' · 설치 창 판정과 같음' }
Write-Host ("  네트워크 환경 = {0}  ({1} {2})" -f $siteSaid[$site], $probe, $siteBy)
# 사내는 VS Code 가 필수다(`Test-VsCodeRequired`) — 칸을 꺼도 깐다. 기록은 사람이 고른 값(`$NoVsCodeChosen`) 그대로 둔다 — 사외로
#   나가면 그 값이 다시 선다.
if ($NoVsCode -and (Test-VsCodeRequired $site)) {
  $NoVsCode = $false
  Write-Host '  VS Code — 사내에서는 필수라 선택을 해제했어도 설치 (선택 해제 기록은 그대로 유지)'
}
# 이 자리에서 안 내놓는 제품(`$Products` 의 `When` · `Test-ProductHere`) — 이번에 고른 것과 지난 기록에서 그 이름을 모아 이 판의 걸음에서만
#   뺀다. 깔린 것은 안 걷고, 기록에는 「회차를 넘기는 기록」 칸이 다시 적는다 — 이 자리의 창에는 그 칸이 없어 사람이 끌 길이 없었고, 사외로
#   나가면 지난번 그대로 선다. 아래 걸음은 다 `$PickKeys` 를 읽으므로 CLI · 데스크탑 앱 · 올리기 · 폴더 신뢰(`PAISETUP_PICK`) · 끝 검증이
#   한꺼번에 따르고, 안 고르면 걷는 칸(묻지 않고 돌기)은 이 이름으로 심지도 걷지도 않는다.
$recPickKeys = @([string]$Recorded['pick'] -split '[,\s]+' | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
$PickHeld = @($Products | Where-Object { -not (Test-ProductHere $_ $offsite) -and (($PickKeys -contains $_.Key) -or ($recPickKeys -contains $_.Key)) } |
              ForEach-Object { $_.Key })
foreach ($heldRow in @($Products | Where-Object { $PickHeld -contains $_.Key })) { Write-Host "  $($heldRow.Label) — 사내에서는 설치하지 않음 (사내 지원 전) · 선택 기록은 유지" }
$PickKeys = @($PickKeys | Where-Object { $PickHeld -notcontains $_ })
Write-Host ''

# ── 판 줄 — **행이 판을 박지 않고 값 파일의 지시 한 줄(`LineFrom`)을 따른다** ──
# 그 값(부판까지 · `3.14`)으로 행의 글자 칸을 채운다(`Set-RowLine`) — Id · 서는 폴더 · 벤더 길의 판 줄. 지시의 진본은 설정 저장소의 전역
#   도구 선언이고 뽑는 자가 값 파일에 싣는다(파이썬은 `#python-version`).
# ⚠ **못 정하면 그 줄을 빼고 실패로 적는다** — 판을 박은 기본값을 두면 그것이 선언의 손사본이라 판을 올리는 날 조용히 갈린다.
foreach ($lineRow in @($Apps | Where-Object { $_.LineFrom })) {
  $lineVal = Read-Directive $DistEnvFile $lineRow.LineFrom
  if ($lineVal -match '^\d+\.\d+$') { $null = Set-RowLine $lineRow $lineVal; continue }
  $Apps = @($Apps | Where-Object { $_ -ne $lineRow })
  Write-Host "  ! $($lineRow.Name) — 설정 파일의 #$($lineRow.LineFrom) 이 없거나 형식(예: 3.14)이 맞지 않아 버전을 정하지 못함 — 설치도 업데이트도 하지 않음" -ForegroundColor Yellow
  $Fails.Add("$($lineRow.Name) (설정 파일에 #$($lineRow.LineFrom) 이 없어 버전을 정하지 못함)")
}

# ── 선언의 npm 도구 — **목록은 설정 저장소의 전역 도구 선언이 든다** (PAISetup #57 ⑨) ──
# 뽑는 자가 그 선언의 `npm-global` 절 가운데 `dist` 를 단 것을 값 파일의 `#npm-global` 한 줄씩으로 싣는다. 여기서 그 줄을 CLI 표의 npm
#   행으로 붙이고(`ConvertFrom-NpmDirective`), 그 뒤로는 손으로 적은 npm 행과 같은 길이다 — 깔 목록(`$CliPicks`) · 「CLI」 걸음 · 끝 검증.
#   누가 받나는 줄의 `dist` 가 정한다 — 이 몸통은 도구 이름을 모른다.
# ⚠ **못 읽은 줄은 빼고 실패로 적는다** — 판 줄과 같은 결. 짐이 틀렸다는 뜻이라 노란 줄로 넘기면 그 도구가 조용히 빠진다.
foreach ($npmLine in @(Read-Directive $DistEnvFile 'npm-global' -All)) {
  $npmRow = ConvertFrom-NpmDirective $npmLine @($Products | ForEach-Object { $_.Key })
  if ($npmRow.Row) { $Clis += $npmRow.Row; continue }
  Write-Host "  ! 설정 파일의 #npm-global 줄을 읽지 못함 — $($npmRow.Why) · 해당 도구를 설치도 업데이트도 하지 않음" -ForegroundColor Yellow
  $Fails.Add("선언의 npm 도구 (설정 파일의 #npm-global 줄을 읽지 못함 — $($npmRow.Why))")
}

# ── winget ────────────────────────────────────────────────────────────────────
# 없다고 여기서 죽지 않는다 — winget 이 없으면 못 까는 것이지, 확장 · CLI · 키 심기 · 홈 설정은 winget 없이 다 선다. 사내 PC 에는
#   런타임이 이미 깔린 일이 흔하다. 조용히 넘기지도 않는다 — 못 깐 것은 아래에서 이름을 대고 실패로 적힌다.

$noWinget = -not (Get-Command winget -ErrorAction SilentlyContinue)
# 걷어내기는 winget 을 되살리지 않는다 — 까는 판이 아니다. 없으면 물어서 걷는 프로그램이 그 줄에서 「winget 이 없어 못 지움」을 낸다.
if ($noWinget -and -not $Uninstalling) {
  if (Restore-Winget) { $noWinget = $false; Update-RuntimePath }
}
if ($noWinget -and -not $Uninstalling) {
  Write-Host '  winget 을 복구하지 못했습니다 — 프로그램을 새로 설치할 수 없습니다.' -ForegroundColor Yellow
  Write-Host '  이미 설치된 프로그램으로 진행합니다. 빠진 프로그램은 마지막에 알려 드립니다.'
  Write-Host '  (사내 PC 라면 스토어가 막혀 있을 수 있습니다 — 빠진 프로그램은 IT 에 요청하세요)'
  Write-Host ''
}

Update-RuntimePath

# ── winget 받는 손 ─────────────────────────────────────────────────────────────
# 앱 · CLI 걸음 앞에서 winget 의 받기 엔진을 전달 최적화(DO)로 박고, 진척 없이 60초가 가면 다른 엔진으로 넘기게 한다 — 회사 PC 에서
#   DO 가 WinINet 보다 두 배 빨랐고(#66 실측), DO 가 어떤 벤더 서버에서 한 바이트도 못 받은 채 서는 판(#65 · 회사 VDI)은 그 넘김이 받는다.
#   기본값(`default`)은 winget 이 판마다 고르고 넘김 초도 winget 판을 따라가므로 둘 다 적어 둔다. 까닭과 두 실측은 claude-config 결정
#   0205 가 든다. 칸은 winget 문서(winget-cli `doc/Settings.md` 의 `network.downloader` · `network.doProgressTimeoutInSeconds`)가 든다.
#   winget 은 부를 때마다 이 파일을 읽어, 심은 뒤의 걸음부터 든다. 심겼나는 `winget settings export` 로 못 가린다 — 받을 때 winget 진단
#   기록에 찍히는 엔진 이름(`DeliveryOptimization downloading`)이 든다.
# 심는 손은 도구 설정을 사람 값을 안 덮고 심는 손(`Set-ToolAutoRun`)이다 — 사람이 두 키 가운데 하나라도 정해 뒀으면 둔다. 옛 판이
#   심은 값(`"downloader": "wininet"` 한 칸)만 서 있으면 우리 것이라 새 값으로 간다(`Was`). 그 파일이 주석 든 JSON 이라 못 읽으면 안
#   건드리고 노란 줄로 남긴다(winget 은 `winget settings` 를 연 PC 에만 그 파일을 주석과 함께 짓는다).
# 장부에 안 적는다 — 걷지 않는 설정이고, 지울 자리는 UNINSTALL 「winget 다운로드 방식」이 든다. 걷어내기는 심지 않는다.
if (-not $noWinget -and -not $Uninstalling) {
  $WingetCfg = @{ Label = 'winget 다운로드 방식'; Under = 'network'; Set = [ordered]@{ downloader = 'do'; doProgressTimeoutInSeconds = 60 }
                  Was = [ordered]@{ downloader = 'wininet' }
                  Path = (Join-Path $env:LOCALAPPDATA 'Packages\Microsoft.DesktopAppInstaller_8wekyb3d8bbwe\LocalState\settings.json') }
  $wgRes = Set-ToolAutoRun $WingetCfg
  $wgOurs = @($WingetCfg.Set.Keys | ForEach-Object { "$_ = $($WingetCfg.Set[$_] | ConvertTo-Json -Compress)" }) -join ' · '
  $wgSays = "전달 최적화(DO) · $($WingetCfg.Set.doProgressTimeoutInSeconds)초 동안 진행이 없으면 다른 다운로드 엔진으로 전환"
  switch ($wgRes.Did) {
    'set' {
      if ($wgRes.Have) { Write-Host "  winget 다운로드 방식 — 이전 설치가 설정한 값($($wgRes.Have -join ' · '))을 바꿈 · $wgSays ($wgOurs)" -ForegroundColor Green }
      else { Write-Host "  winget 다운로드 방식 — 설정함 · $wgSays ($wgOurs)" -ForegroundColor Green }
    }
    'kept' {
      if ((@($wgRes.Have) -join ' · ') -ceq $wgOurs) { Write-Host "  winget 다운로드 방식 — 이미 설정됨 · $wgSays" }
      else { Write-Host "  winget 다운로드 방식 — 사용자가 정한 값($($wgRes.Have -join ' · '))이라 유지" }
    }
    default {
      Write-Host "  ! winget 다운로드 방식 — $($wgRes.Why) · 변경하지 않음 ($($WingetCfg.Path)) · 다운로드가 멈추면 그 파일의 network 항목에 두 값($wgOurs)을 넣으세요" -ForegroundColor Yellow
    }
  }
}

# ── 자동 실행을 켜나 · 자동 실행이 읽는 「지난 설치의 자리」 (PAISetup #36) ─────────────────────────────────
# 켜나(`$wantAutoRun`)는 `-AutoRun` · `-NoAutoRun` 이 먼저고, 없으면 짐의 `#autorun = yes|no` 를 `Get-AutoRunDefault` 가 푼다. 「부팅 시
#   자동 실행」 칸이 이 값을 쓴다.
# 끈 기록(`$AutoRunOffRecord`)은 「부팅 시 자동 실행」 칸이 `-NoAutoRun`(설치 창의 꺼진 칸)으로 걷을 때 적고, 다시 걸 때 지운다. 깃발
#   없는 판(로그온 · 밤 자동 실행 · 손으로 친 `-Yes -NoLaunch` · 화면이 못 선 콘솔)은 설치 창이 칸을 그대로 두고 누른 판과 같게 간다 —
#   설치 창의 칸이 같은 손의 답(`-Describe` 의 `autorun|` 줄)으로 서기 때문이다. `yes` 인데 끈 기록이 있고 작업이 없는 PC 는 「꺼 두었다」
#   한 줄만 남기고 그대로 둔다(`$autoKeptOff`).
# 밤 자동 실행은 자리 기록이 지금 잰 자리와 같은 `inside` · `outside` 일 때만 돈다(자동 실행 몸통의 「하루 한 번 · 자리」 칸). 이
#   설치가 자리를 바꾸는 판이면 자리에 기대는 걸음(프로그램 · 키와 값 · 사내 연결 · Claude 홈 설정 · 도구별 홈)보다 먼저 `switching`
#   을 적는다 — 반쯤 돌다 지면 그 값이 남아 밤 회차는 건너뛴다. 기록과 같은 자리면 안 적는다(자리를 박은 밤 회차가 그렇다) — 바꾸지
#   않는 설치가 지며 `switching` 을 남기면 다시 부팅하지 않는 PC 는 밤 회차가 영영 선다. 끝 값은 그 걸음들을 다 지난 「부팅 시 자동
#   실행」 칸이 적는다. 자동 실행을 켜는 설치만 적고, 설치본 폴더가 없는 자리(저장소에서 바로 돌린 콘솔)는 안 적는다. 못 적으면
#   지운다 — 앞선 값이 남으면 밤 회차가 자리를 바꾼 설치를 못 알아본다.
# 작업 이름 둘(`$AutoRunTaskName` · `$AutoRunNightTaskName`)은 파일 머리의 「회차를 넘기는 기록의 자리」 칸이 든다.
$autoDirective = Read-Directive $DistEnvFile 'autorun'
$wantAutoRun   = $null
$autoKeptOff   = $false
if ($AutoRun) { $wantAutoRun = $true }
elseif ($NoAutoRun) { $wantAutoRun = $false }
else {
  $wantAutoRun = Get-AutoRunDefault $autoDirective
  $autoKeptOff = [bool]($autoDirective -eq 'yes' -and $null -eq $wantAutoRun)
}

# 걷어내기는 자동 실행 작업부터 걷는다 — 걷는 도중에 멎으면 남은 작업이 다음 로그온 · 밤에 다 다시 깐다. 그 작업이 쓰던 파일은
#   끝 걸음이 설치 폴더째 걷는다.
if ($Uninstalling) {
  Write-Host ''
  $arGone = @(Remove-AutoRunTasks)
  if ($arGone.Count) { Write-Host "  자동 실행 작업 — 등록 해제함 ($($arGone -join ' · '))" -ForegroundColor Green }
  else { Write-Host '  자동 실행 작업 — 등록되어 있지 않음' }
}

$AutoRunSiteFile   = '.autorun-site'
$AutoRunSiteRecord = Join-Path (Join-Path $env:LOCALAPPDATA 'Claude Code Setup') $AutoRunSiteFile
$siteRecorded = ''
if (Test-Path -LiteralPath $AutoRunSiteRecord) {
  try { $siteRecorded = (Get-Content -LiteralPath $AutoRunSiteRecord -Raw -Encoding UTF8 -ErrorAction Stop).Trim() } catch { $siteRecorded = '' }
}
if ($wantAutoRun -eq $true -and $siteRecorded -ne $site -and (Test-Path -LiteralPath (Split-Path -Parent $AutoRunSiteRecord))) {
  try {
    Set-Content -LiteralPath $AutoRunSiteRecord -Value 'switching' -Encoding UTF8 -ErrorAction Stop
  } catch {
    Remove-Item -LiteralPath $AutoRunSiteRecord -Force -ErrorAction SilentlyContinue
    Write-Host "  ! 자동 실행용 네트워크 환경 기록을 저장하지 못함 — $(Say-Why $_) (야간 자동 실행은 다음 설치 때까지 건너뜀)" -ForegroundColor Yellow
  }
}

# ── 사내에서만 더 서는 것 — 로컬 프록시 · Codex 회사 설정 · 안티그래비티 회사 설정 (결정 0041 · 0045 · 0136) ──
# 몸통은 파일 이름도 모델 이름도 모른다 — 짐의 값 파일이 `#gateway-proxy = <프록시 파일>` · `#codex-config = <틀>` 로 이 폴더 안의
#   자리를 가리키고, 몸통은 있고 사내면 그것을 세운다. 안티그래비티는 틀이 없다(아래 `$wantAgy`). 사외는 다 안 선다 — 구독 · 개인 로그인으로 서는
#   자리다.
# 프로그램은 이 스위치 밖이다 — Codex · 안티그래비티 확장과 CLI 는 위 표대로 어디서나 깔린다. 여기가 가르는 것은 그 프로그램을
#   회사 키로 게이트웨이에 물리나뿐이다(결정 0045).
# ⚠ **`#config-repo` 가 있어도 여기서 세운다.** 그 저장소의 부트스트랩은 설정 파일만 쓰고 프로그램은 안 깔아, 이 스위치를 그 줄에
#   걸면 확장 · CLI 를 아무도 안 깐다. 그 줄은 「다 세운 뒤 저장소를 더 받는다」는 뜻일 뿐이다.
$proxyRel   = Read-Directive $DistEnvFile 'gateway-proxy'
# 프록시 파일 이름 — 실행 폴더의 파일 · 끄기 · 끝 검증의 「단일 프로세스」가 다 이 값으로 그 프로세스를 가린다(값 파일의 줄이 진본이다).
$ProxyFile  = if ($proxyRel) { Split-Path $proxyRel -Leaf } else { '' }
$codexTpl   = Read-Directive $DistEnvFile 'codex-config'
$inside     = ($site -eq 'inside')
# 맡기기 모델 표에서 읽는 자리 줄 — 「키와 값」이 그 줄로 러너의 자리 값을 심고, 「도구별 홈」이 `PAISETUP_SITE` 로 남겨 맡기는
#   세션이 같은 줄을 읽는다(claude-config 결정 0086).
$ModelSite  = if ($inside) { 'inside' } else { 'outside' }
$wantProxy  = [bool]($proxyRel  -and $inside)
# 회사 설정도 제품 칸을 탄다 — 안 켠 제품에 회사 설정만 심으면 쓰지도 않는 파일이 남아 「깔렸나 보다」로 읽힌다.
$wantCodex  = [bool]($codexTpl  -and $inside -and ($PickKeys -contains 'codex'))
# ── agy 묶음 — agy 모델 값 (claude-config 결정 0083 · 0086 · 0088 · 0123 · claude-config #117) ──────
# Claude Code 가 agy 에게 일을 맡기는 길은 백그라운드 래퍼(스킬 `agy-background`) 하나다 — 그 래퍼가 고를 모델이
#   `$AgyModelVars` 다. 자리는 안 가리고 모델 값만 갈린다 — 사내 agy 는 회사 키로 게이트웨이를 타서 서는 모델 이름이 다르다
#   (「키와 값」이 맡기기 모델 표의 자리 줄에서 `$AgyModelVars` 를 짓는다).
# 다리(MCP `agy-bridge`)는 안 깐다(결정 0088) — 다리는 끝날 때까지 대화를 붙잡아, 맡겨 두고 딴 일을 하라는 이 묶음의 뜻과 어긋난다.
# 조건이 갈린다(결정 0089 · 0091).
#   * 맡기기(`$wantAgyDelegate`) — 모델 값 · 래퍼 스킬 · 래퍼가 도는 파이썬. 「자리 × Claude 또는 Codex 와 안티그래비티를
#     골랐나」의 사실이라 그 둘만 탄다. 래퍼는 누구의 규범과도 무관하게 agy 를 띄우고 넘기는 도구다.
#   * 일하는 도구 스킬 · 훅(`$hostAgy`)은 칸 없이 안티그래비티를 고르면 선다(결정 0099) — 아래 「칸 없이 까는 스킬」 ·
#     「agy 훅」 칸.
#   * agy 가 규범 · 룰을 읽게 하는 설정 둘은 이 설치기가 짓지 않는다 — 손(`tool-homes.py`)이 제작자 칸의 agy 칸을 보고
#     놓는다(「도구별 홈」 · claude-config 결정 0112).
$hostAgy         = [bool]($PickKeys -contains 'antigravity')
# ── 설정 저장소의 주소와 자리 — 씨앗 칸(비켜선다) · 제작자 칸(끝의 안내) · 「설정 저장소」 걸음(받는다)이 같이 쓴다 ──
# ⚠ **자리를 짓는 자를 한 벌로 둔다**(`Get-ConfigRepoDir`). 씨앗 칸이 저장소를 찾는 자리와 「설정 저장소」 걸음이 clone 하는 자리가
#   갈리면, 씨앗 칸이 없는 폴더를 보고 비켜서지 않아 저장소와 겹쳐 깐다.
# 여러 개를 빈칸으로 가른다 — 까닭은 「설정 저장소」 걸음 곁말이 든다. 주소에는 빈칸이 없다. 이번 회차의 주소는 「지난번에 고른 것」
#   칸이 정했다(`$repoChoice` — 안 골랐으면 `$ChoiceNone`).
$repoUrl = if ($repoChoice -and $repoChoice -ne $ChoiceNone) { $repoChoice } else { $null }
$configRepoUrls = @($repoUrl -split '\s+' | Where-Object { $_ })
# GitHub 로그인이 드는 판인가 — 주소 가운데 github.com 이 하나라도 있을 때만이다. 이 PC 의 bare 폴더(`C:\…` · `file:///…`)만 넣은
#   사람에게 로그인 창을 띄우면 GitHub 계정이 없어도 되는 길에 가입을 요구하는 꼴이다. 그 뒤로 gh 를 쓰는 자리(세션 훅)는 없다.
$configRepoOnGitHub = [bool]@($configRepoUrls | Where-Object { $_ -match 'github\.com' }).Count

# ── 제작자 세트를 받을 도구 — 도구마다 고른다 (결정 0099) ───────────────────────────────────────
# `-PersonalFor claude,codex,agy,copilot` 이 고른다. `-WithPersonalConfig` 만 주면 Claude 다 — 이전 판의 단일 칸이라, 그 칸으로 자동 실행이
#   오면 Claude 로 깔고 끝에 설치 창을 한 번 띄운다. 고른 제품이 아닌 도구는 빠진다 — 깔 홈이 없다. 고른 것은 사용자 환경변수
#   `PAISETUP_PERSONAL` 로도 심어, 설정 저장소의 배포 · 세션 훅이 같은 값을 읽는다(「도구별 홈」 걸음). 아무것도 안 골랐으면
#   `none` — 비운 값은 「이 설치기를 안 돌렸다」와 갈라야 한다.
# 칸 하나가 스위치다 — 설정 저장소를 넣어도 그대로다(결정 0107). 규범 · 룰 · 에이전트 · 스킬은 비켜서지 않는다 — 이 설치는 짐으로
#   표준 층을 채우고, 저장소의 배포가 채운 개인 층이 항목마다(스킬은 스킬 하나마다) 이긴다(손 `tool-homes.py` · claude-config 결정
#   0112). 칸에 안 든 도구의 홈에는 손이 스킬을 안 놓고, 이 설치가 칸 없이 까는 스킬만 깐다(아래 `$FreeSkills`). 끈 도구는 저장소가
#   있어도 우리 것을 걷는다 — 손은 제 기록에 든 것을, 칸 없이 까는 걸음은 제 기록에 든 것 가운데 이번에 안 까는 것을.
#   `$personal*` 은 고른 값이고, `$personalByRepo` 는 설정 저장소를 넣었나다(끝의 안내 한 줄이 가른다).
$personalAsked  = if ($PersonalFor) { @($PersonalFor -split '[,\s]+' | Where-Object { $_ } | ForEach-Object { $_.ToLower() }) }
                  elseif ($WithPersonalConfig) { @('claude') } else { @() }
# 칸이 사는 도구 — 고른 도구 가운데 그 도구의 홈이 서는 제품(`$PersonalTools` 의 `Product`)도 고른 것만. 도구 ↔ 제품은 그 표 하나가 든다.
$personalOn     = @($PersonalTools | Where-Object { ($personalAsked -contains $_.Tool) -and ($PickKeys -contains $_.Product) } | ForEach-Object { $_.Tool })
$personalClaude  = [bool]($personalOn -contains 'claude')
$personalCodex   = [bool]($personalOn -contains 'codex')
$personalAgy     = [bool]($personalOn -contains 'agy')
$personalCopilot = [bool]($personalOn -contains 'copilot')
$personalAny     = [bool]($personalClaude -or $personalCodex -or $personalAgy -or $personalCopilot)
# 이 자리에서 안 내놓는 제품(`$PickHeld`)의 칸 — 고른 칸은 기록에 남기고(`$PersonalRecord`), 사용자 환경 값에는 지금 그 값에 든 것만
#   잇는다(`$personalKept`). 손이 그 값으로 놓고 걷으므로, 새로 넣으면 그 자리에서 심고 빼면 그 자리에서 걷는다 — 둘 다 이 자리가 안 할 일이다.
$personalHeld   = @($PersonalTools | Where-Object { ($personalAsked -contains $_.Tool) -and ($PickHeld -contains $_.Product) } | ForEach-Object { $_.Tool })
$personalNow    = @([string][Environment]::GetEnvironmentVariable('PAISETUP_PERSONAL', 'User') -split '[,\s]+' | ForEach-Object { $_.ToLower() })
$personalKept   = @($personalHeld | Where-Object { $personalNow -contains $_ })
# ⚠ **값은 표를 지나 고른다 — `$(if …)` 를 늘어놓아 배열을 짓지 않는다.** 아무것도 안 낸 `$()` 둘이 앞자리에 서면 5.1 의 파이프가
#   뒤의 값까지 삼켜, agy 하나만 고른 판이 빈 값(→ `none`)이 된다. 아래 `$PickValue` 도 같다.
$PersonalValue  = @($PersonalTools | Where-Object { (@($personalOn) + @($personalKept)) -contains $_.Tool } | ForEach-Object { $_.Tool }) -join ','
if (-not $PersonalValue) { $PersonalValue = 'none' }
$PersonalRecord = @($PersonalTools | Where-Object { (@($personalOn) + @($personalHeld)) -contains $_.Tool } | ForEach-Object { $_.Tool }) -join ','
if (-not $PersonalRecord) { $PersonalRecord = 'none' }
$personalByRepo = [bool]$configRepoUrls.Count
# ── 고른 제품 — 갈 곳 표의 도구 이름으로 (결정 0102 · claude-config #133 「훅」 걸음 · claude-config 결정 0122) ──────
# 손(`tool-homes.py`)의 조건 `pick` 이 읽는 값이라 표의 도구 이름(claude · codex · agy)으로 짓고, 표에 길은 없지만 세션 훅이
#   폴더 신뢰를 거는 Copilot(`copilot`)도 싣는다 — 손은 그 이름을 아는 제품으로 넘긴다. 사용자 환경변수
#   `PAISETUP_PICK` 으로 심어(「도구별 홈」) 설정 저장소의 배포 · 세션 훅이 부르는 손도 같은 값을 읽는다 — 고른 제품에만 우리
#   Claude 훅이 서고, 빼면 우리 것이 걷힌다. 넷 다 안 골랐으면 `none` — 빈 값은 손이 「설치기가 안 돈 자리」로 읽어 claude 로 본다.
$PickValue = @(([ordered]@{ claude = 'claude'; codex = 'codex'; antigravity = 'agy'; copilot = 'copilot' }).GetEnumerator() |
               Where-Object { $PickKeys -contains $_.Key } | ForEach-Object { $_.Value }) -join ','
if (-not $PickValue) { $PickValue = 'none' }
# Copilot 도 맡기는 쪽이다 — Copilot 세션이 러너 셋(`claude-background` · `agy-background` · `codex-copilot-background`)을 띄워 끝까지
#   거둔다. 러너가 그 자리에서 무엇을 띄우나(Copilot 이 부른 Codex 맡기기는 한도에서 Copilot 으로 안 넘긴다)는 러너가 든다.
$hostCopilot     = [bool]($PickKeys -contains 'copilot')
$wantAgentHost   = [bool](($PickKeys -contains 'claude') -or ($PickKeys -contains 'codex') -or $hostCopilot)
$wantAgyDelegate = [bool]($wantAgentHost -and $hostAgy)
# ── Codex · Copilot 맡기기 — 스킬 `codex-copilot-background` · 그 래퍼가 도는 파이썬 · 자리 값 (claude-config 결정 0092 · 0093) ──
# Codex 에게 일을 뒤에서 맡기고(맡긴 쪽은 읽기 전용 샌드박스), 자리가 허락하면 Codex 한도에서 Copilot 이 받는다.
# 맡기는 쪽과 받는 쪽(Codex)이 다 있어야 선다 — 맡기는 쪽 조건은 아래 `$wantCcBg*` 가 든다. 사내는 Codex 를 회사 게이트웨이에
#   물린 자리(`$wantCodex`)에서만 받는다 — 사내 Codex 는 ChatGPT 로그인이 아니라 회사 설정 틀로 게이트웨이를 타서, 틀이 안 심긴
#   사내 PC 에서는 붙을 데가 없다(결정 0086). 받는 쪽의 Copilot 은 조건에 안 든다 — 래퍼는 Copilot CLI 가 없으면 Codex 만으로 돈다.
# 자리마다 다른 값은 래퍼가 읽는 사용자 환경변수로 심는다 — 래퍼는 자리를 모르고 이 값만 읽는다(agy 의 `$AgyModelVarsBySite` 와
#   같은 꼴). 받는 값은 래퍼 머리말이 든다. 이 표를 읽는 검사는 claude-config `scripts/check-dist-hooks.ps1` 의 「맡기기 러너 값」 판(러너 값이
#   settings.json 에 사본으로 남지 않나)과 `scripts/check-dist-keys.ps1` 이다 — 표의 값이 래퍼에서 서는지는 래퍼 검사
#   (`scripts/check-codex-copilot-bg.py`)가 안 잰다(그 검사는 제 값으로 돈다). 틀린 값은 래퍼가 `usage` 로 크게 진다.
#   * `CC_BG_AGENTS` — 차례이자 쓸 수 있는 쪽. 사내는 Codex 만 —Copilot 은 GitHub(회사 밖)로 가고, 사내에서 개인
#     구독은 막혀 보이며 회사 계정으로 CLI 를 쓰는 정책은 정해진 것이 없다. 이 값은 래퍼가 무엇을 띄우나만 가른다 —
#     Copilot CLI 가 깔리나는 이 값이 아니라 제품 칸과 제품 표의 `When` 이 가른다(지금은 사외에서만)
#   * `CC_BG_CODEX_WEB_SEARCH` — Codex 의 `web_search`. 두 자리 다 `live`(실시간 검색) —사내는 회사 설정 틀이 Codex 를
#     로컬 프록시에 물리고, 프록시가 그 검색을 게이트웨이 Responses 로 잇는다(claude-config #121). 래퍼가 이 값을 `-c` 로
#     넘겨 틀의 값보다 앞서므로, 검색을 끌 자리는 여기서 `disabled` 로 끈다(`cached` 도 검색 도구를 싣는다)
# 사내 게이트웨이의 180초 벽은 무게로 넘는다 — 벽은 요청 하나의 실행 시계라(`posco/ENV-posco.md`) 래퍼의 시간 한도로는 못 넘는다.
#   사내 Codex 의 추론 깊이는 회사 설정 틀이 든다(`model_reasoning_effort = "low"`).
# 모델 둘(`CC_BG_CODEX_MODEL_DELEGATE` 깊은 판단, `CC_BG_CODEX_MODEL` 심부름)은 이 표에 없다 — 맡기기 모델 표가 그 자리에 이름을 줄
#   때만 「키와 값」이 이 표에 더해 심고, 표가 `-` 거나 줄이 없으면 안 심는다. 둘 다 없으면 래퍼가 모델을 안 넘겨 Codex 설정의
#   `model`(사내는 회사 설정 틀이 쓴 대화형 기본값)로 뜬다(claude-config 결정 0123).
# 심는 값은 매번 덮는다 — 두 자리가 같은 이름을 들어, 자리를 옮긴 PC 도 이 자리 값으로 바뀐다.
$CcBgVarsBySite = @{
  inside  = [ordered]@{
    CC_BG_AGENTS            = 'codex'
    CC_BG_CODEX_WEB_SEARCH  = 'live'
  }
  outside = [ordered]@{
    CC_BG_AGENTS            = 'codex,copilot'
    CC_BG_CODEX_WEB_SEARCH  = 'live'
  }
}
$CcBgVars       = $CcBgVarsBySite[$ModelSite]
# 맡기는 쪽은 Claude · agy · Copilot 이다 — 래퍼가 읽는 자리 값과 파이썬은 셋 가운데 하나라도 서면 선다(결정 0099). Codex 가 받는
#   쪽으로 서는 자리는 사외이거나, 사내에서 Codex 회사 설정이 서는 자리다.
$codexReceives    = [bool](($PickKeys -contains 'codex') -and ((-not $inside) -or $wantCodex))
$wantCcBgClaude   = [bool](($PickKeys -contains 'claude') -and $codexReceives)
$wantCcBgAgy      = [bool]($hostAgy -and $codexReceives)
$wantCcBgCopilot  = [bool]($hostCopilot -and $codexReceives)
$wantCcBg         = [bool]($wantCcBgClaude -or $wantCcBgAgy -or $wantCcBgCopilot)
# ── Claude 맡기기 — 스킬 `claude-background` (claude-config 결정 0098) ──────────────────────────────
# 위 Codex · Copilot 맡기기의 거울이다 — Codex · agy · Copilot 이 맡기는 쪽이고 Claude 가 받는다. 받는 Claude 는 읽기 도구만 열고 뜬다.
# Codex 쪽 조건은 위와 같은 사실이라(두 CLI 가 다 서는 자리에서 서로에게 맡긴다) 따로 짓지 않고 가리킨다. agy · Copilot 쪽은 Claude 와
#   그 제품을 같이 고르면 선다(결정 0099).
$wantClaudeBgCodex   = $wantCcBgClaude
$wantClaudeBgAgy     = [bool](($PickKeys -contains 'claude') -and $hostAgy)
$wantClaudeBgCopilot = [bool](($PickKeys -contains 'claude') -and $hostCopilot)
$wantClaudeBg        = [bool]($wantClaudeBgCodex -or $wantClaudeBgAgy -or $wantClaudeBgCopilot)
# ── 도구 홈 짐 — `kit/` (claude-config 결정 0101) ────────────────────────────────────────────
# 받는 PC 의 도구 홈 여럿에 나눠 깔 것(규범 · 룰 · 스킬)과 그것을 놓는 손(`tool-homes.py` · 그 표 `tool-homes.conf`)이 한
# 폴더에 산다. 도구가 스스로 읽는 자리 이름(`.claude/skills` · `.agents/skills`)에 안 두는 것이 요점이다 — 이 폴더를
# Claude Code · Codex 로 열면 그 자리가 그 세션의 스킬로 실린다.
$Kit = Join-Path $Here 'kit'
$KitSkills = Join-Path $Kit 'skills'
# ── 칸 없이 까는 스킬 — 일하는 환경에 딸린 도구라 제작자의 사유 방식과 갈린다 (결정 0091 · 0097) ──────
# 키는 스킬 이름, 값은 홈마다 까는 조건이다 — 도구마다 제 홈을 든다(아래 `$FreeSkillHomes`). Codex 나 안티그래비티를
# 고르면 Claude 를 고른 자리와 같은 기본기를 받는다(결정 0097 · 0099). 맡기기 러너만 홈이 갈린다 — 러너의 칸은 맡기는 쪽의
# 조건만 든다. 받는 쪽 홈에 안 가는 것은 갈 곳 표의 `not` 줄이 정하고(받는 쪽 홈에 서면 그 도구가 제게 맡기는 길을 든다 · 결정
# 0097), 이 걸음은 그 줄을 따른다(`Get-FreeSkillNames`). 홈을 같이 쓰면 이 갈림을 못 하므로 홈을 도구마다 둔다. 모두 규범을 안
# 읽어도 홀로 선다.
# 이 표는 제작자 칸에 안 든 도구의 홈에서만 일을 한다(`Install-FreeSkills`) — 칸에 든 도구의 홈은 손(`tool-homes.py`)이 짐 ·
#   저장소의 스킬을 다 놓는다(이 표의 스킬 포함 · 러너는 같은 `not` 줄로 받는 쪽 홈에서 빠진다).
$hostClaude = [bool]($PickKeys -contains 'claude')
$hostCodex  = [bool]($PickKeys -contains 'codex')
$FreeSkills = [ordered]@{
  # 회사 DRM 이 감싼 오피스 · PDF 를 읽는다 — 회사 PC 의 Fasoo 에이전트가 있어야 풀어, 사외에서는 짐의 갈 곳 표 `inside` 줄로 빠진다
  'drm-office-read'          = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 사내 앱 · 게이트웨이 · 회사 코딩 기준(씨앗 vibecoding)
  'inhouse-app'              = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 사내 앱(메일 · 주소록 · 일정 · 문서함 · 회의실 · 사규 · 게시판 · 전자결재 · 전자전표)을 대화로 다룬다 — 이들이 형제 폴더 ep-login 의 세션 손을 불러 쓰고 메일 손은 주소록 손을 불러 쓰므로 다 한
  #   묶음으로 같은 홈에 선다. 사내(게이트웨이에 닿는 자리 `$inside`)에서만 깐다 — 사외에서는 사내 앱 화면이 안 열려 쓸 데가 없고,
  #   사외로 돈 회차는 기록에 든 이 묶음을 백업 자리로 걷는다. 그 이름은 짐의 갈 곳 표 `inside` 줄이 들고 `Get-FreeSkillNames` 가 뺀다 —
  #   여기 칸에 자리를 다시 적지 않는다. Copilot 은 그 제품을 사내에서 안 내놓는 동안(`$PickHeld`) 홈을 안 건드린다(`Hold`)
  'ep-login'                 = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-mail'             = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-directory'        = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-calendar'         = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-ecm'              = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-meeting-room'     = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-regulation'       = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-board'            = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-approval'         = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'company-voucher'          = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 메일 비서(일일 보고 · 업무 파악 · 메일함 스캔 · 메일함 정리) — 위 사내 앱 손을 불러 쓰므로 같은 묶음 · 같은 조건으로 선다
  'daily-brief'              = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'mailbox-work'             = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'mailbox-scan'             = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'mailbox-tidy'             = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 회사 일의 바탕 — 사내 세션 · 메일함 주소 · 사용자 폴더 · 오늘 보고 · 업무 파일을 한 번에 낸다. 메일 손과 업무 파악 손을 불러 쓰므로 같은 묶음 · 같은 조건으로 선다
  'company-work'             = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 회사 데이터 — 내화물 MES · BI-Matrix 의 화면을 읽어 원장에 쌓는다. 바탕 ep-login 의 세션 손을 불러 쓰므로 같은 묶음 · 같은 조건으로 선다
  'refractory-mes-data'      = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'bi-matrix-data'           = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 아뜰리에 보고 — 사내 아뜰리에 서버로 짓고 회사 메일로 보낸다. 메일 손을 불러 쓰므로 같은 묶음 · 같은 조건으로 선다
  'atelier-report'           = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 맡기기의 앞문 — 누구에게 맡기나 · 작업 지시서(0095)
  'agent-envelope'           = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # 문서 일의 문과 덱을 짓는 손 — PPT · 워드 · 엑셀 · PDF 일이 report-plan 으로 들어오고, Anthropic 공식 문서 안내(Apache 2.0)가
  #   그 둘 안의 `office/` 에 든다. 공식 넷은 따로 스킬로 안 깐다 — 스킬 목록에 따로 뜨면 보고를 문서로 쓰는 부탁이 문을 건너뛴다
  'report-plan'              = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  'deck-build'               = @{ Claude = $hostClaude; Codex = $hostCodex; Agy = $hostAgy; Copilot = $hostCopilot }
  # agy 에게 맡기고 한도에서 넘긴다 — 맡기는 쪽은 Claude · Codex · Copilot
  'agy-background'           = @{ Claude = [bool]($hostClaude -and $wantAgyDelegate); Codex = [bool]($hostCodex -and $wantAgyDelegate); Copilot = [bool]($hostCopilot -and $wantAgyDelegate) }
  # Codex 에게 맡기고 한도면 Copilot 이 받는다 — 맡기는 쪽은 Claude · agy · Copilot
  'codex-copilot-background' = @{ Claude = $wantCcBgClaude; Agy = $wantCcBgAgy; Copilot = $wantCcBgCopilot }
  # Claude 에게 읽기만 하는 일을 맡긴다 — 맡기는 쪽은 Codex · agy · Copilot
  'claude-background'        = @{ Codex = $wantClaudeBgCodex; Agy = $wantClaudeBgAgy; Copilot = $wantClaudeBgCopilot }
  # 셸 · 커밋이 드는 레인을 `claude -p` 로 제 격리 워크트리에 띄운다 — Claude CLI 가 서야 돌아 Claude 를 고른 자리에만 선다. 위 러너와
  #   달리 Claude 홈에도 간다: 서브에이전트는 맡기는 세션의 한도 · 결제를 함께 쓰는데, 이 러너는 레인을 따로 띄운 프로세스와 API 크레딧
  #   길로 돌려 Claude 세션도 맡기는 쪽이 된다. 다른 홈은 Claude 맡기기와 같은 사실(그 제품과 Claude 가 함께 선다)이라 그 값을 가리킨다
  'claude-lane'              = @{ Claude = $hostClaude; Codex = $wantClaudeBgCodex; Agy = $wantClaudeBgAgy; Copilot = $wantClaudeBgCopilot }
}
# 칸 없이 까는 스킬의 홈 — 위 표의 칸 이름마다 화면의 이름(`Label`) · 그 도구가 제작자 칸에 드나(`Box` — 들면 그 홈은 손이
#   쓴다) · 자리(`Place` — 스킬 홈 · 기록 · 기록이 든 폴더 · 안 놓는 이름). 자리는 짐의 갈 곳 표에서 짓는다(`Read-FreeSkillTable`) —
#   칸을 켜면 손이 같은 기록을 넘겨받으므로 그 자리의 원본은 그 표 하나다. Codex 홈이 Codex 공식 문서 「Build skills」의 사용자 범위
#   자리이고 agy 홈이 agy 가 목록 없이 싣는 기본 전역 스킬 자리라는 것도 표가 든다(claude-config 결정 0111).
# `Hold` — 그 제품을 이 자리에서 안 내놓는 판(`$PickHeld`)은 그 홈을 안 건드린다(안 깔고 · 안 걷고 · 기록을 안 쓴다) — 칸이 다 거짓이라
#   그대로 부르면 지난 판이 깐 것을 이 자리에서 걷는다.
$FreeSkillTable = Read-FreeSkillTable (Join-Path $Kit 'tool-homes.conf')
$FreeSkillHomes = [ordered]@{
  Claude  = @{ Label = 'Claude 홈'; Box = $personalClaude; Place = $FreeSkillTable.Homes['claude'] }
  Codex   = @{ Label = 'Codex 홈'; Box = $personalCodex; Place = $FreeSkillTable.Homes['codex'] }
  Agy     = @{ Label = 'agy 홈'; Box = $personalAgy; Place = $FreeSkillTable.Homes['agy'] }
  Copilot = @{ Label = 'Copilot 홈'; Box = $personalCopilot; Hold = [bool]($PickHeld -contains 'copilot'); Place = $FreeSkillTable.Homes['copilot'] }
}
# 개발도구 칸을 꺼도 파이썬을 까는 까닭들 — 「프로그램」 걸음이 곁말로 그대로 찍는다.
$needPythonWhy = @()
if ($wantProxy)       { $needPythonWhy += '로컬 프록시가 Python 으로 실행됨' }
if ($wantAgyDelegate) { $needPythonWhy += 'agy 백그라운드 실행 도구가 pythonw 로 실행됨' }
if ($wantCcBg)        { $needPythonWhy += 'Codex · Copilot 위임 실행 도구가 Python 으로 실행됨' }
if ($wantClaudeBg)    { $needPythonWhy += 'Claude 위임 실행 도구가 Python 으로 실행됨' }
if ($PickKeys -contains 'codex') { $needPythonWhy += 'Codex 훅이 Python 으로 실행됨' }
if ($hostAgy)                    { $needPythonWhy += 'agy DRM · BOM 훅이 Python 으로 실행됨' }
if ($hostCopilot)                { $needPythonWhy += 'Copilot 훅(셸 실수 · DRM · BOM)이 Python 으로 실행됨' }
if ($PickKeys -contains 'claude') { $needPythonWhy += 'DRM 안내 훅이 암호화된 첨부를 Python 으로 확인함' }
if ($PickKeys -contains 'claude') { $needPythonWhy += 'Claude 훅 등록 도구(tool-homes.py)가 Python 으로 실행됨' }
# 제작자 칸을 켰으면 고른 기능이 손(`tool-homes.py`)으로 선다 — 칸을 켠 도구가 위 까닭을 이미 들어도 이 까닭은 따로 적는다
if ($personalAny) { $needPythonWhy += '제작자 칸의 규범 · 룰 · 스킬 설치 도구(tool-homes.py)가 Python 으로 실행됨' }
if (@($BrowserMcpHosts.Keys | Where-Object { $PickKeys -contains $_ }).Count) { $needPythonWhy += '브라우저 MCP 등록 도구(browser-mcp.py)가 Python 으로 실행됨' }
$needPython = [bool]$needPythonWhy.Count
# 안티그래비티는 틀 파일이 없다 — 심을 것이 `modelProvider` 한 줄이라, 무는 것은 「사내인가」와 「이 제품을 켰나」뿐이다.
$wantAgy    = [bool]($inside -and ($PickKeys -contains 'antigravity'))
# 회사 키의 다른 이름 표(`$KeyAliases`)의 `Need` 를 이 자리가 푼다 — 표는 이름만 들고 켜고 끄는 것은 여기다.
# ⚠ **`gemini` 칸은 안티그래비티의 것이다 — 이름만 구글이 정한 키 이름을 따른다.** `agy` 는 `modelProvider: "gemini"` 아래에서
#   `GEMINI_API_KEY` 를 읽는다. 설치기만 돌린 기계에는 세션 훅의 `secrets.d/<자리>.env` 가 없어 이 칸 말고는 그 키를 심는 자가
#   없다 — 안 심기면 `agy` 가 «GEMINI_API_KEY environment variable is not set» 으로 안 뜬다.
# 이 한 칸이 네 자리(심고 걷는 문 `$KeyAliases` 고리 · `GOOGLE_API_KEY` 충돌 경고 · 「사내 연결」의 「안 세우는 도구」 칸 · 끝 검증)를
#   문다 — 회사 키 사본과 설정 파일의 회사 연결이 같은 문으로 걷혀야 한쪽만 남지 않는다. 조건은 여기 하나만 고친다.
$wantNeed = @{ codex = $wantCodex; gemini = $wantAgy }
# 회사 키로 안 세우는 도구의 회사 연결을 걷는 까닭 — 「사내 연결」의 「안 세우는 도구」 칸과 끝 검증의 그 줄이 같은 글로 댄다
$OffLinkWhy = if ($inside) { '이번 설치는 회사 키를 사용하지 않음' } else { '사외' }
# ── 회사 설정 둘이 앉는 자리 — **같은 까닭으로 여기 한 자리다** ─────────────────
# 아래 「Codex · 안티그래비티 설정」 칸이 이 둘에 쓰고 끝의 검증이 이 둘을 다시 재므로, 글자를 두 자리에 박지 않는다 (PAISetup #3).
$CodexCfg  = Join-Path $env:USERPROFILE '.codex\config.toml'
# ⚠ **안티그래비티는 `.gemini\antigravity-cli\settings.json` 이다 — 같은 뿌리의 `.gemini\settings.json` 이 아니다.**
#   그 파일은 Gemini CLI 의 것이라 `agy` 가 안 읽고, 이 설치기도 안 쓴다(결정 0136).
$AgyCfg    = Join-Path $env:USERPROFILE '.gemini\antigravity-cli\settings.json'
# 회사 연결을 가르는 자 둘 — 그 칸이 사내에서 심고 사외에서 걷고 끝 검증이 다시 재는 같은 자다. Codex 는 틀의 자리를 병합기가 알고
#   (맞추기 판 · 걷기 판), 안티그래비티는 인증 방식 한 줄(`modelProvider`)의 회사 값이다(사외에서 걷나는 그 키까지 — `Test-AgyCompanyLink`).
#   병합기는 씨앗이 홈에 깔리기 전이라 이 폴더의 씨앗 자리에서 부른다.
$CodexCfgMerge = Join-Path $Here 'seeds\config-repo\.claude\hooks\codex-config-merge.py'
$AgyProvider   = 'gemini'
if ($proxyRel -or $codexTpl) {
  $more = @()
  if ($wantProxy)  { $more += '로컬 프록시' }
  if ($wantCodex)  { $more += 'Codex 회사 설정' }
  if ($wantAgy)    { $more += '안티그래비티 회사 설정' }
  if ($more.Count) { Write-Host ("  사내 추가 설정 — " + ($more -join ' · ')); Write-Host '' }
  elseif (-not $inside) { Write-Host '  프록시와 Codex·안티그래비티 회사 설정은 사내 전용 — 사외에서는 프로그램만 설치하고 각자 계정으로 로그인해 사용합니다'; Write-Host '' }
}

# ── 올릴 것이 있는 앱을 **한 번에** 묻는다 ─────────────────────────────────────
# 앱마다 `winget upgrade --id` 를 부르지 않는다 — winget 은 뜰 때마다 원본을 새로 훑어 앱 수만큼 그 값을 낸다.
#   `list --upgrade-available` 은 그 훑기를 한 번에 끝낸다.
# ⚠ **못 읽으면 앱마다 묻는 길로 물러선다.** 이 출력은 표라서 로케일 · 콘솔 너비 · 잘린 Id 에 흔들린다. 못 읽은 것을 「올릴 것
#   없음」으로 읽으면 판이 낡은 채로 초록이 된다 — 그래서 `$upgradable` 의 `$null` 은 「못 쟀다」다.
# ⚠ **winget 이 올리는 갈래는 다 이 목록에 묻는다** — 프로그램 · 고른 데스크탑 앱 · winget CLI. 목록에 없는 Id 를 「올릴 것
#   없음」으로 읽으므로(`Get-Listed`), 여기서 안 물은 갈래는 목록을 받은 판에서 영영 안 올라간다(결정 0145). 벤더 길이 있는 줄도
#   묻는다 — 그 줄은 벤더 판으로 가르고, 그 판을 못 읽은 회차에만 이 답으로 물러서며, 읽은 회차에는 winget 이 더 높은 판을 대나만
#   본다(`Write-WingetAhead`). 제 갱신기 행도 묻는다 — 갱신기 파일이 없는 PC 는 이 답으로 올린다. 올리지 않는 행(`Upgrade = none`)과,
#   제 갱신기를 든 CLI 행(갱신기가 그 명령 자신이라 깔렸으면 늘 있다 · winget 장부는 처음 깐 판에 머문다 — PAISetup #58)은 뺀다.
$upgradable = $null
# CLI 표에서 이번 설치가 깔 줄 — 고른 제품의 CLI 와, 제작자 칸을 켰을 때 그 칸의 스킬이 부르는 도구(`Maker`), 고른 제품이 쓰는
#   꾸러미(`For`), 늘 까는 것(`Always`). 올리기를 묻는 이 덩어리와 「CLI」 걸음이 같은 목록을 쓴다.
$CliPicks = @($Clis | Where-Object { ($PickKeys -contains $_.Key) -or ($_.Maker -and $personalAny) -or $_.Always -or
                                     ($_.For -and @($_.For | Where-Object { $PickKeys -contains $_ }).Count) })
if (-not ($NoUpgrade -or $noWinget)) {
  Say-Busy '프로그램 버전' 'upcheck' @('winget · 한 번에')
  # 시간 울타리를 두른다 — 멎은 winget 하나가 설치를 영구히 세운다(PAISetup #26 과 같은 꼴). 넘기면 목록을 못 받은 것(`$null`)이라 앱마다 묻는다.
  $ulog = [System.IO.Path]::GetTempFileName()
  $urc = Invoke-LoggedCapped 'winget' @('list','--upgrade-available','--accept-source-agreements','--disable-interactivity') $ulog $WingetListCap -Quiet
  $utxt = ''
  if (Test-Path $ulog) { $utxt = (Get-Content $ulog -Raw -Encoding UTF8 -ErrorAction SilentlyContinue) }
  Remove-Item -LiteralPath $ulog, "$ulog.err" -ErrorAction SilentlyContinue
  if ($urc -eq -2) { Add-ProbeOverflow 'winget list --upgrade-available' $WingetListCap }
  if ($urc -eq 0 -and $utxt -and $utxt.Length -gt 40) {
    # 이름 칸은 데스크탑 앱이 시작 메뉴 이름(`App`), winget CLI 가 제 글자(`Label`)다 — 판정은 Id 가 든다.
    $asked = @($Apps) +
             @($DesktopApps | Where-Object { ($PickKeys -contains $_.Key) -and $_.Upgrade.Via -ne 'none' } |
               ForEach-Object { @{ Name = $_.App; Id = $_.Id } }) +
             @($CliPicks | Where-Object { $_.Via -eq 'winget' -and $_.Upgrade.Via -ne 'updater' } |
               ForEach-Object { @{ Name = $_.Label; Id = $_.Id } })
    $hits = @()
    foreach ($a in $asked) {
      if (Test-UpgradeRow $utxt $a) { $hits += $a.Id }
    }
    $upgradable = $hits
    if ($hits.Count) {
      Write-Host ('  업데이트할 프로그램 ' + $hits.Count + '개 — ' + ($hits -join ' · '))
    } else {
      Write-Host '  업데이트할 프로그램 없음 — 버전 확인 완료'
    }
  } else {
    # 까닭을 댄다 — 넘김이면 그 한도를, 졌으면 그 값을. 표를 못 읽은 것과 winget 이 진 것은 다음에 볼 자리가 다르다.
    $uwhy = if ($urc -eq 0) { '목록을 읽지 못해' } else { '`winget list --upgrade-available` 이 ' + (Format-ProbeWhy $urc $WingetListCap) }
    Write-Host "  (업데이트 목록을 한 번에 받지 못함 — $uwhy 프로그램마다 따로 확인합니다)"
  }
}
# 씨앗이 드는 파이썬 패키지의 이름 — 값 파일의 `#pip-packages` 가 든다(무엇을 왜 까나는 「공용 자산」 걸음의 그 칸). 「프로그램」 걸음
#   끝에서 띄우고(`$pipAsked`) 「공용 자산」 걸음이 거둔다 — 둘이 같은 이름을 읽게 여기서 한 번 읽는다.
$pipLine  = Read-Directive $DistEnvFile 'pip-packages'
$pipPkgs  = @(if ($pipLine) { $pipLine -split '[,\s]+' | Where-Object { $_ } })
$pipAsked = $false
# 이번 판에 인스톨러가 새로 깐 데스크탑 앱(`Install-DesktopApp` 이 채운다 · 키는 행의 `App`). 있나는 길마다 묻는 자가 다르고,
#   종료코드를 판정으로 안 쓰는 것은 「프로그램」 걸음과 같은 결이다. 아래 셋은 「데스크탑 앱」 걸음이 채우고 뒤 칸이 읽는다 — 그 걸음이
#   첫 칸 앞에서 멎어도 빈 값으로 선다.
$script:JustInstalledApps = @{}
# ── 이 판에서 **깔거나 이미 서 있던** 데스크탑 앱 — 끝의 「연다」 칸이 이것에 묻는다 (결정 0059) ──
# 자리로 묻지 않는다 — 「언제」가 행에 있어 사내에서도 깔리는 앱이 있고, 자리로 물으면 방금 깐 것을 안 띄운다.
# ⚠ **`JustInstalledApps` 와 다른 자다.** 저쪽은 이번에 깐 것만 들어(인스톨러가 제 손으로 띄웠나를 가른다) 이미 있던 앱은 안 든다.
#   여기는 이 판에서 선 것 전부라야 한다 — 어제 깐 앱도 오늘 띄운다. 키는 `Label`(화면에 쓰는 이름), 값은 표의 행이다.
$script:InstalledAppRows = @{}

# 숨은 자식으로 띄운 행 — 「공용 자산」 걸음의 `finally` 가 표 차례로 거둔다.
$deskBack = @()
# 숨은 자식으로 띄운 CLI 행(`$Clis` 의 `Back`) — 「CLI」 걸음이 띄우고 둘로 갈라 거둔다. 마무리가 쓰는 행(폴더를 PATH 에 심는 `PathDir`)은
#   「Claude 플러그인」 걸음의 `finally` 가, 그 밖은 끝 검증이 처음 쓰므로 「마무리」의 `finally` 가 거둔다 — 오래 걸리는 행이 마무리와 겹친다.
$cliBack     = @()
$cliBackPath = @()
$cliBackLate = @()

# 「준비」 — 값 파일 읽기 · 자리 프로브 · winget 의 판 대조. 「프로그램」 걸음 앞에도 시간이 든다.
Write-Elapsed '준비'

# ══ 걸음 「프로그램」 ═══════════════════════════════════════════════════════════════════════════
#   층 — 기계
#   하는 일 — winget 앱(VS Code · Node · Git · Python · gh) · VC++ 런타임(파이썬이 서는 판) · Node 신뢰 · 씨앗의
#     파이썬 패키지를 백그라운드로 띄우기(거두기는 「공용 자산」)
#   앞에서 받는 것 — 준비의 고른 제품 · 자리 · 올릴 것 목록 · winget 유무 · 파이썬이 필요한 까닭 · 파이썬 패키지 이름(`$pipPkgs`)
#   안 하는 것 — 홈 파일 · 키. 예외 하나 — Node 신뢰가 CA 경로(`NODE_EXTRA_CA_CERTS`)를 사용자 환경에 심는다.
#     뒤의 확장 · CLI 가 그 값을 물고 받으므로 이 걸음에 선다
# 이 판이 그 앱을 안 까는 까닭 — 까는 판이면 빈 글자다. 이 걸음과 끝 검증(안 깐 것은 안 잰다)이 같이 읽는다.
#   VS Code 를 끄면 VS Code 만 안 깐다 — Node 는 CLI 가 타므로 `core` 로 남아 그대로 깔린다. 개발도구를 꺼도 파이썬으로 도는 것(사내 로컬
#   프록시 · 맡기기 래퍼 · 훅 · 손)을 고른 판이면 파이썬만은 깐다(결정 0041 — 까닭은 `$needPythonWhy` 가 든다).
function Get-AppSkip($App) {
  if ($NoVsCode -and $App.Need -eq 'vscode') { return 'VS Code 선택 해제' }
  if ($NoDevTools -and $App.Need -eq 'dev' -and -not ($needPython -and $App.Cmd -eq 'python')) { return '-NoDevTools' }
  return ''
}
if (Test-StepOn 'programs') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'programs'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
foreach ($app in $Apps) {
  $appSkip = Get-AppSkip $app
  if ($appSkip) {
    Write-Host "  $($app.Name) — 건너뜀 ($appSkip)"
    continue
  }
  if ($NoDevTools -and $app.Need -eq 'dev') {
    Write-Host "  $($app.Name) — 개발 도구를 제외했지만 필요해서 설치 ($($needPythonWhy -join ' · '))"
  }
  # 할 일은 한 자리(`Get-InstallAction`)가 가른다. 올리는 길은 `Get-UpgradeRoute` 가 가른다 — 벤더 판을 읽은 줄은 그 판이 최신 판이고,
  #   못 읽은 줄은 맨 앞에서 한 번에 받은 「올릴 것」 목록이(못 받았으면 앱마다 묻는다) 가른다. winget 목록은 남이 옮겨 적는 사본이라 새
  #   판에 늦고, 판 번호와 설치본이 어긋난 채 머물면 같은 판을 회차마다 다시 깐다(claude-config 결정 0179).
  # ⚠ **못 쟀으면 깔지도 올리지도 않는다** — 넘김이나 선 이름의 실패를 「없다」로 읽으면 깔린 것 위에 `winget install` 을 돌린다(결정 0141 ·
  #   0145 · 0151 · PAISetup #37).
  $appRuns = Measure-Runs $app.Cmd $app.Arg
  $before  = if ($appRuns -eq 'yes') { Get-Ver $app.Cmd $app.Arg $app.VerArgs } else { '' }
  $route   = Get-UpgradeRoute $app $appRuns
  $appAct  = Get-InstallAction $appRuns $before $route.Found.Ver $route.Listed $true $route.Off
  if ($appAct -eq 'hold') {
    Add-UnmeasuredStep $app.Name "$($app.Cmd) $($app.Arg)" '설치도 업데이트도 하지 않음' '' "winget install --id $($app.Id) --force"
    continue
  }
  if ($appAct -eq 'present') { Write-Host "  $($app.Name) — 설치되어 있음 $(Format-VerPart $before)"; continue }
  if ($appAct -eq 'latest')  { Write-Host "  $($app.Name) — 최신 버전 $(Format-VerPart $before)"; Write-WingetAhead $app.Name $route; continue }
  # 기계 범위 행 — 승격이 이 판에 안 서면 걸지 않는다(사람을 기다리며 서지 않게 · 회차마다 지지 않게 · 결정 0146 과 같은 문)
  if ($app.Scope -eq 'machine' -and -not $noWinget -and -not (Test-ElevationDoor $app.Name $appAct (Test-Attended) ($appAct -eq 'install'))) { continue }
  if ($appAct -eq 'upgrade' -or $appAct -eq 'upcheck') {
    [void](Invoke-RowUpgrade $app.Name $app $route $appAct 'winget' @("지금 $before"))
    Update-RuntimePath
    Write-UpgradeResult $app.Name $before (Get-Ver $app.Cmd $app.Arg $app.VerArgs)
    continue
  }
  if ($appAct -ne 'install') { continue }

  # 벤더 길이 있으면 거기서 먼저 깐다 — 늘 최신이다. 판을 못 읽었거나 받기 · 울타리 · 설치본이 지면 winget 으로 간다.
  $rc = $null
  $via = 'winget'
  $log = $null
  $vw = Get-VendorWay $app $appRuns
  if ($vw) {
    $found = Get-VendorLatest $vw
    if (-not $found.Url) { Write-Host '      · 공식 버전을 확인하지 못함 — winget 으로 설치' -ForegroundColor Yellow }
    elseif ((Invoke-VendorWay $app.Name $app $vw $found 'install').Rc -eq 0) { $rc = 0; $via = '공식 설치 파일' }
  }
  if ($null -eq $rc) {
    if ($noWinget) {
      Write-Host "  ! $($app.Name) — 설치되어 있지 않은데 winget 이 없어 설치할 수 없음" -ForegroundColor Red
      $Fails.Add("$($app.Name) (winget 없음)")
      continue
    }

    # 받는 몇 분 동안은 화면이 조용하다 — winget 의 줄은 경보 말고는 화면에 안 올린다(`Show-ChildLine`). 그 침묵이 멎은 것과
    #   구분이 안 돼, 조용할 수 있다고 미리 말한다.
    Say-Busy $app.Name 'install' @('winget', '몇 분간 출력이 없을 수 있음')
    $log = [System.IO.Path]::GetTempFileName()
    # ⚠ **종료코드를 안 버린다.** 판정은 프로브가 들지만(winget 은 「올릴 것 없음」에도 0 이 아닌 값을 낸다), 프로브가 끝내 못 잡았을
    #   때 「깔렸는데 이 창이 못 잡는다」와 「진짜 못 깔았다」를 가르는 자가 이것뿐이다.
    $rc = Invoke-Logged 'winget' (@('install','--id',$app.Id) + $WG) $log
  }
  Update-RuntimePath
  # 한 번 재고 포기하지 않는다 — winget 이 일을 떼어 놓고 먼저 돌아오는 자리가 있어, 곧바로 물으면 아직 안 선 것을 「실패」로
  #   찍는다. 이미 선 기계는 첫 물음에 서므로 느려지지 않는다. 기다리는 동안 배선을 다시 태운다 — 그 폴더는 설치가 끝나면서 생긴다.
  # ⚠ **끝 시각으로 센다 — 묻는 횟수로 세지 않는다.** 한 번 묻는 데 울타리(`$ProbeCap`)까지 걸릴 수 있어, 횟수로 세면
  #   기다림이 그 곱으로 는다. 끝 시각을 넘긴 뒤에는 더 묻지 않으므로 넘는 몫은 한 번의 물음뿐이다(결정 0141).
  #   10초는 즉답하는 물음을 0.75초 틈으로 여남은 번 되풀이할 길이다 — 먼저 돌아온 설치가 서기를 기다리는 「몇 초」다.
  $ok = $false
  $waitEnd = (Get-Date).AddSeconds(10)
  while ($true) {
    if (Test-Runs $app.Cmd $app.Arg) { $ok = $true; break }
    if ((Get-Date) -ge $waitEnd) { break }
    Start-Sleep -Milliseconds 750
    Update-RuntimePath
  }
  if ($ok) {
    Write-Host "  $($app.Name) — 설치 완료" -ForegroundColor Green
  } elseif ($rc -eq 0) {
    # 거짓 빨강을 덜되 초록으로 넘기지는 않는다 — winget 이 성공이라 했는데 이 창이 못 잡는 것은 흔히 PATH 가 새 프로세스부터
    #   서기 때문이다. 못 잡은 것은 남기고 사유만 바꾼다 — 「설치 실패」로 적으면 멀쩡히 깔린 것을 찾아 헤맨다.
    Write-Host "  ! $($app.Name) — 설치는 끝났지만 ($via) 이 창에서는 찾을 수 없음 (새 창에서는 찾을 수 있음)" -ForegroundColor Yellow
    $Fails.Add("$($app.Name) (설치됐지만 이 창에서 찾을 수 없음 — 새 창에서 확인)")
  } else {
    Write-Host "  ! $($app.Name) 설치 실패 (winget 종료 코드 $rc) — 마지막 출력:" -ForegroundColor Red
    Show-Log $log 5
    $Fails.Add("$($app.Name) 설치")
  }
  if ($log) { Remove-Item $log -ErrorAction SilentlyContinue }
}

# ── GitHub 로그인 창을 앞당겨 띄운다 — gh 가 선 바로 뒤, 숨은 자식에 (PAISetup #35 A) ─────────────────────
# 코드 창은 사람을 기다리는 동안 제 프로세스를 세운다(`ShowDialog()`). 「설정 저장소」 걸음에서 이 프로세스로 열면 그 사이 설치가 멎으므로,
#   이 몸통을 `-GhLoginOnly` 로 다시 띄워 그 안에서 열고 설치는 잇는다. 답은 「설정 저장소」 걸음의 로그인 칸이 받는다.
# gh 는 위 `$Apps` 의 마지막 줄이라 이보다 앞은 없고, 뒤로 남은 걸음(VC++ · 확장 · 데스크탑 앱 · CLI …)이 창의 한도를 덮는다.
# 띄우는 조건은 그 칸과 같다 — `#config-repo` 에 GitHub 주소가 있고(`$configRepoOnGitHub`) · git 이 닿고 · 개발 도구를 켰고 · 창을
#   띄울 판(`Get-GhLoginGo`)일 때. 안 띄운 판은 그 칸이 제 자리에서 다시 잰다.
$script:GhLoginChild = $null
$ghEarlyGo = if ($configRepoOnGitHub -and -not $NoDevTools -and (Test-Runs 'git' '--version')) { Get-GhLoginGo } else { '' }
if ($GhLoginOpens -contains $ghEarlyGo) {
  $script:GhLoginChild = Start-GhLoginChild $MyInvocation.MyCommand.Path
  if ($script:GhLoginChild.Proc) {
    if ($ghEarlyGo -eq 'rescope') { Write-Host "  $GhRescopeWhy" -ForegroundColor Yellow }
    Write-Host "  GitHub 로그인 — 창을 열었습니다 · 코드는 팝업에 표시 (최대 ${GhLoginWait}초) · 설치는 계속 진행됩니다" -ForegroundColor Yellow
  }
}

# ── VC++ 런타임 — 파이썬이 서는 판이면 그 C++ 확장이 싣는 런타임을 `$VcRuntimeMin` 이상으로 세운다 (claude-config 결정 0146) ──
# 파이썬 칸과 같은 문이다 — 개발도구를 끄고 파이썬이 필요한 까닭도 없는 판에는 이 런타임을 실을 것이 없고, 기계 범위 설치라 관리자
#   승격이 드는 걸음을 괜히 걸지 않는다. 끝 검증의 그 줄도 이 값을 읽는다.
# 승인 창을 눌러 줄 사람이 있나는 기계 범위 행들과 같은 자(`Test-Attended`)가 가른다.
$wantVcRuntime = [bool](-not $NoDevTools -or $needPython)
if ($wantVcRuntime) {
  Install-VcRuntime (Test-Attended)
}

# ── Node 신뢰 배선 — **「VS Code 확장」 걸음보다 앞이다** ─────────────────────────────────
# 뒤의 두 걸음(「VS Code 확장」 · 「CLI」)이 둘 다 Node 로 내려받는다 — 뒤에 두면 이미 진 뒤에 신뢰를 잇는다.
# ⚠ **`-NoUpgrade` 로 안 건너뛴다.** 이것은 올리는 일이 아니라 서게 하는 일이고, 비영속 VDI 는 로그인마다 사용자 환경변수가 새로
#   나서 매번 다시 심어야 한다.
Write-Host ''
Write-Host '  Node 신뢰 배선' -ForegroundColor Cyan
Wire-NodeTrust

# ── 씨앗이 드는 파이썬 패키지를 백그라운드로 띄운다 — **파이썬이 선 바로 뒤다** (PAISetup #69) ──────────────────────
# 거두기는 「공용 자산」 걸음이 한다 — 그 사이 「VS Code 확장」 ~ 「Claude 홈 설정」 걸음이 겹쳐 돌고, 그 걸음들이 부르는 파이썬(로컬 프록시 ·
#   Codex 설정 병합 · 샌드박스 키 재기)은 표준 라이브러리만 읽어 까는 중인 패키지를 안 건드린다. 이 걸음이 여기 오기 전에 멎었으면 그 걸음이 제 자리에서
#   띄우고 거둔다.
if ($pipPkgs) {
  Write-Host ''
  Start-PipPackages $pipPkgs
  $pipAsked = $true
}

} catch { Write-StepFault $_ }
Exit-Step 'programs'
}  # 걸음 문 「programs」

# ══ 걸음 「VS Code 확장」 ═══════════════════════════════════════════════════════════════════════
#   층 — 기계
#   하는 일 — 깔린 확장을 한 번에 올리고, 고른 제품의 빠진 확장을 까는 부름을 백그라운드로 띄운다
#   앞에서 받는 것 — 「프로그램」의 VS Code(`code`) · Node 신뢰
#   안 하는 것 — 사용자 환경 · 홈 · 빠진 확장을 깔았나 재기(「공용 자산」 걸음 끝의 `Complete-Extension` 이 거두며 잰다)
# 확장만으로는 안 돈다 — 확장은 Claude Code CLI 를 자식으로 부른다. 그래서 「CLI」 걸음이 붙어 있고, 둘 중 하나만 서면 VS Code 는
#   열리는데 아무 일도 안 일어난다.
# `code` 를 띄우는 횟수가 곧 시간이다 — 한 번 뜰 때마다 노드 프로세스가 서고 마켓플레이스에 한 번 묻는다(VDI 에서 몇 초씩). 그래서
#   판 번호는 한 번 읽고, 깔린 것은 `--update-extensions` 한 번으로 올리고, 다시 한 번 읽어 앞뒤로 「올렸다 · 최신」을 가른다. 빠진
#   확장도 `code` 한 번에 넘기고 목록 한 번으로 잰다(`Install-Extension` · `Complete-Extension`).
# 올리기는 앞에서, 빠진 것 깔기는 그 뒤 백그라운드다 — 두 `code` 부름이 같은 확장 폴더를 동시에 쓰지 않게 차례를 둔다. 깔기는 맨바닥
#   VDI 에서 수 분이 들어(PAISetup #69) 뒤 걸음과 겹쳐 돌린다.
# `--update-extensions` 는 깔린 확장 전부를 올린다 — 우리 것만 고르는 스위치가 없다. VS Code 가 스스로 하는 자동 갱신과 같은 일이다.

if (Test-StepOn 'extensions') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'extensions'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# 확장 갱신 한 호출에 두르는 울타리 — 초. **갱신은 곁일이라 포기할 수 있다**(까닭은 아래 호출 자리).
# 평소 1~14초지만 밀린 회차는 수백 초를 써 정상이 꽤 느릴 수 있는 자리다 — 넉넉히 두되 부르는 쪽 울타리(10분)를 혼자 다 먹지
#   못하게 그 절반 아래로 둔다.
$ExtUpdateCap  = 240
# 이보다 오래 걸렸으면 걸린 시간을 적는다 — 평소치를 넘은 회차만 기록에 남게.
$ExtUpdateSlow = 30
# 고른 제품의 확장만 든다 — 목록이 진본이고 고르는 축은 `$Products` 다. 행의 `When='offsite'` 는 사외에서만이다(제품 표와 같은 자).
$ExtPicks = @($Extensions | Where-Object { $PickKeys -contains $_.Key -and (Test-ProductHere $_ (-not $inside)) })
# 할 일은 확장마다 `Get-InstallAction` 이 가른다 — 깔렸나는 `code --list-extensions` 가 재고, 최신 판은 묻지 않는다(마켓플레이스 판을
#   따로 물을 손이 없다). 그래서 깔린 확장은 `upcheck` 이고, 그 묻기는 아래 한 호출(`--update-extensions`)이 한꺼번에 한다.
# ⚠ **`code` 를 못 쟀으면 확장도 못 잰 것이다** — 「안 선다」로 읽어 빨갛게 끝내지 않고 확장마다 안 한 걸음으로 남긴다(결정 0141 · 0145).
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
    $extActs[$x.Id] = Get-InstallAction $xHas $xVer '' $null $true ([bool]$NoUpgrade)
  }
  $extAfter  = $extBefore
  $extHave   = @($ExtPicks | Where-Object { $extActs[$_.Id] -eq 'upcheck' })
  if ($extHave.Count -gt 0) {
    Say-Busy "설치된 확장 $($extHave.Count)개" 'upcheck' @('code')
    $xl = [IO.Path]::GetTempFileName()
    $t0 = Get-Date
    $rc = Invoke-LoggedCapped 'code' @('--update-extensions') $xl $ExtUpdateCap ${function:Show-ExtProgress}
    $took = [int]((Get-Date) - $t0).TotalSeconds
    Remove-Item $xl, "$xl.err" -ErrorAction SilentlyContinue
    # 넘긴 것은 실패가 아니다 — 확장은 이미 깔려 있어 본일(세우기)이 안 깨지고, 못 올린 판은 VS Code 가 제 자동 갱신으로 올린다.
    #   그래서 `$Fails` 에 안 넣고 말만 하고 간다.
    if ($rc -eq -2) {
      Write-Host "  ! 확장 업데이트가 ${ExtUpdateCap}초를 넘겨 중지함 — 설치된 버전 그대로 진행 (VS Code 가 직접 업데이트합니다)" -ForegroundColor Yellow
    }
    # 걸린 시간을 적는다 — 이 호출은 확장별 소요를 안 뱉어, 느렸을 때 뒤에 남는 자리가 이것뿐이다. 걸음 전체를 재는
    #   `Write-Elapsed` 로는 이 호출 몫이 안 갈린다.
    elseif ($took -ge $ExtUpdateSlow) {
      Write-Host "  (확장 업데이트에 ${took}초 걸림 — 밀린 업데이트가 많았음)" -ForegroundColor DarkGray
    }
    $extAfter = (Get-ExtVersions).Vers
  }
  if (-not $ExtPicks) { Write-Host '  선택한 제품이 없어 확장을 설치하지 않음' }
  Install-Extension $ExtPicks $extActs $extBefore $extAfter $extProbe $extRead.Why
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

} catch { Write-StepFault $_ }
Exit-Step 'extensions'
}  # 걸음 문 「extensions」

# ══ 걸음 「데스크탑 앱」 ════════════════════════════════════════════════════════════════════════
#   층 — 기계
#   하는 일 — Codex 데스크탑의 샌드박스 키를 두고, 고른 제품의 데스크탑 앱을 깔거나 올린다. 사람이 누를 창으로 넘어갈 수 있는
#     앱(행의 `Front`)은 이 창에서 깔고, 나머지는 숨은 자식(`-RowOnly`)으로 동시에 띄워 이 걸음 끝에서 표 차례로 거둔다
#   앞에서 받는 것 — 준비의 고른 제품 · 자리 · 올릴 것 목록(`$upgradable`) · winget 유무
#   안 하는 것 — 앱 띄우기(「마무리」의 「연다」 칸) · 데스크탑의 권한 · 프로젝트 심기(「설정 저장소」 걸음)
# 「VS Code 확장」 걸음 뒤에 선다 — 그 걸음이 백그라운드로 띄운 확장 묶음과 「프로그램」 걸음이 띄운 파이썬 패키지가 이 걸음과 겹쳐 돈다.
# 숨은 자식은 이 걸음 안에서 다 거둔다 — 뒤 걸음에 앱을 읽는 자리가 있다(「설정 저장소」의 심기가 데스크탑 상태를 심고, 「마무리」의
#   「연다」 칸이 깐 목록에 묻는다). 자식과 이 창이 같이 부르는 winget 은 빗장 하나로 한 번에 하나다(`Enter-WingetLock`).

# ── 데스크탑 앱 설치 — **켤지는 값 파일이, 언제는 행이, 무엇을은 제품 칸이 정한다** ──────
# 「사내에 쓸모가 없다」는 앱마다 다르다(결정 0059). 게이트웨이를 물리는 `ANTHROPIC_BASE_URL` 은 Claude Code CLI 만 읽고 앱에는
#   그 스위치가 없어, 게이트웨이를 물어야 쓸모가 있는 앱(Claude · Codex · Antigravity — 결정 0045)은 사내에서 깔려도 막힌 제 본사로
#   나가려 한다. 게이트웨이를 안 타는 앱은 제 인증으로 붙어 사내에서도 선다. 그래서 그 판정을 행(`$DesktopApps` 의 `When`)이 들고,
#   안 적은 행은 `offsite` 다.
# `#desktop-app` 은 전체 스위치다 — 없으면 아무것도 안 깐다. 이 줄이 드는 것은 「언제」뿐이고 무엇을 깔지는 제품 칸(`$PickKeys`)이
#   든다. `:` 뒤 목록을 든 값 파일은 말하고 지나간다 — 조용히 무시하면 고친 사람이 제 줄이 죽은 줄 모른다.
#
#       #desktop-app = offsite   행마다 갈린다 — offsite 행은 사외에서만, any 행은 늘
#       #desktop-app = yes       행의 `When` 도 안 보고 켠 제품 전부 — 사람이 「자리 안 가리고 깔아라」를 명시한 자리다
#
# GUI 앱이라 PATH 로 못 잰다 — `--version` 을 부를 이름이 안 생긴다. winget 갈래는 winget 의 목록에, 제 설치본 갈래는 시작 메뉴에
#   묻는다. 짝으로 딸린 런타임은 그 둘로도 못 재 레지스트리가 든다(`Test-WebView2`).

if (Test-StepOn 'desktop') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'desktop'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# 짐의 `#desktop-app` 을 읽는다(`Read-DesktopAppSwitch` — `-Describe` 의 `app|` 줄도 같은 손을 지난다). `:` 뒤 목록은 위 머리말대로
#   말하고 지나간다.
$wantApp   = Read-Directive $DistEnvFile 'desktop-app'
$appSwitch = Read-DesktopAppSwitch $wantApp
$appWhen   = $appSwitch.When
if ($appSwitch.Extra) {
  Write-Host ''
  Write-Host ('  ! #desktop-app 의 : 뒤 목록은 더 이상 쓰지 않음 — 설치할 항목은 제품 선택으로 정합니다 (지정한 값: {0})' -f
              $appSwitch.Extra) -ForegroundColor Yellow
}
$appPicks = @($DesktopApps | Where-Object { $PickKeys -contains $_.Key })

# ── Codex 데스크탑의 샌드박스 키 — 데스크탑을 깔기 **앞에** `config.toml` 에 `[windows]` 의 `sandbox` 를 둔다 (claude-config 결정 0127) ──
# 데스크탑의 앱 서버는 뜰 때 이 키를 한 번 읽어 샌드박스 판을 굳힌다. 키 없이 뜨면 앱은 샌드박스 「첫 설정」 길을 타고, 그 길 끝에서
#   새 대화의 기본 권한을 「승인 요청」(`auto`)으로 덮어 설치가 심는 「나 대신 승인」이 사라진다. 키가 있으면 「업데이트」 길이라 권한을
#   안 쓴다(배너를 누르고 관리자 승인 한 번은 같다). 데스크탑은 깔리자마자 스스로 떠 그 서버를 세우므로 설치 앞이다.
# 값은 `elevated` — 앱이 고르는 기본이고 사외에서 선다. `unelevated` 는 승인 창이 없는 대신 샌드박스가 약하다. 사내 값은 이 칸이 아니라
#   회사 틀의 `[windows]` 가 든다(`unelevated` — 사내는 데스크탑을 안 깔아 이 손이 안 돌고, `elevated` 는 회사 로그온 정책에 막힌다 · 결정 0127).
# 사람의 것을 지킨다 — 파일이 없으면 그 두 줄로 짓고, `windows.sandbox` 가 이미 서 있으면 둔다(TOML 처럼 대소문자를 가린다). `[windows]` 가
#   있는데 `sandbox` 가 없거나, 파일을 못 읽거나(깨진 TOML · 파이썬 3.11 이상이 안 선다), 파일이 링크이거나, `CODEX_HOME` 이 다른 자리를
#   가리키면(앱이 그 자리의 설정을 읽는다) 안 건드린다. 그 밖은 원래 바이트 뒤에 그 표를 붙이되, 붙인 글을 임시 파일에서 TOML 로 읽어 원래
#   키가 뜻 그대로이고 더해진 것이 그 표 하나일 때만, 그 사이 원래 파일이 안 바뀌었을 때만 곁 사본을 두고 갈아 끼운다.
# ⚠ 점 키(`windows.sandbox = …`)로 쓰지 않고 파일 머리에 얹지도 않는다 — 회사 틀과 사람이 쓰는 꼴이 `[windows]` 표라 한 파일에 두 꼴이
#   서면 TOML 이 설정째 거절하고, 표 머리를 앞에 얹으면 그 뒤의 맨 위 키가 그 표로 들어간다.
# 짓기 · 붙이기는 갈아 끼우는 손(`Write-FileSafely`)이 든다 — 곁 사본 · 다시 견주기 · 진 판의 되돌리기는 그 손의 머리가 든다.
# 내는 것 — @{ Did = made · added · kept · raced(쓴 뒤 다른 프로그램이 고쳤다 — 그 글을 둔다) · left(안 건드렸다) · unmeasured(파이썬
#   물음이 울타리를 넘겼다 — 안 건드렸다); Have = kept 의 그 값; Why = left · raced · unmeasured 의 까닭; Probe = unmeasured 의 물음 }.
#   화면 줄은 부르는 쪽이 든다 — 못 지운 임시 사본(원래 설정을 그대로 든다) 줄만 갈아 끼우는 손이 낸다. 무엇을 심었나의 장부는 「도구별 홈」의
#   「Codex 데스크탑의 샌드박스 키의 장부」 칸이 이 결과(`$sbx`)로 맞춘다.
$CodexSandboxMode = 'elevated'
function Set-CodexSandboxKey([string]$Path) {
  $utf8 = New-Object Text.UTF8Encoding($false)
  $block = "[windows]`nsandbox = `"$CodexSandboxMode`"`n"
  if ($env:CODEX_HOME) {
    $there = try { [IO.Path]::GetFullPath($env:CODEX_HOME).TrimEnd('\') } catch { $env:CODEX_HOME }
    if ($there -ne [IO.Path]::GetFullPath((Split-Path $Path -Parent)).TrimEnd('\')) {
      return @{ Did = 'left'; Why = "CODEX_HOME($env:CODEX_HOME) 이 설정되어 있어 앱은 그 위치의 설정을 읽음" }
    }
  }
  # 링크는 짓기 앞에서 가린다 — 끊긴 링크는 「없는 파일」로 읽혀 짓기가 링크 너머에 쓴다
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    return @{ Did = 'left'; Why = '설정 파일이 링크임 — 덮어쓰면 링크가 끊어짐' }
  }
  if (-not (Test-Path -LiteralPath $Path)) {
    $w = Write-FileSafely $Path ($utf8.GetBytes($block)) $null
    if ($w.Did -ceq 'written') { return @{ Did = 'made' } }
    if ($w.Did -ceq 'overrun') { return @{ Did = 'left'; Why = '지은 파일을 되읽으니 그 두 줄이 아니다' } }
    return @{ Did = 'left'; Why = $w.Why }
  }
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return @{ Did = 'left'; Why = '그 자리가 파일이 아니다' } }
  $timed = $script:ProbeTimedOut.Count
  $now = Read-TomlTopKeys $Path @('windows')
  if ($null -eq $now) {
    if ($script:ProbeTimedOut.Count -gt $timed) { return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
    return @{ Did = 'left'; Why = 'TOML 로 읽지 못함 (파일이 깨졌거나 Python 3.11 이상이 실행되지 않음)' }
  }
  $w = $now.PSObject.Properties['windows']
  if ($w) {
    if ($w.Value -is [System.Management.Automation.PSCustomObject] -and @($w.Value.PSObject.Properties | Where-Object { $_.Name -ceq 'sandbox' }).Count) {
      return @{ Did = 'kept'; Have = "windows.sandbox = $($w.Value.sandbox | ConvertTo-Json -Compress)" }
    }
    return @{ Did = 'left'; Why = $(if ($w.Value -is [System.Management.Automation.PSCustomObject]) { '[windows] 표에 sandbox 가 없음' } else { 'windows 가 표가 아님' }) }
  }
  $old = [IO.File]::ReadAllBytes($Path)
  $nl = if ($utf8.GetString($old).Contains("`r`n")) { "`r`n" } else { "`n" }
  $lead = if (-not $old.Length) { '' } elseif ($old[-1] -eq 10) { $nl } else { $nl + $nl }
  $new = [byte[]]($old + $utf8.GetBytes($lead + $block.Replace("`n", $nl)))
  # 붙인 글의 뜻 — 원래 표에서 `windows` 하나만 늘었나. 큰따옴표 없이 적는다(5.1 이 네이티브 인자 안의 큰따옴표를 깨뜨린다).
  $same = "import sys,tomllib;a=tomllib.load(open(sys.argv[1],'rb'));b=tomllib.load(open(sys.argv[2],'rb'));w=b.pop('windows',None);sys.exit(0 if a==b and w=={'sandbox':sys.argv[3]} else 3)"
  # 붙인 글은 곁의 임시 파일에 먼저 써 뜻을 잰 뒤에만 갈아 끼운다(`Write-FileSafely` — 끼우기 바로 앞에 원래 바이트와 다시 견주고, 지면
  #   원래 파일로 되돌린다). 쓰다 져도 원래 파일이 반쯤 잘린 채 남지 않는다.
  $probe = "$Path.paisetup-$([guid]::NewGuid().ToString('N').Substring(0, 8)).probe"
  $tl = [IO.Path]::GetTempFileName()
  try {
    [IO.File]::WriteAllBytes($probe, $new)
    # `-I` — 작업 폴더의 같은 이름 모듈(`tomllib.py` · `json.py`)을 안 집는다
    $rc = Invoke-LoggedCapped 'python' @('-I', '-X', 'utf8', '-c', $same, $Path, $probe, $CodexSandboxMode) $tl $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow $TomlReadProbe $ProbeCap; return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
    if ($rc -ne 0) { return @{ Did = 'left'; Why = "덧붙인 결과를 다시 읽으니 의도와 다름 (python $rc)" } }
  } finally {
    Remove-Item -LiteralPath $tl, "$tl.err", $probe -ErrorAction SilentlyContinue
  }
  # 재는 사이 다른 프로그램(Codex CLI · 확장)이 고쳤으면 안 끼우고(left), 끼운 뒤 되읽은 글이 다르면 그 글을 둔다(raced)
  $w = Write-FileSafely $Path $new $old
  if ($w.Did -ceq 'written') { return @{ Did = 'added' } }
  if ($w.Did -ceq 'overrun') { return @{ Did = 'raced'; Why = $w.Why } }
  return @{ Did = 'left'; Why = $w.Why }
}

# ── 자리 판정 — **행마다 묻는다** (PAISetup #16 · 결정 0059) ──────────────────────────────────
# 스위치의 두 값은 위 「데스크탑 앱 설치」 머리말이 든다. 안 깐 까닭을 행마다 댄다 — 같은 판에서 어떤 행은 깔리고 어떤 행은
#   안 깔려, 안 깔린 줄이 침묵하면 고른 사람이 제 선택이 죽은 줄 모른다. 안 깔 행은 깔 행보다 먼저 표 차례로 말한다.
# 행이 「언제」를 안 적으면 `offsite` 다 — 그 자는 `Test-DesktopAppHere` 하나가 든다(설치 창의 안내 줄도 그 답으로 선다).
if ($appWhen -eq 'yes' -or $appWhen -eq 'offsite') {
  # 빈 목록도 말한다 — 제품을 하나도 안 켠 판이 한 줄도 없이 지나가지 않게.
  if (-not $appPicks) {
    Write-Host ''
    Write-Host '  데스크탑 앱 — 선택한 제품이 없어 설치하지 않음'
  }
  $deskHere = @($appPicks | Where-Object { Test-DesktopAppHere $_ $appWhen $offsite })
  foreach ($da in @($appPicks | Where-Object { $deskHere -notcontains $_ })) {
    Write-Host ''
    Write-Host "  $($da.Label)" -ForegroundColor Cyan
    # 자리는 둘뿐이라(「준비」의 「자리」 칸) 안 깐 까닭은 사내 하나다.
    Write-Host '      · 건너뜀 (사내에서는 게이트웨이로 연결할 수 없음)'
  }
  # Codex 는 데스크탑의 앱 서버가 처음 뜨기 전에 샌드박스 키가 서야 한다(위 `Set-CodexSandboxKey`) — 어느 앱이든 띄우기 앞이다
  if (@($deskHere | Where-Object { $_.Key -eq 'codex' }).Count) {
    $sbx = Set-CodexSandboxKey $CodexCfg
    $sbxName = 'Codex 데스크탑 · 샌드박스 키'
    switch ($sbx.Did) {
      'made'       { Write-Host "  $sbxName — 데스크탑 설치 전에 만듦 ([windows] sandbox = `"$CodexSandboxMode`")" -ForegroundColor Green }
      'added'      { Write-Host "  $sbxName — 데스크탑 설치 전에 설정 끝에 추가함 ([windows] sandbox = `"$CodexSandboxMode`")" -ForegroundColor Green }
      'kept'       { Write-Host "  $sbxName — 이미 설정됨 ($($sbx.Have))" }
      'raced'      { Write-Host "  ! $sbxName — 설정 끝에 추가했지만 $($sbx.Why) · 현재 내용 유지 ($CodexCfg)" -ForegroundColor Yellow }
      'unmeasured' { Add-UnmeasuredStep $sbxName $sbx.Probe '저장도 건너뛰기도 하지 않음' $sbx.Why }
      default {
        Write-Host "  ! $sbxName — $($sbx.Why) · 변경하지 않음 ($CodexCfg) — 앱의 샌드박스 초기 설정이 새 대화 권한을 「승인 요청」으로 덮어쓸 수 있음" -ForegroundColor Yellow
      }
    }
  }
  # 누구를 이 창에서, 누구를 숨은 자식으로 — 행의 `Front` · MSI 길 · 안 선 짝이 가른다. MSI 는 윈도우가 PC 에서 한 번에 하나만 돌려, 그
  #   길을 든 행은 다른 설치와 겹치지 않게 이 창에서 깐다. 짝(`Requires`)이 안 선 행도 이 창에서 깐다 — 짝을 기계 범위로 깔 때 관리자
  #   승인 창이 뜰 수 있어, 그 안내 줄이 창과 같이 서야 한다(`Measure-Require`). 이 창에서 깔 행이 없으면 첫 행을 이 창에서 깐다 — 겹칠
  #   것 없이 자식을 띄우면 띄우는 값만 든다.
  # ⚠ **자식은 이 설치기(`install.ps1`)를 다시 띄운 것이다** — 이 흐름을 다른 스크립트가 떼어 돌리면(`$PSCommandPath` 가 그 스크립트다)
  #   자식이 그 스크립트를 띄워 그 흐름을 되풀이한다. 그 판은 자식 없이 다 이 창에서 깐다.
  $deskBack  = @(if ([IO.Path]::GetFileName("$PSCommandPath") -ieq 'install.ps1') {
    $deskHere | Where-Object { -not $_.Front -and -not @(Get-RowWays $_ | Where-Object { $_.Msi }).Count -and
                               -not @(@($_.Requires) | Where-Object { $_ -and -not (Measure-Require $_).Ver }).Count } })
  $deskFront = @($deskHere | Where-Object { $deskBack -notcontains $_ })
  if (-not $deskFront.Count -and $deskBack.Count) { $deskFront = @($deskBack[0]); $deskBack = @($deskBack | Select-Object -Skip 1) }
  if ($deskBack.Count) {
    Write-Host ''
    foreach ($da in $deskBack) { Start-RowChild 'desktop' $da $PSCommandPath }
    Say-Busy (@($deskBack | ForEach-Object { $_.Label }) -join ' · ') 'background' @(
      "$(@($deskFront | ForEach-Object { $_.Label }) -join ' · ') 설치와 함께 진행", '결과는 「공용 자산」 단계 끝에 표시')
  }
  foreach ($da in $deskFront) {
    # 앱마다 받기 · 설치 · 올리기를 한 판으로 재 세부 기록에 남긴다(`Add-RunSpan` — 화면에는 안 찍는다). 숨은 자식은 같은 줄을 제 판에서
    #   남긴다(`Invoke-RowChild`) — 벤더 설치본은 `Add-RunDetail` 밖이라 이 줄이 없으면 앱마다의 몫이 안 갈린다(PAISetup #69).
    $daSw = [Diagnostics.Stopwatch]::StartNew()
    try { Install-DesktopApp $da }
    finally { try { Add-RunSpan "데스크탑 앱 — $($da.Label)" '받기 · 설치 · 올리기 한 판' $daSw.Elapsed.TotalSeconds } catch { } }
  }
}

} catch { Write-StepFault $_ }
Exit-Step 'desktop'
}  # 걸음 문 「desktop」

# ══ 걸음 「CLI」 ═══════════════════════════════════════════════════════════════════════════════
#   층 — 기계
#   하는 일 — 고른 제품의 CLI(npm · winget) · 사외 로그인 안내. 표에서 `Back` 을 든 winget CLI 는 숨은 자식으로 띄우고 폴더를 심는 행은
#     「Claude 플러그인」 걸음 끝에서, 그 밖은 「마무리」 끝에서 거둔다
#   앞에서 받는 것 — 「프로그램」의 Node · Node 신뢰
#   안 하는 것 — 사용자 환경변수. 맡기기 값은 「키와 값」이 심는다. 자리를 안 가리고 깔며, 회사 키로 물리나는 「회사 키의 다른
#     이름 둘」 · 「Codex · 안티그래비티 설정」 칸이 가른다

if (Test-StepOn 'cli') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'cli'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
if (-not $CliPicks) { Write-Host '  선택한 제품이 없어 CLI 를 설치하지 않음' }
$wingetCliPicks = @($CliPicks | Where-Object { $_.Via -eq 'winget' })
# 뒤로 보낼 행은 이 걸음 맨 앞에서 띄운다 — 아래 npm · 다른 winget CLI 와도 겹친다(winget 부름끼리는 winget 빗장이 차례를 세운다).
#   이 흐름을 다른 스크립트가 떼어 돌리면 자식이 그 스크립트를 띄우므로 다 이 창에서 깐다(「데스크탑 앱」 걸음의 같은 가름).
$cliBack = @(if ([IO.Path]::GetFileName("$PSCommandPath") -ieq 'install.ps1') { $wingetCliPicks | Where-Object { $_.Back } })
$cliBackPath = @($cliBack | Where-Object { $_.PathDir })
$cliBackLate = @($cliBack | Where-Object { -not $_.PathDir })
if ($cliBack.Count) {
  foreach ($c in $cliBack) { Start-RowChild 'cli' $c $PSCommandPath }
  # 기계 범위 행이 뒤로 갔고, 이 PC 가 승격을 묻지 않고 올리지 못하는데(무인으로 넘기면 `go` 가 아니다) 누를 사람이 있는 판이면 승인
  #   창이 다른 걸음 사이에 뜬다 — 그 창이 무엇인지 여기서 미리 말한다. 묻지 않고 오르는 PC 와 사람이 없는 판(자식이 노란 줄로 미룬다)은
  #   안 말한다.
  $uacAsk = (Test-Attended) -and (Get-ElevationGo (Read-ElevationState) $false) -ne 'go'
  foreach ($grp in @(@{ Rows = $cliBackPath; Where = '「Claude 플러그인」 단계 끝' }, @{ Rows = $cliBackLate; Where = '검증 앞' })) {
    if (-not $grp.Rows.Count) { continue }
    $uacNote = if ($uacAsk -and @($grp.Rows | Where-Object { $_.Scope -eq 'machine' }).Count) { '관리자 승인 창이 뜨면 승인' } else { '' }
    Say-Busy (@($grp.Rows | ForEach-Object { $_.Label }) -join ' · ') 'background' @($uacNote, "결과는 $($grp.Where)에 표시")
  }
}
# npm CLI 는 함께 넘긴다 — 할 일이 같은 것끼리 npm 한 번에 깐다(`Install-NpmCli` · PAISetup #35 C). winget CLI 는 하나씩이다.
$npmCliPicks = @($CliPicks | Where-Object { $_.Via -ne 'winget' })
if ($npmCliPicks.Count) { Install-NpmCli $npmCliPicks }
# 저장소 밖의 스크립트가 `require` 로 부르는 꾸러미(`Link`)는 Node 가 보는 홈 자리에 잇는다 — npm 전역 자리는 Node 의 이름 찾기에 안 든다
$npmLinkPicks = @($npmCliPicks | Where-Object { $_.Link })
if ($npmLinkPicks.Count) { Install-NodeHomeLink $npmLinkPicks }
foreach ($c in @($wingetCliPicks | Where-Object { $cliBack -notcontains $_ })) { Install-WingetCli $c }

# 사외는 여기서 로그인 길을 댄다 — 프로그램은 섰고 자격만 사람 몫이라는 것을 한 줄로 둔다. 사내에서 심은 회사 연결이 남아 있으면 그
#   로그인이 안 서는데, 그 연결은 「사내 연결」 걸음의 「안 세우는 도구」 칸이 걷고 못 걷으면 그 칸이 제 줄을 세운다.
if (-not $inside) {
  Write-Host '  사외 — Codex 는 `codex login`(ChatGPT), 안티그래비티는 `agy` 첫 실행 때 Google 로그인으로 사용합니다 · 사내에서 설정한 회사 연결은 「사내 연결」 단계에서 정리합니다'
}
# Copilot CLI 는 따로 로그인하지 않고 gh 로그인을 쓴다(claude-config 결정 0137) — 그 로그인이 서 있나는 끝 검증의 gh 로그인
#   줄이 잰다(`Get-GhKeyringLines`).

} catch { Write-StepFault $_ }
Exit-Step 'cli'
}  # 걸음 문 「cli」

# ══ 걸음 「키와 값」 ═══════════════════════════════════════════════════════════════════════════
#   층 — 환경
#   하는 일 — 맡기기 모델 값(agy · Codex — 맡기기 모델 표에서 · 안 세우는 맡기기는 우리 값을 걷는다) · Codex · Copilot 맡기기 값 ·
#     회사 키로 아는 값과 설치기 폴더의 회사 키 덩이 · 값 파일의 이름들(게이트웨이 키 · 남은 이름) · 회사 키의 다른
#     이름(안 세우는 이름의 회사 키는 걷는다) · 사외로 간 자리의 사내 잔재 걷기 · 심은 것의 장부와 장부로 걷기(표 · 값 파일에서 빠진
#     이름) · 워드의 PDF 변환 안내 끄기(워드가 깔린 PC) · 사외 Claude 구독 로그인
#   앞에서 받는 것 — 준비의 자리(`$ModelSite`) · 맡기기 조건 · 짐(`$KitSkills` · 우리 주소를 든 `$DistEnvFile`) · 값 파일, 「CLI」의
#     `claude`(구독 로그인). 사외 판은 홈 settings.json 의 env 를 읽기만 한다(회사 키 짝 — 「회사 키」 칸)
#   안 하는 것 — 도구 홈 파일 쓰기 · 사용자 PATH(마무리의 「사용자 범위 명령 자리」가 든다 — 뒤 걸음들이 그 폴더를 채운 뒤라야 한다)
#   ⚠ 「Claude 홈 설정」이 홈 settings.json 의 env 로 미는 것은 그 걸음 앞에서 심은 값(`$Planted`)에서 키와 맡기기 러너 값을 뺀
#     것뿐이다 — 심는 자리를 그 걸음 뒤로 옮기면 settings.json 이 바뀐다
if (Test-StepOn 'keys') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'keys'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# 맡기기 모델 — agy · Codex 러너가 고를 모델을 맡기기 모델 표(짐의 스킬 `agent-envelope` 폴더의 `models.conf`)에서 옮겨
#   사용자 환경변수로 심는다(claude-config 결정 0123). 자리 · 도구 · 무게마다 무엇을 대나와 그 까닭은 표가 들고, 여기는 이
#   자리(`$ModelSite`)의 줄을 러너의 자리 값으로 옮기기만 한다(`Read-ModelTable`). 표는 이 설치가 홈에 놓는 그 스킬의 것이다.
# 표를 못 읽으면 모델 값을 안 건드리고 빨갛게 끝낸다 — 말없이 지나가면 러너가 이전 값으로 돌고 설치는 초록이다.
# 맡기기를 안 세우는 판도 표를 읽는다 — 그 판은 `Remove-OurRunnerVars` 가 표의 값으로 앞 판이 심은 우리 값을 가려 걷고, 「Claude
#   홈 설정」이 같은 표로 settings.json 의 러너 사본을 가른다. 그 판에서 못 읽은 것은 노란 줄이다 — 심을 것이 없고 걷을 것만 못 가린다.
# ⚠ **다른 자리의 값은 우리가 심은 글자 그대로일 때만 걷는다**(`Remove-OtherSiteVars`).
$ModelTable = Read-ModelTable (Join-Path $KitSkills 'agent-envelope\models.conf')
if ($ModelTable.Why -and ($wantAgyDelegate -or $wantCcBg)) {
  Write-Host "  ! 위임 모델 표를 읽지 못함 — agy · Codex 모델 값을 변경하지 않음 ($($ModelTable.Why))" -ForegroundColor Red
  $Fails.Add("위임 모델 표 ($($ModelTable.Why))")
} elseif ($ModelTable.Why) {
  Write-Host "  ! 위임 모델 표를 읽지 못함 — 사용하지 않는 위임의 이전 모델 값을 구분할 수 없어 정리하지 않음 ($($ModelTable.Why))" -ForegroundColor Yellow
}
# agy — 래퍼(스킬 `agy-background`)가 읽는다
$AgyModelVarsBySite = $ModelTable.Agy
$AgyModelVars       = $AgyModelVarsBySite[$ModelSite]
if ($wantAgyDelegate) {
  foreach ($k in $AgyModelVars.Keys) {
    if ([Environment]::GetEnvironmentVariable($k, 'User') -eq $AgyModelVars[$k]) {
      Write-Host "  $k — 이미 설정됨"
    } else {
      Plant-Var $k $AgyModelVars[$k]
    }
  }
  Remove-OtherSiteVars $AgyModelVarsBySite $ModelSite
} else {
  # 안 세우는 맡기기 — 끈 기능의 값도 심은 손이 걷는다(우리 값 그대로인 것만 · 사람 값은 둔다)
  Remove-OurRunnerVars $AgyModelVarsBySite 'agy 위임을 사용하지 않음'
}

# Codex · Copilot — 위 `$CcBgVars`(이 자리의 것)에 표가 이 자리에 준 Codex 모델(맡기기 · 기본)을 더해 심는다. 래퍼(스킬
#   `codex-copilot-background`)가 읽는다. 두 자리가 다 드는 이름은 덮으면 끝이고, 한 자리에만 선 Codex 모델은 agy 와 같은 손이
#   걷는다.
foreach ($s in @($ModelTable.Codex.Keys)) {
  foreach ($k in $ModelTable.Codex[$s].Keys) { $CcBgVarsBySite[$s][$k] = $ModelTable.Codex[$s][$k] }
}
if ($wantCcBg) {
  foreach ($k in $CcBgVars.Keys) {
    if ([Environment]::GetEnvironmentVariable($k, 'User') -eq $CcBgVars[$k]) {
      Write-Host "  $k — 이미 설정됨"
    } else {
      Plant-Var $k $CcBgVars[$k]
    }
  }
  Remove-OtherSiteVars $CcBgVarsBySite $ModelSite
} else {
  Remove-OurRunnerVars $CcBgVarsBySite 'Codex · Copilot 위임을 사용하지 않음'
}
# 래퍼가 Codex 를 샌드박스 없이 띄우게 되어 안 읽는 자리 값 — 앞 판이 심은 값(`unelevated`) 그대로면 걷고, 다르면 사람이 둔 것이라 둔다
if ([Environment]::GetEnvironmentVariable('CC_BG_CODEX_WIN_SANDBOX', 'User') -eq 'unelevated') {
  Remove-UserVar 'CC_BG_CODEX_WIN_SANDBOX' '래퍼가 Codex 를 샌드박스 없이 띄워 안 읽음'
}

# ── 맡기기 러너 값의 장부 — 표에서 빠지거나 `-` 가 된 이름 · 값이 바뀐 이름은 장부로 걷는다 (PAISetup #44 ⑤) ─────────────────
# 위 두 손은 오늘 표의 값으로만 우리 것을 가른다 — 표에서 빠진 이름과 표가 값을 바꾼 이름의 옛 값은 그 손이 못 본다. 장부 손이 그 몫을
#   든다: 오늘 표의 어느 자리 값과 같은 것은 위 손의 몫으로 두고(`-Owned`), 장부의 우리 값 그대로인 나머지를 걷는다. 심는 것은 위 고리가
#   이미 했다 — 장부 손은 그것을 적고, 대소문자만 다른 값을 맞춘다(그 고리는 대소문자를 안 가려 「이미 맞다」로 지난다). 표를 못 읽은
#   판은 안 걷는다 — 그 판의 선언이 반쪽이다.
# 사용자 환경을 읽고 쓰는 손 셋 — 「값 파일 이름의 장부」 칸도 쓴다. 심기 · 걷기는 `Plant-Var` · `Remove-UserVar` 가 들고 줄도 그 둘이 찍는다.
$Ledger = Read-PlantLedger $ClaudePlantLedger
$script:LedgerMigrating = $Ledger.Migrating   # 이 판이 장부를 처음 세우나 — 판에 한 번 정한다(`Read-RunLedger`)
if ($Ledger.Why) { Write-Host "  ! 설치 기록을 읽지 못함 ($($Ledger.Why)) — 이번에는 설정만 하고 기록에 따른 정리는 하지 않음 ($ClaudePlantLedger)" -ForegroundColor Yellow }
$UserEnvGet    = { param($n) $v = [Environment]::GetEnvironmentVariable($n, 'User'); if ($v) { $v } else { $null } }
$UserEnvSet    = { param($n, $v) $f0 = $script:Fails.Count; Plant-Var $n $v; $script:Fails.Count -eq $f0 }
$UserEnvRemove = { param($n, $v) $f0 = $script:Fails.Count; Remove-UserVar $n '이전 설치가 설정한 값 · 이번에는 사용 안 함'; $script:Fails.Count -eq $f0 }
foreach ($g in @(@{ By = 'agy-model'; On = $wantAgyDelegate; Want = $AgyModelVars; Known = (Get-SiteValues @(, $AgyModelVarsBySite)) },
                 @{ By = 'ccbg';      On = $wantCcBg;        Want = $CcBgVars;     Known = (Get-SiteValues @(, $CcBgVarsBySite)) })) {
  $RunnerKnown = $g.Known
  $null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By $g.By -Want $(if ($g.On -and $g.Want) { $g.Want } else { [ordered]@{} }) `
            -Complete (-not $ModelTable.Why) -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove `
            -Owned { param($n, $c) @($RunnerKnown[$n]) -ccontains $c }
}

# ── 값 — 파일이 들면 읽고, 없으면 묻는다 ─────────────────────────────────────
# ⚠ **`#config-repo` 가 있어도 여기서 받는다.** 회사 키는 설치 창(또는 `install.env`)이 받고 이 파일이 심는다 — 저장소에 넘기면
#   설치 몸통이 없는 저장소를 쓰는 사람은 키가 어디에도 안 심긴다. 저장소가 드는 것은 사람에게 딸린 것(개인 키 · 형제 저장소)이다.
# 값 줄은 짐의 것이고, 사람이 넣은 키 · 주소만 얹는다(`Read-RunValues`).
$fromFile  = Read-RunValues $DistEnvFile $EnvFile $TypedGatewayUrl
if ($fromFile.Count -gt 0) { Write-Host "  install.env 설정값 $($fromFile.Count)개" }

# 게이트웨이를 쓰나 — **자리에서 난다**(「준비」의 `$inside`). 사내면 쓰고, 사외면 값 파일이 주소를 들어도 안 쓴다.
# ⚠ **주소로 가르지 않는다.** 사내인데 주소가 없는 판(집에서 처음 깐 노트북의 회사 회차)을 「게이트웨이를 안 쓰는 자리」로 읽으면
#   아래 「사외로 간 자리의 사내 잔재」 칸이 회사 PC 의 감시 작업 · 프록시를 걷고 구독 로그인도 안 서서, 아무 데도 못 붙은 채
#   끝난다(PAISetup #46 ①). 그 판은 아래 표 갈래가 주소를 묻고(콘솔) · 비었으면 「미입력」 빨강으로 끝난다. 감시 작업을 심는
#   문(`$wantProxy`)과 걷는 문(「사외로 간 자리의 사내 잔재」)이 이 한 사실을 묻는다.
# ⚠ **자리가 값보다 먼저다.** 배포본은 사내용으로 뽑혀 그 값 파일을 사외 PC 에서 돌리는 일이 난다 — 사내에 안 닿는 자리에 사내
#   주소를 심으면 안 닿는 곳을 가리킨 채 「설정됐다」로 보인다.
$useGateway = $inside
# 값 파일이 든 게이트웨이 값 — **버리기 전에 쥔다.** 아래 「사외로 간 자리의 사내 잔재」 칸이 「사용자 환경에 남은 이것이 우리
#   것인가」를 이 값으로 가른다 — 버린 뒤에는 남의 키와 우리 키를 못 갈라 걷어도 되는 것만 걷을 수 없다.
$ourGateway = @{}
if ($useGateway) {
  Write-Host "  사내 — 게이트웨이 사용"
} else {
  Write-Host "  사외 — 게이트웨이 사용 안 함"
  Write-Host '    구독 계정 로그인으로 사용합니다 (claude auth login)'
  # 값 파일이 든 사내 값을 버린다 — 안 버리면 아래 루프가 그대로 심는다.
  foreach ($v in $Vars) {
    if (-not $v.Gateway) { continue }
    if ($fromFile[$v.Name]) { $ourGateway[$v.Name] = $fromFile[$v.Name] }
    $fromFile.Remove($v.Name)
  }
}

# ── 회사 키 — 이 판이 회사 키로 아는 값 · 우리 게이트웨이 주소 · 설치기 폴더에 둔 덩이 (PAISetup #44 · #45) ─────────────────
# 걷는 자리(아래 「안 세우는 회사 키 이름」 · 「사외로 간 자리의 사내 잔재」 칸 · 「Claude 홈 설정」의 `env`)는 이름도 「이번 판에
#   심었나」도 「주소가 있나」도 아니라 값으로 우리 것을 가른다(`Test-CompanyKey`). 아는 값은 값 파일이 든 키 · 덩이의 키 · 게이트웨이를
#   쓰는 판의 사용자 환경 키와 이번에 심은 키 · 사외 판에서 우리 주소와 짝으로 선 키다(사용자 환경의 짝은 「사외로 간 자리의 사내 잔재」
#   칸이, 홈 settings.json 의 짝은 이 칸 끝이 더한다).
# 덩이(`$CompanyKeyBlob`)는 자리를 오가는 노트북이 키를 잃지 않게 둔다 — 키를 심은 사내 판이 맞추고, 사외 판이 사용자 환경에서 키를
#   걷기 바로 앞에 쓰고, 값 파일에도 환경에도 키가 없는 사내 판이 풀어 심는다. 이 사용자만 푸는 암호라 평문은 디스크에 안 닿는다.
$script:CompanyKeys = New-Object System.Collections.Generic.List[string]
$keyBlob = Read-CompanyKeyBlob $CompanyKeyBlob
if ($keyBlob.Why) {
  Write-Host "  ! 설치 폴더에 보관한 회사 키를 열지 못함 ($($keyBlob.Why)) — 사내에서 키가 없으면 설치 창에 다시 입력하세요" -ForegroundColor Yellow
}
Add-CompanyKey $fromFile['ANTHROPIC_AUTH_TOKEN']
Add-CompanyKey $ourGateway['ANTHROPIC_AUTH_TOKEN']
Add-CompanyKey $keyBlob.Key
if ($useGateway) { Add-CompanyKey ([Environment]::GetEnvironmentVariable('ANTHROPIC_AUTH_TOKEN', 'User')) }

# 우리 게이트웨이 주소(`Test-OurGatewayUrl` 이 견주는 것) — 이번 값 파일이 든 주소(사외면 버리기 전에 쥔 `$ourGateway`)와 이 판 짐의 값
#   파일(`$DistEnvFile`)이 든 주소다. 짐을 같이 보는 것은 사외 창이 주소를 안 넘기기 때문이다. 그 밖의 주소는 루프백이어도 사람 것이다.
$OurGatewayUrls = @(@($ourGateway['ANTHROPIC_BASE_URL'], (Read-EnvFile $DistEnvFile)['ANTHROPIC_BASE_URL']) | Where-Object { $_ })

# 사외 판은 홈 settings.json 의 `env` 에서 우리 주소와 짝으로 선 키(v1.x 가 그 파일에 민 짝)도 회사 키로 세운다 — 사용자 환경의 별칭을
#   가르는 「사외로 간 자리의 사내 잔재」 칸보다 앞에 알아야 한 판으로 걷힌다(그 파일을 걷는 「Claude 홈 설정」은 그 뒤에 돈다). 덩이가
#   비었으면 여기서 둔다 — 사용자 환경의 키가 이미 걷힌 PC 는 그 파일이 키를 든 마지막 자리다. 읽기만 하고, 못 읽으면 넘어간다(그 걸음이
#   빨갛게 문다).
if (-not $useGateway) {
  $homePair = $null
  try { $homePair = (Get-Content -LiteralPath (Join-Path $homeDir 'settings.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).env } catch { }
  if ($homePair -and $homePair.PSObject.Properties['ANTHROPIC_AUTH_TOKEN'] -and $homePair.PSObject.Properties['ANTHROPIC_BASE_URL'] -and
      (Test-OurGatewayUrl ([string]$homePair.ANTHROPIC_BASE_URL) $OurGatewayUrls)) {
    $pairKey = [string]$homePair.ANTHROPIC_AUTH_TOKEN
    Add-CompanyKey $pairKey
    if (-not $keyBlob.Key) { $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $pairKey '제거하기 전에 설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사내로 돌아오면 다시 설정합니다' }
  }
}

foreach ($v in $Vars) {
  if ($Uninstalling) { continue }   # 걷어내기는 심을 것이 없다 — 남은 우리 값은 아래 장부 · 「사내 잔재」 칸이 걷는다
  $val = $fromFile[$v.Name]

  # 파일에 없는 비밀은 환경변수에 이미 심긴 값을 쓴다 — 사람이 매번 다시 칠 까닭이 없고, 자동 실행이 키 없는 값 파일로 서는 것도
  #   이 줄 덕이다. 묻는 것은 `Secret` 이다 — 환경에서 되읽는 것은 사람마다 다른 키뿐이고, 주소는 짐의 사실이라(`Read-RunValues`) 환경에 남은 옛 주소로 메우지 않는다.
  # ⚠ **같은 이름만 본다 — 별칭은 안 본다.** `OPENAI_API_KEY` · `GEMINI_API_KEY` 는 회사 키에서 파생된 사본이다(아래 「회사 키의
  #   다른 이름 둘」 칸이 한 방향으로만 심는다). 거꾸로 읽으면 제 OpenAI 키를 넣어 둔 사람의 값이 회사 키 자리에 심기는데, 칸이
  #   가려져 있어 무엇이 들어갔는지 아무도 못 본다.
  if (-not $val -and $v.Secret -and $useGateway) {
    $envVal = [Environment]::GetEnvironmentVariable($v.Name, 'User')
    if (-not $envVal) { $envVal = [Environment]::GetEnvironmentVariable($v.Name, 'Process') }
    if ($envVal) {
      $val = $envVal
      Write-Host "  $($v.Name) — 환경 변수에 있는 값 사용" -ForegroundColor Cyan
    } elseif ($v.Name -ceq 'ANTHROPIC_AUTH_TOKEN' -and $keyBlob.Key) {
      # 사외 판이 걷고 덩이로 둔 키 — 다시 묻지 않고 심는다. 별칭 둘은 아래 칸이 심은 키에서 다시 짓는다.
      $val = $keyBlob.Key
      Write-Host "  $($v.Name) — 설치 폴더에 암호화해 보관한 회사 키 사용" -ForegroundColor Cyan
    }
  }

  # 게이트웨이를 안 쓰는 자리에서는 그쪽 이름을 아예 안 본다
  if ($v.Gateway -and -not $useGateway) { continue }
  # 사내 전용 이름도 같다 — 아래 「값 파일이 든 나머지 이름」 칸과 같은 문(`$InsideOnly`)을 묻는다
  if (-not $useGateway -and ($InsideOnly -contains $v.Name)) {
    if ($val) { Write-Host "  $($v.Name) — 건너뜀 (사내 전용)" -ForegroundColor Yellow }
    continue
  }

  if (-not $val -and -not $Yes) {
    Write-Host ''
    Write-Host "  $($v.Name)" -ForegroundColor Yellow
    Write-Host "    $($v.Desc)"
    if (-not $v.Gateway) { Write-Host '    (없으면 그냥 Enter)' }
    if ($v.Secret) {
      $sec = Read-Host '    >' -AsSecureString
      $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
      $val  = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    } else {
      $val = Read-Host '    >'
    }
    if ($val) { $val = $val.Trim() }
  }

  # ⚠ **빈 값은 안 심는다.** 심으면 판정이 「있다」로 뒤집혀 부재가 조용해진다.
  if (-not $val) {
    if ($v.Gateway -and $useGateway) {
      Write-Host "  ! $($v.Name) 이 비어 있음 — 이 값이 없으면 확장이 게이트웨이에 연결할 수 없습니다" -ForegroundColor Red
      $Fails.Add("$($v.Name) 미입력")
    }
    continue
  }

  Plant-Var $v.Name $val
}

# ── 짐의 키 줄을 이번에 심은 키로 맞춘다 — 자동 실행이 옛 키를 되살리지 않게 ─────────────────────────────
# 자동 실행은 키를 넘기지 않아 키를 짐의 값 파일 → 사용자 환경 차례로 읽는다(`Read-RunValues` · 위 고리). 짐에 키를 적어 둔 PC 에서 창에
#   새 키를 넣으면 이번 판은 새 키를 심지만, 다음 로그온 · 밤 회차는 짐의 옛 키를 다시 심는다. 그래서 넘겨받은 키가 짐의 키와 다르면 짐의
#   그 줄을 새 키로 고친다 — 다음 회차가 읽는 원본이 사람이 마지막으로 넣은 키 하나가 된다.
# 짐이 키를 안 들면(배포본의 기본 — 키 줄이 비었다) 안 건드린다 — 그 PC 는 사용자 환경이 원본이다. 짐이 따로 없는 판(넘겨받은 파일이 곧
#   짐)도 안 건드린다. 그 줄 말고는 바이트 그대로 둔다.
$distKey = [string](Read-EnvFile $DistEnvFile)['ANTHROPIC_AUTH_TOKEN']
$plantedKey = [string]$Planted['ANTHROPIC_AUTH_TOKEN']
if ($useGateway -and $DistEnvFile -ne $EnvFile -and $distKey -and $plantedKey -and $distKey -cne $plantedKey) {
  try {
    $distOld = [IO.File]::ReadAllBytes($DistEnvFile)
    $hasBom = $distOld.Length -ge 3 -and $distOld[0] -eq 0xEF -and $distOld[1] -eq 0xBB -and $distOld[2] -eq 0xBF
    $distText = (New-Object Text.UTF8Encoding($false)).GetString($distOld, $(if ($hasBom) { 3 } else { 0 }), $distOld.Length - $(if ($hasBom) { 3 } else { 0 }))
    $distNew = [regex]::Replace($distText, '(?m)^(\s*ANTHROPIC_AUTH_TOKEN\s*=)[^\r\n]*', { param($m) $m.Groups[1].Value + $plantedKey })
    $distBytes = [byte[]](@($(if ($hasBom) { (New-Object Text.UTF8Encoding($true)).GetPreamble() })) + @((New-Object Text.UTF8Encoding($false)).GetBytes($distNew)))
    $distWrote = Write-FileSafely $DistEnvFile $distBytes $distOld
    if ($distWrote.Did -ceq 'written') {
      Write-Host '  ANTHROPIC_AUTH_TOKEN — 설치 폴더의 install.env 키도 새 키로 바꿈 (자동 실행이 이전 키를 다시 설정하지 않게)' -ForegroundColor Cyan
    } elseif ($distWrote.Did -cne 'same') {
      throw $distWrote.Why
    }
  } catch {
    Write-Host "  ! 설치 폴더의 install.env 키를 새 키로 바꾸지 못함 — $(Say-Why $_)" -ForegroundColor Red
    Write-Host "      그대로 두면 다음 자동 실행이 이전 키를 다시 설정합니다 — 그 파일의 ANTHROPIC_AUTH_TOKEN 줄을 직접 고치세요: $DistEnvFile"
    $Fails.Add('설치 폴더의 install.env 키 (새 키로 바꾸지 못함)')
  }
}

# ── 값 파일이 든 나머지 이름 — **몸통이 모르는 것도 심는다** ────────────────
# 위 표(`$Vars`)는 「물을 것」이라 회사 공통 설정을 다 들지 않는다 — 표에 있는 것만 심으면 파일이 실어 보낸 나머지가 조용히
#   버려진다. 그래서 표를 안 보고 파일을 본다.
# ⚠ **여기에도 자리 게이트가 선다.** 위 표 갈래는 `Gateway` 표시로 사외를 거르지만 이 칸에는 그 표시가 없다 — 사외로 판정한
#   기계에 프록시 주소(루프백 값)를 심으면 프로그램은 멀쩡히 서고 나갈 때만 죽은 포트로 나간다. 가르는 것은
#   표시가 아니라 값이다(`Test-ProxyValue`) — 값 파일은 늘어나고 표는 안 늘어난다.
$known = $Vars | ForEach-Object { $_.Name }
foreach ($k in $fromFile.Keys) {
  if ($known -contains $k) { continue }
  if ($Uninstalling) { continue }   # 걷어내기는 심을 것이 없다
  $val = $fromFile[$k]
  if (-not $val) { continue }
  if (-not $useGateway -and (Test-ProxyValue $val)) {
    Write-Host "  $k — 건너뜀 (사외에서는 프록시를 쓰지 않음: $val)" -ForegroundColor Yellow
    continue
  }
  if (-not $useGateway -and ($InsideOnly -contains $k)) {
    Write-Host "  $k — 건너뜀 (사내 전용)" -ForegroundColor Yellow
    continue
  }
  Plant-Var $k $val
}

# ── 회사 키의 다른 이름 둘 — **한 번 받은 것을 이름만 바꿔 심는다** ─────────────
# 회사 키는 하나인데 읽는 이름이 셋이다 — Claude Code 는 `ANTHROPIC_AUTH_TOKEN`, Codex CLI 는 `config.toml` 의 `env_key` 가 가리키는
#   `OPENAI_API_KEY`, 안티그래비티(`agy`)는 `GEMINI_API_KEY`. 세 번 묻지 않고 한 번 받아 파생한다(결정 0041).
# ⚠ **필요한 것만 심는다.** 그 CLI 를 안 세우는 자리(사외)에 이 이름을 심으면, 같은
#   이름을 다른 뜻으로 쓰는 도구(구글 직결 키)가 회사 키를 집어 조용히 죽는다.
$KeyAliases = @(
  @{ Name='OPENAI_API_KEY'; Need='codex';  Tool='Codex' }
  @{ Name='GEMINI_API_KEY'; Need='gemini'; Tool='안티그래비티' }
)
if ($useGateway -and $Planted['ANTHROPIC_AUTH_TOKEN']) {
  # 심은 키를 회사 키로 세우고 덩이를 맞춘다 — 사외로 나가 사용자 환경에서 걷힌 뒤 돌아온 판이 이 덩이에서 받는다.
  Add-CompanyKey $Planted['ANTHROPIC_AUTH_TOKEN']
  $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $Planted['ANTHROPIC_AUTH_TOKEN'] '설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사외에서 제거되어도 사내로 돌아오면 다시 설정합니다'
  foreach ($k in $KeyAliases) {
    if (-not $wantNeed[$k.Need]) { continue }
    Plant-Var $k.Name $Planted['ANTHROPIC_AUTH_TOKEN']
  }
  # ── 회사 키를 제치는 이름 하나 — **말은 하고 지우지는 않는다** (claude-config #62) ──
  # `GOOGLE_API_KEY` 가 남아 있으면 `agy` 가 회사 키를 제치고 그쪽을 집는다
  #   («Both GOOGLE_API_KEY and GEMINI_API_KEY are set. Using GOOGLE_API_KEY.») — 답은 오는데 게이트웨이가 아니라 구글에서 온다.
  # 지우지는 않는다 — 우리가 심은 이름이 아니라 구글 직결 키의 제 이름이라, 걷으면 그 사람의 다른 일이 죽는다(「사외로 간 자리의
  #   사내 잔재」 칸의 「남의 값은 안 걷는다」와 같은 자). 화면에 찍어 두어, 회사 키로 안 서는 사람이 열어 볼 자리를 남긴다.
  if ($wantNeed['gemini'] -and [Environment]::GetEnvironmentVariable('GOOGLE_API_KEY', 'User')) {
    Write-Host '  ! GOOGLE_API_KEY 가 사용자 환경 변수에 있음 — 안티그래비티가 회사 키 대신 이 키를 사용합니다' -ForegroundColor Yellow
    Write-Host '     Google 에 직접 연결하는 키의 공식 이름이라 설치기가 지우지 않습니다. 회사 게이트웨이로 쓰려면 직접 지우세요 (시스템 환경 변수)'
  }
}

# ── 안 세우는 회사 키 이름 — **그 도구를 회사 키로 안 세우면 회사 키 사본을 걷는다** ────────────
# 위 칸은 필요한 이름에만 심어, 그 제품을 끄거나 회사 설정 틀(`#codex-config`)이 빠진 판에는 앞 판이 심은 사본이 그대로 남는다 —
#   남은 회사 키를 OpenAI · 구글이 정한 그 이름으로 그 회사에 바로 붙는 도구가 집는다. 우리 것인가는 값으로 가른다(`Test-CompanyKey`) —
#   사람이 그 이름에 둔 제 키는 두고 이름을 댄다. 사외 판은 아래 「사외로 간 자리의 사내 잔재」 칸이 든다(그 칸이 우리 주소와 짝인
#   키를 회사 키로 세운 뒤에 걷어야 한다). 그 도구 설정 파일의 회사 연결은 「사내 연결」의 「안 세우는 도구」 칸이 같은 문으로 걷는다.
if ($useGateway) {
  foreach ($k in $KeyAliases) {
    if ($wantNeed[$k.Need]) { continue }
    Remove-CompanyKeyCopy $k.Name "회사 키 사본 · 이번 설치는 $($k.Tool) 에 회사 키를 쓰지 않음"
  }
}

# ── 홈 `settings.json` 에 안 미는 이름 — **키는 환경변수에만 산다** (PAISetup #2) ────────────
# ⚠ **목록을 손으로 적지 않는다.** 키는 하나인데 이름이 셋이라(위 「회사 키의 다른 이름 둘」), 손으로 적으면 넷째 이름이 느는 날
#   이 목록만 안 늘어 그 하나가 조용히 파일로 샌다. 표에서 파생한다 — 비밀이라고 표가 말한 것(`Secret`)과 그 다른 이름들(`$KeyAliases`)이다.
$SettingsEnvSkip = @($Vars | Where-Object { $_.Secret } | ForEach-Object { $_.Name }) +
                   @($KeyAliases | ForEach-Object { $_.Name })

# ── 사외로 간 자리의 사내 잔재 — **심은 자리마다 걷는 자가 있다** ───────────────
# 위 칸들은 이번 판에 심을 목록에서만 게이트웨이 이름을 빼서, 이미 `HKCU\Environment` 에 박힌 값은 안 건드린다 — 사내에서 깐
#   노트북을 사외에서 다시 돌리면 검증은 그 이름들을 빼고(끝 검증의 `if ($useGateway)`) [O] 인데, CLI 는 남은 `ANTHROPIC_BASE_URL`
#   을 물고 닿지 않는 루프백으로 나간다. 심은 자리마다 걷는 자가 있어야 한다는 「값 파일 이름의 장부」 칸의 규율을 여기 마저 쓴다.
# ⚠ **남의 값은 안 걷는다 — 우리 것이라는 근거가 설 때만 걷는다.** 같은 이름을 제 뜻으로 쓰는 사람이 있고(제 로컬 프록시와 그 키를
#   두는 사람도), 별칭 둘은 구글 · 오픈AI 직결 키의 이름이기도 하다.
#     · 주소 — 우리 주소와 글자까지 같을 때만(`Test-OurGatewayUrl` · `$OurGatewayUrls`). 루프백이라는 것은 근거가 아니다.
#     · 키와 별칭 둘 — 주소와 떼어 값으로 가른다(`Test-CompanyKey`). 우리 주소와 짝으로 선 키는 회사 키로 세운다 — 그 짝은 이
#       설치기의 게이트웨이 갈래가 함께 심었다. 그래서 주소가 이미 없는 판(사람이 주소만 걷었거나 앞 판이 키 걷기만 졌다)도 덩이 ·
#       값 파일의 키와 같으면 걷힌다.
#   근거가 안 서면(우리 주소가 아닌 주소와 그 짝의 키 · 덩이가 없는 PC 의 홀로 남은 키) 안 걷고 그 이름을 댄다 — 끝 검증이 [X] 로
#   남겨 조용히 지나가지는 않는다.
if (-not $useGateway) {
  Write-Host ''
  Write-Host '  사내 잔재' -ForegroundColor Cyan

  # 사내 전용 이름도 여기서 걷는다 — 「값 파일이 든 나머지 이름」 칸은 이번 판에 심을 목록에서만 빼서, 사내에서 한 번 깐 기계에
  #   박힌 값은 다시 깔아도 산다(「값 파일 이름의 장부」 칸이 든 그 병). 이 값들은 프로그램을 안 죽이고 화면만 좁혀 조용하다.
  foreach ($k in $InsideOnly) {
    if (-not (Test-OurInsideOnlyEntry $k $fromFile)) { continue }
    if (-not [Environment]::GetEnvironmentVariable($k, 'User')) { continue }
    Remove-UserVar $k
  }

  $oldUrl = [Environment]::GetEnvironmentVariable('ANTHROPIC_BASE_URL', 'User')
  $oldKey = [Environment]::GetEnvironmentVariable('ANTHROPIC_AUTH_TOKEN', 'User')
  $oursUrl = Test-OurGatewayUrl $oldUrl $OurGatewayUrls

  if (-not $oldUrl) {
    Write-Host '  ANTHROPIC_BASE_URL — 없음 (정리할 항목 없음)'
  } elseif (-not $oursUrl) {
    # 모르는 주소를 지우지 않되 말은 한다 — 이것이 살아 있으면 구독 로그인이 서 있어도 CLI 는 이쪽으로 나간다.
    Write-Host "  ! ANTHROPIC_BASE_URL 이 설치기가 넣은 값이 아님 — 지우지 않음 ($oldUrl)" -ForegroundColor Yellow
    Write-Host '     구독 계정으로 로그인하려면 이 변수를 직접 지우세요 (시스템 환경 변수)'
  } else {
    Remove-UserVar 'ANTHROPIC_BASE_URL'
  }

  if ($oursUrl) { Add-CompanyKey $oldKey }
  if ($oldKey -and (Test-CompanyKey $oldKey)) {
    # ⚠ **걷기 바로 앞에 덩이로 둔다** — 사용자 환경이 이 PC 에서 그 키를 든 마지막 자리라, 그냥 걷으면 사내로 돌아온 판이 다시 묻는다.
    $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $oldKey '제거하기 전에 설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사내로 돌아오면 다시 설정합니다'
    Remove-UserVar 'ANTHROPIC_AUTH_TOKEN'
  } elseif ($oldKey) {
    Write-Host '  ! ANTHROPIC_AUTH_TOKEN 이 설치기가 넣은 키인지 알 수 없음 — 지우지 않음' -ForegroundColor Yellow
    Write-Host '     구독 계정으로 로그인하려면 이 변수를 직접 지우세요 (시스템 환경 변수)'
  }
  foreach ($k in $KeyAliases) { Remove-CompanyKeyCopy $k.Name '사외에서는 사용 안 함 · 회사 키 사본' }

  # 표 밖의 프록시 주소도 여기서 걷는다 — 「값 파일이 든 나머지 이름」 칸이 이번 판에 안 심어도 사내에서 한 번 깐 기계에는 그 값이
  #   남는다. 걷어도 되나는 이름을 손으로 들지 않고 `Test-OurProxyEntry` 가 판다 — 두 물음(무엇을 · 누구 것인지)이 다 거기 있고,
  #   `settings.json` 칸도 같은 문을 부른다.
  foreach ($k in $fromFile.Keys) {
    if ($known -contains $k) { continue }        # 표 갈래는 바로 위에서 이미 들었다
    if (Test-OurProxyEntry $k ([Environment]::GetEnvironmentVariable($k, 'User')) $fromFile) { Remove-UserVar $k }
  }

  # ⚠ **감시 작업과 기존 자동시작을 먼저 걷는다.** 작업 스케줄러의 감시 작업(`$ProxyTaskName`)을 먼저 멈추고 지워야, 프록시
  #   프로세스를 죽였을 때 감시자가 다시 되살리지 않는다.
  try {
    if (Test-ScheduledTaskExists $ProxyTaskName) {
      Stop-ScheduledTask -TaskName $ProxyTaskName -ErrorAction SilentlyContinue
      Unregister-ScheduledTask -TaskName $ProxyTaskName -Confirm:$false -ErrorAction Stop
      Write-Host "  감시 작업 — 제거함 (작업 스케줄러 · $ProxyTaskName)" -ForegroundColor Green
    }
  } catch {
    Write-Host "  ! 감시 작업 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
    $Fails.Add('사내 잔재 (감시 작업 제거)')
  }

  $runKeyPath = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
  try {
    if (Get-ItemProperty -Path $runKeyPath -Name $ProxyRunName -ErrorAction SilentlyContinue) {
      Remove-ItemProperty -Path $runKeyPath -Name $ProxyRunName -ErrorAction Stop
      Write-Host "  기존 자동시작 — 제거함 (HKCU Run · $ProxyRunName)" -ForegroundColor Green
    }
  } catch {
    Write-Host "  ! 기존 자동시작 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
    $Fails.Add('사내 잔재 (자동 시작 제거)')
  }

  $oldProxyDir = Join-Path $env:LOCALAPPDATA $ProxyDirName
  if (Test-Path -LiteralPath $oldProxyDir) {
    Remove-Item -LiteralPath $oldProxyDir -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $oldProxyDir) {
      # 못 지운 것을 지웠다고 안 한다 — 도는 프록시가 제 로그를 잡고 있으면 폴더가 남는다. 가리키는 주소와 자동시작은 걷혔으니
      #   다음 로그인부터는 안 뜬다.
      Write-Host "  ! 프록시 사본을 지우지 못함 (실행 중일 수 있음) — $oldProxyDir" -ForegroundColor Yellow
      Write-Host '     다음 로그인부터는 실행되지 않습니다 — 지금 끄려면 작업 관리자에서 pythonw 를 끝내세요'
    } else {
      Write-Host "  프록시 사본 — 제거함 ($oldProxyDir)" -ForegroundColor Green
    }
  }
}

# ── 값 파일 이름의 장부 — 값 파일 · 표에서 빠진 이름은 장부로 걷는다 (PAISetup #44 ⑧) ─────────────────
# 심기는 더하기만 한다 — 진본이 이름 하나를 걷어도 한 번 깐 기계에는 그 값이 남아, 설치는 초록인데 어긋남은 그 사람 화면에서만 보인다.
#   그래서 이번 판에 심은 이름(`$Vars` · 값 파일의 이름 — 키와 그 별칭은 값으로 가르는 몫이라 장부 밖)을 장부에 적고, 장부에만 남은 이름을
#   걷는다 — 장부의 우리 값 그대로일 때만이고, 사람이 바꾼 값은 두고 이름을 댄다. 홈 settings.json 쪽은 「Claude 홈 설정」의 env 칸이 같은 자로 걷는다.
# 사외 판에서 오늘 짐의 값 파일이 들었는데 이 자리가 안 심는 이름(게이트웨이 · 프록시 · 사내 전용)은 위 「사외로 간 자리의 사내 잔재」 칸이
#   값으로 가른다 — 장부는 기록만 잇는다(`-Owned`). 짐의 값 파일이 없는 판은 걷지 않는다 — 그 판의 선언이 반쪽이다.
# ⚠ **우리 것은 짐의 값 파일이 든 값 그대로 심은 이름뿐이다** — 물음에 사람이 친 값(`Read-Host` · 창이 넘긴 주소)은 사람 값이라 장부에 안
#   적는다. 적으면 그 이름이 없는 값 파일로 도는 다음 판(`-Yes` · 자동 실행)이 그 값을 우리 것으로 걷는다. 그 이름은 「Claude 홈 설정」의
#   env 로도 안 민다(`$HumanValueNames`) — 밀면 우리가 적지 않은 사본이 그 파일에 남아 다음 판의 「홀로 있다」가 판마다 문다.
# 「Claude 홈 설정」도 이 값들(`$DistNames` · `$DistComplete` · `$HumanValueNames`)로 settings.json 의 env 를 가른다.
$DistComplete    = Test-Path -LiteralPath $DistEnvFile -PathType Leaf
$DistValues      = Read-EnvFile $DistEnvFile
$DistNames       = @($DistValues.Keys)
$valueNames      = @($Vars | ForEach-Object { $_.Name }) + @($fromFile.Keys)
$valuesWant      = [ordered]@{}
$HumanValueNames = @()
foreach ($k in @($Planted.Keys | Sort-Object)) {
  if ($valueNames -notcontains $k -or $SettingsEnvSkip -contains $k) { continue }
  if ($DistValues.ContainsKey($k) -and (Test-SameText $DistValues[$k] $Planted[$k])) { $valuesWant[$k] = $Planted[$k] } else { $HumanValueNames += $k }
}
# 걷어내기는 「값으로 가르는 손이 가른 이름」을 안 둔다(`-Owned` 거짓) — 그 손(「사내 잔재」)은 사내 전용 · 게이트웨이 · 프록시 이름만
#   걷어, 짐의 나머지 이름(모델 · 스위치)은 장부의 우리 값 그대로일 때 여기서 걷어야 남지 않는다.
$null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By 'values' -Want $valuesWant -Complete $DistComplete `
          -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove `
          -Owned { param($n, $c) (-not $Uninstalling) -and (-not $useGateway) -and ($DistNames -contains $n) -and -not $Planted.ContainsKey($n) }
$null = Save-PlantLedger $Ledger

# ── 워드의 PDF 변환 안내 — **워드가 깔린 PC 면 자리 · 고른 제품과 상관없이 끈다** ────────────────
# 왜 끄나 · 무엇이 바뀌나는 라이브러리의 「워드의 PDF 변환 안내」 칸이 든다. 판은 깔린 워드에서 읽고(`Get-WordVersions`), 끝 검증이
#   같은 판 목록(`$WordVersions`)으로 되읽는다 — 묻는 것은 한 번이다.
# 설치 창에 칸을 두지 않는다 — 고를 것을 늘리지 않고, 심었으면 기록 한 줄이 그 뜻(사람이 PDF 를 열 때도 안내가 안 뜬다)을 밝힌다.
$WordPdfQuiet = @{ Office = 'HKCU:\Software\Microsoft\Office'; Name = 'DisableConvertPdfWarning' }
$WordVersions = @(Get-WordVersions)
if ($Uninstalling) {
  # 걷지 않는다 — 설치가 그 값을 바꿨는지 사람이 정했는지 가를 기록이 없다. 되돌리는 법은 안내 글이 든다.
  Write-Host '  워드 PDF 변환 안내 — 걷어내기는 건드리지 않음 (설치가 바꿨다는 기록이 없음 · 되돌리는 법은 UNINSTALL.md)'
} elseif (-not $WordVersions.Count) {
  Write-Host '  워드 PDF 변환 안내 — 워드가 없어 건너뜀'
} else {
  $wordDid  = @(Set-WordPdfQuiet $WordVersions)
  $wordSet  = @($wordDid | Where-Object { $_.Did -eq 'set' }  | ForEach-Object { $_.Version })
  $wordKept = @($wordDid | Where-Object { $_.Did -eq 'kept' } | ForEach-Object { $_.Version })
  $wordSaid = @()
  if ($wordSet.Count)  { $wordSaid += "끔 ($($wordSet -join ' · '))" }
  if ($wordKept.Count) { $wordSaid += "이미 꺼져 있음 ($($wordKept -join ' · '))" }
  if ($wordSet.Count) {
    Write-Host ('  워드 PDF 변환 안내 — ' + ($wordSaid -join ' · ') +
                ' — DRM 스킬이 숨겨진 워드로 PDF 를 열 때 이 안내 창에서 멈추지 않게 합니다. 직접 PDF 를 워드로 열 때도 이 안내는 더 이상 나오지 않습니다') -ForegroundColor Green
  } elseif ($wordKept.Count) {
    Write-Host ('  워드 PDF 변환 안내 — ' + ($wordSaid -join ' · '))
  }
  foreach ($wordFail in @($wordDid | Where-Object { $_.Did -eq 'failed' })) {
    Write-Host "  ! 워드 PDF 변환 안내 끄기 실패 ($($wordFail.Version)) — $(Say-Why $wordFail.Err)" -ForegroundColor Red
    $Fails.Add("워드 PDF 변환 안내 끄기 ($($wordFail.Version))")
  }
}

# ── 사외 Claude 구독 로그인 — **저장소와 세션 훅에 매지 않는다** ────────────
# 로그인은 클론한 저장소의 일이 아니다 — 저장소 칸을 비운 사람도 사외에서는 Claude CLI 자체의 자격이 필요하다. 세션 훅은 로그인한
#   Claude 세션이 열려야 돌므로 거기 두면 순서가 뒤집힌다. 비영속 VDI 가 로그인마다 부르는 이 설치기가 든다.
# 기존 로그인을 먼저 재고, 비었을 때만 브라우저 OAuth 를 띄우고 설치를 잇는다 — 사람이 브라우저에서 로그인하는 동안 설치를 세우지
#   않는다(GitHub 로그인 창과 같은 결). 섰나는 「마무리」 끝(검증 바로 앞)의 「Claude 구독 로그인 결과」 칸이 한 번 잰다(`$script:ClaudeLogin`). 사람이
#   안 누르는 것도 선택이라 안 선 것을 설치 실패로 세지 않는다.
# 띄운 로그인(숨은 `cmd` 와 그 아래 CLI)은 거두지 않는다 — 설치가 끝난 뒤에 브라우저에서 마쳐도 그 CLI 가 자격을 적는다.

$script:ClaudeLogin = $null
if ($offsite -and -not $Uninstalling) {   # 걷어내기는 사외로 보고 돌 뿐 로그인을 세우지 않는다
  Write-Host ''
  Write-Host '  Claude 구독 로그인' -ForegroundColor Cyan
  $loginTimedBefore = $script:ProbeTimedOut.Count
  if (-not (Test-Runs 'claude' '--version')) {
    Write-Host '  ! claude CLI 를 찾을 수 없어 로그인을 시작할 수 없음 — 위 CLI 설치 결과를 확인하세요' -ForegroundColor Yellow
  } elseif (Test-ClaudeLoggedIn) {
    Write-Host '  이미 로그인됨 (loggedIn=true)'
  } elseif ($script:ProbeTimedOut.Count -gt $loginTimedBefore) {
    # ⚠ **못 쟀으면 로그인 창을 안 띄운다** — 로그인이 선 PC 에 브라우저를 띄우게 된다(결정 0141 · 아래 gh 칸과 같은 규율).
    Write-Host '  ! 로그인 상태를 확인하지 못함 — 확인 명령이 제한 시간 안에 끝나지 않음 · 브라우저를 열지 않음' -ForegroundColor Yellow
    Write-Host '     새 터미널에서 claude auth status 로 확인하고, 로그인되어 있지 않으면 claude auth login 을 실행하세요'
  } elseif ($NightRun) {
    Write-Host '  ! 야간 자동 실행이라 로그인 브라우저를 열지 않음 — 다음 로그온이나 설치 창에서 엽니다' -ForegroundColor Yellow
  } elseif (-not (Test-Reach 'claude.ai:443')) {
    # 닿는지 먼저 잰다 — 로그인은 브라우저 콜백으로 끝나, 그 페이지에 못 닿으면 연 브라우저와 CLI 가 끝나지 않은 채 남는다. 닿는다고
    #   열린다는 보장은 없지만 못 닿으면 확실히 못 연다. 막혔다고 실패로 안 센다 — 로그인은 사람이 안 눌러도 되는 자리다.
    Write-Host '  ! claude.ai 에 연결할 수 없음 — 브라우저를 열지 않고 넘어감 (네트워크에서 차단됨)' -ForegroundColor Yellow
    Write-Host '     연결되는 네트워크에서 새 터미널에 claude auth login 을 실행하세요'
  } else {
    try {
      # PowerShell 에서 `claude`는 npm 이 만든 `claude.ps1`이 먼저 잡히지만, cmd 는
      # 그 파일을 실행할 수 없다. 같은 자리의 cmd shim 을 정확히 고른다.
      $cc = Get-Command claude.cmd -ErrorAction Stop
      # 설치 프로세스는 콘솔이 없고 stdin 도 NUL 이다. 로그인은 stdin 이 아니라
      # 브라우저 콜백으로 끝나므로 숨은 cmd 자식으로 띄워도 선다.
      $cmdArgs = '/d /s /c ""' + $cc.Source + '" auth login"'
      $script:ClaudeLogin = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\cmd.exe') `
                              -ArgumentList $cmdArgs -WindowStyle Hidden -PassThru
      Write-Host '  구독 계정 로그인 — 브라우저를 열었습니다 · 로그인을 완료해 주세요 · 설치는 계속 진행됩니다 (결과는 검증 앞에서 확인)' -ForegroundColor Yellow
    } catch {
      Write-Host "  ! 로그인을 시작하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
      Write-Host '     새 터미널에서 실행하세요: claude auth login'
    }
  }
}

} catch { Write-StepFault $_ }
Exit-Step 'keys'
}  # 걸음 문 「keys」

# ══ 걸음 「사내 연결」 ═════════════════════════════════════════════════════════════════════════
#   층 — 환경
#   하는 일 — 로컬 프록시와 그 감시 작업 · Codex · agy 회사 설정. 게이트웨이를 안 쓰는 자리에서는 사내에서 심은 Codex · agy 회사
#     연결을 걷는다
#   앞에서 받는 것 — 「키와 값」이 심은 주소 · 키(`$Planted`) · 게이트웨이를 쓰나(`$useGateway`) · 회사 설정 자리와 그 자
#     (`$CodexCfg` · `$AgyCfg` · `$CodexCfgMerge` · `$AgyProvider`)
#   안 하는 것 — Claude 홈 · 스킬
if (Test-StepOn 'site') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'site'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
Assert-StepsDone 'keys'   # 자리(`$useGateway`)와 심은 주소 · 키(`$Planted`)로 회사 설정을 심고 걷는다
# ── 로컬 프록시 — **사내에서 Claude Code 와 Codex 가 지나는 문** (결정 0041) ─────────────
# 왜 프록시인가 — 게이트웨이에 바로 붙으면 Claude Code 의 Read 그림이 안 실리고 WebSearch 가 0건이며 Opus 5 가 `temperature` ·
#   `top_p` 를 400 으로 거절한다(claude-config #226). Codex 의 내장 검색은 게이트웨이에 없는 경로로 나간다. 다 클라이언트 파일을
#   못 고치는 자리라 사이에 한 겹을 둔다. 안티그래비티는 이 문을 안 지나고 게이트웨이에 바로 붙는다(claude-config 결정 0203) —
#   프록시가 안 떠도 선다. 프록시가 무엇을 고치고 무엇은 안 건드리는지는 그 폴더의 README 가 든다(`posco/pgpt-proxy/`).
# 프록시는 로그 · pid 를 제 곁에 쓰므로 홈 사본(「공용 자산」 걸음이 까는 `~/.claude/posco/`)에서 바로 띄우지 않고 실행 폴더로
#   복사해 띄운다. 로그인마다 띄우는 것은 작업 스케줄러의 감시 작업(`$ProxyTaskName`)이고, 사용자 Run 키 등록은 걷는다.
# ⚠ **이미 도는 것을 함부로 안 죽인다.** 동료 설치본이 같은 프록시를 같은 포트에 띄워 둔 PC 가 있다. `/health` 의 판이 이 판
#   이상이면 그대로 쓰고, 낡았으면 그 포트를 잡은 파이썬만 끄고 새로 띄운다.
# 포트 · 주소는 심은 `ANTHROPIC_BASE_URL` 에서 판다 — 파일에 못박힌 18901 을 여기 또 적으면 사본이다.
# 문은 여러 번 두드린다 — 상류가 응답 전에 끊으면(앞단 · 게이트웨이 재시작) 프록시는 그 요청을 다시 보내지 않고 502 로 돌린다
#   (claude-config 결정 0202). 단발로 재면 상류의 운이 설치 판정이 된다.
$DoorTries = 3                          # 문을 두드리는 횟수 — 상류가 끊은 것만 다시 묻는다
$DoorGapMs = 700                        # 사이 쉼 — 상류가 숨을 고를 만큼

$proxyHealthUrl = $null
if ($wantProxy) {
  Write-Host ''
  Write-Host '  로컬 프록시' -ForegroundColor Cyan
  $proxySrc = Join-Path $Here $proxyRel
  $baseUrl  = $Planted['ANTHROPIC_BASE_URL']
  if (-not (Test-Path -LiteralPath $proxySrc)) {
    Write-Host "  ! 프록시 파일이 이 폴더에 없음 — $proxyRel" -ForegroundColor Red
    $Fails.Add('로컬 프록시 (파일 없음)')
  } elseif (-not $baseUrl) {
    Write-Host '  ! ANTHROPIC_BASE_URL 이 설정되지 않아 프록시 주소를 알 수 없음' -ForegroundColor Red
    $Fails.Add('로컬 프록시 (주소 없음)')
  } else {
    $u = $null
    try { $u = [Uri]$baseUrl } catch { }
    if (-not $u -or -not $u.IsLoopback) {
      # 주소가 루프백이 아니면 프록시를 띄워도 아무도 안 지난다 — 세우지 않고 말한다.
      Write-Host "  ! ANTHROPIC_BASE_URL 이 루프백 주소가 아님 ($baseUrl) — 프록시를 실행하지 않음" -ForegroundColor Yellow
      Write-Host '     프록시를 거치려면 설정 파일의 주소를 127.0.0.1 로 지정하세요 (결정 0041)'
    } else {
      $proxyHealthUrl = "http://$($u.Host):$($u.Port)/health"
      $pyw = Get-RealPythonW
      if (-not $pyw -or -not (Test-Path -LiteralPath $pyw)) {
        Write-Host '  ! pythonw.exe 를 찾지 못함 — 위 「프로그램」 단계의 Python 설치 결과를 먼저 확인하세요' -ForegroundColor Red
        $Fails.Add('로컬 프록시 (Python 없음)')
      } else {
        $proxyDir  = Join-Path $env:LOCALAPPDATA $ProxyDirName
        $proxyPath = Join-Path $proxyDir $ProxyFile
        $ourPair = Get-ProxyVer (Get-Content -LiteralPath $proxySrc -Raw -Encoding UTF8)
        $ourVer = '{0}.{1}' -f $ourPair[0], $ourPair[1]
        $watchdogSrc = Join-Path (Split-Path $proxySrc -Parent) 'watchdog.ps1'
        $watchdogPath = Join-Path $proxyDir 'watchdog.ps1'

        # ⚠ **판을 쓰기 앞에 견준다** — 실행 폴더에 둘 것은 그 폴더의 파일과 이 짐의 것 가운데 새 판이다. 견주기 전에 베끼면, 더 옛
        #   짐(남은 zip · 옛 바탕화면 폴더)을 직접 돌린 PC 에서 실행 폴더가 옛 판으로 덮여 감시자가 다음에 띄우는 것이 옛 판이 된다.
        #   도는 판은 끌지만 가른다 — 실행 폴더에 남을 판보다 낡았을 때만 끄고 그 판으로 새로 띄운다. 도는 판이 더 새로워도 실행 폴더는
        #   이 가름대로 둔다(감시자가 다시 띄울 것은 실행 폴더의 파일이다). 프록시와 감시자는 한 짐에서 온 짝이라 함께 둔다 — 실행 폴더의
        #   판을 두는 판은 감시자가 없을 때만 이 짐의 것을 놓는다.
        $keepPair = $null
        if (Test-Path -LiteralPath $proxyPath -PathType Leaf) {
          $diskPair = $null
          try { $diskPair = Get-ProxyVer (Get-Content -LiteralPath $proxyPath -Raw -Encoding UTF8) } catch { $diskPair = $null }
          if ($diskPair -and (($diskPair[0] -gt $ourPair[0]) -or (($diskPair[0] -eq $ourPair[0]) -and ($diskPair[1] -gt $ourPair[1])))) {
            $keepPair = $diskPair
          }
        }
        $setPair = if ($keepPair) { $keepPair } else { $ourPair }
        $setVer  = '{0}.{1}' -f $setPair[0], $setPair[1]
        $up = Get-ProxyHealth $proxyHealthUrl
        $start = $true
        $proxyStale = $false
        if ($up) {
          # 도는 판이 낸 `version` — `15.4` 꼴이거나, 이전 프록시 판의 정수 하나다(`ConvertFrom-ProxyHealthVer` 가 둘 다 받는다).
          $runVer = [string]$up.version
          if (Test-ProxyVerAtLeast (ConvertFrom-ProxyHealthVer $runVer) $setPair) {
            Write-Host "  이미 실행 중 — v$runVer · 그대로 사용"
            $start = $false
          } else {
            $proxyStale = $true
          }
        }
        New-Item -ItemType Directory -Path $proxyDir -Force | Out-Null
        if ($keepPair) {
          Write-Host "  실행 폴더 — $proxyDir (실행 폴더의 버전 v$setVer 이 설치 패키지의 v$ourVer 보다 새로워 덮어쓰지 않음)"
          if (-not (Test-Path -LiteralPath $watchdogPath) -and (Test-Path -LiteralPath $watchdogSrc)) {
            Copy-Item -LiteralPath $watchdogSrc -Destination $watchdogPath -Force
          }
        } else {
          Copy-Item -LiteralPath $proxySrc -Destination $proxyPath -Force
          if (Test-Path -LiteralPath $watchdogSrc) {
            Copy-Item -LiteralPath $watchdogSrc -Destination $watchdogPath -Force
          }
          Write-Host "  실행 폴더 — $proxyDir (v$ourVer)"
        }
        # ⚠ **새 파일을 놓은 뒤에 끈다** — 감시 작업(`$ProxyTaskName`)은 5초마다 프록시가 안 돌면 실행 폴더의 파일로 다시 띄운다. 끄고
        #   나서 베끼면 그 틈에 깬 감시자가 옛 파일을 띄우고, 이 판이 띄운 새 판은 포트를 기다리다(프록시의 bind 재시도 15초) 물러난다.
        if ($proxyStale) {
          Write-Host "  이전 버전 프록시 v$runVer 실행 중 — 종료하고 v$setVer 로 다시 실행합니다"
          Stop-ProxyOnPort $u.Port $ProxyFile
        }
        if ($start) {
          # 실행 폴더의 판(`$setPair`)이 도는 것을 봐야 띄웠다고 한다 — 떴나만 보면 옛 판이 그 포트를 쥔 채 초록이 된다. 옛 판이 보이면
          #   한 번 더 끄고 띄운다(이 판이 띄운 새 프로세스도 명령줄로 같이 꺼진다). 한 판의 기다림은 프록시의 bind 재시도(15초)를 넘긴다.
          $up = $null
          $atSet = $false
          for ($round = 1; $round -le 2; $round++) {
            if ($round -gt 1) {
              if ($atSet -or -not $up) { break }   # 다시 띄우는 것은 옛 판이 쥔 자리뿐이다 — 아예 안 떴으면 아래 줄이 말한다
              Stop-ProxyOnPort $u.Port $ProxyFile
            }
            Start-Process -FilePath $pyw -ArgumentList ('"' + $proxyPath + '"') -WindowStyle Hidden | Out-Null
            for ($i = 0; $i -lt 40 -and -not $atSet; $i++) {
              Start-Sleep -Milliseconds 500
              $up = Get-ProxyHealth $proxyHealthUrl
              $atSet = [bool]$up -and (Test-ProxyVerAtLeast (ConvertFrom-ProxyHealthVer ([string]$up.version)) $setPair)
            }
          }
          if ($atSet) { Write-Host "  실행함 — $($u.Host):$($u.Port) v$($up.version)" -ForegroundColor Green }
          elseif ($up) {
            $pidSaid = if ($up.pid) { " · PID $($up.pid)" } else { '' }
            Write-Host "  ! 이전 버전 v$($up.version) 이 계속 실행 중 — 종료하지 못함 (포트 $($u.Port)$pidSaid) · 실행 폴더는 v$setVer 라 다음 로그인부터 새 버전이 실행됩니다" -ForegroundColor Red
            $Fails.Add("로컬 프록시 (이전 버전 v$($up.version) 이 계속 실행 중)")
          }
          else {
            Write-Host "  ! 실행되지 않음 — $proxyDir\proxy.log 를 확인하세요 (다른 프로그램이 포트를 쓰고 있을 수 있음)" -ForegroundColor Red
            $Fails.Add('로컬 프록시 (실행 안 됨)')
          }
        }

        # 기존 HKCU\Run\PGPTProxy 일회성 등록은 제거하고, 작업 스케줄러 감시 작업으로 승격한다.
        $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
        try {
          if (Get-ItemProperty -Path $runKey -Name $ProxyRunName -ErrorAction SilentlyContinue) {
            Remove-ItemProperty -Path $runKey -Name $ProxyRunName -ErrorAction SilentlyContinue
            Write-Host "  기존 자동시작 — 제거함 (HKCU Run · $ProxyRunName)"
          }
        } catch { }

        try {
          # ── 이 감시자는 **창을 받을 자리 없이** 선다 ──────────────────────────────
          # ⚠ **`-WindowStyle Hidden` 은 이 자리에서 안 먹는다 — 숨기지 않고 창이 날 자리를 없앤다(`S4U`).** `powershell.exe` 는
          #   콘솔 프로그램이라 띄우는 자리에 콘솔이 붙고, 로그온 와중에는 숨기기가 그 붙임을 못 따라잡는다. `S4U` 는 그 세션에
          #   데스크톱이 없어 콘솔이 붙을 데가 없다(부팅 라인 `AtelierServer` 가 같은 꼴로 돈다).
          # ⚠ **창 핸들을 세어 재지 않는다.** 콘솔 창은 그 프로세스의 `MainWindowHandle` 로 안 올라오는 자리가 있어, 창 집합의
          #   차이로 보면 보이는 창이 떠 있는데도 「새 창 없음」이 나온다. 재려면 자식에게 `GetConsoleWindow` · `IsWindowVisible` 을
          #   직접 묻는다.
          # 이 감시자는 화면에 쓸 것이 없다 — 5초마다 프록시 생존만 보고 사유는 `watchdog.log` 에 적는다. 창이 남으면 내용 없이 안
          #   닫히는 창이 되어, 로그아웃까지 끝나기를 기다리는 창으로 읽힌다.
          $action = New-ScheduledTaskAction -Execute "powershell.exe" `
                      -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$watchdogPath`" -ProxyPath `"$proxyPath`" -PythonPath `"$pyw`""
          $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
          $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType S4U -RunLevel Limited
          $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
                        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)

          Register-ScheduledTask -TaskName $ProxyTaskName -Action $action -Trigger $trigger `
                                 -Principal $principal -Settings $settings `
                                 -Description "PGPT proxy watchdog supervisor" -Force | Out-Null
          # ⚠ **이미 도는 회차를 거절하는 것은 결함이 아니다 — 그 코드를 보고 작업을 다시 걸지 않는다.** 이 작업은 수명이 무한
          #   (`ExecutionTimeLimit` 0)이고 겹침 정책이 `IgnoreNew` 라, 앞 회차가 사는 중에 부르면 「요청을 거부했습니다」
          #   (`0x800710E0`)가 마지막 결과로 남는다 — 규칙대로 물러난 것이고 감시자는 멀쩡히 돈다.
          Start-ScheduledTask -TaskName $ProxyTaskName -ErrorAction SilentlyContinue
          Write-Host "  감시 작업 — 로그인할 때마다 창 없이 실행되도록 등록하고 시작함 (작업 스케줄러 · $ProxyTaskName)" -ForegroundColor Green
        } catch {
          Write-Host "  ! 감시 작업 스케줄러 등록 실패 — $(Say-Why $_)" -ForegroundColor Red
          $Fails.Add('로컬 프록시 (감시 작업)')
        }
      }
    }
  }
}

# ── Codex · 안티그래비티 설정 — **Codex 는 틀에서 파생한다** (결정 0041 · 0136) ─────────────
# 값을 여기 안 적는다 — 값 파일이 가리키는 틀(`#codex-config`)이 회사가 실제로 쓰는 설정의 사본이라, 틀을 고치면 설치가 따라온다.
# ⚠ **사람 것을 안 덮는다.** Codex 는 틀의 자리만 틀의 값으로 맞춘다(씨앗의 `codex-config-merge.py` — 무엇을 어떻게
#   맞추나는 그 머리말이 든다). 그 파일에는 Codex 가 적는 훅 · 폴더 신뢰와 사람 키도 살아, 통째로 갈면 그것이 사라진다.
#   파일이 없을 때만 틀을 그대로 쓴다.
# ⚠ **문에 두 제품을 다 적는다 — 안티그래비티가 이 칸 안에 산다.** 문이 Codex 만 물으면 안티그래비티만 켠
#   자리에서 칸이 통째로 건너뛰어지는데, 끝의 검증은 `$wantAgy` 로 따로 물어 그 항목이 늘 빨갛게 끝난다.
# 이 판이 회사 키로 안 세우는 도구는 사내에서 심은 연결을 걷는다 — 아래 「안 세우는 도구」 칸이 까닭을 든다.
if ($useGateway -and ($wantCodex -or $wantAgy)) {
  Write-Host ''
  # 제목은 이번에 실제로 서는 것만 든다 — 안 켠 제품 이름을 부르면 그것도 깔린 줄로 읽힌다.
  $cfgWho = @()
  if ($wantCodex)  { $cfgWho += 'Codex' }
  if ($wantAgy)    { $cfgWho += '안티그래비티' }
  Write-Host ('  ' + ($cfgWho -join ' · ') + ' 설정') -ForegroundColor Cyan
  $noBom = New-Object Text.UTF8Encoding($false)
  if ($wantCodex) {
    $src = Join-Path $Here $codexTpl
    $dst = $CodexCfg
    # python 은 병합기를 부를 갈래에서만 세 값으로 묻는다 — 못 잰 것을 「python 없음」 빨강으로 읽지 않는다(결정 0141)
    $cmPython = if ((Test-Path -LiteralPath $src) -and (Test-Path -LiteralPath $dst) -and (Test-Path -LiteralPath $CodexCfgMerge)) { Measure-Runs 'python' '--version' } else { '' }
    if (-not (Test-Path -LiteralPath $src)) {
      Write-Host "  ! Codex 설정 템플릿이 이 폴더에 없음 — $codexTpl" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 없음)')
    } elseif (-not (Test-Path -LiteralPath $dst)) {
      $w = Write-FileSafely $dst ($noBom.GetBytes([string](Get-Content -LiteralPath $src -Raw -Encoding UTF8))) $null
      if ($w.Did -ceq 'written') { Write-Host '  Codex config.toml — 템플릿으로 저장함 (키는 파일이 아니라 OPENAI_API_KEY 에서 읽음)' -ForegroundColor Green }
      elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! Codex config.toml — $($w.Why) · 현재 내용 유지 (다음 설치에서 템플릿 항목을 맞춤)" -ForegroundColor Yellow }
      else { Write-Host "  ! Codex config.toml — 템플릿으로 저장하지 못함 ($($w.Why))" -ForegroundColor Red; $Fails.Add('Codex 설정 (템플릿 저장 실패)') }
    } elseif (-not (Test-Path -LiteralPath $CodexCfgMerge)) {
      Write-Host "  ! Codex config.toml — 템플릿 병합 도구가 이 폴더에 없어 변경하지 않음 ($CodexCfgMerge)" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 병합 도구 없음)')
    } elseif ($cmPython -eq 'unmeasured') {
      Add-UnmeasuredStep 'Codex config.toml 템플릿 적용' 'python --version' '적용도 건너뛰기도 하지 않음'
    } elseif ($cmPython -ne 'yes') {
      Write-Host '  ! Codex config.toml — python 이 실행되지 않아 템플릿을 적용하지 못함 (변경하지 않음)' -ForegroundColor Red
      $Fails.Add('Codex 설정 (python 없음)')
    } else {
      $cmLog = [IO.Path]::GetTempFileName()
      $cmRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $dst, '--template', $src) $cmLog
      $cmOut = @(Get-Content -LiteralPath $cmLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($cmRc -ne 0) {
        Write-Host '  ! Codex config.toml — 템플릿을 적용하지 못함 · 파일은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $cmLog
        $Fails.Add('Codex 설정 (템플릿 병합 실패)')
      } elseif ($cmOut -contains 'CHANGED=1') {
        $cmSet = @($cmOut | Where-Object { $_ -like 'SET=*' } | ForEach-Object { $_.Substring('SET='.Length) })
        Write-Host "  Codex config.toml — 템플릿 항목을 적용함 ($($cmSet -join ' · ')) · 다른 키와 표는 그대로 유지" -ForegroundColor Green
        $cmBak = @($cmOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($cmBak) { Write-Host "     변경 전 파일은 $($cmBak.Substring('BACKUP='.Length)) 에 백업함" }
      } else {
        Write-Host '  Codex config.toml — 이미 설정됨'
      }
      Remove-Item -LiteralPath $cmLog -ErrorAction SilentlyContinue
    }
  }
  # ── 안티그래비티 — **로그인 대신 회사 키로 세운다** (claude-config #62) ─────────
  # 손잡이는 확장이 아니라 `agy` 가 든다 — 확장 설정에는 주소 자리가 없고, `agy` 는 `modelProvider: "gemini"` 를 두고
  #   `GEMINI_API_KEY` 를 환경에 두면 로그인 없이 서며 `GOOGLE_GEMINI_BASE_URL` 로 주소를 돌린다(`agy` 체인지로그).
  # ⚠ **키를 이 파일에 안 쓴다**(PAISetup #2) — 평문 키는 새는 자리만 늘린다. `agy` 는 `GEMINI_API_KEY` 를 환경에서 읽고,
  #   「회사 키의 다른 이름 둘」 칸이 그 이름을 이미 심는다. 여기 쓸 것은 인증 방식 한 줄뿐이다.
  # 주소도 여기 안 쓴다 — `agy` 는 `GOOGLE_GEMINI_BASE_URL` 을 환경에서 읽어 「값 파일이 든 나머지 이름」 칸이 심은 값을 그대로
  #   본다. 파일에 또 적으면 같은 사실이 두 자리에 산다.
  # 사람 것은 둔다 — 우리가 더하는 것은 `modelProvider` 하나다. 그 줄을 지우면 로그인 갈래로 돌아간다(`agy` 문서).
  if ($wantAgy) {
    $dst = $AgyCfg
    $a = $null
    $agyOld = $null
    $agyBroken = $false
    if (Test-Path -LiteralPath $dst) {
      try { $agyOld = [IO.File]::ReadAllBytes($dst); $agyText = Read-TextOf $agyOld; if ($agyText.Trim()) { $a = $agyText | ConvertFrom-Json } } catch {
        Write-Host '  ! 안티그래비티 settings.json 을 읽지 못함 (형식 오류) — 변경하지 않음' -ForegroundColor Red
        $Fails.Add('안티그래비티 설정 (settings.json 형식 오류)')
        $agyBroken = $true
      }
    } else { $a = [pscustomobject]@{} }
    if (-not $agyBroken) {
      # 맞나는 그 키 하나를 보고 가른다 — 통째 JSON 글을 견주지 않는다. `Add-Member -Force` 는 있던 키를 지우고 끝에 다시 붙여, 값이
      #   같아도 그 키가 끝이 아니면 글이 달라져 매번 다시 쓰게 된다(PAISetup #38). 있으면 그 자리에서 값만 고쳐 사람 키의 차례를 둔다.
      if ($null -eq $a) { $a = [pscustomobject]@{} }   # 빈 파일은 `ConvertFrom-Json` 이 아무것도 안 낸다
      $mp = $a.PSObject.Properties['modelProvider']
      if ($mp -and $mp.Value -is [string] -and $mp.Value -ceq $AgyProvider) {
        Write-Host '  안티그래비티 settings.json — 이미 설정됨'
      } else {
        if ($mp) { $mp.Value = $AgyProvider } else { $a | Add-Member -NotePropertyName 'modelProvider' -NotePropertyValue $AgyProvider }
        $after = $a | ConvertTo-Json -Depth 10
        $w = Write-FileSafely $dst ($noBom.GetBytes($after)) $agyOld
        if ($w.Did -ceq 'written') { Write-Host '  안티그래비티 settings.json — 저장함 (modelProvider · 키와 주소는 환경 변수에서 읽음)' -ForegroundColor Green }
        elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! 안티그래비티 settings.json — $($w.Why) · 현재 내용 유지 (다음 설치에서 맞춤)" -ForegroundColor Yellow }
        else { Write-Host "  ! 안티그래비티 settings.json 을 저장하지 못함 — $($w.Why)" -ForegroundColor Red; $Fails.Add('안티그래비티 설정 (저장 실패)') }
      }
    }
  }
}
# ── 안 세우는 도구 — **사내에서 심은 회사 연결을 걷는다** (PAISetup #44 · #59) ─────────
# 그 도구를 회사 키로 안 세우는 판(`$wantNeed` 의 그 칸이 거짓 — 사외이거나, 사내에서 그 제품을 껐거나 짐이 `#codex-config` 를 뺐다)은
#   그 연결이 읽는 회사 키 사본이 없다 — 사외는 「사외로 간 자리의 사내 잔재」 칸이, 사내는 「안 세우는 회사 키 이름」 칸이 걷는다.
#   설정 파일의 연결이 남으면 Codex 는 사외에서 닿지 않는 주소로, 사내에서 키 없이 게이트웨이로 가고 agy 는 키가 없어 안 떠, 로그인을
#   해도 안 선다. 그래서 문은 키 사본을 걷는 문과 같은 `$wantNeed` 다 — 다른 문을 물으면 한쪽만 걷힌다.
# ⚠ **우리 값 그대로인 것만 걷는다** — 무엇을 심었나의 기록이 없어 값이 회사 값과 같다는 것이 근거다. Codex 는 병합기의 걷기 판
#   (`--remove-provider` — 무엇을 걷고 무엇을 두나는 그 머리말)이, agy 는 `modelProvider` 가 회사 값이고 남은 키가 회사 키이거나 없을
#   때만(`Test-AgyCompanyLink` — 그 값은 사람의 API 키 갈래이기도 하다). 사람이 고친 값은 두고 그 이름을 댄다. 남은 키를 읽는 것은
#   키 사본을 걷는 칸(「키와 값」)이 이 걸음 앞에 돌아서다.
# 고른 제품을 따로 안 묻는다 — 연결은 파일에 남아 그 도구를 다시 띄우는 날 살아난다. 파일이 없으면 짓지 않는다. 짐에 회사 틀이 없으면
#   무엇이 회사 값인지 몰라 Codex 는 안 건드린다. 그 도구를 다시 회사 키로 세우는 판이 위 칸에서 다시 심는다.
if (-not ($wantNeed['codex'] -and $wantNeed['gemini'])) {   # 둘 가운데 하나라도 회사 키로 안 세운다
  $offCodex = [bool]((-not $wantNeed['codex']) -and $codexTpl -and (Test-Path -LiteralPath $CodexCfg -PathType Leaf))
  $offAgy   = [bool]((-not $wantNeed['gemini']) -and (Test-Path -LiteralPath $AgyCfg -PathType Leaf))
  if ($offCodex -or $offAgy) {
    Write-Host ''
    # 제목은 이번에 걷기를 보는 도구만 든다 — 사내에서 세우는 도구 이름을 부르면 그것도 걷힌 줄로 읽힌다.
    $offWho = @()
    if ($offCodex) { $offWho += 'Codex' }
    if ($offAgy)   { $offWho += '안티그래비티' }
    Write-Host ('  ' + ($offWho -join ' · ') + " 회사 연결 ($OffLinkWhy)") -ForegroundColor Cyan
  }
  if ($offCodex) {
    $src = Join-Path $Here $codexTpl
    $ocPython = if ((Test-Path -LiteralPath $src) -and (Test-Path -LiteralPath $CodexCfgMerge)) { Measure-Runs 'python' '--version' } else { '' }
    if (-not (Test-Path -LiteralPath $src)) {
      Write-Host "  ! Codex config.toml — 회사 설정 템플릿이 이 폴더에 없어 회사 연결이 남아 있는지 확인하지 못함 · 변경하지 않음 ($codexTpl)" -ForegroundColor Yellow
    } elseif (-not (Test-Path -LiteralPath $CodexCfgMerge)) {
      Write-Host "  ! Codex config.toml — 템플릿 병합 도구가 이 폴더에 없어 회사 연결을 제거하지 못함 ($CodexCfgMerge)" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 병합 도구 없음)')
    } elseif ($ocPython -eq 'unmeasured') {
      Add-UnmeasuredStep 'Codex 회사 연결 제거' 'python --version' '제거도 건너뛰기도 하지 않음'
    } elseif ($ocPython -ne 'yes') {
      Write-Host '  ! Codex config.toml — python 이 실행되지 않아 회사 연결을 제거하지 못함 · 남아 있으면 Codex 가 로그인 대신 그 연결을 써서 실패합니다' -ForegroundColor Yellow
    } else {
      $cmLog = [IO.Path]::GetTempFileName()
      $cmRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $CodexCfg, '--template', $src, '--remove-provider') $cmLog
      $cmOut = @(Get-Content -LiteralPath $cmLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($cmRc -ne 0) {
        Write-Host '  ! Codex config.toml — 회사 연결을 제거하지 못함 · 파일은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $cmLog
        $Fails.Add('Codex 설정 (회사 연결 제거 실패)')
      } else {
        if ($cmOut -contains 'CHANGED=1') {
          $cmUnset = @($cmOut | Where-Object { $_ -like 'UNSET=*' } | ForEach-Object { $_.Substring('UNSET='.Length) })
          Write-Host "  Codex config.toml — 회사 연결을 제거함 ($($cmUnset -join ' · ')) · 다른 키와 표는 그대로 유지" -ForegroundColor Green
          $cmBak = @($cmOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
          if ($cmBak) { Write-Host "     변경 전 파일은 $($cmBak.Substring('BACKUP='.Length)) 에 백업함" }
        } else {
          Write-Host '  Codex config.toml — 회사 연결 없음'
        }
        $cmKept = @($cmOut | Where-Object { $_ -like 'KEPT=*' } | ForEach-Object { $_.Substring('KEPT='.Length) })
        # 틀과 다른 표는 사람이 고친 것만이 아니다 — 옛 판의 틀이 심은 표도 틀의 값이 바뀐 뒤에는 다르다. 그래서 고친 사람을 단정하지
        #   않고 한 판에 한 줄로만 댄다.
        if ($cmKept.Count) {
          Write-Host "  ! Codex config.toml — 회사 제공자 표에 템플릿과 다른 키가 있어 표는 유지 ($($cmKept -join ' · ')) · 사용자가 고쳤거나 이전 버전 템플릿입니다. 맨 위의 회사 제공자 선택(model_provider)은 제거합니다 — 그 표를 고르는 프로필이 있으면 직접 고치세요" -ForegroundColor Yellow
        }
      }
      Remove-Item -LiteralPath $cmLog -ErrorAction SilentlyContinue
    }
  }
  if ($offAgy) {
    $a = $null
    $agyOld = $null
    $agyBroken = $false
    try { $agyOld = [IO.File]::ReadAllBytes($AgyCfg); $agyText = Read-TextOf $agyOld; if ($agyText.Trim()) { $a = $agyText | ConvertFrom-Json } } catch {
      Write-Host '  ! 안티그래비티 settings.json 을 읽지 못함 (형식 오류) — 변경하지 않음' -ForegroundColor Red
      $Fails.Add('안티그래비티 설정 (settings.json 형식 오류)')
      $agyBroken = $true
    }
    $mp = if ($a) { $a.PSObject.Properties['modelProvider'] } else { $null }
    if (Test-AgyCompanyLink $a) {
      $a.PSObject.Properties.Remove('modelProvider')
      $w = Write-FileSafely $AgyCfg ((New-Object Text.UTF8Encoding($false)).GetBytes(($a | ConvertTo-Json -Depth 10))) $agyOld
      if ($w.Did -ceq 'written') { Write-Host '  안티그래비티 settings.json — 회사 연결(modelProvider)을 제거함 · 처음 실행할 때 Google 로그인으로 사용합니다' -ForegroundColor Green }
      elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! 안티그래비티 settings.json — $($w.Why) · 현재 내용 유지 (다음 설치에서 제거)" -ForegroundColor Yellow }
      else { Write-Host "  ! 안티그래비티 settings.json — 회사 연결을 제거하지 못함 ($($w.Why))" -ForegroundColor Red; $Fails.Add('안티그래비티 설정 (회사 연결 제거 실패)') }
    } elseif ($mp -and $mp.Value -is [string] -and $mp.Value -ceq $AgyProvider) {
      Write-Host '  안티그래비티 settings.json — modelProvider 유지 · GEMINI_API_KEY 가 회사 키가 아니라 사용자 본인의 API 키로 판단'
    } elseif (-not $agyBroken) {
      Write-Host '  안티그래비티 settings.json — 회사 연결 없음'
    }
  }
}

} catch { Write-StepFault $_ }
Exit-Step 'site'
}  # 걸음 문 「site」

# ══ 걸음 「Claude 홈 설정」 ═════════════════════════════════════════════════════════════════════
#   층 — 홈
#   하는 일 — `~/.claude/settings.json` 의 기능 스위치 · 모델 목록 · WebFetch 검증 건너뛰기 · 기본 권한 모드와 허용 규칙(러너 허락 포함) ·
#     서브에이전트 캐시 수명(env) · 메인 대화 캐시(env · 게이트웨이 자리) ·
#     env 밀기와 걷기 · 걷힌 Tavily 안내 걷기. 심은 것은 장부(`$ClaudePlantLedger`)에 적고, 선언에서 빠진 우리 것은 장부로 걷는다
#   앞에서 받는 것 — 「키와 값」의 심은 값(`$Planted`) · 값 파일(`$fromFile` · 짐의 값 파일 이름 `$DistNames` · 그 파일이 있나 `$DistComplete`) ·
#     게이트웨이를 쓰나 · settings 에 안 밀 이름 · 회사 키로 아는 값(`Test-CompanyKey`) · 우리 게이트웨이 주소(`$OurGatewayUrls`) · 고른 제품
#     (`$hostClaude`) · 칸 없이 까는 스킬 표(`$FreeSkills`) · 맡기기 러너 값의 두 자리 표(`$AgyModelVarsBySite` · `$CcBgVarsBySite`) ·
#     기능 스위치와 홈 설정 씨앗(`$Features` · `$HomeSeed`)
#   안 하는 것 — 스킬 · 규범 · 훅 등록. 훅 등록은 「도구별 홈」의 손(`tool-homes.py`)이 이 걸음이 쓴 파일 위에 놓는다
#   ⚠ **이 설치기가 이 파일을 쓰는 자리는 이 걸음 하나다** — 손이 놓은 뒤에 이 걸음의 `$cfg`(손 앞에서 읽은 것)로 다시 쓰면 손이
#     놓은 등록이 그 앞 판으로 되돌아간다. 이 파일을 고칠 일은 여기서 하고 손 앞에서 한 번 쓴다
# 씨앗은 없을 때만 깐다 — 사람이 앱에서 바꾼 값을 재실행이 지우면 안 된다. 담는 것도 공용으로 서는 것뿐이다 — `permissions` 는
#   특정 저장소의 스크립트 이름을 들어 씨앗에서 안 옮긴다. 이 걸음이 `permissions` 에 심는 것은 아래 `$ClaudeHomePlants` 표뿐이다 —
#   러너는 이 설치기가 까는 스킬이라 그 이름은 배포본이 낸 길이다.
# `env` 칸은 다르다 — 값 파일이 `#settings-env` 를 들면 있는 파일에도 민다(몸통은 자리 이름을 모른다). 사내에서는 환경변수와 이
#   파일을 둘 다 봐야 한다 — 환경변수만 두면 모델 고르는 자리가 엉뚱한 값으로 서고, 파일만 두면 같은 변수를 읽는 다른 앱이 키를
#   잃는다. 값의 진본은 `install.env` 하나고 여기로는 파생해 밀려온다.
# ⚠ **그 안에서 키는 안 민다 — `$SettingsEnvSkip`.** 이 파일은 설정 저장소가 동기화하는 종류라, 여기 든 값은 평문으로 저장소까지
#   흘러간다. 키를 읽는 세 이름은 사용자 환경변수가 이미 들고(「회사 키의 다른 이름 둘」 칸) CLI 는 거기서 읽는다 — 주소 · 모델은
#   밀고 토큰과 그 별명 둘은 뺀다(PAISetup #2).
# 맡기기 러너 값(두 자리 표 `$AgyModelVarsBySite` · `$CcBgVarsBySite` 의 이름)도 안 민다 — 러너는 사용자 환경변수를 읽어 여기 둘
#   까닭이 없고, 여기 든 값은 CLI · VS Code 세션에서 물려받은 값을 이겨 그 세션이 띄운 러너가 이 사본으로 나간다. 장부가 서기 전 판이
#   민 사본은 장부 밖이라, 아래 「러너 값 사본」 칸이 오늘 표의 값으로 가른다(PAISetup #41).
if (Test-StepOn 'home') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'home'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
Assert-StepsDone 'keys'   # 자리 · 심은 값 · 안 밀 이름 목록(키 · 러너 값 · 사람이 친 값)으로 settings.json 에 밀고 걷는다
$homeCfg = Join-Path $homeDir 'settings.json'
$homeAt  = ConvertTo-LedgerAt $homeCfg
New-Item -ItemType Directory -Path $homeDir -Force | Out-Null
$Ledger = Read-RunLedger $ClaudePlantLedger

# 읽기 — 바이트를 한 번 읽어 그 글을 고치고, 쓸 때 그 바이트와 다시 견준다(`Write-FileSafely`). 빈 파일은 빈 표로 읽는다 — 반쪽 쓰기의
#   가장 흔한 끝이 빈 파일이라, 「있음」으로 읽고 이 칸을 건너뛰면 사람이 둔 것을 잃은 자리가 그대로 남는다(PAISetup #44 ⑱).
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
  # 새 파일에 옮기는 것은 이 걸음이 고른 씨앗의 맨 위 키뿐이다(`$HomeSeedKeys` — 이름은 여기, 값은 씨앗 `$HomeSeed` · PAISetup #47 ⑦). 씨앗은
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

# ── 기본 권한 모드 · 허용 규칙 — 심는 표 (claude-config #147 · claude-config #142 ㉲ · PAISetup #50)─────────────────────────────────────────
# 기본 권한 모드(`permissions.defaultMode = bypassPermissions` — 권한 무시)는 Claude 를 고르면 심는다. 묻지도 분류기로 가르지도 않아
#   서브에이전트도 멈추지 않는다 — 편집 자동 승인(`acceptEdits`)은 허락 목록 밖 셸 명령마다 사람에게 물어 레인이 거기서 멈추고, 자동
#   모드(`auto`)는 회사 게이트웨이에서 분류기 판정이 끊겨 헛 멈춘다. 판이 값을 바꾸면 장부에 든 옛 우리 값 그대로인 것만 새 값으로
#   간다. 러너를 부르는 Bash 명령의 허락은 그 러너 스킬이 Claude 홈에 서는 조건(`$FreeSkills` 의 Claude 칸)에서 심는다 — 허락이 없으면
#   스킬이 시킨 호출마다 묻거나(편집 자동 승인) 분류기가 막는다(자동 모드 · claude-config #142).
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
#   들면 안 된다(결정 0112 · 갈 곳 표 손 검사 ⑰).
# `Env` 인 줄은 `permissions` 밖, 이 파일의 `env` 칸에 서는 이름이다 — 같은 guard 꼴 · 같은 장부(자리 settings-env · 심은 손 `plants-env`)로
#   심고 걷는다. 서브에이전트 캐시 수명(`CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL = 1h` · Claude Code 2.1.242 부터)이 그 줄이다. 서브에이전트 · 맡긴
#   레인은 구독에서도 캐시가 5분이라(메인 대화는 1시간), 사람이 몇 분 사이를 두고 레인에 말을 이으면 이어 받을 때마다 대화 전체를 캐시 없이 다시
#   읽는다. 1시간은 캐시 쓰기 값이 더 비싸 한 시간 안에 다시 잇는 레인에서 값을 한다. 설정 키(`subagentPromptCacheTtl`)가 아니라 환경변수로 두는
#   것은 레인을 잇는 훅이 같은 값을 환경에서 읽기 때문이다 — 하네스도 환경변수를 그 키보다 먼저 본다(`FORCE_PROMPT_CACHING_5M` 만 이긴다).
# ⚠ **사람이 둔 그 설정 키는 지우지 않고 이기지도 않는다** — 환경변수가 키를 이기므로, 키가 우리 값과 다른 값으로 서 있으면 그 사람의 선택으로
#   보고 이 이름을 안 심는다(`Yield` · 이미 심은 우리 값은 장부로 걷는다). 같은 값이면 심는다 — 훅이 환경에서 그 값을 읽는다.
# 그 줄은 게이트웨이를 안 쓰는 자리(사외)에만 심는다. 게이트웨이를 쓰는 자리(`$useGateway`)에는 서브에이전트도 메인 대화
#   (`ENABLE_PROMPT_CACHING_1H`)도 1시간을 안 심는다 — 1시간 캐시 쓰기는 기본 입력의 2배(5분은 1.25배)라 같은 접두사가 5–60분 사이를 두고 다시
#   갈 때만 값을 하는데, 그 게이트웨이가 1시간을 지키는지는 안 쟀다(`posco/ENV-posco.md` 「아직 안 잰 것」 · 결정 0174). 그 자리에서는 장부에 든
#   우리 값만 걷히고, 사람이 둔 값은 장부에 없어 그대로 선다.
# 붙인 폴더의 지시 글(`CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD = 1`)도 `Env` 줄이다. 세션에 다른 저장소를 붙이면(VS Code 작업 영역의
#   다른 폴더 · `--add-dir`) Claude 는 그 폴더의 스킬은 싣지만 `.claude/CLAUDE.md` 는 이 이름이 있을 때만 싣는다. 자리와 무관하게 Claude 를
#   고르면 심는다.
$ClaudeHomePlants = @(
  @{ Label = '기본 권한 모드';            Key = 'defaultMode'; Value = 'bypassPermissions'; Want = [bool]$hostClaude }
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

  # 클라이언트 기능 스위치 — 자리도 값 파일도 안 탄다. 선언은 홈 설정 씨앗의 `env`(`$Features`)이고, 씨앗에서 뺀 스위치는 장부로 걷는다(PAISetup #44 ⑨).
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
  # ⚠ **사람이 둔 목록은 안 덮고 안 걷는다** — 우리 것은 장부에 든 목록 그대로인 것뿐이다(PAISetup #44 ⑫). 판이 목록을 바꾸면 장부의 옛 목록
  #   그대로인 것만 새 목록으로 간다. 장부를 처음 세우는 판은 옛 판처럼 덮고 적는다 — 옛 판이 둔 목록은 기록이 없어 사람 것과 못 가르고,
  #   그대로 두면 옛 판의 목록이 사람 것으로 굳는다.
  $pickWant = [ordered]@{}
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

  # WebFetch 검증 건너뛰기 — **사내 자리에만 켠다** (claude-config #118 · 결정 0087).
  # 사내 망이 `api.anthropic.com` 을 SNI 로 끊어, WebFetch 가 가져오기 전에 묻는 Anthropic 차단 목록 조회
  # (`/api/web/domain_info`)가 늘 져 열리는 주소도 못 가져온다. 이 키가 그 조회를 건너뛴다(Claude Code 설정 스키마의 키 · 2.1.293 에서 확인).
  # ⚠ **망 자리로 가른다 — 게이트웨이가 아니다.** 끊는 것은 사내 망 장비라 `$inside` 를 본다.
  # 잃는 것은 Anthropic 의 페치 차단 목록 검사다 — 그래서 사외에서는 안 켜고, 우리가 켠 값(참)이 남았으면 걷는다(거짓이나 다른 값은 사람이
  #   둔 것이라 안 건드린다).
  $skipOn = $cfg.PSObject.Properties['skipWebFetchPreflight'] -and ($cfg.skipWebFetchPreflight -eq $true)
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

  # 기본 권한 모드 · 허용 규칙 · env 의 이름 — 위 표(`$ClaudeHomePlants`)대로 장부 손이 심고 장부에 든 우리 것만 걷는다(guard 꼴 · 표의 값이 바뀌면
  #   장부의 옛 우리 값 그대로인 것만 새 값으로 간다). `permissions` 가 표가 아니거나 `allow` 가 목록이 아니면 그 칸을 안 건드리고 장부는
  #   잇는다 — 사람이 고친 뒤 다음 설치가 맞춘다. 장부는 설정을 쓴 뒤에 쓴다(이 걸음 끝).
  $permWant = [ordered]@{}; $allowWant = [ordered]@{}; $envWant = [ordered]@{}
  foreach ($p in @($ClaudeHomePlants | Where-Object { $_.Want })) {
    if ($p.Env) {
      if ($p.Yield -and $cfg.PSObject.Properties[$p.Yield] -and -not (Test-SameText ([string]$cfg.($p.Yield)) $p.Value)) {
        Write-Host "  $($p.Label) — 사용자가 설정한 $($p.Yield)($($cfg.($p.Yield)))가 있어 $($p.Key) 를 설정하지 않음 (그 키가 우선함)"; continue
      }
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

  # 러너 값 사본 — 이 파일에 맡기기 러너 이름(`$RunnerEnvValues`)이 있으면 판마다 맞춘다. 이 칸은 그 이름을 안 밀지만, 그 이름을
  #   밀던 판(장부가 서기 전)이 남긴 줄이나 사람이 넣은 줄이 있을 수 있다.
  # ⚠ **`$Planted` 도 `#settings-env` 도 안 묻는다.** 사용자 환경이 이미 맞는 재설치는 아무것도 안 심어, 심은 이름만 훑는 꼴로는 바로
  #   그 판에 사본이 그대로 남는다.
  # 우리 것이라는 근거는 값이다 — 두 자리 표 어느 쪽이든 그 이름의 값과 글자까지 같으면 걷는다. 다르면 사람이 고른 값으로 보고 둔 채
  #   알린다 — 사람의 선택이 이기고 실패가 아니다. 이 파일의 값이 이기므로 그 세션의 러너가 그 값으로 나간다는 것까지 말한다.
  # ⚠ **알리는 것은 한 번이다(PAISetup #44 ②)** — 알린 값은 장부에 `seen` 으로 적고, 그 값 그대로면 다음 판은 다시 안 알린다. 값이
  #   바뀌거나 사라지면 그 기록을 뺀다(다시 서면 다시 알린다).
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

  # 안 밀기로 한 이름(`$SettingsEnvSkip` — 회사 키와 그 별칭 둘)이 남아 있으면 걷는다 — 심는 자리를 줄였으면 걷는 자리가 선다. 안
  #   걷으면 그 이름을 밀던 배포본으로 깐 기계는 키를 그대로 든다. 여기는 이름 대신 자리가 물러난 것이다.
  # ⚠ **회사 키일 때만 걷고, 이번 판에 심었나는 안 묻는다.** 우리 것인가는 값이 가른다(`Test-CompanyKey` · 「키와 값」의 「회사 키」
  #   칸) — 심은 이름만 훑으면 그 도구를 안 세우는 판과 사외 판에 회사 키가 이 파일에 남는다. 다른 값은 사람 것이다. 이번에 심은
  #   이름이면 이 파일의 값이 이겨 방금 심은 키를 가리므로 빨갛게 문다. 안 심은 이름은 두고 이름을 댄다(`ANTHROPIC_` 는 아래 「홀로
  #   있다」 칸이 든다). 키는 장부 밖이다 — 평문을 하나 더 두지 않는다.
  # 이 파일에서 우리 주소와 짝으로 선 키(사외 판)는 「키와 값」의 「회사 키」 칸이 이미 회사 키로 세우고 덩이에 두었다.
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

  # 사외면 프록시 주소와 사내 전용 이름도 이 파일에서 걷는다 — 걷는 자리가 둘이라는 말이 여기에도 선다. 밀기는 더하기만 해서
  #   안 밀기로 한 이름은 스스로 사라지지 않고, 아래 「홀로 있다」는 `ANTHROPIC_` 만 물어 `GOOGLE_GEMINI_BASE_URL` 같은 것을 못 잡는다.
  # ⚠ **걷어도 되나는 `Test-OurGatewayUrl` · `Test-OurProxyEntry` · `Test-OurInsideOnlyEntry` 가 판다 — 「사외로 간 자리의 사내 잔재」
  #   칸과 같은 문이다.** 판정을 여기 따로 적으면 이름 울타리가 한쪽에서 빠져 남의 값을 지운다. 왜 그 물음인지는 그 함수 머리가 든다.
  #   게이트웨이 주소는 「키와 값」이 사외에서 값 파일 표(`$fromFile`)에서 버린 이름이라 `Test-OurProxyEntry` 로는 못 가르고, 「회사 키」
  #   칸이 모은 우리 주소(`$OurGatewayUrls`)와 글자로 견준다. 다른 주소는 루프백이어도 두고, 아래 「홀로 있다」가 그 이름을 댄다.
  #   이 칸이 든 이름(짐의 값 파일이 든 이름 가운데 이 자리가 안 심은 것)은 아래 「env 밀기」의 장부 손이 기록만 잇는다.
  # ⚠ **훑는 목록을 먼저 뜬다** — 도는 중에 지우면 열거가 깨진다.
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

  # env 밀기 — 선언은 이번 판에 사용자 환경에 심은 값(`$Planted`)에서 키 · 맡기기 러너 값 · 물음에 사람이 친 값을 뺀 것이다(`#settings-env = yes` 일 때만 ·
  #   PAISetup #44 ①). 장부 손이 민 것을 적고, 선언에서 빠진 우리 값(값 파일 · 표에서 걷힌 이름 · `#settings-env` 를 뺀 판 · 이 자리가 안
  #   심는 이름)을 장부의 그 값 그대로일 때 걷는다(⑦ ⑧). 사외 판에서 짐의 값 파일이 든 이름인데 이 자리가 안 심은 것은 바로 위 칸이 값으로
  #   가른다 — 장부는 기록만 잇는다(`-Owned`). 짐의 값 파일이 없는 판은 걷지 않는다(`$DistComplete`).
  # 게이트웨이에서 그 값이 세션에 실제로 이기나는 사내 PC 에서 사람이 한 판 잰다(PAISetup #44 가-1 끝).
  $pushWant = [ordered]@{}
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
  foreach ($k in $push.Removed) { Write-Host "  $k — settings.json 에서 제거함 (이전 설치가 넣은 값 · 이번에는 사용 안 함)" -ForegroundColor Green }

  # 우리가 안 민 `ANTHROPIC_` 이름이 남아 있으면 문다(「홀로 있다」) — 사내 안내 문서가 손으로 적으라고 하는 자리라, 앞선 값이 남으면 그쪽이
  #   이겨 방금 심은 것이 가려진다. 지우지는 않는다 — 사람이 뜻을 두고 넣었을 수 있다. 우리 것은 장부에 든 밀기 줄이다(바로 위 칸이 이번
  #   판에 민 것을 적었다).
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

  # ── 걷힌 Tavily 키 안내 — 이전 배포본이 홈 SessionStart 에 심은 한 줄을 걷는다 ──────────────────────
  # 웹 검색 · 웹 가져오기가 대부분 서서 Tavily 키가 여는 덤(사이트 지도 · 크롤 · 리서치)의 값이 작고, 웹이 못 닿은 자리는
  #   「웹 다시 찾기」 훅이 다른 길을 결과 곁에 붙인다. 그래서 안내는 안 심는다.
  # ⚠ **우리가 심은 항목만 걷는다** — 그 명령 끝의 표지(`tavily-key-hint`)로 알아본다. 표지가 없는 SessionStart 항목은
  #   사람 것이거나 설정 저장소 훅의 것이라 안 건드린다.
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

  if ($dirty -or -not (Test-Path -LiteralPath $homeCfg)) {
    # ⚠ **BOM 없이 쓴다.** PowerShell 5.1 의 `Set-Content -Encoding UTF8` 은 BOM 을 붙이는데,
    #   JSON 을 읽는 쪽이 그 세 바이트에 걸릴 수 있다. 설정이 통째로 안 읽히면 고장이 조용하다.
    # 갈아 끼워 쓴다(`Write-FileSafely`) — 읽은 뒤 Claude · 사람이 그 파일을 고쳤으면(raced) 이 판은 안 쓰고, 다음 판이 그 글 위에서 맞춘다.
    $json = $cfg | ConvertTo-Json -Depth 10
    $homeWrote = Write-FileSafely $homeCfg ((New-Object Text.UTF8Encoding($false)).GetBytes($json)) $homeOld
    switch ($homeWrote.Did) {
      'written' { Write-Host '  settings.json 저장함' -ForegroundColor Green }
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

  # 장부 — 설정을 쓴 뒤에만 이 걸음의 줄을 쓴다(못 썼으면 디스크의 장부 그대로다 — 장부가 설정보다 앞서지 않게).
  if (-not $homeWrote -or $homeWrote.Did -ceq 'written' -or $homeWrote.Did -ceq 'same') { $null = Save-PlantLedger $Ledger }
}

} catch { Write-StepFault $_ }
Exit-Step 'home'
}  # 걸음 문 「home」

# ══ 걸음 「공용 자산」 ═════════════════════════════════════════════════════════════════════════
#   층 — 홈
#   하는 일 — 사내 환경 문서 · 씨앗(거울로 깔거나, 설정 저장소가 들면 비켜선다) · 씨앗 판 줄 · 씨앗이 드는 파이썬 패키지 · 끝에서 앞
#     걸음이 백그라운드로 띄운 둘(파이썬 패키지 · VS Code 확장 묶음) 거두기(경계의 `finally`)
#   앞에서 받는 것 — 준비의 설정 저장소 주소 · 배포본 판(`$DistVersion`), 「프로그램」의 파이썬 · 그 걸음과 「VS Code 확장」 걸음이 띄운 부름
#   안 하는 것 — 도구별 홈
# 고를 것이 아니라 환경이라 스위치가 없다 — 사내 게이트웨이의 배선 · 오류 명세와, 복사해 출발하는 씨앗은 누가 받아도 쓴다.
# 홈에 깐다 — zip 이 풀린 자리는 바탕화면 폴더를 지우면 사라지고, 스킬과 형제 저장소 문서가 가리키는 `claude-config/posco/` 는
#   저장소가 없는 기계에 없다. 규범 · 룰 · 스킬과 같은 꼴이다 — 진본은 저장소, 로드 자리는 홈. 저장소를 든 사람은 `deploy.ps1` 이
#   이 자리를 갱신하고 `check-global-copies.sh` 가 바이트로 잰다 — 재는 자가 붙은 사본이라 조용히 안 낡는다.
if (Test-StepOn 'assets') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'assets'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# ⚠ **씨앗은 거울로 깐다 — 덮어쓰기가 아니다.** `Copy-Item -Recurse -Force` 는 원본에 없는 파일을 안 지운다. 진본에서 부품
#   하나를 걷어도 한 번 깐 기계에는 영영 남고, 씨앗은 있으면 복사되는 자리라 걷힌 것이 계속 새 프로젝트로 퍼진다(「값 파일 이름의 장부」
#   칸의 「심기는 더하기만 한다」와 같은 병).
# ⚠ **설정 저장소가 미는 자리에서는 비켜선다.** 그 저장소의 배포(`deploy.ps1`)와 세션 훅이 `deploy.seeds.conf` 에 적힌 폴더를 저장소
#   최신판으로 같은 자리에 민다 — 둘 다 깔면 이 칸이 릴리스 판으로 되돌리고 저쪽이 다시 미는 일이 자동 실행마다 되풀이되어, 매번
#   「덮어씀」과 백업 폴더가 쌓이고 판 줄(`seeds/.version`)이 튄다. 무엇을 미나는 저장소의 선언(`deploy.seeds.conf` — 배포 · 세션 훅이
#   같은 줄을 읽는다)을 읽는다 — 목록을 따로 들면 저쪽이 폴더를 더하거나 뺀 날 조용히 어긋난다. 홈 자리가 비었으면 비켜서지 않는다 —
#   우리가 깔고, 뒤따르는 배포가 새 판으로 덮는다. 비켜선 자리에서 원본이 걷은 파일을 걷는 손은 저쪽 배포다(`deploy.ps1` 씨앗 칸).
# ⚠ **`posco` 는 거울이 아니라 장부로 맞춘다** (PAISetup #44 ⑭). 그 자리에는 남의 파일이 같이 산다 — 프록시가 제 곁에
#   `opus5_proxy.pid` 와 `proxy.log` 를 쓰고, 시험이 제 결과를 쓴다. 거울로 걷으면 그 파일을 지운다. 그래서 덮어 깔고, 우리가 놓았다고
#   장부에 적은 파일 가운데 원본에서 빠진 것만 걷는다(`Sync-AssetLedger`).
$envAssets = @(
  @{ From = Join-Path $Here 'posco';         To = Join-Path $homeDir 'posco'; Mirror = $false; Ledger = $true
     Name = '사내 환경 문서'; Desc = '게이트웨이·API·오류 기록 — 연동하기 전에 읽어 보세요' }
  @{ From = Join-Path $Here 'seeds\gateway'; To = Join-Path $homeDir 'seeds\gateway'; Mirror = $true
     Name = '게이트웨이 씨앗'; Desc = '새 프로젝트를 시작할 때 복사해서 씁니다' }
  @{ From = Join-Path $Here 'seeds\check';   To = Join-Path $homeDir 'seeds\check'; Mirror = $true
     Name = '검사 씨앗';       Desc = '검사 부품과 모든 저장소에서 쓰는 커밋 게이트 원본 — 저장소의 사본은 이곳을 가리킵니다' }
  # 이것도 스위치를 안 둔다 — 설치 창의 「설정 저장소」 칸을 쓸 사람만 보지만, 칸을 채우려면 저장소가 이미 있어야 하고 그 저장소를
  #   만드는 골든이 이것이다. 켜는 칸으로 두면 안 켠 사람은 그 칸을 채울 길을 못 찾는다.
  @{ From = Join-Path $Here 'seeds\config-repo'; To = $ConfigSeedHome; Mirror = $true
     Name = '설정 저장소 씨앗'; Desc = '「설정 저장소」 항목에 쓸 저장소를 만드는 기본 틀' }
  # 회사가 쓴 사내 FastAPI 코딩 기준 — 스킬 `inhouse-app`(제작자 칸을 켠 사람)이 이 자리의 장을 연다.
  # 스킬을 안 켠 사람에게도 깐다 — 사내 환경 문서(`posco/README.md`)와 이 씨앗의 `SEED.md` 가 이 자리를 가리키므로, 그 좌표가
  #   가리킬 자리가 홈에 서야 한다(claude-config 결정 0074 · 0075).
  @{ From = Join-Path $Here 'seeds\vibecoding'; To = Join-Path $homeDir 'seeds\vibecoding'; Mirror = $true
     Name = '사내 코딩 기준 씨앗'; Desc = '사내 앱을 회사 방식으로 배포할 때 스킬 inhouse-app 이 참고하는 회사 기준 문서 — 시작은 SEED.md' }
  # 사내 메일을 보내고 읽는 손은 씨앗이 아니라 스킬 company-mail 의 `scripts/` 가 든다(claude-config 결정 0225) — 스킬 짐으로 깔린다.
)
# ── 홈 씨앗의 임자 — 찾는 자 하나가 정한다 (`Get-OwnedHome` · PAISetup #48 ①) ──────────────────────────────────
# 찾는 자는 이 짐의 것을 부른다(`Get-ConfigRootGen` — 「설정 저장소」 걸음이 넘길 자리를 재는 그 손) — 홈 사본은 이 걸음이 바로 아래에서
#   같은 판으로 깐다. 처음 까는 판은 저장소가 아직 없어 임자가 없고, 뒤따르는 배포가 새 판으로 덮는다 — 끝 검증이 그때의 임자를 다시 묻는다.
# 묻다 졌으면 노란 줄을 내고 설치 묶음 판으로 깐다 — 비켜서면 임자 없는 PC 의 씨앗이 영영 안 바뀐다.
$ownerBash   = Find-GitBash
$ownerFinder = Join-Path $Here 'seeds\config-repo\.githooks\claude-config-path.sh'
$homeOwners = Get-OwnedHome $ownerBash $ownerFinder $configRepoUrls $configRepoRoot
if ($homeOwners.Why -and -not $homeOwners.Roots.Count) { Write-Host "  ! 씨앗을 관리하는 설정 저장소를 확인하지 못함 — 설치 패키지 버전으로 설치 ($($homeOwners.Why))" -ForegroundColor Yellow }
$ownedHome = $homeOwners.Map
foreach ($a in $envAssets) {
  if (-not (Test-Path -LiteralPath $a.From)) { Write-Host "  $($a.Name) — 이 폴더에 없음"; continue }
  $a.Rel = $a.To.Substring($homeDir.Length).TrimStart('\')
  $owner = $ownedHome[$a.Rel]
  if ($owner -and @(Get-ChildItem -LiteralPath $a.To -Recurse -File -ErrorAction SilentlyContinue).Count) {
    $a.Owner = $owner
    # 장부의 그 자리 줄은 걷는다 — 그 자리는 이제 저쪽이 미는 판이라, 줄을 두면 임자가 사라진 뒤의 판이 저쪽이 고친 파일을 사람 것으로 읽는다
    if ($a.Ledger) { $null = Sync-AssetLedger $a -Drop }
    Write-Host "  $($a.Name) — 건너뜀 (설정 저장소에서 관리)" -ForegroundColor Green
    Write-Host "     $owner"
    continue
  }
  # ⚠ **못 걷었으면 실패로 센다.** 복사는 그대로 해 모자란 것은 채우지만, 걷기가 진 자리에는 걷힌 부품이 남고 끝 검증은 모자란
  #   것만 물어 여분을 안 문다 — `$Fails` 에 안 적으면 거울이 안 선 판이 초록으로 통과한다.
  if ($a.Mirror -and (Test-Path -LiteralPath $a.To)) {
    try { Remove-Item -LiteralPath $a.To -Recurse -Force -ErrorAction Stop }
    catch {
      Write-Host "  ! $($a.Name) 이전 사본을 제거하지 못함 — $(Say-Why $_)" -ForegroundColor Red
      $Fails.Add("$($a.Name) (이전 사본 제거)")
    }
  }
  New-Item -ItemType Directory -Path $a.To -Force | Out-Null
  Copy-Item -Path (Join-Path $a.From '*') -Destination $a.To -Recurse -Force
  $swept = if ($a.Ledger) { Sync-AssetLedger $a } else { 0 }
  Write-Host "  $($a.Name) — $(if ($a.Mirror) { '복사함' } elseif ($swept) { "설치 완료 (원본에서 빠진 파일 ${swept}개 정리)" } else { '설치 완료' })" -ForegroundColor Green
  Write-Host "     $($a.To)"
  Write-Host "     $($a.Desc)"
}

# ── 걷은 씨앗 — 진본이 씨앗 표에서 뺀 폴더를 홈에서 걷는다 (claude-config 결정 0225) ──────────────
# 표에서 줄만 빼면 이미 깐 홈의 사본은 아무도 안 걷어, 낡은 손이 그 자리에서 조용히 계속 불린다. 목록은 짐의 `kit\deploy.seeds.retired.conf`
#   다 — 설정 저장소(claude-config)의 같은 이름 선언을 뽑는 자가 그대로 싣고, 그 저장소의 배포 · 세션 훅이 같은 줄을 읽는다. 여기 이름을
#   늘어놓지 않는다 — 늘어놓으면 표에서 폴더를 뺀 날 이 칸만 낡는다.
# 지우지 않고 폴더째 옮긴다(`~/.claude/backups/install-seeds-<시각>/`) — 거울로 깔던 자리라 폴더째 우리 것이었지만, 지난 설치 뒤 사람이
#   둔 파일이 함께 들 수 있다(걷힌 룰과 같은 까닭).
# 비켜서는 자리가 셋이다 — 이 설치가 그 폴더를 방금 깔았다(`$envAssets` — 두 목록이 어긋났다 · 걷으면 설치마다 깔고 걷는다), 설정 저장소가
#   그 폴더를 아직 민다(`$ownedHome` — 그 저장소가 이 짐보다 옛 판이다), 설정 저장소가 홈 씨앗의 원본이다(그 뿌리에 `deploy.seeds.conf`) —
#   그쪽 배포 · 세션 훅이 그 저장소 이력으로 저장소가 놓은 파일만 걷고 사람의 파일은 둔다. 두 손이 같은 폴더를 다른 자로 걷지 않게 한다.
$retiredList = Join-Path $Kit 'deploy.seeds.retired.conf'
$seedSource = @($homeOwners.Roots | Where-Object { Test-Path -LiteralPath (Join-Path $_ 'deploy.seeds.conf') -PathType Leaf }) | Select-Object -First 1
if (-not (Test-Path -LiteralPath $retiredList -PathType Leaf)) {
  Write-Host "  ! 걷은 씨앗 목록이 설치 패키지에 없음 — 홈에 남은 옛 씨앗 폴더를 확인하지 못함 ($retiredList)" -ForegroundColor Red
  $Fails.Add('걷은 씨앗 목록 (설치 패키지에 없음)')
} else {
  $retiredBk = $null
  foreach ($ln in (Get-Content -LiteralPath $retiredList -Encoding UTF8)) {
    $rel = (($ln -replace '#.*$', '').Trim()) -replace '/', '\'
    if (-not $rel) { continue }
    $at = Join-Path $homeDir $rel
    if (-not (Test-Path -LiteralPath $at -PathType Container)) { continue }
    if (@($envAssets | Where-Object { $_.To -ieq $at }).Count) {
      Write-Host "  ! 걷은 씨앗 $rel — 이 설치가 까는 폴더라 걷지 않음 (설치 패키지의 두 목록이 어긋남)" -ForegroundColor Yellow
      continue
    }
    $owner = $ownedHome[$rel]
    if (-not $owner) { $owner = $seedSource }
    if ($owner) {
      Write-Host "  걷은 씨앗 $rel — 건너뜀 (설정 저장소에서 관리)" -ForegroundColor Green
      Write-Host "     $owner"
      continue
    }
    if (-not $retiredBk) { $retiredBk = Get-FreePath (Join-Path (Join-Path $homeDir 'backups') ('install-seeds-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))) }
    $to = Join-Path $retiredBk $rel
    try {
      New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force -ErrorAction Stop | Out-Null
      Move-Item -LiteralPath $at -Destination $to -ErrorAction Stop
      Write-Host "  걷은 씨앗 $rel — 더 이상 쓰지 않는 씨앗이라 제거함 (옮긴 위치: $to)" -ForegroundColor Green
    } catch {
      Write-Host "  ! 걷은 씨앗 $rel 을 옮기지 못함 — $(Say-Why $_) ($at)" -ForegroundColor Red
      $Fails.Add("걷은 씨앗 $rel (옮기기)")
    }
  }
}

# ── 씨앗의 판 줄 — 홈 사본이 **어느 판에서 왔나**를 그 자리에 남긴다 ──────────────
# 홈 사본을 진본으로 믿고 재는 자가 있다(`seeds/check/_check/borrowed_check.py`) — 홈 뿌리는 git 나무가 아니라 판을 물을 데가
#   없어, 이 줄이 없으면 그 자는 오늘 날짜를 내고 낡은 홈과 견준 초록이 최신처럼 읽힌다.
# 여기가 적는 것은 릴리스 판이다 — 설정 저장소를 든 사람 자리에서는 같은 파일에 세션 훅 몸통(`session-start-body.sh`) ·
#   `deploy.ps1` 이 커밋 해시를 적는다. 값은 둘이어도 묻는 물음(「이 홈 사본이 어디서 왔나」)은 같다.
# ⚠ **판이 그대로면 안 쓴다.** 날짜 칸은 「이 판이 홈에 깔린 날」이고 돌린 날이 아니다 — 자동 실행이 매일 도는 자리라, 매번
#   덮으면 그 날짜가 늘 오늘이라 낡음을 말하지 않는다. 씨앗을 민 뒤에 적어야 「그 판이 깔렸다」가 참이다.
# ⚠ **씨앗 하나라도 설정 저장소가 들면 안 쓴다** — 그 자리의 판 줄은 저쪽 배포가 커밋 해시로 적는다. 여기서 판 번호로 덮으면
#   위 비켜서기를 해도 이 한 줄이 매번 튄다.
$seedRoot = Join-Path $homeDir 'seeds'
$seedOwned = [bool]@($envAssets | Where-Object { $_.Owner -and $_.To -like "$seedRoot\*" }).Count
if ((Test-Path -LiteralPath $seedRoot) -and $DistVersion -and -not $seedOwned) {
  $seedVerFile = Join-Path $seedRoot '.version'
  $seedVerNow = ''
  if (Test-Path -LiteralPath $seedVerFile) {
    try {
      $seedVerNow = (([string](Get-Content -LiteralPath $seedVerFile -TotalCount 1 -Encoding UTF8)) `
                      -replace "^﻿", '').Trim().Split(' ')[0]
    } catch { $seedVerNow = '' }
  }
  if ($seedVerNow -ne $DistVersion) {
    # ⚠ **BOM 없이 쓴다** — 읽는 자가 파이썬이고, 그 세 바이트가 판 번호 앞에 붙으면
    #   화면에는 멀쩡히 찍히고 견주는 자리에서만 안 맞는다.
    $seedVerLine = "$DistVersion $(Get-Date -Format 'yyyy-MM-dd')`n"
    [IO.File]::WriteAllText($seedVerFile, $seedVerLine, (New-Object Text.UTF8Encoding($false)))
    Write-Host "  씨앗 버전 — $DistVersion" -ForegroundColor Green
  }
}

# ── 씨앗이 드는 파이썬 패키지 — **부품이 오는 자리에 의존성도 온다** (claude-config #72) ──────
# 검사 씨앗의 그림 줄이기(`_shrink.py`)가 PIL 을 든다. 부르는 자는 모델이지만 그 길을 여는 것은
# 위 그림 문이다 — 그림이 크면 누구의 PC 에서든 「줄여서 연다」로 돌려보낸다. 그래서 규범·룰·
# 스킬 칸이 아니라 여기 선다: 부품도 문도 스위치를 안 타니 의존성도 안 탄다.
# 이름은 이 파일에 없다 — 값 파일의 `#pip-packages = 이름 …` 이 들고(「준비」가 `$pipPkgs` 로 읽는다), 몸통은 까는 법만 안다
#   (`#gateway-proxy` · `#codex-config` 와 같은 결). 읽는 값 파일은 배포본의 것이다(`$DistEnvFile` 곁말).
# 까는 부름은 「프로그램」 걸음 끝에서 백그라운드로 띄워 두었다(`Start-PipPackages` — 까는 법 · `--no-compile` 의 까닭은 그 머리말이 든다).
#   여기서는 그 결과를 거둔다 — 거두기는 이 걸음 경계의 `finally` 다(`Complete-PipPackages`). 그 걸음이 띄우기 전에 멎었으면 여기서 띄우고
#   바로 거둔다.
#   이미 있으면 pip 가 망에 안 묻고 끝나 로그온 자동 실행이 매번 불러도 된다.
if ($pipPkgs -and -not $pipAsked) {
  Start-PipPackages $pipPkgs -Now
  $pipAsked = $true
}

} catch { Write-StepFault $_ } finally {
# ── 백그라운드로 띄운 셋을 거둔다 — 파이썬 패키지 · VS Code 확장 묶음 (PAISetup #69) · 숨은 자식으로 깐 데스크탑 앱 ──────────────────
# **「도구별 홈」 · 「설정 저장소」 걸음 앞의 정한 자리다** — 그 걸음들의 손이 이 셋과 겹치면 안 된다:
#   · 넘긴 훅이 `pip install --user` 를 부른다 — 같은 파이썬 자리에 두 pip 가 겹쳐 쓴다
#   · 심기(`--plant` · 넘긴 훅의 `--install`)가 VS Code 의 폴더 신뢰를 심는데, 그 손(`vscode-trust.py`)은 `Code.exe` 가 하나라도 돌면 VS Code
#     가 떠 있다고 보고 다음 설치로 미룬다 — 확장을 까는 `code` 도 `Code.exe` 다
#   · 「도구별 홈」이 안티그래비티 앱의 설정(`~/.gemini/config/config.json`)을 쓴다 — 데스크탑 앱의 자리를 처음 만지는 손이다. 그 앞의
#     「CLI」 ~ 이 걸음은 데스크탑 앱의 자리를 안 만지고, 깔렸나는 끝의 「연다」 칸이 읽어 여기까지 겹쳐 돌린다
# 걸음 경계의 `finally` 에 선다 — 이 걸음이 도중에 멎어도 거둔다. 띄운 것이 없으면 아무 줄도 안 낸다. 이 걸음의 마지막 줄들이다.
# ⚠ 거두기마다 제 `try` 로 감싼다 — `finally` 는 위 `catch` 밖이라 여기서 던지면 걸음 고장이 아니라 맨 위 `trap` 까지 가서 설치가 통째로
#   끝나고, 앞 거두기가 던지면 뒤 거두기는 안 돈다.
try { Complete-PipPackages } catch { Write-StepFault $_ }
try { Complete-Extension } catch { Write-StepFault $_ }
if ($deskBack.Count) {
  Write-Host ''
  Write-Host '  데스크탑 앱 — 백그라운드 설치 결과' -ForegroundColor Cyan
  foreach ($da in $deskBack) { try { Complete-RowChild 'desktop' $da } catch { Write-StepFault $_ } }
}
}
Exit-Step 'assets'
}  # 걸음 문 「assets」

# ══ 걸음 「도구별 홈」 ═════════════════════════════════════════════════════════════════════════
#   층 — 홈
#   하는 일 — 제작자 칸 값 · 고른 제품 값 · 자리 값 · 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록(짐의 손 `tool-homes.py` 를 부른다 —
#     표준 층과 네 도구 홈) · 칸 없이 까는 스킬(제작자 칸에 안 든 도구의 홈) · Claude(걷힌 룰) · agy(훅 — 안 골랐으면 걷기) ·
#     Codex(훅 병합과 신뢰 — 안 골랐으면 걷기) · 브라우저 MCP · 묻지 않고 돌기(고른 agy · Copilot · Codex 의 제 승인 설정) · Copilot(훅 ·
#     스킬 설명 한도 — 안 골랐으면 걷기) · 그 값들과 Codex 데스크탑 샌드박스 키의 장부(안 고르게 되면 장부의 우리 값만 걷는다) · 이 판의
#     마지막 장부 쓰기
#   앞에서 받는 것 — 준비의 짐(`$Kit` — 손과 그 표가 뿌리에 실린다), 「공용 자산」의 씨앗(훅 몸통 · 병합기 · 어댑터)
#   안 하는 것 — 설정 저장소를 안 받는다 · 홈 `settings.json` 을 쓰지 않는다(손만 쓴다 — 「Claude 홈 설정」 머리의 ⚠)
#   ⚠ 제작자 칸 값(`PAISETUP_PERSONAL`)과 고른 제품 값(`PAISETUP_PICK`)은 사용자 환경에 심지만 이 걸음에 선다 — 「Claude 홈
#     설정」 뒤라 settings.json 의 env 로 안 밀리고, 손이 그 값을 읽으며, 「설정 저장소」의 배포가 이 프로세스에서 그 값을 물려받는다
# 제작자 세트(개인 규범 · 룰 · 에이전트 · 스킬)는 기본으로 안 깐다 — 한 사람의 사유 방식이라 제작자 칸에서 그 도구를 켤 때만
#   선다. 손이 칸을 읽어 도구마다 놓는다.

if (Test-StepOn 'tools') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'tools'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# 고른 도구와 고른 제품 — 손(`tool-homes.py`) · 설정 저장소의 배포(`deploy.ps1`) · 세션 훅이 같은 값을 읽는다. 제작자 칸은 어느
# 도구 홈을 개인화할지를(결정 0107 · 0112), 고른 제품은 어느 도구에 우리 훅을 놓을지를(결정 0102) 정한다.
foreach ($pv in @(@{ Name = 'PAISETUP_PERSONAL'; Value = $PersonalValue }, @{ Name = 'PAISETUP_PICK'; Value = $PickValue })) {
  if ([Environment]::GetEnvironmentVariable($pv.Name, 'User') -eq $pv.Value) {
    # ⚠ **이 프로세스의 값도 맞춘다** — 뒤의 설정 저장소 배포(「설정 저장소」 걸음)는 이 프로세스의 자식이라 그 값을 물려받는다.
    #   지금의 배포는 사용자 값을 먼저 읽지만, 포크한 설정 저장소는 사람이 당기기 전까지 프로세스 값을 먼저 읽는 판을 든다 — 오래
    #   떠 있던 앱에서 부르면 프로세스에 앞선 값이 남아, 그 판의 배포가 끈 도구로 읽고 개인화를 걷는다. 그런 포크가 남는 동안 든다.
    Set-Item -Path "Env:$($pv.Name)" -Value $pv.Value
    Write-Host "  $($pv.Name) — 이미 설정됨 ($($pv.Value))"
  } else {
    Plant-Var $pv.Name $pv.Value
  }
}
# 자리 — 맡기는 세션이 맡기기 모델 표(스킬 `agent-envelope`)에서 읽을 자리 줄(claude-config 결정 0123). 「키와 값」이 러너의
#   자리 값을 고른 그 줄이다. 위 두 값처럼 이 걸음에 심어 settings.json 의 env 로 안 밀린다 — 밀리면 자리를 옮긴 PC 에서 앞선
#   자리가 그 파일에 남아 사용자 값을 가린다.
if ([Environment]::GetEnvironmentVariable('PAISETUP_SITE', 'User') -eq $ModelSite) {
  Set-Item -Path 'Env:PAISETUP_SITE' -Value $ModelSite
  Write-Host "  PAISETUP_SITE — 이미 설정됨 ($ModelSite)"
} else {
  Plant-Var 'PAISETUP_SITE' $ModelSite
}
# ── 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록 — 짐의 손(`tool-homes.py`)이 표준 층을 채우고 도구 홈에 놓는다 (claude-config 결정 0112) ──
# 무엇이 어느 홈에 어떤 꼴로 가나 · 칸을 끈 도구와 뺀 제품에서 무엇을 걷나는 손과 그 표(`tool-homes.conf`)가 든다 — 손의 머리말.
# 설정 저장소를 넣었어도 비켜서지 않는다 — 그 저장소의 배포가 채운 개인 층이 항목마다 이기고, 놓기는 이긴 층의 손이 한다.
# ⚠ **두 값을 심은 뒤에 부른다** — 손은 사용자 환경의 `PAISETUP_PERSONAL` · `PAISETUP_PICK`(바로 위에서 심었다)을 읽는다.
# 손이 짐에 없으면 빨강이다 — 짐이 깨졌다는 뜻이라, 건너뛰고 초록으로 끝나면 아무도 모른다.
# 켠 칸이 없고 Claude 를 안 골랐고 python 이 안 서면 건너뛴다 — 그때 손이 할 일은 끈 칸 · 뺀 제품의 우리 것 걷기뿐이다. 칸을 켰거나
#   Claude 를 골랐으면 python 은 「프로그램」 걸음이 `-NoDevTools` 여도 깔았으므로(`$needPythonWhy`), 여기서 안 서면 빨강이다.
# ⚠ **python 을 못 쟀으면 건너뛰지 않는다** — 넘김을 「없다」로 읽고 건너뛰면 끈 칸 · 뺀 제품의 우리 것이 안 걷힌 채
#   초록으로 끝난다. 손을 부르지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다(결정 0141).
$toolHomesHand   = Join-Path $Kit 'tool-homes.py'
$toolHomesProbe  = Measure-Runs 'python' '--version'
$toolHomesPython = ($toolHomesProbe -eq 'yes')
$toolHomesOn     = [bool]($personalAny -or $hostClaude -or $toolHomesPython)
if (-not $toolHomesOn -and $toolHomesProbe -ne 'unmeasured') {
  Write-Host '  규범 · 룰 · 에이전트 · 스킬 — 건너뜀 (python 이 실행되지 않고, 켠 제작자 칸도 선택한 Claude 도 없음)'
} elseif (-not (Test-Path -LiteralPath $toolHomesHand -PathType Leaf)) {
  Write-Host "  ! 규범 · 룰 · 에이전트 · 스킬 — 설치 패키지에 없음 ($toolHomesHand)" -ForegroundColor Red
  $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (설치 패키지에 없음)')
} elseif ($toolHomesProbe -eq 'unmeasured') {
  Add-UnmeasuredStep '규범 · 룰 · 에이전트 · 스킬' 'python --version' '설치 도구를 실행하지 않음 — 설치도, 해제한 항목 · 제외한 제품의 정리도 하지 않음'
} elseif (-not $toolHomesPython) {
  Write-Host '  ! 규범 · 룰 · 에이전트 · 스킬 — python 이 실행되지 않아 설치하지 못함' -ForegroundColor Red
  $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (python 없음)')
} else {
  Say-Busy '규범 · 룰 · 에이전트 · 스킬' $(if ($Uninstalling) { 'remove' } else { 'install' }) @('tool-homes.py')
  $th = Invoke-ToolHomes $toolHomesHand @('sync', '--layer', 'standard', '--from', $Kit)
  if ($th.Rc -ne 0 -or $th.Errors.Count) {
    Write-Host "  ! 규범 · 룰 · 에이전트 · 스킬 — 일부를 설치하지 못함 (종료 코드 $($th.Rc))" -ForegroundColor Red
    $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (일부 설치 실패)')
  } elseif ($th.Changes.Count -and $Uninstalling) {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 걷음 (파일 $($th.Changes.Count)개 · 우리가 놓은 그대로인 것만 지우고 고친 것은 ~/.paisetup/backups 로 옮김)" -ForegroundColor Green
  } elseif ($th.Changes.Count) {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 업데이트함 (파일 $($th.Changes.Count)개 · 제작자 칸 $PersonalValue · 선택한 제품 $PickValue)" -ForegroundColor Green
  } else {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 이미 최신 상태 (제작자 칸 $PersonalValue · 선택한 제품 $PickValue)"
  }
}

# ── 칸 없이 까는 스킬 — 위 `$FreeSkills` · `$FreeSkillHomes` (결정 0091 · 0097 · 0099) ─────────────────────────
# 도구 홈마다 `Install-FreeSkills` 한 번 — 그 도구가 제작자 칸에 들면 아무것도 안 한다(그 홈은 위 손이 쓴다). 무엇을 깔고
#   걷나 · 우리 것이 무엇인가는 그 함수의 곁말이 든다.
# ⚠ **손 다음에 돈다** — 칸은 설치 창이 바꾸므로 넘겨받기가 이 한 판 안에서 끝난다: 끈 홈은 손이 제 것을 걷은 뒤 여기서
#   칸 없이 까는 것을 깔고, 켠 홈은 손이 이 걸음의 사본을 처음 만남으로 받아 그 기록을 옮긴다.
foreach ($t in $FreeSkillHomes.Keys) { Install-FreeSkills $t }

# ── 걷힌 회사 기준 룰을 홈에서 걷는다 ─────────────────────────────────────────
# 회사 코딩 기준에서 구운 룰 `futurem-*.md`(1.30.0 이 영역 룰로 깐 것)는 스킬 `inhouse-app` 으로 바뀌었다(claude-config 결정 0075).
#   룰을 놓는 손(`tool-homes.py`)은 제 기록(`placed.tsv`)에 든 파일만 걷어, 기록이 서기 전에 깐 그 룰은 홈에 남아 사내 앱의 폴더를
#   만질 때마다 실린다 — 그것을 여기서 걷는다. 1.30.0 으로 깐 홈이 남는 동안 든다.
# ⚠ **구운 표식이 머리에 있는 것만 걷는다 — 앞 20줄을 본다.** 같은 이름을 사람이 손수 두었을 수 있다. 표식은 굽는 자가 머리말
#   바로 뒤 주석에 박던 문장이고, 공통 규약 룰은 머리말의 경로가 여섯 줄이라 표식이 11번째 줄에 선다 — 앞 몇 줄만 읽으면 그 한 장이
#   안 걷힌다.
# 제작자 칸을 안 켠 판에서도 돈다 — 켜고 깐 사람이 이번에 끄고 돌려도 걷혀야 한다. 지우지 않고 옮긴다
#   (`~/.claude/backups/install-rules-<시각>/`) — 스킬 걷기와 같은 까닭이다.
$retiredRuleMark = '생성물 — scripts/pull-vibecoding.sh 가 씨앗의'
$ruleHome = Join-Path $homeDir 'rules'
$staleRules = @(Get-ChildItem -LiteralPath $ruleHome -Filter 'futurem-*.md' -File -ErrorAction SilentlyContinue |
  Where-Object {
    -not (Test-Path -LiteralPath (Join-Path $Kit "norms\rules\$($_.Name)")) -and
    (@(Get-Content -LiteralPath $_.FullName -TotalCount 20 -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`n").Contains($retiredRuleMark)
  })
if ($staleRules.Count -gt 0) {
  $bk = Join-Path (Join-Path $homeDir 'backups') ("install-rules-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
  New-Item -ItemType Directory -Path $bk -Force | Out-Null
  foreach ($r in $staleRules) {
    Move-Item -LiteralPath $r.FullName -Destination (Join-Path $bk $r.Name) -Force
    Write-Host "  룰 $($r.Name) — 스킬로 바뀌어 제거함 (옮긴 위치: $bk)" -ForegroundColor Green
  }
}

# ── Codex 훅 — 씨앗 예시의 우리 훅을 config.toml 에 병합한다 ─────────
# 무엇을 거나는 예시(`codex-hooks.example.toml`)가 든다 — 여기 이름을 늘어놓지 않는다. 늘어놓으면 예시에 훅이 는 날 이 글만 낡는다.
# 두 자리 다 돈다 — 사내는 위 틀이 이미 같은 블록을 들어 고칠 것이 없고, 사외는 사람이 쓴 설정에 우리 항목만
# 얹는다. 병합 규칙의 진본은 씨앗의 `codex-hook-install.py` · `codex-hooks.example.toml` 이다 — 우리 항목만
# 갈고 남의 훅 · 다른 표는 뜻 그대로 두며, 결과가 그 뜻으로 다시 읽힐 때만 쓴다. 못 알아보는 꼴로 적힌
# 이벤트는 건너뛰고(SKIP), 끝 검증이 그 빠진 배선을 [X] 로 알린다.
# ⚠ **stderr 를 합치지 않는다** — 맨 위 규칙(`2>&1`). 글자는 `Invoke-Logged` 가 파일로 받고(화면에는 경보 줄만), 실패하면 끝 줄을 다시 편다.
if ($PickKeys -contains 'codex') {
  $codexHookDir = $ConfigSeedHooks
  $codexHookPlant = Join-Path $codexHookDir 'codex-hook-install.py'
  $codexHookExample = Join-Path $ConfigSeedHome 'codex-hooks.example.toml'
  if (-not (Test-Path -LiteralPath $codexHookPlant) -or -not (Test-Path -LiteralPath $codexHookExample)) {
    Write-Host '  ! Codex 훅 — 씨앗에 병합 도구나 예시가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Codex 훅 (씨앗 없음)')
  } elseif (($codexHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'Codex 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($codexHookPython -ne 'yes') {
    Write-Host '  ! Codex 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Codex 훅 (python 없음)')
  } else {
    $codexHookLog = [IO.Path]::GetTempFileName()
    try {
      $codexHookRc = Invoke-Logged 'python' @('-X', 'utf8', $codexHookPlant, '--config', $CodexCfg, '--example', $codexHookExample) $codexHookLog
      $codexHookOut = @(Get-Content -LiteralPath $codexHookLog -ErrorAction SilentlyContinue |
                        ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($codexHookRc -ne 0) {
        Write-Host '  ! Codex 훅 병합 실패 — config.toml 은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $codexHookLog
        $Fails.Add('Codex 훅 (config.toml 병합 실패)')
      } else {
        $skipped = @($codexHookOut | Where-Object { $_ -like 'SKIP=*' })
        if ($skipped.Count) {
          Write-Host "  ! Codex 훅 — 알아볼 수 없는 형식의 이벤트는 변경하지 않음: $($skipped -join ' ')" -ForegroundColor Yellow
        } elseif ($codexHookOut -contains 'CHANGED=1') {
          Write-Host '  Codex 훅 — 씨앗 예시(codex-hooks.example.toml)의 훅을 config.toml 에 등록함' -ForegroundColor Green
          $codexHookBak = @($codexHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
          if ($codexHookBak) { Write-Host "     변경 전 파일은 $($codexHookBak.Substring(7)) 에 백업함" }
        } else {
          Write-Host '  Codex 훅 — 이미 등록됨'
        }
      }
    } finally { Remove-Item -LiteralPath $codexHookLog -ErrorAction SilentlyContinue }
    # ── 신뢰 — Codex 를 고르면 우리 훅에 신뢰까지 적는다 (claude-config 결정 0106) ──
    # Codex 는 신뢰한 사용자 훅만 돌린다 — 대화형 시작은 묻지만 `codex exec`(다른 도구가 Codex 에 일을 맡기는 길)는
    # 말없이 건너뛴다. 배선만 세우면 고른 기능이 반쯤 죽은 채 끝나서, 신뢰 적기까지가 이 칸의 일이다. 씨앗의
    # `codex-hook-trust.py` 가 Codex 제 설정 쓰기로 우리 훅에만 적는다 — 남의 훅 · 사람이 끈 우리 훅은 둔다.
    # 해시는 Codex 가 낸 값을 그대로 되돌려 적을 뿐이다. 화면에는 적은 수만 찍고, 적은 명령은 세부 기록에 남는다.
    # 홈은 Codex 가 고르는 차례(`CODEX_HOME` → `~/.codex`)를 그대로 따른다 — Codex 가 실제로 읽는 설정에 적는다.
    # 끝 검증이 같은 손(`status`)으로 Codex 가 읽은 상태를 다시 잰다 — 여기서 못 적었으면 거기서 [X] 로 남는다.
    $codexTrustPlant = Join-Path $codexHookDir 'codex-hook-trust.py'
    if (-not (Test-Path -LiteralPath $codexTrustPlant)) {
      Write-Host '  ! Codex 훅 신뢰 — 씨앗에 신뢰 등록 도구가 없어 등록하지 못함' -ForegroundColor Red
      $Fails.Add('Codex 훅 신뢰 (씨앗 없음)')
    } else {
      $codexTrustLog = [IO.Path]::GetTempFileName()
      try {
        $codexTrustRc = Invoke-Logged 'python' @('-X', 'utf8', $codexTrustPlant, 'trust', '--example', $codexHookExample) $codexTrustLog
        $codexTrustOut = @(Get-Content -LiteralPath $codexTrustLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                           ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      } finally { Remove-Item -LiteralPath $codexTrustLog -ErrorAction SilentlyContinue }
      $codexTrustNow = @($codexTrustOut | Where-Object { $_ -like 'TRUSTED_NOW=*' })
      if ($codexTrustNow.Count) { Write-Host "  Codex 훅 신뢰 — 등록함 (훅 $($codexTrustNow.Count)개)" -ForegroundColor Green }
      if ($codexTrustRc -eq 0) {
        if (-not $codexTrustNow.Count) { Write-Host '  Codex 훅 신뢰 — 이미 등록됨' }
      } else {
        $codexTrustWhy = @($codexTrustOut | Where-Object { $_ -like 'UNMEASURED=*' -or $_ -like 'ERROR=*' }) | Select-Object -Last 1
        Write-Host "  ! Codex 훅 신뢰 — 등록하지 못함 ($(if ($codexTrustWhy) { $codexTrustWhy } else { "종료 코드 $codexTrustRc" })). Codex 를 열어 새 훅을 한 번 신뢰해 주세요" -ForegroundColor Red
        $Fails.Add('Codex 훅 신뢰 (등록 실패)')
      }
    }
  }
} else {
  # 안 골랐으면 우리 훅만 걷는다 — 병합기의 걷기 판이 뒤 항목의 자리(신뢰 열쇠)를 그대로 두고(결정 0103), Codex 가 적은 신뢰
  #   (`[hooks.state]`)는 안 건드린다. 병합기는 고친 결과를 TOML 로 다시 읽어 뜻을 잰 뒤에만 써서 파이썬 3.11(`tomllib`)이 든다.
  Remove-UnpickedHooks 'Codex 훅' $CodexCfg @((Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('--config', $CodexCfg, '--remove') @('-I', '-c', 'import tomllib') '파이썬 3.11 이상(tomllib)이'
}

# ── agy 훅 — 씨앗 어댑터의 우리 훅을 ~/.gemini/config/hooks.json 에 얹는다 (결정 0099) ─────────────────
# 안티그래비티를 고르면 선다 — 자리는 안 가린다(사내 agy CLI 도 같은 홈 설정을 읽는다 · 결정 0086). 배선의 진본은 씨앗의
# `agy-hooks.py` 다: 우리 이름(`paisetup-…`)의 항목만 얹고 남의 항목은 두며, 사람이 끈 우리 항목은 꺼진 채 둔다.
# ⚠ **씨앗 자리의 것을 부른다** — 배선 명령에 부른 파일의 절대 경로가 박힌다. 이 폴더의 사본을 부르면 내려받은
#   임시 폴더를 가리키게 된다.
# 홈 훅 가운데 무엇이 agy 에 가고 나머지가 왜 안 가나는 어댑터의 머리말(`wanted()`)이 든다 — 여기 이름을 늘어놓지 않는다.
$agyHookPlant = Join-Path $ConfigSeedHooks 'agy-hooks.py'
$AgyHooksCfg  = Join-Path $env:USERPROFILE '.gemini\config\hooks.json'
if ($hostAgy) {
  if (-not (Test-Path -LiteralPath $agyHookPlant)) {
    Write-Host '  ! agy 훅 — 씨앗에 연결 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('agy 훅 (씨앗 없음)')
  } elseif (($agyHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'agy 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($agyHookPython -ne 'yes') {
    Write-Host '  ! agy 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('agy 훅 (python 없음)')
  } else {
    $agyHookLog = [IO.Path]::GetTempFileName()
    try {
      $agyHookRc = Invoke-Logged 'python' @('-X', 'utf8', $agyHookPlant, 'install', '--config', $AgyHooksCfg) $agyHookLog
      $agyHookOut = @(Get-Content -LiteralPath $agyHookLog -ErrorAction SilentlyContinue |
                      ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($agyHookRc -ne 0) {
        Write-Host '  ! agy 훅 — 등록 실패 · hooks.json 은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $agyHookLog
        $Fails.Add('agy 훅 (hooks.json 병합 실패)')
      } elseif ($agyHookOut -contains 'CHANGED=1') {
        Write-Host '  agy 훅 — 씨앗 연결 도구(agy-hooks.py)의 훅을 hooks.json 에 등록함' -ForegroundColor Green
        $agyHookBak = @($agyHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($agyHookBak) { Write-Host "     변경 전 파일은 $($agyHookBak.Substring(7)) 에 백업함" }
      } else {
        Write-Host '  agy 훅 — 이미 등록됨'
      }
    } finally { Remove-Item -LiteralPath $agyHookLog -ErrorAction SilentlyContinue }
  }
} else {
  # 안 골랐으면 우리 이름(`paisetup-…`)의 항목만 걷는다 — 어댑터의 걷기 판. 고치기 전 원본을 떠 두는 손은 곁의 Codex 병합기라
  #   둘 다 있어야 부른다.
  Remove-UnpickedHooks 'agy 훅' $AgyHooksCfg @($agyHookPlant, (Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('remove', '--config', $AgyHooksCfg) @('--version') 'python 이'
}

# ── 브라우저 MCP — 고른 도구에 `playwright` 서버를 달고, 안 고른 도구에서 우리 것만 걷는다 (claude-config 결정 0149) ─────────
# 서버는 「CLI」 걸음이 깐 전역 playwright 에 들어 있고, 브라우저는 씨앗의 `get-browser.sh`(구글 스냅숏)가 받는다. 무엇을 어떻게
#   다나 · 우리 것을 무엇으로 가리나 · 꾸러미나 브라우저가 없으면 안 다는 것은 씨앗의 어댑터 `browser-mcp.py` 의 머리말이 든다.
# ⚠ **씨앗 자리의 것을 부른다** — 등록에 곁의 실행기(`browser-mcp.mjs`)의 절대 경로가 박힌다. 이 폴더의 사본을 부르면 내려받은
#   임시 폴더를 가리키게 된다(agy 훅과 같은 까닭).
# 브라우저를 못 받아도 설치는 잇는다 — 노랑 한 줄을 남기고, 어댑터가 브라우저가 없으면 안 달고 SKIP 을 낸다.
# 개발 도구를 끈 PC(`-NoDevTools`)에 Git Bash 가 없으면 받기를 건너뛴다 — 받는 손이 Git Bash 로 도는데 Git 을 안 까는 것은 그
#   사람이 고른 몫이다. 그래서 어댑터가 브라우저가 없어 안 단 것(SKIP)은 건너뜀으로 찍고 끝 검증 칸도 안 세운다
#   (`$browserMcpSkipped`). 브라우저가 이미 있으면 어댑터가 그대로 달고 끝 검증도 그대로 잰다.
$browserMcpSkipped = $false
$browserGetSkipped = $false
$browserMcpPlant = Join-Path $ConfigSeedHooks 'browser-mcp.py'
$browserGet      = Join-Path $ConfigSeedHome '.claude\get-browser.sh'
# 이 자리에서 안 내놓는 제품(`$PickHeld`)은 어느 쪽에도 안 든다 — 달지도 걷지도 않는다.
$browserMcpOn    = @($BrowserMcpHosts.Keys | Where-Object { $PickKeys -contains $_ }    | ForEach-Object { $BrowserMcpHosts[$_] })
$browserMcpOff   = @($BrowserMcpHosts.Keys | Where-Object { $PickKeys -notcontains $_ -and $PickHeld -notcontains $_ } | ForEach-Object { $BrowserMcpHosts[$_] })
# python 은 `Measure-Runs` 로 묻는다 — 넘김을 「없다」로 읽으면 멀쩡한 PC 가 빨강이 된다(결정 0141).
$browserMcpPython = Measure-Runs 'python' '--version'
if ($browserMcpOn.Count) {
  $gitBash = Find-GitBash
  if (-not $gitBash -and $NoDevTools) {
    Write-Host '  브라우저(크로미움) — 건너뜀 (-NoDevTools · 다운로드 스크립트가 Git Bash 로 실행됨)'
    $browserGetSkipped = $true
  } elseif (-not $gitBash) {
    Write-Host '  ! 브라우저(크로미움) — Git Bash 가 없어 다운로드하지 못함' -ForegroundColor Yellow
  } elseif (-not (Test-Path -LiteralPath $browserGet)) {
    Write-Host "  ! 브라우저(크로미움) — 씨앗에 다운로드 스크립트가 없음 ($browserGet)" -ForegroundColor Red
    $Fails.Add('브라우저 받기 (씨앗 없음)')
  } else {
    Say-Busy '브라우저(크로미움)' 'fetch' @('get-browser.sh · 없을 때만 다운로드')
    $gbLog = [IO.Path]::GetTempFileName()
    $gbRc = Invoke-LoggedCapped $gitBash @(($browserGet -replace '\\', '/')) $gbLog $BrowserGetCap
    # 받은 자리 · 판은 받는 손의 줄이 위에 이미 흘렀다 — 결과 줄은 그 줄을 되풀이하지 않고 섰다는 것만 말한다
    if ($gbRc -eq 0) {
      Write-Host '  브라우저(크로미움) — 준비됨'
    } elseif ($gbRc -eq -2) {
      Write-Host "  ! 브라우저(크로미움) — ${BrowserGetCap}초 안에 다운로드하지 못해 중지함" -ForegroundColor Yellow
    } else {
      Write-Host "  ! 브라우저(크로미움) — 다운로드 실패 (종료 코드 $gbRc) — 마지막 출력:" -ForegroundColor Yellow
      Show-Log $gbLog
    }
    Remove-Item -LiteralPath $gbLog, "$gbLog.err" -ErrorAction SilentlyContinue
  }
}
if (-not (Test-Path -LiteralPath $browserMcpPlant)) {
  if ($browserMcpOn.Count) {
    Write-Host '  ! 브라우저 MCP — 씨앗에 등록 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('브라우저 MCP (씨앗 없음)')
  }
} elseif ($browserMcpPython -eq 'unmeasured') {
  if ($browserMcpOn.Count)      { Add-UnmeasuredStep '브라우저 MCP' 'python --version' '등록도 제거도 하지 않음' }
  elseif ($browserMcpOff.Count) { Add-UnmeasuredStep '브라우저 MCP 제거' 'python --version' '설치기 등록을 제거하지 않음' }
} elseif ($browserMcpPython -ne 'yes') {
  if ($browserMcpOn.Count) {
    Write-Host '  ! 브라우저 MCP — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('브라우저 MCP (python 없음)')
  } else {
    Write-Host '  ! 브라우저 MCP — 선택하지 않았지만 python 이 실행되지 않아 설치기 등록을 제거하지 못함' -ForegroundColor Yellow
  }
} else {
  # 줄은 받는 즉시 옮겨 찍는다. 브라우저를 안 받은 판(`-NoDevTools`)만 조용히 받는다 — 그 판의 SKIP 은 아래 「건너뜀」 한 줄이 대신
  #   말하므로, 흘리면 노란 「안 달았다」가 먼저 서 버린다. 그 판이 건너뜀이 아니면(진 판) 모은 줄을 뒤에서 옮겨 찍는다.
  # agy 가 「CLI」 걸음에서 아직 뒤로 깔리는 중이면 그 도구의 등록만 거둔 뒤(「Claude 플러그인」 걸음 끝)로 미룬다 — 어댑터는 도구 제
  #   CLI 로 달아, 그 명령이 PATH 에 아직 없는 맨바닥 PC 에서 그 도구를 「못 달았다」로 센다.
  $browserMcpLater = @()
  if (-not $browserGetSkipped -and $browserMcpOn -contains 'agy' -and @($cliBackPath | Where-Object { $_.Cmd -eq 'agy' }).Count -and
      -not (Get-Command agy -ErrorAction SilentlyContinue)) { $browserMcpLater = @('agy') }
  $browserMcpNow = @($browserMcpOn | Where-Object { $browserMcpLater -notcontains $_ })
  if ($browserMcpLater.Count) { Write-Host '  브라우저 MCP (agy) — 안티그래비티 CLI 를 백그라운드에서 설치하는 중이라 설치가 끝난 뒤 등록함' }
  if ($browserMcpNow.Count) {
    $bmFlow = if ($browserGetSkipped) { $null } else { { param($l) Show-BrowserMcpLine '브라우저 MCP' $l } }
    $bmInstall = Invoke-BrowserMcp $browserMcpPlant (@('install') + @($browserMcpNow | ForEach-Object { '--host', $_ })) -OnLine $bmFlow
    $browserMcpSkipped = $browserGetSkipped -and $bmInstall.Rc -eq 0 -and @($bmInstall.Lines | Where-Object { $_ -like 'SKIP=*' }).Count -gt 0
    if ($browserMcpSkipped) { Write-Host '  브라우저 MCP — 건너뜀 (-NoDevTools · 브라우저를 다운로드하지 않아 등록하지 않음)' }
    else                    { Show-BrowserMcpLines '브라우저 MCP' $bmInstall -Replay:(-not $bmFlow) }
  }
  if ($browserMcpOff.Count) {
    $bmRemove = Invoke-BrowserMcp $browserMcpPlant (@('remove') + @($browserMcpOff | ForEach-Object { '--host', $_ })) -OnLine { param($l) Show-BrowserMcpLine '브라우저 MCP 걷기' $l }
    Show-BrowserMcpLines '브라우저 MCP 걷기' $bmRemove
  }
}

# ── 묻지 않고 돌기 — 고른 도구마다 그 도구 제 승인 설정을 심는다 (claude-config #158 · 결정 0127) ─────────────────────
# 설치 창에 칸이 없다 — 그 도구를 고르면 선다(Codex 만 아직 사외에서만). Claude 의 기본 권한 모드는 「Claude 홈 설정」의 표가 든다.
# 무엇을 심나 — 그 도구가 대화형에서 사람에게 묻는 대신 스스로 진행하게 하는 제 설정 하나씩이다. 폴더 신뢰(세션 훅) · 러너 허락
#   (Claude 홈 설정) · 헤드리스의 건너뛰기 깃발(부르는 쪽)과는 다른 층이다. 값마다 무엇을 여나는 결정 0127 이 든다.
#   * agy CLI — `toolPermission = always-proceed`. 앱의 값은 CLI 에 안 먹어 둘 다 심는다
#   * agy 앱 — Turbo 의 세 칸. 셋이 한 스위치라 한 줄이다
#   * Copilot CLI — `defaultPermissionMode = allow-all`, 그 위에 `defaultMode = autopilot`. 대화형 시작에만 먹고 `-p` 맡기기에는 안 간다
#   * Codex CLI — `approvals_reviewer = auto_review`(「Approve for me」). 샌드박스를 넘는 요청을 사람 대신 검토자가
#     가른다. 샌드박스 모드는 안 심는다 — 사용자 단에 두면 신뢰하지 않은 폴더까지 열린다. `approval_policy` 가 서 있으면 사람이
#     승인 층을 정한 것이라 둔다. 데스크탑 앱에는 앱이 권한을 저장하기 전, 곧 첫 샌드박스 설정이 `auto` 를 적기 전까지만 먹는다 —
#     데스크탑의 「나 대신 승인」은 Codex 가 닫힌 채 도는 심기(「설정 저장소」 걸음의 `--install` · `--plant`, 끝의 다시 띄우기
#     동의 뒤의 `--plant`)가 그 상태 파일에 쓴다(결정 0127 · 0135)
# 심은 값은 장부(`$ClaudePlantLedger`)에 적는다 — 사람이 같은 값을 둔 것과 글자로는 안 갈려, 우리 것은 장부에 든 값 그대로인 것뿐이다
#   (결정 0127 의 고침 · PAISetup #44 ⑬). 판이 `Set` 값을 바꾸면 장부의 옛 값 그대로인 키만 새 값으로 가고(심는 손 앞에서 — 그래야 그 손이
#   「이미 맞다」로 읽는다), 그 도구를 빼거나 그 자리가 안 심게 되면(사내의 Codex 줄) 장부의 값 그대로인 키를 걷는다. 사람이 바꾼 값은
#   두고 이름을 댄다. 장부를 처음 세우는 판은 지금 값이 이 표의 값 그대로인 키를 우리 것으로 받는다 — 그 앞 판들이 기록 없이 심었다.
#   끄는 길은 그 도구의 설정에서 다른 값을 고르는 것이다(다음 설치가 그 값을 안 덮는다).
# Copilot 홈은 Copilot 이 고르는 차례(`COPILOT_HOME` → `~/.copilot`)를 따른다 — 세션 훅이 폴더 신뢰를 거는 자리와 같다(결정 0122).
$CopilotCfg = Join-Path $(if ($env:COPILOT_HOME) { $env:COPILOT_HOME } else { Join-Path $env:USERPROFILE '.copilot' }) 'settings.json'
$ToolAutoRun = @(
  @{ Label = 'agy CLI'; Want = [bool]$hostAgy; Path = $AgyCfg; Under = ''
     Set = [ordered]@{ toolPermission = 'always-proceed' } }
  @{ Label = 'agy 앱(Turbo)'; Want = [bool]$hostAgy; Path = (Join-Path $env:USERPROFILE '.gemini\config\config.json'); Under = 'userSettings'
     Set = [ordered]@{ autoExecutionPolicy          = 'CASCADE_COMMANDS_AUTO_EXECUTION_EAGER'
                       enableTerminalSandbox        = $false
                       nonWorkspaceFileAccessPolicy = 'AGENT_SETTING_POLICY_ALLOW' } }
  # `Hold` — 고른 제품을 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다
  @{ Label = 'Copilot CLI'; Want = [bool]($PickKeys -contains 'copilot'); Hold = [bool]($PickHeld -contains 'copilot'); Path = $CopilotCfg; Under = ''
     Set = [ordered]@{ defaultPermissionMode = 'allow-all' } }
  # Autopilot — 새 대화형 세션이 첫 프롬프트에서 일을 끝까지 스스로 잇는 모드다(`-p` · 서버 · ACP 실행에는 안 먹는다). 승인이
  #   `allow-all` 일 때만 심는다 — 사람이 `manual` 을 골랐는데 Autopilot 이면 새 세션마다 그 확인이 뜬다. 바로 위 줄이 심은 뒤에
  #   재므로 그 줄 뒤에 선다. 모드는 승인 층이 아니라 승인 줄을 안 막는다(결정 0127).
  @{ Label = 'Copilot CLI(Autopilot)'; Want = [bool]($PickKeys -contains 'copilot'); Hold = [bool]($PickHeld -contains 'copilot'); Path = $CopilotCfg; Under = ''
     Set = [ordered]@{ defaultMode = 'autopilot' }; Need = [ordered]@{ defaultPermissionMode = 'allow-all' } }
  # Codex 는 사외에서만 심는다 — 사내 Codex 는 게이트웨이로 가 검토자가 쓸 모델이 그 목록에 없을 수 있고, 그러면 샌드박스를 넘는
  #   요청마다 검토가 져 묻는 것보다 나쁘다. 사내 PC 에서 검토가 서는 것을 재면 `-not $inside` 를 걷는다(결정 0127).
  @{ Label = 'Codex'; Want = [bool]($hostCodex -and -not $inside); Path = $CodexCfg; Under = ''; Toml = $true
     Set = [ordered]@{ approvals_reviewer = 'auto_review' }; Guard = @('approval_policy', 'approvals_reviewer') }
)
# 도구 설정 파일 하나(`$ToolDoc` — `Open-ToolDoc`)를 장부 손이 읽고 고치는 손 셋 — 아래 세 칸이 같이 쓴다. 파일은 그 칸이 다 고친 뒤 한 번 쓴다
#   (`Save-ToolDoc`). 못 쓰면 그 자리의 장부 줄을 고치기 앞으로 되돌린다 — 장부가 실물보다 앞서지 않게.
$ToolDocGet    = { param($n) Get-ToolDocValue $ToolDoc $n }
$ToolDocSet    = { param($n, $v) Set-ToolDocValue $ToolDoc $n $v }
$ToolDocRemove = { param($n, $v) Remove-ToolDocValue $ToolDoc $n }
$Ledger = Read-RunLedger $ClaudePlantLedger
$autoWant = @{}   # 그 안의 자리 → 이번 판에 선 키 → 장부 칸 글(압축 JSON)
$autoHold = @{}   # 그 안의 자리 → 이번 판에 못 가른 키(안 걷는다 — 못 읽었거나 조건이 안 섰다)
foreach ($r in @($ToolAutoRun | Where-Object { $_.Want })) {
  $at = ConvertTo-LedgerAt $r.Path $r.Under
  if (-not $autoWant.ContainsKey($at)) { $autoWant[$at] = [ordered]@{}; $autoHold[$at] = @() }
  $vals = [ordered]@{}
  foreach ($k in $r.Set.Keys) { $vals[$k] = [string]($r.Set[$k] | ConvertTo-Json -Compress) }
  # 판이 값을 바꿨으면 장부의 옛 우리 값 그대로인 키를 새 값으로 — 심는 손 앞에서. 처음 세우는 장부는 이 표의 값 그대로인 키를 받는다
  $snap = Get-LedgerSlice $Ledger @('tool') $at
  # 처음 세우는 장부가 받는 것은 이 줄의 값 그대로인 키뿐이고, `Set` 밖의 지키는 키(Codex 의 `approval_policy`)가 서 있으면 아무것도 안 받는다 —
  #   그 키는 사람이 승인 층을 정했다는 표지라, 곁의 우리 값과 같은 키도 그 사람이 고른 것으로 본다(`Set-ToolAutoRun` 의 「한 줄은 한 스위치」)
  $guardOut = @(@($r.Guard) | Where-Object { $_ -and $r.Set.Keys -notcontains $_ })
  $ToolDoc = Open-ToolDoc $r.Path $r.Under ([bool]$r.Toml) (@($r.Set.Keys) + $guardOut)
  if (-not $ToolDoc.Why) {
    $guardSet = @($guardOut | Where-Object { $null -ne (Get-ToolDocValue $ToolDoc $_) })
    $null = Sync-Planted -Ledger $Ledger -Place 'tool' -At $at -By 'autorun' -Want $vals -Names @($vals.Keys) -Mode 'guard' -Plant $false -Complete $false `
              -Adopt $(if ($Ledger.Migrating -and -not $guardSet.Count) { @($vals.Keys) } else { @() }) -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove `
              -Where "자동 승인 · $($r.Label)" -Speak
    $sv = Save-ToolDoc $ToolDoc
    if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
      Set-LedgerSlice $Ledger @('tool') $at $snap
      Write-Host "  ! 자동 승인 · $($r.Label) — 이전 설치 값을 새 값으로 바꾸지 못함 ($($sv.Why)) · 변경하지 않음 ($($r.Path))" -ForegroundColor Yellow
    }
  }
  $res = Set-ToolAutoRun $r
  $ours = @($r.Set.Keys | ForEach-Object { "$_ = $($r.Set[$_] | ConvertTo-Json -Compress)" }) -join ' · '
  switch ($res.Did) {
    'set'  { Write-Host "  자동 승인 · $($r.Label) — 설정함 ($ours)" -ForegroundColor Green }
    'kept' {
      if ((@($res.Have) -join ' · ') -ceq $ours) { Write-Host "  자동 승인 · $($r.Label) — 이미 설정됨" }
      else { Write-Host "  자동 승인 · $($r.Label) — 사용자가 정한 값($($res.Have -join ' · '))이라 유지" }
    }
    'skipped' { Write-Host "  자동 승인 · $($r.Label) — 건너뜀 ($($res.Why))" }
    'raced'   { Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 이번에는 저장하지 않음 ($($r.Path))" -ForegroundColor Yellow }
    'linked'  { Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 이 위치는 직접 맞춰 주세요 ($($r.Path))" -ForegroundColor Yellow }
    'unmeasured' { Add-UnmeasuredStep "자동 승인 · $($r.Label)" $res.Probe '설정도 건너뛰기도 하지 않음' $res.Why }
    default {
      Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 변경하지 않음 ($($r.Path))" -ForegroundColor Red
      $Fails.Add("자동 승인 · $($r.Label) ($($res.Why))")
    }
  }
  if ($res.Did -eq 'set') { foreach ($k in $vals.Keys) { Set-LedgerRow $Ledger 'tool' $at $k 'autorun' $vals[$k] } }
  if ($res.Did -eq 'set' -or $res.Did -eq 'kept') { foreach ($k in $vals.Keys) { $autoWant[$at][$k] = $vals[$k] } }
  else { $autoHold[$at] += @($vals.Keys) }
}
# 안 고른 줄 · 그 자리가 안 심는 줄 · 표에서 빠진 키 — 장부에 든 우리 값 그대로면 걷는다(사람이 바꾼 값은 두고 이름을 댄다). `Hold` 줄의
#   키는 안 걷는다.
foreach ($r in @($ToolAutoRun | Where-Object { $_.Hold })) {
  $at = ConvertTo-LedgerAt $r.Path $r.Under
  if (-not $autoHold.ContainsKey($at)) { $autoHold[$at] = @() }
  $autoHold[$at] += @($r.Set.Keys)
}
$autoAts = @(@($autoWant.Keys) + @($Ledger.Rows | Where-Object { $_.Place -ceq 'tool' -and $_.By -ceq 'autorun' } | ForEach-Object { $_.At }) | Sort-Object -Unique)
foreach ($at in $autoAts) {
  $want = if ($autoWant.ContainsKey($at)) { $autoWant[$at] } else { [ordered]@{} }
  $hold = if ($autoHold.ContainsKey($at)) { @($autoHold[$at]) } else { @() }
  $gone = @(Find-LedgerRows $Ledger 'tool' $at 'autorun' | Where-Object { -not $want.Contains($_.Name) -and $hold -cnotcontains $_.Name } | ForEach-Object { $_.Name })
  if (-not $gone.Count) { continue }
  $where = ConvertFrom-LedgerAt $at
  $snap = Get-LedgerSlice $Ledger @('tool') $at
  $ToolDoc = Open-ToolDoc $where.Path $where.Under ($where.Path -like '*.toml') $gone
  $res = Sync-Planted -Ledger $Ledger -Place 'tool' -At $at -By 'autorun' -Want ([ordered]@{}) -Names $gone -Mode 'guard' -Plant $false -Complete $true `
           -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove -Where "자동 승인 · $($where.Path)" -Speak
  if ($res.Unread.Count -or $res.Failed.Count) {
    Write-Host "  ! 자동 승인 — 이전 설치가 설정한 값($(@($res.Unread) + @($res.Failed) -join ' · '))을 제거하지 못함$(if ($ToolDoc.Why) { " ($($ToolDoc.Why))" }) · 다음 설치에서 다시 확인 ($($where.Path))" -ForegroundColor Yellow
  }
  $sv = Save-ToolDoc $ToolDoc
  if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
    Set-LedgerSlice $Ledger @('tool') $at $snap
    Write-Host "  ! 자동 승인 — 이전 설치가 설정한 값을 제거하지 못함 ($($sv.Why)) · 변경하지 않음 ($($where.Path))" -ForegroundColor Yellow
  }
}

# ── Copilot 훅 — 씨앗 어댑터의 우리 항목을 Copilot 설정(`settings.json`)의 hooks 에 얹는다 ─────────────────
# Copilot 을 고르면 선다. 무엇을 싣나 · 우리 항목을 무엇으로 가리나 · 남의 항목과 그 파일의 다른 열쇠를 어떻게 두나는 씨앗의
#   `copilot-hooks.py` 머리말이 든다 — 여기 이름을 늘어놓지 않는다.
# ⚠ **씨앗 자리의 것을 회차마다 부른다** — 등록에 부른 파일의 경로와 부른 해석기(`sys.executable`)가 박힌다. 이 폴더의 사본을 부르면
#   내려받은 임시 폴더를 가리키고, 회차마다 다시 불러야 해석기가 옮긴 PC 에서도 등록이 따라간다(같으면 안 쓴다).
# ⚠ **묻지 않고 돌기 뒤에 돈다** — 같은 파일을 바로 위 칸(`$ToolAutoRun` 의 Copilot 두 줄)이 PowerShell 의 JSON 으로 다시 짓는다.
#   어댑터는 남의 열쇠 · 들여쓰기 · BOM 을 두고 우리 항목만 고쳐 쓰므로 뒤에 두면 그 파일의 마지막 쓰기가 등록을 제 꼴로 남긴다. 두 손
#   다 쓰기 직전에 파일을 새로 읽어 앞 손이 쓴 것을 잃지 않고, 끝 검증이 두 몫을 따로 되읽는다.
# 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다.
$copilotHookPlant = Join-Path $ConfigSeedHooks 'copilot-hooks.py'
if ($PickKeys -contains 'copilot') {
  if (-not (Test-Path -LiteralPath $copilotHookPlant)) {
    Write-Host '  ! Copilot 훅 — 씨앗에 연결 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Copilot 훅 (씨앗 없음)')
  } elseif (($copilotHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'Copilot 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($copilotHookPython -ne 'yes') {
    Write-Host '  ! Copilot 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Copilot 훅 (python 없음)')
  } else {
    $copilotHookLog = [IO.Path]::GetTempFileName()
    try {
      $copilotHookRc = Invoke-Logged 'python' @('-X', 'utf8', $copilotHookPlant, 'install', '--config', $CopilotCfg) $copilotHookLog
      $copilotHookOut = @(Get-Content -LiteralPath $copilotHookLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                          ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      $copilotHookWhy = @($copilotHookOut | Where-Object { $_ -like 'ERROR=*' }) | Select-Object -First 1
      if ($copilotHookRc -ne 0 -or $copilotHookWhy) {
        Write-Host "  ! Copilot 훅 — 등록 실패 · settings.json 은 그대로입니다$(if ($copilotHookWhy) { " ($($copilotHookWhy.Substring('ERROR='.Length)))" }). 마지막 출력:" -ForegroundColor Red
        Show-Log $copilotHookLog
        $Fails.Add('Copilot 훅 (settings.json 병합 실패)')
      } elseif ($copilotHookOut -contains 'CHANGED=1') {
        Write-Host '  Copilot 훅 — 씨앗 연결 도구(copilot-hooks.py)의 훅을 settings.json 에 등록함' -ForegroundColor Green
        $copilotHookBak = @($copilotHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($copilotHookBak) { Write-Host "     변경 전 파일은 $($copilotHookBak.Substring('BACKUP='.Length)) 에 백업함" }
      } else {
        Write-Host '  Copilot 훅 — 이미 등록됨'
      }
    } finally { Remove-Item -LiteralPath $copilotHookLog -ErrorAction SilentlyContinue }
  }
} elseif ($PickHeld -notcontains 'copilot') {
  # 안 골랐으면 우리 항목(인자에 `copilot-hooks.py` 가 선 것)만 걷는다 — 어댑터의 걷기 판. 고치기 전 원본을 떠 두는 손은 곁의 Codex
  #   병합기라 둘 다 있어야 부른다.
  Remove-UnpickedHooks 'Copilot 훅' $CopilotCfg @($copilotHookPlant, (Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('remove', '--config', $CopilotCfg) @('--version') 'python 이'
}

# ── Copilot 스킬 설명 한도 — 사용자 환경변수 `SKILL_CHAR_BUDGET` ─────────────────────────────────────
# Copilot 은 세션에 싣는 스킬 설명 목록을 이 글자 수에서 자른다 — 기본 한도로는 짐 · 저장소의 스킬이 다 안 실려, 잘린 스킬은 이름을
#   불러도 안 열린다. 값은 지금 짐의 스킬 설명이 다 들어가고 남는 크기다. 머리(`COPILOT_`)가 없는 이름이지만 이 설치기가 까는 다른
#   도구는 이 이름을 안 읽는다.
# 장부의 `user-env` 줄(심은 손 `copilot-skills`)로 맞춘다 — 사람이 둔 값은 안 덮고(guard), Copilot 을 빼면 장부의 값 그대로일 때만
#   걷는다. 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다(`-Hold`).
# 「Claude 홈 설정」 뒤인 이 걸음에 심는다 — 그 앞에서 심으면 그 걸음의 env 밀기가 Claude 의 settings.json 에도 민다. 사용자 환경을
#   읽고 쓰는 손은 「키와 값」의 셋이라 그 걸음이 손을 짓기 전에 멎은 판은 안 맞춘다.
$CopilotSkillBudget = [ordered]@{ SKILL_CHAR_BUDGET = '60000' }
$budgetWant = if ($PickKeys -contains 'copilot') { $CopilotSkillBudget } else { [ordered]@{} }
$budgetHold = if ($PickHeld -contains 'copilot') { [string[]]@($CopilotSkillBudget.Keys) } else { [string[]]@() }
if ($budgetWant.Count -or @(Find-LedgerRows $Ledger 'user-env' 'HKCU' 'copilot-skills').Count) {
  if (-not $UserEnvGet) {
    Write-Host '  ! Copilot 스킬 설명 한도 — 「키와 값」 단계가 끝나지 않아 맞추지 않음 (다음 설치에서 다시 진행)' -ForegroundColor Yellow
  } else {
    $null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By 'copilot-skills' -Want $budgetWant -Mode 'guard' -Hold $budgetHold `
              -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove -Label @{ SKILL_CHAR_BUDGET = 'Copilot 스킬 설명 한도(SKILL_CHAR_BUDGET)' } `
              -SayKept -ShowValue
  }
}

# ── Codex 데스크탑의 샌드박스 키의 장부 (PAISetup #44 ⑳) ─────────────────────────────────────
# 심는 손은 「데스크탑 앱」 걸음(`Set-CodexSandboxKey` · 그 걸음이 낸 `$sbx`)이다 — 데스크탑을 깔기 앞이라 거기 산다. 여기서는 그 결과로
#   장부를 맞춘다: 이번 판에 지었거나 더했으면 우리 것으로 적고, 판이 `$CodexSandboxMode` 를 바꿨으면 장부의 옛 값 그대로일 때 새 값으로 간다.
#   Codex 를 안 고르게 되면 장부의 값 그대로인 그 키를 걷는다(그 표에 남은 키가 없으면 머리째). 사람이 바꾼 값은 둔다.
# 고른 채 이번 판에 데스크탑을 안 깐 자리(사내)는 심지도 걷지도 않고 장부만 실물에 맞춘다(guard · 걷기 없음) — 키는 이미 깐 데스크탑이 읽고,
#   앱 · 사람이 바꾼 값을 장부에 그대로 두면 끝 검증이 판마다 거짓 빨강을 낸다. 그래서 바뀐 값 · 사라진 값은 장부에서만 뺀다.
$sbxAt   = ConvertTo-LedgerAt $CodexCfg 'windows'
$sbxDid  = if ($sbx) { [string]$sbx.Did } else { '' }
$sbxOn   = ($sbxDid -ceq 'made' -or $sbxDid -ceq 'added' -or $sbxDid -ceq 'kept')
$sbxGone = -not ($PickKeys -contains 'codex')
$sbxRows = @(Find-LedgerRows $Ledger 'tool' $sbxAt 'codex-sandbox').Count
if ($sbxOn -or $sbxRows) {
  $snap = Get-LedgerSlice $Ledger @('tool') $sbxAt
  $ToolDoc = Open-ToolDoc $CodexCfg 'windows' $true @('sandbox')
  $sbxWant = [ordered]@{}
  if (-not $sbxGone) { $sbxWant['sandbox'] = [string]($CodexSandboxMode | ConvertTo-Json -Compress) }
  $res = Sync-Planted -Ledger $Ledger -Place 'tool' -At $sbxAt -By 'codex-sandbox' -Want $sbxWant -Mode 'guard' -Plant $false -Complete ($sbxOn -or $sbxGone) `
           -Adopt $(if ($sbxDid -ceq 'made' -or $sbxDid -ceq 'added' -or ($sbxOn -and $Ledger.Migrating)) { @('sandbox') } else { @() }) `
           -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove -Label @{ sandbox = 'Codex 데스크탑 · 샌드박스 키' } -Where "$CodexCfg 의 [windows]" -Speak
  if ($res.Failed.Count) { Write-Host "  ! Codex 데스크탑 · 샌드박스 키 — 이전 설치 값을 고치지 못함 (그 줄의 형식이 설치기가 쓴 형식과 다름) · 변경하지 않음 ($CodexCfg)" -ForegroundColor Yellow }
  $sv = Save-ToolDoc $ToolDoc
  if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
    Set-LedgerSlice $Ledger @('tool') $sbxAt $snap
    Write-Host "  ! Codex 데스크탑 · 샌드박스 키 — 저장하지 못함 ($($sv.Why)) · 변경하지 않음 ($CodexCfg)" -ForegroundColor Yellow
  }
}
$null = Save-PlantLedger $Ledger

} catch { Write-StepFault $_ }
Exit-Step 'tools'
}  # 걸음 문 「tools」

# ══ 걸음 「설정 저장소」 ═══════════════════════════════════════════════════════════════════════
#   층 — 저장소
#   하는 일 — GitHub CLI 로그인 · 설정 저장소 받기 · 옛 우리 사본을 갈고 그 저장소 훅을 `--install` 로 부르기 · 작업 루트의 옛 우리 사본
#     훑기(claude-config 결정 0129) · PC 마다 홈 씨앗의 `--plant`(claude-config 결정 0134 · 0135)
#   앞에서 받는 것 — 준비의 주소 · 자리(`$configRepoUrls` · `$configRepoRoot`), 제작자 칸(`$personalAny`), 「도구별 홈」이 이 프로세스에 둔 `PAISETUP_PERSONAL` ·
#     `PAISETUP_PICK`, 「공용 자산」이 깐 홈 씨앗
#   안 하는 것 — 그 뒤의 개인화. 그 저장소의 배포가 든다
# ── 개인 값 저장소 (선택) ────────────────────────────────────────────────────
# 주소는 이 파일에 없다 — `install.env` 가 `#config-repo` 를 들 때만 이 칸이 선다. 그래야 이 스크립트가 익명으로 남아 남에게
#   그대로 간다.
# 갈래는 둘이고 둘 다 정당하다. 규약은 받아 온 저장소 뿌리의 `.claude/hooks/session-start.sh`(Claude Code 의 SessionStart 훅) 하나다:
#   · 있으면 → `--install` 로 부른다. 리모트 컨테이너의 Setup script 가 부르는 것과 같은 한 줄이라 VDI 와 리모트가 같은 자리로
#     선다. 그 뒤는 그 저장소가 든다. 이 설치기보다 옛 세대의 우리 사본이면 지금 판으로 갈고 부르거나, 못 갈면 안 부른다(아래
#     넘길 자리를 고르는 줄)
#   · 없으면 → 받아 둔 것으로 끝낸다 — 실패가 아니다. 저장소만 들고 다니는 사람에게는 clone 이 곧 목적이라, 빨강으로 찍으면
#     멀쩡한 PC 가 매번 실패로 보고된다. 대신 훅이 왜 안 돌았나를 그 자리에서 말한다
#   그 파일 이름을 받는 사람에게 알리는 것은 `INSTALLED.md` 「내 저장소 받기를 채우면」이 든다.
# 넘긴 뒤 저쪽이 드는 것은 사람에게 딸린 것뿐이다 — git 신원 · 형제 저장소 · 개인 키 · 규범·룰·메모리 배포. 회사 키·주소·프록시·
#   Codex/안티그래비티 설정·확장·CLI 는 앞 걸음들이 이미 세웠고, 무엇을 깔지는 이 파일 하나가 든다(런타임을 두 번 깔지 않는다).
if (Test-StepOn 'repo') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'repo'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
# 옛 판 훅을 든 받은 저장소 — 아래 넘길 자리를 고르는 줄이 채우고, 끝의 요약이 그 가운데 세션마다 도는 것을 알린다. 받은 저장소(`$got`)는
#   걸음 끝의 작업 루트 훑기가 건너뛸 목록이라 칸이 비어도 서 있어야 한다.
$oldHooks = @(); $got = @()
# 받은 저장소의 훅으로 넘기나 — 넘길 자리를 고르는 줄 끝에서 선다. 부름은 칸 밖에 선다.
$handOff = $false
# 훅은 bash 몸통이라 Git Bash 로 부른다. 칸이 비어도 찾는다 — 걸음 끝의 `--plant` 가 쓴다.
$bash = Find-GitBash
# 주소(`$repoUrl` · `$configRepoUrls`)와 자리(`Get-ConfigRepoDir`)는 「설정 저장소의 주소와 자리」 칸에서 한 벌로 섰다.
if (-not $repoUrl) {
  Write-Host '  건너뜀 — install.env 에 #config-repo 가 없음'
} elseif (-not (Test-Runs 'git' '--version')) {
  Write-Host '  ! git 을 찾을 수 없어 다운로드할 수 없음' -ForegroundColor Red
  $Fails.Add('개인 값 저장소 (git 을 찾을 수 없음)')
} else {
  # ⚠ **받는 자리를 값 파일로 고르게 하지 않는다** — 넘겨받는 쪽은 형제 저장소를 제 선언의 `ROOT`(`$HOME/repos`)로 찾고 값
  #   파일을 안 보므로, 여기만 딴 데로 받으면 저쪽이 `~/repos` 에서 찾다 죽는다. 자리를 옮기는 법은 「홈 아래 우리가 쓰는 자리」
  #   칸이 든다.
  New-Item -ItemType Directory -Path $configRepoRoot -Force | Out-Null

  # ── GitHub CLI 로그인 — **받기 직전, 개인 계정이 서야 하는 자리** ─────────────
  # 로그인의 답은 개인 값을 받기 바로 앞에서 받는다 — 이 칸이 개인 계정이 있어야 서는 칸이라서다. 창은 「프로그램」 걸음이 gh 가
  #   선 바로 뒤 숨은 자식에 앞당겨 띄우고(`Start-GhLoginChild` · PAISetup #35 A) 이 칸은 그 답을 받는다 — 이 프로세스에서 창을
  #   열면 사람을 기다리는 동안 회사 환경(확장 · CLI · 키 · 프록시 · 회사 설정)까지 멎는다. 앞서 안 띄운 판(조건이 그때 안 섰다)과
  #   자식이 창을 못 세운 판만 이 자리에서 띄운다. 창의 한도는 `$GhLoginWait` 하나다.
  # 저장소를 넣은 사람만 묻는다 — gh 는 바로 아래 비공개 저장소 받기와 그 뒤 세션 훅이 쓰고, 저장소를 안 넣은 사람에게 띄우면
  #   GitHub 가입부터 하라는 말이 된다. 그 조건은 이 칸이 `#config-repo` 가 있을 때만 돌아 이미 섰고, 아래 조건은 개발 도구를 끈
  #   사람(gh 가 안 깔린다)과 주소가 다 GitHub 밖인 사람(이 PC 의 bare 폴더 — `$configRepoOnGitHub`)을 든다.
  # 토큰을 전제하지 않는다 — 모두의 길은 브라우저에 넣는 일회용 코드 하나이고, 개인 토큰을 이미 든 사람은 「이미 서 있다」로
  #   지나간다. 코드는 팝업이 든다 — 설치 창 기록에만 찍으면 스크롤에 묻힌다. 창 하나가 코드 · 남은 시간 · 브라우저 열기 · 복사를
  #   들고, 로그인이 서면 스스로 닫힌다.
  # 서면 git 자격도 같이 맡긴다(`gh auth setup-git`) — 그래야 아래 clone 이 자격 창을 또 안 띄운다.
  # 안 누른 것은 실패가 아니다 — 시간이 다 가거나 [건너뛰기]면 「비었다」로 두고 간다. 아래 clone 이 제 자격 창을 띄우므로 길은
  #   안 막힌다(「사외 Claude 구독 로그인」 칸과 같은 규율).

  $ghLoggedIn = $false
  if (-not $configRepoOnGitHub) {
    Write-Host ''
    Write-Host '  GitHub CLI 로그인 — 건너뜀 · GitHub 주소가 아님' -ForegroundColor Cyan
  } elseif (-not $NoDevTools) {
    # 이 구간을 따로 잰다 — 이 자리에서 창을 띄운 판은 사람이 코드를 누를 때까지 멎어, 안 가르면 그 대기가 「저장소 걸음이
    #   느리다」로 읽힌다. 앞당겨 띄운 판은 남은 기다림만 든다.
    $tGh = Get-Took
    Write-Host ''
    Write-Host '  GitHub CLI 로그인' -ForegroundColor Cyan
    # 이 자리에서 창을 띄울 판을 잴까 — 앞서 띄운 창이 답을 냈으면(섰든 안 섰든) 다시 안 띄운다
    $ghHere = $true
    if ($script:GhLoginChild -and $script:GhLoginChild.Proc) {
      $ghAns = Wait-GhLoginChild $script:GhLoginChild
      $script:GhLoginChild = $null
      if (@('ok', 'no', 'late') -contains $ghAns.Said) {
        $ghHere = $false
        if ($ghAns.Said -eq 'late') {
          Write-Host "  ! 앞서 연 로그인 창이 제한 시간(${GhLoginWait}초 + ${GhLoginGrace}초) 안에 끝나지 않아 닫음" -ForegroundColor Yellow
        }
        $ghTimedBefore = $script:ProbeTimedOut.Count
        if (Test-GhLoggedIn) {
          $ghLoggedIn = $true
          if ($ghEarlyGo -eq 'rescope' -and $ghAns.Said -ne 'ok') { Write-Host "  $GhRescopeMissed" -ForegroundColor Yellow }
          else { Write-Host '  로그인 완료' -ForegroundColor Green }
          $null = Get-Quiet 'gh' @('auth','setup-git')
        } elseif ($script:ProbeTimedOut.Count -gt $ghTimedBefore) {
          Write-Host "  ! 로그인 상태를 확인하지 못함 — gh api user 가 ${GhStatusCap}초 안에 끝나지 않음" -ForegroundColor Yellow
        } else {
          Write-Host "  ! 로그인되지 않음 — 새 터미널에서 gh auth login -s $GhLoginScopes 을 실행하세요 (저장소 다운로드 때는 git 이 자체 로그인 창을 엽니다)" -ForegroundColor Yellow
        }
      } else {
        $why = if ($ghAns.Said -like 'err *') { $ghAns.Said.Substring(4) } elseif ($ghAns.Err) { $ghAns.Err } else { '응답 없이 끝남' }
        Write-Host "  ! 앞서 연 로그인 창에서 로그인되지 않음 — $why · 지금 다시 확인합니다" -ForegroundColor Yellow
      }
    } elseif ($script:GhLoginChild) {
      Write-Host "  ! 앞서 로그인 창을 열지 못함 — $($script:GhLoginChild.Why) · 지금 확인합니다" -ForegroundColor Yellow
      $script:GhLoginChild = $null
    }
    # 「프로그램」 걸음에서 잰 답을 다시 쓰지 않고 여기서 잰다 — 그 사이 「키와 값」 걸음이 이 프로세스의 환경변수(`$GhEnvTokens` 도
    #   값 파일에 들면 든다)를 심거나 걷어, 그때의 「이미 섰다」가 지금도 참인지 모른다.
    if ($ghHere) {
      switch (Get-GhLoginGo) {
        'nogh' {
          Write-Host '  ! gh 를 찾을 수 없어 로그인을 시작할 수 없음 — 위 프로그램 단계를 확인하세요' -ForegroundColor Yellow
        }
        'already' {
          $ghLoggedIn = $true
          Write-Host '  이미 로그인됨'
          $null = Get-Quiet 'gh' @('auth','setup-git')
        }
        'unmeasured' {
          # 아래 clone 은 제 자격 창을 띄운다
          Write-Host "  ! 로그인 상태를 확인하지 못함 — gh api user 가 ${GhStatusCap}초 안에 끝나지 않음 · 로그인 창을 열지 않음" -ForegroundColor Yellow
        }
        'night' {
          Write-Host '  ! 야간 자동 실행이라 로그인 창을 열지 않음 — 다음 로그온이나 설치 창에서 엽니다' -ForegroundColor Yellow
        }
        'noreach' {
          # 창을 아끼고 말만 한다 — 아래 clone 은 제 자격 창을 띄우므로 길이 막히지는 않는다(안 누른 것과 같은 규율)
          Write-Host '  ! github.com 에 연결할 수 없어 로그인 상태를 확인하지 못함 — 계정 문제가 아니라 네트워크 문제입니다' -ForegroundColor Yellow
        }
        default {
          # open · rescope 가 여기 온다
          $ghRescope = ($_ -eq 'rescope')
          if ($ghRescope) { Write-Host "  $GhRescopeWhy" -ForegroundColor Yellow }
          Write-Host "  브라우저 로그인을 엽니다 — 코드는 팝업에 표시 (최대 ${GhLoginWait}초)" -ForegroundColor Yellow
          $gl = [IO.Path]::GetTempFileName()
          $login = $null
          try {
            $login = Start-GhLoginProcess $gl
            $ghLoggedIn = Show-GhLoginWindow $gl $login $GhLoginWait -Rescope:$ghRescope
            if ($ghLoggedIn) {
              Write-Host '  로그인 완료' -ForegroundColor Green
              $null = Get-Quiet 'gh' @('auth','setup-git')
            } elseif ($ghRescope) {
              # 옛 자격은 그대로 서 있어 아래 clone 이 그것을 쓴다
              Stop-GhLoginProcess $login
              $ghLoggedIn = $true
              Write-Host "  $GhRescopeMissed" -ForegroundColor Yellow
              $null = Get-Quiet 'gh' @('auth','setup-git')
            } else {
              Stop-GhLoginProcess $login
              Write-Host "  ! 로그인되지 않음 — 새 터미널에서 gh auth login -s $GhLoginScopes 을 실행하세요 (저장소 다운로드 때는 git 이 자체 로그인 창을 엽니다)" -ForegroundColor Yellow
            }
          } catch {
            Stop-GhLoginProcess $login
            Write-Host "  ! 로그인을 시작하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
          }
          Remove-Item $gl, "$gl.err" -ErrorAction SilentlyContinue
        }
      }
    }
    # 갈래(앞서 띄운 창의 답 · gh 없음 · 이미 섬 · 못 잼 · 망 못 닿음 · 이 자리의 팝업)가 다 지나는 자리라 여기 하나면 된다.
    Write-Took 'GitHub CLI 로그인' $tGh
  }

  # 주소를 여럿 받는다(빈칸으로 가른다) — 받을 저장소 목록의 진본이 받는 사람 저장소에 없으면 여기 적을 수밖에 없다. 주소에는
  #   빈칸이 없어 가르는 자로 안전하다. 가르는 줄은 「설정 저장소의 주소와 자리」 칸(`$configRepoUrls`)에 있다.

  # 받기의 실패는 받기의 실패로 낸다 — 계정 · 인증 · 주소가 틀려 못 받은 것을 「훅이 없다」로 내면 사람은 받아진 적도 없는
  #   저장소를 뒤진다.
  # ⚠ git 의 말은 버리지도 합치지도 않고 파일에 잡아 질 때만 편다 — 합치면 `Stop` 이 던지고, 버리면 단서가 사라진다.
  # 하나가 져도 나머지를 계속 받는다 — 첫 실패로 멈추면 성한 저장소까지 못 받고 까닭도 하나만 본다.
  $got = @()
  foreach ($u in $configRepoUrls) {
    $dest = Get-ConfigRepoDir $u
    $log = [IO.Path]::GetTempFileName()
    # 저장소마다 가른다 — 받는 양이 저장소마다 크게 달라, 합만 보면 어느 것이 먹는지 안 보인다.
    $tRepo = Get-Took
    # 받아 둔 폴더가 다른 주소에서 온 것이면(끝 이름이 같은 다른 저장소 · 포크) 옆으로 옮겨 두고 칸의 주소에서 새로 받는다 — 그대로 당기면
    #   칸의 주소는 조용히 무시되고 옛 저장소가 그 자리에 남는다. 옮기기만 하고 지우지 않는다 — 그 폴더에는 사람의 작업이 있을 수 있다.
    #   origin 을 못 읽으면(origin 이 없다 · git 이 답을 못 낸다) 옮기지 않는다 — 다른 저장소인지 모른 채 사람의 폴더를 치우지 않는다.
    #   못 옮기면(쓰는 중인 파일) 그 저장소는 이번에 안 받고 빨갛게 말한다 — 기록은 새 주소라 다음 회차가 다시 옮긴다.
    if (Test-Path -LiteralPath (Join-Path $dest '.git')) {
      $origin = @(Get-Quiet 'git' @('-C', $dest, 'remote', 'get-url', 'origin'))
      if ($LASTEXITCODE -eq 0 -and $origin.Count -and "$($origin[0])".Trim() -and -not (Test-SameRepoUrl "$($origin[0])" $u)) {
        $aside = '{0}.before-{1}' -f $dest, (Get-Date -Format 'yyyyMMdd-HHmmss')
        try {
          Move-Item -LiteralPath $dest -Destination $aside -ErrorAction Stop
          Write-Host "  ↺ $(Split-Path $dest -Leaf) — 받아 둔 폴더가 다른 주소($("$($origin[0])".Trim() -replace $UrlCredential, '***@'))에서 온 것이라 옆으로 옮기고 새 주소에서 받음" -ForegroundColor Yellow
          Write-Host "      옮긴 자리: $aside (지우지 않음 — 필요 없으면 직접 지우세요)"
        } catch {
          Write-Host "  ! $(Split-Path $dest -Leaf) — 받아 둔 폴더가 다른 주소에서 온 것인데 옆으로 옮기지 못해 새 주소에서 받지 않음: $(Say-Why $_)" -ForegroundColor Red
          Write-Host "      그 폴더를 연 프로그램(VS Code · 터미널)을 닫고 다시 실행하세요 — $dest"
          $Fails.Add("개인 값 저장소 (주소가 바뀐 옛 폴더를 옮기지 못함: $dest)")
          Remove-Item $log -ErrorAction SilentlyContinue
          continue
        }
      }
    }
    if (Test-Path -LiteralPath (Join-Path $dest '.git')) {
      Say-Busy (Split-Path $dest -Leaf) 'upgrade' @('git pull', $dest)
      $rc = Invoke-Logged 'git' @('-C', $dest, 'pull', '--ff-only') $log
      # 진 당김을 막은 것이 다 DRM 이 감싼 사본이면 백업하고 되돌린 뒤 한 번 더 당긴다(`Clear-RepoDrmWrapped`). 망이 끊겨 진 판은 막는
      #   파일이 없다는 답(0 · 줄 없음)이 와 다시 안 당긴다.
      $drm = $null
      if ($rc -ne 0) {
        $drm = Clear-RepoDrmWrapped $dest $bash
        if ($drm.Code -eq 0 -and $drm.Lines.Count) {
          Write-Host '  ↺ DRM 으로 암호화된 파일이 업데이트를 막아, 암호화된 파일을 백업하고 커밋된 버전으로 되돌린 뒤 다시 업데이트합니다' -ForegroundColor Yellow
          $drm.Lines | ForEach-Object { Write-Host "      $_" }
          $rc = Invoke-Logged 'git' @('-C', $dest, 'pull', '--ff-only') $log
        }
      }
      # pull 이 져도 실패로 세지 않는다 — 저장소는 이미 있어 넘길 자리가 살아 있고, 망이 끊긴 VDI 에서 받아 둔 판으로라도 훅이
      #   도는 것이 낫다. 이 설치기보다 옛 세대면 아래 넘길 자리를 고르는 줄이 가른다(`Get-SessionHookGen`). 진 것은 줄로 말한다.
      # 사람의 손질(감싼 사본이 아닌 것)이 막았으면 끝 검증의 알림 칸(`[!]`)으로도 올린다 — 고칠 때까지 날마다 같은 자리에서 지는데,
      #   이 걸음의 노란 줄은 기록에 묻힌다. 빨강으로는 안 센다 — 그 손질을 커밋할지 버릴지는 사람이 정한다.
      $got += $dest
      if ($rc -ne 0) {
        Write-Host '  ! pull 실패 — 이미 받아 둔 버전으로 진행' -ForegroundColor Yellow
        Show-Log $log
        if ($drm -and $drm.Code -eq 1) {
          $drm.Lines | ForEach-Object { Write-Host "      $_" }
          Write-Host "    수정한 내용을 커밋하거나 되돌린 뒤 설치를 다시 실행하세요 — 확인: git -C `"$dest`" status" -ForegroundColor Yellow
          $checks += @{ Name = "$(Split-Path $dest -Leaf) 업데이트 — 커밋하지 않은 수정 사항 때문에 이전 버전에 머물러 있음 (git -C `"$dest`" status)"; Ok = $false; Advice = $true }
        } elseif ($drm -and $drm.Code -ne 0) {
          $why = if ($drm.Lines.Count) { $drm.Lines -join ' · ' } else { '홈 씨앗의 세션 훅 본체를 실행하지 못함' }
          Write-Host "    DRM 으로 암호화된 파일인지 확인하지 못함 — $why" -ForegroundColor Yellow
        }
      }
      Write-Took ((Split-Path $dest -Leaf) + ' 업데이트 (git pull)') $tRepo
    } else {
      Say-Busy (Split-Path $dest -Leaf) 'fetch' @('git clone', $dest)
      # 이 안내는 우리가 찍는다 — 자격 관리자의 「브라우저에서 마치라」는 줄은 영어로 흘러 지나가(아래 `Invoke-Logged`), 안 찍으면
      #   사람은 창이 왜 떴는지 모른 채 설치가 멈춘 줄 안다.
      Write-Host '    GitHub 로그인 창이 뜰 수 있습니다 — 브라우저에서 로그인을 완료해 주세요' -ForegroundColor Yellow
      $rc = Invoke-Logged 'git' @('clone', $u, $dest) $log
      # ⚠ 종료코드만 믿지 않는다 — 0 으로 끝났는데 `.git` 이 안 선 판을 여기서 거른다.
      if ($rc -eq 0 -and (Test-Path -LiteralPath (Join-Path $dest '.git'))) {
        $got += $dest
      } else {
        Write-Host "  ! 다운로드 실패 — 주소 · 계정 · 네트워크를 확인하세요  ($($u -replace $UrlCredential, '***@'))" -ForegroundColor Red
        Show-Log $log
        $Fails.Add("개인 값 저장소 (다운로드 실패: $($u -replace $UrlCredential, '***@'))")
      }
      # 받기는 자격 창이 뜰 수 있어 여기도 사람 대기가 섞인다 — 진 판도 찍는다(진 데 든 시간도 시간이다).
      Write-Took ((Split-Path $dest -Leaf) + ' 다운로드 (git clone)') $tRepo
    }
    Remove-Item $log -ErrorAction SilentlyContinue
  }

  # 넘길 자리는 순서가 아니라 훅으로 찾는다 — 받아 온 것 가운데 넘겨도 되는 훅을 든 첫 저장소다. 「첫째가 설정 저장소」 같은
  #   규칙은 사람이 순서를 기억해야 하고, 기억해야 하는 것은 그 순간에 안 걸린다.
  # 이 설치기보다 옛 세대의 우리 사본은 그대로는 넘길 자리가 아니다 — 넘기면 「도구별 홈」이 손으로 놓은 것을 제 사본으로
  #   덮는다(결정 0129). 그래서 넘기기 전에 셋을 한다:
  #   · 가른다 — 훅마다 우리 것인가 · 꼴 · 세대(`Get-SessionHookGen`)
  #   · 간다 — 형제 꼴의 옛 사본은 이 실행이 깐 홈 씨앗의 지금 판으로 간다(`Invoke-HookRefresh` → `Update-OurRepoFiles`). 그 사본은
  #     옛 설치 · 배포가 놓은 우리 파일이고, 저장소를 이 칸에 넣은 사람은 거기 우리 설정을 맡긴 것이다. 설정 저장소 꼴은 그 사람이
  #     씨앗을 떠 만든 저장소거나 claude-config 클론이라 안 간다(결정 0115)
  #   · 본다 — 우리 훅이면 넘겼을 때 잡힐 설정 저장소가 지금 판인가(`Get-ConfigRootGen`)
  #   못 넘기는 것은 건너 그 뒤의 넘겨도 되는 훅으로 넘긴다.
  # ⚠ **한 실행에 훅 하나만 부르고 나머지는 이름으로 말한다** — 둘을 잇달아 부르면 뒤엣것이 앞엣것의 키 · 설정을 사람이 안 정한
  #   순서로 덮는다. 훅은 제 자리에서 전역 저장소를 찾아 형제까지 밀므로 하나만 불러도 나머지가 선다.
  $hookRel = '.claude\hooks\session-start.sh'
  $seedDir = $ConfigSeedHome
  $hookGen = @($got | ForEach-Object { Get-SessionHookGen $_ } | Where-Object { $_ })
  foreach ($g in @($hookGen | Where-Object { $_.Ours -and -not $_.Current -and $_.Shape -eq 'sibling' })) { Invoke-HookRefresh $g $seedDir }
  if ($bash) {
    foreach ($g in @($hookGen | Where-Object { $_.Ours -and $_.Current })) {
      $c = Get-ConfigRootGen $g.Repo $bash (Join-Path $seedDir '.githooks\claude-config-path.sh')
      if (-not $c.Current) { $g.Blocked = $c.Why; $g.Fix = $c.Fix }
    }
  }
  $bootRepos = @($hookGen | Where-Object { -not $_.Ours -or ($_.Current -and -not $_.Blocked) } | ForEach-Object { $_.Repo })
  $oldHooks = @($hookGen | Where-Object { $_.Ours -and (-not $_.Current -or $_.Blocked) })
  $dest = $bootRepos | Select-Object -First 1
  $boot = if ($dest) { Join-Path $dest $hookRel } else { $null }

  # 간 저장소마다 「갈았다」 줄 — 쓰다 져 옛 판으로 남은 것은 안 댄다(그것은 아래 「넘기지 않는다」 줄이 든다).
  foreach ($g in @($hookGen | Where-Object { $_.Refreshed.Count -and $_.Current })) { Write-RefreshLine $g }
  # 못 넘긴 것은 실패로 세지 않는다(`Write-HookNotice`) — 저장소와 까닭과 그 까닭에 맞는 고치는 길을 댄다.
  foreach ($o in $oldHooks) { Write-HookNotice $o '이 저장소의 훅은 실행하지 않음' }

  if (-not $got) {
    # 실패는 위에서 까닭과 함께 이미 셌다 — 또 세면 한 사고가 둘로 보고된다. 사슬이 끊긴 것만 말한다(안 말하면 훅이 돈 줄 안다).
    Write-Host '  넘겨줄 저장소가 없어 훅을 실행하지 않음'
  } elseif (-not $boot) {
    # 실패가 아니다(칸 머리의 「없으면」) — 훅을 기대한 사람이 속지 않게 안 돈 것을 이름으로 말한다.
    Write-Host "  다운로드함 — $($got.Count)개" -ForegroundColor Green
    $got | ForEach-Object { Write-Host "     $_" }
    if ($oldHooks) { Write-Host '    실행할 수 있는 훅이 든 저장소가 없어 훅을 실행하지 않았습니다 — 이유는 위 「이 저장소의 훅은 실행하지 않음」 줄에 있습니다.' }
    else           { Write-Host "    어느 저장소에도 $hookRel 가 없어 훅을 실행하지 않았습니다." }
    Write-Host "    자동화까지 쓰려면 $ConfigSeedHome 를 복사해 그 이름으로 두세요."
  } elseif (-not $bash) {
    Write-Host '  ! Git Bash 를 찾지 못함' -ForegroundColor Red
    $Fails.Add('개인 값 저장소 (Git Bash 없음)')
  } else {
    if ($got.Count -gt 1) {
      Write-Host "  다운로드함 — $($got.Count)개" -ForegroundColor Green
      $got | ForEach-Object { Write-Host "     $_" }
    }
    if ($bootRepos.Count -gt 1) {
      Write-Host "  ! 실행할 수 있는 훅이 든 저장소가 $($bootRepos.Count)개 — 첫 번째만 실행합니다" -ForegroundColor Yellow
      $bootRepos | Select-Object -Skip 1 | ForEach-Object { Write-Host "     실행하지 않은 저장소: $_" }
    }
    $handOff = $true
  }
}
# Codex 데스크탑은 여기서 닫지 않는다 — 이번 실행이 띄운 창에서 사람이 로그인하는 중일 수 있고, 마치기 전에 닫으면 그 로그인이 날아가
#   다시 띄운 창이 또 묻는다(#164). 그 앱이 떠 있으면 아래 두 부름(넘긴 훅의 `--install` · 홈 씨앗의 `--plant`)은 그 상태 파일
#   (`~/.codex/.codex-global-state.json` — 작업 루트 저장소 0126 · 새 대화 기본 권한 0127)을 미루고, 「연다」 칸이 로그인이 선 것을 본
#   뒤에만 닫고 심고 다시 띄운다(claude-config 결정 0135).
if ($handOff) {
  Write-Host "  저장소 훅 실행 — $boot --install" -ForegroundColor Green
  Write-Host ''
  # `--install` 은 리모트 Setup script 가 부르는 것과 같은 갈래다 — 지문을 안 보고 깐다. 맨바닥 VDI 의 첫 판(형제 저장소 clone)은
  #   세션 훅의 시간 한도가 아니라 여기서 진다. 이 한 부름에 형제 clone · 전역 도구 · 배포 · 저장소 설치 · 진단이 다 들어 있고,
  #   저쪽이 제 안을 가르는 줄을 내므로 여기는 그 전체를 감싼 값 하나만 잰다.
  #   몸통의 줄은 러너로 받아 자식 줄의 문(`Show-ChildLine`)을 지나게 한다 — 화면에는 경보 줄(❌ · `!`)만 서고, 원문은 세부 기록에 남는다.
  $tHook = Get-Took
  $hookLog = [IO.Path]::GetTempFileName()
  $hookRc = Invoke-Logged $bash @(($boot -replace '\\','/'), '--install') $hookLog
  Remove-Item -LiteralPath $hookLog -ErrorAction SilentlyContinue
  if ($hookRc -ne 0) { $Fails.Add("훅 --install (exit $hookRc)") }
  Write-Took '훅 --install 전체' $tHook
}
# ── 작업 루트 훑기 — 칸에서 안 받은 저장소의 옛 우리 사본(claude-config 결정 0129 · PAISetup #25 사용자 결정 ①) ──────────────
# 칸이 비어도 돈다 — 칸에 저장소를 안 넣은 동료도 옛 설치 · 배포가 놓은 우리 훅을 작업 저장소에 든다. 칸에서 받은 저장소는 위에서 다뤘다.
#   넘긴 훅의 배포가 형제를 먼저 맞추도록 넘기기 뒤에 선다 — 배포가 맞춘 형제는 지금 판으로 읽혀 지나간다. 무엇을 하고 안 하나는
#   `Invoke-WorkRootScan` 이 든다.
$scanHooks = Invoke-WorkRootScan $configRepoRoot $got $personalAny $ConfigSeedHome
# ── 심기만 — PC 마다 홈 씨앗의 `--plant` (claude-config 결정 0134 · 부르는 차례는 결정 0135) ──────────────────────────────────
# 칸이 비어도 돈다 — 설정 저장소를 안 받은 PC 는 이 부름 말고는 홈 SessionStart 훅 · 폴더 신뢰 · 데스크탑 상태를 심는 길이 없다.
#   넘긴 훅의 `--install` 이 이미 심었어도 또 부른다 — 같은 값을 다시 쓸 뿐이고(겹쳐 안 쌓인다), 넘긴 훅이 남의 것이거나 중간에 져도
#   심긴다. 훑기 뒤에 선다 — 훑기가 간 옛 사본이 지금 판의 표지를 든 뒤라야 거는 대상에 든다(결정 0133).
# 못 부른 것(Git Bash · 홈 씨앗의 훅이 없다)은 노란 줄로만 낸다 — Git Bash 가 없는 것은 「프로그램」 걸음이 셌거나 개발 도구를
#   끈 PC(`-NoDevTools`)가 고른 몫이고, 홈 씨앗이 모자라면 끝 검증의 씨앗 줄이 [X] 다. 불렀는데 0 이 아니면 센다. 0 은 「다
#   심었다」가 아니다 — 미룬 칸과 걸 저장소가 없는 루트도 0 이다. 무엇을 심고 미뤘나는 몸통이 찍는 줄이 든다.
# 작업 폴더를 심기 바로 앞에 짓는다 — 몸통이 그때 있는 그 폴더에 신뢰를 걸고, 끝의 VS Code 가 그 폴더로 뜬다(`$script:WorkDir`). 그 자리는
#   바로 사용자 환경값으로 남긴다 — 끝 검증이 `$script:WorkDir` 가 섰나로 이 두 줄이 돌았나를 가른다.
$script:WorkDir = New-WorkDir $configRepoRoot $configRepoUrls
Set-WorkDirVar $script:WorkDir
$plant = Invoke-Plant $bash $configRepoRoot
if (-not $plant.Ran) { Write-Host "  ! 설정 적용 — $($plant.Why) · 홈 훅 · 신뢰 · 데스크탑 상태를 설정하지 못함" -ForegroundColor Yellow }
elseif (-not $plant.Ok) { $Fails.Add("설정 적용 --plant ($($plant.Why))") }
# ── 메일 비서 작업 다시 겨누기 — 옛 메일함 스캔 예약을 거두고 걸린 일일 보고 시계를 이번 판이 깐 한 홈으로 다시 겨눈다(`Invoke-SecretaryAdopt`) ──────────
# ⚠ **스킬이 마지막으로 놓인 뒤에 돈다** — 설정 저장소가 있는 PC 는 위 `--install` 의 배포가 개인 층을 이번 판으로 채우고 홈에 다시
#   놓는다. 「도구별 홈」 걸음 안에서 부르면 아직 지난 판인 개인 층 사본을 불러, 그 판에 없는 문은 실패하고 있는 문은 옛 코드로 돈다.
#   「도구별 홈」이 이번 실행에 안 들면(바꾸기 묶음) 홈에 놓인 것이 없어 안 부른다.
if (Test-StepOn 'tools') { Invoke-SecretaryAdopt }
} catch { Write-StepFault $_ } finally {
# ── 앞당겨 띄운 로그인 창을 거둔다 — 로그인 칸에 안 닿은 판(그 사이 git 이 안 닿았다 · 이 걸음이 도중에 멎었다)의 자리 ──────────────────
# 로그인 칸이 답을 받았으면 비어 있어 아무것도 안 한다. 남았으면 저장소를 받을 길이 이미 끊긴 판이라 기다리지 않고 거두고 곁 파일을 지운다.
# 걸음 경계의 `finally` 에 선다 — 걸음이 도중에 멎어도 숨은 자식이 띄운 로그인 창이 사람 앞에 남지 않는다.
if ($script:GhLoginChild) {
  if ($script:GhLoginChild.Proc) { $null = Wait-GhLoginChild $script:GhLoginChild -Now }
  $script:GhLoginChild = $null
}
}
Exit-Step 'repo'
}  # 걸음 문 「repo」

# ══ 걸음 「Claude 플러그인」 ═══════════════════════════════════════════════════════════════════
#   층 — 등록
#   하는 일 — Anthropic 공식 스킬 플러그인 둘 · agy 로그인 안내 한 줄(agy 회사 설정이 안 서는 자리) · 「CLI」 걸음이 뒤로 보낸 CLI
#     가운데 폴더를 심을 행 거두기(경계의 `finally`)
#   앞에서 받는 것 — 「CLI」의 Claude CLI
#   안 하는 것 — 꺼진 플러그인 켜기(사람 몫)
if (Test-StepOn 'register') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'register'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)

# ── Anthropic 공식 스킬 — **연결이 끼어들 칸을 다 지난 뒤에 돈다** ────────────────────────
# 받기는 Claude 구독 로그인을 안 든다 — 구독 로그인이 없는 사내 PC 에서도 깔린다(사용자 실측). 「CLI」 걸음이 아니라 여기서 도는 것은
#   마켓플레이스를 받는 연결 때문이다 — 사내는 「로컬 프록시」 칸 · 「Claude 홈 설정」 걸음이 연결 값을 세우므로 그 뒤에 둔다.
# 공식 마켓플레이스 `anthropics/skills` 의 플러그인 `example-skills`(skill-creator · frontend-design · mcp-builder · webapp-testing
#   등 열둘)를 받는다. 같은 마켓의 나머지는 안 받는다 — `claude-api` 는 Claude Code 바이너리에 같은 스킬이 묶여 받으면 어느 PC
#   에서나 두 벌이 되고, `academy-guide` · `discernment-nudge` 는 답의 끝에 끼어든다(결정 0314).
# `document-skills`(pptx · docx · xlsx · pdf)는 안 받고, 깔려 있으면 지운다(`Retired`) — 같은 안내가 짐의 report-plan · deck-build
#   안(`office/`)에 들고, 스킬 목록에 따로 뜨면 보고를 워드 · 엑셀로 쓰는 부탁이 report-plan 의 관문을 건너뛴다. 이 설치기가 깔던
#   플러그인이라 지우는 것도 이 걸음의 몫이다. 꺼져 있어도 지운다 — 꺼진 것도 목록 밖으로 나가야 문이 하나로 선다.
# 같은 스킬이 다른 통로로도 온다 — claude.ai 구독 로그인 PC 는 계정 동기화가 문서 넷과 skill-creator 를 `anthropic-skills:<이름>`
#   으로 싣는다. 동기화본은 로그인한 Claude Code 가 돌 때 생겨 설치기가 못 건드린다 — 끄는 법은 설치 안내(`INSTALLED.md`)가 든다.
# 먼저 묻고 없는 것만 깐다 — 자동 실행이 날마다 이 걸음을 지나므로 판정은 `plugin list --json` 한 번이다. 행마다 `id` 와
#   `enabled` 를 읽는다. ⚠ **꺼진 플러그인은 켜지 않는다** — 켜는 명령만 찍는다. 사람이 끈 것을 날마다 되살리면 그 사람의 결정을
#   설치기가 뒤집는다.
# ⚠ **`-y` 를 안 넘긴다** — 그 스위치는 마켓플레이스가 선언한 명령을 대신 승인한다. 이 플러그인들은 git 에서 받는 꼴이라 필요
#   없고, 모르는 명령을 대신 승인하는 손을 두지 않는다.
# 지면 실패로 세지 않는다 — 공식 스킬 없이도 Claude Code 는 돈다. 사내망이 GitHub 을 막는 자리에서 날 수 있어 말은 하고 빨강으로
#   안 끝낸다.
$OfficialSkills = @{ Source = 'anthropics/skills'; Market = 'anthropic-agent-skills'; Plugins = @('example-skills'); Retired = @('document-skills') }
$officialIds = @($OfficialSkills.Plugins | ForEach-Object { "$_@$($OfficialSkills.Market)" })
$officialRetiredIds = @($OfficialSkills.Retired | ForEach-Object { "$_@$($OfficialSkills.Market)" })
$officialHand = "     손으로:  claude plugin marketplace add $($OfficialSkills.Source)  →  " +
                (@($officialIds | ForEach-Object { "claude plugin install $_" }) -join '  →  ')
# ⚠ **두 문을 한 `-and` 로 묶지 않는다** — 묶으면 「Claude 를 안 골랐다」와 「골랐는데 `claude` 가 안 선다」가 똑같이 한 글자
#   없이 지나간다. 앞엣것은 조용해야 맞지만 뒤엣것은 깔 것을 못 깐 자리라 말해야 한다.
$wantOfficialSkills = $PickKeys -contains 'claude'
# 머리는 고른 판에만 선다 — 안 고른 판에 빈 머리만 찍히면 「왜 비었나」를 찾게 된다.
if ($wantOfficialSkills) {
  Write-Host ''
  Write-Host 'Anthropic 공식 스킬' -ForegroundColor Cyan
}
# ⚠ **못 쟀으면 그 명령을 다시 부르지 않는다** — 까닭(넘김 · 종료 값)은 `Measure-Runs` 가 남긴 것을 찍는다. 울타리 없는 손으로 다시
#   부르면 넘긴 명령이 거기서 설치를 세운다. 건너뛰지도 않고 「안 한 걸음」으로 남긴다(결정 0141 · 0151).
$officialClaude = if ($wantOfficialSkills) { Measure-Runs 'claude' '--version' } else { '' }
if ($officialClaude -eq 'unmeasured') {
  Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude --version' '설치 여부를 확인하지 않고 설치도 하지 않음'
  Write-Host $officialHand
  $wantOfficialSkills = $false
} elseif ($wantOfficialSkills -and $officialClaude -ne 'yes') {
  # `no` 는 그 이름이 이 창에 없다는 것뿐이다 — 이름이 서는데 진 판은 위 갈래가 그 종료 값과 함께 든다(결정 0151).
  Write-Host '  ! Anthropic 공식 스킬 — 건너뜀: claude 가 이 창의 PATH 에 없음 · 위 CLI 결과를 먼저 확인하세요' -ForegroundColor Yellow
  Write-Host $officialHand
  $wantOfficialSkills = $false
}
if ($wantOfficialSkills) {
  # 목록을 묻는 두 물음(`plugin list` · `plugin marketplace list`)에 울타리를 두른다 — `--version` 이 선 뒤 다시 부르는 자리라 멎으면
  #   PAISetup #26 의 멈춤이 돌아온다. 넘기면 못 잰 것이라 깔지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다(결정 0141).
  #   받아 까는 두 부름(`marketplace add` · `plugin install`)에는 안 두른다 — 받다 거두면 반쯤 놓인 플러그인 자리가 남는다.
  $askClaude = { param([string[]]$A)
    $cl = [IO.Path]::GetTempFileName()
    try {
      $crc = Invoke-LoggedCapped 'claude' $A $cl $ClaudePluginCap -Quiet
      if ($crc -eq -2) { Add-ProbeOverflow "claude $($A -join ' ')" $ClaudePluginCap }
      @{ Rc = $crc; Text = (@(Get-Content -LiteralPath $cl -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`n") }
    } finally { Remove-Item -LiteralPath $cl, "$cl.err" -ErrorAction SilentlyContinue }
  }
  # 깔린 플러그인 표 — `plugin list --json` 이 0 으로 끝나 낸 글에서 `id` → 켜졌나. 못 읽으면 $null(못 잰 것)이다.
  # ⚠ **빈 글은 못 잰 것이다** — PowerShell 5.1 의 `ConvertFrom-Json` 은 빈 글에 던지지 않고 빈 값을 내, 그대로 두면 「아무것도
  #   안 깔렸다」로 읽혀 목록을 못 받은 판에 다 다시 깐다. 깔린 것이 없는 목록은 `[]` 로 온다.
  # ⚠ **배열을 파이프로 한 번 더 풀어 센다** — 같은 판의 `ConvertFrom-Json` 은 JSON 배열을 한 덩어리로 내, 그대로 돌면 행이
  #   아니라 배열 하나를 돈다.
  $readPlugins = { param($Ask)
    if ($Ask.Rc -ne 0) { return $null }
    try { $parsed = ConvertFrom-Json -InputObject $Ask.Text -ErrorAction Stop } catch { return $null }
    if ($null -eq $parsed) { return $null }
    $t = @{}
    foreach ($r in @($parsed | ForEach-Object { $_ })) { if ($r -and $r.id) { $t[[string]$r.id] = ($r.enabled -eq $true) } }
    $t
  }
  $plWhy = { param($Ask) if ($Ask.Rc -eq 0) { '출력을 JSON 으로 읽을 수 없어' } else { Format-ProbeWhy $Ask.Rc $ClaudePluginCap } }
  $pl = & $askClaude @('plugin','list','--json')
  $have = & $readPlugins $pl
  if ($null -eq $have) {
    Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin list --json' '설치 여부를 확인하지 못해 설치하지 않음' (& $plWhy $pl)
    Write-Host $officialHand
  } else {
    foreach ($id in $officialIds) {
      if (-not $have.ContainsKey($id)) { continue }
      if ($have[$id]) { Write-Host "  Anthropic 공식 스킬 — 설치되어 있음: $id" }
      else { Write-Host "  Anthropic 공식 스킬 — 설치됐지만 꺼져 있음: $id · 켜려면  claude plugin enable $id" }
    }
    # 거둔 플러그인 — 깔려 있으면 켜졌든 꺼졌든 지운다. 지는 것은 설치 실패로 세지 않는다(이 걸음의 다른 실패와 같다) — 끝 줄과
    #   손으로 할 명령을 찍는다
    foreach ($id in @($officialRetiredIds | Where-Object { $have.ContainsKey($_) })) {
      $ul = [IO.Path]::GetTempFileName()
      try {
        $urc = Invoke-Logged 'claude' @('plugin','uninstall',$id) $ul
        if ($urc -eq 0) { Write-Host "  Anthropic 공식 스킬 — 제거함: $id · 같은 안내가 report-plan · deck-build 안에 있음" -ForegroundColor Green }
        else {
          Write-Host "  ! Anthropic 공식 스킬 — 제거 실패 ($urc): $id · Claude Code 는 그대로 사용할 수 있음 — 마지막 출력:" -ForegroundColor Yellow
          Show-Log $ul
          Write-Host "     손으로:  claude plugin uninstall $id"
        }
      } finally { Remove-Item -LiteralPath $ul -ErrorAction SilentlyContinue }
    }
    $missing = @($officialIds | Where-Object { -not $have.ContainsKey($_) })
    if ($missing.Count) {
      $mk = & $askClaude @('plugin','marketplace','list')
      if ($mk.Rc -eq -2) {
        Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin marketplace list' '설치하지 않음' (Format-ProbeWhy -2 $ClaudePluginCap)
        Write-Host $officialHand
      } else {
        Say-Busy 'Anthropic 공식 스킬' 'install' @('claude plugin', ($missing -join ' · '))
        # 부름마다 제 로그 — `Invoke-Logged` 는 로그를 덮어써, 하나에 모으면 앞서 진 것의 끝 줄이 뒤엣것에 지워진다.
        $logs = @{}
        $rc = 0
        if (-not $mk.Text.Contains($OfficialSkills.Market)) {
          $logs['market'] = [IO.Path]::GetTempFileName()
          $rc = Invoke-Logged 'claude' @('plugin','marketplace','add',$OfficialSkills.Source) $logs['market']
        }
        if ($rc -eq 0) {
          foreach ($id in $missing) {
            $logs[$id] = [IO.Path]::GetTempFileName()
            $irc = Invoke-Logged 'claude' @('plugin','install',$id) $logs[$id]
            if ($irc -ne 0) { $rc = $irc }
          }
        }
        $pl = & $askClaude @('plugin','list','--json')
        $have = & $readPlugins $pl
        if ($null -eq $have) {
          Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin list --json' '설치 여부를 확인하지 못함' (& $plWhy $pl)
        } else {
          foreach ($id in @($missing | Where-Object { $have.ContainsKey($_) })) { Write-Host "  Anthropic 공식 스킬 — 설치 완료: $id" -ForegroundColor Green }
          $still = @($missing | Where-Object { -not $have.ContainsKey($_) })
          if ($still.Count) {
            Write-Host "  ! Anthropic 공식 스킬 — 설치 실패 ($rc): $($still -join ' · ') · Claude Code 는 그대로 사용할 수 있음 — 마지막 출력:" -ForegroundColor Yellow
            foreach ($k in @(@('market') + $still)) { if ($logs.ContainsKey($k)) { Show-Log $logs[$k] } }
            Write-Host $officialHand
          }
        }
        foreach ($f in $logs.Values) { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
      }
    }
  }
}

# agy 의 Google 로그인은 회사 설정이 안 서는 자리의 몫이다 — 사내는 회사 키로 게이트웨이를 타서(`$wantAgy` · 「Codex · 안티그래비티
#   설정」 칸) 로그인 없이 agy 맡기기가 선다.
if ($wantAgyDelegate -and -not $wantAgy) {
  Write-Host '  agy 에 아직 로그인하지 않았다면 터미널에서 agy 를 한 번 실행해 Google 계정으로 로그인하세요'
}

} catch { Write-StepFault $_ } finally {
# ── 「CLI」 걸음이 숨은 자식으로 띄운 CLI 가운데 폴더를 심을 행을 거둔다 — **마무리 앞의 정한 자리다** ──────────────────
# 마무리의 「사용자 범위 명령 자리」가 그 CLI 의 폴더(`PathDir`)를 심으므로 그 앞에서 거둔다 — 폴더는 설치가 끝나야 선다. 그 밖의 행은
#   끝 검증이 처음 쓰므로 「마무리」의 `finally` 가 거둔다(`$cliBackLate`). 그 사이 「키와 값」 ~ 이 걸음이 겹쳐 돈다 — 그 걸음들은 뒤로
#   보낸 CLI 의 명령을 안 부르고(행의 `Back` 곁말) winget 도 안 부른다.
# 거둔 뒤 이 창의 PATH 를 다시 태운다 — winget 이 휴대용 꾸러미의 자리를 사용자 PATH 에 심은 것은 자식의 창만 알았다.
# 걸음 경계의 `finally` 에 선다 — 이 걸음이 도중에 멎어도 거둔다. 거두기마다 제 `try` 로 감싼다(「공용 자산」 걸음의 거두기와 같은 까닭).
if ($cliBackPath.Count) {
  Write-Host ''
  Write-Host '  CLI — 백그라운드 설치 결과' -ForegroundColor Cyan
  foreach ($c in $cliBackPath) { try { Complete-RowChild 'cli' $c } catch { Write-StepFault $_ } }
  try { Update-RuntimePath } catch { Write-StepFault $_ }
  # 「도구별 홈」 걸음이 미룬 agy 의 브라우저 MCP 등록 — agy 가 이제 이 창의 PATH 에 선다
  if ($browserMcpLater) {
    try {
      $bmLater = Invoke-BrowserMcp $browserMcpPlant (@('install') + @($browserMcpLater | ForEach-Object { '--host', $_ })) -OnLine { param($l) Show-BrowserMcpLine '브라우저 MCP' $l }
      Show-BrowserMcpLines '브라우저 MCP' $bmLater
    } catch { Write-StepFault $_ }
  }
}
}
Exit-Step 'register'
}  # 걸음 문 「register」

# ══ 걸음 「걷어내기」 ═══════════════════════════════════════════════════════════════════════════
#   층 — 걷기(걷어내기 묶음에서만 돈다 · 걸음 표의 `Only`)
#   하는 일 — 앞 걸음들이 칸을 끈 판의 손으로 못 걷는 것을 걷는다: 홈에 깐 환경 자료(설치 기록의 자산 파일 · 씨앗 폴더 · Node 홈 연결 ·
#     회사 인증서 사본) · 바로 가기 · 사람이 고른 물어서 걷는 것(`-Remove` · `$UninstallAsk`)
#   앞에서 받는 것 — 걷어내기 표 · 고른 열쇠(`$RemoveKeys`) · 장부 · npm 전역 자리
#   안 하는 것 — 고른 도구 값 · `~/.paisetup` · 설치 폴더(끝 검증 뒤의 「마지막 정리」 · `Remove-UninstallLast` — 앞 걸음의 손과 끝 검증이
#     그것을 읽는다) · 남긴다 갈래(`$UninstallKeep`)
if (Test-StepOn 'remove') {  # 걸음 문 — 이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)은 통째로 건너뛴다
Enter-Step 'remove'
try {  # 걸음 경계 — 아래 catch 까지가 이 걸음이다(`Write-StepFault`)
Remove-LedgerFiles
$null = Remove-OwnedDir (Join-Path $homeDir 'seeds') '홈 씨앗(~/.claude/seeds)'
Remove-NodeHomeLinks
Remove-NodeCa
Remove-OurShortcuts
foreach ($q in @($UninstallAsk | Where-Object { $RemoveKeys -contains $_.Key })) { Invoke-UninstallAsk $q }
$askLeft = @($UninstallAsk | Where-Object { $RemoveKeys -notcontains $_.Key } | ForEach-Object { $_.Label })
if ($askLeft.Count) { Write-Host ''; Write-Host "  고르지 않아 남긴 것 — $($askLeft -join ' · ')" }
} catch { Write-StepFault $_ }
Exit-Step 'remove'
}  # 걸음 문 「remove」

# ══ 마무리 ═════════════════════════════════════════════════════════════════════════════════════
#   층 — 없음(걸음 뒤)
#   하는 일 — 넘겨받은 임시 값 파일 지우기 · 회차를 넘기는 기록 · 사용자 범위 명령 자리를 사용자 PATH 에 · PowerShell 의 스크립트
#     실행(현재 사용자 범위) · 바로가기 · 로그온 자동 실행 · 「키와 값」이 연 Claude 구독 로그인의 결과 · 끝 검증 · 앱 열기 · 끝 줄 · 종료 코드
#   앞에서 받는 것 — 앞 걸음 전부
#   안 하는 것 — 없음
#   경계 — 끝 검증 앞까지(임시 값 파일 · 기록 · 사용자 PATH · 실행 정책 · 아이콘 · 자동 실행 · 로그인 결과)가 칸 「마무리」, 끝 검증의 재기가 칸 「검증」이다.
#     둘 다 걸음과 같은 경계(`Write-StepFault`)를 둘러 마무리에서 진 것도 끝 검증을 안 빼고, 검증에서 진 것도 끝 줄 · 종료 코드를 안 뺀다
try {  # 칸 경계 「마무리」 — 아래 catch 까지가 이 칸이다(`Write-StepFault`)
# ── 넘겨받은 임시 값 파일을 여기서 지운다 — **읽기가 다 끝난 첫 자리다** ────────────
# 화면 껍데기도 지우지만 그 손은 제 프로세스가 살아 있을 때만 돈다 — 껍데기가 죽으면 평문 토큰이 든 파일이 `%TEMP%` 에
#   눌러앉고, 다음 판은 PID 가 달라 그 이름을 다시 안 써 아무도 안 지운다. 그래서 몸통도 지운다 — 값을 다 읽은 자리가 가장
#   이르다(그 파일에서 읽는 것은 「준비」와 「키와 값」이 다 읽었다).
# ⚠ **넘겨받은 것만 지운다** — 옆에 둔 `install.env` 는 사람 것이고 이 파일의 기본값이라, 지우면 다음 판이 값 없이 선다. 근거
#   둘이 다 서야 한다 — `-EnvFile` 로 받았나와 임시 폴더 아래인가. 하나만 보면 `-EnvFile .\install.env` 로 부른 사람의 파일을 지운다.
if ($PSBoundParameters.ContainsKey('EnvFile') -and $EnvFile) {
  $envFull = ''
  try { $envFull = [IO.Path]::GetFullPath($EnvFile) } catch { }
  $tmpRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
  if ($envFull -and $envFull.StartsWith($tmpRoot, [StringComparison]::OrdinalIgnoreCase) -and
      (Test-Path -LiteralPath $envFull)) {
    Remove-Item -LiteralPath $envFull -Force -ErrorAction SilentlyContinue
  }
}

# ── 회차를 넘기는 기록 — **사람이 고른 것만, 회차마다 쓴다** (PAISetup #45) ─────────────────────────
# 자리 · 꼴 · 읽는 손은 파일 머리의 「회차를 넘기는 기록의 자리」 칸이 든다. 이번 회차의 사람 값(「준비」의 「지난번에 고른 것」 칸이
#   정한 것)을 적는다 — 자동 실행을 켰나 · 밤 회차인가와 상관없다. 짐의 줄 · `#site` · 키는 안 적는다(키는 사용자 환경에만 산다).
# 오타뿐인 `-Pick`(「고른 제품」 칸이 빨강으로 센 판)은 제품을 못 정한 판이라 지난 기록의 제품과 그에 매인 제작자 칸을 잇는다 — 제작자
#   칸은 고른 제품에서만 서서, 그 판의 값(`none`)을 적으면 오타 한 번에 제작자 칸이 지워진다.
# 제품은 이 자리에서 안 내놓아 걸음에서 뺀 것(`$PickHeld`)도 적는다 — 그 칸이 없는 자리의 판이 사람의 고름을 지우지 않게. 제작자 칸도
#   같다 — 그 제품의 칸(`$PersonalRecord`)을 적는다.
# VS Code 는 사람이 고른 값(`$NoVsCodeChosen`)을 적는다 — 사내에서 필수라 깐 판(「준비」의 「자리」 칸)도 사람의 「끔」을 지우지 않는다.
# 새 기록을 쓴 뒤 옛 꼴 둘을 걷는다 — 남겨 두면 그 꼴을 읽는 옛 자동 실행 스크립트가 지난 판 짐의 줄과 낡은 선택을 다시 넘긴다.
#   못 쓰면 옛 꼴을 두고 말한다 — 다음 회차가 그것을 다시 읽는다.
$recValue = @{
  'pick'        = $(if ($PickUnreadable -and $Recorded['pick']) { $Recorded['pick'] }
                    else { $recPick = @(@($PickKeys) + @($PickHeld) | Where-Object { $_ }); if ($recPick.Count) { $recPick -join ',' } else { $ChoiceNone } })
  'vscode'      = $(if ($NoVsCodeChosen) { 'no' } else { 'yes' })
  'devtools'    = $(if ($NoDevTools) { 'no' } else { 'yes' })
  'personal'    = $(if ($PickUnreadable -and $Recorded['personal']) { $Recorded['personal'] } else { $PersonalRecord })
  'config-repo' = $(if ($configRepoUrls.Count) { $configRepoUrls -join ' ' } else { $ChoiceNone })
  'gateway-url' = $(if ($TypedGatewayUrl) { $TypedGatewayUrl } else { $ChoiceNone })
}
try {
  if (-not (Test-Path -LiteralPath $RecordRoot)) { New-Item -ItemType Directory -Path $RecordRoot -Force -ErrorAction Stop | Out-Null }
  $recLines = @('# PAISetup — 사람이 고른 것. 설치기가 회차마다 다시 쓴다 (설치 창 · 자동 실행이 읽는다)') +
              @($ChoiceKeys | ForEach-Object { '{0}={1}' -f $_, $recValue[$_] })
  # 갈아 끼워 쓴다(`Write-FileSafely`) — 쓰다 멎으면(전원 · 잠금 · 디스크) 반쪽 기록 대신 지난 기록이 그대로 남는다. 바이트 꼴은 옛 판이
  #   `Set-Content -Encoding UTF8` 로 쓰던 그대로다(BOM · CRLF · 끝 줄바꿈).
  $recOld = $null
  if (Test-Path -LiteralPath $ChoiceRecord -PathType Leaf) { $recOld = [IO.File]::ReadAllBytes($ChoiceRecord) }
  $recBytes = [byte[]]((New-Object Text.UTF8Encoding($true)).GetPreamble() + (New-Object Text.UTF8Encoding($false)).GetBytes((($recLines -join "`r`n") + "`r`n")))
  $recWrote = Write-FileSafely $ChoiceRecord $recBytes $recOld
  if ($recWrote.Did -cne 'written' -and $recWrote.Did -cne 'same') { throw $recWrote.Why }
  Remove-Item -LiteralPath $LegacyChoiceArgs, $LegacyChoiceEnv -Force -ErrorAction SilentlyContinue
} catch {
  Write-Host "  ! 선택 내용을 다음 실행용으로 저장하지 못함 — $(Say-Why $_) (다음 실행은 이전 기록을 사용)" -ForegroundColor Yellow
}

# ── 「바꾸기」 문 — 사용자 PATH · 실행 정책 · 아이콘 · 자동 실행은 설치 전체에서만 맞춘다 ─────────────────────────────
# 묶음(`-Only`)은 그 자리를 채우는 걸음(「CLI」 · 「공용 자산」)도, 자동 실행의 선택도 안 바꾼다 — 지난 설치가 맞춰 둔 그대로 둔다.
if (-not $Only) {

# ── 사용자 범위 명령 자리 — **사용자 PATH 에 심어야 설치가 끝난 뒤에도 선다** (claude-config 결정 0143 · PAISetup #30 ②) ─────────────
# 이 설치와 넘긴 훅이 사용자 범위에 깐 명령은 두 폴더에 선다 — npm 전역 자리(`$NpmGlobalDir` · 고른 CLI 와 훅의 npm 전역 도구)와 pip 의
#   사용자 자리(`Measure-PipUserScripts` · 훅의 `pip install --user` 와, 기본 자리에 못 쓰는 파이썬에서 물러선 이 설치의 파이썬
#   패키지). npm 도 pip 도 그 자리를 PATH 에 안 심고 배선(`Update-RuntimePath`)은 이 창만 태워서, 심지 않으면 새 터미널에서 깔린 명령이
#   이름으로 안 잡힌다(PAISetup #29 · PAISetup #30 — 공식 pptx 스킬이 `markitdown` 명령을 부른다).
# ⚠ **두 폴더를 채우는 걸음이 다 지난 여기서 심는다** — 「CLI」 · 「공용 자산」(파이썬 패키지) · 「설정 저장소」(넘긴 훅의 전역 도구)가
#   채운다. 그 앞에서 심으면 맨바닥 PC 의 첫 설치는 폴더가 아직 없어 못 심고 다음 로그온까지 비어 있다.
# 폴더가 있을 때만 심는다 — 무엇이든 깔아야 생기는 폴더다. 걷는 손은 없다 — 같은 자리를 다른 설치나 사람이 넣었을 수 있다(결정 0143).
# 고른 CLI 가운데 winget 이 PATH 에 안 심는 것(`$Clis` 의 `PathDir` · LibreOffice)도 같은 손으로 심는다 — 「CLI」 걸음이 깔아야 그 폴더가 선다.
$PipUser = Measure-PipUserScripts
if ($PipUser.State -eq 'unmeasured') { Add-UnmeasuredStep 'pip 사용자 폴더' $PipUser.Probe '사용자 PATH 에 추가하지 않음' $PipUser.Why }
foreach ($ud in @(@{ Label = 'npm 전역 폴더'; Dir = $NpmGlobalDir; What = 'npm 으로 설치한 CLI 를' },
                  @{ Label = 'pip 사용자 폴더'; Dir = $PipUser.Dir; What = 'pip 가 사용자 폴더에 설치한 명령을' }) +
                @($CliPicks | Where-Object { $_.PathDir } | ForEach-Object { @{ Label = "$($_.Label) 폴더"; Dir = $_.PathDir; What = "``$($_.Cmd)`` 명령을" } })) {
  if (-not $ud.Dir -or -not (Test-Path -LiteralPath $ud.Dir)) { continue }
  # 기계 PATH 에 선 자리(nvm 류가 npm 자리를 거기 둔다)는 새 터미널이 이미 본다 — 사용자 PATH 에 겹쳐 심지 않는다.
  if (Test-PathListHas ([string][Environment]::GetEnvironmentVariable('Path', 'Machine')) $ud.Dir) {
    Write-Host "  $($ud.Label) — 시스템 PATH 에 이미 있음 ($($ud.Dir))"
    continue
  }
  $udPath = Add-ToUserPath $ud.Dir
  switch ($udPath.Did) {
    'kept'  { Write-Host "  $($ud.Label) — 사용자 PATH 에 이미 있음 ($($ud.Dir))" }
    'added' {
      Write-Host "  $($ud.Label) — 사용자 PATH 에 추가함 ($($ud.Dir)) · 새로 여는 터미널부터 $($ud.What) 이름만으로 실행할 수 있음" -ForegroundColor Green
      if (-not $udPath.Notified) {
        Write-Host '    ! 실행 중인 프로그램에 변경을 알리지 못함 — 다음 로그온부터 새 터미널에 적용됨' -ForegroundColor Yellow
      }
    }
    'toolong' {
      Write-Host ("  ! {0} — 사용자 PATH 에 추가하지 않음: 추가하면 PATH 가 {1:N0}자로 환경 변수 길이 제한({2:N0})을 넘음 · 쓰지 않는 경로를 지운 뒤 다시 실행하세요" -f $ud.Label, $udPath.Len, $EnvVarMax) -ForegroundColor Red
      $Fails.Add("$($ud.Label) (PATH 길이 제한)")
    }
    default {
      Write-Host "  ! $($ud.Label) — 사용자 PATH 에 추가하지 못함 — $(Say-Why $udPath.Err)" -ForegroundColor Red
      $Fails.Add("$($ud.Label) (사용자 PATH)")
    }
  }
}
# PowerShell 의 스크립트 실행 — npm 은 명령마다(`npm` 자신도) `.ps1` 껍데기를 깔고 PowerShell 은 그것을 먼저 집어, 실행 정책이 막는 PC 의
#   새 터미널(VS Code 의 기본 터미널 포함)에서는 깔린 CLI 가 「스크립트를 실행할 수 없으므로」로 진다(PAISetup #56 · claude-config 결정
#   0177). 정책이 Restricted(다 비어 윈도 기본값인 판 포함)면 **현재 사용자 범위만** RemoteSigned 로 올린다 — 이 PC 에서 생긴 스크립트는
#   돌고 내려받은 스크립트는 서명을 그대로 묻는다. 그룹 정책이 쥔 값과 사람이 고른 AllSigned 는 안 바꾸고 알린다 — 끝 검증이 그 칸을
#   [X] 로 든다. 걷는 손은 없다 — 사람이 그 뒤에 고른 값과 갈라 낼 수 없다(배포본 UNINSTALL 이 되돌리는 명령을 든다).
$psPolicy = Get-ShellScriptPolicy
if ($psPolicy.State -ne 'yes') {
  Add-UnmeasuredStep 'PowerShell 스크립트 실행' $psPolicy.Probe '실행 정책을 바꾸지 않음' $psPolicy.Why
} elseif ($psPolicy.Blocks -and $psPolicy.Value -eq 'Restricted' -and $psPolicy.Scope -notlike '*Policy') {
  # ⚠ **던짐이 아니라 읽은 값으로 가른다** — Bypass 로 뜬 이 창에서는 값을 쓰고도 「더 좁은 범위(Process)가 덮는다」 오류를 던질 수 있다.
  $setErr = $null
  try { Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force -ErrorAction Stop } catch { $setErr = $_ }
  if ("$(Get-ExecutionPolicy -Scope CurrentUser)" -eq 'RemoteSigned') {
    Write-Host "  PowerShell 스크립트 실행 — 현재 사용자만 RemoteSigned 로 변경함 (이전 값 $($psPolicy.Value) · $($psPolicy.Scope)) · 새로 여는 PowerShell 에서 npm 으로 설치한 명령을 실행할 수 있음" -ForegroundColor Green
  } else {
    Write-Host "  ! PowerShell 스크립트 실행 — 현재 사용자 범위를 변경하지 못함 — $(if ($setErr) { Say-Why $setErr } else { '저장한 값이 남지 않음' })" -ForegroundColor Red
    $Fails.Add('PowerShell 스크립트 실행 (현재 사용자 범위)')
  }
} elseif ($psPolicy.Blocks) {
  Write-Host "  ! PowerShell 스크립트 실행 — $($psPolicy.Value) ($($psPolicy.Scope)) 가 실행을 막음 · 이 값은 바꾸지 않음 (그룹 정책이나 사용자가 정한 값) — PowerShell 에서는 ``claude.cmd`` 처럼 .cmd 로 실행하거나 cmd · Git Bash 를 사용하세요" -ForegroundColor Yellow
} else {
  Write-Host "  PowerShell 스크립트 실행 — 이미 허용됨 ($($psPolicy.Value) · $($psPolicy.Scope))"
}

# ── 바탕화면·시작 메뉴 아이콘 ───────────────────────────────────────────────────
# ⚠ **가리키는 곳은 판에 안 매인 한 자리(`…\Claude Code Setup\Setup.exe`)다** — 판마다 제 폴더(`…\Claude Code Setup\<판>\`)를
#   가리키면 다음 판에서 죽는다. 설치본이 제 자신을 그 위 한 자리에 복사해 두어, 새 판을 누를 때마다 그 자리가 최신으로 갈린다.
# ⚠ 아이콘 칸은 안 쓴다 — 바로가기가 exe 를 가리키면 윈도우가 그 안의 아이콘을 쓰고, 아이콘 칸은 절대 경로만 먹어 zip 을 건너면
#   깨진다.
# `Setup.exe` 가 없으면 건너뛴다 — `install.cmd` 로 직접 들어온 갈래에는 그 파일이 없다. 진 것도 실패로 세지 않는다 — 바로가기는
#   덤이라 빨강으로 세면 멀쩡히 깔린 기계가 빨갛게 보고된다(「연다」 칸과 같은 까닭).
$launcher = Join-Path $env:LOCALAPPDATA 'Claude Code Setup\Setup.exe'
if (Test-Path -LiteralPath $launcher) {
  Write-Host ''
  Write-Host '  바탕화면 · 시작 메뉴 바로 가기'
  $made = @()
  try {
    $sh = New-Object -ComObject WScript.Shell
    # ⚠ **두 자리 다 `GetFolderPath` 로 판다** — 경로를 박으면 OneDrive · 폴더 리다이렉션을 안 따라가, 시작 메뉴를 리다이렉트한
    #   사내 VDI 에서 `Test-Path` 가 거짓이라 조용히 건너뛰고 아무 줄도 안 남는다.
    $spots = @(
      @{ Name = '바탕화면';   Dir = [Environment]::GetFolderPath('Desktop') }
      @{ Name = '시작 메뉴'; Dir = [Environment]::GetFolderPath('Programs') }
    )
    # 우리가 예전에 쓴 이름의 아이콘을 걷는다(`$OldLnkNames` — 그 목록의 까닭은 앱 이름 칸이 든다).
    foreach ($spot in $spots) {
      if (-not $spot.Dir -or -not (Test-Path -LiteralPath $spot.Dir)) { continue }
      foreach ($old in $OldLnkNames) {
        if ($old -eq $AppName) { continue }        # 이름이 안 바뀐 판에서는 방금 만든 것을 지우게 된다
        $oldLnk = Join-Path $spot.Dir "$old.lnk"
        if (Test-Path -LiteralPath $oldLnk) {
          Remove-Item -LiteralPath $oldLnk -Force -ErrorAction SilentlyContinue
        }
      }
      try {
        $lnk = $sh.CreateShortcut((Join-Path $spot.Dir "$AppName.lnk"))
        $lnk.TargetPath       = $launcher
        $lnk.WorkingDirectory = Split-Path -Parent $launcher
        $lnk.Description      = "$AppName — 누르면 새 판이 있는지도 봅니다"
        $lnk.Save()
        $made += $spot.Name
      } catch { }
    }
  } catch { }
  if ($made.Count) { Write-Host ("    " + ($made -join ' · ') + " — 바로 가기 만듦 · 다음에는 이것을 실행하면 됩니다") -ForegroundColor Green }
  else { Write-Host '    ! 바로 가기를 만들지 못함 — 설치에는 지장 없음' -ForegroundColor Yellow }
}

# ── VS Code 바탕화면 아이콘 — VS Code 가 주 무대인 자리(`Test-VsCodeRequired` · 사내)에만 ──
#   winget 의 조용한 설치는 VS Code 설치본의 기본 칸만 켜고, 바탕화면 아이콘은 기본이 꺼져 있어 안 생긴다. 회사가 미리 깐 VS Code
#   에도 서게 설치 옵션이 아니라 바로가기로 둔다. 가리키는 곳은 끝에 띄우는 자리와 같은 `Find-VSCode` 의 `Code.exe` 다.
#   내 바탕화면이나 공용 바탕화면에 그 `Code.exe` 를 가리키는 바로가기가 이미 있으면 안 만든다 — 이름이 아니라 가리키는 곳으로 가린다
#   (사람이 이름을 바꿨거나 VS Code 설치본이 공용 자리에 둔 것도 겹치지 않게). 비영속 VDI 는 로그온 자동 실행이 다시 세운다.
#   진 것은 실패로 세지 않는다 — 위 아이콘과 같은 덤이다.
if (-not $NoVsCode -and (Test-VsCodeRequired $site)) {
  $vs = Find-VSCode
  $desk = [Environment]::GetFolderPath('Desktop')
  if ($vs -and $desk -and (Test-Path -LiteralPath $desk)) {
    try {
      $sh = New-Object -ComObject WScript.Shell
      $have = $false
      foreach ($d in @($desk, [Environment]::GetFolderPath('CommonDesktopDirectory'))) {
        if (-not $d -or -not (Test-Path -LiteralPath $d)) { continue }
        foreach ($f in @(Get-ChildItem -LiteralPath $d -Filter '*.lnk' -ErrorAction SilentlyContinue)) {
          try { if ($sh.CreateShortcut($f.FullName).TargetPath -eq $vs.Exe) { $have = $true; break } } catch { }
        }
        if ($have) { break }
      }
      if (-not $have) {
        $lnk = $sh.CreateShortcut((Join-Path $desk 'Visual Studio Code.lnk'))
        $lnk.TargetPath       = $vs.Exe
        $lnk.WorkingDirectory = $vs.Dir
        $lnk.Save()
        Write-Host '    VS Code — 바탕화면 바로 가기 만듦' -ForegroundColor Green
      }
    } catch { Write-Host '    ! VS Code 바탕화면 바로 가기를 만들지 못함 — 설치에는 지장 없음' -ForegroundColor Yellow }
  }
}

# ── 부팅 시 자동 실행 (작업 스케줄러) ─────────────────────────────────────────
# **로그온할 때와 밤마다 이 몸통을 다시 돌린다** — 깔린 것을 최신으로 올리고 환경을 다시 맞춘다. 둘 다 창 없이
#   시작하고, 로그온 회차가 설치를 실제로 할 때만 작은 진행 창을 띄운다(아래 「문지기 · 머리 없는 콘솔」).
#   `-AutoRun` 이나 값 파일의 `#autorun = yes` 가 켜고, `-NoAutoRun` 이나 `no` 가 걷는다. `-NoAutoRun` 으로 걷으면 끈 기록을 적어
#   `yes` 가 다시 켜지 못하게 한다(위 「자동 실행을 켜나」 칸).
# 설치본 자체도 새 릴리스로 간다 — 아래 스크립트 본문의 「설치본 자신을 새 릴리스로 간다」 칸이 `#update-repo` 의 최신 릴리스를
#   받아 `update-check.ps1` 로 지문을 대조하고, 맞으면 `Setup.exe -Unattended` 로 풀어 그 판의 엔진으로 설치를 잇는다. 설치 창의
#   자가 갱신(「새 판이 있습니다」 물음)과 같은 자를 쓴다.

# 작업은 둘이다 — 로그온 작업과 밤 작업. 로그온은 다시 부팅할 때만 나서, 절전 · 화면 잠금으로 며칠을 잇는 PC 는 로그온
#   하나로는 그 사이 한 번도 안 돈다(PAISetup #36). 밤 작업이 그 PC 를 날마다 한 번 돌리고, 그 시각에 꺼져 있거나 절전이면
#   `StartWhenAvailable` 이 켜진 뒤 따라 돌린다. 깨우지는 않는다.
#   · 작업을 가르는 까닭 — 작업 스케줄러는 어느 트리거가 불렀는지 실행에 안 넘긴다. 밤 회차는 자리(사내 · 사외)를 안
#     바꾸고 창도 안 띄워야 하므로, 제 인자(`-Night`)와 제 창 모양을 든 작업을 따로 둔다
#   · 밤 시각 — 부팅해 로그온 회차를 이미 받은 사람이 낮에 자동 실행 창을 다시 안 보게 사람이 고른 값이다
#   · 흩는 폭 — 로그온은 사람마다 시각이 갈리지만 달력은 PC 전부를 한 분에 띄운다. 한 출구 주소를 같이 쓰는 회사 PC 들이
#     같은 분에 릴리스를 묻지 않게 흩되, 이른 출근 전(05시)에 끝나는 폭으로 둔다. 잰 값이 아니라 판단이다
#   · 로그온 지연 — 로그온하고 곧 돈다(`$AutoRunLogonDelay`). 그 사이 망이 덜 선 PC 는 자리 재기가 「사외」로 읽으므로, 지난
#     설치가 사내였던 로그온 회차는 몸통이 프로브에 닿을 때까지 `$AutoRunSiteWait` 초까지 다시 잰다(아래 「하루 한 번 · 자리」 칸).
#     안 그러면 사내 PC 가 그날 첫 회차에 사외로 깔려 게이트웨이 값을 잃는다. 사외였던 PC 는 기다리지 않는다
#   · 문지기 · 머리 없는 콘솔 — 두 작업은 몸통을 바로 부르지 않고 곁의 문지기(`$AutoRunGate`)를 머리 없는 콘솔로 부른다.
#     건너뛰는 회차는 아무 창도 안 띄우고, 로그온 회차가 설치를 실제로 할 때만 몸통이 곁의 진행 창(`$AutoRunProgress`)을 띄운다. 밤 회차는 몸통이 밤
#     회차를 아는 판(`$AutoRunNightMarker` 를 든다)일 때만 `-Night` 로 부르고, 아니면 밤 작업을 걷는다 — 옛 판 설치기가 몸통을
#     다시 쓰면 그 몸통은 `-Night` 를 버리고 로그온 회차처럼 돌아 자리를 바꿀 수 있다
# 하루 한 번 · 밤 회차의 자리는 몸통(아래 `autorun.ps1`)의 「하루 한 번 · 자리」 칸이 가른다. 그 칸이 읽는 지난 설치의 자리는
#   위 「자동 실행을 켜나」 칸과 아래 「지난 설치의 자리」 줄(`$AutoRunSiteRecord`)이 적는다.
# 작업 이름 둘(`$AutoRunTaskName` · `$AutoRunNightTaskName`)과 끈 기록의 자리(`$AutoRunOffRecord`)는 파일 머리의 「회차를 넘기는 기록의
#   자리」 칸이 든다 — `-Describe` 와 「자동 실행을 켜나」 칸이 먼저 읽는다.
# 사람이 고른 것의 기록은 자동 실행의 몫이 아니다 — 켜든 끄든 「회차를 넘기는 기록」 칸이 쓰고, 몸통이 회차마다 그 기록을 읽는다.
$AutoRunNightAt       = [datetime]::Today.AddHours(3)
$AutoRunNightSpread   = New-TimeSpan -Hours 2
$AutoRunLogonDelay    = New-TimeSpan -Seconds 0
$AutoRunSiteWait      = 60
$AutoRunGate          = 'autorun-gate.ps1'
$AutoRunProgress      = 'autorun-progress.ps1'
$AutoRunNightMarker   = 'param([switch]$Night)'

# 켤지 걷을지(`$wantAutoRun`)는 위 「자동 실행을 켜나」 칸이 정했다.
if ($null -ne $wantAutoRun) {
  Write-Host ''
  if ($wantAutoRun) {
    $setupRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
    if (-not (Test-Path -LiteralPath $setupRoot)) { New-Item -ItemType Directory -Path $setupRoot -Force | Out-Null }
    # 거는 판은 끈 기록을 지운다 — 사람이 다시 켰다(깃발 없는 판이 여기 오는 것도 작업이 서 있거나 기록이 없을 때뿐이다).
    Remove-Item -LiteralPath $AutoRunOffRecord -Force -ErrorAction SilentlyContinue
    $autoScript = Join-Path $setupRoot 'autorun.ps1'

    $autoScriptBody = @'
# `-Night` — 밤 작업이 부른 회차다. 아래 「하루 한 번 · 자리」 칸이 자리를 안 바꾸게 다룬다. 없으면 로그온 회차다.
param([switch]$Night)
$ErrorActionPreference = 'SilentlyContinue'

# ⚠ **이 창의 빠른 편집(QuickEdit)을 끈다** — 켜져 있으면 창을 한 번 누르는 것만으로 선택 모드가 되어(제목에 「선택」) 이 창에
#   글을 쓰는 쪽이 전부 멈춘다. 사람이 안 지켜보는 창이라 멎은 줄도 모르고, 로그도 그 줄에서 끊긴다.
#   입력 모드에서 그 비트 하나만 내리고 나머지는 그대로 둔다. 창 없이 돌아 콘솔이 아니면 모드를 못 읽으므로 그냥 지나간다 — 이
#   칸이 져도 설치는 간다.
try {
  Add-Type -Namespace PAISetup -Name ConsoleMode -MemberDefinition @"
[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int n);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
"@
  $conIn = [PAISetup.ConsoleMode]::GetStdHandle(-10)
  $conMode = [uint32]0
  if ([PAISetup.ConsoleMode]::GetConsoleMode($conIn, [ref]$conMode)) {
    # 0x40 = ENABLE_QUICK_EDIT_MODE. 0x80(ENABLE_EXTENDED_FLAGS) 이 서 있어야 이 비트를 내린 값이 먹는다.
    if ($conMode -band 0x40) { $conMode = $conMode - 0x40 }
    [void][PAISetup.ConsoleMode]::SetConsoleMode($conIn, ($conMode -bor 0x80))
  }
} catch { }

$setupRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$logDir    = Join-Path $setupRoot 'logs'
if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
# 이름에 PID 를 넣는다 — 부팅 뒤 밤 회차와 로그온 회차는 같은 초에 설 수 있고, 그러면 두 회차가 한 기록에 섞인다.
$logFile   = Join-Path $logDir ("autorun-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + "-$PID.log")

# ⚠ **기록은 읽기를 나눠 여는 덧붙이기(`[IO.File]::AppendAllText`)로 쓴다** — `Add-Content` 는 다른 프로세스가 읽으려고 연 파일에
#   못 쓰고(진행 창 · 사람이 연 기록 · 뒤 회차의 가드가 첫 줄을 읽는 사이), 이 몸통의 `SilentlyContinue` 아래서 그 줄을 조용히 버린다.
#   아래 자식 설치기의 줄을 받는 자리도 같은 자로 쓴다. 새 파일의 첫 줄에는 BOM 이 선다(`Add-Content -Encoding UTF8` 과 같다).
function Log([string]$msg) {
  $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
  Write-Host $line
  try { [IO.File]::AppendAllText($logFile, $line + "`r`n", [System.Text.Encoding]::UTF8) } catch { }
}

# 첫 줄에 제 PID 를 적는다 — 뒤 회차의 가드가 이 기록을 이 회차가 글자를 내는 자리로 찾는다(아래 `Find-RunOutput`).
$runKind = if ($Night) { '야간 작업' } else { '로그온 작업' }
Log "=== PAISetup 자동 실행 시작 (PID $PID) · $runKind ==="

# 기록은 최근 것만 둔다 — 건너뛰는 회차도 기록을 하나씩 남기므로 시작마다 거둔다. 지금 회차의 기록은 가장 새것이라 남는다.
#   이름의 PID 가 아직 살아 있는 기록은 안 거둔다 — 아래 가드는 멎은 회차를 그 기록으로 가르므로(`Find-RunOutput`), 지우면 그
#   회차를 영영 못 거둔다. PID 를 남이 물려받았으면 한 벌 더 남을 뿐이다.
$keepLogs = 15
try {
  $livePids = @{}
  foreach ($lp in @(Get-Process -ErrorAction SilentlyContinue)) { $livePids[[int]$lp.Id] = $true }
  Get-ChildItem -LiteralPath $logDir -Filter 'autorun-*.log' -File -ErrorAction Stop | Sort-Object LastWriteTime -Descending |
    Select-Object -Skip $keepLogs |
    Where-Object { -not ($_.Name -match '-(\d+)\.log$' -and $livePids.ContainsKey([int]$Matches[1])) } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue }
} catch { }

# 지난 회차의 끝을 이 기록에 옮긴다 — 머리 없는 콘솔은 종료 코드를 작업 스케줄러에 안 넘겨, 작업의 「마지막 실행 결과」는 진 회차도
#   0 이다. 진 것은 다음 회차의 기록에서 보인다.
$lastFile = Join-Path $setupRoot '.autorun-last'
if (Test-Path -LiteralPath $lastFile) {
  try {
    $prevSaid = (Get-Content -LiteralPath $lastFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim()
    if ($prevSaid -match '\s(\S+)$' -and $Matches[1] -ne '0') { Log "! 지난 실행이 성공하지 못함 — $prevSaid" }
    else { Log "지난 실행 — $prevSaid" }
  } catch { }
}

# 「오늘 끝났다」 — 자동 실행이 설치를 0 으로 끝내고 적은 `.autorun-stamp` 의 날짜가 이 PC 의 오늘인 것이다. 사람이 누른 설치는 이
#   몸통을 안 지나므로 이 가름 없이 늘 돈다. 밤 회차는 여기서 바로 물러난다 — 가드도 자리 재기도 안 거친다. 로그온 회차의 가름은
#   아래 「하루 한 번 · 자리」 칸이 든다.
$stampFile = Join-Path $setupRoot '.autorun-stamp'
$doneAt = $null
if (Test-Path -LiteralPath $stampFile) {
  try { $doneAt = [datetime]((Get-Content -LiteralPath $stampFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim()) } catch { $doneAt = $null }
}
$doneToday = [bool]($doneAt -and $doneAt.Date -eq (Get-Date).Date)
if ($Night -and $doneToday) {
  Log "오늘 이미 자동 실행이 끝났습니다 ($($doneAt.ToString('HH:mm'))). 야간 실행은 건너뜁니다."
  exit 0
}

function Normalize-Version([string]$v) {
  $v = ($v -replace '^[vV]', '').Trim()
  $parts = $v -split '\.'
  while ($parts.Count -lt 4) { $parts += '0' }
  return [version]($parts[0..3] -join '.')
}

# 판 폴더 — 몸통과 짐(`install.env`)이 다 선 것만 센다. 반만 풀린 폴더를 가장 높은 판으로 고르면 `#update-repo` · `#site-probe` 를
#   못 읽어 새 판을 영영 안 묻고, 몸통도 짐 없이 돈다. 아래 가드가 엔진의 자를 떼어 오려고 먼저 부른다.
function Find-Versions {
  return @(Get-ChildItem -Path $setupRoot -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^\d+(\.\d+)+' -and (Test-Path (Join-Path $_.FullName 'install.ps1')) -and (Test-Path (Join-Path $_.FullName 'install.env')) } |
    Sort-Object { Normalize-Version $_.Name } -Descending)
}

# 엔진에서 그 이름들의 함수 정의 글을 이름 차례로 낸다. 하나라도 못 찾으면 빈 목록. 가드(엔진 알아보기)와 「하루 한 번 · 자리」 칸이 쓴다.
function Get-EngineFunctionText([string]$Engine, [string[]]$Names) {
  $tk = $null; $er = $null
  $ast = [System.Management.Automation.Language.Parser]::ParseFile($Engine, [ref]$tk, [ref]$er)
  $texts = New-Object System.Collections.ArrayList
  foreach ($n in $Names) {
    $fn = $ast.Find({ param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq $n }.GetNewClosure(), $true)
    if (-not $fn) { return }
    [void]$texts.Add($fn.Extent.Text)
  }
  $texts
}

# ── 단일 실행 가드 및 쿨다운 (겹침 방지) ───────────────────────────
# 로그온 · 밤 작업과 밖의 부팅 자동화가 연달아 돌거나 겹치면 같은 설치를 두 번 하거나 설치기의 빗장(Mutex)에 걸린다(PAISetup #13).
# 1) 다른 autorun 또는 install 프로세스가 있으면 멎었나 잰다 — 멎었다고 가르지 못한 것이 하나라도 있으면 즉시 종료한다.
# 2) 다 멎었으면 거두고 제 일을 잇는다.
# 3) 최근 10분 내에 이미 성공적으로 완료되었으면 건너뛴다.
# ⚠ **「도는 것」과 「멎은 것」을 가른다** — 있나만 보면 설치 하나가 멎을 때 이 PC 의 자동 실행이 영구히 물러난다. 스케줄 작업은
#   `State: Ready` · `LastTaskResult: 0` 으로 초록이라 작업 쪽을 봐도 단서가 없다(PAISetup #27).
# 여기는 물을 사람이 없어 기계가 가린다(설치기의 빗장 칸은 PID 와 경과를 대고 사람에게 묻는다). 가르는 자는 둘이다 — 그 회차가
#   낸 글자가 한도를 넘게 안 자랐나, 그 프로세스와 자손이 CPU 를 쓰나. 둘 다 섰으면 멎은 것이다.
# ⚠ 기본값은 「안 거둔다」다 — 의심스러운 것을 거두면 빗장이 막으려던 반쪽 상태를 우리가 만든다. 그래서 가르지 못한 것은
#   물러난다. 글자를 내는 자리가 없는 회차(콘솔로 깐 설치)는 CPU 하나로 가르지 않고 늘 둔다(claude-config 결정 0142).
$myPid = $PID
$myProc = Get-CimInstance Win32_Process -Filter "ProcessId = $myPid" -ErrorAction SilentlyContinue
$parentPid = if ($myProc) { $myProc.ParentProcessId } else { 0 }
# 「우리 엔진인가」는 엔진의 자(`Get-EngineKind`)를 떼어 와 가른다 — 설치 몸통의 겹침 찾기와 같은 자다(같은 규칙을 여기 옮겨 적으면
#   한쪽만 낡는다). 그 자가 우리 설치 몸통 · 자동 실행 몸통 · 설정 저장소의 배포를 다 알아보고, 같은 이름의 남 스크립트와 로그인 창 자식(`-GhLoginOnly`)은
#   뺀다. 떼어 올 엔진은 가장 높은 판 폴더의 몸통이다(아래 새 판 받기가 돌릴 그 몸통).
# ⚠ 못 들였으면 넓게 센다 — 명령줄에 세 이름(`install.ps1` · `autorun.ps1` · `deploy.ps1`)을 든 것을 다 우리 것으로 본다. 못 가른 것을 세는 쪽이
#   가드의 기본값(물러난다)과 같고, 그 판은 기록에 그렇다고 남는다.
# 거둔 뒤 다시 재는 자리도 같은 자로 잰다.
$engineRuleOk = $false
try {
  $ruleEngine = @(Find-Versions)[0]
  if ($ruleEngine) {
    $ruleNames = @('Get-EngineKind')
    $ruleDef = @(Get-EngineFunctionText (Join-Path $ruleEngine.FullName 'install.ps1') $ruleNames)
    if ($ruleDef.Count -eq 1) { . ([scriptblock]::Create($ruleDef[0])); $engineRuleOk = $true }
  }
} catch { $engineRuleOk = $false }
if (-not $engineRuleOk) { Log "! 실행 중인 설치를 구분하는 함수(Get-EngineKind)를 최신 버전 설치기에서 불러오지 못함 — 명령줄에 install.ps1 · autorun.ps1 · deploy.ps1 이 든 프로세스를 모두 셉니다" }
function Get-OtherEngines {
  @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.ProcessId -ne $myPid -and $_.ProcessId -ne $parentPid -and $(
      if ($engineRuleOk) { [bool](Get-EngineKind $_) }
      else { "$($_.CommandLine)" -match '(?i)(install|autorun|deploy)\.ps1' -and "$($_.CommandLine)" -notlike '*-GhLoginOnly*' }) })
}
$otherEngines = @(Get-OtherEngines)

# 멎었다고 보는 한도 — 그 회차의 글자가 이 분을 넘게 안 자랐어야 고아로 본다. 사람이 묻는 창 앞에서
#   자리를 비운 설치를 멎은 것과 가를 길이 없어(관리자 승인 창은 그 프로세스 나무 밖에 뜬다) 점심 ·
#   회의만큼 비워도 안 걸리게 넉넉히 둔다(결정 0142).
$orphanMin = 180
# 한 번 재는 창과, 그 사이 프로세스 나무가 쓴 CPU 가 이 초를 넘으면 「움직였다」로 보는 값.
#   두 번 재어 견준다 — 한 번의 사진으로는 느린 것과 멎은 것이 같아 보인다.
$stallWindowSec = 20
$stallCpuSec    = 0.05
$taskkillExe    = Join-Path $env:SystemRoot 'System32\taskkill.exe'

# 지금 도는 프로세스 전부를 PID 로 찾는 표. 못 읽으면 던진다(부르는 쪽이 「못 쟀다」로 받는다).
function Get-ProcTable {
  $t = @{}
  foreach ($x in @(Get-CimInstance Win32_Process -ErrorAction Stop)) { $t[[int]$x.ProcessId] = $x }
  return $t
}

# 그 프로세스와 자손 — 자식은 부모보다 늦게 선 것만 잇는다. 부모 PID 만 따라가면 그 PID 를 앞서 쓴
#   죽은 부모의 자식(먼저 선 남)이 끼어, 재기에도 거두기에도 남이 든다.
# 내는 것 — Win32_Process 목록, 뿌리가 맨 앞. 뿌리가 표에 없으면 빈 목록.
function Get-Tree($Table, [int]$RootId) {
  $kids = @{}
  foreach ($x in $Table.Values) {
    $pp = [int]$x.ParentProcessId
    if (-not $kids.ContainsKey($pp)) { $kids[$pp] = New-Object System.Collections.ArrayList }
    [void]$kids[$pp].Add($x)
  }
  $tree = New-Object System.Collections.ArrayList
  $seen = @{}
  $todo = New-Object System.Collections.Queue
  if ($Table.ContainsKey($RootId)) { $todo.Enqueue($Table[$RootId]) }
  while ($todo.Count) {
    $n = $todo.Dequeue()
    $key = '{0}@{1}' -f $n.ProcessId, $n.CreationDate.Ticks
    if ($seen.ContainsKey($key)) { continue }
    $seen[$key] = $true
    [void]$tree.Add($n)
    if ($kids.ContainsKey([int]$n.ProcessId)) {
      foreach ($c in $kids[[int]$n.ProcessId]) {
        if ($c.ProcessId -ne $n.ProcessId -and $c.CreationDate -ge $n.CreationDate) { $todo.Enqueue($c) }
      }
    }
  }
  return @($tree)
}

# 그 프로세스와 자손의 CPU 초 — 설치는 일을 자식(git · npm · winget)에 맡기고 그 끝을 기다리므로,
#   제 CPU 만 보면 일하는 설치가 멎은 것으로 보인다.
# 내는 것 — @{ "<PID>@<시작 시각>" = CPU 초 }. 두 번 잰 것의 열쇠가 다르면 그 사이 자식이 서거나 졌다.
function Get-TreeCpu($Table, [int]$RootId) {
  $cpu = @{}
  foreach ($n in (Get-Tree $Table $RootId)) {
    # Win32_Process 의 두 시간은 100 나노초 단위다.
    $cpu['{0}@{1}' -f $n.ProcessId, $n.CreationDate.Ticks] = ([double]$n.KernelModeTime + [double]$n.UserModeTime) / 1e7
  }
  return $cpu
}

# 그 회차가 글자를 내는 자리 — 제 자리와 부모를 본다.
#   · 화면 껍데기는 몸통을 cmd 로 띄우며 출력을 `claude-setup-<번호>.out` 로 돌린다 — 그 경로는 cmd 의 명령줄에 든다
#   · 자동 실행은 설치의 출력을 제 기록에 받아 적고, 그 기록의 첫 줄에 제 PID 를 적는다(위 「시작」 줄)
# 그 프로세스가 서기 전에 쓰인 파일은 안 집는다 — 그 PID 를 앞서 쓴 남의 것이다.
# 내는 것 — 파일 경로, 없으면 $null(그 회차는 멎음을 가를 축이 없다).
function Find-RunOutput($Proc, $Table) {
  $logsByPid = @{}
  foreach ($l in @(Get-ChildItem -LiteralPath $logDir -Filter 'autorun-*.log' -File -ErrorAction SilentlyContinue)) {
    $head = Get-Content -LiteralPath $l.FullName -TotalCount 1 -Encoding UTF8 -ErrorAction SilentlyContinue
    if ("$head" -match '\(PID (\d+)\)') { $logsByPid[[int]$Matches[1]] = @($logsByPid[[int]$Matches[1]]) + $l.FullName }
  }
  $cur = $Proc
  for ($up = 0; $up -lt 2 -and $cur; $up++) {
    $files = @($logsByPid[[int]$cur.ProcessId])
    if ("$($cur.CommandLine)" -match '"([^"]*\\claude-setup-\d+\.out)"') { $files += $Matches[1] }
    foreach ($f in $files) {
      if (-not $f) { continue }
      $it = Get-Item -LiteralPath $f -ErrorAction SilentlyContinue
      if ($it -and $it.LastWriteTime -ge $cur.CreationDate) { return $it.FullName }
    }
    $next = $Table[[int]$cur.ParentProcessId]
    if (-not $next -or $next.CreationDate -gt $cur.CreationDate) { break }
    $cur = $next
  }
  return $null
}

# 한 프로세스를 재어 판정한다 — 「멎었다」는 그 회차의 글자가 한도를 넘게 안 자랐고, 재는 창 동안
#   프로세스 나무가 그대로이며 CPU 도 안 움직였을 때뿐이다. 나머지는 다 「둔다」다.
# 내는 것 — @{ Verdict = 'stalled' | 'hold' | 'gone'; Why = 로그에 적을 까닭 }. 'gone' 은 재는 사이에
#   끝난 것이다 — 일하는 것으로 세지 않고 목록에서 뺀다.
function Measure-Engine($Proc) {
  try {
    $id = [int]$Proc.ProcessId
    if (((Get-Date) - $Proc.CreationDate).TotalMinutes -lt $orphanMin) {
      return @{ Verdict = 'hold'; Why = "한도(${orphanMin}분)가 안 됐다 — 안 잰다" }
    }
    $t1 = Get-ProcTable
    $r1 = $t1[$id]
    if (-not $r1 -or $r1.CreationDate -ne $Proc.CreationDate) { return @{ Verdict = 'gone'; Why = '재기 전에 끝났다 (목록에서 뺀다)' } }
    $out = Find-RunOutput $r1 $t1
    if (-not $out) { return @{ Verdict = 'hold'; Why = '글자를 내는 자리가 없어 멎었나를 못 가른다 — 안 거둔다' } }
    $f1 = Get-Item -LiteralPath $out -ErrorAction Stop
    $quietMin = ((Get-Date) - $f1.LastWriteTime).TotalMinutes
    if ($quietMin -lt $orphanMin) {
      return @{ Verdict = 'hold'; Why = ('글자가 {0}분 전에 자랐다 — 안 거둔다' -f [int]$quietMin) }
    }
    $c1 = Get-TreeCpu $t1 $id
    Start-Sleep -Seconds $stallWindowSec
    $t2 = Get-ProcTable
    $r2 = $t2[$id]
    if (-not $r2 -or $r2.CreationDate -ne $Proc.CreationDate) { return @{ Verdict = 'gone'; Why = '재는 사이에 끝났다 (목록에서 뺀다)' } }
    $f2 = Get-Item -LiteralPath $out -ErrorAction Stop
    if ($f2.Length -ne $f1.Length -or $f2.LastWriteTime -ne $f1.LastWriteTime) {
      return @{ Verdict = 'hold'; Why = '재는 사이에 글자가 자랐다 — 일하고 있다' }
    }
    $c2 = Get-TreeCpu $t2 $id
    $moved = 0.0
    $changed = $c1.Count -ne $c2.Count
    foreach ($k in $c1.Keys) {
      if ($c2.ContainsKey($k)) { $moved += $c2[$k] - $c1[$k] } else { $changed = $true }
    }
    if ($changed) { return @{ Verdict = 'hold'; Why = '재는 사이에 자식이 서거나 졌다 — 일하고 있다' } }
    if ($moved -ge $stallCpuSec) {
      return @{ Verdict = 'hold'; Why = ('재는 사이에 프로세스 나무의 CPU 가 {0:N2}초 움직였다 — 일하고 있다' -f $moved) }
    }
    return @{ Verdict = 'stalled'; Why = ('글자가 {0}분째 안 자라고 프로세스 나무({1}개)의 CPU 도 안 움직인다 (멎은 것으로 본다)' -f [int]$quietMin, $c2.Count) }
  } catch {
    # 못 재면 안 거둔다 — 못 본 것을 끝내지 않는다(사람용 가드와 같은 규율).
    return @{ Verdict = 'hold'; Why = "못 쟀다 — 안 거둔다 ($(($_.Exception.Message -split '\r?\n')[0]))" }
  }
}

# 그것이 아직 있나 — 같은 PID 에 같은 시작 시각이어야 그것이다. 못 재면 있는 것으로 본다.
function Test-Alive($Proc) {
  try {
    $now = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$Proc.ProcessId)" -ErrorAction Stop
    return [bool]($now -and $now.CreationDate -eq $Proc.CreationDate)
  } catch { return $true }
}

# 멎은 것 하나를 나무째 거두고, 끄는 명령의 답이 아니라 **다시 잰 것**으로 답한다.
# ⚠ 끄는 명령의 성공을 믿지 않는다 — `Stop-Process -Force` 가 성공을 돌려주고도 프로세스가 목록에 남을 수 있다. `taskkill` 은
#   져도 안 던지므로 종료코드를 읽는다.
# ⚠ 끄는 것은 지금 재어 시작 시각으로 확인한 나무(`Get-Tree`)의 PID 하나하나다 — `taskkill /T` 는 부모 PID 만
#   따라가 그 PID 를 앞서 쓴 죽은 부모의 자식(먼저 선 남)까지 끈다. 뿌리를 먼저 끈다 — 자식부터 끄면 그 끝을
#   기다리던 뿌리가 다음 걸음으로 가 새 자식을 띄운다. 하나마다 끄기 직전에 아직 그것인지 다시 본다.
# 내는 것 — @{ Gone = 다시 쟀을 때 뿌리가 없나; Why = 진 명령과 그 말의 첫 줄 }. 다시 재지 못하면 남은 것으로 본다.
function Stop-Engine($Proc) {
  # 먼저 거둔 나무에 딸려 이미 끝났으면 끄지 않는다 — 그 PID 를 남이 물려받았을 수 있다.
  if (-not (Test-Alive $Proc)) { return @{ Gone = $true; Why = '끄기 전에 이미 없었다' } }
  $why = @()
  $tree = @()
  try { $tree = @(Get-Tree (Get-ProcTable) ([int]$Proc.ProcessId)) } catch { $why += "나무를 못 읽어 뿌리만 끈다 — $(($_.Exception.Message -split '\r?\n')[0])" }
  if (-not $tree) { $tree = @($Proc) }
  foreach ($n in $tree) {
    if (-not (Test-Alive $n)) { continue }
    $nid = [int]$n.ProcessId
    try { & $taskkillExe /PID $nid /F 2>$null | Out-Null; if ($LASTEXITCODE -ne 0) { $why += "taskkill 이 $LASTEXITCODE 로 끝났다 (PID $nid)" } } catch { $why += "taskkill 을 못 불렀다 (PID $nid) — $(($_.Exception.Message -split '\r?\n')[0])" }
    if (Test-Alive $n) {
      try { Stop-Process -Id $nid -Force -ErrorAction Stop } catch { $why += "Stop-Process (PID $nid) — $(($_.Exception.Message -split '\r?\n')[0])" }
    }
  }
  $gone = $false
  for ($i = 0; $i -lt 6; $i++) {
    if (-not (Test-Alive $Proc)) { $gone = $true; break }
    Start-Sleep -Milliseconds 500
  }
  return @{ Gone = $gone; Why = ($why -join ' · ') }
}

# ── 밤 회차와 로그온 회차가 겹치면 한쪽으로 기운다 (PAISetup #36) ──────────────────────────────
# 밤 회차는 고아 한도(`$orphanMin`)보다 어린 것이 돌고 있으면 재지도 거두지도 않고 물러난다 — 그날 몫은 다른 회차가 든다. 그보다
#   늙은 것만 있으면 아래 가드로 가 멎었나 재고 거둔다 — 안 그러면 다시 부팅하지 않는 PC 에서 멎은 설치를 아무도 안 거둔다
#   (작업이 시간 한도로 끝나도 머리 없는 콘솔 밑의 손자는 남는다).
# 로그온 회차가 막 선 밤 회차만 만나면 그것이 끝나기를 잠깐 기다린다. 부팅 뒤에는 놓친 밤 회차와 로그온 회차가 몇 초 사이로
#   서는데, 밤 회차는 자리가 다르면 몇 초 안에 건너뛰고 자리를 바꿀 수 있는 것은 로그온 회차뿐이다 — 둘 다 물러나면 그날 아무도
#   안 돈다. 기다려도 남아 있으면 밤 회차가 설치를 하는 중이고, 아래 가드가 로그온 회차를 물린다.
$nightYoungSec = 120
$nightWaitSec  = 30
$youngOthers = @($otherEngines | Where-Object { ((Get-Date) - $_.CreationDate).TotalMinutes -lt $orphanMin })
if ($Night -and $youngOthers) {
  Log "다른 자동 실행 또는 설치가 진행 중이라 야간 실행을 중단합니다 ($($youngOthers.ProcessId -join ', '))."
  exit 0
}
if ($otherEngines) {
  $youngNight = @($otherEngines | Where-Object {
    "$($_.CommandLine)" -match '\s-Night(\s|$)' -and ((Get-Date) - $_.CreationDate).TotalSeconds -lt $nightYoungSec })
  if ($youngNight.Count -eq $otherEngines.Count) {
    Log "방금 시작된 야간 실행이 있습니다 ($($youngNight.ProcessId -join ', ')) — 끝나기를 최대 ${nightWaitSec}초 기다립니다."
    $waitUntil = (Get-Date).AddSeconds($nightWaitSec)
    while ((Get-Date) -lt $waitUntil -and @($youngNight | Where-Object { Test-Alive $_ }).Count) { Start-Sleep -Milliseconds 500 }
    $otherEngines = @(Get-OtherEngines)
  }
}

if ($otherEngines) {
  Log "다른 자동 실행 또는 설치 프로세스가 있습니다 ($($otherEngines.ProcessId -join ', ')). 멈춘 상태인지 확인합니다..."
  $stalled = @()
  $held    = @()
  foreach ($e in $otherEngines) {
    $m = Measure-Engine $e
    $ageMin = [int]((Get-Date) - $e.CreationDate).TotalMinutes
    Log "  PID $($e.ProcessId) · $($e.CreationDate.ToString('HH:mm:ss')) 시작 · ${ageMin}분째 — $($m.Why)"
    if ($m.Verdict -eq 'stalled') { $stalled += $e }
    elseif ($m.Verdict -ne 'gone') { $held += $e }
  }

  # 멎었다고 가르지 못한 것이 하나라도 있으면 물러난다 — 겹치면 반쪽 상태가 남는다.
  if ($held) {
    Log "멈췄다고 판단할 수 없는 프로세스가 $($held.Count)개 있어 겹치지 않도록 중단합니다 ($($held.ProcessId -join ', '))."
    exit 0
  }

  if ($stalled) {
    # 다 멎었으면 거두고 잇는다. 「거뒀다」는 다시 재어 없을 때만 적는다(위 `Stop-Engine`).
    foreach ($e in $stalled) {
      $k = Stop-Engine $e
      $said = if ($k.Why) { " ($($k.Why))" } else { '' }
      if ($k.Gone) { Log "  PID $($e.ProcessId) 종료함 — 다시 확인하니 없음$said" }
      else { Log "  ! PID $($e.ProcessId) 종료하지 못함 — 다시 확인해도 있음$said" }
    }
    # 거둔 뒤 가드가 보는 것 전부를 다시 잰다 — 거두는 사이 새로 선 것도 여기서 걸린다.
    $stillThere = @(Get-OtherEngines)
    if ($stillThere) {
      Log "! 종료한 뒤 다시 확인했지만 $($stillThere.Count)개가 남아 있습니다 ($($stillThere.ProcessId -join ', ')). 중단합니다 — 다음 자동 실행 때 다시 확인합니다."
      exit 0
    }
    Log "멈춘 프로세스를 모두 종료했습니다. 자동 실행을 계속합니다."
  } else {
    Log "확인하는 동안 모두 끝났습니다. 자동 실행을 계속합니다."
  }
}

if (Test-Path -LiteralPath $stampFile) {
  try {
    $lastRun = [datetime](Get-Content -LiteralPath $stampFile -Encoding UTF8 -ErrorAction Stop)
    $elapsed = (Get-Date) - $lastRun
    if ($elapsed.TotalMinutes -ge 0 -and $elapsed.TotalMinutes -lt 10) {
      Log "최근 $([int]$elapsed.TotalMinutes)분 전에 이미 자동 실행이 완료되었습니다. 건너뜁니다."
      exit 0
    }
  } catch { }
}

$versionDirs = Find-Versions

if (-not $versionDirs) {
  Log "! 설치본 폴더를 찾지 못했습니다"
  exit 1
}

# 새 판을 받기 **전에** 지금 가장 높은 판의 짐을 한 번 짚는다 — 아래 갱신 칸이 `#update-repo` 를 여기서 읽는다. 그 줄은 짐의
#   사실이라 짐에서 읽는다 — 뿌리에는 사람이 고른 것의 기록만 산다(설치기의 「회차를 넘기는 기록의 자리」 · PAISetup #45).
$targetEnvProbe = Join-Path $versionDirs[0].FullName 'install.env'

# ── 하루 한 번 · 자리 — 밤 회차는 자리를 안 바꾼다 (PAISetup #36) ────────────────────────────
# 「지난 설치의 자리」는 설치가 남긴 `.autorun-site` 다 — `inside` · `outside`, 자리에 기대는 걸음을 도는 동안은 `switching`. 사람이
#   누른 설치도 적는다.
# 「지금 자리」는 다음에 돌 엔진의 자리 재기(`Read-Directive` · `Test-Reach` · `Measure-Site`)를 떼어 와 잰다 — 설치 · 설치 창과 같은
#   자다(같은 규칙을 여기 옮겨 적으면 한쪽만 낡는다). 떼어 온 셋은 알려진 답으로 먼저 시험하고, 못 들였거나 시험에 지면 `unmeasured` 다.
#   짐의 `#site-probe` 가 없거나 꼴이 틀리면 `broken` 이고 그 까닭을 빨간 줄로 남긴다 — 그 짐의 설치도 같은 까닭으로 멈춘다.
# 가름 —
#   · 밤 회차: 지금 자리가 잰 값(`inside` · `outside`)이고 지난 설치와 같을 때만 잇고, 그 자리를 박는다(아래 「자리를 박는다」).
#     나머지는 아무것도 안 바꾸고 건너뛴다 — 집에서 깨어 있는 회사 노트북이 사외로 읽어 게이트웨이 값을 걷으면 다음 날 회사에서 그
#     값 없이 서기 때문이다
#   · 로그온 회차: 오늘 끝났으면 건너뛰되, 지금 자리를 재어 지난 설치와 다를 때만 다시 돈다 — 자리를 바꾸는 것은 로그온 회차와
#     사람이 누른 설치의 몫이다. 못 쟀으면 건너뛴다
#   · 지난 설치가 사내였던 로그온 회차: 「사외」로 읽히면 프로브에 닿을 때까지 @@SITEWAIT@@ 초까지 다시 잰다 — 로그온 바로 뒤는 망이
#     덜 서 있어 사내 PC 도 「사외」로 읽히고, 그 판정으로 설치가 돌면 게이트웨이 값을 걷는다. 기다림은 끝 시각으로 센다. 끝까지
#     안 닿으면 「사외」 그대로 간다(사내 노트북을 집에서 켠 판). 뒤의 설치는 제 손으로 다시 재므로 여기서 박지 않는다
$siteFile = Join-Path $setupRoot '.autorun-site'
$siteWord = @{ inside = '사내'; outside = '사외'; switching = '전환 중 멈춤'; unmeasured = '확인하지 못함'; broken = '판단하지 못함' }

$siteLast = ''
if (Test-Path -LiteralPath $siteFile) {
  try { $siteLast = (Get-Content -LiteralPath $siteFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim() } catch { $siteLast = '' }
}

# 재는 값 파일은 지금 가장 높은 판의 짐(`install.env`)이다 — 설치(그 판의 몸통)도 프로브를 제 짐에서 읽는다. 아래 새 판 받기가
#   판을 바꾸면 설치는 새 짐의 프로브를 읽고, 밤 회차는 여기서 잰 자리를 박아 넘긴다(`#site`) — 설치는 다시 재고, 박은 자리와 다르면
#   아무것도 안 심고 멈춘다(밤 회차는 자리를 안 바꾼다). 파일을 못 읽으면 못 잰 것이다.
$siteEnv = Join-Path $versionDirs[0].FullName 'install.env'
$siteNow = ''
$siteHold = (-not $Night) -and $siteLast -eq 'inside'
if ($Night -or $doneToday -or $siteHold) {
  $siteNow = 'unmeasured'
  $siteWhy = ''
  $defs = $null
  try { $defs = @(Get-EngineFunctionText (Join-Path $versionDirs[0].FullName 'install.ps1') @('Read-Directive', 'Test-Reach', 'Measure-Site')) } catch { $defs = $null }
  if ($defs.Count -eq 3) {
    # 이 스크립트 범위에 선다 — 함수 안에서 세우면 그 함수가 끝날 때 같이 사라진다.
    foreach ($d in $defs) { try { . ([scriptblock]::Create($d)) } catch { } }
    $selfOk = $false
    $selfFile = Join-Path $setupRoot ".autorun-selftest-$PID.env"
    $selfL = $null
    try {
      Set-Content -LiteralPath $selfFile -Value @('#autorun-selftest = ok') -Encoding UTF8 -ErrorAction Stop
      $selfL = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
      $selfL.Start()
      $selfAt = '127.0.0.1:' + $selfL.LocalEndpoint.Port
      $selfOk = ((Read-Directive $selfFile 'autorun-selftest') -eq 'ok') -and ((Test-Reach $selfAt) -eq $true) -and
                ((Measure-Site $selfAt).Site -eq 'inside')
    } catch { $selfOk = $false } finally {
      if ($selfL) { $selfL.Stop() }
      Remove-Item -LiteralPath $selfFile -Force -ErrorAction SilentlyContinue
    }
    if ($selfOk) {
      $fact = $null
      $probe = ''
      try { $probe = Read-Directive $siteEnv 'site-probe'; $fact = Measure-Site $probe } catch { $fact = $null }
      if ($siteHold -and $fact -and $fact.Site -eq 'outside') {
        Log "사내 확인 주소에 아직 닿지 않음 — 네트워크 연결을 기다립니다 (최대 @@SITEWAIT@@초)"
        $holdEnd = (Get-Date).AddSeconds([int]'@@SITEWAIT@@')
        while ($fact.Site -eq 'outside' -and (Get-Date) -lt $holdEnd) {
          Start-Sleep -Seconds 2
          try { $fact = Measure-Site $probe } catch { $fact = $null; break }
        }
      }
      if ($fact -and $fact.Site) { $siteNow = $fact.Site }
      elseif ($fact) { $siteNow = 'broken'; $siteWhy = $fact.Why }
    }
  }
  $nowSaid  = if ($siteWord[$siteNow]) { $siteWord[$siteNow] } else { $siteNow }
  $lastSaid = if ($siteWord[$siteLast]) { $siteWord[$siteLast] } elseif ($siteLast) { $siteLast } else { '기록 없음' }
  Log "네트워크 환경 — 현재 $nowSaid · 지난 설치 $lastSaid"
  if ($siteWhy) { Log "! 네트워크 환경을 판단하지 못함 — $siteWhy · 이 설치 패키지로 설치해도 같은 이유로 중단됩니다 (설치 파일을 새로 받으세요)" }
}
$measured = ($siteNow -eq 'inside' -or $siteNow -eq 'outside')
$sameSite = $measured -and ($siteNow -eq $siteLast)

$pinSite = ''
if ($doneToday -and -not ($measured -and -not $sameSite)) {
  Log "오늘 이미 자동 실행이 끝났습니다 ($($doneAt.ToString('HH:mm'))). 건너뜁니다."
  exit 0
}
if ($Night) {
  if (-not $sameSite) {
    Log "야간 실행은 네트워크 환경을 바꾸지 않습니다 — 현재 네트워크 환경이 지난 설치와 같은지 확인되지 않아 아무것도 바꾸지 않고 건너뜁니다 (네트워크 환경은 로그온 실행이나 설치 창에서 바뀝니다)."
    exit 0
  }
  if ($siteNow -eq 'inside' -or $siteNow -eq 'outside') { $pinSite = $siteNow }
}

# 진행 창 — 머리 없는 콘솔로 뜬 로그온 회차(문지기가 `PAISETUP_AUTORUN_VIEWER=1` 을 넘긴다)는 제 창이 없다. 설치를 실제로 할 때만
#   — 가드 · 하루 한 번 · 자리를 다 지난 여기서, 새 판을 받기 전에 — 곁의 진행 창(`@@PROGRESS@@` · 설치기가 이 몸통과 함께 쓴다)을
#   띄운다. 그 창이 이 회차의 기록을 따라 읽어 걸음과 끝만 보이고 제풀에 닫힌다 — 여기서는 띄우기만 하고 기다리지도 끄지도 않는다.
#   건너뛰는 회차와 밤 회차는 아무 창도 안 띄운다.
# 창의 명령 줄에는 `autorun.ps1` · `install.ps1` 이 없다 — 있으면 가드들이 그 창을 설치로 센다.
# 콘솔 없이(`CREATE_NO_WINDOW`) 앞으로 안 가져오며(`SW_SHOWNOACTIVATE`) 띄운다 — 일하는 사람의 입력을 빼앗지 않는다. `Start-Process` 로는
#   못 한다: 숨김 창은 Windows Terminal 이 기본 터미널인 PC 에서 번쩍 뜨고, 보이기 값은 앞 창을 빼앗는다. 그래서 `CreateProcess` 에
#   깃발과 보이기 값을 직접 넘긴다.
# 못 띄우면 창 없이 잇는다 — 기록은 그대로 쓰고, 못 띄운 까닭을 기록에 한 줄 남긴다.
$progressAsked = (-not $Night -and $env:PAISETUP_AUTORUN_VIEWER -eq '1')
if ($progressAsked) {
  try {
    $progressScript = Join-Path $setupRoot '@@PROGRESS@@'
    if (-not (Test-Path -LiteralPath $progressScript)) { throw "진행 창 스크립트 없음 ($progressScript)" }
    Add-Type -ErrorAction Stop -Namespace PAISetup -Name Progress -MemberDefinition @"
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
public struct SI { public int cb; public string r; public string d; public string t; public int x; public int y; public int xs; public int ys; public int xc; public int yc; public int fa; public int flags; public short show; public short r2; public System.IntPtr r3; public System.IntPtr i; public System.IntPtr o; public System.IntPtr e; }
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
public struct PI { public System.IntPtr hp; public System.IntPtr ht; public int pid; public int tid; }
[System.Runtime.InteropServices.DllImport("kernel32.dll", SetLastError = true, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
static extern bool CreateProcess(string app, System.Text.StringBuilder cmd, System.IntPtr pa, System.IntPtr ta, bool inherit, uint flags, System.IntPtr env, string dir, ref SI si, out PI pi);
[System.Runtime.InteropServices.DllImport("kernel32.dll")] static extern bool CloseHandle(System.IntPtr h);
// 콘솔 없이(CREATE_NO_WINDOW), 앞으로 안 가져오며(STARTF_USESHOWWINDOW · SW_SHOWNOACTIVATE) 띄운다. 내는 것 — PID, 못 띄우면 0.
public static int StartQuiet(string app, string cmd) {
  SI si = new SI(); si.cb = System.Runtime.InteropServices.Marshal.SizeOf(si); si.flags = 1; si.show = 4;
  PI pi;
  if (!CreateProcess(app, new System.Text.StringBuilder(cmd), System.IntPtr.Zero, System.IntPtr.Zero, false, 0x08000000, System.IntPtr.Zero, null, ref si, out pi)) return 0;
  CloseHandle(pi.ht); CloseHandle(pi.hp); return pi.pid;
}
"@
    # 몸통 PID 를 넘긴다 — 창은 이 회차가 끝나면 따라 끝난다. 지금 판을 넘긴다 — 창이 「지금 판 → 새 판」을 그 판과 기록의 판으로 짓는다.
    $progExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $progCmd = '"{0}" -NoProfile -ExecutionPolicy Bypass -File "{1}" -Log "{2}" -WatchPid {3} -From "{4}"' -f
                 $progExe, $progressScript, $logFile, $PID, $versionDirs[0].Name
    if (-not [PAISetup.Progress]::StartQuiet($progExe, $progCmd)) { throw "CreateProcess 실패 ($([Runtime.InteropServices.Marshal]::GetLastWin32Error()))" }
  } catch {
    Log "진행 창을 열지 못함 — 창 없이 계속합니다 ($(($_.Exception.Message -split '\r?\n')[0]))"
  }
}
Remove-Item Env:PAISETUP_AUTORUN_VIEWER -ErrorAction SilentlyContinue

# ── 설치본 자신을 새 릴리스로 간다 ───────────────────────────────────────────
# 제품만 올리고 설치본은 그대로 두면 한 번 깐 기계가 그 판에 영영 묶인다 — 사람이 `Setup.exe` 를 누르기 전까지(PAISetup #18).
# ⚠ **`Setup.exe` 를 「푸는 자」로만 쓴다** — 그것은 짐을 `<판>\` 에 푼 뒤에 설치 화면을 띄우고 기다리지 않고 나간다(`Setup.c`
#   맨 끝 곁말). 설치를 맡기면 이 스크립트는 끝난 줄 알고 「완료」를 찍는다 — 거짓 초록이다. `-Unattended` 가 화면을 창 없이 바로
#   나가게 하고, 그 판으로 설치하는 것은 아래 원래 걸음이 든다.
# 못 물은 것을 최신으로 읽지 않는다 — 막힌 망에서는 조용히 지나가되 로그에는 적는다. 아무도 안 보는 자리라 여기 안 적으면
#   어디에도 안 남는다.
$updRepo = ''
if (Test-Path -LiteralPath $targetEnvProbe) {
  foreach ($ln in (Get-Content -LiteralPath $targetEnvProbe -Encoding UTF8 -ErrorAction SilentlyContinue)) {
    if ($ln -match '^\s*#update-repo\s*=\s*(\S+)') { $updRepo = $Matches[1]; break }
  }
}
$updLib = Join-Path $versionDirs[0].FullName 'update-check.ps1'
if ($updRepo -and (Test-Path -LiteralPath $updLib)) {
  $mine = $versionDirs[0].Name
  try { . $updLib } catch { }
  $probe = $null
  try { $probe = Measure-NewerRelease -Repo $updRepo -Mine $mine } catch { }
  if (-not $probe) { $probe = @{ State = 'unmeasured'; Why = '확인 함수(Measure-NewerRelease)를 실행하지 못함' } }
  if ($probe.State -eq 'latest') {
    Log "현재 버전으로 진행 ($mine) — 최신 버전"
  } elseif ($probe.State -eq 'no-asset') {
    Log "! 현재 버전으로 진행 ($mine) — $($probe.Why)"
  } elseif ($probe.State -ne 'newer') {
    Log "! 현재 버전으로 진행 ($mine) — 새 버전을 확인하지 못함: $($probe.Why)"
  } else {
    $found = $probe.Found
    Log "새 판 $($found.Ver) 을 받는다 (지금 $mine · 릴리스 $($found.Rel))"
    $v = $null
    try { $v = Get-VerifiedSetup -Found $found } catch { }
    if (-not $v -or -not $v.Ok) {
      $why = '알 수 없음'
      if ($v) { $why = "$($v.Status) — $($v.Detail)" }
      Log "! 새 버전을 설치하지 않음: $why"
    } else {
      Log "파일 해시 일치 ($($v.Have)) — 압축을 풉니다"
      try {
        $pr = Start-Process -FilePath $v.Path -ArgumentList '-Unattended' -Wait -PassThru -ErrorAction Stop
        if ($pr.ExitCode -ne 0) { Log "! 압축 풀기가 종료 코드 $($pr.ExitCode) 로 끝남 — 이전 버전으로 진행" }
      } catch { Log "! 압축 풀기를 시작하지 못함: $($_.Exception.Message)" }
      Remove-Item -LiteralPath $v.Path, "$($v.Path).sha256" -Force -ErrorAction SilentlyContinue
      # 푼 판이 섰나는 **다시 세어** 안다 — 「띄웠다」와 「풀렸다」는 다른 명제다.
      $versionDirs = Find-Versions
      if (-not $versionDirs) { Log "! 설치본 폴더를 찾지 못했습니다"; exit 1 }
      if ($versionDirs[0].Name -eq $mine) { Log "! 새 버전 압축이 풀리지 않음 — $mine 으로 진행" }
      else { Log "새 버전으로 진행: $($versionDirs[0].Name)" }
    }
  }
}

$targetEngine = Join-Path $versionDirs[0].FullName 'install.ps1'

# 설치에 넘기는 것은 밤 회차가 박은 자리뿐이다. 짐의 줄은 설치가 제 짐에서 읽고, 사람이 고른 것은 설치가 기록에서 읽는다(설치기의
#   「회차를 넘기는 기록의 자리」 · PAISetup #45) — 여기서 넘기면 넘긴 판의 사본이 다음 판에도 따라간다.
# 밤 회차가 잰 자리를 박는다 — `#site` 한 줄만 든 값 파일을 넘긴다. 설치는 그 줄과 제가 다시 잰 자리가 다르면 멈춘다. 못 박으면
#   자리를 바꿀 수 있으므로 건너뛴다.
$runArgs = @()
$pinned  = ''
if ($pinSite) {
  try {
    $pinned = Join-Path $setupRoot '.autorun-night.env'
    Set-Content -LiteralPath $pinned -Value @("#site = $pinSite") -Encoding UTF8 -ErrorAction Stop
    $runArgs = @('-EnvFile', $pinned)
    Log "네트워크 환경을 $($siteWord[$pinSite])로 고정하고 계속합니다."
  } catch {
    Log "! 네트워크 환경을 고정한 설정 파일을 만들지 못함 — 네트워크 환경이 바뀔 수 있어 건너뜁니다 ($(($_.Exception.Message -split '\r?\n')[0]))"
    exit 0
  }
}

# `-NoUpgrade` 를 안 준다 — 올리는 것이 이 자동 실행이 사는 까닭이다.
# ⚠ **`*>>` 로 안 붙인다** — 그 리다이렉션은 UTF-16 으로 써서 UTF-8 인 `Log` 줄과 한 파일에 섞이고 설치 출력만 깨진다. 한 줄씩
#   받아 같은 자로 적는다.
# ⚠ **자식의 말을 받는 인코딩을 UTF-8 로 세운다**(`$OutputEncoding` · `[Console]::OutputEncoding`) — 파워셸은 자식이 보낸 바이트를
#   `[Console]::OutputEncoding`(한국어 윈도우에서 CP949)으로 풀어 문자열을 만드는데, 자식(`install.ps1`)은 UTF-8 로 말해 첫 바이트가
#   그 자리에서 `?` 로 바뀌고 되살릴 수 없다. 파일은 UTF-8 로 멀쩡히 저장돼 글자만 죽는다 — 창이 닫힌 뒤 남는 것은 이 로그뿐이다.
$OutputEncoding = [System.Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

Log "install.ps1 실행: $($versionDirs[0].Name)  $($runArgs -join ' ')"
# 밤 회차라는 것은 이 프로세스의 환경변수로만 넘긴다 — 설치가 사람을 부르는 걸음(로그인 · 알림 창 · 「제공기능」)을 이 값으로 건너뛴다.
#   git · gh 도 묻지 않게 한다 — 자격 창(Git Credential Manager)이나 묻는 줄에서 사람 없이 멎지 않고 바로 지게 한다.
if ($Night) {
  $env:PAISETUP_AUTORUN_NIGHT = '1'
  $env:GIT_TERMINAL_PROMPT    = '0'
  $env:GCM_INTERACTIVE        = 'never'
  $env:GH_PROMPT_DISABLED     = '1'
}
# ⚠ **자식의 stderr 도 같은 줄로 받는다(`2>&1`)** — 잡히지 않은 예외로 죽은 설치는 그 글을 stderr 로만 내므로, 안 받으면 로그에
#   종료 코드만 남는다. 이 부름만 `Continue` 아래서 돈다 — 이 몸통의 `SilentlyContinue` 아래서는 `2>&1` 이 stderr 줄을 로그에도
#   창에도 안 남기고 버린다. 그 줄은 오류 레코드로 오지만 `Stop` 이 아니라 회차를 안 끊는다(설치기의 `2>&1` 금지는 `Stop` 아래 이야기다).
#   `Continue` 는 같은 줄에서 세운다 — 배포본 뽑기의 건넴 전 문이 같은 줄만 보고 `2>&1` 을 살린다.
& { $ErrorActionPreference = 'Continue'; & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $targetEngine -Yes -NoLaunch @runArgs 2>&1 } |
  ForEach-Object {
    Write-Host $_
    try { [IO.File]::AppendAllText($logFile, [string]$_ + "`r`n", [System.Text.Encoding]::UTF8) } catch { }
  }
$rc = $LASTEXITCODE
if ($pinned) { Remove-Item -LiteralPath $pinned -Force -ErrorAction SilentlyContinue }
foreach ($ev in 'PAISETUP_AUTORUN_NIGHT', 'GIT_TERMINAL_PROMPT', 'GCM_INTERACTIVE', 'GH_PROMPT_DISABLED') {
  if ($Night) { Remove-Item "Env:$ev" -ErrorAction SilentlyContinue }
}
Log "=== PAISetup 자동 실행 완료 (코드 $rc) ==="
try { [IO.File]::WriteAllText($lastFile, ("{0} {1} 코드 {2}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm'), $runKind, $rc), [System.Text.Encoding]::UTF8) } catch { }

if ($rc -eq 0) {
  try { [IO.File]::WriteAllText($stampFile, (Get-Date -Format 'o'), [System.Text.Encoding]::UTF8) } catch { }
}

# 끝 말을 잠깐 두는 것은 보이는 콘솔로 뜬 회차뿐이다 — 진행 창을 부른 회차는 머리 없는 콘솔이라 볼 사람이 없고, 끝은 그 창이 든다.
if (-not $progressAsked -and [Environment]::UserInteractive) {
  Write-Host ''
  Write-Host '  PAISetup 자동 동기화가 완료되었습니다. 3초 후 창이 닫힙니다...' -ForegroundColor Green
  Start-Sleep -Seconds 3
}

# 옛 판 폴더를 거둔다 — 푸는 자는 새 폴더만 만들고 옛 것을 안 지워, 안 거두면 판마다 쌓인다.
# ⚠ **다 끝난 뒤에 지운다** — 앞에 두면 방금 부를 판을 지울 수 있다.
# 셋을 남긴다 — 새 판이 깨졌을 때 손으로 옛 판을 부를 자리다.
# ⚠ 방금 돈 판은 이름이 아니라 자리로 뺀다 — 새 판을 푼 뒤 다시 센 목록에서 그것이 첫째라고 믿지 않는다.
try {
  $keepVersions = 3
  $stale = Find-Versions | Select-Object -Skip $keepVersions |
           Where-Object { $_.FullName -ne $versionDirs[0].FullName }
  foreach ($d in $stale) {
    Remove-Item -LiteralPath $d.FullName -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $d.FullName) { Log "! 이전 버전을 지우지 못함 (사용 중일 수 있음): $($d.Name)" }
    else { Log "이전 버전 정리함: $($d.Name)" }
  }
} catch { }
'@
    [IO.File]::WriteAllText($autoScript, $autoScriptBody.Replace('@@PROGRESS@@', $AutoRunProgress).Replace('@@SITEWAIT@@', "$AutoRunSiteWait"),
                            [System.Text.Encoding]::UTF8)

    # 진행 창 — 로그온 회차가 설치를 할 때 몸통이 띄우는 작은 창(몸통의 「진행 창」 칸). 못 쓰면 그 회차는 창 없이 돈다 — 기록은
    #   그대로 남는다.
    $progressText = @'
# PAISetup 로그온 자동 실행의 진행 창 — 자동 실행 몸통이 설치를 실제로 할 때 띄우고, 설치기가 몸통 곁에 쓴다.
# 부르는 꼴: powershell -NoProfile -ExecutionPolicy Bypass -File <이 파일> -Log <이 회차 기록> -WatchPid <몸통 PID> -From <지금 판>
# 하는 일: 그 기록을 따라 읽어 설치가 이미 찍는 줄만 갈라 주 화면 오른쪽 아래의 작은 창에 지금 걸음 · 막대 · 마지막 한 줄을 보인다.
#   읽는 줄과 그 꼴의 주인 — 걸음 머리줄 `[n/N] 이름`(설치기 `Get-StepTitle`) · 걸음 마침 줄 `── [n/N] 이름 — 완료 (N초)`
#   (`Write-Elapsed`) · 걸음 멎음 줄 `! [n/N] 이름 — 중단됨: …`(`Write-StepFault`) · `=== 검증` · `완료하지 못함` ·
#   `── 설치 완료`(설치기 끝) · 몸통의 `install.ps1 실행: <판>` · `새 판 <판> 을 받는다` · `=== PAISetup 자동 실행 완료 (코드 N) ===`(몸통 `Log`).
#   꼴이 어긋나면 설치는 멀쩡히 돌고 이 창의 막대만 선다.
# 안 하는 것: 설치에 아무것도 안 넘기고 빗장을 안 쥔다. 기록은 쓰기 · 지우기를 막지 않게 연다. 무엇이 지든 조용히 나간다 — 몸통은
#   이 창을 기다리지 않는다.
# 끝: 몸통이 `자동 실행 완료 (코드 0)` 을 적으면 「완료」를 보이고 몇 초 뒤 스스로 닫는다. 0 이 아니거나 그 줄 없이 몸통이 끝나면
#   「완료하지 못함 — 기록 보기」를 보이고 사람이 누를 때까지 남는다. 「숨기기」는 이 창만 닫고 설치는 그대로 간다.
param([string]$Log, [int]$WatchPid, [string]$From, [switch]$Detached)
$ErrorActionPreference = 'Stop'

# ⚠ **몸통의 프로세스 나무에서 빠진다** — 몸통이 띄운 첫 회는 같은 인자에 `-Detached` 를 붙여 저를 한 번 더 띄우고 바로 나간다. 뒤
#   회차의 멎음 가드는 몸통과 그 자손의 CPU 로 멎었나를 가르는데(몸통의 `Get-Tree` · `Get-TreeCpu`), 이 창이 자손으로 남으면 창의 틱이
#   멎은 회차를 「움직인다」로 읽혀 영영 안 거둔다. 부모가 끝난 창은 그 나무에 안 닿는다.
if (-not $Detached) {
  try {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = [Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Log "{1}" -WatchPid {2} -From "{3}" -Detached' -f $PSCommandPath, $Log, $WatchPid, $From
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    [void][Diagnostics.Process]::Start($psi)
  } catch { }
  exit 0
}

# 틱 — 기록이 자랄 때는 1초마다, 이 초 넘게 조용하면 5초마다 읽는다.
$TickFastMs = 1000
$TickSlowMs = 5000
$QuietSec   = 120
# 「끝났다」를 보이고 닫기까지의 초.
$CloseOkSec = 4
# 창 크기와 화면 가장자리에서 띄우는 거리(픽셀 · 100 % 화면 기준).
$WinW = 360
$WinH = 112
$Edge = 12
# 첫 머리줄이 오기 전 막대의 분모 — 설치기가 이 파일을 쓸 때 설치 전체가 도는 걸음 수(`$Steps` 의 묶음 전용이 아닌 행)로 채운다. 머리줄(`[n/N]`)이 오면 그 분모로 간다.
$StepsDefault = @@STEPS@@

try {
  try { [Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal' } catch { }
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  # 앞으로 안 가져오는 맨 위 창 — 뜰 때도 눌릴 때도 일하는 창의 입력을 안 빼앗는다. `TopMost` 속성은 안 쓴다 — 그 설정이 창을
  #   앞 창으로 만든다. 맨 위는 창 꼴(WS_EX_TOPMOST)로 준다.
  Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
public class PAISetupProgressForm : System.Windows.Forms.Form {
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override System.Windows.Forms.CreateParams CreateParams {
    get {
      System.Windows.Forms.CreateParams p = base.CreateParams;
      p.ExStyle |= 0x08000000 | 0x00000008 | 0x00000080; // WS_EX_NOACTIVATE · WS_EX_TOPMOST · WS_EX_TOOLWINDOW
      return p;
    }
  }
}
"@
  [Windows.Forms.Application]::EnableVisualStyles()

  $script:watch = $null
  try { $script:watch = [Diagnostics.Process]::GetProcessById($WatchPid); $null = $script:watch.Handle } catch { $script:watch = $null }

  $script:reader  = $null
  $script:pending = ''
  $script:to      = ''
  $script:cell    = '새 판이 있는지 보는 중'
  $script:last    = ''
  $script:topic   = ''   # 마지막 한 줄의 주제 — 설치의 항목 줄. 흐름 줄(앞 공백 셋 이상)은 이것을 안 갈고 뒤에 붙는다
  $script:steps   = $StepsDefault
  $script:done    = 0
  $script:hurt    = $false
  $script:rc      = $null
  $script:final   = ''
  $script:closeAt = $null
  $script:grewAt  = Get-Date

  $font = New-Object Drawing.Font('Malgun Gothic', 12, [Drawing.GraphicsUnit]::Pixel)
  $f = New-Object PAISetupProgressForm
  $f.Text = 'PAISetup 자동 업데이트'
  $f.FormBorderStyle = 'None'
  $f.ShowInTaskbar = $false
  $f.StartPosition = 'Manual'
  $f.Font = $font
  $f.Size = New-Object Drawing.Size($WinW, $WinH)
  $wa = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
  $f.Location = New-Object Drawing.Point(($wa.Right - $WinW - $Edge), ($wa.Bottom - $WinH - $Edge))
  $f.BackColor = [Drawing.Color]::FromArgb(170, 170, 170)
  $f.Padding = New-Object Windows.Forms.Padding(1)
  $pane = New-Object Windows.Forms.Panel
  $pane.Dock = 'Fill'
  $pane.BackColor = [Drawing.Color]::White
  $f.Controls.Add($pane)

  function New-Line([int]$Y, [bool]$Bold) {
    $l = New-Object Windows.Forms.Label
    $l.AutoSize = $false; $l.AutoEllipsis = $true
    $l.Location = New-Object Drawing.Point(12, $Y); $l.Size = New-Object Drawing.Size(($WinW - 26), 18)
    if ($Bold) { $l.Font = New-Object Drawing.Font($font, [Drawing.FontStyle]::Bold) }
    $pane.Controls.Add($l); return $l
  }
  $lTitle = New-Line 8 $true
  $lCell  = New-Line 30 $false
  $bar = New-Object Windows.Forms.ProgressBar
  $bar.Location = New-Object Drawing.Point(12, 52); $bar.Size = New-Object Drawing.Size(($WinW - 26), 10)
  $bar.Minimum = 0; $bar.Maximum = $StepsDefault
  $pane.Controls.Add($bar)
  $lLast = New-Line 68 $false
  $lLast.ForeColor = [Drawing.Color]::DimGray
  function New-Link([string]$Text, [int]$X) {
    $a = New-Object Windows.Forms.LinkLabel
    $a.Text = $Text; $a.AutoSize = $true; $a.Location = New-Object Drawing.Point($X, 88)
    $pane.Controls.Add($a); return $a
  }
  $aLog  = New-Link '기록 보기' ($WinW - 128)
  $aHide = New-Link '숨기기' ($WinW - 62)

  function Open-Log {
    if (-not $Log -or -not (Test-Path -LiteralPath $Log)) { return $null }
    try {
      $fs = New-Object IO.FileStream($Log, [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
      return New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)
    } catch { return $null }
  }

  # 한 줄을 상태에 반영한다. 몸통의 `Log` 줄은 `[날짜 시각] ` 머리를 떼고 읽는다 — 설치의 줄은 그 머리 없이 그대로 온다.
  function Step-Line([string]$Raw) {
    $line = $Raw.TrimEnd("`r").TrimStart([char]0xFEFF)
    $own = $false
    if ($line -match '^\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] (.*)$') { $line = $Matches[1]; $own = $true }
    $text = $line.Trim()
    if (-not $text) { return }
    # 마지막 한 줄은 머리줄(걸음 · 검증)을 안 든다 — 그 글은 바로 위 지금 걸음 칸이 이미 든다.
    #   설치의 흐름 줄(자식이 낸 줄 · 받는 진행 — 앞 공백 셋 이상, 꼴은 설치기의 `Show-ChildLine` 머리말)은 주제(마지막 항목 줄)를 갈지 않고
    #   그 뒤에 붙인다 — 「설치 성공」만 떠 어느 프로그램인지 잃지 않게. 주제는 끝의 괄호 곁말을 떼고 40자에서 자른다(설치 창의 같은 칸과 같은 꼴).
    if ($own -or $line -notmatch '^(\[\d+/\d+\]|=== 검증)') {
      if (-not $own -and $line -match '^\s{3,}\S' -and $script:topic) {
        $head = $script:topic -replace '\s*\([^()]*\)\s*$', ''
        if ($head.Length -gt 40) { $head = $head.Substring(0, 40) + '…' }
        $script:last = "$head — $text"
      }
      else { $script:last = $text; if (-not $own) { $script:topic = $text } }
    }
    if ($own) {
      if ($text -match '^새 판 (\S+) 을 받는다') { $script:to = $Matches[1]; $script:cell = "새 버전 $($Matches[1]) 다운로드 중" }
      elseif ($text -match '^install\.ps1 실행: (\S+)') { $script:to = $Matches[1]; $script:cell = '준비' }
      elseif ($text -match '^=== PAISetup 자동 실행 완료 \(코드 (\S+)\) ===') { $script:rc = $Matches[1] }
      return
    }
    if ($line -match '^\[(\d+)/(\d+)\]\s*(.*)$') {
      $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1] - 1
      $script:cell = "[$($Matches[1])/$($Matches[2])] $($Matches[3])"
    } elseif ($line -match '^\s*── \[(\d+)/(\d+)\] .* — 완료 \(') {
      $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]
    } elseif ($line -match '^\s*! \[(\d+)/(\d+)\] .* — 중단됨') {
      $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]; $script:hurt = $true
    } elseif ($line -match '^=== 검증') {
      $script:done = $script:steps; $script:cell = '검증'
    } elseif ($line -match '^완료하지 못함') {
      $script:hurt = $true
    } elseif ($line -match '^── 설치 완료') {
      $script:done = $script:steps; $script:cell = '마무리'
    }
  }

  function Pump {
    if (-not $script:reader) { $script:reader = Open-Log }
    if (-not $script:reader) { return $false }
    $chunk = $script:reader.ReadToEnd()
    if (-not $chunk) { return $false }
    $parts = ($script:pending + $chunk) -split "`n"
    # 줄끝 없이 끝난 조각은 다음 틱에 이어 읽는다 — 쓰는 쪽이 한 줄을 다 쓰기 전에 읽었을 수 있다.
    $script:pending = $parts[-1]
    for ($i = 0; $i -lt $parts.Count - 1; $i++) { Step-Line $parts[$i] }
    return $true
  }

  function Show-State {
    $lTitle.Text = if ($script:to -and $script:to -ne $From) { "PAISetup 자동 업데이트 · $From → $($script:to)" } else { "PAISetup 자동 점검 · $From" }
    $bar.Maximum = [Math]::Max(1, $script:steps)
    $bar.Value = [Math]::Max(0, [Math]::Min($bar.Maximum, $script:done))
    switch ($script:final) {
      'ok'  { $lCell.Text = '완료'; $lCell.ForeColor = [Drawing.Color]::ForestGreen; $lLast.Text = '이 창은 곧 닫힙니다' }
      'bad' { $lCell.Text = '완료하지 못함 — 기록 보기'; $lCell.ForeColor = [Drawing.Color]::Firebrick }
      default {
        $lCell.Text = $script:cell
        $lCell.ForeColor = if ($script:hurt) { [Drawing.Color]::Firebrick } else { [Drawing.Color]::Black }
        $lLast.Text = $script:last
      }
    }
  }

  function Set-Final([string]$Why) {
    if ($script:rc -eq '0' -and -not $Why) {
      $script:final = 'ok'; $script:done = $script:steps; $script:closeAt = (Get-Date).AddSeconds($CloseOkSec)
    } else {
      $script:final = 'bad'
      $lLast.Text = if ($Why) { $Why } else { "종료 코드 $($script:rc) — 남은 문제는 기록 끝에서 확인하세요" }
    }
  }

  $timer = New-Object Windows.Forms.Timer
  $timer.Interval = $TickFastMs
  $timer.Add_Tick({
    try {
      if ($script:final) {
        if ($script:closeAt -and (Get-Date) -ge $script:closeAt) { $timer.Stop(); $f.Close() }
        return
      }
      $gone = $true
      try { $gone = (-not $script:watch) -or $script:watch.HasExited } catch { $gone = $true }
      if (Pump) { $script:grewAt = Get-Date; $timer.Interval = $TickFastMs }
      elseif (((Get-Date) - $script:grewAt).TotalSeconds -gt $QuietSec) { $timer.Interval = $TickSlowMs }
      if ($null -ne $script:rc) { Set-Final '' }
      elseif ($gone) {
        # 끝난 뒤에 쓴 줄까지 마저 읽고 가른다.
        [void](Pump)
        if ($script:pending) { Step-Line $script:pending; $script:pending = '' }
        if ($null -ne $script:rc) { Set-Final '' } else { Set-Final '자동 실행이 완료 표시 없이 끝남 — 기록 끝을 확인하세요' }
      }
      Show-State
      if ($script:final -eq 'bad') { $timer.Stop() }
      elseif ($script:final -eq 'ok') { $timer.Interval = $TickFastMs }
    } catch { }
  })

  $aLog.Add_LinkClicked({
    try { Start-Process -FilePath $Log } catch { try { Start-Process -FilePath 'notepad.exe' -ArgumentList ('"' + $Log + '"') } catch { } }
    if ($script:final -eq 'bad') { $f.Close() }
  })
  $aHide.Add_LinkClicked({ $f.Close() })
  $f.Add_Shown({ Show-State; $timer.Start() })

  [void](Pump)
  Show-State
  [Windows.Forms.Application]::Run($f)
} catch { }
try { if ($script:reader) { $script:reader.Dispose() } } catch { }
exit 0
'@
    try {
      [IO.File]::WriteAllText((Join-Path $setupRoot $AutoRunProgress), $progressText.Replace('@@STEPS@@', "$(@($Steps | Where-Object { -not $_.Only }).Count)"), [System.Text.Encoding]::UTF8)
    } catch {
      Write-Host "  ! 자동 실행 진행 창 파일을 저장하지 못함 — $(Say-Why $_) (로그온 자동 실행은 창 없이 진행)" -ForegroundColor Yellow
    }

    # 지난 설치의 자리 — 자리에 기대는 걸음을 다 지난 여기서 끝 값을 적는다(그 앞은 「자동 실행을 켜나」 칸이 `switching` 을
    #   적었다). 사람이 누른 설치도 여기를 지난다.
    try {
      Set-Content -LiteralPath $AutoRunSiteRecord -Value $site -Encoding UTF8 -ErrorAction Stop
    } catch {
      Remove-Item -LiteralPath $AutoRunSiteRecord -Force -ErrorAction SilentlyContinue
      Write-Host "  ! 이번 설치의 네트워크 환경을 기록하지 못함 — $(Say-Why $_) (야간 자동 실행은 다음 설치 때까지 건너뜀)" -ForegroundColor Yellow
    }

    # 두 작업 다 사용자 권한 그대로 돈다(`Interactive` · 승격 없음) — 사람이 로그온해 있을 때만 서고, 잠긴 세션에서도 선다.
    # 한 작업이 아직 돌고 있으면 그 작업의 새 회차는 안 뜬다(`IgnoreNew`). 두 작업이 겹치면 몸통의 가드가 가른다.
    # `-Force` 로 통째로 덮으므로, 옛 판이 건 로그온 작업도 다음 설치(자동 실행 포함)에서 이 꼴로 갈린다.
    $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
                  -MultipleInstances IgnoreNew
    $psExe   = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $conhost = Join-Path $env:SystemRoot 'System32\conhost.exe'

    # 문지기 — 두 작업이 다 이것을 부른다. 로그온 회차는 몸통을 그대로 부르되 진행 창을 띄우라고 넘기고(`PAISETUP_AUTORUN_VIEWER`),
    #   밤 회차는 몸통이 밤 회차를 아는 판일 때만 `-Night` 로 부른다. 몸통이 없거나 표지가 없으면 밤 작업을 걷는다. 몸통을 못
    #   읽었으면(백신 · 백업의 잠금, 다시 쓰는 중) 걷지 않고 진 것으로 남기고 나간다 — 멀쩡한 PC 의 밤 작업이 저절로 사라지면 안 된다.
    # 알려진 한계 — 이 문지기 뒤에 옛 판 몸통이 놓이면 로그온 회차는 그 판의 꼴로 돈다 — 진행 창 앞의 판은 큰 기록 창을, 그것도 모르는 판은 머리 없는 콘솔에서 창 없이. 옛 판
    #   설치기는 로그온 작업을 제 꼴로 다시 걸므로 그 판을 다시 누른 PC 에서는 안 생긴다.
    $gateOk = $false
    try {
      $gateText = @'
# PAISetup 자동 실행의 문지기 — 작업 스케줄러의 로그온 · 밤 작업이 부르고, 설치기가 쓴다.
param([switch]$Night)
$ErrorActionPreference = 'SilentlyContinue'
$body  = Join-Path $PSScriptRoot 'autorun.ps1'
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
if (-not $Night) {
  if (-not (Test-Path -LiteralPath $body)) { exit 0 }
  $env:PAISETUP_AUTORUN_VIEWER = '1'
  & $psExe -NoProfile -ExecutionPolicy Bypass -File $body
  exit $LASTEXITCODE
}
if (Test-Path -LiteralPath $body) {
  $text = $null
  try { $text = [IO.File]::ReadAllText($body) } catch {
    $why = (($_.Exception.Message -split "`r?`n")[0]) -replace '\s+', ' '
    try { [IO.File]::WriteAllText((Join-Path $PSScriptRoot '.autorun-last'), ((Get-Date -Format 'yyyy-MM-dd HH:mm') + " 밤 문지기 — 몸통을 못 읽어 건너뜀 ($why) 코드 unreadable"), [Text.Encoding]::UTF8) } catch { }
    exit 1
  }
  if ($text.Contains('@@MARKER@@')) {
    & $psExe -NoProfile -ExecutionPolicy Bypass -File $body -Night
    exit $LASTEXITCODE
  }
}
Unregister-ScheduledTask -TaskName '@@TASK@@' -Confirm:$false
exit 0
'@
      $autoGate = Join-Path $setupRoot $AutoRunGate
      [IO.File]::WriteAllText($autoGate, $gateText.Replace('@@MARKER@@', $AutoRunNightMarker).Replace('@@TASK@@', $AutoRunNightTaskName),
                              [System.Text.Encoding]::UTF8)
      $gateOk = $true
    } catch {
      Write-Host "  ! 자동 실행 시작 스크립트를 저장하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
    }

    # 창 없이 띄운다 — 머리 없는 콘솔(`conhost --headless`)은 창을 안 만든다. `powershell -WindowStyle Hidden` 은 기본 터미널이
    #   Windows Terminal 인 PC 에서 창을 잠깐 띄운 뒤 작업 표시줄에 남는다. 이 PC 의 conhost 가 그 깃발을 아는지는 이름이 아니라
    #   **돌려서** 본다 — 그 아래 자식이 파일을 쓰면 안다. 모르면 로그온 작업은 지금까지의 보이는 콘솔로, 밤 작업은
    #   `-WindowStyle Hidden` 으로 간다(창이 잠깐 보일 수 있다). 밤 회차는 시험을 안 돌린다 — 그 깃발을 모르는 conhost 는 시험
    #   중에 창을 띄울 수 있다. 지금 걸린 밤 작업의 꼴을 그대로 잇는다.
    $headless = $false
    $hf = Join-Path ([IO.Path]::GetTempPath()) "paisetup-headless-$PID.txt"
    $hc = Join-Path ([IO.Path]::GetTempPath()) "paisetup-headless-$PID.ps1"
    try {
      if ($NightRun) {
        $curNight = Get-ScheduledTask -TaskName $AutoRunNightTaskName -ErrorAction SilentlyContinue
        $headless = [bool]($curNight -and "$($curNight.Actions[0].Execute)" -like '*\conhost.exe')
      } elseif (Test-Path -LiteralPath $conhost) {
        # 자식이 제 콘솔 창이 없는지(`GetConsoleWindow()` 가 0) 적는다 — 「돌았다」만 보면 깃발을 버리고 보이는 콘솔로 돈 conhost 도
        #   지난다.
        Set-Content -LiteralPath $hc -Encoding UTF8 -Value @(
          'param([string]$Out)',
          'Add-Type -Namespace PAISetupHead -Name K -MemberDefinition ''[System.Runtime.InteropServices.DllImport("kernel32.dll")] public static extern System.IntPtr GetConsoleWindow();''',
          'Set-Content -LiteralPath $Out -Value ([string]([PAISetupHead.K]::GetConsoleWindow() -eq [IntPtr]::Zero))')
        $hp = Start-Process -FilePath $conhost -WindowStyle Hidden -PassThru -ArgumentList @(
                '--headless', "`"$psExe`"", '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$hc`"", '-Out', "`"$hf`"")
        if (-not $hp.WaitForExit(20000)) { try { $hp.Kill() } catch { } }
        $headless = (Test-Path -LiteralPath $hf) -and ((Get-Content -LiteralPath $hf -Raw).Trim() -eq 'True')
      }
    } catch { $headless = $false } finally { Remove-Item -LiteralPath $hf, $hc -Force -ErrorAction SilentlyContinue }
    $headless = $headless -and $gateOk
    $gateArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $setupRoot $AutoRunGate)`""

    try {
      $action = if ($headless) {
        New-ScheduledTaskAction -Execute $conhost -Argument "--headless `"$psExe`" $gateArgs"
      } else {
        New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$autoScript`""
      }
      $onLogon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
      if ($AutoRunLogonDelay.TotalSeconds -gt 0) { $onLogon.Delay = [System.Xml.XmlConvert]::ToString($AutoRunLogonDelay) }
      Register-ScheduledTask -TaskName $AutoRunTaskName -Action $action -Trigger $onLogon `
                             -Principal $principal -Settings $settings `
                             -Description "PAISetup background auto-update & environment sync on logon" -Force | Out-Null
      $whenSaid = if ($AutoRunLogonDelay.TotalSeconds -gt 0) { "로그온 $([int]$AutoRunLogonDelay.TotalSeconds)초 뒤" } else { '로그온하자마자' }
      Write-Host ("  부팅 시 자동 실행 — 등록함 (작업 스케줄러 · $AutoRunTaskName · $whenSaid · " +
                  $(if ($headless) { '설치할 때만 진행 창 표시' } else { '콘솔 창 표시' }) + ')') -ForegroundColor Green
    } catch {
      Write-Host "  ! 자동 실행 스케줄러 등록 실패 — $(Say-Why $_)" -ForegroundColor Yellow
    }

    try {
      if (-not $gateOk) { throw '시작 스크립트가 없어 야간 작업을 등록하지 않음' }
      $nightAction = if ($headless) {
        New-ScheduledTaskAction -Execute $conhost -Argument "--headless `"$psExe`" $gateArgs -Night"
      } else {
        New-ScheduledTaskAction -Execute $psExe -Argument "-WindowStyle Hidden $gateArgs -Night"
      }
      $onNight = New-ScheduledTaskTrigger -Daily -At $AutoRunNightAt -RandomDelay $AutoRunNightSpread
      Register-ScheduledTask -TaskName $AutoRunNightTaskName -Action $nightAction -Trigger $onNight `
                             -Principal $principal -Settings $settings `
                             -Description "PAISetup nightly auto-update & environment sync (never switches site)" -Force | Out-Null
      Write-Host ("  야간 자동 실행 — 등록함 (작업 스케줄러 · $AutoRunNightTaskName · 매일 $($AutoRunNightAt.ToString('HH:mm')) 무렵 · 놓치면 PC 를 켠 뒤 · " +
                  $(if ($headless) { '창 없이' } else { '숨긴 창 — 잠깐 보일 수 있음' }) + ')') -ForegroundColor Green
    } catch {
      Write-Host "  ! 야간 자동 실행 스케줄러 등록 실패 — $(Say-Why $_)" -ForegroundColor Yellow
    }

    # 로그온 EP 로그인 창(파일 머리의 `$AutoRunEpTaskName`)은 걸지 않고, 옛 판이 걸어 둔 것이 있으면 걷는다 — 로그온마다 평소 Edge 를
    #   디버깅 포트로 띄우면 그 포트로 뜬 Edge 와 같이 못 도는 앱이 그날 안 된다. 포트는 사내 앱 스킬이 대화에서 세션이 필요할 때
    #   스킬 ep-login 으로 연다.
    try {
      if (Test-AutoRunTask $AutoRunEpTaskName) {
        Unregister-ScheduledTask -TaskName $AutoRunEpTaskName -Confirm:$false -ErrorAction Stop
        Write-Host "  로그온 EP 로그인 창 — 등록 해제함 (작업 스케줄러 · $AutoRunEpTaskName · EP 로그인은 대화에서 필요할 때 연다)" -ForegroundColor Green
      }
    } catch {
      Write-Host "  ! 로그온 EP 로그인 창 스케줄러 등록 해제 실패 — $(Say-Why $_)" -ForegroundColor Yellow
    }
  } else {
    $gone = @(Remove-AutoRunTasks)
    if ($gone) {
      # 걷으면 저것이 쓰던 파일도 같이 걷는다 — 남겨 두면 다음에 켤 때 지난 회차의 표지(「오늘 끝났다」 · 지난 자리)를 물려받는다.
      #   사람이 고른 것의 기록(`$ChoiceRecord`)은 자동 실행의 것이 아니라 안 걷는다 — 다음 설치 창 · 콘솔이 그것을 읽는다(PAISetup #45).
      $setupRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
      foreach ($f in @('autorun.ps1', '.autorun-stamp', '.autorun-night.env', '.autorun-last', $AutoRunGate, $AutoRunProgress, (Split-Path -Leaf $AutoRunSiteRecord))) {
        Remove-Item -LiteralPath (Join-Path $setupRoot $f) -Force -ErrorAction SilentlyContinue
      }
      Write-Host "  부팅 시 자동 실행 — 등록 해제함 (작업 스케줄러 · $($gone -join ' · '))" -ForegroundColor Green
    } elseif (-not (Test-AutoRunTask $AutoRunTaskName) -and -not (Test-AutoRunTask $AutoRunNightTaskName)) {
      Write-Host "  부팅 시 자동 실행 — 등록되어 있지 않음"
    }
    # 사람이 끈 판(`-NoAutoRun`)이면 끈 것을 적는다 — 작업을 못 걷었어도 적는다(끈 것은 사람의 뜻이다). 값 파일의 `no` 로 걷은 판은
    #   안 적는다 — 그것은 짐의 기본값이지 이 PC 에서 고른 것이 아니다. 위 걷기가 지우는 목록에 이 기록을 넣지 않는다.
    if ($NoAutoRun) {
      try {
        $offDir = Split-Path -Parent $AutoRunOffRecord
        if (-not (Test-Path -LiteralPath $offDir)) { New-Item -ItemType Directory -Path $offDir -Force | Out-Null }
        Set-Content -LiteralPath $AutoRunOffRecord -Encoding UTF8 -ErrorAction Stop `
          -Value ((Get-Date -Format 'yyyy-MM-dd HH:mm') + ' 자동 실행을 껐다 — 설치 창에서 칸을 켜고 설치하면 이 파일을 지우고 다시 건다')
      } catch {
        Write-Host "  ! 끈 설정을 저장하지 못함 — $(Say-Why $_) (다음 설치 창에서 자동 실행이 켜진 상태로 보일 수 있음)" -ForegroundColor Yellow
      }
    }
  }
} elseif ($autoKeptOff) {
  Write-Host ''
  Write-Host '  부팅 시 자동 실행 — 이 PC 에서 꺼 둠 (설치 창에서 이 항목을 켜고 설치하면 다시 등록)'
}


}  # 「바꾸기」 문 — 사용자 PATH · 실행 정책 · 아이콘 · 자동 실행
# ── Claude 구독 로그인 결과 — 「키와 값」 걸음이 연 로그인을 여기서 한 번 잰다 ─────────────────────────────────
# 「키와 값」 걸음은 브라우저만 열고 설치를 잇는다(`$script:ClaudeLogin`). 그 사이 뒤 걸음들이 돌아, 사람이 로그인을 마칠 시간이
#   거기서 난다. 여기는 검증 앞의 정한 자리라 한 번만 잰다 — 연 판에만 줄이 선다.
#   · 섰다 — 초록 줄
#   · 못 쟀다(확인 명령이 울타리를 넘겼다) — 「안 섰다」로 접지 않고 노란 줄과 손으로 잴 명령(결정 0141)
#   · 안 섰다 — 로그인 CLI 가 아직 기다리는 중이면 「브라우저에서 마치면 그대로 적용된다」, 끝났으면 손으로 칠 명령이다. 둘 다 노란
#     줄이고 실패로 안 센다 — 로그인은 사람이 안 눌러도 되는 자리다
# 「마무리」 칸의 마지막 문장이다 — 그 칸의 경계(`Write-StepFault`)가 받고, 칸 밖에 문장을 두지 않는다(검증 앞까지가 한 칸이다).
if ($script:ClaudeLogin) {
  Write-Host ''
  Write-Host '  Claude 구독 로그인' -ForegroundColor Cyan
  $loginTimedBefore = $script:ProbeTimedOut.Count
  if (Test-ClaudeLoggedIn) {
    Write-Host '  로그인 완료 (loggedIn=true)' -ForegroundColor Green
  } elseif ($script:ProbeTimedOut.Count -gt $loginTimedBefore) {
    Write-Host '  ! 로그인 상태를 확인하지 못함 — 확인 명령이 제한 시간 안에 끝나지 않음' -ForegroundColor Yellow
    Write-Host '     새 터미널에서 claude auth status 로 확인하고, 로그인되어 있지 않으면 claude auth login 을 실행하세요'
  } elseif (-not $script:ClaudeLogin.HasExited) {
    Write-Host '  ! 아직 로그인되지 않음 — 열어 둔 브라우저에서 로그인을 마치면 그대로 적용됩니다 · 브라우저를 닫았다면 새 터미널에서 claude auth login 을 실행하세요' -ForegroundColor Yellow
  } else {
    Write-Host '  ! 아직 로그인되지 않음 — 새 터미널에서 claude auth login 을 실행하세요' -ForegroundColor Yellow
  }
}
} catch { Write-StepFault $_ '마무리' } finally {
# ── 「CLI」 걸음이 숨은 자식으로 띄운 CLI 의 나머지를 거둔다 — **검증 앞의 정한 자리다** ──────────────────
# 폴더를 심지 않는 행(`$cliBackLate` — 지금 표의 `Back` 행은 다 폴더를 심어 비어 있다)은 끝 검증이 그 명령을 처음 부르므로 여기까지 겹쳐 돌린다 — 사내 회선에서 오래
#   걸리는 행이 「Claude 플러그인」 끝에서 설치를 세우지 않게. 마무리는 그 명령을 안 부르고 winget 도 안 부르며, 세션 훅을 다시 부르는
#   심기는 검증 뒤다. 거둔 뒤 이 창의 PATH 를 다시 태운다(「Claude 플러그인」 끝의 거두기와 같은 까닭) — 검증이 그 명령을 이름으로 찾는다.
# 「마무리」 칸 경계의 `finally` 에 선다 — 마무리가 도중에 멎어도 거둔다. 거두기마다 제 `try` 로 감싼다.
if ($cliBackLate.Count) {
  Write-Host ''
  Write-Host '  CLI — 백그라운드 설치 결과' -ForegroundColor Cyan
  foreach ($c in $cliBackLate) { try { Complete-RowChild 'cli' $c } catch { Write-StepFault $_ '마무리' } }
  try { Update-RuntimePath } catch { Write-StepFault $_ '마무리' }
}
}

# ── 검증 — **재고 나서 말한다** ─────────────────────────────────────────────────
# 안 재고 「됐다」로 끝내면 안 선 기계도 성공으로 보고된다 — 부재가 통과로 읽히는 것을 막는 것이 이 스크립트의 규율이라,
#   마지막 칸이 그것을 든다.
# ⚠ **환경변수는 레지스트리에서 읽는다** — 이 창의 값은 방금 우리가 넣은 것이라 심겼는지를 못 잰다. 새 창이 볼 자리를 봐야
#   판정이 참이 된다.
# 칸은 잰 순간에 찍는다(`Add-Check`) — 다 잰 뒤 몰아 찍으면 검증 내내 머리줄 한 줄만 서 있어 멈춘 것처럼 보인다. 셈 · 요약 · 종료
#   코드는 맨 끝이 쌓인 `$checks` 로 낸다.
Write-Host ''
Write-Host '=== 검증 ===' -ForegroundColor Cyan
try {  # 칸 경계 「검증」 — 아래 catch 까지가 재는 칸이다. 그 뒤의 셈 · 남은 것 줄 · 종료 코드는 진 판에도 돈다(`Write-StepFault`)
# 검증보다 먼저 선 칸(「설정 저장소」 걸음의 알림 칸)을 머리줄 바로 밑에 먼저 찍는다.
foreach ($early in $checks) { Write-CheckRow $early }
# ⚠ **이름을 `$Planted` 와 갈라 둔다** — 파워셸 변수는 대소문자를 안 가려, 여기서 `$planted` 를 쓰면 「우리가 심은 것」이 「사용자
#   환경 전부」로 갈리고, 그 뒤에 `$Planted` 를 읽는 줄이 들어오는 날 「우리가 심었나」가 「사용자 환경에 있나」로 조용히 바뀐다.
$userEnv = [Environment]::GetEnvironmentVariables('User')
# 한 번만 잰다 — 같은 물음을 두 번 물으면 두 답이 갈릴 자리가 나고, 아래 「연다」 칸도 이 값을 쓴다.
# 칸은 셋 가운데 하나다 — 섰다 · 졌다 · 못 쟀다(결정 0141). 섰다 · 졌다는 `@{ Name; Ok }` 로 들고, 못 잰 칸은
#   `State = 'unmeasured'` 와 넘긴 명령(`Probe`)을 든다. 그 넘김에 딸린 칸은 전제의 이름(`Premise`)도 들어 **한 전제의 결과**로
#   찍힌다 — `code --version` 하나를 못 쟀으면 VS Code 와 고른 확장이 다 그 하나에 걸린다.
$codeRuns = Measure-Runs 'code' '--version'
$hasCode = ($codeRuns -eq 'yes')
# 명령 칸은 이 창에서 서나에 더해 새 터미널에서 서나를 잰다(`Measure-NewShellCommand` · PAISetup #56) — 그 판정이 읽는 실행 정책을 한 번 읽는다.
$psNow = Get-ShellScriptPolicy
if (Test-StepOn 'programs', 'extensions', 'cli') {  # 칸 문 「프로그램 · 확장 · CLI」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
$extList = @()
# 깔린 확장 목록도 울타리 안에서 묻는다(`$ExtListCap`) — 못 읽었으면(넘김 · 0 아닌 값) 고른 확장 칸이 다 그 물음 하나에 걸린 「못 쟀다」다
#   (못 읽은 목록은 빈 목록이 아니다 — 결정 0145).
$extListRc = 0
$extListLaunch = $null
if ($hasCode) {
  $el = [IO.Path]::GetTempFileName()
  try {
    $script:ProbeLaunch = $null
    $extListRc = Invoke-LoggedCapped 'code' @('--list-extensions') $el $ExtListCap -Quiet
    $extListLaunch = $script:ProbeLaunch
    if ($extListRc -eq -2) { Add-ProbeOverflow 'code --list-extensions' $ExtListCap }
    $extList = @(Get-Content -LiteralPath $el -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() })
  } finally { Remove-Item -LiteralPath $el, "$el.err" -ErrorAction SilentlyContinue }
}
# 안 고른 것은 안 잰다 — 켜지도 않은 것을 [X] 로 찍으면 멀쩡한 설치가 빨갛게 끝난다. VS Code 도 고르는 것이라(사외 기본은
#   「끔」) 그 문(`-not $NoVsCode`) 아래에서 잰다.
# 확장과 CLI 는 깔 때 본 표 그대로 잰다 — 표에 한 줄을 더하면 검증도 따라온다. 칸 목록(`$checks`)은 파일 머리가 비워 둔다.
if (-not $NoVsCode) {
  if ($codeRuns -eq 'unmeasured') {
    Add-Check @{ Name = 'VS Code'; State = 'unmeasured'; Probe = 'code --version' }
    foreach ($x in $ExtPicks) {
      Add-Check @{ Name = $x.Label; State = 'unmeasured'; Probe = 'code --version'; Premise = 'VS Code' }
    }
  } else {
    # 확장 목록은 이 창의 `code` 로 읽고, VS Code 칸 자체는 새 터미널에서 `code` 가 서나까지 잰다(PAISetup #56).
    if ($hasCode) { Add-Check (New-NewShellRow 'VS Code' (Measure-NewShellCommand 'code' '--version' $psNow)) }
    else          { Add-Check @{ Name = 'VS Code'; Ok = $false } }
    foreach ($x in $ExtPicks) {
      if ($extListRc -ne 0) { Add-Check @{ Name = $x.Label; State = 'unmeasured'; Probe = 'code --list-extensions'; Why = (Format-ProbeWhy $extListRc $ExtListCap $extListLaunch) } }
      else                   { Add-Check @{ Name = $x.Label; Ok = ($hasCode -and ($extList -contains $x.Id)) } }
    }
  }
  # 고른 확장의 주소를 묻지 않고 여나 — 「VS Code 확장」 걸음이 더한 사용자 설정을 디스크에서 다시 읽는다. `code` 가 안 서는 판은 위 VS Code 칸이 든다.
  $uriConsentNow = @($ExtPicks | Where-Object { $_.OpenUri } | ForEach-Object { $_.Id })
  if ($uriConsentNow.Count -and $codeRuns -ne 'no') { Add-Check (Get-VsCodeUriConsentCheck (Get-VsCodeUserSettings) $uriConsentNow) }
}
# npm 으로 깐 CLI 는 「CLI」 걸음과 같은 자(npm 의 기록)로 잰다 — 띄우지 않고(PAISetup #30 ③) 기록은 한 번에 읽는다
#   (PAISetup #35 C). winget CLI 는 이름이 서나를 띄워 잰다. 섰으면 새 터미널에서 그 이름이 서나를 잰다(PAISetup #56) — 기록에
#   있거나 이 창에서 도는 것은 새 터미널에서 불린다는 말이 아니다. 자리표시인지 못 쟀으면 그 칸은 「못 쟀다」고 새 터미널에서도 안
#   띄운다 — 자리표시일 수 있는 것을 띄우면 16비트 창이 사람을 기다린다(`Measure-NpmNativeStub`).
$npmCheckPkgs = @($CliPicks | Where-Object { $_.Via -ne 'winget' } | ForEach-Object { $_.Pkg })
$npmCheckRecs = if ($npmCheckPkgs.Count) { Measure-NpmGlobal $npmCheckPkgs } else { @{} }
foreach ($c in $CliPicks) {
  $cliArg = if ($c.Arg) { $c.Arg } else { '--version' }
  if ($c.Via -ne 'winget') {
    $rec = $npmCheckRecs[$c.Pkg]
    $stub = if ($rec.State -eq 'yes') { Measure-NpmNativeStub $c } else { @{ State = 'no' } }
    if ($rec.State -eq 'unmeasured') { Add-Check @{ Name = $c.Label; State = 'unmeasured'; Probe = $rec.Probe; Why = $rec.Why } }
    elseif ($rec.State -ne 'yes')    { Add-Check @{ Name = $c.Label; Ok = $false } }
    elseif ($stub.State -eq 'unmeasured') { Add-Check @{ Name = $c.Label; State = 'unmeasured'; Probe = $stub.Probe; Why = $stub.Why } }
    elseif ($stub.State -eq 'yes')   { Add-Check @{ Name = "$($c.Label) (실제 실행 파일 없이 빈 껍데기만 있음 — $($c.NativeBin))"; Ok = $false } }
    elseif ($c.Module) {
      # 명령이 없는 꾸러미 — 저장소 밖의 스크립트가 `require` 로 푸나를 잰다. 못 풀리면 이 설치가 이을 자리(홈 배선)가 진 것이라 빨강이다
      $nr = Measure-NodeResolvable $c.Module
      $nrName = "$($c.Label) — 저장소 밖에서 require"
      if ($nr.State -eq 'unmeasured') { Add-Check @{ Name = $nrName; State = 'unmeasured'; Probe = $nr.Probe; Why = $nr.Why } }
      else                            { Add-Check @{ Name = $nrName; Ok = ($nr.State -eq 'yes') } }
    }
    else                             { Add-Check (New-NewShellRow $c.Label (Measure-NewShellCommand $c.Cmd $cliArg $psNow)) }
    continue
  }
  $cliRuns = Measure-Runs $c.Cmd $cliArg
  if ($cliRuns -eq 'unmeasured') { Add-Check @{ Name = $c.Label; State = 'unmeasured'; Probe = "$($c.Cmd) $cliArg" } }
  elseif ($cliRuns -ne 'yes')    { Add-Check @{ Name = $c.Label; Ok = $false } }
  else                           { Add-Check (New-NewShellRow $c.Label (Measure-NewShellCommand $c.Cmd $cliArg $psNow)) }
}
# 공용 프로그램(Node · Git · Python · gh) — 「프로그램」 걸음이 깔거나 있던 것으로 지나간 것이 새 터미널에서 서나(PAISetup #56 ④). 이 창은
#   보험 PATH 로 이름을 집어 「있음」으로 지나가지만, 훅은 새 창의 PATH 로 `python` 을 부르고 못 찾으면 조용히 안 돈다. VS Code 는 위
#   칸이 든다. 안 까는 판은 안 잰다(`Get-AppSkip`) · 이 창에서도 안 잡히면 「프로그램」 걸음이 이미 말했다.
foreach ($app in @($Apps | Where-Object { $_.Need -ne 'vscode' })) {
  if (Get-AppSkip $app) { continue }
  if (-not (Get-Command $app.Cmd -ErrorAction SilentlyContinue)) { continue }
  Add-Check (New-NewShellRow "$($app.Name) (새 터미널의 ``$($app.Cmd)``)" (Measure-NewShellCommand $app.Cmd $app.Arg $psNow))
}
# PowerShell 스크립트 실행 — 새 터미널의 실행 정책이 npm 의 `.ps1` 껍데기를 막나(PAISetup #56 · 「사용자 범위 명령 자리」가 올린다). Node 가
#   늘 서는 판이라 `npm` 자신의 껍데기가 늘 있어 늘 잰다.
if ($psNow.State -ne 'yes') { Add-Check @{ Name = 'PowerShell 스크립트 실행 (새 터미널)'; State = 'unmeasured'; Probe = $psNow.Probe; Why = $psNow.Why } }
else { Add-Check @{ Name = "PowerShell 스크립트 실행 (새 터미널 — $($psNow.Value) · $($psNow.Scope))"; Ok = (-not $psNow.Blocks); Advice = [bool]$psNow.Blocks } }
}  # 칸 문 「프로그램 · 확장 · CLI」
if (Test-StepOn 'assets') {  # 칸 문 「공용 자산」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# 나르는 자리 — 「공용 자산」 걸음의 자산. 재는 자는 위 `New-CountCheck` 하나다. 규범 · 룰 · 에이전트 · 스킬은 손의 `check` 가, 칸 없이
#   까는 스킬은 아래에서 이름마다 잰다.
# 임자는 지금 다시 묻는다(`Get-OwnedHome`) — 「공용 자산」 걸음의 답은 그때의 것이다. 맨바닥 판은 그때 저장소가 없어 동봉본을 깔았고,
#   그 뒤 「설정 저장소」 걸음이 받은 저장소의 배포가 같은 자리를 저장소 판으로 덮었다 — 그 답으로 견주면 멀쩡한 자리가 [X] 다.
$homeOwnersNow = (Get-OwnedHome $ownerBash $ownerFinder $configRepoUrls $configRepoRoot).Map
foreach ($a in $envAssets) {
  if (-not (Test-Path -LiteralPath $a.From)) { continue }
  $assetRel = $a.To.Substring($homeDir.Length).TrimStart('\')
  $owner = $homeOwnersNow[$assetRel]
  # 임자가 든 자리는 동봉본이 아니라 임자의 그 폴더와 견준다 — 거기 든 것은 설정 저장소의 최신판이라, 동봉본과 견주면 저쪽이 부품을
  #   걷은 날 멀쩡한 자리가 [X] 로 선다. 여분은 판정에 안 든다 — 저쪽 배포는 원본 이력이 걷은 파일만 걷고, 프록시 기록 같은 남의
  #   파일은 둔다(`deploy.ps1` 씨앗 칸).
  # ⚠ **원본은 그 저장소가 추적하는 파일이다** — 저장소의 그 폴더에도 git 이 무시하는 런타임 기록(`posco/pgpt-proxy/proxy.log`)이 살고, 홈의
  #   같은 이름 파일은 도는 프록시가 따로 덧쓴다. 작업 나무 전부와 견주면 그 한 파일로 판마다 [X] 다. git 이 답을 못 내면 못 잰 것이다.
  if ($owner) {
    $ownDir = Join-Path $owner $assetRel
    $tracked = $null
    $saveOut = [Console]::OutputEncoding
    try {
      [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
      try { $tracked = @(& git -C $ownDir -c core.quotepath=false ls-files 2>$null) } catch { $tracked = $null }
      if ($null -ne $tracked -and $LASTEXITCODE -ne 0) { $tracked = $null }
    } catch { $tracked = $null } finally { [Console]::OutputEncoding = $saveOut }
    if ($null -eq $tracked) {
      Add-Check @{ Name = "$($a.Name) (설정 저장소에서 관리 · $owner)"; State = 'unmeasured'; Probe = "git -C `"$ownDir`" ls-files"
                    Why = '추적 파일 목록을 내지 못해' }
      continue
    }
    $cmp = Compare-AssetTree $ownDir $a.To -ExtraOk -Only @($tracked | Where-Object { $_ } | ForEach-Object { $_.Replace('/', '\') })
    Add-Check (New-AssetRow "$($a.Name) (설정 저장소에서 관리 · 원본 파일 $($cmp.N)개$(if ($cmp.Say) { ' · ' + $cmp.Say }) · $owner)" $cmp.Ok $cmp.Bad $cmp.Unread)
    continue
  }
  # 장부로 맞추는 자리 — 원본의 파일이 바이트까지 섰나와, 장부에 든 우리 파일 가운데 원본에서 빠졌는데 놓은 그대로 남은 것이 없나를
  #   잰다. 여분(남의 파일)은 판정에 안 든다.
  if ($a.Ledger) {
    $cmp = Compare-AssetTree $a.From $a.To -ExtraOk
    $srcNames = Get-AssetFiles $a.From
    $lgr = Read-PlantLedger $ClaudePlantLedger
    $left = @(); $leftUnread = @()
    foreach ($r in @(Find-LedgerRows $lgr 'file' (ConvertTo-LedgerAt $a.To) 'assets' | Where-Object { -not $srcNames.ContainsKey($_.Name) })) {
      $p = Join-Path $a.To $r.Name
      if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { continue }
      try { if ((Get-FileHash -LiteralPath $p -Algorithm SHA256 -ErrorAction Stop).Hash -ceq $r.Value) { $left += $r.Name } }
      catch { $leftUnread += $p }
    }
    $say = @(@($cmp.Say) + @($(if ($left.Count) { "원본에서 빠진 설치 파일 $($left.Count)개: $((@($left | Select-Object -First 3)) -join ', ')" })) +
             @($(if ($leftUnread.Count) { "읽지 못함(원본에서 빠진 설치 파일) $($leftUnread.Count)개" })) +
             @($(if ($lgr.Why) { "설치 기록을 읽지 못함 — $($lgr.Why)" })) | Where-Object { $_ })
    Add-Check (New-AssetRow "$($a.Name) (원본 파일 $($cmp.N)개$(if ($say.Count) { ' · ' + ($say -join ' · ') }))" ($cmp.Ok -and -not $left.Count -and -not $lgr.Why -and -not $leftUnread.Count) `
                 ($cmp.Bad -or [bool]$left.Count -or [bool]$lgr.Why) (@($cmp.Unread) + @($leftUnread)))
    continue
  }
  Add-Check (New-CountCheck $a.Name $a.From $a.To)
}
}  # 칸 문 「공용 자산」
if (Test-StepOn 'tools') {  # 칸 문 「Claude 훅」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# ── Claude 훅 — **놓았다는 초록과 섰다는 것은 다른 명제다** ──────────────────────────
# 되읽어서 잰다 — 등록은 손이 놓고 「도구별 홈」 걸음이 그 줄을 찍었지만, 파일에 실제로 그 항목이 서 있나는 다른 물음이다.
#   설정 저장소의 훅(「설정 저장소」 걸음)이 개인 층에서 등록을 다시 놓았으면 그것까지 여기서 본다.
# ⚠ **놓는 조건 그대로 잰다** — Claude 를 골랐을 때만(결정 0102). 한쪽만 조건을 타면 안 고른 사람 자리에서 놓였는데 안 재지거나
#   그 반대가 된다.
# ⚠ **배선은 등록이 가리키는 폴더로 잰다** — 껍데기 머리말의 이벤트마다 우리 훅이 있고 그 훅이 가리키는 폴더에 그 껍데기가
#   있어야 선 것이다. 한 이벤트만 빠져도 그 갈래(오류로 끝난 꼴 · 첨부 쪽 따위)를 조용히 놓친다(`Get-ClaudeHookWiring`).
# 씨앗의 몸통 · 껍데기 줄은 씨앗을 잰다 — Claude 등록이 부르는 사본은 배선 줄이 재고, 이 줄들은 설정 저장소 씨앗이 그 부품을
#   실었나를 잰다(씨앗으로 만든 저장소는 제 훅 폴더로 개인 층을 채워 통째로 이기므로, 씨앗에 빠진 껍데기는 그 PC 에서 안 심긴다).
#   고칠 자리가 다르다(뽑기 선언 · 손).
# ⚠ **잴 껍데기 목록은 짐의 훅 폴더에서 짓는다 — 손으로 적지 않는다.** 등록 머리말(`events`)을 든 껍데기마다 한 벌이고, 씨앗 줄은 그
#   껍데기와 그것이 제 변수로 부르는 곁 파일(주석 밖 `"$<변수>/<이름>"`)이다 — 손(`tool-homes.py`)이 등록을 짓고 층에 싣는 것과 같은
#   자다(꼴은 표 `tool-homes.conf` 의 hook 꼴). 적어 둔 목록은 원본에 훅이 는 날 안 따라와, 심긴 훅이 끝 검증에 없다(PAISetup #47 ②).
#   껍데기를 하나도 못 찾으면 그것이 [X] 다 — 빈 목록을 초록으로 지나가지 않는다.
if ($hostClaude) {
  $gc = $null; $gcWhy = ''
  try { $gc = Get-Content -LiteralPath $homeCfg -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $gcWhy = '홈 설정을 읽지 못함' }
  $seedHooks = $ConfigSeedHooks
  $kitHooks = Join-Path $Kit 'hooks'
  $hookShells = @(Get-ChildItem -LiteralPath $kitHooks -Filter '*.sh' -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object {
      $hh = Get-HookHead $_.FullName
      if ($hh -and $hh.ContainsKey('events')) { @{ Shell = $_.Name; Path = $_.FullName; Var = $hh['var'] } } })
  if (-not $hookShells.Count) { Add-Check @{ Name = "Claude 훅 목록 (설치 패키지의 훅 폴더에 등록 정보가 있는 훅 스크립트가 없음 — $kitHooks)"; Ok = $false } }
  foreach ($w in $hookShells) {
    $label = "Claude 훅 $($w.Shell)"
    $seedFiles = @($w.Shell)
    if ($w.Var) {
      $reach = '"\$' + [regex]::Escape($w.Var) + '/([^"/]+)"'
      $shLines = @()
      try { $shLines = [IO.File]::ReadAllLines($w.Path) } catch { }
      foreach ($ln in $shLines) {
        if ($ln.TrimStart().StartsWith('#')) { continue }
        foreach ($rm in [regex]::Matches($ln, $reach)) { if ($seedFiles -notcontains $rm.Groups[1].Value) { $seedFiles += $rm.Groups[1].Value } }
      }
    }
    foreach ($f in $seedFiles) {
      $kind = if ($f -ceq $w.Shell) { '스크립트' } else { '보조 파일' }
      Add-Check @{ Name = "$label $kind (씨앗의 $f)"; Ok = (Test-Path -LiteralPath (Join-Path $seedHooks $f)) }
    }
    $wr = Get-ClaudeHookWiring $gc $w.Shell $w.Path
    $wrWhy = if ($gcWhy) { $gcWhy } else { $wr.Why }
    if ($wrWhy) {
      Add-Check @{ Name = "$label 배선 (홈 settings.json — $wrWhy)"; Ok = $false }
    } else {
      $miss = if ($wr.Missing.Count) { " — 빠진 이벤트 $($wr.Missing -join ' · ')" } else { '' }
      Add-Check @{ Name = "$label 배선 (홈 settings.json 의 $($wr.Events -join ' · ')$miss)"; Ok = ($wr.Missing.Count -eq 0) }
    }
    $bad = @($wr.BadMatcher) + @($(if ($wrWhy) { $wrWhy }))
    Add-Check @{ Name = ("$label matcher (이벤트마다 원본과 같음" + $(if ($bad.Count) { ' — ' + ($bad -join ' · ') } else { '' }) + ')')
                  Ok = ($bad.Count -eq 0) }
  }
}
}  # 칸 문 「Claude 훅」
if (Test-StepOn 'keys') {  # 칸 문 「워드의 PDF 안내」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# 워드의 PDF 변환 안내 — 「키와 값」 걸음이 읽은 판 목록 그대로 되읽는다. 워드가 없으면 줄이 없다.
$wordCheck = if ($Uninstalling) { $null } else { Get-WordPdfQuietCheck $WordVersions }   # 걷어내기는 그 값을 안 건드린다
if ($wordCheck) { Add-Check $wordCheck }
}  # 칸 문 「워드의 PDF 안내」
if (Test-StepOn 'home') {  # 칸 문 「Claude 홈 설정」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# WebFetch 검증 건너뛰기 — 사내에서만 잰다. 위 심는 칸의 「켰다」는 메모리의 객체를 고쳤다는 말이라 되읽는다.
if ($inside) {
  $skipSet = $false
  try { $skipSet = ((Get-Content -LiteralPath $homeCfg -Raw -Encoding UTF8 | ConvertFrom-Json).skipWebFetchPreflight -eq $true) } catch { }
  Add-Check @{ Name = 'WebFetch 검증 건너뛰기 (홈 settings.json 의 skipWebFetchPreflight · 사내)'; Ok = $skipSet }
}
# 기본 권한 모드 · 허용 규칙 · env 의 이름 — 「Claude 홈 설정」의 표(`$ClaudeHomePlants`)에서 이번에 심을 것을 되읽는다. 허용 줄이 아닌 것은
#   서 있으면 [O] 다 — 사람이 정한 값은 그 사람의 기본값이라 안 덮고, 줄에 그 값을 적는다. `Env` 줄은 `env` 칸에서 읽고, 그 이름이 없어도 사람이
#   둔 `Yield` 키가 다른 값으로 서 있으면 [O] 다(그 키를 이기지 않으려고 안 심었다).
$planCfg = $null
try { $planCfg = Get-Content -LiteralPath $homeCfg -Raw -Encoding UTF8 | ConvertFrom-Json } catch { }
$planPerm = $null; $planEnv = $null
if ($planCfg -and $planCfg.PSObject.Properties['permissions']) { $planPerm = $planCfg.permissions }
if ($planCfg -and $planCfg.PSObject.Properties['env']) { $planEnv = $planCfg.env }
foreach ($p in @($ClaudeHomePlants | Where-Object { $_.Want })) {
  $box  = if ($p.Env) { $planEnv } else { $planPerm }
  $slot = if ($p.Env) { "env.$($p.Key)" } else { "permissions.$($p.Key)" }
  $pv = $null
  if ($box -and $box.PSObject.Properties[$p.Key]) { $pv = $box.($p.Key) }
  if ($p.Key -ceq 'allow') {
    Add-Check @{ Name = "$($p.Label) (홈 settings.json 의 permissions.allow 에 $($p.Value))"; Ok = (@($pv) -ccontains $p.Value) }
  } elseif ($null -eq $pv -and $p.Yield -and $planCfg -and $planCfg.PSObject.Properties[$p.Yield] -and -not (Test-SameText ([string]$planCfg.($p.Yield)) $p.Value)) {
    Add-Check @{ Name = "$($p.Label) (홈 settings.json 의 $($p.Yield) = $($planCfg.($p.Yield)) · 사용자가 정한 키라 $slot 를 설정하지 않음)"; Ok = $true }
  } else {
    $pvShow = if ($null -eq $pv) { '없음' } elseif ($pv -ceq $p.Value) { $pv } else { "$pv · 사용자가 정한 값이라 덮어쓰지 않음" }
    Add-Check @{ Name = "$($p.Label) (홈 settings.json 의 $slot = $pvShow)"; Ok = ($null -ne $pv) }
  }
}
}  # 칸 문 「Claude 홈 설정」
if (Test-StepOn 'tools') {  # 칸 문 「묻지 않고 돌기」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# 묻지 않고 돌기 — 「도구별 홈」의 표(`$ToolAutoRun`)에서 이번에 심을 것을 파일에서 되읽는다.
foreach ($r in @($ToolAutoRun | Where-Object { $_.Want })) { Add-Check (Get-ToolAutoRunCheck $r) }
}  # 칸 문 「묻지 않고 돌기」
# 장부와 실물 — 장부에 든 우리 값이 자리마다 그대로 섰나를 디스크에서 다시 읽어 잰다(PAISetup #44 가-1 · `Get-PlantLedgerChecks`). 어긋나면
#   쓰기가 안 닿았거나 다른 손이 고친 것이다 — 그 칸은 자리와 이름만 대고 값(비밀일 수 있다)은 안 찍는다.
Add-Check @(Get-PlantLedgerChecks (Read-PlantLedger $ClaudePlantLedger) $userEnv $homeCfg)
if (Test-StepOn 'keys') {  # 칸 문 「맡기기 값」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# agy 묶음 — 맡기기(모델 값). 심는 조건 그대로 잰다(위 `$wantAgyDelegate` 곁말). agy 설정 둘은 손의 `check` 가 잰다.
# ⚠ 맡기기 모델 표를 못 읽은 판은 [X] 다 — 견줄 값이 비어 그대로 재면 빈 목록이 [O] 로 찍힌다.
if ($wantAgyDelegate) {
  Add-Check @{ Name = $(if ($ModelTable.Why) { 'agy 모델 (위임 모델 표를 읽지 못함)' } else { "agy 모델 ($($AgyModelVars.Keys -join ' · '))" })
                Ok = ((-not $ModelTable.Why) -and
                      @($AgyModelVars.Keys | Where-Object { $userEnv[$_] -ne $AgyModelVars[$_] }).Count -eq 0) }
}
# Codex · Copilot 맡기기의 자리 값 — 이 자리 값과 글자까지 같은가(`$CcBgVars` — 맡기기 모델 표가 Codex 모델을 주면 그것도).
if ($wantCcBg) {
  Add-Check @{ Name = "Codex · Copilot 위임 값 ($($CcBgVars.Keys -join ' · '))"
                Ok = (@($CcBgVars.Keys | Where-Object { $userEnv[$_] -ne $CcBgVars[$_] }).Count -eq 0) }
}
}  # 칸 문 「맡기기 값」
if (Test-StepOn 'tools') {  # 칸 문 「도구 훅」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# Codex 훅 — 부품(설정 저장소 씨앗) · config.toml 배선 · Codex 가 읽은 신뢰. Codex 를 골랐을 때만 잰다.
if ($PickKeys -contains 'codex') {
  $codexHookText = ''
  if (Test-Path -LiteralPath $CodexCfg) {
    try { $codexHookText = Get-Content -LiteralPath $CodexCfg -Raw -Encoding UTF8 } catch { $codexHookText = '' }
  }
  # 무엇을 거나는 씨앗의 예시(`codex-hooks.example.toml`)가 든다 — 여기 이름을 적지 않고 예시의 명령(`command = "… hooks/<파일> [<판>]"`)에서
  #   짓는다. 부품은 그 명령이 부르는 파일과 병합기 · 신뢰 도우미 · 예시 자신이고, 배선은 그 명령 글이 config.toml 에 다 섰나다. 예시를
  #   못 읽거나 명령이 하나도 안 잡히면 두 줄 다 [X] 다.
  $codexEx = Join-Path $ConfigSeedHome 'codex-hooks.example.toml'
  $codexExText = ''
  try { $codexExText = [IO.File]::ReadAllText($codexEx) } catch { $codexExText = '' }
  $codexExCmds = @([regex]::Matches($codexExText, '(?m)^\s*\{[^\r\n]*?\bcommand\s*=\s*"[^"\r\n]*?/\.claude/hooks/([^"\s/]+)((?: [^"\s]+)*)"') |
                   ForEach-Object { @{ File = $_.Groups[1].Value; Said = ($_.Groups[1].Value + $_.Groups[2].Value) } })
  $codexHookParts = @(@($codexExCmds | ForEach-Object { $_.File } | Select-Object -Unique) + @('codex-hook-install.py', 'codex-hook-trust.py') |
                      ForEach-Object { Join-Path $ConfigSeedHooks $_ }) + @($codexEx)
  $codexPartsGone = @($codexHookParts | Where-Object { -not (Test-Path -LiteralPath $_) } | ForEach-Object { Split-Path $_ -Leaf })
  Add-Check @{ Name = ("Codex 훅 부품 (예시가 부르는 $(@($codexExCmds | ForEach-Object { $_.File } | Select-Object -Unique).Count) 개 · 병합 도구 · 신뢰 등록 도구 · 예시" +
                       $(if ($codexPartsGone.Count) { ' — 없는 것 ' + ($codexPartsGone -join ' · ') } else { '' }) + ')')
                Ok = ($codexExCmds.Count -gt 0 -and $codexPartsGone.Count -eq 0) }
  $codexUnwired = @($codexExCmds | Where-Object { -not $codexHookText.Contains($_.Said) } | ForEach-Object { $_.Said })
  Add-Check @{ Name = ("Codex 훅 배선 (예시의 명령 $($codexExCmds.Count) 개가 config.toml 에" + $(if ($codexUnwired.Count) { ' — 빠진 것 ' + ($codexUnwired -join ' · ') } else { '' }) + ')')
                Ok = ($codexExCmds.Count -gt 0 -and $codexUnwired.Count -eq 0) }
  # 신뢰 — 설정의 글자가 아니라 **Codex 가 읽은 상태**를 잰다(claude-config 결정 0106). 배선이 다 서도 신뢰가 없으면
  #   `codex exec` 가 그 훅을 말없이 건너뛴다 — 글자만 보면 그 판이 [O] 로 지나간다. 분모는 예시가 싣는 우리 훅 수다.
  # ⚠ **못 잰 것은 [?] 가 아니라 [X] 다** — Codex 에 못 물었으면 훅이 도는지 모른다. 그 줄이 까닭과 손으로 신뢰하는 길을 댄다.
  # 사람이 끈 우리 훅은 그 사람의 뜻이라 모자람으로 안 센다 — 줄에 따로 적는다.
  $codexTrustPlant = Join-Path $ConfigSeedHooks 'codex-hook-trust.py'
  $codexTrustExample = $codexEx
  if ((Test-Path -LiteralPath $codexTrustPlant) -and (Test-Path -LiteralPath $codexTrustExample)) {
    $ctLog = [IO.Path]::GetTempFileName()
    try {
      $ctRc = Invoke-Logged 'python' @('-X', 'utf8', $codexTrustPlant, 'status', '--example', $codexTrustExample) $ctLog -Quiet
      $ctOut = @(Get-Content -LiteralPath $ctLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
    } finally { Remove-Item -LiteralPath $ctLog -ErrorAction SilentlyContinue }
    $ctVal = @{}
    foreach ($ln in $ctOut) { if ($ln -match '^(EXPECTED|WIRED|TRUSTED|NONE_LISTED|UNMEASURED|ERROR)=(.*)$') { $ctVal[$Matches[1]] = $Matches[2] } }
    $ctOff = @($ctOut | Where-Object { $_ -like 'HOOK=*' -and $_ -like '*|disabled' }).Count
    if ($ctRc -ne 0 -or -not $ctVal.ContainsKey('EXPECTED') -or -not $ctVal.ContainsKey('TRUSTED')) {
      $ctWhy = if ($ctVal['UNMEASURED']) { $ctVal['UNMEASURED'] } elseif ($ctVal['ERROR']) { $ctVal['ERROR'] } else { "종료 코드 $ctRc" }
      Add-Check @{ Name = "Codex 훅 신뢰 (확인하지 못함 — $ctWhy · Codex 를 열어 새 훅을 한 번 신뢰해 주세요)"; Ok = $false }
    } else {
      $ctExp = [int]$ctVal['EXPECTED']; $ctWired = [int]$ctVal['WIRED']; $ctTrusted = [int]$ctVal['TRUSTED']
      $ctNote = @()
      if ($ctOff) { $ctNote += "사용자가 끈 훅 $ctOff" }
      if ($ctVal['NONE_LISTED']) { $ctNote += "Codex 가 불러오지 않음: $($ctVal['NONE_LISTED'])" }
      Add-Check @{ Name = "Codex 훅 신뢰 (Codex 가 읽은 상태 — 등록 $ctWired/$ctExp · 신뢰 $ctTrusted/$ctExp$(if ($ctNote.Count) { ' · ' + ($ctNote -join ' · ') }))"
                    Ok = ($ctExp -gt 0 -and $ctWired -eq $ctExp -and ($ctTrusted + $ctOff) -eq $ctExp) }
    }
  }
}
# 칸 없이 까는 스킬 — 제작자 칸에 안 든 도구의 홈만 잰다(칸에 든 홈은 손의 `check` 가 잰다). 까는 칸과 같은 목록
#   (`Get-FreeSkillNames`)으로 잰다 — 따로 지으면 까는 것과 재는 것이 갈린다. 스킬마다 짐의 그 스킬과 파일 묶음 · 바이트가 같은가를
#   잰다(거울 — `Compare-AssetTree`) — SKILL.md 가 있나만 보면 짐에서 빠진 파일이 남은 판이 초록이다.
foreach ($t in $FreeSkillHomes.Keys) {
  $fh = $FreeSkillHomes[$t]
  $freeWant = @(Get-FreeSkillNames $t)
  if ($fh.Box -or $fh.Hold -or -not $freeWant.Count) { continue }
  if (-not $fh.Place) { Add-Check @{ Name = "기본 설치 스킬 — $($fh.Label) (설치 위치 표에 항목 없음)"; Ok = $false }; continue }
  $freeUnread = @(); $freeUnreadSay = @()
  $freeBad = @(foreach ($n in $freeWant) {
    $cmp = Compare-AssetTree (Join-Path $KitSkills $n) (Join-Path $fh.Place.Skills $n)
    if ($cmp.Bad) { "$n($($cmp.Say))" }
    elseif ($cmp.Unread.Count) { $freeUnread += @($cmp.Unread); $freeUnreadSay += "$n($($cmp.Say))" }
  })
  Add-Check (New-AssetRow "기본 설치 스킬 — $($fh.Label) ($($freeWant -join ' · ')$(if ($freeBad.Count) { ' · 불일치: ' + ($freeBad -join ' · ') })$(if ($freeUnreadSay.Count) { ' · ' + ($freeUnreadSay -join ' · ') }))" `
               ($freeBad.Count -eq 0 -and -not $freeUnread.Count) ($freeBad.Count -gt 0) $freeUnread)
}
# agy — 훅 셋이 우리 어댑터로 걸렸나 (결정 0099 · 컨텍스트 알림은 claude-config #173)
if ($hostAgy) {
  $agyHooksNow = $null
  try { $agyHooksNow = Get-Content -LiteralPath (Join-Path $env:USERPROFILE '.gemini\config\hooks.json') -Raw -Encoding UTF8 | ConvertFrom-Json } catch { }
  $agyWired = @('paisetup-drm-guide', 'paisetup-utf8-bom', 'paisetup-context-alert' | Where-Object {
    $agyHooksNow -and $agyHooksNow.$_ -and (($agyHooksNow.$_ | ConvertTo-Json -Depth 8 -Compress) -match 'agy-hooks\.py')
  })
  # ⚠ **이름이 있다고 선 것이 아니다** — 명령의 따옴표 하나로 훅이 다 지는데 이름은 그대로 있다(claude-config #126). 그래서
  #   agy 가 돌리는 꼴 그대로 한 번씩 돌린다: cmd.exe 에 Go 식 인자(명령을 큰따옴표로 싸고 안의 큰따옴표는 `\"`)로 넘기고,
  #   일하는 자리는 hooks.json 의 폴더다. 아무 일 없는 입력(없는 파일)을 줘 0 으로 끝나나만 본다.
  $agyRan = @()
  if ($agyWired.Count -eq 3) {
    foreach ($probe in @(
        @{ Name = 'paisetup-drm-guide'; Ev = 'PreToolUse'
           In = '{"toolCall":{"name":"view_file","args":{"AbsolutePath":"C:/paisetup-probe/none.txt"}}}' }
        @{ Name = 'paisetup-utf8-bom'; Ev = 'PostToolUse'
           In = '{"toolCall":{"name":"write_to_file","args":{"TargetFile":"C:/paisetup-probe/none.txt"}}}' }
        # PreInvocation 은 matcher 없는 납작한 꼴이다(항목 바로 아래 명령) — agy 문서 · claude-config #173
        @{ Name = 'paisetup-context-alert'; Ev = 'PreInvocation'; Flat = $true
           In = '{"invocationNum":1,"conversationId":"paisetup-probe","transcriptPath":"C:/paisetup-probe/none.jsonl"}' })) {
      try {
        $psi = New-Object Diagnostics.ProcessStartInfo
        $psi.FileName = 'cmd.exe'
        $entry = @($agyHooksNow.($probe.Name).($probe.Ev))[0]
        $cmd = if ($probe.Flat) { [string]$entry.command } else { [string]$entry.hooks[0].command }
        $psi.Arguments = '/c "' + ($cmd -replace '"', '\"') + '"'
        $psi.WorkingDirectory = Join-Path $env:USERPROFILE '.gemini\config'
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
        $pr = [Diagnostics.Process]::Start($psi)
        $pr.StandardInput.Write($probe.In); $pr.StandardInput.Close()
        $null = $pr.StandardOutput.ReadToEnd(); $null = $pr.StandardError.ReadToEnd()
        if ($pr.WaitForExit(20000) -and $pr.ExitCode -eq 0) { $agyRan += $probe.Name }
      } catch { }
    }
  }
  Add-Check @{ Name = 'agy 훅 배선 (~/.gemini/config/hooks.json 의 PreToolUse · PostToolUse · PreInvocation · agy 와 같은 방식으로 실행해 확인)'
                Ok = ($agyWired.Count -eq 3 -and $agyRan.Count -eq 3) }
}
# Copilot 묶음 — 훅 · 스킬 설명 한도. 심는 조건 그대로(고른 판만) 잰다.
# 훅 — 이벤트마다 우리 항목(인자에 `copilot-hooks.py` 가 선 것)이 꼭 하나고, 그 등록이 부르는 해석기와 어댑터가 디스크에 있나. 등록은
#   `cmd.exe` 가 둘 다 있을 때만 띄우고 진 끝도 0 으로 바꿔(어댑터 머리말 「재다 져도 막지 않는다」) 빠진 것은 훅이 말없이 안 돈 채로
#   남는다 — 그래서 돌려 보지 않고 경로를 잰다. 이벤트 셋은 어댑터의 배선 표(`EVENTS`)와 짝이다. 부품 줄은 어댑터가 곁에서 불러 쓰는
#   파일이고, 목록은 어댑터 머리의 파일 이름 줄(`<이름> = '<파일>.py'`)에서 짓는다 — 몸통 하나가 빠지면 그 판정만 말없이 진다.
if ($PickKeys -contains 'copilot') {
  $cpEvents = @('preToolUse', 'postToolUse', 'userPromptSubmitted')
  $cpNow = $null; $cpWhy = ''
  try { $cpNow = Get-Content -LiteralPath $CopilotCfg -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $cpWhy = 'settings.json 을 읽지 못함' }
  if (-not $cpWhy -and -not $cpNow) { $cpWhy = 'settings.json 이 비었음' }
  $cpBad = @()
  if (-not $cpWhy) {
    foreach ($ev in $cpEvents) {
      $cpOurs = @(if ($cpNow.PSObject.Properties['hooks'] -and $cpNow.hooks.PSObject.Properties[$ev]) {
        @($cpNow.hooks.$ev) | Where-Object { @(@($_.args) | Where-Object { ([string]$_ -split '[\\/]')[-1] -ieq 'copilot-hooks.py' }).Count } })
      if ($cpOurs.Count -ne 1) { $cpBad += "$ev 의 우리 항목 $($cpOurs.Count)개"; continue }
      $cpArgs = @(@($cpOurs[0].args) | ForEach-Object { [string]$_ })
      $cpX = [array]::IndexOf($cpArgs, '-X')
      $cpPy = if ($cpX -gt 0) { $cpArgs[$cpX - 1] } else { '' }
      $cpSc = @($cpArgs | Where-Object { ($_ -split '[\\/]')[-1] -ieq 'copilot-hooks.py' }) | Select-Object -Last 1
      if (-not $cpPy -or -not (Test-Path -LiteralPath $cpPy -PathType Leaf)) { $cpBad += "$ev 의 해석기가 없음($cpPy)" }
      if (-not (Test-Path -LiteralPath $cpSc -PathType Leaf)) { $cpBad += "$ev 의 어댑터가 없음($cpSc)" }
    }
  }
  $cpSay = if ($cpWhy) { $cpWhy } elseif ($cpBad.Count) { $cpBad -join ' · ' } else { '' }
  # 「도구별 홈」이 python 을 못 재 등록을 안 한 판은 [?] 다 — 브라우저 MCP 칸과 같은 자다
  if ($copilotHookPython -eq 'unmeasured') { Add-Check @{ Name = 'Copilot 훅 배선'; State = 'unmeasured'; Probe = 'python --version' } }
  else { Add-Check @{ Name = "Copilot 훅 배선 ($CopilotCfg 의 $($cpEvents -join ' · ')$(if ($cpSay) { ' — ' + $cpSay }))"; Ok = (-not $cpSay) } }
  $cpParts = @()
  try {
    $cpParts = @([regex]::Matches([IO.File]::ReadAllText($copilotHookPlant), "(?m)^[A-Z_]+\s*=\s*'([^'\s]+\.py)'") |
                 ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ -ne 'copilot-hooks.py' } | Select-Object -Unique)
  } catch { }
  $cpGone = @(@('copilot-hooks.py') + $cpParts | Where-Object { -not (Test-Path -LiteralPath (Join-Path $ConfigSeedHooks $_) -PathType Leaf) })
  Add-Check @{ Name = ("Copilot 훅 부품 (씨앗의 어댑터 · 어댑터가 부르는 파일 $($cpParts.Count) 개" + $(if ($cpGone.Count) { ' — 없는 것 ' + ($cpGone -join ' · ') } else { '' }) + ')')
                Ok = ($cpParts.Count -gt 0 -and -not $cpGone.Count) }
  # 스킬 설명 한도 — 사람이 둔 다른 값도 선 것이다(그 값은 안 덮는다). 장부의 우리 값 그대로인가는 위 장부 칸이 잰다.
  $cpBudget = [string]$userEnv['SKILL_CHAR_BUDGET']
  $cpBudgetWant = if ($CopilotSkillBudget) { [string]$CopilotSkillBudget['SKILL_CHAR_BUDGET'] } else { '' }
  $cpBudgetSay = if (-not $cpBudget) { '없음' } elseif ($cpBudget -ceq $cpBudgetWant) { $cpBudget } else { "$cpBudget · 사용자가 정한 값이라 덮어쓰지 않음" }
  Add-Check @{ Name = "Copilot 스킬 설명 한도 (사용자 환경 SKILL_CHAR_BUDGET = $cpBudgetSay)"; Ok = [bool]$cpBudget }
}
}  # 칸 문 「도구 훅」
if (-not $Only) {  # 칸 문 「고른 도구 값」 — 설치 전체에서만 잰다 · 걷어내기는 끝에 이 값들을 걷는다
# 고른 도구 값 · 고른 제품 값 — 손 · 설정 저장소의 배포 · 세션 훅이 읽는다(결정 0102 · 0107 · 0112)
Add-Check @{ Name = "제작자 칸 도구 값 (PAISETUP_PERSONAL = $PersonalValue)"
              Ok = ([Environment]::GetEnvironmentVariable('PAISETUP_PERSONAL', 'User') -eq $PersonalValue) }
Add-Check @{ Name = "선택한 제품 값 (PAISETUP_PICK = $PickValue)"
              Ok = ([Environment]::GetEnvironmentVariable('PAISETUP_PICK', 'User') -eq $PickValue) }
# 자리 값 — 맡기는 세션이 맡기기 모델 표의 자리 줄을 고른다(결정 0123)
Add-Check @{ Name = "네트워크 환경 값 (PAISETUP_SITE = $ModelSite)"
              Ok = ([Environment]::GetEnvironmentVariable('PAISETUP_SITE', 'User') -eq $ModelSite) }
}  # 칸 문 「고른 도구 값」
if (Test-StepOn 'repo') {  # 칸 문 「작업 폴더 값」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# 작업 폴더 값 — 보고 창의 여는 손 · 맡긴 일을 띄우는 손이 작업 폴더를 이 값으로 안다. 바라는 값은 「설정 저장소」 걸음이 정한 작업 폴더다
#   (`Set-WorkDirVar`) — 그 걸음이 작업 폴더를 정하기 전에 멎었으면(`$script:WorkDir` 가 없다) 무엇이어야 하는지 몰라 진 칸이다.
$workNow = [Environment]::GetEnvironmentVariable($WorkDirVar, 'User')
if ($null -eq $script:WorkDir) {
  Add-Check @{ Name = "작업 폴더 값 ($WorkDirVar — 「$(Get-StepTitle 'repo')」 단계가 중단되어 정하지 못함)"; Ok = $false }
} elseif ($script:WorkDir) {
  Add-Check @{ Name = "작업 폴더 값 ($WorkDirVar = $($script:WorkDir))"
               Ok = ($workNow -eq $script:WorkDir -and (Test-Path -LiteralPath $script:WorkDir -PathType Container)) }
} elseif ($workNow -eq (Join-Path $configRepoRoot $WorkDirName)) {
  Add-Check @{ Name = "작업 폴더 값 ($WorkDirVar — 작업 폴더를 만들지 않았는데 남은 값을 지우지 못함: $workNow)"; Ok = $false }
} else {
  Add-Check @{ Name = "작업 폴더 값 ($WorkDirVar — 작업 폴더를 만들지 않아 $(if ($workNow) { "설치기가 넣지 않은 값을 그대로 둠: $workNow" } else { '비워 둠' }))"; Ok = $true }
}
}  # 칸 문 「작업 폴더 값」
if (Test-StepOn 'tools') {  # 칸 문 「규범 · 브라우저 MCP」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# 규범 · 룰 · 에이전트 · 스킬 — 손의 `check` 한 번(claude-config 결정 0112). 「설정 저장소」 걸음의 배포가 개인 층을 채웠으면 그 층의
#   손이 잰다. 부르는 조건은 「도구별 홈」의 부름과 같다(`$toolHomesOn`).
if ($toolHomesOn) { Add-Check (Get-ToolHomesCheck $toolHomesHand) }
# 브라우저 MCP — 어댑터의 `check` 한 번(claude-config 결정 0149). 고른 도구가 표(`$BrowserMcpHosts`)에 없으면 칸을 안 세운다 —
#   안 쓰기로 한 것을 [X] 로 찍지 않는다. python 이 안 서면 「도구별 홈」이 이미 빨강으로 셌고, 못 쟀으면 [?] 다. 개발 도구를 꺼
#   브라우저를 안 받아 안 단 판(`$browserMcpSkipped`)도 칸을 안 세운다 — 안 깔기로 한 것이다.
if ($browserMcpOn.Count -and $browserMcpPython -eq 'yes' -and -not $browserMcpSkipped) {
  Add-Check (Get-BrowserMcpCheck $browserMcpPlant $browserMcpOn $browserMcpOff)
} elseif ($browserMcpOn.Count -and $browserMcpPython -eq 'unmeasured') {
  Add-Check @{ Name = '브라우저 MCP'; State = 'unmeasured'; Probe = 'python --version' }
}
}  # 칸 문 「규범 · 브라우저 MCP」
# 게이트웨이 값은 쓰기로 한 자리에서만 「있나」를 잰다 — 안 쓰기로 한 것을 [X] 로 찍으면 멀쩡한 사외 PC 가 매번 빨갛게
#   보고되고, 빨강이 흔해지면 진짜 빨강이 안 보인다.
# ⚠ **키는 `#config-repo` 가 있어도 여기서 잰다** — 심는 자가 이 파일 하나라 재는 자도 하나다. 저쪽에 맡기면 저장소에 설치
#   몸통이 없을 때 키가 안 심긴 채 초록으로 끝난다.
if (Test-StepOn 'keys', 'site') {  # 칸 문 「게이트웨이 값 · 회사 연결」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
if ($useGateway) {
  foreach ($v in $Vars) {
    if (-not $v.Gateway) { continue }
    Add-Check @{ Name = $v.Name; Ok = [bool]$userEnv[$v.Name] }
  }
  # 안 세우는 도구의 이름은 「회사 키 사본이 없나」를 잰다 — 걷는 자(`Remove-CompanyKeyCopy`)와 같은 자(`Test-CompanyKey`)로 묻는다.
  #   사람이 그 이름에 둔 제 키는 [O] 다. 그 도구의 설정 파일 쪽은 아래 「안 세우는 도구」 칸이 잰다.
  foreach ($k in $KeyAliases) {
    if (-not $wantNeed[$k.Need]) {
      Add-Check @{ Name = "$($k.Name) — 회사 키 사본 없음 ($OffLinkWhy)"; Ok = (-not (Test-CompanyKey ([string]$userEnv[$k.Name]))) }
      continue
    }
    Add-Check @{ Name = $k.Name; Ok = [bool]$userEnv[$k.Name] }
  }
  if ($wantCodex) {
    # 틀의 자리가 서 있나 — 「Codex · 안티그래비티 설정」 칸의 병합기(`$CodexCfgMerge`)를 판정만 하는 꼴로 부른다. 병합기가 졌거나 python 이 없는 것은 [X] 다 —
    #   `python --version` 을 못 잰 것(넘김 · 못 띄움 · 이름은 서는데 0 아닌 끝)만 [?] 다(결정 0141 · 0151).
    $cmWhy = '파일 없음'
    $cmOk = $false
    $cmPython = if ((Test-Path -LiteralPath $CodexCfg) -and (Test-Path -LiteralPath $CodexCfgMerge)) { Measure-Runs 'python' '--version' } else { '' }
    if (-not (Test-Path -LiteralPath $CodexCfg)) {
      # 위 「파일이 없다」 그대로
    } elseif ($cmPython -ne 'yes') {
      $cmWhy = '확인하지 못함 — 템플릿 병합 도구나 python 이 실행되지 않음'
    } else {
      $cmLog = [IO.Path]::GetTempFileName()
      $cmRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $CodexCfg, '--template', (Join-Path $Here $codexTpl), '--check') $cmLog -Quiet
      $cmOut = @(Get-Content -LiteralPath $cmLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      Remove-Item -LiteralPath $cmLog -ErrorAction SilentlyContinue
      $cmOk = ($cmRc -eq 0 -and $cmOut -contains 'CHANGED=0')
      $cmWhy = if ($cmOk) { '템플릿 항목이 모두 템플릿 값과 같음' }
               elseif ($cmRc -eq 0) { '템플릿과 다른 항목 — ' + (@($cmOut | Where-Object { $_ -like 'SET=*' } | ForEach-Object { $_.Substring('SET='.Length) }) -join ' · ') }
               else { '확인하지 못함 — ' + (@($cmOut | Where-Object { $_ -like 'ERROR=*' }) + @("종료 코드 $cmRc") | Select-Object -First 1) }
    }
    if ($cmPython -eq 'unmeasured') { Add-Check @{ Name = 'Codex config.toml'; State = 'unmeasured'; Probe = 'python --version' } }
    else                            { Add-Check @{ Name = "Codex config.toml ($cmWhy)"; Ok = $cmOk } }
  }
  if ($wantAgy)    { Add-Check @{ Name = '안티그래비티 settings.json'; Ok = (Test-Path -LiteralPath $AgyCfg) } }
  # ⚠ **프록시는 「떠 있나」와 「문을 여나」를 따로 잰다** — 떠 있는 것만 보면 보정이 안 도는 판이 초록이 된다. 문은 assistant 로
  #   끝나는 본문을 프록시 너머로 보내 200 이 오는가로 잰다 — 이 게이트웨이가 Opus 5 에서 그 본문을 400 으로 거절하는 것이 프록시가
  #   있는 까닭이라(결정 0041), 짧은 답이 오나가 아니라 그 400 이 사라졌나를 묻는다. 모델 이름은 그 결함의 이름이다. 429(한도)는
  #   게이트웨이가 prefill 을 판정하기 전에 돌려보낸 것이라 [?] 다.
  # 떠 있나는 판까지 견준다 — 떴나만 보면 옛 판이 그 포트를 쥔 PC 가 초록이 된다. 견줄 판은 실행 폴더의 파일이다(감시 작업이 다음에
  #   띄울 것).
  if ($wantProxy -and $proxyHealthUrl) {
    $h = Get-ProxyHealth $proxyHealthUrl
    $hName = '로컬 프록시 (/health)'
    $hOk = [bool]$h
    if ($h) {
      $hVer = [string]$h.version
      $runDisk = $null
      try { $runDisk = Get-ProxyVer (Get-Content -LiteralPath (Join-Path (Join-Path $env:LOCALAPPDATA $ProxyDirName) $ProxyFile) -Raw -Encoding UTF8) } catch { }
      if ($runDisk) {
        $hName = "로컬 프록시 (/health · 실행 중인 버전 v$hVer · 실행 폴더 v$($runDisk[0]).$($runDisk[1]))"
        $hOk = Test-ProxyVerAtLeast (ConvertFrom-ProxyHealthVer $hVer) $runDisk
      } else {
        $hName = "로컬 프록시 (/health · v$hVer)"
      }
    }
    Add-Check @{ Name = $hName; Ok = $hOk }
    $door = 0
    if ($h -and $userEnv['ANTHROPIC_AUTH_TOKEN']) {
      $door = Test-PrefillDoor $userEnv['ANTHROPIC_BASE_URL'] $userEnv['ANTHROPIC_AUTH_TOKEN'] 'claude-opus-5'
    }
    if ($door -eq 429) {
      Add-Check @{ Name = 'Opus 5 문 — prefill 본문이 프록시 너머로 200'; State = 'unmeasured'; Probe = 'POST /v1/messages (prefill 본문)'
                    Why = 'API 사용 한도에 걸려 429 를 받아' }
    } else {
      Add-Check @{ Name = "Opus 5 문 — prefill 본문이 프록시 너머로 200 (응답: $door$(if ($door -ge 500) { " — 상위 서버가 연결을 끊음 · prefill 문제 아님" }))"; Ok = ($door -eq 200) }
    }

    # ⚠ **프록시 프로세스는 하나여야 하고 껍데기가 아니어야 한다**(PAISetup #21) — 런처(WindowsApps\pythonw.exe)가 박히면 부모-자식
    #   두 프로세스가 뜨고, 자식이 죽어도 껍데기가 남아 와치독이 눈먼다.
    $proxyProcs = @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -like "*$ProxyFile*" })
    $singleProc = ($proxyProcs.Count -eq 1)
    $notShell = $false
    if ($singleProc) {
      $procPath = $proxyProcs[0].ExecutablePath
      $notShell = (-not [string]::IsNullOrEmpty($procPath)) -and ($procPath -notlike '*\Microsoft\WindowsApps\*')
    }
    Add-Check @{ Name = "로컬 프록시 단일 프로세스 (중복 실행 없음 — $($proxyProcs.Count)개)"; Ok = ($singleProc -and $notShell) }

    $taskArgs = (Get-ScheduledTask -TaskName $ProxyTaskName -ErrorAction SilentlyContinue).Actions | Select-Object -ExpandProperty Arguments
    $taskOk = ($taskArgs -and ($taskArgs -notlike '*WindowsApps\pythonw.exe*'))
    Add-Check @{ Name = "와치독 감시 등록 (실행형 인터프리터 경로)"; Ok = [bool]$taskOk }
  }
} else {
  Write-Host '  (게이트웨이 사용 안 함 — 구독 계정 로그인으로 사용)'
  # ⚠ **안 쓰기로 한 자리에서는 「없나」를 잰다** — 안 재면 사내에서 한 번 깐 기계에 남은 값이 검증을 지나가고, 화면은 전부 [O]
  #   인데 CLI 는 닿지 않는 루프백으로 나간다(「사외로 간 자리의 사내 잔재」 칸).
  foreach ($v in $Vars) {
    if (-not $v.Gateway) { continue }
    Add-Check @{ Name = "$($v.Name) 없음 (사외)"; Ok = (-not $userEnv[$v.Name]) }
  }
  # ⚠ **표 밖의 프록시 주소도 잰다** — 「값 파일이 든 나머지 이름」 · 「사외로 간 자리의 사내 잔재」 칸이 표가 아니라 값에서
  #   파생해 거르므로, 여기서 표만 보면 걷기가 져도 [O] 로 끝난다.
  # 묻는 것은 「이름이 비었나」가 아니라 「우리 프록시 주소가 남았나」다 — 사람이 제 주소(루프백이 아닌)를 넣어 둘 수 있고, 걷는
  #   문(`Test-OurProxyEntry`)은 값이 루프백일 때만 건다. 「없나」로 물으면 안 걷기로 한 것을 빨갛게 찍는다.
  foreach ($k in $fromFile.Keys) {
    if ($known -contains $k) { continue }
    if (-not (Test-ProxyValue $fromFile[$k])) { continue }
    Add-Check @{ Name = "$k — 프록시 주소 없음 (사외)"; Ok = (-not (Test-ProxyValue $userEnv[$k])) }
  }
}
}  # 칸 문 「게이트웨이 값 · 회사 연결」
# Codex · 안티그래비티 — 이 판이 회사 키로 안 세우는 도구에 사내에서 심은 회사 연결이 걷혔나(「사내 연결」의 「안 세우는 도구」 칸 —
#   사외 · 사내에서 끈 도구가 다 여기다). 걷는 자와 같은 문(`$wantNeed`)과 같은 자(병합기의 걷기 판 · `Test-AgyCompanyLink`)로 「걷을
#   것이 남았나」를 묻는다 — 틀과 다른 제공자 표는 맨 위 고르기가 걷혀 남아도 [O] 다(그 표를 고르는 프로필은 사람 몫이다) · 사람의
#   API 키 갈래로 둔 `modelProvider` 도 [O] 다. 파일이 없으면 칸을 안 세운다. python 을 못 쟀으면 [?], 병합기나 python 이 안 서면 [X]
#   다(사내 칸과 같은 자).
if (Test-StepOn 'site') {  # 칸 문 「안 세우는 회사 연결」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
if (-not ($wantNeed['codex'] -and $wantNeed['gemini'])) {   # 둘 가운데 하나라도 회사 키로 안 세운다
  if ((-not $wantNeed['codex']) -and $codexTpl -and (Test-Path -LiteralPath $CodexCfg -PathType Leaf)) {
    $ocPython = if (Test-Path -LiteralPath $CodexCfgMerge) { Measure-Runs 'python' '--version' } else { '' }
    if ($ocPython -eq 'unmeasured') {
      Add-Check @{ Name = "Codex config.toml — 회사 연결 없음 ($OffLinkWhy)"; State = 'unmeasured'; Probe = 'python --version' }
    } else {
      $ocOk = $false
      $ocWhy = '확인하지 못함 — 템플릿 병합 도구나 python 이 실행되지 않음'
      if ($ocPython -eq 'yes') {
        $ocLog = [IO.Path]::GetTempFileName()
        $ocRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $CodexCfg, '--template', (Join-Path $Here $codexTpl), '--remove-provider', '--check') $ocLog -Quiet
        $ocOut = @(Get-Content -LiteralPath $ocLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                   ForEach-Object { "$_".Trim() } | Where-Object { $_ })
        Remove-Item -LiteralPath $ocLog -ErrorAction SilentlyContinue
        $ocOk = ($ocRc -eq 0 -and $ocOut -contains 'CHANGED=0')
        $ocWhy = if ($ocOk) { '회사 연결 없음' }
                 elseif ($ocRc -eq 0) { '회사 연결이 남아 있음 — ' + (@($ocOut | Where-Object { $_ -like 'UNSET=*' } | ForEach-Object { $_.Substring('UNSET='.Length) }) -join ' · ') }
                 else { '확인하지 못함 — ' + (@($ocOut | Where-Object { $_ -like 'ERROR=*' }) + @("종료 코드 $ocRc") | Select-Object -First 1) }
      }
      Add-Check @{ Name = "Codex config.toml ($OffLinkWhy — $ocWhy)"; Ok = $ocOk }
    }
  }
  if ((-not $wantNeed['gemini']) -and (Test-Path -LiteralPath $AgyCfg -PathType Leaf)) {
    $oaOk = $true
    $oaWhy = '회사 연결 없음'
    try {
      $oa = Get-Content -LiteralPath $AgyCfg -Raw -Encoding UTF8 | ConvertFrom-Json
      if (Test-AgyCompanyLink $oa) { $oaOk = $false; $oaWhy = '회사 연결이 남아 있음 — modelProvider' }
      elseif ($oa -and $oa.PSObject.Properties['modelProvider']) { $oaWhy = '회사 연결 없음 — modelProvider 는 사용자 본인 설정' }
    } catch { $oaOk = $false; $oaWhy = '읽지 못함' }
    Add-Check @{ Name = "안티그래비티 settings.json ($OffLinkWhy — $oaWhy)"; Ok = $oaOk }
  }
}
}  # 칸 문 「안 세우는 회사 연결」
if (-not $Only) {  # 칸 문 「새 터미널의 PATH」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# npm 전역 자리 — 새 터미널이 볼 PATH(기계 · 사용자)에 섰나(claude-config 결정 0143 · PAISetup #56). 이 창의 PATH 는 배선이 태워 늘
#   서 있으므로 검증 칸 머리대로 레지스트리를 읽는다. 자리는 npm 에 물은 값이고, 못 물었으면 물러선 값을 재지 않고 「못 쟀다」다.
#   npm 으로 까는 CLI 를 골랐을 때만 잰다.
if (@($CliPicks | Where-Object { $_.Via -ne 'winget' }).Count) {
  if ($script:NpmGlobalAsk.State -ne 'asked') {
    Add-Check @{ Name = 'npm 전역 폴더 — 새 터미널의 PATH'; State = 'unmeasured'; Probe = $script:NpmGlobalAsk.Probe; Why = $script:NpmGlobalAsk.Why }
  } else {
    Add-Check @{ Name = "npm 전역 폴더 — 새 터미널의 PATH ($NpmGlobalDir)"; Ok = (Test-NewShellPathHas $NpmGlobalDir) }
  }
}
# pip 사용자 자리 — 그 폴더가 섰으면(pip 가 그 자리에 무엇을 깔았으면) 새 터미널이 볼 PATH 에 섰나. 마무리의 「사용자 범위 명령
#   자리」가 물은 그 자리를 같은 자로 레지스트리에서 잰다(PAISetup #30 ②).
if ($PipUser.Dir -and (Test-Path -LiteralPath $PipUser.Dir)) {
  Add-Check @{ Name = "pip 사용자 폴더 — 새 터미널의 PATH ($($PipUser.Dir))"; Ok = (Test-NewShellPathHas $PipUser.Dir) }
}
# winget 이 PATH 에 안 심는 CLI 자리(`$Clis` 의 `PathDir`) — 그 폴더가 섰으면 새 터미널이 볼 PATH 에 섰나. 이 창의 CLI 칸은 배선이
#   그 자리를 끝에 붙여 늘 서므로 새 터미널을 못 잰다 — 마무리가 심은 자리를 같은 자로 레지스트리에서 잰다. 폴더가 없으면 위 CLI 칸이 말한다.
foreach ($pd in @($CliPicks | Where-Object { $_.PathDir -and (Test-Path -LiteralPath $_.PathDir) })) {
  Add-Check @{ Name = "$($pd.Label) 폴더 — 새 터미널의 PATH ($($pd.PathDir))"; Ok = (Test-NewShellPathHas $pd.PathDir) }
}
}  # 칸 문 「새 터미널의 PATH」
if (Test-StepOn 'programs') {  # 칸 문 「VC++ 런타임」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
# VC++ 런타임 — 「프로그램」 걸음과 같은 문 · 같은 자(파일의 판)로 문턱 위인가를 잰다(결정 0146).
if ($wantVcRuntime) {
  $vcNow = Measure-VcRuntime
  if ($vcNow.State -eq 'unmeasured') {
    Add-Check @{ Name = "$($VcRuntime.Name) ($($VcRuntime.Dll) · $VcRuntimeMin 이상)"; State = 'unmeasured'; Probe = $vcNow.Probe; Why = $vcNow.Why }
  } else {
    $vcSaid = if ($vcNow.State -eq 'yes') { $vcNow.Ver } else { '없음' }
    Add-Check @{ Name = "$($VcRuntime.Name) ($($VcRuntime.Dll) $vcSaid · $VcRuntimeMin 이상)"
                  Ok = [bool]($vcNow.State -eq 'yes' -and [version]$vcNow.Ver -ge $VcRuntimeMin) }
  }
}
}  # 칸 문 「VC++ 런타임」
if (-not $Only) {  # 칸 문 「자동 실행」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
if ($wantAutoRun -eq $true) {
  # 두 작업이 다 서야 선 것이다 — 로그온 작업만 서면 안 끄는 PC 는 여전히 날마다 안 돈다.
  Add-Check @{ Name = "부팅 시 자동 실행 ($AutoRunTaskName · $AutoRunNightTaskName)"
                Ok   = ((Test-AutoRunTask $AutoRunTaskName) -and (Test-AutoRunTask $AutoRunNightTaskName)) }
}
}  # 칸 문 「자동 실행」
if (Test-StepOn 'tools', 'repo') {  # 칸 문 「규범 · 룰 · 스킬의 출처」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다 · 「도구별 홈」이 안 돈 판은 묶음의 세트를 안 놓았다
# 규범 · 룰 · 스킬이 어디서 와 어느 홈에 갔나 — 제작자 칸은 저장소 칸 하나로 뜻이 바뀌어(비면 설치 묶음의 제작자 세트, 차면 그
#   저장소의 배포 · 결정 0107) 창의 출처 줄이 그것을 말하고(PAISetup #53), 끝에서도 같은 말을 한 줄로 한다. 판정은 위 칸들
#   (`PAISETUP_PERSONAL` · 손의 check)이 든다 — 이 줄은 무엇이 돌았나만 말하고 세지 않는다.
$persLabels = @($PersonalTools | Where-Object { $personalOn -contains $_.Tool } | ForEach-Object { $_.Label })
$persHomes  = ($persLabels -join ' · ') + ' 홈'
$persRepo   = if ($dest) { Split-Path -Leaf $dest } else { '' }
$persHanded = [bool]$handOff   # 훅에 넘겼나 — 이름을 따로 둔다: 넘김 칸의 그 갈래 머리는 훅 검사(check-dist-hooks)가 글자로 한 곳만 찾는다
$persSaid = if (-not $persLabels.Count) { '받을 도구를 선택하지 않아 어느 홈에도 설치하지 않음' }
            elseif ($persHanded -and -not @($Fails | Where-Object { "$_" -like '훅 --install*' }).Count) { "내 저장소($persRepo)의 훅에 맡김 — 그 저장소의 deploy 가 $($persHomes)에 설치" }
            elseif ($persHanded) { "내 저장소($persRepo)의 훅이 실패해 $($persHomes)에는 설치 패키지의 제작자 세트만 있음" }
            elseif ($configRepoUrls.Count) { "내 저장소를 받았지만 실행할 훅이 없어 $($persHomes)에 설치 패키지의 제작자 세트를 설치함" }
            else { "설치 패키지의 제작자 세트를 $($persHomes)에 설치함" }
Write-Host "  · 규범 · 룰 · 스킬 — $persSaid"
}  # 칸 문 「규범 · 룰 · 스킬의 출처」
# 안 한 걸음 —못 재서 하지도 건너뛰지도 않은 걸음(`Add-UnmeasuredStep`). 끝 검증에 짝 칸이 없어 여기서 따로 찍는다. 까닭은 걸음이
#   든 것(`Why` — 넘김 · 종료 값 · 던진 오류)을 그대로 찍는다.
foreach ($s in $script:UnmeasuredSteps) {
  Write-Host "  [?] 건너뛴 단계 · $($s.Step) — 확인하지 못함: ``$($s.Probe)`` 이 $($s.Why) $($s.Held)" -ForegroundColor Yellow
  if ($s.Redo) { Write-Host "      새 터미널에서도 오류로 끝나면 프로그램이 손상된 것입니다 — 직접 다시 설치하세요:  $($s.Redo)" -ForegroundColor Yellow }
}
# 이 설치에서 울타리를 넘긴 프로브 — 명령마다 몇 자리에서 몇 번인가. 칸에 안 걸린 넘김(그 자리가 「안 선다 · 없음」을 적고
#   지나간 것)도 여기서 보인다. 세기에는 안 든다 — 칸 · 걸음 · `$Fails` 가 제 몫으로 이미 셌다.
if ($script:ProbeTimedOut.Count) {
  Write-Host ''
  Write-Host "  ! 제한 시간을 넘긴 확인 명령 — 이 때문에 「실행 안 됨 · 없음 · 찾을 수 없음」으로 표시된 줄은 없다는 뜻이 아니라 확인하지 못했다는 뜻입니다:" -ForegroundColor Yellow
  # 한도는 자리마다 다르다 — `--version` 류는 `$ProbeCap`, 할 일을 가르는 바깥 명령은 제 한도(결정 0145). 넘김이 든 값을 찍는다.
  foreach ($g in @($script:ProbeTimedOut | Group-Object { $_.Probe })) {
    $gSites = @($g.Group | ForEach-Object { $_.Site } | Sort-Object -Unique).Count
    $gCap   = @($g.Group | ForEach-Object { $_.Cap } | Sort-Object -Unique) -join '/'
    Write-Host "      · ``$($g.Name)`` — ${gSites}곳 · $($g.Count)번 (제한 시간 ${gCap}초)" -ForegroundColor Yellow
  }
}
# gh 로그인 — 설정 저장소를 받는 PC 와 Copilot 을 고른 PC 만 잰다. 그 둘이 이 로그인을 쓴다(개인 쪽 gh · git ·
#   Copilot CLI · claude-config 결정 0137). 사내에서 안 내놓는 Copilot 은 `$PickKeys` 에서 이미 빠졌다(제품 표의 `When`).
# `$checks` 에 안 넣는다 — 무효 · 없음은 노란 줄이다. 다른 기기의 gh 로그인에 밀려 죽은 토큰은 이 설치가 못 세운 것이
#   아니고 되살리는 것은 사람의 명령 한 번이라, 빨강으로 세면 멀쩡히 깔린 PC 가 실패로 끝난다.
if (Test-StepOn 'repo') {  # 칸 문 「gh 로그인」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
if ($repoUrl -or ($PickKeys -contains 'copilot')) {
  $ghTokVars = @($GhEnvTokens | Where-Object {
    [Environment]::GetEnvironmentVariable($_, 'User') -or [Environment]::GetEnvironmentVariable($_, 'Machine') })
  $ghKr = Get-GhKeyringLines (Get-GhKeyringState) $ghTokVars
  foreach ($l in $ghKr.Lines) { Write-Host $l -ForegroundColor $(if ($ghKr.Ok) { 'Green' } else { 'Yellow' }) }
}
}  # 칸 문 「gh 로그인」
} catch { Write-StepFault $_ '검증' }
# 판정 목록은 둘이다 — `$Fails` 는 「하는 걸음이 졌다」, `$checks` 는 「끝에 다시 재 봤다」. 종료코드는 둘 다 본다(맨 끝).
# ⚠ **`$checks` 의 빨강을 종료코드에서 빼지 않는다** — `$Fails` 로 안 새는 자리가 있다: 자산 나르기(「공용 자산」 걸음)는 `$Fails` 에
#   아무것도 안 넣고, 값 심기는 던졌을 때만 넣는데 검증은 레지스트리를 다시 읽는다. 그 자리는 검증만 빨개지므로, 빼면 빨간 검증이
#   초록으로 닫힌다.
# `$Fails` 에 합치지는 않는다 — 합치면 같은 사고를 두 자가 각각 넣어 「N 개가 남았다」가 겹쳐 센다(`[X] VS Code` 와 `VS Code 설치`).
# 못 잰 칸은 빨강으로 안 세고 따로 센다 — 칸의 `[?]` 와 안 한 걸음을 합친 수다. 하나라도 서면 이 설치는 안 끝난 것이다(맨 끝
#   종료코드 · 결정 0141).
# 알림 칸(`Advice` — `New-NewShellRow`)은 빨강으로 안 센다 — 이 설치가 일부러 안 바꾸는 자리다.
$redChecks = @($checks | Where-Object { -not $_.Ok -and -not $_.Advice -and $_.State -ne 'unmeasured' }).Count
$unmeasuredChecks = @($checks | Where-Object { $_.State -eq 'unmeasured' }).Count + $script:UnmeasuredSteps.Count

Write-Host ''
if ($redChecks -gt 0) {
  Write-Host "검증 실패 ${redChecks}개 — 바로 위 [X] 항목입니다" -ForegroundColor Red
  Write-Host ''
}
if ($unmeasuredChecks -gt 0) {
  Write-Host "검증하지 못한 항목 ${unmeasuredChecks}개 — 바로 위 [?] 항목입니다. 없다는 뜻이 아니라 확인 명령이 응답하지 않았다는 뜻입니다 (제한 시간과 이유는 각 줄에 있음)" -ForegroundColor Yellow
  # 세 갈래는 배포본 안내 `TROUBLESHOOTING.md` 「노란 물음표는 못 쟀다는 뜻이다」(진본은 claude-config `docs/TROUBLESHOOTING.md`)와 같은 말이다 — 한쪽을 고치면 다른 쪽도 고친다.
  Write-Host '  설치기는 그 위에 다시 설치하지 않았습니다. 그 명령을 새 터미널에서 한 번 실행해 보세요 —' -ForegroundColor Yellow
  Write-Host '    · 멈추면 그 도구나 보안 프로그램 쪽 문제입니다' -ForegroundColor Yellow
  Write-Host '    · 바로 응답하면 설치를 다시 실행하세요' -ForegroundColor Yellow
  Write-Host '    · 오류로 끝나면 프로그램이 손상된 것이니 직접 다시 설치하세요 — winget install --id <Id> --force 또는 공식 설치 파일 (Id 를 아는 항목은 그 줄 아래에 명령을 적었습니다)' -ForegroundColor Yellow
  Write-Host ''
}
if ($Fails.Count -gt 0) {
  Write-Host "완료하지 못함 — 남은 문제 $($Fails.Count)개:" -ForegroundColor Red
  $Fails | ForEach-Object { Write-Host "  - $_" }
  if ($noWinget) {
    Write-Host ''
    Write-Host '  winget 이 없어 설치하지 못한 프로그램은 IT 에 요청하세요:' -ForegroundColor Yellow
    Write-Host '    Microsoft Store 의 "앱 설치 관리자"(App Installer) — 이것이 winget 입니다.'
    Write-Host '    또는 빠진 프로그램 자체 (VS Code · Node.js · Git · Python).'
    Write-Host '    ※ 다시 등록 · PowerShell 모듈 · GitHub 다운로드를 모두 시도했습니다 —'
    Write-Host '       각 방법이 실패한 이유는 위의 · 줄에 있습니다.'
  }
  Write-Host ''
}
# 못 갈고 남은 옛 판 훅을 든 저장소(칸에서 받은 것 · 작업 루트에서 찾은 것) — 거기서 세션을 열면 그 훅이 「설정 저장소」 걸음 밖에서 돌아,
#   판에 따라 홈의 규범 · 룰을 제 사본으로 덮는다(결정 0129). 저장소 설정이 그 훅을 안 걸어도 돈다 — 홈의 SessionStart 훅이 저장소 설정에 안
#   걸린 저장소 훅을 바로 부른다. 간 저장소와 곁의 설정 저장소 때문에 못 넘긴 저장소는 지금 판 문지기가 서 있어 여기 안 든다.
# 검증 칸에 넣지 않는다 — 이 실행이 놓은 것은 지금 다 서 있어 [X] 는 거짓이고, 빨강이면 멀쩡한 설치가 빨갛게 끝난다.
$sessionOld = @(@($oldHooks) + @($scanHooks) | Where-Object { $_ -and -not $_.Current })
if ($sessionOld.Count) {
  Write-Host "이전 버전 세션 훅이 남은 저장소 — $($sessionOld.Count)개: 그 저장소에서 Claude 세션을 열면 훅이 실행되어 홈의 규범 · 룰을 저장소 사본으로 덮어쓸 수 있습니다" -ForegroundColor Yellow
  foreach ($o in $sessionOld) {
    Write-Host "  - $($o.Repo)"
    Write-Host "    $(if ($o.Fix) { $o.Fix } else { $o.Why })"
  }
  Write-Host ''
}
if (-not $Only) {  # 칸 문 「제작자 칸 안내」 — 그 값을 지은 걸음이 이번 실행에 들 때만 잰다
if (-not $personalAny -and -not $personalByRepo) {
  Write-Host '  제작자의 규범·룰·스킬도 쓰려면:  설치 창의 제작자 칸에서 도구를 선택하세요 (.\install.ps1 -PersonalFor claude,codex,agy,copilot)'
  Write-Host ''
}
}  # 칸 문 「제작자 칸 안내」

# ── 걷어내기의 마지막 정리 — **끝 검증 뒤다** — 고른 도구 값 · `~/.paisetup` · 설치 폴더는 앞 걸음의 손과 끝 검증이 읽는다 ──────────
# 칸 경계 밖이라 손이 제 안에서 받는다(`Remove-UninstallLast` 는 지는 자리마다 빨간 줄 · `$Fails` 로 낸다). 진 것은 아래 종료 코드가 센다.
if ($Uninstalling) {
  try { Remove-UninstallLast } catch { Write-Host "  ! 마지막 정리 — 중단됨: $(Say-Why $_)" -ForegroundColor Red; $Fails.Add('마지막 정리 (중단됨)') }
  if ($Fails.Count -gt 0) { Write-Host ''; Write-Host "걷어내기를 다 마치지 못함 — 남은 문제 $($Fails.Count)개 (위 ! 줄)" -ForegroundColor Red }
}

# ── 연다 — **깐 것을, 이 창의 자식으로**───────────────────────────────────────
# 안내로 끝내지 않고 여기서 띄운다 — 창은 뜰 때 PATH 와 환경변수를 한 번 복사하고 그 뒤에 바뀐 것은 안 따라온다. 이 창은 심은
#   값을 제 프로세스에도 들고 있어(`Plant-Var`), 여기서 난 자식은 로그아웃 없이 그 값을 문다.
# 무엇을 띄우나는 자리가 아니라 깐 것이 정한다(아래 「열 것을 모은다」). 자리(`$offsite`)는 끝 줄의 기본값만 고른다 — 사외는 구독
#   로그인이라 데스크탑 앱 · VS Code 를, 사내는 방금 심은 키를 물게 VS Code 를 새로 열라고 한다.
# 못 열어도 실패로 안 센다 — 설치는 이미 선 것이고 창은 사람이 손으로도 연다. 빨강으로 세면 멀쩡히 깔린 기계가 빨갛게 보고된다.

# 찾는 자(`Find-DesktopApps` · `Find-VSCode`)는 「무엇을」이 아니라 「어떻게 띄우나」를 돌려준다 — VS Code 는 실행 파일을 직접
#   띄워야 이 창이 방금 심은 값을 물고 뜨고, 데스크탑은 띄울 실행 파일이 아예 없다. 그래서 `Exe` 를 든 것과 `AppId` 를 든 것이
#   갈려 나온다. `Proc` 는 「이미 떠 있나」를 재는 이름(들)이다(까닭은 `Find-DesktopApps` 안에).

# ⚠ **화면 껍데기의 완료 문구는 마지막 `=== 끝 ===` 줄에서 난다** — 저쪽에 같은 문장을 또 적으면 갈래가 늘 때마다 한쪽만 낡는다.
# 이 줄만 사람에게 건네는 말이라 「…하세요」로 적는다 — 위는 다 기록이다.
$tail = if ($Uninstalling) {
  '걷어내기를 마쳤습니다 — 걷은 것 · 남긴 것과 그 까닭은 위 줄에 있습니다 · 열려 있는 VS Code · 터미널은 닫고 새로 여세요'
} elseif ($Only -and -not $OnlyBundles[$Only].Launch) {
  '설정 저장소 바꾸기를 마쳤습니다 — 받은 결과는 위 줄에 있습니다'
} elseif ($offsite) {
  '구독 계정 로그인으로 사용합니다 — Claude 데스크탑이나 VS Code 를 새로 여세요'
} else {
  '열려 있는 VS Code 를 모두 닫고 새로 여세요 — 이미 열린 창에는 방금 설정한 키가 적용되지 않습니다'
}

# ── 이번 실행이 깐 Codex 데스크탑 — 로그인이 서 있을 때만 닫고 · 심고 · 다시 띄운다 (claude-config 결정 0135) ──────────────────────
# 데스크탑의 로그인은 앱 서버 안에서 돌아, 마치기 전에 닫으면 날아가 다시 띄운 창이 또 묻는다(#164). 그래서 설치 중에는 안 닫고, 아래
#   띄우기 칸에서 로그인이 자격 저장소에 섰을 때만 닫고 심기(`--plant` — 작업 루트 저장소 0126 · 새 대화 기본 권한 0127)를 부르며,
#   닫은 것은 그 칸의 띄우기 고리가 다시 띄운다. 로그인 전이거나 그것을 못 쟀으면 안 닫는다 — 그 앱의 심기는 다음 설치(사람이 다시
#   띄우기에 동의한 판)가 한다. 창을 안 띄우는 판(`-NoLaunch`)도 안 닫는다 — 닫고 다시 못 띄우면 방금 로그인한 앱이 사라진다.
# 섰는지는 데스크탑과 같은 꾸러미의 Codex 실행 파일에 `login status` 로 묻는다 — 데스크탑과 같은 홈(`CODEX_HOME` → `~/.codex`)의 같은
#   자격을 읽어, 0 이면 다시 띄운 앱도 로그인을 안 묻는다. 1 은 「안 섰다」다(자격을 못 읽은 것도 1 이고, 그때는 다시 띄운 앱도 묻는다).
#   표준입력으로 말을 주고받지 않아 5.1 이 자식의 표준입력에 넣는 BOM 에 안 걸린다.
# 내는 것 — @{ State = in · out · unmeasured; Why = 화면 줄에 이어 읽히는 까닭 }.
$CodexDesktopCli = 'app\resources\codex.exe'
function Get-CodexDesktopLogin($App) {
  $exe = if ($App.Dir) { Join-Path $App.Dir $CodexDesktopCli } else { '' }
  if (-not $exe -or -not (Test-Path -LiteralPath $exe -PathType Leaf)) {
    return @{ State = 'unmeasured'; Why = "로그인을 못 재(꾸러미에서 $CodexDesktopCli 를 못 찾아)" }
  }
  $rc = Invoke-ProbeCapped $exe 'login status' $ProbeCap
  if ($rc -eq 0) { return @{ State = 'in'; Why = '' } }
  if ($rc -eq 1) { return @{ State = 'out'; Why = '로그인 전이라' } }
  return @{ State = 'unmeasured'; Why = "로그인을 못 재(``codex.exe login status`` 이 $(Format-ProbeWhy $rc $ProbeCap))" }
}

# ⚠ **이 칸은 무엇을 던져도 설치를 못 끝낸다** — `Stop` 아래에서 한 줄이 던지면 마지막 `exit` 까지 못 가고, 화면 껍데기는
#   종료코드를 못 읽어 멀쩡한 설치를 빨갛게 낸다. 창을 여는 것은 덤이라 여기서 진 것은 여기서 삼킨다.
try {

if ($NoLaunch) {
  Write-Host '  프로그램을 실행하지 않음 (-NoLaunch)'
} elseif ($Only -and -not $OnlyBundles[$Only].Launch) {
  Write-Host $(if ($Uninstalling) { '  프로그램을 실행하지 않음 — 걷어내기' } else { '  프로그램을 실행하지 않음 — 이 바꾸기는 환경을 바꾸지 않음' })
} else {
  # ⚠ **띄우기 직전에 새 창이 볼 자리(사용자 환경)를 이 창으로 당긴다** — 저장소의 훅으로 넘긴 판에서는 훅이 개인 키를 심었고
  #   그 값은 레지스트리에만 있어, 그대로 자식을 내면 낡은 환경을 물려준다. 검증 칸이 훅이 끝난 뒤에 읽어 둔 값(`$userEnv`)이다.
  # ⚠ **PATH 만은 안 당긴다** — 그 이름은 기계 값과 사용자 값이 합쳐져 서는 자리라, 사용자 쪽만 덮으면 이 창이 여태 태운
  #   배선(`Update-RuntimePath`)이 통째로 날아간다.
  foreach ($k in $userEnv.Keys) {
    if ($k -ieq 'PATH') { continue }
    [Environment]::SetEnvironmentVariable($k, $userEnv[$k], 'Process')
  }

  # 열 것을 모은다 — 깔았으면 띄운다. 자리가 아니라 깐 목록(`$script:InstalledAppRows`)에 묻는다 — 사내에서도 깔리는 앱이 있어
  #   (결정 0059) 자리로 물으면 방금 깐 앱이 안 뜨고 로그만 초록이다.
  $apps = @()
  if ($script:InstalledAppRows.Count) {
    $apps = @(Find-DesktopApps)
    # 깐 것 가운데 못 찾은 것을 이름으로 댄다 — 말없이 넘어가면 사람은 「왜 안 뜨지」를 혼자 헤맨다. 막힌 회선에서 한 제품만 안
    #   깔린 자리가 이 줄에서 보인다.
    # ⚠ **견줄 자는 「고른 것」이 아니라 「깐 것」이다** — 사내에서 안 깐 앱(`When = offsite`)을 세면 깔지도 않은 것을 「못
    #   찾았다」로 찍는다. 깐 것이 하나도 없으면 이 칸을 안 지난다(위 `if`) — 못 찾은 것과 찾을 것이 없는 것은 다른 말이다.
    $found = @($apps | ForEach-Object { $_.Name })
    $miss  = @($script:InstalledAppRows.Keys | Where-Object { $found -notcontains $_ })
    # ⚠ **`$miss` 는 이미 이름(`InstalledAppRows` 의 열쇠)이다** — `$_.Label` 로 한 겹 더 꺼내면 `$null` 이 되어 이름이 빈
    #   「! — 못 찾았다」만 찍힌다.
    if ($miss) {
      Write-Host ('  ! {0} — 찾지 못함. 시작 메뉴에서 직접 여세요' -f
                  ($miss -join ' · ')) -ForegroundColor Yellow
    }
  }
  # VS Code 도 늘 같이 연다 — 데스크탑이 있어도 설치한 것은 끝에 다 연다. 목록 끝에 두므로 먼저 떠서 아래에 깔리고 데스크탑이
  #   그 위에 선다(아래 「역순으로 띄운다」 — 보장은 못 한다). `-NoVsCode` 로 뺀 자리는 안 연다.
  # ⚠ **`$null` 을 배열에 담지 않는다** — `Find-VSCode` 는 못 찾으면 `$null` 을 내는데 `@($null)` 은 빈 배열이 아니라 원소
  #   하나짜리라, 아래 고리들이 그 `$null` 을 든다.
  # VS Code 는 작업 폴더(`New-WorkDir`)가 섰으면 그 폴더를 열고 뜬다 — 빈 창으로 뜨면 사람이 폴더를 찾아 열고 신뢰를 다시 고른다.
  #   그 폴더의 신뢰는 「설정 저장소」 걸음의 심기가 이미 걸었다.
  if ($hasCode -and -not $NoVsCode) {
    $vsc = Find-VSCode
    if ($vsc) {
      if ($script:WorkDir) { $vsc.Args = '"' + $script:WorkDir + '"' }
      $apps = @($apps) + @($vsc)
    }
  }

  $skip = @()
  if (-not $apps) {
    Write-Host '  ! 실행할 프로그램을 찾지 못함 — 시작 메뉴에서 직접 여세요' -ForegroundColor Yellow
  } else {
    # 이번 실행이 깐 Codex 데스크탑 — 로그인이 서 있으면 닫고 심는다(위 `Get-CodexDesktopLogin` 머리말). 닫은 것은 아래 고리가 다시
    #   띄우고, 안 닫은 것은 아래 「이미 실행되었다」 줄로 지나간다. 여기서 진 것은 실패로 안 센다(이 칸의 규율).
    if ($bash) {
      $codexRow = $DesktopApps | Where-Object { $_.Key -eq 'codex' }
      if ($codexRow -and $script:JustInstalledApps.ContainsKey($codexRow.App)) {
        $codexApp = @($apps | Where-Object { $_.App -eq $codexRow.App }) | Select-Object -First 1
        if ($codexApp -and (Test-AppUp $codexApp)) {
          $codexLogin = Get-CodexDesktopLogin $codexApp
          if ($codexLogin.State -eq 'in') {
            if (Stop-App $codexApp) {
              $codexPlant = Invoke-Plant $bash $configRepoRoot
              if ($codexPlant.Ok) { Write-Host '  Codex 데스크탑 — 로그인되어 있어 앱을 닫고 설정을 적용함 (적용 내용은 위 줄 참고) · 다시 실행합니다' -ForegroundColor Green }
              else { Write-Host "  ! 설정 적용 — $($codexPlant.Why) · Codex 데스크탑의 프로젝트 · 기본 권한은 다음 설치 때 설정 · 다시 실행합니다" -ForegroundColor Yellow }
            } else {
              Write-Host '  ! Codex 데스크탑 — 닫지 못함 · 프로젝트 · 기본 권한은 다음 설치 때 설정' -ForegroundColor Yellow
            }
          } else {
            Write-Host "  Codex 데스크탑 — $($codexLogin.Why) 닫지 않음 · 프로젝트 · 기본 권한은 다음 설치 때 설정"
          }
        }
      }
    }
    # 방금 깐 앱을 인스톨러(스토어 스텁 · Squirrel 등)가 제 손으로 띄우기도 한다 — 또 띄우면 창이 두세 번 뜬다.
    # ⚠ **「방금 깔았다」는 「떠 있다」가 아니다** — 무인 설치(`SilentArgs`)로 깐 갈래는 창을 안 띄우는 것이 정상이라, 깐 것만으로
    #   빼면 로그는 초록인데 화면에는 아무것도 안 뜬다. `Test-AppUp` 으로 정말 떠 있는 것만 빼고, 나머지는 아래 고리가 띄운다.
    $newlyLaunched = @()
    foreach ($a in $apps) {
      if ($a.App -and $script:JustInstalledApps.ContainsKey($a.App) -and (Test-AppUp $a)) {
        $newlyLaunched += $a.Name
      }
    }
    if ($newlyLaunched) {
      Write-Host ('  ' + ($newlyLaunched -join ' · ') + ' — 설치 후 이미 실행됨') -ForegroundColor Green
      $skip += $newlyLaunched
    }

    # ⚠ **떠 있는 것은 그대로 다시 띄우지 않는다** — 돌던 것은 뒤에 온 것을 모른다:
    #   · 환경 — 창은 뜰 때 환경을 한 번 복사한다. VS Code 는 `code` 를 다시 불러도 돌던 그 프로세스가 창을 내므로 방금 심은 키를
    #     못 본다. `--new-window` 도 창만 새로 낼 뿐 프로세스를 안 가르고, 가르는 레버인 `--user-data-dir` 는 설정 · 상태가 통째로
    #     딴 자리가 된다
    #   · 선언 — 이 설치와 설정 저장소의 훅이 규범 · 세션 훅을 심었는데, 돌던 앱은 그 선언을 뜰 때 한 번 읽고 말았다
    #   창을 앞으로 불러 주지도 않는다 — 트레이에 내려간 것을 다시 띄우면 새로 뜬 것처럼 보여도 안에 든 것은 그대로다.
    # ⚠ **떠 있는 것을 설치가 묻지 않고 죽이지 않는다** — 저장 안 한 것이 날아간다. 끌지는 사람이 정한다(`Ask-Restart`).
    # 모아서 한 번만 묻는다 — 앱마다 물으면 모달 창이 연달아 뜬다. 묻는 값은 하나로 묶고 답은 다 같이 든다.
    $up = @($apps | Where-Object { $skip -notcontains $_.Name -and (Test-AppUp $_) })
    if ($up) {
      $names = ($up | ForEach-Object { $_.Name }) -join ' · '
      Write-Host "  $names — 이미 실행 중"
      if (Ask-Restart $names) {
        Write-Host '  종료합니다 — 창 닫기를 요청하고, 닫히지 않으면 강제로 종료합니다'
        foreach ($u in $up) {
          if (Stop-App $u) { Write-Host "  $($u.Name) — 종료함" -ForegroundColor Green }
          else {
            # ⚠ **못 껐으면 「껐다」로 안 넘어간다** — 안 끄고 띄우면 돌던 그 프로세스가 창을 내므로, 사람은 재시작한 줄 알고 낡은
            #   것을 그대로 쓴다.
            Write-Host "  ! $($u.Name) — 종료되지 않음. 직접 종료한 뒤 여세요" -ForegroundColor Yellow
            $skip += $u.Name
          }
        }
        # 끈 것이 있으면 다시 띄우기 전에 심는다 — 떠 있던 앱 때문에 「설정 저장소」 걸음의 심기가 미룬 칸(Codex 데스크탑의 권한 ·
        #   프로젝트 · agy 데스크탑 · VS Code 신뢰)이 닫힌 지금 선다(claude-config 결정 0135). 기다리지 않는다 — 심고 바로 띄운다.
        # 여기서 진 것은 실패로 안 센다 — 이 칸의 규율(위 「못 열어도 실패로 안 센다」)이고, 같은 심기는 「설정 저장소」 걸음이 이미
        #   셌다. 줄로만 낸다.
        if (@($up | Where-Object { $skip -notcontains $_.Name }).Count) {
          $replant = Invoke-Plant $bash $configRepoRoot
          if (-not $replant.Ok) { Write-Host "  ! 설정 적용 — $($replant.Why) · 다시 실행한 앱의 남은 설정은 다음 설치 때 적용" -ForegroundColor Yellow }
        }
      } else {
        Write-Host '  종료하지 않음 — 이미 실행 중인 프로그램은 다시 실행하지 않음'
        $skip += @($up | ForEach-Object { $_.Name })
      }
    }

    $go = @($apps | Where-Object { $skip -notcontains $_.Name })
    $opened = @()
    if ($go) {
      # 띄우기 전에 한 박자 둔다 — 새 창은 설치 창을 덮으므로, 바로 띄우면 이 설치의 결론인 검증 칸의 `[O]/[X]` 를 아무도 못 읽는다.
      Write-Host '  3초 뒤에 엽니다 — 위 검증 결과를 먼저 확인하세요' -ForegroundColor Yellow
      Start-Sleep -Seconds 3
      # ⚠ **`Start-Process` 로 띄운다** — 이 창의 나가는 손잡이는 화면 껍데기가 따라 읽는 파일로 돌려져 있어, 그것을 물려주면
      #   자식이 그 파일을 붙들고 껍데기의 뒷정리가 막힌다. `-Wait` 는 안 건다 — 걸면 사람이 그 창을 닫을 때까지 설치가 안 끝난다.
      # 띄우는 길은 둘이다 — 실행 파일이 있으면 이 창의 자식으로 띄워 방금 심은 값을 물게 하고, 없으면(스토어 꼴) 앱 손잡이로
      #   껍데기에 맡긴다.
      # 역순으로 띄운다 — 표에서 앞선 것이 마지막에 떠 위에 서게. 앱마다 뜨는 속도가 달라 보장은 못 한다.
      # ⚠ **「띄웠다」는 떴다는 말이다** — 방금 끈 앱은 아직 내려가는 중이라 새로 보낸 것이 죽어 가는 프로세스에 넘겨지고 끝날 수
      #   있다. 보낸 뒤 떴는지 재고(`Test-AppUp` · 그 앱 폴더의 프로세스), 안 떴으면 한 번 더 보내고, 그래도 안 뜨면 노란 줄로
      #   사람에게 넘긴다(실패로 안 센다).
      $sendApp = {
        param($one)
        try {
          if ($one.Exe -and $one.Args) { Start-Process -FilePath $one.Exe -ArgumentList $one.Args | Out-Null }
          elseif ($one.Exe) { Start-Process -FilePath $one.Exe | Out-Null }
          else          { Start-Process "shell:AppsFolder\$($one.AppId)" | Out-Null }
          return $true
        } catch {
          # 조사를 안 붙인다 — 여기는 이름이 여럿 지나는 자리다.
          Write-Host "  ! 실행하지 못함 ($($one.Name)) — $(Say-Why $_)" -ForegroundColor Yellow
          return $false
        }
      }
      # 보낸 것들이 뜨기를 기다린다 — 다 뜨면 바로 나간다. 돌려주는 것은 아직 안 뜬 것이다.
      $waitUp = {
        param($list, [int]$sec)
        for ($t = 0; $t -lt $sec; $t++) {
          $left = @($list | Where-Object { -not (Test-AppUp $_) })
          if (-not $left) { return @() }
          Start-Sleep -Seconds 1
        }
        return @($list | Where-Object { -not (Test-AppUp $_) })
      }
      $sent = @()
      for ($i = $go.Count - 1; $i -ge 0; $i--) {
        if (& $sendApp $go[$i]) { $sent += $go[$i] }
      }
      $late = @(& $waitUp $sent 20)
      if ($late) {
        Write-Host ('  ' + (($late | ForEach-Object { $_.Name }) -join ' · ') + ' — 아직 실행되지 않음. 한 번 더 실행합니다')
        $resent = @($late | Where-Object { & $sendApp $_ })
        $late = @(& $waitUp $resent 15) + @($late | Where-Object { $resent -notcontains $_ })
      }
      foreach ($one in $sent) {
        if ($late -contains $one) {
          Write-Host "  ! $($one.Name) — 실행되지 않음. 시작 메뉴에서 직접 여세요" -ForegroundColor Yellow
        } else {
          Write-Host "  $($one.Name) — 실행함" -ForegroundColor Green
          $opened += $one.Name
        }
      }
      # VS Code 는 저장소를 처음 열 때 제 작업 영역 신뢰를 따로 묻고, 그 전에는 제한 모드라 확장이 다 꺼진다 — 한 번 신뢰하면
      #   Claude · Codex · agy 확장이 함께 풀린다. 설정 저장소 훅이 작업 루트 저장소를 VS Code 의 신뢰 목록에 미리 적되(claude-config
      #   결정 0130) VS Code 가 떠 있었으면 미루므로, 「Trust 한 번」 줄은 심은 기록이 하나도 없을 때만 낸다. 기록의 자리와 꼴은
      #   씨앗의 도우미가 들고 여기는 그 `status` 를 묻는다 — 못 물으면 줄을 낸다. 끝 줄은 창의 한 줄 칸에 떠 길게 못 붙이므로
      #   기록 칸 한 줄에 드는 길이로 따로 낸다.
      if ($opened -contains 'VS Code') {
        $vsTrust = Join-Path $ConfigSeedHooks 'vscode-trust.py'
        # 묻는 한 번에 울타리를 두른다 — 넘기면 「못 물었다」라 줄을 낸다
        $vsSeen = @()
        if (Test-Path -LiteralPath $vsTrust) {
          $vl = [IO.Path]::GetTempFileName()
          try {
            $vrc = Invoke-LoggedCapped 'python' @('-X', 'utf8', $vsTrust, 'status') $vl $ProbeCap -Quiet
            if ($vrc -eq -2) { Add-ProbeOverflow 'python vscode-trust.py status' $ProbeCap }
            else { $vsSeen = @(@(Get-Content -LiteralPath $vl -Encoding UTF8 -ErrorAction SilentlyContinue) -match '^SEEN=[1-9]') }
          } finally { Remove-Item -LiteralPath $vl, "$vl.err" -ErrorAction SilentlyContinue }
        }
        if (-not $vsSeen) {
          Write-Host '  VS Code 가 이 폴더를 신뢰할지 물으면 Trust 를 한 번 누르세요 — 확장도 함께 사용할 수 있게 됩니다' -ForegroundColor Yellow
        }
      }
    }

    # 끝 줄은 실제로 무슨 일이 났나로 갈린다 — 띄운 것 · 안 띄운 것 · 아무것도 아닌 것.
    # 이름 뒤에 조사를 안 붙인다 — 여럿이면 받침도 띄어쓰기도 이름마다 갈려, 한 틀에 밀어 넣으면 사람이 마지막에 읽는 줄에서 하나가
    #   어긋난다.
    $shown = @($go | Where-Object { $opened -contains $_.Name } | ForEach-Object { $_.Name })
    if ($shown.Count -eq 1 -and $shown[0] -eq 'VS Code') {
      $tail = 'VS Code 를 열었습니다 — Ctrl+Shift+P → Claude 로 확장을 엽니다'
    } elseif ($shown) {
      $tail = '연 창에서 각각 로그인합니다 — ' + ($shown -join ' · ')
    } elseif ($skip) {
      $tail = ($skip -join ' · ') + ' — 트레이(시계 옆)에서 완전히 끄고 새로 여세요. 창만 닫으면 안 꺼집니다'
    }
  }
}

} catch {
  Write-Host "  ! 프로그램 실행 단계에서 오류 — $(Say-Why $_)" -ForegroundColor Yellow
}

# ── 옛 제작자 칸을 이어받은 판의 마무리 — 알림 창을 한 번 띄운다 (결정 0099) ──────────
# 기록은 「회차를 넘기는 기록」 칸이 이미 새 꼴(`personal=claude`)로 썼다 — 다음 회차는 옛 칸으로 안 와 다시 안 묻는다.
# 창은 기다리지 않는다 — 따로 띄우고 이 몸통은 끝난다. 닫으면 그대로(Claude), 고르고 누르면 그 선택이 새 기록이 된다.
# 알림 창을 띄웠나(`$noticeShown`) — 그 창이 닫힐 때 「제공기능」을 열므로 아래 「제공기능」 칸이 안 연다.
$noticeShown = $false
# 밤 자동 실행은 창을 안 띄운다. 그 회차가 기록을 새 꼴로 쓰면 이 알림은 안 뜬다 — 밤 작업이 선 PC 는 그 작업을 건 판(v2.2.0 뒤의
#   로그온 회차나 설치 창)이 이미 옛 칸을 이어받았다(이어받기는 v2.0.0 부터다 · PAISetup #45 ⑧).
if ($PersonalUpgrade -and -not $NightRun -and -not $Only) {
  $uiScript = Join-Path $Here 'install.ui.ps1'
  if (Test-Path -LiteralPath $uiScript) {
    try {
      Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                                              ('"' + $uiScript + '"'), '-PersonalNotice') | Out-Null
      $noticeShown = $true
      Write-Host '  제작자 칸이 도구별 선택으로 바뀜 — 이전 선택을 Claude 로 이어받아 설치했고, 바꿀 수 있도록 설치 창을 한 번 열었습니다' -ForegroundColor Yellow
    } catch {
      Write-Host "  ! 알림 창을 열지 못함 — $(Say-Why $_). 바꾸려면 설치 창을 열어 제작자 칸을 선택하세요" -ForegroundColor Yellow
    }
  }
}

# ── 「제공기능」 — 처음 까는 PC 에서 설치 끝에 한 번 연다 (claude-config 결정 0147 덧붙임) ──────────
# 설치 창 · 콘솔 · 로그온 자동 실행 어느 판이든 같다 — 창의 「제공기능」 링크는 다시 볼 때의 길로 남는다. 옛 제작자 칸 알림 창을 띄운
#   판은 그 창이 연다(위 `$noticeShown`).
# ⚠ **무엇을 던져도 설치를 못 끝낸다** — 안내 페이지는 덤이다(「연다」 칸과 같은 규율).
# 밤 자동 실행은 열지도 적지도 않는다 — 적으면 그 판을 본 것으로 남아 다음 로그온 · 설치 창이 안 연다.
if ($NightRun) {
  Write-Host '  제공기능 — 야간 자동 실행이라 열지 않음 (이 PC 에서 아직 열지 않았다면 다음 로그온이나 설치 창에서 엽니다)'
} elseif (-not $Only) {   # 바꾸기는 지난 설치 기록이 선 PC 에서만 돈다 — 첫 설치가 아니다
  try {
    $featHow = Open-FeaturesOnce $DistVersion $noticeShown `
                                 (Join-Path (Join-Path $env:LOCALAPPDATA 'Claude Code Setup') 'features.major') (Join-Path $Here 'features.html')
    switch ($featHow) {
      'opened' { Write-Host "  제공기능 — 이 PC 의 첫 설치라 브라우저로 엶 (다시 보려면 설치 창의 「제공기능」 링크)" -ForegroundColor Green }
      'nopage' { Write-Host '  ! 제공기능 — 이 폴더에 features.html 이 없어 열지 못함 (다음 설치나 로그온 때 다시 확인)' -ForegroundColor Yellow }
      'failed' { Write-Host '  ! 제공기능 — 브라우저로 열지 못함 (다음 설치나 로그온 때 다시 엶)' -ForegroundColor Yellow }
    }
  } catch {
    Write-Host "  ! 제공기능 — $(Say-Why $_)" -ForegroundColor Yellow
  }
}

Write-Host ''
Write-Host "=== 끝 === $tail" -ForegroundColor Yellow
Write-Host ''
# ⚠ **총계는 `exit` 둘보다 위에 둔다** — 아래는 진 판이 1 로 나가는 자리라, 그 뒤에 적으면 진 판에서만 총계가 사라진다.
Write-Host ("── 설치 완료 (" + [int]$Sw.Elapsed.TotalSeconds + "초)") -ForegroundColor DarkGray
# ── 빗장 해제 ────────────────────────────────────────────────────────────────
try { if ($script:HasEngineMutex -and $script:EngineMutex) { $script:EngineMutex.ReleaseMutex(); $script:EngineMutex.Dispose() } } catch { }
# 콘솔 판의 옮겨 적기를 끈다 — 아래 두 `exit` 앞이다(위 「설치 기록」 머리말)
Stop-RunLog

# ⚠ **셋 다 본다** — 하는 걸음이 진 것(`$Fails`) · 끝에 재서 빨간 것(`$redChecks`) · 못 잰 것(`$unmeasuredChecks`)은 겹치기도 하고
#   한쪽만 서기도 한다. 어느 쪽이든 하나라도 서면 이 설치는 안 끝난 것이다 — 못 잰 것은 빨강이 아니지만 선 것도 아니다(결정 0141).
if ($Fails.Count -gt 0 -or $redChecks -gt 0 -or $unmeasuredChecks -gt 0) { exit 1 }
# ⚠ **성공 경로에도 `exit` 가 있어야 한다** — 파일 끝으로 떨어지면 화면 갈래는 성하지만(`cmd /c` 가 `-File` 규약으로 0 을 낸다),
#   콘솔 갈래는 같은 런스페이스 안에서 이 파일을 부른 뒤 `$LASTEXITCODE` 를 읽는다. 그 값은 이 파일이 마지막으로 부른 네이티브
#   명령이 남긴 남의 값이라, 멀쩡히 끝난 설치가 앞선 명령의 1 을 물고 실패로 보고된다.
exit 0
