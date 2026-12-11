# MES 원장 목록

SQL 을 짜기 전에 읽는다 — 고를 원장의 「한 줄」과 키부터 보고, 다른 원장과 이을 때는 「잇는 열」에서 그 열이 든 원장을 찾는다. 키는 받은
줄에서 잰 것이라, 키보다 적은 열로 이으면 줄이 곱으로 분다. 빈 칸 몫은 5% 이상인 열만 적는다. 이 글은 `mes.py catalog` 가 받아 둔 원장에서
짓는다 — 손으로 고치지 않는다.

## 원장

### `press_map` — 자재별 생산설비유형

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `lead_time` — 제품별 소요공기기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `lot_size` — 자재별 생산LOT량 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `capacity` — 설비별 생산능력 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `equip_spec` — 설비/규격 처리능력

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `spec_group` — 자재별 규격그룹 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `lot_group` — 주간계획 Lot Group 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `shift_pattern` — 설비별 근무형태 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `work_std` — 작업지시기준(B7,소성)

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `customer_usage` — 거래처별 내화물 사용현황

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `customer_equip` — 납품처(전로) 설비관리

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `converter_profile` — 전로 Profile

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `shift_type` — 가동 형태 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `crush_tank_mtrl` — 분쇄 탱크별 자재코드 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `mix_pattern` — 혼련공정Pattern기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `mgt_dly_mtrl` — 재고관리 자재 현황

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `wrhs_map` — 저장창고관리 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `new_mtrl_name` — 신내화 원료명 기준

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `orders` — 주문 등록 및 조회

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `order_progress` — 재료별 진행현황 조회

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `wip_stock` — 내화물 공정별 상세재고 조회

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `furnace_stock` — 로내 재고 현황

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `stock_status` — 재고현황

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `stock_age` — 보관기간별재고조회

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `equip_run_plan` — 설비 가동 계획

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `unshaped_plan` — 부정형 주간계획 편성

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `month_material_plan` — 월 사용계획

- 받은 날 20261211 ~ 20261211(1 날 · 491 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 원료 자재(ERP_MTRL_CD)마다 기준월(P_YYYYMM 열)부터 네 달의 계획 · 사용 · 발주 수량이다 — QUAN · REQU 의 접미(없음 · 1 · 2 · 3)는 기준월 + 0 ~ 3 달이다. 기준월마다 계획판이 따로라 줄 수가 다르고, 기준월을 비우면 0 줄이다. 기준월은 화면에서 사람이 치는 칸(기본 이번 달)이라 init 에 달 목록이 없어, 받는 날의 달부터 네 달을 받는다(12-11 에 202612 ~ 202702 는 줄이 있고 202703 은 아직 0 줄) — 줄에 P_YYYYMM 열이 붙는다
- 열: `ERP_MTRL_CD` 글 234 · `MTRL_PRTCLS` 글 233 · `SFTY_STK_WGT` 값 1 · `PROC_QTY` 값 1 · 빈 칸 73% · `STOCK_QTY` 값 97 · 빈 칸 73% · `TSTOCK_QTY` 값 97 · 빈 칸 73% · `QUAN_YYMM` 값 184 · 빈 칸 52% · `QUAN1_YYMM` 값 85 · 빈 칸 74% · `QUAN2_YYMM` 값 82 · 빈 칸 74% · `QUAN3_YYMM` 값 0 · 빈 칸 100% · `REQU_YYMM` 값 93 · `REQU1_YYMM` 값 1 · `REQU2_YYMM` 값 1 · `REQU3_YYMM` 값 1 · `ORD1_QTY` 값 4 · 빈 칸 99% · `ORD2_QTY` 값 1 · 빈 칸 99% · `ORD3_QTY` 값 1 · 빈 칸 99% · `SHIP_QTY` 값 0 · 빈 칸 100% · `PORT_QTY` 값 0 · 빈 칸 100% · `CUSTOM_QTY` 값 0 · 빈 칸 100% · `P_YYYYMM` 글 3(202612 · 202701 · 202702)

### `supply_ship_plan` — 일일공급품 출하계획

- 받은 날 20261211 ~ 20261211(1 날 · 1,402 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 계획편성월(SHP_PLAN_CMPSTN_YYMM)마다 영업담당 × 납품처 × 자재의 출하계획 한 줄씩이다(MM1 ~ 3_SHP_PLAN_CNT 는 그 달부터 석 달의 계획 수량). 월을 비우거나 「%」 로 주면 0 줄이고, 아직 편성이 안 된 달도 0 줄이다 — 받는 날의 달과 그 앞 두 달을 받는다(편성은 달이 지난 뒤 서서 12-11 에 최신 편성이 202611 이고 202612 는 0 줄이다 · 화면 콤보 init 의 ds_ShpPlanCmpstnYyMm 은 2019 년부터 85 달을 다 내서 열쇠로 안 쓴다). 같은 답의 집계(ds_Summary) · 납품처(ds_DelvgList) 표는 안 받는다
- 열: `SEQ` 값 701 · `CHK` 글 0 · 빈 칸 100% · `SHP_PLAN_CMPSTN_YYMM` 글 2(202610 · 202611) · `ORD_RQST_CHRGR` 글 4(222214 · 223057 · 223058 …) · `REG_SEQ` 값 269 · `PLNT_TP` 글 1(P100) · `ERP_MTRL_CD` 글 439 · `MTRL_CD` 글 409 · `PRTNR` 글 4 · `DELVG_ADDR` 글 19 · `PROD_GR_CD` 글 7(10 · 20 · 21 …) · `MKG_OP_CD` 글 4(: · A:재생산GS품 · O:GS품 …) · `MTRL_PTRN_TP` 글 4(: · GSM:상품 · PGSM:가공상품 …) · `NET_WGT` 값 266 · `MTRL_QLT` 글 74 · `SIGN_CD` 글 309 · `SFTY_STK_QTY` 값 30 · 빈 칸 95% · `MM1_SHP_PLAN_CNT` 값 147 · 빈 칸 8% · `MM2_SHP_PLAN_CNT` 값 151 · 빈 칸 8% · `MM3_SHP_PLAN_CNT` 값 150 · 빈 칸 13% · `ERR_CD` 글 3(CM · CP · ST) · 빈 칸 94% · `ERR_MSG` 글 6(CM : 입력된 01월 출하계획 수량이 전월에 등록된 출하계획 수량보다 너무 작습니다.(미달 허용범위 : 30%) · CM : 입력된 12월 출하계획 수량이 전월에 등록된 출하계획 수량보다 너무 작습니다.(미달 허용범위 : 30%) · CP : 입력된 01월 출하계획 수량이 전월에 등록된 출하계획 수량보다 너무 큽니다.(초과 허용범위 : 30%) …) · 빈 칸 94% · `CRTN_DT` 글 8(2026-10-15 08:23 · 2026-10-22 07:59 · 2026-10-22 08:36 …) · `CRTN_EMP_NO` 글 4 · `ORD_GRNT_APRV_FG` 글 1(Y) · 빈 칸 23% · `ORD_GRNT_APRV_DT` 글 4(2026-10-22 08:36 · 2026-11-19 08:18 · 2026-11-19 11:05 …) · 빈 칸 94% · `ORD_GRNT_APRV_EMP_NO` 글 3 · 빈 칸 94% · `ORD_GRNT_DT` 글 7(2026-10-15 08:24 · 2026-10-22 08:37 · 2026-10-22 08:57 …) · 빈 칸 23% · `ORD_GRNT_EMP_NO` 글 3 · 빈 칸 23% · `ORD_NO_1` 글 301 · 빈 칸 79% · `ORD_NO_2` 글 0 · 빈 칸 100% · `ORD_NO_3` 글 0 · 빈 칸 100% · `FNL_ADJST_DT` 글 9(2026-10-15 08:24 · 2026-10-22 07:59 · 2026-10-22 08:37 …) · `FNL_ADJST_EMP_NO` 글 4 · `P_SHP_PLAN_CMPSTN_YYMM` 글 2(202610 · 202611)

### `quality_stock_p` — 저장창고별 재고 품질 추적

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `quality_stock_s` — 저장창고별 재고 품질 추적

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `downtime` — 비가동실적 등록 및 조회

- 받은 날 20261210 ~ 20261210(1 날 · 45 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `ROW_ID`
- 열: `CHK` 글 0 · 빈 칸 100% · `PRDN_FAC_CD` 글 3(101 · 102 · 103) · `MKG_OP_CD` 글 3(C · F · M) · `EQP_CD` 글 22 · `EQP_NM_V` 글 22 · `EQP_NM` 글 22 · `EQP_NONOP_DT` 글 1(2026-12-10) · `EQP_NONOP_CD` 글 6(0000 · 7006 · 7012 …) · `EQP_NONOP_NM_V` 글 5(계획_공정휴지_생산조정휴지 · 계획_교체휴지_금형교체 · 비계획_공정장애_원재료 수급지연 …) · 빈 칸 11% · `EQP_NONOP_NM` 글 6(0000 : 미입력 · 7006 : 계획_공정휴지_생산조정휴지 · 7012 : 계획_교체휴지_금형교체 …) · `FROM_HOUR` 글 20 · `TO_HOUR` 글 18 · `REQ_MI` 값 18 · `AP_FROM_DT` 글 16 · 빈 칸 64% · `AP_TO_DT` 글 15 · 빈 칸 67% · `RMRK` 글 0 · 빈 칸 100% · `PLNT_TP` 글 1(P100) · `EQP_PTRN_CSF` 글 6(550 · 560 · 570 …) · `ROW_ID` 글 45 · `SET_COLOR` 글 0 · 빈 칸 100% · `RPT_NONOP_FG` 글 3(1 · 2 · 3) · `STUS_TP` 글 1(실적) · `INSERT_EMP_NO` 글 6 · `INSERT_EMP_NM` 글 4 · 빈 칸 20% · `MTL_POS` 글 1(A) · `EQP_NONOP_SEQ_NM` 글 3(비가동코드등록 · 휴지시작 · 휴지종료) · `TC_RCV_DATE` 글 16 · 빈 칸 64% · `EQP_NONOP_CD_OLD` 글 6(0000 · 7006 · 7012 …)

### `run_hours` — 설비가동시간조회

- 받은 날 20261210 ~ 20261210(1 날 · 190 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `PRDN_FAC_CD` + `MKG_OP_CD` + `EQP_CD`
- 알려진 문제: 설비마다 그 날의 달력 시간 · 가동 · 비가동 시간 · 가동률이다. 줄에 날 열이 없고, 날 범위는 설비마다 그 기간을 더한 한 줄(시간은 합 · 가동률은 다시 셈한 값)을 내니 하루씩 받는다.
- 열: `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 14 · `MKG_OP_CD` 글 24 · `EQP_PTRN_CSF` 글 36 · `EQP_CD` 글 147 · `EQP_OP_CLNDR_TM` 값 2 · `EQP_OP_HOUR` 값 9 · `EQP_NONOP_HOUR` 값 8 · `PERC` 값 8 · `EQP_STD_OP_PROD_WGT` 값 47

### `furnace_load` — 로내 적재실적 조회

- 받은 날 20261210 ~ 20261210(1 날 · 161 줄) · 받은 날 가운데 오늘부터 3 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `MTRL_NO` + `LD_NO`
- 알려진 문제: 공정(건조 D · 소성 S)마다 받는다 — 공정을 비우면 0 줄이다. 날 열 LD_CMPLTN_DT 는 「26-12-01」 꼴이다
- 열: `MKG_FAC_CD` 글 2(01 · 02) · `MKG_OP_CD` 글 2(D · S) · `MKG_OP_NM` 글 2(건조 · 소성(T/K)) · `PRDN_FAC_CD` 글 2(101 · 103) · `PRDN_FAC_NM` 글 2(B123소성공장 · B67불소성공장) · `LD_CMPLTN_DT` 글 1(26-12-10) · `CAR_NO` 글 34 · 빈 칸 19% · `LD_NO` 글 76 · `MTRL_CD` 글 17 · `ERP_MTRL_CD` 글 26 · `MTRL_NO` 글 157 · `SCRP_EA` 값 1 · `LD_EA` 값 29 · `NET_WGT` 값 16 · `PRDN_WGT` 값 38 · `MTRL_QLT` 글 10(DBH-4-2 · DBH-4-2L · DBH-F2T …) · `SIGN_CD` 글 17 · `PRTNR` 글 6 · `WK_PRSN` 글 0 · 빈 칸 100% · `REG_DT` 글 45 · `P_MKG_OP` 글 2(D · S)

### `weekly_plan` — 성형 주간계획 편성(주간계획 줄)

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `work_orders` — 성형 작업지시 조회

- 받은 날 20261210 ~ 20261210(1 날 · 196 줄) · 받은 날 가운데 오늘부터 2 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 작업지시 번호(제조공장 × 날 × 근무조)마다 설비 × 자재 × 주간계획 로트 한 줄씩이다 — 지시 매수 · 실적 매수 · 소요 혼련량. 번호 읽기(wkindtno)는 한 번에 번호 하나이고 공장 · 근무조의 「전체」 · 날 범위가 안 통해, 번호를 낸 근무조(24 · 25)만 돌린다 — 근무조 콤보의 나머지(15 · 10 · 11 · 12)는 번호가 없다. 새 근무조가 번호를 내면 화면의 근무조 콤보(init)에서 더한다. 더 묶는 길은 없다(2026-12-11 잼) — 공장 정확 · 근무조 % · 빈값 · %% 도 None 이고, 본 읽기(find)는 부분 번호(SO261209%) · 빈값이 0 줄이라 번호마다 보낸다. 번호 고르기 팝업의 날 범위 조회(findpop)는 번호를 빠뜨려 열쇠로 못 쓴다 — 12-08 ~ 09 에 SO26120802 · BU26120902 가 없고 12-01 ~ 09 에는 18 개 가운데 2 개만 온다. 공장 %% 는 0 줄
- 열: `CHK` 글 0 · 빈 칸 100% · `WK_INDT_NO` 글 5(BU26121001 · BU26121002 · CP26121001 …) · `WKLY_PLAN_NO` 글 3(BU26120701 · CP26121001 · SO26120901) · `WKLY_PLAN_LOT_NO` 글 106 · `EQP_CD` 글 15 · `EQP_NM` 글 15 · `EQP_SEQ` 값 15 · `MTRL_CD` 글 103 · `ERP_MTRL_CD` 글 103 · `SINT_LD_TP` 글 3(D · T · Z) · `WKLY_CMPSTN_EA` 값 64 · `WKLY_RST_EA` 값 44 · `WKLY_MOD_EA` 값 73 · `INDT_EA` 값 84 · `INIT_RST_EA` 값 28 · `INDT_WGT` 값 112 · `REQ_KNEAD_WGT` 값 119 · `SPCLY_FCTS` 글 4(#04 · #05 · 2제강 표기 …) · 빈 칸 97% · `WK_INDT_DT` 글 24 · `PRTY_RNK` 값 59 · `OCR_TP` 글 2(1 · 2) · `WK_CMP_CD` 글 2(5068101452 · 5068123529) · `WK_CMP_NM` 글 2((주)성호기업 · (주)포스코켐텍) · `SEQ_NO` 값 15

### `press_hits` — 성형실적자동수집결과 조회

- 받은 날 20261209 ~ 20261209(1 날 · 1,505 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 프레스(성형 설비)마다 한 번 눌릴 때의 타격 압력 곡선(HIT_PRSR1 ~ 20)을 든다 — 설비를 비우면 0 줄이라 설비마다 받고, 자동수집이 있는 프레스 넷만 받는다(화면의 설비 콤보가 내는 나머지 프레스는 0 줄 — 쉬던 프레스가 다시 돌면 콤보에서 더한다). 한 줄이 한 번의 가압이라 프레스 하나가 하루 수백 줄이다(아홉 날에 가장 많은 곳이 5 천 줄 남짓)
- 열: `WK_DAY` 글 1(20261209) · `WK_TIME` 글 1,490 · `WK_DT` 글 1,490 · `EQP_CD` 글 4(102110 · 102464 · 103090 …) · `EQP_NM` 글 4(B5 성형 1002 VFP · B5 성형 1500 VFP · B6성형 2500 VOP …) · `MTL_POS` 글 1(A) · `ERP_MTRL_CD` 글 4(F25FR-12602E-PH16 · F63FL-41001-PH24 · FM26F-12604-KY14 …) · `EQP_NONOP_DT` 글 1(20261209) · `FROM_HOUR` 글 1,044 · `TO_HOUR` 글 1,044 · `REQ_MI` 값 25 · `HIT_PRSR1` 값 57 · `HIT_PRSR2` 값 131 · `HIT_PRSR3` 값 176 · `HIT_PRSR4` 값 187 · `HIT_PRSR5` 값 188 · `HIT_PRSR6` 값 173 · `HIT_PRSR7` 값 147 · `HIT_PRSR8` 값 127 · `HIT_PRSR9` 값 118 · `HIT_PRSR10` 값 112 · `HIT_PRSR11` 값 61 · `HIT_PRSR12` 값 33 · `HIT_PRSR13` 값 15 · `HIT_PRSR14` 값 13 · `HIT_PRSR15` 값 1 · `HIT_PRSR16` 값 1 · `HIT_PRSR17` 값 1 · `HIT_PRSR18` 값 1 · `HIT_PRSR19` 값 1 · `HIT_PRSR20` 값 1 · `VCM` 값 0 · 빈 칸 100% · `INSERT_EMP_NO` 글 3 · `WKLY_PLAN_LOT_NO` 글 1(261130P0027) · 빈 칸 90% · `INSERT_EMP_NM` 글 1 · 빈 칸 21% · `P_EQP_CD` 글 4(102110 · 102464 · 103090 …)

### `scrap_process` — 공정별 Scrap처리현황

- 받은 날 20261209 ~ 20261209(1 날 · 28 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 생산공장 × 공정 × 설비 × 자재 × 날마다 생산 매수 · 스크랩 매수와 무게를 든다 — 생산공장을 비우면 0 줄이라 줄이 오는 공장(101 · 102 · 103 · 120)마다 받고, 공정은 빈 글자여야 줄이 온다(「%%」 는 0 줄).
- 열: `PRDN_FAC_NM` 글 3(B123소성공장 · B45불소성공장 · B67불소성공장) · `MKG_OP_NM` 글 3(선별 · 성형 · 포장) · `EQP_NM` 글 7(B1성형 1603 OP · B7 성형 #1 2500T VOP(Laeis) · B7 성형 #2 2500T VOP(Laeis) …) · `PRDN_VRSN_CD` 글 9(F163 · F725 · F736 …) · `WK_DT` 글 1(2026-12-09) · `MTRL_QLT` 글 14 · `SIGN_CD` 글 26 · `PRTNR` 글 5 · `NET_WGT` 값 25 · `PRDN_QTY` 값 26 · `PRDN_WGT` 값 28 · `SCRP_QTY` 값 12 · `SCRP_WGT` 값 28 · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 2(01 · 02) · `PRDN_FAC_CD` 글 3(101 · 102 · 103) · `MKG_OP_CD` 글 3(F · P · Q) · `EQP_CD` 글 7(102540 · 103414 · 103727 …) · `SCRP_TP_NM` 글 1( : ) · `P_PRDN_FAC` 글 3(101 · 102 · 103)

### `sinter_emit` — 소성 배출실적 조회

- 받은 날 20261209 ~ 20261209(1 날 · 69 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 소성로 배출 한 건씩 — 적재번호(LD_NO) × 대차(CAR_NO) × 자재마다 적재 매수 · 무게다. 「전체」(P_FIND_TP1 = T)로 받아야 줄이 온다(S 는 자사재 한정이라 0 줄이다). 모든 열이 같은 줄이 여럿 든다 — 줄 수를 그대로 세지 말고 DISTINCT 로 센다. 배출일 열은 「26-12-09 13:01」 꼴이다
- 열: `CHRGNG_EQP_CD` 글 1(103740) · `CHRGNG_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `MTRL_CD` 글 15 · `ERP_MTRL_CD` 글 15 · `WKLY_PLAN_LOT_NO` 글 19 · `LD_CMPLTN_DT` 글 2(26-12-04 · 26-12-05) · `CHRGNG_CMPLTN_DT` 글 2(26-12-04 · 26-12-05) · `EMIT_CMPLTN_DT` 글 10(26-12-09 01:02 · 26-12-09 03:26 · 26-12-09 05:50 …) · `LD_EA` 값 33 · `NET_WGT` 값 15 · `PRDN_WGT` 값 41 · `MTRL_QLT` 글 8(DB-8 · DBE-1 · DBH-4-1 …) · `SIGN_CD` 글 15 · `PRTNR` 글 5 · `CAR_NO` 글 10 · `LD_NO` 글 10(TK261203404 · TK261203405 · TK261204003 …) · `WK_PRSN` 글 0 · 빈 칸 100% · `REG_DT` 글 10(26-12-04 15:02 · 26-12-04 17:31 · 26-12-04 17:44 …)

### `sinter_temp` — 소성 온도실적 조회

- 받은 날 20261209 ~ 20261209(1 날 · 69 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 소성로 배출 한 대차마다 적재번호 · 대차 번호 · 적재 매수 · 입 · 출 시각 · 로내 체류 시간을 든다 — 온도 열(FCE_IN_FLD_TEMP1 ~ 50)은 늘 비어 있다. 날 열 EMIT_CMPLTN_DT 는 「26-12-01 01:01」 꼴이다
- 열: `LD_NO` 글 10(TK261203404 · TK261203405 · TK261204003 …) · `CHRGNG_EQP_CD` 글 1(103740) · `CHRGNG_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `CAR_NO` 글 10 · `MTRL_CD` 글 15 · `WKLY_PLAN_LOT_NO` 글 19 · `LD_EA` 값 33 · `MTRL_QLT` 글 8(DB-8 · DBE-1 · DBH-4-1 …) · `SIGN_CD` 글 15 · `CHRGNG_CMPLTN_DT` 글 10(26-12-04 15:02 · 26-12-04 17:31 · 26-12-04 17:44 …) · `EMIT_CMPLTN_DT` 글 10(26-12-09 01:02 · 26-12-09 03:26 · 26-12-09 05:50 …) · `FCE_IN_STY_HOUR` 값 1 · `FCE_IN_FLD_TEMP1` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP2` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP3` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP4` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP5` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP6` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP7` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP8` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP9` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP10` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP11` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP12` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP13` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP14` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP15` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP16` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP17` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP18` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP19` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP20` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP21` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP22` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP23` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP24` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP25` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP26` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP27` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP28` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP29` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP30` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP31` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP32` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP33` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP34` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP35` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP36` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP37` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP38` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP39` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP40` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP41` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP42` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP43` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP44` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP45` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP46` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP47` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP48` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP49` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP50` 값 0 · 빈 칸 100%

### `sort_fired` — 선별 실적물류 추적

- 받은 날 20261209 ~ 20261209(1 날 · 50 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 소성품의 선별 결과를 거슬러 추적한다 — 소성(S_) · 건조(D_) · 성형(F_) 설비 · 대차 · 적재번호 · 시각에 선별 매수 · 무게(TRANS · ABNOR · PTYPE_A ~ J · BAD_*)가 한 줄에 든다. 줄에 선별 작업일 열이 없고, 날 범위는 같은 줄을 여러 날에 걸쳐 선별한 매수를 한 줄로 더해 내니 하루씩 받는다. 시각 열(CRTN_DT 는 성형 · D_ · S_ 는 건조 · 소성)은 선별 날이 아니라 그 앞 공정의 시각이다. 하루에 2 초가 보통이나 서버가 바쁘면 30 초. 불소성품은 sort_unfired
- 열: `FIND_UNIT_TP` 글 1(EA) · `S_EQP_CD` 글 1(103740) · `S_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `S_CAR_NO` 글 10 · `S_LD_NO` 글 10(TK260917002 · TK261127404 · TK261201002 …) · `S_CHRGNG_CMPLTN_DT` 글 10(26-09-17 22:16 · 26-11-29 17:52 · 26-12-01 17:39 …) · `S_EMIT_CMPLTN_DT` 글 10(26-09-23 13:12 · 26-12-04 05:49 · 26-12-06 03:25 …) · `S_FCE_IN_STY_HOUR` 값 1 · `PRDN_MTRL_CD` 글 9(DBH-4-1_G1_PHO1 · DBH-F2T_160_KYO1 · DBH-F2T_2576_KYO1 …) · `MTRL_QLT` 글 4(DBH-4-1 · DBH-F2T · RDB-63FL …) · `SIGN_CD` 글 9(160 · 22102 · 22103-1 …) · `PRTNR` 글 4 · `NET_WGT` 값 9 · `TRANS_QTY` 값 28 · `ABNOR_PROCESS` 값 1 · `PTYPE_A` 값 1 · `PTYPE_B` 값 1 · `PTYPE_C` 값 1 · `PTYPE_D` 값 1 · `PTYPE_E` 값 1 · `PTYPE_F` 값 1 · `PTYPE_G` 값 1 · `PTYPE_H` 값 1 · `PTYPE_I` 값 1 · `PTYPE_J` 값 1 · `BAD_TOT` 값 4 · `TEST_EA` 값 2 · `BAD_EDG_DFT` 값 3 · `BAD_CRCK` 값 2 · `BAD_PROW` 값 2 · `BAD_PROW_3` 값 1 · `BAD_PROW_4` 값 1 · `BAD_BDNG` 값 1 · `BAD_SIZE` 값 1 · `BAD_ADH` 값 1 · `BAD_DROP` 값 1 · `BAD_GRN_SIZE_SEGR` 값 1 · `BAD_SEL_WAV` 값 1 · `BAD_MTL_BAD` 값 1 · `BAD_OTHR` 값 1 · `TRANS_WGT` 값 30 · `ABNOR_PROCESS_WGT` 값 1 · `PTYPE_A_WGT` 값 1 · `PTYPE_B_WGT` 값 1 · `PTYPE_C_WGT` 값 1 · `PTYPE_D_WGT` 값 1 · `PTYPE_E_WGT` 값 1 · `PTYPE_F_WGT` 값 1 · `PTYPE_G_WGT` 값 1 · `PTYPE_H_WGT` 값 1 · `PTYPE_I_WGT` 값 1 · `PTYPE_J_WGT` 값 1 · `BAD_TOT_WGT` 값 8 · `TEST_EA_WGT` 값 2 · `BAD_EDG_DFT_WGT` 값 5 · `BAD_CRCK_WGT` 값 2 · `BAD_PROW_WGT` 값 5 · `BAD_PROW_3_WGT` 값 1 · `BAD_PROW_4_WGT` 값 1 · `BAD_BDNG_WGT` 값 1 · `BAD_SIZE_WGT` 값 1 · `BAD_ADH_WGT` 값 1 · `BAD_DROP_WGT` 값 1 · `BAD_GRN_SIZE_SEGR_WGT` 값 1 · `BAD_SEL_WAV_WGT` 값 1 · `BAD_MTL_BAD_WGT` 값 1 · `BAD_OTHR_WGT` 값 1 · `D_EQP_CD` 글 1(101318) · `D_EQP_NM` 글 1(B1건조 건조로 A실) · `D_CAR_NO` 글 10 · `D_LD_NO` 글 10(DK260917002 · DK261127404 · DK261201002 …) · `D_CHRGNG_CMPLTN_DT` 글 10(26-09-17 22:16 · 26-11-29 17:52 · 26-12-01 17:39 …) · `D_EMIT_CMPLTN_DT` 글 10(26-09-17 22:16 · 26-11-29 17:52 · 26-12-01 17:39 …) · `D_FCE_IN_STY_HOUR` 값 1 · `F_MTRL_NO` 글 44 · `F_WKLY_PLAN_LOT_NO` 글 11(260826S0009 · 261028S0023 · 261104S0005 …) · `F_EQP_CD` 글 5(101161 · 101181 · 101182 …) · `F_EQP_NM` 글 5(B1성형 1500 OP · B1성형 1601 OP · B1성형 1602 OP …) · `WK_PRSN` 글 7 · 빈 칸 48% · `PRDN_QTY` 값 17 · `CRTN_DT` 글 44 · `SFT_TEAM` 글 2(24 · 25) · `FST_NET_WGT` 값 9 · `FST_TRANS_QTY` 값 28 · `FST_ABNOR_PROCESS` 값 1 · `FST_PTYPE_A` 값 1 · `FST_PTYPE_B` 값 1 · `FST_PTYPE_C` 값 1 · `FST_PTYPE_D` 값 1 · `FST_PTYPE_E` 값 1 · `FST_PTYPE_F` 값 1 · `FST_PTYPE_G` 값 1 · `FST_PTYPE_H` 값 1 · `FST_PTYPE_I` 값 1 · `FST_PTYPE_J` 값 1 · `FST_BAD_TOT` 값 4 · `FST_TEST_EA` 값 2 · `FST_BAD_EDG_DFT` 값 3 · `FST_BAD_CRCK` 값 2 · `FST_BAD_PROW` 값 2 · `FST_BAD_PROW_3` 값 1 · `FST_BAD_PROW_4` 값 1 · `FST_BAD_BDNG` 값 1 · `FST_BAD_SIZE` 값 1 · `FST_BAD_ADH` 값 1 · `FST_BAD_DROP` 값 1 · `FST_BAD_GRN_SIZE_SEGR` 값 1 · `FST_BAD_SEL_WAV` 값 1 · `FST_BAD_MTL_BAD` 값 1 · `FST_BAD_OTHR` 값 1 · `FST_TRANS_WGT` 값 30 · `FST_ABNOR_PROCESS_WGT` 값 1 · `FST_PTYPE_A_WGT` 값 1 · `FST_PTYPE_B_WGT` 값 1 · `FST_PTYPE_C_WGT` 값 1 · `FST_PTYPE_D_WGT` 값 1 · `FST_PTYPE_E_WGT` 값 1 · `FST_PTYPE_F_WGT` 값 1 · `FST_PTYPE_G_WGT` 값 1 · `FST_PTYPE_H_WGT` 값 1 · `FST_PTYPE_I_WGT` 값 1 · `FST_PTYPE_J_WGT` 값 1 · `FST_BAD_TOT_WGT` 값 8 · `FST_TEST_EA_WGT` 값 2 · `FST_BAD_EDG_DFT_WGT` 값 5 · `FST_BAD_CRCK_WGT` 값 2 · `FST_BAD_PROW_WGT` 값 5 · `FST_BAD_PROW_3_WGT` 값 1 · `FST_BAD_PROW_4_WGT` 값 1 · `FST_BAD_BDNG_WGT` 값 1 · `FST_BAD_SIZE_WGT` 값 1 · `FST_BAD_ADH_WGT` 값 1 · `FST_BAD_DROP_WGT` 값 1 · `FST_BAD_GRN_SIZE_SEGR_WGT` 값 1 · `FST_BAD_SEL_WAV_WGT` 값 1 · `FST_BAD_MTL_BAD_WGT` 값 1 · `FST_BAD_OTHR_WGT` 값 1

### `sort_unfired` — 선별 실적물류 추적

- 받은 날 20261209 ~ 20261209(1 날 · 86 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 불소성품의 선별 결과를 거슬러 추적한다 — 소성 열(S_)이 없고 건조(D_) · 성형(F_) 설비 · 대차 · 적재번호에 선별 매수 · 무게가 한 줄에 든다. 줄에 선별 작업일 열이 없어 하루씩 받는다 — 날 범위가 하루씩의 줄을 그대로 내는 기간에도 어느 열도 선별 날을 안 들어(CRTN_DT 는 성형 · D_ 는 건조 시각) 줄을 날에 못 앉히고, 같은 화면의 소성품(sort_fired)은 범위가 여러 날의 선별을 한 줄로 더한다. 한 번이 몇 초부터 서버가 바쁘면 50 초까지 오간다. 소성품은 sort_fired
- 열: `FIND_UNIT_TP` 글 1(EA) · `D_EQP_CD` 글 4(103703 · 103709 · 103710 …) · `D_EQP_NM` 글 4(B6건조 건조로 · B7 건조 건조로 · 기능성내화물 건조로A …) · `D_CAR_NO` 글 43 · 빈 칸 43% · `D_LD_NO` 글 81 · `D_CHRGNG_CMPLTN_DT` 글 64 · `D_EMIT_CMPLTN_DT` 글 65 · `D_FCE_IN_STY_HOUR` 값 9 · `PRDN_MTRL_CD` 글 20 · `MTRL_QLT` 글 9(M-25FR · MY-G10R · MY-G3 …) · `SIGN_CD` 글 20 · `PRTNR` 글 3 · `NET_WGT` 값 20 · `TRANS_QTY` 값 32 · `ABNOR_PROCESS` 값 1 · `PTYPE_A` 값 1 · `PTYPE_B` 값 1 · `PTYPE_C` 값 1 · `PTYPE_D` 값 1 · `PTYPE_E` 값 1 · `PTYPE_F` 값 1 · `PTYPE_G` 값 1 · `PTYPE_H` 값 1 · `PTYPE_I` 값 1 · `PTYPE_J` 값 1 · `BAD_TOT` 값 5 · `TEST_EA` 값 3 · `BAD_EDG_DFT` 값 4 · `BAD_CRCK` 값 1 · `BAD_PROW` 값 3 · `BAD_PROW_3` 값 1 · `BAD_PROW_4` 값 1 · `BAD_BDNG` 값 1 · `BAD_SIZE` 값 1 · `BAD_ADH` 값 1 · `BAD_DROP` 값 1 · `BAD_GRN_SIZE_SEGR` 값 1 · `BAD_SEL_WAV` 값 1 · `BAD_MTL_BAD` 값 1 · `BAD_OTHR` 값 1 · `TRANS_WGT` 값 45 · `ABNOR_PROCESS_WGT` 값 1 · `PTYPE_A_WGT` 값 1 · `PTYPE_B_WGT` 값 1 · `PTYPE_C_WGT` 값 1 · `PTYPE_D_WGT` 값 1 · `PTYPE_E_WGT` 값 1 · `PTYPE_F_WGT` 값 1 · `PTYPE_G_WGT` 값 1 · `PTYPE_H_WGT` 값 1 · `PTYPE_I_WGT` 값 1 · `PTYPE_J_WGT` 값 1 · `BAD_TOT_WGT` 값 10 · `TEST_EA_WGT` 값 8 · `BAD_EDG_DFT_WGT` 값 8 · `BAD_CRCK_WGT` 값 1 · `BAD_PROW_WGT` 값 5 · `BAD_PROW_3_WGT` 값 1 · `BAD_PROW_4_WGT` 값 1 · `BAD_BDNG_WGT` 값 1 · `BAD_SIZE_WGT` 값 1 · `BAD_ADH_WGT` 값 1 · `BAD_DROP_WGT` 값 1 · `BAD_GRN_SIZE_SEGR_WGT` 값 1 · `BAD_SEL_WAV_WGT` 값 1 · `BAD_MTL_BAD_WGT` 값 1 · `BAD_OTHR_WGT` 값 1 · `F_MTRL_NO` 글 86 · `F_WKLY_PLAN_LOT_NO` 글 21 · `F_EQP_CD` 글 8(102110 · 102464 · 103701 …) · `F_EQP_NM` 글 8(B5 성형 1500 VFP · B6성형 2500 VOP · B6성형 3600 VOP …) · `WK_PRSN` 글 10 · 빈 칸 43% · `PRDN_QTY` 값 20 · `CRTN_DT` 글 70 · `SFT_TEAM` 글 2(24 · 25) · 빈 칸 7% · `ROW_NUM` 값 1 · `FST_NET_WGT` 값 20 · `FST_TRANS_QTY` 값 32 · `FST_ABNOR_PROCESS` 값 1 · `FST_PTYPE_A` 값 1 · `FST_PTYPE_B` 값 1 · `FST_PTYPE_C` 값 1 · `FST_PTYPE_D` 값 1 · `FST_PTYPE_E` 값 1 · `FST_PTYPE_F` 값 1 · `FST_PTYPE_G` 값 1 · `FST_PTYPE_H` 값 1 · `FST_PTYPE_I` 값 1 · `FST_PTYPE_J` 값 1 · `FST_BAD_TOT` 값 5 · `FST_TEST_EA` 값 3 · `FST_BAD_EDG_DFT` 값 4 · `FST_BAD_CRCK` 값 1 · `FST_BAD_PROW` 값 3 · `FST_BAD_PROW_3` 값 1 · `FST_BAD_PROW_4` 값 1 · `FST_BAD_BDNG` 값 1 · `FST_BAD_SIZE` 값 1 · `FST_BAD_ADH` 값 1 · `FST_BAD_DROP` 값 1 · `FST_BAD_GRN_SIZE_SEGR` 값 1 · `FST_BAD_SEL_WAV` 값 1 · `FST_BAD_MTL_BAD` 값 1 · `FST_BAD_OTHR` 값 1 · `FST_TRANS_WGT` 값 45 · `FST_ABNOR_PROCESS_WGT` 값 1 · `FST_PTYPE_A_WGT` 값 1 · `FST_PTYPE_B_WGT` 값 1 · `FST_PTYPE_C_WGT` 값 1 · `FST_PTYPE_D_WGT` 값 1 · `FST_PTYPE_E_WGT` 값 1 · `FST_PTYPE_F_WGT` 값 1 · `FST_PTYPE_G_WGT` 값 1 · `FST_PTYPE_H_WGT` 값 1 · `FST_PTYPE_I_WGT` 값 1 · `FST_PTYPE_J_WGT` 값 1 · `FST_BAD_TOT_WGT` 값 10 · `FST_TEST_EA_WGT` 값 8 · `FST_BAD_EDG_DFT_WGT` 값 8 · `FST_BAD_CRCK_WGT` 값 1 · `FST_BAD_PROW_WGT` 값 5 · `FST_BAD_PROW_3_WGT` 값 1 · `FST_BAD_PROW_4_WGT` 값 1 · `FST_BAD_BDNG_WGT` 값 1 · `FST_BAD_SIZE_WGT` 값 1 · `FST_BAD_ADH_WGT` 값 1 · `FST_BAD_DROP_WGT` 값 1 · `FST_BAD_GRN_SIZE_SEGR_WGT` 값 1 · `FST_BAD_SEL_WAV_WGT` 값 1 · `FST_BAD_MTL_BAD_WGT` 값 1 · `FST_BAD_OTHR_WGT` 값 1

### `mix_auto_collect` — 혼련 실적 수집 정보(자동)

- 받은 날 20261209 ~ 20261209(1 날 · 1,286 줄) · 받은 날 가운데 오늘부터 3 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 믹서 투입 원료 한 줄씩의 설비 계량 수집(상세 보기)이다 — 공장을 비우면 0 줄이라 공장마다 받는다. 근무조(P_SFT_TEAM)는 비워야 줄이 온다. 줄에 근무일 열이 없다 — 서버의 근무일은 완료 시각(LVL2_RCV_CMPLT_DT)의 23 시부터 다음 날이라 그 열로 날을 앉히고(dates.rollover_hour), 시작 시각은 밤 근무가 전날 22 시대에 시작해 23 시를 넘기는 줄이 있어 못 쓴다. 집계 · 제외 표시(ACTL_RST_TOT_FG · AUTO_CNCL_FG)가 뒤늦게 바뀐다. 자동수집이 있는 공장(101 · 103 · 120)만 받는다 — 다른 공장은 0 줄이다
- 열: `CHK` 글 0 · 빈 칸 100% · `SFT_TEAM` 글 2(24 · 25) · `PRDN_FAC_CD` 글 3(101 · 103 · 120) · `LVL2_RCV_MIXER_NO` 글 12(B1-2 · B1-3 · B1-4 …) · `EQP_CD` 글 12(101071 · 101072 · 102319 …) · `LVL2_RCV_B_TANK` 글 2(A · B) · 빈 칸 62% · `LVL2_RCV_STRT_DT` 글 131 · `LVL2_RCV_CMPLT_DT` 글 131 · `LVL2_RCV_PATTERN_NO` 글 19 · `LVL2_RCV_MIX_NM` 글 19 · `LVL2_RCV_ROW_MTRL_TANK_NO` 글 55 · `CUSTDY_LOC` 글 60 · `LVL2_RCV_ROW_NM` 글 66 · `LVL2_RCV_ESBTM_VAL` 값 149 · `LVL2_RCV_WGHG_VAL` 값 467 · `ACTL_RST_TOT_FG` 글 2(N · Y) · `AUTO_CNCL_FG` 글 1(N) · `AUTO_CNCL_PRSN` 글 0 · 빈 칸 100% · `AUTO_CNCL_PRSN_DT` 글 0 · 빈 칸 100% · `P_PRDN_FAC_CD` 글 3(101 · 103 · 120)

### `mix_lot` — 혼련물 LOTNO관리

- 받은 날 20261209 ~ 20261209(1 날 · 51 줄)
- 한 줄 = 날 + `MTRL_NO`
- 알려진 문제: 혼련 배치(혼련물 팔레트 MTRL_NO)마다 한 줄이다 — 공장 · 설비를 비우면 0 줄이고, 공장과 그 공장의 믹서 짝이 맞아야 줄이 온다(틀린 짝은 0 줄). 그래서 기록이 있는 공장 · 믹서 짝만 pairs 로 받는다 — 새 믹서가 서면 화면의 설비 콤보(init)에서 짝을 더한다
- 열: `MTRL_NO` 글 51 · `PRDN_FAC_CD` 글 4(101 · 103 · 105 …) · `PRDN_FAC_CD_NM` 글 4(B123소성공장 · B67불소성공장 · U2부정형공장 …) · `EQP_CD` 글 15 · `EQP_CD_NM` 글 15 · `SFT_TEAM` 글 3(15 · 24 · 25) · `SFT_TEAM_NM` 글 2(야간 · 주간) · `WK_DT` 글 1(20261209) · `PRDN_ERP_MTRL_CD` 글 20 · `STR_WRHS_CD` 글 6(F101 · F201 · F301 …) · `ERP_ORDER_NO` 글 51 · `WKLY_PLAN_LOT_NO` 글 22 · `WK_PRSN` 글 9 · `MTRL_QLT` 글 19 · `RQST_NO` 글 0 · 빈 칸 100% · `WK_PRSN_NM` 글 9 · `P_MKG_FAC_CD` 글 4(101 · 103 · 105 …) · `P_EQP_CD` 글 15

### `weighing` — 회사 입출고 계량정보

- 받은 날 20261209 ~ 20261209(1 날 · 31 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 계량 한 번(WEINO)마다 한 줄이다 — 차량 · 자재 · 총중량 QUAN1 · 공차 QUAN2 · 순중량 RQUAN. 자재 합은 원장에서 GROUP BY 로 짓는다(화면의 find2). 운전자 이름 DRPRS 는 글자가 깨져 온다
- 열: `WEINO` 글 31 · `DRPRS` 글 18 · `CARNO` 글 18 · `CDATE` 글 1(26-12-09) · `WERKS` 글 1(P100) · `WERKS_NM` 글 1(내화물 제조) · `BIZ_DOM` 글 1(B100) · `MATNR` 글 9(8100011 · 8100015 · 8100162 …) · `MTRL_PRTCLS` 글 9(RMC,4-1 · 석회슬러지 · 수마그 30% …) · `QUAN1` 값 28 · `QUAN2` 값 29 · `RQUAN` 값 28

### `material_moves` — 자재상세입출고이력

- 받은 날 20261209 ~ 20261209(1 날 · 2,698 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 자재(팔레트) 입출고 한 건마다 한 줄이다 — 하루에 2,700 줄 남짓이라 한 달이면 9 만 줄 · 15 MB 가 되어 닷새씩 받는다(줄이 많은 날이 하루 7 천 줄을 넘는다). SEQ 는 줄의 유일 열쇠가 아니다. BAS_DAY 는 「20261208000000000」 꼴이다
- 열: `FLAG` 글 5(A · B · C …) · `SEQ` 값 2,678 · `BAS_DAY` 글 1(20261209000000000) · `ERP_MTRL_CD` 글 316 · `MTRL_CD` 글 309 · `BSC_UNIT_TP` 글 4(BT · EA · KG …) · `MTRL_UNIT_WGT` 값 123 · `MTRL_QTY` 값 605 · `MTRL_WGT` 값 713 · `MTRL_MVNG_PTRN_TP` 글 7(101 · 103 · 105 …) · 빈 칸 55% · `MTRL_PTRN` 글 6(A · B · C …) · `STR_WRHS_CD_OUT` 글 36 · 빈 칸 44% · `CUSTDY_LOC_OUT` 글 101 · 빈 칸 44% · `STR_WRHS_CD_IN` 글 39 · 빈 칸 54% · `CUSTDY_LOC_IN` 글 70 · 빈 칸 54% · `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 9(101 · 102 · 103 …) · `MKG_OP_CD` 글 11(C · E · F …) · `MTRL_PTRN_TP` 글 7(GSM · PGSM · PNBW …) · `EMP_NO` 글 11 · 빈 칸 56% · `MTRL_NO` 글 1,370 · `MTRL_WRHG_ISS_DT` 글 587 · `SHP_ORD_HD_NO` 글 67 · 빈 칸 50% · `SHP_ORD_LN_NO` 글 12(10 · 100 · 110 …) · 빈 칸 50% · `PRTNR` 글 15 · 빈 칸 57% · `DELVG_ADDR` 글 34 · 빈 칸 65% · `MTRL_QLT` 글 66 · 빈 칸 24% · `SIGN_CD` 글 128 · 빈 칸 36% · `CNCL_FG` 글 0 · 빈 칸 100%

### `shipped_pallets` — 기간별 출하된 Pallet 조회

- 받은 날 20261209 ~ 20261209(1 날 · 531 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 출하된 Pallet(MTRL_NO) 한 개마다 한 줄이다 — 출하일 SHP_DAY · 출하지시 · 거래처 · 송장.  화면의 「자재코드」 갈래는 다른 동작(findMtrl)이라 이 원장 밖이다
- 열: `SHP_DAY` 글 1(20261209) · `MTRL_NO` 글 432 · `PRES_LOT_NO` 글 134 · `STR_WRHS_CD` 글 7(1611 · 1612 · 1615 …) · `ERP_MTRL_CD` 글 82 · `CUST_MTRL_CD` 글 68 · 빈 칸 16% · `MTRL_CD` 글 82 · `SHP_EA` 값 56 · `SHP_WGT` 값 98 · `PRTNR` 글 14 · `DELVG_ADDR` 글 32 · `SHP_ORD_HD_NO` 글 49 · `PLT_VLTN_CD` 글 2(ACPT · PASS) · `PLT_VLTN_NM` 글 2(특채승인 · 합격) · `PO_NO` 글 21 · 빈 칸 91% · `COMP_NM` 글 10((주)미래기술 · (주)알이씨 · LIAONING HENGCHENG …) · 빈 칸 91% · `SHP_INVC_NO` 글 69

### `pallet_events` — Pallet 이력현황

- 받은 날 20261209 ~ 20261209(1 날 · 1,009 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: Pallet 의 공정 실적(생산 · 수량 · 창고 · 설비) 한 건마다 한 줄이다 — 하루 천 줄 남짓. 같은 답의 AllResult 는 자재 투입 줄이라 하루 3 천 줄에서 6 천 줄이고, 서버는 둘을 늘 함께 지어 하루에 20 초 안팎 · 이레에 25 초 안팎이 든다. 화면은 팔레트나 Lot 이 비면 거절하지만 서버는 안 거절한다
- 열: `MTRL_NO` 글 880 · `MKG_OP_CD` 글 9(C · D · E …) · `PRDN_MTRL_CD` 글 196 · `PRDN_ERP_MTRL_CD` 글 233 · `NET_WGT` 값 117 · 빈 칸 8% · `PRDN_QTY` 값 181 · `PRDN_WGT` 값 448 · `STR_WRHS_CD` 글 35 · `CUSTDY_LOC` 글 66 · `WK_DT` 글 1(26-12-09) · `WK_PRSN` 글 44 · 빈 칸 26% · `EQP_CD` 글 51 · `ORD_HD_NO` 글 0 · 빈 칸 100% · `ORD_LN_NO` 글 0 · 빈 칸 100%

## 잇는 열

- `WKLY_PLAN_LOT_NO` — `work_orders` · `press_hits` · `sinter_emit` · `sinter_temp` · `mix_lot`
- `MTRL_CD` — `supply_ship_plan` · `furnace_load` · `work_orders` · `sinter_emit` · `sinter_temp` · `material_moves` · `shipped_pallets`
- `ERP_MTRL_CD` — `month_material_plan` · `supply_ship_plan` · `furnace_load` · `work_orders` · `press_hits` · `sinter_emit` · `material_moves` · `shipped_pallets`
- `MTRL_NO` — `furnace_load` · `mix_lot` · `material_moves` · `shipped_pallets` · `pallet_events`
- `EQP_CD` — `downtime` · `run_hours` · `work_orders` · `press_hits` · `scrap_process` · `mix_auto_collect` · `mix_lot` · `pallet_events`
- `EQP_PTRN_CSF` — `downtime` · `run_hours`
- `STR_WRHS_CD` — `mix_lot` · `shipped_pallets` · `pallet_events`
- `PRTNR` — `supply_ship_plan` · `furnace_load` · `scrap_process` · `sinter_emit` · `sort_fired` · `sort_unfired` · `material_moves` · `shipped_pallets`
- `DELVG_ADDR` — `supply_ship_plan` · `material_moves` · `shipped_pallets`
