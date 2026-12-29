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
    <# 워드 문서(PDF 포함)를 읽기 전용으로 연다 — 경로 · ConfirmConversions=$false · ReadOnly=$true · 빈 암호 넷(문서 · 서식 · 쓰기 둘) ·
       Revert=$false, -OffRecent 면 AddToRecentFiles=$false, -Hidden 이면 Visible=$false 까지. 워드가 문서로 못 열고 글자 파일로 주워
       담았으면(Assert-WordDocument) 제가 연 그것을 닫고 「못 열었다」 표지로 던진다 — 워드를 읽기로 여는 길이 다 여기를 지난다. 워드 문서.
       ⚠ 빈 암호를 준다 — 암호 걸린 문서가 숨은 워드에 암호 창을 띄우지 않고 곧 지게 한다(안 주면 그 창이 입력을 기다려 멈춤 지킴이 끊을
         때까지 매달린다)
       ⚠ -Hidden 은 창이 안 드는 읽기만 준다 — 문서 창 없이 열려, 창 · 쪽 모양을 쓰는 손(쪽 그림)은 못 쓴다. 사람의 워드에 붙은 판에서 연
         문서가 사람 눈앞에 안 선다
       안 주는 자리 인자(AddToRecentFiles · Format · Encoding)는 [Type]::Missing 으로 비워 워드의 기본값을 탄다 #>
    param($App, [string]$LiteralPath, [bool]$OffRecent = $false, [bool]$Hidden = $false)
    $recent = if ($OffRecent) { $false } else { [Type]::Missing }
    $open = { $App.Documents.Open($LiteralPath, $false, $true, $recent, '', '', $false, '', '', [Type]::Missing, [Type]::Missing, (-not $Hidden)) }
    $session = Open-ReadDocument -Kind 'Word' -Collection $App.Documents -Open $open
    try { Assert-WordDocument $session.Document }
    catch { Close-OwnedDocument $session; throw }
    return $session
}

# ── PDF 변환 안내창 — 워드가 PDF 를 처음 변환할 때 띄우는 안내창을 끄는 사용자 값($WORD_PDF_QUIET_NAME). 숨은 워드가 그 창에 갇히면 입력을
# 기다리며 멈춘다. 값은 사람의 워드 동작도 바꾸므로 심을지는 부르는 쪽이 고른다 — 물어서 없으면 던지기(Assert-WordPdfQuiet) · 없을 때만
# 심기(Initialize-WordPdfQuiet). 워드는 이 값을 시작할 때 읽어, 심기는 워드를 띄우기 전에 불러야 그 판에 듣는다 ─────

function Get-WordOptionsKeys {
    <# $OFFICE_USER_ROOT 아래 워드 사용자 옵션 키($WORD_OPTIONS_KEY)가 있는 판마다 그 키. 판 번호를 박지 않는 까닭 — 오피스가 판을 올리면
       박은 자리는 조용히 아무 일도 안 한다. 조회(레지스트리) #>
    foreach ($installed in @(Get-ChildItem -LiteralPath $OFFICE_USER_ROOT -ErrorAction SilentlyContinue)) {
        $key = $WORD_OPTIONS_KEY -f $installed.PSChildName
        if (Test-Path -LiteralPath $key) { $key }
    }
}

function Assert-WordPdfQuiet {
    <# 워드로 PDF 를 열기 전에 부른다 — 그 워드(-App)의 판에서 안내창 값이 1 이 아니면 $WORD_PDF_LOUD 로 던진다. 심지 않는다. 판을 못 물으면
       $WORD_VERSION_FALLBACK 의 키를 본다. -Remedy 는 받는 쪽이 아는 고치는 길(그 값을 심는 설치 따위) 한 마디로, 말의 손 고침 앞에 선다.
       조회(앱 · 레지스트리) #>
    param($App, [string]$Remedy = '')
    $version = $WORD_VERSION_FALLBACK
    try { $version = [string]$App.Version } catch { }
    $key = $WORD_OPTIONS_KEY -f $version
    $value = $null
    try { $value = (Get-ItemProperty -LiteralPath $key -Name $WORD_PDF_QUIET_NAME -ErrorAction Stop).$WORD_PDF_QUIET_NAME } catch { }
    if ($value -ne 1) { throw ($WORD_PDF_LOUD -f $key, $Remedy) }
}

function Initialize-WordPdfQuiet {
    <# 안내창 값이 없는 워드 판마다 1 을 심는다 — 이미 있는 값(사람이 0 으로 둔 것 포함)은 안 건드린다. 워드를 띄우기 전에 부른다. 내는
       것: 심은 키들. 못 심은 판은 넘긴다 — 정책이 쓰기를 막는 PC 에서 던지면 PDF 아닌 읽기까지 진다(못 심으면 안내창에 갇혀 멈춤 지킴이
       끊는다). 레지스트리를 고친다 #>
    foreach ($key in @(Get-WordOptionsKeys)) {
        if ($null -ne (Get-ItemProperty -LiteralPath $key -Name $WORD_PDF_QUIET_NAME -ErrorAction SilentlyContinue)) { continue }
        try {
            [void](New-ItemProperty -LiteralPath $key -Name $WORD_PDF_QUIET_NAME -Value 1 -PropertyType DWord -ErrorAction Stop)
            $key
        } catch { }
    }
}

function Open-ReadOnlyBook {
    <# 통합문서를 읽기 전용으로 연다 — 경로 · UpdateLinks=0 · ReadOnly=$true · 빈 암호 둘(문서 · 쓰기). 엑셀.
       ⚠ 빈 암호를 주는 까닭은 워드와 같다(Open-ReadOnlyWord) — 안 주면 암호 걸린 통합문서가 숨은 엑셀에 암호 창을 띄우고 멈춤 지킴이 끊을
         때까지 매달린다. 암호 없는 문서 · 쓰기 암호만 걸린 문서 · 사람이 암호를 넣어 이미 연 문서는 그대로 열린다 #>
    param($App, [string]$LiteralPath)
    $open = { $App.Workbooks.Open($LiteralPath, $XL_NO_LINK_UPDATE, $true, [Type]::Missing, '', '') }
    return (Open-ReadDocument -Kind 'Excel' -Collection $App.Workbooks -Open $open)
}

function Test-OleFile([string]$LiteralPath) {
    <# 그 파일이 OLE 복합 문서로 시작하나 — 암호 걸린 .pptx 와 옛 .ppt 의 꼴이다(암호 없는 .pptx 는 ZIP, 문서 보안이 감싼 것은 제 머리로
       시작한다). 못 읽으면 거짓. 조회(파일 앞 8 바이트) #>
    try {
        $stream = [IO.File]::Open($LiteralPath, 'Open', 'Read', 'ReadWrite, Delete')
        try { $head = New-Object byte[] 8; $read = $stream.Read($head, 0, 8) } finally { $stream.Dispose() }
        return ($read -eq 8 -and [BitConverter]::ToString($head) -eq $OLE_MAGIC)
    } catch { return $false }
}

function Open-ReadOnlyDeck {
    <# 덱을 읽기 전용으로 연다 — 경로 · ReadOnly=$true · Untitled=$false · WithWindow(쇼를 띄울 때만 창과 함께). 파워포인트.
       ⚠ 파워포인트의 열기에는 암호 인자가 없어, 암호가 걸렸을 수 있는 파일(Test-OleFile)만 경로 뒤에 틀린 암호를 붙여($PPT_NO_PASSWORD) 암호
         창을 띄우지 않고 곧 지게 한다. 암호 없는 옛 .ppt 와 사람이 이미 연 덱은 그 꼬리가 있어도 그대로 열린다 #>
    param($App, [string]$LiteralPath, [bool]$WithWindow = $false)
    $name = if (Test-OleFile $LiteralPath) { $LiteralPath + $PPT_NO_PASSWORD } else { $LiteralPath }
    return (Open-ReadDocument -Kind 'PPT' -Collection $App.Presentations -Open { $App.Presentations.Open($name, $true, $false, $WithWindow) })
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
