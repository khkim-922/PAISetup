<#
    감긴 워드 · 엑셀 · 파워포인트 파일 하나에 바꿀 것을 입혀 저장한다 — 어느 창에서 고치고 언제 닫나, 사람의 저장 안 한 고침 · 읽기 전용 · 보호된 문서 · 문서함에서 받은 파일이면 손대기 전에 멈추기, 함께 못 주는 바꿀 것, 거절하거나 멈춘 뒤에 이를
    말이 여기서 정해지고, 바꿀 것마다의 고침은 `putback-` 로 시작하는 곁 파일이 한다. 감긴 문서도 오피스 창 안에서 고쳐 저장하면 감긴 채 남는다.

    부르는 꼴:
        powershell -NoProfile -File change_doc.ps1 -Path <파일> -App Word|Excel|PPT -Ops <JSON 파일>
            [-WaitSeconds 30 | -Open]
        powershell -NoProfile -File change_doc.ps1 -CheckOnly -App Word|Excel|PPT -Ops <JSON 파일>
        powershell -NoProfile -File change_doc.ps1 -ListOps [-App Word|Excel|PPT]

    대상 — 부르는 쪽이 아는 사실을 인자로 받는다.
      - 기다림(기본 · 문서함) — 다른 손이 그 파일을 창에 띄우는 중이다. 떠 있는 앱에서 전체 경로가 같은 문서를 ``WaitSeconds`` 안에
        찾아 그 창에서 고치고 저장한다. 창은 닫지 않는다(문서함은 올리기가 닫는다)
      - ``-Open``(로컬 파일) — 한 번 찾아 열린 창이 있으면 그 창에서(사람의 저장 안 한 고침이 있으면 손대기 전에 멈춘다), 없으면 숨은
        앱을 띄워 쓰기로 열고 고쳐 저장한 뒤 닫는다. 사람의 다른 문서와 앱은 그대로 둔다(office-session.ps1 의 규칙). 띄운 워드 ·
        엑셀이 여는 · 고치는 사이 서면 멈춤 지킴이 그 앱을 끊고 디스크의 파일은 그대로다(찾은 창 · 파워포인트 · 저장은 지키지 않는다). 문서함 에이전트가 받은
        파일 · 입힐 수 없는 꼴(PDF 따위) · 그 앱의 꼴이 아닌 파일은 받지 않는다
      - ``-CheckOnly`` — 문서 없이 가릴 못 할 까닭(아래 ops 의 꼴 · 그 앱이 받는가)만 가려 done · refused 로 끝난다. 앱을 띄우는 조각은
        안 싣는다
      - ``-ListOps`` — 바꿀 것 목록만 낸다(``-Path`` · ``-Ops`` 없이 돈다): 앱마다 바꿀 것 · 꼴을 머리에 든 파일 · 하는 일, 한 부름에 함께 줄 수 있는 것

    ops — JSON 개체 하나. 열쇠는 바꿀 것과 그 짝이고, 바꿀 것마다의 꼴 · 뜻 · 못 고칠 까닭은 바꿀 것 표(putback.json 의 ops)의 그 줄이 가리키는
      파일 머리가 든다. 빠진 열쇠 · null 은 그 바꿀 것을 안 준 것이고, 표의 어느 열쇠도 아닌 열쇠는 받지 않는다
      - 그 앱이 안 받는 바꿀 것 · 손이 다른 바꿀 것끼리(홀로 오는 바꿀 것)는 함께 못 준다
      - 다시 부름 — 시간 초과 뒤 같은 부름을 다시 받아도 문서에는 한 번만 든다. 이미 든 것이 하나라도 있으면 아무것도 안 고치고 「이미
        들었다」로 거절한다(무엇이 이미 든 것인가는 바꿀 것마다의 파일 머리)
      - 다 비면 저장 안 된 고침이 있을 때만 저장한다(문서함의 올리기 미리 보기가 창의 판을 디스크에 세운다)
      - 파일 경로는 부르는 자리 기준의 상대 경로도 받는다

    내는 것: 표준 출력에 JSON 한 줄({"found":…,"opened":…,"applied":[{"op":…,"where":…}…],"saved":…,"why":…}, 문서를 고르고 고치다
    멈췄으면(stopped) 어느 바꿀 것이든 "state":{"reached":어디까지 갔나의 글,"window":창의 상태}, 이미 들어 거절했으면
    "already":[{"op":…,"where":…}…], 거절 · 멈춤이면 "next":다음 걸음 한 줄 — 거절이면 부른 모델이 할 일, 멈춤이면 사람에게
    알릴 것과 물을 것). ``opened`` 는 이
    손이 문서를 제가 열었나(-Open 에서 열린 창이 없던 판)다. applied · already 의 줄마다의 칸은 바꿀 것마다의 파일 머리가 든다.
    종료 값과 창 상태 낱말은 곁의 값 파일 putback.json 의 열쇠로 이른다 — done 고치고 저장했다 · not_found 시한 안에 그 문서가 안 떴다 ·
    refused 못 고칠 까닭이 있어 **아무것도 안 고쳤다**(why — 문서를 찾기 전의 까닭이면 found 가 거짓이다) · stopped 고치다 멈췄다(applied
    까지 고쳤고 저장하지 않았다 — 찾은 창이면 그 판이 창에 떠 있고, 제가 연 문서면 저장 없이 닫아 디스크의 판이 그대로다). 창 상태는
    untouched(안 건드렸다) · touched(옛 것과 새 것이 섞였다) · restored(옛 판으로 되돌렸다) · rebuilt(다 고치거나 갈아 끼우고 저장만 못 했다)다.

    못 고칠 까닭(ops 의 꼴 · 읽기 전용 · 구조나 보호로 잠긴 문서 · 이미 든 것 · 바꿀 것마다 문서 안에서 아는 것)을 다 가린 뒤에야
    문서를 건드린다 — 반쯤 고친 판을 안 남긴다. 저장은 다 된 뒤 끝에 한 번이다. 찾는 손 · 사람의 앱과 문서의 규칙과 끝내기 · 끝 정리는
    office-session.ps1(과 그것이 싣는 씨앗 사본), 띄우기는 office-base.ps1 이 든다.
#>
[CmdletBinding(DefaultParameterSetName = 'Put')]
param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Put')][string]$Path,
    [Parameter(Mandatory = $true, ParameterSetName = 'Put')][Parameter(Mandatory = $true, ParameterSetName = 'Check')]
    [Parameter(ParameterSetName = 'List')][ValidateSet('Word', 'Excel', 'PPT')][string]$App,
    [Parameter(Mandatory = $true, ParameterSetName = 'Put')][Parameter(Mandatory = $true, ParameterSetName = 'Check')][string]$Ops,
    [Parameter(ParameterSetName = 'Put')][int]$WaitSeconds = 30,
    [Parameter(ParameterSetName = 'Put')][switch]$Open,
    [Parameter(Mandatory = $true, ParameterSetName = 'Check')][switch]$CheckOnly,
    [Parameter(Mandatory = $true, ParameterSetName = 'List')][switch]$ListOps
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'office-values.ps1')
. (Join-Path $PSScriptRoot 'putback-ops.ps1')
. (Join-Path $PSScriptRoot 'putback-base.ps1')
if (-not $CheckOnly -and -not $ListOps) {
    # 가리기만 하는 판은 앱을 띄우는 조각을 안 싣는다 — 띄우기(바탕)는 제가 여는 판에만 실어, 문서함 판은 그 C# 형을 안 짓는다
    if ($Open) { . (Join-Path $PSScriptRoot 'office-base.ps1') }
    . (Join-Path $PSScriptRoot 'office-session.ps1')
    . (Join-Path $PSScriptRoot 'excel-extent.ps1')
    . (Join-Path $PSScriptRoot "putback-$($App.ToLowerInvariant()).ps1")
}

# 문서함(ECM) 에이전트가 받은 파일을 -Open 으로 주면 — 그 파일은 잠금 · 올리기를 company-ecm 이 든다
$PUT_BACK_ECM_REFUSAL = ('문서함(ECM) 에이전트가 받은 파일이다 — 이 손이 직접 열어 고치면 잠금 · 올리기 · 등급 문을 비켜 간다. ' +
                         '다음: 스킬 company-ecm 의 edit · change 로 고쳐 올린다')
$WD_NO_PROTECTION = -1
# 손이 다르면서 어느 줄도 홀로 오는 말을 안 든 바꿀 것끼리 — {0} 바꿀 것 이름들
$PUT_BACK_APART = '{0} 는 한 부름에 함께 못 준다 — 따로 부른다'
# 띄운 앱이 고치는 사이 끝났는데 손이 오류 없이 돌아왔다(Invoke-OwnAppStep) — 끝난 앱은 속성을 빈 값으로 줘, 그 위의 답은 문서를 본 답이 아니다
$PUT_BACK_APP_GONE = '띄운 앱이 고치는 사이 끝났다(멈춰 끊었거나 스스로 꺼졌다)'
# 결과 줄의 next(Get-NextStep) — 거절 · 제가 연 문서의 멈춤 · 찾은 창의 멈춤(창 상태 낱말마다)
$PUT_BACK_NEXT_REFUSED = '아무것도 안 고쳤다 — why 의 까닭을 풀어 다시 부른다(사람이 정할 것이면 사람에게 묻는다)'
$PUT_BACK_NEXT_ALREADY = '앞 부름이 이미 입혔다 — 같은 부름을 다시 하지 않는다(why 가 아직 안 든 것을 대면 그것만 다시 부른다)'
$PUT_BACK_NEXT_CLOSED = '문서는 저장 없이 닫혔고 디스크의 파일은 그대로다 — 사람에게 까닭을 알리고 같은 부름을 다시 할지 묻는다'
$PUT_BACK_NEXT_WINDOW = @{
    $WINDOW_UNTOUCHED = '문서를 건드리기 전에 멈췄다 — 창의 판은 그대로다. 사람에게 까닭을 알리고 다시 부를지 묻는다'
    $WINDOW_TOUCHED   = '창에 옛 것과 새 것이 섞인 판이 저장 안 된 채 있다 — 사람에게 알리고 그 창의 판을 어떻게 할지(닫을지 · 직접 고칠지) 묻는다'
    $WINDOW_RESTORED  = '창의 판은 옛 판으로 되돌렸다(저장 안 한 고침은 없다) — 사람에게 까닭을 알리고 다시 부를지 묻는다'
    $WINDOW_REBUILT   = '창에 다 고친 새 판이 저장 안 된 채 있다 — 사람에게 알리고 그 판을 어떻게 할지(저장할지 · 버릴지) 묻는다'
}
# ops 파일을 못 읽었다 — 안 가리면 PowerShell 오류와 종료 1 로 끝나 결과 줄 · 다음 걸음이 없다. {0} 파일 · {1} 그 까닭
$PUT_BACK_UNREADABLE_OPS = 'ops 파일을 못 읽었다: {0} — {1}. 파일이 있고 JSON 개체 하나인지 · 열쇠가 대소문자만 달라 겹치지 않는지 본다'
# 바꿀 것 표의 어느 열쇠도 아닌 ops 열쇠 — 안 가리면 그 바꿀 것을 안 준 것으로 읽혀 아무것도 안 고치고 「됐다」로 끝난다. {0} 모르는 열쇠 · {1} 받는 열쇠
$PUT_BACK_UNKNOWN = '모르는 바꿀 것이다: {0} — ops 의 열쇠는 {1} 가운데서 준다(앱마다 받는 것은 putback.json 의 ops)'

function Write-Result([bool]$Found, $Applied, [bool]$Saved, [string]$Why, $State = $null, [bool]$Opened = $false, $Already = @(), [string]$Next = '') {
    <# 결과 줄(머리의 「내는 것」)을 표준 출력에 JSON 한 줄로 낸다 — already · state · next 는 있을 때만 싣는다 #>
    $result = @{ found = $Found; opened = $Opened; applied = @($Applied); saved = $Saved; why = $Why }
    if (@($Already).Count) { $result.already = @($Already) }
    if ($null -ne $State) { $result.state = $State }
    if ($Next) { $result.next = $Next }
    Write-Output ($result | ConvertTo-Json -Compress -Depth 4)
}

function Get-NextStep([int]$Code, $State, [bool]$Opened, [int]$Already = 0) {
    <# 결과 줄의 next — 다음 걸음 한 줄. 거절은 부른 모델이 할 일이다(why 의 까닭을 풀어 다시 부른다) — 이미 든 것($Already)이 있는 거절은 앞 부름이
       입힌 판이라 같은 부름을 되풀이하지 않는다. 멈춤은 사람에게 알리고 창의 판을 어떻게 할지 묻는다 — 제가 연 문서면 저장 없이 닫았고, 찾은 창이면 창 상태 낱말($WINDOW_*)마다 창에 무엇이 남았나가 다르다. 그 밖의 종료는 빈 글자 #>
    if ($Code -eq $EXIT_REFUSED) { if ($Already) { return $PUT_BACK_NEXT_ALREADY }; return $PUT_BACK_NEXT_REFUSED }
    if ($Code -ne $EXIT_STOPPED) { return '' }
    if ($Opened) { return $PUT_BACK_NEXT_CLOSED }
    return [string]$PUT_BACK_NEXT_WINDOW[[string]$State.window]
}

function Exit-Refused([string]$Why) {
    <# 문서를 찾기 전의 거절로 끝낸다 — 결과 줄(찾지 않았다 · 아무것도 안 고쳤다)을 내고 거절의 종료 값으로 이 스크립트를 끝낸다 #>
    Write-Result $false @() $false $Why -Next (Get-NextStep $EXIT_REFUSED $null $false)
    exit $EXIT_REFUSED
}

# ── ops — 읽기 · 든 바꿀 것 · 문서 없이 가리기(바꿀 것 표 위의 차례) ─────────────────────────────────

function Read-OpsFile([string]$File) {
    <# ops JSON 파일 → 그 개체(ConvertFrom-Json). 바꿀 것마다의 칸은 표의 Read 가 이 개체에서 읽는다. 못 읽으면(없는 파일 · 깨진 JSON · 대소문자만 다른 열쇠 —
       ConvertFrom-Json 이 같은 열쇠로 본다) 던지니 몸이 거절로 바꾼다 #>
    return (Get-Content -Raw -Encoding UTF8 -LiteralPath $File | ConvertFrom-Json)
}

function Test-OpsValue($Value) {
    <# ops JSON 의 한 값이 비지 않았나 — null · 빈 글자 · 거짓 · 빈 목록(null 만 든 목록)이 빈 값이다. 0 은 빈 값이 아니다(after 0 은 맨 앞). 셈 #>
    if ($null -eq $Value) { return $false }
    if ($Value -is [bool]) { return $Value }
    if ($Value -is [string]) { return $Value -ne '' }
    if ($Value -is [array]) { return [bool]@($Value | Where-Object { $null -ne $_ }).Count }
    return $true
}

function Get-OpsSelection($Raw, [string]$Kind) {
    <# 표($PUT_BACK_OPS)의 줄 가운데 이 ops(``Raw``)에 든 것 — 표 차례대로 한 번 셈한다. @{ Given(바꿀 것 열쇠가 든 줄 · 모든 앱); Mine(그 가운데
       이 앱 ``Kind`` 의 줄); Rows(짝 열쇠만 든 줄까지 이 앱의 줄 — 싣을 파일 · Check 의 몫); Hand(Mine 의 손들 — 겹치지 않게) } #>
    $given, $rows = @(), @()
    foreach ($row in $PUT_BACK_OPS) {
        if (@(@($row.JsonKeys)[0] | Where-Object { Test-OpsValue $Raw.$_ }).Count) { $given += $row }
        if ($row.Apps -contains $Kind -and @($row.JsonKeys | Where-Object { Test-OpsValue $Raw.$_ }).Count) { $rows += $row }
    }
    $mine = @($given | Where-Object { $_.Apps -contains $Kind })
    return @{ Given = $given; Mine = $mine; Rows = $rows; Hand = @($mine | ForEach-Object { $_.Hand } | Select-Object -Unique) }
}

function Get-OpsListing([string]$Kind) {
    <# 바꿀 것 목록 — 표($PUT_BACK_OPS)에서 짓는다. 머리 한 줄은 한 부름에 바꿀 것 하나만 준다는 것과 함께 줄 수 있는 것(손 칸이 같은 바꿀 것), 이어 앱마다
       「바꿀 것(꼴 · 다시 부름 · 못 고칠 까닭을 머리에 든 파일) 하는 일」과 짝 열쇠. ``Kind`` 를 주면 그 앱만. 파일 · 문서를 안 건드린다 #>
    $together = @(foreach ($group in ($PUT_BACK_OPS | Group-Object { $_.Hand })) {
        $names = @($group.Group | ForEach-Object { $_.Op } | Select-Object -Unique)
        if ($names.Count -gt 1) { $names -join ' · ' }
    })
    $mates = if ($together.Count) { " — 같은 손을 쓰는 $($together -join ' / ') 만 함께 줄 수 있다" } else { '' }
    "한 부름에는 바꿀 것 하나만 준다$mates. 괄호는 값의 꼴 · 다시 부름 · 못 고칠 까닭을 머리에 든 파일(scripts/)이다"
    foreach ($app in @($PUT_BACK_OPS | ForEach-Object { $_.Apps } | Select-Object -Unique)) {
        if ($Kind -and $app -ne $Kind) { continue }
        $app
        foreach ($row in @($PUT_BACK_OPS | Where-Object { $_.Apps -contains $app })) {
            $pair = if ($row.JsonKeys.Count -gt 1) { " [짝 열쇠 $(@($row.JsonKeys | Select-Object -Skip 1) -join ' · ')]" } else { '' }
            "  $($row.Op)($($row.File[0])) $($row.Word)$pair"
        }
    }
}

function Assert-OpsRows($Rows) {
    <# 실은 줄(``Rows``)의 Read · Check · Hand 함수가 다 섰나 — 안 섰으면 깨진 설치로 던진다. 표는 함수를 이름 글자로 가리켜, 코드 그래프가 못
       보는 그 부름을 이 한 줄이 잰다 #>
    foreach ($row in $Rows) {
        foreach ($name in $row.Read, $row.Check, $row.Hand) {
            if (-not (Get-Command -Name $name -CommandType Function -ErrorAction SilentlyContinue)) {
                throw "바꿀 것 $($row.Op) 의 함수 $name 가 안 섰다($(@($row.File) -join ' · ')) — 스킬 drm-office-read 를 다시 깐다"
            }
        }
    }
}

function Read-PutBackOps($Raw, $Rows) {
    <# 든 줄(``Rows``)마다 그 Read 로 ops 의 칸을 읽어 한 해시로 모은다 — 손 · Check 가 받는 ``Ops``. 안 든 바꿀 것의 칸은 없다($null) #>
    $spec = @{}
    foreach ($read in @($Rows | ForEach-Object { $_.Read } | Select-Object -Unique)) {
        $part = & $read $Raw
        foreach ($name in @($part.Keys)) { $spec[$name] = $part[$name] }
    }
    return $spec
}

function Get-OpsRefusal($Raw, $Spec, $Selection, [string]$Kind) {
    <# 문서 없이 가릴 못 할 까닭(글자) — 없으면 $null. 표 차례로 ⓪ ops 의 열쇠가 다 표의 열쇠인가 ① 든 바꿀 것마다 그 앱(``Kind``)의 줄이 있나 ② 든 바꿀 것의 손이 하나인가
       (둘 넘으면 표 차례로 처음 홀로 오는 말) ③ 든 줄마다 그 Check(짝 열쇠만 든 줄도 — 짝이 홀로 온 까닭을 그 Check 가 낸다). ①② 는 바꿀
       것 열쇠만 본다. 문서 안에서 아는 것(조각이 몇 번 나오나 · after 가 장 · 시트 수 안인가)은 손이 가린다. 아무것도 안 건드린다 #>
    $keys = @($PUT_BACK_OPS | ForEach-Object { $_.JsonKeys } | Select-Object -Unique)
    $unknown = @($Raw.PSObject.Properties | Where-Object { $keys -notcontains $_.Name } | ForEach-Object { $_.Name })
    if ($unknown.Count) { return ($PUT_BACK_UNKNOWN -f ($unknown -join ' · '), ($keys -join ' · ')) }
    foreach ($op in @($Selection.Given | ForEach-Object { $_.Op } | Select-Object -Unique)) {
        $apps = @($PUT_BACK_OPS | Where-Object { $_.Op -eq $op } | ForEach-Object { $_.Apps } | Select-Object -Unique)
        if ($apps -notcontains $Kind) { return "이 문서($Kind)에는 바꿀 것 $op 를 못 한다 — $($apps -join ' · ') 만 받는다" }
    }
    if ($Selection.Hand.Count -gt 1) {
        $alone = @($Selection.Mine | Where-Object { $_.Alone } | Select-Object -First 1)
        if ($alone.Count) { return $alone[0].Alone }
        return ($PUT_BACK_APART -f (@($Selection.Mine | ForEach-Object { $_.Op }) -join ' · '))
    }
    foreach ($row in $Selection.Rows) {
        $why = & $row.Check $Spec $Kind
        if ($why) { return $why }
    }
    return $null
}

# ── 대상 — 고르기 · 거절 · 놓기 ────────────────────────────────────────────────────────────────

function Get-OpenRefusal([string]$Path, [string]$Kind) {
    <# -Open 으로 받은 파일을 손대기 전에 못 할 까닭(글자) — 없으면 $null. 파일이 없다 · 입힐 수 없는 꼴(PDF 따위) · 그 앱의 꼴이 아니다 ·
       문서함 에이전트가 받은 파일이다 #>
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return "입힐 파일이 없다: $Path" }
    $ext = [IO.Path]::GetExtension($Path).ToLower()
    $of = $PUT_BACK_APP[$ext]
    if (-not $of) { return "이 꼴($ext)은 입히지 못한다 — $(@($PUT_BACK_APP.Keys | Sort-Object) -join ' · ') 만" }
    if ($of -ne $Kind) { return "이 파일($ext)은 $of 문서다 — -App $of 로 준다" }
    try { $ecmRoot = Get-EcmDocsRoot } catch { return $_.Exception.Message }   # 받는 자리를 모르면 문을 닫는다
    if (Test-EcmAgentFile -LiteralPath $Path -Root $ecmRoot) { return $PUT_BACK_ECM_REFUSAL }
    return $null
}

function Open-WritableDocument {
    <# 문서를 쓰기로 연다 — 입히는 손이 고쳐 저장할 문서다(워드는 최근 문서에 안 올린다 · 엑셀은 바깥 연결을 새로 고치지 않는다 · 파워포인트는
       창 없이). 새로 연 것인가를 든 세션을 낸다(Open-OwnedDocument). 다른 쪽이 쥔 파일은 앱이 읽기 전용으로 여니 부르는 쪽이 ReadOnly 를
       본다. 읽기 입구의 열기 실패 표지는 안 단다 #>
    param($App, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [string]$LiteralPath)
    $documents = Get-OpenDocuments -Application $App -Kind $Kind
    $open = switch ($Kind) {
        'Word'  { { $documents.Open($LiteralPath, $false, $false, $false) } }
        'Excel' { { $documents.Open($LiteralPath, $XL_NO_LINK_UPDATE, $false) } }
        'PPT'   { { $documents.Open($LiteralPath, $false, $false, $false) } }
    }
    return (Open-OwnedDocument -Kind $Kind -Collection $documents -Open $open)
}

function Invoke-OwnAppStep([hashtable]$Spawned, [string]$Kind, [scriptblock]$Step) {
    <# 제가 띄운 앱(띄움 기록 ``Spawned``)에 거는 걸음 하나를 멈춤 지킴(Invoke-WithStallGuard) 안에서 돌려 낸 것을 낸다 — 숨은 앱은 사람이 못 누르는
       창에 서면 오류 없이 매달린다. 걸음 사이에 앱이 끝났으면 걸음이 오류 없이 돌아왔어도 던진다 — 끝난 앱의 빈 속성에서 지은 거절을 답으로 안 낸다.
       지키지 않고 그냥 돌리는 것 — 파워포인트(인스턴스가 하나라 그 사이 사람이 연 덱도 띄운 앱 안에 든다 — 끊으면 함께 사라진다) · 띄운 프로세스를 못 가린 앱.
       -Job 은 안 준다 — 지킴은 그 사이 새로 뜬 PDF 변환 엔진을 Job 에 넣는데, 입히는 손은 PDF 를 안 열어 그 엔진은 사람의 워드 것이다.
       ⚠ 저장은 이것으로 감싸지 않는다 — 저장하는 앱을 끊으면 디스크의 파일이 반쯤 쓰인 채 남을 수 있다 #>
    $ownPid = if ($Kind -eq 'PPT') { 0 } else { Get-SpawnedPid -SpawnedPids $Spawned -AppName $Kind }
    if (-not $ownPid) { return (& $Step) }
    $answer = Invoke-WithStallGuard -AppPid $ownPid -Body $Step
    if (-not (Get-SpawnedPid -SpawnedPids $Spawned -AppName $Kind)) { throw $PUT_BACK_APP_GONE }
    return $answer
}

function Select-PutBackTarget([string]$Path, [string]$Kind, [bool]$Open, [int]$WaitSeconds) {
    <# 입힐 문서 — @{ Kind; Application; Document; Run(제가 열었으면 @{ Session; Spawned; Job; Path } · 찾은 창이면 $null) }, 못 찾으면 $null.
       기다림 판은 열린 그 문서를 시한 안에 찾는다. -Open 판은 한 번 찾아 있으면 그 창, 없으면 숨은 앱을 띄워(New-OfficeApp) 쓰기로 연다(Invoke-OwnAppStep)
       — 열다 지거나 서면 띄운 앱을 끝내고 던진다 #>
    $found = Find-OpenDocument -Kind $Kind -Path $Path -WaitSeconds $(if ($Open) { 0 } else { $WaitSeconds })
    if ($null -ne $found) { return @{ Kind = $Kind; Application = $found.Application; Document = $found.Document; Run = $null } }
    if (-not $Open) { return $null }
    $spawned = @{}
    $job = New-OfficeJob
    $application = New-OfficeApp -AppName $Kind -SpawnedPids ([ref]$spawned) -Job $job
    try { $session = Invoke-OwnAppStep $spawned $Kind { Open-WritableDocument -App $application -Kind $Kind -LiteralPath $Path } }
    catch {
        Close-OfficeRun -AppByName @{ $Kind = $application } -SpawnedPids $spawned -Job $job -Paths @($Path)
        throw
    }
    return @{ Kind = $Kind; Application = $application; Document = $session.Document; Run = @{ Session = $session; Spawned = $spawned; Job = $job; Path = $Path } }
}

function Get-DocumentRefusal($Document, [bool]$KeepUnsaved) {
    <# 고른 문서에 입히기 전에 못 할 까닭(글자) — 없으면 $null. 읽기 전용(저장할 수 없다) · 워드 보호, ``KeepUnsaved`` 면 사람의 저장 안 한
       고침(우리 저장에 함께 실려 떼어 낼 수 없다). 워드인가는 입구의 $App 으로 본다. 바꿀 것마다 걸리는 잠금(엑셀 구조 보호)은 그 손이 맨
       앞에서 가린다. 문서를 안 건드린다 #>
    if ([bool]$Document.ReadOnly) {
        return '문서가 읽기 전용으로 열려 저장할 수 없다 — 다른 사람 · 앱이 그 파일을 쥐었거나 편집 권한이 없으면 오피스가 읽기 전용으로 연다'
    }
    if ($KeepUnsaved -and -not (Test-Clean $Document)) {
        return '열린 창에 저장 안 한 고침이 있다 — 입히고 저장하면 그 고침이 함께 저장된다. 사람이 그 창을 저장하거나 닫은 뒤 다시 부른다'
    }
    if ($App -eq 'Word' -and $Document.ProtectionType -ne $WD_NO_PROTECTION) {
        return '문서가 보호돼 본문을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    return $null
}

function Close-PutBackTarget($Target) {
    <# 고른 문서를 놓는다 — 찾은 창이면 참조만 놓고, 제가 열었으면 저장 없이 닫고(Close-OwnedDocument) 띄운 앱을 끝낸다(Close-OfficeRun).
       저장은 앞서 끝났다 — 멈춘 판의 고침은 여기서 버려져 디스크의 판이 그대로다 #>
    if ($null -eq $Target.Run) { Release-ComObject $Target.Document; Release-ComObject $Target.Application; return }
    # 복구 항목 · 잠금 파일은 제가 연 문서의 것만 걷는다 — 돌려받은 사람의 문서면 그 흔적은 사람의 것이다. 경로는 연 때의
    # 것을 쓴다 — 문서에 다시 물어 답을 못 받으면 빈 값이 오고, 저장까지 마친 판이 여기서 져 결과 줄을 못 낸다
    $paths = if ($Target.Run.Session.Owned) { @($Target.Run.Path) } else { @() }
    Close-OwnedDocument $Target.Run.Session
    Close-OfficeRun -AppByName @{ $Target.Kind = $Target.Application } -SpawnedPids $Target.Run.Spawned -Job $Target.Run.Job -Paths $paths
}

# ── 입히기 — 든 바꿀 것의 손을 부른다 ─────────────────────────────────────────────────────────

function Invoke-PutBack($Application, $Document, $Selection, $Spec, $Run) {
    <# 고른 문서에 든 바꿀 것의 손(표의 Hand — 문서 없는 거절이 하나로 좁혔다)을 한 번 부른다 — 손의 계약은 putback-ops.ps1 머리. 든 것이
       없으면 할 일이 없다(빈 글자). 못 할 까닭이 있으면 그 글자를 낸다 · 고치다 멈추면 던진다 · 저장은 안 한다 #>
    if (-not $Selection.Hand.Count) { return '' }
    return (& $Selection.Hand[0] $Application $Document $Spec $Run)
}

# ── 몸 — ops 읽기 → (-Open 이면 파일 거절) → 든 바꿀 것의 파일 싣기 → ops 거절 → 대상 고르기 → 문서 거절 → 입히기 → 저장 → 놓기 → 결과 ──────
# 파일 거절이 ops 거절보다 앞이다 — 앱을 띄우지 않고 재는 검사가 파일 거절을 지난 손을 ops 거절의 말로 가른다

# ⚠ 변수 이름은 대소문자를 안 가린다 — 읽은 ops 를 인자 $Ops(파일 경로 · 글자 형)에 다시 담으면 글자로 바뀐다. 맨 위 이름은 함수들이 인자
# 없이 볼 수 있어, 함수 안 지역 이름과 겹치지 않게 짓는다
if ($ListOps) { Get-OpsListing $App; exit $EXIT_DONE }
try { $opsRaw = Read-OpsFile $Ops }
catch { Exit-Refused ($PUT_BACK_UNREADABLE_OPS -f $Ops, $_.Exception.Message) }
if ($Open) {
    $Path = [IO.Path]::GetFullPath($Path)
    $why = Get-OpenRefusal $Path $App
    if ($why) { Exit-Refused $why }
}
# 든 바꿀 것 가운데 이 앱의 줄이 가리키는 파일만 싣는다 — 맨 위에서 점 소싱해야 함수가 이 스크립트 범위에 선다
$opsSelection = Get-OpsSelection $opsRaw $App
foreach ($opsFile in @($opsSelection.Rows | ForEach-Object { $_.File } | Select-Object -Unique)) { . (Join-Path $PSScriptRoot $opsFile) }
Assert-OpsRows $opsSelection.Rows
$spec = Read-PutBackOps $opsRaw $opsSelection.Rows
$why = Get-OpsRefusal $opsRaw $spec $opsSelection $App
if ($why) { Exit-Refused $why }
if ($CheckOnly) { Write-Result $false @() $false ''; exit $EXIT_DONE }
try { $target = Select-PutBackTarget $Path $App $Open $WaitSeconds }
catch {
    if (-not $Open) { throw }   # 기다림 판이 찾다 진 것은 바꿀 것의 꼴이 아니라 이 PC 의 탓이다 — 결과 줄 없이 멈춘 판으로 올린다
    Exit-Refused ('오피스가 그 파일을 못 열었다: ' + $_.Exception.Message)
}
if ($null -eq $target) { Write-Result $false @() $false ''; exit $EXIT_NOT_FOUND }

# 제가 연 문서인가 — 쓰기로 열기가 사람이 이미 연 문서를 돌려줬으면(Owned 거짓) 그 문서는 사람의 것이라 찾은 창과 같이 다룬다
$opened = $null -ne $target.Run -and $target.Run.Session.Owned
$run = @{ Applied = New-Object System.Collections.ArrayList; Already = New-Object System.Collections.ArrayList
          State = @{ reached = ''; window = $WINDOW_UNTOUCHED } }
$code, $why, $saved = $EXIT_DONE, '', $false
$putStep = {
    $refusal = Get-DocumentRefusal $target.Document ($Open -and -not $opened)
    if ($refusal) { $refusal } else { Invoke-PutBack $target.Application $target.Document $opsSelection $spec $run }
}
try {
    $why = if ($null -eq $target.Run) { & $putStep } else { Invoke-OwnAppStep $target.Run.Spawned $target.Kind $putStep }
    if ($why) { $code = $EXIT_REFUSED }
    elseif ($run.Applied.Count -or -not (Test-Clean $target.Document)) {
        # 손이 다 고치고 돌아왔다 — 저장이 져도 섞인 판이 아니다
        if ($run.Applied.Count -and $run.State.window -ne $WINDOW_REBUILT) { $run.State.window = $WINDOW_REBUILT; $run.State.reached = '다 고치고 저장하는 중' }
        $target.Document.Save()
        $saved = $true
    }
} catch {
    $code, $why = $EXIT_STOPPED, ('고치다 멈췄다: ' + $_.Exception.Message)
} finally {
    Close-PutBackTarget $target
}
$state = if ($code -eq $EXIT_STOPPED) { $run.State } else { $null }   # 멈춘 판만 — 손이 문서를 건드리기 전에 window 를 세운다
Write-Result $true $run.Applied $saved $why $state $opened $run.Already (Get-NextStep $code $run.State $opened @($run.Already).Count)
exit $code
