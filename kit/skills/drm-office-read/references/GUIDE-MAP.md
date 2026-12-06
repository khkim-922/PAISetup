# 안내의 손과 손가락 지도

평문 파일을 다루는 공식 안내가 어느 손의 어느 손가락이 무엇을 하는지 꼴마다 한 줄로 선 지도다 — 감긴 파일을 벗긴 뒤 무엇을 부를지,
우리 손의 손가락과 안내의 손가락이 겹치는지를 가릴 때 여기서 본다. 손은 안내 하나(`GUIDE.md` 와 그 `scripts/`)이고, 손가락은
스크립트 하나 · 레시피 하나가 하는 일 하나다. 표의 자리 경로는 각 꼴 폴더 기준이고, 안내도 스크립트 경로를 그 기준으로 쓴다.

`scripts/office/` 묶음(`validate.py` · `soffice.py` · `helpers/` · `validators/` · `schemas/`(XSD))은 docx · xlsx · pptx 세 폴더가
byte 그대로 똑같이 싣는다 — validate 는 문서 XML 을 XSD 스키마와 대는 손(변경 기록 검사까지), soffice 는 리브레오피스를 띄우는 손이다.
`scripts/templates/`(코멘트 XML)는 docx 폴더만 싣는다. 내용 · 디자인 지시 절(pptx 의 「Deck content and flow」 · 「Design Ideas」 등)은
하는 일이 아니라 지시라 손가락으로 세지 않았다.

## docx — `.claude/skills/report-plan/office/docx/`

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 새 문서 짓기 | `GUIDE.md` | `docx`(npm) 스크립트로 .docx 를 새로 쓴다 — 꼴의 함정(쪽 크기 · 표 이중 폭 · 목록 · 머리말 스타일 · 목차)을 안내가 든다 |
| 글 받기 | `GUIDE.md` | `pandoc -t markdown` 으로 내용을 마크다운으로 받는다 |
| 기존 문서 고치기 | `GUIDE.md` | 폴더를 풀어 `word/document.xml` 을 제자리에서 고친 뒤 다시 압축한다 — docx-js 는 기존 파일을 못 열기 때문이다 |
| 옛 `.doc` 바꾸기 | `GUIDE.md` | `soffice.py --convert-to docx` 로 .doc 를 .docx 로 바꾼 뒤 고친다 |
| 결과 확인 | `GUIDE.md` | zip 의 폴더 항목을 지우고 soffice 로 PDF 를 만들어 pdftoppm 으로 그림에 떠 본다 |
| 조각 난 글 합치기 | `scripts/merge_runs.py` | 같은 꼴의 인접 run 을 합쳐 글이 찾아지게 한다 — rsid · proofErr 는 걷고 표시는 그대로 둔다 |
| 변경 기록 승인 | `scripts/accept_changes.py` | 리브레오피스로 모든 변경 기록을 승인한 깨끗한 복사본을 낸다 |
| 코멘트 달기 | `scripts/comment.py` | 코멘트가 드는 맞물린 여섯 파일을 써 단다 — 글에 박는 앵커 조각은 직접 넣어야 보인다 |
| 규격 검사 | `scripts/office/validate.py` | 문서 XML 을 XSD 와 대고 변경 기록을 본다 — `--auto-repair` 로 흔한 고침, `--original` 은 원본 기준선, `--author` 는 고친 글마다 변경 기록이 달렸는지 본다 |
| 리브레오피스 띄기 | `scripts/office/soffice.py` | soffice 를 띄우는 손 — 샌드박스 VM 처럼 AF_UNIX 소켓이 막힌 환경이면 shim 을 얹어 띄운다(변환 · 승인 · 확인이 함께 쓴다) |

## pdf — `.claude/skills/report-plan/office/pdf/`

`GUIDE.md` 레시피:

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 합치기 · 나누기 · 돌리기 · 메타데이터 | `GUIDE.md` | pypdf 로 PDF 를 합치고 나누고 돌리고 메타데이터를 읽는다 |
| 글 받기(pypdf) | `GUIDE.md` | 첫 예제(Quick Start)가 pypdf 로 쪽 수를 읽고 쪽마다 `extract_text()` 로 글을 받는다 |
| 글 · 표 뽑기 | `GUIDE.md` | pdfplumber 로 쪽마다 글(`extract_text()`)과 표(`extract_tables()`)를 뽑는다 — 뽑은 표를 pandas 로 묶어 엑셀로 내는 예까지. 표 뽑기의 세부 설정은 `REFERENCE.md` 가 든다 |
| PDF 짓기 | `GUIDE.md` | reportlab 으로 새 PDF 를 짓는다 — 여러 쪽 · 위·아래 첨자까지 |
| 글 뽑기(명령줄) | `GUIDE.md` | pdftotext 로 글자를 뽑는다 — layout · 쪽 고름도 된다 |
| 쪽 다루기(명령줄) | `GUIDE.md` | qpdf 로 합치기 · 나누기 · 돌리기 · 암호 풀기, 있으면 pdftk 로도 같은 일 |
| 스캔본 글 | `GUIDE.md` | pdf2image 로 쪽을 그림으로 만들고 pytesseract 로 판독한다 |
| 워터마크 | `GUIDE.md` | 워터마크 PDF 를 만들어 모든 쪽에 겹친다 |
| 그림 뽑기 | `GUIDE.md` | pdfimages 로 문서에 든 그림을 원본 그대로 뽑는다 |
| 암호 | `GUIDE.md` | pypdf 의 `encrypt` 로 PDF 에 암호를 건다(user · owner 암호) |

`FORMS.md` — 양식 채움:

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 채움 필드 판별 | `FORMS.md` | 필드 있는 PDF 인지를 먼저 본다(`check_fillable_fields.py`) |
| 채우기(필드 있음) | `FORMS.md` | 필드 정보를 뽑아(`extract_form_field_info.py`) fields.json 을 만들고 채운다(`fill_fillable_fields.py`) |
| 채우기(필드 없음) — 구조 | `FORMS.md` | 필드 없는 PDF 의 라벨 · 가로줄 · 체크박스 자리를 분석해(`extract_form_structure.py`) 좌표 JSON 으로 채운다 — 우선하는 길 |
| 채우기(필드 없음) — 눈 | `FORMS.md` | 쪽을 그림으로 만들어 zoom 을 좁히며 좌표를 세우고 FreeText 주석으로 채운다(`fill_pdf_form_with_annotations.py`) — 구조 뽑기로 못 낼 때의 우회 길 |
| 경계 확인 | `FORMS.md` | 채우기 전에 fields.json 의 칸끼리 겹치는지 · 글 칸이 글자 크기보다 낮은지를 본다(`check_bounding_boxes.py`). 채운 뒤에는 쪽을 다시 그림으로 떠(`convert_pdf_to_images.py`) 글이 제자리인지 본다 |

`REFERENCE.md` — 고급:

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| pypdfium2 | `REFERENCE.md` | PDF 를 그림으로 렌더하고 글자를 뽑는 다른 길 |
| pdf-lib | `REFERENCE.md` | JS 로 기존 PDF 를 다루고 복잡한 PDF 를 처음부터 짓는다 |
| pdfjs-dist | `REFERENCE.md` | JS 로 PDF 를 읽고 렌더하고, 좌표 글 · 주석 · 양식을 뽑는다 |
| 고급 명령줄 | `REFERENCE.md` | poppler 의 좌표 글 · 고급 이미지 변환, qpdf 의 페이지 조작 · 복원 · 고급 암호화 |
| 고급 Python | `REFERENCE.md` | pdfplumber 의 정밀 좌표 · 표 설정, reportlab 의 전문용 보고서 표 |
| 복잡한 작업 흐름 | `REFERENCE.md` | 그림 추출 두 법 · 오류 처리를 든 일괄 처리 · 자르기 |
| 고침 | `REFERENCE.md` | 암호 걸린 · 망가진 PDF, 글자 뽑기 실패(OCR 로 미룸) |

`scripts/`:

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 채움 필드 있는지 본다 | `scripts/check_fillable_fields.py` | pypdf 로 필드 유무만 답한다 |
| 필드 정보 뽑기 | `scripts/extract_form_field_info.py` | 필드 있는 PDF 의 필드 이름 · 좌표를 JSON 으로 뽑는다 |
| 양식 구조 뽑기 | `scripts/extract_form_structure.py` | 필드 없는 PDF 의 라벨 · 가로줄 · 체크박스 자리를 분석해 좌표 JSON 을 낸다 |
| 채움 필드 채우기 | `scripts/fill_fillable_fields.py` | fields.json 대로 필드 있는 PDF 를 채운다 |
| 주석으로 채우기 | `scripts/fill_pdf_form_with_annotations.py` | 필드 없는 PDF 에 FreeText 주석을 좌표로 얹어 채운다 |
| 경계 검사 | `scripts/check_bounding_boxes.py` | fields.json 의 라벨 · 글 칸 box 가 같은 쪽에서 서로 겹치는지와, 글 칸 높이가 글자 크기보다 낮은지를 본다 |
| 검증 그림 | `scripts/create_validation_image.py` | 페이지 그림에 field box(글 칸 빨강 · 라벨 파랑)를 그려 눈으로 확인하게 한다 — 안내 글(`GUIDE.md` · `FORMS.md` · `REFERENCE.md`) 어디도 부르지 않는 스크립트다 |
| 쪽을 그림으로 | `scripts/convert_pdf_to_images.py` | pdf2image 로 쪽을 그림으로 바꾼다(200 dpi · 긴 변 한도) |

## xlsx — `.claude/skills/report-plan/office/xlsx/`

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 짓기 · 고치기 | `GUIDE.md` | openpyxl 로 수식 · 서식까지 쓴다 — 함정(merged cell · `.xlsm` 매크로 · rich text · chart 설정)을 안내가 든다. 받은 파일을 openpyxl 로 저장하면 글 상자 · 도형 · 슬라이서가 사라진다 — 안내는 `xl/drawings/` 의 `<xdr:sp ` 와 `xl/slicers/` 를 먼저 찾아, 있으면 사람에게 알리거나 시트 XML 을 직접 고치게 한다 |
| 대량 자료 | `GUIDE.md` | pandas(`read_excel` · `to_excel`)로 자료를 통째로 넣고 뺀다 |
| 잠깐 보기 | `GUIDE.md` | markitdown 으로 시트마다 글을 본다 — 칸 좌표가 없어 고치기 계획은 여기서 세우지 않는다 |
| 모형 읽기 | `GUIDE.md` | `load_workbook` 두 번 — 한 번은 수식, 한 번은 값(`data_only`). 한 번으로 둘을 못 준다 |
| 다시 계산 | `scripts/recalc.py` | 수식이 든 파일은 반드시 부른다 — 리브레오피스가 복사본으로 계산해 값만 심고 JSON 으로 오류를 보고한다(`errors_found` · `not_computed`). ⚠ 감긴 통합문서에서 벗긴 평문 파일은 엑셀이 셈한 값을 수식과 함께 싣고, 이 손은 리브레오피스 재계산으로 값을 채우지 않는다(엑셀에만 있는 함수 · 바깥 연결의 값을 잃는다) — 안내의 「반드시」와 부딪치는 자리라 표시만 해 둔다 |
| 수식 고르기 | `GUIDE.md` | 검증(리브레오피스 재계산)을 버티는 수식만 쓴다 — 2007년대 함수 선호, 그 뒤 함수는 `_xlfn.` 접두, `XLOOKUP`·`FILTER` 류는 쓰지 않는다 |
| 재무 모델 꼴 | `GUIDE.md` | 색 · 수 · 짜임의 관례 — input 은 파랑 글씨, 수식은 black, 시트 link 는 초록, 다른 파일 link 는 red, assumption 은 노란 채움 |

## pptx — `.claude/skills/deck-build/office/pptx/`

| 손가락 | 자리 | 하는 일 |
|---|---|---|
| 덱 짓기 | `GUIDE.md` | pptxgenjs(node)로 새 덱을 쓴다 — 함정을 안내가 든다 |
| 구조적 덱 | `GUIDE.md` | theme · layout · placeholder · section 을 먼저 정해 짓는다 — 스타일을 한 곳에서 고치고, 파워포인트에서 싸우지 않고 원고를 고친다 |
| 기존 덱 고치기 | `GUIDE.md` | 폴더를 풀어 `slideN.xml` 을 고치고, 장 순서 · 삭제는 `ppt/presentation.xml` 의 `sldIdLst` 을 고른다 |
| 옛 `.ppt` 바꾸기 | `GUIDE.md` | `soffice.py --convert-to pptx` 로 .ppt 를 .pptx 로 바꾼 뒤 고친다 — `.potx` 는 그대로 풀고 묶는다 |
| 장 늘리기 | `scripts/add_slide.py` | 장을 복제하거나 layout 으로 새 장을 만들며 패키지 장부를 다 한다 |
| 고아 정리 | `scripts/clean.py` | `sldIdLst` 이 확정된 뒤 참조가 죽은 장 · 미디어 · rels 를 지운다 |
| 장 글 받기 | `scripts/slide_text.py` | 장마다 제목 · 글 · 표 · 차트 데이터 · 그림 대체 글 · 노트를 markdown 으로 낸다(`.pptm` · `.potx` · `.ppsx` 도 읽는다). 산점도 · 거품 차트는 계열 이름만 내고 값은 안 낸다 |
| 썸네일 격자 | `scripts/thumbnail.py` | 장 그림을 격자로 붙여 layout 고르기와 눈 확인에 쓴다 — `.pptx` 만 |
| theme 입히기 | `scripts/apply_theme.js` | pptxgenjs 가 Office 팔레트로 hard-code 한 theme 색을 덱의 theme(`theme1.xml`)에 쓴다 |
| 내용 검수 | `GUIDE.md` | slide_text 로 빠진 글 · 오타 · 순서와 남은 placeholder 를 본다 |
| 파일 검수 | `GUIDE.md` | validate.py 로 schema · rels · content-type · chart 를 본다 — template 에서 지었으면 `--original` 로 기준선을 잡는다 |
| 그림 검수 | `GUIDE.md` | soffice→PDF→pdftoppm 으로 장을 그림에 떠서 넘침 · 겹침 · 여백을 본다 |
| 규격 검사 | `scripts/office/validate.py` | 문서 XML 을 XSD · rels · content-type · chart 와 대고 본다 — 실패마다 고침을 이른다 |
| 리브레오피스 띄기 | `scripts/office/soffice.py` | soffice 를 띄우는 손 — 샌드박스에서는 bare soffice 가 멈추므로 이 손을 쓴다(변환 · 그림 확인이 함께 쓴다) |