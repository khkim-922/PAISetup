<#
    drm-office-read 의 그림 판독 — Windows 내장 판독기(Windows.Media.Ocr)로 그림 파일 하나의 글을 줄마다 받는다.
    바깥은 WinRT 판독 엔진 하나다. 따로 깔 것이 없고(Windows 10 이상) 언어는 그 PC 의 Windows 언어 팩이 정한다.
    실어도 아무것도 안 돈다 — 엔진은 처음 판독할 때 한 번 세운다(판독을 안 부르는 판이 WinRT 를 싣는 값을 안 치른다).
    싣개 office-read.ps1 이 싣는다.
#>

$script:OcrEngine = $null
$script:OcrAsTask = $null

function Initialize-OcrEngine {
    <# 판독 엔진을 한 번 세운다 — WinRT 형을 싣고 $OCR_LANG 엔진을 지어 스크립트 범위에 둔다. 그 언어가 없으면 있는 언어를 대며 던진다.
       두 번째 부름부터는 아무것도 안 한다. 엔진 #>
    if ($script:OcrEngine) { return }
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
    $null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
    $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
    $null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
    # WinRT 의 비동기 물음은 PowerShell 5.1 이 못 기다린다 — .NET 의 AsTask 로 바꿔 기다린다(제네릭 하나짜리를 고른다)
    $script:OcrAsTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } |
        Select-Object -First 1
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language $OCR_LANG))
    if (-not $engine) {
        $have = (@([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag }) -join ', ')
        throw ($SCAN_NO_OCR -f $OCR_LANG, $(if ($have) { $have } else { '없음' }))
    }
    $script:OcrEngine = $engine
}

function Wait-WinRtResult($Operation, [Type]$Type) {
    <# WinRT 비동기 물음 하나를 기다려 그 답을 낸다 — 한도($OCR_WAIT_MS)를 넘기면 던진다. 엔진 #>
    $task = $script:OcrAsTask.MakeGenericMethod($Type).Invoke($null, @($Operation))
    if (-not $task.Wait($OCR_WAIT_MS)) { throw "판독기가 $($OCR_WAIT_MS / 1000) 초 안에 답하지 않았다" }
    return $task.Result
}

function Read-ImageText {
    <# 그림 파일 하나(온전한 경로 · PNG)를 판독해 줄마다 이은 글을 낸다 — 엔진이 없으면 먼저 세운다. 그림이 판독기 한도
       (MaxImageDimension)보다 크면 던진다. 엔진 · 파일 #>
    param([Parameter(Mandatory = $true)][string]$LiteralPath)
    Initialize-OcrEngine
    $file = Wait-WinRtResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($LiteralPath)) ([Windows.Storage.StorageFile])
    $stream = Wait-WinRtResult ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Wait-WinRtResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Wait-WinRtResult ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $max = [Windows.Media.Ocr.OcrEngine]::MaxImageDimension
        if ($bitmap.PixelWidth -gt $max -or $bitmap.PixelHeight -gt $max) {
            throw "그림이 판독기 한도($max px)보다 크다: $($bitmap.PixelWidth)x$($bitmap.PixelHeight)"
        }
        $result = Wait-WinRtResult ($script:OcrEngine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        return (@($result.Lines | ForEach-Object { $_.Text }) -join [Environment]::NewLine)
    } finally { $stream.Dispose() }
}
