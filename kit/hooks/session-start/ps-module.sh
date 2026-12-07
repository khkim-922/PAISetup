# ── PowerShell 모듈 갈래 — Windows PowerShell(5.1)의 사용자 자리에 PowerShell 갤러리의 모듈을 깔고 · 재고 · 판을 읽는다 ──────
#    부르는 자: 설치 손(`install_tool` 의 powershell-module) · 프로브(`probe_tool`) · 판 견주기(`tool_version_have` · `_latest`).
#    5.1 에 묻는다 — 모듈을 부르는 자(code-optimize 의 분석기 한 판)가 5.1 을 먼저 띄우고, 5.1 의 사용자 자리는 문서 폴더라(문서
#    폴더를 OneDrive 로 옮긴 PC 도 있다) 경로를 셸이 짐작하지 않고 그 셸의 `Get-Module -ListAvailable` 에 묻는다.
#    모듈 이름은 선언(`package` · `probe-target`)에서 오는 낱말이라 명령 글에 그대로 싣는다.
PS_MODULE_EXE='powershell.exe'

ps_module_run() {  # ps_module_run <명령 글> — 5.1 을 묻지 않는 판으로 한 번 띄운다 · 끝 값은 그 셸의 것
  command -v "$PS_MODULE_EXE" >/dev/null 2>&1 || return 127
  "$PS_MODULE_EXE" -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "$1" </dev/null
}

ps_module_version() {  # ps_module_version <모듈> — 깔린 가장 높은 판 · 없거나 못 물으면 빈 값
  ps_module_run "\$m = Get-Module -ListAvailable -Name '$1' | Sort-Object Version -Descending | Select-Object -First 1; if (\$m) { \$m.Version.ToString() }" \
    2>/dev/null | tr -d '\r' | ver_first
}

ps_module_latest() {  # ps_module_latest <모듈> — 갤러리의 최신 판 · 막힌 망이면 빈 값
  # ⚠ TLS 1.2 를 연다 — 5.1 의 기본 보안 규약으로는 갤러리가 연결을 끊어 「모듈이 없다」로 읽힌다.
  ps_module_run "[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072; (Find-Module -Name '$1' -Repository PSGallery -ErrorAction Stop).Version.ToString()" \
    2>/dev/null | tr -d '\r' | ver_first
}

ps_module_install() {  # ps_module_install <모듈> — 사용자 자리에 최신 판을 깐다 · 끝 값은 그 셸의 것
  # ⚠ NuGet 꾸러미 제공자를 먼저 세운다 — 처음 까는 PC 의 5.1 은 그것을 깔지 묻는 창을 띄우고, 묻지 않는 판에서는 그 자리에서 진다.
  # `-Force` 는 갤러리를 「믿지 않는 저장소」로 묻는 물음을 넘기고, 이미 깔린 모듈에도 새 판을 곁에 깐다(판 올리기도 이 길이다).
  ps_module_run "\$ErrorActionPreference = 'Stop'; [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072; if (-not (Get-PackageProvider -ListAvailable -Name NuGet -ErrorAction SilentlyContinue | Where-Object { \$_.Version -ge [version]'2.8.5.201' })) { Install-PackageProvider -Name NuGet -MinimumVersion 2.8.5.201 -Scope CurrentUser -Force | Out-Null }; Install-Module -Name '$1' -Repository PSGallery -Scope CurrentUser -Force -AllowClobber"
}
