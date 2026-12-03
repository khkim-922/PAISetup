# 표본 — 함수 밖에서 돌며 찍는 스크립트.
function Get-Double {
    param([int]$N)
    return $N * 2
}

$total = 0
foreach ($arg in $args) {
    $total += Get-Double -N ([int]$arg)
}
Write-Output $total
