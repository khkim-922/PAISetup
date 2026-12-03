# 표본 — ring_one.ps1 과 서로 점 소싱하는 고리의 다른 쪽.
if (-not $script:RingOneLoaded) {
    $script:RingOneLoaded = $true
    . "$PSScriptRoot\ring_one.ps1"
}
function Get-RingTwo { 'two' }
