<#
    글자 층이 없는 스캔본 PDF 의 고른 쪽을 그림으로 받아 판독하고 그 쪽 그림과 함께 글로 낸다 — 쪽 그림은 `acrobat-pages`, 판독은 `ocr-image`, 글의 꼴은 `shape-text` 가 맡고 여기는 그 차례를 잇는다. 판독은
    ocr-image.ps1 이 든다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 Acrobat 쪽 받기 · 판독 다음에 싣는다. 왜 이 길인가 · 깨지기 쉬운 자리는 references/DESIGN.md 「스캔본 쪽 판독」이 든다.
#>

function New-ScanSession {
    <# 판독하는 한 판의 준비 — 판독 엔진을 먼저 세우고(없으면 Acrobat 을 띄우기 전에 진다) Acrobat 판을 준비한다(New-AcrobatSession).
       못 하면 던진다(그 판의 PDF 는 부르는 쪽이 실패로 센다). 내는 것: @{ Exe; Job } #>
    param([IntPtr]$Job = [IntPtr]::Zero)
    Initialize-OcrEngine
    return (New-AcrobatSession -Job $Job)
}

function Read-ScanPages {
    <# 감긴 PDF 하나의 고른 쪽을 판독하는 걸음을 엮는다 — 쪽 그림 받기(Save-AcrobatPages · Acrobat 은 여기서 닫힌다) → 쪽마다 판독 → 그림
       줄이기 → 글 짓기. 받는 것: -Session(New-ScanSession) -LiteralPath -Pages(준 차례 · 비면 안 된다) -ShotDir(쪽 그림을 둘 폴더 · 없으면
       짓는다). 쪽 그림은 줄인 WebP(못 줄이면 PNG)로 -ShotDir 에 남는다. 내는 것: @{ Text; Visual = @{}; Pages; ShotDir; Shots = 쪽 그림 이름들 } #>
    param($Session, [string]$LiteralPath, [int[]]$Pages, [string]$ShotDir)
    if ($Pages.Count -eq 0) { throw $SCAN_NEEDS_PAGES }
    $got = @(Save-AcrobatPages -Session $Session -LiteralPath $LiteralPath -Pages $Pages -Dir $ShotDir -NameFormat $SCAN_SHOT_NAME)
    foreach ($part in $got) { $part.Text = Read-ImageText -LiteralPath $part.Png }
    $shrunk = Convert-ShotsToWebp -Png @($got | ForEach-Object { $_.Png })
    foreach ($part in $got) { $part.Shot = [IO.Path]::GetFileName($shrunk[$part.Png]) }
    $out = [System.Text.StringBuilder]::new()
    Add-ScanText -Out $out -Parts $got -Pages $Pages
    return @{ Text = $out.ToString(); Visual = @{}; Pages = $Pages; ShotDir = (Resolve-Path -LiteralPath $ShotDir).Path
              Shots = @($got | ForEach-Object { $_.Shot }) }
}
