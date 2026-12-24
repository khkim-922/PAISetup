# 걸음 「걷어내기」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

Remove-LedgerFiles
$null = Remove-OwnedDir (Join-Path $homeDir 'seeds') '홈 씨앗(~/.claude/seeds)'
Remove-NodeHomeLinks
Remove-NodeCa
Remove-GraphModule
Remove-OurShortcuts
foreach ($q in @($UninstallAsk | Where-Object { $RemoveKeys -contains $_.Key })) { Invoke-UninstallAsk $q }
$askLeft = @($UninstallAsk | Where-Object { $RemoveKeys -notcontains $_.Key } | ForEach-Object { $_.Label })
if ($askLeft.Count) { Write-Host ''; Write-Host "  고르지 않아 남긴 것 — $($askLeft -join ' · ')" }
