<#
    drm-office-read 의 값 자리 — 둘 넘는 조각 · 단위가 함께 쓰는 값(오피스 열거 값 · 문서함 문 · 값 파일 이름)만 든다.
    계산 아닌 값이고 바깥에 안 닿는다. 한 쪽만 쓰는 값은 그 쪽의 값 자리가 든다 — 읽기 · 벗기기 · 판독은 read-values.ps1(싣개
    office-read.ps1 이 이 파일 다음에 싣는다), 남긴 자리 · 줄이기 · Acrobat 쪽 받기 · 입히는 손은 그 파일(office-keep.ps1 · acrobat-pages.ps1 ·
    putback-*.ps1) 머리.
    누가 싣나는 그 입구의 머리가 든다(읽기 · 그림 뜨기 · 입히기 입구, company-ecm 의 닫는 손). 확장자 표 · 답의 꼴은 바탕(office-base.ps1)이
    여기 적힌 값 파일 이름으로 싣는다.
#>

# 씨앗 조각(띄우기 · 지키기 · 열기 · 끝내기 · 클립보드 · 덱 표 칸)이 함께 쓰는 값은 씨앗의 빌린 사본이 든다 — 무엇이 드나는 그 파일 머리
. (Join-Path $PSScriptRoot 'office-com-values.ps1')

# ── 문서함(ECM) 에이전트가 받은 파일 — 등급 문을 지난 길에서만 연다 ─────────────────────────────────────────────
# 이 스킬은 문서의 보안등급을 몰라, 받는 자리 밑의 파일은 부르는 쪽이 -EcmGated 를 줄 때만 연다(읽는 손 · 뜨는 손이 앱을 띄우기 전에
# 가린다). 그 깃발은 스킬 company-ecm 의 손이 등급 문을 지난 답에서만 이르고, 제 읽기에서 read-drm.ps1 을 부를 때도 준다. 받는 자리는
# 환경변수, 없으면 곁의 값 파일 places.json 의 ecm_docs_root 다 — 그 손도 같은 파일을 읽는다. 값 파일이 이 스킬 안에
# 있어 company-ecm 이 안 깔린 홈(그 손을 안 고른 도구 홈)에서도 문이 같은 자리에 선다
$ECM_DOCS_ROOT_ENV = 'ECM_DOCS_ROOT'
$ECM_PLACES = Join-Path $PSScriptRoot 'places.json'
$ECM_PLACES_KEY = 'ecm_docs_root'
$ECM_PLACES_BROKEN = ('문서함(ECM) 받는 자리를 못 읽었다 — 이 스킬의 값 파일 {0} 이 깨졌다({1}). 받은 파일인지 모르니 열지 않는다. ' +
                      '다음: 설치를 다시 돌린다')
$ECM_REFUSAL = ('문서함(ECM) 에이전트가 받은 파일이다 — 이 스킬은 문서의 보안등급을 몰라 열지 않는다. 다음: 스킬 company-ecm 의 ' +
                'read <문서 열쇠> 로 받는다(기밀 · 핵심기술이면 그 손이 사람에게 묻게 멈추고, 표 · 그림을 뜰 길은 그 손의 답이 든다)')

# 어느 확장자를 어느 앱이 드나 — 곁의 값 파일 handler.json 의 handler 가 든다. 다른 스킬이 같은 값을 읽어 받는 꼴을
# 가리므로 표는 그 파일 한 자리다(내주는 것은 scripts/handout.py). PDF 는 워드가 든다 — Acrobat COM 은 Acrobat 이 깔린 PC 에만 있다.
# 싣는 것은 바탕(office-base.ps1)이다 — 값 파일을 못 읽거나 표가 비면 그 자리에서 던진다(표 없이는 어느 파일도 못 읽는다)
$HANDLER_FILE = Join-Path $PSScriptRoot 'handler.json'
$HANDLER_KEY = 'handler'
# 답의 꼴 — 곁의 값 파일 answer.json 이 든다: 받는 확장자가 아닌 파일의 실패 줄 머리 · 앱마다 벗긴 평문 파일의 확장자 · 판독 쪽 그림 이름 ·
# 글 맨 위 목차 표의 머리. 다른 스킬(company-ecm)이 같은 파일에서 읽어 이 손의 답을 가르므로 그 파일 한 자리다. 싣는 것은 바탕(office-base.ps1)이다
$ANSWER_FILE = Join-Path $PSScriptRoot 'answer.json'

# ── 오피스 열거 값 · 함께 쓰는 말 ─────────────────────────────────────────────────────────
$MSO_FALSE = 0
$MSO_TRUE = -1   # 오피스의 참(msoTrue) — HasTable · HasTextFrame 따위의 답
# Range.Information 의 인자 — 그 자리의 쪽 번호(wdActiveEndPageNumber)
$WD_PAGE_NUMBER = 3
# Sheet.Visible 의 값 — 보임(xlSheetVisible) · 숨김(xlSheetHidden) · 아주 숨김(xlSheetVeryHidden). 보임 밖이면 숨은 시트다. 숨은 시트는 그 위 도형도 숨은 것이다
$XL_SHEET_VISIBLE, $XL_SHEET_HIDDEN, $XL_SHEET_VERY_HIDDEN = -1, 0, 2
# 장 번호 · 바닥글 · 날짜 자리표시자(ppPlaceholderSlideNumber · Footer · Date) — 장마다 같거나 장이 선 자리 · 날마다 달라, 대체 제목과
# 장의 표(이미 들었나)에서 뺀다
$PPT_NOT_TITLE = @(13, 15, 16)
# Shape.Type 의 묶음(msoGroup)과 자리표시자(msoPlaceholder) — 자리표시자가 든 것은 PlaceholderFormat.ContainedType 이 같은 값으로 이른다
$MSO_GROUP = 6
$MSO_PLACEHOLDER = 14
# 고른 쪽 · 장이 범위 밖({0} 단위 낱말 · {1} 범위 밖 번호 · {2} 수)
$PICK_OUTSIDE = '그런 {0}이 없다: {1} — {0}은 1 ~ {2}'
# 시트 안 범위 고름(-Range)의 말 — {0} 준 고름 하나
$RANGE_NO_SHEET = '-Range 는 「시트!A1 주소」 꼴로 준다(여럿은 / 로 잇는다) — 시트 이름 뒤의 ! 가 없다: {0}'
