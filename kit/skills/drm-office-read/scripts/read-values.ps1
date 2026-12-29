<#
    읽기 한 번에 엑셀 몇 칸까지 받나, 넘친 시트와 구조 한 장에 앞 몇 행을 보이나, 목차에 드는 워드 머리말의 깊이와 길이, 판독 언어와 시한, 고른 것이 틀렸거나 못 벗겼을 때의 말을 정한다. 계산 아닌 값이고 바깥에 안 닿는다. 싣개 office-read.ps1
    이 값 자리(office-values.ps1) 다음에 싣는다.
#>

# ── 읽기 · 목차 · 덱 글 ─────────────────────────────────────────────────────────────────
$INV = [Globalization.CultureInfo]::InvariantCulture
# 엑셀의 Value2 는 오류 칸(#N/A 등)을 음수 정수로 준다 — 그대로 적으면 -2146826246 이 진짜 값처럼 보인다
$XL_ERROR_TEXT = @{ -2146826288 = '#NULL!'; -2146826281 = '#DIV/0!'; -2146826273 = '#VALUE!'; -2146826265 = '#REF!'
                    -2146826259 = '#NAME?'; -2146826252 = '#NUM!'; -2146826246 = '#N/A' }
# 엑셀 — 읽을 글의 한 부름이 벗기는 칸 수의 기본 한도. 칸을 받고 짓고 글로 바꾸는 값이 칸 수에 비례해, 이 수가 한 부름의 길이를
# 정한다(부르는 손의 시한 안에 끝나는 크기). 넘친 시트는 앞 행만 벗겨 읽고 목차가 그렇다고 이른다
$XL_READ_CELLS_MAX = 200000  # 엑셀을 한 번 읽을 때 받는 칸 수의 한도(넘친 시트는 앞 행만 읽고 목차가 알린다)
# 칸 한도 없음 — -MaxCells 0 과 같은 값. 벗기기(-Plain)는 늘 이것으로 벗긴다(앞만 실은 평문 파일은 통째로 읽혀 합이 조용히 틀린다)
$XL_CELLS_NO_LIMIT = 0
# 넘친 시트도 적어도 이만큼의 앞 행은 읽는다 — 머리 줄과 자료의 꼴을 보고 무엇을 고를지 정하게
$XL_PEEK_ROWS = 20  # 칸 한도를 넘친 시트도 적어도 읽는 앞 행 수
# Range.Value 의 인자(xlRangeValueXMLSpreadsheet) — 범위의 XML 스프레드시트 덩이. 칸마다 저장된 서식 코드 · 병합 · 숨김이 든다(한 번의
# 물음). Range.NumberFormat 은 한국어 엑셀에서 저장된 코드가 아니라 화면 꼴(「G/표준」 · 「[빨강]」)을 준다. 덩이가 내장 서식을 이름으로
# 적는 것은 짓는 손(plain_build.py)이 씨앗 사본 xl_xmlss.py 로 코드로 바꾼다
$XL_RANGE_VALUE_XMLSS = 11
# 구조 한 장(-Outline)에 칸 시트마다 싣는 앞 행 수 — 제목 줄 · 빈 줄 · 머리 줄 뒤에 자료 몇 줄이 보여 머리 줄이 어디고 자료인가
# 양식인가를 가를 만큼이다. 시트 크기와 무관한 작은 값이라 시트가 많은 통합문서에서도 구조 한 장이 대화에 실을 크기로 남는다
$XL_OUTLINE_ROWS = 8  # 구조 한 장에서 시트마다 보이는 앞 행 수
# 워드 — 목차에 드는 머리말의 깊이(개요 수준 1 ~ 이 값). 그보다 깊은 머리말은 본문으로 읽힌다
$WORD_HEAD_DEPTH = 3  # 목차에 드는 워드 머리말의 깊이(개요 수준 1 부터 이 값까지)
# 목차 한 줄에 싣는 머리말의 글자 수
$WORD_HEAD_CHARS = 60  # 목차 한 줄에 싣는 머리말의 글자 수
# GoTo · ComputeStatistics 의 인자 — 쪽으로 가기(wdGoToPage · wdGoToAbsolute) · 쪽 수(wdStatisticPages). 그 자리의 쪽 번호는 값 자리의 $WD_PAGE_NUMBER
$WD_GOTO_PAGE = 1
$WD_GOTO_ABSOLUTE = 1
$WD_STAT_PAGES = 2
# 워드의 PDF 변환 안내창 값이 안 꺼진 PC 에서 읽기를 막는 말(씨앗 Assert-WordPdfQuiet)에 앞세우는 이 스킬의 고치는 길 — 설치기가 그 값을 심는다
$WORD_PDF_REMEDY = 'PAISetup 설치를 다시 돌리면(로그온 자동 실행도) 그 값을 1 로 둔다. 아니면 '
# PDF 의 쪽 번호에 붙이는 말 — PDF 는 워드가 변환해 연다. 쪽은 그 변환본의 쪽이라 PDF 자신의 쪽 번호와 어긋날 수 있다
$PDF_PAGES_NOTE = '쪽은 워드가 PDF 를 변환한 판의 쪽이다 — PDF 자신의 쪽 번호와 어긋날 수 있어, 쪽 번호로 답하기 전에 그 쪽의 글로 맞춰 본다'
$PDF_PAGES_TAG = '(워드 변환 쪽)'
# 파워포인트 글의 도형 꼬리표 — 읽는 모델이 나란한 칸의 머리말과 값을 같은 「왼」끼리 짝짓는 근거다.
# 만든 차례(z)대로 내면 머리말 바로 뒤에 다른 칸의 값이 서고 모델은 그것을 그 머리말의 값으로 읽는다
$PPT_SEAT_LEGEND = '(도형 앞 [위 · 왼] 은 그 도형이 장 안에 놓인 자리다 — 포인트, 왼쪽 위가 0. 나란한 칸의 머리말과 값은 같은 「왼」끼리 짝짓는다)'
# 표 줄을 읽는 법 — 표가 든 글에만 선다({0} 칸 안 줄 나눔의 글)
$PPT_TABLE_LEGEND = '(「표 K」 는 그 장의 표를 이 자리 차례로 센 번호고, 그 밑의 n 째 줄이 그 표의 n 째 행이다. 합친 칸의 덮인 자리는 빈 칸이고, 칸 안 줄 나눔은 {0} · 칸 안의 | 는 \| 로 적었다)'
# 노트 줄을 읽는 법 — 줄이 나뉜 노트가 든 글에만 선다({0} 노트 줄의 꼬리표 · {1} 줄 나눔 자리의 글)
$PPT_NOTES_BREAK = ' / '
$PPT_NOTES_LEGEND = '({0} 줄의 「{1}」 는 원문의 줄 나눔 자리다)'
$PPT_SEAT_TAG = '[위 {0:0} · 왼 {1:0}]'
# 장 안 표의 머리 줄 — {0} 자리 꼬리표 · {1} 그 장의 표를 자리 차례로 센 번호(1 부터). 표를 고쳐 달라는 부름이 「장 N 의 표 K 의 n 째 행」으로
# 그 표와 행을 가리킨다 — 그래서 칸이 다 빈 행도 줄을 세운다(글의 n 째 줄이 표의 n 째 행이다)
$PPT_TABLE_HEAD = '{0} 표 {1}'
# 파워포인트 글의 문단 끝(CR)과 문단 안 줄 나눔(VT) — 꼬리표 줄 안에 남으면 읽는 도구마다 줄이 붙거나 끊긴다
$PPT_BREAKS = @([string][char]13, [string][char]11)
# 대체 제목을 고를 때 두 글 도형의 위가 같다고 보는 허용 차(pt) — 같으면 왼쪽 것을 고른다
$PPT_TITLE_SAME_PT = 0.5
# 차트 — 계열마다 제 X 를 드는 꼴(산점도 다섯 · 거품 둘 — xlXYScatter… · xlBubble…)과 그 가운데 거품. 그 밖의 꼴은 첫 계열의 항목이 가로축이다
$PPT_XY_TYPES = @(-4169, 72, 73, 74, 75, 15, 87)
$PPT_BUBBLE_TYPES = @(15, 87)
# X 가 첫 계열과 다른 계열의 X 줄 머리({0} 계열 이름 — 그 계열의 값 줄 바로 위에 선다) · 거품 차트 밑의 줄
$PPT_SERIES_X = '{0} · X'
$PPT_BUBBLE_NOTE = '(거품 차트다 — 거품 크기는 안 실었다. 크기는 capture_slides.ps1 로 그 장을 본다)'
# 숨긴 장(쇼에서 건너뛰는 장)의 꼬리 — 목차의 제목 칸과 장 머리
$PPT_HIDDEN_TAG = ' (숨김)'
# 노트 줄의 머리
$PPT_NOTES_TAG = '[노트]'
# 표 칸을 읽다 진 자리(씨앗 Get-PptTableCells 의 Cut) — 그 위 행까지만 글에 들고 표는 글 밖에 센다. {0} 행 · {1} 열 · {2} 앱의 까닭
$PPT_TABLE_CUT ='(표를 끝까지 못 읽었다 — {0} 행 {1} 열에서 졌다: {2}. 그 위 행까지만 실었다 — 나머지는 capture_slides.ps1 로 그 장을 본다)'
# 읽기 손이 던지는 말 — 고른 시트가 없다({0} 없는 이름 · {1} 있는 이름). 고른 쪽 · 장이 범위 밖인 말은 값 자리의 $PICK_OUTSIDE
$XL_NO_SUCH_SHEET = '그런 시트가 없다: {0} — 있는 시트: {1}'
# 시트 안 범위 고름(-Range)의 말 — {0} 준 고름 하나 · {1} 그 시트의 자료 범위(목차의 범위)
$RANGE_BAD = '엑셀이 못 읽는 범위 주소다: {0} — A1 주소로 준다(보기: Data!A1:J20 · Data!A100:J200 · Data!5:20 · Data!B:D)'
$RANGE_AREAS = '한 고름에 범위는 하나다: {0} — 여럿은 / 로 잇는다'
$RANGE_OUTSIDE = '범위가 그 시트의 자료 밖이다: {0} — 그 시트의 자료는 {1} 이다(목차의 범위)'
$RANGE_EMPTY = '그 시트는 비었다: {0}'
$RANGE_UNREAD = '그 시트의 자료 범위를 엑셀에게서 못 셌다: {0} — 비었는지 모른다. 그 시트는 capture_pages.ps1 로 그림을 뜨거나 -NoKeep 으로 한 번 더 부른다'
$PLAIN_SHEET_UNREAD = '자료 범위를 못 셌다 — 평문에 안 실었다'   # 벗기기 목차의 범위 칸(Get-PlainSheetRows)
$XL_EXTENT_UNREAD = -1            # 자료 범위를 못 센 시트의 행 · 열 수 — 0(빈 시트)과 다르다. 글 짓기에는 창 계획의 unread 로 간다
$RANGE_CHART = '차트 시트에는 칸이 없다: {0} — 그 시트는 capture_pages.ps1 로 그림을 뜬다'

# ── 벗기기 — 감긴 문서를 공식 안내가 읽는 평문 파일로(strip.ps1 · plain_build.py · plain_text.py) ─────────────────────────────────────────
# 앱마다 내는 평문 꼴은 곁의 값 파일 answer.json 의 plain_ext 가 든다(싣는 것은 바탕 — $PLAIN_EXT): 워드 · PDF 는 워드 패키지, 엑셀은 칸을
# 받아 지은 통합 문서, 덱은 클립보드의 발표 패키지
# 평문 패키지와 그 읽을 글을 짓는 파이썬 손 — 앱에 닿는 일은 PowerShell 조각이, 패키지 · 글을 짓는 일은 이 손이 든다
$PLAIN_BUILD = Join-Path $PSScriptRoot 'plain_build.py'
# 짓는 손이 읽을 글을 함께 짓게 하는 인자 · 쪽 고름의 쪽 번호를 대는 인자
$PLAIN_TEXT_ARG = '--text'
$PLAIN_PAGES_ARG = '--pages'
# 표 고름의 표 번호 · 워드가 센 겉 표마다의 쪽을 대는 인자, 짓지 않고 놓인 평문 .docx 에서 고른 표의 글만 짓는 갈래
$PLAIN_TABLES_ARG = '--tables'
$PLAIN_TABLE_PAGES_ARG = '--table-pages'
$PLAIN_TABLES_KIND = 'tables'
# 놓인 평문에서 표를 받는 판이 표의 쪽을 이을 앞서 지은 읽을 글을 대는 인자
$PLAIN_PAGES_FROM_ARG = '--pages-from'
# 평문 파일을 짓는 임시 자리 이름에 다는 무작위 표의 길이 — 같은 이름의 파일이 한 초 안에 겹쳐도 자리가 안 겹친다
$PLAIN_BUILD_MARK_CHARS = 8
# 짓는 손에 넘기는 일감 파일의 꼬리 — 큰 글을 관으로 넘기면 PowerShell 5.1 의 $OutputEncoding(기본 ASCII)이 한글을 깬다
$PLAIN_WORK_EXT = '.work'
# 덱을 장째 복사한 클립보드의 발표 패키지 형식 · 그 형식이 올라오기를 기다리는 한도와 틈(ms)
$PPT_SLIDES_FORMAT = 'PowerPoint 14.0 Slides Package'
$PPT_CLIP_WAIT_MS = 10000  # 덱을 벗길 때 복사한 장이 클립보드에 오르기를 기다리는 한도(ms)
$PPT_CLIP_POLL_MS = 200
# zip 패키지(pptx · docx · xlsx)의 머리 글자 — 받은 발표 패키지가 패키지인가
$ZIP_HEAD = 'PK'
# 발표 패키지 안의 장 파트 이름 꼴 — 장 수를 덱의 장 수와 맞춰, 그 사이 다른 복사가 끼어든 판을 거른다. 클립보드 패키지의 본 폴더는
# ppt/ 가 아니라 clipboard/ 다(파트 자리는 패키지 관계가 정한다) — 폴더 이름에 기대지 않는다
$PPT_SLIDE_PART = '(^|/)slides/slide\d+\.xml$'
# Sheet.Visible → 평문 파일의 시트 숨김 — 값은 office-values.ps1 의 시트 상태 셋(이 파일보다 먼저 실린다)
$XL_SHEET_STATE = @{ $XL_SHEET_VISIBLE = 'visible'; $XL_SHEET_HIDDEN = 'hidden'; $XL_SHEET_VERY_HIDDEN = 'veryHidden' }
# 벗기기의 말 — 부른 줄 · 목차 글 · 실패 줄({0} 짓는 손이 낸 끝 줄 · 까닭)
$PLAIN_DROPPED_NEXT = '그림은 capture_pages.ps1 로 원본에서'
$PLAIN_CLIP_CLEARED = '클립보드를 비웠다'
$PLAIN_BUILD_FAILED = '평문 파일 · 그 글을 못 지었다 — {0}'
$PLAIN_NO_PYTHON = '평문 파일을 못 지었다 — python 을 못 찾았다(설치기가 까는 파이썬과 openpyxl · pandoc 이 있어야 짓는다)'
$PLAIN_CLIP_EMPTY = '클립보드에 발표 패키지({0})가 안 올라왔다 — 덱을 장째 복사하지 못했다'
$PLAIN_CLIP_MIXED = '클립보드의 발표 패키지가 이 덱이 아니다(장 {0} · 덱 {1}) — 그 사이 다른 복사가 끼어들었다. 다시 부른다'

# 평문 파일을 짓는 임시 자리의 하위 폴더 — 남기지 않는 판(-NoKeep)에 -OutDir 도 없으면 그 자리가 곧 놓인 자리다
$PLAIN_TEMP_SUB = 'drm-read'

# ── 스캔본 쪽 판독 — 바탕의 Acrobat 쪽 받기(acrobat-pages.ps1 — 제 값은 그 머리)로 받은 쪽을 Windows 내장 판독기로 읽는다(read-scan.ps1 · ocr-image.ps1) ──
# 손의 이름 — 읽는 입구가 갈래를 가르고 머리 줄에 대는 앱 이름이다
$SCAN_APP = 'Acrobat'
# 판독기 — 언어 · 남기지 않는 판의 임시 하위 폴더
$OCR_LANG = 'ko'
$OCR_WAIT_MS = 60000  # 그림 한 장의 판독을 기다리는 한도(ms)
$SCAN_TEMP_SUB = 'drm-scan'
# 판독 부름의 고름 글 꼬리 — 같은 쪽의 워드 읽기와 재료가 안 섞인다
$PICK_OCR = 'ocr'
# 말
$SCAN_NOTE = ('판독 글이다 — Acrobat 창에 그린 쪽을 Windows 내장 판독기로 읽었다. 닮은 글자 · 고유명사 · 가운뎃점이 틀리고 표는 행이 ' +
              '아니라 열 차례로 올 수 있다 — 수치 · 고유명사 · 표는 쪽 그림과 대조한다')
$SCAN_SHOT_LINE = '(쪽 그림 {0})'
# 받다 난 경고(쪽 일부만 받혔다 · 한 색이다)를 그 쪽 글에 싣는 줄 — 화면의 경고는 글만 받는 쪽 · 놓인 글로 답하는 부름에 안 간다
$SCAN_NOTE_LINE = '(⚠ {0})'
$SCAN_SHOTS_LINE = '쪽 그림 — {0} ({1})'
$SCAN_NO_OCR = '이 PC 의 Windows 판독기에 한국어({0})가 없다 — 있는 언어: {1}. 설정 → 시간 및 언어 → 언어에서 한국어를 더하면 선다'
$SCAN_NEEDS_PAGES = '-Ocr 은 고른 쪽만 판독한다 — -Pages "<쪽>,<쪽>" 와 함께 준다(무엇이 든지 몰라 다 판독하는 길은 없다 — 쪽은 사람에게 묻는다)'
$SCAN_WITH_OTHER = '-Ocr 은 -Pages 말고 다른 고름(-Sheets · -Range · -Slides · -Tables · -MaxCells) · -Outline · -Plain 과 함께 주지 않는다'
$SCAN_NOT_PDF = '-Ocr 은 PDF 만 받는다 — 이 파일은 {0} 다'
