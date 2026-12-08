# 표본 — CmdletBinding 이 없는 param() 이다. 아래 함수 안의 [Parameter( 는 그 함수의 인자다.
param([string]$Out)

function Get-Hash {
  param([Parameter(Mandatory)][string]$Path)
  Get-Content -LiteralPath $Path
}
Get-Hash $Out
