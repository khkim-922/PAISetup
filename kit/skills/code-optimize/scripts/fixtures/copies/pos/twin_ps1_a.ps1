# 표본 — twin_ps1_b.ps1 과 같은 몸을 든다.
function Get-Summary {
    param([object[]]$Rows)
    $total = 0
    $kinds = @{}
    $worst = $null
    foreach ($row in $Rows) {
        $total += $row.Count
        $kinds[$row.Kind] = [int]$kinds[$row.Kind] + $row.Count
        if ($null -eq $worst -or $row.Count -gt $worst.Count) {
            $worst = $row
        }
    }
    return @{ Total = $total; Kinds = $kinds; Worst = $worst }
}
