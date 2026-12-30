# 코드 지도 — 무엇을 고치려면 어느 파일인가

**먼저 글인가 코드인가를 가른다.** 글이 정하는 것과 코드가 정하는 것이 갈린다.

| 글 | 여기서 정하는 것 |
|---|---|
| `SKILL.md` | 기간을 사용자에게 물을까 · 원장과 전표 줄 가운데 무엇으로 답하나 |
| `references/add-ledger.md` | 새 원장을 더하는 차례 — 조건 값을 고르는 법 · 화면과 견주기 · 계획 문서를 CSV 로 |
| `references/LEDGERS.md` | (`ledgers.toml` 에서 뽑은 목록 — 고치려면 그 파일을 고치고 `catalog` 로 다시 짓는다) |

서버에 보내는 것 · 막는 끝 · 답에 싣는 줄 수와 「다음」은 코드가, 원장마다의 보고서 · 조건 · 열은 `ledgers.toml` 이 정한다.

서버마다 요청 사이의 쉬는 시간 · 한꺼번에 여는 자리 수는 `ep-login/scripts/server_pace.toml` 이 정한다.

## 파일마다 맡은 일

<!-- drawn:file-map · 손으로 고치지 않는다 — scripts/skill-map.py 가 짓는다 -->

| 파일 | 맡은 일 | 여기서 바꾸는 값 |
|---|---|---|
| `bim.py` | BI-Matrix 명령(reports · fetch · query · lines · sql …)의 몸 — 보고서를 찾고, 답에 싣는 줄 수와 빠진 달 · 어디까지 받았나를 이르는 말, 전표 줄 합이 원장과 맞나의 판정을 정하고, 받기 · 쌓기는 곁의 조각에 맡긴다. | query · sql 의 답에 싣는 줄 수(--most)(`MOST_ROWS`) · 받는 시간을 잰 판이 없는 원장은 이만큼 달을 넘게 한 번에 안 받는다(`UNPACED_MONTHS`) · sql 이 --out 없이 서버에서 받는 줄의 끝(`SQL_CAP`) |
| `bim_catalog.py` | 원장 목록 — 원장 파일에 받아 둔 원장마다 무엇으로 가르고(차원) 무엇을 더하나(값) · 한 달 크기를 뽑아 모델이 받기 전에 읽는 글 한 장을 짓는다. | 분류 열마다 싣는 값 보기 수(`SAMPLES`) · 값 보기를 다는 분류 열의 값 수 끝(`FEW`) · 무거운 원장 대신 볼 원장으로 대는 수(`LIGHTER_MOST`) · 열 색인에 싣는 열(`SHARED`) · 기준과 코드가 이만큼 맞으면 「잇는다」, 그 아래는 「일부만」 · 「다른 값」(`JOIN_MIN`) · 기준 코드가 이만큼 안 되는 열(구분 · 잠금 · 차대구분 따위)은 잇는 열쇠가 아니라 뺀다(`JOIN_CODES`) |
| `bim_carry.py` | 원장 하나를 파일로 내보내고 되돌린다 — 비영속 PC 에서 원장의 영속 사본을 프로젝트 저장소에 둔다. |  |
| `bim_table.py` | SAP 원본 테이블 원장 — 원장 정의의 ``source = "table"`` 한 벌과 서버가 내는 테이블 구조(칸 이름 · 꼴 · 설명 — ``ALL_TAB_COLUMNS`` ⋈ SAP 사전 ``DD03L``)로 받는 판을 세운다. |  |
| `bim_fetch.py` | 원장 하나를 채운다 — 원장 정의(스킬의 ``ledgers.toml`` 위에 이 PC 에서 더한 ``local_path``)와 서버의 보고서 정의로 달마다 조건을 짓고, 원장에 없거나 바뀌었을 수 있는 달만 바뀌었나 묻고, 바뀐 달만 받아 바꿔 끼운다. | 그 달 뒤로 이만큼의 달이 끝날 때까지 값이 바뀔 수 있다(`OPEN_MONTHS`) · 그 달은 이듬달 이만큼째 영업일에 마감한다(`CLOSE_DAYS`) |
| `bim_sap.py` | 원장 숫자에서 전표로 내려간다 — 계정 · 코스트센터 · 달로 SAP 계정별 전표 줄(BSIS · BSAS)을 골라 정한 칸만 금액 큰 차례로 내고, 큰 전표 테이블을 기간 없이 읽는 SQL 은 막는다. | SAP 원화 금액 × 이 값 = 원(`WON_SHIFT`) · SAP 계정 번호의 자리 수(`GL_WIDTH`) |
| `bim_session.py` | BI-Matrix 세션 — ep-login 의 세션 파일로 SSO 를 지나 BI-Matrix 쿠키 · 사용자 번호를 받고, 보고서 파일 · SELECT 를 보낸다. | 보고서 SELECT 는 서버에서 분 단위로 돌 수 있다(`QUERY_TIMEOUT`) |
| `bim_book.py` | 보고서 파일(.mtzb — 엑셀 바이너리 통합 문서) 하나를 읽는다 — 데이터셋의 SQL · 연결, 조건 이름이 가리키는 셀, 그 셀에 저장된 값. 망에 닿지 않는다. | BrtName 의 itab(`WORKBOOK_SCOPE`) · 셀 하나 · 범위 하나만 든 수식의 길이(`REF3D_SIZE` · `AREA3D_SIZE`) · BrtCellIsst · BrtCellRk · BrtCellReal · BrtCellSt(`CELL_TEXT_SST` · `CELL_NUM_RK` · `CELL_NUM_REAL` · `CELL_TEXT_INLINE`) · BrtFmlaString · Num · Bool(`FMLA_TEXT` · `FMLA_NUM` · `FMLA_BOOL`) |
| `bim_ledger.py` | 원장 — 받은 보고서 표를 이 PC 의 SQLite 한 파일에 달 단위로 쌓는다. | 받는 시간을 적는 판의 달 수 끝(`PACE_MONTHS`) |
| `bim_load.py` | 파일 원장의 표 하나를 읽는다 — BI-Matrix 를 거치지 않은 숫자(계획 · 목표처럼 문서에 든 것)의 CSV 한 장에서 달 표기 · 콤마 든 금액 · 빈 칸을 알아보고 달마다 가른 줄로 낸다. |  |
| `bim_sql.py` | 보고서 SQL 을 클라이언트가 하듯 채운다 — 주석 걷기 · 조건 이름 찾기 · 값 채우기 · 바뀌었나를 묻는 감싸기. 서버에 닿지 않는다. |  |
| `bim_wire.py` | BI-Matrix 클라이언트가 서버와 주고받는 꼴 — 보낼 본문을 짓고 받은 답을 표로 푼다. |  |
| `ledgers.toml` | BI-Matrix 원장 정의 — 원장 하나가 보고서 하나의 데이터셋 하나다. |  |

**다른 스킬에서 빌려 쓰는 것** — 고칠 동작이 여기 있으면 그 스킬의 파일을 고친다. 빌려 쓰는 스킬이 다 함께 바뀐다

| 파일 | 맡은 일 |
|---|---|
| `ep-login/ep_command.py` | 회사 스킬의 명령이 똑같이 쓰는 답과 멈춤의 꼴을 정한다 — 종료 값의 뜻과 「세션이 끊겼다 · 서버가 느리다」 뒤의 다음 걸음, 긴 답을 어디서 자르나, 받는 날 말(오늘 · 내일 · … |
| `ep-login/ep_session.py` | 회사 스킬이 사내 서버에 묻는 길을 댄다 — 있는 세션 파일로 먼저 묻고 거절되면 새로 받아 한 번 더 하기, 세션을 받는 시한, 한 서버에 한꺼번에 보내는 수와 쉬는 사이를 지키기(값은 `server_pace.toml`), 서버가 거절 · 끊김 · … |
| `ep-login/ledger_core.py` | 회사 숫자(SAP · MES · 품질)를 이 PC 에 쌓아 두고 다시 묻는 바탕이다 — 물은 기간에 안 받은 달 · … |

<!-- /drawn:file-map -->
