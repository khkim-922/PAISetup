"""다른 스킬(company-ecm · company-mail · daily-brief)이 이 폴더의 값 파일에서 어느 값을 읽어 쓰고 어느 글을 읽으라고 가리키나의 이름표다 — 여기서 정해지는 동작은 없고, 값 파일의 이름이나 열쇠를 바꾸면 여기와 그 스킬을 같은
판에 고친다.

다른 스킬은 이 폴더에서 여기 적힌 값만 읽는다 — 스크립트 소스를 읽어 그 안의 표나 상수를 긁어 쓰지 않는다. 열쇠를 더하거나
빼거나 값의 꼴을 바꾸면 그 열쇠를 읽는 스킬을 같은 판에 고친다. 명령(``read-drm.ps1`` · ``capture_pages.ps1`` ·
``capture_slides.ps1`` · 입히는 손 ``change_doc.ps1`` · 스킬 company-ecm 이 띄우는 ``plain_build.py tables``)은 값이 아니라 명령으로 내준다 — 그 꼴은 스크립트 머리가 든다. 조각
둘은 점 소싱으로 내준다 — 스킬 company-ecm 의 닫는 손(``close_view.ps1``)이 ``office-values.ps1`` 을 싣고 ``office-session.ps1`` 의
``Find-OpenDocument`` · ``Get-RunningOfficeApps`` · ``Get-OpenDocuments`` · ``Test-Clean`` · ``Release-ComObject`` · ``Measure-PersonDocuments`` ·
``Get-PersonDocumentNames`` 를 부른다(파워셸 싣기는
아래 표를 재는 훑기가 못 읽어 표 밖에 적는다). ``SKILL.md`` ·
``read-drm.ps1`` · ``office-read.ps1`` 세 이름은 입구의 약속이다. 함수마다의 계약은 그 함수 머리가 든다.

``handler.json`` 의 ``call`` 은 모델 · 사람이 칠 이 스킬 명령의 머리(낱말 목록 — 뒤에 스크립트 경로가 온다)다. 실행 정책을 넘는 깃발은 자동 모드 분류기가 보안 약화로 막아 안 싣는다. ``handler`` 는 확장자(소문자 · 점 붙임) → 그 확장자를 여는 앱(``Word`` · ``Excel`` · ``PPT``)이다. 읽는 부품이 이
값을 실어 제 표로 쓰고, 다른 쪽은 열쇠(읽는 손이 받는 확장자)를 읽는다 — 문서함 손은 앱이 ``PPT`` 인가로 그림 뜨기 명령(장 찍기 · 쪽
그림)을 고른다. ``places.json`` 의 ``ecm_docs_root`` 는 문서함 에이전트가 받은
파일을 두는 자리다(환경변수 ``ECM_DOCS_ROOT`` 가 없을 때) — 읽는 쪽은 모두 같은 차례로 읽고, 환경변수가 없는데 이 파일을 못 읽으면
문을 닫는다(받은 파일인지 모르니 안 연다). 환경변수 이름은 읽는 쪽마다 글자로 든다 — 가짜 회사의 지키는 선이 손이 읽는 환경변수를
글자로 가려낸다. ``answer.json`` 은 읽는 손의 답의 꼴이다 — ``unreadable_head`` 받는 확장자가
아닌 파일의 실패 줄 머리 · ``plain_ext`` 앱(``Word`` · ``Excel`` · ``PPT``) → 벗긴 평문 파일의 확장자(``-OutDir`` 에 글 곁에 놓인다) · ``scan_shot_name`` 판독(``-Ocr``)한 쪽 그림 이름(``{0}`` 쪽
번호 · ``{1}`` 꼬리 — 첫 ``{`` 앞이 고정 머리라 다른 쪽은 그 머리로 그림을 고른다) ·``outline_head`` 글 맨 위 목차 표의 머리 · ``text_format`` 읽을 글의 꼴의 판(남긴 글이 이 판이 아니면 낡은 것이다 — 5 는 엑셀 칸 글을
엑셀 화면의 글자로 · 덱 표를 장 안 번호(「표 K」)와 다 빈 행까지 · 표 줄의 칸 안 ``|`` 를 ``\\|`` 로 · 표 안 각주를 그 칸에 싣는 판) · ``text_ext`` 읽을 글 파일의 확장자(``-OutDir`` 에 놓는 글 · 남긴 글) · ``kept_split`` 남긴 글
파일에서 머리와 글자를 가르는 줄 · ``plain_page_tag`` 워드의 쪽 고름에서 평문 파일 확장자 앞에 붙는 꼬리(``{0}`` 쪽 번호). 같은 파일의 ``part_head`` · ``cell_break``(읽을
글의 조각 머리 · 칸 안 줄 나눔)는 이 스킬 안의 두 언어가 함께 읽는 값이라 내주지 않는다.
``putback.json`` 은 입히는 손의 답과 받는 꼴이다 — ``exit`` 종료 값(``done`` · ``stopped`` · ``not_found`` · ``refused``) · ``window`` 고치다
멈춘 창의 상태 낱말 · ``edit_ext`` 입힐 수 있는 확장자의 목록(문서함 손은 편집으로 열어 올릴 꼴로 쓴다 — 그 앱은 ``handler.json`` 의
``handler`` 에서 읽는다) · ``ops`` 바꿀 것 표(줄마다 ``op`` 바꿀 것 · ``keys`` ops 열쇠 · ``apps`` 받는 앱 · ``files`` 꼴을 머리에
든 파일이 첫째 · ``word`` 무엇을 하나 한 줄 — 문서함 손은 그 가운데 제 깃발이 없는 바꿀 것으로 ``--help`` 의 「--ops 의 바꿀 것」을 짓는다.
``read`` · ``check`` · ``hand`` · ``alone`` 은 입히는 손 안의 칸이다). 이 파일은 표만 든다 — 아무 코드도 싣지 않고 아무 명령 · 검사도 이
파일을 싣지 않는다.
``GUIDES`` 는 다른 스킬의 글이 모델에게 읽으라고 가리키는 이 스킬의 글이다(자리는 스킬 뿌리) — 옮기거나 이름을 바꾸면 가리키는 스킬을
같은 판에 고친다.
"""

GUIDES = (
    "edit-paths.md",   # 감긴 문서를 고칠 길을 고르는 자 — 스킬 company-ecm 의 「고칠 크기로 길을 가른다」가 가리킨다
)

HANDED_OUT = {
    "handler.json": ("handler", "call"),
    "places.json": ("ecm_docs_root",),
    "answer.json": ("unreadable_head", "plain_ext", "scan_shot_name", "outline_head", "text_format", "text_ext", "kept_split",
                    "plain_page_tag"),
    "putback.json": ("exit", "window", "edit_ext", "ops"),
}
