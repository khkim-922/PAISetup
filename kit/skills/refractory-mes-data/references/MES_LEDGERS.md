# MES 원장 목록

SQL 을 짜기 전에 읽는다 — 고를 원장의 「한 줄」과 키부터 보고, 다른 원장과 이을 때는 「잇는 열」에서 그 열이 든 원장을 찾는다. 키는 받은
줄에서 잰 것이라, 키보다 적은 열로 이으면 줄이 곱으로 분다. 빈 칸 몫은 5% 이상인 열만 적는다. 받은 날 · 줄 수 · 값 보기는 이 글을
지은 PC 가 받은 표본의 것이다(그 PC 가 못 받은 원장은 앞 판의 마디를 이어 받은 날이 앞선다) — 그 PC 의 원장이 아니면 `status <원장>` 이 이 PC 의 것을 낸다. 이 글은 `mes.py catalog` 가 받아 둔 원장에서
짓는다 — 손으로 고치지 않는다.

## 원장

### `press_map` — 자재별 생산설비유형

- 받은 날 20261212 ~ 20261212(1 날 · 9,042 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `SEQ`
- SQL 전에: 자재마다 공정별 설비 유형 우선순위 1 ~ 5(EQP_PTRN_CSF1 ~ 5)를 든다 — 설비 유형 코드는 capacity · equip_spec 의 EQP_PTRN_CSF 와 같은 코드다
- 열: `SEQ` 값 9,042 · `MTRL_CD` 글 8,865 · `MKG_FAC_CD` 글 7(01 · 02 · 03 …) · `MKG_OP_CD` 글 9(BH · BM · BP …) · `MTRL_QLT` 글 403 · `SIGN_CD` 글 3,445 · `PRTNR` 글 188 · `UNIT_WGT` 값 1,103 · `MKG_OP_CD_NM` 글 8(SILO(클린커제품) · S처리 · 반제품 …) · `EQP_PRTY_RNK1` 글 2(0 · 1) · `EQP_PTRN_CSF1` 글 27 · `EQP_PRTY_RNK2` 글 2(0 · 1) · `EQP_PTRN_CSF2` 글 14 · 빈 칸 82% · `EQP_PRTY_RNK3` 글 2(0 · 1) · `EQP_PTRN_CSF3` 글 13 · 빈 칸 98% · `EQP_PRTY_RNK4` 글 2(0 · 1) · `EQP_PTRN_CSF4` 글 4(500 · 530 · 540 …) · 빈 칸 100% · `EQP_PRTY_RNK5` 글 1(0) · `EQP_PTRN_CSF5` 글 0 · 빈 칸 100% · `LAST_UPDATED_TIMESTAMP` 글 1,303

### `lead_time` — 제품별 소요공기기준

- 받은 날 20261213 ~ 20261213(1 날 · 17 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `PROD_GR_CD`
- SQL 전에: 제품군마다 단계별 소요 일수(원료 발주 · 혼련 · 성형 · 건조 · 소성 · 선별 · 가공 · 포장 · 출하 …)의 기준이다 — 실측 공기가 아니다
- 열: `PROD_GR_CD` 글 17 · `PROD_GR_NM` 글 17 · `ROW_KORDNG_USE_DD` 값 2 · `ROW_IMPDNG_USE_DD` 값 2 · `ROW_WRHG_USE_DD` 값 2 · `PURH_USE_DD` 값 2 · `MIX_USE_DD` 값 2 · `ORD_USE_DD` 값 2 · `DSGN_USE_DD` 값 2 · `PRDN_PLAN_USE_DD` 값 2 · `WEEK_PLAN_USE_DD` 값 2 · `PRES_USE_DD` 값 2 · `DRY_USE_DD` 값 2 · `SINT_USE_DD` 값 3 · `SEL_USE_DD` 값 2 · `PROC_USE_DD` 값 2 · `PCKG_USE_DD` 값 3 · `SHP_INDT_USE_DD` 값 2 · `VHLC_INDT_USE_DD` 값 2 · `DOM_SHP_USE_DD` 값 2 · `EXP_SHP_USE_DD` 값 2 · `BUSIN_USE_DD` 값 1 · `INSP_USE_DD` 값 2

### `lot_size` — 자재별 생산LOT량 기준

- 받은 날 20261213 ~ 20261213(1 날 · 15,758 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: PRDN_LOT 이 0 인 줄은 Lot 이 아직 안 정해진 자재다(화면의 「Lot 미설정」 · find2 는 그 줄만 낸다)
- 열: `RCVG_TP` 글 3(A · B · C) · `PROD_GR_CD` 글 8(10 · 20 · 21 …) · `MTRL_CD` 글 15,189 · `MTRL_QLT` 글 508 · `SIGN_CD` 글 5,520 · `PRTNR` 글 202 · `NET_WGT` 값 1,870 · `SINT_TEMP_TP` 글 7 · 빈 칸 62% · `EQP_PTRN_CSF` 글 23 · 빈 칸 49% · `MM_PRDN_WGT` 값 381 · 빈 칸 97% · `UNIT_TP` 글 2(EA · KG) · `PRDN_LOT` 값 17 · `LAST_UPDATED_TIMESTAMP` 글 304 · `LAST_UPDATED_USER_ID` 글 5 · 빈 칸 14%

### `capacity` — 설비별 생산능력 기준

- 받은 날 20261212 ~ 20261212(1 날 · 5,969 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CMPSTN_YYMM` 글 70 · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 6(01 · 02 · 03 …) · `MKG_FAC_CD_NAME` 글 6(기능성내화물공장 · 부정형공장 · 불소성공장 …) · `PRDN_FAC_CD` 글 8(101 · 102 · 103 …) · `PRDN_FAC_CD_NAME` 글 9(- · B123소성공장 · B45불소성공장 …) · `MKG_OP_CD` 글 9(B · C · D …) · `MKG_OP_CD_NAME` 글 10(- · 가공 · 건조 …) · `EQP_PTRN_CSF` 글 21 · `EQP_PTRN_CSF_NAME` 글 22 · `EQP_CD` 글 46 · `EQP_CD_NAME` 글 47 · `MM3_PLAN_STOP_HOUR` 값 305 · `MM2_PLAN_STOP_HOUR` 값 284 · `MM1_PLAN_STOP_HOUR` 값 265 · `NXT_PLAN_STOP_HOUR` 값 2 · `MM3_PRD_STOP_HOUR` 값 261 · `MM2_PRD_STOP_HOUR` 값 260 · `MM1_PRD_STOP_HOUR` 값 259 · `NXT_PRD_STOP_HOUR` 값 2 · `MM3_FAIL_HOUR` 값 273 · `MM2_FAIL_HOUR` 값 261 · `MM1_FAIL_HOUR` 값 236 · `NXT_FAIL_HOUR` 값 2 · `MM3_WORK_HOUR` 값 467 · `MM2_WORK_HOUR` 값 465 · `MM1_WORK_HOUR` 값 441 · `NXT_WORK_HOUR` 값 0 · 빈 칸 100% · `MM3_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM2_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM1_REV_OP_RATE` 값 0 · 빈 칸 100% · `NXT_REV_OP_RATE` 값 0 · 빈 칸 100% · `MM3_OP_TATE` 값 0 · 빈 칸 100% · `MM2_OP_TATE` 값 0 · 빈 칸 100% · `MM1_OP_TATE` 값 0 · 빈 칸 100% · `NXT_OP_TATE` 값 0 · 빈 칸 100% · `MM3_TON_HOUR` 값 295 · `MM2_TON_HOUR` 값 293 · `MM1_TON_HOUR` 값 276 · `AVG_TON_HOUR` 값 277 · `MM3_PRDN_WGT` 값 2,179 · `MM2_PRDN_WGT` 값 2,188 · `MM1_PRDN_WGT` 값 2,194 · `NXT_PRDN_CMPT_WGT` 값 2,287 · `NXT_PRDN_CAPA` 값 57 · `NXT_PRDN_PLAN_WGT` 값 63 · 빈 칸 83% · `NINUS` 값 25 · 빈 칸 83%

### `equip_spec` — 설비/규격 처리능력

- 받은 날 20261212 ~ 20261212(1 날 · 196 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `SEQ` 글 1(0) · `MKG_FAC_CD` 글 4(01 · 02 · 03 …) · `MKG_OP_CD` 글 2(F · P) · `MKG_OP_CD_NAME` 글 2(F : 성형 · P : 포장) · `EQP_PTRN_CSF` 글 20 · `EQP_PTRN_CSF_NAME` 글 20 · `METAL_TP` 글 2(M · N) · 빈 칸 13% · `SPEC_GR` 글 43 · `SPEC_GR_SAVE` 글 43 · `NUM` 값 31 · `WGT` 값 9 · 빈 칸 81% · `HETSM_BRCK_TP` 글 2(C · T) · 빈 칸 13% · `EQP_CAPA_UNIT_TP` 글 11(003 · 005 · 008 …) · 빈 칸 13% · `UNIT_WGT_FROM` 값 12 · 빈 칸 13% · `UNIT_WGT_TO` 값 11 · 빈 칸 13%

### `spec_group` — 자재별 규격그룹 기준

- 받은 날 20261213 ~ 20261213(1 날 · 8,898 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_CD`
- 열: `SEQ` 값 8,898 · `MKG_FAC_CD` 글 7(01 · 02 · 03 …) · `MKG_OP_CD` 글 7(BP · BS · C …) · `MKG_OP_CD_NM` 글 8( :  · BP : 포장 · BS : S처리 …) · `MTRL_CD` 글 8,898 · `PROD_GR_CD` 글 9(공통 · 돌로마이트 · 부정형 …) · `PRTNR` 글 192 · `MTRL_QLT` 글 410 · `SIGN_CD` 글 3,438 · `UNIT_WGT` 값 1,153 · `METAL_TP` 글 2(M · N) · `METAL_TP_NM` 글 2(금속미부착 · 금속부착) · `HETSM_BRCK_TP` 글 2(C · T) · 빈 칸 40% · `SPEC_GR` 글 40 · 빈 칸 34% · `SPEC_GR_COMBO` 글 40 · 빈 칸 34% · `ETC1` 글 11(003 · 005 · 008 …) · `IG_LOSS_RT` 글 12(0.3 · 0.6 · 0.8 …) · 빈 칸 26% · `CREATED_TIMESTAMP` 글 1,110

### `lot_group` — 주간계획 Lot Group 기준

- 받은 날 20261213 ~ 20261213(1 날 · 72 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 글 0 · 빈 칸 100% · `MKG_FAC_CD` 글 1(02) · `EQP_PTRN` 글 0 · 빈 칸 100% · `EQP_PTRN_NM` 글 0 · 빈 칸 100% · `MTRL_QLT` 글 1(*) · `SIGN_DELEGATE` 글 72 · `SIGN1` 글 72 · `SIGN2` 글 71 · `SIGN3` 글 52 · 빈 칸 28% · `SIGN4` 글 43 · 빈 칸 40% · `SIGN5` 글 34 · 빈 칸 53% · `SIGN6` 글 23 · 빈 칸 68% · `SIGN7` 글 22 · 빈 칸 69% · `SIGN8` 글 17 · 빈 칸 76% · `SIGN9` 글 12(10814-14 · 10815-17 · 10819-28 …) · 빈 칸 83% · `SIGN10` 글 8(10814-16 · 11713-2 · 11718-18 …) · 빈 칸 89% · `SIGN11` 글 7(10814-2 · 11713-5 · 11718-20 …) · 빈 칸 90% · `SIGN12` 글 3(11718-21 · 14409-4 · 23352) · 빈 칸 96% · `SIGN13` 글 3(11718-23 · 14409-5 · 23353) · 빈 칸 96% · `SIGN14` 글 0 · 빈 칸 100% · `SIGN15` 글 0 · 빈 칸 100% · `USE_YN` 글 1(0)

### `shift_pattern` — 설비별 근무형태 기준

- 받은 날 20261212 ~ 20261212(1 날 · 193 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 글 1(0) · `PLNT_TP` 글 1(P100) · `PLNT_TP_NM` 글 1(내화물 제조) · `MKG_FAC_CD` 글 10(01 · 02 · 03 …) · `MKG_FAC_NM` 글 9(광양화성공장 · 기능성내화물공장 · 기타 …) · `MKG_FAC2_CD` 글 14 · `MKG_FAC2_NM` 글 14 · `MKG_OP_CD` 글 24 · `MKG_OP_CD_NM` 글 24 · `EQP_PTRN` 글 8(10 · 20 · 30 …) · `EQP_PTRN_NM` 글 8(건조 · 미관리 · 분쇄 …) · `EQP_PTRN_CSF` 글 36 · `EQP_PTRN_CSF_NM` 글 35 · 빈 칸 26% · `EQP_CD` 글 147 · `EQP_NM` 글 143 · 빈 칸 25% · `WK_SHT_SHAP_CD` 글 7(R5 · R7 · S5 …) · `WK_SHT_SHAP_NM` 글 7(2조 2교대 주5일 근무 · 2조 2교대 주7일 근무 · 3조 3교대 주7일 근무 …) · `OP_FG` 글 1(Y) · 빈 칸 37% · `WK_CMP_CD` 글 2(5068101452 · 5068123529) · 빈 칸 90% · `WL_CMP_NM` 글 2(5068101452 · 5068123529) · 빈 칸 90% · `PRDN_VRSN` 글 19 · 빈 칸 89% · `LEVEL_2_EQP_CD` 글 18 · 빈 칸 89%

### `work_std` — 작업지시기준(B7,소성)

- 받은 날 20261213 ~ 20261213(1 날 · 9,043 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `ERP_MTRL_CD`
- SQL 전에: 자재마다 생산 일정 프로필 · 팔레트 적재 매수 · 포장 꼴 · 프레스 한 번의 매수 따위 — 작업지시를 짓는 기준이다
- 열: `SEQ_NO` 값 9,043 · `CHK` 글 0 · 빈 칸 100% · `ERP_MTRL_CD` 글 9,043 · `MTRL_CD` 글 7,658 · `MTRL_QLT` 글 202 · `SIGN_CD` 글 3,067 · `PRTNR` 글 138 · `ERP_MTRL_CD2` 글 9,043 · `PRDN_SCH_PRFL` 글 4(FF01 · FF02 · FF03 …) · `PRES_PLT_LD_EA` 값 9 · 빈 칸 100% · `PCKG_PLT_LD_EA` 값 8 · 빈 칸 100% · `IMP_FG` 글 2(N · Y) · 빈 칸 95% · `PCKG_PAL_TP` 글 6(S110 · S950 · W127 …) · 빈 칸 95% · `PCKG_TP` 글 4(A · C · G …) · 빈 칸 95% · `PRT_COL` 글 5(1 · 2 · 3 …) · `EA_PER_PRES` 글 2(1 · 2) · 빈 칸 95% · `IMP_MED_MAT` 값 3 · 빈 칸 95% · `PRT_CNT` 글 2(3 · 4) · `MAT_LEN` 값 12 · 빈 칸 100% · `MAT_WID_U` 값 10 · 빈 칸 100% · `MAT_WID_B` 값 9 · 빈 칸 100% · `MAT_THK_1` 값 4 · 빈 칸 100% · `MAT_THK_2` 값 4 · 빈 칸 100% · `BAND_TP` 글 13 · 빈 칸 98% · `REG_YN` 글 1(Y)

### `customer_usage` — 거래처별 내화물 사용현황

- 받은 날 20261212 ~ 20261212(1 날 · 4,351 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 거래처 · 납품처 설비마다 쓰는 재질 · 부호다
- 열: `CHK` 값 1 · `ERP_MTRL_CD` 글 2,390 · `JS_CHK` 글 2(J · S) · `MTRL_CD` 글 2,232 · `PRTNR` 글 54 · `PRTNR_NM` 글 52 · `DELVG_ADDR` 글 125 · `DELVG_ADDR_NM` 글 123 · `DELVG_MTRL_QLT` 글 398 · `DELVG_SIGN_CD` 글 1,446 · `PROD_GR_CD` 글 7(10 · 20 · 21 …) · `PROD_GR_NM` 글 7(기타 · 돌로마이트 · 부정형 …) · `MTRL_QLT` 글 253 · `SIGN_CD` 글 1,364 · `PCKG_EA` 값 82 · 빈 칸 70% · `UNIT_WGT` 값 239 · `HYEAR_AVG_REQ_QTY` 값 576 · `HYEAR_AVG_REQ_WGT` 값 1,921 · `ORD_PTRN` 글 5(GP00 · PK01 · PK02 …) · 빈 칸 35% · `ORD_PTRN_NM` 글 4(GS품재포장 · 포장(B123공장) · 포장(B4567공장) …) · 빈 칸 37% · `DELVG_EQP_NM` 글 1(19) · 빈 칸 100% · `REG_FG` 글 2(N · Y) · `USE_SCTN` 글 1(D) · 빈 칸 100% · `USE_FG` 글 1(Y) · `USE_FG_CHK` 글 1(1) · `SPCLY_FCTS` 글 0 · 빈 칸 100% · `DRAG_A` 글 0 · 빈 칸 100% · `DRAG_B` 글 0 · 빈 칸 100%

### `customer_equip` — 납품처(전로) 설비관리

- 받은 날 20261212 ~ 20261212(1 날 · 18 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 값 1 · `PRTNR` 글 2 · `DELVG_ADDR` 글 9 · `DELVG_ADDR_NM` 글 9 · `DELVG_ADDR_EQP_NO` 글 3 · `DELVG_ADDR_EQP_NO2` 글 3 · `U_TIME` 글 18

### `converter_profile` — 전로 Profile

- 받은 날 20261213 ~ 20261213(1 날 · 13,925 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 판매처(PRTNR) · 납품처 전로(DELVG_ADDR)의 Profile 차수(PROFILE_SEQ)마다 자재(ERP_MTRL_CD) 한 줄씩이다 — 판매처는 광양 KYO1 · 포항 PHO1 이다(포항은 사용중지 판매처인데 줄이 남아 있다). 줄이 만 개를 넘는다
- 열: `CHK` 글 0 · 빈 칸 100% · `PROFILE_SEQ` 값 27 · `PRTNR` 글 2 · `PRTNR_NM` 글 3 · `DELVG_ADDR` 글 9 · `DELVG_ADDR_NM` 글 9 · `ERP_MTRL_CD` 글 949 · `MTRL_CD` 글 788 · `DELVG_MTRL_QLT` 글 72 · `DELVG_SIGN_CD` 글 556 · `MTRL_QLT` 글 41 · `SIGN_CD` 글 514 · `UNIT_WGT` 값 458 · `REQ_EA` 값 629 · `REQ_WGT` 값 1,184 · `PROFILE_DSGN_DAY` 글 104 · `PROFILE_LAST_UPT_DAY` 글 62 · `BLD_FCE_USE_PART` 글 4(D · E · F …) · 빈 칸 100% · `BLD_FCE_USE_PART_NM` 글 4(R/B(너클) · 바닥 · 벽체 …) · 빈 칸 100% · `SPCLY_FCTS` 글 35 · 빈 칸 24% · `H_ERP_MTRL_CD` 글 949 · `H_MTRL_CD` 글 788 · `H_PRTNR` 글 2 · `H_DELVG_ADDR` 글 9 · `H_DELVG_MTRL_QLT` 글 73 · `H_DELVG_SIGN_CD` 글 604 · `H_MTRL_QLT` 글 41 · `H_SIGN_CD` 글 514 · `P_SALES_CD` 글 2(KYO1 · PHO1)

### `shift_type` — 가동 형태 기준

- 받은 날 20261212 ~ 20261212(1 날 · 15 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 근무형태 코드(CODE · R5 ~ V7)마다 요일별 가동 여부(MON ~ SUN_WK_SHT_FG 1 · 0)와 하루 시간(DAY_WK_SHT_HOUR)이다. 설비가 어느 코드를 쓰나는 설비 가동 계획 화면(p110100040)에 든다 — 서버에 무거워 원장으로 안 받는다. CHK · EVENT_KEY 는 화면 상태 열이라 값이 늘 같다
- 열: `CHK` 값 1 · `EVENT_KEY` 글 1(update) · `CODE` 글 15 · `NAME` 글 15 · `DAY_WK_SHT_HOUR` 글 3(16 · 24 · 8) · `DAY_WK_SHT_HOUR_NM` 글 3(16 : 16Hr/일 · 24 : 24Hr/일 · 8 : 8Hr/일) · `WK_SHT_FG` 글 3(주5일 · 주6일 · 주7일) · `MON_WK_SHT_FG` 값 1 · `TUES_WK_SHT_FG` 값 1 · `WEN_WK_SHT_FG` 값 1 · `THR_WK_SHT_FG` 값 1 · `FRI_WK_SHT_FG` 값 1 · `SAT_WK_SHT_FG` 값 2 · `SUN_WK_SHT_FG` 값 2 · `WK_SHT_SHAP` 글 9(주5일(16Hr/일) · 주5일(24Hr/일) · 주5일(8Hr/일) …)

### `crush_tank_mtrl` — 분쇄 탱크별 자재코드 기준

- 받은 날 20261212 ~ 20261212(1 날 · 483 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 분쇄 공장의 저장위치(야적 · TANK · 조업자재 창고)마다 보관위치 × 자재 한 줄씩이다 — 줄이 있는 공장만 든다(102 · 111 은 없다). POWDER_TP · CUSTDY_LOC_NM 은 빈 줄이 많다
- 열: `CHK` 글 0 · 빈 칸 100% · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 4(01 · 02 · 03 …) · `PRDN_FAC_CD` 글 7(101 · 103 · 104 …) · `MKG_OP_CD` 글 1(C) · `STR_WRHS_CD` 글 20 · `CUSTDY_LOC` 글 296 · `CUSTDY_LOC_NM` 글 293 · `ERP_MTRL_CD` 글 301 · `ERP_MTRL_NM` 글 295 · `REQ_ERP_MTRL_CD` 글 109 · `REQ_ERP_MTRL_NM` 글 107 · `POWDER_TP` 글 2(1 · 2) · 빈 칸 52% · `strPrdnFacCd` 글 7(101 · 103 · 104 …)

### `mix_pattern` — 혼련공정Pattern기준

- 받은 날 20261212 ~ 20261212(1 날 · 22,924 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `SEQ_NO`
- SQL 전에: 혼련 패턴(공장 × 패턴 번호)마다 투입 원료 한 줄씩이다 — 한 번에 2만 줄이 넘는다. 공장 열이 빈 줄이 몇 있다
- 열: `CHK` 글 0 · 빈 칸 100% · `SEQ_NO` 글 22,924 · `PRDN_FAC_CD` 글 7(101 · 103 · 104 …) · `MKG_OP_CD` 글 1(M) · `PATTERN_NO` 글 1,947 · `STR_LOC` 글 311 · 빈 칸 16% · `MTRL_QLT` 글 210 · `MIX_NO` 글 1,833 · `USE_ERP_MTRL_CD` 글 478 · `USE_ERP_MTRL_NM` 글 196 · 빈 칸 23% · `USE_ERP_MTRL_CD_OLD` 글 478 · `RST_ERP_MTRL_CD` 글 333 · `RST_ERP_MTRL_NM` 글 215 · `RST_ERP_MTRL_CD_OLD` 글 333 · `ESBTM_VAL` 값 591 · `ROW_MTRL_TANK_NO` 글 82 · 빈 칸 40% · `STICK_CMPSTN_FG` 글 2(0 · 1) · `RE_MIX_FG` 글 2(0 · 1) · `HMI_GR` 글 3(B6 · B7 · MY-H54) · 빈 칸 100%

### `mgt_dly_mtrl` — 재고관리 자재 현황

- 받은 날 20261213 ~ 20261213(1 날 · 29 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 관리일지(포장자재 · 집진 BAG · 조업일지 따위)마다 소모 대상 자재 한 줄씩이다 — 전 일지가 든다(화면의 일지 콤보에 없는 일지도 온다)
- 열: `CHK` 글 1(0) · `PLNT_TP` 글 2(P100 · P700) · `MKG_FAC_CD` 글 5(01 · 02 · 04 …) · `MKG_OP_CD` 글 5(B · C · I …) · `MGT_DLY_REC_CD` 글 8(0000000001 · 0000000002 · 0000000004 …) · `MTRL_NM` 글 23 · `STR_WRHS_CD` 글 7(C101 · E305 · NP01 …) · 빈 칸 24% · `USE_FG` 글 1(1)

### `wrhs_map` — 저장창고관리 기준

- 받은 날 20261213 ~ 20261213(1 날 · 671 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 저장창고 × 보관위치 × 탱크마다 한 줄이다(생산 탱크 · L2 탱크 번호 · 사용 여부) — 플랜트 P100 만 든다
- 열: `CHK` 값 1 · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 9(01 · 02 · 03 …) · `PRDN_FAC_CD` 글 14 · `MKG_OP_CD` 글 24 · `STR_WRHS_CD` 글 222 · `CUSTDY_LOC` 글 644 · `TANK_NO` 글 180 · `PROD_WRHS_GRPNG` 글 6(10 · 11 · 12 …) · 빈 칸 97% · `TNK_CUSTDY_CD_LOC_CD` 글 2 · 빈 칸 36% · `LEVEL_2_TANK_NO` 글 112 · 빈 칸 62% · `SET_PLNT_TP` 글 1(P100) · `SET_MKG_FAC_CD` 글 9(01 · 02 · 03 …) · `SET_PRDN_FAC_CD` 글 14 · `SET_MKG_OP_CD` 글 24 · `SET_STR_WRHS_CD` 글 222 · `SET_CUSTDY_LOC` 글 644 · `SET_TANK_NO` 글 180 · `USE_YN` 글 2(N · Y)

### `new_mtrl_name` — 신내화 원료명 기준

- 받은 날 20261213 ~ 20261213(1 날 · 18 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- 열: `CHK` 글 1(0) · `RAW_ERP_MTRL_CD` 글 9(RDCR-B-M · RDCR-L-100+ · RDCR-M-100- …) · `RAW_MTRL_ITEM_SEQ` 글 18 · `RAW_MTRL_ITEM_NM` 글 18 · `MTRL_PRTCLS` 글 9(신내화공장 폐내화물 벌크 · 신내화공장 폐내화물 분쇄물 · 신내화물 고철 …) · `SPLY_CMP_CD` 글 1(5068100017) · 빈 칸 39% · `SPLY_CMP_NM` 글 1((주)포스코포항) · 빈 칸 39%

### `orders` — 주문 등록 및 조회

- 받은 날 20261213 ~ 20261213(1 날 · 4,778 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 주문 머리 한 줄씩이다(납기를 가리지 않고 다 든다) — 진도(ORD_PRG_RT_TP)는 받은 날의 것이다. 줄(행번) · 공정 진행은 재료별 진행현황 화면(c110300050)에 든다 — 서버에 무거워 원장으로 안 받는다
- 열: `CHK` 값 1 · `ORD_HD_NO` 글 4,755 · `PRDN_ORD_TP` 글 3(A · B · C) · `PRDN_ORD_NM` 글 3(계획생산 · 수주생산 · 전로용생산) · `RCVG_TP` 글 7(A · B · C …) · `RCVG_NM` 글 7(공사용 · 내수수주품 · 수출수주품 …) · `PRTNR` 글 106 · `DELVG_ADDR` 글 167 · `DELVG_ADDR_NM` 글 156 · `DELVG_ADDR_EQP_NO` 값 3 · 빈 칸 99% · `DELVG_ADDR_EQP_CNT` 값 14 · 빈 칸 99% · `ORD_STUS_CHG_DT` 글 821 · `ORD_DLVRY` 글 613 · `CR_TIME` 글 821 · `STK_USE_EXAM_CD` 글 0 · 빈 칸 100% · `ORD_RQST_CHRGR` 글 56 · `ORD_RQST_CHRGR_NM` 글 45 · 빈 칸 13% · `ORD_PRG_RT_TP` 글 2(A · G) · `ORD_PRG_RT_TP_NM` 글 2(생산종결,입고종결 · 주문확정대기) · `PLNT_TP` 글 1(P100) · `ORD_STUS_TP` 글 3(1 · 2 · 3) · `ORD_STUS_TP_NM` 글 3(예정 · 종료 · 진행)

### `wip_stock` — 내화물 공정별 상세재고 조회

- 받은 날 20261213 ~ 20261213(1 날 · 18,084 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_NO` + `PRG_RT_CD`
- SQL 전에: 팔레트(MTRL_NO)마다 지금 공정 · 진도 · 저장창고다(화면의 「Pallet별」). 자재별 합은 find2 — 원장에서 GROUP BY 로 짓는다
- 열: `MTRL_CD` 글 1,353 · `ERP_MTRL_CD` 글 1,850 · `PRE_MKG_OP_CD` 글 6(D · F · G …) · `PRE_MKG_OP_NM` 글 6(가공 · 건조 · 선별 …) · `PRDN_QTY` 값 288 · `CRTN_DT` 글 1,585 · `CUR_MKG_OP_NM` 글 5(가공 · 건조 · 선별 …) · `PRG_RT_CD` 글 7(D1 · DB · GG …) · `PRG_RT_NM` 글 7(가공대기 · 건조로내 · 건조적재대기 …) · `MTRL_QTY` 값 280 · `UNIT_WGT` 값 656 · `MTRL_WGT` 값 3,496 · `STR_WRHS_CD` 글 32 · `STR_WRHS_NM` 글 32 · `CUSTDY_LOC` 글 32 · `MTRL_NO` 글 17,732

### `furnace_stock` — 로내 재고 현황

- 받은 날 20261213 ~ 20261213(1 날 · 414 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `MTRL_NO`
- 열: `TP` 글 0 · 빈 칸 100% · `LIST_SEQ` 값 1 · `LD_NO` 글 163 · `MKG_FAC_CD` 글 3(01 · 02 · 15) · `MKG_OP_CD` 글 2(D · S) · `CHRGNG_EQP_CD` 글 6(101320 · 102231 · 103703 …) · `CHRGNG_EQP_NM` 글 6(B1건조 건조로 B실 · B1소성 소성로 신설 T/K · B4건조 건조로 …) · `CHRGNG_EQP_NO` 글 2(1 · 2) · 빈 칸 72% · `FCE_IN_FLD_NO` 값 46 · `CAR_NO` 글 68 · 빈 칸 18% · `MTRL_CD` 글 90 · `ERP_MTRL_CD` 글 93 · `LD_EA` 값 97 · `MTRL_NO` 글 414 · `SMPL_YN` 글 0 · 빈 칸 100%

### `stock_status` — 재고현황

- 받은 날 20261213 ~ 20261213(1 날 · 12,121 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 자재 · 저장창고마다 MES 수량(MES)과 SAP 수량(SAP)을 나란히 든다 — 두 값이 다른 줄이 MES · SAP 의 어긋남이다
- 열: `ERP_MTRL_CD` 글 8,137 · `STR_WRHS_CD` 글 126 · `MES` 값 2,480 · `SAP` 값 3,220

### `stock_age` — 보관기간별재고조회

- 받은 날 20261212 ~ 20261212(1 날 · 7,594 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 공장마다 받아 줄에 PRDN_FAC_CD 가 든다. D2 · D5 · D15 · M1 · M3 · M6 · Y1DOWN · Y1UP 은 보관 기간 구간의 수량이다
- 열: `INVENTORY` 글 3(1 · 2 · 3) · `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 10(101 · 102 · 103 …) · `MKG_OP_CD` 글 17 · `STR_WRHS_CD` 글 78 · `CUSTDY_LOC` 글 341 · `MTRL_PTRN_TP` 글 9(BYPD · GSM · PGSM …) · `ERP_MTRL_CD` 글 4,179 · `MTRL_CD` 글 3,277 · `PROD_MID_CSF` 글 7(01 · 02 · 03 …) · 빈 칸 44% · `PROD_MID_CSF_NM` 글 7(LIME · 부정형 · 불소성 …) · 빈 칸 44% · `PROD_SML_CSF` 글 30 · 빈 칸 43% · `PROD_SML_CSF_NM` 글 30 · 빈 칸 43% · `MTRL_QLT` 글 153 · 빈 칸 43% · `SIGN_CD` 글 994 · 빈 칸 48% · `FRST_WRHG_DT` 글 751 · `D2` 값 1,720 · `D5` 값 96 · `D15` 값 161 · `M1` 값 221 · `M3` 값 385 · `M6` 값 386 · `Y1DOWN` 값 497 · `Y1UP` 값 230 · `SUM_MTRL_QTY` 값 2,307 · `P_PRDN_FAC_CD` 글 10(101 · 102 · 103 …)

### `month_material_plan` — 월 사용계획

- 받은 날 20261212 ~ 20261212(1 날 · 491 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 원료 자재(ERP_MTRL_CD)마다 기준월(P_YYYYMM 열)부터 네 달의 계획 · 사용 · 발주 수량이다 — QUAN · REQU 의 접미(없음 · 1 · 2 · 3)는 기준월 + 0 ~ 3 달이다. 기준월마다 계획판이 따로라 줄 수가 다르다. 받는 날의 달부터 네 기준월을 받아 줄에 P_YYYYMM 열이 붙는다(아직 안 선 기준월은 0 줄)
- 열: `ERP_MTRL_CD` 글 234 · `MTRL_PRTCLS` 글 233 · `SFTY_STK_WGT` 값 1 · `PROC_QTY` 값 1 · 빈 칸 73% · `STOCK_QTY` 값 98 · 빈 칸 73% · `TSTOCK_QTY` 값 98 · 빈 칸 73% · `QUAN_YYMM` 값 184 · 빈 칸 52% · `QUAN1_YYMM` 값 85 · 빈 칸 74% · `QUAN2_YYMM` 값 82 · 빈 칸 74% · `QUAN3_YYMM` 값 0 · 빈 칸 100% · `REQU_YYMM` 값 45 · `REQU1_YYMM` 값 1 · `REQU2_YYMM` 값 1 · `REQU3_YYMM` 값 1 · `ORD1_QTY` 값 4 · 빈 칸 99% · `ORD2_QTY` 값 1 · 빈 칸 99% · `ORD3_QTY` 값 1 · 빈 칸 99% · `SHIP_QTY` 값 0 · 빈 칸 100% · `PORT_QTY` 값 0 · 빈 칸 100% · `CUSTOM_QTY` 값 0 · 빈 칸 100% · `P_YYYYMM` 글 3(202612 · 202701 · 202702)

### `quality_stock_p` — 저장창고별 재고 품질 추적

- 받은 날 20261213 ~ 20261213(1 날 · 53,497 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 제품 Pallet(PCKG_MTRL_NO) 한 개마다 저장창고 · 입고 · 보관 기준일 · 품질 검사값 한 줄이다. 입고일을 가리지 않고 제품상태 2(진행)만 든다 — 출하가 끝난 것(3)은 안 든다. 자사(J) · 소싱품(S)이 함께 들고 열 P_PROD_FG 가 가른다
- 열: `STR_WRHS_CD` 글 27 · `STR_WRHS_DT` 글 14,590 · `LGPLA` 글 6,774 · 빈 칸 64% · `MTRL_STD_STORE_DAYS` 값 4 · 빈 칸 35% · `REMAIN_DAYS` 값 1,569 · 빈 칸 35% · `WK_DT` 글 1,168 · 빈 칸 17% · `PCKG_MTRL_NO` 글 25,321 · `PCKG_ERP_MTRL_CD` 글 3,491 · `PCKG_NET_WGT` 값 808 · `PCKG_QTY` 값 671 · `PCKG_WGT` 값 4,464 · `PCKG_PROD_GR_CD` 글 10(10:소성 · 20:불소성 · 21:불소성(기능성내화물) …) · `PCKG_MTRL_QLT` 글 264 · `PCKG_SIGN_CD` 글 1,653 · `PRES_MTRL_NO` 글 26,260 · `PRES_ERP_MTRL_CD` 글 2,845 · `PRES_LOT_NO` 글 5,534 · `REMARKS` 글 129 · 빈 칸 95% · `PO_NO` 글 2,106 · `PRES_QTY` 값 456 · 빈 칸 14% · `PRES_WGT` 값 4,024 · 빈 칸 14% · `PRES_MTRL_QLT` 글 187 · 빈 칸 14% · `PRES_SIGN_CD` 글 1,337 · 빈 칸 14% · `PRES_UNIT_WGT` 값 505 · 빈 칸 29% · `R4P7N030_V1` 값 62 · 빈 칸 31% · `R4P7N030_V2` 값 60 · 빈 칸 31% · `R6P4N050_V1` 값 137 · 빈 칸 98% · `R6P4N080_V1` 값 1,693 · 빈 칸 50% · `R6P3N060_V1` 값 154 · 빈 칸 30% · `R6P3N060_V2` 값 149 · 빈 칸 30% · `R6P3N090_V1` 값 58 · 빈 칸 30% · `R6P3N090_V2` 값 57 · 빈 칸 30% · `R6P3N200_V1` 값 780 · 빈 칸 30% · `R6P3N200_V2` 값 778 · 빈 칸 30% · `R6P3N260_V1` 값 172 · 빈 칸 88% · `R6P3N260_V2` 값 140 · 빈 칸 91% · `VLTN_CD` 글 2(불합격 · 합격) · 빈 칸 12% · `INSPT_PRGS_STUS` 글 3(검사완료 · 검사의뢰 · 분석중) · 빈 칸 10% · `MIX_CD` 글 201 · 빈 칸 31% · `RE_INSPT_CNT` 글 3(0 · 1 · 2) · 빈 칸 22% · `PLT_VLTN_CD` 글 5(검사전 · 검사중 · 불합격 …) · 빈 칸 6% · `P_PROD_FG` 글 2(J · S)

### `quality_stock_s` — 저장창고별 재고 품질 추적

- 받은 날 20261213 ~ 20261213(1 날 · 26,149 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 반제품 재고의 저장창고 · 입고 · 품질 한 줄씩이다 — 입고일을 가리지 않고, 제품과 달리 제품상태로 걸러지지 않는다. 자사(J) · 소싱품(S)이 함께 들고 열 P_PROD_FG 가 가른다
- 열: `STR_WRHS_CD` 글 32 · `STR_WRHS_DT` 글 17,636 · `PCKG_MTRL_NO` 글 17,646 · `WK_DT` 글 1,567 · `PCKG_ERP_MTRL_CD` 글 1,812 · `PCKG_NET_WGT` 값 653 · `PCKG_QTY` 값 276 · `PCKG_WGT` 값 3,464 · `PCKG_PROD_GR_CD` 글 4(10:소성 · 20:불소성 · 21:불소성(기능성내화물) …) · `PCKG_MTRL_QLT` 글 94 · `PCKG_SIGN_CD` 글 1,000 · `PRES_MTRL_NO` 글 19,557 · `PRES_ERP_MTRL_CD` 글 1,362 · `PRES_LOT_NO` 글 2,966 · `REMARKS` 글 151 · 빈 칸 97% · `PO_NO` 글 1,251 · `PRES_QTY` 값 250 · `PRES_WGT` 값 2,939 · `PRES_MTRL_QLT` 글 91 · `PRES_SIGN_CD` 글 826 · `PRES_UNIT_WGT` 값 477 · 빈 칸 53% · `R4P7N030_V1` 값 61 · 빈 칸 56% · `R4P7N030_V2` 값 61 · 빈 칸 56% · `R6P4N050_V1` 값 39 · 빈 칸 99% · `R6P4N080_V1` 값 1,166 · 빈 칸 70% · `R6P3N060_V1` 값 154 · 빈 칸 59% · `R6P3N060_V2` 값 153 · 빈 칸 59% · `R6P3N090_V1` 값 54 · 빈 칸 59% · `R6P3N090_V2` 값 56 · 빈 칸 59% · `R6P3N200_V1` 값 693 · 빈 칸 59% · `R6P3N200_V2` 값 697 · 빈 칸 59% · `R6P3N260_V1` 값 162 · 빈 칸 92% · `R6P3N260_V2` 값 123 · 빈 칸 95% · `VLTN_CD` 글 2(불합격 · 합격) · 빈 칸 59% · `INSPT_PRGS_STUS` 글 3(검사완료 · 검사의뢰 · 분석중) · 빈 칸 54% · `MIX_CD` 글 172 · 빈 칸 63% · `RE_INSPT_CNT` 글 6(0 · 1 · 2 …) · 빈 칸 55% · `PLT_VLTN_CD` 글 5(검사전 · 검사중 · 불합격 …) · `P_PROD_FG` 글 2(J · S)

### `downtime` — 비가동실적 등록 및 조회

- 받은 날 20231101 ~ 20261212(1127 날 · 52,615 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `ROW_ID`
- 열: `CHK` 글 0 · 빈 칸 100% · `PRDN_FAC_CD` 글 4(101 · 102 · 103 …) · `MKG_OP_CD` 글 3(C · F · M) · `EQP_CD` 글 38 · `EQP_NM_V` 글 38 · `EQP_NM` 글 38 · `EQP_NONOP_DT` 글 1,125 · `EQP_NONOP_CD` 글 22 · `EQP_NONOP_NM_V` 글 21 · `EQP_NONOP_NM` 글 22 · `FROM_HOUR` 글 1,427 · `TO_HOUR` 글 1,393 · `REQ_MI` 값 840 · `AP_FROM_DT` 글 17,253 · 빈 칸 67% · `AP_TO_DT` 글 17,107 · 빈 칸 67% · `RMRK` 글 68 · 빈 칸 100% · `PLNT_TP` 글 1(P100) · `EQP_PTRN_CSF` 글 8(500 · 550 · 560 …) · `ROW_ID` 글 52,615 · `SET_COLOR` 글 0 · 빈 칸 100% · `RPT_NONOP_FG` 글 3(1 · 2 · 3) · `STUS_TP` 글 1(실적) · `INSERT_EMP_NO` 글 36 · `INSERT_EMP_NM` 글 26 · 빈 칸 17% · `MTL_POS` 글 2(A · B) · `EQP_NONOP_SEQ_NM` 글 3(비가동코드등록 · 휴지시작 · 휴지종료) · `TC_RCV_DATE` 글 17,171 · 빈 칸 67% · `EQP_NONOP_CD_OLD` 글 22

### `run_hours` — 설비가동시간조회

- 받은 날 20261124 ~ 20261130(7 날 · 1,330 줄) · 받은 날 가운데 오늘부터 7 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `PRDN_FAC_CD` + `MKG_OP_CD` + `EQP_CD`
- SQL 전에: 설비마다 그 날의 달력 시간 · 가동 · 비가동 시간 · 가동률이다. 줄에 날 열이 없어 하루씩 받는다 — _day 가 그 날이다.
- 열: `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 14 · `MKG_OP_CD` 글 24 · `EQP_PTRN_CSF` 글 36 · `EQP_CD` 글 147 · `EQP_OP_CLNDR_TM` 값 2 · `EQP_OP_HOUR` 값 24 · `EQP_NONOP_HOUR` 값 22 · `PERC` 값 23 · `EQP_STD_OP_PROD_WGT` 값 249

### `furnace_load` — 로내 적재실적 조회

- 받은 날 20231101 ~ 20261130(1126 날 · 206,328 줄) · 받은 날 가운데 오늘부터 3 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + `MTRL_NO` + `LD_NO`
- SQL 전에: 공정(건조 D · 소성 S)마다 받는다 — 날 열 LD_CMPLTN_DT 는 「26-12-01」 꼴이다
- 열: `MKG_FAC_CD` 글 3(01 · 02 · 15) · `MKG_OP_CD` 글 2(D · S) · `MKG_OP_NM` 글 2(건조 · 소성(T/K)) · `PRDN_FAC_CD` 글 4(101 · 102 · 103 …) · `PRDN_FAC_NM` 글 4(B123소성공장 · B45불소성공장 · B67불소성공장 …) · `LD_CMPLTN_DT` 글 1,126 · `CAR_NO` 글 313 · 빈 칸 21% · `LD_NO` 글 109,373 · `MTRL_CD` 글 1,320 · `ERP_MTRL_CD` 글 1,797 · `MTRL_NO` 글 151,558 · `SCRP_EA` 값 28 · `LD_EA` 값 299 · `NET_WGT` 값 552 · `PRDN_WGT` 값 6,847 · `MTRL_QLT` 글 85 · `SIGN_CD` 글 920 · `PRTNR` 글 52 · `WK_PRSN` 글 1 · 빈 칸 99% · `REG_DT` 글 75,715 · `P_MKG_OP` 글 2(D · S)

### `weekly_plan` — 성형 주간계획 편성(주간계획 줄)

- 받은 날 20261212 ~ 20261212(1 날 · 124 줄) · 날 = 받은 날(그날의 모습 한 벌)
- 한 줄 = 날 + `WKLY_PLAN_LOT_NO` + `ERP_MTRL_CD`
- SQL 전에: 지금 열린 주간계획 번호마다(소성 · 불소성 · 기능성) 설비 × 자재 × 주간계획 로트 한 줄씩이다 — 편성 · 실적 · 남은 매수(WKLY_CMPSTN_EA · WKLY_RST_EA · WKLY_MOD_EA)
- 열: `CHK` 글 0 · 빈 칸 100% · `EQP_CD` 글 15 · `EQP_CD_NM` 글 15 · `EQP_PTRN_CSF` 글 8(500 · 530 · 540 …) · `ERP_MTRL_CD` 글 118 · `MTRL_CD` 글 118 · `MTRL_QLT` 글 26 · `SIGN_CD` 글 108 · `SIGN_DELEGATE` 글 0 · 빈 칸 100% · `SINT_LD_TP` 글 3(D · T · Z) · `WRK_CMPLT_FG` 글 2(0 · 1) · 빈 칸 83% · `NET_WGT` 값 101 · `WKLY_CMPSTN_EA` 값 68 · `LOT_TOT_WGT` 값 118 · `REMARKS` 글 3(2제강 표기 · 보류 · 프레스 이동) · 빈 칸 96% · `WKLY_RST_EA` 값 68 · `WKLY_MOD_EA` 값 78 · `MOLD` 글 64 · 빈 칸 12% · `SPEC_GR` 글 10(N005C · N008C · N013C …) · 빈 칸 56% · `PLAN_TP` 글 2(1 · 2) · `PRTY_RNK` 값 73 · `PLAN_STRT_DT` 글 1(26/12/15 00) · 빈 칸 99% · `PLAN_CMPLT_DT` 글 1(26/12/15 00) · 빈 칸 99% · `WRK_INDT_FG` 글 2(N · Y) · `WKLY_PLAN_NO` 글 3(BU26120701 · CP26121501 · SO26120901) · `WKLY_PLAN_LOT_NO` 글 122 · `PRDN_PLAN_CMPTN_NO` 글 3(01M202007001 · 02M201912001 · 15M201906001) · `PRDN_PLAN_CMPTN_LN` 값 42 · 빈 칸 63% · `FRWD_WKLY_PLAN_NO` 글 6(BU26112401 · BU26113001 · SO26111101 …) · 빈 칸 37% · `FRWD_WKLY_PLAN_LOT_NO` 글 78 · 빈 칸 37% · `MIX_NO` 글 26 · `MIX_NM` 글 32 · `MIX_CD` 글 26 · `DATA_TP` 글 1(PLAN)

### `work_orders` — 성형 작업지시 조회

- 받은 날 20261101 ~ 20261130(30 날 · 3,658 줄) · 받은 날 가운데 오늘부터 2 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 작업지시 번호(제조공장 × 날 × 근무조)마다 설비 × 자재 × 주간계획 로트 한 줄씩이다 — 지시 매수 · 실적 매수 · 소요 혼련량. 번호를 낸 근무조(24 · 25)의 지시만 든다
- 열: `CHK` 글 0 · 빈 칸 100% · `WK_INDT_NO` 글 148 · `WKLY_PLAN_NO` 글 40 · `WKLY_PLAN_LOT_NO` 글 338 · `EQP_CD` 글 16 · `EQP_NM` 글 16 · `EQP_SEQ` 값 16 · `MTRL_CD` 글 239 · `ERP_MTRL_CD` 글 242 · `SINT_LD_TP` 글 3(D · T · Z) · `WKLY_CMPSTN_EA` 값 111 · `WKLY_RST_EA` 값 230 · `WKLY_MOD_EA` 값 105 · `INDT_EA` 값 345 · `INIT_RST_EA` 값 185 · `INDT_WGT` 값 602 · `REQ_KNEAD_WGT` 값 616 · `SPCLY_FCTS` 글 14 · 빈 칸 99% · `WK_INDT_DT` 글 364 · `PRTY_RNK` 값 119 · `OCR_TP` 글 2(1 · 2) · `WK_CMP_CD` 글 2(5068101452 · 5068123529) · `WK_CMP_NM` 글 2((주)성호기업 · (주)포스코켐텍) · `SEQ_NO` 값 16

### `press_hits` — 성형실적자동수집결과 조회

- 받은 날 20261212 ~ 20261212(1 날 · 1,218 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 프레스(성형 설비)마다 한 번 눌릴 때의 타격 압력 곡선(HIT_PRSR1 ~ 20)을 든다 — 자동수집이 있는 프레스 넷만 든다. 한 줄이 한 번의 가압이라 프레스 하나가 하루 수백 줄이다(아홉 날에 가장 많은 곳이 5 천 줄 남짓)
- 열: `WK_DAY` 글 1(20261212) · `WK_TIME` 글 1,211 · `WK_DT` 글 1,211 · `EQP_CD` 글 3(102110 · 102464 · 103701) · `EQP_NM` 글 3(B5 성형 1500 VFP · B6성형 2500 VOP · B6성형 3600 VOP) · `MTL_POS` 글 1(A) · `ERP_MTRL_CD` 글 3(F25FR-12602E-PH16 · F25FR-1263-PH14 · FYH54-23421-KY16) · `EQP_NONOP_DT` 글 1(20261212) · `FROM_HOUR` 글 912 · `TO_HOUR` 글 917 · `REQ_MI` 값 23 · `HIT_PRSR1` 값 45 · `HIT_PRSR2` 값 61 · `HIT_PRSR3` 값 81 · `HIT_PRSR4` 값 96 · `HIT_PRSR5` 값 110 · `HIT_PRSR6` 값 104 · `HIT_PRSR7` 값 91 · `HIT_PRSR8` 값 71 · `HIT_PRSR9` 값 57 · `HIT_PRSR10` 값 55 · `HIT_PRSR11` 값 59 · `HIT_PRSR12` 값 48 · `HIT_PRSR13` 값 22 · `HIT_PRSR14` 값 8 · `HIT_PRSR15` 값 9 · `HIT_PRSR16` 값 1 · `HIT_PRSR17` 값 1 · `HIT_PRSR18` 값 1 · `HIT_PRSR19` 값 1 · `HIT_PRSR20` 값 1 · `VCM` 값 0 · 빈 칸 100% · `INSERT_EMP_NO` 글 2 · `WKLY_PLAN_LOT_NO` 글 1(261207P0022) · 빈 칸 88% · `INSERT_EMP_NM` 글 1 · 빈 칸 12% · `P_EQP_CD` 글 3(102110 · 102464 · 103701)

### `scrap_process` — 공정별 Scrap처리현황

- 받은 날 20231101 ~ 20261130(1126 날 · 26,864 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 생산공장 × 공정 × 설비 × 자재 × 날마다 생산 매수 · 스크랩 매수와 무게를 든다 — 줄이 오는 공장(101 · 102 · 103 · 120)만 든다.
- 열: `PRDN_FAC_NM` 글 4(B123소성공장 · B45불소성공장 · B67불소성공장 …) · `MKG_OP_NM` 글 4(가공 · 선별 · 성형 …) · `EQP_NM` 글 21 · `PRDN_VRSN_CD` 글 32 · `WK_DT` 글 1,126 · `MTRL_QLT` 글 109 · `SIGN_CD` 글 1,018 · `PRTNR` 글 60 · `NET_WGT` 값 588 · `PRDN_QTY` 값 1,669 · `PRDN_WGT` 값 15,512 · `SCRP_QTY` 값 200 · `SCRP_WGT` 값 3,236 · `PLNT_TP` 글 1(P100) · `MKG_FAC_CD` 글 3(01 · 02 · 15) · `PRDN_FAC_CD` 글 4(101 · 102 · 103 …) · `MKG_OP_CD` 글 4(F · G · P …) · `EQP_CD` 글 21 · `SCRP_TP_NM` 글 7( :  · A : 각결 · B : 균열 …) · `P_PRDN_FAC` 글 4(101 · 102 · 103 …)

### `sinter_emit` — 소성 배출실적 조회

- 받은 날 20231101 ~ 20261130(1126 날 · 53,949 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 소성로 배출 한 건씩 — 적재번호(LD_NO) × 대차(CAR_NO) × 자재마다 적재 매수 · 무게다. 모든 열이 같은 줄이 여럿 든다 — 줄 수를 그대로 세지 말고 DISTINCT 로 센다. 배출일 열은 「26-12-09 13:01」 꼴이다
- 열: `CHRGNG_EQP_CD` 글 1(103740) · `CHRGNG_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `MTRL_CD` 글 617 · `ERP_MTRL_CD` 글 803 · `WKLY_PLAN_LOT_NO` 글 3,159 · `LD_CMPLTN_DT` 글 1,126 · `CHRGNG_CMPLTN_DT` 글 1,123 · `EMIT_CMPLTN_DT` 글 9,160 · `LD_EA` 값 277 · `NET_WGT` 값 305 · `PRDN_WGT` 값 5,013 · `MTRL_QLT` 글 32 · `SIGN_CD` 글 458 · `PRTNR` 글 40 · `CAR_NO` 글 90 · `LD_NO` 글 9,187 · `WK_PRSN` 글 1 · 빈 칸 97% · `REG_DT` 글 8,989

### `sinter_temp` — 소성 온도실적 조회

- 받은 날 20261212 ~ 20261212(1 날 · 62 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 소성로 배출 한 대차마다 적재번호 · 대차 번호 · 적재 매수 · 입 · 출 시각 · 로내 체류 시간을 든다 — 온도 열(FCE_IN_FLD_TEMP1 ~ 50)은 늘 비어 있다. 날 열 EMIT_CMPLTN_DT 는 「26-12-01 01:01」 꼴이다
- 열: `LD_NO` 글 10(TK261206406 · TK261206407 · TK261207001 …) · `CHRGNG_EQP_CD` 글 1(103740) · `CHRGNG_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `CAR_NO` 글 10 · `MTRL_CD` 글 9(DB-10_T92-70.6_PHO1 · DBH-4-1_23079_PHO1 · DBH-4-1_G1_PHO1 …) · `WKLY_PLAN_LOT_NO` 글 11(260916S0003 · 261015S0033 · 261104S0012 …) · `LD_EA` 값 35 · `MTRL_QLT` 글 5(DB-10 · DBH-4-1 · DBH-F2T …) · `SIGN_CD` 글 9(23079 · 2577 · 3360 …) · `CHRGNG_CMPLTN_DT` 글 10(26-12-07 13:03 · 26-12-07 15:27 · 26-12-07 17:51 …) · `EMIT_CMPLTN_DT` 글 10(26-12-12 01:02 · 26-12-12 03:26 · 26-12-12 05:50 …) · `FCE_IN_STY_HOUR` 값 1 · `FCE_IN_FLD_TEMP1` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP2` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP3` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP4` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP5` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP6` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP7` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP8` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP9` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP10` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP11` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP12` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP13` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP14` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP15` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP16` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP17` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP18` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP19` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP20` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP21` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP22` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP23` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP24` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP25` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP26` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP27` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP28` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP29` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP30` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP31` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP32` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP33` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP34` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP35` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP36` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP37` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP38` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP39` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP40` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP41` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP42` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP43` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP44` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP45` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP46` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP47` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP48` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP49` 값 0 · 빈 칸 100% · `FCE_IN_FLD_TEMP50` 값 0 · 빈 칸 100%

### `sort_fired` — 선별 실적물류 추적

- 받은 날 20261212 ~ 20261212(1 날 · 32 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 소성품의 선별 결과를 거슬러 추적한다 — 소성(S_) · 건조(D_) · 성형(F_) 설비 · 대차 · 적재번호 · 시각에 선별 매수 · 무게(TRANS · ABNOR · PTYPE_A ~ J · BAD_*)가 한 줄에 든다. 줄에 선별 작업일 열이 없어 하루씩 받는다 — _day 가 선별 날이다. 시각 열(CRTN_DT 는 성형 · D_ · S_ 는 건조 · 소성)은 선별 날이 아니라 그 앞 공정의 시각이다. 불소성품은 sort_unfired
- 열: `FIND_UNIT_TP` 글 1(EA) · `S_EQP_CD` 글 1(103740) · `S_EQP_NM` 글 1(B1소성 소성로 신설 T/K) · `S_CAR_NO` 글 9 · `S_LD_NO` 글 9(TK261203401 · TK261204404 · TK261205402 …) · `S_CHRGNG_CMPLTN_DT` 글 9(26-12-06 01:03 · 26-12-06 10:39 · 26-12-06 13:11 …) · `S_EMIT_CMPLTN_DT` 글 9(26-12-10 13:02 · 26-12-10 22:38 · 26-12-11 01:02 …) · `S_FCE_IN_STY_HOUR` 값 1 · `PRDN_MTRL_CD` 글 4(DBH-4-2L_2582_KYO1 · SRB-6C_5542_KAO2 · SRB-71C_3240_KRT1 …) · `MTRL_QLT` 글 3(DBH-4-2L · SRB-6C · SRB-71C) · `SIGN_CD` 글 4(2582 · 3240 · 4020 …) · `PRTNR` 글 3 · `NET_WGT` 값 4 · `TRANS_QTY` 값 9 · `ABNOR_PROCESS` 값 1 · `PTYPE_A` 값 1 · `PTYPE_B` 값 1 · `PTYPE_C` 값 1 · `PTYPE_D` 값 1 · `PTYPE_E` 값 1 · `PTYPE_F` 값 1 · `PTYPE_G` 값 1 · `PTYPE_H` 값 1 · `PTYPE_I` 값 1 · `PTYPE_J` 값 1 · `BAD_TOT` 값 5 · `TEST_EA` 값 3 · `BAD_EDG_DFT` 값 3 · `BAD_CRCK` 값 4 · `BAD_PROW` 값 1 · `BAD_PROW_3` 값 1 · `BAD_PROW_4` 값 1 · `BAD_BDNG` 값 1 · `BAD_SIZE` 값 1 · `BAD_ADH` 값 1 · `BAD_DROP` 값 1 · `BAD_GRN_SIZE_SEGR` 값 1 · `BAD_SEL_WAV` 값 1 · `BAD_MTL_BAD` 값 1 · `BAD_OTHR` 값 1 · `TRANS_WGT` 값 9 · `ABNOR_PROCESS_WGT` 값 1 · `PTYPE_A_WGT` 값 1 · `PTYPE_B_WGT` 값 1 · `PTYPE_C_WGT` 값 1 · `PTYPE_D_WGT` 값 1 · `PTYPE_E_WGT` 값 1 · `PTYPE_F_WGT` 값 1 · `PTYPE_G_WGT` 값 1 · `PTYPE_H_WGT` 값 1 · `PTYPE_I_WGT` 값 1 · `PTYPE_J_WGT` 값 1 · `BAD_TOT_WGT` 값 6 · `TEST_EA_WGT` 값 3 · `BAD_EDG_DFT_WGT` 값 4 · `BAD_CRCK_WGT` 값 5 · `BAD_PROW_WGT` 값 1 · `BAD_PROW_3_WGT` 값 1 · `BAD_PROW_4_WGT` 값 1 · `BAD_BDNG_WGT` 값 1 · `BAD_SIZE_WGT` 값 1 · `BAD_ADH_WGT` 값 1 · `BAD_DROP_WGT` 값 1 · `BAD_GRN_SIZE_SEGR_WGT` 값 1 · `BAD_SEL_WAV_WGT` 값 1 · `BAD_MTL_BAD_WGT` 값 1 · `BAD_OTHR_WGT` 값 1 · `D_EQP_CD` 글 1(101318) · `D_EQP_NM` 글 1(B1건조 건조로 A실) · `D_CAR_NO` 글 9 · `D_LD_NO` 글 9(DK261203401 · DK261204404 · DK261205402 …) · `D_CHRGNG_CMPLTN_DT` 글 9(26-12-06 01:03 · 26-12-06 10:39 · 26-12-06 13:11 …) · `D_EMIT_CMPLTN_DT` 글 9(26-12-06 01:03 · 26-12-06 10:39 · 26-12-06 13:11 …) · `D_FCE_IN_STY_HOUR` 값 1 · `F_MTRL_NO` 글 32 · `F_WKLY_PLAN_LOT_NO` 글 4(261126S0004 · 261126S0014 · 261202S0017 …) · `F_EQP_CD` 글 3(101181 · 101182 · 103738) · `F_EQP_NM` 글 3(B1성형 1601 OP · B1성형 1602 OP · B1성형 1603 OP) · `WK_PRSN` 글 0 · 빈 칸 100% · `PRDN_QTY` 값 4 · `CRTN_DT` 글 32 · `SFT_TEAM` 글 1(24) · `FST_NET_WGT` 값 4 · `FST_TRANS_QTY` 값 9 · `FST_ABNOR_PROCESS` 값 1 · `FST_PTYPE_A` 값 1 · `FST_PTYPE_B` 값 1 · `FST_PTYPE_C` 값 1 · `FST_PTYPE_D` 값 1 · `FST_PTYPE_E` 값 1 · `FST_PTYPE_F` 값 1 · `FST_PTYPE_G` 값 1 · `FST_PTYPE_H` 값 1 · `FST_PTYPE_I` 값 1 · `FST_PTYPE_J` 값 1 · `FST_BAD_TOT` 값 5 · `FST_TEST_EA` 값 3 · `FST_BAD_EDG_DFT` 값 3 · `FST_BAD_CRCK` 값 4 · `FST_BAD_PROW` 값 1 · `FST_BAD_PROW_3` 값 1 · `FST_BAD_PROW_4` 값 1 · `FST_BAD_BDNG` 값 1 · `FST_BAD_SIZE` 값 1 · `FST_BAD_ADH` 값 1 · `FST_BAD_DROP` 값 1 · `FST_BAD_GRN_SIZE_SEGR` 값 1 · `FST_BAD_SEL_WAV` 값 1 · `FST_BAD_MTL_BAD` 값 1 · `FST_BAD_OTHR` 값 1 · `FST_TRANS_WGT` 값 9 · `FST_ABNOR_PROCESS_WGT` 값 1 · `FST_PTYPE_A_WGT` 값 1 · `FST_PTYPE_B_WGT` 값 1 · `FST_PTYPE_C_WGT` 값 1 · `FST_PTYPE_D_WGT` 값 1 · `FST_PTYPE_E_WGT` 값 1 · `FST_PTYPE_F_WGT` 값 1 · `FST_PTYPE_G_WGT` 값 1 · `FST_PTYPE_H_WGT` 값 1 · `FST_PTYPE_I_WGT` 값 1 · `FST_PTYPE_J_WGT` 값 1 · `FST_BAD_TOT_WGT` 값 6 · `FST_TEST_EA_WGT` 값 3 · `FST_BAD_EDG_DFT_WGT` 값 4 · `FST_BAD_CRCK_WGT` 값 5 · `FST_BAD_PROW_WGT` 값 1 · `FST_BAD_PROW_3_WGT` 값 1 · `FST_BAD_PROW_4_WGT` 값 1 · `FST_BAD_BDNG_WGT` 값 1 · `FST_BAD_SIZE_WGT` 값 1 · `FST_BAD_ADH_WGT` 값 1 · `FST_BAD_DROP_WGT` 값 1 · `FST_BAD_GRN_SIZE_SEGR_WGT` 값 1 · `FST_BAD_SEL_WAV_WGT` 값 1 · `FST_BAD_MTL_BAD_WGT` 값 1 · `FST_BAD_OTHR_WGT` 값 1

### `sort_unfired` — 선별 실적물류 추적

- 받은 날 20261212 ~ 20261212(1 날 · 87 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 불소성품의 선별 결과를 거슬러 추적한다 — 소성 열(S_)이 없고 건조(D_) · 성형(F_) 설비 · 대차 · 적재번호에 선별 매수 · 무게가 한 줄에 든다. 줄에 선별 작업일 열이 없어 하루씩 받는다 — _day 가 선별 날이다(CRTN_DT 는 성형 · D_ 는 건조 시각). 소성품은 sort_fired
- 열: `FIND_UNIT_TP` 글 1(EA) · `D_EQP_CD` 글 4(103703 · 103709 · 103710 …) · `D_EQP_NM` 글 4(B6건조 건조로 · B7 건조 건조로 · 기능성내화물 건조로A …) · `D_CAR_NO` 글 39 · 빈 칸 40% · `D_LD_NO` 글 78 · `D_CHRGNG_CMPLTN_DT` 글 69 · `D_EMIT_CMPLTN_DT` 글 68 · `D_FCE_IN_STY_HOUR` 값 9 · `PRDN_MTRL_CD` 글 17 · `MTRL_QLT` 글 10(M-25F · M-25FR · MPD …) · `SIGN_CD` 글 15 · `PRTNR` 글 4 · `NET_WGT` 값 15 · `TRANS_QTY` 값 32 · `ABNOR_PROCESS` 값 3 · `PTYPE_A` 값 1 · `PTYPE_B` 값 1 · `PTYPE_C` 값 1 · `PTYPE_D` 값 3 · `PTYPE_E` 값 1 · `PTYPE_F` 값 1 · `PTYPE_G` 값 1 · `PTYPE_H` 값 1 · `PTYPE_I` 값 1 · `PTYPE_J` 값 1 · `BAD_TOT` 값 7 · `TEST_EA` 값 3 · `BAD_EDG_DFT` 값 3 · `BAD_CRCK` 값 1 · `BAD_PROW` 값 4 · `BAD_PROW_3` 값 1 · `BAD_PROW_4` 값 1 · `BAD_BDNG` 값 1 · `BAD_SIZE` 값 2 · `BAD_ADH` 값 1 · `BAD_DROP` 값 1 · `BAD_GRN_SIZE_SEGR` 값 1 · `BAD_SEL_WAV` 값 1 · `BAD_MTL_BAD` 값 1 · `BAD_OTHR` 값 1 · `TRANS_WGT` 값 37 · `ABNOR_PROCESS_WGT` 값 3 · `PTYPE_A_WGT` 값 1 · `PTYPE_B_WGT` 값 1 · `PTYPE_C_WGT` 값 1 · `PTYPE_D_WGT` 값 3 · `PTYPE_E_WGT` 값 1 · `PTYPE_F_WGT` 값 1 · `PTYPE_G_WGT` 값 1 · `PTYPE_H_WGT` 값 1 · `PTYPE_I_WGT` 값 1 · `PTYPE_J_WGT` 값 1 · `BAD_TOT_WGT` 값 11 · `TEST_EA_WGT` 값 5 · `BAD_EDG_DFT_WGT` 값 3 · `BAD_CRCK_WGT` 값 1 · `BAD_PROW_WGT` 값 8 · `BAD_PROW_3_WGT` 값 1 · `BAD_PROW_4_WGT` 값 1 · `BAD_BDNG_WGT` 값 1 · `BAD_SIZE_WGT` 값 2 · `BAD_ADH_WGT` 값 1 · `BAD_DROP_WGT` 값 1 · `BAD_GRN_SIZE_SEGR_WGT` 값 1 · `BAD_SEL_WAV_WGT` 값 1 · `BAD_MTL_BAD_WGT` 값 1 · `BAD_OTHR_WGT` 값 1 · `F_MTRL_NO` 글 87 · `F_WKLY_PLAN_LOT_NO` 글 22 · `F_EQP_CD` 글 8(102110 · 102464 · 103701 …) · `F_EQP_NM` 글 8(B5 성형 1500 VFP · B6성형 2500 VOP · B6성형 3600 VOP …) · `WK_PRSN` 글 14 · 빈 칸 40% · `PRDN_QTY` 값 21 · `CRTN_DT` 글 79 · `SFT_TEAM` 글 2(24 · 25) · 빈 칸 10% · `ROW_NUM` 값 1 · `FST_NET_WGT` 값 15 · `FST_TRANS_QTY` 값 32 · `FST_ABNOR_PROCESS` 값 3 · `FST_PTYPE_A` 값 1 · `FST_PTYPE_B` 값 1 · `FST_PTYPE_C` 값 1 · `FST_PTYPE_D` 값 3 · `FST_PTYPE_E` 값 1 · `FST_PTYPE_F` 값 1 · `FST_PTYPE_G` 값 1 · `FST_PTYPE_H` 값 1 · `FST_PTYPE_I` 값 1 · `FST_PTYPE_J` 값 1 · `FST_BAD_TOT` 값 7 · `FST_TEST_EA` 값 3 · `FST_BAD_EDG_DFT` 값 3 · `FST_BAD_CRCK` 값 1 · `FST_BAD_PROW` 값 4 · `FST_BAD_PROW_3` 값 1 · `FST_BAD_PROW_4` 값 1 · `FST_BAD_BDNG` 값 1 · `FST_BAD_SIZE` 값 2 · `FST_BAD_ADH` 값 1 · `FST_BAD_DROP` 값 1 · `FST_BAD_GRN_SIZE_SEGR` 값 1 · `FST_BAD_SEL_WAV` 값 1 · `FST_BAD_MTL_BAD` 값 1 · `FST_BAD_OTHR` 값 1 · `FST_TRANS_WGT` 값 37 · `FST_ABNOR_PROCESS_WGT` 값 3 · `FST_PTYPE_A_WGT` 값 1 · `FST_PTYPE_B_WGT` 값 1 · `FST_PTYPE_C_WGT` 값 1 · `FST_PTYPE_D_WGT` 값 3 · `FST_PTYPE_E_WGT` 값 1 · `FST_PTYPE_F_WGT` 값 1 · `FST_PTYPE_G_WGT` 값 1 · `FST_PTYPE_H_WGT` 값 1 · `FST_PTYPE_I_WGT` 값 1 · `FST_PTYPE_J_WGT` 값 1 · `FST_BAD_TOT_WGT` 값 11 · `FST_TEST_EA_WGT` 값 5 · `FST_BAD_EDG_DFT_WGT` 값 3 · `FST_BAD_CRCK_WGT` 값 1 · `FST_BAD_PROW_WGT` 값 8 · `FST_BAD_PROW_3_WGT` 값 1 · `FST_BAD_PROW_4_WGT` 값 1 · `FST_BAD_BDNG_WGT` 값 1 · `FST_BAD_SIZE_WGT` 값 2 · `FST_BAD_ADH_WGT` 값 1 · `FST_BAD_DROP_WGT` 값 1 · `FST_BAD_GRN_SIZE_SEGR_WGT` 값 1 · `FST_BAD_SEL_WAV_WGT` 값 1 · `FST_BAD_MTL_BAD_WGT` 값 1 · `FST_BAD_OTHR_WGT` 값 1

### `mix_auto_collect` — 혼련 실적 수집 정보(자동)

- 받은 날 20261212 ~ 20261212(1 날 · 1,450 줄) · 받은 날 가운데 오늘부터 3 날 안은 검사가 아직 붙는다
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 믹서 투입 원료 한 줄씩의 설비 계량 수집(상세 보기)이다 — 자동수집이 있는 공장(101 · 103 · 120)만 든다. 줄의 날은 근무일이다 — 완료 시각(LVL2_RCV_CMPLT_DT)의 23 시부터 다음 날이다. 집계 · 제외 표시(ACTL_RST_TOT_FG · AUTO_CNCL_FG)가 뒤늦게 바뀐다
- 열: `CHK` 글 0 · 빈 칸 100% · `SFT_TEAM` 글 2(24 · 25) · `PRDN_FAC_CD` 글 3(101 · 103 · 120) · `LVL2_RCV_MIXER_NO` 글 11(B1-2 · B1-4 · B1-5 …) · `EQP_CD` 글 11(101071 · 102319 · 102320 …) · `LVL2_RCV_B_TANK` 글 2(A · B) · 빈 칸 63% · `LVL2_RCV_STRT_DT` 글 150 · `LVL2_RCV_CMPLT_DT` 글 150 · `LVL2_RCV_PATTERN_NO` 글 16 · `LVL2_RCV_MIX_NM` 글 15 · `LVL2_RCV_ROW_MTRL_TANK_NO` 글 48 · `CUSTDY_LOC` 글 50 · `LVL2_RCV_ROW_NM` 글 57 · `LVL2_RCV_ESBTM_VAL` 값 149 · `LVL2_RCV_WGHG_VAL` 값 512 · `ACTL_RST_TOT_FG` 글 2(N · Y) · `AUTO_CNCL_FG` 글 1(N) · `AUTO_CNCL_PRSN` 글 0 · 빈 칸 100% · `AUTO_CNCL_PRSN_DT` 글 0 · 빈 칸 100% · `P_PRDN_FAC_CD` 글 3(101 · 103 · 120)

### `mix_lot` — 혼련물 LOTNO관리

- 받은 날 20261212 ~ 20261212(1 날 · 39 줄)
- 한 줄 = 날 + `MTRL_NO`
- SQL 전에: 혼련 배치(혼련물 팔레트 MTRL_NO)마다 한 줄이다 — 기록이 있는 공장 · 믹서 짝만 든다
- 열: `MTRL_NO` 글 39 · `PRDN_FAC_CD` 글 5(101 · 103 · 105 …) · `PRDN_FAC_CD_NM` 글 5(B123소성공장 · B4 불소성공장 · B67불소성공장 …) · `EQP_CD` 글 14 · `EQP_CD_NM` 글 14 · `SFT_TEAM` 글 3(15 · 24 · 25) · `SFT_TEAM_NM` 글 2(야간 · 주간) · `WK_DT` 글 1(20261212) · `PRDN_ERP_MTRL_CD` 글 16 · `STR_WRHS_CD` 글 6(F101 · F201 · F301 …) · `ERP_ORDER_NO` 글 39 · `WKLY_PLAN_LOT_NO` 글 16 · `WK_PRSN` 글 8 · `MTRL_QLT` 글 14 · `RQST_NO` 글 0 · 빈 칸 100% · `WK_PRSN_NM` 글 8 · `P_MKG_FAC_CD` 글 5(101 · 103 · 105 …) · `P_EQP_CD` 글 14

### `weighing` — 회사 입출고 계량정보

- 받은 날 20261212 ~ 20261212(1 날 · 20 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 계량 한 번(WEINO)마다 한 줄이다 — 차량 · 자재 · 총중량 QUAN1 · 공차 QUAN2 · 순중량 RQUAN. 자재 합은 원장에서 GROUP BY 로 짓는다(화면의 find2). 운전자 이름 DRPRS 는 글자가 깨져 온다
- 열: `WEINO` 글 20 · `DRPRS` 글 14 · `CARNO` 글 14 · `CDATE` 글 1(26-12-12) · `WERKS` 글 1(P100) · `WERKS_NM` 글 1(내화물 제조) · `BIZ_DOM` 글 1(B100) · `MATNR` 글 4(8100011 · E-MAG-300 · E-MAG-320 …) · `MTRL_PRTCLS` 글 4(수마그 30% · 수마그 32% · 수마그 35% …) · `QUAN1` 값 19 · `QUAN2` 값 17 · `RQUAN` 값 17

### `material_moves` — 자재상세입출고이력

- 받은 날 20261212 ~ 20261212(1 날 · 1,489 줄)
- 한 줄 = 날 + `SEQ`
- SQL 전에: 자재(팔레트) 입출고 한 건마다 한 줄이다 — 하루에 2,700 줄 남짓이고 많은 날은 7 천 줄을 넘는다. SEQ 는 줄의 유일 열쇠가 아니다. BAS_DAY 는 「20261208000000000」 꼴이다
- 열: `FLAG` 글 3(A · C · D) · `SEQ` 값 1,489 · `BAS_DAY` 글 1(20261212000000000) · `ERP_MTRL_CD` 글 166 · `MTRL_CD` 글 166 · `BSC_UNIT_TP` 글 2(EA · KG) · `MTRL_UNIT_WGT` 값 30 · `MTRL_QTY` 값 475 · `MTRL_WGT` 값 502 · `MTRL_MVNG_PTRN_TP` 글 4(131 · 261 · 311 …) · 빈 칸 39% · `MTRL_PTRN` 글 4(A · C · D …) · `STR_WRHS_CD_OUT` 글 30 · 빈 칸 36% · `CUSTDY_LOC_OUT` 글 86 · 빈 칸 36% · `STR_WRHS_CD_IN` 글 25 · 빈 칸 62% · `CUSTDY_LOC_IN` 글 56 · 빈 칸 62% · `PLNT_TP` 글 1(P100) · `PRDN_FAC_CD` 글 9(101 · 102 · 103 …) · `MKG_OP_CD` 글 9(C · E · F …) · `MTRL_PTRN_TP` 글 5(PGSM · PNBW · PRO …) · `EMP_NO` 글 5 · 빈 칸 75% · `MTRL_NO` 글 616 · `MTRL_WRHG_ISS_DT` 글 342 · `SHP_ORD_HD_NO` 글 5(4900025706 · 4900025707 · 4900025708 …) · 빈 칸 81% · `SHP_ORD_LN_NO` 글 9(10 · 20 · 30 …) · 빈 칸 81% · `PRTNR` 글 1 · 빈 칸 81% · `DELVG_ADDR` 글 1 · 빈 칸 90% · `MTRL_QLT` 글 26 · 빈 칸 37% · `SIGN_CD` 글 30 · 빈 칸 61% · `CNCL_FG` 글 0 · 빈 칸 100%

### `shipped_pallets` — 기간별 출하된 Pallet 조회

- 받은 날 20261206 ~ 20261212(7 날 · 3,068 줄)
- 한 줄 = 날 + 못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다
- SQL 전에: 출하된 Pallet(MTRL_NO) 한 개마다 한 줄이다 — 출하일 SHP_DAY · 출하지시 · 거래처 · 송장.  화면의 「자재코드」 갈래는 다른 동작(findMtrl)이라 이 원장 밖이다
- 열: `SHP_DAY` 글 6(20261206 · 20261207 · 20261208 …) · `MTRL_NO` 글 2,280 · `PRES_LOT_NO` 글 463 · 빈 칸 6% · `STR_WRHS_CD` 글 7(1611 · 1612 · 1615 …) · `ERP_MTRL_CD` 글 400 · `CUST_MTRL_CD` 글 374 · 빈 칸 8% · `MTRL_CD` 글 392 · 빈 칸 6% · `SHP_EA` 값 157 · `SHP_WGT` 값 422 · `PRTNR` 글 35 · `DELVG_ADDR` 글 78 · `SHP_ORD_HD_NO` 글 185 · `PLT_VLTN_CD` 글 2(ACPT · PASS) · 빈 칸 6% · `PLT_VLTN_NM` 글 2(특채승인 · 합격) · 빈 칸 6% · `PO_NO` 글 181 · 빈 칸 84% · `COMP_NM` 글 19 · 빈 칸 84% · `SHP_INVC_NO` 글 315

### `pallet_events` — Pallet 이력현황

- 받은 날 20261212 ~ 20261212(1 날 · 736 줄)
- 한 줄 = 날 + `MTRL_NO`
- SQL 전에: Pallet 의 공정 실적(생산 · 수량 · 창고 · 설비) 한 건마다 한 줄이다 — 하루 천 줄 남짓
- 열: `MTRL_NO` 글 736 · `MKG_OP_CD` 글 8(C · D · E …) · `PRDN_MTRL_CD` 글 108 · `PRDN_ERP_MTRL_CD` 글 127 · `NET_WGT` 값 54 · 빈 칸 14% · `PRDN_QTY` 값 136 · `PRDN_WGT` 값 192 · 빈 칸 6% · `STR_WRHS_CD` 글 30 · `CUSTDY_LOC` 글 62 · `WK_DT` 글 1(26-12-12) · `WK_PRSN` 글 37 · 빈 칸 28% · `EQP_CD` 글 46 · `ORD_HD_NO` 글 0 · 빈 칸 100% · `ORD_LN_NO` 글 0 · 빈 칸 100%

## 잇는 열

- `WKLY_PLAN_LOT_NO` — `weekly_plan` · `work_orders` · `press_hits` · `sinter_emit` · `sinter_temp` · `mix_lot`
- `WKLY_PLAN_NO` — `weekly_plan` · `work_orders`
- `MTRL_CD` — `press_map` · `lot_size` · `spec_group` · `work_std` · `customer_usage` · `converter_profile` · `wip_stock` · `furnace_stock` · `stock_age` · `furnace_load` · `weekly_plan` · `work_orders` · `sinter_emit` · `sinter_temp` · `material_moves` · `shipped_pallets`
- `ERP_MTRL_CD` — `work_std` · `customer_usage` · `converter_profile` · `crush_tank_mtrl` · `wip_stock` · `furnace_stock` · `stock_status` · `stock_age` · `month_material_plan` · `furnace_load` · `weekly_plan` · `work_orders` · `press_hits` · `sinter_emit` · `material_moves` · `shipped_pallets`
- `MTRL_NO` — `wip_stock` · `furnace_stock` · `furnace_load` · `mix_lot` · `material_moves` · `shipped_pallets` · `pallet_events`
- `ORD_HD_NO` — `orders` · `pallet_events`
- `EQP_CD` — `capacity` · `shift_pattern` · `downtime` · `run_hours` · `weekly_plan` · `work_orders` · `press_hits` · `scrap_process` · `mix_auto_collect` · `mix_lot` · `pallet_events`
- `EQP_PTRN_CSF` — `lot_size` · `capacity` · `equip_spec` · `shift_pattern` · `downtime` · `run_hours` · `weekly_plan`
- `STR_WRHS_CD` — `crush_tank_mtrl` · `mgt_dly_mtrl` · `wrhs_map` · `wip_stock` · `stock_status` · `stock_age` · `quality_stock_p` · `quality_stock_s` · `mix_lot` · `shipped_pallets` · `pallet_events`
- `PRTNR` — `press_map` · `lot_size` · `spec_group` · `work_std` · `customer_usage` · `customer_equip` · `converter_profile` · `orders` · `furnace_load` · `scrap_process` · `sinter_emit` · `sort_fired` · `sort_unfired` · `material_moves` · `shipped_pallets`
- `DELVG_ADDR` — `customer_usage` · `customer_equip` · `converter_profile` · `orders` · `material_moves` · `shipped_pallets`
