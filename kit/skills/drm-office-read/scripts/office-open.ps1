<#
    오피스 씨앗 — 열기: 새로 연 문서인가를 든 세션(Open-OwnedDocument · Close-OwnedDocument) · 읽기 전용 열기와 여는 실패의
    갈래(Get-OpenFailure). 함수만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-open.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-open.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-open.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

# ── 열기 — 새로 연 것인가를 든 세션을 낸다(아래 Open-OwnedDocument). 읽는 입구는 읽기 전용(입히는 손의 쓰기 열기는 change_doc.ps1) ─────
# 저장은 하지 않는다 — ReadOnly 를 켜야 원본에 쓰기 잠금이 안 걸리고 DRM 이 수정으로 보지 않는다. 사람이 연 것을 돌려받았으면 닫지도 않는다

function Open-ReadDocument {
    <# 문서 열기(Open-OwnedDocument)를 부르고, 앱이 그 파일을 못 열었으면 예외에 표지($OPEN_FAILED_KEY)를 달아 다시 던진다 — 부르는 쪽이
       「앱이 파일을 못 열었다」와 「연 뒤에 진 것」(없는 시트 · 범위 밖 쪽)을 가른다. 오피스 문서 #>
    param([string]$Kind, $Collection, [scriptblock]$Open)
    try { return (Open-OwnedDocument -Kind $Kind -Collection $Collection -Open $Open) }
    catch { $_.Exception.Data[$OPEN_FAILED_KEY] = $true; throw }
}

function Get-OpenFailure($ErrorRecord) {
    <# 읽다 진 실패 하나를 갈래 낱말 하나로 — Stalled(멈춤 지킴이 끊었다 · $STALL_KEY 표지) · AppGone(앱이 열다 끝났다 — COM 이 끊긴 꼴
       $RPC_GONE_HRESULTS, 또는 멈춤 지킴이 본 그 앱 번호가 끝났다는 $APP_GONE_KEY 표지) · Unopened(앱이 파일을 못 열었다 · $OPEN_FAILED_KEY
       표지) · Other. 형 있는 표지와 HResult 로 가르고 오류 글은 안 본다 — 끝난 앱의 오류는 열기 중에 나면 「못 열었다」 표지도 달고 와 그
       앞에서 가른다. 셈 #>
    $exception = $ErrorRecord.Exception
    $marks = $exception.Data
    if ($marks -and $marks.Contains($STALL_KEY)) { return 'Stalled' }
    if ((Test-RpcGone $exception) -or ($marks -and $marks.Contains($APP_GONE_KEY))) { return 'AppGone' }
    if ($marks -and $marks.Contains($OPEN_FAILED_KEY)) { return 'Unopened' }
    return 'Other'
}

function Test-RpcGone($Exception) {
    <# 그 예외(감싼 안쪽까지)가 앱이 끝나 COM 이 끊긴 꼴($RPC_GONE_HRESULTS)인가. 셈 #>
    for ($e = $Exception; $e; $e = $e.InnerException) { if ($RPC_GONE_HRESULTS -contains $e.HResult) { return $true } }
    return $false
}

function Assert-WordDocument($Document) {
    <# 워드가 연 것이 문서인가 — 워드는 못 알아본 파일(감긴 봉투 · 변환 못 한 PDF)을 오류 없이 글자 파일로 주워 담는다. 워드가 제가 무엇으로
       읽었나 적어 두는 SaveFormat 이 글자 파일 꼴($WD_TEXTISH_FORMATS)이면 「못 열었다」 표지($OPEN_FAILED_KEY)를 달아 던진다 — 성공으로
       세면 봉투의 바이트가 글 · 평문 파일로 나간다. 못 읽으면 문서로 본다(던지지 않는다) #>
    $format = $null
    try { $format = [int]$Document.SaveFormat } catch { return }
    if ($WD_TEXTISH_FORMATS -contains $format) {
        $failure = [System.InvalidOperationException]::new("워드가 문서로 못 열고 글자 파일로 주워 담았다(SaveFormat $format) — 성공으로 세지 않는다")
        $failure.Data[$OPEN_FAILED_KEY] = $true
        throw $failure
    }
}

function Open-ReadOnlyWord {
    <# 워드 문서(PDF 포함)를 읽기 전용으로 연다 — 경로 · ConfirmConversions=$false · ReadOnly=$true, -OffRecent 면 AddToRecentFiles=$false
       까지. 워드가 문서로 못 열고 글자 파일로 주워 담았으면(Assert-WordDocument) 제가 연 그것을 닫고 「못 열었다」 표지로 던진다 —
       워드를 읽기로 여는 길(읽을 글 · 구조 한 장 · 벗기기 · 쪽 그림)이 다 여기를 지난다. 워드 문서 #>
    param($App, [string]$LiteralPath, [bool]$OffRecent = $false)
    $open = if ($OffRecent) { { $App.Documents.Open($LiteralPath, $false, $true, $false) } } else { { $App.Documents.Open($LiteralPath, $false, $true) } }
    $session = Open-ReadDocument -Kind 'Word' -Collection $App.Documents -Open $open
    try { Assert-WordDocument $session.Document }
    catch { Close-OwnedDocument $session; throw }
    return $session
}

function Open-ReadOnlyBook {
    <# 통합문서를 읽기 전용으로 연다 — 경로 · UpdateLinks=0 · ReadOnly=$true. 엑셀 #>
    param($App, [string]$LiteralPath)
    return (Open-ReadDocument -Kind 'Excel' -Collection $App.Workbooks -Open { $App.Workbooks.Open($LiteralPath, $XL_NO_LINK_UPDATE, $true) })
}

function Open-ReadOnlyDeck {
    <# 덱을 읽기 전용으로 연다 — 경로 · ReadOnly=$true · Untitled=$false · WithWindow(쇼를 띄울 때만 창과 함께). 파워포인트 #>
    param($App, [string]$LiteralPath, [bool]$WithWindow = $false)
    return (Open-ReadDocument -Kind 'PPT' -Collection $App.Presentations -Open { $App.Presentations.Open($LiteralPath, $true, $false, $WithWindow) })
}

function Open-OwnedDocument {
    <# $Open 으로 문서를 열고, 열기 전후 $Collection 의 수로 새로 연 것인지 가린다. 새로 열었으면 Owned 가 참 —
       사람이 이미 연 문서를 돌려받았으면 거짓이고, 그 문서에는 Saved 를 안 찍는다. 수를 하나라도 못 받았으면($null — 아래 「사람의 문서」
       머리의 ⚠) 새로 열었다고 못 하니 거짓이다(안전한 쪽 — 남은 숨은 문서는 정리할 수 있지만 닫힌 사람의 고침은 못 되돌린다) #>
    param([ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, $Collection, [scriptblock]$Open)
    $before = $Collection.Count
    $doc = & $Open
    $after = $Collection.Count
    $owned = ($null -ne $before -and $null -ne $after -and [int]$after -gt [int]$before)
    if ($owned) { try { $doc.Saved = $true } catch { } }
    return [pscustomobject]@{ Kind = $Kind; Document = $doc; Owned = $owned }
}

function Close-OwnedDocument($Session) {
    <# 새로 연 문서만 저장하지 않고 닫는다. 사람의 문서는 COM 참조만 놓는다 #>
    if (-not $Session -or $null -eq $Session.Document) { return }
    if ($Session.Owned) {
        try { $Session.Document.Saved = $true } catch { }
        if ($Session.Kind -eq 'PPT') { try { $Session.Document.Close() } catch { } }      # 인자가 없다
        else { try { $Session.Document.Close($false) } catch { } }                        # SaveChanges=$false
    }
    Release-ComObject $Session.Document
    $Session.Document = $null
}
