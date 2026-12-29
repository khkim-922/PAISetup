<#
    엑셀에서 지우면 되돌리지 못하는 것(행 · 시트)을 메모리의 사본에서 먼저 지워 보고, 남는 수식 · 이름 · 드롭다운 · 조건부 서식 · 차트가 깨지면 그 자리를 대며 멈춘다 — 무엇을 깨짐으로 치나가 여기서 정해지고, 어느 행 · 시트를 지우나는
    `putback-droprows-excel` · `putback-sheetdrop-excel` 이 고른다. 지우는 바꿀 것 둘(행 · 시트)이 함께 빌린다 — 그 손들은 무엇을 지우나(자리 · 못 할 까닭 · 지우는 걸음)만 든다. 함수와 값만 든다. 앞에 실릴
    조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.
#>

$REF_BROKEN = '#REF!'                             # 앱이 잃은 참조를 적는 글

# ── 지우기의 차례 ─────────────────────────────────────────────────────────────────────────

function Invoke-MeasuredDrop($Application, $Document, $Progress, $Target, [scriptblock]$DeleteStep) {
    <# 지우는 차례를 엮는다 — 사본에서 지워 보기(Measure-DropBreaks) → 잃을 자리가 있거나 못 쟀으면 그 까닭(글자) → 문서에서 지우기 → 새로 잃은 참조가
       섰으면 던지기. 다 지웠으면 $null. ``Target`` 은 지울 것 — @{ Object(조사까지 붙인 글 — 「시트 「A」 를」); Unit(행 · 시트);
       Gone(「지운 행은」); Sheet(행을 지울 시트 이름 — 시트째면 빈 글자); Rows(지울 행 번호들 — 오름차순); WatchValues(참이면 남는 수식의 값이
       바뀌었나도 본다); Loss · Reader(거절 말에 드는 잃는 것 · 그 자리의 뜻) }. ``DeleteStep`` 은 통합 문서를 받아 그 안에서 지우고 덜 지웠으면 던진다 — 사본과 문서에 같은 걸음을 돌려야 사본에서 잰 것이 맞다.
       ``Progress``(@{ reached; window })에 어디까지 갔나와 창의 상태를 남긴다 — 지운 것은 앱이 되돌리지 못해 던진 판의 창은 섞인 채다. 저장은 안 한다.
       ⚠ ``DeleteStep`` 은 부른 손의 변수를 이 파일의 함수들을 건너 읽는다 — 이 함수 · Measure-DropBreaks · Measure-OnBookCopy 의 매개변수 · 변수와 같은
       이름은 가려진다 #>
    $probe = Measure-DropBreaks $Application $Document $Progress $Target $DeleteStep
    if ($probe -is [string]) { return "$probe — 지우면 무엇이 깨지나를 못 재 아무것도 안 지웠다" }
    if ($probe.Breaks.Count) {
        return ("$($Target.Object) 지우면 $($Target.Loss) 자리가 있다: $(Format-ShownList $probe.Breaks '곳') — $($Target.Reader). 그 자리를 먼저 고치거나 " +
                '사람이 창에서 지운다. 아무것도 안 지웠다')
    }
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$($Target.Object) 지우는 중"
    [void](& $DeleteStep $Document)
    # 자리(칸 · 이름 · 시트의 규칙)마다 견준다 — 통틀어 수만 견주면 지운 것과 함께 사라진 옛 깨짐이 새 깨짐을 가린다
    $broken = @(Get-BreakWords $Document $Target.Sheet $probe.Before (Get-RefBreaks $Document) $Target.Rows)
    if ($broken.Count) {
        throw "$($Target.Object) 지운 뒤 참조를 잃은($REF_BROKEN) 자리가 섰다: $(Format-ShownList $broken '곳') — 사본에서 잰 것과 다르다. $($Target.Gone) 앱이 되돌리지 못한다"
    }
    return $null
}

function Measure-DropBreaks($Application, $Document, $Progress, $Target, [scriptblock]$DeleteStep) {
    <# ``Target`` 을 지우면(``DeleteStep`` — 둘 다 Invoke-MeasuredDrop 의 것) 남는 자리에 새로 서는 깨짐 — @{ Breaks(자리 글들); Before(문서의 지우기 전 깨짐 —
       Get-RefBreaks) }, 못 쟀으면 까닭(글자). 사본에서 지우고 견준다. 사본의 지우기 전 입력 규칙은 문서에서 센 것을 받는다(규칙마다 앱에 여러 번
       물어 훑기의 값이 거기서 난다). 거꾸로 사본의 수를 문서에 쓰지 않는다 — 두 수가 갈리면 성한 지우기가 지운 뒤에야 멈춘다 #>
    return (Measure-OnBookCopy $Application $Document $Progress "지울 $($Target.Unit)" {
        param($Book)
        $known = Get-RefBreaks $Document
        $before = Get-RefBreaks $Book $known
        $values = if ($Target.WatchValues) { @{ Before = (Get-FormulaValues $Book); Base = (Get-FormulaValues $Book) } } else { $null }
        [void](& $DeleteStep $Book)
        $broken = @(Get-BreakWords $Document $Target.Sheet $before (Get-RefBreaks $Book) $Target.Rows)
        $moved = if ($values) { @(Get-CellWords $Document @(Get-ChangedFormulas $values.Before $values.Base (Get-FormulaValues $Book))) } else { @() }
        @{ Breaks = @($broken + @($moved | Where-Object { $broken -notcontains $_ })); Before = $known }
    })
}

function Measure-OnBookCopy($Application, $Document, $Progress, [string]$What, [scriptblock]$Probe) {
    <# 통합 문서의 시트를 다 새 통합 문서로 복사해(메모리 · 저장 안 한다) ``Probe``(사본을 받는다)를 돌리고 사본을 닫는다 — ``Probe`` 가 낸 것을 내고, 못
       쟀으면 까닭(글자 — ``What`` 은 지울 것을 이르는 말). ⚠ 앱은 시트 여럿 가운데 하나라도 표(ListObject)가 들면 한 번에 복사하지
       않는다 — 그 까닭을 대며 못 잰 것으로 낸다. ⚠ 앱은 아주 숨긴 시트를 복사에서 빠뜨린다 — 잠시 숨김으로 바꿔 복사하고 되돌린다(그 사이만
       ``Progress`` 가 섞인 창이고, 되돌리면 손 안 댄 창이다). 되돌리지 못하면 던진다. ⚠ ``Probe`` 는 부른 손의 변수를 이 함수를 건너 읽는다 — 이 함수의
       매개변수 · 변수와 같은 이름은 가려진다 #>
    $clean = Test-Clean $Document
    $veiled = @(@($Document.Worksheets) | Where-Object { [int]$_.Visible -eq $XL_SHEET_VERY_HIDDEN })
    $screen = $Application.ScreenUpdating
    $copy = $null
    try {
        if ($veiled.Count) {
            $Progress.window = $WINDOW_TOUCHED
            $Progress.reached = "$What 의 깨짐을 재려고 아주 숨긴 시트 $($veiled.Count) 개를 잠시 숨김으로 바꾼 판"
            foreach ($s in $veiled) { $s.Visible = $XL_SHEET_HIDDEN }
        }
        $Application.ScreenUpdating = $false
        $copy = Get-AddedBook $Application { $Document.Sheets.Copy() }
        if ($null -eq $copy) { return '엑셀이 통합 문서의 사본을 안 지었다' }
        return (& $Probe $copy)
    } catch {
        $why = "통합 문서의 사본에서 먼저 지워 보다 졌다($What): $($_.Exception.Message)"
        $tabled = @(@($Document.Worksheets) | Where-Object { $null -eq $copy -and $_.ListObjects.Count } | ForEach-Object { "「$($_.Name)」" })
        if ($tabled.Count) { $why += " — 표(ListObject)가 든 시트 $(Format-ShownList $tabled '장') 가 있으면 엑셀이 시트 여럿을 한 번에 복사하지 않는다. 사람이 창에서 지우거나 표를 범위로 바꾼 뒤 다시 부른다" }
        return $why
    } finally {
        if ($null -ne $copy) { try { $copy.Saved = $true; $copy.Close($false) } catch { } }
        foreach ($s in $veiled) { try { $s.Visible = $XL_SHEET_VERY_HIDDEN } catch { } }
        $Application.ScreenUpdating = $screen
        try { [void]$Document.Activate() } catch { }   # 사본이 앞 창이 됐다 — 사람의 창이면 그 문서를 다시 앞에 세운다
        if (@($veiled | Where-Object { [int]$_.Visible -ne $XL_SHEET_VERY_HIDDEN }).Count) {
            throw "아주 숨긴 시트를 되돌리지 못했다 — 창의 통합 문서에 숨김으로 보이는 시트가 남았다"
        }
        $Progress.window = $WINDOW_UNTOUCHED
        $Progress.reached = ''
        if ($clean) { $Document.Saved = $true }   # 보임을 되돌린 판은 재기 전과 같다
    }
}

# ── 깨짐 재기 ─────────────────────────────────────────────────────────────────────────

function Get-RefBreaks($Book, $RulesFrom = $null) {
    <# 통합 문서에서 잃은 참조를 든 자리 → 그 자리에 든 깨짐의 수. 열쇠는 둘이다 — 수식 칸은 「시트」 탭 「행」 탭 「열」(Get-CellKey), 칸이 아닌
       것(통합 문서 이름 · 시트의 입력 규칙 · 조건부 서식 · 차트)은 「말」 탭 「사람에게 댈 말」. 보호된 시트의 입력 규칙은 못 본다(Get-UnreadRulesWord).
       ``RulesFrom`` 을 주면 입력 규칙은 앱에 안 묻고 그것(같은 판을 앞서 잰 이 함수의 답)에 든 수를 쓴다 #>
    $out = @{}
    foreach ($ws in @($Book.Worksheets)) {
        Add-BrokenFormulas $out $ws
        $name = [string]$ws.Name
        $rules = if ($null -ne $RulesFrom) { $RulesFrom["말`t$name 의 입력 규칙"] } else { Get-BrokenRuleCells $ws }
        $counts = @{ '입력 규칙' = $rules; '조건부 서식' = (Get-BrokenFormatCount $ws)
                     '차트' = (@($ws.ChartObjects()) | ForEach-Object { Get-BrokenSeriesCount $_.Chart } | Measure-Object -Sum).Sum }
        foreach ($kind in $counts.Keys) { if ($counts[$kind]) { $out["말`t$name 의 $kind"] = $counts[$kind] } }
    }
    foreach ($chart in @($Book.Charts)) {
        $lost = Get-BrokenSeriesCount $chart
        if ($lost) { $out["말`t차트 시트 $($chart.Name)"] = $lost }
    }
    foreach ($n in @($Book.Names)) { if (([string]$n.RefersTo).Contains($REF_BROKEN)) { $out["말`t이름 $($n.Name)"] = 1 } }
    return $out
}

function Add-BrokenFormulas($Out, $Sheet) {
    <# 시트의 수식 칸 가운데 잃은 참조를 든 것을 ``Out`` 에 더한다. 자료 범위의 수식 글을 한 번에 읽는다 #>
    $data = Get-SheetDataRange $Sheet   # 쓰인 범위는 서식이 끌린 시트에서 자료의 수천 배다 — 자료 범위(A1 부터)만 읽는다
    if ($null -eq $data) { return }
    $formulas = Get-CellGrid $data 'Formula'
    for ($r = 1; $r -le $formulas.GetLength(0); $r++) {
        for ($c = 1; $c -le $formulas.GetLength(1); $c++) {
            $text = [string]$formulas[$r, $c]
            if ($text.StartsWith('=') -and $text.Contains($REF_BROKEN)) { $Out[(Get-CellKey $Sheet.Name $r $c)] = 1 }
        }
    }
}

function Get-BrokenRuleCells($Sheet) {
    <# 입력 규칙이 잃은 참조를 든 칸의 수. 규칙이 걸린 칸이 없거나 보호된 시트면 앱이 던져 0 이다. 같은 규칙의 칸들을 한 번에 물어(Get-RuleGroup) 앱에
       묻는 수는 칸이 아니라 규칙의 수다 — 이미 물은 네모는 건너뛴다 #>
    $ruled = $null
    try { $ruled = $Sheet.Cells.SpecialCells($XL_CELL_TYPE_ALL_VALIDATION) } catch { return 0 }
    $lost = 0
    $seen = New-Object System.Collections.ArrayList
    foreach ($area in @($ruled.Areas)) {
        $box = Get-AreaBox $area
        for ($c = $box.Left; $c -le $box.Right; $c++) {
            $r = $box.Top
            while ($r -le $box.Bottom) {
                $hit = Find-BoxOver $seen $r $c
                if ($null -eq $hit) {
                    $group = Get-RuleGroup $Sheet.Cells.Item($r, $c)
                    $lost += $group.Lost
                    $seen.AddRange(@($group.Boxes))
                    $hit = Find-BoxOver $group.Boxes $r $c
                }
                $r = $hit.Bottom + 1
            }
        }
    }
    return $lost
}

function Get-RuleGroup($Cell) {
    <# 칸과 같은 입력 규칙이 걸린 칸들 — @{ Boxes(네모들 — 그 칸을 꼭 품는다); Lost(그 규칙이 참조를 잃었으면 칸 수, 아니면 0) } #>
    $boxes = @()
    try { $boxes = @(@($Cell.SpecialCells($XL_CELL_TYPE_SAME_VALIDATION).Areas) | ForEach-Object { Get-AreaBox $_ }) } catch { }
    if ($null -eq (Find-BoxOver $boxes $Cell.Row $Cell.Column)) { $boxes += Get-AreaBox $Cell }
    $rule = $Cell.Validation
    $lost = 0
    if ("$($rule.Formula1)$($rule.Formula2)".Contains($REF_BROKEN)) {
        foreach ($b in $boxes) { $lost += ([long]$b.Bottom - $b.Top + 1) * ($b.Right - $b.Left + 1) }
    }
    return @{ Boxes = $boxes; Lost = $lost }
}

function Get-AreaBox($Area) {
    <# 네모 범위 하나의 행 · 열 끝 — @{ Top; Bottom; Left; Right } #>
    $top, $left = [int]$Area.Row, [int]$Area.Column
    return @{ Top = $top; Bottom = $top + [int]$Area.Rows.Count - 1; Left = $left; Right = $left + [int]$Area.Columns.Count - 1 }
}

function Find-BoxOver($Boxes, [int]$Row, [int]$Col) {
    <# 네모들(Get-AreaBox) 가운데 그 칸을 품는 첫 것 — 없으면 $null. 셈 #>
    foreach ($b in $Boxes) { if ($Row -ge $b.Top -and $Row -le $b.Bottom -and $Col -ge $b.Left -and $Col -le $b.Right) { return $b } }
    return $null
}

function Get-BrokenFormatCount($Sheet) {
    <# 조건부 서식 가운데 조건 식이 잃은 참조를 든 것의 수 — 식이 없는 갈래(색 눈금 따위)는 빈 글이라 안 센다 #>
    return @(@($Sheet.Cells.FormatConditions) | Where-Object { "$($_.Formula1)$($_.Formula2)".Contains($REF_BROKEN) }).Count
}

function Get-BrokenSeriesCount($Chart) {
    <# 차트 계열 가운데 참조를 잃은 것의 수. ⚠ 앱은 참조를 잃은 계열의 식을 $REF_BROKEN 이 아니라 빈 글로 준다. 폭포 같은 새 갈래의 차트는 성해도 늘 빈
       글이라, 지우기 전후의 수가 같아 깨져도 안 걸린다 #>
    $lost = 0
    for ($i = 1; $i -le [int]$Chart.FullSeriesCollection().Count; $i++) {
        $text = [string]$Chart.FullSeriesCollection($i).Formula
        if (-not $text -or $text.Contains($REF_BROKEN)) { $lost++ }
    }
    return $lost
}

function Get-UnreadRulesWord($Document) {
    <# 보호돼 입력 규칙을 못 본 시트를 결과에 붙일 말로 — 없으면 빈 글자 #>
    $locked = @(@($Document.Worksheets) | Where-Object { $_.ProtectContents } | ForEach-Object { "「$($_.Name)」" })
    if (-not $locked.Count) { return '' }
    return " — 보호된 시트 $(Format-ShownList $locked '장') 의 입력 규칙(드롭다운)은 엑셀이 안 보여 줘 깨졌나를 못 쟀다"
}

function Get-RowBeforeDrop([int]$Row, $Dropped) {
    <# 지운 뒤의 행 번호 → 지우기 전의 행 번호 — 지운 행(``Dropped`` — 오름차순)마다 그 행이 앞에 있었으면 하나씩 민다. 셈 #>
    foreach ($d in $Dropped) { if ($d -le $Row) { $Row++ } }
    return $Row
}

function Get-BreakWords($Document, [string]$SheetName, $Before, $After, $Dropped) {
    <# 지운 뒤 새로 선 깨짐(사본에서 잴 때와 문서에서 지운 뒤가 함께 쓴다 — Get-RefBreaks 의 ``After`` 에 있고 지우기 전 자리로 옮긴 열쇠가 ``Before`` 에 없는 칸 · 수가 는 칸 아닌 것) — 이
       문서의 자리 글(「시트!A1」 · 「이름 X」 · 「시트 의 차트」)들. 행을 지운 시트(``SheetName`` — 없으면 빈 글자)의 칸은 지우기 전의 행으로 되돌려 이른다 #>
    foreach ($key in $After.Keys) {
        $parts = $key -split "`t"
        if ($parts.Count -eq 2) { if ($After[$key] -gt [long]$Before[$key]) { $parts[1] }; continue }
        $row = if ($parts[0] -eq $SheetName) { Get-RowBeforeDrop ([int]$parts[1]) $Dropped } else { [int]$parts[1] }
        if ($Before.ContainsKey((Get-CellKey $parts[0] $row $parts[2]))) { continue }
        "$($parts[0])!$([string]$Document.Worksheets.Item($parts[0]).Cells.Item($row, [int]$parts[2]).Address($false, $false))"
    }
}

function Get-AddedBook($Application, [scriptblock]$Add) {
    <# ``Add`` 를 부르고 그 사이 새로 선 통합 문서를 낸다(없으면 $null) — 이름으로 가린다(사람의 다른 통합 문서는 그대로 있다) #>
    $before = @{}
    foreach ($b in @($Application.Workbooks)) { $before[[string]$b.Name] = $true }
    [void](& $Add)
    return (@($Application.Workbooks) | Where-Object { -not $before.ContainsKey([string]$_.Name) } | Select-Object -First 1)
}
