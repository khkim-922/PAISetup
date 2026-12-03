# 표본 — 빈 catch 로 오류를 삼킨다.
function Read-OrNothing {
    param([string]$Path)
    try {
        return Get-Content -LiteralPath $Path -Raw -ErrorAction Stop
    } catch {
    }
}
