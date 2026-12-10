# MES 원장 목록

SQL 을 짜기 전에 읽는다 — 고를 원장의 「한 줄」과 키부터 보고, 다른 원장과 이을 때는 「잇는 열」에서 그 열이 든 원장을 찾는다. 키는 받은
줄에서 잰 것이라, 키보다 적은 열로 이으면 줄이 곱으로 분다. 빈 칸 몫은 5% 이상인 열만 적는다. 이 글은 `mes.py catalog` 가 받아 둔 원장에서
짓는다 — 손으로 고치지 않는다.

## 원장

### `press_map` — 자재별 생산설비유형

- 받은 날 20261210 ~ 20261210(1 날 · 9,042 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `SEQ`
- 알려진 문제: 자재마다 공정별 설비 유형 우선순위 1 ~ 5(EQP_PTRN_CSF1 ~ 5)를 든다 — 설비 유형 코드는 capacity · equip_spec 의 EQP_PTRN_CSF 와 같은 코드다
- 열: `SEQ` 값 9,042 · `MTRL_CD` 글 8,865 · `MKG_FAC_CD` 글 7(01 · 02 · 03 …) · `MKG_OP_CD` 글 9(BH · BM · BP …) · `MTRL_QLT` 글 403 · `SIGN_CD` 글 3,445 · `PRTNR` 글 188 · `UNIT_WGT` 값 1,103 · `MKG_OP_CD_NM` 글 8(SILO(클린커제품) · S처리 · 반제품 …) · `EQP_PRTY_RNK1` 글 2(0 · 1) · `EQP_PTRN_CSF1` 글 27 · `EQP_PRTY_RNK2` 글 2(0 · 1) · `EQP_PTRN_CSF2` 글 14 · 빈 칸 82% · `EQP_PRTY_RNK3` 글 2(0 · 1) · `EQP_PTRN_CSF3` 글 13 · 빈 칸 98% · `EQP_PRTY_RNK4` 글 2(0 · 1) · `EQP_PTRN_CSF4` 글 4(500 · 530 · 540 …) · 빈 칸 100% · `EQP_PRTY_RNK5` 글 1(0) · `EQP_PTRN_CSF5` 글 0 · 빈 칸 100% · `LAST_UPDATED_TIMESTAMP` 글 1,303

### `lead_time` — 제품별 소요공기기준

- 받은 날 20261210 ~ 20261210(1 날 · 17 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `PROD_GR_CD`
- 알려진 문제: 제품군마다 단계별 소요 일수(원료 발주 · 혼련 · 성형 · 건조 · 소성 · 선별 · 가공 · 포장 · 출하 …)의 기준이다 — 실측 공기가 아니다
- 열: `PROD_GR_CD` 글 17 · `PROD_GR_NM` 글 17 · `ROW_KORDNG_USE_DD` 값 2 · `ROW_IMPDNG_USE_DD` 값 2 · `ROW_WRHG_USE_DD` 값 2 · `PURH_USE_DD` 값 2 · `MIX_USE_DD` 값 2 · `ORD_USE_DD` 값 2 · `DSGN_USE_DD` 값 2 · `PRDN_PLAN_USE_DD` 값 2 · `WEEK_PLAN_USE_DD` 값 2 · `PRES_USE_DD` 값 2 · `DRY_USE_DD` 값 2 · `SINT_USE_DD` 값 3 · `SEL_USE_DD` 값 2 · `PROC_USE_DD` 값 2 · `PCKG_USE_DD` 값 3 · `SHP_INDT_USE_DD` 값 2 · `VHLC_INDT_USE_DD` 값 2 · `DOM_SHP_USE_DD` 값 2 · `EXP_SHP_USE_DD` 값 2 · `BUSIN_USE_DD` 값 1 · `INSP_USE_DD` 값 2

### `lot_size` — 자재별 생산LOT량 기준

- 받은 날 20261210 ~ 20261210(1 날 · 15,758 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: PRDN_LOT 이 0 인 줄은 Lot 이 아직 안 정해진 자재다(화면의 「Lot 미설정」 · find2 는 그 줄만 낸다)
- 열: `RCVG_TP` 글 3(A · B · C) · `PROD_GR_CD` 글 8(10 · 20 · 21 …) · `MTRL_CD` 글 15,189 · `MTRL_QLT` 글 508 · `SIGN_CD` 글 5,520 · `PRTNR` 글 202 · `NET_WGT` 값 1,870 · `SINT_TEMP_TP` 글 7 · 빈 칸 62% · `EQP_PTRN_CSF` 글 23 · 빈 칸 49% · `MM_PRDN_WGT` 값 381 · 빈 칸 97% · `UNIT_TP` 글 2(EA · KG) · `PRDN_LOT` 값 17 · `LAST_UPDATED_TIMESTAMP` 글 304 · `LAST_UPDATED_USER_ID` 글 5 · 빈 칸 14%

### `capacity` — 설비별 생산능력 기준

- 받은 날 20261210 ~ 20261210(1 날 · 5,969 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CMPSTN_YYMM` 글 70 · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 6(01 · 02 · 03 …) · `MKG_FAC_CD_NAME` 글 6(기능성내화물공장 · 부정형공장 · 불소성공장 …) · `PRDN_FAC_CD` 글 8(101 · 102 · 103 …) · `PRDN_FAC_CD_NAME` 글 9(- · B123소성공장 · B45불소성공장 …) · `MKG_OP_CD` 글 9(B · C · D …) · `MKG_OP_CD_NAME` 글 10(- · 가공 · 건조 …) · `EQP_PTRN_CSF` 글 21 · `EQP_PTRN_CSF_NAME` 글 22 · `EQP_CD` 글 46 · `EQP_CD_NAME` 글 47 · `MM3_PLAN_STOP_HOUR` 값 305 · `MM2_PLAN_STOP_HOUR` 값 284 · `MM1_PLAN_STOP_HOUR` 값 265 · `NXT_PLAN_STOP_HOUR` 값 2 · `MM3_PRD_STOP_HOUR` 값 261 · `MM2_PRD_STOP_HOUR` 값 260 · `MM1_PRD_STOP_HOUR` 값 259 · `NXT_PRD_STOP_HOUR` 값 2 · `MM3_FAIL_HOUR` 값 273 · `MM2_FAIL_HOUR` 값 261 · `MM1_FAIL_HOUR` 값 236 · `NXT_FAIL_HOUR` 값 2 · `MM3_WORK_HOUR` 값 467 · `MM2_WORK_HOUR` 값 465 · `MM1_WORK_HOUR` 값 441 · `NXT_WORK_HOUR` 값 0 · 빈 칸 100% · `MM3_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM2_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM1_REV_OP_RATE` 값 0 · 빈 칸 100% · `NXT_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM3_OP_TATE` 값 0 · 빈 칸 100% · `MM2_OP_TATE` 값 0 · 빈 칸 100% · `MM1_OP_TATE` 값 0 · 빈 칸 100% · `NXT_OP_TATE` 값 0 · 빈 칸 100% · `MM3_TON_HOUR` 값 295 · `MM2_TON_HOUR` 값 293 · `MM1_TON_HOUR` 값 276 · `AVG_TON_HOUR` 값 277 · `MM3_PRDN_WGT` 값 2,179 · `MM2_PRDN_WGT` 값 2,188 · `MM1_PRDN_WGT` 값 2,194 · `NXT_PRDN_CMPT_WGT` 값 2,287 · `NXT_PRDN_CAPA` 값 57 · `NXT_PRDN_PLAN_WGT` 값 63 · 빈 칸 83% · `NINUS` 값 25 · 빈 칸 83%

### `equip_spec` — 설비/규격 처리능력

- 받은 날 20261210 ~ 20261210(1 날 · 196 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `SEQ` 글 1(0) · `MKG_FAC_CD` 글 4(01 · 02 · 03 …) · `MKG_OP_CD` 글 2(F · P) · `MKG_OP_CD_NAME` 글 2(F : 성형 · P : 포장) · `EQP_PTRN_CSF` 글 20 · `EQP_PTRN_CSF_NAME` 글 20 · `METAL_TP` 글 2(M · N) · 빈 칸 13% · `SPEC_GR` 글 43 · `SPEC_GR_SAVE` 글 43 · `NUM` 값 31 · `WGT` 값 9 · 빈 칸 81% · `HETSM_BRCK_TP` 글 2(C · T) · 빈 칸 13% · `EQP_CAPA_UNIT_TP` 글 11(003 · 005 · 008 …) · 빈 칸 13% · `UNIT_WGT_FROM` 값 12 · 빈 칸 13% · `UNIT_WGT_TO` 값 11 · 빈 칸 13%

### `spec_group` — 자재별 규격그룹 기준

- 받은 날 20261210 ~ 20261210(1 날 · 8,898 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_CD`
- 열: `SEQ` 값 8,898 · `MKG_FAC_CD` 글 7(01 · 02 · 03 …) · `MKG_OP_CD` 글 7(BP · BS · C …) · `MKG_OP_CD_NM` 글 8( :  · BP : 포장 · BS : S처리 …) · `MTRL_CD` 글 8,898 · `PROD_GR_CD` 글 9(공통 · 돌로마이트 · 부정형 …) · `PRTNR` 글 192 · `MTRL_QLT` 글 410 · `SIGN_CD` 글 3,438 · `UNIT_WGT` 값 1,153 · `METAL_TP` 글 2(M · N) · `METAL_TP_NM` 글 2(금속미부착 · 금속부착) · `HETSM_BRCK_TP` 글 2(C · T) · 빈 칸 40% · `SPEC_GR` 글 40 · 빈 칸 34% · `SPEC_GR_COMBO` 글 40 · 빈 칸 34% · `ETC1` 글 11(003 · 005 · 008 …) · `IG_LOSS_RT` 글 12(0.3 · 0.6 · 0.8 …) · 빈 칸 26% · `CREATED_TIMESTAMP` 글 1,110

### `lot_group` — 주간계획 Lot Group 기준

- 받은 날 20261210 ~ 20261210(1 날 · 72 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 글 0 · 빈 칸 100% · `MKG_FAC_CD` 글 1(02) · `EQP_PTRN` 글 0 · 빈 칸 100% · `EQP_PTRN_NM` 글 0 · 빈 칸 100% · `MTRL_QLT` 글 1(*) · `SIGN_DELEGATE` 글 72 · `SIGN1` 글 72 · `SIGN2` 글 71 · `SIGN3` 글 52 · 빈 칸 28% · `SIGN4` 글 43 · 빈 칸 40% · `SIGN5` 글 34 · 빈 칸 53% · `SIGN6` 글 23 · 빈 칸 68% · `SIGN7` 글 22 · 빈 칸 69% · `SIGN8` 글 17 · 빈 칸 76% · `SIGN9` 글 12(10814-14 · 10815-17 · 10819-28 …) · 빈 칸 83% · `SIGN10` 글 8(10814-16 · 11713-2 · 11718-18 …) · 빈 칸 89% · `SIGN11` 글 7(10814-2 · 11713-5 · 11718-20 …) · 빈 칸 90% · `SIGN12` 글 3(11718-21 · 14409-4 · 23352) · 빈 칸 96% · `SIGN13` 글 3(11718-23 · 14409-5 · 23353) · 빈 칸 96% · `SIGN14` 글 0 · 빈 칸 100% · `SIGN15` 글 0 · 빈 칸 100% · `USE_YN` 글 1(0)

### `shift_pattern` — 설비별 근무형태 기준

- 받은 날 20261210 ~ 20261210(1 날 · 193 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 글 1(0) · `PLNT_TP` 글 1(P100) · `PLNT_TP_NM` 글 1(내화물 제조) · `MKG_FAC_CD` 글 10(01 · 02 · 03 …) · `MKG_FAC_NM` 글 9(광양화성공장 · 기능성내화물공장 · 기타 …) · `MKG_FAC2_CD` 글 14 · `MKG_FAC2_NM` 글 14 · `MKG_OP_CD` 글 24 · `MKG_OP_CD_NM` 글 24 · `EQP_PTRN` 글 8(10 · 20 · 30 …) · `EQP_PTRN_NM` 글 8(건조 · 미관리 · 분쇄 …) · `EQP_PTRN_CSF` 글 36 · `EQP_PTRN_CSF_NM` 글 35 · 빈 칸 26% · `EQP_CD` 글 147 · `EQP_NM` 글 143 · 빈 칸 25% · `WK_SHT_SHAP_CD` 글 7(R5 · R7 · S5 …) · `WK_SHT_SHAP_NM` 글 7(2조 2교대 주5일 근무 · 2조 2교대 주7일 근무 · 3조 3교대 주7일 근무 …) · `OP_FG` 글 1(Y) · 빈 칸 37% · `WK_CMP_CD` 글 2(5068101452 · 5068123529) · 빈 칸 90% · `WL_CMP_NM` 글 2(5068101452 · 5068123529) · 빈 칸 90% · `PRDN_VRSN` 글 19 · 빈 칸 89% · `LEVEL_2_EQP_CD` 글 18 · 빈 칸 89%

### `work_std` — 작업지시기준(B7,소성)

- 받은 날 20261210 ~ 20261210(1 날 · 9,043 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `ERP_MTRL_CD`
- 알려진 문제: 자재마다 생산 일정 프로필 · 팔레트 적재 매수 · 포장 꼴 · 프레스 한 번의 매수 따위 — 작업지시를 짓는 기준이다
- 열: `SEQ_NO` 값 9,043 · `CHK` 글 0 · 빈 칸 100% · `ERP_MTRL_CD` 글 9,043 · `MTRL_CD` 글 7,658 · `MTRL_QLT` 글 202 · `SIGN_CD` 글 3,067 · `PRTNR` 글 138 · `ERP_MTRL_CD2` 글 9,043 · `PRDN_SCH_PRFL` 글 4(FF01 · FF02 · FF03 …) · `PRES_PLT_LD_EA` 값 9 · 빈 칸 100% · `PCKG_PLT_LD_EA` 값 8 · 빈 칸 100% · `IMP_FG` 글 2(N · Y) · 빈 칸 95% · `PCKG_PAL_TP` 글 6(S110 · S950 · W127 …) · 빈 칸 95% · `PCKG_TP` 글 4(A · C · G …) · 빈 칸 95% · `PRT_COL` 글 5(1 · 2 · 3 …) · `EA_PER_PRES` 글 2(1 · 2) · 빈 칸 95% · `IMP_MED_MAT` 값 3 · 빈 칸 95% · `PRT_CNT` 글 2(3 · 4) · `MAT_LEN` 값 12 · 빈 칸 100% · `MAT_WID_U` 값 10 · 빈 칸 100% · `MAT_WID_B` 값 9 · 빈 칸 100% · `MAT_THK_1` 값 4 · 빈 칸 100% · `MAT_THK_2` 값 4 · 빈 칸 100% · `BAND_TP` 글 13 · 빈 칸 98% · `REG_YN` 글 1(Y)

### `customer_usage` — 거래처별 내화물 사용현황

- 받은 날 20261210 ~ 20261210(1 날 · 4,351 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 거래처 · 납품처 설비마다 쓰는 재질 · 부호다 — P_ERP_MD · P_MD 는 화면의 gfn_Ref 처럼 「%」 여야 줄이 온다
- 열: `CHK` 값 1 · `ERP_MTRL_CD` 글 2,390 · `JS_CHK` 글 2(J · S) · `MTRL_CD` 글 2,232 · `PRTNR` 글 54 · `PRTNR_NM` 글 52 · `DELVG_ADDR` 글 125 · `DELVG_ADDR_NM` 글 123 · `DELVG_MTRL_QLT` 글 398 · `DELVG_SIGN_CD` 글 1,446 · `PROD_GR_CD` 글 7(10 · 20 · 21 …) · `PROD_GR_NM` 글 7(기타 · 돌로마이트 · 부정형 …) · `MTRL_QLT` 글 253 · `SIGN_CD` 글 1,364 · `PCKG_EA` 값 82 · 빈 칸 70% · `UNIT_WGT` 값 239 · `HYEAR_AVG_REQ_QTY` 값 576 · `HYEAR_AVG_REQ_WGT` 값 1,921 · `ORD_PTRN` 글 5(GP00 · PK01 · PK02 …) · 빈 칸 35% · `ORD_PTRN_NM` 글 4(GS품재포장 · 포장(B123공장) · 포장(B4567공장) …) · 빈 칸 37% · `DELVG_EQP_NM` 글 1(19) · 빈 칸 100% · `REG_FG` 글 2(N · Y) · `USE_SCTN` 글 1(D) · 빈 칸 100% · `USE_FG` 글 1(Y) · `USE_FG_CHK` 글 1(1) · `SPCLY_FCTS` 글 0 · 빈 칸 100% · `DRAG_A` 글 0 · 빈 칸 100% · `DRAG_B` 글 0 · 빈 칸 100%

### `customer_equip` — 납품처(전로) 설비관리

- 받은 날 20261210 ~ 20261210(1 날 · 18 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: P_CUST_NM 은 화면의 gfn_Ref 처럼 「%」 여야 줄이 온다
- 열: `CHK` 값 1 · `PRTNR` 글 2 · `DELVG_ADDR` 글 9 · `DELVG_ADDR_NM` 글 9 · `DELVG_ADDR_EQP_NO` 글 3 · `DELVG_ADDR_EQP_NO2` 글 3 · `U_TIME` 글 18

### `orders` — 주문 등록 및 조회

- 받은 날 20261210 ~ 20261210(1 날 · 4,778 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 주문 머리 한 줄씩이다 — 진도(ORD_PRG_RT_TP)는 받은 날의 것이다. 납기 처음 ~ 끝을 다 열어(00010101 ~ 89991231) 받는다. 줄(행번) · 공정 진행은 order_progress
- 열: `CHK` 값 1 · `ORD_HD_NO` 글 4,755 · `PRDN_ORD_TP` 글 3(A · B · C) · `PRDN_ORD_NM` 글 3(계획생산 · 수주생산 · 전로용생산) · `RCVG_TP` 글 7(A · B · C …) · `RCVG_NM` 글 7(공사용 · 내수수주품 · 수출수주품 …) · `PRTNR` 글 106 · `DELVG_ADDR` 글 167 · `DELVG_ADDR_NM` 글 156 · `DELVG_ADDR_EQP_NO` 값 3 · 빈 칸 99% · `DELVG_ADDR_EQP_CNT` 값 14 · 빈 칸 99% · `ORD_STUS_CHG_DT` 글 821 · `ORD_DLVRY` 글 613 · `CR_TIME` 글 821 · `STK_USE_EXAM_CD` 글 0 · 빈 칸 100% · `ORD_RQST_CHRGR` 글 56 · `ORD_RQST_CHRGR_NM` 글 45 · 빈 칸 13% · `ORD_PRG_RT_TP` 글 2(A · G) · `ORD_PRG_RT_TP_NM` 글 2(생산종결,입고종결 · 주문확정대기) · `PLNT_TP` 글 1(P100) · `ORD_STUS_TP` 글 3(1 · 2 · 3) · `ORD_STUS_TP_NM` 글 3(예정 · 종료 · 진행)

### `order_progress` — 재료별 진행현황 조회

- 이 PC 에 안 받음 — 열 · 키는 받은 뒤에 안다

### `wip_stock` — 내화물 공정별 상세재고 조회

- 받은 날 20261210 ~ 20261210(1 날 · 17,891 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_NO` + `PRG_RT_CD`
- 알려진 문제: 팔레트(MTRL_NO)마다 지금 공정 · 진도 · 저장창고다(화면의 「Pallet별」). 자재별 합은 find2 — 원장에서 GROUP BY 로 짓는다
- 열: `MTRL_CD` 글 1,352 · `ERP_MTRL_CD` 글 1,844 · `PRE_MKG_OP_CD` 글 6(D · F · G …) · `PRE_MKG_OP_NM` 글 6(가공 · 건조 · 선별 …) · `PRDN_QTY` 값 288 · `CRTN_DT` 글 1,583 · `CUR_MKG_OP_NM` 글 5(가공 · 건조 · 선별 …) · `PRG_RT_CD` 글 7(D1 · DB · GG …) · `PRG_RT_NM` 글 7(가공대기 · 건조로내 · 건조적재대기 …) · `MTRL_QTY` 값 277 · `UNIT_WGT` 값 656 · `MTRL_WGT` 값 3,449 · `STR_WRHS_CD` 글 32 · `STR_WRHS_NM` 글 32 · `CUSTDY_LOC` 글 32 · `MTRL_NO` 글 17,562

### `furnace_stock` — 로내 재고 현황

- 받은 날 20261210 ~ 20261210(1 날 · 395 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_NO`
- 열: `TP` 글 0 · 빈 칸 100% · `LIST_SEQ` 값 1 · `LD_NO` 글 160 · `MKG_FAC_CD` 글 3(01 · 02 · 15) · `MKG_OP_CD` 글 2(D · S) · `CHRGNG_EQP_CD` 글 6(101320 · 102231 · 103703 …) · `CHRGNG_EQP_NM` 글 6(B1건조 건조로 B실 · B1소성 소성로 신설 T/K · B4건조 건조로 …) · `CHRGNG_EQP_NO` 글 2(1 · 2) · 빈 칸 72% · `FCE_IN_FLD_NO` 값 46 · `CAR_NO` 글 74 · 빈 칸 17% · `MTRL_CD` 글 77 · `ERP_MTRL_CD` 글 80 · `LD_EA` 값 101 · `MTRL_NO` 글 395 · `SMPL_YN` 글 0 · 빈 칸 100%

### `stock_status` — 재고현황

- 받은 날 20261210 ~ 20261210(1 날 · 12,098 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 자재 · 저장창고마다 MES 수량(MES)과 SAP 수량(SAP)을 나란히 든다 — 두 값이 다른 줄이 MES · SAP 의 어긋남이다. 한 번에 20 초 남짓 걸린다
- 열: `ERP_MTRL_CD` 글 8,141 · `STR_WRHS_CD` 글 126 · `MES` 값 2,467 · `SAP` 값 3,211

### `stock_age` — 보관기간별재고조회

- 받은 날 20261210 ~ 20261210(1 날 · 7,561 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 생산공장을 비우면 서버가 60 초 안에 답하지 않아 공장마다 받는다(열네 공장에 5 분 남짓) — 줄에 PRDN_FAC_CD 가 든다. D2 · D5 · D15 · M1 · M3 · M6 · Y1DOWN · Y1UP 은 보관 기간 구간의 수량이다
- 열: `INVENTORY` 글 3(1 · 2 · 3) · `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 10(101 · 102 · 103 …) · `MKG_OP_CD` 글 17 · `STR_WRHS_CD` 글 78 · `CUSTDY_LOC` 글 341 · `MTRL_PTRN_TP` 글 9(BYPD · GSM · PGSM …) · `ERP_MTRL_CD` 글 4,175 · `MTRL_CD` 글 3,275 · `PROD_MID_CSF` 글 7(01 · 02 · 03 …) · 빈 칸 44% · `PROD_MID_CSF_NM` 글 7(LIME · 부정형 · 불소성 …) · 빈 칸 44% · `PROD_SML_CSF` 글 30 · 빈 칸 44% · `PROD_SML_CSF_NM` 글 30 · 빈 칸 44% · `MTRL_QLT` 글 152 · 빈 칸 44% · `SIGN_CD` 글 993 · 빈 칸 48% · `FRST_WRHG_DT` 글 750 · `D2` 값 1,713 · `D5` 값 88 · `D15` 값 169 · `M1` 값 222 · `M3` 값 380 · `M6` 값 385 · `Y1DOWN` 값 493 · `Y1UP` 값 230 · `SUM_MTRL_QTY` 값 2,300 · `P_PRDN_FAC_CD` 글 10(101 · 102 · 103 …)

### `downtime` — 비가동실적 등록 및 조회

- 받은 날 20261201 ~ 20261209(9 날 · 374 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `ROW_ID`
- 열: `CHK` 글 0 · 빈 칸 100% · `PRDN_FAC_CD` 글 3(101 · 102 · 103) · `MKG_OP_CD` 글 3(C · F · M) · `EQP_CD` 글 24 · `EQP_NM_V` 글 24 · `EQP_NM` 글 24 · `EQP_NONOP_DT` 글 9(2026-12-01 · 2026-12-02 · 2026-12-03 …) · `EQP_NONOP_CD` 글 8(0000 · 7006 · 7010 …) · `EQP_NONOP_NM_V` 글 7(계획_공정휴지_생산조정휴지 · 계획_교체휴지_금형교체 · 계획_교체휴지_주기적교체 …) · `EQP_NONOP_NM` 글 8(0000 : 미입력 · 7006 : 계획_공정휴지_생산조정휴지 · 7010 : 계획_합리화휴지 …) · `FROM_HOUR` 글 96 · `TO_HOUR` 글 94 · `REQ_MI` 값 75 · `AP_FROM_DT` 글 114 · 빈 칸 70% · `AP_TO_DT` 글 114 · 빈 칸 70% · `RMRK` 글 0 · 빈 칸 100% · `PLNT_TP` 글 1(P100) · `EQP_PTRN_CSF` 글 6(550 · 560 · 570 …) · `ROW_ID` 글 374 · `SET_COLOR` 글 0 · 빈 칸 100% · `RPT_NONOP_FG` 글 3(1 · 2 · 3) · `STUS_TP` 글 1(실적) · `INSERT_EMP_NO` 글 8 · `INSERT_EMP_NM` 글 6 · 빈 칸 13% · `MTL_POS` 글 1(A) · `EQP_NONOP_SEQ_NM` 글 2(비가동코드등록 · 휴지종료) · `TC_RCV_DATE` 글 114 · 빈 칸 70% · `EQP_NONOP_CD_OLD` 글 8(0000 · 7006 · 7010 …)

### `run_hours` — 설비가동시간조회

- 받은 날 20261201 ~ 20261209(9 날 · 1,710 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `PRDN_FAC_CD` + `MKG_OP_CD` + `EQP_CD`
- 알려진 문제: 줄에 날 열이 없어 하루씩 받는다 — 설비마다 그 날의 달력 시간 · 가동 · 비가동 시간 · 가동률이다
- 열: `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 14 · `MKG_OP_CD` 글 24 · `EQP_PTRN_CSF` 글 36 · `EQP_CD` 글 147 · `EQP_OP_CLNDR_TM` 값 2 · `EQP_OP_HOUR` 값 35 · `EQP_NONOP_HOUR` 값 35 · `PERC` 값 37 · `EQP_STD_OP_PROD_WGT` 값 360

### `furnace_load` — 로내 적재실적 조회

- 받은 날 20261201 ~ 20261209(9 날 · 1,764 줄) · 받은 날 가운데 오늘부터 3 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `MTRL_NO` + `LD_NO`
- 알려진 문제: 공정(건조 D · 소성 S)마다 받는다 — 공정을 비우면 0 줄이다. 날 열 LD_CMPLTN_DT 는 「26-12-01」 꼴이다
- 열: `MKG_FAC_CD` 글 3(01 · 02 · 15) · `MKG_OP_CD` 글 2(D · S) · `MKG_OP_NM` 글 2(건조 · 소성(T/K)) · `PRDN_FAC_CD` 글 3(101 · 103 · 120) · `PRDN_FAC_NM` 글 3(B123소성공장 · B67불소성공장 · 기능성내화물공장) · `LD_CMPLTN_DT` 글 9(26-12-01 · 26-12-02 · 26-12-03 …) · `CAR_NO` 글 190 · 빈 칸 19% · `LD_NO` 글 771 · `MTRL_CD` 글 115 · `ERP_MTRL_CD` 글 170 · `MTRL_NO` 글 1,672 · `SCRP_EA` 값 5 · `LD_EA` 값 138 · `NET_WGT` 값 104 · `PRDN_WGT` 값 388 · `MTRL_QLT` 글 30 · `SIGN_CD` 글 111 · `PRTNR` 글 11 · `WK_PRSN` 글 0 · 빈 칸 100% · `REG_DT` 글 470 · `P_MKG_OP` 글 2(D · S)

### `weekly_plan` — 성형 주간계획 편성(주간계획 줄)

- 받은 날 20261210 ~ 20261210(1 날 · 120 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `WKLY_PLAN_LOT_NO` + `ERP_MTRL_CD`
- 알려진 문제: 지금 열린 주간계획 번호마다(소성 · 불소성 · 기능성) 설비 × 자재 × 주간계획 로트 한 줄씩이다 — 편성 · 실적 · 남은 매수(WKLY_CMPSTN_EA · WKLY_RST_EA · WKLY_MOD_EA)
- 열: `CHK` 글 0 · 빈 칸 100% · `EQP_CD` 글 15 · `EQP_CD_NM` 글 15 · `EQP_PTRN_CSF` 글 8(500 · 530 · 540 …) · `ERP_MTRL_CD` 글 116 · `MTRL_CD` 글 116 · `MTRL_QLT` 글 26 · `SIGN_CD` 글 106 · `SIGN_DELEGATE` 글 0 · 빈 칸 100% · `SINT_LD_TP` 글 3(D · T · Z) · `WRK_CMPLT_FG` 글 2(0 · 1) · 빈 칸 83% · `NET_WGT` 값 99 · `WKLY_CMPSTN_EA` 값 68 · `LOT_TOT_WGT` 값 115 · `REMARKS` 글 2(2제강 표기 · 보류) · 빈 칸 97% · `WKLY_RST_EA` 값 54 · `WKLY_MOD_EA` 값 80 · `MOLD` 글 63 · 빈 칸 11% · `SPEC_GR` 글 10(N005C · N008C · N013C …) · 빈 칸 56% · `PLAN_TP` 글 2(1 · 2) · `PRTY_RNK` 값 73 · `PLAN_STRT_DT` 글 1(26/12/15 00) · 빈 칸 99% · `PLAN_CMPLT_DT` 글 1(26/12/15 00) · 빈 칸 99% · `WRK_INDT_FG` 글 2(N · Y) · `WKLY_PLAN_NO` 글 3(BU26120701 · CP26121501 · SO26120901) · `WKLY_PLAN_LOT_NO` 글 118 · `PRDN_PLAN_CMPTN_NO` 글 3(01M202007001 · 02M201912001 · 15M201906001) · `PRDN_PLAN_CMPTN_LN` 값 39 · 빈 칸 65% · `FRWD_WKLY_PLAN_NO` 글 6(BU26112401 · BU26113001 · SO26111101 …) · 빈 칸 35% · `FRWD_WKLY_PLAN_LOT_NO` 글 78 · 빈 칸 35% · `MIX_NO` 글 26 · `MIX_NM` 글 31 · `MIX_CD` 글 26 · `DATA_TP` 글 1(PLAN)

### `work_orders` — 성형 작업지시 조회

- 받은 날 20261201 ~ 20261209(9 날 · 1,212 줄) · 받은 날 가운데 오늘부터 2 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 알려진 문제: 작업지시 번호(제조공장 × 날 × 근무조)마다 설비 × 자재 × 주간계획 로트 한 줄씩이다 — 지시 매수 · 실적 매수 · 소요 혼련량
- 열: `CHK` 글 0 · 빈 칸 100% · `WK_INDT_NO` 글 45 · `WKLY_PLAN_NO` 글 13 · `WKLY_PLAN_LOT_NO` 글 130 · `EQP_CD` 글 15 · `EQP_NM` 글 15 · `EQP_SEQ` 값 15 · `MTRL_CD` 글 119 · `ERP_MTRL_CD` 글 119 · `SINT_LD_TP` 글 3(D · T · Z) · `WKLY_CMPSTN_EA` 값 66 · `WKLY_RST_EA` 값 68 · `WKLY_MOD_EA` 값 79 · `INDT_EA` 값 161 · `INIT_RST_EA` 값 90 · `INDT_WGT` 값 239 · `REQ_KNEAD_WGT` 값 240 · `SPCLY_FCTS` 글 6(#01 · #02 · #03 …) · 빈 칸 98% · `WK_INDT_DT` 글 115 · `PRTY_RNK` 값 77 · `OCR_TP` 글 2(1 · 2) · `WK_CMP_CD` 글 2(5068101452 · 5068123529) · `WK_CMP_NM` 글 2((주)성호기업 · (주)포스코켐텍) · `SEQ_NO` 값 15

## 잇는 열

- `WKLY_PLAN_LOT_NO` — `weekly_plan` · `work_orders`
- `WKLY_PLAN_NO` — `weekly_plan` · `work_orders`
- `MTRL_CD` — `press_map` · `lot_size` · `spec_group` · `work_std` · `customer_usage` · `wip_stock` · `furnace_stock` · `stock_age` · `furnace_load` · `weekly_plan` · `work_orders`
- `ERP_MTRL_CD` — `work_std` · `customer_usage` · `wip_stock` · `furnace_stock` · `stock_status` · `stock_age` · `furnace_load` · `weekly_plan` · `work_orders`
- `MTRL_NO` — `wip_stock` · `furnace_stock` · `furnace_load`
- `EQP_CD` — `capacity` · `shift_pattern` · `downtime` · `run_hours` · `weekly_plan` · `work_orders`
- `EQP_PTRN_CSF` — `lot_size` · `capacity` · `equip_spec` · `shift_pattern` · `downtime` · `run_hours` · `weekly_plan`
- `STR_WRHS_CD` — `wip_stock` · `stock_status` · `stock_age`
- `PRTNR` — `press_map` · `lot_size` · `spec_group` · `work_std` · `customer_usage` · `customer_equip` · `orders` · `furnace_load`
- `DELVG_ADDR` — `customer_usage` · `customer_equip` · `orders`
