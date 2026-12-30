# 출처 — 전자전표 스킬

밖의 표준을 빌리지 않았다 — 전자전표 시스템은 사내 앱이라 공개 스킬 · 명세가 없다. 앱의 자리와 꼴은 모니터링 화면
(`/gw/monitoring_list.action`)이 내려 주는 HTML · 스크립트에서 읽고, 회사 PC 에서 실물로 쟀다.

## 회사 PC 에서 잰 것

- 들어가는 길 — SSO 넘김(`redirectSMSP.jsp?redir_url=<입구>`)의 숨은 칸을 입구 `ssoLogin_SWP.action` 에 POST 하면 앱 쿠키(`JSESSIONID`)가
  서고 첫 화면(제목 「포스코퓨처엠 전자전표 시스템」)이 온다. 입구를 GET 하면 「존재하지 않는 페이지」 404 꼴 화면이 온다
- 앱 세션 없이 화면을 부르면 「로그인 정보가 유실되었습니다」 경고 스크립트가 오고, 목록 JSON 자리는 500 으로 답한다
- 모니터링 목록(`getMonitoringList.action`)은 jqGrid JSON(`page` · `total` · `records` · `rows`)이다. 쪽 · 줄 수 인자 이름은 화면의
  `prmNames`(`currentPage` · `showCount` · `sortField` · `order`)다. 화면 상세 검색(`getSearchOption`)의 칸은 같은 주소에 함께 싣고, 칸마다
  홀로 걸어 좁혀지는 것을 쟀다 — `doc_name` · `approval_status` · `billstatus` · `bupla` · `erpbillyear` · `glcode` · `taxcode` · `zuonr`(지급조건)
  · `erpbill` · `appname` · `deptname`(이름 그대로) · `document_title`(적요) · `document_subject`(제목) · `amount_start` · `amount_end` ·
  `check_status` · `bank_change_flag` · 날 기간 `budat_*`(전기일) · `bldat_*`(증빙일) · `zuonr_*`(지급기산일). 여럿은 쉼표로 잇는다.
  조건 없이 부르면 30 만 건 남짓이 걸린다
- 증빙유형(`doc_name`) — 0 법인카드 · 1 세금계산서 · 2 일반비용 · 3 지로/종이 · 4 역발행 · 5 ERP전표 · 6 지불전표 · 7 후정발행 · 8 관세.
  화면의 간단 검색은 1 ~ 8 만 주어 법인카드 전표가 안 걸린다 — 손은 0 까지 준다
- 결재 상세(`monitoring_detail.action?appno=`)는 HTML 조각이다 — 결재 라인 표(구분 · 상태 · 이름 · 부서 · 직책 · 결재시간 · 숨은 사번)와 전표내역 표
  (`id="gwpostingHder"`). 전표내역의 열은 증빙유형마다 다르다 — 세금계산서 · 일반비용 · 지로/종이는 증빙구분 · 전표번호 · 상세 · 계정 · 코스트센터 ·
  오더번호 · WBS · 자산 · 총액(부가세) · 파일, 법인카드는 여기서 자산이 빠지고, ERP전표는 증빙구분 · 전표번호 · 요약(단추) · 상세 · 계정 · 적요 ·
  총액(부가세) · 파일이다
- 목록 줄에는 화면 열의 값이 더 있다 — 기산일 `NEWKO` · 지급조건 `HKONT1` · 부대비용 `ADDEXP2` · 세금코드 `MWSKZ_00` · 사업장 `BUPLA_TEXT` · 사업영역
  `DEPTFULLNAME` · 결재문서 총액 `TOTALAMOUNT` · 건수 `TOTALGROUP` · 확인자 `CHECKER_NAME` · 계좌변경 여부 `BILFEE`
- 화면의 「중복의심 전표 목록」은 `getMonitoringDuplicatedList.action` 을 부르는데 그 주소가 404 라 손에 싣지 않는다
- 첨부 목록(`getAttatchFilePaths.action?erpbill=`)은 `[[<BILL_NDX>-<DOC_NAME>-<전표번호>, 파일 이름, …]]` 이고, 받기는
  `Fdownload.action?Fileload=<그 열쇠>&filename=<이름>` 이 `application/download` 로 파일 바이트를 낸다(PDF · PNG 를 받아 열었다)
- 화면은 결재 · 반려 · 확인 표시 · 검색 설정 저장 주소도 부른다(`approvalDocument` · `rejectDocument` · `insertBillAdminCheck` ·
  `saveSearchOption`) — 손은 부르지 않는다

## BI-Matrix 와 잇기

- BI-Matrix 의 SAP 연결로 읽히는 전표 머리 `CSAP.BKPF` 에서 입력자(`USNAM`)가 `RFCEACC` 인 줄이 이 시스템이 넘긴 전표다. 그 `BELNR` 이
  모니터링의 `ERPBILL` 과 같다 — 세금계산서 · 법인카드 전표 셋에서 맞았다
- 전표 줄 `BSEG` · 거래처 줄 `BSIK` · `BSAK` · 부가세 줄 `BSET` · `ACDOCA` 는 BI-Matrix 서버가 「조회 중 오류」로 거절했다. `BSIS` · `BSAS` ·
  `FAGLFLEXA` 는 읽혔다

## 회사에서 잴 것

- 임시전표 · 결재진행 전표에 전기일(`BUDAT`)이 빈 것이 있나 — 있으면 기간을 안 준 `find` 가 전기일로 걸어 그 전표를 빠뜨린다
- 한 전표가 목록에 여러 줄로 오나 — 그러면 `find` 는 합계를 안 내고 `no_sums` 로 말한다. 흔하면 전표마다 한 번만 더하는 합이 든다
- 모니터링 권한이 없는 사람의 목록이 무엇을 내나(빈 목록인가 · 제 전표만인가)
- 화면이 한 쪽에 청하는 줄 수(`showCount` 의 기본값)와, 더 크게 청하면 서버가 몇 줄까지 주나 — 지금의 30 줄(`voucher.MOST`) · 100 줄
  (`voucher.PAGE`)은 우리가 정한 값이다. 서버가 덜 줘 줄이 빠지면 `find --out` 의 답이 `short` 로 말한다
- 한 해를 거는 조회 하나가 걸리는 시간 — 물음 하나의 끝(`voucher.SPAN_DAYS`)은 한 해로 정해 두었다. 부서 · 사업장으로 좁힌 조회가 전사 조회보다
  정말 가벼운가도 함께 잰다 — 좁히는 칸이 없는 물음의 끝(`voucher.WIDE_DAYS`)은 그렇다고 보고 우리가 정한 값이다
- 목록 줄의 부서(`DEPTNAME`)를 그대로 `--dept` 에 주면 걸리나 — `find` 의 0 건 답이 부서명을 찾는 길로 이것을 댄다
- 외화 전표의 총액(`WRBTR1`)이 원화인가 — 아니면 `find` 의 `sums` 가 통화가 다른 금액을 함께 더한다
- 전표번호가 해마다 처음부터 다시 서나 — 같은 종류의 12 월 전표와 이듬해 1 월 전표의 번호를 견준다. 다시 서면 번호 하나에 해마다 다른 전표가 걸려,
  `show` 가 해마다의 줄을 다 내야 하고 번호만으로 묻는 첨부도 어느 해의 것인지 모른다
- 상세 화면의 전표내역 표에 칸 수가 열 제목과 다른 줄(합친 칸)이 있나 — `voucher.entries` 는 그런 줄을 뺀다. 전표 종류마다 내역이 여러 줄인 전표
  하나씩을 `show` 로 열어 화면의 줄 수와 견준다
