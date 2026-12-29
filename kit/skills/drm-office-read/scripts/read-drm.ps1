# 감긴 워드 · 엑셀 · 파워포인트 · PDF 를 받아 구조 한 장 · 읽을 글 · 고른 시트 · 범위 · 장 · 쪽 · 표 · 벗긴 파일 · 스캔본 판독 글을 낸다 — 어느 깃발을 함께 줄 수 있나, 화면에 몇 글자까지 보이나, 못 읽은 파일에 무엇을 하라고
# 이르나가 여기서 정해지고, 앱에서 받는 일은 `strip` · `read-ppt` · `read-scan` 이 한다.
#
#     powershell -NoProfile -File read-drm.ps1 -Path <파일 · 폴더>… [-OutDir <폴더>] [-Preview N] [-NoKeep] [-EcmGated]
#         [-Sheets "<시트>/<시트>"] [-Range "<시트>!<A1 주소>/…"] [-Slides "<장>,<장>"] [-Pages "<쪽>,<쪽>"] [-Tables "<표>,<표>"] [-MaxCells N] [-Outline]
#         [-Ocr] [-Plain]
#     read-drm.ps1 --help   — 이 머리를 내고 아무것도 안 연다(종료 0). 경로 자리의 모르는 깃발(--x · -x 꼴의 없는 경로)은 아무것도 안 읽고 1
#
# 글자 뽑기 · 벗기기의 입구다 — 대상 고르기 → 놓인 재료로 답하기 → 앱별로 파일 하나씩 읽기 → 끝 정리 → 끝 셈 → 문서 자리 줄을 엮는다.
# 읽는 손 · 벗기는 손은 `office-read.ps1` 이 싣는 조각이 든다.
# 내는 것 — 파일마다 「[딱지] 이름 …」 한 줄과 앞부분 글자(-Outline 이면 구조 한 장 통째 · 또는 `-OutDir` 의 `.md`), 워드 · 엑셀의 읽을
# 글과 -Plain 이면 그 곁에 평문 파일(`.docx` · `.xlsx` · `.pptx`), 끝에 셈 한 줄과 남긴 문서마다 「문서 자리 — …」 한 줄. 같은 바이트의
# 파일에 같은 부름이면 앱을 안 띄우고 놓인 재료로 답한다. 워드 · PDF 의 읽을 글은 본문의 표를 꼬리표로 두고 표 목록을 앞에 세우며, -Tables 는
# 같은 쪽 고름의 평문 파일이 놓였으면 앱 없이 그 파일에서 고른 표를 받는다.
# 종료 값 — 0 준 파일을 다 읽었다(놓인 재료로 답한 것 포함) · 1 하나라도 못 읽었거나 읽을 파일이 없다(못 읽은
# 파일은 「[딱지] 이름 — 실패…」 한 줄 — 없는 경로 · 앱이 못 연 파일 · `$HANDLER` 에 없는 확장자 · `-EcmGated` 없이 준 문서함 받은 파일이
# 다 같다) · 1 깃발이나 고름이 틀렸다(번호가 아닌 고름 따위 — 아무것도 안 읽고, 「[」 줄 없이 까닭을 오류 흐름에 낸다).
# 왜 앱을 태우나 · 남긴 글자의 꼴은 `references/DESIGN.md` 가 든다.

[CmdletBinding()]
param(
    # 읽을 파일들. 폴더를 주면 바로 그 안의 지원 확장자를 다 훑는다(하위 폴더는 안 들어간다 — 안 읽은 것은 한 줄로 이른다). 여럿은 이어 적거나(-File 의 남은 인자를 다 받는다) 쉼표로 잇는다.
    [Parameter(Mandatory = $true, Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$Path,

    # 뽑은 글자를 넣을 폴더. 생략하면 화면으로만 낸다. 한 부름에 이름이 같은 파일이 여럿이면 둘째부터 「이름 (2)」 로 놓고 그렇다고 이른다.
    # 판독(-Ocr)한 PDF 가 여럿이면 쪽 그림은 그 이름의 하위 폴더 「이름.scan」 에 따로 놓는다.
    [string]$OutDir,

    # 화면에 낼 때 파일마다 보여줄 글자 수 — 안 주면 고른 부름은 고른 것(목차 뒤 본문)을 $PICK_PREVIEW_CHARS 자까지, 온 판은 맨 앞
    # $PREVIEW_CHARS 자까지. 줄 나눔은 그대로이고, 넘으면 줄 끝에서 자르고 자른 자리에 온 글의 파일을 댄다. 0 이면 안 보인다
    [int]$Preview = -1,

    # 글자를 남기지도, 남긴 글자를 쓰지도 않는다 — 사람이 남기지 말라고 한 문서이거나, 제 자리에 글자를 따로 남기는 손이 부를 때.
    [switch]$NoKeep,

    # 문서함(ECM) 에이전트가 받은 파일도 연다 — 스킬 company-ecm 의 손이 등급 문을 지난 답에서 이를 때만 준다(office-base.ps1 의 Assert-EcmGateOpen).
    [switch]$EcmGated,

    # 엑셀에서 읽을 시트 — 이름을 / 로 잇는다(엑셀 시트 이름에 못 드는 글자다 · 쉼표 · | 는 든다). 비면 전부. 글 맨 위 「목차」 표의 이름
    # 그대로 준다 — 앞뒤 빈칸까지 같아야 한다(목차는 이름 안의 | 를 \| 로 적는다)
    [string]$Sheets = '',

    # 파워포인트에서 읽을 장 번호 — 쉼표 · 공백으로 나눈다. 비면 전부
    [string]$Slides = '',

    # 워드 · PDF 에서 읽을 쪽 번호 — 쉼표 · 공백으로 나눈다. 비면 전부
    [string]$Pages = '',

    # 워드 · PDF 에서 받을 표 번호 — 읽을 글의 「## 표 목록」 번호다(쉼표 · 공백으로 나눈다). 같은 문서 · 같은 -Pages 의 읽을 글이 앞서 놓은
    # 평문 .docx 에서 받아 앱을 안 띄우고, 놓인 것이 없으면 앱으로 한 번 읽어 놓고 받는다. 글은 고른 표마다 머리 한 줄과 파이프 표다
    [string]$Tables = '',

    # 엑셀 한 부름이 읽을 글로 받는 칸 수의 한도 — 0 이면 한도 없음. 안 주면 읽는 부품의 기본값($XL_READ_CELLS_MAX). 넘쳐 앞 행만 읽은
    # 부름은 평문 파일을 곁에 안 놓는다(앞 행뿐인 .xlsx 는 통째로 읽힌다)
    [int]$MaxCells = -1,

    # 엑셀 시트 안에서 읽을 범위 — 「시트!A1 주소」(보기 "Data!A100:J200" · "Data!5:20" · "Data!B:D"), 여럿은 / 로 잇는다. 시트 이름은
    # 목차 그대로, 주소는 목차의 범위 안에서 준다(넘친 자리는 잘라 받는다). -Sheets 없이 주면 그 범위만 받는다
    [string]$Range = '',

    # 구조만 낸다 — 엑셀은 목차와 칸 시트마다 앞 몇 행, 파워포인트는 장 수와 제목, 워드 · PDF 는 쪽 수와 머리말. 칸마다 글을 짓지
    # 않는다. -OutDir 가 없으면 구조 한 장을 통째로 화면에 낸다. 고름 · -Plain 과 함께 주지 않는다 — 구조를 본 뒤 고른 것을 따로 부른다
    [switch]$Outline,

    # 스캔본 PDF 의 고른 쪽(-Pages 가 있어야 한다)을 판독한다 — 워드로 열지 않고 Acrobat(Reader) 창에 그린 쪽을 받아 Windows 내장 판독기로
    # 읽는다. 쪽 번호는 PDF 자신의 쪽이고, 그 쪽 그림도 함께 놓인다(대조용). 스캔본에만 준다 — 글자 층이 있는 PDF 는
    # -Ocr 없이 읽는 글이 낫다
    [switch]$Ocr,

    # 감긴 문서를 평문 파일(.docx · .xlsx · .pptx)로 문서 자리에 놓는다 — 엑셀은 -Sheets · -Range 로 고른 시트 · 범위만(칸 한도 없이),
    # 워드 · PDF 는 -Pages 로 고른 쪽마다 한 파일. 그 파일은 공식 안내의 길로 읽는다. -Slides · -MaxCells · -Outline · -Ocr 와 함께 주지
    # 않는다. 워드 · 엑셀의 읽을 글도 같은 평문 파일을 곁에 놓는다 — 이 깃발은 덱의 평문과, 글 없이 파일만 받을 때다
    [switch]$Plain
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ── 깃발 꼴의 경로 — -File 로 부르면 이름이 안 맞는 인자도 다 -Path 로 와(남은 인자를 받는다), --help · 모르는 깃발이 경로로 읽힌다.
# 조각을 싣기 전에 가린다 — 쓰는 꼴은 이 파일 머리의 # 줄을 그대로 낸다(꼴의 원본은 그 머리 하나다) ───────────────────────────
$HELP_FLAGS = @('--help', '-help', '-h', '/?')
$UNKNOWN_FLAG = '모르는 깃발이다: {0} — 아무것도 안 읽었다. 쓰는 꼴은 --help, 깃발마다의 뜻은 이 스크립트 맨 위 인자 블록의 주석이 든다'
function Get-FlagPaths([string[]]$Paths) {
    <# 경로 가운데 깃발 꼴 — 있는 파일이 아닌 「-x」 · 「--x」 · 「/?」 #>
    return @($Paths | Where-Object { ($_ -match '^--?[A-Za-z]' -or $_ -eq '/?') -and -not (Test-Path -LiteralPath $_) })
}

function Write-Usage {
    <# 쓰는 꼴 — 이 파일 머리의 # 줄을 그대로 낸다(UTF8 로 읽으면 머리의 BOM 은 걷혀 온다) #>
    Get-Content -LiteralPath $PSCommandPath -Encoding UTF8 | ForEach-Object -Begin { $head = $true } -Process {
        if ($head -and $_ -match '^#') { $_ -replace '^# ?', '' } else { $head = $false }
    }
}

$flagLike = @(Get-FlagPaths $Path)
if (@($flagLike | Where-Object { $HELP_FLAGS -contains $_ }).Count) { Write-Usage; exit 0 }
if ($flagLike.Count) { Write-Error ($UNKNOWN_FLAG -f ($flagLike -join ', ')); exit 1 }

. (Join-Path $PSScriptRoot 'office-session.ps1')
. (Join-Path $PSScriptRoot 'office-read.ps1')

# ── 파일 머리 — 머리 줄에 보이는 바이트 수와, 감기지 않은 원래 꼴의 머리(PDF · zip 패키지 · RTF · 옛 오피스 OLE) ──────────────
$FILE_HEAD_SHOWN = 8
$PLAIN_HEADS = @('%PDF', $ZIP_HEAD, '{\rt')
$OLE_HEAD = [byte[]](0xD0, 0xCF)
# 글 파일(.csv)은 정해진 머리가 없다 — Fasoo 표지가 보일 때만 감긴 것이다
$TEXT_EXT = '.csv'
$WRAPPED_MARK = 'DRMONE'

# ── 말 — 화면 줄의 글 ─────────────────────────────────────────────────────
# 부품이 센 「글 밖」의 영어 열쇠 → 화면의 한국어. 파워포인트는 그림과 도형을 안 갈라 하나로 센다
$VISUAL_WORD = @{ tables = '표'; images = '그림'; shapes = '도형'; formulas = '수식'; charts = '차트'; fields = '필드'
                 comments = '메모'; revisions = '고친 흔적' }
$VISUAL_WORD_PPT = @{ images = '그림·도형'; comments = '의견' }
# 「글 밖」 이 섰을 때의 다음 걸음 — 앱마다 그림을 뜨는 명령과, 그림에 안 보일 수 있는 것(메모 · 고친 흔적 · 의견)을 받는 길. 센 것에 맞는 말만 붙인다
$VISUAL_SHOT_NEXT = @{ Word = '그림은 capture_pages.ps1 로 뜬다(차트 · 표 안 그림은 글에 자리 표시도 없다)'; PPT = '그림은 capture_slides.ps1 로 뜬다' }
$VISUAL_NOTE_NEXT = @{ Word = '메모 · 고친 흔적은 평문 .docx 를 pandoc --track-changes=all -t markdown 으로 읽는다'
                       PPT = '의견의 글은 못 읽어 그 수를 사람에게 이른다' }
$VISUAL_NOTE_KEYS = @('comments', 'revisions')
# 고른 부름의 「글 밖」 이 무엇의 셈인가 — 고른 것의 셈이다(꼴마다 고르는 단위)
$VISUAL_SCOPE = @{ Word = '고른 쪽'; PPT = '고른 장'; Excel = '고른 시트' }
# 묻다 진 셈($VISUAL_UNCOUNTED) 자리의 말 — 0 이 아니라 모른다는 것이다(그림으로 본다)
$VISUAL_UNCOUNTED_WORD = '못 셌다'
# 화면에 내는 글의 크기 — 온 판의 앞부분은 무엇이 왔나를 보는 눈짓이라 짧고, 고른 부름은 사람이 바로 그것을 물었으므로 고른 것을 다 보일
# 만큼이다(도구 출력 한 판에 실을 크기). 넘으면 줄 끝에서 자르고 자른 자리에 온 글의 파일을 댄다. -Preview 를 주면 둘 다 그 값이다
$PREVIEW_CHARS = 300  # 통째로 읽을 때 화면에 보이는 앞 글자 수(온 글은 파일에 있다)
$PICK_PREVIEW_CHARS = 6000  # 시트 · 쪽 · 장 · 범위를 골라 읽을 때 화면에 보이는 글자 수
$PREVIEW_INDENT = '    '
# 자른 자리의 줄 — {0} 보인 글자 · {1} 온 글의 글자 · {2} 온 글이 놓인 파일. 놓인 파일이 없는 판(-NoKeep 에 -OutDir 없이)은 받을 길을 댄다
$PREVIEW_CUT = '…(글자 {1} 가운데 앞 {0} 자만 보였다 — 온 글은 {2})'
$PREVIEW_CUT_NOWHERE = '…(글자 {1} 가운데 앞 {0} 자만 보였다 — 이 부름은 글을 남기지 않았다. 온 글은 -OutDir <폴더> 로 받는다)'
# 워드가 PDF 의 복사 금지 권한으로 거절한 꼴(COM HResult 0x800A1401) — 감기지 않은 PDF 도 같게 진다. 오류 글이 아니라 이 값으로 가른다
$WORD_PDF_LOCKED_HRESULT = -2146823167
# 읽다 진 실패의 갈래(Get-ReadFailure) → 실패 줄에 붙이는 다음 걸음. 「못 열었다」는 감긴 파일에만 붙인다 — 평문 파일을 못 연 것은
# 파일이 깨진 것이다. 멈춤 · 앱 끝남은 권한 탓이 아니라 그 파일에서 앱이 선 것이라 Acrobat 길(쪽 그림 · 판독)을 댄다
$FAILURE_HINT = @{
    Locked = (' — DRM 이 아니라 PDF 자신이 복사를 막아 둔 것이다. 다른 길로 뚫지 않고 사람에게 「복사를 막아 둔 PDF 라 못 읽었다」 고 이른다')
    Unopened = (' — 감긴 파일을 앱이 못 열었다: 대개 이 PC 에 Fasoo 에이전트가 없어서다(회사 PC 에서 읽는다). 에이전트가 도는 PC 에서도 ' +
                '지면 파일이 깨진 것이라 원본 시스템에서 다시 받고, git 저장소 안이면 커밋된 판(git show HEAD:<경로>)이 평문인지 본다')
    Stalled = (' — 앱이 이 파일에서 멈춰 끊었다(권한 탓이 아니다). PDF 면 쪽 그림은 capture_pages.ps1 -Pages "1", 글은 ' +
               '-Pages "<쪽>" -Ocr 로 Acrobat 길에서 받는다')
    AppGone = (' — 앱이 이 파일을 다루다 끝났다(권한 탓이 아니다). 한 번 더 부르고, 또 지면 PDF 는 capture_pages.ps1 · -Ocr 의 ' +
               'Acrobat 길로 받는다')
}
# 판독한 PDF 가 여럿인 부름에서 파일마다의 쪽 그림 폴더 — -OutDir 아래 「이름$SCAN_DIR_TAIL」
$SCAN_DIR_TAIL = '.scan'
# 바이트는 있는데 글이 빈 문서에 붙이는 말 — 스캔본인지는 쪽 하나의 그림으로 가리고, 어느 쪽에 무엇이 있나는 다 떠야 알 수 있어 사람에게 묻는다
$EMPTY_WORD = '글이 비었다 — PDF 면 쪽 하나의 그림(capture_pages.ps1 -Pages "1")으로 스캔본인지 보고, 스캔본이면 사람에게 볼 쪽을 물어 그 쪽만 -Pages "<쪽>" -Ocr 로 판독한다(문서함은 read --pages --ocr)'
# 엑셀이 연 .csv 의 머리 줄 꼬리 — 엑셀이 열면서 글을 수 · 날짜로 바꾼다(읽을 글의 안내는 plain_text.py 의 CSV_NOTE)
$CSV_TAIL = ' · ⚠ 엑셀이 연 .csv 다(앞자리 0 · 긴 번호 · 날짜를 닮은 글이 바뀌었을 수 있다)'
# 준 폴더에서 안 읽은 것 — {0} 폴더 · {1} 안 읽은 것들
$FOLDER_LEFT = '안 읽은 것 — {0} 의 {1}'
$FOLDER_LEFT_DIRS = '하위 폴더 {0}'
$FOLDER_LEFT_FILES = '받는 꼴이 아닌 파일 {0}({1})'
# 한 부름에 이름이 같은 파일이 여럿일 때 — {0} 원본 경로 · {1} -OutDir 에 놓는 이름
$OUT_RENAMED = '이름이 같은 파일이 앞에 있다 — {0} 의 것은 -OutDir 에 「{1}」 이름으로 놓는다'
$NO_TARGETS = '읽을 파일이 없다.'
# 끝 셈의 남긴 자리 줄 꼬리 — 앱으로 읽은 판과, 남긴 글자로만 답하고 끝난 판
$HINT_REUSE = '같은 파일을 다시 읽으면 앱을 안 띄우고 이 글자로 답한다'
$HINT_NOKEEP = '앱으로 다시 읽으려면 -NoKeep'
# 고름이 이 꼴의 앱 것이 아닐 때 — {0} 은 앱 이름
$PICK_NOT_EXCEL = '-Sheets 는 엑셀만 받는다 — 이 파일은 {0} 다'
$PICK_NOT_PPT = '-Slides 는 파워포인트만 받는다 — 이 파일은 {0} 다'
$PICK_NOT_WORD = '-Pages 는 워드 · PDF 만 받는다 — 이 파일은 {0} 다'
$PICK_NOT_RANGE = '-Range 는 엑셀만 받는다 — 이 파일은 {0} 다'
$PICK_NOT_TABLES = '-Tables 는 워드 · PDF 만 받는다 — 이 파일은 {0} 다'
# 앞서 놓인 평문에서 표를 받은 파일의 머리 줄 꼬리 — {0} 고른 표 · {1} 겉 표 수
$LAID_TABLES_TAIL = ' · 고른 표 {0} · 표 {1} · 놓인 평문에서 받았다(앱을 안 띄웠다)'
$PLACE_EMPTY = '아직 놓인 것이 없다'
# 머리 줄의 「다 못 읽은 시트 N」 꼬리 — 다음 부름의 꼴. 「다 못 읽은 시트 N」 은 검사가 읽는 낱말이라 이 꼬리 앞에 그대로 선다
$PARTIAL_HINT = ' — 넘친 시트의 뒤는 -Range "<시트>!<A1 주소>" 로 그 자리만, 셈할 값은 -Plain 의 평문 .xlsx(한도 없이 다 온다)를 xlsx 안내로 읽는다'
$APP_FAILED = '{0} 를 못 띄웠다: {1}'
$APP_DOWN = '{0} 를 못 띄워 안 읽었다 — 까닭은 앞의 경고 줄이다'
# 구조만 부르는 길에 고름을 함께 줬을 때
$OUTLINE_WITH_PICK = ('-Outline 은 구조만 낸다 — 고름(-Sheets · -Range · -Slides · -Pages · -Tables · -MaxCells)과 함께 주지 않는다. ' +
                      '구조를 본 뒤 고른 것을 따로 부른다')
# 벗기기에 다른 고름 · 갈래를 함께 줬을 때
$PLAIN_WITH_OTHER = ('-Plain 은 평문 파일을 낸다 — 고름은 엑셀의 -Sheets · -Range 와 워드 · PDF 의 -Pages 만 받고(-Slides · -MaxCells 는 안 ' +
                     '받는다 — 덱은 통째 · 엑셀은 칸 한도 없이 다 · 표는 읽을 글의 -Tables), -Outline · -Ocr 와 함께 주지 않는다')
# 부름의 갈래 → 받는 고름(Get-ReadPicks 의 열쇠 · -MaxCells 는 MaxCells) · 꼭 받아야 하는 고름 · 어긋나면 던지는 말. 갈래를 정하는 깃발은
# 한 부름에 하나다 — 둘이면 앞선 갈래(Get-ReadMode)의 말로 던진다. 읽을 글은 갈래 깃발이 없을 때만 서므로 말이 없다
$MODE_PICKS = @{
    Text    = @{ Takes = @('Sheets', 'Ranges', 'Slides', 'Pages', 'Tables', 'MaxCells'); Needs = ''; Refusal = '' }
    Outline = @{ Takes = @(); Needs = ''; Refusal = $OUTLINE_WITH_PICK }
    Scan    = @{ Takes = @('Pages'); Needs = 'Pages'; Refusal = $SCAN_WITH_OTHER }
    Plain   = @{ Takes = @('Sheets', 'Ranges', 'Pages'); Needs = ''; Refusal = $PLAIN_WITH_OTHER }
}
# 「갈래/앱」 가운데 글을 벗긴 평문 파일에서 짓는 것 — 벗기는 손(Save-PlainFile)이 패키지를 짓고 그 글도 짓는다. 덱의 글은 열린 앱의
# 객체 모델에서 받는다(덱 벗기기의 문은 클립보드뿐이라 사람의 클립보드를 지운다)
$STRIPPED_READS = @('Text/Word', 'Text/Excel', 'Outline/Excel')
# 「갈래/앱」 가운데 평문 파일을 글 곁에 놓는 것 — 구조 한 장은 앞 몇 행뿐이라 곁에 안 놓는다(앞 행뿐인 .xlsx 가 통째로 읽힌다)
$SIDE_FILE_READS = @('Text/Word', 'Text/Excel', 'Plain/Word', 'Plain/Excel', 'Plain/PPT')
# 평문 파일의 머리 줄 꼬리 · 곁 줄 · 목차 글
$PLAIN_TAIL = ' · 평문 {0}'
$PLAIN_SHEETS_TAIL = ' · 시트 {0}'
$PLAIN_SLIDES_TAIL = ' · 장 {0} · {1}'
$PLAIN_DROPPED_WORD = '평문에 안 실린 것'
$PLAIN_DROPPED_TAIL = " · $PLAIN_DROPPED_WORD {0} — {1}"
$PLAIN_DROPPED_LINE = "$PLAIN_DROPPED_WORD — {0} — {1}"
$PLAIN_SHEET_TABLE_HEAD = @('| 시트 | 범위 | 숨김 |', '|---|---|---|')
$PLAIN_LINE = '    평문 파일 — {0}'
$PLAIN_KEPT_LINE = '    다 못 베꼈다 — 지은 평문 파일은 {0} 에 그대로 있다'
$PLAIN_NOT_LAID = ('    평문 파일 — 안 놓았다: 칸 한도로 앞 행만 벗겼거나 자료 범위를 못 센 시트가 빠졌다(그런 .xlsx 는 통째로 읽힌다). 통째 평문은 ' +
                   '-Plain 으로 받는다')
$PLAIN_OUTLINE_LEAD = '{0} — 평문 {1}{2} (평문 파일은 이 글 곁에 같은 이름으로 놓인다 — 공식 안내의 길로 읽는다)'
$PLAIN_WORD_NOTE = '워드 패키지는 쪽을 안 싣는다 — 쪽마다의 평문은 -Plain -Pages "<쪽>" 로(쪽마다 한 파일), 쪽 그림은 capture_pages.ps1 로 원본에서 받는다'
$PLAIN_PDF_NOTE = 'PDF 는 워드가 변환한 판이다 — 쪽 · 배치가 원본과 다를 수 있어, 쪽 그림은 capture_pages.ps1 로 원본에서 받는다'
$PLAIN_CHART_SHEET = '차트 시트 — 평문에 안 실렸다'
$PLAIN_HIDDEN = '숨김'
$PLAIN_HIDDEN_UNREAD = '못 읽음'        # 보이기 값을 엑셀이 안 줬다 — 숨었는지 모른다
$PLAIN_CHART_SHEETS = '차트 시트'

function Format-Visual {
    <# 부품이 센 「글 밖」을 머리 줄 꼬리 한 줄로 — 영어 열쇠를 한국어로 옮겨 이름 차례로 잇는다(묻다 진 셈은 「못 셌다」). 고른
       부름(-Picked)이면 고른 것의 셈이라 「글 밖(고른 쪽)」 처럼 그 단위를 붙이고, 끝에 다음 걸음(Format-VisualNext)을 단다. 0 이면 빈 글이다(부를 것이 없다). 말 #>
    param([hashtable]$Counts, [string]$AppName, [bool]$Picked = $false)
    if (-not $Counts -or $Counts.Count -eq 0) { return '' }
    $words = @{}
    foreach ($key in $Counts.Keys) {
        $word = if ($AppName -eq 'PPT' -and $VISUAL_WORD_PPT.ContainsKey($key)) { $VISUAL_WORD_PPT[$key] } else { $VISUAL_WORD[$key] }
        if (-not $word) { $word = $key }
        $words[$word] = $Counts[$key]
    }
    $scope = if ($Picked) { "($($VISUAL_SCOPE[$AppName]))" } else { '' }
    return " · 글 밖$scope " + (Format-CountWords $words) + (Format-VisualNext -Counts $Counts -AppName $AppName)
}

function Format-VisualNext([hashtable]$Counts, [string]$AppName) {
    <# 「글 밖」 뒤에 붙는 다음 걸음 — 그림 · 도형 · 차트가 섰으면 뜨는 명령, 메모 · 고친 흔적 · 의견이 섰으면 그것을 받는 길. 말 #>
    $next = @()
    if (@($Counts.Keys | Where-Object { $VISUAL_NOTE_KEYS -notcontains $_ }).Count) { $next += $VISUAL_SHOT_NEXT[$AppName] }
    if (@($Counts.Keys | Where-Object { $VISUAL_NOTE_KEYS -contains $_ }).Count) { $next += $VISUAL_NOTE_NEXT[$AppName] }
    $next = @($next | Where-Object { $_ })
    if ($next.Count) { return " — $($next -join ' · ')" }
    return ''
}

function Format-CountWords([hashtable]$Words) {
    <# 낱말 → 셈을 「낱말 N」 으로 이름 차례로 잇는다 — 묻다 진 셈($VISUAL_UNCOUNTED)은 수 대신 $VISUAL_UNCOUNTED_WORD. 말 #>
    return (($Words.Keys | Sort-Object | ForEach-Object {
        "$_ $(if ($Words[$_] -eq $VISUAL_UNCOUNTED) { $VISUAL_UNCOUNTED_WORD } else { $Words[$_] })"
    }) -join ' · ')
}

function Format-Outline($Read, [string]$AppName) {
    <# 목차를 머리 줄 꼬리 한 줄로 — 앱(Excel · PPT · Word)마다 그 읽기 손이 낸 수. 다 못 읽은 시트가 있으면 그 수를 함께 대어, 부르는
       쪽이 이 줄만 보고도 고를 일이 있음을 안다. 엑셀은 평문에 안 실린 것(차트 · 그림 · 도형 · 차트 시트)을 함께 이른다 — 글은 벗긴 평문
       파일에서 지어 그것이 빠진다. 글이 빈 워드 · PDF 는 사람에게 물을 말을 붙인다. 벗기기는 Format-PlainTail 이다. 말 #>
    if ($Read.Mode -eq 'Plain') { return (Format-PlainTail -Read $Read -AppName $AppName) }
    switch ($AppName) {
        'Excel' {
            $cut = if ($Read.Partial) { " · 다 못 읽은 시트 $($Read.Partial)$PARTIAL_HINT" } else { '' }
            return " · 목차 시트 $($Read.Count)$cut$(Format-PlainDroppedTail -Read $Read)"
        }
        'PPT' { return " · 목차 장 $($Read.Slides)" }
        $SCAN_APP { return " · 판독 쪽 $(@($Read.Pages) -join ', ')" }
        'Word' {
            $pages = " · 목차 쪽 $($Read.Pages)$(if ($Read.Converted) { $PDF_PAGES_TAG })"
            if ($Read.Tables) { $pages += " · 표 $($Read.Tables)" }
            if ($Read.Empty) { return "$pages · $EMPTY_WORD" }
            return $pages
        }
    }
    return ''
}

function Format-PlainTail($Read, [string]$AppName) {
    <# 벗긴 파일의 머리 줄 꼬리 — 「· 평문 .xlsx · 시트 N · 평문에 안 실린 것 차트 N · … — 그림은 …」 · 덱은 「· 장 N · 클립보드를 비웠다」.
       엑셀의 평문에 안 실린 것을 이 줄이 이르는 까닭 — 평문 파일만 본 모델이 차트가 없는 통합 문서로 읽지 않게. 말 #>
    $tail = $PLAIN_TAIL -f $Read.Ext
    switch ($AppName) {
        'Excel' {
            $tail += $PLAIN_SHEETS_TAIL -f @($Read.Sheets).Count
            $tail += Format-PlainDroppedTail -Read $Read
        }
        'PPT' { $tail += $PLAIN_SLIDES_TAIL -f $Read.Slides, $PLAIN_CLIP_CLEARED }
        'Word' { if ($Read.Empty) { $tail += " · $EMPTY_WORD" } }
    }
    return $tail
}

function Format-PlainDropped($Read) {
    <# 엑셀 평문에 안 실린 것 한 줄 — 「차트 N · 그림 N · 도형 N · 차트 시트 N」(있는 것만 · 이름 차례 · 묻다 진 셈은 「못 셌다」). 없으면
       빈 글. 말 #>
    $words = @{}
    foreach ($key in @($Read.Dropped.Keys)) { $words[$VISUAL_WORD[$key]] = $Read.Dropped[$key] }
    if ($Read.ChartSheets) { $words[$PLAIN_CHART_SHEETS] = $Read.ChartSheets }
    return (Format-CountWords $words)
}

function Format-PlainDroppedTail($Read) {
    <# 머리 줄 꼬리의 「평문에 안 실린 것」 — Format-PlainDropped 에 안내를 붙인다. 없으면 빈 글. 말 #>
    $dropped = Format-PlainDropped -Read $Read
    if (-not $dropped) { return '' }
    return ($PLAIN_DROPPED_TAIL -f $dropped, $PLAIN_DROPPED_NEXT)
}

function Format-PlainOutline($Read, [string]$AppName) {
    <# 벗기기 부름의 글 — 「## 목차」로 시작하는 짧은 글: 평문의 꼴 · 시트 · 장 수, 엑셀은 시트마다 이름 · 범위 · 숨김 표와 평문에 안 실린 것,
       워드는 쪽 · PDF 의 말. 놓인 재료로 답하기가 목차로 시작하는 글만 받는다. 말 #>
    $out = [System.Text.StringBuilder]::new()
    switch ($AppName) {
        'Excel' {
            [void]$out.AppendLine(($PLAIN_OUTLINE_LEAD -f $OUTLINE_HEAD, $Read.Ext, ($PLAIN_SHEETS_TAIL -f @($Read.Sheets).Count)))
            [void]$out.AppendLine('')
            foreach ($line in $PLAIN_SHEET_TABLE_HEAD) { [void]$out.AppendLine($line) }
            foreach ($sheet in @($Read.Sheets)) {
                $range = if ($sheet.Grid) { $sheet.Address } else { $PLAIN_CHART_SHEET }
                $hidden = if ($null -eq $sheet.Hidden) { $PLAIN_HIDDEN_UNREAD } elseif ($sheet.Hidden) { $PLAIN_HIDDEN } else { '' }
                [void]$out.AppendLine("| $(Format-OutlineCell $sheet.Name) | $range | $hidden |")
            }
            $dropped = Format-PlainDropped -Read $Read
            if ($dropped) { [void]$out.AppendLine(''); [void]$out.AppendLine(($PLAIN_DROPPED_LINE -f $dropped, $PLAIN_DROPPED_NEXT)) }
        }
        'PPT' { [void]$out.AppendLine(($PLAIN_OUTLINE_LEAD -f $OUTLINE_HEAD, $Read.Ext, ($PLAIN_SLIDES_TAIL -f $Read.Slides, $PLAIN_CLIP_CLEARED))) }
        'Word' {
            [void]$out.AppendLine(($PLAIN_OUTLINE_LEAD -f $OUTLINE_HEAD, $Read.Ext, ''))
            [void]$out.AppendLine('')
            [void]$out.AppendLine($(if ($Read.Converted) { $PLAIN_PDF_NOTE } else { $PLAIN_WORD_NOTE }))
            if ($Read.Empty) { [void]$out.AppendLine($EMPTY_WORD) }
        }
    }
    return $out.ToString()
}

function Format-HeadLine {
    <# 읽은 파일 하나의 머리 줄 — 「[딱지] 이름 — 앱 · N KB · 글자 N · 글 밖 … · 목차 … · 머리 [8 바이트]」. 첫 글자 「[」 는 문서함 손이 그
       손의 한 줄로 받는 표지다. -Tail 을 주면 글 밖 · 목차 꼬리를 읽은 것($Read)에서 짓지 않고 그 글을 쓴다(놓인 글로 답하는 부름). 말 #>
    param([string]$Mark, [string]$Name, [string]$AppName, [long]$Bytes, [string]$Text, $Read, [string]$Head, [bool]$Picked = $false, [string]$Tail = $null)
    if (-not $Tail) { $Tail = "$(Format-Visual -Counts $Read.Visual -AppName $AppName -Picked $Picked)$(Format-Outline -Read $Read -AppName $AppName)" }
    if (Test-TextFile -LiteralPath $Name) { $Tail += $CSV_TAIL }
    "[$Mark] $Name — $AppName · $(Format-Kb $Bytes) KB · 글자 $($Text.Length)$Tail · 머리 [$Head]"
}

function Format-Kb([long]$Bytes) {
    <# 파일 크기를 KB 로 — 반올림, 1 KB 아래는 「<1」. 말 #>
    if ($Bytes -lt 1KB) { return '<1' }
    return [Math]::Round($Bytes / 1KB)
}

function Format-WrapMark([bool]$Plain) {
    <# 머리 줄의 딱지 — 감기지 않은 원래 꼴이면 「평문」, 아니면 「DRM」. 말 #>
    if ($Plain) { return '평문' }
    return 'DRM'
}

function Get-FileMark([string]$File) {
    <# 그 파일의 머리 줄 딱지 — 머리 바이트로 감겼나를 보고(Test-PlainFormat) 딱지로 옮긴다(Format-WrapMark). 조회(파일) #>
    return (Format-WrapMark -Plain (Test-PlainFormat -LiteralPath $File))
}

function Format-MissingPathLine([string]$Item) {
    <# 없는 경로의 실패 줄. 말 #>
    "[없는 경로] $Item — 실패: 그 경로에 파일이 없다"
}

function Format-EcmHeldLine([string]$File) {
    <# 깃발 없이 준 문서함 받은 파일의 실패 줄 — 다음 걸음(company-ecm 의 read)을 댄다. 말 #>
    "[문서함 받은 파일] $([System.IO.Path]::GetFileName($File)) — 실패: $ECM_REFUSAL"
}

function Format-UnreadableLine([string]$File) {
    <# 받는 확장자가 아닌 파일의 실패 줄 — 그 확장자와 받는 확장자들을 댄다. 앱이 못 연 파일과 같은 꼴이다(부르는 손이 집는다). 말 #>
    $suffix = [System.IO.Path]::GetExtension($File).ToLower()
    $suffixWord = if ($suffix) { $suffix } else { '확장자 없음' }
    "$UNREADABLE_HEAD $([System.IO.Path]::GetFileName($File)) — 실패: 읽는 손이 받는 확장자가 아니다($suffixWord) · 받는 것: $(($HANDLER.Keys | Sort-Object) -join ' ')"
}

function Get-ReadFailure($ErrorRecord) {
    <# 읽다 진 실패의 갈래 낱말 — PDF 가 복사를 막아 둔 거절(감싼 안쪽까지의 HResult)이면 Locked, 그 밖은 바탕의 Get-OpenFailure 낱말. 셈 #>
    for ($e = $ErrorRecord.Exception; $e; $e = $e.InnerException) { if ($e.HResult -eq $WORD_PDF_LOCKED_HRESULT) { return 'Locked' } }
    return (Get-OpenFailure $ErrorRecord)
}

function Format-ReadFailedLine([string]$Mark, [string]$Name, [string]$AppName, [string]$Message, [string]$Failure = 'Other', [bool]$Wrapped = $false) {
    <# 앱으로 읽다 진 파일의 실패 줄 — 실패를 삼키지 않는다(어느 파일이 왜 안 됐는지가 다음 판단의 근거다). 실패의 갈래(-Failure —
       Get-ReadFailure 낱말)가 대개 무슨 뜻이고 다음에 무엇을 하나를 붙인다 — 「못 열었다」는 감긴 파일(-Wrapped)에만. 말 #>
    $hint = ''
    if ($FAILURE_HINT.ContainsKey($Failure) -and ($Failure -ne 'Unopened' -or $Wrapped)) { $hint = $FAILURE_HINT[$Failure] }
    "[$Mark] $Name — 실패($AppName): $Message$hint"
}

function Format-KeepDirFailedLine([string]$Message) {
    <# 남길 자리를 못 지어 읽기만 하는 판의 줄. 말 #>
    "남길 자리를 못 지었다 — 남기지 않고 읽기만 한다: $Message"
}

function Format-KeptAnswerLines([string]$Name, $Kept) {
    <# 남긴 글자로 답한 파일의 두 줄 — 남긴 자리와, 읽을 때의 머리 줄. 말 #>
    "[남긴 글자] $Name — 같은 파일을 앞서 읽어 앱을 안 띄웠다 · $($Kept.Path)"
    "    읽을 때의 한 줄: $($Kept.Line)"
}

function Format-SavedLine([string]$Saved) {
    <# 남긴 자리를 이르는 줄. 말 #>
    "    남겼다 — $Saved"
}

function Format-PlaceLine($Holdings, [string]$CallText = '') {
    <# 문서 하나의 자리에 무엇이 놓였나 한 줄 — 「문서 자리 — <폴더> — 이 부름의 글 <경로> · 온 판 글 <경로> · 구조 한 장 outline.md · 고른 글 N ·
       평문 N · 그림 N」. 이 부름이 쓰거나 답한 글 파일(-CallText)을 맨 앞에 대고(온 판 글 · 구조 한 장이 그것이면 한 번만), 놓인 것만
       대고, 하나도 없으면 그렇다고 한다. 말 #>
    $parts = @()
    if ($CallText) { $parts += "이 부름의 글 $CallText" }
    if ($Holdings.Whole -and $Holdings.Whole -ne $CallText) { $parts += "온 판 글 $($Holdings.Whole)" }
    if ($Holdings.Outline -and $Holdings.Outline -ne [System.IO.Path]::GetFileName($CallText)) { $parts += "구조 한 장 $($Holdings.Outline)" }
    if ($Holdings.Reads) { $parts += "고른 글 $($Holdings.Reads)" }
    if ($Holdings.Plain) { $parts += "평문 $($Holdings.Plain)" }
    if ($Holdings.Pictures) { $parts += "그림 $($Holdings.Pictures)" }
    if (-not $parts.Count) { $parts += $PLACE_EMPTY }
    "문서 자리 — $($Holdings.Dir) — $($parts -join ' · ')"
}

function Format-SaveFailedLine([string]$Message) {
    <# 못 남긴 까닭의 줄 — 읽기는 선다. 말 #>
    "    못 남겼다 — $Message"
}

function Get-PreviewSpan {
    <# 화면에 보일 글의 몫 — -Lead Body(고른 부름)면 목차 뒤부터(목차는 첫 빈 줄에서 끝난다 — 짓기가 목차 뒤에 빈 줄 하나를 두므로, 그 뒤가
       파워포인트의 자리 꼬리표 설명 · 엑셀의 다 못 읽은 시트 안내와 고른 것이다), Top 이면 맨 앞부터. -Limit 자를 넘으면 그 안의 마지막 줄
       끝에서 자른다(줄이 하나뿐이면 그 자리에서). 셈. 내는 것: @{ Shown = 보일 글; Total = 그 몫의 온 글자 수; Cut = 잘랐나 } #>
    param([string]$Text, [int]$Limit, [ValidateSet('Body', 'Top')][string]$Lead)
    if ($Lead -eq 'Body') {
        $at = [regex]::Match($Text, '\r?\n[ \t]*\r?\n')
        if ($at.Success) { $Text = $Text.Substring($at.Index + $at.Length) }
    }
    $Text = $Text.Trim("`r", "`n").TrimEnd()
    if ($Text.Length -le $Limit) { return @{ Shown = $Text; Total = $Text.Length; Cut = $false } }
    $end = $Text.LastIndexOf("`n", $Limit)
    if ($end -le 0) { $end = $Limit }
    return @{ Shown = $Text.Substring(0, $end).TrimEnd(); Total = $Text.Length; Cut = $true }
}

function Format-PreviewLines {
    <# 화면에 낼 글 — 보일 몫(Get-PreviewSpan)의 줄마다 들여 쓰고(줄 나눔은 그대로 · 들여 쓴 줄은 「[」 로 시작하지 않아 머리 줄과 안 섞인다),
       잘랐으면 자른 줄에 보인 글자 · 그 몫의 온 글자와 온 글이 놓인 파일(-Saved — 없으면 받을 길)을 댄다. -Limit 가 0 이하이거나 글이 비면
       아무것도 안 낸다. 말 #>
    param([string]$Text, [int]$Limit, [string]$Lead, [string]$Saved)
    if ($Limit -le 0 -or $Text.Length -eq 0) { return }
    $span = Get-PreviewSpan -Text $Text -Limit $Limit -Lead $Lead
    foreach ($line in ($span.Shown -split "\r?\n")) { "$PREVIEW_INDENT$line" }
    if (-not $span.Cut) { return }
    $mark = if ($Saved) { $PREVIEW_CUT -f $span.Shown.Length, $span.Total, $Saved } else { $PREVIEW_CUT_NOWHERE -f $span.Shown.Length, $span.Total }
    "$PREVIEW_INDENT$mark"
}

function Get-PreviewLimit {
    <# 화면에 보일 글자 수 — -Preview 를 줬으면(0 이상) 그것, 아니면 고른 부름(Body)은 $PICK_PREVIEW_CHARS · 온 판(Top)은 $PREVIEW_CHARS. 셈 #>
    param([int]$Preview, [string]$Lead)
    if ($Preview -ge 0) { return $Preview }
    if ($Lead -eq 'Body') { return $PICK_PREVIEW_CHARS }
    return $PREVIEW_CHARS
}

function Write-Tally {
    <# 끝 셈을 낸다 — 읽음 · 남긴 글자 · 실패 · 전체 한 줄과 글자가 놓인 자리. -Ending 이 남긴 자리 줄을 고른다 — Reuse(앱으로 읽었다 ·
       다시 읽으면 남긴 글자로 답한다) · Rerun(남긴 글자로만 답했다 · 앱으로 다시 읽으려면 -NoKeep) · None(그 줄을 안 낸다). 온 판 글을
       안 쓰는 판(-NoKeep)은 남긴 글자 셈과 그 자리를 안 내고, 「읽음」에 놓인 재료로 답한 수를 함께 센다. 말 #>
    param($Tally, [ValidateSet('Reuse', 'Rerun', 'None')][string]$Ending, [string]$KeepDir, [bool]$NoKeep, [string]$OutDir)
    Write-Output ''
    if ($NoKeep) {
        Write-Output "읽음 $($Tally.Done + $Tally.Kept) · 실패 $($Tally.Failed) · 전체 $($Tally.All)"
    } else {
        Write-Output "읽음 $($Tally.Done) · 남긴 글자 $($Tally.Kept) · 실패 $($Tally.Failed) · 전체 $($Tally.All)"
        $hint = switch ($Ending) { 'Reuse' { $HINT_REUSE } 'Rerun' { $HINT_NOKEEP } default { $null } }
        if ($null -ne $hint) { Write-Output "남긴 글자는 여기 — $KeepDir (머리 두 줄 뒤 --- 아래가 글자다 · $hint)" }
    }
    if ($OutDir) { Write-Output "글자는 여기 — $OutDir" }
}

function Get-EarlyEnding([int]$Kept) {
    <# 앱을 안 띄우고 끝난 판의 끝 셈 갈래 — 남긴 글자로 답한 것이 있으면 Rerun, 없으면 None(받는 확장자가 아닌 파일은 -NoKeep 으로
       다시 불러도 같다). 셈 #>
    if ($Kept -gt 0) { return 'Rerun' }
    return 'None'
}

function Get-ReadExitCode($Tally) {
    <# 종료 값 — 하나라도 못 읽었으면 1, 다 읽었으면 0. 셈 #>
    if ($Tally.Failed -gt 0) { return 1 }
    return 0
}

function Set-TallyTotal($Tally, [int]$Found) {
    <# 끝 셈의 전체 — 찾은 파일과 없는 경로(준 것이다)를 더한다. 대상 모으기 바로 뒤에 부른다 — 그때 실패는 없는 경로뿐이다. 셈 #>
    $Tally.All = $Found + $Tally.Failed
}

# ── 셈 · 바깥 손가락 ─────────────────────────────────────────────────────

function Get-ReadPicks {
    <# 부름의 고름을 푼다 — 시트 이름 열(/ 로 잇는다) · 범위 고름 열 · 장 번호 열 · 쪽 번호 열 · 표 번호 열 · 칸 한도(안 주면 기본값)와, 고른
       부름인가. 번호가 아닌 낱말 · ! 없는 범위 고름이면 던진다(장 · 쪽 · 표 · 범위 차례). 고름 글(Canon)은 받은 고름을 다 담은 한 줄이다 —
       문서 자리의 재료 이름이 그것을 열쇠로 쓴다(빠진 입력은 낡은 답을 낸다 — 판독(-Ocr)도 든다). 평문 고름 글(SideCanon)은 표 고름을 뺀
       것이다 — 표는 같은 쪽 고름의 읽을 글이 놓은 평문에서 받으므로 평문 파일의 이름은 표 고름에 안 달린다. 셈.
       내는 것: @{ Sheets; Ranges; Slides; Pages; Tables; MaxCells; Picked; Canon; SideCanon } #>
    param([string]$Sheets, [string]$Range, [string]$Slides, [string]$Pages, [int]$MaxCells, [bool]$Ocr = $false, [string]$Tables = '')
    $sheetList = @($Sheets -split '/' | Where-Object { $_ })
    $slideList = @(ConvertTo-NumberList -Value $Slides -Name 'Slides')
    $pageList = @(ConvertTo-NumberList -Value $Pages -Name 'Pages')
    $tableList = @(ConvertTo-NumberList -Value $Tables -Name 'Tables')
    $rangeList = @(ConvertTo-RangeList -Value $Range)
    $cells = if ($MaxCells -lt 0) { $XL_READ_CELLS_MAX } else { $MaxCells }
    $side = Format-PickCanon -Sheets $sheetList -Ranges $rangeList -Slides $slideList -Pages $pageList -MaxCells $MaxCells -Ocr $Ocr
    $canon = Format-PickCanon -Sheets $sheetList -Ranges $rangeList -Slides $slideList -Pages $pageList -Tables $tableList -MaxCells $MaxCells -Ocr $Ocr
    return @{ Sheets = $sheetList; Ranges = $rangeList; Slides = $slideList; Pages = $pageList; Tables = $tableList; MaxCells = $cells
              Picked = [bool]$canon; Canon = $canon; SideCanon = $side }
}

function Format-PickCanon {
    <# 받은 고름을 다 담은 한 줄 — 「sheets=…;range=…;slides=…;pages=…;tables=…;cells=…;ocr」(준 것만 · 이 차례). 빈 글이면 고른 부름이 아니다 —
       고른 부름인가와 문서 자리의 재료 열쇠가 이 한 줄에서 나온다. 판독은 같은 쪽의 워드 읽기와 재료가 안 섞이게 꼬리($PICK_OCR)가 붙는다. 셈 #>
    param([string[]]$Sheets = @(), $Ranges = @(), [int[]]$Slides = @(), [int[]]$Pages = @(), [int[]]$Tables = @(), [int]$MaxCells = -1, [bool]$Ocr = $false)
    $parts = @(
        $(if ($Sheets.Count) { 'sheets=' + ($Sheets -join '/') })
        $(if (@($Ranges).Count) { 'range=' + (@($Ranges | ForEach-Object { $_.Text }) -join '/') })
        $(if ($Slides.Count) { 'slides=' + ($Slides -join ',') })
        $(if ($Pages.Count) { 'pages=' + ($Pages -join ',') })
        $(if ($Tables.Count) { 'tables=' + ($Tables -join ',') })
        $(if ($MaxCells -ge 0) { "cells=$MaxCells" })
        $(if ($Ocr) { $PICK_OCR })
    ) | Where-Object { $_ }
    return (@($parts) -join ';')
}

function Get-ReadMode {
    <# 부름의 갈래 — Scan(스캔본 쪽 판독) · Plain(평문 파일로 벗기기) · Outline(구조만) · Text(읽을 글). 갈래 깃발이 여럿이면 이 차례로
       앞선 것이다(Assert-ModePicks 가 그 갈래의 말로 던진다). 셈 #>
    param([bool]$Outline, [bool]$Ocr = $false, [bool]$Plain = $false)
    if ($Ocr) { return 'Scan' }
    if ($Plain) { return 'Plain' }
    if ($Outline) { return 'Outline' }
    return 'Text'
}

function Assert-ModePicks {
    <# 부름의 갈래와 고름이 맞나 — 갈래 깃발(-Outline · -Ocr · -Plain)이 하나를 넘거나, 그 갈래가 안 받는 고름을 줬으면 그 갈래의
       말로 던진다($MODE_PICKS). 꼭 받아야 하는 고름(판독의 쪽)이 없으면 그것부터 던진다 — 무엇을 낼지가 갈리는 부름은 아무것도 안 읽는다. 셈 #>
    param([string]$Mode, [int]$ModeFlags, $Picks, [int]$MaxCells = -1)
    $rule = $MODE_PICKS[$Mode]
    $given = @{ Sheets = $Picks.Sheets.Count; Ranges = @($Picks.Ranges).Count; Slides = $Picks.Slides.Count; Pages = $Picks.Pages.Count
                Tables = @($Picks.Tables).Count; MaxCells = [int]($MaxCells -ge 0) }
    if ($rule.Needs -and -not $given[$rule.Needs]) { throw $SCAN_NEEDS_PAGES }
    $stray = @($given.Keys | Where-Object { $given[$_] -and $rule.Takes -notcontains $_ })
    if ($ModeFlags -gt 1 -or $stray.Count) { throw $rule.Refusal }
}

function Get-ModeShape {
    <# 갈래와 고름이 답하기 · 화면에 거는 것 — Plain(평문 파일까지 놓여 있어야 놓인 재료로 답한다 — 벗기기는 그 파일이 답이다) · Whole(글을
       화면에 통째로 낸다 — 구조 한 장) · Lead(화면에 보일 글의 머리 — 고른 읽을 글은 고른 것부터 Body, 그 밖은 맨 앞부터 Top). 셈 #>
    param([string]$Mode, [bool]$Picked = $false)
    $lead = if ($Mode -in @('Text', 'Scan') -and $Picked) { 'Body' } else { 'Top' }
    return @{ Plain = ($Mode -eq 'Plain'); Whole = ($Mode -eq 'Outline'); Lead = $lead }
}

function Test-SidePlaced {
    <# 이 부름이 평문 파일을 글 곁에 놓나 — 「갈래/앱」 이 곁 파일 표($SIDE_FILE_READS)에 있고 칸 한도에 안 잘렸을 때. 셈 #>
    param([string]$Mode, [string]$AppName, [bool]$Cut = $false)
    return ((-not $Cut) -and $SIDE_FILE_READS -contains "$Mode/$AppName")
}

function Get-SideSuffixes {
    <# 이 부름이 글 곁에 놓는 평문 파일의 꼬리들 — 「갈래/앱」 이 곁 파일 표($SIDE_FILE_READS)에 없으면 없음, 워드의 쪽 고름이면 쪽마다
       「.p<쪽><확장자>」, 아니면 「<확장자>」. 놓인 재료로 답할 때 찾을 이름이다. 셈 #>
    param([string]$Mode, [string]$AppName, [int[]]$Pages = @())
    if (-not (Test-SidePlaced -Mode $Mode -AppName $AppName)) { return @() }
    $ext = $PLAIN_EXT[$AppName]
    if ($AppName -eq 'Word' -and $Pages.Count) { return @($Pages | ForEach-Object { ($PLAIN_PAGE_TAG -f $_) + $ext }) }
    return @($ext)
}

function Get-KeepPlan {
    <# 이 부름이 무엇을 남기고 무엇으로 답하나 — Whole(온 판 글: -NoKeep 이 아니고 고름 없는 읽을 글) · Place(문서 자리의 재료: -NoKeep 이
       아닌 그 밖의 부름). 셈. 고른 부름이 온 판 글을 안 쓰는 까닭 — 남긴 글자는 파일의 지문 하나로 찾아, 고른 일부를 거기 두면 다음의
       온 판 부름이 그 일부를 받는다 #>
    param([bool]$NoKeep, [bool]$Picked, [string]$Mode)
    $whole = (-not $NoKeep) -and (-not $Picked) -and $Mode -eq 'Text'
    return @{ Whole = $whole; Place = ((-not $NoKeep) -and (-not $whole)) }
}

function Test-Keeping($Keep) {
    <# 이 부름이 무엇이든 남기나(온 판 글이나 문서 자리). 셈 #>
    return ($Keep.Whole -or $Keep.Place)
}

function New-ReadTally {
    <# 끝 셈의 칸 — 읽음 · 남긴 글자 · 실패 · 전체. 셈 #>
    [pscustomobject]@{ Done = 0; Kept = 0; Failed = 0; All = 0 }
}

function Split-JoinedPaths {
    <# 쉼표로 이은 글이 그대로 있는 경로가 아니면 경로 여럿으로 가른다 — -File 로 부르면 「-Path a,b」 가 배열이 아니라 글 하나로 온다
       (이름에 쉼표가 든 파일 · 폴더는 그대로 둔다). 조회(파일이 있나) #>
    param([string[]]$Path)
    foreach ($item in $Path) {
        if ($item.Contains(',') -and -not (Test-Path -LiteralPath $item)) {
            $item -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ }
        } else { $item }
    }
}

function Get-PathKind {
    <# 준 경로가 폴더인가 · 파일인가 · 없나 — Folder · File · Missing. 조회(파일) #>
    param([string]$Item)
    if (Test-Path -LiteralPath $Item -PathType Container) { return 'Folder' }
    if (Test-Path -LiteralPath $Item) { return 'File' }
    return 'Missing'
}

function Get-FolderTargets {
    <# 폴더 안의 파일 가운데 받는 확장자($HANDLER)만 온전한 경로로. 조회(파일) #>
    param([string]$Folder)
    Get-ChildItem -LiteralPath $Folder -File | Where-Object { $null -ne (Get-ExtensionApp -LiteralPath $_.FullName) } | ForEach-Object { $_.FullName }
}

function Format-FolderLeftLine {
    <# 준 폴더에서 안 읽은 것 한 줄 — 하위 폴더 수 · 받는 꼴이 아닌 파일 수와 그 확장자. 없으면 안 낸다. 조회(파일) · 말 #>
    param([string]$Folder)
    $dirs = @(Get-ChildItem -LiteralPath $Folder -Directory).Count
    $files = @(Get-ChildItem -LiteralPath $Folder -File | Where-Object { $null -eq (Get-ExtensionApp -LiteralPath $_.FullName) })
    $parts = @()
    if ($dirs) { $parts += $FOLDER_LEFT_DIRS -f $dirs }
    if ($files.Count) { $parts += $FOLDER_LEFT_FILES -f $files.Count, (@($files | ForEach-Object { $_.Extension.ToLower() } | Sort-Object -Unique) -join ' · ') }
    if ($parts.Count) { $FOLDER_LEFT -f $Folder, ($parts -join ' · ') }
}

function Get-OutNames {
    <# 파일마다 -OutDir 에 놓을 이름(경로 → 이름) — 그 파일의 이름이고, 다른 폴더의 같은 이름이 앞에 있으면 확장자 앞에 「 (2)」 부터 단다(안 달면
       뒤 파일의 글 · 평문 파일이 앞 파일의 것을 덮는다). 셈 #>
    param($Files)
    $names = @{}
    $used = @{}
    foreach ($file in @($Files)) {
        if ($names.ContainsKey($file)) { continue }
        $name = [System.IO.Path]::GetFileName($file)
        for ($n = 2; $used.ContainsKey($name); $n++) {
            $name = "$([System.IO.Path]::GetFileNameWithoutExtension($file)) ($n)$([System.IO.Path]::GetExtension($file))"
        }
        $used[$name] = $true
        $names[$file] = $name
    }
    return $names
}

function Get-OutName([string]$File) {
    <# 이 파일을 -OutDir 에 놓을 이름 — 입구가 지은 표($OUT_NAMES)에 없으면 파일 이름. 셈 #>
    if ($OUT_NAMES -and $OUT_NAMES.ContainsKey($File)) { return $OUT_NAMES[$File] }
    return [System.IO.Path]::GetFileName($File)
}

function Write-RenamedLines {
    <# -OutDir 에 제 이름으로 못 놓는 파일마다 한 줄. 말 #>
    param($Files)
    foreach ($file in @($Files | Select-Object -Unique)) {
        $name = Get-OutName $file
        if ($name -ne [System.IO.Path]::GetFileName($file)) { $OUT_RENAMED -f $file, $name }
    }
}

function Test-TextFile([string]$LiteralPath) {
    <# 글 파일(.csv)인가 — 확장자로 본다. 셈 #>
    return ([System.IO.Path]::GetExtension($LiteralPath) -eq $TEXT_EXT)
}

function Get-FileHead {
    <# 파일 머리 $FILE_HEAD_SHOWN 바이트를 눈으로 읽을 꼴로 — 찍히는 ASCII 밖은 「.」. DRM 이 감쌌으면 `. DRMONE` 처럼 나온다. 조회(파일) #>
    param([string]$LiteralPath)
    $bytes = Read-HeadBytes $LiteralPath $FILE_HEAD_SHOWN
    $n = $bytes.Length
    if ($n -eq 0) { return '(빈 파일)' }
    -join ($bytes[0..($n - 1)] | ForEach-Object {
        if ($_ -ge [int][char]' ' -and $_ -le [int][char]'~') { [char]$_ } else { '.' }
    })
}

function Test-PlainFormat {
    <# 감기지 않은 원래 꼴인가 — 머리가 원래 꼴의 머리($PLAIN_HEADS · $OLE_HEAD) 가운데 하나다. 감겼으면 $false — 그때만 이 부품이 값을
       낸다. 글 파일(.csv)은 정해진 머리가 없어 Fasoo 표지가 없으면 원래 꼴이다. 조회(파일) #>
    param([string]$LiteralPath)
    if (Test-TextFile -LiteralPath $LiteralPath) { return (-not (Get-FileHead -LiteralPath $LiteralPath).Contains($WRAPPED_MARK)) }
    $longest = ($PLAIN_HEADS | Measure-Object -Property Length -Maximum).Maximum
    $bytes = Read-HeadBytes $LiteralPath $longest
    if ($bytes.Length -lt $longest) { return $false }              # 가장 긴 머리보다 짧은 파일은 어느 꼴도 아니다
    $sig = -join ($bytes | ForEach-Object { [char]$_ })
    if (@($PLAIN_HEADS | Where-Object { $sig.StartsWith($_) }).Count) { return $true }
    return ((@($bytes[0..($OLE_HEAD.Count - 1)]) -join ',') -eq ($OLE_HEAD -join ','))
}

function Get-FileBytes {
    <# 파일 크기(바이트). 조회(파일) #>
    param([string]$LiteralPath)
    return (Get-Item -LiteralPath $LiteralPath).Length
}

function New-OutDir {
    <# -OutDir 를 받았는데 없으면 짓는다. 파일 #>
    param([string]$OutDir)
    if ($OutDir -and -not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
}

function New-KeepDir {
    <# 남길 자리를 짓는다 — 있거나 지었으면 $null, 못 지으면 그 까닭 글(이 스크립트는 Stop 으로 돌아, 던지면 읽기까지 죽는다). 파일 #>
    param([string]$Path)
    try {
        if (-not (Test-Path -LiteralPath $Path)) { New-Item -ItemType Directory -Path $Path -Force | Out-Null }
        return $null
    } catch { return $_.Exception.Message }
}

function Save-OutDirText {
    <# 뽑은 글을 -OutDir 의 「파일 이름.md」 로 쓴다 — 남긴 것과 같은 꼴(Fasoo 가 감싸지 않는 꼴)이다. 파일 #>
    param([string]$Text, [string]$Name, [string]$OutDir)
    $Text | Out-File -LiteralPath (Join-Path $OutDir "$Name$KEPT_TEXT_EXT") -Encoding utf8
}

function Group-ReadTargets {
    <# 읽을 파일을 확장자의 앱별로 묶는다 — 앱 생성이 비싸므로 앱마다 한 번만 띄운다. 판독(Scan) 부름은 다 판독 손($SCAN_APP) 하나다. 셈 #>
    param($Targets, [string]$Mode = 'Text')
    if ($Mode -eq 'Scan') { return ($Targets | Group-Object { $SCAN_APP }) }
    $Targets | Group-Object { Get-ExtensionApp -LiteralPath $_ }
}

function Get-ScanShotDir {
    <# 판독한 쪽 그림을 둘 폴더 — 문서 자리에 남기는 부름이면(-Keep.Place · 지문이 있다) 그 문서의 자리, 아니면 -OutDir, 그것도 없으면 임시
       자리(Get-TempShotDir). 쪽 그림의 이름은 쪽 번호뿐이라, 한 부름의 파일($OUT_NAMES)이 여럿이면 -OutDir 아래 파일마다의 하위 폴더
       (Get-OutName 의 이름 + $SCAN_DIR_TAIL)로 가른다 — 한 폴더에 두면 뒤 파일의 쪽이 앞 파일의 쪽을 덮는다. 짓지는 않는다. 셈(남긴 자리 · 시계) #>
    param([string]$File, [string]$Name, [string]$Print, $Keep, [string]$OutDir)
    if ($Keep.Place -and $Print) { return (Get-KeptShotDir -Name $Name -Print $Print) }
    if ($OutDir) {
        if ($OUT_NAMES -and $OUT_NAMES.Count -gt 1) { return (Join-Path $OutDir ((Get-OutName $File) + $SCAN_DIR_TAIL)) }
        return $OutDir
    }
    return (Get-TempShotDir -Sub $SCAN_TEMP_SUB -Stem ([IO.Path]::GetFileNameWithoutExtension($Name)))
}

function Assert-PickFitsApp {
    <# 고름과 갈래가 이 파일의 앱 것인가 — -Sheets · -Range 는 엑셀 · -Slides 는 파워포인트 · -Pages · -Tables 는 워드 · PDF · 판독(Scan)은
       PDF(-File)만 받고, 아니면 던진다. 셈 #>
    param($Picks, [string]$AppName, [string]$Mode = 'Text', [string]$File = '')
    if ($Mode -eq 'Scan' -and -not (Test-PdfPath -LiteralPath $File)) { throw ($SCAN_NOT_PDF -f [IO.Path]::GetExtension($File)) }
    if ($Picks.Sheets.Count -and $AppName -ne 'Excel') { throw ($PICK_NOT_EXCEL -f $AppName) }
    if ($Picks.Ranges.Count -and $AppName -ne 'Excel') { throw ($PICK_NOT_RANGE -f $AppName) }
    if ($Picks.Slides.Count -and $AppName -ne 'PPT') { throw ($PICK_NOT_PPT -f $AppName) }
    if ($Picks.Pages.Count -and $AppName -ne 'Word') { throw ($PICK_NOT_WORD -f $AppName) }
    if (@($Picks.Tables).Count -and $AppName -ne 'Word') { throw ($PICK_NOT_TABLES -f $AppName) }
}

# ── 손 ─────────────────────────────────────────────────────────────────

function Write-ReadText {
    <# 뽑은 글을 내놓는다 — -OutDir 면 그 폴더의 「이름.md」 로, 아니면 화면에 — 구조 한 장(Shape.Whole)이면 통째로, 아니면 보일 몫
       (Format-PreviewLines — 고른 부름은 고른 것, 자르면 -Saved 의 파일을 댄다) #>
    param([string]$Text, [string]$Name, [string]$OutDir, [int]$Preview, $Shape, [string]$Saved = '')
    if ($OutDir) { Save-OutDirText -Text $Text -Name $Name -OutDir $OutDir; return }
    if ($Shape.Whole) { $Text.TrimEnd(); return }
    Format-PreviewLines -Text $Text -Limit $Preview -Lead $Shape.Lead -Saved $Saved
}

function Get-CallTextPath {
    <# 이 부름이 글을 놓은 파일 — 온 판 글(Keep.Whole)이면 남긴 글자, 문서 자리(Keep.Place)면 그 재료의 글, 남기지 않는 판이나 지문이 없거나
       파일이 안 섰으면(못 남겼다) 빈 글. 조회(남긴 자리) #>
    param([string]$Name, [string]$Print, $Keep, [string]$Stem)
    if (-not $Print) { return '' }
    $path = ''
    if ($Keep.Whole) { $path = Get-KeptTextPath -Name $Name -Print $Print }
    elseif ($Keep.Place) { $path = Get-LaidTextPath -Name $Name -Print $Print -Stem $Stem }
    if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
    return ''
}

function Write-ReadPlain {
    <# 지은 평문 파일(-Files 마다 @{ Path; Tag })을 내려놓는다 — 문서 자리가 있으면($PlaceDir) 거기 「<SideStem><Tag><평문 확장자>」, 그리고
       -OutDir 면 그 폴더의 「<파일 이름><Tag><평문 확장자>」. 놓은 자리마다 한 줄 이르고, 못 놓으면 그 까닭 줄을 낸다. 어디에도 안 놓는 판(남기지
       않고 -OutDir 도 없다)은 지은 임시 자리가 곧 놓인 자리이고, 베낀 것이 하나도 안 졌으면 그 임시 자리(-TempDir)를 걷는다 — 하나라도 졌으면
       그 쪽의 하나뿐인 사본이 거기 있어 걷지 않고 그 자리를 댄다 #>
    param($Files, [string]$Name, [string]$OutDir, [string]$PlaceDir, [string]$SideStem, [string]$TempDir)
    $copied = $false
    $failed = $false
    foreach ($file in @($Files)) {
        foreach ($to in @(@{ Dir = $PlaceDir; Name = $SideStem }, @{ Dir = $OutDir; Name = $Name } | Where-Object { $_.Dir })) {
            try { $PLAIN_LINE -f (Copy-PlainFile -Source $file.Path -Dir $to.Dir -Name ($to.Name + $file.Tag)); $copied = $true }
            catch { Format-SaveFailedLine $_.Exception.Message; $failed = $true }
        }
    }
    if ($failed -and $copied) { $PLAIN_KEPT_LINE -f $TempDir }
    elseif ($copied) { Remove-PlainTemp -Dir $TempDir }
    else { foreach ($file in @($Files)) { $PLAIN_LINE -f $file.Path } }
}

function Write-LaidPlainAnswer {
    <# 놓인 평문 파일(-Files 마다 @{ Path; Tag })로 답한다 — -OutDir 면 그 폴더의 「<파일 이름><Tag><평문 확장자>」로 베끼고, 아니면 문서 자리의 그
       파일을 이른다 #>
    param($Files, [string]$Name, [string]$OutDir)
    foreach ($file in @($Files)) {
        if (-not $OutDir) { $PLAIN_LINE -f $file.Path; continue }
        try { $PLAIN_LINE -f (Copy-PlainFile -Source $file.Path -Dir $OutDir -Name ($Name + $file.Tag)) }
        catch { Format-SaveFailedLine $_.Exception.Message }
    }
}

function Write-ReadLaying {
    <# 읽은 것을 내려놓는다 — 지문이 있으면 온 판 글은 남긴 글자로(Write-KeptSave), 그 밖의 재료는 문서 자리의 「<Stem>.md」로, 평문 파일
       (-Files)은 Write-ReadPlain 으로 문서 자리(지문이 있을 때)와 -OutDir 에. 칸 한도에 잘려 안 놓은 평문은 그렇다고 이른다(-Cut). 말할 줄
       (남긴 자리 · 평문 파일 자리 · 못 남긴 까닭)만 낸다 #>
    param([string]$File, [string]$Name, [string]$Print, $Keep, [string]$Stem, [string]$SideStem, [string]$Line, [string]$Text, [string]$OutDir,
          $Files = @(), [string]$TempDir = '', [bool]$Cut = $false)
    $placeDir = ''
    if ($Print -and $Keep.Whole) {
        Write-KeptSave -Name $Name -Print $Print -Line $Line -Source $File -Text $Text
        $placeDir = Get-KeptShotDir -Name $Name -Print $Print
    }
    if ($Print -and $Keep.Place) {
        try {
            $placeDir = Get-KeptShotDir -Name $Name -Print $Print
            [void](Save-PlacedText -Dir $placeDir -Stem $Stem -Line $Line -Source $File -Text $Text)
        } catch { $placeDir = ''; Format-SaveFailedLine $_.Exception.Message }
    }
    if (@($Files).Count) { Write-ReadPlain -Files $Files -Name (Get-OutName $File) -OutDir $OutDir -PlaceDir $placeDir -SideStem $SideStem -TempDir $TempDir }
    if ($Cut) { $PLAIN_NOT_LAID }
}

function Write-PlaceLines {
    <# 내려놓은 문서마다 그 자리에 무엇이 놓였나 한 줄씩 낸다 — 폴더를 보고 세고(Get-PlaceHoldings), 이 부름의 글 파일(-CallText)을 맨 앞에 댄다 #>
    param($Files, [hashtable]$KeptPrint, [hashtable]$CallText = @{})
    foreach ($file in @($Files)) {
        Format-PlaceLine -Holdings (Get-PlaceHoldings -Name ([System.IO.Path]::GetFileName($file)) -Print $KeptPrint[$file]) -CallText ([string]$CallText[$file])
    }
}

function Write-ReadEnding {
    <# 판의 끝 말을 낸다 — 끝 셈(Write-Tally — 온 판 글을 안 쓰는 판은 남기지 않는 판의 꼴) → 내려놓은 문서마다 자리 줄(Write-PlaceLines) #>
    param($Tally, [string]$Ending, [string]$KeepDir, $Keep, [string]$OutDir, $Laid, [hashtable]$KeptPrint, [hashtable]$CallText = @{})
    Write-Tally -Tally $Tally -Ending $Ending -KeepDir $KeepDir -NoKeep (-not $Keep.Whole) -OutDir $OutDir
    Write-PlaceLines -Files $Laid -KeptPrint $KeptPrint -CallText $CallText
}

function Write-KeptSave {
    <# 뽑은 글을 남기고 그 자리를 이른다 — 남기기가 져도 읽기는 선다(글자는 이미 뽑혔고, 못 남긴 것은 다음에 한 번 더 읽힐 뿐이다) #>
    param([string]$Name, [string]$Print, [string]$Line, [string]$Source, [string]$Text)
    try {
        $saved = Save-KeptText -Name $Name -Print $Print -Line $Line -Source $Source -Text $Text
        Format-SavedLine $saved
    } catch {
        Format-SaveFailedLine $_.Exception.Message
    }
}

function Add-ReadTargets {
    <# 준 경로를 읽을 파일로 모아 -Into 에 더한다 — 폴더는 받는 확장자만 훑고 안 읽은 것을 한 줄로 이르며, 없는 경로는 실패 줄 하나로 센다(경고만 하고 넘기면 나머지를
       읽은 판이 종료 0 으로 끝나 다 읽은 것으로 보인다) #>
    param([string[]]$Paths, $Into, $Tally)
    foreach ($item in $Paths) {
        switch (Get-PathKind -Item $item) {
            'Folder' { foreach ($file in @(Get-FolderTargets -Folder $item)) { $Into.Add($file) }; Format-FolderLeftLine -Folder $item }
            'File' { $Into.Add((Resolve-Path -LiteralPath $item).Path) }
            default { Format-MissingPathLine $item; $Tally.Failed++ }
        }
    }
}

function Add-EcmFreeTargets {
    <# 문서함 받은 자리 밑의 파일을 깃발 없이는 실패 줄로 빼고 나머지를 -Into 에 더한다 — 등급 문을 지난 길(-Gated)이면 다 더한다. 앱을
       띄우기 전이다 #>
    param($From, $Into, [bool]$Gated, $Tally)
    if ($Gated) { foreach ($file in $From) { $Into.Add($file) }; return }
    $ecmRoot = Get-EcmDocsRoot
    foreach ($file in $From) {
        if (Test-EcmAgentFile -LiteralPath $file -Root $ecmRoot) { Format-EcmHeldLine $file; $Tally.Failed++; continue }
        $Into.Add($file)
    }
}

function Add-ReadableTargets {
    <# 읽는 부품의 표($HANDLER)에 없는 확장자를 실패 줄로 빼고 나머지를 -Into 에 더한다 — 앱을 띄우기 전이다. 건너뛰기만 하면
       「읽음 0 · 실패 0」에 종료 0 이라 부른 쪽이 읽은 줄 안다 #>
    param($From, $Into, $Tally)
    foreach ($file in $From) {
        if ($null -ne (Get-ExtensionApp -LiteralPath $file)) { $Into.Add($file); continue }
        Format-UnreadableLine $file
        $Tally.Failed++
    }
}

function Find-LaidAnswer {
    <# 파일 하나에 놓인 재료로 답할 길 — 상태 하나로 낸다: Unprinted(지문을 못 냈다 — 다른 프로세스가 쥔 파일 · 남기지 않고 읽기만) ·
       Tables(글은 없어도 같은 쪽 고름의 평문 파일이 다 놓였다 — 표 고름은 그 파일에서 받는다) · Kept(앞서 놓은 재료 — -Stem 이 비면 온 판
       글 · 아니면 문서 자리의 그 재료 — 로 답한다. 벗기기(Shape.Plain)는 곁의 평문 파일까지 다 놓였을 때만) · Read(새로 읽어 남긴다 —
       없거나 · 못 읽거나 · 이 손이 남긴 것이 아니거나 · 벗기기의 평문 파일이 빠졌다). 곁의 평문 파일은 이름이 -SideStem · 꼬리는
       Get-SideSuffixes 다. 조회(남긴 자리). 내는 것: @{ State; Print; Kept; Sides } #>
    param([string]$File, [string]$Stem, [string]$SideStem, $Shape, [string]$Mode, $Picks)
    try { $print = Get-KeptPrint -LiteralPath $File } catch { return @{ State = 'Unprinted' } }
    $kept = Find-LaidText -Print $print -File $File -Stem $Stem
    $suffixes = @(Get-SideSuffixes -Mode $Mode -AppName (Get-ExtensionApp -LiteralPath $File) -Pages $Picks.Pages)
    $sides = @(Find-LaidSides -Print $print -File $File -SideStem $SideStem -Suffixes $suffixes)
    $allSides = ($sides.Count -eq $suffixes.Count)
    $state = if (-not $kept -and @($Picks.Tables).Count -and $suffixes.Count -and $allSides) { 'Tables' }
             elseif (-not $kept -or ($Shape.Plain -and -not $allSides)) { 'Read' }
             else { 'Kept' }
    return @{ State = $state; Print = $print; Kept = $kept; Sides = $sides }
}

function Complete-FileAnswer {
    <# 답을 마친 파일 하나를 판의 장부에 적는다 — 셈(-Count 의 칸 · Done 앱으로 읽었다 · Kept 놓인 재료로 답했다)을 하나 올리고, 문서 자리에
       내려놓은 파일이면(-Placed) 끝의 자리 줄이 볼 -Laid 에 더하고 이 부름의 글 파일(-TextPath)을 -CallText 에 둔다. 셈 #>
    param($Tally, $Laid, [hashtable]$CallText, [string]$File, [string]$TextPath, [ValidateSet('Done', 'Kept')][string]$Count, [bool]$Placed = $true)
    $Tally.$Count++
    if (-not $Placed) { return }
    $Laid.Add($File)
    $CallText[$File] = $TextPath
}

function Write-KeptAnswer {
    <# 앞서 놓은 글(-Kept)로 답한다 — 남긴 자리 두 줄 → 곁의 평문 파일 자리 줄(-Sides) → 글 내기 → 장부(놓인 재료로 답했다) #>
    param([string]$File, $Kept, $Sides, [string]$OutDir, [int]$Preview, $Shape, $Tally, $Laid, [hashtable]$CallText)
    $name = [System.IO.Path]::GetFileName($File)
    Format-KeptAnswerLines -Name $name -Kept $Kept
    Write-LaidPlainAnswer -Files $Sides -Name (Get-OutName $File) -OutDir $OutDir
    Write-ReadText -Text $Kept.Text -Name (Get-OutName $File) -OutDir $OutDir -Preview $Preview -Shape $Shape -Saved $Kept.Path
    Complete-FileAnswer -Tally $Tally -Laid $Laid -CallText $CallText -File $File -TextPath $Kept.Path -Count Kept
}

function Add-KeptAnswers {
    <# 파일마다 놓인 재료로 답할 길(Find-LaidAnswer)을 보고 — 놓인 글이면 그것으로(Write-KeptAnswer), 놓인 평문 파일의 표 고름이면 그
       파일에서(Write-LaidTablesAnswer) 앱 없이 답하고, 나머지를 -Into 에 더한다. 지문은 -KeptPrint 에 둔다 — 앱으로 읽은 뒤 남길 때 쓴다
       (지문을 못 낸 파일은 안 들고 읽기만 한다). 답한 파일과 글 파일은 장부(-Tally · -Laid · -CallText)에 적힌다 #>
    param($From, $Into, [hashtable]$KeptPrint, [string]$Stem, [string]$SideStem, $Shape, [string]$Mode, $Picks, [string]$OutDir, [int]$Preview,
          $Tally, $Laid, [hashtable]$CallText)
    foreach ($file in $From) {
        $laidAnswer = Find-LaidAnswer -File $file -Stem $Stem -SideStem $SideStem -Shape $Shape -Mode $Mode -Picks $Picks
        if ($laidAnswer.State -ne 'Unprinted') { $KeptPrint[$file] = $laidAnswer.Print }
        switch ($laidAnswer.State) {
            'Tables' {
                Write-LaidTablesAnswer -File $file -Print $laidAnswer.Print -Sides $laidAnswer.Sides -Picks $Picks -Stem $Stem -OutDir $OutDir `
                                       -Preview $Preview -Shape $Shape -Tally $Tally -Laid $Laid -CallText $CallText
            }
            'Kept' {
                Write-KeptAnswer -File $file -Kept $laidAnswer.Kept -Sides $laidAnswer.Sides -OutDir $OutDir -Preview $Preview -Shape $Shape `
                                 -Tally $Tally -Laid $Laid -CallText $CallText
            }
            default { $Into.Add($file) }
        }
    }
}

function Write-LaidTablesAnswer {
    <# 앞서 놓인 평문 .docx(-Sides)에서 고른 표를 받아 답한다 — 앱을 안 띄운다(Read-LaidTables). 머리 줄(「[딱지] 이름 — Word · … · 고른 표 …」)
       → 그 글을 문서 자리의 고른 글(-Stem)로 놓기 → 평문 파일 자리 줄 → 글 내기. 놓인 재료로 답한 것으로 센다(-Tally 의 Kept). 못 받으면
       (없는 표 번호 따위) 실패 줄 하나다 — 앱으로 다시 읽어도 같은 패키지라 안 넘긴다 #>
    param([string]$File, [string]$Print, $Sides, $Picks, [string]$Stem, [string]$OutDir, [int]$Preview, $Shape, $Tally, $Laid, [hashtable]$CallText)
    $name = [System.IO.Path]::GetFileName($File)
    $mark = Get-FileMark $File
    # 쪽 고름은 고른 쪽이 곧 표의 쪽이라 온 판 글을 안 본다
    $listed = if ($Picks.Pages.Count) { '' } else { Find-KeptListing -Print $Print -Name $File }
    try { $got = Read-LaidTables -Files @($Sides | ForEach-Object { $_.Path }) -Tables $Picks.Tables -Pages $Picks.Pages -ListedFrom $listed }
    catch {
        Format-ReadFailedLine -Mark $mark -Name $name -AppName 'Word' -Message $_.Exception.Message
        $Tally.Failed++
        return
    }
    $line = Format-HeadLine -Mark $mark -Name $name -AppName 'Word' -Bytes (Get-FileBytes -LiteralPath $File) -Text $got.Text `
                            -Head (Get-FileHead -LiteralPath $File) -Tail ($LAID_TABLES_TAIL -f ($Picks.Tables -join ', '), $got.Tables)
    $line
    $saved = ''
    try { $saved = Save-PlacedText -Dir (Get-KeptShotDir -Name $name -Print $Print) -Stem $Stem -Line $line -Source $File -Text $got.Text }
    catch { Format-SaveFailedLine $_.Exception.Message }
    Write-LaidPlainAnswer -Files $Sides -Name (Get-OutName $File) -OutDir $OutDir
    Write-ReadText -Text $got.Text -Name (Get-OutName $File) -OutDir $OutDir -Preview $Preview -Shape $Shape -Saved $saved
    Complete-FileAnswer -Tally $Tally -Laid $Laid -CallText $CallText -File $File -TextPath $saved -Count Kept
}

function Add-FittingTargets {
    <# 고름과 갈래가 그 파일의 앱 것인 파일만 -Into 에 더하고, 아닌 파일(Assert-PickFitsApp)은 실패 줄로 센다 — 앱을 띄우기 전이다(꼴에 안 맞는
       고름에 앱을 띄울 까닭이 없다). 실패 줄의 딱지는 머리 바이트가 가른다 #>
    param($From, $Into, $Picks, [string]$Mode, $Tally)
    foreach ($file in $From) {
        $appName = Get-ExtensionApp -LiteralPath $file
        try { Assert-PickFitsApp -Picks $Picks -AppName $appName -Mode $Mode -File $file }
        catch {
            $mark = Get-FileMark $file
            Format-ReadFailedLine -Mark $mark -Name ([System.IO.Path]::GetFileName($file)) -AppName $appName -Message $_.Exception.Message
            $Tally.Failed++
            continue
        }
        $Into.Add($file)
    }
}

function Select-ReadTargets {
    <# 받은 경로를 앱으로 읽을 파일로 고르는 걸음을 엮는다 — 쉼표로 이은 경로 가르기 · 모으기(없는 경로는 실패 줄 · 하나도 없으면 $NO_TARGETS 로
       던진다) → 끝 셈의 전체 → 문서함 문 → 받는 확장자 → 고름이 그 앱 것인가. 걸러진 파일은 그 자리에서 실패 줄로 세고, 남은 것을 -Into 에
       더한다. 앱을 띄우기 전이다 #>
    param([string[]]$Paths, $Into, [bool]$Gated, $Picks, [string]$Mode, $Tally)
    $named = [System.Collections.Generic.List[string]]::new()
    Add-ReadTargets -Paths @(Split-JoinedPaths -Path $Paths) -Into $named -Tally $Tally
    if ($named.Count -eq 0) { throw $NO_TARGETS }
    Set-TallyTotal -Tally $Tally -Found $named.Count
    $outside = [System.Collections.Generic.List[string]]::new()
    Add-EcmFreeTargets -From $named -Into $outside -Gated $Gated -Tally $Tally
    $readable = [System.Collections.Generic.List[string]]::new()
    Add-ReadableTargets -From $outside -Into $readable -Tally $Tally
    Add-FittingTargets -From $readable -Into $Into -Picks $Picks -Mode $Mode -Tally $Tally
}

function Start-ReadApp {
    <# 앱 하나를 띄워 -Apps(앱 이름 → 앱 개체)에 두고 낸다 — 판독 손이면 그 판의 준비(New-ScanSession)를 낸다. 못 띄우면 경고하고 $null(그
       앱의 파일은 부르는 쪽이 실패로 센다) #>
    param([string]$AppName, [hashtable]$Apps, [hashtable]$SpawnedPids, [IntPtr]$Job)
    try {
        # 판독 손은 오피스 앱이 아니다 — 끝내기(Close-OfficeApps)가 Quit 을 부르지 않게 -Apps 에 안 둔다. 띄운 Acrobat 은 파일마다 닫는다
        if ($AppName -eq $SCAN_APP) { return (New-ScanSession -Job $Job) }
        $Apps[$AppName] = New-OfficeApp -AppName $AppName -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        return $Apps[$AppName]
    } catch {
        Write-Warning ($APP_FAILED -f $AppName, $_.Exception.Message)
        return $null
    }
}

function Read-Plain {
    <# 파일 하나를 벗겨 읽는 걸음을 엮는다 — 벗기는 손(Save-PlainFile)이 평문 파일과 (벗기기가 아니면) 그 글을 임시 자리에 짓고, 벗기기면
       그 부름의 글(목차 — Format-PlainOutline)을 붙인다. 곁에 안 놓을 평문 파일(Test-SidePlaced 가 아니다 — 구조 한 장 · 칸 한도에 잘린
       엑셀 · 칸 시트가 없어 안 지은 판)은 임시 자리째 걷는다(Remove-PlainTemp).
       내는 것: 벗기는 손의 것에 Mode · Cut 을 더하고 놓을 평문 파일만 Files 에 남긴 것 #>
    param($App, [string]$AppName, [string]$File, $Picks, [string]$Mode)
    $got = Save-PlainFile -App $App -AppName $AppName -LiteralPath $File -Mode $Mode -Picks $Picks
    $got.Mode = $Mode
    if ($Mode -eq 'Plain') { $got.Text = Format-PlainOutline -Read $got -AppName $AppName }
    # 앞 행만 벗겼거나 못 센 시트가 빠진 평문은 곁에 안 놓는다 — 놓으면 뒤의 읽개가 그것을 통합 문서 전부로 읽는다
    $got.Cut = ($Mode -eq 'Text' -and ([int]$got.Partial -gt 0 -or [int]$got.Unread -gt 0))
    if (-not (Test-SidePlaced -Mode $Mode -AppName $AppName -Cut $got.Cut) -or -not @($got.Files).Count) {
        Remove-PlainTemp -Dir $got.TempDir
        $got.Files = @()
    }
    return $got
}

function Invoke-AppRead {
    <# 부름의 갈래(Text · Outline · Scan · Plain)와 앱에 맞는 읽기 손을 부르고 그 손이 낸 것을 그대로 낸다 — 벗기기와 벗긴 파일에서 글을 짓는
       갈래($STRIPPED_READS)는 Read-Plain, 판독은 -ShotDir 에 쪽 그림을 둔다 #>
    param($App, [string]$AppName, [string]$File, $Picks, [string]$Mode, [string]$ShotDir = '')
    if ($Mode -eq 'Plain' -or $STRIPPED_READS -contains "$Mode/$AppName") { return (Read-Plain -App $App -AppName $AppName -File $File -Picks $Picks -Mode $Mode) }
    switch ("$Mode/$AppName") {
        "Scan/$SCAN_APP" { Read-ScanPages    -Session $App -LiteralPath $File -Pages $Picks.Pages -ShotDir $ShotDir }
        'Text/PPT'      { Read-WithPPT      -App $App -LiteralPath $File -Slides $Picks.Slides }
        'Outline/Word'  { Read-WordOutline  -App $App -LiteralPath $File }
        'Outline/PPT'   { Read-PptOutline   -App $App -LiteralPath $File }
    }
}

function Read-OneFile {
    <# 파일 하나를 읽는 걸음을 엮는다 — 머리 바이트 · 감겼나 → (판독이면 쪽 그림 자리) → 갈래와 꼴에 맞는 읽기 손 → 머리 줄 → (판독이면 쪽
       그림 자리 줄) → 내려놓기 → 글 내기(놓인 파일을 댄다).
       못 읽으면 실패 줄 하나(실패의 갈래 — Get-ReadFailure — 에 맞는 다음 걸음을 붙인다). 세 앱 모두 멈춤 지킴(Invoke-WithStallGuard —
       -AppPid 는 이 판이 띄운 그 앱 · 0 이면 그 판에 새로 뜬 PDF 엔진만 지킨다)이 감싼다: 앱은 못 여는 파일에서 오류 없이 몇 분을 서 있다. 셈은 -Tally 에, 내려놓은 파일은 -Laid 에,
       이 부름의 글 파일은 -CallText 에 둔다. 머리 바이트 · 감겼나는 실패 줄의 딱지로도 쓰여 읽기의 try 밖이다 #>
    param($App, [string]$AppName, [string]$File, $Picks, [string]$Mode, $Shape, [string]$Stem, [string]$SideStem, $Keep, [hashtable]$KeptPrint,
          [string]$OutDir, [int]$Preview, $Tally, $Laid, [hashtable]$CallText, [int]$AppPid = 0, [IntPtr]$Job = [IntPtr]::Zero)
    $name = [System.IO.Path]::GetFileName($File)
    $head = Get-FileHead -LiteralPath $File
    # 크기도 읽기 전에 잰다 — 문서함 받는 자리의 파일은 앱이 놓은 순간 에이전트의 정리가 옮길 수 있다
    $bytes = Get-FileBytes -LiteralPath $File
    $plain = Test-PlainFormat -LiteralPath $File
    $mark = Format-WrapMark -Plain $plain
    try {
        $shotDir = ''
        if ($Mode -eq 'Scan') { $shotDir = Get-ScanShotDir -File $File -Name $name -Print $KeptPrint[$File] -Keep $Keep -OutDir $OutDir }
        $body = { Invoke-AppRead -App $App -AppName $AppName -File $File -Picks $Picks -Mode $Mode -ShotDir $shotDir }
        $read = Invoke-WithStallGuard -AppPid $AppPid -Job $Job -Body $body
        $text = [string]$read.Text
        $line = Format-HeadLine -Mark $mark -Name $name -AppName $AppName -Bytes $bytes -Text $text -Read $read -Head $head `
                                -Picked $Picks.Picked
        $line
        if ($read.ShotDir) { $SCAN_SHOTS_LINE -f $read.ShotDir, ($read.Shots -join ' · ') }
        Write-ReadLaying -File $File -Name $name -Print $KeptPrint[$File] -Keep $Keep -Stem $Stem -SideStem $SideStem -Line $line -Text $text `
                         -OutDir $OutDir -Files @($read.Files | Where-Object { $_ }) -TempDir ([string]$read.TempDir) -Cut ([bool]$read.Cut)
        $saved = Get-CallTextPath -Name $name -Print $KeptPrint[$File] -Keep $Keep -Stem $Stem
        Write-ReadText -Text $text -Name (Get-OutName $File) -OutDir $OutDir -Preview $Preview -Shape $Shape -Saved $saved
        Complete-FileAnswer -Tally $Tally -Laid $Laid -CallText $CallText -File $File -TextPath $saved -Count Done -Placed $KeptPrint.ContainsKey($File)
    } catch {
        Format-ReadFailedLine -Mark $mark -Name $name -AppName $AppName -Message $_.Exception.Message -Failure (Get-ReadFailure $_) -Wrapped (-not $plain)
        $Tally.Failed++
    }
}

function Resolve-KeepPlan {
    <# 이 부름의 남기기 계획(Get-KeepPlan)을 낸다 — 남기는 판이면 남길 자리(-KeepDir)를 세우고, 못 세우면 그 까닭 줄을 내고 남기지 않는 판으로
       내린다(읽기는 선다). 파일 #>
    param([bool]$NoKeep, [bool]$Picked, [string]$Mode, [string]$KeepDir)
    $keep = Get-KeepPlan -NoKeep $NoKeep -Picked $Picked -Mode $Mode
    if (Test-Keeping $keep) {
        $keepError = New-KeepDir -Path $KeepDir
        # 화면으로 바로 낸다 — 이 함수의 답(계획)에 섞이면 부르는 쪽이 그 줄을 함께 받아 삼킨다
        if ($keepError) { Write-Host (Format-KeepDirFailedLine $keepError); $keep = Get-KeepPlan -NoKeep $true -Picked $Picked -Mode $Mode }
    }
    return $keep
}

function Read-AppGroup {
    <# 한 앱으로 읽을 파일들(-Files)을 차례로 읽는다(Read-OneFile) — 앱은 처음 파일에서 띄우고(Start-ReadApp), 멈춤 지킴이 끊었거나 스스로 끝난
       앱(부름마다 RPC 오류)은 다음 파일에서 새로 띄운다. 못 띄운 앱의 남은 파일은 다시 띄워 보지 않고 실패 줄로 센다 #>
    param([string]$AppName, $Files, [hashtable]$Apps, [hashtable]$SpawnedPids, [IntPtr]$Job, $Picks, [string]$Mode, $Shape, [string]$Stem,
          [string]$SideStem, $Keep, [hashtable]$KeptPrint, [string]$OutDir, [int]$Preview, $Tally, $Laid, [hashtable]$CallText)
    $app = $null
    $down = $false                  # 이 앱을 못 띄웠다 — 남은 파일은 다시 띄워 보지 않고 실패로 센다
    foreach ($file in $Files) {
        if ($null -ne $app -and $AppName -ne $SCAN_APP -and -not (Test-AppAnswers $app)) { $app = $null; Clear-GoneSpawnedPids -SpawnedPids $SpawnedPids }
        if ($null -eq $app -and -not $down) {
            $app = Start-ReadApp -AppName $AppName -Apps $Apps -SpawnedPids $SpawnedPids -Job $Job
            $down = ($null -eq $app)
        }
        if ($null -eq $app) {
            Format-ReadFailedLine -Mark (Get-FileMark $file) -Name ([IO.Path]::GetFileName($file)) -AppName $AppName `
                                   -Message ($APP_DOWN -f $AppName)
            $Tally.Failed++
            continue
        }
        Read-OneFile -App $app -AppName $AppName -File $file -Picks $Picks -Mode $Mode -Shape $Shape -Stem $Stem -SideStem $SideStem -Keep $Keep `
                     -KeptPrint $KeptPrint -OutDir $OutDir -Preview $Preview -Tally $Tally -Laid $Laid -CallText $CallText `
                     -AppPid (Get-SpawnedPid -SpawnedPids $SpawnedPids -AppName $AppName) -Job $Job
    }
}

# ── 입구 — 대상 고르기 → 남긴 글자 → 앱별로 읽기 → 끝 정리 → 끝 셈 ────────────────────────
# 차례가 곧 화면 줄의 차례다 — 문서함 문은 꼴 가르기 · 앱 띄우기보다 앞이다
$picks = Get-ReadPicks -Sheets $Sheets -Range $Range -Slides $Slides -Pages $Pages -MaxCells $MaxCells -Ocr $Ocr -Tables $Tables
$mode = Get-ReadMode -Outline $Outline -Ocr $Ocr -Plain $Plain
Assert-ModePicks -Mode $mode -ModeFlags @($Outline, $Ocr, $Plain | Where-Object { $_ }).Count -Picks $picks -MaxCells $MaxCells
$shape = Get-ModeShape -Mode $mode -Picked $picks.Picked
$preview = Get-PreviewLimit -Preview $Preview -Lead $shape.Lead
$tally = New-ReadTally
$readable = [System.Collections.Generic.List[string]]::new()
Select-ReadTargets -Paths $Path -Into $readable -Gated $EcmGated -Picks $picks -Mode $mode -Tally $tally
New-OutDir -OutDir $OutDir
$OUT_NAMES = Get-OutNames -Files $readable
if ($OutDir) { Write-RenamedLines -Files $readable }

$keepDir = Get-KeptTextDir
$keep = Resolve-KeepPlan -NoKeep $NoKeep -Picked $picks.Picked -Mode $mode -KeepDir $keepDir
$stem = Get-LaidStem -Place $keep.Place -Mode $mode -Canon $picks.Canon
$sideStem = Get-SideStem -Canon $picks.SideCanon
$keptPrint = @{}
$callText = @{}                         # 파일 → 이 부름이 쓰거나 답한 글 파일
$laid = [System.Collections.Generic.List[string]]::new()
$toRead = [System.Collections.Generic.List[string]]::new()
if (-not (Test-Keeping $keep)) { $toRead.AddRange($readable) }
else {
    Add-KeptAnswers -From $readable -Into $toRead -KeptPrint $keptPrint -Stem $stem -SideStem $sideStem -Shape $shape -Mode $mode -Picks $picks `
                    -OutDir $OutDir -Preview $preview -Tally $tally -Laid $laid -CallText $callText
}
if ($toRead.Count -eq 0) {
    Write-ReadEnding -Tally $tally -Ending (Get-EarlyEnding -Kept $tally.Kept) -KeepDir $keepDir -Keep $keep -OutDir $OutDir -Laid $laid -KeptPrint $keptPrint `
                     -CallText $callText
    exit (Get-ReadExitCode -Tally $tally)
}

$apps = @{}
$spawnedPids = @{}                     # 띄움 기록 — 이 판이 띄운 PID → @{ App; Start } · 앱 이름 → 붙었나 · 되돌릴 값
$officeJob = New-OfficeJob
try {
    foreach ($group in (Group-ReadTargets -Targets $toRead -Mode $mode)) {
        Read-AppGroup -AppName $group.Name -Files $group.Group -Apps $apps -SpawnedPids $spawnedPids -Job $officeJob -Picks $picks -Mode $mode `
                      -Shape $shape -Stem $stem -SideStem $sideStem -Keep $keep -KeptPrint $keptPrint -OutDir $OutDir -Preview $preview -Tally $tally `
                      -Laid $laid -CallText $callText
    }
} finally {
    # ⚠ 여기를 건너뛰면 보이지 않는 오피스 프로세스가 쌓여 다음 실행이 느려지거나 멈춘다(끄는 판정은 Close-OfficeApps 가 든다)
    Close-OfficeRun -AppByName $apps -SpawnedPids $spawnedPids -Job $officeJob -Paths $toRead
}

Write-ReadEnding -Tally $tally -Ending 'Reuse' -KeepDir $keepDir -Keep $keep -OutDir $OutDir -Laid $laid -KeptPrint $keptPrint -CallText $callText
exit (Get-ReadExitCode -Tally $tally)
