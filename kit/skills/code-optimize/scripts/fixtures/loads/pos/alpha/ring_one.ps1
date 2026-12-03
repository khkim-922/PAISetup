# 표본 — ring_two.ps1 과 서로 점 소싱하는 고리의 한쪽.
if (-not $script:RingTwoLoaded) {
    $script:RingTwoLoaded = $true
    . "$PSScriptRoot\ring_two.ps1"
}
function Get-RingOne { 'one' }
