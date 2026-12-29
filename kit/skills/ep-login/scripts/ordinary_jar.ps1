# 사람의 평소 Edge 의 쿠키 파일을 떠내고 그 암호 열쇠를 푼다 — Edge 가 떠 있어 잠겼을 때만 윈도 스냅샷을 하나 만들었다 지우며, 관리자 권한이 없거나 보안 제품이 막아 못 떠낸 까닭의 말이 여기서 나온다. 쿠키 값은 안 읽는다.
#
# 부르는 꼴:
#     powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ordinary_jar.ps1 <프로필 폴더> <떠낼 자리>
#   프로필 폴더 — Edge 의 사용자 데이터 폴더(그 아래 'Local State' 와 'Default\Network\Cookies' 가 산다)
#   떠낼 자리 — 쿠키 저장소 사본을 쓸 파일. 부르는 쪽이 판 안에서 지운다
#
# 내는 것 — 표준 출력에 JSON 한 줄. 종료 0 이면 {"key":<풀린 키 base64>,"copied":"direct"|"shadow"} — 키는 이 줄로만 나가고 디스크에 안 남는다.
#   종료 2 이면 {"why":"no-profile"|"copy"|"dpapi"|"key-form","said":…} — 못 읽은 까닭(닫힌 넷)
#   Edge 가 떠 있으면 저장소가 잠겨 바로 복사가 안 된다 — 그때만 볼륨 섀도 복사본을 하나 만들어 거기서 복사하고, 그 스냅샷은 finally 에서 지운다.
#   키는 'Local State' 의 os_crypt.encrypted_key 다 — 앞 다섯 바이트 'DPAPI' 를 떼고 이 윈도 사용자의 DPAPI 로 푼다.
param([Parameter(Mandatory)][string]$Profile, [Parameter(Mandatory)][string]$Out)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Security

$DPAPI_PREFIX = 'DPAPI'                                   # encrypted_key 의 머리 — 이 꼴이 아니면 앱 전용 암호(v20) 따위다
$COOKIES = 'Default\Network\Cookies'                      # 프로필 폴더 아래 쿠키 저장소

function Fail([string]$why, [string]$said) {
  [Console]::Out.WriteLine((@{ why = $why; said = $said } | ConvertTo-Json -Compress))
  exit 2
}

# 키를 푼다 — 'Local State' 를 읽고 머리를 떼어 DPAPI 로 푼 바이트
function Unwrap-Key {
  $state = Join-Path $Profile 'Local State'
  if (-not (Test-Path -LiteralPath $state)) { Fail 'no-profile' "Local State 가 없다: $state" }
  try { $wrapped = [Convert]::FromBase64String((Get-Content -LiteralPath $state -Raw -Encoding UTF8 | ConvertFrom-Json).os_crypt.encrypted_key) }
  catch { Fail 'key-form' "os_crypt.encrypted_key 를 못 읽었다: $($_.Exception.Message)" }
  if ($wrapped.Length -le $DPAPI_PREFIX.Length -or [Text.Encoding]::ASCII.GetString($wrapped, 0, $DPAPI_PREFIX.Length) -ne $DPAPI_PREFIX) {
    Fail 'key-form' '암호 키가 DPAPI 꼴이 아니다'
  }
  try {
    $body = $wrapped[$DPAPI_PREFIX.Length..($wrapped.Length - 1)]
    return [Security.Cryptography.ProtectedData]::Unprotect([byte[]]$body, $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
  } catch { Fail 'dpapi' "DPAPI 가 키를 못 풀었다: $($_.Exception.Message)" }
}

# 쿠키 저장소를 $Out 으로 복사한다 — 바로 되면 'direct', 잠겼으면 스냅샷에서 'shadow'. 스냅샷은 늘 지운다
function Copy-Cookies {
  $src = Join-Path $Profile $COOKIES
  if (-not (Test-Path -LiteralPath $src)) { Fail 'no-profile' "쿠키 저장소가 없다: $src" }
  try { Copy-Item -LiteralPath $src -Destination $Out -Force; return 'direct' } catch { }
  $full = (Resolve-Path -LiteralPath $src).ProviderPath
  $volume = [IO.Path]::GetPathRoot($full)
  $shadow = $null
  try {
    $made = Invoke-CimMethod -ClassName Win32_ShadowCopy -MethodName Create -Arguments @{ Volume = $volume; Context = 'ClientAccessible' }
    if ($made.ReturnValue -ne 0) { Fail 'copy' "스냅샷을 못 만들었다(Win32_ShadowCopy.Create $($made.ReturnValue))" }
    $shadow = Get-CimInstance Win32_ShadowCopy | Where-Object { $_.ID -eq $made.ShadowID }
    $inside = $shadow.DeviceObject + '\' + $full.Substring($volume.Length)
    # 스냅샷 장치 경로(\\?\GLOBALROOT\…)는 .NET 파일 API 가 바로 연다
    [IO.File]::Copy($inside, $Out, $true)
    return 'shadow'
  } catch { Fail 'copy' "스냅샷에서 복사를 못 했다: $($_.Exception.Message)" }
  finally { if ($shadow) { $shadow | Remove-CimInstance } }
}

$key = Unwrap-Key
$copied = Copy-Cookies
[Console]::Out.WriteLine((@{ key = [Convert]::ToBase64String($key); copied = $copied } | ConvertTo-Json -Compress))
