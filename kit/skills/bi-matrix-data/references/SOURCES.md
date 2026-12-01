# 출처 — bi-matrix-data

보관한 원문은 없다. 밖의 표준 · 공개 스킬에 BI-Matrix(AUD Platform 6.2)를 다루는 것은 없어 참조 없이 세웠다 — 손은 이 PC 에 깔린
BI-Matrix 클라이언트와 서버를 직접 열어 읽은 것이다.

## 읽은 자리

| 무엇 | 어디서 | 어디에 섰나 |
|---|---|---|
| SSO 입구 | EP 포털의 BI-Matrix 메뉴를 누른 브라우저 녹화 — `redirectSMSP.jsp?redir_url=…/extention/epSimpleSSO.jsp` 로 토큰을 받아 POST, 302 와 함께 `JSESSIONID` · `bimatrix_logno` | `bim_session.Bim.enter` |
| 사용자 번호 | 들어간 뒤 `/viewapp/iwidget.jsp` 가 박아 내는 `var userCode` | `bim_session.USER_CODE` |
| 조회 요청의 꼴 | 설치된 클라이언트 `C:\Program Files (x86)\BIMatrix\iMatrixBin6.2.200\BIMATRIX.MATRIX6.Core.dll` 의 `DataSourceBase.Execute` · `MTXEncoder` · `SEED` (ILSpy 로 풀어 읽음) | `bim_wire.query_body` · `seed` |
| 응답의 꼴 | 같은 DLL 의 `DataSourceMAF` 와 실제 응답 — 4 바이트 길이 + gzip 덩어리, `<@s@>` 열 정의 · `<@t@>` · `<@r@>` · `<@n@>` · `<@e@>` | `bim_wire.parse_table` |
| 보고서 파일 | `Download.maf?resourceno=<보고서 코드>` — 엑셀 바이너리 통합 문서, `customXml/item1.xml` 에 MatrixBook(데이터셋 · SQL · 연결) | `bim_book.read_book` |
| 조건 채우기 | `MCViewer.dll` 의 `SQLParsor.getExecuteSQL` · `bindQueryParam` · `removeQueryComment` | `bim_sql.bind` |
| 보고서 목록 | 저장소 연결 `MTXRPTY` 의 `MTX_REPORT` | `bim.do_reports` |
| 「〈손익〉 손익센터별 세부」 조건 | 보고서 조건 시트 P1 의 셀 수식 — `VS_공장_내` = `P1100;DUMMY`(내화물), `VS_공장_내외` = 나머지 13 개 손익센터 | `ledgers.toml` 의 `pl_center` |
| 「《손익》 프로젝트별 세부 (플랜트)」 조건 | 보고서 SQL — 공장은 `PRCTR = 'P2300'` 으로 박혀 있고 조건은 달과 단위뿐이다 | `ledgers.toml` 의 `pl_project_plant` |
| 「《판매》」 세 메뉴 조건 | 보고서 SQL — 고객별 매출은 `VS_공장` 이 `PRCTR IN (…)` 에 들어가고 저장된 값이 공장 전부다. 일자별 환율은 같은 SQL 에서 공장 조건을 빼고 손익 객체를 LEFT JOIN 한다. 화성품은 화성(P4100 · P4200)이 박혀 있고 기간을 해(`VS_MINYEAR`) · 세 자리 달(`VS_MINMONTH`)로도 받는다 | `ledgers.toml` 의 `sales_customer` · `sales_chem` |
| 「《원가》 · 《재고》」 다섯 메뉴 조건 | 보고서 SQL — 기간은 해(`VS_MINYEAR`) · 세 자리 달(`VS_MINMONTH` 이나 `VS_STARTMONTH`)이고, 공장 · 계정 · 수불 같은 목록은 저장된 값이 전부다. 당기제조원가는 조건 이름에 한자를 쓴다(`VS_陽공장` — 양극재 공장) | `ledgers.toml` 의 `cost_mfg` · `cost_raw` · `cost_proc` · `cost_sga` · `inv_flow` · `bim_sql.NAME` |
| 나머지 메뉴의 기간 조건 | 보고서 조건 이름 — 해 · 세 자리 달(`VS_MINYEAR` · `VS_MINMONTH` · `VS_STARTMONTH`), 여섯 자리 달(`VS_기준년월_FROM` · `VS_현재`), 일자(`VS_기준일자_FROM` · `_TO` — 그 달 1 일 · 말일, 인사는 `YYYY-MM-DD HH24:MI:SS`) | `ledgers.toml` 의 달 틀 · `{dd}` |

## 잰 것

- 2026-05 내화물(P1100) 합계가 화면과 같다 — 매출액 · 매출원가 · 판매관리비 · 매출수량.
  공장 전부로 받은 판에서 고른 내화물도 같은 값이다
- 2026-05 플랜트 원장(`pl_project_plant`)이 손익센터별 원장(`pl_center`)의 P2300 과 값필드 26 개 · 고객 19 곳마다 원 단위까지 같다 —
  매출액 · 매출원가 · 판매관리비 · 영업이익. 프로젝트가 빈 줄은 없다
- 2026-05 고객별 매출(`sales_customer`)의 원화매출액이 손익센터별 원장의 매출액과 손익센터 13 곳마다 원 단위까지 같다. 《판매》 일자별
  환율 세부는 2021-01 ~ 2026-10 의 달마다 고객별 매출과 줄 수 · 줄마다 같았다 — 열 스무 개도 같고 환율 열은 따로 없어, 원장으로 안
  받고 환율은 고객별 매출의 원화매출액 ÷ 외화매출액으로 낸다. 화성품(`sales_chem`)의 「판매」는 고객별 매출의 제품군 (97) 화성품과 금액 · 톤이
  같다 — 포항 · 광양 둘 다. 「구매」 쪽(ZTPP065)은 견줄 원장이 없어 안 쟀다
- 2026-05 사업별 판관비(`cost_sga`)가 손익센터별 원장의 판매관리비와 사업영역 14 곳마다 원 단위까지 같다(부호만 반대). 재고수불
  (`inv_flow`)은 공장마다 기초 + 입고 + 조정 + 출고 + 기말(기말은 음수로 낸다)이 0 이다. 사업별 원료비(`cost_raw`)는 당기제조원가
  (`cost_mfg`)의 원재료비와 라임 두 곳이 같고, 양극재는 당기제조원가의 [陽] 원료 구분과 같다(포항). 당기제조원가는 생산입고 ·
  생산출고를 범주로 함께 내 범주를 안 가른 합은 다른 원장과 안 맞는다. 사업별 가공비(`cost_proc`)는 견줄 원장이 없어 안 쟀다
- 2026-05 · 2026-10 당기제조원가(`cost_mfg`)를 대분류 「● 원가」 · 범주로 갈라 재고수불(`inv_flow`)과 견주면 —
  - 생산입고(범주 B)는 재고수불의 `22_생산입고` 와 사업영역마다 원 단위까지 같다
  - 생산출고(범주 C)는 자재유형 ① 제품 · ② 반제품이 재고수불의 `32_생산출고` 와 사업영역마다 원 단위까지 같다. 재고수불의 생산출고에는
    ③ 원료 · ⑥ 소모품이 더 들어 당기제조원가가 안 든다 — 원료 몫은 사업별 원료비(`cost_raw`)가 사업영역마다 같은 금액(부호 반대)으로 든다
  - 안 맞는 것은 내화물 ④ 상품 하나다 — 두 달 다 재고수불 쪽이 크다. 재고수불의
    불소성(CIP) 같은 제품군이 당기제조원가에 없다. 까닭은 안 캤다
  - 화성(포항 · 광양)은 당기제조원가에 생산출고가 없고 재고수불에만 있다
- 손익센터별 한 달(공장 전부)이 9 천 줄 안팎 · 7~17 초. 묻기(줄 수 · 해시)는 서버가 같은 SQL 을 다 돌려 시간은 받기와 비슷하고, 내려오는 것이 두 값뿐이다
- 확정 달은 두 번째 `fetch` 에서 서버에 안 간다(0 초) · 안 바뀐 달은 `same` 으로 안 받는다
- 여러 달을 한 번에 받기 — 원장 41 개(`년월` 열이 있는 것)마다 2026-09 ~ 2026-10 을 한 조회로 받아 달마다 받은 줄과 견줬다. 40 개가 줄마다
  같고, 미착재고 세부(`inv_in_transit`)만 다르다 — 끝 달 줄만 낸다. 손익센터별은 6 달(2026-01 ~ 06)도 같다(56,252 줄 · 한 번 11.2 초 · 달마다
  50.7 초). 빨라지는 몫은 원장마다 다르다 — 판관비 1.5 대 9.9 초 · 용역 구매 5.0 대 31.1 초인데, 재고수불 29.7 대 25.1 초 · 원료비
  9.8 대 5.8 초는 느리다. 같고 빨라지는 원장에만 `span` 을 달았다. 6 달까지 서버가 거절한 일은 없다

## 클라이언트 판이 바뀌면 — 다시 읽는 법

손의 꼴은 클라이언트 DLL 을 풀어 읽은 것이다. 클라이언트가 새 판으로 깔려(폴더 `iMatrixBin<판>`) 조회가 `<@e@>` 로 거절되거나 답을 못 풀면,
같은 자리를 다시 읽는다.

1. ILSpy 명령줄(`ilspycmd`)을 NuGet 에서 받아 작업 폴더에 푼다 — 이 PC 의 .NET 런타임 판에 맞는 판을 고른다(`dotnet --list-runtimes`).
   `dotnet <푼 자리>/tools/<런타임>/any/ilspycmd.dll -p -o <출력> -r <클라이언트 폴더> <DLL>` 로 C# 소스를 낸다
2. 읽을 DLL 은 셋이다 — `BIMATRIX.MATRIX6.Core.dll`(요청 본문 `DataSourceBase.Execute` · 암호 `MTXEncoder` · `SEED` · 응답 `DataSourceMAF`),
   `MCViewer.dll`(조건 채우기 `SQLParsor`). 어떤 함수인지는 위 「읽은 자리」 표가 든다
3. 암호가 맞는지는 클라이언트 DLL 을 PowerShell 에서 싣고(`Add-Type -Path`) `MTXEncoder.Encrypt(encSEED, …)` 의 값과 `bim_wire.seed` 의 값을
   견준다 — 같은 사용자 번호를 넣어 같은 글자가 나와야 한다
4. SSO 입구가 바뀌었으면 EP 포털에서 BI-Matrix 메뉴를 누르는 것을 녹화한다 — 평소 Edge 의 `edge://net-export`(쿠키 · 자격 포함)로 뜨고,
   분석이 끝나면 그 파일을 지운다

## 회사에서 잴 것

- 설치기가 깐 SEED 패키지(`cryptography` — 값 파일의 `#pip-packages`)로 동료 PC 에서 서버 명령이 서는지 안 쟀다
- 보고서가 고쳐져 열이 바뀌는 순간을 본 적이 없다 — `fetch` 는 열이 다르면 멈추게 지었다
- 받아 둔 BI-Matrix 쿠키의 유휴 시한 · 사람이 평소 Edge 에서 BI-Matrix 를 띄울 때 이 쿠키가 끊기나를 안 쟀다 — 끊기면 손이 한 번 다시 선다
- 원장마다 받은 달은 `status` 가 든다 — 견줄 원장이 있는 것(위)말고는 합계를 화면과 맞추지 않았다
- 원장으로 못 세운 메뉴 — 《AUD》 SNAPSHOT 데이터 생성(다른 메뉴의 데이터셋을 모아 스냅샷을 만드는 관리용) · 《결산》 사용오더 추출과
  《원가》 코스트센터별 세부(공장 · 코스트센터 하나를 고르는 조건이라 하나씩 받는 틀이 없다) · 《재고평가BD》 장기재고 연령분석 두 판(기간이
  기준 달에서 1~5 년 앞 날짜라 달 틀로 못 짓는다). 《인사》 코스트센터 지정 이력의 두째 데이터셋은 서버가 거절한다 — 두 표의 같은 열 이름(EMPCD · HNAME)이 둘씩 나와 감싼
  SELECT 가 거절되는 것으로 읽힌다(확인은 안 했다). 첫째 데이터셋(이력)이 같은 것을 든다. 데이터셋 SQL 이 통째로 주석인 것(`backup`)은 원장이 아니다
- `ledgers.toml` 에 적힌 메뉴 말고는 아직 안 받았다 — 데이터셋이 여럿인 보고서 · 달이 아닌 기간 조건(일자)을 쓰는 보고서가 나오면 원장 정의의
  `month` 틀로 서는지부터 본다
