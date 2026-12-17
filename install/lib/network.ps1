#region 망 — 닿는지 묻고, 큰 것을 받고, 이 PC 가 믿는 TLS 뿌리를 Node 에 잇는다





# 이 자리 · 이 고른 제품에서 VS Code 가 필수인가 — 사내에서 고른 제품 가운데 VS Code 확장으로 깔리는 것이 있으면 참이다. 사내는
#   Claude · Codex 를 VS Code 확장으로 쓰는 것이 주 무대라 필수고, 확장이 없는 제품(Copilot — CLI · 데스크탑 앱뿐)만 고르면 VS Code 를
#   쓸 데가 없다. 어느 제품이 확장으로 깔리나는 확장 표(`$Extensions`)의 행과 그 행이 이 자리에서 깔리나(`Test-ProductHere`)가 든다.
#   「준비」의 「자리」 칸이 참이면 VS Code 칸을 꺼도 깔고(기록은 사람이 고른 값 그대로 둔다), `-Describe` 는 모든 제품으로 물어
#   `vscode|required` 를 내고 확장으로 깔리는 제품을 `product-vscode|키` 로 알려, 설치 창이 고른 제품을 따라 칸을 잠그고 푼다.
function Test-VsCodeRequired([string]$Site, [string[]]$PickKeys) {
  if ($Site -ne 'inside') { return $false }
  return [bool]@($Extensions | Where-Object { ($PickKeys -contains $_.Key) -and (Test-ProductHere $_ $false) }).Count
}

# 한 호스트(443)에 TLS 를 걸어 @{ Root = 체인의 뿌리; Trusted = 윈도우가 그 체인을 믿나 } 를 낸다. 못 닿으면 `$null` — 못 닿은
#   것과 못 믿는 것은 다른 명제라 부르는 쪽이 갈라 쓴다.
#   검증 콜백은 무조건 참을 낸다 — 여기는 신뢰를 정하는 자리가 아니라 상대가 내미는 것을 보는 자리다(거절하면 볼 것도 못 본다).
#   폐기 목록(CRL)을 못 물어본 것은 미신뢰가 아니라 그 갈래만 덜고 판정한다.
# ⚠ **믿나는 `Build()` 로 묻고 저장소(`Cert:\...\Root`)를 훑지 않는다** — 윈도우는 루트 CA 를 필요할 때 받아 오므로 저장소는
#   상태가 아니라 캐시라, 맨바닥 기계에서 멀쩡히 신뢰되는 공개 CA 를 「모르는 CA」로 찍는다.
function Get-ChainRoot([string]$HostName, [int]$TimeoutMs = 5000) {
  $c = $null; $s = $null
  try {
    $c = New-Object Net.Sockets.TcpClient
    if (-not $c.ConnectAsync($HostName, 443).Wait($TimeoutMs)) { return $null }
    $s = New-Object Net.Security.SslStream($c.GetStream(), $false, { $true })
    $s.AuthenticateAsClient($HostName)
    if (-not $s.RemoteCertificate) { return $null }
    $leaf = New-Object Security.Cryptography.X509Certificates.X509Certificate2 $s.RemoteCertificate
    $ch = New-Object Security.Cryptography.X509Certificates.X509Chain
    $null = $ch.Build($leaf)
    if ($ch.ChainElements.Count -lt 1) { return $null }
    $blocking = @($ch.ChainStatus | Where-Object {
      $_.Status -ne 'RevocationStatusUnknown' -and $_.Status -ne 'OfflineRevocation' })
    return @{
      Root    = $ch.ChainElements[$ch.ChainElements.Count - 1].Certificate
      Trusted = ($blocking.Count -eq 0)
    }
  } catch { return $null }
  finally { if ($s) { $s.Dispose() }; if ($c) { $c.Dispose() } }
}

# 인증서 파일 한 장에서 든 것을 다 꺼내 목록으로 낸다(못 읽으면 빈 목록) — PEM 묶음(여러 장)과 `.cer`(한 장) 둘 다 받는다.
#   확장자가 아니라 바이트로 꼴을 가른다 — `.cer` 안에 PEM 이 든 일이 흔하다.
function Read-CertFile([string]$Path) {
  $out = @()
  try {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $text  = [Text.Encoding]::ASCII.GetString($bytes)
    if ($text -match '-----BEGIN CERTIFICATE-----') {
      foreach ($m in [regex]::Matches($text, '(?s)-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----')) {
        try {
          $raw = [Convert]::FromBase64String(($m.Groups[1].Value -replace '\s', ''))
          $out += New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$raw)
        } catch { }   # 한 장이 깨져도 나머지는 산다
      }
    } else {
      $out += New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$bytes)
    }
  } catch { }
  return $out
}

# ── Node 에 신뢰를 잇는다 — **새 신뢰를 만드는 것이 아니라 있는 것을 파생한다** ──────
# 윈도우 신뢰 저장소가 이 PC 의 신뢰 진본인데 Node 는 제가 안고 다니는 CA 목록만 본다 — TLS 를 가로채는 망에서 브라우저 · git ·
#   파워셸은 멀쩡한데 `code --install-extension` 과 `npm` 만 죽는다. Node 에게 알려주는 자리가 `NODE_EXTRA_CA_CERTS` 하나다
#   (런타임마다 제 신뢰 목록을 드는 같은 병의 Node 갈래 — 파이썬은 `truststore` 가 든다, git 은
#   `http.sslBackend=schannel` 로 저장소를 본다).
# 검증을 끄지 않는다 — 그 변수는 기본 목록에 더한다. VS Code 의 `http.proxyStrictSSL: false` 는 검증 자체를 없애므로 안 쓴다.
# 판정은 사건(「가로채였나」)이 아니라 상태로 한다 — 잰 뿌리를 이 PC 가 이미 신뢰하나. 신뢰하면 담고, 아니면 안 담고 이름을 대
#   마주친 아무 가로채기나 믿는 자가 되지 않는다. 가로채인 것만 골라 담지 않는다 — Node 가 이미 아는 것을 여기서 못 재고, 더
#   담아도 무해하다(더하는 목록이다).
# 받는 것 — `$TlsHosts` · 값 파일의 `#corp-ca`. 내는 것 — 홈의 `node-ca.pem` 과 사용자 환경변수 `NODE_EXTRA_CA_CERTS`. 진 것은
#   빨간 줄과 `$Fails` 다.
function Wire-NodeTrust {
  # 신뢰의 근거는 둘이고 둘 다 이 PC 밖에서 정해진 것이다 — 설치기가 짓지 않는다.
  #   ① 윈도우가 그 체인을 믿는가 — `Get-ChainRoot` 의 `Trusted`
  #   ② 값 파일이 `#corp-ca` 로 가리킨 파일 — 회사가 배포 묶음에 실어 보낸 것. 맨바닥 VDI 는 회사 CA 를 아직 안 받은 채로 떠, ①만
  #      보면 「모르는 CA」로 멈추고 맨바닥을 못 세운다
  $corp = @()
  $corpRel = Read-Directive $script:DistEnvFile 'corp-ca'
  if ($corpRel) {
    $corpPath = if ([IO.Path]::IsPathRooted($corpRel)) { $corpRel }
                else { Join-Path $script:Here $corpRel }
    if (Test-Path -LiteralPath $corpPath) {
      $corp = @(Read-CertFile $corpPath)
      if ($corp.Count) { Write-Host "  회사 CA $($corp.Count)장 — $(Split-Path -Leaf $corpPath)" }
      else {
        Write-Host "  ! 회사 CA 파일에서 인증서를 읽지 못함 — $corpPath" -ForegroundColor Red
        $script:Fails.Add('Node 신뢰 배선 (회사 CA 파일을 읽지 못함)')
      }
    } else {
      # 값 파일이 가리켰는데 없는 것은 배포가 빠뜨린 것이고, 그 빠짐은 CA 가 없는 PC 에서만 드러난다 — 빨강으로 말한다.
      Write-Host "  ! 설정 파일에 지정된 회사 CA 가 없음 — $corpPath" -ForegroundColor Red
      $script:Fails.Add('Node 신뢰 배선 (회사 CA 없음)')
    }
  }

  # 실어 온 것의 지문 — 윈도우가 아직 모르는 CA 라도 이것에 있으면 근거가 선다.
  $corpTp = @{}
  foreach ($c in $corp) { $corpTp[$c.Thumbprint] = $true }

  # 실어 보낸 것은 잰 뿌리와 안 맞아도 담는다 — 그 파일이 그 자리의 진본이고, 다시 거르면 판단이 두 자리에 산다.
  $roots   = @{}
  foreach ($c in $corp) { $roots[$c.Thumbprint] = $c }
  $unknown = @()
  foreach ($h in $script:TlsHosts) {
    $r = Get-ChainRoot $h
    if (-not $r) { continue }                       # 못 닿은 것과 못 믿는 것은 다른 명제다
    # 근거 둘 — 윈도우가 그 체인을 믿거나, 뿌리가 회사가 실어 온 목록에 있거나.
    if ($r.Trusted -or $corpTp[$r.Root.Thumbprint]) { $roots[$r.Root.Thumbprint] = $r.Root }
    else { $unknown += "$h  ->  $($r.Root.Subject)" }
  }

  if ($unknown) {
    # 여기서 안 묻는다 — 이 PC 가 모르는 CA 를 신뢰할지는 설치기가 낼 판단이 아니다.
    Write-Host '  ! 이 PC 가 모르는 CA 가 연결 경로에 있음 — 추가하지 않음:' -ForegroundColor Red
    $unknown | ForEach-Object { Write-Host "      $_" }
    Write-Host '     회사 루트 인증서가 아직 이 PC 에 없습니다. 설치 패키지에 함께 넣으려면'
    Write-Host '     값 파일에 `#corp-ca = <파일>` 을 넣고 그 파일을 함께 두세요.'
    $script:Fails.Add('Node 신뢰 배선 (모르는 CA)')
  }
  if ($roots.Count -eq 0) {
    Write-Host '  추가할 인증서 없음 (어느 주소에도 연결되지 않음)'
    return
  }

  # PEM 으로 뽑는다. `BEGIN` 앞의 글자는 파서가 무시하므로 무엇인지 적어 둔다 — 이 파일을 연 사람이 왜 여기 있는지 알게.
  $sb = New-Object Text.StringBuilder
  [void]$sb.AppendLine('# Node 가 볼 CA 묶음 — install.ps1 이 뽑았다. 손으로 고치지 않는다.')
  [void]$sb.AppendLine('# 진본은 윈도우 신뢰 저장소다. 여기 있는 것은 이 PC 가 이미 믿는 것 중')
  [void]$sb.AppendLine('# 이 설치가 실제로 여는 자리의 체인 뿌리만 뽑아 온 사본이라, 다시 뽑으면 새로 선다.')
  foreach ($r in $roots.Values) {
    [void]$sb.AppendLine("# $($r.Subject)")
    [void]$sb.AppendLine('-----BEGIN CERTIFICATE-----')
    [void]$sb.AppendLine([Convert]::ToBase64String($r.RawData, 'InsertLineBreaks'))
    [void]$sb.AppendLine('-----END CERTIFICATE-----')
  }

  # ⚠ **BOM 을 안 찍는다** — PEM 파서는 바이트로 읽어, 앞에 BOM 이 붙으면 첫 줄이 어긋난다.
  $target = Join-Path $homeDir 'node-ca.pem'
  # 갈아 끼워 쓴다(`Write-FileSafely`) — 쓰다 멎어도 반쪽 묶음이 남지 않는다. 같으면 안 쓴다.
  $pemOld = $null
  try { if (Test-Path -LiteralPath $target -PathType Leaf) { $pemOld = [IO.File]::ReadAllBytes($target) } } catch { }
  $pemWrote = Write-FileSafely $target ((New-Object Text.UTF8Encoding($false)).GetBytes($sb.ToString())) $pemOld
  if ($pemWrote.Did -ceq 'linked') { Write-Host "  ! CA 묶음 — $($pemWrote.Why) · 설정하지 않음 ($target)" -ForegroundColor Yellow; return }
  if ($pemWrote.Did -cne 'written' -and $pemWrote.Did -cne 'unlinked' -and $pemWrote.Did -cne 'same') {
    Write-Host "  ! CA 묶음을 저장하지 못함 — $($pemWrote.Why)" -ForegroundColor Red
    $script:Fails.Add('Node 신뢰 배선 (파일 쓰기)')
    return
  }

  # ⚠ **남의 파일을 안 덮는다** — Node 는 이 변수 하나만 보므로 덮으면 저쪽 신뢰가 조용히 사라진다. 레지스트리에서 읽는다 —
  #   이 창의 값은 우리가 방금 넣었을 수 있다.
  $cur = [Environment]::GetEnvironmentVariable('NODE_EXTRA_CA_CERTS', 'User')
  if ($cur -and $cur -ne $target -and (Test-Path -LiteralPath $cur)) {
    Write-Host '  ! NODE_EXTRA_CA_CERTS 가 이미 다른 파일을 가리킴 — 덮어쓰지 않음' -ForegroundColor Red
    Write-Host "      현재 값:            $cur"
    Write-Host "      설치기가 만든 파일:  $target"
    Write-Host '     두 파일을 하나로 합친 뒤 그 파일을 가리키게 하세요.'
    $script:Fails.Add('Node 신뢰 배선 (이미 다른 파일을 가리킴)')
    return
  }

  Write-Host ("  CA {0}장 — {1}" -f $roots.Count, (($roots.Values | ForEach-Object {
    if ($_.Subject -match 'CN=([^,]+)') { $Matches[1] } else { $_.Subject }
  }) -join ' · '))
  Plant-Var 'NODE_EXTRA_CA_CERTS' $target
}

# 큰 것을 여러 연결로 나눠 받는 자 — `Get-Download` 가 먼저 부른다. 내는 것 `done`(다 받았다) · `single`(이 길이 안 선다 — 한 연결로
#   받으라). 받는 도중의 실패는 던진다(한 연결 길도 같은 자리에서 진다).
#   서는 조건 — HEAD 가 크기를 주고 그 크기가 `$DownloadSplitMin` 이상이며, `$DownloadParts` 조각 요청이 다 206 으로 제 범위와 전체 크기를
#   맞게 답한다. 하나라도 어긋나면 몸통을 읽기 전에 거두고 `single` 이다 — 범위를 무시하고 200 으로 통째 주는 길에서 같은 파일을 여러 번
#   안 받는다.
#   시계 — HEAD 와 조각 머리는 `$VendorHeadCap` 안에 와야 하고, 안 오면 `single` 이다 — 머리를 오래 붙드는 길(막힌 망 · 파일을 통째로
#   받아 검사하는 프록시)은 한 연결 길의 제 시계(`$WaitSec`)로 넘긴다. 이 길이 그 시계를 한 번 더 쓰면 실패까지 기다림이 두 배가 된다.
#   몸통은 `$WaitSec` 동안 한 바이트도 안 오면 끊는다 — 한 연결 길의 `ReadWriteTimeout` 과 같은 몫이다.
# ⚠ **호스트당 연결 수를 이 주소에만 연다** — .NET Framework 의 기본은 호스트당 2 라, 안 열면 조각이 둘씩만 돈다.
# ⚠ **조각마다 받은 길이를 잰다** — 파일은 처음에 전체 크기로 잡아 두므로 파일 크기로는 덜 받은 조각이 안 보인다.
function Get-DownloadParts([string]$Url, [string]$OutFile, [int]$WaitSec) {
  Add-Type -AssemblyName System.Net.Http
  $hc = New-Object Net.Http.HttpClient
  $hc.Timeout = [TimeSpan]::FromSeconds($WaitSec)
  [void]$hc.DefaultRequestHeaders.UserAgent.TryParseAdd('PAISetup')
  $cts = New-Object Threading.CancellationTokenSource
  $res = @(); $outs = @()
  try {
    $ask = $hc.SendAsync((New-Object Net.Http.HttpRequestMessage 'HEAD', $Url), $cts.Token)
    try { if (-not $ask.Wait($VendorHeadCap * 1000)) { $cts.Cancel(); return 'single' } } catch { return 'single' }
    $head = $ask.Result
    $final = $head.RequestMessage.RequestUri
    $total = $head.Content.Headers.ContentLength
    $ok    = $head.IsSuccessStatusCode
    $head.Dispose()
    if (-not $ok -or -not $total -or $total -lt $DownloadSplitMin) { return 'single' }
    if ($Url -like 'https:*' -and $final.Scheme -ne 'https') { throw "https 로 요청했는데 $($final.Scheme) 로 전환됨 ($($final.Host))" }
    $n = $DownloadParts
    [Net.ServicePointManager]::FindServicePoint($final).ConnectionLimit = [Math]::Max($n, [Net.ServicePointManager]::FindServicePoint($final).ConnectionLimit)
    $size = [long][Math]::Ceiling($total / $n)
    $from = @(for ($i = 0; $i -lt $n; $i++) { [long]$i * $size })
    $want = @(for ($i = 0; $i -lt $n; $i++) { [Math]::Min($from[$i] + $size, $total) - $from[$i] })
    $sends = @(for ($i = 0; $i -lt $n; $i++) {
      $rq = New-Object Net.Http.HttpRequestMessage 'GET', $final
      $rq.Headers.Range = New-Object Net.Http.Headers.RangeHeaderValue $from[$i], ($from[$i] + $want[$i] - 1)
      $hc.SendAsync($rq, [Net.Http.HttpCompletionOption]::ResponseHeadersRead, $cts.Token)
    })
    $all = $false
    try { $all = [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]$sends, $VendorHeadCap * 1000) } catch { }
    $res = @($sends | Where-Object { $_.Status -eq 'RanToCompletion' } | ForEach-Object { $_.Result })
    if (-not $all -or $res.Count -ne $n) { $cts.Cancel(); return 'single' }
    # 조각마다 제 넘김 끝도 https 여야 한다 — HEAD 의 끝만 보면 GET 이 따로 http 로 넘겨진 조각을 쓴다. 어긋나면 한 연결 길이 던진다.
    for ($i = 0; $i -lt $n; $i++) {
      $cr = $res[$i].Content.Headers.ContentRange
      if ([int]$res[$i].StatusCode -ne 206 -or -not $cr -or $cr.From -ne $from[$i] -or $cr.Length -ne $total -or
          $res[$i].Content.Headers.ContentLength -ne $want[$i] -or
          ($Url -like 'https:*' -and $res[$i].RequestMessage.RequestUri.Scheme -ne 'https')) { return 'single' }
    }
    Write-Host ('        {0}개 연결로 나눠 다운로드 — {1:N1} MB' -f $n, ($total / 1MB))
    $file = [IO.File]::Create($OutFile)
    $file.SetLength($total)
    $file.Close()
    $copies = @(for ($i = 0; $i -lt $n; $i++) {
      $o = New-Object IO.FileStream $OutFile, ([IO.FileMode]::Open), ([IO.FileAccess]::Write), ([IO.FileShare]::ReadWrite)
      [void]$o.Seek($from[$i], [IO.SeekOrigin]::Begin)
      $outs += $o
      $res[$i].Content.ReadAsStreamAsync().Result.CopyToAsync($o, 1048576, $cts.Token)
    })
    # ⚠ **줄로 말한다 — 막대가 아니라.** 한 연결 길과 같은 꼴 · 같은 10% 눈금이다.
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $still = [Diagnostics.Stopwatch]::StartNew()
    $last = 0.0; $mark = 0
    while (-not [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]$copies, 1000)) {
      $got = 0.0
      for ($i = 0; $i -lt $n; $i++) { $got += $outs[$i].Position - $from[$i] }
      if ($got -gt $last) { $last = $got; $still.Restart() }
      elseif ($still.Elapsed.TotalSeconds -ge $WaitSec) { $cts.Cancel(); throw "${WaitSec}초 동안 데이터를 받지 못함 ($($final.Host))" }
      $pct = [Math]::Floor(($got / $total) * 100)
      if ($pct -ge ($mark + 10)) {
        $mark = $pct - ($pct % 10)
        if ($DownloadTicks) { Write-Host ('        {0}% · {1:N1} / {2:N1} MB' -f $mark, ($got / 1MB), ($total / 1MB)) }
      }
    }
    for ($i = 0; $i -lt $n; $i++) {
      if ($outs[$i].Position - $from[$i] -ne $want[$i]) { throw "조각 $($i + 1) 을 끝까지 받지 못함 ($($outs[$i].Position - $from[$i]) / $($want[$i]) 바이트)" }
    }
    Write-Host ('        다운로드 완료 — {0:N1} MB · {1:N1} MB/s' -f ($total / 1MB), ($total / 1MB / [Math]::Max($sw.Elapsed.TotalSeconds, 0.001)))
    return 'done'
  } catch [AggregateException] {
    throw $_.Exception.InnerException
  } finally {
    foreach ($o in $outs) { $o.Dispose() }
    foreach ($r in $res) { $r.Dispose() }
    $cts.Dispose(); $hc.Dispose()
  }
}

# 큰 것을 받는 자 — 주소를 `$OutFile` 로 흘려 쓰고, 가면서 10% 마다(크기를 안 주면 25MB 마다) 한 줄씩 말한다. 실패는 던진다.
#   `Invoke-WebRequest` 를 안 쓰는 까닭 셋 — 이 자리는 수백 MB 다:
#   · 몸통을 메모리에 물고 있다가 쓴다(5.1) — 그렇게 받으면 그 자체로 느리다
#   · 진행을 말할 자리가 없다 — 막대를 켜면 몇 배 느려지고, 끄면 몇 분이 통째로 조용하다(사람이 창을 닫는 시간이다)
#   · `ReadWriteTimeout` 손잡이가 없다 — `-TimeoutSec` 는 응답 머리가 오기까지만 들어, 느린 링크에서 몸통을 읽다 진다
#   두 시계를 다 못박는다 — `Timeout` 은 프록시가 파일을 통째로 받아 검사하고 머리를 내주기까지, `ReadWriteTimeout` 은 그다음 한 번
#   읽는 사이다.
# ⚠ **https 로 물은 받기가 넘김 끝에 http 에 닿으면 던진다** — 이 파워셸(.NET Framework)의 넘김 따라가기는 그 내려앉음을 막지 않는다.
#   서명이 없는 벤더 길은 https 로 받는 것이 울타리라(`Test-VendorFence`) 여기서 끊는다.
# 먼저 나눠 받기(`Get-DownloadParts`)를 묻고, 그 길이 안 서면 한 연결로 받는다.
function Get-Download([string]$Url, [string]$OutFile, [int]$WaitSec = 600) {
  if ((Get-DownloadParts $Url $OutFile $WaitSec) -eq 'done') { return }
  $req = [Net.HttpWebRequest]::Create($Url)
  $req.Timeout          = $WaitSec * 1000
  $req.ReadWriteTimeout = $WaitSec * 1000
  $req.UserAgent        = 'PAISetup'
  $res = $req.GetResponse()
  try {
    if ($Url -like 'https:*' -and $res.ResponseUri.Scheme -ne 'https') { throw "https 로 요청했는데 $($res.ResponseUri.Scheme) 로 전환됨 ($($res.ResponseUri.Host))" }
    $total = 0.0
    try { $total = [double]$res.ContentLength } catch { }
    $in  = $res.GetResponseStream()
    $out = [IO.File]::Create($OutFile)
    try {
      # ⚠ **줄로 말한다 — 막대가 아니라.** 화면 껍데기가 stdout 을 줄 단위로 읽어, 한 줄 안에서 덮어쓰는 꼴은 그쪽에 한 글자도
      #   안 닿는다.
      $buf = New-Object byte[] 1048576
      $got = 0.0
      $mark = 0
      while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
        $out.Write($buf, 0, $n)
        $got += $n
        if ($total -gt 0) {
          # 내림으로 센다 — `[int]` 는 반올림해 99.6% 가 곁의 MB 와 안 맞는 100% 로 찍힌다.
          $pct = [Math]::Floor(($got / $total) * 100)
          if ($pct -ge ($mark + 10)) {
            $mark = $pct - ($pct % 10)
            if ($DownloadTicks) { Write-Host ('        {0}% · {1:N1} / {2:N1} MB' -f $mark, ($got / 1MB), ($total / 1MB)) }
          }
        } elseif ($got -ge ($mark + 1) * 25MB) {
          # 크기를 안 주는 자리 — 몇 퍼센트인지는 못 말해도 **움직이고 있다**는 말은 한다.
          $mark++
          if ($DownloadTicks) { Write-Host ('        {0:N1} MB 다운로드됨' -f ($got / 1MB)) }
        }
      }
    } finally { $out.Close(); $in.Close() }
    # 끝난 줄을 따로 댄다 — 몫을 내림으로 세니 마지막 토막에서는 100% 가 안 뜬다. 마지막 줄은 받은 양으로 말한다.
    Write-Host ('        다운로드 완료 — {0:N1} MB' -f ($got / 1MB))
  } finally { $res.Close() }
}

#endregion 망
