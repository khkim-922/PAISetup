# 출처 — refractory-qm-data

보관한 원문은 없다. 밖의 표준 · 공개 스킬에 이 품질관리를 다루는 것은 없어 참조 없이 세웠다 — 본문은 품질관리와, 같은 실행기를 쓰는
내화물 MES 를 직접 열어 읽은 것이다.

## XPlatform 꼴(`xplatform.py`)이 기댄 자리

| 무엇 | 어디서 | 어디에 섰나 |
|---|---|---|
| 공통 호출 함수 | 내화물 MES 의 앱 자리(`http://pn.poscochemical.com/xplatform/IspApp/`, 로그인 없이 평문)의 `Xjs_xpApp.xjs` — `gfn_Transaction` · `gfn_SaveTransactionHistory` · `gfn_TransactionCallback` | `xplatform.py` 의 `calls_of` 가 읽는 MES 의 호출 꼴 |
| 줄 상태의 꼴(`type="insert"` · `"update"` · `"delete"` · `OrgRow`) | 설치된 실행기 `C:\Program Files (x86)\TOBESOFT\XPLATFORM\9.2\XClassLib92.dll` 의 문자열 | `xplatform.py` 의 `dataset_xml` |

## 품질관리(qm.poscochemtech.com)에서 잰 것

- 세션이 안 든다 — 쿠키 없이 보낸 메뉴(`m000000000-service&menu=1`) · 조회가 `ErrorCode 0` 으로 섰고, XPlatform 앱을 닫은 뒤에도 같다. 화면 파일은 `/IspApp/MEQM/<화면>.xfdl` 에 평문
- 원장마다 기간 하나가 그 날들을 하나씩 받은 줄의 합과 같다(3 ~ 9 일 창에서 화면마다) — 원장 정의의 `chunk` 가 기댄다. 선별(같은 키의 값이 1 일 · 7 일 요청에서 다르다) · 원부재료 회차값과 혼련 배합(날 열이 없다)은 하루씩 받는다. 출하는 343 일 요청이 180 초를 넘기지만, 7 · 14 · 31 일 요청은 하루씩 받은 줄과 줄 단위로 같고(2026-11-07 ~ 12-07 의 31 일 15231 줄 · 한 번 6.7 초) 줄이 앉는 날(`SHP_DAY`)도 같아 31 일씩 받는다
- 열 묶음은 기간이 달라도 같다(화면 동작 28 벌) — 원장의 열 검사가 기댄다
- 검사가 뒤늦게 붙는다 — 소싱품은 의뢰일 뒤 가운데 39 일 · 길게 358 일, CIP 는 7 일, 원부재료 로트는 133 일까지. 원장 정의의 `again` 이 기댄다
- 제품 검사실적은 동작 여섯이 같은 줄을 열만 달리 채운다 — `findAll` · `find40` · `find21` 이 9 일 창의 값 칸 3502 개를 다 덮고 동작끼리 어긋난 칸이 없었다
- 소싱품 `findResult` 는 항목 130 개 × 값 종류 일곱의 넓은 표이고 열 묶음은 기간과 상관없다 — 긴 표로 펼친 원장이 12/01~09 의 값 칸 66 개를 하나도 안 잃고 같은 값으로 들었다
- 날짜 칸 이름이 화면마다 다르다(`v_dFrom` · `p_strFromDt` · `strFromDt` · `P_FROM_WK_DAY`) — 틀린 이름은 오류 없이 0 줄이다
- MHP가공실적(`q110207180`)의 `find` 는 조건과 상관없이 `ORA-00904 "PROC067"."MTRL_NO"` 로 거절된다 — 서버 쪽 고침이 든다

## 회사에서 잴 것

- 품질관리 원장의 한 번 받은 줄이 뒤에 고쳐지는지(다시 받지 않는 날의 값이 서버에서 바뀌나)는 안 쟀다 — `again` 밖의 날을 다시 받아 견주면 안다.
- 원부재료 `find`(평균)와 `findRaw`(회차값)의 값이 20176 칸 가운데 326 칸 어긋난다 — 어느 쪽이 화면에 보이는 값인가는 안 쟀다.
- 품질관리 전송은 MES 처럼 시스템 프록시를 안 따른다(`ep_session.AppSession.agent_opener`) — 회사 PC 에서 `qm.py screen q110205120` 이 종료 0 으로 서는지 아직 안 쟀다. 안 서고 그 PC 가 프록시로만 닿으면 그 고침(a06ecb86)을 되돌린다.
