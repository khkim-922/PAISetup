<#
    오피스 씨앗 — 끝 정리: 이 판이 연 파일의 복구 항목 · 잠금 파일을 걷고, 판의 끝(앱 끝내기 → 복구 항목 → 잠금 파일)을
    엮는다(Close-OfficeRun). 함수만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-tidy.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-tidy.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-tidy.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

function Test-RecoveryEntry {
    <# 복구 항목 하나(값 이름 · 값 바이트)가 $FileNames 의 파일 것인가 — 값 이름이나 값(UTF-16 글)에 그 파일 이름이 들었나로 가린다.
       글자 그대로 견준다 — 파일 이름의 「[ ]」 가 와일드카드로 읽히면 다른 파일의 항목이 걸린다 #>
    param([string]$EntryName, [byte[]]$EntryBytes, [string[]]$FileNames)
    $entryText = ''
    if ($EntryBytes) { try { $entryText = [System.Text.Encoding]::Unicode.GetString($EntryBytes) } catch { } }
    foreach ($fileName in $FileNames) {
        if (-not $fileName) { continue }
        if ($EntryName.IndexOf($fileName, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
        if ($entryText.IndexOf($fileName, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
    }
    return $false
}

function Get-RecoveryValueBytes {
    <# 레지스트리 키의 값 하나를 Test-RecoveryEntry 가 재는 바이트로 — 바이트 값은 그대로, 글 값(REG_SZ 따위)은 UTF-16 바이트로. 못 읽으면 $null.
       복구 항목은 바이트로도 글로도 남아, 한쪽만 읽으면 다른 꼴의 항목이 안 걷힌다 #>
    param($Key, [string]$ValueName)
    try {
        $value = $Key.GetValue($ValueName)
        if ($value -is [byte[]]) { return , $value }
        if ($null -ne $value) { return , [System.Text.Encoding]::Unicode.GetBytes([string]$value) }
    } catch { }
    return $null
}

function Test-RecoverySubKey {
    <# 복구 기록 아래 키 하나가 $FileNames 의 파일 것인가 — 키 이름이나 그 키의 값 가운데 하나(Test-RecoveryEntry)에 그 파일 이름이 들었나.
       못 읽은 값은 건너뛴다 #>
    param($SubKey, [string[]]$FileNames)
    if (Test-RecoveryEntry -EntryName $SubKey.PSChildName -EntryBytes $null -FileNames $FileNames) { return $true }
    foreach ($valueName in @($SubKey.GetValueNames())) {
        $valueBytes = Get-RecoveryValueBytes -Key $SubKey -ValueName $valueName
        if (Test-RecoveryEntry -EntryName $valueName -EntryBytes $valueBytes -FileNames $FileNames) { return $true }
    }
    return $false
}

function Clear-OwnedRecovery {
    <# 오피스가 죽으며 남긴 복구 기록($OFFICE_RECOVERY_KEYS — 문서 복구 · 시작 항목) 가운데 $Paths 의 파일 것만 지운다 — 같은 자리에 사람의
       복구 자료가 있다. 시작 항목이 남으면 다음에 그 파일을 열 때 워드가 숨은 「그래도 여시겠습니까」 창에 묶인다. 항목은 값으로도, 아래 키
       (판마다 다르다 — 키 이름이나 그 키의 값에 파일 이름이 든다)로도 남는다. 오피스의 모든 판을 훑고, 못 읽거나 못 지운 항목은
       건너뛴다(던지지 않는다) #>
    param([string[]]$Paths = @())
    $ownedNames = @($Paths | Where-Object { $_ } | ForEach-Object { Split-Path -Path $_ -Leaf })
    if ($ownedNames.Count -eq 0) { return }
    $officeVersions = @(Get-ChildItem -LiteralPath $OFFICE_USER_ROOT -ErrorAction SilentlyContinue |
                        Where-Object { $_.PSChildName -match '^\d+\.\d+$' })
    foreach ($officeVersion in $officeVersions) {
        foreach ($appKey in @('PowerPoint', 'Word', 'Excel')) {
            foreach ($recoveryName in $OFFICE_RECOVERY_KEYS) {
                $recoveryKey = "$OFFICE_USER_ROOT\$($officeVersion.PSChildName)\$appKey\Resiliency\$recoveryName"
                if (-not (Test-Path -LiteralPath $recoveryKey)) { continue }
                try {
                    $recoveryItem = Get-Item -LiteralPath $recoveryKey -ErrorAction SilentlyContinue
                    if (-not $recoveryItem) { continue }
                    foreach ($valueName in $recoveryItem.GetValueNames()) {
                        $valueBytes = Get-RecoveryValueBytes -Key $recoveryItem -ValueName $valueName
                        if (Test-RecoveryEntry -EntryName $valueName -EntryBytes $valueBytes -FileNames $ownedNames) {
                            Remove-ItemProperty -LiteralPath $recoveryKey -Name $valueName -Force -ErrorAction SilentlyContinue
                        }
                    }
                    foreach ($subKey in @(Get-ChildItem -LiteralPath $recoveryKey -ErrorAction SilentlyContinue)) {
                        if (Test-RecoverySubKey -SubKey $subKey -FileNames $ownedNames) {
                            Remove-Item -LiteralPath $subKey.PSPath -Recurse -Force -ErrorAction SilentlyContinue
                        }
                    }
                } catch { }
            }
        }
    }
}

# ── 끝 정리 — 앱을 끝낸 뒤 이 판이 연 파일의 흔적을 걷는다 ──────────────────────────────
function Remove-OwnedLockFiles {
    <# 이 판이 연 파일마다 오피스가 죽으며 못 지운 잠금 파일(~$이름)을 걷는다 — 남으면 다음에 그 파일을 열 때 「다른 사람이 쓰는 중」으로
       열린다. 못 지우면 둔다. 파일 #>
    param([string[]]$Paths = @())
    foreach ($target in $Paths) {
        $parentDir = Split-Path -Path $target -Parent
        $fileName = Split-Path -Path $target -Leaf
        $lockFile = Join-Path $parentDir ("~$" + $fileName)
        if (Test-Path -LiteralPath $lockFile) {
            Remove-Item -LiteralPath $lockFile -Force -ErrorAction SilentlyContinue
        }
    }
}

function Close-OfficeRun {
    <# 판의 끝 정리를 엮는다 — 앱 끝내기(Close-OfficeApps) → 이 판이 연 파일의 복구 항목 걷기 → 잠금 파일 걷기. 사람의 복구 자료와
       파일은 둔다. 받는 것은 Close-OfficeApps 의 넷과 -Paths(이 판이 연 파일들)다 #>
    [CmdletBinding()]
    param([hashtable]$AppByName = @{}, [hashtable]$SpawnedPids = @{}, [IntPtr]$Job = [IntPtr]::Zero, [bool]$PptWasRunning = $false,
          [string[]]$Paths = @())
    Close-OfficeApps -AppByName $AppByName -SpawnedPids $SpawnedPids -Job $Job -PptWasRunning $PptWasRunning
    Clear-OwnedRecovery -Paths $Paths
    Remove-OwnedLockFiles -Paths $Paths
}
