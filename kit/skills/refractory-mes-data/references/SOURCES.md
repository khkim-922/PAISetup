# 출처 — refractory-mes-data

보관한 원문은 없다. 밖의 표준 · 공개 스킬에 이 MES 를 다루는 것은 없어 참조 없이 세웠다 — 본문은 이 MES 를 직접 열어 읽은 것이다.

## 읽은 자리

| 무엇 | 어디서 | 어디에 섰나 |
|---|---|---|
| 앱 정의 · 화면 파일 | `http://pn.poscochemical.com/xplatform/IspApp/` 아래 `IspMEPN.xadl` · `Frame/*.xfdl` · `WK/*.xfdl` · `MU/*.xfdl` (로그인 없이 평문) | `mes.py` 의 `fetch_screen` · `calls_of` |
| 공통 호출 함수 | 같은 자리의 `Xjs_xpApp.xjs` — `gfn_Transaction` · `gfn_SaveTransactionHistory` · `gfn_TransactionCallback` | `calls_of` 가 읽는 호출 꼴 |
| 이력 저장 | `Frame/CommonFrame.xfdl` 의 `fn_SaveHistory`(`m61history-service&saveConn=1`) | `Mes.history` |
| 생산실적 등록 · 확정 · 취소 | `WK/m310100230.xfdl` 의 `savejys` · `canceljys` 호출과 저장 버튼 함수 | SKILL.md 「쓰기」 |
| 줄 상태의 꼴(`type="insert"` · `"update"` · `"delete"` · `OrgRow`) | 설치된 실행기 `C:\Program Files (x86)\TOBESOFT\XPLATFORM\9.2\XClassLib92.dll` 의 문자열 | `dataset_xml` · `request_tables` |
| 로그인 차례 · 요청 · 응답의 실물 | pktmon 녹화(로그인 · 화면 열기 · 조회, 응답 80 건 모두 `ErrorCode 0`)와 `scripts/mes.py` 의 login · menu(화면 140) · screen · 읽기 call(로내 적재실적 34 줄) · flows | `scripts/mes.py` |

## 회사에서 잴 것

- 쓰기를 스크립트로 보낸 적이 없다 — 미리 보기 · 열쇠까지만 쟀다. 첫 쓰기는 사람이 그 화면에서 한 번 저장하는 것을 녹화해 `flows` 의 판을 틀로 보낸다.
- 쓰기 뒤의 이력 한 줄(`history`)은 화면이 보내는 꼴(녹화본)에 맞춰 지었고 서버에 보낸 적이 없다.
- `[SYS_LOGIN_DUPLICATE]` 는 실행기 코드의 받는 자리만 봤다 — 서버가 그것을 내는 순간은 녹화에 없다.
- 받아 둔 MES 쿠키(`MEPN`)는 EP 열쇠보다 오래 살아 돌려주기(`ep-login --give-back`)를 견딘다 — 포트 창 로그인으로 받고 → 돌려주고 → 그 쿠키로 조회가 선 판을 한 번 쟀다(종료 0 · 다시 로그인 없음). 세 가지는 아직 안 쟀다: ① 사람이 평소 Edge 에서 MES 를 띄우면 그 `MEPN` 이 `[SYS_LOGIN_DUPLICATE]` 로 끊기나 ② `MEPN` 의 유휴 시한이 얼마나 되나 ③ 품질관리 · SAP 같은 다른 사내 앱도 제 앱 쿠키로 돌려주기를 견디나(견디면 그 앱도 이 손처럼 제 쿠키를 받아 두는 손을 둘 수 있다).
