<#
    엑셀 시트는 그대로 두고 이름이 같은 시트의 내용만 평문 통합 문서의 것으로 간다(`sheets`) — 그 시트를 읽는 피벗의 원본을 새 끝 행까지 다시 걸고, 입력 규칙 · 조건부 서식을 잃게 되면 사람의 답을 받기 전에는 멈추며, 피벗이나 표가 놓인 시트는 받지
    않는다. 함수와 값만 든다. 앞에 실릴 조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.

    ops — {"sheets": 평문 파일 경로 | null, "drop_design": 참 · 거짓}
      - 평문 통합 문서의 시트마다 이름이 같은 시트의 **내용**을 갈아 끼운다 — 시트는 그대로 두어 다른
        시트의 수식 · 이름이 계속 가리킨다. 그 시트를 원본으로 쓰는 피벗은 원본을 같은 열 · 새 끝 행까지 다시 걸어 새로 고친다. 자동
        필터는 풀고 갈아 끼운 뒤 조건 없이 다시 건다. 새로 고친 피벗이 이웃 칸을 덮거나 오류 칸이 새로 나면 옛 판으로 되돌리고 멈춘다.
        새 파일의 통합 문서 이름이 이 통합 문서에 다른 뜻으로 있으면 손대기 전에 멈춘다(옮긴 수식이 이 통합 문서의 뜻을 셈한다).
        갈 시트에 메모 · 입력 규칙 · 조건부 서식이 있으면 ``drop_design`` 이 참일 때만 갈아 끼운다 — 칸을 비우고 옮겨 그것들과 칸 꾸밈이 새
        파일의 것이 된다. 시트 위 차트는 남지만 계열은 옛 범위 그대로다(새 행을 안 따라간다). 그 시트를 범위로 읽는 다른 시트의 수식 · 이름 ·
        차트도 옛 범위 그대로다 — 자료 끝 행이 늘었으면 그것을 결과의 where 에 붙인다
      - 못 고칠 까닭: 시트를 갈아 끼울 파일이 없다 · 비었다 · 엑셀 꼴이 아니다(문서 없이), 엑셀 구조 보호 · 새
        파일을 못 연다 · 날짜의 기준(1900 · 1904)이 다르다 ·
        차트 시트 · 없는 시트 · 보호 · 피벗이 놓인 시트 · 표가 든 시트 · 피벗 원본 · 머리 · 이름의 다른 뜻 · 사라질 꾸밈(문서 안)
#>

$SHEETS_FILE_TERMS = @('시트를 갈아 끼울', '받는다')   # 까닭 글이 시트를 갈아 끼울 파일을 이르는 말 — (파일 앞, 받는 꼴의 끝)
# 새 시트의 끝 행이 늘었을 때 결과에 붙는 말 — {0} 시트마다 「이름 옛 끝 행 → 새 끝 행」
$SHEETS_GREW = ' · 자료 끝 행이 늘었다({0}) — 그 시트를 옛 끝 행까지만 읽는 다른 시트의 수식 · 이름 · 차트는 새 행을 안 셈한다. 합계 범위를 확인해 cells 로 고친다'
# 갈 시트에 사람의 메모 · 입력 규칙 · 조건부 서식이 있을 때 — {0} 그 꾸밈(Get-DesignLoss). 칸을 다 비우고 새 파일의 칸을 옮겨 그것들이 사라진다
$SHEETS_DESIGN_LOSS = '시트 내용을 갈아 끼우면 사람이 꾸민 {0} 가 사라진다(칸을 비우고 새 파일의 칸을 옮긴다) — 자료만 새로 채우려면 fill 로 꾸민 ' +
                      '영역에 값 · 수식만 붓는다(꾸밈이 그대로 남는다). 새 모양을 받아들인다고 사람이 답했으면 drop_design 을 참으로 다시 부른다'

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-SheetsSpec($Raw) {
    <# ops JSON 의 sheets · drop_design → @{ Sheets(전체 경로 · 없으면 빈 글자); DropDesign } — drop_design 만 온 판은 rebuild 줄의 Check 가
       가린다 #>
    return @{ Sheets = (ConvertTo-FullPath $Raw.sheets); DropDesign = [bool]$Raw.drop_design }
}

function Get-SheetsRefusal($Ops, [string]$Kind) {
    <# 시트를 갈아 끼울 파일(있나 · 비었나 · 그 앱의 꼴인가)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null #>
    return (Get-PlainFileRefusal @(@($Ops.Sheets) | Where-Object { $_ }) $SHEETS_FILE_TERMS $Kind)
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Sheets($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 구조 보호를 손대기 전에 가리고, 물음 창을 끈 채 시트를 갈아 끼워(Set-SheetsFromFile)
       고친 것 한 줄을 ``Run.Applied`` 에 더한다. 걸음은 ``Run.State`` 에 남는다 #>
    $why = Get-StructureRefusal $Document
    if ($why) { return $why }
    $done = Invoke-ExcelQuiet $Application { Set-SheetsFromFile $Application $Document $Ops.Sheets $Run.State $Ops.DropDesign }
    return (Add-HandAnswer $Run 'sheets' $done @{ file = $Ops.Sheets })
}

function Get-HeaderText($Sheet, $Source) {
    <# 피벗 원본의 머리 줄(필드 이름들) — 탭으로 이은 글 #>
    $values = Get-CellGrid $Sheet.Range($Sheet.Cells.Item($Source.Top, $Source.Left), $Sheet.Cells.Item($Source.Top, $Source.Right)) 'Value2'
    return (@(for ($c = 1; $c -le $Source.Right - $Source.Left + 1; $c++) { [string]$values[1, $c] }) -join "`t")
}

function Get-SheetTargets($Document, $Source) {
    <# 갈아 끼울 시트들 — 이름 → @{ Name; Sheet; From(새 파일의 시트); Address(새 내용의 자리); LastRow(새 끝 행); OldLast(옛 끝 행);
       Filter(옛 자동 필터 범위 · 없으면 빈 글자); Refilter(옛 필터의 머리 줄 · 열에서 끝을 옮긴 새 범위 · 없으면 빈 글자) } 의 차례 있는
       사전, 못 할 까닭이 있으면 그 글자. 문서도 새 파일도 안 건드린다 #>
    if ($Source.Sheets.Count -ne $Source.Worksheets.Count) { return '새 파일에 차트 시트가 있다 — 데이터 시트만 든 통합 문서를 준다' }
    $targets = [ordered]@{}
    foreach ($from in @($Source.Worksheets)) {
        $name = [string]$from.Name
        $sheet = $null
        try { $sheet = $Document.Worksheets.Item($name) } catch { }
        if ($null -eq $sheet) { return "새 파일의 시트 「$name」 이 이 통합 문서에 없다 — 새 시트는 insert 로 넣는다" }
        if ($sheet.ProtectContents) { return "시트 「$name」 이 보호돼 내용을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다" }
        if ($sheet.PivotTables().Count) { return "시트 「$name」 에 피벗이 있다 — 피벗이 놓인 시트는 갈아 끼우지 않는다(데이터 시트만 준다)" }
        if ($sheet.ListObjects.Count) {
            return "시트 「$name」 에 표(ListObject)가 있다 — 표가 든 시트는 갈아 끼우지 않는다. 사람이 표를 범위로 바꾸거나 창에서 고친다"
        }
        $used = $from.UsedRange
        $last = (Get-SheetLastCell $from).Row
        $oldLast = (Get-SheetLastCell $sheet).Row
        $filter = ''; $refilter = ''
        if ($sheet.AutoFilterMode) {
            # 필터도 피벗 원본처럼 끝을 옮긴다 — 옛 필터가 아래 합계 줄을 뺐으면 새 판에서도 뺀다
            $f = $sheet.AutoFilter.Range
            $filter = [string]$f.Address($false, $false)
            $end = [Math]::Max($f.Row, $f.Row + $f.Rows.Count - 1 + $last - $oldLast)
            $refilter = [string]$sheet.Range($sheet.Cells.Item($f.Row, $f.Column),
                                             $sheet.Cells.Item($end, $f.Column + $f.Columns.Count - 1)).Address($false, $false)
        }
        $targets[$name] = @{ Name = $name; Sheet = $sheet; From = $from; Address = [string]$used.Address($false, $false)
                             LastRow = $last; OldLast = $oldLast; Filter = $filter; Refilter = $refilter }
    }
    return $targets
}

function Get-PivotGroups($Document, $Targets) {
    <# 갈아 끼울 시트(``Targets`` — Get-SheetTargets)를 원본으로 쓰는 피벗을 캐시마다 묶는다 — @{ Target; Source(옛 원본 범위);
       Bottom(새 끝 행); Tables; Version } 들, 못 할 까닭이 있으면 그 글자. 같은 캐시의 피벗은 새 캐시 하나를 함께 쓴다. 원본 끝이 옛 시트
       끝과 떨어져 있었으면(아래 합계 줄을 뺀 원본) 그 간격을 새 끝에서도 지킨다. 문서를 안 건드린다 #>
    $groups = @{}
    foreach ($p in @(Get-AllPivots $Document)) {
        # 원본을 모르는 피벗은 갈아 끼울 시트를 가리키는지도 모른다 — 손대기 전이라 거절로 낸다
        try { $source = Get-PivotSourceText $p.Table $p.Sheet } catch { return "$($_.Exception.Message) — 손대지 않았다" }
        $old = Get-PivotSourceSheet $source
        if ($null -eq $old) {
            # 범위가 아닌 원본(이름 · 표)이 갈아 끼울 시트를 가리키나 — 표가 든 시트는 대상에서 이미 빠졌다(Get-SheetTargets)
            $named = Get-SourceRows $Document $source
            if ($null -ne $named -and $Targets.Contains($named.Sheet)) {
                return "피벗 「$($p.Table.Name)」($($p.Sheet))의 원본이 이름 「$source」 이다 — 이 손은 범위로 건 원본만 다시 건다. " +
                       '사람이 원본을 범위로 바꾸거나 창에서 고친다'
            }
            continue
        }
        if (-not $Targets.Contains($old.Sheet)) { continue }
        $t = $Targets[$old.Sheet]
        $bottom = if ($old.Whole) { $t.LastRow } else { $old.Bottom + $t.LastRow - $t.OldLast }
        if ($bottom -le $old.Top) { return "새 시트 「$($t.Name)」 에 피벗 「$($p.Table.Name)」 의 머리 줄($($old.Top) 행) 아래 자료가 없다" }
        if ((Get-HeaderText $t.Sheet $old) -ne (Get-HeaderText $t.From $old)) {
            return "새 시트 「$($t.Name)」 의 $($old.Top) 행 머리가 피벗 「$($p.Table.Name)」 의 필드 이름과 다르다 — 피벗 배치가 깨진다. " +
                   '같은 자리에 같은 머리를 두고 다시 짓는다'
        }
        if (-not $groups.ContainsKey($p.Cache)) {
            $groups[$p.Cache] = @{ Target = $t; Source = $old; Bottom = $bottom; Tables = @(); Version = [int]$p.Table.PivotCache().Version }
        }
        $groups[$p.Cache].Tables += $p.Table
    }
    return , @($groups.Values)
}

function Get-ErrorCells($Sheet) {
    <# 시트의 수식 칸 가운데 오류 값인 칸의 자리(「행,열」)들 — 없으면 빈 모음. 자료 범위(Get-SheetDataRange)의 값과 수식 글을 한 번씩 받아,
       값이 오류(앱은 오류 값을 Int32 로 준다 — 수는 Double 이다)이고 수식 글이 「=」 로 서는 칸을 고른다 — 피벗 칸 · 상수 칸은 수식이 아니라,
       새로 고친 피벗이 제 안에 낸 오류(계산 필드의 #DIV/0! 따위)는 안 센다. 끝 칸을 못 세거나 값을 못 받으면 던진다 — 「없다」로 읽으면 피벗이
       새로 낸 오류를 되돌리는 가드가 눈을 감는다. 자료 범위는 끝 칸이 차 있어 빈 값은 앱이 안 준 것이다(Get-CellGrid -Required) #>
    $range = Get-SheetDataRange $Sheet
    if ($null -eq $range) { return @() }
    $values = Get-CellGrid $range 'Value2' -Required
    $formulas = Get-CellGrid $range 'Formula' -Required
    return @(for ($r = 1; $r -le $values.GetLength(0); $r++) {
        for ($c = 1; $c -le $values.GetLength(1); $c++) {
            if ($values[$r, $c] -is [int] -and ([string]$formulas[$r, $c]).StartsWith('=')) { "$r,$c" }
        }
    })
}

function Get-Neighbours($Sheet) {
    <# 피벗이 놓인 시트의 피벗 밖 칸을 떠 둔다 — @{ Sheet; Cells(「행,열」 → 수식 글); Formats(「행,열」 → 표시 형식); Top; Left; Bottom;
       Right(그 칸들의 테두리); Errors(오류 칸 자리들) }. 피벗 칸은 새로 고치면 바뀌는 것이 맞아 안 뜬다. 표시 형식은 되돌릴 때 글자
       칸이 수로 서지 않게 수식 글보다 먼저 세운다 #>
    $boxes = @(foreach ($pt in @($Sheet.PivotTables())) {
        $r = $pt.TableRange2
        @{ T = $r.Row; L = $r.Column; B = $r.Row + $r.Rows.Count - 1; R = $r.Column + $r.Columns.Count - 1 }
    })
    $range = Get-SheetDataRange $Sheet   # 끝 칸을 못 세면 던진다 — 떠 두지 못한 둘레는 되돌리기 가드가 못 본다(Get-PivotShots 가 거절로 낸다)
    $formulas = if ($null -eq $range) { $null } else { Get-CellGrid $range 'Formula' }
    $rows, $cols = $(if ($null -eq $formulas) { 0, 0 } else { $formulas.GetLength(0), $formulas.GetLength(1) })
    $cells = @{}
    $formats = @{}
    $edge = @{ Top = [int]::MaxValue; Left = [int]::MaxValue; Bottom = 0; Right = 0 }
    for ($row = 1; $row -le $rows; $row++) {
        for ($col = 1; $col -le $cols; $col++) {
            $value = $formulas[$row, $col]
            if ($null -eq $value -or [string]$value -eq '') { continue }
            $inside = $false
            foreach ($b in $boxes) { if ($row -ge $b.T -and $row -le $b.B -and $col -ge $b.L -and $col -le $b.R) { $inside = $true; break } }
            if ($inside) { continue }
            $cells["$row,$col"] = [string]$value
            $formats["$row,$col"] = $Sheet.Cells.Item($row, $col).NumberFormat
            $edge.Top = [Math]::Min($edge.Top, $row); $edge.Left = [Math]::Min($edge.Left, $col)
            $edge.Bottom = [Math]::Max($edge.Bottom, $row); $edge.Right = [Math]::Max($edge.Right, $col)
        }
    }
    return @{ Sheet = $Sheet; Cells = $cells; Formats = $formats; Top = $edge.Top; Left = $edge.Left; Bottom = $edge.Bottom; Right = $edge.Right
              Errors = @(Get-ErrorCells $Sheet) }
}

function Get-FormulaGrid($Shot) {
    <# 떠 둔 칸들의 테두리 안의 지금 수식 글 — (행, 열) 로 읽는 scriptblock. 칸마다 앱에 묻지 않고 한 번에 읽는다 #>
    $sheet = $Shot.Sheet
    $grid = Get-CellGrid $sheet.Range($sheet.Cells.Item($Shot.Top, $Shot.Left), $sheet.Cells.Item($Shot.Bottom, $Shot.Right)) 'Formula'
    return { param($row, $col) [string]$grid[($row - $Shot.Top + 1), ($col - $Shot.Left + 1)] }.GetNewClosure()
}

function Get-ChangedCells($Shot) {
    <# 떠 둔 칸 가운데 지금 수식이 떠 둔 것과 다른 칸들 — 칸마다 @{ Key; Row; Col } #>
    if (-not $Shot.Cells.Count) { return }
    $now = Get-FormulaGrid $Shot
    foreach ($key in $Shot.Cells.Keys) {
        $row, $col = [int[]]($key -split ',')
        if ((& $now $row $col) -ne $Shot.Cells[$key]) { @{ Key = $key; Row = $row; Col = $col } }
    }
}

function Find-Collision($Shots) {
    <# 피벗을 새로 고친 뒤 — 떠 둔 칸이 바뀌었거나 오류 칸이 새로 났으면 그 자리와 까닭(글자), 아니면 빈 글자 #>
    foreach ($shot in $Shots) {
        $sheet = $shot.Sheet
        $changed = @(Get-ChangedCells $shot)
        if ($changed.Count) { return "$($sheet.Name)!$($sheet.Cells.Item($changed[0].Row, $changed[0].Col).Address($false, $false)) 를 피벗이 덮었다" }
        foreach ($key in @(Get-ErrorCells $sheet)) {
            if ($shot.Errors -notcontains $key) {
                $row, $col = [int[]]($key -split ',')
                return "$($sheet.Name)!$($sheet.Cells.Item($row, $col).Address($false, $false)) 에 오류가 새로 났다(피벗이 커져 수식 · 펼침을 막았다)"
            }
        }
    }
    return ''
}

function Restore-Neighbours($Shots) {
    <# 떠 둔 칸 가운데 바뀐 것을 떠 둔 수식 글로 되돌린다 — 피벗 원본을 옛 범위로 되돌린 뒤에 부른다 #>
    foreach ($shot in $Shots) {
        foreach ($changed in @(Get-ChangedCells $shot)) {
            $cell = $shot.Sheet.Cells.Item($changed.Row, $changed.Col)
            $cell.NumberFormat = $shot.Formats[$changed.Key]
            $cell.Formula = $shot.Cells[$changed.Key]
        }
    }
}

function Save-SheetAside($Document, $Sheet, [string]$Name) {
    <# 시트의 옛 내용을 숨긴 사본 시트로 비켜 두고 그 사본을 낸다 — 사본은 시트 곁에 선다. 다른 시트의 수식 · 피벗은 사본이 아니라
       그 시트를 계속 가리킨다 #>
    $aside = (Get-AddedSheets $Document { $Sheet.Copy([System.Reflection.Missing]::Value, $Sheet) }) | Select-Object -First 1
    $aside.Name = $Name
    $aside.Visible = $XL_SHEET_HIDDEN
    return $aside
}

function Copy-SheetContent($Sheet, $From, [string]$Address, [string]$FilterAt) {
    <# 시트의 칸을 다 비우고 ``From`` 의 쓰인 범위를 같은 자리(``Address``)로 옮긴다 — 값과 칸 서식이 함께 와서 글자 칸은 글자로 선다.
       자동 필터를 먼저 걷어 걸러진 행이 다 보인 판에 옮기고, ``FilterAt``(범위 주소)이 있으면 거기에 조건 없이 다시 건다.
       열 너비 · 사람이 숨긴 행은 시트의 것이 남는다. ⚠ 걸러진 범위를 복사하면 보이는 행만 온다 — ``From`` 의 필터도 걷는다(``From`` 은
       새 파일의 읽기 전용 사본이거나 비켜 둔 옛 시트라 사람의 것이 아니다) #>
    if ($From.AutoFilterMode) { $From.AutoFilterMode = $false }
    if ($Sheet.AutoFilterMode) { $Sheet.AutoFilterMode = $false }
    [void]$Sheet.Cells.Clear()
    [void]$From.UsedRange.Copy($Sheet.Range($Address))
    if ($FilterAt) { [void]$Sheet.Range($FilterAt).AutoFilter() }
}

function Set-PivotSources($Document, $Groups, [bool]$Back) {
    <# 캐시마다 새 캐시를 지어 그 피벗들에 건다 — 열은 옛 원본 그대로, 끝 행은 새 내용의 끝(``Back`` 이면 옛 원본의 끝). 같은 캐시를 쓰던
       피벗은 새 캐시 하나를 함께 쓴다. 거는 순간 피벗이 새로 고쳐진다. ⚠ 앱은 다른 피벗이 이미 받은 캐시로 ChangePivotCache 하는 것을
       거절해, 둘째부터는 캐시 번호를 옮겨 붙인다 — 아무도 안 쓰게 된 옛 캐시는 앱이 걷고 번호를 다시 매기니 번호는 그때마다 첫 피벗에서 읽는다 #>
    foreach ($g in $Groups) {
        $old = $g.Source
        $first = $g.Tables[0]
        if ($old.Whole) { [void]$first.PivotCache().Refresh(); continue }
        $bottom = if ($Back) { $old.Bottom } else { $g.Bottom }
        $data = "'" + ($g.Target.Name -replace "'", "''") + "'!R$($old.Top)C$($old.Left):R$($bottom)C$($old.Right)"
        $first.ChangePivotCache($Document.PivotCaches().Create($XL_DATABASE, $data, $g.Version))
        foreach ($pt in @($g.Tables | Select-Object -Skip 1)) { $pt.CacheIndex = $first.CacheIndex }
    }
}

function Undo-SheetsFrom($Document, $Done, $Groups, $Shots, [string]$SourceFullName) {
    <# 갈아 끼운 시트(``Done``)를 비켜 둔 사본의 내용으로 되돌리고 사본을 걷은 뒤, 피벗 원본을 옛 범위로 되돌리고 피벗이 덮은 칸을 다시
       세운다 — 옮긴 수식이 남긴 새 파일로의 연결 표도 걷는다. 다 되돌렸으면 $true. 자동 필터는 옛 범위에 조건 없이 다시 선다(옛 조건은 안 돌아온다) #>
    try {
        for ($i = $Done.Count - 1; $i -ge 0; $i--) {
            $t = $Done[$i]
            Copy-SheetContent $t.Sheet $t.Aside $t.Aside.UsedRange.Address($false, $false) $t.Filter
            $t.Aside.Delete()
        }
        Set-PivotSources $Document $Groups $true
        Restore-Neighbours $Shots
        return (Remove-OrphanLink $Document $SourceFullName)
    } catch { return $false }
}

function Get-PivotShots($Groups) {
    <# 피벗 묶음(``Groups``)의 피벗이 놓인 시트마다 둘레를 떠 둔다(Get-Neighbours) — 떠 둔 판들, 못 뜨면 그 까닭(글자 — 손대기 전이라 거절로
       낸다. 둘레를 모르면 피벗을 새로 고친 판을 가리지 못한다). 문서를 안 건드린다 #>
    $hosts = @{}
    foreach ($g in $Groups) { foreach ($pt in $g.Tables) { $hosts[[string]$pt.Parent.Name] = $pt.Parent } }
    try { return , @(foreach ($h in $hosts.Values) { Get-Neighbours $h }) }
    catch { return "피벗 둘레를 못 떠 뒀다 — $($_.Exception.Message) · 손대지 않았다" }
}

function Set-SheetsFromPlan($Document, $Targets, $Groups, $Shots, $Progress) {
    <# 계획(시트 대상 ``Targets`` · 피벗 묶음 ``Groups`` · 떠 둔 피벗 둘레 ``Shots``)의 시트마다 내용을 갈아 끼우고 피벗 원본을 다시 걸어 새로
       고친다. 피벗이 이웃 칸을 덮었거나 오류 칸을 새로 냈으면 옛 판으로 되돌리고 던진다. 무엇을 바꿨나 한 줄(자료 끝 행이
       는 시트까지)을 낸다 #>
    $aside = New-AsidePrefix
    $done = New-Object System.Collections.ArrayList
    $pivots = @($Groups | ForEach-Object { $_.Tables }).Count
    $source = [string]@($Targets.Values)[0].From.Parent.FullName   # 옮긴 수식이 이 파일을 가리키면 바깥 연결이 선다
    $clean = Test-Clean $Document
    $sheets = [int]$Document.Sheets.Count
    try {
        foreach ($t in $Targets.Values) {
            $Progress.window = $WINDOW_TOUCHED
            $Progress.reached = "시트 「$($t.Name)」 의 옛 내용을 비켜 두는 중"
            $t.Aside = Save-SheetAside $Document $t.Sheet "$aside$($done.Count + 1)"
            [void]$done.Add($t)
            $Progress.reached = "시트 「$($t.Name)」 에 새 내용을 옮기는 중"
            Copy-SheetContent $t.Sheet $t.From $t.Address $t.Refilter
        }
        if (@($Document.LinkSources($XL_LINK_EXCEL)) -contains $source) {
            throw ('새 파일의 수식이 그 파일의 다른 시트를 가리켜 사라질 임시 파일로의 바깥 연결이 섰다 — 데이터 시트는 값으로 짓거나 ' +
                   '같은 시트 안만 가리키게 짓는다')
        }
        $Progress.reached = "시트 $($done.Count) 개를 갈아 끼우고 피벗 $pivots 개의 원본을 다시 거는 중"
        Set-PivotSources $Document $Groups $false
        $hit = Find-Collision $Shots
        if ($hit) { throw "$hit — 사람이 피벗 둘레를 비우거나 창에서 고친다" }
    } catch {
        if ($Progress.window -eq $WINDOW_TOUCHED) {
            # 비켜 두다 멈춘 사본은 $done 에 없어 안 걷힌다 — 시트 수까지 옛 수여야 되돌린 것이다
            [void](Invoke-Undo $Document $clean $Progress { (Undo-SheetsFrom $Document $done $Groups $Shots $source) -and [int]$Document.Sheets.Count -eq $sheets } $true)
        }
        throw
    }
    foreach ($t in $done) { $t.Aside.Delete() }
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = "시트 $($done.Count) 개를 갈아 끼우고 피벗 $pivots 개를 새로 고쳤다"
    $shown = @($done | Where-Object { $_.Sheet.Visible -eq $XL_SHEET_VISIBLE } | Select-Object -First 1)
    if ($shown.Count) { [void]$shown[0].Sheet.Activate() }   # 숨긴 데이터 시트는 활성으로 못 세운다
    $grew = @($done | Where-Object { $_.LastRow -gt $_.OldLast } | ForEach-Object { "「$($_.Name)」 $($_.OldLast) → $($_.LastRow)" })
    $filtered = @($done | Where-Object { $_.Filter }).Count
    return "시트 $($done.Count) 개($(@($done | ForEach-Object { $_.Name }) -join ' · ')) · 피벗 $pivots 개의 원본을 새 끝 행까지 다시 걸었다" +
           $(if ($filtered) { " · 자동 필터는 조건 없이 다시 걸었다" } else { '' }) + $(if ($grew.Count) { $SHEETS_GREW -f ($grew -join ' · ') } else { '' })
}

function Set-SheetsFromFile($Application, $Document, [string]$File, $Progress, [bool]$DropDesign) {
    <# 새 통합 문서(``File``)의 시트마다 이름이 같은 시트의 내용을 갈아 끼운다 — 새 파일을 임시 사본으로 열어(Open-SourceCopy) 시트
       대상 · 피벗 묶음을 짓고 사라질 꾸밈을 가리고(``DropDesign`` 이 참이 아니면 — Get-DesignLoss) 피벗 둘레를 떠 둔 뒤(Get-PivotShots), 못 할
       까닭이 없으면 갈아 끼운 뒤 사본을 닫는다. @{ Why(못 할 까닭 — 문서를 안 건드렸다); Where(무엇을
       바꿨나 한 줄) } 가운데 하나를 낸다. 갈아 끼우다 멈추면 던진다(Set-SheetsFromPlan) #>
    $source = $null
    # 새 파일을 못 여는 것은 문서를 건드리기 전이라 거절이다 — 던지면 몸이 「고치다 멈췄다」로 올려 부르는 쪽이 창의 판을 의심한다
    try { $source = Open-SourceCopy $Application $File } catch { return @{ Why = ($SOURCE_COPY_UNOPENED + $_.Exception.Message) } }
    try {
        $why = Get-DateBaseRefusal $Document $source.Book.Date1904 (Get-FileLabel $SHEETS_FILE_TERMS[0] $File)
        if ($why) { return @{ Why = $why } }
        $targets = Get-SheetTargets $Document $source.Book
        if ($targets -is [string]) { return @{ Why = $targets } }
        $groups = Get-PivotGroups $Document $targets
        if ($groups -is [string]) { return @{ Why = $groups } }
        # 시트가 그대로 서니 새 파일의 이름은 같은 이름의 시트를 가리킨다 — 글이 같으면 뜻도 같다(Own 거짓)
        $clash = Find-NameClash (New-NameTable $Document) @(Get-NameMeanings $source.Book $false) (Get-FileLabel $SHEETS_FILE_TERMS[0] $File)
        if ($clash) { return @{ Why = $clash } }
        if (-not $DropDesign) {
            $lost = @(Get-DesignLoss $Document @($targets.Keys) $false)
            if ($lost.Count) { return @{ Why = ($SHEETS_DESIGN_LOSS -f ($lost -join ' · ')) } }
        }
        $shots = Get-PivotShots $groups
        if ($shots -is [string]) { return @{ Why = $shots } }
        return @{ Where = (Set-SheetsFromPlan $Document $targets $groups $shots $Progress) }
    } finally {
        Close-SourceCopy $source
    }
}
