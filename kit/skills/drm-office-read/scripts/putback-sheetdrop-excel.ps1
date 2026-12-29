<#
    엑셀 시트를 이름으로 골라 지운다(`sheet_drop`) — 준 이름의 일부가 없거나 보이는 시트가 안 남거나 남는 피벗의 원본이면 아무것도 안 지우고, 남는 수식 · 드롭다운 · 차트가 깨지나는 `putback-dropbase-excel` 이 잰다. 앞에 실릴
    조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1. 지우기의 재기는
    putback-dropbase-excel.ps1.

    ops — {"sheet_drop": {"sheets": [지울 시트 이름…]} | null}   보기: {"sheet_drop": {"sheets": ["채용시스템", "정비수리"]}}
      - 시트마다 이름이 꼭 맞아야 지운다(대소문자는 앱처럼 안 가린다). 지우기 전에 통합 문서를 메모리에 복사해(파일로 안 남는다) 거기서 먼저
        지워 보고, 남는 시트의 수식 · 입력 규칙 · 조건부 서식 · 차트나 통합 문서 이름이 참조를 잃거나 수식 값이 바뀌면(시트 사이 범위의 끝
        시트는 앱이 #REF! 없이 범위를 줄인다) 그 자리를 대며 거절한다. 남는 피벗의 원본인 시트도 거절한다 — 지운 시트는 앱의 되돌리기로 못
        살린다. 보호된 시트의 입력 규칙은 앱이 안 보여 줘, 지운 뒤 결과에 못 쟀다고 적는다
      - 다시 부름 — 준 시트가 다 없으면 「이미 지웠다」로 답한다(다른 이름을 잘못 준 판과 가르려고 남은 시트를 함께 댄다). 일부만 없으면
        거절한다 — 어느 것이 앞 부름에 지워졌고 어느 것이 틀린 이름인지 가를 길이 없다
      - 못 고칠 까닭: 시트 목록의 꼴(비었다 · 이름이 글이 아니다 · 겹친다)(문서 없이), 구조 보호 · 없는 시트 · 남는 보이는 시트가 없다 ·
        지우면 참조를 잃는 자리가 있다 · 남는 피벗의 원본이다 · 앱이 그 시트를 못 지운다(문서 안)
#>

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-SheetDropSpec($Raw) {
    <# ops JSON 의 sheet_drop → @{ SheetDrop(@{ Sheets(이름 글들 — 글이 아닌 것은 $null 로 둔다) } — 칸이 없으면 $null). 꼴은 Get-SheetDropRefusal 이 가린다 #>
    $Drop = $Raw.sheet_drop
    if ($null -eq $Drop) { return @{ SheetDrop = $null } }
    return @{ SheetDrop = @{ Sheets = @(foreach ($s in @($Drop.sheets)) { if ($s -is [string]) { $s } else { $null } }) } }
}

function Get-SheetDropRefusal($Ops, [string]$Kind) {
    <# 시트 지우기(``Ops.SheetDrop`` — Read-SheetDropSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 목록 · 이름의 꼴 · 겹침을 본다 #>
    $names = @($Ops.SheetDrop.Sheets)
    if (-not $names.Count) { return 'sheet_drop 의 sheets(지울 시트 이름들)에 하나는 준다' }
    $seen = @{}
    foreach ($n in $names) {
        if ($null -eq $n -or -not $n.Trim()) { return 'sheet_drop 의 sheets 는 시트 이름(빈 글이 아닌 글)들이다' }
        $key = $n.ToUpperInvariant()
        if ($seen.ContainsKey($key)) { return "sheet_drop 의 sheets 에 「$n」 이 두 번 든다(대소문자는 안 가린다)" }
        $seen[$key] = $true
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-SheetDrop($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 구조 보호를 다른 거절보다 앞에 가리고 물음 창을 끈 채 시트를 지우고(Remove-NamedSheets) 고친 것
       한 줄을 ``Run.Applied`` 에, 이미 다 없으면 ``Run.Already`` 에 더한다 #>
    $why = Get-StructureRefusal $Document
    if ($why) { return $why }
    $done = Invoke-ExcelQuiet $Application { Remove-NamedSheets $Application $Document $Ops.SheetDrop $Run.State }
    return (Add-HandAnswer $Run 'sheet_drop' $done @{ sheets = @($done.Sheets) })
}

function Get-SheetDropPlan($Document, $Drop) {
    <# 시트 지우기의 자리 — @{ Sheets(지울 시트 개체들) }, 다 이미 없으면 @{ Already }, 못 할 까닭이 있으면 그 글자. 있나 · 남는 보이는 시트를
       본다. 문서를 안 건드린다 #>
    $all = @($Document.Sheets)
    $have = @{}
    foreach ($s in $all) { $have[([string]$s.Name).ToUpperInvariant()] = $s }
    $names = @($Drop.Sheets)
    $found = @($names | Where-Object { $have.ContainsKey($_.ToUpperInvariant()) })
    $left = "있는 시트: $(@($all | ForEach-Object { [string]$_.Name }) -join ' · ')"
    if (-not $found.Count) { return @{ Already = $true; Left = $left } }
    $missing = @($names | Where-Object { -not $have.ContainsKey($_.ToUpperInvariant()) })
    if ($missing.Count) {
        return "시트 $(@($missing | ForEach-Object { "「$_」" }) -join ' · ') 가 없다 — 앞 부름이 지웠는지 이름이 틀렸는지 가를 수 없어 아무것도 안 지운다. $left"
    }
    $sheets = @($found | ForEach-Object { $have[$_.ToUpperInvariant()] })
    $drop = @{}
    foreach ($s in $sheets) { $drop[[string]$s.Name] = $true }
    $shown = @($all | Where-Object { -not $drop.ContainsKey([string]$_.Name) -and [int]$_.Visible -eq $XL_SHEET_VISIBLE })
    if (-not $shown.Count) { return '지우면 보이는 시트가 하나도 안 남는다 — 엑셀은 보이는 시트 없는 통합 문서를 못 둔다' }
    return @{ Sheets = $sheets }
}

function Get-SheetDropPivots($Document, $Gone) {
    <# 남는 시트의 피벗 가운데 지울 시트(``Gone`` — 이름들)를 원본으로 읽는 것이 있으면 못 할 까닭(글자), 없으면 $null. 원본을 잃은 피벗은 #REF! 도
       바뀐 값도 없이 새로 고칠 때에야 지므로 사본에서 지워 보는 재기가 못 본다. 문서를 안 건드린다 #>
    $readers = @()
    foreach ($name in $Gone) {
        $found = @()
        $why = Get-PivotRefusal $Document $name @(@{ Top = 1; Bottom = $XL_ROW_MAX }) ([ref]$found) $Gone
        if ($why) { return $why }
        $readers += $found
    }
    if (-not $readers.Count) { return $null }
    return "지울 시트가 $(Format-ShownList $readers '개') 의 원본이다 — 지우면 그 피벗을 다시 고칠 수 없다. 그 피벗을 먼저 걷거나 사람이 창에서 지운다. 아무것도 안 지웠다"
}

function Remove-NamedSheets($Application, $Document, $Drop, $Progress) {
    <# 시트 지우기(``Drop`` — Read-SheetDropSpec 의 SheetDrop) — @{ Where; Sheets(지운 이름들) } 를 내고, 못 할 까닭이 있으면 @{ Why }(이미 없으면 Already 도).
       재고 지우고 다시 재는 차례는 Invoke-MeasuredDrop 이 든다. 저장은 안 한다 #>
    $plan = Get-SheetDropPlan $Document $Drop
    if ($plan -is [string]) { return @{ Why = $plan } }
    $names = @($Drop.Sheets)
    if ($plan.Already) {
        $where = "시트 $(@($names | ForEach-Object { "「$_」" }) -join ' · ')"
        return (New-AlreadyAnswer @{ op = 'sheet_drop'; where = $where } "$where 가 다 없다($($plan.Left))")
    }
    $gone = @($plan.Sheets | ForEach-Object { [string]$_.Name })
    $where = "시트 $(@($gone | ForEach-Object { "「$_」" }) -join ' · ')"
    $why = Get-SheetDropPivots $Document $gone
    if ($why) { return @{ Why = $why } }
    # 시트 사이를 잇는 참조(「'10월:11월'!B7」)의 끝 시트를 지우면 앱은 #REF! 없이 범위를 줄인다 — 남는 수식의 값이 바뀌었나(WatchValues)로 잡는다
    $target = @{ Object = "$where 를"; Unit = '시트'; Gone = '지운 시트는'; Sheet = ''; Rows = @(); WatchValues = $true
                 Loss = '참조를 잃거나 값이 바뀌는'; Reader = '지울 시트를 읽는 자리다' }
    $why = Invoke-MeasuredDrop $Application $Document $Progress $target {
        param($Book)
        $count = [int]$Book.Sheets.Count
        foreach ($name in $gone) {
            $sheet = $Book.Sheets.Item($name)
            if ([int]$sheet.Visible -eq $XL_SHEET_VERY_HIDDEN) { $sheet.Visible = $XL_SHEET_HIDDEN }   # 앱은 아주 숨긴 시트를 못 지운다
            [void]$sheet.Delete()
        }
        if ([int]$Book.Sheets.Count -ne $count - $gone.Count) { throw "엑셀이 $where 를 다 안 지웠다" }
    }
    if ($why) { return @{ Why = $why } }
    return @{ Where = "$where 를 지웠다$(Get-UnreadRulesWord $Document)"; Sheets = $gone }
}
