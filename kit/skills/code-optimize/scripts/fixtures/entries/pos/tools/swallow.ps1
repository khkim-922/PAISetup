# 표본 — 남은 인자를 다 삼키는 고급 스크립트.
[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)
Write-Output $Rest.Count
