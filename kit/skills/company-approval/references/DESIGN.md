# 결재 손의 짜임

`scripts/` 를 고치기 전에 읽는다. 부르는 꼴 · 내는 것 · 종료 값은 `approval.py --help`(그 파일과 `approval_table.py` 의 표에서 선다)가,
손이 맞물리는 계약은 각 파일 머리말이 든다. 잰 사실은 `SOURCES.md` 다.

## 층

입구 `approval.py` 가 손가락 표로 인자를 세션 전에 거르고 세션을 받은 뒤 손 셋 가운데 하나에 넘긴다 — 읽기 `approval_read.py`(양식 ·
결재함 · 문서) · 휴가 `approval_leave.py`(끝난 근태 결재를 휴가 칸으로 — 내 휴가 · 승인한 휴가) · 쓰기 `approval_write.py`(미리 보기 · 임시저장 · 지우기 — 이 PC 의 임시저장 기록은 그 손만 싣는 `approval_made.py`) · 창 `approval_open.py`. 손들은 서로 안 부르고 입구도 안 싣는다 —
손들이 함께 쓰는 것은 아래 둘이 든다.

- `approval_table.py` — 출발 · 바꿀 것 · 끝 · 읽기 명령 · 결재함 · 보안 · 보존 표. 입구의 도움말과 손이 같은 표를 읽는다. 손가락 지도는
  맨 위 `--help` 하나에 선다(쓰기 명령의 `--help` 는 인자 표만)
- `iams.py` — 결재 앱에 닿는 바탕. 거래 · 화면 · 저장 짐 보내기, 문서 열쇠의 꼴 하나(`key_of` · `doc_of`), 앱 안 주소, 결재함의 기간과
  조회 칸, 문서 창의 주소(`window` — 함의 줄은 표가 넘긴다 · 임시저장의 고치는 창도 이 길), 부서 나무, 사람의 Edge 에 창을 띄우는 길(`browser` · `launch` — 띄우기는 형제 스킬 ep-login 의 `open_for_person` 이 한다 · 세션이 사는 포트 Edge 가 먼저다)

## 지키는 것

- **사람이 누를 단추는 손에 없다** — `iams.FORBIDDEN` 의 낱말이 든 주소는 앱에 닿기 전에 `Refused` 로 멈춘다. 상신 · 승인 · 반려 · 회수 ·
  접수 · 결재 메일 · 설정 저장이 그 자리다
- **미리 보기와 저장은 같은 판을 그린다** — 열쇠는 보낼 문서의 값(제목 · 본문 · 결재선 · 참조 · 배포 · 관련 문서 · 보안 · 보존)으로만
  짓는다. 다시 쓰기의 미리 보기는 [재사용] 창을 열 수 없어(여는 순간 임시저장이 선다) 보기 화면에 [재사용] 창이 하는 일(지금 없는 배포
  부서 빼기 · 다단결재 여부는 같은 양식의 새 문서 창에서)을 같게 해서 짓는다
- **다시 쓰기 창이 세운 임시저장은 말없이 안 남긴다** — 창의 씨앗 열쇠와 그 앞뒤 임시저장 목록으로 가린다. 저장이 안 선 길(앱의 거절 ·
  보내기 전 끊김 · 연 뒤의 멈춤)은 지우고, 섰는지 모르는 길(보낸 뒤 끊김 · 꼴 아닌 답)은 지우지 않고 그 열쇠를 답에 싣는다. 사람이 같은
  때 세웠을 수 있는 다른 줄은 안 지운다
- **같은 key 의 save 는 앱에 한 번만 간다** — `approval_made.py` 가 확인 열쇠마다 맺은 임시저장을 이 PC 의 임시 폴더에 남긴다. 다시
  불린 save 는 그 문서가 임시저장 목록에 있으면 앱에 아무것도 안 하고 「이미 저장했다」로 답한다. discard 는 그 기록에 이 스킬이 처음 세운
  문서로 든 임시저장만 지운다

<!-- drawn:piece-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->
| 조각 | 맡은 일 | 싣는 곁 조각 | 다른 스킬에서 싣는 것 |
|---|---|---|---|
| `approval.py` · 입구 | 전자결재 스킬의 얇은 명령 — 곁의 손으로 결재함을 읽고, 결재 문서를 임시저장까지 짓고, 그 문서 창을 사람의 Edge 에 띄운다. | `approval_table` · `iams` | ep-login 의 `ep_command` |
| `approval_write.py` | 전자결재 스킬의 쓰기 손 — preview · save · discard. 출발 하나(새 문서 · 지난 문서 다시 쓰기 · 임시저장)의 화면 씨앗을 읽고, 바꿀 것을 넣은 판을 지어 보이고(열쇠), 보인 판 그대로일 때만 임시저장한 뒤 임시저장 목록에서 다시 읽어 맺는다. | `approval_made` · `approval_table` · `iams` | ep-login 의 `ep_command` |
| `approval_leave.py` | 전자결재 스킬의 휴가 읽기 손 — leaves. HR(노무) 근태 결재에서 휴가를 칸으로 낸다 — 내가 올린 것은 내 휴가, ``--passed`` 면 남이 올려 내가 거친 것(직책자가 승인한 휴가)이다. | `approval_table` · `iams` | ep-login 의 `ep_command` |
| `approval_made.py` | 전자결재 스킬이 이 PC 에 남기는 임시저장 기록 — 확인 열쇠(save 의 ``--confirm``) 하나가 무엇을 했나. 같은 열쇠로 다시 불린 save 가 앱에 두 번 저장하지 않게 하고, discard 가 이 스킬이 세운 임시저장만 지우게 한다. | `iams` | ep-login 의 `ep_command` |
| `approval_open.py` | 전자결재 스킬의 창 띄우기 손 — open. 문서 하나의 창 주소를 짓고 사내 세션이 사는 Edge 에 새 창으로 연다(없으면 평소 Edge). 누르지 않는다 — 결재 · 반려 · 상신 · 접수는 사람이 그 창에서 한다. | `approval_table` · `iams` | ep-login 의 `ep_command` |
| `approval_read.py` | 전자결재 스킬의 읽기 손 — forms · form · box · read. 결재 앱에 묻기만 하고 아무것도 바꾸지 않는다. | `approval_table` · `iams` | ep-login 의 `ep_command` |
| `approval_table.py` | 전자결재 스킬의 표 — 출발 × 바꿀 것 × 끝(``STARTS`` · ``CHANGES`` · ``NOT_YET`` · ``ENDS``) · 읽기(``READS``) · 결재함(``BOXES``) · 화면의 코드 값(``GRADES`` · ``KEEPS``) · 답을 찍는 꼴(``INDENT``). 입구(approval.py)와 손 셋이 함께 읽는 한 자리라 입구 밑 · 손 밑에 산다 — 아무 손도 입구를 싣지 않는다. | — | ep-login 의 `ep_command` |
| `iams.py` | 사내 전자결재 앱(IAMS)의 손 — 손 셋(읽기 · 쓰기 · 창)의 바탕. EP 세션으로 결재 앱의 거래를 부르고, 화면을 받고, 임시저장 짐을 보낸다. | — | ep-login 의 `ep_command` · `ep_session` |
<!-- /drawn:piece-map -->
