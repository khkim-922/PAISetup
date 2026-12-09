<#
    drm-office-read 의 값 자리 — 부품이 함께 쓰는 값 · 오피스 열거 값 · 말을 한 자리에 둔다. 계산 아닌 값이고 바깥에 안 닿는다.
    확장자 표는 바탕(office-base.ps1)이 여기 적힌 값 파일 이름으로 싣는다. 싣개 office-read.ps1 이 맨 먼저 싣는다.
#>

# ── 남긴 글자의 자리 · 꼴 — 남기고 찾는 규칙은 office-keep.ps1 이 든다 ──────────────────────
# .md 다 — Fasoo 는 .txt · .csv 는 감싸고 .md · .json 은 평문으로 둔다
$KEPT_TEXT_DIR_ENV = 'DRM_READ_TEXT_DIR'
# 설치기가 심는 사용자 데이터 뿌리와 그 아래 이 스킬의 폴더 — 규칙의 원본은 스킬 ep-login 의 scripts/data_root.py 다
$DATA_ROOT_ENV = 'PAISETUP_DATA_ROOT'
$KEPT_TEXT_DATA_ROOT_DIR = 'drm-office-read'
$KEPT_PRINT_CHARS = 12                 # 지문 — SHA-256 의 앞 몇 자
# 남긴 글의 꼴의 판($KEPT_TEXT_FORMAT) · 글 파일의 확장자($KEPT_TEXT_EXT) · 머리와 글자를 가르는 줄($KEPT_SPLIT)은 바탕(office-base.ps1)이
# answer.json 에서 싣는다 — 문서함 손과 함께 쓴다

# ── 문서 자리 — 남긴 글자 곁의 폴더 「파일 이름.지문」에 구조 한 장 · 고른 글 · 평문 파일 · 그림을 둔다 ──────────────────
# 재료 이름의 머리 — 구조 한 장 「outline.md」 · 고른 글 「read.<고름>.md」. 온 판 글은 폴더 곁의 「파일 이름.지문.md」 그대로다. 무엇이
# 놓였나는 이 이름들로 폴더를 보고 센다
$PLACE_OUTLINE = 'outline'
$PLACE_READ = 'read'
# 평문 파일 「plain.<고름>.<평문 확장자>」 — 같은 고름의 벗긴 파일이라 읽을 글의 부름 · 벗기기(-Plain)가 같은 이름에 놓는다. 벗기기는 그
# 부름의 목차 글 「plain.<고름>.md」 도 곁에 둔다. 쪽 고름이면 쪽마다 「.p<쪽>」 꼬리($PLAIN_PAGE_TAG — 바탕이 answer.json 에서 싣는다)가
# 확장자 앞에 붙는다
$PLACE_PLAIN = 'plain'
# 고름 열쇠 — 고름이 없는 부름의 낱말 · 파일 이름에 싣는 고름 글의 한도 · 뒤에 붙이는 고름 글 지문(SHA-256)의 앞 몇 자. 지문이 고름
# 글 그대로를 재므로, 파일 이름에 못 드는 글자를 바꿔 적거나 잘라도 다른 고름이 같은 이름으로 서지 않는다
$PICK_KEY_ALL = 'all'
$PICK_KEY_CHARS = 60
$PICK_KEY_PRINT_CHARS = 8
# 평문 파일을 짓는 임시 자리의 하위 폴더 — 남기지 않는 판(-NoKeep)에 -OutDir 도 없으면 그 자리가 곧 놓인 자리다
$PLAIN_TEMP_SUB = 'drm-read'

# 줄이는 손에 한 번에 넘기는 그림 이름 글자 수의 한도 — 명령 줄 하나는 cmd 를 거치면 8,191 자까지다(python 이 .cmd · .bat 껍데기로
# 깔린 PC 가 그렇다 · 바로 뜨는 exe 는 32,767 자). 줄이는 손의 경로와 인자 몫을 남긴 값이고, 그림이 많아 넘으면 묶음을 나눠 부른다
$SHRINK_ARGS_MAX_CHARS = 6000
# 그림 줄이기의 경고 — 줄이는 손이 없다 · 앞서 남은 WebP 를 못 지웠다({0} 까닭 · {1} 그 WebP) · 줄이는 손을 못 띄웠다({0} 까닭) ·
# 진 그림이 있다({0} 그 수). 못 줄인 그림은 PNG 로 나간다
# 줄이는 손의 홈 자리(씨앗) — 찾는 자리이자 못 찾았을 때 대는 자리다
$SHRINK_HOME_SEED = '.claude/seeds/check/_check/_shrink.py'
$SHRINK_MISSING = '줄이는 부품을 못 찾았다 — 원본 치수 그대로 낸다 (~/{0})'
$SHRINK_STALE_LEFT = '앞서 남은 그림을 못 지워 줄이지 않는다({0}) — {1}'
$SHRINK_LAUNCH_FAILED = '줄이는 손을 못 띄웠다: {0}'
$SHRINK_LOST = '그림 {0} 장의 줄이기가 졌다 — 원본 치수 그대로 낸다. 위 오류를 본다 (흔한 까닭은 PIL 이 없는 것: python -m pip install pillow)'

# ── 문서함(ECM) 에이전트가 받은 파일 — 등급 문을 지난 길에서만 연다 ─────────────────────────────────────────────
# 이 스킬은 문서의 보안등급을 몰라, 받는 자리 밑의 파일은 부르는 쪽이 -EcmGated 를 줄 때만 연다(읽는 손 · 뜨는 손이 앱을 띄우기 전에
# 가린다). 그 깃발은 스킬 company-ecm 의 손이 등급 문을 지난 답에서만 이르고, 제 읽기에서 read-drm.ps1 을 부를 때도 준다. 받는 자리는
# 환경변수, 없으면 곁의 값 파일 places.json 의 ecm_docs_root 다 — 그 손과 DRM 길잡이 훅도 같은 파일을 읽는다. 값 파일이 이 스킬 안에
# 있어 company-ecm 이 안 깔린 홈(그 손을 안 고른 도구 홈)에서도 문이 같은 자리에 선다
$ECM_DOCS_ROOT_ENV = 'ECM_DOCS_ROOT'
$ECM_PLACES = Join-Path $PSScriptRoot 'places.json'
$ECM_PLACES_KEY = 'ecm_docs_root'
$ECM_PLACES_BROKEN = ('문서함(ECM) 받는 자리를 못 읽었다 — 이 스킬의 값 파일 {0} 이 깨졌다({1}). 받은 파일인지 모르니 열지 않는다. ' +
                      '다음: 설치를 다시 돌린다')
$ECM_REFUSAL = ('문서함(ECM) 에이전트가 받은 파일이다 — 이 스킬은 문서의 보안등급을 몰라 열지 않는다. 다음: 스킬 company-ecm 의 ' +
                'read <문서 열쇠> 로 받는다(기밀 · 핵심기술이면 그 손이 사람에게 묻게 멈추고, 표 · 그림을 뜰 길은 그 손의 답이 든다)')

# 어느 확장자를 어느 앱이 드나 — 곁의 값 파일 handler.json 의 handler 가 든다. 다른 스킬과 DRM 길잡이 훅이 같은 값을 읽어 받는 꼴을
# 가리므로 표는 그 파일 한 자리다(내주는 것은 scripts/handout.py). PDF 는 워드가 든다 — Acrobat COM 은 Acrobat 이 깔린 PC 에만 있다.
# 싣는 것은 바탕(office-base.ps1)이다 — 값 파일을 못 읽거나 표가 비면 그 자리에서 던진다(표 없이는 어느 파일도 못 읽는다)
$HANDLER_FILE = Join-Path $PSScriptRoot 'handler.json'
$HANDLER_KEY = 'handler'
# 답의 꼴 — 곁의 값 파일 answer.json 이 든다: 받는 확장자가 아닌 파일의 실패 줄 머리 · 앱마다 벗긴 평문 파일의 확장자 · 판독 쪽 그림 이름 ·
# 글 맨 위 목차 표의 머리. 다른 스킬(company-ecm)이 같은 파일에서 읽어 이 손의 답을 가르므로 그 파일 한 자리다. 싣는 것은 바탕(office-base.ps1)이다
$ANSWER_FILE = Join-Path $PSScriptRoot 'answer.json'
$PROCESS_OF = @{ 'Word' = 'WINWORD'; 'Excel' = 'EXCEL'; 'PPT' = 'POWERPNT' }
# ── 입히기 — 평문 파일을 열린 문서에 입히는 손(change_doc.ps1) ─────────────────────────────────────────
# 종료 값 · 창 상태 낱말 · 입힐 꼴(확장자 → 앱)은 곁의 값 파일 putback.json 이 든다 — 스킬 company-ecm 이 같은 파일에서 읽어 손의 답을
# 가르므로 그 파일 한 자리다(내주는 것은 scripts/handout.py). 싣는 것은 입히는 손이다
$PUTBACK_FILE = Join-Path $PSScriptRoot 'putback.json'
# 바꿀 것마다 받는 앱 — 시트 갈아 끼우기는 엑셀만이다
$PUT_BACK_OP_APPS = [ordered]@{ 'replace' = @('Word', 'Excel', 'PPT'); 'insert' = @('Word', 'Excel', 'PPT')
                                'rebuild' = @('Word', 'Excel', 'PPT'); 'sheets' = @('Excel') }
# 평문 파일을 받는 바꿀 것마다의 말 — (파일 앞, 받는 꼴의 끝)
$PUT_BACK_FILE_WORD = [ordered]@{ 'insert' = @('넣을', '넣는다'); 'rebuild' = @('갈아 끼울', '받는다'); 'sheets' = @('시트를 갈아 끼울', '받는다') }
$PIECE_SPACE = '[ \t 　]+'         # 조각 안의 빈칸 한 무리 — 화면에 보이는 빈칸의 수 · 꼴이 달라도 맞춘다(줄은 안 건넌다)
$PIECE_LINE_BREAK = '[\r\n\v]'      # 조각은 한 문단 · 한 칸 안이다 — 줄바꿈이 든 조각은 받지 않는다
$WORD_FIND_MAX = 255                # 워드 찾기가 받는 글자 수 — 조각이 길면 워드가 못 찾는다
# 엑셀 칸 · 파워포인트 글 상자 하나에 조각 둘 — {0} · {1} 조각, {2} 자리
$PIECES_SHARE_SPOT = '조각 「{0}」 와 「{1}」 가 한 자리({2})에 든다 — 한 칸 · 한 글 상자에는 한 부름에 조각 하나씩 준다(앞 조각을 입힌 뒤 다시 부른다)'
# 문서함(ECM) 에이전트가 받은 파일을 -Open 으로 주면 — 그 파일은 잠금 · 올리기를 company-ecm 이 든다
$PUT_BACK_ECM_REFUSAL = ('문서함(ECM) 에이전트가 받은 파일이다 — 이 손이 직접 열어 고치면 잠금 · 올리기 · 등급 문을 비켜 간다. ' +
                         '다음: 스킬 company-ecm 의 edit · change 로 고쳐 올린다')
$MSO_TRUE = -1
$MSO_FALSE = 0
$WD_FIND_STOP = 0
$WD_COLLAPSE_END = 0
$WD_NO_PROTECTION = -1
$STORY_WORD = @{ 1 = '본문'; 2 = '각주'; 3 = '미주'; 4 = '메모'; 5 = '글상자'; 6 = '머리글'; 7 = '머리글'; 8 = '바닥글'; 9 = '바닥글';
                 10 = '머리글'; 11 = '바닥글' }
$XL_FORMULAS = -4123               # 엑셀 찾기 — 수식 글에서
$XL_PART = 2                       # 엑셀 찾기 — 칸 글의 일부
$XL_LINK_EXCEL = 1                 # 엑셀 연결 갈래 — 통합 문서
$XL_NO_LINK_UPDATE = 0             # 엑셀 열기 — 바깥 연결을 새로 고치지 않는다
$XL_DATABASE = 1                   # 피벗 캐시 갈래 — 워크시트 범위
$XL_SHEET_HIDDEN = 0               # 비켜 둔 옛 시트는 창에 안 보이게
$OLD_SHEET = '~put-old-'           # 걷을 옛 시트가 비켜 서는 이름 — 새 파일의 시트 이름과 안 부딪친다
$RUN_MARK_LENGTH = 6               # 비킨 이름에 붙이는 판 표의 길이 — 시트 이름 한도(31 자) 안에 든다
$SOURCE_COPY_PREFIX = 'put-source-'    # 새 통합 문서를 여는 임시 사본의 이름 머리
# 피벗 원본 글(R1C1) — 「시트!R1C1:R9C2」 · 「'시트 이름'!R1C1:R9C2」, 열 통째면 「시트!C1:C3」. 이름 · 표 · 바깥 자료는 안 맞는다
$PIVOT_SOURCE = "^(?:'((?:[^']|'')+)'|([^'!\[\]]+))!(?:R(\d+)C(\d+):R(\d+)C(\d+)|C(\d+):C(\d+))$"

# 앱마다의 COM 이름 — 띄우기(Start-OfficeComApp)와 떠 있는 앱 찾기(Get-RunningOfficeApps)가 함께 쓴다
$OFFICE_COM_NAME = @{ 'Word' = 'Word.Application'; 'Excel' = 'Excel.Application'; 'PPT' = 'PowerPoint.Application' }
# 앱의 맨 위 창 class → 그 안의 문서 칸 창 class. 문서 칸에서 받는 개체가 그 앱의 창 개체다(.Application 이 앱)
$OFFICE_WINDOW_CLASS = @{ 'Word' = @('OpusApp', '_WwG'); 'Excel' = @('XLMAIN', 'EXCEL7'); 'PPT' = @('PPTFrameClass', 'mdiClass') }
# 열린 문서를 시한 안에 다시 찾는 틈(ms) — 받은 파일을 띄우는 앱이 아직 문서 목록을 못 세운 동안
$OFFICE_FIND_POLL_MS = 500
# 앱이 파일을 못 열었다는 예외의 표지(Exception.Data 열쇠) — 읽기 전용 열기가 달고 글자 입구가 실패 줄의 다음 걸음을 고른다
$OPEN_FAILED_KEY = 'DrmRead.OpenFailed'
# 띄운 워드 · 엑셀에 거는 값 — msoAutomationSecurityForceDisable. 자동화로 띄운 앱은 매크로를 다 켜는 것이 기본이라, 안 걸면 여는
# 순간 도는 매크로(AutoOpen · Workbook_Open)가 사람 확인 없이 돈다
$MSO_AUTOMATION_FORCE_DISABLE = 3
$INV = [Globalization.CultureInfo]::InvariantCulture
# 엑셀의 Value2 는 오류 칸(#N/A 등)을 음수 정수로 준다 — 그대로 적으면 -2146826246 이 진짜 값처럼 보인다
$XL_ERROR_TEXT = @{ -2146826288 = '#NULL!'; -2146826281 = '#DIV/0!'; -2146826273 = '#VALUE!'; -2146826265 = '#REF!'
                    -2146826259 = '#NAME?'; -2146826252 = '#NUM!'; -2146826246 = '#N/A' }
# 묶음 안 묶음을 어디까지 펴나 — 그 아래는 도형 하나로 센다
$PPT_GROUP_DEPTH_MAX = 20
# 엑셀 — 읽을 글의 한 부름이 벗기는 칸 수의 기본 한도. 칸을 받고 짓고 글로 바꾸는 값이 칸 수에 비례해, 이 수가 한 부름의 길이를
# 정한다(부르는 손의 시한 안에 끝나는 크기). 넘친 시트는 앞 행만 벗겨 읽고 목차가 그렇다고 이른다
$XL_READ_CELLS_MAX = 200000
# 칸 한도 없음 — -MaxCells 0 과 같은 값. 벗기기(-Plain)는 늘 이것으로 벗긴다(앞만 실은 평문 파일은 통째로 읽혀 합이 조용히 틀린다)
$XL_CELLS_NO_LIMIT = 0
# 넘친 시트도 적어도 이만큼의 앞 행은 읽는다 — 머리 줄과 자료의 꼴을 보고 무엇을 고를지 정하게
$XL_PEEK_ROWS = 20
# Range.Value 의 인자(xlRangeValueXMLSpreadsheet) — 범위의 XML 스프레드시트 덩이. 칸마다 저장된 서식 코드 · 병합 · 숨김이 든다(한 번의
# 물음). Range.NumberFormat 은 한국어 엑셀에서 저장된 코드가 아니라 화면 꼴(「G/표준」 · 「[빨강]」)을 준다. 덩이가 내장 서식을 이름으로
# 적는 것은 짓는 손(plain_build.py)이 곁의 값 파일 xl_formats.json 으로 코드로 바꾼다
$XL_RANGE_VALUE_XMLSS = 11
# 구조 한 장(-Outline)에 칸 시트마다 싣는 앞 행 수 — 제목 줄 · 빈 줄 · 머리 줄 뒤에 자료 몇 줄이 보여 머리 줄이 어디고 자료인가
# 양식인가를 가를 만큼이다. 시트 크기와 무관한 작은 값이라 시트가 많은 통합문서에서도 구조 한 장이 대화에 실을 크기로 남는다
$XL_OUTLINE_ROWS = 8
# 워드 — 목차에 드는 머리말의 깊이(개요 수준 1 ~ 이 값). 그보다 깊은 머리말은 본문으로 읽힌다
$WORD_HEAD_DEPTH = 3
# 목차 한 줄에 싣는 머리말의 글자 수
$WORD_HEAD_CHARS = 60
# Range.Information · GoTo 의 인자 — 그 자리의 쪽 번호(wdActiveEndPageNumber) · 쪽으로 가기(wdGoToPage · wdGoToAbsolute) · 쪽 수(wdStatisticPages)
$WD_PAGE_NUMBER = 3
$WD_GOTO_PAGE = 1
$WD_GOTO_ABSOLUTE = 1
$WD_STAT_PAGES = 2
# 읽을 글의 쪽 · 장 머리 — 본문 조각은 다 이 머리로 시작한다(엑셀 · 워드 본문을 짓는 plain_text.py 도 같은 머리다)
$PART_HEAD = '### '
# PDF 의 쪽 번호에 붙이는 말 — PDF 는 워드가 변환해 연다. 쪽은 그 변환본의 쪽이라 PDF 자신의 쪽 번호와 어긋날 수 있다
$PDF_PAGES_NOTE = '쪽은 워드가 PDF 를 변환한 판의 쪽이다 — PDF 자신의 쪽 번호와 어긋날 수 있어, 쪽 번호로 답하기 전에 그 쪽의 글로 맞춰 본다'
$PDF_PAGES_TAG = '(워드 변환 쪽)'
# Sheet.Visible 의 「보임」(xlSheetVisible) — 그 밖(0 숨김 · 2 아주 숨김)이면 숨은 시트다. 숨은 시트는 그 위 도형도 숨은 것이다
$XL_SHEET_VISIBLE = -1
# 파워포인트 글의 도형 꼬리표 — 읽는 모델이 나란한 칸의 머리말과 값을 같은 「왼」끼리 짝짓는 근거다.
# 만든 차례(z)대로 내면 머리말 바로 뒤에 다른 칸의 값이 서고 모델은 그것을 그 머리말의 값으로 읽는다
$PPT_SEAT_LEGEND = '(도형 앞 [위 · 왼] 은 그 도형이 장 안에 놓인 자리다 — 포인트, 왼쪽 위가 0)'
$PPT_SEAT_TAG = '[위 {0:0} · 왼 {1:0}]'
# 파워포인트 글의 문단 끝(CR)과 문단 안 줄 나눔(VT) — 꼬리표 줄 안에 남으면 읽는 도구마다 줄이 붙거나 끊긴다
$PPT_BREAKS = @([string][char]13, [string][char]11)
$CELL_BREAK = '<br>'
# 표 칸 두 개가 같은 합친 칸인지 가르는 자리 상자의 허용 차(pt) — 다른 칸은 칸 크기만큼 어긋난다
$PPT_CELL_SAME_PT = 0.5
# 대체 제목을 고를 때 두 글 도형의 위가 같다고 보는 허용 차(pt) — 같으면 왼쪽 것을 고른다
$PPT_TITLE_SAME_PT = 0.5
# 노트 쪽 본문 자리의 꼴(ppPlaceholderBody) · 노트 줄의 머리
$PPT_NOTES_BODY = 2
# 대체 제목에서 뺄 자리표시자(ppPlaceholderSlideNumber · Footer · Date)
$PPT_NOT_TITLE = @(13, 15, 16)
# Shape.Type 의 묶음(msoGroup)과 자리표시자(msoPlaceholder) — 자리표시자가 든 것은 PlaceholderFormat.ContainedType 이 같은 값으로 이른다
$MSO_GROUP = 6
$MSO_PLACEHOLDER = 14
$PPT_NOTES_TAG = '[노트]'
# 표 칸을 읽다 진 자리 — 그 위 행까지만 글에 들고 표는 글 밖에 센다. {0} 행 · {1} 열 · {2} 앱의 까닭
$PPT_CELL_NULL = '파워포인트가 표 · 칸 글을 빈 값으로 줬다'
$PPT_TABLE_CUT ='(표를 끝까지 못 읽었다 — {0} 행 {1} 열에서 졌다: {2}. 그 위 행까지만 실었다 — 나머지는 capture_slides.ps1 로 그 장을 본다)'
$PROTECTED_VIEWS_UNSEEN = '보호된 보기 창 — 못 셌다'   # 남은 사람 문서의 이름들에 다는 줄(Get-PersonDocumentNames)
# 읽기 손이 던지는 말 — 고른 쪽 · 장이 범위 밖({0} 단위 낱말 · {1} 범위 밖 번호 · {2} 수) · 고른 시트가 없다({0} 없는 이름 · {1} 있는 이름)
$PICK_OUTSIDE = '그런 {0}이 없다: {1} — {0}은 1 ~ {2}'
$XL_NO_SUCH_SHEET = '그런 시트가 없다: {0} — 있는 시트: {1}'
# 시트 안 범위 고름(-Range)의 말 — {0} 준 고름 하나 · {1} 그 시트의 자료 범위(목차의 범위)
$RANGE_NO_SHEET = '-Range 는 「시트!A1 주소」 꼴로 준다(여럿은 / 로 잇는다) — 시트 이름 뒤의 ! 가 없다: {0}'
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
# 클립보드 한 판(Invoke-ClipboardPass)이 처음 비우기에서 진 말 — 다른 프로그램이 클립보드를 쥐고 있다
$CLIP_CLEAR_FAILED = '클립보드를 못 비웠다 — 다른 프로그램이 쥐고 있다. 잠시 뒤 다시 부른다'
# 덱을 장째 복사한 클립보드의 발표 패키지 형식 · 그 형식이 올라오기를 기다리는 한도와 틈(ms)
$PPT_SLIDES_FORMAT = 'PowerPoint 14.0 Slides Package'
$PPT_CLIP_WAIT_MS = 10000
$PPT_CLIP_POLL_MS = 200
# zip 패키지(pptx · docx · xlsx)의 머리 글자 — 받은 발표 패키지가 패키지인가
$ZIP_HEAD = 'PK'
# 발표 패키지 안의 장 파트 이름 꼴 — 장 수를 덱의 장 수와 맞춰, 그 사이 다른 복사가 끼어든 판을 거른다. 클립보드 패키지의 본 폴더는
# ppt/ 가 아니라 clipboard/ 다(파트 자리는 패키지 관계가 정한다) — 폴더 이름에 기대지 않는다
$PPT_SLIDE_PART = '(^|/)slides/slide\d+\.xml$'
# 워드가 문서를 못 알아보고 글자 파일로 주워 담았을 때의 SaveFormat(wdFormatText · TextLineBreaks · DOSText · DOSTextLineBreaks · EncodedText)
# — 오류 없이 바이트를 글자로 편다(감긴 봉투 · 변환 못 한 PDF). 막는 쪽을 글자 꼴 목록으로 둔다 — 문서 꼴을 허용 목록으로 두면 못 잰
# 꼴(PDF 변환본 따위)이 통째로 막힌다
$WD_TEXTISH_FORMATS = @(2, 3, 4, 5, 7)
# Sheet.Visible → 평문 파일의 시트 숨김(xlSheetVisible · xlSheetHidden · xlSheetVeryHidden)
$XL_SHEET_STATE = @{ -1 = 'visible'; 0 = 'hidden'; 2 = 'veryHidden' }
# 벗기기의 말 — 부른 줄 · 목차 글 · 실패 줄({0} 짓는 손이 낸 끝 줄 · 까닭)
$PLAIN_DROPPED_NEXT = '그림은 capture_pages.ps1 로 원본에서'
$PLAIN_CLIP_CLEARED = '클립보드를 비웠다'
$PLAIN_BUILD_FAILED = '평문 파일 · 그 글을 못 지었다 — {0}'
$PLAIN_NO_PYTHON = '평문 파일을 못 지었다 — python 을 못 찾았다(설치기가 까는 파이썬과 openpyxl · pandoc 이 있어야 짓는다)'
$PLAIN_CLIP_EMPTY = '클립보드에 발표 패키지({0})가 안 올라왔다 — 덱을 장째 복사하지 못했다'
$PLAIN_CLIP_MIXED = '클립보드의 발표 패키지가 이 덱이 아니다(장 {0} · 덱 {1}) — 그 사이 다른 복사가 끼어들었다. 다시 부른다'

# ── 멈춤 지킴 — 워드가 파일에서 멈추면 끊는다(Invoke-WithStallGuard) ─────────────────────────────────────────
# 정해 둔 시한이 아니라 「나아가나」로 끊는다 — 큰 스캔본의 정상 변환은 몇 분이 들고, 멈춘 변환은 CPU 가 서 있다. 이 판이 띄운 앱 ·
# 그 판에 새로 뜬 PDF 변환 엔진 · 부르는 스레드의 CPU 시간을 합해, $OFFICE_STALL_SEC 동안 $OFFICE_STALL_MIN_CPU_MS 도 안 늘면 끊는다.
# 감긴 파일을 Fasoo 가 푸는 동안 앱이 쉬는 틈보다 넉넉히 길다(references/SOURCES.md 「회사에서 잰 것 — 벗기기 · 걷기」)
$OFFICE_STALL_SEC = 60
$OFFICE_STALL_MIN_CPU_MS = 1000
$OFFICE_STALL_POLL_MS = 1000
# 워드의 PDF 변환 엔진 — COM 이 따로 띄워 이 판의 Job 에 저절로 안 든다. 끊긴 워드 뒤에 남아 그 PDF 를 쥔다
$PDF_ENGINE_PROCESS = 'PDFREFLOW'
# 멈춰 끊었다는 예외의 표지(Exception.Data 열쇠) · 그 말({0} 초)
$STALL_KEY = 'DrmRead.Stalled'
$STALL_CUT = '앱이 {0} 초 동안 나아가지 않아(CPU 시간이 안 늘었다) 끊었다'
# 감시가 오류로 끝나 멈춤 지킴이 빠진 채 읽었다는 줄({0} 감시의 오류) — 읽기는 그대로 돌려주고 오류 줄로만 알린다
$STALL_WATCH_FAILED = '멈춤 지킴이 빠졌다 — 감시가 오류로 끝나 이 읽기는 멈춰도 안 끊겼다: {0}'
# 앱이 끝나 COM 이 끊긴 꼴(RPC_S_SERVER_UNAVAILABLE · RPC_S_CALL_FAILED · RPC_E_DISCONNECTED) — 표지 없이 이것이면 「앱이 끝났다」다
$RPC_GONE_HRESULTS = @(-2147023174, -2147023170, -2147417848)
# 오피스가 죽으며 남기는 복구 기록의 열쇠(앱마다 Resiliency 아래) — 문서 복구와, 다음 열기를 「그래도 여시겠습니까」 창에 묶는 시작 항목
$OFFICE_RECOVERY_KEYS = @('DocumentRecovery', 'StartupItems')

# Quit 한 앱이 스스로 끝나기를 기다리는 한도와 그 사이 다시 보는 틈(ms) — 한도를 넘겨 남은 프로세스만 강제로 끝낸다
$OFFICE_EXIT_WAIT_MS = 800
$OFFICE_EXIT_POLL_MS = 100
# Job 을 못 지었거나 끝내기 규칙을 못 걸었을 때의 경고 — 그때는 PID 로만 쫓는다
$JOB_CREATE_FAILED = 'Job 을 못 만들었다 — 끊기면 띄운 오피스가 남을 수 있다'
$JOB_KILL_FAILED = 'Job 에 끝내기 규칙을 못 걸었다 — 끊기면 띄운 오피스가 남을 수 있다'
# 남긴 그림의 꼴 — 줄인 WebP 만 남긴 것으로 친다(PNG 로 남은 그림은 줄이기가 졌다 — 다시 떠서 한 번 더 줄여 본다)
$KEPT_SHOT_EXT = '.webp'
# 남기지 않는 판에 그림을 놓을 임시 자리의 하위 폴더 — 쪽 · 표 · 엑셀 그림(capture_pages) · 덱의 장(capture_slides)
$SHOT_TEMP_PAGES = 'drm-pages'
$SHOT_TEMP_SLIDES = 'drm-slides'
# 띄우기 앞뒤의 새 프로세스가 여럿인데 앱의 창 손잡이를 못 물어 어느 것이 이 판의 것인지 못 가렸을 때의 경고 — {0} 은 앱 이름
$OFFICE_SPAWN_UNSURE = '{0} 를 띄우는 사이 같은 앱이 더 떴다 — 어느 것이 이 판의 것인지 못 가려 Job 에 안 넣는다(끊기면 띄운 앱이 남을 수 있다)'

# ── 스캔본 쪽 판독 — Acrobat(Reader) 창에 그린 쪽을 받아 Windows 내장 판독기로 글을 받는다(read-scan.ps1 · ocr-image.ps1) ──────────
# 손의 이름 — 읽는 입구가 갈래를 가르고 머리 줄에 대는 앱 이름이다
$SCAN_APP = 'Acrobat'
# 리더 실행 파일 — App Paths 의 이름(차례대로), Program Files 아래 찾을 폴더
$ACROBAT_EXE_NAMES = @('AcroRd32.exe', 'Acrobat.exe')
$ACROBAT_PROGRAM_DIR = 'Adobe'
# 이 판이 띄운 Acrobat 의 프로세스 나무로 셀 이름 — 띄운 프로세스와 그 자손 가운데 이 이름만 끝낸다
$ACROBAT_PROCESS_NAMES = @('AcroRd32', 'Acrobat', 'AcroCEF', 'RdrCEF', 'AdobeCollabSync')
# 창 — 문서 틀 창의 클래스 · 문서 칸(쪽을 그리는 칸)의 이름 · 쪽 칸과 확대 칸의 클래스(Win32 편집 칸 — 바꿀 때마다 Acrobat 이 새로 짓는다)
$ACROBAT_FRAME_CLASS = 'AcrobatSDIWindow'
$ACROBAT_PAGE_VIEW = 'AVPageView'
$ACROBAT_EDIT_CLASS = 'Edit'
# 알림 창의 클래스 — 없는 쪽을 열라 하면 Acrobat 이 이 창으로 알린다
$DIALOG_CLASS = '#32770'
# 열기 인자 — /n 은 사람이 연 Acrobat 에 붙지 않고 따로 뜬 판, /A 의 page · zoom 은 고른 쪽과 확대율(%)이다. view=Fit 은 따로 뜬 판에서 안 먹는다
$ACROBAT_OPEN_ARGS = '/n /A "{0}" "{1}"'
$ACROBAT_OPEN_PAGE = 'page={0}'
$ACROBAT_OPEN_PAGE_ZOOM = 'page={0}&zoom={1}'
# 기다림의 한도(초) — 감긴 큰 파일은 Fasoo 가 풀고 첫 쪽을 그리는 데 오래 걸린다. 쪽을 그리는 동안과 띄운 뒤 한 번 Acrobat 은 한동안 메시지를 안 받는다
$ACROBAT_OPEN_SEC = 180
$ACROBAT_BUSY_SEC = 120
$ACROBAT_SETTLE_SEC = 30
$ACROBAT_EXIT_SEC = 60
$ACROBAT_RESEND_SEC = 5
# 응답을 묻는 한 번의 한도 · 다시 보는 틈(ms)
$ACROBAT_PING_MS = 1000
$ACROBAT_POLL_MS = 400
# 쪽 칸에 넣은 값이 그대로 남아 있으면 받은 것으로 치기까지의 틈(ms) — 쪽 칸은 넣은 글과 받은 꼴이 같아, 이 틈 동안 Acrobat 이 칸을 새로
# 지으면(받았다) 그 새 칸으로 가른다
$ACROBAT_EDIT_GRACE_MS = 1500
# 그림이 멎었다고 보는 두 그림의 차(64x64 밝기 평균 차 · 0~255) — 스캔본 쪽(read-scan)과 슬라이드쇼 장(capture_slides)이 함께 쓴다
$SHOT_STILL_DIFF = 0.3
# PrintWindow — 창이 앞에 없어도 DWM 이 그린 그대로 받는 깃발 · 한 번의 한도(ms)
$PW_RENDERFULLCONTENT = 2
$ACROBAT_CAPTURE_MS = 120000
# 창 띄우기 · 보이기 — 앞에 안 띄우고 최소화로 청한다(앱이 따르는지는 앱 몫) · 최소화로 떴으면 앞에 안 띄우고 되살린다
$SW_SHOWMINNOACTIVE = 7
$SW_SHOWNOACTIVATE = 4
# 문서 칸에 보내는 키 — End 는 마지막 쪽으로 간다(쪽 수를 읽는 데 쓴다)
$VK_END = 0x23
# 확대율 — 재는 확대(차례로 써서 쪽이 통째로 든 첫 확대에서 쪽 크기를 픽셀로 잰다) · 쓸 수 있는 폭
$SCAN_PROBE_ZOOMS = @(50, 25)
$SCAN_ZOOM_MIN = 10
$SCAN_ZOOM_MAX = 400
# 쪽을 맞출 때 문서 칸 아래에 남기는 띠(96 dpi 기준 픽셀 · 화면 배율만큼 늘린다)와 둘레 여백 — 떠 있는 Acrobat 도구 막대가 문서 칸 아래를
# 덮는 판이 있어, 쪽 끝이 그 밑에 깔리면 끝 줄이 깨진다
$SCAN_BOTTOM_BAND_PX = 96
$SCAN_EDGE_PX = 16
# 쪽 자르기 — 바탕 줄로 볼 밝기 폭 · 바탕 색과 같다고 볼 차 · 종이처럼 흰 바탕은 바탕으로 안 친다(쪽 안 여백을 잘못 본 것이다)
$SCAN_BG_SPREAD = 6
$SCAN_BG_NEAR = 8
$SCAN_BG_MAX = 238
# 쪽이 통째인가 — 상태 막대의 쪽 크기 글(「210 x 297 밀리미터」)에서 읽은 세로/가로 비와 자른 쪽의 비가 이만큼 안에서 맞으면 통째다
$PAGE_SIZE_PATTERN = '([\d.,]+)\s*x\s*([\d.,]+)\s*\S+'
$SCAN_ASPECT_SLACK = 0.03
# 판독기 — 언어 · 남기지 않는 판의 임시 하위 폴더
$OCR_LANG = 'ko'
$OCR_WAIT_MS = 60000
$SCAN_TEMP_SUB = 'drm-scan'
# 판독 부름의 고름 글 꼬리 — 같은 쪽의 워드 읽기와 재료가 안 섞인다
$PICK_OCR = 'ocr'
# 말
$SCAN_NOTE = ('판독 글이다 — Acrobat 창에 그린 쪽을 Windows 내장 판독기로 읽었다. 닮은 글자 · 고유명사 · 가운뎃점이 틀리고 표는 행이 ' +
              '아니라 열 차례로 올 수 있다 — 수치 · 고유명사 · 표는 쪽 그림과 대조한다')
$SCAN_SHOT_LINE = '(쪽 그림 {0})'
$SCAN_SHOTS_LINE = '쪽 그림 — {0} ({1})'
$SCAN_NO_ACROBAT = 'Acrobat(Reader) 실행 파일을 못 찾았다 — 스캔본 판독은 Acrobat 창에 그린 쪽을 받는다. 찾아본 곳: {0}'
$SCAN_NO_OCR = '이 PC 의 Windows 판독기에 한국어({0})가 없다 — 있는 언어: {1}. 설정 → 시간 및 언어 → 언어에서 한국어를 더하면 선다'
$SCAN_NEEDS_PAGES = '-Ocr 은 고른 쪽만 판독한다 — -Pages "<쪽>,<쪽>" 와 함께 준다(무엇이 든지 몰라 다 판독하는 길은 없다 — 쪽은 사람에게 묻는다)'
$SCAN_WITH_OTHER = '-Ocr 은 -Pages 말고 다른 고름(-Sheets · -Range · -Slides · -Tables · -MaxCells) · -Outline · -Plain 과 함께 주지 않는다'
$SCAN_NOT_PDF = '-Ocr 은 PDF 만 받는다 — 이 파일은 {0} 다'
$SCAN_OPEN_TIMEOUT = 'Acrobat 문서 창이 {0} 초 안에 안 섰다{1}'
$SCAN_DIALOG = 'Acrobat 이 알림 창을 띄웠다(닫았다): {0} — 없는 쪽을 골랐으면 쪽 번호를 PDF 의 쪽 수 안에서 다시 고른다'
$SCAN_BUSY = 'Acrobat 창이 {0} 초 동안 응답하지 않는다'
$SCAN_NO_VIEW = 'Acrobat 창에 문서 칸({0})이 없다'
$SCAN_CAPTURE_FAILED = 'Acrobat 창을 그림으로 못 받았다: {0}'
$SCAN_ZOOM_MISSED = '확대 칸이 {0}% 에 안 섰다(지금 {1}) — Acrobat 이 확대 바꾸기를 안 받았다'
$SCAN_NO_PAGE_COUNT = '이 Acrobat 은 쪽 수를 못 읽는다(쪽 칸이 Win32 로 안 잡히는 새 화면) — -Pages "<쪽>,<쪽>" 로 쪽을 골라 부른다'
$SCAN_FIT_FAILED = '쪽 크기를 못 쟀다 — 확대 {0}% 어디서도 쪽이 문서 칸에 통째로 안 들었다(쪽 둘레의 바탕이 안 보인다)'
$SCAN_PAGE_MISSED = '쪽 칸이 {0} 에 안 섰다(지금 {1}) — 그 쪽이 없거나 Acrobat 이 쪽 옮기기를 안 받았다'
$SCAN_PAGE_PARTIAL = '쪽 {0} 은 쪽 일부만 받혔다 — 문서 칸이 쪽을 다 못 담았다. 판독 글에 빠진 줄이 있을 수 있어 쪽 그림을 본다'
$SCAN_BLANK_SHOT = '쪽 {0} 의 그림이 한 색이다 — 창이 화면 밖이거나 가려져 검게 받혔을 수 있다'
