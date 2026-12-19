<#
    drm-office-read 입히는 손의 시트 복사(sheet_copy · 엑셀) — 통합 문서 안의 시트 하나를 꾸밈째 본떠 새 이름의 시트로 세운다(지난달 → 이번 달).
    함수와 값만 든다.
    앞에 실릴 조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.

    ops — {"sheet_copy": {"from": 본뜰 시트, "name": 새 시트 이름, "after": 그 시트 뒤에 세운다(없으면 from 뒤)} | null}
      - from 시트를 앱의 시트 복사로 본뜬다 — 서식 · 열 너비 · 병합 · 입력 규칙 · 조건부 서식 · 차트(계열은 새 시트를 가리킨다) ·
        표(앱이 새 표 이름을 짓는다)가 따라온다. 칸을 고치는 일은 그 뒤 cells 로 새 시트에 한다
      - 따라오는 것을 결과에 싣는다 — 새 시트의 수식이 읽는 다른 시트(지난달 시트를 가리키는 수식은 그대로 지난달을 읽는다 — 달이 바뀌면
        고칠 자리다) · from 을 가리키던 통합 문서 이름이 새 시트 범위 이름으로 선 것 · 새 표 이름
      - 다른 시트의 수식이 새 시트를 셈하게 되면(시트 사이를 잇는 3D 참조 「'1월:11월'!B7」 의 안에 세웠다) 새 시트를 걷고 그 자리를 대며
        거절한다 — 지난달 숫자가 합계에 두 번 든다. 바깥 연결이 새로 서도 걷고 거절한다
      - 다시 부름 — 그 이름의 시트가 있고 값이 from 과 같으면 「이미 들었다」로 거절한다. 값이 다르면 이름이 부딪친다고 거절한다
      - 못 고칠 까닭: 시트 이름의 꼴(빈 이름 · 31 자 넘음 · 못 쓰는 글자 · from 과 같음)(문서 없이), 구조 보호 ·
        from · after 시트가 없다 · from 의 보이기 상태를 못 읽었다 · from 이 숨은 시트다 · 이름이 부딪친다(문서 안)
#>

$SHEET_NAME_MAX = 31                       # 엑셀 시트 이름의 글자 수 한도
$SHEET_NAME_BAD = '[\[\]:*?/\\]'           # 시트 이름에 못 쓰는 글자
$SHEET_NAME_RESERVED = 'History'           # 앱이 쓰는 시트 이름(대소문자 가림 없이)
$SHEET_COPY_SHOWN_MAX = 4                  # 시트마다 읽는 칸을 말에 몇 개까지 적나
# 본뜰 시트의 보이기 상태를 못 읽은 판 — {0} 시트 이름. 숨은 시트 거절과 가른다(못 읽은 판을 숨김으로 읽지 않는다)
$SHEET_COPY_STATE_UNREAD = ('시트 「{0}」 의 보이기 상태를 못 읽었다 — 숨은 시트인지 보인 시트인지 몰라 본뜰 수 없다. 다음: 그 시트를 엑셀에서 ' +
                            '열어 사람이 확인한 뒤 다시 부른다')

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-SheetCopySpec($Raw) {
    <# ops JSON 의 sheet_copy → @{ SheetCopy(@{ From; Name; After(안 주면 From) } — 칸이 없으면 $null) } #>
    $Copy = $Raw.sheet_copy
    if ($null -eq $Copy) { return @{ SheetCopy = $null } }
    $after = if ($null -eq $Copy.after) { [string]$Copy.from } else { [string]$Copy.after }
    return @{ SheetCopy = @{ From = [string]$Copy.from; Name = [string]$Copy.name; After = $after } }
}

function Get-SheetCopyRefusal($Ops, [string]$Kind) {
    <# 시트 복사(``Ops.SheetCopy`` — Read-SheetCopySpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름의 꼴을 본다 #>
    $Copy = $Ops.SheetCopy
    if (-not $Copy.From) { return 'sheet_copy 의 from(본뜰 시트 이름)이 비었다' }
    if (-not $Copy.After) { return 'sheet_copy 의 after(그 뒤에 세울 시트 이름)가 비었다 — from 뒤면 after 를 빼고 준다' }
    $name = $Copy.Name
    if (-not $name.Trim()) { return 'sheet_copy 의 name(새 시트 이름)이 비었다' }
    if ($name.Length -gt $SHEET_NAME_MAX) { return "새 시트 이름 「$name」 이 $SHEET_NAME_MAX 자를 넘는다" }
    if ($name -match $SHEET_NAME_BAD) { return "새 시트 이름 「$name」 에 시트 이름에 못 쓰는 글자([ ] : * ? / \)가 들었다" }
    if ($name.StartsWith("'") -or $name.EndsWith("'")) { return "새 시트 이름 「$name」 은 「'」 로 시작하거나 끝날 수 없다" }
    if ($name -eq $SHEET_NAME_RESERVED) { return "「$name」 은 엑셀이 쓰는 시트 이름이다 — 다른 이름을 준다" }
    if ($name -eq $Copy.From) { return "새 시트 이름 「$name」 이 본뜰 시트와 같다(대소문자는 안 가린다)" }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-SheetCopy($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 구조 보호를 다른 거절보다 앞에 가리고 물음 창을 끈 채 시트를 본뜨고(Copy-SheetAs) 고친 것
       한 줄을 ``Run.Applied`` 에, 이미 든 시트면 ``Run.Already`` 에 더한다 #>
    $why = Get-StructureRefusal $Document
    if ($why) { return $why }
    $done = Invoke-ExcelQuiet $Application { Copy-SheetAs $Document $Ops.SheetCopy $Run.State }
    return (Add-HandAnswer $Run 'sheet_copy' $done @{ reads = @($done.Reads); names = @($done.Names) })
}

function Test-SameValues($Sheet, $Other) {
    <# 두 시트의 자료 범위 값이 다 같은가 — 크기와 칸마다의 값(글로 견준다). 앞 부름이 본뜬 시트를 알아본다 #>
    $a, $b = (Get-SheetDataRange $Sheet), (Get-SheetDataRange $Other)
    if ($null -eq $a -or $null -eq $b) { return ($null -eq $a -and $null -eq $b) }
    $x, $y = (Get-CellGrid $a 'Value2'), (Get-CellGrid $b 'Value2')
    if ($x.GetLength(0) -ne $y.GetLength(0) -or $x.GetLength(1) -ne $y.GetLength(1)) { return $false }
    for ($r = 1; $r -le $x.GetLength(0); $r++) {
        for ($c = 1; $c -le $x.GetLength(1); $c++) { if ([string]$x[$r, $c] -cne [string]$y[$r, $c]) { return $false } }
    }
    return $true
}

function Get-SheetCopyPlan($Document, $Copy) {
    <# 시트 복사의 자리 — @{ From; After }, 이미 든 시트면 @{ Already(그 시트) }, 못 할 까닭이 있으면 그 글자. 시트(있나 · 숨었나) · 이름 부딪침을
       본다. 문서를 안 건드린다 #>
    $from = Get-PlanSheet $Document $Copy.From
    if ($from -is [string]) { return $from }
    $after = Get-PlanSheet $Document $Copy.After
    if ($after -is [string]) { return $after }
    $visible = Get-ExcelSheetVisible $from
    if ($null -eq $visible) { return ($SHEET_COPY_STATE_UNREAD -f $from.Name) }
    if ($visible -ne $XL_SHEET_VISIBLE) { return "시트 「$($from.Name)」 가 숨은 시트다 — 본뜬 시트도 숨어 미리 보기에서 안 보인다. 사람이 시트를 보인 뒤 다시 부른다" }
    $have = $null
    try { $have = $Document.Sheets.Item($Copy.Name) } catch { }
    if ($null -ne $have) {
        if ((Test-ExcelGridSheet $have) -and (Test-SameValues $from $have)) { return @{ Already = $have } }
        return "시트 「$($have.Name)」 가 이미 있고 「$($from.Name)」 와 값이 다르다 — 다른 이름을 주거나, 그 시트를 쓰려면 cells 로 고친다"
    }
    return @{ From = $from; After = $after }
}

function Get-SheetReads($Sheet, $Others) {
    <# 시트의 수식이 읽는 다른 시트들 — 시트 이름(``Others`` 가운데) → 그 시트를 가리키는 칸 주소들. 수식 글에서 「이름!」 · 「'이름'!」 을
       찾는다. 셈 #>
    $out = [ordered]@{}
    $range = Get-SheetDataRange $Sheet
    if ($null -eq $range) { return $out }
    $formulas = Get-CellGrid $range 'Formula'
    $patterns = @{}
    foreach ($n in $Others) {
        $patterns[$n] = "(?:'" + [regex]::Escape($n.Replace("'", "''")) + "'|(?<![\p{L}\p{N}_.'])" + [regex]::Escape($n) + ')!'
    }
    for ($r = 1; $r -le $formulas.GetLength(0); $r++) {
        for ($c = 1; $c -le $formulas.GetLength(1); $c++) {
            $text = [string]$formulas[$r, $c]
            if (-not $text.StartsWith('=')) { continue }
            foreach ($n in $Others) {
                if ($text -notmatch $patterns[$n]) { continue }
                if (-not $out.Contains($n)) { $out[$n] = New-Object System.Collections.ArrayList }
                [void]$out[$n].Add([string]$Sheet.Cells.Item($r, $c).Address($false, $false))
            }
        }
    }
    return $out
}

function Get-CopyFollowers($Document, $From, $New) {
    <# 본뜬 시트(``New``)에 따라온 것 — @{ Reads(「「시트」 N 곳(B3 · B4)」 글들); Names(새 시트 범위로 선 이름들); Tables(「옛 표 → 새 표」 글들) } #>
    $others = @(@($Document.Worksheets) | ForEach-Object { [string]$_.Name } | Where-Object { $_ -ne [string]$New.Name })
    $reads = Get-SheetReads $New $others
    $readWords = @(foreach ($n in $reads.Keys) {
        $at = @($reads[$n])
        $more = if ($at.Count -gt $SHEET_COPY_SHOWN_MAX) { ' …' } else { '' }
        "「$n」 $($at.Count) 곳($(@($at | Select-Object -First $SHEET_COPY_SHOWN_MAX) -join ' · ')$more)"
    })
    $prefixes = @("'$(([string]$New.Name).Replace("'", "''"))'!", "$($New.Name)!")
    $names = @(foreach ($n in @($New.Names)) {
        $full = [string]$n.Name
        foreach ($p in $prefixes) { if ($full.StartsWith($p)) { $full.Substring($p.Length) } }
    })
    $tables = @()
    $old, $now = @($From.ListObjects), @($New.ListObjects)
    for ($i = 0; $i -lt [Math]::Min($old.Count, $now.Count); $i++) {
        if ([string]$old[$i].Name -ne [string]$now[$i].Name) { $tables += "$($old[$i].Name) → $($now[$i].Name)" }
    }
    return @{ Reads = $readWords; Names = $names; Tables = $tables }
}

function Get-FollowersWord($Followers) {
    <# 따라온 것을 말 한 토막으로 #>
    $parts = @()
    $parts += if ($Followers.Reads.Count) { "새 시트의 수식이 읽는 다른 시트 $($Followers.Reads -join ' · ')" } else { '새 시트의 수식은 다른 시트를 안 읽는다' }
    if ($Followers.Names.Count) { $parts += "새 시트 범위로 선 이름 $($Followers.Names -join ' · ')" }
    if ($Followers.Tables.Count) { $parts += "새 표 이름 $($Followers.Tables -join ' · ')" }
    return ($parts -join ' · ')
}

function Get-BookLinks($Document) {
    <# 통합 문서의 바깥 연결(엑셀 통합 문서) 이름들 — 없으면 빈 모음(앱은 빈 값을 준다) #>
    return @(@($Document.LinkSources($XL_LINK_EXCEL)) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ })
}

function Remove-CopiedSheet($Document, $Sheet) {
    <# 본뜬 시트를 걷는다 — 걷었으면 참. 걷기 전의 통합 문서로 돌아간다(3D 참조 · 이름도 앱이 되돌린다) #>
    $count = [int]$Document.Sheets.Count
    try { [void]$Sheet.Delete() } catch { return $false }
    return ([int]$Document.Sheets.Count -eq $count - 1)
}

function Copy-SheetAs($Document, $Copy, $Progress) {
    <# 시트 복사(``Copy`` — Read-SheetCopySpec 의 SheetCopy) — @{ Where; Reads; Names } 를 내고, 못 할 까닭이 있으면 @{ Why } (이미 들었으면
       Already 도). 다른 시트의 셈이나 바깥 연결이 바뀌면 새 시트를 걷고 Why 를 낸다. 고치다 멈추면 새 시트를 걷어 보고 걷었나를 말에 실어
       던진다 — ``Progress``(@{ reached; window })에 어디까지 갔나와 창의 상태를 남긴다. 저장은 안 한다 #>
    $plan = Get-SheetCopyPlan $Document $Copy
    if ($plan -is [string]) { return @{ Why = $plan } }
    if ($plan.Already) {
        $where = "시트 「$($plan.Already.Name)」(「$($Copy.From)」 을 본떴다)"
        return @{ Why = "이미 들었다 — $where 가 이미 있고 값이 같다. 아무것도 안 고쳤다"; Already = @{ op = 'sheet_copy'; where = $where } }
    }
    $from = $plan.From
    $where = "시트 「$($Copy.Name)」(「$($from.Name)」 을 본떠 「$($plan.After.Name)」 뒤에)"
    $clean = Test-Clean $Document
    $probe = @{ Before = (Get-FormulaValues $Document '' 0 0); Base = (Get-FormulaValues $Document '' 0 0) }
    $links = Get-BookLinks $Document
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$where 을 세우는 중"
    $new = $null
    try {
        $new = Get-AddedSheets $Document { $from.Copy([System.Reflection.Missing]::Value, $plan.After) } | Select-Object -First 1
        if ($null -eq $new) { throw '엑셀이 본뜬 시트를 안 세웠다' }
        $new.Name = $Copy.Name
        $counters = @(Get-CellWords $Document @(Get-ChangedFormulas $probe.Before $probe.Base (Get-FormulaValues $Document '' 0 0)))
        $newLinks = @(Get-BookLinks $Document | Where-Object { $links -notcontains $_ })
        $followers = Get-CopyFollowers $Document $from $new
    } catch {
        $cause = $_.Exception.Message
        if ($null -eq $new) { $Progress.window = $WINDOW_UNTOUCHED; throw $cause }
        if (Remove-CopiedSheet $Document $new) { $Progress.window = $WINDOW_RESTORED; throw "$cause — 본뜬 시트를 걷어 옛 판으로 되돌렸다" }
        throw "$cause — 본뜬 시트를 못 걷었다. 창의 통합 문서에 그 시트가 든 채다"
    }
    $why = ''
    if ($counters.Count) { $why = "다른 시트의 수식이 새 시트를 셈한다($(Get-CountersWord $counters)) — 시트 사이를 잇는 참조 안에 세워 「$($from.Name)」 의 숫자가 합계에 두 번 든다. 그 범위 밖의 시트를 after 로 준다" }
    elseif ($newLinks.Count) { $why = "본뜬 시트가 바깥 연결($($newLinks -join ' · '))을 세웠다 — 그 문서를 여는 사람마다 연결 업데이트를 묻는다" }
    if ($why) {
        if (-not (Remove-CopiedSheet $Document $new)) { throw "$why — 본뜬 시트를 못 걷었다. 창의 통합 문서에 그 시트가 든 채다" }
        if ($clean) { $Document.Saved = $true }   # 걷은 판은 본뜨기 전과 같다
        return @{ Why = "본뜬 시트를 걷었다 — $why. 아무것도 안 고쳤다" }
    }
    return @{ Where = "$where — $(Get-FollowersWord $followers)"; Reads = $followers.Reads; Names = $followers.Names }
}
