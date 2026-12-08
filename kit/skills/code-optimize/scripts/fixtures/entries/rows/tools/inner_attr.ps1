# 표본 — CmdletBinding 이 없어도 param() 안에 [Parameter( 가 서면 PowerShell 이 고급으로 읽는다.
param(
  [Parameter(Mandatory)][string]$Out
)
Write-Output $Out
