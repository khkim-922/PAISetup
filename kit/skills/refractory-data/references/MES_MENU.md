# MES 메뉴 나무

이 계정(내화물 MES · `pn.poscochemical.com`)이 닿는 메뉴 전부다 — 화면마다 화면 번호 · 화면 파일과, 화면 파일이 부르는 서버 호출을 읽기 ·
쓰기로 가른 것(`calls_of` — 표를 싣거나 · 확인을 묻거나 · 이름이 조회 꼴이 아니면 쓰기)이 든다. 동작 이름을 변수로 지은 조회는 쓰기로
기운다(모르면 쓰기 쪽이다) — 그런 화면의 조회를 원장으로 받으려면 화면 파일에서 조회로 쓰인 것을 재어 그 「서비스&동작」을
`scripts/mes_ledger.py` 의 `READ_CALLS` 에 더하고 `mes_ledgers.toml` 에 정의를 적는다(그 짝이 없으면 정의를 거절한다). 가름과 그 까닭은 사람이
`scripts/mes_marks.toml` 에 적고, 이 글은 `mes.py tree` 가 메뉴 표 · 화면 파일 · 그 가름 · 원장 정의에서 짓는다 — 손으로 고치지 않는다.

## 메뉴마다

| 최상위 메뉴 | 화면 | 읽기만 | 쓰기 있음 | mes-only | live | in-sap | write-only | not-relevant | unverified | unmarked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 공통 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 판매관리 | 11 | 3 | 7 | 5 | 1 | 2 | 1 | 2 | 0 | 0 |
| 생산계획 | 16 | 5 | 11 | 4 | 0 | 7 | 1 | 2 | 2 | 0 |
| 공정관리 | 20 | 5 | 14 | 9 | 4 | 0 | 2 | 3 | 2 | 0 |
| 조업관리 | 35 | 10 | 25 | 15 | 1 | 3 | 9 | 4 | 3 | 0 |
| 원재료관리 | 25 | 9 | 12 | 3 | 3 | 2 | 12 | 1 | 4 | 0 |
| 출하관리 | 32 | 5 | 27 | 1 | 0 | 1 | 14 | 14 | 2 | 0 |
| 합 | 140 | 37 | 96 | 37 | 9 | 15 | 39 | 27 | 13 | 0 |

가름 — `mes-only` MES 에만 있다 · `live` 지금 상태를 읽는다 · `in-sap` SAP 에 이미 있다 · `write-only` 쓰기 화면이다 · `not-relevant` MES 추출과 상관없다 · `unverified` SAP 에 있는지 안 쟀다 · `unmarked` 아직 안 가름. `mes-only` · `live` 만 손가락(원장 · 지금 읽기)으로 짓는다.

## 화면

### 공통

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| HOME | `Comm_DashBoard` `Comm/Comm_DashBoard.xfdl` |  |  | not-relevant | 첫 화면 — 서버 호출이 없다 |  |

### 판매관리

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 기준관리 › ERP 고객사 현황 | `c110200050` `OR/c110200050.xfdl` | find init init2 init3 |  | in-sap | ERP 고객사를 MES 가 비춘 것 (SAP: KNA1 · KNVV) |  |
| 기준관리 › 판매가격 현황 | `c110100070` `OR/c110100070.xfdl` | find init |  | in-sap | 판매가격 — MES 의 지금 유효한 판가 72,805 줄이 SAP 가격 조건 305 의 72,897 줄과 맞는다 (SAP: KONH · KONP) |  |
| 기준관리 › 납품처(전로) 설비관리 | `b110200090` `OR/b110200090.xfdl` | find init reinit | save | mes-only | 납품처(전로)마다 설비 번호 · 수 — SAP 고객 마스터에 설비 칸이 없다 | `customer_equip` |
| 기준관리 › User재질/부호관리 | `c110200040` `OR/c110200040.xfdl` | find init init1 init2 init3 | save | mes-only | User 재질 · 부호(고객이 부르는 이름)와 MES 재질 · 부호의 짝 — 원장은 안 지었다(customer_usage 가 같은 짝을 든다) |  |
| 기준관리 › 거래처별 내화물 사용현황 | `b110100030` `OR/b110100030.xfdl` | find init init2 init3 init4 init5 | save | mes-only | 거래처 · 납품처 설비마다 쓰는 내화물(재질 · 부호 · 사용처) — SAP 에 없는 고객 설비 정보 | `customer_usage` |
| 수요예측 › 전로용 MgO-C › 전로Profile관리 | `b110100050` `OR/b110100050.xfdl` | find init init1 init2 init3 init4 init5 | copy save save1 | mes-only | 고객사 전로마다 쓰는 내화물 자재 · 매수 · 무게의 꼴(Profile) — 영업처마다 받아 12-11 에 13,925 줄 · 원장 converter_profile | `converter_profile` |
| 수요예측 › 전로용 MgO-C › 전로가동계획및실적 | `b110100070` `OR/b110100070.xfdl` |  |  | not-relevant | 서버 호출이 없다(화면 안에서 띄우는 다른 화면) |  |
| 수요예측 › 전로용 MgO-C › 전로화지일정표현황 | `b110100080` `OR/b110100080.xfdl` | find find2 init init2 |  | not-relevant | 전로화지일정은 기록하지 않는다(사용자 확인) |  |
| 수요예측 › 일일공급품 › 일일공급품 출하계획 | `b110100125` `OR/b110100125.xfdl` | find init init2 init3 init4 init5 init6 initGrid | ? ordGrnt saveExcel | mes-only | 일일공급품 출하계획(월 편성) — 편성 달마다 받아 12-11 에 1,402 줄 · 서버에 무거워 원장으로 안 받는다 | `supply_ship_plan` |
| 주문 등록 및 확정 › 주문 등록 및 조회 | `b110100090` `OR/b110100090.xfdl` | chlov1 excel01 find find2 init | find3 save save2 update | live | 주문 머리의 MES 진도(주문확정대기 · 생산계획수립대기 …)는 SAP 판매오더에 없는 지금 상태다 — 주문 번호도 SAP VBELN 과 다르다(CSTO3261101 꼴) | `orders` |
| 주문 등록 및 확정 › 주문 확정 및 취소 | `b110100095` `OR/b110100095.xfdl` | ?&? b110100090&chlov1 b110100090&find2 b110100090&init | ?&? b110100090&cancel b110100090&charge b110100090&confirm b110100090&find3 b110100090&save b110100090&save2 | write-only | 주문 확정 · 취소 — 같은 주문은 b110100090 이 읽는다 |  |

### 생산계획

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 기준관리 › ERP 자재Master  | `c110200010` `MU/c110200010.xfdl` | find init init1 init2 init3 init4 | c110100010&update8 | in-sap | ERP 자재 마스터를 MES 가 비춘 것 — 제품군을 꼭 골라야 조회된다(빈 값은 0 줄) (SAP: MARA · MARC · MAKT) |  |
| 기준관리 › ERP 자재 BOM 구성 | `c110200030` `MU/c110200030.xfdl` | find init |  | in-sap | ERP BOM 을 MES 가 펼친 것 — 자재 하나씩만 조회된다 (SAP: MAST · STKO · STPO) |  |
| 기준관리 › ERP 자재별 생산창고 | `c110100050` `MU/c110100050.xfdl` | find init init2 |  | in-sap | 자재별 생산 창고 — SAP 자재 · 공장 칸이 원본이다 (SAP: MARC.LGPRO) |  |
| 기준관리 › 생산버전현황 | `c110100030` `MU/c110100030.xfdl` | find init init2 |  | in-sap | 생산버전 (SAP: MKAL) |  |
| 기준관리 › 원가취합처현황 | `c110100040` `MU/c110100040.xfdl` | find init | c110100010&update7 | unverified | 원가 취합처(원가 수집 오더) — MES 는 화면의 기본 조건으로 0 줄(열: 자재 · 생산버전 · 오더 유형). SAP AUFK(P100 545 만 줄)는 읽히나 원가 수집 오더만 가르지 않았다. 남은 것: 줄이 오는 MES 조건을 화면 파일에서 찾고, AUFK 를 오더 유형(AUTYP)으로 갈라 맞춘다 |  |
| 기준관리 › 자재별 생산설비유형 | `b110200010` `MU/b110200010.xfdl` | find init init2 init3 init4 | save | mes-only | 자재마다 공정별 설비 유형 우선순위(프레스 배정) — SAP 라우팅은 작업장 하나라 우선순위 다섯이 없다 | `press_map` |
| 기준관리 › 제품별 소요공기기준 | `b110200210` `MU/b110200210.xfdl` | find | save | mes-only | 제품군마다 단계별 소요 일수 기준 — SAP MARC 의 자체 생산 일수(DZEIT)는 P100 에 4 줄뿐이다 | `lead_time` |
| 기준관리 › 자재코드 정합성 | `c110100060` `MU/c110100060.xfdl` | find init initChngBom |  | not-relevant | MES · ERP 자재 코드 정합성 점검 화면 |  |
| 기준관리 › 자재별 생산LOT량 기준 | `p110100010` `MU/p110100010.xfdl` | find1 find2 init | proc save1 save2 | mes-only | 자재마다 생산 Lot 량 · 월 생산량 기준 — SAP MARC 의 Lot 크기(BSTFE · BSTMI)는 P100 에 25 줄뿐이다 | `lot_size` |
| 자사생산품 › 월 생산계획 편성  | `b110200240` `MU/b110200240.xfdl` | find init prdnPlNo | cancel cmpstn inventory order prdnPlNo save updateEqp | write-only | 월 생산계획 편성 — 편성 결과는 p110100091 의 월 생산계획(mmPrdnPlan)이 읽는다 |  |
| 소싱품 기준관리 › 공급사 정보 관리 | `b110300010` `MU/b110300010.xfdl` | find | ? save c110100011&getSplrFromSAP | in-sap | 소싱품 공급사 — SAP 에서 가져온다(getSplrFromSAP) (SAP: LFA1) |  |
| 소싱품 기준관리 › 소싱품 발주 기준관리 | `b110300020` `MU/b110300020.xfdl` | find | ? save | unverified | 소싱품 발주 기준 — SAP 구매 정보 레코드는 읽힌다(EINA 82,260 · EINE 83,150 · 공장 P100 인 EINE 는 2,860 뿐이고 대부분 공장 없이 구매조직으로 선다). MES 쪽 줄은 안 쟀다. 남은 것: MES 줄을 받아 자재 · 공급처로 EINA · EINE 와 맞춘다 |  |
| 소싱품 기준관리 › 소싱품 발주 담당자관리 | `b110300030` `MU/b110300030.xfdl` | find | save | not-relevant | 소싱품 발주 담당자 |  |
| 소싱품 진행관리 › 소싱품 구매오더 현황 | `m510400071` `MU/m510400071.xfdl` | ? findHaed init | updFrcCmplt | in-sap | 소싱품 구매오더 (SAP: EKKO · EKPO · BI-Matrix buy_raw) |  |
| 소싱품 진행관리 › 소싱품 구매요청 현황 | `m510400075` `MU/m510400075.xfdl` | findDetail findHaed init |  | in-sap | 소싱품 구매요청 (SAP: EBAN) |  |
| 년간생산계획 › 설비별 생산능력 기준 | `b110200020` `MU/b110200020.xfdl` | find init | init save | mes-only | 설비마다 공정 · 설비 유형별 생산 능력 — SAP 능력(KAKO)은 466 줄로 설비 유형 단위가 없다 | `capacity` |

### 공정관리

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 기준관리 › 설비별 근무형태 기준 | `c110100090` `PL/c110100090.xfdl` | find init init2 init3 init4 init5 | save | mes-only | 설비마다 근무 형태(2조 2교대 주5일 따위) 기준 | `shift_pattern` |
| 기준관리 › 가동형태기준 | `c110100020` `PL/c110100020.xfdl` | find init | save | mes-only | 근무 형태 기준(요일마다 근무 · 하루 시간) — 12-11 에 15 줄 · 원장 shift_type | `shift_type` |
| 기준관리 › 설비/규격 처리능력 | `b110200030pop` `PL/b110200030pop.xfdl` | find init | init save | mes-only | 설비 유형 × 규격(단중 구간)의 처리 능력 | `equip_spec` |
| 기준관리 › 자재별 규격그룹 기준 | `b110200030` `PL/b110200030.xfdl` | find init init01 init02 | save | mes-only | 자재마다 규격 그룹(프레스 금형 · 단중 묶음) | `spec_group` |
| 기준관리 › 설비가동계획 | `p110100040` `PL/p110100040.xfdl` | find find2 init init2 init3 | save | mes-only | 설비마다 근무 형태와 앞 45 일의 날마다 가동 시간 — 줄이 오는 공장 · 공정 짝 23 개로 12-11 에 122 줄 · 서버에 무거워 원장으로 안 받는다 | `equip_run_plan` |
| 기준관리 › 작업지시기준(B7,소성) | `p110100050` `PL/p110100050.xfdl` | find init init2 | ?&? save | mes-only | 자재마다 작업지시 기준(일정 프로필 · 팔레트 적재 매수 · 포장 꼴 · 프레스 한 번의 매수) | `work_std` |
| 기준관리 › 주간계획 Lot Group 기준 | `p110100060` `PL/p110100060.xfdl` | find init init2 | save | mes-only | 주간계획 Lot Group 기준 — 설비 유형 · 재질 · 부호마다 한 Lot 으로 묶는 기준 | `lot_group` |
| 주간계획 › 성형 주간계획 편성 | `p110100091` `PL/p110100091.xfdl` | chkErpMtrlCd init init2 init3 init4 init5 mmPrdnPlan wklyPlan | addLotNo addLotNo2 chkErpMtrlCd cnfm cnfmCncl crtnWklyPlanNo dltLotNo dltWklyPlanNo save sche wklyPlanSum | live | 성형 주간계획(설비 × 자재 × 주간계획 로트의 편성 · 실적 · 남은 매수) — SAP 계획오더(PLAF)에는 주간계획 로트 · 설비 배정이 없다. 화면은 편성 · 확정도 하지만 원장은 읽기(init2 · wklyPlan)만 보낸다 · 번호마다 요청을 하나씩 더 보내 원장으로 안 받는다 | `weekly_plan` |
| 주간계획 › 부정형 주간계획 편성 | `p110100121` `PL/p110100121.xfdl` | chkErpMtrlCd init init2 init3 init4 init5 init6 | p110100120&sche addLotNo cnfm cnfmCncl crtnWklyPlanNo dltLotNo dltWklyPlanNo mmPrdnPlan modify wklyPlan | mes-only | 부정형 월 편성계획 — 편성 번호를 먼저 받아 번호마다 읽어 12-11 에 220 줄 · 서버에 무거워 원장으로 안 받는다 | `unshaped_plan` |
| 작업지시 › 성형 작업지시 편성 | `p110100100` `PL/p110100100.xfdl` |  |  | not-relevant | 서버 호출이 없다 — 작업지시 편성은 p110100110 의 조회로 읽는다 |  |
| 작업지시 › 기능성내화물 작업지시 편성 | `p110100101` `PL/p110100101.xfdl` | findDly findMM | ? addIndt bscIndt chkDlyWkIndtNo cnclIndt cnfm cnfmCncl delNo newNo save | write-only | 기능성 내화물 작업지시 편성 |  |
| 작업지시 › 성형 작업지시 조회 | `p110100110` `PL/p110100110.xfdl` | p110100100&findExcel find init init2 | wkindtno | live | 성형 작업지시(제조공장 × 날 × 근무조의 번호마다 설비 × 자재 × 로트의 지시 · 실적 매수) — SAP 생산오더에 근무조 · 설비 순서가 없다 · 하루에 요청 약 11 번이라 원장으로 안 받는다 | `work_orders` |
| 작업지시 › 수정 작업지시 | `p110100210` `PL/p110100210.xfdl` | ?&? | ?&? | write-only | 수정 작업지시 |  |
| 주문진행관리 › 상세주문이력 조회 | `c110300040` `PL/c110300040.xfdl` | find |  | unverified | 상세 주문 이력 — 주문 번호 하나씩만 조회된다. 이력이 SAP 변경 문서에 있나는 CDHDR · CDPOS 가 읽기가 막혀 못 잰다(주문 자체는 VBAK · VBAP). 남은 것: 변경 문서를 못 읽으니 한 건 조회 화면으로 원장 없이 가름만 정한다 |  |
| 주문진행관리 › 포장 Pallet 출하이력 및 품질추적 | `m310100600` `PL/m310100600.xfdl` | find init init1 | save | not-relevant | 팔레트 엑셀 목록 — 사람마다 올린 제 목록을 비추는 화면이다 |  |
| 주문진행관리 › 저장창고별 재고 품질 추적 | `m310100610` `PL/m310100610.xfdl` | ? |  | live | 저장 창고별 재고 팔레트의 품질 추적(제품 · 반제품, 자체 · 소싱품) — 12-11 에 제품 53,622 줄 · 반제품 26,041 줄 · 원장 quality_stock_p · quality_stock_s | `quality_stock_p` · `quality_stock_s` |
| 주문진행관리 › 저장창고별 재고 품질 추적(출하) | `m510100340` `SH/m510100340.xfdl` | ? |  | unverified | 저장 창고별 재고 품질 추적(출하) — m310100610 과 같은 조회(findP · findS)에 자재 코드 조건(P_ERP_MTRL_CD0 ~ 29)만 더한 꼴이다. 남은 것: 자재 조건을 비운 답이 quality_stock_p · quality_stock_s 와 같은 줄이면 그 원장을 가리켜 live |  |
| 주문진행관리 › Pallet 이력현황 | `m310200020` `WK/m310200020.xfdl` | find | ? | mes-only | 팔레트 이력 사건 — 12-09 하루에 1,009 줄 · 원장 pallet_events | `pallet_events` |
| 주문진행관리 › 주문번호별 진행현황 조회 | `p110300010` `PL/p110300010.xfdl` | findQty findWgt init |  | not-relevant | 주문번호별 공정 진행 수량 — 데이터가 2021 년에 멎었다(자재 단위 공정 진행은 재료별 진행현황 화면에 든다) |  |
| 주문진행관리 › 재료별 진행현황 조회 | `c110300050` `PL/c110300050.xfdl` | find init |  | live | 자재(팔레트)마다 지금 공정 · 진도 · 걸린 주문 — SAP 에는 공정 사이 진도가 없다 | `order_progress` |

### 조업관리

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 기준관리 › 저장창고관리 기준 | `b110200220` `WK/b110200220.xfdl` | find init reinit | save | mes-only | 공장 · 공정마다 저장 창고 · 보관 자리 · 탱크 짝 — SAP 저장위치(T001L)에 없는 보관 자리 · 탱크까지 든다 · 12-11 에 671 줄 · 원장 wrhs_map | `wrhs_map` |
| 기준관리 › 분쇄 탱크별 자재코드 기준 | `m310100390` `WK/m310100390.xfdl` | find1 find2 find3 init_New | Lv2Send powderTp proc_add proc_cancel | mes-only | 분쇄 탱크(보관 자리)마다 든 자재 코드 — 공장마다 받아 12-11 에 483 줄 · 원장 crush_tank_mtrl | `crush_tank_mtrl` |
| 기준관리 › 혼련공정Pattern기준 | `m310100070` `WK/m310100070.xfdl` | chk chk2 chkPtrnNo custdyLocAll find init_PrdnSearch init_Search mixNLov | Lv2Send bomInfo copy erpInsLov find mtrlQlt pattern save updMixNum | mes-only | 혼련 Pattern 마다 투입 원료와 배합 값 — 12-11 에 22,924 줄 · 원장 mix_pattern | `mix_pattern` |
| 기준관리 › ERP 최종마감일자관리 | `m310100420` `WK/m310100420.xfdl` | find init | save | not-relevant | ERP 마감 일자 관리 — 운영 설정이다 |  |
| 기준관리 › ERP자재별 조업생산창고 기준 | `m310100160` `WK/m310100160.xfdl` | find init | preInsert save | in-sap | ERP 자재마다 조업 생산 창고 — SAP 자재 · 공장 칸이 원본이다 (SAP: MARC.LGPRO) |  |
| 기준관리 › 원료 Tracking 일자 기준 | `m310100710` `WK/m310100710.xfdl` | findMain init | save | not-relevant | 원료 Tracking 일자 기준 — 운영 설정이다 |  |
| 조업실적처리 › 분쇄실적 등록 | `m310200030` `WK/m310200030.xfdl` | m310100060&SftTeamSysdate chk chk2 find init now rel m31common&Find_ClsgDate | cancel del ins2 updPoNo m31ProcCore010JoupCall&Outs_Cncle m31ProcCore010JoupCall&Subul_Cncle | write-only | 분쇄 실적 등록 |  |
| 조업실적처리 › 혼련 실적 수집 정보(자동) | `m310100060` `WK/m310100060.xfdl` | chkPattern find find2 init m310100060pop&findCnt | save2 | mes-only | 혼련 설비가 보낸 투입 원료 계량의 자동 수집 값 — 12-09 하루에 1,286 줄 · 원장 mix_auto_collect | `mix_auto_collect` |
| 조업실적처리 › 혼련 실적 등록(자동) | `m310100080` `WK/m310100080.xfdl` | m310100060&SftTeamSysdate m310100060&chkPattern autoFind ctcy init mtrlNo remix time m310100080hmi&find_detail m310100080hmi&loc m310100080hmi&rstErp_OrdPtrn_rel m310100080hmi&strWrhsList m310100080hmi&vrsn m31common&Find_ClsgDate | canceljys savejys unCnfm m310100080hmi&make_mtrlNo | write-only | 혼련 실적 등록(자동) |  |
| 조업실적처리 › 혼련 실적 등록(수동) | `m310100085` `WK/m310100085.xfdl` | m310100060&SftTeamSysdate m310100080hmi&eqp_rel m310100080hmi&facfg m310100080hmi&find_Pattern m310100080hmi&find_detail m310100080hmi&init m310100080hmi&loc m310100080hmi&rel m310100080hmi&rstErp_OrdPtrn_rel m310100080hmi&sel_MtrlQlt m310100080hmi&sel_Pattern m310100080hmi&sel_Prdnfac m310100080hmi&sel_Prdnfac2 m310100080hmi&strWrhsList m310100080hmi&vrsn m310100230&now m31common&Find_ClsgDate | m310100080&outMix m310100080hmi&canceljys m310100080hmi&cnfm m310100080hmi&make_mtrlNo m310100080hmi&remix m310100080hmi&save_detail m310100080hmi&savejys m310100080hmi&selCustdy m31ProcCore010JoupCall&Outs_Cncle m31ProcCore010JoupCall&Outs_Erp m31ProcCore010JoupCall&Subul_Cncle m31ProcCore010JoupCall&Subul_Erp | write-only | 혼련 실적 등록(수동) |  |
| 조업실적처리 › 혼련 실적 결과 LIST 조회 | `m310100090` `WK/m310100090.xfdl` | ? init | m310100310&m310100090CnlResend | unverified | 혼련 실적 결과 목록 — SAP AFRU(P100)는 읽히고 12-10 까지 날마다 쌓인다(달마다 2.4 ~ 2.8 만 줄 · AFKO · AFPO · AUFK 도 읽힘). 남은 것: MES 줄을 오더 · 공정 단위로 AFRU 와 수량을 맞추고, 혼련 조건처럼 AFRU 에 없는 열이 있으면 mes-only |  |
| 조업실적처리 › 신내화 생산실적 등록(반복오더) | `m310100350` `WK/m310100350.xfdl` | m310100230&erpStrWrhs m310100230&init m310100230&loc m310100230&now m310100230&prdn_Custdy m310100230&vrsn bom_find bom_finddetail find find_detail init rel1 m31common&Find_ClsgDate | m310100230&del_rst m310100230&make_mtrlNo cancle cnfm find_detail find_detail_erp find_save save save_detail m31ProcCore010JoupCall&Subul_Cncle m31ProcCore010JoupCall&Subul_Erp_New | write-only | 신내화 생산실적 등록(반복오더) |  |
| 조업실적처리 › 오더생산품 생산실적 등록(난연제,PDA백업) | `m310100240` `WK/m310100240.xfdl` | m310100060&SftTeamSysdate m310100230&erpStrWrhs m310100230&now m310100230&prdn_Custdy m310100230&prdn_Strwrhs m310100230&vrsn bom_find bom_finddetail find find_detail init loc m310200030&rel m31common&Find_ClsgDate | m310100230&del_rst m310100230&make_mtrlNo cancle cnfm ordptrn outOrder re_ordptrn rel save save_detail m31ProcCore010JoupCall&Outs_Cncle m31ProcCore010JoupCall&Outs_Erp m31ProcCore010JoupCall&Subul_Cncle m31ProcCore010JoupCall&Subul_Erp | write-only | 오더 생산품 생산실적 등록 |  |
| 조업실적처리 › 마그네시아 생산실적 등록(반복오더) | `m310100230` `WK/m310100230.xfdl` | m310100060&SftTeamSysdate bom_find bom_finddetail erpStrWrhs find find_detail init now prdn_Custdy prdn_Strwrhs vrsn m310200030&rel m31common&Find_ClsgDate | canceljys del_rst make_mtrlNo savejys m31ProcCore010JoupCall&Subul_Cncle | write-only | 마그네시아 생산실적 등록(반복오더) |  |
| 조업실적처리 › 마그네시아 포장 실적 등록 및 조회 | `m310100340` `WK/m310100340.xfdl` | m310100230&prdn_Strwrhs find findDetail init init1 m31common&Find_ClsgDate | cancle cnfm del save m31ProcCore010JoupCall&Outs_Cncle m31ProcCore010JoupCall&Subul_Cncle | write-only | 마그네시아 포장 실적 등록 |  |
| 조업실적처리 › 소싱품 선별 불량내역 등록 | `m510100090` `WK/m510100090.xfdl` | findList init | delete find outoemrst save | write-only | 소싱품 선별 불량 내역 등록 |  |
| 조업실적처리 › 황산 입하량 등록 | `m310100440` `WK/m310100440.xfdl` | find init | save | write-only | 황산 입하량 등록 |  |
| 조업실적조회 › 공통 › 오더생산품 생산실적조회 | `m310100245` `WK/m310100245.xfdl` | find init |  | in-sap | 오더 생산품 생산실적 — 줄이 SAP 오더 확정 한 건씩과 같다(오더 · 확정 번호 · 수량을 견줬다) (SAP: AFRU · AFKO) |  |
| 조업실적조회 › 공통 › 회사 입출고 계량정보 | `m310100050` `WK/m310100050.xfdl` | find1 find11 find2 find21 init |  | mes-only | 입출고 계량대의 계량 정보 — 12-09 하루에 31 줄 · 원장 weighing | `weighing` |
| 조업실적조회 › 공통 › 반복생산품 생산실적조회 | `m310100235` `WK/m310100235.xfdl` | m310100230&init find init m310200030&rel |  | in-sap | 반복 생산품 생산실적 — SAP 오더 확정이 원본이다(오더 생산품과 같은 꼴로 보았다 · 줄 단위로 견주지 않았다) (SAP: AFRU) |  |
| 조업실적조회 › 공통 › 재고관리 자재 현황  | `m310100020` `WK/m310100020.xfdl` | find init | check save | mes-only | 공정마다 관리 대상 자재와 저장 창고 — 12-11 에 29 줄 · 원장 mgt_dly_mtrl | `mgt_dly_mtrl` |
| 조업실적조회 › 내화물공장 › 내화물 조업실적 조회 | `m310100110` `WK/m310100110.xfdl` |  | Jang_test&test ? find find2 find3 find4 find4_temper init2 | unverified | 내화물 조업실적(공정별 실적) — SAP AFRU(P100)는 읽힌다(m310100090 과 같은 표 · AUFK P100 545 만 줄, 오더 유형 10 이 거의 전부). 남은 것: MES 공정별 실적 수량을 AFRU 의 공정별 확정 수량과 맞춰 같으면 in-sap |  |
| 조업실적조회 › 내화물공장 › 로내 적재실적 조회 | `m310100120` `WK/m310100120.xfdl` | find find2 init |  | mes-only | 건조 · 소성 로에 실은 대차마다의 적재 · 완료 시각 — SAP 확정에는 로 · 대차가 없다 | `furnace_load` |
| 조업실적조회 › 내화물공장 › 로내 재고 현황 | `m310100130` `WK/m310100130.xfdl` | find init |  | live | 지금 로 안에 든 대차 · 자재 · 수량 — SAP 재고에는 로 안이 따로 없다 | `furnace_stock` |
| 조업실적조회 › 내화물공장 › 선별 실적물류 추적 | `m310100150` `WK/m310100150.xfdl` | ? | find find2 | mes-only | 선별 실적의 물류 추적(소성품 · 불소성품) — 12-09 하루에 소성 50 줄 · 불소성 86 줄 · 원장 sort_fired · sort_unfired | `sort_fired` · `sort_unfired` |
| 조업실적조회 › 내화물공장 › 소성 온도실적 조회 | `m310100140` `WK/m310100140.xfdl` | find init init2 init3 init4 | init2 | mes-only | 소성로 배출 대차마다 적재 · 입출 시각 · 체류 시간(온도 칸은 비어 있다) — 12-09 하루에 69 줄 · 원장 sinter_temp | `sinter_temp` |
| 조업실적조회 › 내화물공장 › 소성 배출실적 조회 | `m310100330` `WK/m310100330.xfdl` |  | ? find find2 | mes-only | 소성 배출 실적 — 12-09 하루에 69 줄 · 원장 sinter_emit | `sinter_emit` |
| 조업실적조회 › 내화물공장 › 혼련물 입도품질정보조회 | `m310100260` `WK/m310100260.xfdl` | find find2 init init2 | rst rst2 rsthead save | unverified | 혼련물 입도 품질 — MES find 411 줄(공장 · 설비 · 자재 · 작업일 · 근무조 · 품질 의뢰번호 QM_RQST_NO · 팔레트). 남은 것: QM_RQST_NO 로 품질관리 혼련 검사 원장과 이어 같은 검사면 그 원장을 가리켜 not-relevant, 아니면 mes-only |  |
| 조업실적조회 › 내화물공장 › 혼련물 LOTNO관리 | `m310100510` `WK/m310100510.xfdl` | find init init1 init2 |  | mes-only | 혼련 배치(혼련물 팔레트)마다 한 줄 — 공장 · 믹서 짝 18 개로 12-09 하루에 51 줄 · 원장 mix_lot | `mix_lot` |
| 설비관리 › 비가동실적 등록 및 조회 | `m310300020` `WK/m310300020.xfdl` | eqpnon find init seleqp seleqp1 | delete delete2 procTimeUpd repeat_save save savezc | mes-only | 설비마다 비가동 시각 · 사유 — SAP 설비(EQUI)는 분석계에 없고 생산오더에는 비가동이 없다 | `downtime` |
| 설비관리 › 성형실적자동수집결과 조회 | `m310100100` `WK/m310100100.xfdl` | find init init2 |  | mes-only | 프레스 한 번 가압마다의 타격 압력 곡선 — 자동수집이 있는 프레스 넷으로 12-09 하루에 1,505 줄 · 원장 press_hits | `press_hits` |
| 설비관리 › 설비가동시간조회 | `m310300010` `WK/m310300010.xfdl` | find find_group init |  | mes-only | 설비마다 그 날의 달력 · 가동 · 비가동 시간 · 가동률 — SAP 에 없다 | `run_hours` |
| 모니터링 › 조업실적 ERP전송오류 조회 | `m310100310` `WK/m310100310.xfdl` | find init | cmpl cnlResend psend send | not-relevant | ERP 전송 오류 모니터링 |  |
| 모니터링 › 성형일품실적 모니터링 | `m310100400` `WK/m310100400.xfdl` | find init |  | not-relevant | 성형 일품 실적 모니터링 화면 |  |
| 모니터링 › 공정별 Scrap처리현황 | `m310100650` `WK/m310100650.xfdl` | findMain init |  | mes-only | 공장 · 공정 · 설비 · 자재마다 생산 매수와 스크랩 매수 · 무게 — 스크랩을 공정 · 설비로 가르는 것은 MES 에만 있다 · 12-09 하루에 28 줄 · 원장 scrap_process | `scrap_process` |

### 원재료관리

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 기준관리 › 원료 안전재고 관리 기준  | `p110100140` `MT/p110100140.xfdl` | find find2 init | ds_find1 proc save | unverified | 원료 안전 재고 기준 — MES 1,334 줄(원료마다 안전재고 수량 · 일수). SAP MARC.EISBE 는 읽히고 0 보다 큰 줄이 2,273(RAW 224 · RAWT 35 · GSM 727 · PRO 916 · SEMI 286). 남은 것: MES 원료 코드의 안전재고 수량을 MARC.EISBE(P100)와 값으로 맞춰 같으면 in-sap |  |
| 기준관리 › 신내화 원료명 기준 | `m510100150` `MT/m510100150.xfdl` | find grid01 init | save | mes-only | 신내화 원료 품목명 기준 — 12-11 에 18 줄 · 원장 new_mtrl_name | `new_mtrl_name` |
| 원료사용계획 › 월 사용계획 | `b110200130` `MT/b110200130.xfdl` | detail find init init2 init3 |  | mes-only | 월 원료 사용계획(자재마다 재고 · 소요) — 계획 달마다 받아 12-11 에 491 줄 · 원장 month_material_plan | `month_material_plan` |
| 원료사용계획 › 월 원료사용계획량 산출 | `b110200170` `MT/b110200170.xfdl` | find init |  | write-only | 월 원료 사용계획량 산출 |  |
| 원료사용계획 › 일 사용계획 | `p110100130` `MT/p110100130.xfdl` | find find2 find3 init init2 | proc_raw | not-relevant | 일 원료 계획 — 2022 년 계획 하나뿐이다 |  |
| 자재 입고/출고 › 원료입고처리(내화물) | `m110100070` `MT/m110100070.xfdl` |  |  | write-only | 원료 입고 처리 |  |
| 자재 입고/출고 › 원료출고요청 | `m110100020` `MT/m110100020.xfdl` | find init init2 init4 init5 | checkStr save update | write-only | 원료 출고 요청 |  |
| 자재 입고/출고 › 원료출고처리 | `m110100030` `MT/m110100030.xfdl` |  |  | write-only | 원료 출고 처리 |  |
| 자재 입고/출고 › 자재 보관위치 이동 | `m110100100` `MT/m110100100.xfdl` |  |  | write-only | 자재 보관 위치 이동 |  |
| 자재 입고/출고 › 자재별 출고처리 | `m310100010` `MT/m310100010.xfdl` | init init2 rel1 rel2 rel3 m31common&Find_ClsgDate | cancel find find2 save strWrhs | write-only | 자재별 출고 처리 |  |
| 자재 입고/출고 › 자재 출고 | `m310100015` `MT/m310100015.xfdl` | init init1 init2 rel3 m31common&Find_ClsgDate | m310100010&cancle m310100010&save m310100010&send find find2 save | write-only | 자재 출고 |  |
| 자재 입고/출고 › 자재무상입고처리(파연화.폐기물,기초재고) | `m110100170` `MT/m110100170.xfdl` | find grid1 init init2 | save | write-only | 자재 무상 입고 처리 |  |
| 자재 입고/출고 › 불량 내화물 파연와 입고처리 | `m110100040` `MT/m110100040.xfdl` |  |  | write-only | 불량 내화물 파연와 입고 처리 |  |
| 신내화공장 › 파연와 계근정보 수신품 신내화 입고처리(포스코..) | `m110100150` `MT/m110100150.xfdl` | find init | save | write-only | 파연와 계근 정보 수신품 입고 처리 |  |
| 신내화공장 › 신내화 원료구매요청 | `m110100060` `MT/m110100060.xfdl` | find init | trans transCancel | write-only | 신내화 원료 구매 요청 — 요청은 SAP 구매요청(EBAN)으로 간다 |  |
| 재고현황 › 내화물 공정별 상세재고 조회 | `m310100300` `MT/m310100300.xfdl` | init | find find2 | live | 팔레트마다 지금 공정 · 진도 · 저장 창고 — SAP 창고 재고(MARD)는 자재 · 창고의 합뿐이라 팔레트 · 공정이 없다 | `wip_stock` |
| 재고현황 › 보관위치별재고현황_Map | `m110100010` `MT/m110100010.xfdl` | init |  | unverified | 보관 위치별 재고 지도 — 화면 파일이 204 바이트뿐이라 서버 조회가 없다. 남은 것: 화면을 한 번 열어 조회가 없는 빈 화면인지 보고, 그러면 not-relevant |  |
| 재고현황 › 공장/공정별재고현황 | `m110100090` `MT/m110100090.xfdl` | find init |  | unverified | 공장 · 공정별 재고 현황 — MES 35 줄(공장마다 공정 단계별 재고 수량과 합). 남은 것: 같은 날 wip_stock 을 공장 · 공정으로 합한 값과 맞춰 같으면 wip_stock 을 가리켜 live |  |
| 재고현황 › 자재상세재고조회 | `m110100080` `MT/m110100080.xfdl` | ? init init02 init03 init04 initG |  | unverified | 자재 상세 재고 — 자재 하나씩 조회되는 화면이다. 남은 것: 자재 조건을 비우면 줄이 오는지 보고, 안 오면 한 건 조회 화면으로 원장 없이 가름만 정한다(재고 줄은 wip_stock · quality_stock 이 든다) |  |
| 재고현황 › 원료공급사별입출고현황 | `m110100050` `MT/m110100050.xfdl` | find init |  | in-sap | 원료 공급사별 입출고 — SAP 자재 이동이 원본이다(줄 단위로 견주지 않았다) (SAP: MSEG · MKPF) |  |
| 재고현황 › 자재별입출고현황 | `m110100130` `MT/m110100130.xfdl` | find1 find2 init init1 init2 init3 init4 |  | in-sap | 자재별 입출고 — SAP 자재 이동이 원본이다(줄 단위로 견주지 않았다) (SAP: MSEG · MKPF) |  |
| 재고현황 › 자재상세입출고이력 | `m110100180` `MT/m110100180.xfdl` | find init init1 init2 init3 initA initA1 initG |  | mes-only | 팔레트 입출고 한 건마다의 상세 이력 — 12-09 하루에 2,698 줄 · 원장 material_moves | `material_moves` |
| 재고현황 › 보관기간별재고조회 | `m110100140` `MT/m110100140.xfdl` | find1qty find1wgt find2qty find2wgt init init02 init03 init04 init05 initG |  | live | 자재마다 보관 기간 구간(2 일 · 5 일 · … · 1 년 넘음)의 지금 수량 — SAP 에는 기간 구간이 없다 · 공장마다 14 번에 서버가 5 분 남짓이라 원장으로 안 받는다 | `stock_age` |
| 재고현황 › 장기재고사유등록 | `m110100160` `MT/m110100160.xfdl` | find findDetail init init02 init03 init04 initG | save | write-only | 장기 재고 사유 등록 |  |
| 재고현황 › 재고현황 | `m310100580` `MT/m310100580.xfdl` | find init | m310100380&lvl2_rqst | live | 자재 · 저장 창고마다 MES 수량과 SAP 수량을 나란히 — 두 값의 어긋남은 MES 에만 있다 | `stock_status` |

### 출하관리

| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |
|---|---|---|---|---|---|---|
| 차량등록 › 출하차량등록 | `m510100020` `SH/m510100020.xfdl` | find init | save | write-only | 출하 차량 등록 |  |
| 차량등록 › 출하차량 배차 현황 및 등록 | `m510100040` `SH/m510100040.xfdl` | find init | delete save | write-only | 출하 차량 배차 등록 |  |
| 출하처리 › 출하오더 조회 | `m510100010` `SH/m510100010.xfdl` | find init | check lmove save11 update1 update10 | in-sap | 출하 오더 — SAP 납품 문서가 원본이다(줄 단위로 견주지 않았다) (SAP: LIKP · LIPS) |  |
| 출하처리 › 제품상차실적 등록 | `m510100060` `SH/m510100060.xfdl` | init init2 | cancel cancel2 find outpro save savezc | write-only | 제품 상차 실적 등록 |  |
| 출하처리 › 사내운송입고처리 | `m510100160` `SH/m510100160.xfdl` | find init init02 listsub vltn_cnt | decide getMtrlNo | write-only | 사내 운송 입고 처리 |  |
| 출하처리 › 출하운송실적 수정 | `m510100240` `SH/m510100240.xfdl` | find init | save | write-only | 출하 운송 실적 수정 |  |
| 출하처리 › 기간별 출하된 Pallet 조회 | `m510100330` `SH/m510100330.xfdl` | find findMtrl init |  | mes-only | 기간에 출하된 팔레트 — 12-09 하루에 531 줄 · 원장 shipped_pallets | `shipped_pallets` |
| 출하처리 › 제품상차실적 등록(엑셀업로드) | `m510100100` `SH/m510100100.xfdl` |  | find save upload | write-only | 제품 상차 실적 엑셀 올리기 |  |
| 소싱품 입고 › 소싱품 통관 및 입고 | `m510400020` `SH/m510400020.xfdl` | find init init2 | cancel excelsave excelsave_dmstc | write-only | 소싱품 통관 및 입고 |  |
| 소싱품 입고 › 소싱품 자사입고 조회 및 처리 | `m510400180` `SH/m510400180.xfdl` | find init init01 init02 vltn_cnt | cancel decide del ingcancel l2send print test m510400180dmstc&cancel m510400180dmstc&decide | write-only | 소싱품 자사 입고 처리 |  |
| 반품,위탁품 입고 › 반품 가용재고 처리 | `m510100120` `SH/m510100120.xfdl` | find find1 init init01 init02 | sapsend | write-only | 반품 가용 재고 처리 |  |
| 반품,위탁품 입고 › 제품반품,위탁품 입고등록 및 처리 | `m510100200` `SH/m510100200.xfdl` | find find2 init init01 | cancel decide paldelete print rawdelete | write-only | 반품 · 위탁품 입고 등록 |  |
| 운송비정산 › 납품처별 운송단가 조회 | `m510100250` `SH/m510100250.xfdl` | find init | receive | not-relevant | 납품처별 운송 단가 — 운송비 정산 |  |
| 운송비정산 › 운송비조회 및 정산 | `m510100260` `SH/m510100260.xfdl` | find findsum init | create decide save | not-relevant | 운송비 조회 및 정산 |  |
| 제품검사관리 › 공정불량품 물류처리 | `m510300010` `SH/m510300010.xfdl` | ? find | ? save | write-only | 공정 불량품 물류 처리 |  |
| 제품검사관리 › 공정불량품 물류 관리(성형LotNo) | `m510300020` `SH/m510300020.xfdl` | find init init1 | save | write-only | 공정 불량품 물류 관리(성형 Lot) |  |
| 제품검사관리 › 공정불량품 물류 관리(소싱품) | `m510300030` `SH/m510300030.xfdl` | find init init1 | save | write-only | 공정 불량품 물류 관리(소싱품) |  |
| 제품검사관리 › 공정불량품 물류 관리(팔레트) | `m510300050` `SH/m510300050.xfdl` | init | find save | write-only | 공정 불량품 물류 관리(팔레트) |  |
| 명세표관리 › 거래명세표 | `m510100290_new` `SH/m510100290_new.xfdl` | m510100290&defind m510100290&find m510100290&init |  | not-relevant | 거래명세표 출력 |  |
| 명세표관리 › 수마그 거래명세표 | `m510100320` `SH/m510100320.xfdl` | find init | save | not-relevant | 수마그 거래명세표 출력 |  |
| 자동화창고 › 입고요청조회 및 입고처리 | `m510600011` `SH/m510600011.xfdl` | m510600010&init2 m510600010if&find |  | not-relevant | 자동화 창고 입고 처리 |  |
| 자동화창고 › 출고 이전전기 | `m510600100` `SH/m510600100.xfdl` |  | cancel confirm save search | not-relevant | 자동화 창고 출고 이전 전기 |  |
| 자동화창고 › 출고요청조회 및 출고처리 | `m510600031` `SH/m510600031.xfdl` |  | m510600030&search m510600041ifpop&TempToRcp | not-relevant | 자동화 창고 출고 처리 |  |
| 자동화창고 › RCP 에러처리 | `m510600051` `SH/m510600051.xfdl` |  | m510600050if&? m510600050if&search | not-relevant | 자동화 창고 RCP 오류 처리 |  |
| 자동화창고 › 재고조회 | `m510600060` `SH/m510600060.xfdl` | find findNoUsed init |  | not-relevant | 자동화 창고 기계의 재고 |  |
| 자동화창고 › 작업진행 모니터링 | `m510600071` `SH/m510600071.xfdl` | m510600070if&init | m510600070&updateReasonReq m510600070if&search2 m510600070if&searchT999 | not-relevant | 자동화 창고 작업 진행 모니터링 |  |
| 자동화창고 › 이력조회 | `m510600080` `SH/m510600080.xfdl` | init | search search2 | not-relevant | 자동화 창고 이력 |  |
| 자동화창고 › 에러History | `m510600091` `SH/m510600091.xfdl` | m510600090&init | m510600090&search m510600090&search3 | not-relevant | 자동화 창고 오류 이력 |  |
| 자동화창고 › 반입수량 처리 | `m510600110` `SH/m510600110.xfdl` | init | find save | not-relevant | 자동화 창고 반입 수량 처리 |  |
| 모니터링 › ERP I/F 모니터링 | `m510100350` `SH/m510100350.xfdl` | searchInit | search searchDetail searchFormat | not-relevant | ERP 연계 모니터링 |  |
| 모니터링 › 출하진행정보조회 | `m510100300` `SH/m510100300.xfdl` | find init init1 | delete psend resend | unverified | 출하 진행 정보 — 조회는 find(기간 P_FMDT ~ P_TODT · 상태 P_STATUS)이고 줄은 안 쟀다. 남은 것: 하루 기간으로 한 번 받아 줄과 열을 보고, 출하의 지금 진도면 live · SAP 출하(LIPS)와 같으면 in-sap |  |
| 모니터링 › 저장창고별 재고 품질 추적(출하) | `m510100340` `SH/m510100340.xfdl` | ? |  | unverified | 저장 창고별 재고 품질 추적(출하) — m310100610 과 같은 조회(findP · findS)에 자재 코드 조건(P_ERP_MTRL_CD0 ~ 29)만 더한 꼴이다. 남은 것: 자재 조건을 비운 답이 quality_stock_p · quality_stock_s 와 같은 줄이면 그 원장을 가리켜 live |  |
