<#
    읽거나 고쳐 올리느라 띄운 워드 · 엑셀 · 파워포인트 문서 하나만 닫는다 — 올리기와 편집취소 앞에서는 저장 안 된 고침이 있으면 닫지 않고 멈추고, 그 앱에 사람의 다른 문서가 남아 있으면 앱은 끄지 않으며, pdf 탭은 `close_acrobat.ps1` 이
    닫는다. 저장은 하지 않는다 (편집의 고침은 change_doc.ps1 이 앞서 저장한다).

    부르는 꼴:
        powershell -NoProfile -File close_view.ps1 -Path <받은 파일> -App Word|Excel|PPT [-WaitSeconds 30]
            [-RequireClean]

    내는 것: 표준 출력에 JSON 한 줄({"found":…,"closed":…,"quit":…,"left":…,"others":[…]}). ``left`` 는 닫은 뒤 그 앱에 남은 사람의
    문서 수(보호된 보기 창 포함 · 못 셌으면 -1), ``others`` 는 앱을 안 끈 판에 그 문서 · 창의 이름이다. 종료 값은 곁의 close.json 의
    ``exit`` 가 든다 — closed 닫았다 · not-found 시한 안에 그 문서가 안 떴다(또는 이미 닫혔다) · dirty ``-RequireClean`` 인데 저장 안 된
    고침이 있어 안 닫았다. 1 은 닫다가 실패했다.

    ``-RequireClean`` 은 올리기 앞에서 쓴다 — 미리 본 뒤 창에서 고친 것이 있으면 닫지 않고 멈춘다(없으면 닫아도 잃는 것이 없다).
    그 밖에는 저장 안 된 고침을 버리고 닫는다(보기로 받은 읽기 전용 문서다).

    ⚠ 앱은 남은 사람의 문서가 0 일 때만 끈다 — 끄면 저장 안 한 사람의 문서가 경고 없이 사라진다. 찾는 손과 「사람의 문서」 세기는
    drm-office-read 의 office-session.ps1 이 든다.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][ValidateSet('Word', 'Excel', 'PPT')][string]$App,
    [int]$WaitSeconds = 30,
    [switch]$RequireClean
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
# 열린 문서 찾기 · 문서 모음 · 참조 놓기는 형제 스킬 drm-office-read 의 세션 조각이 든다(그 스킬이 곁에 깔린다)
. (Join-Path $PSScriptRoot '..\..\drm-office-read\scripts\office-values.ps1')
. (Join-Path $PSScriptRoot '..\..\drm-office-read\scripts\office-session.ps1')

function Stop-EmptyApplication($Application) {
    <# 사람의 문서가 남지 않은 앱을 끈다. 쥔 COM 참조가 남으면 파워포인트는 Quit 을 받고도 빈 창으로 남아, 참조를 다 놓은 뒤 떠 있는 그
       앱마다 아직 사람의 문서가 0 으로 답하는 것(Measure-PersonDocuments — 보호된 보기 창도 센다)을 한 번 더 끈다 #>
    try { $Application.Quit() } catch { }
    Release-ComObject $Application
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
    Start-Sleep -Milliseconds 1000
    foreach ($again in @(Get-RunningOfficeApps -Kind $App)) {
        if ((Measure-PersonDocuments -Application $again -Kind $App) -eq 0) { try { $again.Quit() } catch { } }
        Release-ComObject $again
    }
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}

# 종료 값(창의 상태 → 값)은 곁의 값 파일 close.json 이 든다 — 부르는 쪽(ecm_windows.py)이 같은 파일에서 읽어 답을 가른다. 못 읽으면 던진다(깨진 설치)
$CLOSE_EXIT = (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'close.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).exit

function Write-Result([bool]$Found, [bool]$Closed, [bool]$Quit, [int]$Left, $Others = @()) {
    Write-Output (@{ found = $Found; closed = $Closed; quit = $Quit; left = $Left; others = @($Others) } | ConvertTo-Json -Compress)
}

$found = Find-OpenDocument -Kind $App -Path $Path -WaitSeconds $WaitSeconds
if ($null -eq $found) { Write-Result $false $false $false -1; exit $CLOSE_EXIT.'not-found' }
$application, $match = $found.Application, $found.Document
if ($RequireClean -and -not (Test-Clean $match)) {
    Release-ComObject $match; Release-ComObject $application
    Write-Result $true $false $false -1
    exit $CLOSE_EXIT.dirty
}
try {
    try { $match.Saved = $true } catch { }   # 고침은 앞서 저장됐거나 버릴 것이다 — 닫기는 늘 묻지 않고
    if ($App -eq 'PPT') { $match.Close() } else { $match.Close($false) }
    Release-ComObject $match
    # 사람의 문서 세기는 세션 조각 한 자리다 — 숨은 개인 매크로 통합 문서는 안 세고 보호된 보기 창은 센다. 못 셌으면 -1
    $left = Measure-PersonDocuments -Application $application -Kind $App
    # 못 셌으면(-1) 안 끈다 — 남은 앱은 사람이 끌 수 있지만 닫힌 사람의 문서는 못 되돌린다
    $quit = ($left -eq 0)
    $others = @()
    # 앱을 안 끈 까닭을 사람이 알게 남은 이름(보호된 보기 창 포함)을 낸다 — 못 물으면 이름 없이
    if (-not $quit -and $left -gt 0) { try { $others = Get-PersonDocumentNames -Application $application -Kind $App } catch { } }
    if ($quit) { Stop-EmptyApplication $application } else { Release-ComObject $application }
    Write-Result $true $true $quit $left $others
    exit $CLOSE_EXIT.closed
} catch {
    Release-ComObject $application
    Write-Output ('닫다가 실패했다: ' + $_.Exception.Message)
    exit 1
}
