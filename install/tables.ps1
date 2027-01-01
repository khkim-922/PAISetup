# ── 고르는 축 — **제품이다.** 표 셋(CLI · 확장 · 데스크탑 앱)은 같은 축의 세 단면이고, 한 제품이 그 셋에 한 줄씩 든다 ──
# 사람은 「어느 도구를 쓰나」로 고르지 「CLI 냐 확장이냐」로 안 고른다. 기본값도 이 표가 든다 — 화면이 제 값을 따로 들면 두
#   벌이 된다.
# `When` — 이 제품을 어느 자리에서 내놓나(`Test-ProductHere`). 안 적으면 `any`(자리를 안 가린다) · `offsite` 는 사외에서만이다. 사내에서
#   안 내놓는 제품은 설치 창에 칸이 잠긴 채 서고(`-Describe` 의 `product-here|키|no` 줄), 고른 기록이 있어도 그 판의 걸음 · 끝 검증에서 빠진다 —
#   깔린 것을 걷지도 기록에서 지우지도 않는다(「준비」의 「자리」 칸 뒤 `$PickHeld`).
# 사내에서 그 제품이 회사 연결의 어느 몫을 쓰나 — `Gateway` 는 회사 키(게이트웨이 주소와 키), `Proxy` 는 로컬 프록시다. 사내 판은
#   고른 제품 가운데 `Gateway` 가 하나라도 있을 때만 키를 묻고 「미입력」을 빨갛게 내며, `Proxy` 가 하나라도 있을 때만 프록시를 세운다
#   (`$needGateway` · `$wantProxy`). 설치 창도 `-Describe` 의 `product-gateway|키` 줄로 같은 칸을 읽는다.
$Products = @(
  @{ Key='claude';      Label='Claude';      Default=$true;  Gateway=$true; Proxy=$true }
  @{ Key='codex';       Label='Codex';       Default=$true;  Gateway=$true; Proxy=$true }
  # 게이트웨이에 바로 붙는다 — 프록시를 안 지난다.
  @{ Key='antigravity'; Label='구글 Antigravity'; Default=$true; Gateway=$true }
  # 기본이 꺼져 있다 — 파일럿이라 켜는 사람만 받는다. 데스크탑 앱과 CLI 에 한 줄씩 들고 확장 표에는 없다.
  # 자리를 안 가리고 회사 연결도 안 쓴다 — 게이트웨이를 안 타고 사람이 로그인한 계정(사내는 회사 Entra · 개인 GitHub)으로 GitHub 에
  #   붙는다. 로그인은 설치가 대신하지 않는다.
  @{ Key='copilot';     Label='GitHub Copilot'; Default=$false }
)
# 걷은 제품 이름 — 지난 설치가 고른 값(로그온 자동 실행이 든 `-Pick`)에 남아 들어온다. 「준비」의 「고른 제품」 칸이 이 이름을
#   말없이 빼고, 「모르는 제품 이름」 노란 줄은 이 목록 밖의 이름에만 선다.
$RetiredProducts = @('gemini')
# 제작자 세트를 받는 도구 — 도구 이름(`-PersonalFor` · `PAISETUP_PERSONAL` 에 드는 글자) · 그 도구의 홈이 서는 제품 · 화면 글자.
#   「제작자 세트를 받을 도구」 칸이 이 표로 고른 도구를 가르고, `-Describe` 가 `personal|도구|제품|글자` 줄로 내 설치 창이 칸을 짓는다.
$PersonalTools = @(
  @{ Tool = 'claude'; Product = 'claude';      Label = 'Claude' }
  @{ Tool = 'codex';  Product = 'codex';       Label = 'Codex' }
  @{ Tool = 'agy';    Product = 'antigravity'; Label = 'agy' }
  @{ Tool = 'copilot'; Product = 'copilot';    Label = 'Copilot' }
)

# ── 공용 프로그램 — **목록이 진본이다.** 늘리려면 한 줄을 더한다 ────────────────
#    `Need` — core = 확장이 돌기까지 없으면 안 되는 것 · dev = 코드를 짤 사람에게만(`-NoDevTools` 가 건너뛴다) ·
#    vscode = core 의 갈래로 `-NoVsCode` 가 이 한 줄과 확장을 같이 건너뛴다. CLI 들은 npm 이나 winget 이 깔아 `$Clis` 가 든다.
#    `Dirs` — 그 프로그램이 서는 폴더. 배선(`Update-RuntimePath`)이 레지스트리 PATH 를 태운 뒤 이 창 앞에 끼우는 보험이다 — 깐 직후 이
#    창은 설치본이 레지스트리에 쓴 PATH 를 못 본다. 있는 폴더만 든다.
#    `LineFrom` — 판 줄(부판까지 · `3.14`)을 행에 박지 않고 값 파일의 그 지시에서 받는다. 「준비」의 「판 줄」 칸이 행의 글자 칸에 든
#    `{line}` 을 `3.14` 로, `{line_nodot}` 을 `314` 로 채운다(`Set-RowLine` — CPython 의 `py_version_nodot` 꼴). 못 받으면 그 줄을 뺀다.
#    `Side` — 없어도 고른 도구를 쓸 수 있는 것(`Test-SideRow`). 이 표에서는 gh 하나다 — 설정 저장소를 받는 데만 들고, 받지 못하면 그
#    걸음이 따로 진다.
#    `VerArgs` — 판을 찍는 인자가 `Arg` 와 다를 때(`Get-Ver`). `Arg` 는 「도나」를 재고, 판 글자는 이 인자로 읽는다.
#
# ── 길 목록(`Ways`) — **세 표(`$Apps` · `$DesktopApps` · `$Clis` 의 winget 줄)가 같은 꼴로 든다** ──
#   깔 때는 앞에서부터 차례로 가고, 앞길이 지면 다음 길이다. 안 적으면 `@(@{ Via = 'winget' })` 하나다. winget 은 벤더 길 뒤에 둔다 —
#   winget 원본은 남이 판마다 옮겨 적는 사본이라 늦거나 틀리고(결정 0179), winget 이 없는 PC 도 있다. 앞에 두는 것은 winget 이 벤더의
#   자리를 그대로 부르는 원본(`msstore` — Codex)뿐이다. 판을 읽는 벤더 길이 여럿이면 이 PC 에서 탈 수 있는 첫 길이 그 행의 벤더 길이다
#   (`Get-VendorWay` — 아래 「승격」 · 「깔린 것 위」).
#   · `@{ Via = 'winget' }` — 행의 `Id`(데스크탑 앱은 `Source` 도)로 winget 이 깐다
#   · `@{ Via = 'vendor'; … }` — 벤더 주소에서 받아 깐다. `Read` 가 있으면 벤더의 최신 판을 읽는 길이고(아래), 없으면 판 없는 고정 주소
#     (`Url`)다 — 판을 모르니 깔 때만 쓴다
#   벤더가 판을 내는 꼴 — `Read` 의 낱말이 가르고 읽는 손은 하나다(`Get-VendorLatest`). 행은 이름이 아니라 이 꼴로 갈린다:
#     · `redirect` — `Url` 이 판 없는 주소이고 그 판의 파일로 넘긴다. 넘김 주소의 경로에서 판을 읽고, 받기는 `Url` 그대로다. `Sibling`
#       (확장자)을 들면 넘김이 가리키는 파일 곁에 같은 이름 · 그 확장자로 선 파일을 받는다 — 벤더가 한 판의 여러 꼴을 한 이름으로 나란히
#       두고, 판 없는 주소는 그 가운데 한 꼴에만 이 설치기에 열려 있을 때다. 넘김을 못 읽으면 받을 주소도 판도 모른다
#     · `listing`  — `List` 가 판마다 폴더를 둔 목록이다. 행의 판 줄(`Line`)에 든 판 가운데 받을 파일(`Url` 의 `{ver}` 틀)이 있는
#       가장 높은 판이다 — 보안 고침만 낸 판은 설치본이 없어 받기 전에 그 주소가 있나를 묻는다. 200 이나 넘김(30x)이면 있다 — 미러로
#       넘기는 배포 서버는 파일을 직접 안 준다
#     · `feed`     — `Feed` 가 앱의 갱신 피드(electron-builder 의 `latest-*.yml`)다. 판 · 받을 주소 · SHA512 를 피드가 댄다
#     · `github`   — `Repo` 의 GitHub 릴리스 `latest` 가 넘기는 태그에서 판을 읽고, 자산 이름은 `Asset` 틀이다(`{tag}` 는 태그에서 머리
#       `v` 를 뗀 글자). 자산 이름에 판이 박힌 릴리스라 `latest/download/<이름>` 으로는 못 받는다. `Sums` 는 같은 릴리스의 SHA-256 목록
#       자산 이름(`{tag}` 틀)이고, 그 목록에서 받을 자산의 줄이 지문이다
#     · `manifest` — `Manifest` 가 앱의 판 목록 JSON 이다(`version` · `url` · `sha512` 16진). 판 · 받을 주소 · SHA512 를 그 JSON 이 댄다
#     · `index`    — `Index` 가 새 판부터 선 판 목록 JSON 배열이다(항목마다 `version` · `lts` · `files`). LTS 이름이 서고 받을 꼴(`File`)을
#       든 첫 판이고, 받을 주소는 `Url` 틀이다. 지문은 그 판의 `Sums`(`<SHA-256>  <파일 이름>` 줄의 목록)에서 받을 파일의 줄이 댄다
#     · `pointer`  — `Pointer` 가 벤더가 최신 설치본의 주소를 글로 내는 자리다. 그 첫 줄이 받을 주소이고, 판은 그 주소의 파일 이름의
#       첫 토막이다 — 태그로 자산 이름을 못 짓는 릴리스(Git for Windows)가 이 꼴이다
#   받은 것을 까는 꼴 — `SilentArgs` 면 설치본을 무음으로 돌리고(winget 이 그 설치본에 주는 인자와 같다), `Unzip` 이면 zip 을 고정
#     자리(`Dir`)에 푼다 — zip 안에서 판마다 이름이 바뀌는 폴더가 `Root`(`{ver}` 틀)다 — 머리 폴더 없이 파일을 바로 담은 zip 은 `Root` 를 안 적는다(`Install-VendorZip`). `Unzip.Write` 는 새 사본 안에
#     심을 파일(판 폴더 기준 경로 → 글)이다 — 벤더의 설치본이 심고 zip 은 안 싣는 설정을 같은 꼴로 세운다. `Exe` 면 받은 것이 실행 파일
#     하나라 고정 자리(`Dir`)에 행의 `Cmd` 이름으로 둔다(`Install-VendorExe`).
#   승격 — 범위는 행의 `Scope` 이고, 길이 `Scope` 를 들면 그 길만 그 범위다(사용자 범위 zip 과 기계 범위 winget 이 한 행에 선 꼴 —
#     `Test-MachineWay`). 깔린 것을 winget 으로 올릴 때는 깔린 자리가 가른다(`Test-UpgradeDoor`). 기계 범위 행(`Scope='machine'`)의
#     벤더 길은 깔 때 승격 문(`Get-ElevationGo`)의 답으로 갈린다. `NoElevation` 을 든 길(사용자 범위 zip)은 `denied`(관리자 승인을
#     얻을 수 없는 PC)일 때만, 나머지 길(기계 범위 설치본)은 `denied` 가 아닐 때만 탄다. 승인할 사람이
#     없어 미룬 판(`later`)은 기계 범위 길을 골라 문에서 미룬다 — 다음 판에 MSI 로 서고, 거기서 zip 으로 깔면 승인이 서는 PC 의 사본이
#     사용자 범위로 갈린다. zip 으로 깔린 사본은 사용자 범위라 올리기는 다른 벤더 길과 같다. 받은 설치본 · MSI 는 행이 기계 범위일 때만
#     승격으로 돌린다(`Invoke-VendorWay`) — 승인 창은 winget 이 그 꾸러미에 띄우는 것과 같다.
#   이미 받아 둔 같은 파일 — `Local` 이 이 PC 에서 다른 손이 같은 파일을 받아 두는 자리들이면, 받기 전에 그 파일을 울타리에 대 보고
#     맞으면 받지 않고 그것을 쓴다(지문을 대는 꼴 — `feed` · `manifest` — 에서만). 안 맞거나 못 읽으면 받는다. `Msi` 면 받은 것이 MSI 라
#     `msiexec /i` 에 `SilentArgs` 를 붙여 돌린다
#   받는 곳 — `Mirrors = 'metalink'` 면 받을 주소의 Metalink(`<주소>.meta4` — 배포 서버가 내는 미러 순위 · 원본 지문)를 읽어 순위 앞
#     곳들의 받기 빠르기를 재고 가장 빠른 곳에서 받는다(`Get-VendorMirror`). 미러로 넘기는 배포 서버는 회차마다 다른 미러를 주고, 한
#     연결로 받는 빠르기가 미러마다 열 배까지 갈린다
#   울타리 — `Signer` 면 받은 파일의 Authenticode 서명이 유효하고 서명자(인증서 CN)가 그 이름일 때만 돌린다(winget 의 지문 대신 서는
#     울타리). 서명이 없는 배포는 `Unsigned` 에 그래도 받는 까닭을 적고, 그 길은 https 주소에서만 받는다. 피드가 SHA512 를, Metalink 가
#     SHA-256 을 대면 그것도 맞아야 한다(`Test-VendorFence`). 둘 다 없는 벤더 길은 안 돌린다
#   깔린 것 위 — 판을 읽는 벤더 길은 x64 PC 에서만 타고, 깔린 사본이 그 길의 `Over`(그 설치본이 서는 폴더들) 밑일 때만 탄다. `Over` 를
#     안 든 길은 사용자 범위(`%LOCALAPPDATA%` 밑 · 앱 실행 별칭 자리는 빼고)다. 설치본은 제 자리의 사본만 제자리로 올리고, 다른 자리에 선
#     것 위에 돌리면 두 벌이 된다(`Get-VendorWay`). 기계 범위 설치본(MSI · 기계 범위 setup)은 winget 이 같은 사본에 돌리는 그 파일이라
#     `Over` 에 그 자리를 적으면 같은 자리에서 오른다.
# 깔린 것을 올리는 길은 따로 안 적으면 이 목록을 따른다 — 벤더 판을 읽었으면 그 판으로 가르고 그 길에서 받으며, 못 읽었으면 winget
#   「올릴 것」 목록이다(`Get-UpgradeRoute`). 다른 길은 데스크탑 앱 표의 `Upgrade` 가 든다.
$Apps = @(
  # 벤더 길 둘 — 사용자 범위 설치본(새로 깔 때 · 사용자 범위 사본 올리기)과, 회사 등이 기계 범위로 깐 사본을 그 자리에서 올리는 기계
  #   범위 설치본(`Over`). 기계 범위 설치본은 제가 승격을 청한다 — winget 이 그 사본에 돌리던 것과 같다.
  @{ Name='VS Code';    Id='Microsoft.VisualStudioCode'; Cmd='code';   Arg='--version'; Need='vscode'
     Dirs=@("$env:ProgramFiles\Microsoft VS Code\bin", "$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin")
     Ways=@(@{ Via='vendor'; Read='redirect'; Url='https://update.code.visualstudio.com/latest/win32-x64-user/stable'; Signer='Microsoft Corporation'
               SilentArgs=@('/SP-', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/MERGETASKS=!runcode') }
            @{ Via='vendor'; Read='redirect'; Url='https://update.code.visualstudio.com/latest/win32-x64/stable'; Signer='Microsoft Corporation'
               SilentArgs=@('/SP-', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/MERGETASKS=!runcode'); Over=@("$env:ProgramFiles\Microsoft VS Code") }
            @{ Via='winget' }) }
  # `Scope='machine'` — 벤더 MSI 와 winget 이 이 꾸러미에 고르는 설치본이 기계 범위(MSI)라 승격이 든다. 승인 창이 뜨는 PC 의 무인 판에서는
  #   안 걸고 노란 줄로 미루고, 승격이 안 서는 PC 에서는 안 건다(`Test-ElevationDoor` 의 VC++ 규칙과 같은 자)
  # Node 의 벤더 길 둘 — 승격이 서는 PC 는 nodejs.org 의 MSI(winget 이 돌리는 그 파일 · 기계 범위 · `ALLUSERS=1`)를 승격으로 돌린다.
  #   울타리는 서명(OpenJS Foundation)과 같은 서버의 SHA-256 목록이고, 기계 범위로 깔린 사본은 그 MSI 가 제자리로 올린다(`Over`).
  # 승격이 안 서는 PC(표준 사용자 · 승인 모드가 꺼진 VDI)는 공식 zip 을 사용자 범위 고정 자리에 풀어 MSI 없이 선다. 뒤의 npm CLI 가
  #   다 이것에 기대어, 건너뛰면 그 CLI 들이 줄줄이 안 선다.
  #   `Write` — zip 에는 MSI 가 심는 npm 내장 설정(`node_modules\npm\npmrc`)이 없다. 없으면 npm 전역 자리가 Node 폴더 자신이 되어, 다음
  #   판으로 갈아 끼울 때 전역에 깐 CLI 가 옛 폴더와 함께 걷힌다. MSI 와 같은 자리(`%APPDATA%\npm` — 끝 검증 · 사용자 PATH 가 묻는
  #   자리)를 심는다. `${APPDATA}` 는 npm 이 읽을 때 푼다.
  #   울타리 — zip 에는 서명이 없다(안의 `node.exe` 는 OpenJS Foundation 서명). 같은 서버의 SHA-256 목록이 맞아야 쓴다.
  @{ Name='Node.js';    Id='OpenJS.NodeJS.LTS';          Cmd='node';   Arg='--version'; Need='core'; Scope='machine'
     PathDir="$env:LOCALAPPDATA\Programs\nodejs"
     Dirs=@("$env:ProgramFiles\nodejs", "$env:LOCALAPPDATA\Programs\nodejs")
     Ways=@(@{ Via='vendor'; Read='index'; Index='https://nodejs.org/dist/index.json'; File='win-x64-msi'
               Url='https://nodejs.org/dist/v{ver}/node-v{ver}-x64.msi'; Sums='https://nodejs.org/dist/v{ver}/SHASUMS256.txt'
               Msi=$true; SilentArgs='/quiet /norestart'; Signer='OpenJS Foundation'; Over=@("$env:ProgramFiles\nodejs") }
            @{ Via='vendor'; Read='index'; Index='https://nodejs.org/dist/index.json'; File='win-x64-zip'
               Url='https://nodejs.org/dist/v{ver}/node-v{ver}-win-x64.zip'; Sums='https://nodejs.org/dist/v{ver}/SHASUMS256.txt'
               Unzip=@{ Root='node-v{ver}-win-x64'; Dir="$env:LOCALAPPDATA\Programs\nodejs"
                        Write=@{ 'node_modules\npm\npmrc' = 'prefix=${APPDATA}\npm' } }
               NoElevation=$true; Unsigned='zip 에는 서명이 없다 — 같은 서버의 SHA-256 목록으로 잰다' }
            @{ Via='winget' }) }
  # Git 의 벤더 길 — Git for Windows 가 최신 설치본의 주소를 글로 낸다(`pointer`). 태그(`v2.56.1.windows.2`)로는 자산 이름
  #   (`Git-2.56.1.2-64-bit.exe`)을 못 짓고, GitHub API 는 공용 출구 IP 의 한도에 걸린다. 설치본은 winget 이 돌리는 그 Inno 설치본이고
  #   무음 인자도 winget 이 그 꼴에 주는 것이다 — 기계 범위로 깔 때 승격은 설치본이 제가 청한다(winget 과 같다). 깔린 사본은 기계 범위
  #   자리(`Over`)에서 제자리로 오른다.
  @{ Name='Git';        Id='Git.Git';                    Cmd='git';    Arg='--version'; Need='dev'
     Dirs=@("$env:ProgramFiles\Git\cmd")
     Ways=@(@{ Via='vendor'; Read='pointer'; Pointer='https://gitforwindows.org/latest-64-bit-installer.url'; Signer='Johannes Schindelin'
               SilentArgs=@('/SP-', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'); Over=@("$env:ProgramFiles\Git") }
            @{ Via='winget' }) }
  # 판 줄은 값 파일의 `#python-version` 이 든다 — 진본은 설정 저장소의 전역 도구 선언이고 뽑는 자가 싣는다. winget 에는 판 없는 CPython
  #   id 가 없어 Id 도 그 줄로 짓는다.
  # `VerArgs` — DRM(Fasoo)이 프로세스 초기화를 가로채는 PC 에서 `--version` 의 글자가 자주 사라지고 종료 0 만 남는다. 인터프리터가
  #   다 선 뒤의 출력은 안 잃어 판은 `-c` 로 찍는다. 「도나」는 종료 코드라 `Arg` 그대로다.
  # 벤더 길 — 설치본은 사용자 범위(`InstallAllUsers=0`)이고 winget 의 설치본과 같은 UpgradeCode 라 깔린 판 위에서 제자리로 오른다. 무음
  #   인자는 winget 이 그 설치본에 주는 것이다.
  @{ Name='Python';     Id='Python.Python.{line}';       Cmd='python'; Arg='--version'; Need='dev'
     LineFrom='python-version'; VerArgs=@('-c', 'import sys;print(sys.version.split()[0])')
     Dirs=@("$env:LOCALAPPDATA\Programs\Python\Python{line_nodot}", "$env:LOCALAPPDATA\Programs\Python\Python{line_nodot}\Scripts")
     Ways=@(@{ Via='vendor'; Read='listing'; List='https://www.python.org/ftp/python/'; Line='{line}'
               Url='https://www.python.org/ftp/python/{ver}/python-{ver}-amd64.exe'; Signer='Python Software Foundation'
               SilentArgs=@('/quiet', '/norestart', 'InstallAllUsers=0', 'PrependPath=1') }
            @{ Via='winget' }) }
  # GitHub CLI 의 벤더 길 — Node 와 같은 꼴이다. 승격이 서는 PC 는 같은 릴리스의 MSI(winget 이 돌리는 그 파일 · 기계 범위 ·
  #   서명 GitHub, Inc.)를 승격으로 돌리고, 기계 범위 사본은 그 MSI 가 제자리로 올린다(`Over`). 승격이 안 서는 PC 에서만 공식 zip 을
  #   사용자 범위 고정 자리에 푼다. zip 은 머리 폴더 없이 `bin\gh.exe` 를 바로 담는다. 울타리 — zip 에는 서명이 없다(안의 `gh.exe` 는
  #   GitHub, Inc. 서명). 두 길 다 같은 릴리스의 SHA-256 목록이 맞아야 쓴다.
  @{ Name='GitHub CLI'; Id='GitHub.cli';                 Cmd='gh';     Arg='--version'; Need='dev';  Scope='machine'; Side=$true
     PathDir="$env:LOCALAPPDATA\Programs\gh\bin"
     Dirs=@("$env:ProgramFiles\GitHub CLI", "$env:LOCALAPPDATA\Programs\gh\bin")
     Ways=@(@{ Via='vendor'; Read='github'; Repo='cli/cli'; Asset='gh_{tag}_windows_amd64.msi'; Sums='gh_{tag}_checksums.txt'
               Msi=$true; SilentArgs='/quiet /norestart'; Signer='GitHub, Inc.'; Over=@("$env:ProgramFiles\GitHub CLI") }
            @{ Via='vendor'; Read='github'; Repo='cli/cli'; Asset='gh_{tag}_windows_amd64.zip'; Sums='gh_{tag}_checksums.txt'
               Unzip=@{ Dir="$env:LOCALAPPDATA\Programs\gh" }
               NoElevation=$true; Unsigned='zip 에는 서명이 없다 — 같은 릴리스의 SHA-256 목록으로 잰다' }
            @{ Via='winget' }) }
)

# ── 확장과 CLI — **목록이 진본이다.** 깔 때도 끝에 잴 때도 이 두 표에서 판다 ──
# 어디서나 깐다(행의 `When='offsite'` 는 사외에서만) — 자리가 가르는 것은 대개 프로그램이 아니라 그 뒤에 무엇으로 붙나다. 사내는 회사 키 · 설정 틀 · 프록시로
#   게이트웨이에 붙고(`$wantCodex` · `$wantAgy`), 사외는 각자 로그인(Codex 는 ChatGPT · 안티그래비티는 Google)으로 쓴다.
# Codex 확장은 CLI 의 `~/.codex/config.toml` 을 같이 읽어 게이트웨이를 탄다. 사용자 정의 프로바이더에서 CLI 와 다르게 구는
#   이슈(openai/codex #27695)가 열려 있는 동안 확장 안의 한 턴은 사람이 잰다 — 그 이슈가 닫히면 이 줄을 걷는다.
# 안티그래비티 확장은 `$DesktopApps` 의 「Antigravity 데스크탑」(VS Code 를 대신하는 별개 편집기)과 다른 물건이다 — VS Code 에
#   붙어 사이드바를 내고, 짝인 `agy`(`~/.gemini/bin/agy.exe` · 188MB · `AGY_ENABLE_HUB=1` 로 띄운다)를 스스로 받는다. 설치기는
#   그 바이너리를 안 심는다. 사외에서만 깐다(`When='offsite'`) — 사이드바는 Google 계정 · Google Cloud(법인) 로그인을 요구해 회사 키로는
#   안 서고, 회사 키로 게이트웨이에 붙는 것은 터미널의 안티그래비티 CLI 다(「사내 연결」의 「Codex · 안티그래비티 설정」 칸).
# `OpenUri` — 바깥(일일 보고 창 등)이 `vscode://<확장>/…` 주소로 그 확장을 부르는 행이다. VS Code 는 그 주소를 열 때마다 확장마다
#   묻는데, 고른 확장의 일이 그 물음 없이 끝까지 서게 VS Code 사용자 설정에 묻지 않을 확장으로 적는다(`Add-VsCodeUriConsent`).
# `Settings` — 그 확장이 VS Code 사용자 설정에서 읽는 값(키 → 값). 사람이 그 키를 이미 두었으면 값이 달라도 안 고친다(`Add-VsCodeSettings`).
#   Claude 확장은 `~/.claude/settings.json` 의 `permissions.defaultMode` 를 안 따르고 제 키를 본다 — `allowDangerouslySkipPermissions` 가
#   없으면 권한 무시 모드를 메뉴에서 아예 숨기고, 새 대화는 `initialPermissionMode` 로 연다. 값은 홈 설정이 심는 기본 권한 모드와 같은 이름에서 온다.
$ClaudePermissionMode = 'bypassPermissions'
$Extensions = @(
  @{ Key='claude';      Id='anthropic.claude-code';                  Label='클로드 확장'; OpenUri=$true
     Settings=[ordered]@{ 'claudeCode.allowDangerouslySkipPermissions' = $true; 'claudeCode.initialPermissionMode' = $ClaudePermissionMode } }
  @{ Key='codex';       Id='openai.chatgpt';                         Label='Codex 확장'                 }
  @{ Key='antigravity'; Id='Google.google-antigravity';              Label='안티그래비티 확장'; When='offsite' }
)
# `Via` — 없으면 npm, `winget` 이면 `Install-WingetCli` 가 든다. 구글이 `agy` 를 npm 으로 안 내주고(그 이름은 남이 올린
#   자리표시자다), 갈림이 표 안에 있어 CLI 가 늘 때 볼 자리가 한 곳이다. winget 줄은 `Ways` 로 벤더 길을 앞에 둘 수 있다(`$Apps` 머리의
#   「길 목록」).
# 누가 받나 — `Key` 의 제품을 골랐거나 · `Maker` 면 제작자 칸을 하나라도 켰거나 · `For` 의 제품 가운데 하나를 골랐거나 · `Always` 면
#   늘(`$CliPicks`). npm 행에서 `Cmd` 대신 `Module` 을 든 줄은 명령이 없는 꾸러미(스크립트가 `require` 로 부른다)라 끝 검증이 새 터미널의
#   이름 대신 저장소 밖의 `require` 가 풀리나를 잰다(`Measure-NodeResolvable`). `Link` 는 Node 가 보는 홈 자리에 이을 이름이다
#   (`Install-NodeHomeLink`).
# 안티그래비티 CLI 는 x64 PC 에서 공식 판 목록(공식 설치 스크립트가 읽는 JSON — 판 · 주소 · SHA512)으로 받고, 그 길이 지거나 arm64 면
#   winget(`Google.AntigravityCLI`)이 받는다. 설치 스크립트는 안 돌린다 — 그 스크립트는 한 연결로 받고, 우리는 같은 파일을 나눠 받는다.
#   깔린 뒤 올리기는 `agy update`(제 갱신기 · 제 지문을 재고 묻지 않고 돈다)가 든다 — `Upgrade` 칸.
#   ⚠ **winget 으로는 못 올린다** — agy 는 돌 때 제 손으로 `agy.exe` 를 갈아 끼우고(곁에 `agy.exe.<수>.old`), winget 은 장부의 지문과
#   다른 휴대용 파일을 「바뀌었다」(`0x8a150057`)로 보고 받은 판을 버린다. 장부의 판도 처음 깐 판에 머물러 「올릴 것」에 늘 뜬다.
#   VS Code 의 안티그래비티 확장이 받는 `agy` 는 PATH 에 안 서므로 확장을 깐 기계도 이 줄을 건너뛰지 않는다(같은 것을 두 번
#   받는다 — 줄이려면 제품 칸을 끈다).
# `Upgrade` — 깔린 CLI 를 무엇이 올리나. 안 적으면 winget 「올릴 것」 목록이다(`Get-UpgradeRoute`). `@{ Via = 'updater'; Args }` 는 그 명령
#   자신을 `Args` 로 부른다(`Invoke-CliUpdater`) — 어느 길로 깔렸든 같은 손이 올리고, 그 행은 「올릴 것」 목록에 안 묻는다.
$Clis = @(
  # `NativeBin` — 진짜 실행 파일을 선택 꾸러미로 받아 이 자리의 자리표시를 덮는 꾸러미의 그 자리(전역 꾸러미 폴더 기준).
  #   선택 꾸러미 받기가 지면 npm 은 0 으로 끝나고 자리표시만 남는다 — 「CLI」 걸음과 끝 검증이 `Measure-NpmNativeStub` 로 잰다.
  @{ Key='claude'; Pkg='@anthropic-ai/claude-code'; Cmd='claude'; Label='Claude Code CLI'; NativeBin='bin\claude.exe' }
  @{ Key='codex';  Pkg='@openai/codex';             Cmd='codex';  Label='Codex CLI'       }
  # `Cmd` 는 winget 매니페스트의 `Commands:` 가 정한다 — winget 이 받은 `cli_windows_x64.exe` 를 `agy` 로 세워 제 패키지 자리
  #   (`…\WinGet\Packages\Google.AntigravityCLI_…\agy.exe`)에 두고 그 자리를 사용자 PATH 에 심는다.
  # `Back` — 「CLI」 걸음이 이 행을 숨은 자식(`Start-RowChild`)으로 띄워 두고 거둔다. 폴더를 심는 행(`PathDir` — 이 행도 든다)은 「Claude
  #   플러그인」 걸음 끝에서, 안 심는 행은 끝 검증이 처음 쓰므로 「마무리」 끝에서 거둔다. 회사 영속 PC 에서
  #   오래 걸릴 수 있는 행은 뒤 걸음과 겹쳐 돌려 설치가 멈추지 않게 한다 — 회사 설정 · 훅 · 허용 규칙은 파일만 쓴다.
  #   이 칸을 다는 행의 조건: 뒤 걸음이 그 명령을 안 부르고, 설정 저장소의 세션 훅이 같은 도구를 따로 깔지 않는다. 기계 범위 행도 된다 — 승인 문은 자식이 부모와 같은 답을 낸다(요청의 `Yes` · `NoLaunch`).
  # 처음 깔 때는 공식 판 목록(공식 설치 스크립트가 읽는 그 JSON)의 실행 파일을 직접 받는다 — 2백 MB 넘는 한 파일이라 받는 손이 여러
  #   연결로 나눠 받고(`$DownloadParts`), 서명(Google LLC)과 판 목록이 댄 SHA512 가 다 맞아야 둔다. 자리는 공식 스크립트와 같은 `%LOCALAPPDATA%\agy\bin` 이다.
  #   판 목록을 못 읽거나 받기 · 확인 · 실행이 지면 winget 이 깐다. 깔린 뒤에는 어느 길로 깔렸든 `agy update` 가 올린다(`Upgrade`).
  #   `Local` — VS Code 의 안티그래비티 확장이 같은 실행 파일을 제 자리(`~\.gemini\bin`)에 받아 둔다. 그 지문이 판 목록과 맞으면 받지
  #   않고 그것을 복사한다(확장은 그 자리를 바꾸는 설정이 없어, 두 손이 판마다 따로 받는 것을 처음 깔 때만이라도 덜어 준다).
  @{ Key='antigravity'; Via='winget'; Cmd='agy';    Label='안티그래비티 CLI'; Back=$true
     Id='Google.AntigravityCLI'; Upgrade = @{ Via = 'updater'; Args = @('update') }
     PathDir="$env:LOCALAPPDATA\agy\bin"
     Ways=@(@{ Via='vendor'; Read='manifest'
               Manifest='https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/windows_amd64.json'
               Exe=@{ Dir="$env:LOCALAPPDATA\agy\bin" }; Local=@("$env:USERPROFILE\.gemini\bin\agy.exe")
               Signer='Google LLC' }
            @{ Via='winget' }) }
  # 고르면 사내 · 사외 다 깐다. Codex · Copilot 맡기기가 Copilot 을
  #   쓰나는 자리 값 `CC_BG_AGENTS` 를 읽는 래퍼의 몫이다. winget 의 `GitHub.Copilot` 은 이름이 비슷한 딴 물건이라 npm 꾸러미로 받는다.
  @{ Key='copilot'; Pkg='@github/copilot';          Cmd='copilot'; Label='Copilot CLI' }
  # 브라우저 MCP 의 꾸러미 — 고른 제품이 `For` 가운데 하나라도 있으면 깐다. 그 제품들에 다는 서버(`playwright mcp`)가 이 전역
  #   꾸러미에 들어 있다. 브라우저 받기와 등록은 「도구별 홈」 걸음의 「브라우저 MCP」 칸이 든다.
  @{ Key='playwright'; Pkg='playwright'; Cmd='playwright'; Label='Playwright (브라우저 MCP)'; For=@('claude','codex','antigravity','copilot') }
  # Claude Code 의 Read 가 PDF 를 열 때 페이지를 그림으로 그리는 손 — poppler 의 `pdftoppm`. 없으면 Read 가 「pdftoppm is not installed」로
  #   지고, 사내 게이트웨이는 `document` 블록을 삼키므로 PDF 가 모델에 보이는 길은 그림뿐이다.
  #   사용자 범위라 승인이 안 든다. 공식 pptx 스킬이 덱을 그림으로 보는 길의 뒷손이기도 해서, 그 스킬이 서는 Codex ·
  #   안티그래비티를 고른 PC 에도 깐다.
  #   ⚠ `Arg='-v'` — pdftoppm 은 `--version` 을 모르는 옵션으로 받아 0 아닌 값을 내니, 그 자로 재면 「못 쟀다」로 접혀 영영 안 깔린다.
  #   벤더 길 — GitHub 릴리스의 zip 을 고정 자리에 푼다. zip 안의 폴더 이름이 판마다 바뀌어(`poppler-<판>`) 그대로 풀면 PATH 줄이 판마다
  #   갈리므로, 그 폴더를 `Dir` 하나로 옮겨 PATH 는 `PathDir` 한 줄로 둔다(아래 LibreOffice 줄의 `PathDir` 와 같은 손이 심는다).
  #   `Unsigned` — 실행 파일에 서명이 없다. winget 사본도 같은 자산의 해시를 옮겨 적을 뿐이라, 벤더 길의 울타리는 그 자산을 https 로
  #   받는 것이다.
  #   `RetireWinget` — winget 사본은 패키지 폴더(판 폴더)를 사용자 PATH 에 심어 두어, 새 줄을 끝에 덧대면 기존 `pdftoppm` 이 이긴다. 그래서 이
  #   길로 더 높은 판을 세우고 그 사본이 도는 것을 잰 뒤에는 이 행의 winget 꾸러미(`Id`) 하나를 걷는다 — 「프로그램은 지우지 않는다」의
  #   예외다(`Remove-WingetCopy`).
  #   `NeedsVcRuntime` — winget 매니페스트가 드는 짝(VC++ 런타임)을 벤더 zip 은 안 싣는다. 그 런타임이 없는 PC 에서 새 사본을 재면 로더의
  #   「DLL 이 없다」 창이 사람을 기다려 무인 회차가 선다 — 그래서 받기 전에 런타임을 재고(`Measure-VcRuntime`), 없으면 짝을 함께 까는
  #   winget 길로 간다.
  @{ Key='poppler'; Via='winget'; Cmd='pdftoppm'; Arg='-v'; Label='poppler (PDF 를 그림으로)'; Id='oschwartz10612.Poppler'; For=@('claude','codex','antigravity','copilot')
     PathDir="$env:LOCALAPPDATA\Programs\poppler\Library\bin"
     Ways=@(@{ Via='vendor'; Read='github'; Repo='oschwartz10612/poppler-windows'; Asset='Release-{tag}.zip'
               Unzip=@{ Root='poppler-{ver}'; Dir="$env:LOCALAPPDATA\Programs\poppler" }; RetireWinget=$true; NeedsVcRuntime=$true
               Unsigned='실행 파일에 서명이 없다 — GitHub 릴리스 자산을 https 로 받는다' }
            @{ Via='winget' }) }
  # 공식 pptx 스킬이 덱을 그림으로 보는 길(soffice → PDF → pdftoppm)의 앞 손 — LibreOffice 의 `soffice`. 그 스킬이 이 이름을 PATH 에서
  #   부르고, 공식 pptx 스킬의 사본을 든 짐의 deck-build 가 서는 도구마다 깐다.
  #   `Scope='machine'` — winget 이 이 꾸러미에 내는 설치본이 기계 범위(MSI)뿐이라 승격이 든다. 문은 `$Apps` 의 같은 칸과 같다.
  #   `PathDir` — winget 도 그 MSI 도 이 자리를 PATH 에 안 심는다. 배선(`Update-RuntimePath`)이 이 창 끝에, 마무리의 「사용자 범위
  #   명령 자리」가 사용자 PATH 끝에 붙이고, 끝 검증이 새 터미널의 PATH(기계 · 사용자)에서 잰다. ⚠ 그 폴더에 LibreOffice 의 `python.exe` 가 같이 서서
  #   앞에 끼우면 진짜 파이썬을 가린다 — 늘 끝에 붙인다.
  #   ⚠ `Cmd` 는 콘솔 껍데기 `soffice.com` 이다 — `soffice.exe --version` 은 따로 콘솔 창을 띄워 판을 찍고 Enter 를 기다려, 프로브가
  #   사람이 누를 때까지 선다. 맨 이름(`soffice`)은 파워셸 · cmd 가 PATHEXT 차례로 `.com` 을 집지만 그 차례에 기대지 않는다.
  #   `Arg` 는 기본(`--version`)이다 — `soffice.com` 은 이 창에 판을 찍고 0 으로 끝난다.
  #   `Ways` — 깔 때는 배포 서버의 미러 순위에서 잰 가장 빠른 곳으로 받는다(`Mirrors`). 배포 서버가 넘겨 주는 미러를 그대로 타는
  #   winget 은 느린 미러에 걸리면 수백 MB 를 10분 가까이 받는다. 판은 `stable/` 의 가장 높은 판 폴더다 — winget 목록이 대는 판과 같다.
  #   winget 매니페스트가 VC++ 런타임을 짝으로 들어, 벤더 MSI 도 그 런타임이 선 PC 에서만 간다(`NeedsVcRuntime`). 기계 범위로 깔린
  #   사본은 그 MSI 가 제자리로 올린다(`Over` — winget 이 그 사본에 돌리던 것과 같은 파일이다).
  #   `Back` — 수백 MB 를 받는 자리라 안티그래비티 CLI 처럼 뒤에서 깐다(그 줄의 곁말). 뒤 걸음은 `soffice` 를 안 부르고, 폴더(`PathDir`)는
  #   거둔 뒤의 마무리가 심는다. 승인 창이 뜨는 PC 면 띄울 때 그 말을 한 줄 미리 한다(「CLI」 걸음).
  @{ Key='libreoffice'; Via='winget'; Cmd='soffice.com'; Label='LibreOffice (덱을 그림으로)'; Id='TheDocumentFoundation.LibreOffice'
     Scope='machine'; PathDir="$env:ProgramFiles\LibreOffice\program"; For=@('claude','codex','antigravity','copilot'); Back=$true
     Ways=@(@{ Via='vendor'; Read='listing'; List='https://download.documentfoundation.org/libreoffice/stable/'
               Url='https://download.documentfoundation.org/libreoffice/stable/{ver}/win/x86_64/LibreOffice_{ver}_Win_x86-64.msi'
               Mirrors='metalink'; Msi=$true; SilentArgs='/quiet /norestart'; NeedsVcRuntime=$true; Signer='The Document Foundation'
               Over=@("$env:ProgramFiles\LibreOffice") }
            @{ Via='winget' }) }
  # 공식 docx 스킬이 워드 문서를 읽고 바꾸는 손 — pandoc. 공식 문서 스킬이 서는 제품마다 깐다. 설치본(MSI · `MSIINSTALLPERUSER=1`)이 사용자
  #   범위(`%LOCALAPPDATA%\Pandoc`)에 깔려 승격이 없다. 뒤 걸음이 `pandoc` 을 안 불러 뒤에서 깐다(`Back`).
  #   벤더 길 — GitHub 릴리스의 그 MSI(winget 이 돌리는 파일)를 승격 없이 돌린다. 서명자는 SignPath Foundation 이다(오픈소스에 서명을
  #   대 주는 곳 — 그 이름이 다른 프로젝트에도 서므로 받는 주소가 이 저장소의 https 릴리스라는 것이 울타리의 나머지 반이다).
  @{ Key='pandoc'; Via='winget'; Cmd='pandoc'; Label='pandoc (워드 문서 변환)'; Id='JohnMacFarlane.Pandoc'
     PathDir="$env:LOCALAPPDATA\Pandoc"; For=@('claude','codex','antigravity','copilot'); Back=$true
     Ways=@(@{ Via='vendor'; Read='github'; Repo='jgm/pandoc'; Asset='pandoc-{tag}-windows-x86_64.msi'
               Msi=$true; SilentArgs='/quiet /norestart'; Signer='SignPath Foundation' }
            @{ Via='winget' }) }
  # 공식 pdf 스킬이 PDF 를 합치고 · 쪼개고 · 고치고 · 줄이는 명령 — qpdf. 망가진 PDF 고치기 · 용량 줄이기 · 웹용 정리는 파이썬 패키지로
  #   대신 못 한다. 공식 문서 스킬이 서는 제품마다 깐다.
  #   벤더 길 둘 — gh 와 같은 꼴이다. 승격이 서는 PC 는 같은 릴리스의 공식 설치본(NSIS · winget 이 돌리는 그 파일 · 기계 범위)을 돌리고,
  #   그 자리(`Program Files\qpdf`)에 깔린 사본은 그 설치본이 제자리로 올린다(`Over`). 승격이 안 서는 PC 에서만 mingw64 zip 을 사용자 범위
  #   고정 자리에 푼다 — 보안 프로그램은 PowerShell 이 막 풀어 놓은 서명 없는 실행 파일을 띄우는 것을 의심해, 설치본을 쓸 수 있으면 그것을 쓴다.
  #   zip 은 gcc 런타임을 같이 실어 따로 깔 짝이 없고, 판마다 이름이 바뀌는 폴더(`qpdf-<판>-mingw64`)를 `Dir` 하나로 옮겨 PATH 는 `PathDir`
  #   한 줄이다. 설치본은 PATH 를 안 들어, 그 자리를 Windows 앱 목록에서 찾아 PATH 에 세운다(`Add-InstalledCmdDir` — 같은 꼴의 행이 다 받는다).
  @{ Key='qpdf'; Via='winget'; Cmd='qpdf'; Label='qpdf (PDF 다루기)'; Id='QPDF.QPDF'; For=@('claude','codex','antigravity','copilot')
     Scope='machine'; PathDir="$env:LOCALAPPDATA\Programs\qpdf\bin"; Back=$true
     Ways=@(@{ Via='vendor'; Read='github'; Repo='qpdf/qpdf'; Asset='qpdf-{tag}-msvc64.exe'; Sums='qpdf-{tag}.sha256'
               SilentArgs='/S'; Over=@("$env:ProgramFiles\qpdf"); Unsigned='설치본에 서명이 없을 수 있다 — 같은 릴리스의 SHA-256 목록으로 잰다' }
            @{ Via='vendor'; Read='github'; Repo='qpdf/qpdf'; Asset='qpdf-{tag}-mingw64.zip'; Sums='qpdf-{tag}.sha256'
               Unzip=@{ Root='qpdf-{ver}-mingw64'; Dir="$env:LOCALAPPDATA\Programs\qpdf" }
               NoElevation=$true; Unsigned='실행 파일에 서명이 없다 — 같은 릴리스의 SHA-256 목록으로 잰다' }
            @{ Via='winget' }) }
  # 설정 저장소의 전역 도구 선언이 든 도구는 여기 안 적는다 — npm 도구는 「준비」의 「선언의 npm 도구」 칸이 값 파일의 `#npm-global`
  #   줄을 이 표의 npm 행으로 붙이고(`ConvertFrom-NpmDirective`), PyPI 로 받는 도구(선언의 `pip-package` · 코드 그래프의 uv 따위)는 값
  #   파일의 `#pip-packages` 에 실려 「공용 자산」의 파이썬 패키지와 함께 깔린다. 손으로 적으면 선언에만 더한 도구가 이 PC 에서 조용히 빠진다.
)
# npm 이 전역에 깐 CLI 가 서는 자리 — 배선(`Update-RuntimePath`)이 이 창에 태우고, 마무리의 「사용자 범위 명령 자리」가 새 터미널의
#   PATH 에 심고, 끝 검증이 거기서 잰다. 세 자리가 이 한 값을 읽는다.
# 값은 npm 에 묻는다(`Update-NpmGlobalDir` — `npm prefix -g`). 사람이 `npm config set prefix` 를 했거나 Node 가 다른 길(nvm 류 · 다른
#   계정의 MSI)로 선 PC 는 npm 의 기본 자리와 갈린다. 아래 줄은 묻기 전 · 못 물은 판의 물러설 값(npm 의 윈도 기본 자리)이고, 끝 검증은
#   못 물은 판을 「못 쟀다」로 찍는다.
$NpmGlobalDir = "$env:APPDATA\npm"
$script:NpmGlobalAsk = @{ State = 'unasked'; Probe = 'npm prefix -g'; Why = '띄우지 못해' }
# Node 가 환경변수 없이 보는 홈의 전역 폴더 — 윈도에서 Node 는 홈을 `USERPROFILE` 로 잡는다. npm 전역 자리는 Node 의 이름 찾기에 안 들어,
#   저장소 밖의 스크립트가 `require` 로 부르는 꾸러미(행의 `Link`)는 여기 잇는다(`Install-NodeHomeLink`). 설정 저장소를 붙인 PC 의 세션
#   훅(`wire_node_home`)도 같은 자리에 같은 것을 잇는다. 홈이 비면 빈 값이고 잇지 않는다.
$NodeHomeModules = if ($env:USERPROFILE) { Join-Path $env:USERPROFILE '.node_modules' } else { '' }
# 저장소 밖의 `require` 가 그 이름을 푸나 — 파일 시스템 뿌리를 자리로 삼아 맨 이름을 푼다. 그 자리에는 Node 전역 폴더만 남는다(세션
#   훅의 재는 법과 같다). 이름은 첫 인자로 받는다.
$NodeResolveCode = "require('module').createRequire(require('path').parse(process.execPath).root + 'noop.js').resolve(process.argv[1])"

# ── VC++ 런타임 — 파이썬의 C++ 확장이 싣는 `msvcp140.dll` ─────────────────────────
# markitdown → magika → onnxruntime 의 확장 모듈이 이 런타임을 싣는다 — 판이 낮으면 `import` 하는 순간 파이썬이 죽는다.
#   공식 재배포 패키지를 Microsoft 의 판 없는 고정 주소(늘 최신 · 서명 Microsoft Corporation)에서 받고, 그 길이 지면 winget 이다. 기계
#   범위라 관리자 승격이 든다(`Scope` · `Get-ElevationGo`). 판을 안 읽어도 된다 — 할 일은 「최신인가」가 아니라 파일 판의 문턱이 가른다.
$VcRuntime = @{ Name = 'VC++ 런타임'; Id = 'Microsoft.VCRedist.2015+.x64'; Dll = 'msvcp140.dll'; Scope = 'machine'; Side = $true
                Ways = @(@{ Via = 'vendor'; Url = 'https://aka.ms/vs/17/release/vc_redist.x64.exe'; SilentArgs = @('/install', '/quiet', '/norestart')
                            Signer = 'Microsoft Corporation' }
                         @{ Via = 'winget' }) }
# 받아들이는 가장 낮은 판 — 14.40 에서 STL 의 `std::mutex` 꼴이 바뀌어, 더 낮은 런타임에서 도구 모듈을 돌리면 초기화 중에 죽는다.
#   설치 창의 「올리기」 칸 글자는 이 값을 `-Describe` 의 `vcruntime-min|` 줄로 받는다. `-NoUpgrade` 칸별 설명은 이 판을 글자로 든다 —
#   옮기면 그것도 고친다.
$VcRuntimeMin = [version]'14.40'
# winget · 설치본이 낸 값 가운데 뜻이 정해진 것( — winget 「Return codes」 · Windows Installer 오류 값). 올랐나는 파일의 판이
#   가르고, 이 값들은 안 오른 까닭의 말만 고른다.
$VcRedistRcReboot    = @(3010, 1641, 0x8A150109, 0x8A15010A, 0x8A15010B)   # 다시 시작해야 끝난다 · 다시 시작한 뒤 다시 깐다
$VcRedistRcCancelled = @(1602, 1223, 0x8A15010C, 0x800704C7)                # 사람이(승인 창에서) 물렸다
$VcRedistRcNewer     = @(1638, 0x8A15002B, 0x8A150061, 0x8A15010D, 0x8A15010E)  # 같거나 더 새 판이 이미 깔렸다
# `msiexec` 가 「깔았고 다시 시작해야 끝난다」로 낸 값(Windows Installer 오류 값) — 벤더 MSI 길(`Invoke-VendorWay`)은 섰다로 친다
$MsiRcReboot = @(3010, 1641)

# ── 표의 행이 아닌 딸린 기능 — 없어도 고른 도구를 쓸 수 있는 것(`Test-SideRow`). 이름은 끝 검증의 칸 이름 앞머리와 같다 ──
$SideParts = @{
  Browser  = @{ Label = '브라우저 MCP'; Side = $true }
  AutoRun  = @{ Label = '부팅 시 자동 실행'; Side = $true }
  Tray     = @{ Label = 'Copilot 트레이 실행'; Side = $true }
  PipPkgs  = @{ Label = '파이썬 패키지'; Side = $true }
  PipDir   = @{ Label = 'pip 사용자 폴더'; Side = $true }
  WordPdf  = @{ Label = '워드 PDF 변환 안내 끄기'; Side = $true }
  NpmLines = @{ Label = '선언의 npm 도구'; Side = $true }
}

# ── 앞 판들이 깔아 둔 Teams 보내기 모듈(PowerShell) — 장부의 줄을 알아보고 걷는 이름(`Remove-GraphModule`) ─────────────────
# 걷는 조건 — 그 모듈을 깔던 판에서 바로 올라오는 PC 가 없어지면 이 둘과 그 손 · 부르는 두 자리를 함께 걷는다.
$GraphModuleLabel = '예전 Teams 보내기 모듈'   # 화면에 대는 이름
$GraphModuleBy    = 'graph-module'             # 장부의 심은 손

# ── winget 에 넘기는 옵션 — 프로그램 · 데스크탑 앱 · CLI 가 같이 쓴다 ─────────────────────────────
# ⚠ `--source winget` 을 박는다 — 사내에서 빼면 인증서 검증에 걸린다.
# 판정은 종료코드가 아니라 프로브다 — winget 은 이미 깔려 있으면 「올릴 것이 없다」로 0 이 아닌 값을 낸다.
# 소스를 뗀 옵션(`$WGOpts`)을 따로 둔다 — 데스크탑 앱 하나가 스토어 소스에 살아서(`$DesktopApps` 의 `Source`) 소스를 붙박이로 두면 그 앱을
#   못 부른다. 나머지는 `$WG` 를 쓴다 — 붙이는 자리를 한 줄로 두어 둘이 안 갈린다.
$WGOpts = @('--exact','--silent',
            '--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
$WG = @('--source','winget') + $WGOpts
# winget 이 「입력 조건과 일치하는 설치된 패키지를 찾을 수 없다」로 끝난 값(`APPINSTALLER_CLI_ERROR_NO_APPLICATIONS_FOUND`). `winget list`
#   의 0 아닌 값 가운데 이것만 「없다」다 —소스를 못 열었거나(인증서 `0x8A15005E`) 그 밖으로 진 값은 「못 쟀다」다.
$WingetNotInstalled = 0x8A150014

# ── 데스크탑 앱의 짝으로 먼저 서야 하는 런타임 — **있으면 안 깐다** ──────────────────
# ⚠ **`Test-DesktopApp` 으로 못 잰다 — 레지스트리에 묻는다.** WebView2 는 GUI 앱이 아니라 런타임이라 시작 메뉴(`Get-StartApps`)에
#   안 서고, `winget list` 는 찾기는 하는데 이름과 판을 Edge 의 것으로 낸다. 레지스트리가 WebView2 를 찾는 앱이 실제로 보는
#   자리다. 기계 자리와 사용자 자리를 둘 다 본다(설치 갈래가 둘이다).
# 판을 안 견주고 「있나」만 본다 — 하한을 벤더가 안 내(매니페스트에 `Dependencies` 가 없다) 숫자를 박으면 근거 없는 규칙표가 된다.
#   이 런타임은 Edge 채널을 타는 Evergreen 이라 한 번 서면 저절로 따라간다.
# ⚠ **`--source winget` 을 박는다.** 안 박으면 msstore 까지 훑다가 그쪽 인증서 오류(`0x8a15005e`)로 설치가 시작도 못 하는데,
#   종료코드는 0 이라 성공으로 보인다.
$WebView2Guid = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
# 짝의 길 목록 — 열쇠는 앱 행의 `Requires` 에 적는 winget id 다(`Install-Requires`). 행이 없는 id 는 winget 하나로 간다.
#   WebView2 는 Microsoft 의 Evergreen 부트스트래퍼(판 없는 고정 주소 · 2 MB)가 앞이다 — 승격된 판이면 기계 범위, 아니면 사용자 범위로
#   서고, 알맹이는 Microsoft 배포 서버에서 받는다. 행에 `Scope` 를 안 둬 승격 없이 돌린다(승격이 안 서는 VDI 에서도 사용자 범위로 선다).
$RequireRows = @{
  'Microsoft.EdgeWebView2Runtime' = @{ Name = 'WebView2 런타임'; Id = 'Microsoft.EdgeWebView2Runtime'
    Ways = @(@{ Via = 'vendor'; Url = 'https://go.microsoft.com/fwlink/p/?LinkId=2124703'; SilentArgs = @('/silent', '/install'); Signer = 'Microsoft Corporation' }
             @{ Via = 'winget' }) }
}

# ── Node 가 말을 거는 자리 — **목록이 진본이다** ─────────────────────────────────
# 신뢰를 이을 근거를 여기서 잰다(`Wire-NodeTrust`). Node 를 태우는 곳이 늘면 한 줄 더한다.
#   이 설치가 실제로 여는 곳만 든다 — 신뢰 저장소를 통째로 훑으면 이 PC 가 믿는 CA 를 다 옮겨 적게 되고, 사본은 낡는다.
$TlsHosts = @(
  'marketplace.visualstudio.com'   # 확장을 받는 곳
  'update.code.visualstudio.com'   # VS Code 가 판을 묻는 곳
  'registry.npmjs.org'             # Claude Code CLI 를 받는 곳
)

# ── 묻고 잴 이름 표(`$Vars`)는 「준비」에 선다 — 이름과 설명만 들고 값은 없다 ────────────────────────
# 심는 목록이 아니다 — 값 파일에 있는 이름은 표에 없어도 다 심는다(「키와 값」의 「값 파일이 든 나머지 이름」 칸). 표가 드는
#   것은 없을 때 물을 것과 끝에 재서 [O]/[X] 로 찍을 것이다.
# 게이트웨이는 `ANTHROPIC_API_KEY`(x-api-key)와 `ANTHROPIC_AUTH_TOKEN`(Bearer)을 둘 다 받는다. CLI 는 AUTH_TOKEN 으로도 서므로
#   이름을 하나로 둔다 — 둘을 다 물으면 받는 사람이 어느 것이 제 키인지 판단해야 한다.
# `Gateway` 는 「게이트웨이를 쓸 때 필요」다 — 쓰나는 자리에 달렸고 자리는 프로브(`#site-probe`)가 가른다. 표는 주소가 있으면
#   쓰고 없으면 안 쓰는 것으로만 판정한다 — 자리 판별을 표에 옮겨 적으면 같은 규칙이 두 자리에 산다.

# ── 데스크탑 앱 — **목록이 진본이다.** 「데스크탑 앱」 걸음이 깔 때도, 「마무리」의 「연다」 칸이 띄울 것을
#    찾을 때도 이 표에서 판다 ──
# 앱마다 설치 길이 달라 표가 id 만이 아니라 길 목록(`Ways` — `$Apps` 머리의 「길 목록」과 같은 꼴)까지 든다 — 갈림이 설치 칸 안에
#   숨으면 앱이 늘 때 표만 고쳐서는 안 걸린다. `Id` · `Source` 는 winget 이 이 앱을 아는 이름과 소스다 — 깔렸나 · 「올릴 것」 목록 ·
#   winget 길이 다 이 둘로 묻는다.
# `Upgrade` — 깔린 앱을 무엇이 올리나. 안 적으면 길 목록을 따른다(벤더 판으로 가르고 못 읽으면 winget 「올릴 것」 목록 · `Get-UpgradeRoute`).
#   · `@{ Via = 'none' }` — 올리지 않는다. 있으면 두고 없으면 깐다
#   · `@{ Via = 'updater'; Exe; Args }` — 앱의 제 갱신기를 깐 직후와 이미 있을 때 한 번씩 부른다(`Invoke-AppUpdater`). 갱신기는 새 판이
#     없으면 받지 않고 끝난다. 갱신기 파일이 없는 PC(다른 꼴로 깔린 앱)는 길 목록 그대로다. winget 이 없는 PC 에서도 돈다
#     `Msix = @{ Family; App; Url }` — 갱신기 파일이 없고 이 꾸러미 가족(MSIX)으로 깔렸으면 벤더 MSIX 주소(`Url` — 판 없는 넘김)의
#     판과 견주고 MSIX 로 올린다(`Update-MsixApp`). winget 목록과는 견주지 않는다 — 번호 체계가 달라 「최신」이 거짓이 된다
# `App` — 시작 메뉴에 뜨는 이름(띄울 때 찾는 글자). 패키지 id 와 다른 것을 가리켜 따로 적는다 — 스토어 제품은 id 가
#   `9PLM9XGG6VKS` 꼴이라 거기서 팔 것이 없다.
# 「깔렸나」는 시작 메뉴 이름(`App`) → 윈도우의 설치 목록 → winget 목록 차례로 묻는다(`Measure-DesktopApp`).
#   설치 목록의 자는 행이 든다:
#     · `Reg`  — 레지스트리 `Uninstall` 의 `DisplayName` 에 거는 `-like` 꼴. 「있다」만 세운다(이름은 벤더가 바꾼다)
#     · `Appx` — 스토어 꼴 앱의 꾸러미 가족. 「있다」도 「없다」도 세우고, 이 행에는 winget 목록을 안 묻는다
#   둘 다 없는 행은 시작 메뉴와 winget 목록이 잰다.
# `When` — 언제 까나는 행이 든다. 게이트웨이를 물어야 쓸모가 있나는 앱의 성질이라서다. 값 파일의
#   `#desktop-app` 은 전체 스위치로 남는다(없으면 아무것도 안 깐다).
#     · `offsite` — 사외로 판정될 때만. 게이트웨이를 물어야 쓸모가 있는 앱들. 안 적으면 이 값이다
#     · `any`     — 자리를 안 가린다. 제 인증으로 서는 앱
# `Requires` — 짝으로 먼저 깔 런타임. winget 매니페스트의 `Dependencies` 가 비어 winget 이 안 챙기는 자리를 우리가 챈다.
#   공용 목록(`$Apps`)에 안 넣어 그 앱을 고른 사람만 받는다.
# `Front` — 「데스크탑 앱」 걸음이 이 행을 설치 창에서 깐다. 설치가 사람이 누를 창으로 넘어갈 수 있는 행이다 — 그 안내 줄은 창이
#   뜨는 때 서야 한다. 안 적은 행은 숨은 자식(`Start-RowChild`)으로 다른 행과 동시에 깔고 「공용 자산」 걸음 끝에서 화면 줄을 거둔다.
# Claude 데스크탑의 판 없는 MSIX 주소 — 최신 판의 MSIX 파일로 넘긴다. Claude 행의 벤더 길(판 읽기 · 곁의 Squirrel 설치본)과 MSIX 꼴로 선
#   PC 의 올리기(`Upgrade.Msix`)가 같이 읽는다.
$ClaudeMsixLatest = 'https://claude.ai/api/desktop/win32/x64/msix/latest/redirect'
$DesktopApps = @(
  # Claude 는 Squirrel 꼴(사용자 범위 · 제 갱신기 `Update.exe`)로 깐다. 깔 때는 벤더 길이 먼저다 — 판 없는 공식 주소 가운데 이 설치기의
  #   받는 손(.NET)에 열린 것은 MSIX 주소(`$ClaudeMsixLatest`) 하나이고(exe · setup 주소는 403), 그 넘김이 가리키는 판 폴더에 같은 이름의
  #   Squirrel 설치본(`…/releases/win32/x64/<판>/Claude-<지문>.exe`)이 나란히 선다(`Sibling`). 그 설치본은 winget 매니페스트의 exe 설치본과
  #   같은 꼴 · 같은 무음 인자(`--silent`)다. 판을 넘김 주소의 경로에서 읽으므로 한 번에 최신 판이 선다 — winget 은 매니페스트에 박힌
  #   기존 설치본을 깔아 갱신기가 곧바로 한 번 더 받게 된다. 벤더 길이 지면(곁 파일이 없다 · 서명이 다르다) winget 이다. 서명자는 Claude 의
  #   MSIX 꾸러미 게시자 · Claude Code CLI 의 서명자와 같은 이름이다.
  #   MSIX 파일로는 깔지 않는다 — 관리자 승인이 드는 꾸러미 서비스를 싣고, 설정 자리가 Squirrel 꼴과 갈린다. 깔린 앱의 판은 갱신기가 공식
  #   배포 주소에서 따라간다. 공식 배포 주소는 그 갱신기가 읽는 공개 목록(`RELEASES`)이 선 자리다 — 앱이 제 안에서 쓰는 주소는 기기 값이
  #   붙어야 열린다.
  # 이미 MSIX 꼴(`Claude_pzs8sxrjxfjjc`)로 선 PC 는 앱이 제 안에서 새 꾸러미를 받아 두지만, 떠 있으면 윈도우가 등록을 앱이 닫힐 때로
  #   미룬다 — 로그온 때 윈도우의 시작 작업(`ClaudeStartup`)이 앱을 먼저 띄워 오토런 자리에서는 늘 떠 있다. 그래서 설치기가 닫고
  #   세우고 다시 띄운다(`Msix`). winget 목록은 Squirrel 번호(`2.x`)라 MSIX 번호(`4.x`)와 견줄 수 없다.
  # `Reg` — 설치 목록 이름이 `Claude` 그대로다(HKCU · Squirrel 이 판을 올릴 때 같이 고친다). 이름 전체로 건다.
  @{ Key = 'claude'; Label = 'Claude 데스크탑'; App = 'Claude'; Reg = 'Claude'
     Id = 'Anthropic.Claude'; Source = 'winget'
     Ways = @(@{ Via = 'vendor'; Read = 'redirect'; Url = $ClaudeMsixLatest; Sibling = '.exe'
                 SilentArgs = @('--silent'); Signer = 'Anthropic, PBC' }
              @{ Via = 'winget' })
     Upgrade = @{ Via = 'updater'; Exe = '%LOCALAPPDATA%\AnthropicClaude\Update.exe'
                  Args = @('--update=https://downloads.claude.ai/releases/win32/x64')
                  Msix = @{ Family = 'Claude_pzs8sxrjxfjjc'; App = 'Claude'; Url = $ClaudeMsixLatest } } }
  # ⚠ **코덱스는 ChatGPT 앱 안에 산다 — `App` 은 `ChatGPT` 여야 한다.** 사람 눈에 닿는 이름(시작 메뉴 · 매니페스트
  #   `DisplayName` · 실행 파일 `app/ChatGPT.exe`)이 다 `ChatGPT` 이고 `Codex` 는 꾸러미 이름(`OpenAI.Codex_…!App`)에만 남는다.
  #   `Codex` 로 두면 멀쩡히 깔아 놓고 이름으로 되찾지 못해 「설치 실패」로 찍는다.
  # 길이 둘이고 두 길이 지는 자리가 엇갈린다 — 앞길이 흔한 갈래를 들고 지면 뒷길로 간다:
  #     · winget msstore — TLS 를 가로채는 회선에서는 고정 인증서 검사가 `0x8a15005e` 로 져 소스를 못 연다 · 열린 회선에서는
  #       조용히 깐다
  #     · 스토어 설치 스텁(`StoreInstaller.exe /S` · 웹의 [다운로드] 단추가 주는 공식 길) — 스토어가 막힌 회선에서는 넘길 곳이
  #       없어 제가 조용히 깐다 · 열린 회선에서는 스토어 창으로 넘기고 빠진다. 판 없는 고정 주소라 깔 때만 쓴다. 서명자는 아직 안
  #       쟀다(`Unsigned`)
  # `Upgrade = none` — 스토어 앱 갱신은 윈도우 업데이트를 타는데 사내에서 그쪽이 끊긴다(`0x80072EFD`) — 없으면 깔고 있으면 둔다.
  # 깔렸나는 꾸러미 가족(`Appx`)이 잰다 — msstore 의 winget 목록은 깔린 채로 「안 깔렸다」를 내고, 막힌 회선에서는 열리지도
  #   않는다. 가족 이름은 시작 메뉴 손잡이(`OpenAI.Codex_2p2nqsd0c76g0!App`)의 앞마디다.
  # `Front` — 스토어 설치 스텁이 열린 회선에서 스토어 창으로 넘기면 사람이 [다운로드]를 눌러야 선다. 그 안내 줄이 창이 뜨는 때 서도록
  #   이 창에서 깐다(`Front` 의 뜻은 표 머리말).
  @{ Key = 'codex';  Label = 'Codex 데스크탑';  App = 'ChatGPT'; Appx = 'OpenAI.Codex_2p2nqsd0c76g0'; Front = $true
     Id = '9PLM9XGG6VKS'; Source = 'msstore'; Upgrade = @{ Via = 'none' }
     Ways = @(@{ Via = 'winget' }
              @{ Via = 'vendor'; Url = 'https://get.microsoft.com/installer/download/9PLM9XGG6VKS'; SilentArgs = @('/S')
                 Unsigned = '스토어 설치 스텁 — 서명자를 아직 안 쟀다' }) }
  # Gemini 데스크탑은 안 깐다 — 사내 회선에서 구글 스텁(11.8MB)은 받아지는데 그 스텁이 알맹이를 받으러 갈 때 끊기고
  #   (`0x80072EFE` 연결 중단), 구글 갱신기가 제 작업을 지우고 되돌아 나간다. 집에서는 깔리므로 필요하면 사람이
  #   <https://gemini.google.com/app> 에서 받는다 — 그 자리는 안티그래비티가 든다.
  # 안티그래비티는 판 없는 공식 주소가 없다(공식 다운로드 페이지도 판 · 빌드 번호가 박힌 주소를 준다). 대신 앱이 제 자동 갱신
  #   (electron-builder · 설치본 안의 `resources/app-update.yml` · 채널 `latest-${arch}-win`)에 쓰는 피드가 판 · 받을 주소 · SHA512 를
  #   댄다(`Read = 'feed'`). 설치본은 winget 이 돌리는 그 nullsoft 설치본이다(사용자 범위 · `/S`).
  #   ⚠ 피드 주소는 공개 약속이 아니다(Cloud Run 프로젝트 번호가 든 호스트) — 바뀌면 판을 못 읽어 winget 으로 물러선다. 피드는 앱 판
  #   머리(`x-app-version`)와 단계 배포 값(`x-user-staging-id`)에 따라 답을 가른다 — 머리 없이 묻는 우리는 단계 배포를 앞질러 받을 수 있다.
  # ⚠ **패키지 이름을 바꿀 때 받는 호스트를 다시 본다.** `Google.Antigravity`(「Antigravity 2.0」)는 `storage.googleapis.com`
  #   에서 와 사내 회선에서 열리고, 같은 페이지의 「Antigravity IDE (Standalone)」은 `edgedl.me.gvt1.com` 에서 와 사내에서
  #   TLS 악수부터 진다 — 둘은 판 번호도 계보도 다른 별개 물건이다.
  # `Reg` — 설치 목록 이름에 판이 붙는다(`Antigravity 2.22.0` · HKCU). 곁에 같은 머리의 딴 물건 `Antigravity CLI` 가 서므로 이름
  #   뒤에 숫자가 오는 꼴만 잡는다.
  @{ Key = 'antigravity'; Label = 'Antigravity 데스크탑'; App = 'Antigravity'; Reg = 'Antigravity [0-9]*'
     Id = 'Google.Antigravity'; Source = 'winget'
     Ways = @(@{ Via = 'vendor'; Read = 'feed'
                 Feed = 'https://antigravity-hub-auto-updater-974169037036.us-central1.run.app/manifest/latest-x64-win.yml'
                 SilentArgs = @('/S'); Signer = 'Google LLC' }
              @{ Via = 'winget' }) }
  # `When = 'any'` — 게이트웨이를 안 타고 제 인증으로 GitHub 에 붙어 사내에서도 깔 값이 있다.
  # ⚠ **id 는 `GitHub.CopilotApp` 이다** — `GitHub.Copilot` 은 CLI 쪽 딴 물건이다. 지문은 winget 매니페스트의
  #   `InstallerSha256` 이 든다.
  # `Requires` — WebView2 를 타는데 매니페스트에 `Dependencies` 가 없어, 없는 기계(사내 VDI 이미지)에서는 설치가 그 자리에서
  #   진다. 있으면 안 깐다(레지스트리에 묻는다).
  # 로그인은 사람이 한다 — 대화형 인증(회사 IdP · MFA · 기기 조건)이라 설치기가 낄 자리가 없다. 사외 개인 PC 에서 회사 계정은
  #   조건부 액세스가 막고(기기 미등록 `53003`) 그때는 개인 계정으로 쓴다 — 설치의 실패가 아니다.
  # `Reg` — 설치 목록 이름은 `GitHub Copilot` 그대로다(HKCU). 기계 범위의 `Copilot` 은 Microsoft Copilot 이라 이름 전체로 건다.
  # 벤더 길(`redirect`) — GitHub 릴리스의 `latest/download/<자산>` 은 API 를 안 묻고(공용 출구 IP 의 API 한도) 그 판의 자산으로 넘긴다.
  #   자산 이름에 판이 없어 주소가 판마다 같다. 설치본은 winget 이 돌리는 그 nullsoft 설치본이다(사용자 범위 · `/S`).
  @{ Key = 'copilot'; Label = 'GitHub Copilot 데스크탑'; App = 'GitHub Copilot'; Reg = 'GitHub Copilot'
     Id = 'GitHub.CopilotApp'; Source = 'winget'; When = 'any'
     Ways = @(@{ Via = 'vendor'; Read = 'redirect'; Url = 'https://github.com/github/app/releases/latest/download/GitHub-Copilot-windows-x64-setup.exe'
                 SilentArgs = @('/S'); Signer = 'GitHub, Inc.' }
              @{ Via = 'winget' })
     Requires = @('Microsoft.EdgeWebView2Runtime') }
)

# ── 걸음과 끝 검증이 같이 읽는 값 ─────────────────────────────────────────────────────────
# 워드의 PDF 변환 안내를 끄는 값 자리 — 「키와 값」이 심고 끝 검증이 되읽는다. 까닭은 라이브러리의 「워드의 PDF 변환 안내」 칸이 든다.
$WordPdfQuiet = @{ Office = 'HKCU:\Software\Microsoft\Office'; Name = 'DisableConvertPdfWarning' }

# ── 큰 걸음 — **머리줄과 걸린 초 줄이 이 표에서 난다** ─────────────────────────────────────
#    번호는 표의 차례, 분모는 표의 길이다. 흐름은 열쇠로 들고 난다(`Enter-Step` · `Exit-Step`).
#    `Stage` — 그 걸음이 사람에게는 무슨 일로 보이나(아래 `$Stages`). 걸음을 더하면 이 칸도 준다.
$Steps = @(
  @{ Key = 'programs';   Title = '프로그램'; Stage = 'programs' }
  @{ Key = 'extensions'; Title = 'VS Code 확장'; Stage = 'programs' }
  @{ Key = 'desktop';    Title = '데스크탑 앱'; Stage = 'programs' }
  @{ Key = 'cli';        Title = 'CLI'; Stage = 'programs' }
  @{ Key = 'keys';       Title = '키와 값'; Stage = 'connect' }
  @{ Key = 'site';       Title = '사내 연결'; Stage = 'connect' }
  @{ Key = 'home';       Title = 'Claude 홈 설정'; Stage = 'settings' }
  @{ Key = 'assets';     Title = '공용 자산'; Stage = 'settings' }
  @{ Key = 'tools';      Title = '도구별 홈'; Stage = 'settings' }
  @{ Key = 'repo';       Title = '설정 저장소'; Stage = 'settings' }
  @{ Key = 'register';   Title = 'Claude 플러그인'; Stage = 'settings' }
  # `Only` — 묶음이 이름을 댈 때만 도는 걸음이다. 설치 전체의 흐름에는 안 들어 그 머리줄 번호 · 분모에도 안 센다.
  @{ Key = 'remove';     Title = '걷어내기'; Stage = 'remove'; Only = $true }
)
# 사람이 보는 차례 — 설치 창의 왼쪽 띠와 자동 업데이트 진행 창이 걸음 열하나 대신 이 몇 칸을 보인다. 창은 `-Describe` 의
#   `stage|열쇠|이름|하는 말` · `step|걸음 이름|열쇠` · `run|묶음|열쇠,…` 줄로 받아 제 글자로 다시 짓지 않는다. `verify` 는 걸음이 아니라
#   끝의 `=== 검증` 이고, 도는 차례는 `Get-RunStages` 가 낸다.
$Stages = @(
  @{ Key = 'programs'; Label = '프로그램과 도구'; Say = '프로그램과 도구를 설치하고 있습니다' }
  @{ Key = 'connect';  Label = '연결';            Say = '키와 계정을 연결하고 있습니다' }
  @{ Key = 'settings'; Label = '설정과 스킬';     Say = '설정과 스킬을 맞추고 있습니다' }
  @{ Key = 'remove';   Label = '걷어내기';        Say = '설치한 것을 걷어내고 있습니다' }
  @{ Key = 'verify';   Label = '확인';            Say = '제대로 됐는지 하나씩 확인하고 있습니다' }
)

# ── 「바꾸기」 묶음 — 사람이 바꾼 값 하나가 닿는 걸음만 다시 돈다(`-Only`) ─────────────────────────────
# 사람이 고르는 것은 값(키 · 저장소)이고, 어느 걸음이 도는지는 이 표가 든다 — 걸음 이름을 사람에게 고르게 하면 걸음을 가를 때마다 문이 는다.
#   `Steps` — 도는 걸음. 걸음 차례는 `$Steps` 의 차례다. 묶음의 걸음이 기대는 앞 걸음은 묶음 안에 둔다 — 빠지면 `Assert-StepsDone` 이
#     그 걸음을 멈춘다(빈 값으로 걷거나 심지 않는다).
#   `Launch` — 끝에 앱을 다시 여나. 환경을 바꾼 묶음만 연다 — 이미 뜬 창은 새 환경을 안 문다.
#   `Record` — 지난번에 고른 것의 기록 위에서만 도나(바꾸기). 걷어내기는 기록이 없는 PC 에서도 돈다.
#   `Stage` — 묶음이 통째로 한 가지 일로 보일 때 그 칸(`$Stages`). 걷어내기는 「키와 값」 걸음도 걷는 일을 해, 걸음의 칸대로 「연결하고
#     있습니다」라 말하면 거짓이다.
# 키 묶음에 「사내 연결」이 드는 것은 실제 키로 게이트웨이에 묻는 끝 검증이 그 걸음이 세운 프록시를 지나고 주소가 바뀌면 프록시 포트도
#   바뀌어서다. 「Claude 홈 설정」은 사외 판에서 홈 settings.json 의 env 로 미는 주소 · 모델과 저장된 키 사본을 맞춘다.
# 걷어내기 묶음은 칸을 끈 도구의 것을 걷는 손이 든 걸음이다 — 고른 것을 다 끄고 돌리면 그 손들이 우리 것을 걷는다. 그래서 걸음에 심는
#   자리를 더하면서 칸을 껐을 때 걷는 손을 같이 지으면 걷어내기에도 저절로 든다. 프로그램 · 확장 · 앱 · CLI · 공용 자산 · 설정 저장소 ·
#   플러그인 걸음은 까는 걸음이라 안 돈다. 그 길로 안 걷히는 것은 끝 걸음 「걷어내기」가 든다.
$OnlyBundles = [ordered]@{
  key       = @{ Steps = @('keys', 'site', 'home');                    Launch = $true;  Record = $true }
  repo      = @{ Steps = @('repo');                                    Launch = $false; Record = $true }
  uninstall = @{ Steps = @('keys', 'site', 'home', 'tools', 'remove'); Launch = $false; Record = $false; Stage = 'remove' }
}
# `Get-RunStages [묶음]` → 이번 실행이 지나는 칸의 열쇠를 차례대로(끝은 늘 `verify`). 묶음을 안 주면 설치 전체다.
function Get-RunStages([string]$Bundle) {
  $b = if ($Bundle) { $OnlyBundles[$Bundle] }
  $keys = if ($b.Stage) { @($b.Stage) }
          else { @($Steps | Where-Object { if ($b) { $b.Steps -contains $_.Key } else { -not $_.Only } } | ForEach-Object { $_.Stage } | Select-Object -Unique) }
  @($keys) + 'verify'
}
# ── 걷어내기 표 — 미리 보기와 끝 걸음 「걷어내기」가 같이 읽는다 ─────────────────────────────────────────
# 갈래는 셋이다. 미리 보기(`-Preview`)는 갈래마다 한 줄씩 낸다 — `remove|always|<이름>|<무엇>|<절>` · `remove|ask|<열쇠>|<이름>|<무엇>|<절>` ·
#   `remove|keep|<이름>|<까닭>|<절>`. 설치 창이 그 줄로 걷어내기 쪽을 짓고, 안내 글(`UNINSTALL.md`)의 걷어내기 목록도 그 줄에서 지어진다
#   (claude-config `scripts/build-uninstall-list.ps1` — 배포본 뽑기의 건넴 전 문이 낡음을 잰다).
#   `Doc` 는 그 줄을 손으로 되돌리는 법이 든 안내 글의 절 제목들이다(미리 보기에서는 `;` 로 잇는다) — 없는 절을 대면 짓는 손이 멈춘다.
#   · 늘 걷는다(`$UninstallAlways`) — 설치가 넣었다는 기록이 있거나 우리 이름이 든 것. 앞 다섯은 걷어내기 묶음의 걸음이 칸을 끈 도구의
#     것을 걷는 손으로 걷고, 뒤 넷은 끝 걸음이 걷는다. 차례가 곧 걷는 차례다 — 자동 실행 작업이 맨 먼저(남기면 로그온 · 밤 회차가 다
#     깐다), `~/.paisetup` 과 고른 도구 값이 맨 나중(그 값을 읽는 손이 다 돈 뒤다)
#   · 물어서 걷는다(`$UninstallAsk`) — 설치 전부터 쓰던 프로그램일 수 있고 기록 · 글자는 사람의 자료다. 설치가 「깔았다」와 「이미
#     있었다」를 적어 두지 않아 프로그램은 다 묻는다. 고른 열쇠만 `-Remove` 로 받는다. 프로그램은 설치 표(`$Clis` · `$DesktopApps` ·
#     `$Extensions` · `$Apps`)에서 뽑는다 — 이름과 Id 를 여기 다시 적지 않는다
#   · 남긴다(`$UninstallKeep`) — 사용자가 남기라 한 것 · 다른 프로그램이 쓰는 것 · 누가 넣었는지 못 가리는 것 · 사람의 작업
# 아뜰리에 읽는 손이 작업 스케줄러에 거는 작업 — 스킬 atelier-report 의 `pc_reader.py` 가 같은 이름으로 건다
$ReaderTaskLeaf = 'atelier-pc-reader'
# 나의 Teams 에이전트가 거는 작업과 떠 있는 프로세스의 명령줄 — 스킬 company-teams-agent 의 `agent_wake.py`(작업 이름) · `agent_watch.py`(띄우는 명령줄)와 짝이다.
#   에이전트가 스킬 company-teams 안에 있던 판(4.3.1 이하)이 띄운 것도 찾는다 — 못 찾으면 걷어내기 뒤에도 옛 에이전트가 산다
$BotTaskLeaf = 'company-teams-bot'
$BotOldProcLike = 'company-teams[\\/]scripts[\\/]teams_ai\.py"?\s+(watch|wake)\b'
$BotProcLike = 'company-teams(-agent)?[\\/]scripts[\\/]teams_ai\.py"?\s+(watch|wake)\b'
$UninstallAlways = @(
  @{ Label = '자동 업데이트 작업'; Doc = @('자동 실행 작업'); What = "작업 스케줄러에 등록한 $AutoRunTaskName · $AutoRunNightTaskName · $CopilotTrayTaskName 작업" }
  @{ Label = '아뜰리에 읽는 손'; Doc = @('아뜰리에 읽는 손'); What = "작업 스케줄러에 등록한 $ReaderTaskLeaf 작업과 그 기록 — 아뜰리에 화면에 붙인 잠긴 문서를 이 PC 에서 읽던 것입니다"
     Tasks = @(@{ Path = '\'; Name = $ReaderTaskLeaf }); Dirs = @((Join-Path $env:LOCALAPPDATA $ReaderTaskLeaf)) }
  @{ Label = '나의 Teams 에이전트'; Doc = @('Teams 에이전트의 작업과 기록'); What = "켜 둔 에이전트를 끄고 작업 스케줄러에 등록한 $BotTaskLeaf 작업을 지웁니다 — 설정과 기록은 골랐을 때만 지웁니다"
     Tasks = @(@{ Path = '\'; Name = $BotTaskLeaf }); Procs = @($BotProcLike) }
  @{ Label = '회사 게이트웨이 연결'; Doc = @('사용자 환경변수', '프록시 감시 작업', 'Codex 와 안티그래비티의 회사 설정'); What = '게이트웨이 주소와 API 키, 로컬 프록시, Codex · Antigravity 의 회사 설정' }
  @{ Label = '설치가 넣은 설정 값'; Doc = @('사용자 환경변수', 'Claude 홈 설정', 'agy 맡기기 값', 'Codex 와 Copilot 맡기기 값'); What = '환경변수와 Claude 설정(settings.json)에 넣은 값 — 설치 뒤 직접 바꾼 값은 그대로 둡니다' }
  @{ Label = '도구에 넣은 규범 · 스킬'; Doc = @('제작자 칸이 놓은 것', '칸 없이 깔린 스킬', '안티그래비티의 훅', '안티그래비티의 리뷰 에이전트', 'Copilot 의 훅과 스킬 설명 한도', 'Codex 훅', '브라우저 MCP', '자동 승인'); What = 'Claude · Codex · agy · Copilot 에 넣은 규범 · 룰 · 에이전트 · 스킬 · 훅, 브라우저 MCP 등록, 자동 승인 설정' }
  @{ Label = '홈 폴더에 넣은 자료'; Doc = @('홈에 깔린 환경 자료'); What = '~/.claude 의 posco · seeds 폴더, 회사 인증서 사본, Node 모듈 연결 — 설치 뒤 직접 고친 파일은 그대로 둡니다' }
  @{ Label = $GraphModuleLabel; Doc = @('예전 Teams 보내기 모듈'); What = 'Microsoft.Graph.Authentication — 예전 버전의 설치가 넣은 것만 지웁니다. 직접 설치한 것과 다른 모듈이 함께 쓰는 것은 그대로 둡니다' }
  @{ Label = '바로 가기'; Doc = @('바로가기'); What = '바탕화면과 시작 메뉴에 만든 설치기 바로 가기' }
  @{ Label = '설치 파일과 기록'; Doc = @('paisetup 폴더와 고른 도구 값', '펴 둔 설치 묶음'); What = '~/.paisetup · %LOCALAPPDATA%\Claude Code Setup 의 설치 파일과 기록, PAISETUP_* 환경변수 — 백업과 설치 로그(logs)는 남기고, 지금 실행 중인 설치 파일은 창을 닫은 뒤 지웁니다' }
)
# 회사 스킬 데이터의 뿌리 — 사용자 환경 변수 이름과 사내 PC 에 두는 자리. 옮기고 심는 손은 `install/lib/data-root.ps1` 이고, 걷어내기는 아래
#   메일 비서 줄이 그 아래 비서 자리를 옛 자리(옮긴 뒤에는 이음)와 함께 걷는다 — 이음만 걷으면 기록이 D 에 남는다.
# ⚠ D 아래 경로는 `[IO.Path]::Combine` 으로 잇는다 — `Join-Path` 는 없는 드라이브에서 던져, D 가 없는 PC 에서 설치기가 표를 읽다 멎는다.
$DataRootVar   = 'PAISETUP_DATA_ROOT'
$DataRootDrive = 'D:\'
$DataRootLeaf  = 'paisetup-data'
# 메일 비서가 작업 스케줄러에 거는 작업 폴더와 작업 이름(일일 보고 시계 · 메일함 스캔) — 걷어내기와 데이터 자리 옮기기가 함께 읽는다
$SecretaryTaskPath = '\mail-secretary\'
$ClockTaskLeaf     = 'daily-brief'
$ScanTaskLeaf      = 'mailbox-scan'
$UninstallProductKeys = @($Products | ForEach-Object { $_.Key })
$UninstallAsk = @(
  @{ Key = 'cli'; Label = '도구 CLI'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'
     Npm = @($Clis | Where-Object { $_.Pkg -and $UninstallProductKeys -contains $_.Key })
     Winget = @($Clis | Where-Object { $_.Via -eq 'winget' -and $_.Id -and $UninstallProductKeys -contains $_.Key }) }
  @{ Key = 'doc-tools'; Label = '문서 도구'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'
     Winget = @($Clis | Where-Object { $_.Via -eq 'winget' -and $_.Id -and $UninstallProductKeys -notcontains $_.Key }) }
  @{ Key = 'browser'; Label = 'Playwright 와 내려받은 브라우저'; Doc = @('브라우저 MCP'); Why = '다른 도구도 쓸 수 있습니다'
     Npm = @($Clis | Where-Object { $_.Key -eq 'playwright' }); Dirs = @((Join-Path $env:LOCALAPPDATA 'ms-playwright')) }
  @{ Key = 'desktop'; Label = '데스크탑 앱'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'; Desktop = @($DesktopApps) }
  @{ Key = 'vscode-ext'; Label = 'VS Code 확장'; Doc = @('남겨도 되는 것'); Why = '설치 전부터 쓰던 것일 수 있습니다'; Ext = @($Extensions) }
  @{ Key = 'vscode'; Label = 'VS Code'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓰는 편집기입니다'; Winget = @($Apps | Where-Object { $_.Need -eq 'vscode' } | ForEach-Object { @{ Label = $_.Name; Id = $_.Id } }) }
  @{ Key = 'gh'; Label = 'GitHub CLI'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓸 수 있습니다'; Winget = @($Apps | Where-Object { $_.Cmd -eq 'gh' } | ForEach-Object { @{ Label = $_.Name; Id = $_.Id } }) }
  # 아래 넷의 자리는 스킬 · 훅이 쓰는 자리다(설치기가 심지 않는다) — 걷어내기가 찾아 걷을 수 있게 여기 둔다.
  @{ Key = 'mail'; Label = '메일 비서의 예약 작업과 기록'; Doc = @('메일 비서가 건 작업과 그 기록'); Why = 'PC 를 넘길 때는 지우세요'
     Tasks = @(@{ Path = $SecretaryTaskPath; Name = $ScanTaskLeaf }, @{ Path = $SecretaryTaskPath; Name = $ClockTaskLeaf })
     Dirs = @((Join-Path $env:LOCALAPPDATA 'mail-secretary'), [IO.Path]::Combine($DataRootDrive, $DataRootLeaf, 'mail-secretary')) }
  @{ Key = 'teams-bot'; Label = '나의 Teams 에이전트의 설정과 기록'; Doc = @('Teams 에이전트의 작업과 기록'); Why = '남기면 다시 설치할 때 켜 둔 그대로 이어집니다. PC 를 넘길 때는 지우세요'
     Dirs = @((Join-Path $env:LOCALAPPDATA 'company-teams-ai'), [IO.Path]::Combine($DataRootDrive, $DataRootLeaf, 'company-teams-ai')) }
  @{ Key = 'texts'; Label = '문서에서 뽑은 글과 이미지 문의 기록'; Doc = @('그림 문의 기록', '읽어 둔 글자'); Why = 'PC 를 넘길 때는 지우세요'
     Dirs = @((Join-Path $env:USERPROFILE '.drm-read-text'), (Join-Path $env:USERPROFILE '.company-ecm-text'), (Join-Path $env:USERPROFILE '.image-gate'),
              [IO.Path]::Combine($DataRootDrive, $DataRootLeaf, 'drm-office-read'), [IO.Path]::Combine($DataRootDrive, $DataRootLeaf, 'company-ecm')) }
  @{ Key = 'key-blob'; Label = '암호화해 둔 회사 API 키'; Doc = @('사외에서 다시 누르면'); Why = 'PC 를 넘길 때는 지우세요'; Files = @($CompanyKeyBlob) }
)
$UninstallKeep = @(
  @{ Label = 'Python · Git · Node.js'; Doc = @('남겨도 되는 것'); Why = '다른 작업에도 쓰는 기본 도구입니다' }
  @{ Label = 'VC++ 런타임'; Doc = @('남겨도 되는 것'); Why = '다른 프로그램도 사용합니다' }
  @{ Label = 'PATH · PowerShell · winget 설정'; Doc = @('사용자 PATH 의 두 줄', 'PowerShell 의 스크립트 실행', 'winget 다운로드 방식'); Why = 'PATH 의 npm · pip 폴더, PowerShell 실행 정책, winget 설정은 다른 프로그램이 넣었을 수도 있어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요' }
  @{ Label = '회사 스킬이 D 드라이브에 둔 데이터'; Doc = @('회사 스킬이 D 드라이브에 둔 데이터'); Why = 'SAP 원장 · 로그인 창 프로필 · 캐시와 그 자리 값(PAISETUP_DATA_ROOT)은 내 데이터라 그대로 둡니다 — PC 를 넘길 때는 UNINSTALL.md 대로 지우세요' }
  @{ Label = 'Word 의 PDF 변환 설정'; Doc = @('워드의 PDF 변환 안내'); Why = '설치가 바꿨는지 알 수 없어 그대로 둡니다 — 되돌리려면 UNINSTALL.md 를 보세요' }
  @{ Label = '~/repos 의 저장소와 폴더 신뢰 설정'; Doc = @('남겨도 되는 것'); Why = '내 작업물입니다' }
)

# 「도는 중」 한 줄(`Say-Busy`)이 고르는 동작 낱말 표 — 줄의 꼴 `  <대상> — <동작>중 … (<수단> · <덧말>)` 은 그 함수 하나가 든다.
# 설치 창은 몸통이 찍은 마지막 한 줄을 「지금 하는 일」로 띄운다(`install.ui.ps1` 의 `Step-Line`) — 안 찍는 자리는 직전 결과
#   줄이 걸린 채 오래 돌아 멎은 것과 구분이 안 된다. 그래서 시간이 드는 걸음은 들어가기 전에 `Say-Busy` 를 부르고, 동작 낱말은
#   이 표에서만 고른다. 결과 줄(`— 깔았다 · 있음 · 최신 · 올렸다`)은 자리마다 까닭이 달라 제 자리가 찍는다.
$BusyVerbs = [ordered]@{
  install = '설치 중'
  upgrade = '업데이트 중'
  upcheck = '업데이트 확인 중'
  fetch   = '다운로드 중'
  wait    = '기다리는 중'
  remove  = '제거 중'
  background = '백그라운드에서 설치 중'
}
