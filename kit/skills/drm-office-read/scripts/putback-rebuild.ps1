<#
    문서의 내용을 평문 파일 하나의 것으로 통째로 간다(`rebuild`) — 워드의 머리글과 덱의 마스터처럼 열린 문서의 무엇이 남나, 엑셀의 피벗 · 차트 · 표 · 입력 규칙 · 조건부 서식을 잃게 되면 사람의 답을 받기 전에는 멈추기, 들이다 멈추면 옛 판으로
    되돌리기가 여기서 정해진다. 앱마다 손 하나 (Set-WorkbookFrom · Set-DeckFrom · Set-BodyFrom)를 Invoke-Rebuild 가 고른다. 함수와 값만 든다. 앞에 실릴 조각: office-values.ps1 ·
    putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · putback-excel.ps1.

    ops — {"rebuild": 평문 파일 경로 | null, "drop_pivots": 참 · 거짓, "drop_design": 참 · 거짓}
      - 열린 문서의 내용을 평문 파일 하나의 것으로 통째로 갈아 끼운다. 엑셀은 그 파일의 시트를 차례 · 이름 ·
        숨김 그대로 세우고 옛 시트 · 통합 문서 이름을 걷는다 — 시트 사이 수식과 그 파일의 이름은 이 통합 문서 안을 가리킨다. 파워포인트는
        그 파일의 장(메모까지)을 차례대로 세우고 옛 장 · 구역을 걷는다 — 장은 열린 덱의 마스터 · 장 크기를 입는다(그 파일의 마스터와
        장마다 칠한 바탕은 안 따라온다). 워드는 본문을 그 파일의 본문으로 갈아 낸다 — 머리글 · 쪽 설정(끝 구역)과 같은 이름의 스타일은 열린
        문서의 것이 남고, 끝 구역이 아닌 구역도 다 그 끝 구역의 쪽 설정을 입는다(구역마다 쪽 설정이 다른 문서의 한 절은 body 로 고친다).
        엑셀에 피벗이 있으면 ``drop_pivots`` 가 참일 때만, 옛 시트에 차트 · 표 · 그림 · 도형 · 메모 · 입력 규칙 · 조건부 서식이 있으면
        ``drop_design`` 이 참일 때만 갈아 끼운다(새 파일은 그것들을 못 싣고 옛 시트째 걷힌다 — 무엇을 잃나를 대며 멈춘다)
      - 새 것을 다 들인 뒤에야 옛 것을 걷고, 들이다 멈추면 들인 것을 걷어 문서를 옛 판으로 되돌린다
      - 못 고칠 까닭: drop_pivots · drop_design 만 왔다 · 엑셀이 아닌데 drop_design · 갈아 끼울 파일이 없다 · 비었다 ·
        그 앱의 꼴이 아니다(문서 없이), 엑셀 구조 보호 · 사라질 피벗 · 사라질 꾸밈 · 엑셀 날짜의 기준(1900 · 1904)이 다르다(문서 안)
#>

$REBUILD_FILE_TERMS = @('갈아 끼울', '받는다')   # 까닭 글이 갈아 끼울 파일을 이르는 말 — (파일 앞, 받는 꼴의 끝)
$XL_FORMULAS = -4123               # 엑셀 찾기 — 수식 글에서
$XL_PART = 2                       # 엑셀 찾기 — 칸 글의 일부
# 앱마다 갈아 끼우는 손. ⚠ PowerShell 변수 이름은 대소문자를 안 가린다 — 손 안의 지역 이름과 겹치지 않게 짓는다
$REBUILD_HAND = @{ 'Excel' = 'Set-WorkbookFrom'; 'PPT' = 'Set-DeckFrom'; 'Word' = 'Set-BodyFrom' }
# 엑셀을 통째로 갈면 사라질 사람의 꾸밈이 있을 때 — {0} 그 꾸밈(Get-DesignLoss). 새 파일은 차트 · 표 · 그림 · 메모 · 입력 규칙 · 조건부 서식을 옛 시트째 걷는다
$REBUILD_DESIGN_LOSS = '통째로 갈아 끼우면 사람이 꾸민 {0} 가 옛 시트와 함께 사라진다 — 자료만 새로 채우려면 fill 로 꾸민 영역에 값 · 수식만 ' +
                       '붓는다(꾸밈이 그대로 남는다). 새 모양을 받아들인다고 사람이 답했으면 drop_design 을 참으로 다시 부른다'

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-RebuildSpec($Raw) {
    <# ops JSON 의 rebuild · drop_pivots · drop_design → @{ Rebuild(전체 경로 · 없으면 빈 글자); DropPivots; DropDesign } #>
    return @{ Rebuild = (ConvertTo-FullPath $Raw.rebuild); DropPivots = [bool]$Raw.drop_pivots; DropDesign = [bool]$Raw.drop_design }
}

function Get-RebuildRefusal($Ops, [string]$Kind) {
    <# drop_pivots · drop_design 의 짝 · 갈아 끼울 파일(있나 · 비었나 · 그 앱의 꼴인가)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null.
       drop_design 은 sheets 의 짝이기도 해 이 줄이 그 짝을 함께 가린다(이 줄은 세 앱이라 drop_design 만 온 판에도 늘 실린다) #>
    if ($Ops.DropPivots -and -not $Ops.Rebuild) { return 'drop_pivots 는 rebuild 와 함께만 준다 — 통째로 갈아 끼우며 피벗을 버려도 된다는 답이다' }
    if ($Ops.DropDesign -and -not $Ops.Rebuild -and -not $Ops.Sheets) {
        return 'drop_design 은 rebuild · sheets 와 함께만 준다 — 갈아 끼우며 사람이 꾸민 것을 버려도 된다는 답이다'
    }
    if ($Ops.DropDesign -and $Kind -ne 'Excel') { return 'drop_design 은 엑셀 문서에만 준다 — 그 답을 묻는 갈아 끼우기는 엑셀뿐이다' }
    return (Get-PlainFileRefusal @(@($Ops.Rebuild) | Where-Object { $_ }) $REBUILD_FILE_TERMS $Kind)
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Rebuild($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 그 앱의 갈아 끼우는 손($REBUILD_HAND)을 부르고 고친 것 한 줄을 ``Run.Applied`` 에
       더한다. 손은 (앱, 문서, 파일, 걸음 판 ``Run.State`` @{ reached; window })을 받아 무엇으로 갈아 끼웠나 한 줄을 낸다 — reached 는
       어디까지 갔나의 글, window 는 창의 상태($WINDOW_*)다. 엑셀은 구조 보호 · 사라질 피벗(``drop_pivots`` 가 참이 아니면) ·
       사라질 꾸밈 · 날짜의 기준을 손대기 전에 가리고 물음 창을 끈 채 갈아 끼운다 #>
    if ($App -eq 'Excel') {
        $why = Get-StructureRefusal $Document
        if ($why) { return $why }
        if (-not $Ops.DropPivots) { $why = Get-PivotLossRefusal $Document; if ($why) { return $why } }
        if (-not $Ops.DropDesign) {
            $lost = @(Get-DesignLoss $Document $null $true)
            if ($lost.Count) { return ($REBUILD_DESIGN_LOSS -f ($lost -join ' · ')) }
        }
        $why = Invoke-ExcelQuiet $Application { Get-RebuildDateRefusal $Application $Document $Ops.Rebuild }
        if ($why) { return $why }
        $where = Invoke-ExcelQuiet $Application { & $REBUILD_HAND[$App] $Application $Document $Ops.Rebuild $Run.State }
    } else {
        $where = & $REBUILD_HAND[$App] $Application $Document $Ops.Rebuild $Run.State
    }
    return (Add-HandAnswer $Run 'rebuild' @{ Where = $where } @{ file = $Ops.Rebuild })
}

function Get-RebuildDateRefusal($Application, $Document, [string]$File) {
    <# 갈아 끼울 통합 문서(``File``)의 날짜 기준이 이 문서와 다르면 까닭(글자), 같으면 $null(Get-DateBaseRefusal) — 임시 사본으로 열어 묻고 닫는다.
       못 열면 $null 이다 — 들이는 걸음이 같은 까닭으로 멈추고 되돌린다. 문서를 안 건드린다 #>
    $source = $null
    try { $source = Open-SourceCopy $Application $File } catch { return $null }
    try { return (Get-DateBaseRefusal $Document $source.Book.Date1904 (Get-FileLabel $REBUILD_FILE_TERMS[0] $File)) } finally { Close-SourceCopy $source }
}

function Get-PivotLossRefusal($Document) {
    <# 엑셀을 통째로 갈아 끼우면 사라질 피벗이 있나 — 있으면 까닭(글자), 없으면 $null. 사람이 필터를 바꿔 가며 보던 것이라 말없이 잃으면
       안 된다. 문서를 안 건드린다 #>
    $pivots = @(Get-AllPivots $Document)
    if (-not $pivots.Count) { return $null }
    $where = (@($pivots | ForEach-Object { $_.Sheet }) | Select-Object -Unique) -join ' · '
    return "피벗 $($pivots.Count) 개($where)가 있어 통째로 갈아 끼우면 사라진다 — 데이터 시트만 바꾸면 sheets 로 그 시트만 " +
           '갈아 끼운다(피벗은 남아 원본을 다시 건다). 피벗을 버려도 된다고 사람이 답했으면 drop_pivots 를 참으로 다시 부른다'
}

# ── 앱마다 갈아 끼우는 손 — 엑셀 · 파워포인트 손은 새 것을 다 들인 뒤에야 옛 것을 걷고, 들이다 멈추면 들인 것을 걷어 창의 문서를 옛 판으로
# 되돌린 뒤 다시 던진다. 워드 손은 한 걸음이라 되돌릴 걸음이 없다. 저장은 손이 안 한다 — 입구가 끝에 한 번 한다 ─────────────────

function Remove-BookNames($Document) {
    <# 통합 문서 범위의 이름을 걷는다 — 남기면 새 파일의 같은 이름이 들어올 때 옛 뜻이 이겨 옛 시트를 걷는 순간 #REF! 가 된다.
       앱이 걷기를 거절하는 숨은 이름은 둔다 #>
    foreach ($n in @($Document.Names)) {
        if ($n.Name -notmatch '!') { try { $n.Delete() } catch { } }
        Release-ComObject $n
    }
}

function Find-SourceRef($Document, [string]$SourceName) {
    <# 그 파일(통합 문서 이름 ``SourceName``)을 가리키는 이름 · 수식 칸 · 차트 계열의 처음 하나 — 자리(글자), 없으면 빈 글자 #>
    $mark = "[$SourceName]"
    foreach ($n in @($Document.Names)) {
        $hit, $name = ([string]$n.RefersTo).Contains($mark), $n.Name
        Release-ComObject $n
        if ($hit) { return "이름 $name" }
    }
    $charts = @()
    foreach ($ws in @($Document.Worksheets)) {
        $cell = $ws.UsedRange.Find($mark, [Type]::Missing, $XL_FORMULAS, $XL_PART)
        if ($null -ne $cell) { return $ws.Name + '!' + $cell.Address($false, $false) }
        foreach ($o in @($ws.ChartObjects())) { $charts += @{ Where = "$($ws.Name) 의 차트"; Chart = $o.Chart } }
    }
    foreach ($c in @($Document.Charts)) { $charts += @{ Where = "차트 시트 $($c.Name)"; Chart = $c } }
    foreach ($c in $charts) {
        foreach ($s in @($c.Chart.SeriesCollection())) {
            $formula = ''
            try { $formula = [string]$s.Formula } catch { }   # 계열 꼴에 따라 수식을 못 읽는 것이 있다 — 그런 계열은 칸을 안 가리킨다
            if ($formula.Contains($mark)) { return $c.Where }
        }
    }
    return ''
}

function Undo-WorkbookFrom($Document, $Old, $Names) {
    <# 들인 시트(맨 앞의 늘어난 수)를 걷고 옛 시트 이름 · 통합 문서 이름을 되돌린다 — 다 되돌렸으면 $true #>
    try {
        for ($i = $Document.Sheets.Count - $Old.Count; $i -ge 1; $i--) { $Document.Sheets.Item($i).Delete() }
        for ($i = 1; $i -le $Old.Count; $i++) {
            $s = $Document.Sheets.Item($i)
            if ($s.Name -ne $Old[$i - 1]) { $s.Name = $Old[$i - 1] }
            Release-ComObject $s
        }
        Remove-BookNames $Document
        $whole = $true
        foreach ($n in $Names) {
            # 이름마다 따로 — 앱이 걷기를 거절해 남아 있는 숨은 이름(_xlfn. 따위)은 다시 세우기도 거절한다. 남아 있으면 되돌린 것이다
            try { Release-ComObject ($Document.Names.Add($n.Name, $n.RefersTo, $n.Visible)) }
            catch { if (-not (@($Document.Names | ForEach-Object { $_.Name }) -contains $n.Name)) { $whole = $false } }
        }
        return $whole
    } catch { return $false }
}

function Remove-OldSheets($Document, [int]$Keep) {
    <# 맨 앞 ``Keep`` 개 뒤의 시트 — 비켜 선 옛 시트 — 를 걷는다 #>
    for ($i = $Document.Sheets.Count; $i -gt $Keep; $i--) { $Document.Sheets.Item($i).Delete() }
}

function Show-FirstSheet($Document, [int]$Count) {
    <# 맨 앞 ``Count`` 개 시트 가운데 처음 보이는 것을 앞에 세우고 그 이름들을 낸다 — 창이 새 내용을 보이게(못 세워도 내용은 섰다) #>
    $sheets = @(1..$Count | ForEach-Object { $Document.Sheets.Item($_) })
    $first = $sheets | Where-Object { $_.Visible -eq $XL_SHEET_VISIBLE } | Select-Object -First 1
    if ($null -ne $first) { try { [void]$first.Activate() } catch { } }
    return @($sheets | ForEach-Object { $_.Name })
}

function Set-WorkbookFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 통합 문서의 시트와 통합 문서 이름을 그 파일의 것으로 갈아 끼운다 — 옛 것을 비켜 세우고 새 것을 들인 뒤, 새 파일을 가리키는 것이
       하나도 없을 때만 옛 시트를 걷는다. 들이다 멈추면 옛 판으로 되돌린다 #>
    $old = @($Document.Sheets | ForEach-Object { $_.Name })   # 되돌릴 때의 옛 시트 이름 · 통합 문서 이름
    $names = @(Get-BookNames $Document)
    $clean = Test-Clean $Document
    try {
        $Progress.window = $WINDOW_TOUCHED
        $Progress.reached = '옛 시트 이름을 비켜 세우는 중'
        Move-OldSheetsAside $Document
        Remove-BookNames $Document
        $count = Import-SourceSheets $Application $Document $File
        $Progress.reached = "새 시트 $count 개를 들였다"
        $left = Find-SourceRef $Document ([IO.Path]::GetFileName($File))
        if ($left) { throw "새 시트가 그 파일을 바깥으로 가리킨다($left)" }
        if (-not (Remove-OrphanLink $Document ([IO.Path]::GetFullPath($File)))) { throw '그 파일로 가는 연결 표를 못 걷었다' }
    } catch {
        if ($Progress.window -eq $WINDOW_TOUCHED) { [void](Invoke-Undo $Document $clean $Progress { Undo-WorkbookFrom $Document $old $names } $true) }
        throw
    }
    $Progress.reached = "새 시트 $count 개를 들이고 옛 시트를 걷는 중"
    Remove-OldSheets $Document $count
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = "새 시트 $count 개를 들이고 옛 시트 $($old.Count) 개를 다 걷었다"
    $shown = Show-FirstSheet $Document $count
    return "시트 $count 개($($shown -join ' · ')) — 옛 시트 $($old.Count) 개를 걷었다"
}

function Undo-DeckFrom($Document, [int]$Old) {
    <# 끝에 들인 장(옛 장 수 ``Old`` 를 넘는 것)을 걷는다 — 장 수가 옛 수면 $true #>
    try {
        while ($Document.Slides.Count -gt $Old) { $Document.Slides.Item($Document.Slides.Count).Delete() }
        return [int]$Document.Slides.Count -eq $Old
    } catch { return $false }
}

function Set-DeckFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 덱의 장을 그 파일의 장으로 갈아 끼운다 — 그 파일의 장(메모까지)을 끝에 들인 뒤 옛 장과 구역을 걷는다. 들인 장은 이 덱의
       마스터 · 장 크기를 입는다 #>
    $old = [int]$Document.Slides.Count
    $clean = Test-Clean $Document
    try {
        $Progress.window = $WINDOW_TOUCHED
        $Progress.reached = '새 장을 들이는 중'
        $added = [int]$Document.Slides.InsertFromFile($File, $old)
        if ($added -lt 1) { throw '그 파일에 장이 없다' }
        $Progress.reached = "새 장 $added 장을 들였다"
    } catch {
        if ($Progress.window -eq $WINDOW_TOUCHED) { [void](Invoke-Undo $Document $clean $Progress { Undo-DeckFrom $Document $old } $MSO_TRUE) }
        throw
    }
    $Progress.reached = "새 장 $added 장을 들이고 옛 장을 걷는 중"
    for ($i = 1; $i -le $old; $i++) { $Document.Slides.Item(1).Delete() }
    # 옛 덱의 구역 — 남기면 새 장이 옛 끝 구역의 이름 아래 선다. 그 파일의 구역은 장을 들일 때 안 따라온다
    $sections = $Document.SectionProperties
    for ($i = $sections.Count; $i -ge 1; $i--) { $sections.Delete($i, $false) }
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = "새 장 $added 장을 들이고 옛 장 $old 장을 다 걷었다"
    return "장 $added 장 — 옛 장 $old 장을 걷었다"
}

function Set-BodyFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 문서의 본문을 그 파일의 본문으로 갈아 낸다 — 문서 전체 범위에 넣으면 그 자리를 파일이 갈아 내는 한 걸음이다. 머리글 · 쪽
       설정을 든 끝 문단 표는 열린 문서의 것이 남아 본문 끝에 빈 문단 하나가 서고, 끝 구역이 아닌 구역은 다 그 끝 구역의 쪽 설정을 입는다
       (가로 구역 · 첫 쪽 다르게도 끝 구역의 것으로 바뀐다) — 구역마다 쪽 설정이 다른 문서는 이 길로 그 꼴을 잃는다 #>
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = '본문을 갈아 내는 중'
    $Document.Content.InsertFile($File)
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = '본문을 갈아 냈다'
    return "본문 — 문단 $($Document.Paragraphs.Count) 개"
}
